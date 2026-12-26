"""Lebenszyklus eines Outbound-Anrufs in ``main._run_call`` (#526).

Die Mutationsprobe der Tiefenprüfung vom 2026-12-17 zeigte: Ohne diese Tests blieben folgende
Eingriffe grün: Ergebnis beim Beenden nicht melden, Raum nicht löschen, Zeitlimit-Wächter nicht
starten, Wähl-Timeout beendet den Anruf nicht, Web-Test nutzt den echten Client, Inbound und
Outbound vertauscht, DNC-Erkennung wertet Sätze der Agentin.

LiveKit (Session, AMD, SIP) ist durch Attrappen ersetzt; alle Daten fiktiv.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent import main
from stepsales_agent.main import CALLEE_IDENTITY, AMDCategory, CloseReason
from stepsales_agent.n8n_client import ToolsUnavailable
from stepsales_agent.sales_agent import CallState

# ---------- Attrappen ----------


class FakeSession:
    instances: list[FakeSession] = []

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.replies: list[str] = []
        self.handlers: dict[str, Any] = {}
        FakeSession.instances.append(self)

    def on(self, event: str) -> Any:
        return lambda fn: self.handlers.setdefault(event, fn)

    def hang_up(self) -> None:
        self.handlers["close"](SimpleNamespace(reason=CloseReason.PARTICIPANT_DISCONNECTED))

    def agent_speaks(self) -> None:
        self.handlers["agent_state_changed"](SimpleNamespace(new_state="speaking"))

    async def start(self, **_kwargs: Any) -> None:
        return None

    def generate_reply(self, instructions: str = "") -> None:
        self.replies.append(instructions)


class FakeAMD:
    category = AMDCategory.HUMAN

    def __init__(self, *_args: Any, **_kwargs: Any) -> None:
        pass

    async def __aenter__(self) -> FakeAMD:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        return None

    async def execute(self) -> Any:
        return SimpleNamespace(category=FakeAMD.category, reason="test")


class Recorder:
    """Ersatz für ToolsClient und FakeToolsClient: merkt sich Typ und Aufrufe."""

    created: list[tuple[str, Recorder]] = []

    def __init__(self, kind: str, **kwargs: Any) -> None:
        self.kind = kind
        self.lead_id = kwargs.get("lead_id", "recTESTLEAD0001")
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.accepted: list[tuple[str, dict[str, Any]]] = []
        Recorder.created.append((kind, self))

    async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((tool, args))
        return {"ok": True}

    def set_lead_id(self, lead_id: str) -> None:
        self.lead_id = lead_id

    async def aclose(self) -> None:
        return None


class Hangup:
    def __init__(self, *_args: Any) -> None:
        pass

    def start(self) -> None:
        return None

    def cancel(self) -> None:
        return None

    def on_agent_state(self, _state: str) -> None:
        return None


class FakeCtx:
    def __init__(self, metadata: str, dial: Any = None, joined: bool = True) -> None:
        self.room = SimpleNamespace(name=ROOM, remote_participants={})
        self.job = SimpleNamespace(metadata=metadata)
        self.log_context_fields: dict[str, Any] = {}
        self.shutdown_reasons: list[str] = []
        self.callbacks: list[Any] = []
        self.deleted = 0
        self._dial = dial
        self._joined = joined
        self.api = SimpleNamespace(sip=SimpleNamespace(create_sip_participant=self.create_sip))

    async def create_sip(self, *_args: Any, **_kwargs: Any) -> None:
        if self._dial is not None:
            raise self._dial
        if self._joined:
            self.room.remote_participants[CALLEE_IDENTITY] = object()

    async def wait_for_participant(self) -> None:
        await asyncio.sleep(10)

    def shutdown(self, reason: str = "") -> None:
        self.shutdown_reasons.append(reason)

    def add_shutdown_callback(self, cb: Any) -> None:
        self.callbacks.append(cb)

    async def delete_room(self) -> None:
        self.deleted += 1

    async def finish(self) -> None:
        for cb in self.callbacks:
            await cb()


@pytest.fixture(autouse=True)
def fakes(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSession.instances = []
    FakeAMD.category = AMDCategory.HUMAN
    Recorder.created = []

    async def no_store(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(main, "AgentSession", FakeSession)
    monkeypatch.setattr(main, "AMD", FakeAMD)
    monkeypatch.setattr(main, "build_llm", lambda *_a, **_k: object())
    monkeypatch.setattr(main, "build_vad", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "SalesAgent", lambda **_k: object())
    monkeypatch.setattr(main, "tag_session_start", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "transcript_client", lambda *_a, **_k: None)
    monkeypatch.setattr(main, "_store_and_close", no_store)
    monkeypatch.setattr(main, "AutoHangup", Hangup)
    monkeypatch.setattr(main, "ToolsClient", lambda **k: Recorder("real", **k))
    monkeypatch.setattr(main, "FakeToolsClient", lambda **k: Recorder("fake", **k))


def _settings(**changes: Any) -> Any:
    return dataclasses.replace(make_settings(), **changes)


# ---------- Wählen und Beenden ----------


@pytest.mark.parametrize(
    ("error", "reason", "outcome"),
    [
        (TimeoutError(), "dial timeout", "no_answer"),
        (RuntimeError("trunk"), "dial error", "failed"),
    ],
)
async def test_dial_failure_ends_call_reports_and_hangs_up(
    error: Exception, reason: str, outcome: str
) -> None:
    ctx = FakeCtx(make_metadata(), dial=error)
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == [reason]
    await ctx.finish()
    [(kind, client)] = Recorder.created
    assert kind == "real"
    (tool, args), *errors = client.sent
    assert tool == "log_call_outcome" and args["outcome"] == outcome and args["technical"] is True
    # #697: Der Wählfehler steht im Log und wird zusätzlich als technischer Fehler gemeldet.
    assert [tool for tool, _ in errors] == (["report_error"] if outcome == "failed" else [])
    assert ctx.deleted == 1


async def test_participant_missing_after_answer_ends_call() -> None:
    ctx = FakeCtx(make_metadata(), joined=False)
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["participant missing"]


async def test_voicemail_ends_call() -> None:
    FakeAMD.category = AMDCategory.MACHINE_VM
    ctx = FakeCtx(make_metadata())
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["voicemail"]
    await ctx.finish()
    assert Recorder.created[0][1].sent[0][1]["outcome"] == "voicemail"
    assert ctx.deleted == 1


async def test_answered_call_starts_duration_watchdog(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "WRAP_UP_GRACE_S", 0)
    ctx = FakeCtx(make_metadata())
    await main._run_call(ctx, _settings(max_call_seconds=0))  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == []
    for _ in range(20):
        if ctx.shutdown_reasons:
            break
        await asyncio.sleep(0.01)
    assert ctx.shutdown_reasons == ["max duration"]
    assert FakeSession.instances[0].replies, "Abschlussaufforderung fehlt"
    await ctx.finish()
    sent = Recorder.created[0][1].sent
    assert sent[0][1]["outcome"] == "failed"
    assert "Gesprächsdauer" in sent[0][1]["summary"]


async def test_outcome_already_logged_is_not_reported_again() -> None:
    ctx = FakeCtx(make_metadata(), dial=TimeoutError())
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    # Das Modell hat schon ein Ergebnis gespeichert: der Fallback schickt nichts mehr.
    state = FakeSession.instances[0].kwargs["userdata"]
    state.outcome_logged = True
    state.outcome = "callback_agreed"
    await ctx.finish()
    assert Recorder.created[0][1].sent == []
    assert ctx.deleted == 1


# ---------- Auflegen ohne gespeichertes Ergebnis (#639) ----------


async def _hang_up_after(*, speaks: bool = True, **promises: Any) -> dict[str, Any]:
    """Angenommener Anruf, die Person legt auf. Gibt die Meldung an n8n zurück."""
    ctx = FakeCtx(make_metadata())
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    session = FakeSession.instances[0]
    for name, value in promises.items():
        setattr(session.kwargs["userdata"], name, value)
    if speaks:
        session.agent_speaks()
    session.hang_up()
    assert ctx.shutdown_reasons == ["session closed"]
    await ctx.finish()
    [(tool, args)] = Recorder.created[0][1].sent
    assert tool == "log_call_outcome" and args["technical"] is True
    return args


async def test_hang_up_is_a_new_attempt_not_a_failure() -> None:
    assert (await _hang_up_after())["outcome"] == "no_answer"


async def test_hang_up_on_a_silent_agent_stays_a_failure() -> None:
    # sonst wählte der Dispatcher mit einem stummen Agenten endlos weiter (#520)
    assert (await _hang_up_after(speaks=False))["outcome"] == "failed"


@pytest.mark.parametrize(
    ("promises", "outcome"),
    [
        ({"second_call_booked": True, "offer_sent": True}, "second_appointment_booked"),
        ({"confirmed_callback_iso": "2026-12-09T14:30:00+01:00"}, "callback_agreed"),
        ({"payment_link_sent": True, "offer_sent": True}, "closed"),
        ({"offer_sent": True}, "offer_promised"),
    ],
)
async def test_promise_survives_hang_up(promises: dict[str, Any], outcome: str) -> None:
    args = await _hang_up_after(**promises)
    assert args["outcome"] == outcome
    assert args.get("callback_iso") == promises.get("confirmed_callback_iso")


async def test_hang_up_during_voicemail_detection_is_no_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Die Person legt auf, während die Mailbox-Erkennung noch läuft: Die Agentin durfte noch
    nicht sprechen. Drei ``failed`` in Folge würden sonst das Wählen stoppen (#520)."""
    ctx = FakeCtx(make_metadata())

    async def leaves(_self: FakeAMD) -> Any:
        ctx.room.remote_participants.clear()
        return SimpleNamespace(category=AMDCategory.UNCERTAIN, reason="participant_disconnected")

    monkeypatch.setattr(FakeAMD, "execute", leaves)
    await main._run_call(ctx, _settings())  # type: ignore[arg-type]
    FakeSession.instances[0].hang_up()
    await ctx.finish()
    assert ctx.shutdown_reasons == ["session closed"]
    [(tool, args)] = Recorder.created[0][1].sent
    assert tool == "log_call_outcome" and args["technical"] is True
    assert args["outcome"] == "no_answer"


