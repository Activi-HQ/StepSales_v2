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

_EMAIL = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# Telefonähnliche Folgen: mindestens 7 Ziffern; Bindestriche und Punkte erlaubt, ISO-Daten bleiben.
_PHONE = re.compile(r"(?<![\w])(?!\d{4}-\d{2}-\d{2}(?!\d))\+?\d[\d\s/().-]{5,}\d")


def _redact(text: str) -> str:
    text = _EMAIL.sub("[E-Mail entfernt]", text)
    text = _URL.sub("[Link entfernt]", text)

    def phone(match: re.Match[str]) -> str:
        return (
            "[Nummer entfernt]"
            if sum(ch.isdigit() for ch in match.group(0)) >= 7
            else match.group(0)
        )

    return _PHONE.sub(phone, text)


def clean_open_questions(value: Any) -> list[str]:
    """Bereinigte, eindeutige Fragen in Reihenfolge; ungültige Eingaben werden verworfen."""
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        text = " ".join(_redact(item).split())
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
