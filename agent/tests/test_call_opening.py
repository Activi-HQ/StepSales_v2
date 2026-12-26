"""#495: Die Agentin eröffnet einen ausgehenden Anruf erst, wenn sich jemand gemeldet hat.

Die Sperre selbst kommt aus dem SDK (AMD hält die Sprachausgabe bis zum Ergebnis zurück). Hier
steht, was der eigene Code mit dem Ergebnis macht und wann er die Erkennung überhaupt nutzt.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import ROOM, make_metadata, make_settings
from livekit import api, rtc
from livekit.agents import AMD, AMDCategory, llm
from livekit.agents.voice.amd.classifier import AMDPredictionEvent

from stepsales_agent import main
from stepsales_agent.call_context import parse_metadata
from stepsales_agent.main import (
    CALLEE_IDENTITY,
    CONNECTED_IN_BROWSER,
    SILENT_AFTER_ANSWER,
    _after_detection,
    _dial_and_detect,
    _open_web_test,
    joined_by_phone,
)


class FakeCtx:
    def __init__(self) -> None:
        self.shutdown_reasons: list[str] = []

    def shutdown(self, reason: str = "") -> None:
        self.shutdown_reasons.append(reason)


class FakeSession:
    def __init__(self) -> None:
        self.nudges: list[str] = []

    def generate_reply(self, *, instructions: str) -> None:
        self.nudges.append(instructions)


def prediction(category: AMDCategory, reason: str, transcript: str = "") -> AMDPredictionEvent:
    return AMDPredictionEvent(
        speech_duration=0.0, category=category, reason=reason, transcript=transcript, delay=0.0
    )


def run(result: AMDPredictionEvent) -> tuple[bool, FakeCtx, FakeSession, dict[str, str]]:
    ctx, session = FakeCtx(), FakeSession()
    technical = {"outcome": "failed", "reason": "x"}
    go_on = _after_detection(ctx, session, technical, result)  # type: ignore[arg-type]
    return go_on, ctx, session, technical


def test_human_greeting_is_answered_by_the_model_without_a_nudge() -> None:
    go_on, ctx, session, _ = run(prediction(AMDCategory.HUMAN, "short_greeting", "Hallo?"))
    assert go_on is True
    assert session.nudges == []
    assert ctx.shutdown_reasons == []


def test_silence_after_pickup_lets_the_agent_open() -> None:
    go_on, ctx, session, _ = run(prediction(AMDCategory.UNCERTAIN, "no_speech_timeout"))
    assert go_on is True
    assert len(session.nudges) == 1
    assert SILENT_AFTER_ANSWER in session.nudges[0]
    assert ctx.shutdown_reasons == []


@pytest.mark.parametrize("reason", ["detection_timeout", "participant_disconnected"])
def test_other_uncertain_results_do_not_trigger_an_opening(reason: str) -> None:
    go_on, _, session, _ = run(prediction(AMDCategory.UNCERTAIN, reason))
    assert go_on is True
    assert session.nudges == []


@pytest.mark.parametrize("category", [AMDCategory.MACHINE_VM, AMDCategory.MACHINE_UNAVAILABLE])
def test_mailbox_ends_the_call_without_speaking(category: AMDCategory) -> None:
    go_on, ctx, session, technical = run(prediction(category, "voicemail_greeting"))
    assert go_on is False
    assert session.nudges == []
    assert ctx.shutdown_reasons == ["voicemail"]
    assert technical["outcome"] == "voicemail"


class FakeParticipant:
    def __init__(self, kind: int) -> None:
        self.kind = kind
        self.identity = "p"


def test_sip_participant_counts_as_phone() -> None:
    assert joined_by_phone(FakeParticipant(rtc.ParticipantKind.PARTICIPANT_KIND_SIP))


@pytest.mark.parametrize(
    "kind",
    [rtc.ParticipantKind.PARTICIPANT_KIND_STANDARD, rtc.ParticipantKind.PARTICIPANT_KIND_AGENT],
)
def test_browser_participant_does_not_count_as_phone(kind: int) -> None:
    assert not joined_by_phone(FakeParticipant(kind))


class FakeAMD:
    """Steht für die Erkennung des SDK: merkt sich den Aufruf und liefert ein festes Ergebnis."""

    started: list[tuple[object, str]] = []
    result: AMDPredictionEvent

    def __init__(self, session: object, *, participant_identity: str, **_options: Any) -> None:
        FakeAMD.started.append((session, participant_identity))

    async def __aenter__(self) -> FakeAMD:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def execute(self) -> AMDPredictionEvent:
        return FakeAMD.result


@pytest.fixture
def fake_amd(monkeypatch: pytest.MonkeyPatch) -> type[FakeAMD]:
    FakeAMD.started = []
    monkeypatch.setattr(main, "AMD", FakeAMD)
    return FakeAMD


async def open_web_test(kind: int) -> tuple[bool, FakeCtx, FakeSession, dict[str, str]]:
    ctx, session = FakeCtx(), FakeSession()
    technical = {"outcome": "failed", "reason": "x"}
    go_on = await _open_web_test(ctx, session, technical, FakeParticipant(kind))  # type: ignore[arg-type]
    return go_on, ctx, session, technical


async def test_web_test_in_browser_opens_at_once_without_detection(
    fake_amd: type[FakeAMD],
) -> None:
    go_on, ctx, session, _ = await open_web_test(rtc.ParticipantKind.PARTICIPANT_KIND_STANDARD)
    assert go_on is True
    assert fake_amd.started == []
    assert len(session.nudges) == 1
    assert CONNECTED_IN_BROWSER in session.nudges[0]
    assert ctx.shutdown_reasons == []


async def test_web_test_by_phone_stays_silent_until_someone_answers(
    fake_amd: type[FakeAMD],
) -> None:
    fake_amd.result = prediction(AMDCategory.HUMAN, "short_greeting", "Hallo?")
    go_on, ctx, session, _ = await open_web_test(rtc.ParticipantKind.PARTICIPANT_KIND_SIP)
    assert go_on is True
    assert [identity for _, identity in fake_amd.started] == ["p"]
    assert fake_amd.started[0][0] is session
    assert session.nudges == []
    assert ctx.shutdown_reasons == []


async def test_web_test_by_phone_opens_after_silence(fake_amd: type[FakeAMD]) -> None:
    fake_amd.result = prediction(AMDCategory.UNCERTAIN, "no_speech_timeout")
    go_on, _, session, _ = await open_web_test(rtc.ParticipantKind.PARTICIPANT_KIND_SIP)
    assert go_on is True
    assert len(session.nudges) == 1
    assert SILENT_AFTER_ANSWER in session.nudges[0]


async def test_web_test_by_phone_hangs_up_on_mailbox(fake_amd: type[FakeAMD]) -> None:
    fake_amd.result = prediction(AMDCategory.MACHINE_VM, "voicemail_greeting")
    go_on, ctx, session, technical = await open_web_test(rtc.ParticipantKind.PARTICIPANT_KIND_SIP)
    assert go_on is False
    assert session.nudges == []
    assert ctx.shutdown_reasons == ["voicemail"]
    assert technical["outcome"] == "voicemail"


# ---------- Telefonie-Weg ``_dial_and_detect`` ----------


class DialCtx(FakeCtx):
    """Raum und SIP-API für ``_dial_and_detect``. Merkt sich die Reihenfolge der Schritte."""

    def __init__(self, error: Exception | None = None, joined: bool = True) -> None:
        super().__init__()
        self.steps: list[str] = []
        self.requests: list[tuple[api.CreateSIPParticipantRequest, dict[str, Any]]] = []
        self.room: Any = SimpleNamespace(name=ROOM, remote_participants={})
        self.api = SimpleNamespace(sip=SimpleNamespace(create_sip_participant=self.dial))
        self._error = error
        self._joined = joined

    async def dial(self, request: api.CreateSIPParticipantRequest, **options: Any) -> None:
        self.steps.append("dial")
        self.requests.append((request, options))
        if self._error is not None:
            raise self._error
        if self._joined:
            self.room.remote_participants[CALLEE_IDENTITY] = object()


async def dial(
    monkeypatch: pytest.MonkeyPatch, ctx: DialCtx, result: AMDPredictionEvent, **metadata: Any
) -> tuple[bool, FakeSession, dict[str, str]]:
    class StepAMD:
        def __init__(self, _session: object, *, participant_identity: str, **_: Any) -> None:
            self.identity = participant_identity

        async def __aenter__(self) -> StepAMD:
            ctx.steps.append(f"amd on {self.identity}")
            return self

        async def __aexit__(self, *_exc: object) -> None:
            ctx.steps.append("amd off")

        async def execute(self) -> AMDPredictionEvent:
            ctx.steps.append("verdict")
            return result

    monkeypatch.setattr(main, "AMD", StepAMD)
    session, technical = FakeSession(), {"outcome": "failed", "reason": "x"}
    call = parse_metadata(make_metadata(**metadata), room_name=ROOM)
    go_on = await _dial_and_detect(ctx, make_settings(), call, session, technical)  # type: ignore[arg-type]
    return go_on, session, technical


HUMAN = prediction(AMDCategory.HUMAN, "short_greeting", "Hallo?")


async def test_phone_call_dials_the_lead_with_detection_already_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = DialCtx()
    go_on, session, technical = await dial(monkeypatch, ctx, HUMAN)
    assert go_on is True
    # Erkennung vor dem Wählen: sonst fehlt die Sperre, während es klingelt
    assert ctx.steps == [f"amd on {CALLEE_IDENTITY}", "dial", "verdict", "amd off"]
    [(request, options)] = ctx.requests
    assert request.room_name == ROOM
    assert request.sip_trunk_id == "ST_TEST"
    assert request.sip_call_to == "+4930123456789"
    assert request.participant_identity == CALLEE_IDENTITY
    assert request.participant_name == "TEST Musterbau GmbH"
    assert request.wait_until_answered is True
    assert options == {"timeout": 60}
    assert session.nudges == []
    assert ctx.shutdown_reasons == []
    assert technical == {"outcome": "failed", "reason": "x"}


async def test_phone_call_opens_after_silence(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = DialCtx()
    silence = prediction(AMDCategory.UNCERTAIN, "no_speech_timeout")
    go_on, session, _ = await dial(monkeypatch, ctx, silence)
    assert go_on is True
    assert len(session.nudges) == 1
    assert SILENT_AFTER_ANSWER in session.nudges[0]


async def test_phone_call_hangs_up_on_mailbox(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = DialCtx()
    mailbox = prediction(AMDCategory.MACHINE_VM, "llm", "Sie haben die Mailbox erreicht.")
    go_on, session, technical = await dial(monkeypatch, ctx, mailbox)
    assert go_on is False
    assert session.nudges == []
    assert ctx.shutdown_reasons == ["voicemail"]
    assert technical["outcome"] == "voicemail"


def sip_error(code: int) -> api.SipCallError:
    metadata = {"sip_status_code": str(code), "sip_status": "TEST"}
    return api.SipCallError("unavailable", "sip error", status=503, metadata=metadata)


@pytest.mark.parametrize(
    ("error", "shutdown", "outcome", "reason"),
    [
        (sip_error(486), "call not answered", "no_answer", "SIP 486 TEST (busy_or_rejected)"),
        (sip_error(480), "call not answered", "no_answer", "SIP 480 TEST (no_answer)"),
        (sip_error(500), "call not answered", "failed", "SIP 500 TEST (failed)"),
        (TimeoutError(), "dial timeout", "no_answer", "Timeout beim Wählen"),
        (RuntimeError("trunk"), "dial error", "failed", "Wählfehler: RuntimeError"),
        (None, "participant missing", "no_answer", "Teilnehmer nach Annahme nicht im Raum"),
    ],
)
async def test_failed_dial_ends_the_call_without_a_verdict(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception | None,
    shutdown: str,
    outcome: str,
    reason: str,
) -> None:
    ctx = DialCtx(error=error, joined=False)
    go_on, session, technical = await dial(monkeypatch, ctx, HUMAN)
    assert go_on is False
    assert ctx.shutdown_reasons == [shutdown]
    assert technical == {"outcome": outcome, "reason": reason}
    assert ctx.steps == [f"amd on {CALLEE_IDENTITY}", "dial", "amd off"]
    assert session.nudges == []


# ---------- Person meldet sich spät: mit der echten Erkennung aus dem SDK ----------
#
# Ein festes Ergebnis kann „spät“ nicht prüfen. Deshalb läuft hier ``AMD`` aus livekit-agents,
# nur Raum, Session und Modell sind Attrappen. Ein Upgrade des SDK, das die Sprachausgabe nicht
# mehr zurückhält, fällt damit auf (siehe ``_after_detection``).


class NoLLM(llm.LLM):
    """Ein kurzes „Hallo?“ und Stille entscheidet die Erkennung ohne Modell."""

    def chat(self, **_kwargs: Any) -> llm.LLMStream:
        raise AssertionError("kein Modellaufruf erwartet")


class Callee(rtc.RemoteParticipant):
    """SIP-Teilnehmer: schon im Raum, während es noch klingelt."""

    def __init__(self) -> None:  # ohne die Verbindung, die das SDK sonst braucht
        track = SimpleNamespace(
            sid="TR_TEST", kind=rtc.TrackKind.KIND_AUDIO, subscribed=True, track=object()
        )
        self._track_publications = {"TR_TEST": track}  # type: ignore[dict-item]
        self.status = "ringing"

    identity = CALLEE_IDENTITY  # type: ignore[assignment]
    kind = rtc.ParticipantKind.PARTICIPANT_KIND_SIP  # type: ignore[assignment]

    @property
    def attributes(self) -> dict[str, str]:
        return {"sip.callStatus": self.status}


class PhoneRoom(rtc.EventEmitter[str]):
    name = ROOM

    def __init__(self) -> None:
        super().__init__()
        self.remote_participants: dict[str, Callee] = {}

    def isconnected(self) -> bool:
        return True

    def ring(self) -> Callee:
        callee = Callee()
        self.remote_participants[CALLEE_IDENTITY] = callee
        [publication] = callee.track_publications.values()
        self.emit("track_subscribed", publication.track, publication, callee)
        return callee

    def answer(self) -> None:
        callee = self.remote_participants[CALLEE_IDENTITY]
        callee.status = "active"
        self.emit("participant_attributes_changed", ["sip.callStatus"], callee)


class PhoneSession(FakeSession):
    """Was ``AMD`` von der Session braucht. ``may_speak`` ist die Sperre der Sprachausgabe."""

    def __init__(self, room: PhoneRoom) -> None:
        super().__init__()
        self.may_speak = True
        self.llm = NoLLM()
        self.options = SimpleNamespace(ivr_detection=False)
        self._room_io = SimpleNamespace(room=room)
        self._activity = SimpleNamespace(
            max_endpointing_delay=0.0,
            _pause_authorization=lambda: self._set(False),
            _resume_authorization=lambda: self._set(True),
        )
        self._ivr_activity = self._session_host = self._root_span_context = None
        self._amd: AMD | None = None

    def _set(self, allowed: bool) -> None:
        self.may_speak = allowed

    def callee_says_hello(self) -> None:
        assert self._amd is not None
        self._amd._on_user_speech_started()
        self._amd._on_user_speech_ended(0.0)


class PhoneCall:
    """Ein Anruf auf einem der beiden Telefon-Wege; Annehmen und Sprechen steuert der Test."""

    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        way: str,
        silence_limit_s: float,
        detection_limit_s: float = 20.0,
    ) -> None:
        # ohne Zugangsdaten wählt das SDK keine Modelle aus dem Netz
        for name in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_INFERENCE_API_KEY"):
            monkeypatch.delenv(name, raising=False)

        def real_amd(session: Any, **options: Any) -> AMD:
            return AMD(
                session,
                **options,
                detection_options={
                    "timeout": detection_limit_s,
                    "no_speech_threshold": silence_limit_s,
                    "human_silence_threshold": 0.0,
                },
            )

        monkeypatch.setattr(main, "AMD", real_amd)
        self.room = PhoneRoom()
        self.session = PhoneSession(self.room)
        self.ctx = DialCtx()
        self.ctx.room = self.room
        self.ctx.api.sip.create_sip_participant = self._dial
        self.answered = asyncio.Event()
        technical = {"outcome": "failed", "reason": "x"}
        if way == "telephony":
            call = parse_metadata(make_metadata(), room_name=ROOM)
            opening = _dial_and_detect(self.ctx, make_settings(), call, self.session, technical)  # type: ignore[arg-type]
        else:
            opening = _open_web_test(self.ctx, self.session, technical, self.room.ring())  # type: ignore[arg-type]
        self.task = asyncio.create_task(opening)

    async def _dial(self, *_args: Any, **_kwargs: Any) -> None:
        self.room.ring()
        await self.answered.wait()

    def answer(self) -> None:
        self.room.answer()
        self.answered.set()

    async def pass_time(self, seconds: float = 0.05) -> None:
        await asyncio.wait([self.task], timeout=seconds)

    def assert_agent_waits(self) -> None:
        assert not self.task.done()
        assert self.session._amd is not None and self.session._amd.pending  # noch kein Ergebnis
        assert self.session.may_speak is False
        assert self.session.nudges == []


@pytest.mark.parametrize("way", ["telephony", "web_test_by_phone"])
async def test_late_greeting_is_awaited_in_silence(
    monkeypatch: pytest.MonkeyPatch, way: str
) -> None:
    call = PhoneCall(monkeypatch, way, silence_limit_s=30)
    await call.pass_time()
    call.assert_agent_waits()  # es klingelt
    call.answer()
    await call.pass_time()
    call.assert_agent_waits()  # abgenommen, aber noch kein Wort
    call.session.callee_says_hello()
    assert await asyncio.wait_for(call.task, 5) is True
    assert call.session.may_speak is True
    assert call.session.nudges == []  # das Modell antwortet von selbst auf die Begrüßung
    assert call.ctx.shutdown_reasons == []


@pytest.mark.parametrize("way", ["telephony", "web_test_by_phone"])
async def test_silence_limit_starts_at_pickup_not_while_ringing(
    monkeypatch: pytest.MonkeyPatch, way: str
) -> None:
    call = PhoneCall(monkeypatch, way, silence_limit_s=0.02)
    await call.pass_time(0.1)  # klingelt länger als die Stille-Frist
    call.assert_agent_waits()
    call.answer()
    assert await asyncio.wait_for(call.task, 5) is True
    assert call.session.may_speak is True
    assert len(call.session.nudges) == 1
    assert SILENT_AFTER_ANSWER in call.session.nudges[0]


@pytest.mark.parametrize("way", ["telephony", "web_test_by_phone"])
async def test_endless_announcement_does_not_hold_the_line(
    monkeypatch: pytest.MonkeyPatch, way: str
) -> None:
    """Eine Ansage ohne Pause: Die Erkennung endet an ihrem Zeitlimit, erst danach läuft der
    Wächter für die Gesprächsdauer."""
    call = PhoneCall(monkeypatch, way, silence_limit_s=30, detection_limit_s=0.05)
    await call.pass_time()
    call.answer()
    await call.pass_time(0.01)
    assert call.session._amd is not None
    call.session._amd._on_user_speech_started()  # hört nicht mehr auf
    assert await asyncio.wait_for(call.task, 2) is True
