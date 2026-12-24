"""Gesprächsqualität (#313): Kennzahlen aus dem Session-Bericht, Versand am Ende."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from stepsales_agent import main, session_tags
from stepsales_agent.call_quality import metrics_from_report, report_call_quality
from stepsales_agent.n8n_client import ToolRejected, ToolsUnavailable
from stepsales_agent.sales_agent import CallState
from stepsales_agent.session_tags import on_session_end, register_quality_client, tag_session_start
from conftest import ROOM, make_metadata, make_settings
from stepsales_agent.call_context import parse_metadata


def message(role: str, *, latency: Any = None, interrupted: bool | None = None) -> Any:
    metrics = SimpleNamespace(e2e_latency=latency)
    values: dict[str, Any] = {"type": "message", "role": role, "metrics": metrics}
    if interrupted is not None:
        values["interrupted"] = interrupted
    return SimpleNamespace(**values)


def tool_output(*, is_error: bool = False) -> Any:
    return SimpleNamespace(type="function_call_output", is_error=is_error)


class FakeCaller:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.error = error

    async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((tool, args))
        if self.error:
            raise self.error
        return {}


def test_metrics_from_report() -> None:
    report = SimpleNamespace(
        room_id="RM_TEST123",
        chat_history=[
            message("assistant", latency=1.169),
            message("user"),
            message("assistant", latency=0.970, interrupted=True),
            message("assistant", latency=1.5, interrupted=False),
            tool_output(is_error=True),
            tool_output(is_error=False),
            SimpleNamespace(type="agent_handoff"),
        ],
    )
    assert metrics_from_report(report, CallState(tool_failures=2)) == {
        "session_id": "RM_TEST123",
        "response_time_samples": 3,
        "agent_answers": 3,
        "overlaps": 1,
        "tool_errors": 1,
        "tool_failures": 2,
        "response_time_median_ms": 1169,
        "response_time_max_ms": 1500,
    }


def test_metrics_without_measurements_keep_zero_counts() -> None:
    report = SimpleNamespace(room_id="RM_TEST123", chat_history=[message("user")])
    result = metrics_from_report(report, CallState())
    assert result == {
        "session_id": "RM_TEST123",
        "response_time_samples": 0,
        "agent_answers": 0,
        "overlaps": 0,
        "tool_errors": 0,
        "tool_failures": 0,
    }


@pytest.mark.parametrize("latency", [None, 0, -1, True, "1.2", float("nan"), float("inf")])
def test_invalid_latencies_are_ignored(latency: Any) -> None:
    report = SimpleNamespace(
        room_id="RM_TEST123", chat_history=[message("assistant", latency=latency)]
    )
    result = metrics_from_report(report)
    assert result["response_time_samples"] == 0
    assert "response_time_median_ms" not in result
    assert "response_time_max_ms" not in result


@pytest.mark.parametrize("room_id", [None, "", "Firma XY", "x" * 121, "../test", 12])
def test_invalid_session_id_is_omitted(room_id: Any) -> None:
    report = SimpleNamespace(room_id=room_id, chat_history=[])
    assert metrics_from_report(report)["session_id"] is None


def test_broken_history_is_treated_as_empty() -> None:
    class BrokenReport:
        room_id = "RM_TEST123"

        @property
        def chat_history(self) -> Any:
            raise RuntimeError("TEST kaputt")

    result = metrics_from_report(BrokenReport())
    assert result["agent_answers"] == 0 and result["session_id"] == "RM_TEST123"


async def test_report_sends_metrics_and_ignores_missing_report() -> None:
    caller = FakeCaller()
    report = SimpleNamespace(room_id="RM_TEST123", chat_history=[message("assistant", latency=1)])
    assert await report_call_quality(caller, report, CallState()) == "stored"
    assert caller.calls == [
        (
            "report_call_quality",
            {
                "session_id": "RM_TEST123",
                "response_time_samples": 1,
                "agent_answers": 1,
                "overlaps": 0,
                "tool_errors": 0,
                "tool_failures": 0,
                "response_time_median_ms": 1000,
                "response_time_max_ms": 1000,
            },
        )
    ]
    assert await report_call_quality(None, report) == "off"
    assert await report_call_quality(caller, None) == "empty"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ToolRejected("rejected", "abgelehnt"), "rejected"),
        (ToolsUnavailable("n8n weg"), "unavailable"),
        (RuntimeError("TEST kaputt"), "error"),
    ],
)
async def test_report_never_raises(error: Exception, expected: str) -> None:
    report = SimpleNamespace(room_id="RM_TEST123", chat_history=[])
    assert await report_call_quality(FakeCaller(error), report) == expected


@pytest.fixture(autouse=True)
def _clean_maps():
    session_tags._STATES.clear()
    session_tags._QUALITY_CLIENTS.clear()
    yield
    session_tags._STATES.clear()
    session_tags._QUALITY_CLIENTS.clear()


class FakeTagger:
    def __init__(self) -> None:
        self.tags: list[str] = []

    def add(self, tag: str, *, metadata: object = None) -> None:
        self.tags.append(tag)


async def test_session_end_sends_quality_report_once() -> None:
    caller = FakeCaller()
    report = SimpleNamespace(room_id="RM_TEST123", chat_history=[message("assistant")])
    ctx = SimpleNamespace(
        job=SimpleNamespace(id="AJ_TEST1"),
        tagger=FakeTagger(),
        make_session_report=lambda: report,
    )
    call = parse_metadata(make_metadata(), room_name=ROOM)
    tag_session_start(ctx, make_settings(), call, CallState())
    register_quality_client(ctx, caller)
    await on_session_end(ctx)
    assert ctx.tagger.tags[-1] == "outcome:not_logged"
    assert len(caller.calls) == 1 and caller.calls[0][0] == "report_call_quality"
    await on_session_end(ctx)
    assert len(caller.calls) == 1


async def test_quality_failure_does_not_skip_tags() -> None:
    ctx = SimpleNamespace(
        job=SimpleNamespace(id="AJ_TEST1"),
        tagger=FakeTagger(),
        make_session_report=lambda: (_ for _ in ()).throw(RuntimeError("TEST kaputt")),
    )
    call = parse_metadata(make_metadata(), room_name=ROOM)
    tag_session_start(ctx, make_settings(), call, CallState())
    register_quality_client(ctx, FakeCaller())
    await on_session_end(ctx)
    assert "role:outbound" in ctx.tagger.tags
    assert "outcome:not_logged" in ctx.tagger.tags


def test_main_registers_quality_only_for_real_clients() -> None:
    import inspect

    source = inspect.getsource(main._run_call)
    assert source.count("register_quality_client(ctx, client)") == 1
    assert source.index("register_quality_client(ctx, client)") > source.index(
        "client = ToolsClient("
    )
    inbound = inspect.getsource(main._run_inbound)
    assert inbound.count("register_quality_client(ctx, tools_client)") == 1
