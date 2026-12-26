"""Entrypoint: ein Outbound-Anruf pro Job.

Ablauf (nach docs.livekit.io/telephony/making-calls/outbound-calls/ und dem SDK-Beispiel
examples/telephony/amd.py, livekit/agents@e95d482):
n8n-Dispatch mit Metadaten -> Metadaten prüfen -> Session starten -> AMD aktiv ->
SIP-Teilnehmer anrufen (wait_until_answered) -> AMD-Ergebnis -> Gespräch -> Ende.

Der Code besitzt Zustand und Effekte (Ergebnis-Fallback, Auflegen, Zeitlimit);
das Modell führt nur das Gespräch.
"""

from __future__ import annotations

import asyncio
import logging
import re
import secrets
import time
from dataclasses import replace
from typing import Any

from dotenv import load_dotenv
from livekit import api, rtc
from livekit.agents import (
    AMD,
    AgentServer,
    AgentSession,
    AMDCategory,
    CloseEvent,
    CloseReason,
    JobContext,
    JobExecutorType,
    cli,
    room_io,
)
from opentelemetry.sdk.trace import TracerProvider

from .auto_hangup import AutoHangup
from .call_context import CallContext, MetadataError, call_seconds, hormones_flag, parse_metadata
from .call_quality import note_agent_state, note_user_state
from .campaign import call_labels
from .config import DEFAULT_BACKEND_MODEL, Settings, load_settings
from .dnc_guard import DNC_FALLBACK_REASON, detects_dnc
from .dnc_marker import DncMarker
from .error_report import ErrorCollector
from .hormones import HormoneController
from .human_guard import detects_human_request
from .inbound import InboundAgent, InboundState, match_to_context
from .models import build_llm, build_vad
from .n8n_client import InboundClient, ToolRejected, ToolsClient, ToolsUnavailable
from .prompts import backend_instructions, combined_instructions, voice_instructions
from .sales_agent import CallState, SalesAgent
from .session_tags import on_session_end, tag_session_start
from .telemetry import setup_langfuse
from .transcript import TranscriptRecorder, store_transcript
from .web_test import FakeInboundClient, FakeToolsClient, default_metadata, on_simulation_end

logger = logging.getLogger("stepsales")

CALLEE_IDENTITY = "callee"
WRAP_UP_GRACE_S = 90.0
WEB_TEST_JOIN_TIMEOUT_S = 120.0
# Anstoß, wenn der Agent zuerst sprechen muss. GPT-Live hat einen knappen Anstoß wie
# „Eröffne das Gespräch“ als Aufgabe angekündigt („Einen Moment, ich starte kurz“) und dabei die
# KI-Offenlegung ausgelassen (Simulation #28). Daher: genau sagen, was der erste Satz enthält.
OPENING_NUDGE = (
    "{situation} Sprich jetzt sofort deinen ersten Satz, wie unter Gesprächsbeginn beschrieben: "
    "deinen Namen, StepSales, dass du eine KI-Assistentin bist, und die Frage, ob du mit der "
    "richtigen Person sprichst. Nichts ankündigen, nichts delegieren, nicht warten."
)


# Eingehender Anruf: Agent spricht zuerst (kein „Hallo?“ des Anrufers abwarten)
INBOUND_NUDGE = (
    "Ein Anrufer ist verbunden. Sprich jetzt sofort deinen ersten Satz, wie unter "
    "Gesprächsbeginn beschrieben: Marke, deinen Namen, dass du eine KI-Assistentin bist, und die "
    "Frage, was du für die Person tun kannst. Nichts ankündigen, nichts delegieren."
)
INBOUND_JOIN_TIMEOUT_S = 30.0
# #669: So lange darf ein Anrufer ab dem Verbinden nichts hören (Zuordnung und Start der Session
# zählen mit), bevor sein Auflegen als „Agentin stumm“ gilt. Annahme, nicht gemessen.
SILENT_AGENT_AFTER_S = 8.0
# „Alert“ in n8n sucht diesen Anfang in Anrufe.Zusammenfassung (alert.ts, test_n8n_alert.py)
SILENT_AGENT_SUMMARY = "Agentin blieb stumm"
SILENT_AFTER_ANSWER = "Die Person hat abgenommen, sagt aber nichts."
CONNECTED_IN_BROWSER = "Die Person ist verbunden."
_ROOM_SAFE = re.compile(r"[^A-Za-z0-9_-]")
_DIGITS = re.compile(r"[+\d]")


def web_test_hormones(call: CallContext, settings: Settings) -> CallContext:
    """Web-Test: STEPSALES_WEB_TEST_HORMONES entscheidet allein, wie im Inbound (#360)."""
    if not settings.web_test:
        return call
    return replace(call, hormones_enabled=settings.web_test_hormones)


def joined_by_phone(participant: Any) -> bool:
    """Web-Test über ein Telefon (`lk sip participant create`) statt über den Browser (#495)."""
    return getattr(participant, "kind", None) == rtc.ParticipantKind.PARTICIPANT_KIND_SIP


