"""Transkript am Gesprächsende (#483): Inhalt der Sendung, Schalter, Fehler ohne Folgen."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from stepsales_agent.config import ConfigError, load_settings
from stepsales_agent.main import _store_and_close, transcript_client
from stepsales_agent.n8n_client import InboundClient, ToolRejected, ToolsUnavailable
from stepsales_agent.transcript import (
    MAX_ITEMS,
    MAX_TEXT,
    TranscriptRecorder,
    store_transcript,
    transcript_items,
)

T0 = 1_796_113_800.0  # 2026-12-01T08:30:00Z


def msg(role: str, text: str | None, at: float = T0) -> SimpleNamespace:
    return SimpleNamespace(type="message", role=role, text_content=text, created_at=at)


def tool_call(name: str, at: float = T0) -> SimpleNamespace:
    return SimpleNamespace(
        type="function_call",
        name=name,
        arguments='{"email": "kontakt@example.com", "phone": "+4930123456789"}',
        created_at=at,
    )


HISTORY = [
    msg("system", "TEST Anweisung an das Modell"),
    msg("developer", "TEST zweite Anweisung"),
    msg("assistant", " TEST Guten Tag. ", T0 + 2),
    msg("user", "TEST Antwort", T0 + 9.5),
    tool_call("send_followup", T0 + 12),
    SimpleNamespace(
        type="function_call_output",
        name="send_followup",
        output="kontakt@example.com",
        created_at=T0,
    ),
    SimpleNamespace(type="agent_handoff", created_at=T0),
    msg("user", "   "),
    msg("user", None),
]


class FakeCaller:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.error = error

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((tool, args or {}))
        if self.error:
            raise self.error
        return {}


def recorder(history: list[Any] | None = None) -> TranscriptRecorder:
    rec = TranscriptRecorder()
    rec.attach(
        SimpleNamespace(history=SimpleNamespace(items=HISTORY if history is None else history))
    )
    return rec


def test_items_keep_speech_and_tool_names_only() -> None:
    items = transcript_items(HISTORY)
    assert items == [
        {"role": "agent", "text": "TEST Guten Tag.", "at": "2026-12-01T08:30:02.000Z"},
        {"role": "user", "text": "TEST Antwort", "at": "2026-12-01T08:30:09.500Z"},
        {"role": "tool", "text": "send_followup", "at": "2026-12-01T08:30:12.000Z"},
    ]
    dumped = repr(items)
    for marker in ("Anweisung", "kontakt@example.com", "+4930123456789"):
        assert marker not in dumped


def test_items_are_limited_and_the_newest_stay(caplog: pytest.LogCaptureFixture) -> None:
    history = [msg("user", f"TEST {i} " + "x" * (MAX_TEXT + 50)) for i in range(MAX_ITEMS + 5)]
    with caplog.at_level("WARNING"):
        items = transcript_items(history)
    assert len(items) == MAX_ITEMS
    assert len(items[0]["text"]) == MAX_TEXT
    # Graphify, PR #485: das Ende des Gesprächs bleibt, die ältesten fünf fallen weg
    assert items[0]["text"].startswith("TEST 5 ")
    assert items[-1]["text"].startswith(f"TEST {MAX_ITEMS + 4} ")
    assert "transcript shortened" in caplog.text


async def test_store_and_close_never_raises() -> None:
    class BrokenClient(FakeCaller):
        async def aclose(self) -> None:
            raise RuntimeError("TEST schließen scheitert")

    client = BrokenClient()
    await _store_and_close(client, recorder(), test=True, test_only=True)  # type: ignore[arg-type]
    assert len(client.calls) == 1
    await _store_and_close(None, recorder(), test=True, test_only=True)


def test_items_without_usable_time() -> None:
    for bad in (None, 0, -1, "gestern", True, 1e30):
        assert transcript_items([msg("user", "TEST", bad)])[0]["at"] is None  # type: ignore[arg-type]


async def test_store_sends_contract_fields() -> None:
    caller = FakeCaller()
    assert await store_transcript(caller, recorder(), test=True, test_only=True) == "stored"
    ((tool, args),) = caller.calls
    assert tool == "store_transcript"
    assert set(args) == {"version", "started_at", "ended_at", "test", "items"}
    assert args["version"] == 1 and args["test"] is True and len(args["items"]) == 3
    assert args["started_at"].endswith("Z") and args["ended_at"] >= args["started_at"]


async def test_store_is_off_without_client() -> None:
    assert await store_transcript(None, recorder(), test=True, test_only=True) == "off"


async def test_real_calls_do_not_leave_the_agent_while_test_only() -> None:
    caller = FakeCaller()
    assert (
        await store_transcript(caller, recorder(), test=False, test_only=True) == "skipped_not_test"
    )
    assert caller.calls == []
    assert await store_transcript(caller, recorder(), test=False, test_only=False) == "stored"
    assert caller.calls[0][1]["test"] is False


async def test_nothing_is_sent_for_an_empty_conversation() -> None:
    caller = FakeCaller()
    assert await store_transcript(caller, recorder([]), test=True, test_only=True) == "empty"
    assert (
        await store_transcript(caller, TranscriptRecorder(), test=True, test_only=True) == "empty"
    )
    assert caller.calls == []


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ToolRejected("not_test", "abgelehnt"), "rejected"),
        (ToolsUnavailable("n8n antwortete 500"), "unavailable"),
        (RuntimeError("TEST unerwartet"), "error"),
    ],
)
async def test_store_never_raises(
    error: Exception, expected: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("INFO"):
        assert (
            await store_transcript(FakeCaller(error), recorder(), test=True, test_only=True)
            == expected
        )
    # kein Wort des Gesprächs im Log
    assert "TEST Guten Tag" not in caplog.text and "TEST Antwort" not in caplog.text


async def test_broken_history_counts_as_empty() -> None:
    class Broken:
        @property
        def history(self) -> Any:
            raise RuntimeError("TEST kaputt")

    rec = TranscriptRecorder()
    rec.attach(Broken())
    caller = FakeCaller()
    assert await store_transcript(caller, rec, test=True, test_only=True) == "empty"
    assert caller.calls == []


# ---- Einstellungen ----

BASE_ENV = {
    "STEPSALES_VARIANT": "gptlive",
    "N8N_TOOLS_WEBHOOK_URL": "https://n8n.example.com/webhook/stepsales-tools",
    "N8N_TOOLS_WEBHOOK_SECRET": "TESTSECRET",
    "LIVEKIT_SIP_OUTBOUND_TRUNK_ID": "ST_TEST",
}
OPTIONAL = (
    "N8N_TRANSCRIPT_WEBHOOK_URL",
    "STEPSALES_TRANSCRIPT_TEST_ONLY",
    "STEPSALES_WEB_TEST",
    "STEPSALES_ROLE",
    "LIVEKIT_AGENT_DEPLOYMENT",
    "STEPSALES_GPTLIVE_BACKEND",
)


def settings_with(
    monkeypatch: pytest.MonkeyPatch, *, without: tuple[str, ...] = (), **env: str
) -> Any:
    for key in (*OPTIONAL, *without):
        monkeypatch.delenv(key, raising=False)
    for key, value in {**BASE_ENV, **env}.items():
        if key not in without:
            monkeypatch.setenv(key, value)
    return load_settings()


def test_default_is_off_and_test_only(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = settings_with(monkeypatch)
    assert settings.transcript_webhook_url == ""
    assert settings.transcript_test_only is True
    assert transcript_client(settings, "call-TEST-0001") is None


def test_url_switches_it_on(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "https://n8n.example.com/webhook/stepsales-transkript"
    settings = settings_with(monkeypatch, N8N_TRANSCRIPT_WEBHOOK_URL=url)
    client = transcript_client(settings, "call-TEST-0001")
    assert isinstance(client, InboundClient)
    assert client._url == url and client._retries == 0 and client._agent == settings.label  # noqa: SLF001


def test_url_must_be_https(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ConfigError, match="N8N_TRANSCRIPT_WEBHOOK_URL"):
        settings_with(monkeypatch, N8N_TRANSCRIPT_WEBHOOK_URL="http://n8n.example.com/webhook/x")


def test_test_only_needs_an_explicit_false(monkeypatch: pytest.MonkeyPatch) -> None:
    for raw, expected in (
        ("false", False),
        ("FALSE", False),
        ("0", True),
        ("nein", True),
        ("", True),
    ):
        assert (
            settings_with(monkeypatch, STEPSALES_TRANSCRIPT_TEST_ONLY=raw).transcript_test_only
            is expected
        ), raw


def test_web_test_never_sends_and_ignores_the_address(monkeypatch: pytest.MonkeyPatch) -> None:
    # auch eine unbrauchbare Adresse hält den Web-Test nicht auf (Graphify, PR #485)
    for url in ("https://n8n.example.com/webhook/stepsales-transkript", "kaputt"):
        settings = settings_with(
            monkeypatch,
            without=("LIVEKIT_SIP_OUTBOUND_TRUNK_ID",),
            STEPSALES_WEB_TEST="true",
            N8N_TRANSCRIPT_WEBHOOK_URL=url,
        )
        assert settings.transcript_webhook_url == ""
        assert transcript_client(settings, "call-TEST-0001") is None


async def test_client_is_closed_even_if_storing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    import stepsales_agent.main as main_module

    async def boom(*_a: Any, **_k: Any) -> str:
        raise RuntimeError("TEST unerwartet")

    class Client(FakeCaller):
        closed = False

        async def aclose(self) -> None:
            self.closed = True

    monkeypatch.setattr(main_module, "store_transcript", boom)
    client = Client()
    await _store_and_close(client, recorder(), test=True, test_only=True)  # type: ignore[arg-type]
    assert client.closed is True
