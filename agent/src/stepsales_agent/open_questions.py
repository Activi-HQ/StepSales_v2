"""Offene Fragen aus dem Gespräch (#611): nur kurze, bereinigte Fragen ohne Personendaten.

Die Agentin gibt sie mit ``log_call_outcome`` weiter. Der Code prüft Typ, Länge und Anzahl und
entfernt erkennbare E-Mail-Adressen, Links und Telefonnummern. Namen kann der Code nicht
zuverlässig erkennen; die Agentin wird im Tool-Text angewiesen, keine zu nennen (AGENTS.md §7).
"""

from __future__ import annotations

import re
from typing import Any

MAX_OPEN_QUESTIONS = 5
OPEN_QUESTION_MAX = 300
# Vor den Mustern kürzen: E-Mail und Telefon laufen sonst bei sehr langem Text quadratisch.
_RAW_MAX = 2000

_EMAIL = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# Datum (2026-12-23, 23.12.2026) bleibt; gruppierte Beträge werden im Callback erkannt.
# Sonst telefonähnliche Folgen mit mindestens 7 Ziffern, auch mit Punkten und langen Strichen.
_DATE_OR_PHONE = re.compile(
    r"(?<!\w)(?:(?P<date>(?:20\d{2}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.20\d{2})(?![.-]?\d))"
    r"|\+?\d[\d\s/().,\u2010-\u2015\u2212-]{5,}\d)"
)
_AMOUNT = re.compile(r"^[1-9]\d{0,2}(?:\.\d{3}){2,}(?:,\d{1,2})?$")
_AMOUNT_AFTER = re.compile(r"^\s?(?:€|Euro\b|EUR\b|Stück\b)")
_AMOUNT_BEFORE = re.compile(
    r"(?:Rabatt|Preis|Budget|Betrag|kostet|Menge|Anzahl|Summe)"
    r"(?:\s+(?:ab|von|bis|über|unter|für|fuer|ca\.?|etwa|rund|circa))?\s*$",
    re.IGNORECASE,
)


def _redact(text: str) -> str:
    text = _EMAIL.sub("[E-Mail entfernt]", text)
    text = _URL.sub("[Link entfernt]", text)

    def phone(match: re.Match[str]) -> str:
        found = match.group(0)
        if match.group("date") or sum(ch.isdigit() for ch in found) < 7:
            return found
        if _AMOUNT.fullmatch(found):
            before = text[max(0, match.start() - 40) : match.start()]
            after = text[match.end() : match.end() + 20]
            if _AMOUNT_AFTER.match(after) or _AMOUNT_BEFORE.search(before):
                return found
        return "[Nummer entfernt]"

    return _DATE_OR_PHONE.sub(phone, text)


def clean_open_questions(value: Any) -> list[str]:
    """Bereinigte, eindeutige Fragen in Reihenfolge; ungültige Eingaben werden verworfen."""
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        text = " ".join(_redact(item[:_RAW_MAX]).split())
        text = re.sub(r"^[-*•]\s*", "", text).strip()
        if not text:
            continue
        if len(text) > OPEN_QUESTION_MAX:
            text = text[: OPEN_QUESTION_MAX - 1].rstrip() + "…"
        if any(existing.casefold() == text.casefold() for existing in out):
            continue
        out.append(text)
        if len(out) >= MAX_OPEN_QUESTIONS:
            break
    return out