def inbound_call_id(room_name: str) -> str:
    """Call-ID für n8n (Vertrag: ^[A-Za-z0-9_-]{1,100}$).

    #521 (M24): Die Dispatch-Regel benennt den Raum nach der Anrufernummer. Die Call-ID landet in
    Anrufe, Angeboten, Follow-ups, Terminen, Rechnungsvermerk und Transkript-Schlüssel; die
    Löschfrist erreicht sie dort nicht. Deshalb ohne jede Ziffer (auch formatierte Nummern wie
    0151-234-5678, Graphify PR #538), dafür mit einem Zufallsteil, damit zwei Anrufe derselben
    Nummer nicht zusammenfallen.
    """
    base = _ROOM_SAFE.sub("-", _DIGITS.sub("", room_name))
    base = re.sub(r"[-_]{2,}", "-", base).strip("-_")[:60].strip("-_") or "inbound"
    return f"{base}-{secrets.token_hex(6)}"


def inbound_situation(data: dict[str, Any]) -> str:
    if data.get("identified"):
        return "identified"
    return "candidates" if data.get("matches") else "unknown"


def inbound_allowed(settings: Settings, caller_number: str) -> bool:
    """Bis zum Pilot nur Testnummern (wie STEPSALES_TEST_CALLS_ONLY im Outbound)."""
    if settings.web_test or not settings.test_calls_only:
        return True
    return caller_number in settings.inbound_test_numbers


def transcript_client(settings: Settings, call_id: str) -> InboundClient | None:
    """#483: Client für den Transkript-Webhook; None, solange keine Adresse gesetzt ist."""
    if settings.web_test or not settings.transcript_webhook_url:
        return None
    return InboundClient(
        url=settings.transcript_webhook_url,
        secret=settings.tools_webhook_secret,
        call_id=call_id,
        # eine Sendung ohne Wiederholung: das Ende des Jobs soll nicht lange warten
        timeout_s=min(settings.tools_timeout_s, 6.0),
        retries=0,
        agent=settings.label,
    )


async def _close_quietly(*clients: Any) -> None:
    """Schließt Clients am Ende des Jobs. Ein Fehler dabei darf weder das Auflegen noch das
    Ablegen des Transkripts verhindern (Graphify, PR #485)."""
    for client in clients:
        try:
            await client.aclose()
        except Exception:  # noqa: BLE001
            logger.exception("client did not close cleanly")


def inbound_is_test(settings: Settings, caller_number: str) -> bool:
    """#483: Inbound kennt kein Testkennzeichen am Auftrag. Als Testgespräch gilt nur ein Anruf
    von einer eingetragenen Testnummer; alles andere bleibt beim Agent, solange nur
    Testgespräche abgelegt werden. Ob abgelegt wird, entscheidet n8n an Anrufe.Testdaten."""
    return bool(caller_number) and caller_number in settings.inbound_test_numbers


async def _store_and_close(
    client: InboundClient | None, recorder: TranscriptRecorder, *, test: bool, test_only: bool
) -> None:
    """Nach dem Auflegen: Transkript schicken, Client schließen. Wirft nie."""
    try:
        await store_transcript(client, recorder, test=test, test_only=test_only)
    except Exception:  # noqa: BLE001 - letzter Schritt des Jobs, nichts darf hier herausfallen
        logger.exception("transcript not stored")
    finally:
        if client is not None:
            try:
                await client.aclose()
            except Exception:  # noqa: BLE001
                logger.exception("transcript client did not close cleanly")


def _sip_outcome(exc: api.SipCallError) -> str:
    code = getattr(exc, "sip_status_code", None)
    if code in (486, 603):
        return "busy_or_rejected"
    if code in (408, 480):
        return "no_answer"
    return "failed"


def _technical_from_sip(exc: api.SipCallError) -> tuple[str, str]:
    """Besetzt/abgelehnt ist kein technischer Fehler: als no_answer speichern (neuer Versuch)."""
    sip_outcome = _sip_outcome(exc)
    outcome = "failed" if sip_outcome == "failed" else "no_answer"
    return outcome, f"SIP {exc.sip_status_code} {exc.sip_status} ({sip_outcome})"


def on_conversation_item(item: Any, technical: dict[str, str]) -> None:
    """Sperrwunsch (DNC) und Wunsch nach einem Menschen (#637) merken, falls das Modell ihn
    nicht speichert."""
    role = getattr(item, "role", None)
    text = item.text_content if hasattr(item, "text_content") else None
    if detects_human_request(role, text):
        technical["human_requested"] = "true"
    if role != "user":
        return
    if detects_dnc(text) and not technical.get("dnc_detected"):
        # eigener Schlüssel: spätere technical.update (Zeitlimit o. Ä.) überschreiben ihn nicht
        logger.info("dnc request detected in user speech")
        technical["dnc_detected"] = "true"