def test_close_during_voicemail_detection_and_other_reasons() -> None:
    # Während der Mailbox-Erkennung darf die Agentin noch nicht sprechen: Auflegen ist kein Fehler.
    early = {"outcome": "failed", "reason": "x"}
    main.on_session_close(SimpleNamespace(reason=CloseReason.PARTICIPANT_DISCONNECTED), early)
    assert main.fallback_outcome(early, CallState())[0] == "no_answer"
    error = {"outcome": "failed", "reason": "x", "agent_spoke": "true"}
    main.on_session_close(SimpleNamespace(reason=CloseReason.ERROR), error)
    assert main.fallback_outcome(error, CallState())[0] == "failed"
    dnc = {**early, "dnc_detected": "true"}
    assert main.fallback_outcome(dnc, CallState(second_call_booked=True))[0] == "dnc_requested"


# ---------- Web-Test ----------


async def test_web_test_uses_simulated_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "WEB_TEST_JOIN_TIMEOUT_S", 0.01)
    ctx = FakeCtx(make_metadata())
    settings = _settings(web_test=True, sip_outbound_trunk_id=None)
    await main._run_call(ctx, settings)  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["web test no participant"]
    assert [kind for kind, _ in Recorder.created] == ["fake"]
    await ctx.finish()


# ---------- Gemeinsamer Aufbau von Outbound und Inbound (#640) ----------

