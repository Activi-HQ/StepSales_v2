"""Browser-Testmodus (``STEPSALES_WEB_TEST=true``): Gespräch ohne SIP und ohne n8n.

Zweck: Stimme, Pausen, Unterbrechungen und Gesprächsführung beider Modelle per Mikrofon
prüfen, bevor Telefonie und n8n-Credentials stehen (Issue #26).

Alle Daten hier sind FIKTIV und klar als TEST gekennzeichnet. Sie sind keine echten
Kanäle oder Preise (die kommen in Produktion nur aus Airtable ``Kanäle``).
Kein Aufruf verlässt den Prozess: kein n8n, kein Airtable, keine Mail, kein Zahlungslink.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from livekit.agents import SimulationContext

from .n8n_client import ToolRejected
from .strategies import campaign_from_strategy

logger = logging.getLogger("stepsales.webtest")

# Fiktive Kanäle für ``kanaele_empfehlen`` (#438, ADR-0038). Gleiche Form wie die Antwort von n8n:
# ``leistungen`` als Liste, ``aussagen`` mit text, art und quelle. Keine echten Portale, Preise
# oder Herstellerangaben; „TEST-Anbieter“ gibt es nicht.
TEST_KANAELE: list[dict[str, Any]] = [
    {
        "kanal_id": "recWEBTESTKANAL01",
        "name": "TEST-Jobbörse (fiktiv)",
        "art": "Jobbörse",
        "laufzeit_tage": 30,
        "preis_netto": 900,
        "max_rabatt_prozent": 5,
        "pitch": "Eine allgemeine Jobbörse für Testzwecke.",
        "leistungen": ["dreißig Tage Laufzeit", "Auffrischung nach fünfzehn Tagen (Testdaten)"],
        "aussagen": [
            {
                "text": "TEST: rund 10 Prozent mehr Bewerbungen als im Basis-Tarif (fiktiv)",
                "art": "herstellerangabe",
                "quelle": "TEST-Anbieter",
            }
        ],
        "warum": "Passt zu den meisten Stellen (Testdaten).",
        "aktion": None,
    },
    {
        "kanal_id": "recWEBTESTKANAL02",
        "name": "TEST-Fachportal (fiktiv)",
        "art": "Fachportal",
        "laufzeit_tage": 30,
        "preis_netto": 400,
        "max_rabatt_prozent": 0,
        "pitch": "Ein Fachportal für Testzwecke.",
        "leistungen": [],
        "aussagen": [],
        "warum": "Für Fachkräfte einer Branche (Testdaten).",
        "aktion": None,
    },
]

# Steht im fiktiven Katalog, ist aber nicht im Angebot (Fall „klares Nein mit Alternative“).
TEST_KANAL_NICHT_IM_ANGEBOT = "TEST-Altportal (fiktiv)"


# Fiktiver Anzeigentext für den Browser-Test (#152). Keine echte Anzeige, keine echte Firma.
TEST_AD_TEXT = (
    "TEST-Anzeige (fiktiv). Die TEST Musterbau GmbH sucht ab sofort einen Bauleiter (m/w/d) "
    "für den Hochbau in Musterstadt.\n\n"
    "Aufgaben: Bauvorhaben vom Start bis zur Abnahme leiten, Nachunternehmer steuern, "
    "Termine, Kosten und Qualität überwachen.\n\n"
    "Profil: abgeschlossenes Studium im Bauingenieurwesen oder Meister bzw. Techniker, "
    "mehrere Jahre Erfahrung in der Bauleitung, Führerschein Klasse B.\n\n"
    "Wir bieten: unbefristete Stelle in Vollzeit, Firmenwagen, 30 Tage Urlaub."
)
TEST_AD_URL = "https://test-portal.example.invalid/jobs/TEST-0001"


def default_metadata(
    room_name: str, *, hormones: bool = False, scenario: dict[str, Any] | None = None
) -> str:
    """Fiktiver Lead, wenn das Browser-Token keine Job-Metadaten mitbringt.

    ``hormones`` schaltet das Hormon-Modul im Web-Test ein (#360, STEPSALES_WEB_TEST_HORMONES).
    ``scenario``: ``userdata`` einer Simulation, ``lead`` darin überschreibt Lead-Felder (#692)."""
    scenario = scenario or {}
    return json.dumps(
        {
            "lead_id": "recWEBTEST00001",
            # wird im Web-Test nie gewählt; nur für die Metadaten-Prüfung (E.164)
            "phone_number": "+4930000000000",
            "call_id": room_name,
            "call_type": "erstgespraech",
            "lead": {
                "firma": "TEST Musterbau GmbH",
                "ansprechpartner": "Herr Test",
                "rolle": "HR-Leitung",
                "anzeigen_titel": "Bauleiter (m/w/d)",
                "quelle_portal": "TEST-Portal",
                "anzeigen_text": TEST_AD_TEXT,
                "anzeigen_url": TEST_AD_URL,
                **(scenario.get("lead") or {}),
            },
            "max_call_seconds": scenario.get("max_call_seconds"),
            # #210: ohne Kampagne kein ausgehender Anruf; hier der Entwurf von Kampagne 1
            "campaign": {
                **campaign_from_strategy(None),
                # #460: Angebot im JSON, gleiche fiktive Kanäle wie in den Tools
                "angebot": [
                    {
                        k: kanal[k]
                        for k in (
                            "kanal_id",
                            "name",
                            "laufzeit_tage",
                            "preis_netto",
                            "max_rabatt_prozent",
                        )
                    }
                    for kanal in TEST_KANAELE
                ],
            },
            "test": True,
            **({"hormones_enabled": True} if hormones else {}),
        }
    )


class FakeToolsClient:
    """Gleiche Schnittstelle wie ToolsClient, antwortet lokal mit Testdaten.

    Bildet die fachlichen Ablehnungen nach, die n8n liefert (Rabatt über Maximum,
    fehlendes Thema beim Zweittermin), damit das Gesprächsverhalten realistisch bleibt.
    """

    def __init__(
        self, *, call_id: str, timezone: str = "Europe/Berlin", lead_id: str = "recWEBTEST00001"
    ) -> None:
        self.lead_id = lead_id
        self._call_id = call_id
        self._tz = ZoneInfo(timezone)
        self._seq = 0
        self.calls: list[tuple[str, dict[str, Any]]] = []
        # nur angenommene Aufrufe: das hätte n8n gespeichert oder gesendet (#692)
        self.accepted: list[tuple[str, dict[str, Any]]] = []

    async def aclose(self) -> None:
        return None

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self._seq += 1
        clean = {k: v for k, v in (args or {}).items() if v is not None}
        self.calls.append((tool, clean))
        logger.info("web-test tool", extra={"tool": tool, "tool_args": clean})
        handler = getattr(self, f"_{tool}", None)
        if handler is None:
            raise ToolRejected("unknown_tool", f"Tool {tool} unbekannt")
        data: dict[str, Any] = handler(clean)
        self.accepted.append((tool, clean))
        return data

    def _report_error(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"stored": True}

    def _qualify_lead(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"lead_id": "recWEBTEST00001", "score": 70, "status": "qualified"}

    def _kanaele_empfehlen(self, args: dict[str, Any]) -> dict[str, Any]:
        budget = args.get("budget")
        fits = [k for k in TEST_KANAELE if budget is None or k["preis_netto"] <= budget]
        if not fits:
            cheapest = min(TEST_KANAELE, key=lambda k: k["preis_netto"])
            return {"kanaele": [], "guenstigster": cheapest, "regel": None, "test_data": True}
        return {"kanaele": fits, "regel": None, "test_data": True}

    def _kanal_suchen(self, args: dict[str, Any]) -> dict[str, Any]:
        """Einfacher Textvergleich; die echte Suche (Aliasse, Tippfehler) läuft nur in n8n."""

        def key(text: str) -> str:
            return "".join(c for c in text.lower() if c.isalnum())

        query = key(str(args.get("suchbegriff", "")))
        if len(query) < 2:
            raise ToolRejected("invalid_query", "suchbegriff muss ein Name sein")
        hits: list[dict[str, Any]] = [
            {"anbietbar": True, **k, "enthalten_in": []}
            for k in TEST_KANAELE
            if query in key(k["name"])
        ]
        if not hits and query in key(TEST_KANAL_NICHT_IM_ANGEBOT):
            hits = [{"name": TEST_KANAL_NICHT_IM_ANGEBOT, "anbietbar": False, "enthalten_in": []}]
        offered = any(h["anbietbar"] for h in hits)
        return {
            "gefunden": bool(hits),
            "treffer": hits,
            "alternative": None if offered else TEST_KANAELE[0],
            "hint": "Im Angebot. Preise sind netto."
            if offered
            else "Nicht im Angebot. Das klar sagen und die Alternative nennen. Preise sind netto.",
            "test_data": True,
        }

    def _create_offer(self, args: dict[str, Any]) -> dict[str, Any]:
        """Angebot aus Kanälen wie in n8n (#460): Rabatt höchstens bis zum kleinsten Höchstwert."""
        by_id = {k["kanal_id"]: k for k in TEST_KANAELE}
        chosen = [by_id.get(i) for i in args.get("kanal_ids") or []]
        if not chosen or any(k is None for k in chosen):
            raise ToolRejected("kanal_not_found", "Kanal unbekannt oder nicht anbietbar")
        discount = float(args.get("discount_percent") or 0)
        if discount < 0:
            raise ToolRejected("discount_invalid", "Rabatt ungültig")
        cap = min(k["max_rabatt_prozent"] for k in chosen if k)
        if discount > 0 and cap == 0:
            raise ToolRejected("discount_not_allowed", "Auf diese Auswahl gibt es keinen Rabatt")
        if discount > cap:
            raise ToolRejected("discount_too_high", f"Rabatt über {cap} % ist nicht freigegeben")
        valid = (datetime.now(self._tz) + timedelta(days=7)).date().isoformat()
        return {
            "offer_id": f"{self._call_id}:create_offer:{self._seq}",
            "discount_percent": discount,
            "final_price": round(
                sum(k["preis_netto"] for k in chosen if k) * (100 - discount) / 100, 2
            ),
            "currency": "EUR",
            "valid_until": valid,
            "test_data": True,
        }

    def _send_followup(self, args: dict[str, Any]) -> dict[str, Any]:
        # #523: wie n8n nur mit dem Kennzeichen aus dem Agent-Code
        if args.get("email_confirmed") is not True:
            raise ToolRejected("email_not_confirmed", "E-Mail-Adresse ist nicht bestätigt")
        if args.get("followup_type") == "material":  # #627: Kanäle Pflicht wie in n8n
            ids = args.get("kanal_ids") or []
            if not ids:
                raise ToolRejected("kanal_ids_missing", "Für die Unterlagen fehlen die Kanäle")
            if len(ids) > 3 or len(set(ids)) != len(ids):
                raise ToolRejected("kanal_ids_invalid", "Ein bis drei verschiedene kanal_ids")
            if not set(ids) <= {k["kanal_id"] for k in TEST_KANAELE}:
                raise ToolRejected("kanal_not_found", "Kanal nicht gefunden oder nicht aktiv")
        # gleiche Antwort wie n8n bei Erfolg; dass nichts versendet wird, steht im Modul-Docstring
        return {"status": "sent"}

    def _schedule_second_call(self, args: dict[str, Any]) -> dict[str, Any]:
        if not args.get("topic"):
            raise ToolRejected("topic_missing", "topic ist Pflicht")
        if args.get("email") and args.get("email_confirmed") is not True:
            raise ToolRejected("email_not_confirmed", "E-Mail-Adresse ist nicht bestätigt")
        return {"termin_id": f"{self._call_id}:schedule_second_call:{self._seq}", "test_data": True}

    def _save_billing_address(self, args: dict[str, Any]) -> dict[str, Any]:
        if args.get("confirmed") is not True:
            raise ToolRejected("address_not_confirmed", "Anschrift ist nicht bestätigt")
        return {"lead_id": "recWEBTEST00001", "test_data": True}

    def _send_payment_link(self, args: dict[str, Any]) -> dict[str, Any]:
        if args.get("purchase_confirmed") is not True:
            raise ToolRejected("purchase_not_confirmed", "Keine ausdrückliche Kaufzusage")
        if args.get("email_confirmed") is not True:
            raise ToolRejected("email_not_confirmed", "E-Mail-Adresse ist nicht bestätigt")
        return {"status": "sent"}

    def _log_call_outcome(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"stored": True, "test_data": True}

    def _report_call_quality(self, _args: dict[str, Any]) -> dict[str, Any]:
        # #313: im Web-Test nur simuliert; kein Aufruf an n8n oder Airtable
        return {"stored": True, "test_data": True}

    def set_lead_id(self, lead_id: str) -> None:
        self.lead_id = lead_id


def _plain(value: Any) -> str:
    return "".join(c for c in str(value).casefold() if c.isalnum())


def _matches(want: Any, got: Any) -> bool:
    """Text: enthalten, ohne Groß-/Kleinschreibung und Satzzeichen (gesprochene Angaben).
    E-Mail-Adressen, Zahlen und Listen: genau gleich."""
    if isinstance(want, str) and "@" not in want:
        return got is not None and _plain(want) in _plain(got)
    return bool(got == want)


def missing_data(
    accepted: list[tuple[str, dict[str, Any]]], expected: dict[str, dict[str, Any] | None]
) -> list[str]:
    """Vergleicht gespeicherte Werte mit ``expected_calls`` eines Szenarios (#692). Mehrere Aufrufe
    desselben Werkzeugs zählen zusammen, der letzte Wert gilt (wie beim Überschreiben im CRM)."""
    problems = []
    for tool, fields in expected.items():
        sent = [args for name, args in accepted if name == tool]
        if not sent:
            problems.append(f"{tool}: nicht ausgeführt")
            continue
        final = {k: v for args in sent for k, v in args.items()}
        problems += [
            f"{tool}.{key}: erwartet {want!r}, gespeichert {final.get(key)!r}"
            for key, want in (fields or {}).items()
            if not _matches(want, final.get(key))
        ]
    return problems


async def on_simulation_end(ctx: SimulationContext) -> None:
    """Läuft nur bei ``lk agent simulate``: Das Szenario fällt durch, wenn Daten fehlen oder falsch
    sind, auch wenn das Gespräch gut klang."""
    expected = ctx.userdata().get("expected_calls")
    if not expected:
        return
    try:
        accepted = ctx.job_context.primary_session.userdata.web_test_accepted
    except RuntimeError:  # Job endete vor dem Gesprächsbeginn
        ctx.fail("Kein Gespräch zustande gekommen, nichts gespeichert")
        return
    if problems := missing_data(accepted, expected):
        ctx.fail("Daten fehlen oder sind falsch: " + "; ".join(problems))


class FakeInboundClient:
    """Inbound-Webhook im Browser-Test: Nummer unbekannt, Suche nach „Test“ findet einen Lead,
    sonst wird ein fiktiver Lead angelegt. Gleiche Antwortform wie n8n."""

    LEAD = {
        "lead_id": "recWEBTEST00001",
        "match": "name",
        "firma": "TEST Musterbau GmbH",
        "ansprechpartner": "Herr Test",
        "status": "reached",
        "dnc": False,
        "anrufhistorie": ["25.11. · outbound · Rückruf vereinbart (TEST)"],
        "anzeigen_titel": "Bauleiter (m/w/d)",
        "anzeigen_text": TEST_AD_TEXT,
        "anzeigen_url": TEST_AD_URL,
    }

    def __init__(self, *, call_id: str, hormones: bool = False) -> None:
        self.call_id = call_id
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.hormones = hormones

    async def aclose(self) -> None:
        return None

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        a = dict(args or {})
        self.calls.append((tool, a))
        if tool == "lookup_caller":
            hit = "test" in f"{a.get('firma') or ''} {a.get('name') or ''}".lower()
            return {
                "identified": False,
                "lead_id": None,
                "confirm_needed": True,
                "matches": [self.LEAD] if hit else [],
                "hint": "Testmodus",
                **({"hormones_enabled": True} if self.hormones else {}),
            }
        if tool == "link_inbound_call":
            return {"linked": True, "lead": dict(self.LEAD, match="bestaetigt"), "dnc": False}
        if tool == "create_inbound_lead":
            return {"lead_id": "recWEBTEST00002", "created": True, "existing": False}
        return {}