def on_session_close(ev: Any, technical: dict[str, str]) -> None:
    """#639: Merken, dass die Person aufgelegt hat. Das ist kein technischer Fehler.

    Ausnahme: Die Agentin war dran (``reply_due``) und blieb stumm. Dann bleibt es ``failed``,
    damit der Fehler-Stopp des Dispatchers (#520) einen stummen Agenten weiter erkennt."""
    silent = technical.get("reply_due") and not technical.get("agent_spoke")
    if getattr(ev, "reason", None) == CloseReason.PARTICIPANT_DISCONNECTED and not silent:
        technical["hung_up"] = "true"


def fallback_outcome(technical: dict[str, str], state: CallState) -> tuple[str, str]:
    """Ergebnis, wenn das Modell keins gespeichert hat: Sperrwunsch, dann Zusagen, dann Technik."""
    if technical.get("human_requested"):
        state.human_requested = True  # geht unten in _report_technical_outcome mit (#637)
    if technical.get("dnc_detected"):
        return "dnc_requested", DNC_FALLBACK_REASON
    note = "Gespräch ohne gespeichertes Ergebnis beendet, vom Code ergänzt: "
    if state.second_call_booked:
        return "second_appointment_booked", note + "Zweittermin eingetragen"
    if state.confirmed_callback_iso:
        return "callback_agreed", note + "Rückruf vereinbart"
    if state.payment_link_sent:
        return "closed", note + "Kauf zugesagt, Rechnung gesendet"
    if state.offer_sent:
        return "offer_promised", note + "Angebot gesendet"
    if state.human_requested:
        return "callback_agreed", note + "Person möchte einen Menschen sprechen"
    if technical.get("hung_up") and technical["outcome"] == "failed":
        # wie besetzt/abgelehnt: neuer Versuch nach ADR-0016 (Entscheidung Denis, 2026-12-22)
        reason = "Person hat aufgelegt, kein Ergebnis gespeichert"
        if technical.get("silent_agent"):
            # #669: nur ein Hinweis für „Alert“; das Ergebnis und damit der Lead bleiben gleich
            reason = f"{SILENT_AGENT_SUMMARY}. {reason}"
        return "no_answer", reason
    return technical["outcome"], technical["reason"]


async def _report_technical_outcome(
    client: ToolsClient | FakeToolsClient, state: CallState, outcome: str, reason: str
) -> None:
    """Fallback, wenn das Modell kein Ergebnis gespeichert hat. Code-seitig garantiert.

    #516: Ein erkannter Sperrwunsch geht immer raus, auch wenn das Modell vorher ein anderes
    Ergebnis gespeichert hat (z. B. Rückruf); n8n stuft das Ergebnis dann auf dnc_requested hoch.
    """
    upgrade_to_dnc = outcome == "dnc_requested" and state.outcome != "dnc_requested"
    # #637: Der Wunsch nach einem Menschen geht auch nach einem gespeicherten Ergebnis noch raus.
    # Ein Sperrwunsch geht vor.
    human = state.human_requested and "dnc_requested" not in (outcome, state.outcome)
    human_open = human and not state.human_reported
    if state.outcome_logged and not upgrade_to_dnc and not human_open:
        return
    if not getattr(client, "lead_id", "x"):
        # Inbound ohne Zuordnung: kein Lead, an dem ein Ergebnis hängen könnte
        logger.info("no lead linked – technical outcome skipped")
        return
    args: dict[str, Any] = {
        "outcome": outcome,
        "summary": reason,
        "technical": True,
        "objection_type": "none",
        "confidence": "low",
    }
    if outcome == "callback_agreed":
        args["callback_iso"] = state.confirmed_callback_iso
    if human:
        args["human_requested"] = True
    try:
        await client.call("log_call_outcome", args)
        state.human_reported = human
        if not state.outcome_logged or upgrade_to_dnc:
            state.outcome = outcome
        state.outcome_logged = True
    except (ToolRejected, ToolsUnavailable):
        # n8n-Ergebnisabgleich findet Anrufe ohne Ergebnis und setzt sie auf Prüfung. Einen
        # Sperrwunsch über einem älteren Ergebnis sieht er nicht: dafür das Merkmal (#532).
        logger.exception("could not report technical outcome")


async def _report_refusal(settings: Settings, call: CallContext, reason: str) -> None:
    """#520 (M8): Ein Wächter lehnt einen gültigen Auftrag ab. Als technischer Fehlschlag melden,
    damit der Dispatcher drei Fehlschläge in Folge erkennt und das Wählen stoppt. Ohne Meldung
    sperrte der Ergebnisabgleich nur den Lead, und jeder weitere Lauf wählte den nächsten."""
    if settings.web_test:
        return
    client = ToolsClient(
        url=settings.tools_webhook_url,
        secret=settings.tools_webhook_secret,
        call_id=call.call_id,
        lead_id=call.lead_id,
        agent=settings.label,
        timeout_s=settings.tools_timeout_s,
    )
    try:
        await _report_technical_outcome(client, CallState(), "failed", reason)
    except Exception:  # noqa: BLE001 - Meldung ist best effort, das Beenden des Jobs muss folgen
        logger.exception("refusal not reported")
    finally:
        await _close_quietly(client)


