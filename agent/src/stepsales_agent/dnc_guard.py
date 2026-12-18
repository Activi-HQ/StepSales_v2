"""Code-Sicherung für „nicht mehr anrufen“ (AGENTS.md §5, Issue #28, #516).

Problem (Sprach-Simulation #28): GPT-Live sagt „ich speichere das“, legt die Person aber
sofort auf, kommt ``log_call_outcome`` nicht mehr an, und der Lead würde wieder angerufen.

Lösung: Die Äußerungen der angerufenen Person werden auf eindeutige Sperrwünsche geprüft.
Hat das Modell kein Ergebnis oder ein anderes als ``dnc_requested`` gespeichert, meldet der
Fallback am Gesprächsende ``dnc_requested`` (n8n stuft das Ergebnis dann hoch, #516).

Geprüft wird Satz für Satz: Ein Satz zählt, wenn er einen Sperrwunsch enthält und keine
Einschränkung, die ihn aufhebt (nur heute, nur an dieser Nummer, „Sie müssen nicht …“,
Bewerber oder Kollegen als Handelnde, Bedingungen). „Kein Interesse“ allein zählt nicht
(Entscheidung Denis 2026-12-17, E1, #503). Die Sätze aus der Tiefenprüfung vom 2026-12-17
stehen als Tabelle in ``tests/test_dnc_guard.py``.
"""

from __future__ import annotations

import re

# Verben „anrufen“ in den üblichen Formen, auch getrennt („rufen Sie … an“).
_CALL = (
    r"(an(zu)?ruf(en|t|e)?|angerufen|kontaktier\w*|"
    r"(rufen|ruft|ruf)\s+(sie\s+|ihr\s+|du\s+)?(\w+\s+){0,5}?an)"
)
# Verneinung für die Zukunft.
_NEVER_AGAIN = (
    r"(nicht|nie|keinesfalls)\s+(mehr|wieder|nochmal|noch\s+(ein)?mal|erneut|länger)"
    r"|nie\b"
)

_POSITIVE = [
    # „nicht mehr anrufen“, „rufen Sie (mich) (bitte) nie wieder an“, „nicht mehr kontaktieren“
    rf"({_NEVER_AGAIN})\s+(\w+\s+){{0,2}}?{_CALL}",
    rf"\b(rufen|ruft|ruf)\s+(sie|ihr|du)?\s*(\w+\s+){{0,5}}?({_NEVER_AGAIN})\s+(\w+\s+){{0,2}}?an\b",
    rf"\b(kontaktieren)\s+sie\s+(\w+\s+){{0,3}}?({_NEVER_AGAIN})\b",
    r"\b(möchten?|will|wollen|wünsche?n?)\s+(\w+\s+){0,3}?nicht\s+(mehr\s+)?(angerufen|kontaktiert)"
    r"\s+werden",
    r"\bkeine\s+(weiteren\s+)?(werbe)?anrufe\b",
    r"\b(unterlassen|verbitte)\s+(sie\s+)?(\w+\s+){0,3}?(weitere|diese)?\s*anrufe",
    r"\bhören\s+sie\s+auf\b.*\ban(zu)?ruf",
    r"\blassen\s+sie\s+(mich|uns)\s+(bitte\s+)?in\s+ruhe\b",
    r"\b(sperrliste|werbesperre|robinsonliste)\b",
    r"\bwiderspreche\w*\b.*\b(werbung|nutzung|verarbeitung)\b",
    # Herausnehmen aus Liste, Datenbank, Verteiler, System
    r"\b(nehmen|tragen|streichen|löschen|entfernen)\s+sie\s+(bitte\s+)?(mich|uns|unsere\s+firma)"
    r"\s+(bitte\s+)?(\w+\s+){0,4}?(aus|raus|heraus|von)\b",
    r"\btragen\s+sie\s+(mich|uns)\s+(bitte\s+)?aus\b",
    r"\b(sperren|streichen|löschen)\s+sie\s+(bitte\s+)?(mich|uns)\b(?!\s+(den|die|das|ein|eine)\b)",
    r"\b(sperren|streichen|löschen|entfernen)\s+sie\s+(bitte\s+)?(meine|unsere)\s+"
    r"(telefon)?(nummer|daten|kontaktdaten)\b",
    r"\b(löschen|streichen|entfernen)\s+sie\s+(bitte\s+)?(meine|unsere)\s+(firma|daten|nummer)\b",
    r"\b(meine|unsere)\s+(telefon)?(nummer|daten|kontaktdaten)\s+(bitte\s+)?(löschen|streichen)",
    r"\b(meine|unsere)\s+(telefon)?(nummer|daten|kontaktdaten)\s+(\w+\s+){0,2}?gelöscht\s+werden",
    r"\bdass\s+sie\s+(meine|unsere)\s+(telefon)?(nummer|daten)\s+löschen",
]

# Einschränkungen, die einen Satz aufheben.
_VETO = [
    # nur zeitweise oder an einer anderen Nummer
    r"\b(heute|morgen|diese\s+woche|nächste\s+woche|gerade|im\s+moment)\b",
    r"\b(bevor|erst\s+wenn|solange|bis\s+(ich|wir|sie))\b",
    r"\bvor\s+\d",
    r"\b(an|unter)\s+dieser\s+nummer\b",
    r"\bdurchwahl\b",
    r"\b(ich|wir)\s+(melde|melden|rufe|rufen)\b",
    # „Sie müssen nicht mehr anrufen, schicken Sie …“
    r"\b(müssen|brauchen)\s+(\w+\s+){0,3}?nicht\b",
    # andere handeln oder werden zitiert
    r"\b(bewerber\w*|kandidat\w*|kollege|kollegin|kollegen)\b",
    r"\b(man\s+soll|hat\s+gesagt|sagte|meinte)\b",
    r"\b(kamen|kommen|kam|bekommen|bekamen|gab|gibt)\b",
    # Bedingung statt Wunsch
    r"^\s*wenn\b|,\s*wenn\b",
    # eigene Handlung in der Vergangenheit („wir haben … von der Liste genommen“)
    r"\b(ich|wir)\s+(habe|haben|hatte|hatten)\b",
    # Daten ändern statt löschen, Anzeige statt Kontakt
    r"\b(neu\s+anlegen|ändern|korrigier\w*|stimmt\s+nicht|falsch)\b",
    r"\banzeige\b",
]

_POS = re.compile("|".join(f"(?:{p})" for p in _POSITIVE), re.IGNORECASE)
_NEG = re.compile("|".join(f"(?:{p})" for p in _VETO), re.IGNORECASE)
_SENTENCE = re.compile(r"[.!?;]+")


def detects_dnc(text: str | None) -> bool:
    """True, wenn ein Satz des Textes einen eindeutigen Wunsch enthält, nicht mehr angerufen zu
    werden, und keine Einschränkung ihn aufhebt."""
    if not text:
        return False
    for sentence in _SENTENCE.split(" ".join(text.split())):
        s = sentence.strip().lower()
        if s and _POS.search(s) and not _NEG.search(s):
            return True
    return False


DNC_FALLBACK_REASON = (
    "Code-Sicherung: Die Person hat im Gespräch gebeten, nicht mehr angerufen zu werden; "
    "das Modell hat dieses Ergebnis nicht gespeichert."
)
