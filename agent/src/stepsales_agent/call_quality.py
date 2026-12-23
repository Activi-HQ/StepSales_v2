"""Kennzahlen zur Gesprächsqualität je Anruf (#313).

Am Gesprächsende werden nur Zahlen und die LiveKit-Session-ID gebildet und über den
Tools-Webhook als ``report_call_quality`` an n8n geschickt. Es gehen niemals Nachrichteninhalte,
Namen, Nummern oder Lead-Daten hinaus.

Quellen (livekit-agents 1.8.13, im Paket geprüft):
- ``SessionReport.room_id`` = ``ctx.job.room.sid`` (``RM_…``)
- ``SessionReport.chat_history.items``: ``ChatMessage`` mit ``role`` und ``metrics["e2e_latency"]``
  (Sekunden, nur wenn eine Nutzeräußerung vorausging); ``FunctionCallOutput.is_error``
- Code-Zustand ``CallState``: ``tool_failures`` und die hier gezählten ``overlaps``
"""

from __future__ import annotations

import logging
import math
import re
import statistics
from typing import Any

from .sales_agent import CallState

logger = logging.getLogger("stepsales.quality")

# LiveKit-Raum-IDs beginnen mit RM_. Nur dieses Format verlässt den Prozess.
_SESSION_ID = re.compile(r"^RM_[A-Za-z0-9_-]{1,64}$")


def note_agent_state(state: CallState, new_state: Any) -> None:
    """Zustand der Agentin für die Überlappungszählung merken (Code-Zustand)."""
    state.agent_speaking = new_state == "speaking"


def note_user_state(state: CallState, new_state: Any, old_state: Any = None) -> None:
    """Zählt, wie oft die Person zu sprechen beginnt, während die Agentin spricht.

    Das ist eine Überlappung, keine bewiesene Unterbrechung: GPT-Live beendet seinen Turn
    selbst, und das SDK wertet Dazwischenreden dort nicht als Unterbrechung (#313).
    """
    if new_state == "speaking" and old_state != "speaking" and state.agent_speaking:
        state.overlaps += 1


def build_quality_args(report: Any, state: CallState) -> dict[str, Any]:
    """Bildet die Argumente für ``report_call_quality`` aus Session-Bericht und Code-Zustand."""
    latencies_ms: list[float] = []
    assistant_messages = 0
    tool_errors = 0
    history = getattr(report, "chat_history", None)
    items = getattr(history, "items", None) or []
    for item in items:
        kind = getattr(item, "type", None)
        if kind == "message" and getattr(item, "role", None) == "assistant":
            assistant_messages += 1
            metrics = getattr(item, "metrics", None)
            if isinstance(metrics, dict):
                value = metrics.get("e2e_latency")
                if (
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    and value >= 0
                ):
                    latencies_ms.append(float(value) * 1000.0)
        elif kind == "function_call_output" and getattr(item, "is_error", False) is True:
            tool_errors += 1

    args: dict[str, Any] = {
        "response_ms_count": len(latencies_ms),
        "assistant_messages": assistant_messages,
        "overlaps": max(0, int(getattr(state, "overlaps", 0))),
        "tool_errors": tool_errors,
        "tool_failures": max(0, int(getattr(state, "tool_failures", 0))),
    }
    # Ohne Messwert bleiben Median und Maximum leer (weg lassen, nicht 0).
    if latencies_ms:
        args["response_ms_median"] = int(round(statistics.median(latencies_ms)))
        args["response_ms_max"] = int(round(max(latencies_ms)))
    raw_id = getattr(report, "room_id", None)
    if isinstance(raw_id, str) and _SESSION_ID.match(raw_id):
        args["livekit_session_id"] = raw_id
    return args


async def report_call_quality(ctx: Any, state: CallState, client: Any | None) -> None:
    """Schickt die Kennzahlen am Gesprächsende. Wirft nie und bricht kein Gespräch ab."""
    if client is None:
        return
    try:
        report = ctx.make_session_report()
    except Exception:  # noqa: BLE001 - Qualitätsmeldung darf nichts abbrechen
        logger.warning("quality report skipped: session report unavailable", exc_info=True)
        return
    try:
        await client.call("report_call_quality", build_quality_args(report, state))
    except Exception as exc:  # noqa: BLE001 - auch ein Webhook-Fehler beendet kein Gespräch
        logger.warning("quality report not sent: %s", type(exc).__name__)