async def entrypoint(ctx: JobContext) -> None:
    """Modulebene statt Closure: der Job-Prozess (forkserver) muss den Entrypoint per
    Name importieren können; eine lokale Funktion ist nicht picklebar (Startfehler in
    LiveKit Cloud). Settings kommen im Job-Prozess erneut aus der Umgebung."""
    settings = load_settings()
    if settings.is_inbound:
        await _run_inbound(ctx, settings)
    else:
        await _run_call(ctx, settings)


def build_server(settings: Settings) -> AgentServer:
    # #578: das wirksame Modell beim Start zeigen. Das Backend-Modell entscheidet bei GPT-Live
    # über Reasoning und Tool-Aufrufe; es kommt aus dem Secret oder aus DEFAULT_BACKEND_MODEL.
    logger.info(
        "agent config",
        extra={
            "agent": settings.label,
            "variant": settings.variant,
            "model": settings.model,
            "voice": settings.voice,
            "backend": settings.gptlive_backend if settings.is_gptlive else None,
            "backend_model": settings.backend_model if settings.is_gptlive else None,
        },
    )
    if settings.is_gptlive and settings.backend_model != DEFAULT_BACKEND_MODEL:
        # sichtbar machen, dass hier bewusst vom Code-Stand abgewichen wird
        logger.warning(
            "backend model deviates from the code default",
            extra={"backend_model": settings.backend_model, "default": DEFAULT_BACKEND_MODEL},
        )
    # Ein Prozess je Gespräch: ErrorCollector (#697) hängt am Root-Logger des Prozesses.
    server = AgentServer(job_executor_type=JobExecutorType.PROCESS)
    # on_session_end läuft vor dem Hochladen des Session-Berichts (Tags am Ende, #327)
    server.rtc_session(
        agent_name=settings.agent_name,
        on_session_end=on_session_end,
        on_simulation_end=on_simulation_end,
    )(entrypoint)
    return server


def _start_tracing(
    ctx: JobContext, settings: Settings, call: CallContext, *, test: bool
) -> TracerProvider | None:
    """Langfuse für dieses Gespräch einschalten (#14, ADR-0008), None = nicht eingerichtet."""
    if not settings.langfuse_enabled:
        return None
    metadata: dict[str, Any] = {
        "langfuse.session.id": ctx.room.name,
        "stepsales.agent": settings.label,
        "stepsales.model": settings.model,
        "stepsales.lead_id": call.lead_id,
        "stepsales.call_type": call.call_type,
        "stepsales.test": test,
        "stepsales.web_test": settings.web_test,
    }
    if settings.backend_model:
        # #578: welches Backend-Modell das Reasoning und die Tool-Aufrufe gemacht hat
        metadata["stepsales.backend_model"] = settings.backend_model
    return setup_langfuse(metadata)


