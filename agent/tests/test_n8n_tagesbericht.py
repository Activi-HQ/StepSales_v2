"""Tagesbericht (#64, ADR-0019): Zeitraum und Kennzahlen aus Airtable, Telegram-sicherer Text."""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

WINDOW = {
    "from": "2026-11-24T23:00:00.000Z",
    "to": "2026-11-25T23:00:00.000Z",
    "label": "25.11.2026",
}


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("tagesbericht.ts")


@pytest.mark.parametrize(
    ("now", "frm", "to", "label"),
    [
        # Donnerstag 26.11. → Mittwoch 25.11. (Berlin = UTC+1)
        (
            "2026-11-26T07:30:00+01:00",
            "2026-11-24T23:00:00.000Z",
            "2026-11-25T23:00:00.000Z",
            "25.11.2026",
        ),
        # Montag 30.11. → Freitag 27.11. bis Sonntag 29.11.
        (
            "2026-11-30T07:30:00+01:00",
            "2026-11-26T23:00:00.000Z",
            "2026-11-29T23:00:00.000Z",
            "27.11.–29.11.2026",
        ),
    ],
)
def test_window_is_previous_day_or_weekend(
    src: str, now: str, frm: str, to: str, label: str
) -> None:
    out = first_json(run_node(extract_js(src, "Report window"), now=now))
    assert out == {"from": frm, "to": to, "label": label}


def _report(src: str, **nodes: list[dict[str, Any]]) -> dict[str, Any]:
    base: dict[str, list[dict[str, Any]]] = {
        "Report window": [WINDOW],
        "Load config": config_rows(telegram_chat_id="-100123", alarm_email="alarm@example.com"),
        "Find calls": [],
        "Find offers": [],
        "Find payments": [],
        "Find errors": [],
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return first_json(run_node(extract_js(src, "Build report"), nodes=base))


def test_empty_day_still_reports(src: str) -> None:
    out = _report(src)
    assert out["subject"] == "StepSales Tagesbericht 25.11.2026"
    assert "Anrufe: 0" in out["text"]
    assert "Ergebnisse: –" in out["text"]
    assert out["telegram_chat"] == "-100123"
    assert out["mail_to"] == "alarm@example.com"


def test_counts_separate_test_data_and_compute_averages(src: str) -> None:
    calls = [
        {"id": "c1", "Ergebnis": "offer_promised", "Dauer Sek": 240, "Typ": "erstgespraech"},
        {"id": "c2", "Ergebnis": "no_answer", "Typ": "erstgespraech"},
        {"id": "c3", "Ergebnis": "no_interest", "Dauer Sek": 60, "Typ": "inbound"},
        {"id": "c4", "Ergebnis": "closed", "Dauer Sek": 600, "Testdaten": True},
    ]
    offers = [{"id": "o1", "Endpreis": 1490}, {"id": "o2", "Endpreis": 990, "Testdaten": True}]
    pays = [{"id": "p1", "Betrag erhalten": 1773.1}]
    errors = [
        {"id": "e1", "Zeit": "2026-11-25T10:00:00.000Z", "Stufe": "error"},
        {"id": "e2", "Zeit": "2026-11-25T11:00:00.000Z", "Stufe": "warn", "Erledigt": True},
        {"id": "e3", "Zeit": "2026-11-20T10:00:00.000Z", "Stufe": "critical"},  # alt, aber offen
        {"id": "e4", "Zeit": "2026-11-25T12:00:00.000Z", "Stufe": "error", "Testdaten": True},
    ]
    text = _report(
        src, Find_calls=calls, Find_offers=offers, Find_payments=pays, Find_errors=errors
    )["text"]
    assert "Anrufe: 3 (+1 Test) · davon eingehend 1" in text
    assert "Gespräche: 2 · Ø 2:30 min" in text
    assert "Ergebnisse: " in text and "no_answer 1" in text and "offer_promised 1" in text
    assert "Angebote: 1 (+1 Test) · 1.490,00 € netto" in text
    assert "Zahlungen: 1 · 1.773,10 €" in text
    assert "Fehler: 0 kritisch, 1 Fehler, 1 Warnungen · offen insgesamt: 2" in text


def test_telegram_text_is_html_escaped(src: str) -> None:
    calls = [{"id": "c1", "Ergebnis": "a<b>&c"}]
    out = _report(src, Find_calls=calls)
    assert "a&lt;b&gt;&amp;c 1" in out["telegram_text"]
    assert "a<b>&c 1" in out["text"]
    assert "parse_mode: 'HTML'" in src
