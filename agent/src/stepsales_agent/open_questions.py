"""Offene Fragen aus dem Gespräch (#611): bereinigt und begrenzt.

Die Agentin gibt sie mit ``log_call_outcome`` weiter. Der Code prüft Typ, Länge und Anzahl und
entfernt Links und Telefonnummern. E-Mail-Adressen bleiben im Klartext (Entscheidung Owner,
2026-12-24). Namen kann der Code nicht zuverlässig erkennen; die Agentin wird im Tool-Text
angewiesen, keine zu nennen (AGENTS.md §7).
"""

from __future__ import annotations

import re
from typing import Any

MAX_OPEN_QUESTIONS = 5
OPEN_QUESTIONS_MAX_CHARS = 10_000

# Links mit Protokoll, www. oder reiner Domain; keine Domain innerhalb einer E-Mail-Adresse.
_URL = re.compile(
    r"(?<![@\w.-])(?:https?://|www\.|(?:[a-z0-9-]+\.)+[a-z]{2,})\S*",
    re.IGNORECASE,
)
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


def _truncate(text: str, limit: int) -> str:
    """Kürzt an einer Wortgrenze und kennzeichnet die Kürzung mit einem Auslassungszeichen."""
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit == 1:
        return "…"
    cut = text[: limit - 1].rstrip()
    head, sep, _ = cut.rpartition(" ")
    if sep and head:
        cut = head.rstrip()
    return cut + "…"


def clean_open_questions(value: Any) -> list[str]:
    """Bereinigte, eindeutige Fragen in Reihenfolge; ungültige Eingaben werden verworfen."""
    if not isinstance(value, list):
        return []
    out: list[str] = []
    used = 0
    for item in value:
        if not isinstance(item, str):
            continue
        text = " ".join(_redact(item).split())
        text = re.sub(r"^[-*•]\s*", "", text).strip()
        if not text:
            continue
        remaining = OPEN_QUESTIONS_MAX_CHARS - used - (1 if out else 0)
        if remaining <= 0:
            break
        if len(text) > remaining:
            if remaining < 2:
                break
            text = _truncate(text, remaining)
        if any(existing.casefold() == text.casefold() for existing in out):
            continue
        used += (1 if out else 0) + len(text)
        out.append(text)
        if len(out) >= MAX_OPEN_QUESTIONS:
            break
    return out
