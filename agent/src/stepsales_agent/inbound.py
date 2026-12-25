# ruff: noqa: E501  (deutsche Gesprächstexte, bewusst nicht umgebrochen)
"""Inbound-Rolle (ADR-0021, #69): Anrufer zuordnen, dann verkaufen wie im Outbound.

Der Code führt die Zuordnung: Er fragt n8n vor der Begrüßung mit der SIP-Nummer ab und merkt sich,
welche Leads vorgeschlagen wurden. Das Modell darf nur einen davon verknüpfen oder einen neuen Lead
anlegen lassen. Erst danach funktionieren die Verkaufs-Tools (lead_id steht fest).

Strategien hängen hier am Lead-Status, nicht an der Quelle (Inbound-Grund = wo der Lead steht).
Texte sind Entwürfe von Claude und brauchen die Freigabe des Owners wie die Outbound-Strategien (D6).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from livekit.agents import RunContext, function_tool
from livekit.agents.llm import ToolError

from .call_context import (
    CallContext,
    LeadInfo,
    ad_count_30_days,
    ad_count_stand,
    ad_text,
    ad_url,
)
from .campaign import Campaign, CampaignError, call_labels, parse_campaign
from .hormones import HormoneController
from .n8n_client import InboundClient, ToolsClient
from .prompts import campaign_block, inbound_campaign_lines
from .sales_agent import NO_REPEAT, UNCLEAR_MESSAGE, CallState, SalesAgent

logger = logging.getLogger("stepsales.inbound")

INBOUND_STRATEGY_VERSION = "2026-12-02.1-entwurf"
_REC = re.compile(r"^rec[A-Za-z0-9]{14}$")

OFFER_STATUS = {
    "proposal_pending",
    "negotiating",
    "verbally_closed",
    "payment_pending",
    "second_call_scheduled",
}
CUSTOMER_STATUS = {"paid", "onboarding_pending", "fulfilled"}


@dataclass(frozen=True)
class InboundStrategy:
    id: str
    title: str
    goal: str
    steps: tuple[str, ...]


INBOUND_STRATEGIES: dict[str, InboundStrategy] = {
    s.id: s
    for s in (
        InboundStrategy(
            id="inbound_rueckruf_v1",
            title="Rückruf auf unseren Anruf",
            goal="Danken, an den Erstkontakt anknüpfen, dann Bedarf klären wie im Erstgespräch.",
            steps=(
                "Für den Rückruf danken und kurz sagen, worum es beim letzten Kontakt ging (Anrufhistorie).",
                "Fragen, ob die Stelle noch offen ist und wie die Suche bisher läuft.",
                "Danach normaler Gesprächsablauf: Bedarf, Empfehlung, Abschluss oder nächster Schritt.",
            ),
        ),
        InboundStrategy(
            id="inbound_angebot_v1",
            title="Anruf mit offenem Angebot",
            goal="Offene Fragen zum Angebot klären und zur Entscheidung führen.",
            steps=(
                "Auf das offene Angebot bzw. den vereinbarten Termin Bezug nehmen.",
                "Fragen, was die Person noch wissen möchte; den Bedarf nicht von vorn abfragen.",
                "Bei Zustimmung die Rechnungsanschrift klären, dann kommt die Rechnung mit Bezahllink per Mail; "
                "sonst konkreten nächsten Schritt vereinbaren.",
            ),
        ),
        InboundStrategy(
            id="inbound_kunde_v1",
            title="Anruf eines zahlenden Kunden",
            goal="Anliegen aufnehmen und an das Team geben. Nicht verkaufen.",
            steps=(
                "Anliegen genau aufnehmen und in eigenen Worten bestätigen.",
                "Zusagen, dass sich das Team meldet; keine Termine oder Leistungen versprechen.",
                "Als Ergebnis material_promised mit Zusammenfassung speichern lassen.",
            ),
        ),
        InboundStrategy(
            id="inbound_neu_v1",
            title="Unbekannter Anrufer",
            goal="Herausfinden, wer anruft und warum; als Lead anlegen und qualifizieren.",
            steps=(
                "Nach Firma, Namen und Rückrufnummer fragen; dann erneut suchen lassen.",
                "Bleibt es ohne Treffer: neuen Lead anlegen lassen, mit kurzem Anliegen.",
                "Danach normaler Gesprächsablauf ab Bedarfsklärung.",
            ),
        ),
    )
}

DNC_RULE = (
    "Dieser Kontakt steht auf „nicht mehr anrufen“. Freundlich das Anliegen aufnehmen, nichts "
    "verkaufen, kein Angebot und keinen Rückruf anbieten. Will die Person ausdrücklich doch ein "
    "Angebot, sag zu, dass sich das Team per Mail meldet."
)


def inbound_strategy_id(status: str | None, known: bool) -> str:
    if not known:
        return "inbound_neu_v1"
    if status in CUSTOMER_STATUS:
        return "inbound_kunde_v1"
    if status in OFFER_STATUS:
        return "inbound_angebot_v1"
    return "inbound_rueckruf_v1"


def inbound_strategy_block(strategy_id: str, dnc: bool) -> str:
    s = INBOUND_STRATEGIES[strategy_id]
    # DNC mit offenem Angebot: der Abschluss-Schritt (Rechnung) widerspräche DNC_RULE.
    steps = s.steps[:-1] if dnc and strategy_id == "inbound_angebot_v1" else s.steps
    lines = [f"# Inbound-Strategie: {s.title} ({s.id})", f"Ziel: {s.goal}"]
    lines += [f"{i}. {step}" for i, step in enumerate(steps, 1)]
    if dnc:
        lines += ["", DNC_RULE]
    return "\n".join(lines)


def inbound_campaign(raw: Any, lead_id: str) -> Campaign | None:
    """Geprüfte Kampagne eines zugeordneten Inbound-Anrufers oder None (fehlt, ungültig)."""
    if raw is None:
        return None
    try:
        return parse_campaign(raw)
    except CampaignError as exc:
        logger.warning("inbound campaign invalid", extra={"lead_id": lead_id, "error": str(exc)})
        return None


def inbound_campaign_block(c: Campaign | None, lead_id: str) -> str | None:
    """Kampagnen-Block für einen zugeordneten Inbound-Anrufer (#214).

    n8n schickt die Kampagne nur, wenn sie läuft und einen gültigen Leitfaden hat. Fehlt sie oder
    ist sie ungültig, bleibt die Agentin im neutralen Inbound-Ablauf (kein Abbruch: der Kunde
    hat selbst angerufen)."""
    if c is None:
        return None
    strategie, version = call_labels(c)
    logger.info(
        "inbound campaign",
        extra={"lead_id": lead_id, "strategie": strategie, "prompt_version": version},
    )
    extra = inbound_campaign_lines(c)
    return f"{campaign_block(c)}\n{extra}" if extra else campaign_block(c)


def _lines(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()][:5]
    return []


# Fremder Anzeigentext, Link und die TheirStack-Fakten (#499) gehen nur über den Datenblock in
# den Prompt, nicht roh als Tool-Ergebnis ans Modell: Die Agentin soll keine Zahl nennen.
_AD_KEYS = ("anzeigen_text", "anzeigen_url", "anzeigen_anzahl_30_tage", "anzeigen_anzahl_stand")


def _without_ad(lead: Any) -> Any:
    return {k: v for k, v in lead.items() if k not in _AD_KEYS} if isinstance(lead, dict) else lead


def for_model(data: dict[str, Any]) -> dict[str, Any]:
    """Tool-Ergebnis für das Modell ohne Text und Link der Anzeige (#152).

    Der Anzeigentext ist fremder Inhalt. Er darf das Modell nur bereinigt im Datenblock des
    Prompts erreichen (prompts.lead_block), nie roh als Tool-Ergebnis.
    """
    out = dict(data)
    # Schalter des Hormon-Moduls (#360) ist Steuerung, kein Gesprächsinhalt
    out.pop("hormones_enabled", None)
    if isinstance(out.get("matches"), list):
        out["matches"] = [_without_ad(m) for m in out["matches"]]
    if "lead" in out:
        out["lead"] = _without_ad(out["lead"])
    return out


def match_to_context(call_id: str, caller_number: str, match: dict[str, Any] | None) -> CallContext:
    """CallContext für den Prompt. Ohne Treffer: leerer Lead, Firma unbekannt."""
    m = match or {}
    # #521: interne Notizen (Notizen Team) gehen nie an die Agentin, auch wenn n8n sie noch schickt
    summary_parts = _lines(m.get("anrufhistorie"))
    lead = LeadInfo(
        firma=str(m.get("firma") or "").strip(),
        ansprechpartner=m.get("ansprechpartner") or None,
        rolle=m.get("rolle") or None,
        anzeigen_titel=m.get("anzeigen_titel") or None,
        quelle_portal=m.get("quelle_portal") or None,
        anzeigen_datum=m.get("anzeigen_datum") or None,
        anzeigen_text=ad_text(m.get("anzeigen_text")),
        anzeigen_url=ad_url(m.get("anzeigen_url")),
        anzeigen_anzahl_30_tage=ad_count_30_days(m.get("anzeigen_anzahl_30_tage")),
        anzeigen_anzahl_stand=ad_count_stand(m.get("anzeigen_anzahl_stand")),
    )
    return CallContext(
        call_id=call_id,
        lead_id=str(m.get("lead_id") or ""),
        phone_number=caller_number,
        call_type="inbound",
        lead=lead,
        previous_summary="\n".join(summary_parts) or None,
        test=False,
    )


@dataclass
class InboundState:
    caller_number: str = ""
    called_number: str = ""
    offered_ids: set[str] = field(default_factory=set)
    lead_id: str = ""
    lead_status: str | None = None
    dnc: bool = False


class InboundAgent(SalesAgent):
    """Verkaufsagent plus Anrufer-Zuordnung. Verkaufs-Tools sperrt SalesAgent ohne lead_id."""

    def __init__(
        self,
        *,
        instructions: str,
        tools_client: ToolsClient,
        inbound_client: InboundClient,
        state: CallState,
        inbound: InboundState,
        llm: Any = None,
        hormones: HormoneController | None = None,
    ) -> None:
        super().__init__(
            instructions=instructions,
            tools_client=tools_client,
            state=state,
            llm=llm,
            hormones=hormones,
        )
        self._inbound_client = inbound_client
        self._inbound = inbound

    def _adopt(
        self,
        lead_id: str,
        status: str | None,
        dnc: bool,
        strategy_id: str | None = None,
        campaign: Any = None,
    ) -> str:
        self._inbound.lead_id = lead_id
        self._inbound.lead_status = status
        self._inbound.dnc = dnc
        self._client.set_lead_id(lead_id)
        sid = strategy_id or inbound_strategy_id(status, known=True)
        logger.info("inbound lead linked", extra={"lead_id": lead_id, "strategy_id": sid})
        block = inbound_strategy_block(sid, dnc)
        c = None if dnc else inbound_campaign(campaign, lead_id)
        if c is not None:
            # Code-Zustand für den Session Tag am Ende (#327); nur die geprüfte ID
            self._state.campaign_id = c.id
        self._state.rabatte = c.rabatte if c else {}
        extra = inbound_campaign_block(c, lead_id)
        return f"{block}\n\n{extra}" if extra else block

    async def _inbound_call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        # #243: die angerufene Nummer gehört zu jeder Zuordnung, nicht zu den Angaben des Modells
        args = {**args, "called_number": self._inbound.called_number or None}
        return await self._guarded(self._inbound_client.call, tool, args)

    @function_tool
    async def lookup_caller(
        self,
        context: RunContext,
        firma: str | None = None,
        name: str | None = None,
        spoken_number: str | None = None,
    ) -> dict[str, Any]:
        """Sucht den Anrufer erneut in den Leads, wenn er Firma, Namen oder eine andere
        Rückrufnummer genannt hat. Gibt Treffer mit lead_id zurück.

        Args:
            firma: Vom Anrufer genannte Firma.
            name: Vom Anrufer genannter Name.
            spoken_number: Vom Anrufer genannte Telefonnummer.
        """
        if self._inbound.lead_id:
            return {"already_linked": True, "lead_id": self._inbound.lead_id}
        data = await self._inbound_call(
            "lookup_caller",
            {
                "caller_number": self._inbound.caller_number,
                "firma": firma,
                "name": name,
                "spoken_number": spoken_number,
            },
        )
        return for_model(self._after_lookup(data))

    def _after_lookup(self, data: dict[str, Any]) -> dict[str, Any]:
        for m in data.get("matches") or []:
            if isinstance(m, dict) and _REC.match(str(m.get("lead_id") or "")):
                self._inbound.offered_ids.add(str(m["lead_id"]))
        if data.get("identified") and _REC.match(str(data.get("lead_id") or "")):
            match = next(
                (m for m in data.get("matches") or [] if m.get("lead_id") == data["lead_id"]), {}
            )
            data = dict(
                data,
                strategie=self._adopt(
                    data["lead_id"],
                    match.get("status"),
                    match.get("dnc") is True,
                    campaign=data.get("kampagne"),
                ),
            )
        # roh nie ans Modell: nur der bereinigte Block in „strategie“; der Schalter des
        # Hormon-Moduls (#360) und die Gesprächsgrenze (#640) gelten nur aus der ersten Suche
        # vor dem Gespräch
        control = ("kampagne", "hormones_enabled", "max_call_seconds")
        return {k: v for k, v in data.items() if k not in control}

    @function_tool
    async def link_inbound_call(self, context: RunContext, lead_id: str) -> dict[str, Any]:
        """Verknüpft den Anruf mit einem Lead aus lookup_caller, nachdem der Anrufer Firma
        oder Namen bestätigt hat.

        Args:
            lead_id: lead_id eines Treffers aus lookup_caller.
        """
        if self._inbound.lead_id:
            return {"already_linked": True, "lead_id": self._inbound.lead_id}
        if lead_id not in self._inbound.offered_ids:
            # nie eine geratene ID: nur, was n8n in diesem Gespräch vorgeschlagen hat
            raise ToolError("Diese lead_id stammt nicht aus lookup_caller. Erst suchen lassen.")
        data = await self._inbound_call(
            "link_inbound_call", {"lead_id": lead_id, "caller_number": self._inbound.caller_number}
        )
        lead = data.get("lead") or {}
        strategie = self._adopt(
            lead_id, lead.get("status"), data.get("dnc") is True, campaign=data.get("kampagne")
        )
        out = {k: v for k, v in data.items() if k != "kampagne"}
        return for_model(dict(out, strategie=strategie))

    @function_tool
    async def create_inbound_lead(
        self,
        context: RunContext,
        firma: str | None = None,
        name: str | None = None,
        rolle: str | None = None,
        email: str | None = None,
        anliegen: str | None = None,
        telefon: str | None = None,
    ) -> dict[str, Any]:
        """Legt einen neuen Lead für einen unbekannten Anrufer an, wenn lookup_caller nichts
        gefunden hat. Firma oder Name ist Pflicht.

        Args:
            firma: Firma des Anrufers.
            name: Name des Anrufers.
            rolle: Rolle im Unternehmen.
            email: Bestätigte E-Mail-Adresse, falls schon genannt.
            anliegen: Anliegen in einem Satz.
            telefon: Rückrufnummer, falls abweichend von der Anrufernummer.
        """
        if self._inbound.lead_id:
            return {"already_linked": True, "lead_id": self._inbound.lead_id}
        data = await self._inbound_call(
            "create_inbound_lead",
            {
                "caller_number": self._inbound.caller_number,
                "firma": firma,
                "name": name,
                "rolle": rolle,
                "email": email,
                "anliegen": anliegen,
                "telefon": telefon,
            },
        )
        lead_id = str(data.get("lead_id") or "")
        if not _REC.match(lead_id):
            # n8n meldet Erfolg ohne gültige ID: Der Lead kann angelegt sein (#639)
            raise ToolError(UNCLEAR_MESSAGE + NO_REPEAT)
        # neu angelegt: weiter wie bei einem unbekannten Anrufer; bestehende Nummer: Rückruf.
        # #521 (M10): Status und DNC des bestehenden Leads gelten; DNC heißt nicht verkaufen.
        created = data.get("created") is True
        status = None if created else (str(data.get("status") or "") or None)
        # Bestandskunde oder offenes Angebot: Strategie nach Status wie bei link_inbound_call
        sid = "inbound_neu_v1" if created else inbound_strategy_id(status, known=True)
        dnc = not created and data.get("dnc") is True
        strategie = self._adopt(lead_id, status, dnc, sid, campaign=data.get("kampagne"))
        # roh nie ans Modell, wie bei link_inbound_call
        out = {k: v for k, v in data.items() if k != "kampagne"}
        return dict(out, strategie=strategie)
