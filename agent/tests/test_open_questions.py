"""#611: Offene Fragen werden bereinigt, begrenzt und nur bei Inhalt mitgesendet."""

from __future__ import annotations

import time

from test_sales_agent_tools import FakeClient, _agent

from stepsales_agent.open_questions import (
    MAX_OPEN_QUESTIONS,
    OPEN_QUESTIONS_MAX_CHARS,
    clean_open_questions,
)


def test_clean_trims_dedupes_and_drops_invalid() -> None:
    assert clean_open_questions(
        [
            "  Gibt es einen Mengenrabatt?  ",
            "- Gibt es einen Mengenrabatt?",
            "",
            "   ",
            None,
            42,
            "Kann man die Laufzeit verlängern?",
        ]
    ) == ["Gibt es einen Mengenrabatt?", "Kann man die Laufzeit verlängern?"]
    assert clean_open_questions("keine Liste") == []
    assert clean_open_questions(None) == []


def test_clean_removes_links_and_phone_numbers_but_keeps_dates_emails_and_amounts() -> None:
    assert clean_open_questions(
        [
            "Antwort an test@example.invalid?",
            "Mail an test@www.example.invalid?",
            "Link https://example.invalid/job/123 ist tot?",
            "Seite www.example.invalid/job pruefen?",
            "Nackte Domain firma.de/anfrage pruefen?",
        ]
    ) == [
        "Antwort an test@example.invalid?",
        "Mail an test@www.example.invalid?",
        "Link [Link entfernt] ist tot?",
        "Seite [Link entfernt] pruefen?",
        "Nackte Domain [Link entfernt] pruefen?",
    ]
    assert clean_open_questions(
        [
            "Shop shop.firma.de/preise bitte?",
            "Bitte unter +49 30 1234567 zurückrufen?",
            "Oder +49-30-1234567 / 0171.2345678?",
        ]
    ) == [
        "Shop [Link entfernt] bitte?",
        "Bitte unter [Nummer entfernt] zurückrufen?",
        "Oder [Nummer entfernt]?",
    ]
    kept = [
        "Gilt der Preis ab 2026-12-23?",
        "Rückruf am 15.01.2027 10:00 Uhr?",
        "Rabatt ab 1.250.000 Euro?",
    ]
    assert clean_open_questions(kept) == kept
    # Gruppierte Beträge mit Betrags-/Mengenwort davor bleiben; ohne Kontext gilt Telefonnummer.
    assert clean_open_questions(
        [
            "Rufen Sie 612.345.678 an?",
            "Ab 1.000.000 Stück?",
            "Gibt es Rabatt ab 1.000.000?",
            "Preis 1.000.000?",
            "Budget 1.250.000 Euro?",
        ]
    ) == [
        "Rufen Sie [Nummer entfernt] an?",
        "Ab 1.000.000 Stück?",
        "Gibt es Rabatt ab 1.000.000?",
        "Preis 1.000.000?",
        "Budget 1.250.000 Euro?",
    ]
    assert clean_open_questions(["Preis für 1.250.000?", "Preis fuer 1.250.000?"]) == [
        "Preis für 1.250.000?",
        "Preis fuer 1.250.000?",
    ]
    assert clean_open_questions(
        [
            "Preis von meiner Telefonnummer 612.345.678?",
            "Rabatt für meine Nummer 612.345.678?",
        ]
    ) == [
        "Preis von meiner Telefonnummer [Nummer entfernt]?",
        "Rabatt für meine Nummer [Nummer entfernt]?",
    ]
    assert clean_open_questions(["Bei 1.250.000,00 Euro?"]) == ["Bei 1.250.000,00 Euro?"]
    assert clean_open_questions(["Unter 030.123.456?", "Unter 49.301.234.567?"]) == [
        "Unter [Nummer entfernt]?"
    ]
    assert clean_open_questions(["Unter 0171–2345678?", "Oder 0171−234−5678?"]) == [
        "Unter [Nummer entfernt]?",
        "Oder [Nummer entfernt]?",
    ]


def test_redaction_happens_before_length_limit() -> None:
    urls = " ".join(f"https://example.invalid/{'a' * 700}{i}" for i in range(4))
    cleaned = clean_open_questions([f"Siehe {urls} und schreibe an test@example.invalid?"])
    assert cleaned == [
        "Siehe [Link entfernt] [Link entfernt] [Link entfernt] [Link entfernt] "
        "und schreibe an test@example.invalid?"
    ]


def test_very_long_input_stays_fast() -> None:
    start = time.perf_counter()
    cleaned = clean_open_questions(["a." * 50_000])
    assert time.perf_counter() - start < 1
    assert len(cleaned) == 1
    assert len(cleaned[0]) == OPEN_QUESTIONS_MAX_CHARS and cleaned[0].endswith("…")


def test_clean_limits_count_and_total_length() -> None:
    many = [f"Frage Nummer {i}?" for i in range(10)]
    assert len(clean_open_questions(many)) == MAX_OPEN_QUESTIONS

    # Über 300 Zeichen bleiben vollständig erhalten.
    long_question = "Warum " + "sehr " * 100 + "?"
    assert len(long_question) > 300
    assert clean_open_questions([long_question]) == [long_question]

    # Das Gesamtbudget gilt für alle Fragen zusammen, inklusive Zeilenumbrüchen.
    cleaned = clean_open_questions(["A" * 6_000, "B" * 6_000])
    joined = "\n".join(cleaned)
    assert len(joined) == OPEN_QUESTIONS_MAX_CHARS
    assert cleaned[0] == "A" * 6_000
    assert cleaned[1].endswith("…")


async def test_log_call_outcome_sends_cleaned_questions() -> None:
    client = FakeClient({"log_call_outcome": {"stored": True}})
    agent, state = _agent(client)
    await agent.log_call_outcome(
        None,
        outcome="closed",
        summary="Rückfrage zu Rabatt.",
        open_questions=["Gibt es Rabatt für test@example.invalid?", "  "],
    )
    tool, args = client.calls[0]
    assert tool == "log_call_outcome"
    assert args["open_questions"] == ["Gibt es Rabatt für test@example.invalid?"]
    assert state.outcome_logged is True


async def test_log_call_outcome_accepts_empty_and_omits_field() -> None:
    client = FakeClient({"log_call_outcome": {"stored": True}})
    agent, _ = _agent(client)
    await agent.log_call_outcome(
        None, outcome="closed", summary="Alles beantwortet.", open_questions=[]
    )
    assert "open_questions" not in client.calls[0][1]
