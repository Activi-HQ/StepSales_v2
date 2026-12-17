"""#495: Die Agentin eröffnet einen ausgehenden Anruf erst, wenn sich jemand gemeldet hat.

Die Sperre selbst kommt aus dem SDK (AMD hält die Sprachausgabe bis zum Ergebnis zurück). Hier
steht, was der eigene Code mit dem Ergebnis macht und wann er die Erkennung überhaupt nutzt.
"""

from __future__ import annotations

import pytest
from livekit import rtc
from livekit.agents import AMDCategory
from livekit.agents.voice.amd.classifier import AMDPredictionEvent

from stepsales_agent import main
from stepsales_agent.main import (
    CONNECTED_IN_BROWSER,
    SILENT_AFTER_ANSWER,
    _after_detection,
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

    def __init__(self, session: object, *, participant_identity: str) -> None:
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