async def _run_call(ctx: JobContext, settings: Settings) -> None:
    ctx.log_context_fields = {"room": ctx.room.name, "agent": settings.label}

    raw_metadata = ctx.job.metadata
    if settings.web_test and not raw_metadata:
        sim = ctx.simulation_context()
        raw_metadata = default_metadata(
            ctx.room.name,
            hormones=settings.web_test_hormones,
            scenario=sim.userdata() if sim else None,
        )
    try:
        call: CallContext = parse_metadata(raw_metadata, room_name=ctx.room.name)
        call = web_test_hormones(call, settings)
    except MetadataError as exc:
        # ohne gültigen Auftrag wird nie gewählt
        logger.error("invalid dispatch metadata: %s", exc)
        ctx.shutdown("invalid metadata")
        return
    strategie, leitfaden_version = call_labels(call.campaign) if call.campaign else ("", "")
    logger.info(
        "call campaign",
        extra={
            "campaign_id": call.campaign.id if call.campaign else None,
            "strategie": strategie,
            "leitfaden_version": leitfaden_version,
            "strategy_id": call.strategy_id,
            "prompt_version": call.prompt_version,
        },
    )
    for warning in call.context_warnings:
        logger.warning("lead context: %s", warning)
    if (settings.test_calls_only or settings.web_test) and not call.test:
        logger.error("Nur Testanrufe erlaubt, Auftrag ist kein Testanruf – kein Anruf")
        await _report_refusal(settings, call, "Agent nimmt nur Testanrufe an – kein Anruf")
        ctx.shutdown("test calls only")
        return
    if settings.web_test and settings.sip_outbound_trunk_id:
        # load_settings verhindert das schon; zweite Sicherung, falls Settings anders entstehen
        logger.error("Web-Test mit SIP-Trunk – abgebrochen")
        ctx.shutdown("web test with trunk")
        return
    if not settings.web_test and not settings.sip_outbound_trunk_id:
        logger.error("LIVEKIT_SIP_OUTBOUND_TRUNK_ID fehlt – kein Anruf")
        await _report_refusal(settings, call, "Agent ohne SIP-Trunk – kein Anruf")
        ctx.shutdown("missing trunk")
        return

    tracer = _start_tracing(ctx, settings, call, test=call.test)

    state = CallState(rabatte=call.campaign.rabatte if call.campaign else {})
    client: ToolsClient | FakeToolsClient
    if settings.web_test:
        client = FakeToolsClient(call_id=call.call_id, timezone=settings.timezone)
        state.web_test_accepted = client.accepted
    else:
        client = ToolsClient(
            url=settings.tools_webhook_url,
            secret=settings.tools_webhook_secret,
            call_id=call.call_id,
            lead_id=call.lead_id,
            agent=settings.label,
            timeout_s=settings.tools_timeout_s,
        )
    # #313: Client mitgeben, damit on_session_end die Kennzahlen vor dem Schließen senden kann.
    tag_session_start(ctx, settings, call, state, client=client)
    technical = {"outcome": "failed", "reason": "Gespräch ohne gespeichertes Ergebnis beendet"}
    watchdog: asyncio.Task[None] | None = None
    hangup = AutoHangup(state, lambda: ctx.shutdown("auto hangup after outcome"))
    recorder = TranscriptRecorder()
    errors = ErrorCollector()
    transcripts = transcript_client(settings, call.call_id)
    marker = DncMarker(ctx, client, call_id=call.call_id, enabled=not settings.web_test)

    async def on_shutdown() -> None:
        if watchdog is not None:
            watchdog.cancel()
        hangup.cancel()
        # #532: Merkmal am Raum parallel zur Meldung, damit n8n ein gescheitertes Hochstufen sieht
        await asyncio.gather(
            marker.ensure(technical),
            _report_technical_outcome(client, state, *fallback_outcome(technical, state)),
        )
        if tracer is not None:
            tracer.force_flush()
        # jede Exit-Route legt auf (auch Mailbox/Abbruch)
        try:
            await ctx.delete_room()
        except Exception:  # noqa: BLE001 - Raum kann schon weg sein
            logger.debug("delete_room failed", exc_info=True)
        # #483: erst nach dem Auflegen, damit niemand in der Leitung wartet
        await _store_and_close(
            transcripts, recorder, test=call.test, test_only=settings.transcript_test_only
        )
        # #697: erst jetzt, damit auch Fehler aus den Schritten davor in der Meldung stehen
        await errors.report(client, test=call.test)
        await _close_quietly(client)

    ctx.add_shutdown_callback(on_shutdown)

    if settings.is_gptlive:
        instructions = voice_instructions(call, settings)
    else:
        instructions = combined_instructions(call, settings)

    backend = backend_instructions(settings, hormones=call.hormones_enabled)
    session_kwargs = {"llm": build_llm(settings, backend), "userdata": state}
    vad = build_vad(settings)
    if vad is not None:
        session_kwargs["vad"] = vad
    session: AgentSession = AgentSession(**session_kwargs)
    recorder.attach(session)

    @session.on("close")
    def _on_close(ev: object) -> None:
        on_session_close(ev, technical)
        ctx.shutdown("session closed")

    @session.on("agent_state_changed")
    def _on_agent_state(ev: Any) -> None:
        note_agent_state(state, ev.new_state)  # #313: Überlappungen zählen
        if ev.new_state == "speaking":
            technical["agent_spoke"] = "true"
        hangup.on_agent_state(ev.new_state)

    @session.on("user_state_changed")
    def _on_user_state(ev: Any) -> None:
        note_user_state(state, ev.new_state, getattr(ev, "old_state", None))
        hangup.on_user_state(ev.new_state)

    @session.on("conversation_item_added")
    def _on_item(ev: Any) -> None:
        on_conversation_item(ev.item, technical)
        marker.schedule(technical)

    agent = SalesAgent(
        instructions=instructions,
        tools_client=client,  # type: ignore[arg-type]
        state=state,
        hormones=HormoneController() if call.hormones_enabled else None,
    )
    await session.start(
        agent=agent,
        room=ctx.room,
        # Web-Test (Agent Console im LiveKit-Dashboard): Identität des Browsers ist beliebig,
        # die Session hängt sich an den ersten Teilnehmer
        room_options=room_io.RoomOptions(
            participant_identity=None if settings.web_test else CALLEE_IDENTITY
        ),
        # #505: Aufzeichnung ausdrücklich, nicht über die Projekt-Einstellung (ADR-0037).
        record=settings.record,
    )

    if settings.web_test:
        # Web-Test: kein Wählen. Der Teilnehmer kommt aus dem Browser oder über ein Telefon.
        try:
            participant = await asyncio.wait_for(
                ctx.wait_for_participant(), WEB_TEST_JOIN_TIMEOUT_S
            )
        except (TimeoutError, RuntimeError):  # RuntimeError: Raum vorher geschlossen
            technical.update(outcome="no_answer", reason="Web-Test: niemand beigetreten")
            ctx.shutdown("web test no participant")
            return
        if not await _open_web_test(ctx, session, technical, participant):
            return
    else:
        if not await _dial_and_detect(ctx, settings, call, session, technical):
            return
        # ab hier darf und soll die Agentin sprechen (bis dahin sperrt die Mailbox-Erkennung).
        # Wer schon während der Erkennung auflegt, macht sie nicht zur stummen Agentin.
        if CALLEE_IDENTITY in ctx.room.remote_participants:
            technical["reply_due"] = "true"

    async def _limit_duration() -> None:
        await asyncio.sleep(call.max_call_seconds or settings.max_call_seconds)
        session.generate_reply(
            instructions=(
                "Die maximale Gesprächszeit ist erreicht. Fasse in einem Satz zusammen, "
                "vereinbare den nächsten Schritt, lass das Ergebnis speichern "
                "und verabschiede dich."
            )
        )
        await asyncio.sleep(WRAP_UP_GRACE_S)
        technical.update(outcome="failed", reason="Maximale Gesprächsdauer überschritten")
        ctx.shutdown("max duration")

    watchdog = asyncio.create_task(_limit_duration())
    hangup.start()