SESSION_EVENTS = [
    "close",
    "agent_state_changed",
    "user_state_changed",
    "conversation_item_added",
]


@pytest.mark.parametrize("role", ["outbound", "inbound"])
async def test_setup_order_and_event_wiring(monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    log: list[str] = []

    class Session(FakeSession):
        def __init__(self, **kwargs: Any) -> None:
            super().__init__(**kwargs)
            log.append("session")

        def on(self, event: str) -> Any:
            log.append(event)
            return super().on(event)

        async def start(self, **_kwargs: Any) -> None:
            log.append("start")

        def generate_reply(self, instructions: str = "") -> None:
            log.append("limit" if "maximale Gesprächszeit" in instructions else "opening")

    class LoggedHangup(Hangup):
        def start(self) -> None:
            log.append("hangup.start")

        def on_agent_state(self, state: str) -> None:
            log.append(f"hangup agent {state}")

        def on_user_state(self, state: str) -> None:
            log.append(f"hangup user {state}")

    class Marker:
        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            pass

        def schedule(self, technical: dict[str, str]) -> None:
            log.append(f"marker {technical.get('dnc_detected')}")

        async def ensure(self, _technical: dict[str, str]) -> None:
            log.append("marker.ensure")

    class Lookup:
        async def call(self, *_args: Any) -> dict[str, Any]:
            log.append("lookup")
            return {"identified": False, "matches": []}

        async def aclose(self) -> None:
            return None

    ctx = FakeCtx(make_metadata())
    if role == "inbound":

        async def join() -> Any:
            ctx.room.remote_participants["caller"] = object()
            attributes = {"sip.phoneNumber": "+4930123456789"}
            return SimpleNamespace(identity="caller", attributes=attributes)

        ctx.wait_for_participant = join  # type: ignore[method-assign]
    dial = ctx.create_sip

    async def logged_dial(*args: Any, **kwargs: Any) -> None:
        log.append("dial")
        await dial(*args, **kwargs)

    ctx.api.sip.create_sip_participant = logged_dial
    monkeypatch.setattr(main, "AgentSession", Session)
    monkeypatch.setattr(main, "AutoHangup", LoggedHangup)
    monkeypatch.setattr(main, "DncMarker", Marker)
    monkeypatch.setattr(main, "InboundClient", lambda **_k: Lookup())
    monkeypatch.setattr(main, "build_vad", lambda *_a: "vad")
    monkeypatch.setattr(
        main.TranscriptRecorder, "attach", lambda *_a: log.append("recorder.attach")
    )
    monkeypatch.setattr(main, "WRAP_UP_GRACE_S", 0)

    settings = _settings(role=role, max_call_seconds=0, inbound_test_numbers=("+4930123456789",))
    await (main._run_inbound if role == "inbound" else main._run_call)(ctx, settings)  # type: ignore[arg-type]

    setup = ["session", "recorder.attach", *SESSION_EVENTS, "start"]
    if role == "inbound":
        assert log == ["lookup", *setup, "opening", "hangup.start"]
    else:
        assert log == [*setup, "dial", "hangup.start"]
    session = FakeSession.instances[0]
    assert set(session.kwargs) == {"llm", "userdata", "vad"}

    log.clear()
    session.agent_speaks()
    session.handlers["user_state_changed"](SimpleNamespace(new_state="away"))
    item = SimpleNamespace(role="user", text_content="Bitte rufen Sie mich nie wieder an.")
    session.handlers["conversation_item_added"](SimpleNamespace(item=item))
    assert log == ["hangup agent speaking", "hangup user away", "marker true"]

    log.clear()
    for _ in range(20):
        await asyncio.sleep(0)
    assert log == ["limit"]
    assert ctx.shutdown_reasons == ["max duration"]
    session.hang_up()
    assert ctx.shutdown_reasons == ["max duration", "session closed"]
    await ctx.finish()
    assert log == ["limit", "marker.ensure"]
    assert ctx.deleted == 1


# ---------- Langfuse-Tracing (#14) ----------

CALLER = "+4930123456789"
CALLED = "+4930000000001"
INBOUND_LEAD = "recTESTLEAD000001"


async def _run_role(
    monkeypatch: pytest.MonkeyPatch,
    role: str,
    *,
    known: bool = True,
    on_lookup: Any = lambda: None,
    leaves_during_lookup: bool = False,
    **settings: Any,
) -> FakeCtx:
    lead = {"lead_id": INBOUND_LEAD, "firma": "TEST Musterbau GmbH"}
    found = {"identified": True, "lead_id": INBOUND_LEAD, "matches": [lead]}

    class Lookup:
        async def call(self, *args: Any) -> dict[str, Any]:
            ctx.lookups.append(args)
            on_lookup()
            if leaves_during_lookup:
                ctx.room.remote_participants.clear()
            return dict(found) if known else {"identified": False, "matches": []}

        async def aclose(self) -> None:
            return None

    ctx: Any = FakeCtx(make_metadata())
    ctx.lookups = []
    if role == "outbound":
        await main._run_call(ctx, _settings(**settings))  # type: ignore[arg-type]
        return ctx

    async def join() -> Any:
        ctx.room.remote_participants["caller"] = object()
        attributes = {"sip.phoneNumber": CALLER, "sip.trunkPhoneNumber": CALLED}
        return SimpleNamespace(identity="caller", attributes=attributes)

    ctx.wait_for_participant = join  # type: ignore[method-assign]
    monkeypatch.setattr(main, "InboundClient", lambda **_k: Lookup())
    inbound = _settings(**{"role": "inbound", "inbound_test_numbers": (CALLER,), **settings})
    await main._run_inbound(ctx, inbound)  # type: ignore[arg-type]
    return ctx


async def test_rejected_inbound_caller_is_hung_up(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = await _run_role(monkeypatch, "inbound", inbound_test_numbers=("+4930000000099",))
    assert ctx.shutdown_reasons == ["inbound test numbers only"]
    assert ctx.deleted == 1 and ctx.lookups == [] and not FakeSession.instances


async def test_first_lookup_names_the_called_number(monkeypatch: pytest.MonkeyPatch) -> None:
    """#243: Die angerufene Nummer (sip.trunkPhoneNumber) bestimmt die Kampagne."""
    ctx = await _run_role(monkeypatch, "inbound")
    assert ctx.lookups == [("lookup_caller", {"caller_number": CALLER, "called_number": CALLED})]


@pytest.mark.parametrize(
    ("role", "known"), [("outbound", True), ("inbound", True), ("inbound", False)]
)
async def test_errors_during_the_call_are_reported_once_at_the_end(
    monkeypatch: pytest.MonkeyPatch, role: str, known: bool
) -> None:
    """#697: auch nach gespeichertem Ergebnis und ohne zugeordneten Lead."""
    ctx = await _run_role(monkeypatch, role, known=known)
    logging.getLogger("livekit.agents").error("the model did not start speaking")
    FakeSession.instances[0].kwargs["userdata"].outcome_logged = True
    await ctx.finish()
    [(tool, args)] = Recorder.created[0][1].sent
    assert tool == "report_error" and args["test"] is True
    assert args["errors"] == ["livekit.agents: the model did not start speaking"]
    assert ctx.deleted == 1


@pytest.mark.parametrize("role", ["outbound", "inbound"])
async def test_errors_while_hanging_up_are_reported_too(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    """#697: Das Ergebnis scheitert erst nach einem await; die Meldung muss darauf warten."""
    steps: list[tuple[str, int]] = []
    reported: list[str] = []

    class SlowFailure(Recorder):
        async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
            await asyncio.sleep(0)
            steps.append((tool, ctx.deleted))
            if tool == "log_call_outcome":
                raise ToolsUnavailable("n8n weg")
            reported.extend(args["errors"])
            return {"stored": True}

        async def aclose(self) -> None:
            steps.append(("aclose", ctx.deleted))

    monkeypatch.setattr(main, "ToolsClient", lambda **k: SlowFailure("real", **k))
    ctx = await _run_role(monkeypatch, role)
    await ctx.finish()
    # Zahl = Raum schon gelöscht: Ergebnis davor, Meldung danach, Client zuletzt geschlossen
    assert steps == [("log_call_outcome", 0), ("report_error", 1), ("aclose", 1)]
    assert reported == ["stepsales: could not report technical outcome (ToolsUnavailable)"]


@pytest.mark.parametrize(
    ("role", "known", "lead_id", "call_type"),
    [
        ("outbound", True, json.loads(make_metadata())["lead_id"], "erstgespraech"),
        ("inbound", True, INBOUND_LEAD, "inbound"),
        ("inbound", False, "", "inbound"),
    ],
)
async def test_both_roles_trace_to_langfuse(
    monkeypatch: pytest.MonkeyPatch, role: str, known: bool, lead_id: str, call_type: str
) -> None:
    traced: list[dict[str, Any]] = []
    flushed: list[int] = []

    def setup(metadata: dict[str, Any]) -> Any:
        assert not FakeSession.instances, "Tracing muss vor der Session stehen"
        traced.append(metadata)
        return SimpleNamespace(force_flush=lambda: flushed.append(ctx.deleted))

    monkeypatch.setattr(main, "setup_langfuse", setup)
    ctx = await _run_role(
        monkeypatch, role, known=known, langfuse_enabled=True, backend_model="test-backend"
    )

    s = _settings()
    assert traced == [
        {
            "langfuse.session.id": ROOM,
            "stepsales.agent": s.label,
            "stepsales.model": s.model,
            "stepsales.lead_id": lead_id,
            "stepsales.call_type": call_type,
            "stepsales.test": True,
            "stepsales.web_test": False,
            "stepsales.backend_model": "test-backend",
        }
    ]
    await ctx.finish()
    # erst nach dem Auflegen: force_flush wartet bei einer Störung von Langfuse
    assert flushed == [1]


@pytest.mark.parametrize("role", ["outbound", "inbound"])
async def test_no_tracing_without_langfuse_keys(monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    monkeypatch.setattr(main, "setup_langfuse", lambda _m: pytest.fail("Tracing ist aus"))
    ctx = await _run_role(monkeypatch, role, langfuse_enabled=False)
    await ctx.finish()
    assert ctx.deleted == 1


# ---------- Stummer Agent im eingehenden Anruf (#669) ----------


@pytest.mark.parametrize(
    ("lookup_s", "start_s", "after_s", "speaks", "reported"),
    [
        (0, 0, 8, False, True),
        (0, 0, 7, False, False),
        (0, 0, 0, False, False),  # sofort aufgelegt
        (7, 0, 1, False, True),  # langsame Zuordnung zählt mit
        (0, 7, 1, False, True),  # Start der Session zählt mit
        (7, 0, 60, True, False),
    ],
)
async def test_silent_inbound_agent_is_noted_without_changing_the_outcome(
    monkeypatch: pytest.MonkeyPatch,
    lookup_s: float,
    start_s: float,
    after_s: float,
    speaks: bool,
    reported: bool,
) -> None:
    clock = _fake_clock(monkeypatch, start_s=start_s)
    ctx = await _run_role(monkeypatch, "inbound", on_lookup=lambda: clock.wait(lookup_s))
    session = FakeSession.instances[0]
    if speaks:
        session.agent_speaks()
    clock.wait(after_s)
    session.hang_up()
    await ctx.finish()
    [(tool, args)] = Recorder.created[0][1].sent
    assert tool == "log_call_outcome"
    # no_answer lässt Lead und vereinbarten Rückruf stehen (test_n8n_dnc_upgrade.py)
    assert args["outcome"] == "no_answer"
    assert args["summary"].startswith(main.SILENT_AGENT_SUMMARY) is reported


@pytest.mark.parametrize(("start_s", "reported"), [(8, True), (1, False)])
async def test_hang_up_while_the_session_starts(
    monkeypatch: pytest.MonkeyPatch, start_s: float, reported: bool
) -> None:
    # Das SDK meldet dieses Auflegen, sobald der Start fertig ist, also vor der Begrüßung.
    _fake_clock(monkeypatch, start_s=start_s, hang_up=True)
    ctx = await _run_role(monkeypatch, "inbound")
    await ctx.finish()
    [(_tool, args)] = Recorder.created[0][1].sent
    assert args["summary"].startswith(main.SILENT_AGENT_SUMMARY) is reported


@pytest.mark.parametrize(("lookup_s", "reported"), [(1, False), (8, True)])
async def test_hang_up_during_the_lookup_ends_the_job_as_no_answer(
    monkeypatch: pytest.MonkeyPatch, lookup_s: float, reported: bool
) -> None:
    # #675: Das SDK meldet dieses Auflegen nie. Ohne Prüfung begrüßte die Agentin einen leeren
    # Raum, und am Ende stand failed: Lead gesperrt, vereinbarter Rückruf gestoppt.
    clock = _fake_clock(monkeypatch)
    ctx = await _run_role(
        monkeypatch,
        "inbound",
        on_lookup=lambda: clock.wait(lookup_s),
        leaves_during_lookup=True,
    )
    assert ctx.shutdown_reasons == ["session closed"]
    assert FakeSession.instances[0].replies == []
    await ctx.finish()
    [(tool, args)] = Recorder.created[0][1].sent
    assert (tool, args["outcome"]) == ("log_call_outcome", "no_answer")
    assert args["summary"].startswith(main.SILENT_AGENT_SUMMARY) is reported
    assert ctx.deleted == 1


def _fake_clock(
    monkeypatch: pytest.MonkeyPatch, *, start_s: float = 0, hang_up: bool = False
) -> Any:
    now = [1000.0]

    def wait(seconds: float) -> None:
        now[0] += seconds

    async def start(self: FakeSession, **_kwargs: Any) -> None:
        wait(start_s)
        if hang_up:
            self.hang_up()

    monkeypatch.setattr(FakeSession, "start", start)
    monkeypatch.setattr(main, "time", SimpleNamespace(monotonic=lambda: now[0]))
    return SimpleNamespace(wait=wait)


# ---------- Einstieg und DNC-Sicherung ----------


@pytest.mark.parametrize(("role", "expected"), [("inbound", "inbound"), ("outbound", "outbound")])
async def test_entrypoint_routes_by_role(
    monkeypatch: pytest.MonkeyPatch, role: str, expected: str
) -> None:
    seen: list[str] = []

    async def inbound(*_a: Any) -> None:
        seen.append("inbound")

    async def outbound(*_a: Any) -> None:
        seen.append("outbound")

    monkeypatch.setattr(main, "load_settings", lambda: _settings(role=role))
    monkeypatch.setattr(main, "_run_inbound", inbound)
    monkeypatch.setattr(main, "_run_call", outbound)
    await main.entrypoint(object())  # type: ignore[arg-type]
    assert seen == [expected]


def test_dnc_guard_ignores_the_agent() -> None:
    technical: dict[str, str] = {}
    sentence = "Bitte rufen Sie mich nie wieder an."
    main.on_conversation_item(SimpleNamespace(role="assistant", text_content=sentence), technical)
    assert technical == {}
    main.on_conversation_item(SimpleNamespace(role="user", text_content=sentence), technical)
    assert technical.get("dnc_detected") == "true"


async def test_simulation_brings_its_own_lead_and_keeps_accepted_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """#692: ``userdata.lead`` kommt im Prompt an, und ``on_simulation_end`` sieht die Aufrufe."""
    built: dict[str, Any] = {}
    monkeypatch.setattr(main, "SalesAgent", lambda **k: built.update(k))

    async def opened(*_args: Any) -> bool:
        return False

    monkeypatch.setattr(main, "_open_web_test", opened)
    ctx = FakeCtx("")
    ctx.wait_for_participant = lambda: asyncio.sleep(0)  # type: ignore[method-assign]
    lead = {"ansprechpartner": "Frau Testmann", "quelle_portal": "indeed"}
    sim = SimpleNamespace(userdata=lambda: {"lead": lead})
    ctx.simulation_context = lambda: sim  # type: ignore[attr-defined]
    await main._run_call(ctx, _settings(web_test=True, sip_outbound_trunk_id=None))  # type: ignore[arg-type]
    assert "Frau Testmann" in built["instructions"] and "auf Indeed" in built["instructions"]
    assert "Herr Test" not in built["instructions"]
    [(kind, client)] = Recorder.created
    assert kind == "fake"
    assert built["state"].web_test_accepted is client.accepted
