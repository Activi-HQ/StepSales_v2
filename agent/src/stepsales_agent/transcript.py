"""Transkript am Gesprächsende an n8n schicken (#483, ADR-0035).

Vertrag der Datei: docs/contracts/transkript-ablage.md. n8n prüft, schreibt nach R2 und
antwortet wie der Inbound-Webhook. Ein Fehler hier ändert nie das Ergebnis des Anrufs.

Was nicht mitgeht: Systemanweisungen, Argumente und Ergebnisse von Werkzeugen (dort stehen
Telefonnummer, E-Mail, Preise). Von einem Werkzeugaufruf bleibt nur der Name.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any, Protocol

from .n8n_client import ToolRejected, ToolsUnavailable

logger = logging.getLogger("stepsales.transcript")

TRANSCRIPT_VERSION = 1
TRANSCRIPT_TOOL = "store_transcript"
MAX_ITEMS = 1000
MAX_TEXT = 4000
# n8n und das Dashboard nehmen höchstens 1.000.000 Bytes; etwas Abstand für den Umschlag.
MAX_BYTES = 900_000
ROLES = {"assistant": "agent", "user": "user"}


class _Caller(Protocol):
    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]: ...


def _iso(ts: Any) -> str | None:
    if not isinstance(ts, int | float) or isinstance(ts, bool) or ts <= 0:
        return None
    try:
        stamp = datetime.fromtimestamp(ts, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
    return stamp.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def transcript_items(history: Iterable[Any]) -> list[dict[str, Any]]:
    """Wortmeldungen und Namen der Werkzeugaufrufe in Gesprächsreihenfolge."""
    items: list[dict[str, Any]] = []
    for entry in history:
        kind = getattr(entry, "type", None)
        at = _iso(getattr(entry, "created_at", None))
        if kind == "message":
            role = ROLES.get(str(getattr(entry, "role", "")))
            text = getattr(entry, "text_content", None)
            if role is None or not isinstance(text, str) or not text.strip():
                continue  # system/developer: Anweisungen gehören nicht in die Ablage
            items.append({"role": role, "text": text.strip()[:MAX_TEXT], "at": at})
        elif kind == "function_call":
            name = getattr(entry, "name", None)
            if isinstance(name, str) and name:
                items.append({"role": "tool", "text": name[:120], "at": at})
    if len(items) > MAX_ITEMS:
        # Das Ende zählt mehr als der Anfang (Ergebnis, Vereinbarung): die neuesten bleiben.
        logger.warning("transcript shortened", extra={"transcript_dropped": len(items) - MAX_ITEMS})
        return items[-MAX_ITEMS:]
    return items


def fit_to_size(items: list[dict[str, Any]], limit: int = MAX_BYTES) -> list[dict[str, Any]]:
    """Kürzt von vorn, bis die Einträge als JSON unter die Grenze passen, und lässt dabei nicht
    mehr weg als nötig. Sonst lehnte n8n das ganze Gespräch ab (too_large) und nichts wäre
    abgelegt (Graphify, PR #485). Der letzte Eintrag bleibt immer."""
    # Größe je Eintrag einmal messen; +2 für „, “ zwischen den Einträgen, +2 für die Klammern.
    sizes = [len(json.dumps(item, ensure_ascii=False).encode("utf-8")) + 2 for item in items]
    total = sum(sizes) + 2
    start = 0
    while start < len(items) - 1 and total > limit:
        total -= sizes[start]
        start += 1
    if start:
        logger.warning("transcript shortened", extra={"transcript_dropped": start})
        return items[start:]
    return items


class TranscriptRecorder:
    """Merkt sich die Session, sobald es sie gibt; liest den Verlauf erst am Ende."""

    def __init__(self) -> None:
        self._session: Any = None
        self.started_at = datetime.now(tz=UTC)

    def attach(self, session: Any) -> None:
        self._session = session

    def items(self) -> list[dict[str, Any]]:
        if self._session is None:
            return []
        try:
            return transcript_items(self._session.history.items)
        except Exception:  # noqa: BLE001 - das Ablegen darf das Auflegen nie stören
            logger.exception("could not read session history")
            return []


async def store_transcript(
    client: _Caller | None,
    recorder: TranscriptRecorder,
    *,
    test: bool,
    test_only: bool,
) -> str:
    """Schickt das Transkript an n8n. Gibt den Ausgang als Wort zurück und wirft nie.

    ``test_only`` (Voreinstellung an, bis Frist und Hinweis im Gespräch entschieden sind, #4):
    Gespräche, die keine Testgespräche sind, verlassen den Agent nicht.
    """
    if client is None:
        return "off"
    if test_only and not test:
        return "skipped_not_test"
    items = fit_to_size(recorder.items())
    if not items:
        return "empty"
    stamp = "milliseconds"
    args = {
        "version": TRANSCRIPT_VERSION,
        "started_at": recorder.started_at.isoformat(timespec=stamp).replace("+00:00", "Z"),
        "ended_at": datetime.now(tz=UTC).isoformat(timespec=stamp).replace("+00:00", "Z"),
        "test": test,
        "items": items,
    }
    try:
        await client.call(TRANSCRIPT_TOOL, args)
    except ToolRejected as exc:
        # kein Text des Gesprächs im Log, nur der Code der Ablehnung
        logger.warning("transcript rejected", extra={"code": exc.code})
        return "rejected"
    except ToolsUnavailable:
        logger.warning("transcript not stored: webhook unavailable")
        return "unavailable"
    except Exception:  # noqa: BLE001 - das Ablegen darf das Auflegen nie stören
        logger.exception("transcript not stored")
        return "error"
    logger.info("transcript stored", extra={"transcript_items": len(items)})
    return "stored"
