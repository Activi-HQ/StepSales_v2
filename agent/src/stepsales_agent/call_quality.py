"""Kennzahlen zur Gesprächsqualität am Gesprächsende (#313).

Die Werte entstehen nur aus dem Session-Bericht im Agent-Prozess und aus dem Code-Zustand.
Der Bericht selbst enthält das Transkript und verlässt den Prozess nie.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

from .n8n_client import ToolRejected, ToolsUnavailable
from .sales_agent import CallState

logger = logging.getLogger("stepsales.call_quality")

QUALITY_TOOL = "report_call_quality"
_SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{1,120}$")


def _count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


def _latency_ms(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    return max(1, round(value * 1000))


def _median(values: list[int]) -> int:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return round((ordered[middle - 1] + ordered[middle]) / 2)


def _session_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if _SESSION_ID.match(text) else None


def metrics_from_report(report: Any, state: CallState | None = None) -> dict[str, Any]:
    try:
        history = list(getattr(report, "chat_history", None) or [])
    except Exception:  # noqa: BLE001
        logger.warning("could not read session report history", exc_info=True)
        history = []

    latencies: list[int] = []
    agent_answers = 0
    overlaps = 0
    tool_errors = 0
    for entry in history:
        kind = getattr(entry, "type", None)
        if kind == "message":
            if getattr(entry, "role", None) == "assistant":
                agent_answers += 1
            if getattr(entry, "interrupted", False) is True:
                overlaps += 1
            metrics = getattr(entry, "metrics", None)
            latency = _latency_ms(getattr(metrics, "e2e_latency", None))
            if latency is not None:
                latencies.append(latency)
        elif kind == "function_call_output" and getattr(entry, "is_error", False) is True:
            tool_errors += 1

    result: dict[str, Any] = {
        "session_id": _session_id(getattr(report, "room_id", None)),
        "response_time_samples": len(latencies),
        "agent_answers": agent_answers,
        "overlaps": overlaps,
        "tool_errors": tool_errors,
        "tool_failures": _count(getattr(state, "tool_failures", 0)),
    }
    if latencies:
        result["response_time_median_ms"] = _median(latencies)
        result["response_time_max_ms"] = max(latencies)
    return result


async def report_call_quality(
    client: Any, report: Any, state: CallState | None = None
) -> str:
    if client is None:
        return "off"
    if report is None:
        return "empty"
    try:
        metrics = metrics_from_report(report, state)
        await client.call(QUALITY_TOOL, metrics)
    except ToolRejected as exc:
        logger.warning("call quality rejected", extra={"code": exc.code})
        return "rejected"
    except ToolsUnavailable:
        logger.warning("call quality not stored: webhook unavailable")
        return "unavailable"
    except Exception:  # noqa: BLE001
        logger.warning("call quality not stored", exc_info=True)
        return "error"
    return "stored"
