"""Sicherung für den Wunsch nach einem Menschen (#637), analog zu ``dnc_guard``.

Legt die Person nach dem Wunsch auf, kommt ``log_call_outcome`` nicht mehr an. Der Code merkt sich
darum selbst: die Zusage der Agentin (fester, freigegebener Satz) und den eindeutigen Wunsch.
"""

from __future__ import annotations

import re

# Freigegebener Wortlaut (Denis, 2026-12-22, 17:08 Uhr). Der Prompt benutzt dieselbe Konstante.
HUMAN_PROMISE = "Gern, ein Kollege meldet sich bei Ihnen."

_PROMISE = re.compile(r"\bein\s+kollege\s+meldet\s+sich\b", re.IGNORECASE)
# shortcut: nur „Mensch“ und „echter Mitarbeiter“ u. Ä.; „mit einem Mitarbeiter“ erkennt das
# Modell und dann der Satz der Agentin. Erweitern, wenn Transkripte verlorene Wünsche zeigen.
_PERSON = (
    r"einen?m?\s+(\w+\s+)?(menschen|(echten|richtigen|realen)\s+(mitarbeiter|kollegen|berater))\b"
)
_WISH = re.compile(
    r"\b(will|wollen|möchten?|würden?|lieber|kann\s+ich|könnte\s+ich|können\s+wir|können\s+sie"
    r"|verbinden\s+sie|geben\s+sie)\b.*\b" + _PERSON,
    re.IGNORECASE,
)
_TALK = re.compile(r"\b(sprechen|reden|telefonieren|verbinden|geben)\b", re.IGNORECASE)
# Frage nach der KI oder Bezug auf andere Menschen, kein Wunsch
_VETO = re.compile(
    r"\b(ob|einstellen|suchen|finden|brauchen)\b|\bnicht\s+mit\s+einem\s+menschen\b",
    re.IGNORECASE,
)


def detects_human_request(role: str | None, text: str | None) -> bool:
    if not text:
        return False
    if role == "assistant":
        return bool(_PROMISE.search(" ".join(text.split())))
    if role != "user":
        return False
    return any(
        _WISH.search(s) and _TALK.search(s) and not _VETO.search(s)
        for s in re.split(r"[.!?;]+", " ".join(text.split()))
    )
