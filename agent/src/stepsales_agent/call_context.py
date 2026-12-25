"""Vertrag zwischen n8n-Dispatcher und Agent: die Job-Metadaten eines Anrufs.

n8n erzeugt den LiveKit-Dispatch (Raumname = call_id) und legt die Lead-Daten als JSON in
``metadata``. Der Agent liest Airtable nicht selbst – das spart Latenz vor dem Gespräch und
hält Schreibrechte in n8n (ADR-0004/0005).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

from .campaign import Campaign, CampaignError, parse_campaign

CallType = Literal["erstgespraech", "zweittermin", "rueckruf", "inbound"]
_E164 = re.compile(r"^\+[1-9]\d{6,14}$")
# #515: only German numbers and no special services (premium rate, shared cost, hotlines,
# directory enquiries, emergency and test ranges). Same list as lead-core.js and dispatcher.ts;
# tests/test_phone_rules.py keeps the three in step.
BLOCKED_PHONE_PREFIXES = (
    "+490",  # trunk 0 after the country code ("+49 (0)…"), never a valid number (#533)
    "+49110",
    "+49112",
    "+49115",
    "+49116",
    "+49118",
    "+4912",
    "+49137",
    "+49138",
    "+49180",
    "+49181",
    "+4919",
    "+49310",
    "+49311",
    "+49700",
    "+49800",
    "+49900",
)


def is_dialable(phone: str) -> bool:
    """True for a German E.164 number that is not a special service number."""
    return (
        bool(_E164.match(phone))
        and phone.startswith("+49")
        and not phone.startswith(BLOCKED_PHONE_PREFIXES)
    )


# Lead-Intelligence (ADR-0015, docs/lead-intelligence/LEAD_DATA_CONTRACT.md §6).
# Optional und rückwärtskompatibel: fehlt oder ist ungültig → Standardverhalten, nie Abbruch.
DEFAULT_STRATEGY = "default_v1"
STRATEGIES = frozenset(
    {
        "default_v1",
        "indeed_v1",
        "stepstone_v1",
        "jobboard_generic_v1",
        "regional_v1",
        "career_page_v1",
        "multi_source_v1",
    }
)
SIGNALS = frozenset(
    {
        "active_recruiting",
        "multiple_openings",
        "multi_platform",
        "recurring",
        "long_running",
        "shortage_occupation",
        "regional_board",
        "career_page_direct",
        "possible_reach_gap",
    }
)
INFERENCE_SIGNALS = frozenset({"possible_reach_gap"})
MAX_FACTS = 5
# #640: gültiger Bereich von Config.max_call_seconds. Gleiche Grenzen in dispatcher.ts, inbound.ts
# und ergebnisabgleich.ts (tests/test_gespraechsdauer.py).
MIN_CALL_SECONDS = 60
MAX_CALL_SECONDS = 1800
_VERSION = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
# Link zur Stellenanzeige (#152): nur http(s), ohne Leer- und Steuerzeichen, begrenzte Länge.
_AD_URL = re.compile(r"^https?://[^\s\x00-\x1f\x7f]{1,2000}$")
# #499: Datum der Anzeige und Stand-Datum des TheirStack-Abrufs: reines Kalenderdatum (JJJJ-MM-TT).
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class MetadataError(ValueError):
    """Dispatch-Metadaten sind unvollständig oder ungültig – der Anruf wird nicht gestartet."""


@dataclass(frozen=True)
class LeadInfo:
    firma: str
    ansprechpartner: str | None = None
    rolle: str | None = None
    anzeigen_titel: str | None = None
    quelle_portal: str | None = None
    anzeigen_datum: str | None = None
    # #152: Text und Link der verknüpften Anzeige. Der Text ist fremder Inhalt und geht nur
    # bereinigt in den Datenblock (prompts.lead_block); der Link steht nicht im Prompt.
    anzeigen_text: str | None = None
    anzeigen_url: str | None = None
    # #499: Momentaufnahme aus TheirStack zur verknüpften Anzeige: Anzahl aller Anzeigen der Firma
    # in den letzten 30 Tagen (company_object.num_jobs_last_30_days) und Stand-Datum des Abrufs.
    # Bei Apify-Anzeigen und ohne gültigen Wert None; dann entsteht keine Zeile und kein Abbruch.
    anzeigen_anzahl_30_tage: int | None = None
    anzeigen_anzahl_stand: str | None = None


@dataclass(frozen=True)
class LeadFact:
    text: str
    source: str | None = None
    seen: str | None = None


@dataclass(frozen=True)
class CallContext:
    call_id: str
    lead_id: str
    phone_number: str
    call_type: CallType
    lead: LeadInfo
    previous_summary: str | None = None
    test: bool = False
    extra: dict[str, str] = field(default_factory=dict)
    strategy_id: str = DEFAULT_STRATEGY
    prompt_version: str | None = None
    signals: tuple[str, ...] = ()
    facts: tuple[LeadFact, ...] = ()
    context_warnings: tuple[str, ...] = ()
    # ADR-0028 / #210: Pflicht bei ausgehenden Anrufen; Inbound bekommt sie erst mit der Zuordnung.
    campaign: Campaign | None = None
    # #243: eigene Nummer der Kampagne; beide None = Trunk und Nummer aus der Umgebung
    sip_number: str | None = None
    sip_trunk_id: str | None = None
    # #360: optionales Hormon-Modul. Fehlt das Feld oder ist es kein Boolean → aus.
    hormones_enabled: bool = False
    # #640: Gesprächsgrenze aus Config.max_call_seconds; None → STEPSALES_MAX_CALL_SECONDS
    max_call_seconds: float | None = None

    def ad_age_days(self, now: datetime | None = None, *, tz: str = "Europe/Berlin") -> int | None:
        """Alter der Anzeige in Tagen (#499), Stichtag = Tag des Anrufs in ``tz``; sonst None."""
        return ad_age_days(self.lead.anzeigen_datum, now, tz=tz)


def hormones_flag(value: object) -> tuple[bool, tuple[str, ...]]:
    """``hormones_enabled`` aus Metadaten oder Inbound-Antwort: nur ``true`` schaltet ein."""
    if value is None or value is False:
        return False, ()
    if value is True:
        return True, ()
    return False, ("hormones_enabled ist kein Boolean – Hormon-Modul bleibt aus",)


def call_seconds(value: object) -> tuple[float | None, tuple[str, ...]]:
    """``max_call_seconds`` aus Metadaten oder Inbound-Antwort; None = Wert aus der Umgebung."""
    if value is None:
        return None, ()
    if isinstance(value, (int, float)) and MIN_CALL_SECONDS <= value <= MAX_CALL_SECONDS:
        return value, ()
    return None, (
        f"max_call_seconds ist keine Zahl von {MIN_CALL_SECONDS} bis {MAX_CALL_SECONDS} – "
        "es gilt STEPSALES_MAX_CALL_SECONDS",
    )


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def ad_text(value: object) -> str | None:
    """Anzeigentext aus n8n: nur Text, sonst None. Länge begrenzt erst der Prompt."""
    return _clean(value) if isinstance(value, str) else None


def ad_url(value: object) -> str | None:
    """Link zur Anzeige aus n8n: nur eine saubere http(s)-Adresse, sonst None."""
    text = value.strip() if isinstance(value, str) else ""
    return text if _AD_URL.match(text) else None


def _iso_date(value: object) -> date | None:
    """Strenges Kalenderdatum (JJJJ-MM-TT); alles andere ist None, nie eine Ausnahme."""
    text = value.strip() if isinstance(value, str) else ""
    if not _ISO_DATE.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def ad_count_30_days(value: object) -> int | None:
    """#499: Anzahl Anzeigen der Firma in 30 Tagen (TheirStack): ganze Zahl ab 0, sonst None."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def ad_count_stand(value: object) -> str | None:
    """#499: Stand-Datum des TheirStack-Abrufs (JJJJ-MM-TT), sonst None."""
    parsed = _iso_date(value)
    return parsed.isoformat() if parsed else None


def ad_age_days(
    anzeigen_datum: str | None, now: datetime | None = None, *, tz: str = "Europe/Berlin"
) -> int | None:
    """#499: Alter der Anzeige in Kalendertagen, berechnet für den Tag des Anrufs in ``tz``.

    Stichtag ist der Kalendertag von ``now`` in Europe/Berlin, nicht die Uhrzeit und nicht das
    Modell. Fehlt das Datum, ist es ungültig oder liegt es nach dem Stichtag, ist das Alter None
    (nichts schätzen).
    """
    ad_day = _iso_date(anzeigen_datum)
    if ad_day is None:
        return None
    current = now or datetime.now(ZoneInfo(tz))
    if current.tzinfo is None:
        current = current.replace(tzinfo=ZoneInfo(tz))
    call_day = current.astimezone(ZoneInfo(tz)).date()
    if ad_day > call_day:
        return None
    return (call_day - ad_day).days


def _parse_ad(
    lead_raw: dict,
) -> tuple[str | None, str | None, int | None, str | None, list[str]]:
    """Optionale Felder zu Anzeige (#152 Text/Link, #499 Anzahl/Stand). Ungültiges wird verworfen
    und als Warnung gemeldet; der Anruf läuft dann ohne diese Angabe, nie Abbruch."""
    warnings: list[str] = []
    raw_text, raw_url = lead_raw.get("anzeigen_text"), lead_raw.get("anzeigen_url")
    text, url = ad_text(raw_text), ad_url(raw_url)
    if raw_text is not None and not isinstance(raw_text, str):
        warnings.append("lead.anzeigen_text ist kein Text – ignoriert")
    if raw_url is not None and _clean(raw_url) and url is None:
        warnings.append("lead.anzeigen_url ist keine gültige http(s)-Adresse – ignoriert")
    raw_count = lead_raw.get("anzeigen_anzahl_30_tage")
    raw_stand = lead_raw.get("anzeigen_anzahl_stand")
    count, stand = ad_count_30_days(raw_count), ad_count_stand(raw_stand)
    if raw_count is not None and count is None and _clean(raw_count) is not None:
        warnings.append("lead.anzeigen_anzahl_30_tage ist keine ganze Zahl ab 0 – ignoriert")
    if raw_stand is not None and stand is None and _clean(raw_stand) is not None:
        warnings.append(
            "lead.anzeigen_anzahl_stand ist kein gültiges Datum (JJJJ-MM-TT) – ignoriert"
        )
    return text, url, count, stand, warnings


def _parse_lead_intelligence(data: dict) -> dict:
    """Optionale Felder strategy_id, prompt_version, lead_context. Ungültiges wird verworfen
    und als Warnung gemeldet; der Anruf läuft dann mit der Standardstrategie."""
    warnings: list[str] = []
    strategy = _clean(data.get("strategy_id"))
    if strategy and strategy not in STRATEGIES:
        warnings.append(f"unbekannte strategy_id {strategy!r} → {DEFAULT_STRATEGY}")
        strategy = None
    version = _clean(data.get("prompt_version"))
    if version and not _VERSION.match(version):
        warnings.append("prompt_version ungültig – ignoriert")
        version = None
    signals: list[str] = []
    facts: list[LeadFact] = []
    ctx = data.get("lead_context")
    if ctx is not None and not isinstance(ctx, dict):
        warnings.append("lead_context ist kein Objekt – ignoriert")
        ctx = None
    if ctx:
        raw_signals = ctx.get("signals") or []
        if isinstance(raw_signals, list):
            for sig in raw_signals:
                if isinstance(sig, str) and sig in SIGNALS and sig not in signals:
                    signals.append(sig)
                else:
                    warnings.append(f"unbekanntes Signal {sig!r} – ignoriert")
        else:
            warnings.append("lead_context.signals ist keine Liste – ignoriert")
        raw_facts = ctx.get("facts") or []
        if isinstance(raw_facts, list):
            for item in raw_facts:
                text = _clean(item.get("text")) if isinstance(item, dict) else None
                if not text:
                    warnings.append("Fakt ohne Text – ignoriert")
                    continue
                if len(facts) >= MAX_FACTS:
                    warnings.append(f"mehr als {MAX_FACTS} Fakten – Rest ignoriert")
                    break
                facts.append(
                    LeadFact(
                        text=text, source=_clean(item.get("source")), seen=_clean(item.get("seen"))
                    )
                )
        else:
            warnings.append("lead_context.facts ist keine Liste – ignoriert")
    return {
        "strategy_id": strategy or DEFAULT_STRATEGY,
        "prompt_version": version,
        "signals": tuple(signals),
        "facts": tuple(facts),
        "context_warnings": tuple(warnings),
    }


# #243: eigene Nummer der Kampagne, gleiche Regeln wie ``lineOk`` im Dispatcher.
_OWN_NUMBER = re.compile(r"[+]49[1-9][0-9]{4,12}")
_TRUNK_ID = re.compile(r"ST_[A-Za-z0-9]{6,40}")


def _own_line(data: dict) -> tuple[str | None, str | None]:
    """``sip_number`` und ``sip_trunk_id``: beide leer oder beide gültig, sonst kein Anruf."""
    number, trunk = data.get("sip_number"), data.get("sip_trunk_id")
    if number is None and trunk is None:
        return None, None
    if not (isinstance(number, str) and _OWN_NUMBER.fullmatch(number)):
        raise MetadataError("sip_number der Kampagne fehlt oder ist ungültig")
    if not (isinstance(trunk, str) and _TRUNK_ID.fullmatch(trunk)):
        raise MetadataError("sip_trunk_id der Kampagne fehlt oder ist ungültig")
    return number, trunk


def parse_metadata(raw: str | None, *, room_name: str) -> CallContext:
    """Parst und validiert die Dispatch-Metadaten. Wirft MetadataError statt zu raten."""
    if not raw:
        raise MetadataError("Dispatch ohne Metadaten – kein Anruf")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise MetadataError(f"Metadaten sind kein gültiges JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise MetadataError("Metadaten müssen ein JSON-Objekt sein")

    lead_id = _clean(data.get("lead_id"))
    phone = _clean(data.get("phone_number"))
    call_id = _clean(data.get("call_id")) or room_name
    call_type = _clean(data.get("call_type")) or "erstgespraech"
    lead_raw = data.get("lead") or {}

    if not lead_id:
        raise MetadataError("lead_id fehlt")
    if not phone or not _E164.match(phone):
        raise MetadataError("phone_number fehlt oder ist nicht im E.164-Format")
    if not is_dialable(phone):
        raise MetadataError("phone_number ist keine deutsche Rufnummer oder eine Sondernummer")
    if call_type not in ("erstgespraech", "zweittermin", "rueckruf"):
        raise MetadataError(f"unbekannter call_type: {call_type}")
    if not isinstance(lead_raw, dict) or not _clean(lead_raw.get("firma")):
        raise MetadataError("lead.firma fehlt")
    if call_id != room_name:
        raise MetadataError("call_id muss dem Raumnamen entsprechen (Idempotenz-Schlüssel)")
    previous_summary = _clean(data.get("previous_summary"))
    if call_type == "zweittermin" and not previous_summary:
        raise MetadataError("previous_summary fehlt für zweittermin")
    test = data.get("test")
    if not isinstance(test, bool):
        raise MetadataError("test fehlt oder ist kein Boolean")

    try:
        campaign = parse_campaign(data.get("campaign"))
    except CampaignError as exc:
        # fail-closed (ADR-0028): ohne gültigen Leitfaden wird nicht gewählt
        raise MetadataError(str(exc)) from exc
    sip_number, sip_trunk_id = _own_line(data)

    anzeigen_text, anzeigen_url, anzahl, stand, ad_warnings = _parse_ad(lead_raw)
    lead = LeadInfo(
        firma=_clean(lead_raw.get("firma")) or "",
        ansprechpartner=_clean(lead_raw.get("ansprechpartner")),
        rolle=_clean(lead_raw.get("rolle")),
        anzeigen_titel=_clean(lead_raw.get("anzeigen_titel")),
        quelle_portal=_clean(lead_raw.get("quelle_portal")),
        anzeigen_datum=_clean(lead_raw.get("anzeigen_datum")),
        anzeigen_text=anzeigen_text,
        anzeigen_url=anzeigen_url,
        anzeigen_anzahl_30_tage=anzahl,
        anzeigen_anzahl_stand=stand,
    )
    hormones, hormone_warnings = hormones_flag(data.get("hormones_enabled"))
    max_seconds, seconds_warnings = call_seconds(data.get("max_call_seconds"))
    intelligence = _parse_lead_intelligence(data)
    intelligence["context_warnings"] = (
        *intelligence["context_warnings"],
        *ad_warnings,
        *hormone_warnings,
        *seconds_warnings,
    )
    return CallContext(
        call_id=call_id,
        lead_id=lead_id,
        phone_number=phone,
        call_type=call_type,  # type: ignore[arg-type]
        lead=lead,
        previous_summary=previous_summary,
        test=test,
        campaign=campaign,
        sip_number=sip_number,
        sip_trunk_id=sip_trunk_id,
        hormones_enabled=hormones,
        max_call_seconds=max_seconds,
        **intelligence,
    )