async def _open_web_test(
    ctx: JobContext, session: AgentSession, technical: dict[str, str], participant: Any
) -> bool:
    """Gesprächsbeginn im Web-Test. False = Anruf beendet (Grund steht in ``technical``)."""
    if joined_by_phone(participant):
        # #495: Ein SIP-Teilnehmer ist schon im Raum, während es beim Angerufenen noch
        # klingelt. Sofort zu eröffnen hieße, ins Klingeln zu sprechen. Daher wie im
        # Telefonie-Betrieb: Die Agentin bleibt stumm, bis abgenommen ist und sich jemand
        # gemeldet hat (oder die Stille-Frist abläuft).
        logger.info("web test participant joined by phone")
        async with AMD(
            session, participant_identity=participant.identity, wait_until_finished=False
        ) as detector:
            result = await detector.execute()
        return _after_detection(ctx, session, technical, result)
    logger.info("web test participant joined")
    # im Browser gibt es kein "Hallo?" beim Abnehmen: Agent eröffnet sofort
    session.generate_reply(instructions=OPENING_NUDGE.format(situation=CONNECTED_IN_BROWSER))
    return True


async def _dial_and_detect(
    ctx: JobContext,
    settings: Settings,
    call: CallContext,
    session: AgentSession,
    technical: dict[str, str],
) -> bool:
    """SIP-Anruf mit AMD. False = Anruf beendet (Grund steht in ``technical``)."""
    # wait_until_finished=False: Sonst hält eine Ansage ohne Pause die Leitung ohne Grenze, denn der
    # Wächter für die Gesprächsdauer startet erst nach der Erkennung.
    async with AMD(
        session, participant_identity=CALLEE_IDENTITY, wait_until_finished=False
    ) as detector:
        try:
            await ctx.api.sip.create_sip_participant(
                api.CreateSIPParticipantRequest(
                    room_name=ctx.room.name,
                    sip_trunk_id=call.sip_trunk_id or settings.sip_outbound_trunk_id,
                    # leer = Nummer aus dem Trunk
                    sip_number=call.sip_number or "",
                    sip_call_to=call.phone_number,
                    participant_identity=CALLEE_IDENTITY,
                    participant_name=call.lead.firma,
                    wait_until_answered=True,
                ),
                timeout=60,
            )
        except api.SipCallError as exc:
            outcome, reason = _technical_from_sip(exc)
            technical.update(outcome=outcome, reason=reason)
            ctx.shutdown("call not answered")
            return False
        except TimeoutError:
            technical.update(outcome="no_answer", reason="Timeout beim Wählen")
            ctx.shutdown("dial timeout")
            return False
        except Exception as exc:  # noqa: BLE001 - jeder Wählfehler beendet fail-closed
            logger.exception("dial failed")
            technical.update(outcome="failed", reason=f"Wählfehler: {type(exc).__name__}")
            ctx.shutdown("dial error")
            return False
        if CALLEE_IDENTITY not in ctx.room.remote_participants:
            technical.update(outcome="no_answer", reason="Teilnehmer nach Annahme nicht im Raum")
            ctx.shutdown("participant missing")
            return False
        result = await detector.execute()
    return _after_detection(ctx, session, technical, result)


