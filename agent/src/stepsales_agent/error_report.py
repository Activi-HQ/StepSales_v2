"""Technische Fehler eines Gesprächs sammeln und am Ende an n8n melden (#697).

Sonst stehen sie nur in den LiveKit-Logs. n8n schreibt sie ins Fehler-Log, „Alert“ meldet sie.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any

logger = logging.getLogger("stepsales.errors")

MAX_ERRORS = 10
# Links, E-Mail-Adressen, Werte in '…' und Ziffernfolgen (auch „0151 234-5678“)
_PRIVATE = re.compile(r"\w+://\S+|\S+@\S+|'[^']*'|\+?\d[\d ()/.-]{2,}\d")


class ErrorCollector(logging.Handler):
    """Sammelt alle Einträge ab Stufe ERROR, eigene und die von LiveKit.

    Nur der feste Meldungstext und der Name des Fehlertyps, nie die eingesetzten Werte oder der
    Fehlertext: Dort können Angaben aus dem Gespräch stehen.
    """

    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self.counts: Counter[str] = Counter()
        logging.getLogger().addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        exc = record.exc_info[0].__name__ if record.exc_info and record.exc_info[0] else ""
        # Nach „: “ und ab Zeile 2 setzen LiveKit und asyncio den Text der Ausnahme ein.
        fixed = re.split(r": |\n", str(record.msg), maxsplit=1)[0]
        text = _PRIVATE.sub("…", fixed)[:150]
        line = f"{record.name}: {text}" + (f" ({exc})" if exc else "")
        if line in self.counts or len(self.counts) < MAX_ERRORS:
            self.counts[line] += 1

    async def report(self, client: Any, *, test: bool) -> None:
        """Am Gesprächsende. Wirft nie: Auflegen und Ergebnis gehen vor."""
        logging.getLogger().removeHandler(self)
        if not self.counts:
            return
        try:
            # Kopie: Andere Threads (LiveKit) können noch mitten im Eintragen sein.
            counts = dict(self.counts)
            errors = [f"{line} ×{n}" if n > 1 else line for line, n in counts.items()]
            await client.call("report_error", {"errors": errors, "test": test})
        except Exception as exc:  # noqa: BLE001
            logger.warning("errors not reported: %s", type(exc).__name__)
