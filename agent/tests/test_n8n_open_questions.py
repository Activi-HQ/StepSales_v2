"""#611: Offene Fragen am Anruf speichern und im Tagesbericht nennen. Alle Daten fiktiv."""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_tagesbericht import WINDOW
from test_n8n_workflows import CALL, LEAD, REQ


@pytest.fixture(scope="module")
def code() -> str:
    return extract_js(load_src("agent-tools.ts"), "Outcome: decide")


def _decide(
    code: str,
    call: dict[str, Any] | None = None,
    lead: dict[str, Any] | None = None,
    **extra: Any,
) -> dict:
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=9,
        key="call-TEST-0001:log_call_outcome:9",
        args={"outcome": "closed", "summary": "Rückfrage zu Rabatt."} | extra,
    )
    return first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(timezone="Europe/Berlin"),
                "Get lead": [dict(LEAD) | (lead or {})],
                "Find call": [dict(CALL) | (call or {})],
            },
        )
    )


def test_questions_are_cleaned_limited_and_stored_on_the_call(code: str) -> None:
    out = _decide(
        code,
        open_questions=[
            "Gibt es Mengenrabatt ab 1.250.000,00 Euro?",
            "- Gibt es Mengenrabatt ab 1.250.000,00 Euro?",
            "Bitte an test@example.invalid oder +49 30 1234567?",
            "Nummer 0171–2345678, www.example.invalid/job oder Stand 23.12.2026 10:00?",
            "Rufen Sie 612.345.678 an?",
            "",
            5,
            *[f"Zusatzfrage {i}?" for i in range(10)],
        ],
    )
    assert out["_action"] == "store"
    lines = out["_questions"].split("\n")
    assert lines[0] == "Gibt es Mengenrabatt ab 1.250.000,00 Euro?"
    assert lines[1] == "Bitte an test@example.invalid oder [Nummer entfernt]?"
    assert lines[2] == "Nummer [Nummer entfernt], [Link entfernt] oder Stand 23.12.2026 10:00?"
    assert lines[3] == "Rufen Sie [Nummer entfernt] an?"
    assert len(lines) == 5
    assert "test@example.invalid" in out["_questions"]
    assert "0171" not in out["_questions"]
    assert out["_response"]["ok"] is True


def test_links_are_removed_without_touching_email_domains(code: str) -> None:
    out = _decide(
        code,
        open_questions=[
            "Antwort an test@example.invalid?",
            "Mail an test@www.example.invalid?",
            "Link https://example.invalid/job/123 ist tot?",
            "Seite www.example.invalid/job pruefen?",
            "Nackte Domain firma.de/anfrage pruefen?",
        ],
    )
    assert out["_questions"].split("\n") == [
        "Antwort an test@example.invalid?",
        "Mail an test@www.example.invalid?",
        "Link [Link entfernt] ist tot?",
        "Seite [Link entfernt] pruefen?",
        "Nackte Domain [Link entfernt] pruefen?",
    ]
    out = _decide(code, open_questions=["Shop shop.firma.de/preise bitte?"])
    assert out["_questions"] == "Shop [Link entfernt] bitte?"


def test_redaction_happens_before_length_limit(code: str) -> None:
    urls = " ".join(f"https://example.invalid/{'a' * 700}{i}" for i in range(4))
    question = f"Siehe {urls} und schreibe an test@example.invalid?"
    out = _decide(code, open_questions=[question])
    assert out["_questions"] == (
        "Siehe [Link entfernt] [Link entfernt] [Link entfernt] [Link entfernt] "
        "und schreibe an test@example.invalid?"
    )


def test_questions_over_300_chars_stay_complete_and_total_is_10000(code: str) -> None:
    long_question = "Warum " + "sehr " * 100 + "?"
    assert len(long_question) > 300
    assert _decide(code, open_questions=[long_question])["_questions"] == long_question

    out = _decide(code, open_questions=["A" * 6_000, "B" * 6_000])
    lines = out["_questions"].split("\n")
    assert len(out["_questions"]) == 10_000
    assert lines[0] == "A" * 6_000
    assert lines[1].endswith("…")


