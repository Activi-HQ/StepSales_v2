"""#640 Punkt 10: ``Config.max_call_seconds`` begrenzt das Gespräch.

``Config`` → „Gate“ → „Build dispatch“ → Metadaten → ``parse_metadata`` → Wächter in ``main``;
Inbound: ``Config`` → „Lookup: build“ → ``lookup_caller`` → Wächter. Alle Daten fiktiv.
"""

from __future__ import annotations

import asyncio
import json
import re
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import ROOM, make_metadata
from n8n_code import load_src, run_node
from test_main_lifecycle import FakeCtx, FakeSession, _settings, fakes  # noqa: F401
from test_n8n_hormone import _build, _gate
from test_n8n_inbound import LEAD, _lookup

from stepsales_agent import main
from stepsales_agent.call_context import MAX_CALL_SECONDS, call_seconds, parse_metadata
from stepsales_agent.config import ConfigError, load_settings
from stepsales_agent.inbound import InboundAgent, InboundState
from stepsales_agent.sales_agent import CallState

# Config-Wert in Airtable → Sekunden, die alle Workflows verwenden
CONFIG_VALUES = [
    (None, 600),
    ("", 600),
    ("abc", 600),
    ("0", 600),
    ("300", 300),
    ("600", 600),
    ("30", 60),
    ("-300", 60),
    ("1800", 1800),
    ("999999", 1800),
    ("Infinity", 1800),
]


def _cfg(value: str | None) -> dict[str, str]:
    return {} if value is None else {"max_call_seconds": value}


@pytest.mark.parametrize(("value", "expected"), CONFIG_VALUES)
def test_config_value_reaches_the_outbound_agent(value: str | None, expected: int) -> None:
    src = load_src("dispatcher.ts")
    gate = _gate(src, **_cfg(value))
    assert gate["max_call_seconds"] == expected  # daraus rechnet „Select calls“ die Reservierung
    built = _build(src, [gate])
    call = parse_metadata(built["out"]["_metadata"], room_name=built["room"])
    assert call.max_call_seconds == expected
    assert not call.context_warnings


@pytest.mark.parametrize(("value", "expected"), CONFIG_VALUES)
def test_config_value_reaches_the_inbound_agent(value: str | None, expected: int) -> None:
    src = load_src("inbound.ts")
    for leads in ([LEAD], []):
        data = _lookup(src, leads, **_cfg(value))["response"]["data"]
        assert call_seconds(data["max_call_seconds"]) == (expected, ())


@pytest.mark.parametrize(("value", "expected"), CONFIG_VALUES)
def test_reconciliation_waits_longer_than_the_call(value: str | None, expected: int) -> None:
    src = load_src("ergebnisabgleich.ts")
    match = re.search(r"DATEADD\(NOW\(\), -\{\{(.+?)\}\}, 'minutes'\)", src)
    assert match
    row = json.dumps({"fields": {"Wert": value}})
    out = run_node(f"const $json = {row}; return [{{ json: {{ m: {match[1]} }} }}];")
    assert out[0]["json"]["m"] == -(-expected // 60) + 15


@pytest.mark.parametrize(
    "bad", ["600", True, 0, -5, 59, MAX_CALL_SECONDS + 1, 10**400, float("nan"), float("inf"), []]
)
def test_invalid_value_falls_back_with_warning(bad: object) -> None:
    value, warnings = call_seconds(bad)
    assert value is None and "max_call_seconds" in warnings[0]


def test_metadata_without_or_with_bad_value_still_starts_the_call() -> None:
    # Dispatcher vor #640 schickt das Feld nicht
    old = parse_metadata(make_metadata(), room_name=ROOM)
    assert old.max_call_seconds is None and not old.context_warnings
    bad = parse_metadata(make_metadata(max_call_seconds="unbegrenzt"), room_name=ROOM)
    assert bad.max_call_seconds is None
    assert any("max_call_seconds" in w for w in bad.context_warnings)


@pytest.mark.parametrize("bad", ["inf", "nan"])
def test_environment_cannot_switch_the_limit_off(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    monkeypatch.setenv("STEPSALES_VARIANT", "gemini")
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    monkeypatch.setenv("STEPSALES_MAX_CALL_SECONDS", bad)
    with pytest.raises(ConfigError, match="STEPSALES_MAX_CALL_SECONDS"):
        load_settings()


@pytest.fixture
def slept(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Wartezeiten des Wächters; die erste ist die Gesprächsgrenze."""
    seen: list[float] = []
    real = asyncio.sleep

    async def sleep(seconds: float, *_a: Any) -> None:
        seen.append(seconds)
        await real(0)

    monkeypatch.setattr(main, "asyncio", SimpleNamespace(**{**vars(asyncio), "sleep": sleep}))
    return seen


async def _until_max_duration(ctx: FakeCtx) -> None:
    for _ in range(20):
        await asyncio.sleep(0)
    assert ctx.shutdown_reasons == ["max duration"]


@pytest.mark.parametrize(("meta", "expected"), [({"max_call_seconds": 300}, 300), ({}, 600)])
async def test_outbound_watchdog_uses_dispatch_value(
    slept: list[float], meta: dict[str, Any], expected: int
) -> None:
    ctx = FakeCtx(make_metadata(**meta))
    await main._run_call(ctx, _settings(max_call_seconds=600))  # type: ignore[arg-type]
    await _until_max_duration(ctx)
    assert slept == [expected, main.WRAP_UP_GRACE_S]


@pytest.mark.parametrize(
    ("lookup", "expected"), [({"max_call_seconds": 300}, 300), ({}, 600), (None, 600)]
)
async def test_inbound_watchdog_uses_lookup_value(
    monkeypatch: pytest.MonkeyPatch,
    slept: list[float],
    lookup: dict[str, Any] | None,
    expected: int,
) -> None:
    class Client:
        async def call(self, *_a: Any) -> dict[str, Any]:
            if lookup is None:
                raise main.ToolsUnavailable("test")
            return {"identified": False, "matches": [], **lookup}

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(main, "InboundClient", lambda **_k: Client())
    ctx = FakeCtx("")
    caller = SimpleNamespace(identity="x", attributes={"sip.phoneNumber": "+4930123456789"})

    async def join() -> Any:
        ctx.room.remote_participants[caller.identity] = caller
        return caller

    ctx.wait_for_participant = join  # type: ignore[method-assign]
    settings = _settings(
        role="inbound",
        max_call_seconds=600,
        inbound_test_numbers=("+4930123456789",),
    )
    await main._run_inbound(ctx, settings)  # type: ignore[arg-type]
    await _until_max_duration(ctx)
    assert FakeSession.instances[0].replies
    assert slept == [expected, main.WRAP_UP_GRACE_S]


def test_limit_is_not_shown_to_the_model() -> None:
    agent = InboundAgent(
        instructions="",
        tools_client=object(),  # type: ignore[arg-type]
        inbound_client=object(),  # type: ignore[arg-type]
        state=CallState(),
        inbound=InboundState(),
    )
    out = agent._after_lookup({"identified": False, "matches": [], "max_call_seconds": 300})
    assert "max_call_seconds" not in out
