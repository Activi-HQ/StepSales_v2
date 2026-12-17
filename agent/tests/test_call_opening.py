"""#495: Die Agentin eröffnet einen ausgehenden Anruf erst, wenn sich jemand gemeldet hat.

Die Sperre selbst kommt aus dem SDK (AMD hält die Sprachausgabe bis zum Ergebnis zurück). Hier
steht, was der eigene Code mit dem Ergebnis macht und wann er die Erkennung überhaupt nutzt.
"""

from __future__ import annotations

import inspect

import pytest
from livekit import rtc
from livekit.agents import AMDCategory
from livekit.agents.voice.amd.classifier import AMDPredictionEvent

from stepsales_agent import main
from stepsales_agent.main import SILENT_AFTER_ANSWER, _after_detection, joined_by_phone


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


def test_web_test_by_phone_waits_for_detection_instead_of_opening_at_once() -> None:
    """Im Web-Test steht der sofortige Anstoß nur im Zweig für den Browser."""
    source = inspect.getsource(main._run_call)
    phone = source.index("if joined_by_phone(participant):")
    browser = source.index("else:", phone)
    between = source[phone:browser]
    assert "AMD(session, participant_identity=participant.identity)" in between
    assert "_after_detection(" in between
    assert "generate_reply" not in between
    assert 'situation="Die Person ist verbunden."' in source[browser:]