def _after_detection(
    ctx: JobContext, session: AgentSession, technical: dict[str, str], result: Any
) -> bool:
    """Ergebnis der Mailbox-Erkennung anwenden. False = Anruf beendet.

    Bis zu diesem Ergebnis hält das SDK die Sprachausgabe der Agentin zurück (``AMD.execute``:
    „speech playout authorization is locked“, livekit-agents 1.8.13). Meldet sich ein Mensch,
    antwortet das Modell von selbst auf dessen Begrüßung; angestoßen wird nur bei Stille.

    Vor einem Upgrade des SDK prüfen (Doku „Answering machine detection“, gelesen 2026-12-17):
    Die neuere Erkennung über mehrere Turns verlangt für ein Realtime-Modell mit eigener
    Turn-Erkennung ``gate_replies=False`` und hält dann keine Antwort mehr zurück; den Grund
    ``no_speech_timeout`` gibt es dort nicht mehr. Die Sperre und der Anstoß bei Stille wären
    dann neu zu bauen (#495)."""
    logger.info("amd result", extra={"category": result.category.value, "reason": result.reason})
    if result.category in (AMDCategory.MACHINE_VM, AMDCategory.MACHINE_UNAVAILABLE):
        # Entscheidung offen, ob Nachrichten hinterlassen werden – bis dahin: auflegen
        technical.update(outcome="voicemail", reason=f"Mailbox erkannt ({result.reason})")
        ctx.shutdown("voicemail")
        return False
    if result.category == AMDCategory.UNCERTAIN and result.reason == "no_speech_timeout":
        # Person schweigt nach Annahme -> Agent eröffnet
        session.generate_reply(instructions=OPENING_NUDGE.format(situation=SILENT_AFTER_ANSWER))
    return True


