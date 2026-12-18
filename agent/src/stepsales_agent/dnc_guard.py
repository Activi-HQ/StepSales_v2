"""Code-Sicherung für „nicht mehr anrufen“ (AGENTS.md §5, Issue #28, #516).

Problem (Sprach-Simulation #28): GPT-Live sagt „ich speichere das“, legt die Person aber
sofort auf, kommt ``log_call_outcome`` nicht mehr an, und der Lead würde wieder angerufen.

Lösung: Die Äußerungen der angerufenen Person werden auf eindeutige Sperrwünsche geprüft.
Hat das Modell kein Ergebnis oder ein anderes als ``dnc_requested`` gespeichert, meldet der
Fallback am Gesprächsende ``dnc_requested`` (n8n stuft das Ergebnis dann hoch, #516).

Geprüft wird Teilsatz für Teilsatz (getrennt an Satzzeichen und Kommas). Ein Teilsatz zählt,
wenn er einen Sperrwunsch enthält und keine Einschränkung im selben Teilsatz ihn aufhebt (nur
heute, an dieser Nummer, „Sie müssen nicht …“, Bewerber oder Kollegen, zitiert, Bedingung).
Einschränkungen, die erst im nächsten Teilsatz folgen („…, bevor Sie das Angebot schicken“,
„…, wir rufen Sie an“), heben nur einen weichen Wunsch auf, nicht „nie wieder“ oder „in
Zukunft nicht mehr“. „Kein Interesse“ allein zählt nicht (Entscheidung Denis 2026-12-17, E1,
#503). Die Sätze aus der Tiefenprüfung vom 2026-12-17 und aus dem Review von PR #531 stehen
als Tabelle in ``tests/test_dnc_guard.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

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
# Wunsch, den auch ein Nachsatz nicht aufhebt.
_STRONG = re.compile(r"\bnie\b|\bkeinesfalls\b|in\s+zukunft")
_LIST = r"(ihrer|eurer|der|dem|ihrem|eurem)\s+\w*(liste|datenbank|verteiler|kartei|system)"
_DATA_CHANGE = re.compile(
    r"\b(neu\s+anlegen|ändern|korrigier\w*|stimmt\s+nicht|falsch)\b|\banzeige"
)


@dataclass(frozen=True)
class _Rule:
    match: re.Pattern[str]
    needs: re.Pattern[str] | None = None
    forbids: re.Pattern[str] | None = None


def _r(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


_RULES = [
    # „nicht mehr anrufen“, „rufen Sie (mich) (bitte) nie wieder an“, „nicht mehr kontaktieren“
    _Rule(_r(rf"({_NEVER_AGAIN})\s+(\w+\s+){{0,2}}?{_CALL}")),
    _Rule(
        _r(
            rf"\b(rufen|ruft|ruf)\s+(sie|ihr)?\s*(\w+\s+){{0,5}}?({_NEVER_AGAIN})"
            rf"\s+(\w+\s+){{0,2}}?an\b"
        )
    ),
    # „Rufen Sie mich/uns (bitte) nicht an“: Objekt Pflicht
    _Rule(_r(r"\b(rufen|ruft|ruf)\s+(sie|ihr)\s+(mich|uns)\s+(bitte\s+)?(auch\s+)?nicht\s+an\b")),
    _Rule(_r(rf"\bkontaktieren\s+sie\s+(\w+\s+){{0,3}}?({_NEVER_AGAIN})\b")),
    _Rule(
        _r(
            r"\b(möchten?|will|wollen|wünsche?n?)\s+(\w+\s+){0,3}?nicht\s+(mehr\s+)?"
            r"(angerufen|kontaktiert)\s+werden"
        )
    ),
    # „keine (weiteren) Anrufe“ nur als Wunsch, nicht als Bericht („kamen keine Anrufe“)
    _Rule(
        _r(r"\bkeine\s+(weiteren\s+)?(werbe)?anrufe\b"),
        needs=_r(r"\b(bitte|möchten?|will|wollen|wünsche?n?|danke|von\s+ihnen|erhalten|mehr)\b"),
        forbids=_r(r"\b(kamen|kommen|kam|bekommen|bekamen|gab|gibt|entgegen)\b"),
    ),
    _Rule(_r(r"\b(unterlassen|verbitte)\s+(sie\s+)?(\w+\s+){0,3}?(weitere|diese)?\s*anrufe")),
    _Rule(_r(r"\bhören\s+sie\s+auf\b.*\ban(zu)?ruf")),
    _Rule(_r(r"\blassen\s+sie\s+(mich|uns)\s+(bitte\s+)?in\s+ruhe\b")),
    # Sperrliste nur als Bitte, nicht als Erwähnung
    _Rule(
        _r(r"\b(sperrliste|werbesperre|robinsonliste)\b"),
        needs=_r(r"\b(setzen|tragen|nehmen|aufnehmen|eintragen)\s+sie\b"),
    ),
    _Rule(_r(r"\bwiderspreche\w*\b.*\b(werbung|nutzung|verarbeitung)\b")),
    # Herausnehmen aus Liste, Datenbank, Verteiler, System
    _Rule(
        _r(
            r"\b(nehmen|tragen|streichen|löschen|entfernen)\s+sie\s+(bitte\s+)?"
            r"(mich|uns|unsere\s+firma)\s+(bitte\s+)?(\w+\s+){0,4}?(aus|raus|heraus|von)\b"
        )
    ),
    _Rule(
        _r(
            r"\b(mich|uns|unsere\s+(nummer|firma|daten))\s+(bitte\s+)?(\w+\s+){0,3}?"
            rf"(von|aus)\s+{_LIST}"
        ),
        needs=_r(r"\b(nehmen|streichen|löschen|entfernen|austragen|raus)\b"),
    ),
    _Rule(_r(r"\btragen\s+sie\s+(mich|uns)\s+(bitte\s+)?aus\b")),
    _Rule(
        _r(
            r"\b(sperren|streichen|löschen)\s+sie\s+(bitte\s+)?(mich|uns)\b"
            r"(?!\s+(den|die|das|ein|eine)\b)"
        )
    ),
    # Nummer oder Daten löschen, aber nicht ändern und nicht die Anzeige
    _Rule(
        _r(
            r"\b(sperren|streichen|löschen|entfernen)\s+sie\s+(bitte\s+)?(meine|unsere)\s+"
            r"(telefon)?(nummer|daten|kontaktdaten|firma)\b"
            r"|\b(meine|unsere)\s+(telefon)?(nummer|daten|kontaktdaten)\s+(bitte\s+)?"
            r"(löschen|streichen)"
            r"|\b(meine|unsere)\s+(telefon)?(nummer|daten|kontaktdaten)\s+(\w+\s+){0,2}?"
            r"gelöscht\s+werden"
            r"|\bdass\s+sie\s+(meine|unsere)\s+(telefon)?(nummer|daten)\s+löschen"
        ),
        forbids=_DATA_CHANGE,
    ),
]

# Einschränkungen im selben Teilsatz, die jeden Sperrwunsch aufheben.
_SAME_CLAUSE_VETO = re.compile(
    "|".join(
        [
            r"\b(heute|morgen|diese\s+woche|nächste\s+woche|im\s+moment)\b",
            r"(?<!nicht )\bgerade\b",
            r"\bvor\s+\d",
            r"\b(an|unter)\s+dieser\s+nummer\b",
            r"\bdurchwahl\b",
            r"\b(müssen|brauchen)\s+(\w+\s+){0,3}?nicht\b",
            r"\b(bewerber\w*|kandidat\w*|kollege|kollegin|kollegen)\b",
            r"\b(man\s+soll|hat\s+gesagt|sagte|meinte)\b",
            r"^\s*wenn\b",
        ]
    ),
    re.IGNORECASE,
)
# Einschränkungen im nächsten Teilsatz, die nur einen weichen Wunsch aufheben.
_NEXT_CLAUSE_VETO = re.compile(
    r"\b(bevor|erst\s+wenn|solange|bis\s+(ich|wir|sie))\b|\bdurchwahl\b"
    r"|\b(ich|wir)\s+(rufe|rufen|melde|melden)\b",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"[.!?;]+")
_CLAUSE = re.compile(r",+")


def _wish(clause: str) -> bool:
    for rule in _RULES:
        if not rule.match.search(clause):
            continue
        if rule.needs is not None and not rule.needs.search(clause):
            continue
        if rule.forbids is not None and rule.forbids.search(clause):
            continue
        return True
    return False


def detects_dnc(text: str | None) -> bool:
    """True, wenn ein Teilsatz einen eindeutigen Wunsch enthält, nicht mehr angerufen zu werden,
    und keine Einschränkung ihn aufhebt."""
    if not text:
        return False
    for sentence in _SENTENCE.split(" ".join(text.split())):
        clauses = [c.strip().lower() for c in _CLAUSE.split(sentence)]
        for i, clause in enumerate(clauses):
            follow = clauses[i + 1] if i + 1 < len(clauses) else ""
            # Ein Wunsch über ein Komma hinweg („Hören Sie auf, hier anzurufen“, „Keine weiteren
            # Anrufe, danke“): dann gilt der Nachsatz als Teil des Wunsches.
            if clause and _wish(clause):
                unit, after = clause, follow
            elif clause and follow and _wish(clause + ", " + follow):
                unit, after = clause + ", " + follow, clauses[i + 2] if i + 2 < len(clauses) else ""
            else:
                continue
            if _SAME_CLAUSE_VETO.search(unit):
                continue
            if after and _NEXT_CLAUSE_VETO.search(after) and not _STRONG.search(unit):
                continue
            return True
    return False


DNC_FALLBACK_REASON = (
    "Code-Sicherung: Die Person hat im Gespräch gebeten, nicht mehr angerufen zu werden; "
    "das Modell hat dieses Ergebnis nicht gespeichert."
)