def test_grouped_amounts_without_currency_are_kept_and_phone_numbers_still_removed(
    code: str,
) -> None:
    out = _decide(
        code,
        open_questions=[
            "Gibt es Rabatt ab 1.000.000?",
            "Preis 1.000.000?",
            "1.250.000,00 Euro?",
            "Ab 1.000.000 Stück?",
            "Rufen Sie 612.345.678 an?",
        ],
    )
    assert out["_action"] == "store"
    assert out["_questions"].split("\n") == [
        "Gibt es Rabatt ab 1.000.000?",
        "Preis 1.000.000?",
        "1.250.000,00 Euro?",
        "Ab 1.000.000 Stück?",
        "Rufen Sie [Nummer entfernt] an?",
    ]
    for q, expected in (
        ("Unter 030.123.456?", "Unter [Nummer entfernt]?"),
        (
            "Preis von meiner Telefonnummer 612.345.678?",
            "Preis von meiner Telefonnummer [Nummer entfernt]?",
        ),
        ("Rabatt für meine Nummer 612.345.678?", "Rabatt für meine Nummer [Nummer entfernt]?"),
        ("Preis für 1.250.000?", "Preis für 1.250.000?"),
        ("Preis fuer 1.250.000?", "Preis fuer 1.250.000?"),
    ):
        assert _decide(code, open_questions=[q])["_questions"] == expected


def test_retry_of_logged_call_writes_open_questions_again(code: str) -> None:
    out = _decide(
        code,
        call={"id": "recCALL0000000001", "Ergebnis": "offer_promised"},
        open_questions=["Gibt es Rabatt?"],
    )
    assert out["_action"] == "done"
    assert out["_call_id"] == "recCALL0000000001"
    assert out["_questions"] == "Gibt es Rabatt?"
    assert out["_response"]["data"]["already_logged"] is True
    src = load_src("agent-tools.ts")
    js = extract_js(src, "Outcome: open questions")
    answer = first_json(run_node(js, nodes={"Outcome: decide": [out]}))
    assert answer == {"id": "recCALL0000000001", "Offene Fragen": "Gibt es Rabatt?"}
    assert ".add(outcomeResult)\n  .to(outcomeQuestions.to(outcomeStoreQuestions))" in src


def test_retry_without_questions_stays_plain_done(code: str) -> None:
    out = _decide(code, call={"id": "recCALL0000000001", "Ergebnis": "offer_promised"})
    assert out == {
        "_action": "done",
        "_response": {
            "ok": True,
            "data": {"stored": False, "already_logged": True, "outcome": "offer_promised"},
        },
    }


def test_empty_or_missing_questions_are_allowed(code: str) -> None:
    for extra in ({}, {"open_questions": []}, {"open_questions": None}, {"open_questions": "x"}):
        out = _decide(code, **extra)
        assert out["_action"] == "store"
        assert "_questions" not in out and "Offene Fragen" not in out
        assert out["_response"]["data"]["stored"] is True


def test_dnc_upgrade_carries_the_questions_too(code: str) -> None:
    out = _decide(
        code,
        call={"Ergebnis": "callback_agreed", "Zusammenfassung": "Rückruf Do"},
        outcome="dnc_requested",
        open_questions=["Bis wann gilt das Angebot?"],
    )
    assert out["Ergebnis"] == "dnc_requested"
    assert out["_questions"] == "Bis wann gilt das Angebot?"