async def _run_inbound(ctx: JobContext, settings: Settings) -> None:
    """Eingehender Anruf (ADR-0021): Anrufer zuordnen, dann wie Outbound verkaufen."""
    ctx.log_context_fields = {"room": ctx.room.name, "agent": settings.label}
    call_id = inbound_call_id(ctx.room.name)
    try:
        participant = await asyncio.wait_for(ctx.wait_for_participant(), INBOUND_JOIN_TIMEOUT_S)
    except (TimeoutError, RuntimeError):
        logger.warning("inbound: no caller joined")
        ctx.shutdown("inbound no caller")
        return
    connected_at = time.monotonic()
    caller_number = "" if settings.web_test else participant.attributes.get("sip.phoneNumber", "")
    # #243: angerufene Nummer; n8n leitet daraus die Kampagne ab
    called_number = (
        "" if settings.web_test else participant.attributes.get("sip.trunkPhoneNumber", "")
    )
    if not inbound_allowed(settings, caller_number):
        logger.error("Inbound nur für Testnummern – Anruf abgewiesen")
        ctx.shutdown("inbound test numbers only")
        return

    state = CallState()
    tools_client: ToolsClient | FakeToolsClient
    inbound_client: InboundClient | FakeInboundClient
    if settings.web_test:
        tools_client = FakeToolsClient(call_id=call_id, timezone=settings.timezone, lead_id="")
        state.web_test_accepted = tools_client.accepted
        inbound_client = FakeInboundClient(call_id=call_id, hormones=settings.web_test_hormones)
    else:
        tools_client = ToolsClient(
            url=settings.tools_webhook_url,
            secret=settings.tools_webhook_secret,
            call_id=call_id,
            lead_id="",
            agent=settings.label,
            timeout_s=settings.tools_timeout_s,
        )
        inbound_client = InboundClient(
            url=settings.inbound_webhook_url,
            secret=settings.tools_webhook_secret,
            call_id=call_id,
            timeout_s=settings.tools_timeout_s,
        )
    technical = {"outcome": "failed", "reason": "Inbound-Gespräch ohne gespeichertes Ergebnis"}
    hangup = AutoHangup(state, lambda: ctx.shutdown("auto hangup after outcome"))
    watchdog: asyncio.Task[None] | None = None
    tracer: TracerProvider | None = None
    recorder = TranscriptRecorder()
    errors = ErrorCollector()
    transcripts = transcript_client(settings, call_id)
    marker = DncMarker(ctx, tools_client, call_id=call_id, enabled=not settings.web_test)

    async def on_shutdown() -> None:
        if watchdog is not None:
            watchdog.cancel()
        hangup.cancel()
        await asyncio.gather(
            marker.ensure(technical),
            _report_technical_outcome(tools_client, state, *fallback_outcome(technical, state)),
        )
        try:
            await ctx.delete_room()
        except Exception:  # noqa: BLE001 - Raum kann schon weg sein
            logger.debug("delete_room failed", exc_info=True)
        await _store_and_close(
            transcripts,
            recorder,
            test=inbound_is_test(settings, caller_number),
            test_only=settings.transcript_test_only,
        )
        # #697: erst jetzt, damit auch Fehler aus den Schritten davor in der Meldung stehen
        await errors.report(tools_client, test=inbound_is_test(settings, caller_number))
        await _close_quietly(tools_client, inbound_client)
        # zuletzt: force_flush wartet auf Langfuse, da soll niemand mehr in der Leitung sein
        if tracer is not None:
            tracer.force_flush()

    ctx.add_shutdown_callback(on_shutdown)

    # Zuordnung per Nummer, bevor der Agent spricht (Code besitzt den Zustand)
    inbound = InboundState(caller_number=caller_number, called_number=called_number)
    lookup: dict[str, Any] = {}
    if caller_number or settings.web_test:
        try:
            lookup = await inbound_client.call(
                "lookup_caller",
                {"caller_number": caller_number, "called_number": called_number or None},
            )
        except (ToolRejected, ToolsUnavailable):
            logger.exception("inbound lookup failed – continue as unknown caller")
    # #360: Schalter des Hormon-Moduls aus der ersten Suche (Config.hormones_enabled über n8n)
    hormones_on, hormone_warnings = hormones_flag(lookup.get("hormones_enabled"))
    # #640: Gesprächsgrenze aus derselben Antwort (Config.max_call_seconds)
    max_seconds, seconds_warnings = call_seconds(lookup.get("max_call_seconds"))
    for warning in (*hormone_warnings, *seconds_warnings):
        logger.warning("inbound context: %s", warning)
    agent = InboundAgent(
        instructions="",
        tools_client=tools_client,  # type: ignore[arg-type]
        inbound_client=inbound_client,  # type: ignore[arg-type]
        state=state,
        inbound=inbound,
        hormones=HormoneController() if hormones_on else None,
    )
    lookup = agent._after_lookup(lookup)  # noqa: SLF001 - gleiche Logik wie das Tool
    match = next(
        (m for m in lookup.get("matches") or [] if m.get("lead_id") == inbound.lead_id), None
    )
    call = replace(
        match_to_context(call_id, caller_number, match),
        hormones_enabled=hormones_on,
        max_call_seconds=max_seconds,
    )
    # #14: erst nach der Zuordnung, damit die Lead-ID am Trace steht (unbekannter Anrufer: leer)
    tracer = _start_tracing(
        ctx, settings, call, test=settings.web_test or inbound_is_test(settings, caller_number)
    )
    tag_session_start(ctx, settings, call, state, client=tools_client)
    kwargs = {
        "inbound_situation": inbound_situation(lookup),
        "inbound_strategy": lookup.get("strategie"),
    }
    if settings.is_gptlive:
        instructions = voice_instructions(call, settings, **kwargs)
    else:
        instructions = combined_instructions(call, settings, **kwargs)
    await agent.update_instructions(instructions)
    logger.info(
        "inbound call",
        extra={"situation": kwargs["inbound_situation"], "lead_id": inbound.lead_id or None},
    )

    backend = backend_instructions(settings, hormones=call.hormones_enabled)
    session_kwargs = {"llm": build_llm(settings, backend), "userdata": state}
    vad = build_vad(settings)
    if vad is not None:
        session_kwargs["vad"] = vad
    session: AgentSession = AgentSession(**session_kwargs)
    recorder.attach(session)

    @session.on("close")
    def _on_close(ev: object) -> None:
        on_session_close(ev, technical)
        waited = time.monotonic() - connected_at
        if not technical.get("agent_spoke") and waited >= SILENT_AGENT_AFTER_S:
            technical["silent_agent"] = "true"
        ctx.shutdown("session closed")

    @session.on("agent_state_changed")
    def _on_agent_state(ev: Any) -> None:
        note_agent_state(state, ev.new_state)  # #313: Überlappungen zählen
        if ev.new_state == "speaking":
            technical["agent_spoke"] = "true"
        hangup.on_agent_state(ev.new_state)

    @session.on("user_state_changed")
    def _on_user_state(ev: Any) -> None:
        note_user_state(state, ev.new_state, getattr(ev, "old_state", None))
        hangup.on_user_state(ev.new_state)

    @session.on("conversation_item_added")
    def _on_item(ev: Any) -> None:
        on_conversation_item(ev.item, technical)
        marker.schedule(technical)

    await session.start(
        agent=agent,
        room=ctx.room,
        room_options=room_io.RoomOptions(participant_identity=participant.identity),
        # #505: Aufzeichnung ausdrücklich, nicht über die Projekt-Einstellung (ADR-0037).
        record=settings.record,
    )
    if participant.identity not in ctx.room.remote_participants:
        # #675: schon während der Zuordnung aufgelegt. Das SDK hört erst ab session.start auf das
        # Auflegen und meldet es dann nicht mehr (livekit-agents 1.8.13).
        _on_close(CloseEvent(reason=CloseReason.PARTICIPANT_DISCONNECTED))
        return
    session.generate_reply(instructions=INBOUND_NUDGE)

    async def _limit_duration() -> None:
        await asyncio.sleep(call.max_call_seconds or settings.max_call_seconds)
        session.generate_reply(
            instructions=(
                "Die maximale Gesprächszeit ist erreicht. Fasse in einem Satz zusammen, "
                "vereinbare den nächsten Schritt, lass das Ergebnis speichern "
                "und verabschiede dich."
            )
        )
        await asyncio.sleep(WRAP_UP_GRACE_S)
        technical.update(outcome="failed", reason="Maximale Gesprächsdauer überschritten")
        ctx.shutdown("max duration")

    watchdog = asyncio.create_task(_limit_duration())
    hangup.start()


def run() -> None:
    load_dotenv()
    settings = load_settings()
    cli.run_app(build_server(settings))


if __name__ == "__main__":
    run()
