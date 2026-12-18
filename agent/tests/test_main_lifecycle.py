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
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent import main
from stepsales_agent.main import CALLEE_IDENTITY, AMDCategory

# ---------- Attrappen ----------


class FakeSession:
    instances: list[FakeSession] = []

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.replies: list[str] = []
        FakeSession.instances.append(self)

    def on(self, _event: str) -> Any:
        return lambda fn: fn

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
        Recorder.created.append((kind, self))

    async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((tool, args))
        return {"ok": True}

    async def aclose(self) -> None:
        return None


class Hangup:
    def __init__(self, *_args: Any) -> None:
        pass

    def start(self) -> None:
        return None

    def cancel(self) -> None:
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
    [(tool, args)] = client.sent
    assert tool == "log_call_outcome" and args["outcome"] == outcome and args["technical"] is True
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


# ---------- Web-Test ----------


async def test_web_test_uses_simulated_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "WEB_TEST_JOIN_TIMEOUT_S", 0.01)
    ctx = FakeCtx(make_metadata())
    settings = _settings(web_test=True, sip_outbound_trunk_id=None)
    await main._run_call(ctx, settings)  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["web test no participant"]
    assert [kind for kind, _ in Recorder.created] == ["fake"]
    await ctx.finish()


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