def test_missing_airtable_field_never_costs_the_outcome_or_the_report() -> None:
    src = load_src("agent-tools.ts")
    store = src[src.index("name: 'Outcome: store call'") :][:900]
    assert "ignoreFields: '_action,_lead,_log,_teamLog,_response,_questions'" in store
    questions = src[src.index("name: 'Outcome: store open questions'") :][:500]
    assert "onError: 'continueRegularOutput'" in questions
    nodes = {
        "Outcome: decide": [{"_questions": "Preis?"}],
        "Outcome: store call": [{"id": "recCALL0000000001"}],
    }
    js = extract_js(src, "Outcome: open questions")
    assert first_json(run_node(js, nodes=nodes)) == {
        "id": "recCALL0000000001",
        "Offene Fragen": "Preis?",
    }
    assert run_node(js, nodes=nodes | {"Outcome: decide": [{}]}) == []
    report = load_src("tagesbericht.ts")
    calls = report[report.index("name: 'Find calls'") : report.index("const findOpenQuestions")]
    assert "Offene Fragen" not in calls
    block = report[report.index("name: 'Find open questions'") :][:200]
    assert "onError: 'continueRegularOutput'" in block
    text = _report(
        Find_calls=[{"id": "c1", "Ergebnis": "closed"}],
        Find_open_questions=[{"error": "Unknown field name"}],
    )["text"]
    assert "Offene Fragen: nicht lesbar." in text and "Anrufe" in text


def _report(**nodes: list[dict[str, Any]]) -> dict[str, Any]:
    src = load_src("tagesbericht.ts")
    base: dict[str, list[dict[str, Any]]] = {
        "Report window": [WINDOW],
        "Load config": config_rows(telegram_chat_id="-100123", alarm_email="a@example.invalid"),
        "Find calls": [],
        "Find offers": [],
        "Find payments": [],
        "Find errors": [],
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return first_json(run_node(extract_js(src, "Build report"), nodes=base))


def test_tagesbericht_lists_unique_new_questions_and_keeps_them_complete() -> None:
    long_question = "Bitte erklären: " + "sehr " * 80 + "?"
    assert len(long_question) > 300
    calls = [
        {
            "id": "c1",
            "Ergebnis": "closed",
            "Offene Fragen": "Gibt es Mengenrabatt?\r\nBis wann gilt es?",
        },
        {"id": "c2", "Ergebnis": "closed", "Offene Fragen": "gibt es mengenrabatt?"},
        {
            "id": "c3",
            "Ergebnis": "closed",
            "Offene Fragen": "Kann man später wechseln? Schreib an test@example.invalid?",
        },
        {"id": "c4", "Ergebnis": "closed", "Offene Fragen": "Gilt A&B <b>so</b>?"},
        {"id": "c5", "Ergebnis": "closed", "Offene Fragen": long_question},
        {"id": "c6", "Ergebnis": "closed", "Testdaten": True, "Offene Fragen": "Nur Testfrage?"},
    ]
    out = _report(Find_open_questions=calls)
    text = out["text"]
    assert "Offene Fragen (neu im Zeitraum):" in text
    assert text.count("Gibt es Mengenrabatt?") == 1
    assert "• Bis wann gilt es?" in text
    assert "• Kann man später wechseln? Schreib an test@example.invalid?" in text
    assert f"• {long_question}" in text
    assert "Nur Testfrage?" not in text
    assert "recTEST" not in text and "call-TEST" not in text
    # HTML für Telegram bleibt escapt, auch in Fragen
    assert "Gilt A&B <b>so</b>?" in text
    assert "Gilt A&amp;B &lt;b&gt;so&lt;/b&gt;?" in out["telegram_text"]


def test_tagesbericht_shows_max_ten_questions_and_leaves_old_report_unchanged() -> None:
    many = [
        {"id": f"c{i}", "Ergebnis": "closed", "Offene Fragen": f"Frage {i}?"} for i in range(12)
    ]
    text = _report(Find_open_questions=many)["text"]
    assert text.count("• Frage ") == 10
    assert "… und 2 weitere offene Fragen." in text
    plain = _report(Find_calls=[{"id": "c1", "Ergebnis": "closed"}])["text"]
    assert "Offene Fragen" not in plain
