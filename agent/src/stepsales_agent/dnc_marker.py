"""Merkmal ``dnc_pending`` am LiveKit-Raum (#532).

Problem: Erkennt ``dnc_guard`` einen Sperrwunsch, nachdem das Modell ein anderes Ergebnis
gespeichert hat, und scheitert das Hochstufen am Gesprächsende, blieb das alte Ergebnis stehen.

Lösung: Der Agent legt das Merkmal in den Raum-Metadaten ab, sobald er den Sperrwunsch erkennt,
also bevor feststeht, ob n8n das Ergebnis annimmt. So übersteht es auch ein hart beendetes
Beenden des Jobs. LiveKit schickt die Raum-Daten im Webhook ``room_finished`` mit; der Workflow
„StepSales – LiveKit-Ereignisse“ prüft dann Lead und Anruf und trägt eine fehlende Sperre nach.
Kam das Ergebnis an, findet er nichts zu tun; das Merkmal wird deshalb nie zurückgenommen.

Session Tags taugen dafür nicht: Sie stehen nur im Session-Bericht, kein Webhook bringt sie mit.

Regeln: nur Call-ID und Lead-ID, keine Namen, Nummern oder Gesprächsinhalte. Ein Fehler hier
bricht nie ein Gespräch ab und hält das Auflegen höchstens ``MARK_TIMEOUT_S`` auf.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from livekit import api

logger = logging.getLogger("stepsales.dnc_marker")

MARK_TIMEOUT_S = 3.0
METADATA_KEY = "dnc_pending"


class DncMarker:
    def __init__(self, ctx: Any, client: Any, *, call_id: str, enabled: bool = True) -> None:
        self._ctx = ctx
        self._client = client
        self._call_id = call_id
        self._enabled = enabled
        self._written: dict[str, str] | None = None
        self._task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()

    def schedule(self, technical: dict[str, str]) -> None:
        """Im Gespräch, aus einem synchronen Ereignis: im Hintergrund ablegen. Jede weitere Äußerung
        holt einen gescheiterten Versuch oder einen neu zugeordneten Lead nach; steht das Merkmal
        schon richtig, schreibt ``ensure`` nichts."""
        if not self._enabled or not technical.get("dnc_detected"):
            return
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self.ensure(technical))

    async def ensure(self, technical: dict[str, str]) -> None:
        """Legt das Merkmal ab, falls es fehlt oder der Lead inzwischen ein anderer ist
        (Inbound: Zuordnung erst im Gespräch). Wirft nie."""
        if not self._enabled or not technical.get("dnc_detected"):
            return
        try:
            # eine Frist für Warten und Schreiben: das Auflegen wartet darauf
            await asyncio.wait_for(self._write(), MARK_TIMEOUT_S)
        except Exception:  # noqa: BLE001 - Merkmal ist die zweite Sicherung, nie ein Abbruch
            logger.exception("dnc marker not stored")

    async def _write(self) -> None:
        async with self._lock:
            marker = {"call_id": self._call_id, "lead_id": getattr(self._client, "lead_id", "")}
            if marker == self._written:
                return
            # update_room_metadata ersetzt den ganzen Wert: vorhandene Angaben mitnehmen
            value = json.dumps(self._existing() | {METADATA_KEY: marker})
            await self._ctx.api.room.update_room_metadata(
                api.UpdateRoomMetadataRequest(room=self._ctx.room.name, metadata=value)
            )
            self._written = marker

    def _existing(self) -> dict[str, Any]:
        """Vorhandene Raum-Metadaten, wenn sie ein JSON-Objekt sind; sonst leer. Im Repo setzt sie
        sonst niemand (Stand #532); die Sperre geht vor einem Wert ohne JSON-Objekt."""
        try:
            data = json.loads(self._ctx.room.metadata or "{}")
        except (AttributeError, TypeError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}
