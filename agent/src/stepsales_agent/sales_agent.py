"""Der Verkaufsagent: Instruktionen + Tools. Kennt kein Modell – das setzt die Session.

Tools liefern Fakten (kompaktes dict), nie fertige Sätze. Preise, Rabattgrenzen, IDs und
Status entscheidet n8n; der Agent schickt nur, was im Gespräch gesagt wurde.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from livekit.agents import Agent, RunContext, function_tool
from livekit.agents.beta.tools import EndCallTool
from livekit.agents.llm import ToolError

from .hormones import HormoneController, HormoneState
from .n8n_client import ToolRejected, ToolsClient, ToolsUnavailable
from .open_questions import clean_open_questions

logger = logging.getLogger("stepsales.agent")

Level = Literal["high", "medium", "low"]
Outcome = Literal[
    "closed",
    "second_appointment_booked",
    "offer_promised",
    "material_promised",
    "callback_agreed",
    "no_fit",
    "no_interest",
    "dnc_requested",
    "wrong_person",
]
Objection = Literal[
    "price", "timing", "trust", "authority", "existing_provider", "no_need", "other", "none"
]

# ADR-0038 1.4: feste Einteilung von Stellen, kein Produktwissen. Gleiche Liste in n8n
# (agent-tools.ts) und in airtable/schema.md; test_n8n_kanal_wissen.py hält sie gleich.
Berufsfeld = Literal[
    "pflege_soziales",
    "medizin_praxis",
    "handwerk_bau",
    "produktion_instandhaltung",
    "technik_ingenieure",
    "it",
    "logistik_lager",
    "gastro_hotel",
    "handel_kundenservice",
    "buero_kaufmaennisch",
    "vertrieb",
    "ausbildung",
    "sonstiges",
]


UNAVAILABLE_MESSAGE = (
    "System gerade nicht erreichbar. Nichts wurde gespeichert oder gesendet. Sag das offen."
)

# #639: n8n kann die Aktion ausgeführt haben. Sätze an den Kunden: Denis, 2026-12-22, 17:09 Uhr.
UNCLEAR_MESSAGE = (
    "Unklar, ob das ausgeführt wurde; behaupte weder Erfolg noch Fehlschlag. "
    "Sag: „Ich bekomme gerade keine Bestätigung vom System.“"
)
UNCLEAR_MAIL_MESSAGE = (
    "Unklar, ob die Mail raus ist; behaupte weder Erfolg noch Fehlschlag. "
    "Sag: „Ich bekomme gerade keine Bestätigung vom System. Bitte schauen Sie kurz in Ihr "
    "Postfach, ob die Mail angekommen ist.“ Ist nichts da, biete einen Rückruftermin an."
)
NO_REPEAT = " Nicht noch einmal auslösen."
RUNNING_MESSAGE = "Läuft schon, Ergebnis abwarten." + NO_REPEAT
# Ein neuer Aufruf hat einen neuen Idempotency-Key und würde doppelt wirken. Die übrigen Tools
# lesen nur oder überschreiben denselben Datensatz; log_call_outcome muss wiederholbar bleiben.
ONCE_TOOLS = frozenset(
    {
        "create_offer",
        "send_followup",
        "schedule_second_call",
        "send_payment_link",
        "create_inbound_lead",
    }
)


# #523: höchstens so viele Mails je Anruf (Angebot, Zusammenfassung, Material, Terminbestätigung,
# Rechnung zusammen). Gezählt wird im Code, nicht vom Modell.
MAX_MAILS_PER_CALL = 5
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _norm_email(email: str | None) -> str:
    return (email or "").strip().lower()


def _norm_callback(when: str | None) -> str:
    return (when or "").strip()


def _callback_key(when: str) -> date | datetime | tuple[int, int] | None:
    """Vergleichswert für Zeitpunkt, Tag oder Woche; None für alles, was n8n nicht
    lesen kann („planCallback“ in agent-tools.ts) und still durch den Standard-Rückruf ersetzt
    (#645)."""
    try:
        if re.fullmatch(r"[0-9]{4}-W[0-9]{2}", when):
            return date.fromisocalendar(int(when[:4]), int(when[6:]), 1).isocalendar()[:2]
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", when):
            return date.fromisoformat(when)
        if re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", when):
            t = datetime.fromisoformat(when)
            return t if t.tzinfo else t.replace(tzinfo=ZoneInfo("Europe/Berlin"))
    except ValueError:
        pass
    return None


@dataclass
class CallState:
    """Autoritativer Sitzungszustand (Code-seitig, nicht vom Modell)."""

    outcome_logged: bool = False
    outcome: str | None = None
    offer_ids: list[str] = field(default_factory=list)
    tool_failures: int = 0
    # #313: Gesprächsqualität – Überlappungen (Person beginnt, während die Agentin spricht)
    overlaps: int = 0
    agent_speaking: bool = False
    # #523: Bestätigungen als Zustand. Versand geht nur an confirmed_email (gesetzt von
    # confirm_email), die Rechnung nur nach save_billing_address in diesem Gespräch.
    confirmed_email: str | None = None
    billing_confirmed: bool = False
    # #592: der im Gespräch vereinbarte Rückruf (gesetzt von confirm_callback). outcome
    # 'callback_agreed' geht nur damit an n8n; sonst steht keine Einwilligung im Datensatz.
    confirmed_callback_iso: str | None = None
    mails_sent: int = 0
    # #639: Aktionen, die laufen oder ohne Bestätigung von n8n blieben; der Code sperrt sie
    unclear_actions: dict[tuple[str, ...], str] = field(default_factory=dict)
    # #639: Zusagen, die n8n schon gespeichert hat. Legt die Person danach auf, meldet der Code
    # sie als Ergebnis (main.fallback_outcome); sonst gingen sie verloren.
    second_call_booked: bool = False
    offer_sent: bool = False
    # #637: Person will einen Menschen sprechen; reported = n8n hat den Wunsch gespeichert
    human_requested: bool = False
    human_reported: bool = False
    payment_link_sent: bool = False
    # nur Inbound: geprüfte Kampagnen-ID nach der Zuordnung (Session Tag am Ende, #327)
    campaign_id: str | None = None
    # #460: erlaubter Rabatt je kanal_id aus dem JSON vor dem Anruf; fehlt der Kanal: keiner
    rabatte: dict[str, float] = field(default_factory=dict)
    # #360: Zustand des Hormon-Moduls, nur wenn eingeschaltet (Session Tags am Ende)
    hormones: HormoneState | None = None
    # #692: nur Web-Test – angenommene Aufrufe der simulierten Tools, für ``on_simulation_end``
    web_test_accepted: list[tuple[str, dict[str, Any]]] = field(default_factory=list)


class SalesAgent(Agent):
    def __init__(
        self,
        *,
        instructions: str,
        tools_client: ToolsClient,
        state: CallState,
        llm: Any = None,
        hormones: HormoneController | None = None,
    ) -> None:
        kwargs: dict[str, Any] = {}
        if llm is not None:
            kwargs["llm"] = llm
        # #360: Tool nur mit eingeschaltetem Hormon-Modul; sonst bleiben die Tools wie bisher
        extra_tools = [hormones.tool()] if hormones is not None else []
        super().__init__(
            instructions=instructions,
            tools=[
                *extra_tools,
                EndCallTool(
                    # Raum wird im Shutdown-Callback gelöscht (jede Exit-Route).
                    delete_room=False,
                    # GPT-Live spricht während des Tool-Calls; None beendet nach dem Turn.
                    end_instructions=None,
                    ignore_on_enter=True,
                    extra_description=(
                        "Nur nach log_call_outcome und nach der Verabschiedung aufrufen."
                    ),
                ),
            ],
            **kwargs,
        )
        self._client = tools_client
        self._state = state
        if hormones is not None:
            hormones.bind(self)
            state.hormones = hormones.state

    async def _call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        if not getattr(self._client, "lead_id", "x"):
            # Inbound: Verkaufs-Tools erst nach Zuordnung des Anrufers (ADR-0021)
            raise ToolError(
                "Der Anrufer ist noch keinem Lead zugeordnet. Erst Firma und Namen klären und "
                "den Anruf zuordnen oder einen neuen Lead anlegen lassen."
            )
        return await self._guarded(self._client.call, tool, args)

    def _mit_rabatt(self, value: Any) -> Any:
        """Tool-Ergebnis mit höchstens dem Rabatt aus dem JSON vor dem Anruf (#460)."""
        if isinstance(value, list):
            return [self._mit_rabatt(v) for v in value]
        if not isinstance(value, dict):
            return value
        out = {k: self._mit_rabatt(v) for k, v in value.items()}
        if "max_rabatt_prozent" in out:
            erlaubt = self._state.rabatte.get(out.get("kanal_id", ""), 0)
            out["max_rabatt_prozent"] = min(out["max_rabatt_prozent"] or 0, erlaubt)
        return out

    async def _guarded(
        self,
        call: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]],
        tool: str,
        args: dict[str, Any],
    ) -> dict[str, Any]:
        blocked = self._state.unclear_actions
        # gleiche Aktion auch bei anderer Adresse, Zeit oder Zusammenfassung; nur beim Angebot
        # machen andere Kanäle eine andere Aktion
        channels = sorted(args.get("kanal_ids") or []) if tool == "create_offer" else []
        action = (tool, str(args.get("followup_type")), str(args.get("offer_id")), *channels)
        if action in blocked:
            raise ToolError(blocked[action])
        if tool in ONCE_TOOLS:
            # vor dem Warten belegen: Zwei gleichzeitige Aufrufe hätten verschiedene Schlüssel
            blocked[action] = RUNNING_MESSAGE
        try:
            data = await call(tool, args)
            if data.get("status") == "sending":
                # Wiederholung, während der erste Lauf in n8n noch sendet: nicht bestätigt
                raise ToolsUnavailable("Versand läuft noch")
            blocked.pop(action, None)
            return data
        except ToolRejected as exc:
            blocked.pop(action, None)
            # fachliche Ablehnung: Fakt für das Modell, kein Absturz
            raise ToolError(f"abgelehnt ({exc.code}): {exc.message}") from exc
        except ToolsUnavailable as exc:
            self._state.tool_failures += 1
            logger.warning("tool unavailable", extra={"tool": tool})
            if not exc.unclear:
                blocked.pop(action, None)
                raise ToolError(UNAVAILABLE_MESSAGE) from exc
            raise ToolError(self._mark_unclear(action, args)) from exc
        except BaseException:
            # Abbruch oder unerwarteter Fehler: Der Request kann n8n erreicht haben, Sperre bleibt
            self._mark_unclear(action, args)
            raise

    def _mark_unclear(self, action: tuple[str, ...], args: dict[str, Any]) -> str:
        # email_confirmed setzt der Code bei jedem Mail-Tool, nicht bei create_inbound_lead
        mail = args.get("email_confirmed") is True
        message = UNCLEAR_MAIL_MESSAGE if mail else UNCLEAR_MESSAGE
        if action[0] in ONCE_TOOLS:
            message += NO_REPEAT
            self._state.unclear_actions[action] = message
            if mail:
                # wie bei duplicate: Der unklare Fall zählt zur Obergrenze
                self._state.mails_sent += 1
        return message

    def _mail_recipient(self, email: str) -> str:
        """Gibt die bestätigte Adresse zurück oder lehnt ab (#523). Der Empfänger kommt aus
        dem Zustand, nicht aus dem Tool-Argument."""
        confirmed = self._state.confirmed_email
        if not confirmed:
            raise ToolError(
                "E-Mail-Adresse ist nicht bestätigt – erst zurücklesen und bestätigen lassen, "
                "dann confirm_email aufrufen"
            )
        if _norm_email(email) != confirmed:
            raise ToolError(
                "Diese E-Mail-Adresse weicht von der bestätigten ab – die neue Adresse erst "
                "zurücklesen, bestätigen lassen und mit confirm_email festhalten"
            )
        if self._state.mails_sent >= MAX_MAILS_PER_CALL:
            raise ToolError(
                f"Obergrenze von {MAX_MAILS_PER_CALL} Mails in diesem Gespräch erreicht – "
                "keine weitere Mail. Sag das offen."
            )
        return confirmed

    def _callback_time(self, callback_iso: str | None) -> str:
        """Gibt die bestätigte Rückrufzeit zurück oder lehnt ab (#592). Die Zeit kommt aus
        dem Zustand, nicht aus dem Tool-Argument."""
        confirmed = self._state.confirmed_callback_iso
        if not confirmed:
            raise ToolError(
                "Rückruf ist nicht bestätigt – erst der Person die Zeit nennen, zustimmen lassen "
                "und confirm_callback aufrufen, dann das Ergebnis speichern"
            )
        given = _norm_callback(callback_iso)
        if given and _callback_key(given) != _callback_key(confirmed):
            raise ToolError(
                "Diese Rückrufzeit weicht von der bestätigten ab – die bestätigte Zeit verwenden "
                "oder die Person erneut bestätigen lassen und confirm_callback aufrufen"
            )
        return confirmed

    @function_tool
    async def confirm_email(
        self, context: RunContext, email: str, confirmed: bool
    ) -> dict[str, Any]:
        """Hält die E-Mail-Adresse fest, nachdem die Person sie bestätigt hat. Vor jedem
        Versand aufrufen; gesendet wird nur an diese Adresse. Bei einer Korrektur erneut
        aufrufen.

        Args:
            email: Die zurückgelesene E-Mail-Adresse.
            confirmed: Nur true, wenn die Adresse zurückgelesen und von der Person
                ausdrücklich bestätigt wurde.
        """
        if confirmed is not True:
            raise ToolError(
                "E-Mail-Adresse ist nicht bestätigt – erst zurücklesen und bestätigen lassen, "
                "dann mit confirmed=true festhalten"
            )
        address = _norm_email(email)
        if not _EMAIL_RE.match(address):
            raise ToolError("E-Mail-Adresse ist ungültig – noch einmal buchstabieren lassen")
        self._state.confirmed_email = address
        return {"email": address, "confirmed": True}

    @function_tool
    async def confirm_callback(
        self, context: RunContext, start_iso: str, confirmed: bool
    ) -> dict[str, Any]:
        """Hält den im Gespräch vereinbarten Rückruf fest, nachdem die Person zugestimmt hat.
        Vor log_call_outcome mit outcome='callback_agreed' aufrufen.

        Args:
            start_iso: Die vereinbarte Rückrufzeit in Europe/Berlin als ISO 8601
                (2026-12-09T14:30:00+01:00), nur Tag als 2026-12-09, nur Woche als 2026-W50.
            confirmed: Nur true, wenn die Person dem Rückruf ausdrücklich zugestimmt hat.
        """
        if confirmed is not True:
            raise ToolError(
                "Rückruf ist nicht bestätigt – erst der Person die Zeit nennen, zustimmen "
                "lassen und dann mit confirmed=true festhalten"
            )
        when = _norm_callback(start_iso)
        if not when:
            raise ToolError("Rückruf ohne Zeitangabe – erst eine Zeit vereinbaren, dann festhalten")
        if _callback_key(when) is None:
            raise ToolError(
                "Rückrufzeit ist kein gültiges ISO 8601 – vereinbarte Zeit, Tag oder Woche in der "
                "beschriebenen Form angeben, dann festhalten"
            )
        self._state.confirmed_callback_iso = when
        return {"start_iso": when, "confirmed": True}

    @function_tool
    async def kanaele_empfehlen(
        self,
        context: RunContext,
        branche: str,
        region: str,
        dringlichkeit: str = "mittel",
        budget: float | None = None,
        berufsfeld: Berufsfeld | None = None,
    ) -> dict[str, Any]:
        """Empfiehlt höchstens drei passende Kanäle aus dem Katalog mit Laufzeit, Preis
        (EUR netto), Pitch und Begründung. Vor jeder Empfehlung oder Preisnennung aufrufen,
        sobald der Bedarf klar ist. Preise nur aus diesem Ergebnis nennen.

        Args:
            branche: Branche oder Stellenart, z. B. "Pflege" oder "Bürokraft".
            region: Ort oder Region der Stelle, z. B. "Nürnberg".
            dringlichkeit: niedrig, mittel oder hoch.
            budget: Budget in EUR netto, nur wenn genannt.
            berufsfeld: Berufsfeld, zu dem die Stelle gehört. Weglassen, wenn unklar.
        """
        dringlichkeit = (dringlichkeit or "mittel").strip().lower()
        if dringlichkeit not in ("niedrig", "mittel", "hoch"):
            raise ToolError("dringlichkeit muss niedrig, mittel oder hoch sein")
        if budget is not None and budget <= 0:
            raise ToolError("budget muss positiv sein")
        args: dict[str, Any] = {
            "branche": branche,
            "region": region,
            "dringlichkeit": dringlichkeit,
        }
        if budget is not None:
            args["budget"] = budget
        if berufsfeld is not None:
            args["berufsfeld"] = berufsfeld
        return self._mit_rabatt(await self._call("kanaele_empfehlen", args))

    @function_tool
    async def kanal_suchen(
        self,
        context: RunContext,
        suchbegriff: str,
        berufsfeld: Berufsfeld | None = None,
        region: str | None = None,
    ) -> dict[str, Any]:
        """Sucht ein bestimmtes Portal oder Produkt im ganzen Katalog und sagt, ob es im
        Angebot ist; sonst mit einer Alternative. Nur aufrufen, wenn die Anweisungen den
        Katalog nennen und die Person einen Namen nennt oder fragt, was darin enthalten ist.
        Preise und Inhalte nur aus diesem Ergebnis nennen.

        Args:
            suchbegriff: Nur der Name, wie die Person ihn gesagt hat, ohne weitere Wörter.
            berufsfeld: Berufsfeld der Stelle für die Alternative, nur wenn bekannt.
            region: Ort oder Region der Stelle für die Alternative, nur wenn bekannt.
        """
        name = (suchbegriff or "").strip()
        if not 2 <= len(name) <= 80:
            raise ToolError("suchbegriff muss ein Name mit 2 bis 80 Zeichen sein")
        args: dict[str, Any] = {"suchbegriff": name}
        if berufsfeld is not None:
            args["berufsfeld"] = berufsfeld
        if region and region.strip():
            args["region"] = region.strip()
        return self._mit_rabatt(await self._call("kanal_suchen", args))

    @function_tool
    async def qualify_lead(
        self,
        context: RunContext,
        active_hiring: bool | None = None,
        roles_hiring_for: list[str] | None = None,
        number_of_roles: int | None = None,
        urgency: Level | None = None,
        timeline: str | None = None,
        current_channels: str | None = None,
        budget_signal: Literal["open", "approved", "unclear", "no_budget"] | None = None,
        interest_level: Level | None = None,
        decision_role: Literal["decision_maker", "influencer", "unknown"] | None = None,
        contact_name: str | None = None,
        contact_role: str | None = None,
    ) -> dict[str, Any]:
        """Speichert, was im Gespräch über Bedarf und Person gesagt wurde. Nur Felder angeben,
        die die Person genannt hat; nicht Genanntes weglassen (bleibt unverändert).

        Args:
            active_hiring: Sucht die Firma aktuell Personal?
            roles_hiring_for: Genannte offene Stellen.
            number_of_roles: Anzahl offener Stellen, falls genannt.
            urgency: Wie dringend die Besetzung ist.
            timeline: Zeitrahmen in den Worten der Person, z. B. "in zwei Wochen".
            current_channels: Bisher genutzte Kanäle/Portale.
            budget_signal: Budget-Aussage der Person.
            interest_level: Interesse an zusätzlicher Reichweite.
            decision_role: Entscheidet die Person selbst?
            contact_name: Name der Person, falls korrigiert oder neu.
            contact_role: Funktion der Person.
        """
        return await self._call(
            "qualify_lead",
            {
                "active_hiring": active_hiring,
                "roles_hiring_for": roles_hiring_for,
                "number_of_roles": number_of_roles,
                "urgency": urgency,
                "timeline": timeline,
                "current_channels": current_channels,
                "budget_signal": budget_signal,
                "interest_level": interest_level,
                "decision_role": decision_role,
                "contact_name": contact_name,
                "contact_role": contact_role,
            },
        )

    @function_tool
    async def create_offer(
        self,
        context: RunContext,
        kanal_ids: list[str],
        discount_percent: float = 0,
        discount_reason: str | None = None,
    ) -> dict[str, Any]:
        """Erstellt ein Angebot, dem die Person zugestimmt hat: ein bis drei Kanäle
        aus kanaele_empfehlen oder kanal_suchen. Liefert offer_id, Endpreis und
        Gültigkeit. Der Endpreis wird vom System berechnet.

        Args:
            kanal_ids: Ein bis drei kanal_id aus kanaele_empfehlen oder kanal_suchen.
            discount_percent: Rabatt in Prozent, nur wenn im Gespräch angeboten; sonst 0.
            discount_reason: Pflicht bei Rabatt, z. B. "Entscheidung diese Woche".
        """
        if not 1 <= len(kanal_ids or []) <= 3 or len(set(kanal_ids)) != len(kanal_ids):
            raise ToolError("kanal_ids: ein bis drei verschiedene Kanäle")
        if discount_percent < 0:
            raise ToolError("discount_percent darf nicht negativ sein")
        if discount_percent > 0 and not discount_reason:
            raise ToolError("Bei Rabatt ist discount_reason Pflicht")
        erlaubt = min(self._state.rabatte.get(k, 0) for k in kanal_ids)
        if discount_percent > erlaubt:
            # gleiche Texte wie n8n, das den Rabatt danach noch einmal prüft
            raise ToolError(
                f"abgelehnt (discount_too_high): Rabatt über {erlaubt} % ist nicht freigegeben"
                if erlaubt
                else "abgelehnt (discount_not_allowed): Auf diese Auswahl gibt es keinen Rabatt"
            )
        data = await self._call(
            "create_offer",
            {
                "kanal_ids": list(kanal_ids),
                "discount_percent": discount_percent,
                "discount_reason": discount_reason,
            },
        )
        offer_id = data.get("offer_id")
        if isinstance(offer_id, str):
            self._state.offer_ids.append(offer_id)
        return data

    @function_tool
    async def send_followup(
        self,
        context: RunContext,
        email: str,
        followup_type: Literal["offer", "recap", "material"],
        offer_id: str | None = None,
        summary: str | None = None,
        agreed_next_contact: str | None = None,
        kanal_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Sendet eine Mail an die im Gespräch bestätigte Adresse.

        Args:
            email: Von der Person bestätigte E-Mail-Adresse, vorher mit confirm_email festgehalten.
            followup_type: 'offer' (Angebot, braucht offer_id), 'recap' (Zusammenfassung)
                oder 'material' (Unterlagen).
            offer_id: Aus create_offer, nur bei 'offer'.
            summary: Kurze Zusammenfassung des Gesprächs für 'recap'.
            agreed_next_contact: Vereinbarter nächster Kontakt in Worten der Person.
            kanal_ids: Pflicht bei 'material': ein bis drei kanal_id der im Gespräch
                empfohlenen Kanäle, aus kanaele_empfehlen oder kanal_suchen.
        """
        if followup_type == "offer" and not offer_id:
            raise ToolError("Für ein Angebot zuerst create_offer aufrufen (offer_id fehlt)")
        ids = kanal_ids or []
        if followup_type == "material" and not (1 <= len(ids) <= 3 and len(set(ids)) == len(ids)):
            raise ToolError(
                "Für Unterlagen kanal_ids angeben: ein bis drei verschiedene empfohlene Kanäle. "
                "Ist noch nichts empfohlen, zuerst kanaele_empfehlen aufrufen"
            )
        recipient = self._mail_recipient(email)
        args: dict[str, Any] = {
            "email": recipient,
            # vom Code gesetzt, nicht vom Modell (#523); n8n lehnt ohne ab
            "email_confirmed": True,
            "followup_type": followup_type,
            "offer_id": offer_id,
            "summary": summary,
            "agreed_next_contact": agreed_next_contact,
        }
        if followup_type == "material":
            args["kanal_ids"] = list(ids)
        data = await self._call("send_followup", args)
        self._state.mails_sent += 1
        if followup_type == "offer":
            self._state.offer_sent = True
        return data

    @function_tool
    async def schedule_second_call(
        self,
        context: RunContext,
        start_iso: str,
        topic: str,
        email: str | None = None,
    ) -> dict[str, Any]:
        """Trägt einen mit der Person vereinbarten Zweittermin ein.

        Args:
            start_iso: Beginn in Europe/Berlin, ISO 8601, z. B. 2026-12-01T10:30:00+01:00.
            email: Bestätigte E-Mail für die Terminbestätigung, falls gewünscht; vorher mit
                confirm_email festgehalten.
            topic: Pflicht. Worum es im Zweittermin geht und wo das Erstgespräch stand.
        """
        args: dict[str, Any] = {"start_iso": start_iso, "topic": topic}
        if email and email.strip():
            args["email"] = self._mail_recipient(email)
            args["email_confirmed"] = True
        data = await self._call("schedule_second_call", args)
        self._state.second_call_booked = True
        # Gezählt wird, solange n8n nicht ausdrücklich „nicht gesendet“ meldet. Fehlt die Angabe
        # (Wiederholung mit demselben Idempotency-Key: Antwort mit duplicate, ohne
        # confirmation_mail), ist offen, ob der erste Lauf die Mail verschickt hat. Die Obergrenze
        # ist eine Sicherung, also zählt der unklare Fall mit: lieber eine Mail zu wenig erlaubt.
        if "email" in args and data.get("confirmation_mail", "sent") == "sent":
            self._state.mails_sent += 1
        return data

    @function_tool
    async def save_billing_address(
        self,
        context: RunContext,
        company_name: str,
        street: str,
        postal_code: str,
        city: str,
        confirmed: bool,
    ) -> dict[str, Any]:
        """Speichert die Rechnungsanschrift, nachdem die Person sie bestätigt hat. Vor
        send_payment_link aufrufen.

        Args:
            company_name: Vollständiger Firmenname mit Rechtsform, wie er auf der Rechnung
                stehen soll.
            street: Straße und Hausnummer.
            postal_code: Postleitzahl, fünf Ziffern.
            city: Ort.
            confirmed: Nur true, wenn die Anschrift vorgelesen und von der Person bestätigt
                wurde.
        """
        if confirmed is not True:
            raise ToolError(
                "Anschrift ist nicht bestätigt – erst vorlesen und bestätigen lassen, "
                "dann mit confirmed=true speichern"
            )
        data = await self._call(
            "save_billing_address",
            {
                "company_name": company_name,
                "street": street,
                "postal_code": postal_code,
                "city": city,
                "confirmed": True,
            },
        )
        # erst nach bestätigtem Schreiben: Voraussetzung für send_payment_link (#523)
        self._state.billing_confirmed = True
        return data

    @function_tool
    async def send_payment_link(
        self, context: RunContext, offer_id: str, email: str, purchase_confirmed: bool
    ) -> dict[str, Any]:
        """Sendet die Rechnung mit Bezahllink per Mail zu einem Angebot nach ausdrücklicher
        Kaufzusage.

        Args:
            offer_id: Aus create_offer in diesem Gespräch.
            email: Von der Person bestätigte E-Mail-Adresse, vorher mit confirm_email festgehalten.
            purchase_confirmed: Nur true, wenn die Person den Kauf dieses Angebots ausdrücklich
                zugesagt hat.
        """
        if offer_id not in self._state.offer_ids:
            raise ToolError("Unbekannte offer_id – zuerst create_offer in diesem Gespräch")
        if purchase_confirmed is not True:
            raise ToolError(
                "Keine ausdrückliche Kaufzusage – erst fragen, ob die Person das Angebot "
                "verbindlich bestellen will, dann mit purchase_confirmed=true senden"
            )
        if not self._state.billing_confirmed:
            raise ToolError(
                "Rechnungsanschrift ist in diesem Gespräch nicht bestätigt – erst zurücklesen, "
                "bestätigen lassen und mit save_billing_address speichern"
            )
        recipient = self._mail_recipient(email)
        data = await self._call(
            "send_payment_link",
            {
                "offer_id": offer_id,
                "email": recipient,
                # beide vom Code gesetzt, nachdem der Zustand geprüft ist (#523)
                "email_confirmed": True,
                "purchase_confirmed": True,
            },
        )
        self._state.mails_sent += 1
        self._state.payment_link_sent = True
        return data

    @function_tool
    async def log_call_outcome(
        self,
        context: RunContext,
        outcome: Outcome,
        summary: str,
        next_step: str | None = None,
        objection_type: Objection = "none",
        interest_level: Level | None = None,
        callback_iso: str | None = None,
        confidence: Level = "medium",
        human_requested: bool = False,
        open_questions: list[str] | None = None,
    ) -> dict[str, Any]:
        """Speichert das Gesprächsergebnis. Genau einmal am Ende, vor end_call.

        Args:
            outcome: Ergebnis des Gesprächs.
            summary: 1-3 Sätze, was besprochen wurde.
            next_step: Vereinbarter nächster Schritt.
            objection_type: Hauptsächlicher Einwand.
            interest_level: Interesse am Ende des Gesprächs.
            callback_iso: Vereinbarter Rückruf in Europe/Berlin, falls vereinbart. Genaue Zeit
                als ISO 8601 (2026-12-09T14:30:00+01:00), nur Tag als 2026-12-09, nur Woche
                als 2026-W50. Ohne konkrete Angabe weglassen. Bei outcome='callback_agreed'
                vorher mit confirm_callback festgehalten.
            confidence: Wie sicher die Einschätzung ist.
            human_requested: true, wenn die Person mit einem Menschen sprechen will.
            open_questions: Fragen der Person, die du nicht beantworten konntest, je ein kurzer
                Satz ohne Namen, Telefonnummern oder Links. E-Mail-Adressen dürfen genannt werden.
                Weglassen, wenn keine.
        """
        if human_requested:
            # vor dem Speichern merken: Scheitert es, meldet der Code den Wunsch am Ende (#637)
            self._state.human_requested = True
        human = self._state.human_requested and outcome != "dnc_requested"
        if outcome == "callback_agreed" and not (human and not self._state.confirmed_callback_iso):
            # #592: „Rückruf vereinbart“ nur mit im Gespräch bestätigter Zeit, sonst keine
            # falsche Einwilligung im Datensatz. Die Zeit kommt aus dem Zustand, nicht vom Modell.
            callback_iso = self._callback_time(callback_iso)
        elif human:
            callback_iso = None  # ein Kollege ruft zurück, nicht die Agentin
        questions = clean_open_questions(open_questions)
        data = await self._call(
            "log_call_outcome",
            {
                "outcome": outcome,
                "summary": summary,
                "next_step": next_step,
                "objection_type": objection_type,
                "interest_level": interest_level,
                "callback_iso": callback_iso,
                "confidence": confidence,
                **({"human_requested": True} if human else {}),
                **({"open_questions": questions} if questions else {}),
            },
        )
        # erst nach bestätigtem Schreiben als erledigt markieren
        self._state.outcome_logged = True
        kept = data.get("outcome")
        if kept and kept != outcome:
            # n8n behält das erste Ergebnis (nur dnc_requested geht vor)
            self._state.outcome = kept
            self._state.human_reported = bool(data.get("human_requested"))
            wish = " Der Wunsch nach einem Menschen ist gespeichert."
            raise ToolError(
                f"Nicht gespeichert: Für diesen Anruf gilt schon das Ergebnis {kept}. "
                f"{outcome} wurde nicht übernommen. Sage nichts zu, was davon abhängt."
                + (wish if self._state.human_reported else "")
            )
        self._state.outcome = outcome
        self._state.human_reported = human
        return data
