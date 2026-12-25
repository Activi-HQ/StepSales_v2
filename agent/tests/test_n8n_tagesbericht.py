"""Tagesbericht (#64, ADR-0019): Zeitraum und Kennzahlen aus Airtable, Telegram-sicherer Text.

#223: Kennzahlen und Hinweise je Kampagne.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

import pytest
from kampagne_fixture import GUIDE_ROW
from n8n_code import SRC_DIR, config_rows, extract_js, first_json, load_src, run_node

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


# ---- #223: Kennzahlen und Hinweise je Kampagne. Alle Daten sind fiktiv. -------------------------

TODAY = "2026-12-10T07:30:00+01:00"  # Donnerstag; „heute“ ist der 2026-12-10 in Europe/Berlin
WINDOW_K = {
    "from": "2026-12-08T23:00:00.000Z",
    "to": "2026-12-09T23:00:00.000Z",
    "label": "09.12.2026",
}
K1 = "recKAMPTEST00001"
K2 = "recKAMPTEST00002"
REPORT_WF = "StepSales – Tagesbericht"
# Inhalt von Produkt und Ziel: nur auf Gültigkeit geprüft, darf nirgends im Bericht stehen.
PRODUKT = "TEST Produkt GEHEIM-P."
ZIEL = "TEST Ziel GEHEIM-Z."
# Kein Testbetrieb: test_mode aus, Anzeigenummer gesetzt (fiktiv).
LIVE = {"test_mode": "false", "anzeigenummer": "+4930000000000"}


def camp(rec: str = K1, **changes: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": rec,
        "Kampagne": "TEST Kampagne Eins" if rec == K1 else "TEST Kampagne Zwei",
        "Kampagnen-ID": "TEST_K1" if rec == K1 else "TEST_K2",
        "Status": "Aktiv",
        "Produkt": PRODUKT,
        "Start": "2026-11-01",
        "Rechtsgrundlage": "uwg7_b2b_presumed_consent_job_ad",
    }
    for key, value in changes.items():
        if value is None:
            row.pop(key, None)
        else:
            row[key] = value
    return row


def guide(rec: str = K1, **changes: Any) -> dict[str, Any]:
    return {**GUIDE_ROW, "id": f"recLEITTEST{rec[-5:]}", "Kampagne": [rec], **changes}


def lead(n: int, rec: str = K1, **extra: Any) -> dict[str, Any]:
    return {"id": f"recTESTLEAD{n:06d}", "Kampagne": [rec], **extra}


def action(**changes: Any) -> dict[str, Any]:
    return {
        "id": "recAKTTEST000001",
        "Aktion": "TEST Winteraktion",
        "Kampagne": [K1],
        "Aktiv": True,
        "Gültig bis": "2026-12-12",
        **changes,
    }


def _camp_report(
    src: str,
    campaigns: list[dict[str, Any]] | None = None,
    *,
    guides: list[dict[str, Any]] | None = None,
    leads: list[dict[str, Any]] | None = None,
    actions: list[dict[str, Any]] | None = None,
    config: dict[str, str] | None = None,
    now: str = TODAY,
    **nodes: list[dict[str, Any]],
) -> dict[str, Any]:
    """Bericht mit Kampagnen. Vorgabe: Kampagne 1 läuft, hat einen Leitfaden und einen Lead;
    kein Testbetrieb."""
    base: dict[str, list[dict[str, Any]]] = {
        "Report window": [WINDOW_K],
        "Load config": config_rows(telegram_chat_id="-100123", **{**LIVE, **(config or {})}),
        "Find calls": [],
        "Find offers": [],
        "Find payments": [],
        "Find paid offers": [],
        "Find errors": [],
        "Find campaigns": [camp()] if campaigns is None else campaigns,
        "Find guides": [guide()] if guides is None else guides,
        "Find actions": actions or [],
        "Find dialable leads": [lead(1)] if leads is None else leads,
        "Find offerable channels": OFFERABLE,
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return first_json(run_node(extract_js(src, "Build report"), nodes=base, now=now))


def _keys(out: dict[str, Any]) -> list[str]:
    return [e["Kurztext"] for e in out["log_entries"]]


# --- ohne Kampagnen-Daten: wie bisher ------------------------------------------------------------

# Wortlaut des Berichts vor #223 für die Daten aus
# test_counts_separate_test_data_and_compute_averages, erzeugt mit dem Code-Node von main (4ea28dd).
LEGACY_TEXT = (
    "StepSales – Tagesbericht 25.11.2026\n"
    "\n"
    "Anrufe: 3 (+1 Test) · davon eingehend 1\n"
    "Gespräche: 2 · Ø 2:30 min\n"
    "Ergebnisse: offer_promised 1, no_answer 1, no_interest 1\n"
    "Angebote: 1 (+1 Test) · 1.490,00 € netto\n"
    "Zahlungen: 1 · 1.773,10 €\n"
    "Fehler: 0 kritisch, 1 Fehler, 1 Warnungen · offen insgesamt: 2\n"
    "\n"
    "Dashboard: https://vc.activi.io"
)
LEGACY_NODES: dict[str, list[dict[str, Any]]] = {
    "Find_calls": [
        {"id": "c1", "Ergebnis": "offer_promised", "Dauer Sek": 240, "Typ": "erstgespraech"},
        {"id": "c2", "Ergebnis": "no_answer", "Typ": "erstgespraech"},
        {"id": "c3", "Ergebnis": "no_interest", "Dauer Sek": 60, "Typ": "inbound"},
        {"id": "c4", "Ergebnis": "closed", "Dauer Sek": 600, "Testdaten": True},
    ],
    "Find_offers": [
        {"id": "o1", "Endpreis": 1490},
        {"id": "o2", "Endpreis": 990, "Testdaten": True},
    ],
    "Find_payments": [{"id": "p1", "Betrag erhalten": 1773.1}],
    "Find_errors": [
        {"id": "e1", "Zeit": "2026-11-25T10:00:00.000Z", "Stufe": "error"},
        {"id": "e2", "Zeit": "2026-11-25T11:00:00.000Z", "Stufe": "warn", "Erledigt": True},
        {"id": "e3", "Zeit": "2026-11-20T10:00:00.000Z", "Stufe": "critical"},
        {"id": "e4", "Zeit": "2026-11-25T12:00:00.000Z", "Stufe": "error", "Testdaten": True},
    ],
}


def test_report_without_campaign_nodes_is_word_for_word_as_before(src: str) -> None:
    """Fassung in n8n vor der Übernahme: Die neuen Nodes gibt es dort nicht."""
    out = _report(src, **LEGACY_NODES)
    assert out["text"] == LEGACY_TEXT
    assert out["log_entries"] == []


@pytest.mark.parametrize(
    "campaigns",
    [
        [],
        # Stand in Airtable am 2026-12-10: zwei Kampagnen im Status Entwurf, ohne Zahlen.
        [camp(K1, Status="Entwurf", Start=None), camp(K2, Status="Entwurf", Start=None)],
        [camp(K1, Status="Pausiert"), camp(K2, Status="Beendet", Ende="2026-11-30")],
    ],
)
def test_report_without_running_campaign_is_word_for_word_as_before(
    src: str, campaigns: list[dict[str, Any]]
) -> None:
    extra = {
        "Find_campaigns": campaigns,
        "Find_guides": [],
        "Find_actions": [action()],
        "Find_dialable_leads": [lead(1)],
        "Find_paid_offers": [],
    }
    out = _report(src, **LEGACY_NODES, **extra)
    assert out["text"] == LEGACY_TEXT
    assert out["log_entries"] == []


# --- Kennzahlen je Kampagne ----------------------------------------------------------------------


def test_running_campaign_is_listed_with_state_and_dialable_leads(src: str) -> None:
    out = _camp_report(
        src,
        [camp(Ende="2026-12-31")],
        leads=[lead(1), lead(2), lead(3, Testdaten=True)],
    )
    assert "Kampagnen (Zahlen für 09.12.2026, Zustand von heute):" in out["text"]
    assert (
        "• TEST Kampagne Eins (TEST_K1): läuft · Ende 31.12.2026 · wählbare Leads 2 (+1 Test)"
        in out["text"]
    )
    assert "  Anrufe 0 · Gespräche 0 · Angebote 0 · Zahlungen 0" in out["text"]
    assert "Hinweise:" not in out["text"]
    assert out["log_entries"] == []
    # Die Zeilen von bisher stehen unverändert davor, der Link zum Dashboard am Ende.
    assert out["text"].startswith("StepSales – Tagesbericht 09.12.2026\n\nAnrufe: 0\n")
    assert out["text"].endswith("\n\nDashboard: https://vc.activi.io")


def test_numbers_per_campaign_follow_the_campaign_link(src: str) -> None:
    calls = [
        {"id": "c1", "Ergebnis": "offer_promised", "Dauer Sek": 240, "Kampagne": [K1]},
        {"id": "c2", "Ergebnis": "no_answer", "Kampagne": [K1]},
        {"id": "c3", "Ergebnis": "closed", "Dauer Sek": 300, "Kampagne": [K2]},
        {"id": "c4", "Ergebnis": "closed", "Kampagne": [K1], "Testdaten": True},
        {"id": "c5", "Ergebnis": "no_interest", "Dauer Sek": 30},  # ohne Kampagne (Inbound)
        {"id": "c6", "Ergebnis": "no_answer", "Kampagne": ["recUNBEKANNT00001"]},
    ]
    offers = [
        {"id": "recOFFERTEST00001", "Endpreis": 1490, "Kampagne": [K1]},
        {"id": "recOFFERTEST00002", "Endpreis": 990, "Kampagne": [K1], "Testdaten": True},
    ]
    pays = [
        # Angebot von gestern, steht in „Find offers“
        {"id": "p1", "Betrag erhalten": 1773.1, "Angebot": ["recOFFERTEST00001"]},
        # Angebot von früher, kommt über „Find paid offers“
        {"id": "p2", "Betrag erhalten": 500, "Angebot": ["recOFFERTEST00009"]},
        {"id": "p3", "Betrag erhalten": 100},  # ohne Angebot: nur in der Summe oben
    ]
    out = _camp_report(
        src,
        [camp(K1), camp(K2, Status="Pausiert")],
        Find_calls=calls,
        Find_offers=offers,
        Find_payments=pays,
        Find_paid_offers=[{"id": "recOFFERTEST00009", "Kampagne": [K2]}],
    )
    text = out["text"]
    assert "Anrufe: 5 (+1 Test)" in text  # Summe oben zählt alle, auch ohne Kampagne
    assert "Zahlungen: 3 · 2.373,10 €" in text
    assert "• TEST Kampagne Eins (TEST_K1): läuft · wählbare Leads 1" in text
    assert (
        "  Anrufe 2 (+1 Test) · Gespräche 1 · Angebote 1 (+1 Test) · 1.490,00 € netto"
        " · Zahlungen 1 · 1.773,10 €" in text
    )
    # Pausierte Kampagne mit Zahlen im Zeitraum: im Bericht, ohne wählbare Leads, ohne Hinweis.
    assert "• TEST Kampagne Zwei (TEST_K2): läuft nicht (Status Pausiert)\n" in text
    assert "  Anrufe 1 · Gespräche 1 · Angebote 0 · Zahlungen 1 · 500,00 €" in text
    assert "recUNBEKANNT" not in text
    assert out["log_entries"] == []


@pytest.mark.parametrize(
    ("changes", "state"),
    [
        ({"Status": "Test"}, "läuft nur für Testdaten · wählbare Leads 1"),
        ({"Rechtsgrundlage": None}, "läuft nicht (Rechtsgrundlage fehlt)"),
        ({"Start": None}, "läuft nicht (Start fehlt)"),
        ({"Start": "2026-12-11"}, "läuft noch nicht (Start 2026-12-11)"),
        ({"Ende": "2026-12-09"}, "läuft nicht (Ende vorbei)"),
        ({"Status": "Beendet"}, "läuft nicht (Status Beendet)"),
    ],
)
def test_state_of_a_campaign_names_the_reason(
    src: str, changes: dict[str, Any], state: str
) -> None:
    calls = [{"id": "c1", "Ergebnis": "no_answer", "Kampagne": [K1]}]
    out = _camp_report(src, [camp(**changes)], Find_calls=calls)
    assert f"• TEST Kampagne Eins (TEST_K1): {state}\n" in out["text"]
    # Nur eine Kampagne, die für echte Leads läuft, bekommt Hinweise.
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_campaign_in_test_status_gets_no_hints(src: str) -> None:
    """Hinweise gibt es nur für Kampagnen, die für echte Leads laufen (Status Aktiv)."""
    out = _camp_report(
        src,
        [camp(Status="Test", Ende="2026-12-12")],
        guides=[],
        leads=[],
        actions=[action()],
    )
    assert (
        "• TEST Kampagne Eins (TEST_K1): läuft nur für Testdaten · Ende 12.12.2026" in out["text"]
    )
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_campaigns_are_sorted_by_priority_and_capped(src: str) -> None:
    campaigns = [
        camp(f"recKAMPTEST{i:05d}", **{"Kampagnen-ID": f"TEST_K{i:02d}", "Priorität": 30 - i})
        for i in range(12)
    ]
    guides = [guide(c["id"]) for c in campaigns]
    leads = [lead(i, c["id"]) for i, c in enumerate(campaigns)]
    text = _camp_report(src, campaigns, guides=guides, leads=leads)["text"]
    listed = [line for line in text.split("\n") if line.startswith("• ")]
    assert len(listed) == 10
    assert "(TEST_K11)" in listed[0] and "(TEST_K10)" in listed[1]
    assert "… und 2 weitere Kampagnen im Dashboard." in text


def test_leads_with_used_up_attempts_are_not_dialable(src: str) -> None:
    leads = [lead(1, Versuche=12), lead(2, Versuche=11), lead(3)]
    assert "wählbare Leads 2" in _camp_report(src, leads=leads)["text"]
    out = _camp_report(src, leads=leads, config={"max_attempts": "5"})
    assert "wählbare Leads 1" in out["text"]


# --- Hinweise ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("end", "config", "expected"),
    [
        ("2026-12-17", {}, "(in 7 Tagen)"),  # Vorgabe 7, Grenze zählt mit
        ("2026-12-18", {}, None),
        ("2026-12-11", {}, "(morgen)"),
        ("2026-12-10", {}, "(heute)"),
        ("2026-12-13", {"kampagne_ende_warn_tage": "3"}, "(in 3 Tagen)"),
        ("2026-12-14", {"kampagne_ende_warn_tage": "3"}, None),
        ("2026-12-11", {"kampagne_ende_warn_tage": "0"}, None),
        ("2026-12-10", {"kampagne_ende_warn_tage": "0"}, "(heute)"),
        ("2026-12-30", {"kampagne_ende_warn_tage": "20"}, "(in 20 Tagen)"),
        # leer, keine Zahl oder negativ: Vorgabe 7
        ("2026-12-17", {"kampagne_ende_warn_tage": ""}, "(in 7 Tagen)"),
        ("2026-12-18", {"kampagne_ende_warn_tage": "bald"}, None),
        ("2026-12-17", {"kampagne_ende_warn_tage": "-2"}, "(in 7 Tagen)"),
        # die Schwelle der Aktion wirkt nicht auf die Kampagne
        ("2026-12-18", {"aktion_ende_warn_tage": "30"}, None),
    ],
)
def test_campaign_ending_soon(
    src: str, end: str, config: dict[str, str], expected: str | None
) -> None:
    out = _camp_report(src, [camp(Ende=end)], config=config)
    if expected is None:
        assert "Hinweise:" not in out["text"] and out["log_entries"] == []
        return
    day_de = f"{end[8:]}.{end[5:7]}.{end[:4]}"
    msg = f"TEST Kampagne Eins endet am {day_de} {expected}."
    assert f"Hinweise:\n🟡 Kampagne endet bald: {msg}" in out["text"]
    assert out["log_entries"] == [
        {
            "Kurztext": f"Kampagne endet bald · TEST_K1 · {end}",
            "Zeit": "2026-12-10T06:30:00.000Z",
            "Stufe": "warn",
            "Quelle": "n8n",
            "Workflow": REPORT_WF,
            "Meldung": msg,
            "Testdaten": False,
        }
    ]


@pytest.mark.parametrize("end", ["kaputt", "2026-02-30", "31.12.2026", 20261212])
def test_unreadable_campaign_end_gives_no_hint(src: str, end: Any) -> None:
    out = _camp_report(src, [camp(Ende=end)])
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []
    assert "Invalid" not in out["text"]


def test_campaign_end_counts_in_config_timezone(src: str) -> None:
    """23:30 UTC am 09.12. ist in Berlin schon der 10.12.: Das Ende am 17.12. ist 7 Tage weg."""
    late = "2026-12-09T23:30:00+00:00"
    assert _keys(_camp_report(src, [camp(Ende="2026-12-17")], now=late)) == [
        "Kampagne endet bald · TEST_K1 · 2026-12-17"
    ]
    utc = _camp_report(src, [camp(Ende="2026-12-17")], now=late, config={"timezone": "UTC"})
    assert utc["log_entries"] == []


@pytest.mark.parametrize(
    ("changes", "config", "expected"),
    [
        ({}, {}, "(in 2 Tagen)"),
        ({"Gültig bis": "2026-12-17"}, {}, "(in 7 Tagen)"),
        ({"Gültig bis": "2026-12-18"}, {}, None),
        ({"Gültig bis": "2026-12-12T00:00:00.000Z"}, {}, "(in 2 Tagen)"),
        ({}, {"aktion_ende_warn_tage": "1"}, None),
        ({"Gültig bis": "2026-12-10"}, {"aktion_ende_warn_tage": "0"}, "(heute)"),
        ({}, {"kampagne_ende_warn_tage": "0"}, "(in 2 Tagen)"),
        ({"Aktiv": False}, {}, None),
        ({"Gültig bis": None}, {}, None),  # Aktion ohne Ende
        ({"Gültig bis": ""}, {}, None),
        ({"Gültig bis": "bald"}, {}, None),  # nicht lesbar: kein Hinweis
        ({"Gültig bis": "2026-02-30"}, {}, None),
        ({"Gültig bis": "2026-12-09"}, {}, None),  # schon vorbei
        ({"Gültig von": "2026-12-11"}, {}, None),  # beginnt erst
        ({"Kampagne": [K2]}, {}, None),  # Kampagne läuft nicht
        ({"Kampagne": []}, {}, None),
    ],
)
def test_action_running_out(
    src: str, changes: dict[str, Any], config: dict[str, str], expected: str | None
) -> None:
    out = _camp_report(
        src, [camp(K1), camp(K2, Status="Pausiert")], actions=[action(**changes)], config=config
    )
    if expected is None:
        assert "Hinweise:" not in out["text"] and out["log_entries"] == []
        return
    until = str(action(**changes)["Gültig bis"])[:10]
    day_de = f"{until[8:]}.{until[5:7]}.{until[:4]}"
    msg = f"„TEST Winteraktion“ (TEST Kampagne Eins) gilt bis {day_de} {expected}."
    assert f"🟡 Aktion läuft aus: {msg}" in out["text"]
    assert _keys(out) == [f"Aktion läuft aus · recAKTTEST000001 · {until}"]
    assert out["log_entries"][0]["Stufe"] == "warn"
    assert out["log_entries"][0]["Meldung"] == msg


def test_running_campaign_without_dialable_leads(src: str) -> None:
    out = _camp_report(src, leads=[lead(1, Testdaten=True), lead(2, Versuche=12), lead(3, K2)])
    msg = "TEST Kampagne Eins läuft, hat aber keinen wählbaren Lead (1 Test-Leads wählbar)."
    assert f"🟡 Kampagne ohne wählbare Leads: {msg}" in out["text"]
    assert "wählbare Leads 0 (+1 Test)" in out["text"]
    assert out["log_entries"] == [
        {
            "Kurztext": "Kampagne ohne wählbare Leads · TEST_K1 · 2026-12-10",
            "Zeit": "2026-12-10T06:30:00.000Z",
            "Stufe": "warn",
            "Quelle": "n8n",
            "Workflow": REPORT_WF,
            "Meldung": msg,
            "Testdaten": False,
        }
    ]


@pytest.mark.parametrize(
    "guides",
    [
        [],
        [guide(Status="Test")],  # Test gilt nur für Testdaten-Leads
        [guide(Status="Archiv")],
        [guide(K2)],  # Leitfaden einer anderen Kampagne
        [guide(Version="1 2")],  # ungültig: der Dispatcher übergeht ihn still
        [guide(Einstieg="")],
        [guide(**{"Einwände": "ohne Pfeil"})],
        [guide(**{"Rabatt-Modus": "rabatt_als_einstieg"})],
    ],
)
def test_running_campaign_without_valid_guide(src: str, guides: list[dict[str, Any]]) -> None:
    out = _camp_report(src, guides=guides)
    msg = (
        "TEST Kampagne Eins läuft, hat aber keinen gültigen Leitfaden im Status Aktiv."
        " Es wird nicht gewählt."
    )
    assert f"Hinweise:\n🟠 Leitfaden fehlt: {msg}" in out["text"]
    assert out["log_entries"] == [
        {
            "Kurztext": "Leitfaden fehlt · TEST_K1 · 2026-12-10",
            "Zeit": "2026-12-10T06:30:00.000Z",
            "Stufe": "error",
            "Quelle": "n8n",
            "Workflow": REPORT_WF,
            "Meldung": msg,
            "Testdaten": False,
        }
    ]


def test_guide_missing_for_some_leads_only(src: str) -> None:
    """Nur ein Leitfaden für Indeed, keiner für „standard“: andere Leads werden nicht gewählt."""
    leads = [
        lead(1, Strategie="indeed_v1"),
        lead(2, Strategie="stepstone_v1"),
        lead(3),
        lead(4, Testdaten=True),
    ]
    out = _camp_report(src, guides=[guide(Einsatz="indeed")], leads=leads)
    msg = (
        "2 von 3 wählbaren Leads in TEST Kampagne Eins haben keinen gültigen Leitfaden"
        " und werden nicht gewählt."
    )
    assert f"🟠 Leitfaden fehlt: {msg}" in out["text"]
    assert _keys(out) == ["Leitfaden fehlt · TEST_K1 · 2026-12-10"]
    assert out["log_entries"][0]["Meldung"] == msg
    # Mit einem Leitfaden für „standard“ ist jeder Lead versorgt.
    ok = _camp_report(src, guides=[guide(Einsatz="indeed"), guide()], leads=leads)
    assert "Hinweise:" not in ok["text"] and ok["log_entries"] == []


def test_guide_check_is_the_one_of_the_dispatcher(src: str) -> None:
    """Wen der Dispatcher wegen des Leitfadens nicht wählt, der zählt hier als „Leitfaden fehlt“."""
    select = extract_js(load_src("dispatcher.ts"), "Select calls")
    gate = {
        "max_parallel": 4,
        "max_call_seconds": 600,
        "ab_split": 100,
        "retry_slots": "",
        "timezone": "Europe/Berlin",
    }
    for guides, dialed in (([guide()], 1), ([guide(Version="1 2")], 0), ([], 0)):
        nodes = {
            "Gate": [gate],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": [{**lead(1), "Telefon": "+4930100000001", "Status": "new"}],
            "Find campaigns": [camp()],
            "Find guides": guides,
            "Find actions": [],
            "Find calls today": [],
        }
        assert len(run_node(select, nodes=nodes, now=TODAY)) == dialed
        hinted = "Leitfaden fehlt" in _camp_report(src, guides=guides)["text"]
        assert hinted is (dialed == 0)


def test_campaign_without_valid_id_uses_the_record_id_as_key(src: str) -> None:
    """Ohne gültige Kampagnen-ID trägt jeder Schlüssel die Datensatz-ID der Kampagne."""
    out = _camp_report(src, [camp(**{"Kampagnen-ID": "klein geschrieben", "Ende": "2026-12-12"})])
    assert _keys(out) == [
        f"Kampagne endet bald · {K1} · 2026-12-12",
        f"Kampagne ungültig · {K1} · 2026-12-10",
    ]
    assert (
        f"• TEST Kampagne Eins ({K1}): läuft nicht (Angaben der Kampagne ungültig)" in out["text"]
    )


def test_test_campaign_is_marked_in_report_and_log(src: str) -> None:
    out = _camp_report(src, [camp(Testdaten=True, Ende="2026-12-12")])
    assert "• [TEST] TEST Kampagne Eins (TEST_K1): läuft" in out["text"]
    assert "🟡 [TEST] Kampagne endet bald:" in out["text"]
    assert out["log_entries"][0]["Testdaten"] is True


# --- Kampagne mit ungültigen Angaben: der Dispatcher wählt nicht (campaignOk) -------------------


@pytest.mark.parametrize(
    ("changes", "fields", "key_id"),
    [
        ({"Produkt": None}, "Produkt", "TEST_K1"),
        ({"Produkt": "   "}, "Produkt", "TEST_K1"),
        ({"Produkt": "x" * 601}, "Produkt", "TEST_K1"),
        ({"Ziel": "x" * 601}, "Ziel", "TEST_K1"),
        ({"Kampagnen-ID": "klein"}, "Kampagnen-ID", K1),
        ({"Kampagnen-ID": None}, "Kampagnen-ID", K1),
        ({"Kampagne": None}, "Name", "TEST_K1"),
        ({"Produkt": None, "Ziel": "x" * 601}, "Produkt, Ziel", "TEST_K1"),
        ({"Rufnummer": "+4930000000001"}, "Rufnummer und SIP-Trunk", "TEST_K1"),  # #243
    ],
)
def test_running_campaign_with_invalid_data_is_not_shown_as_running(
    src: str, changes: dict[str, Any], fields: str, key_id: str
) -> None:
    calls = [{"id": "c1", "Ergebnis": "no_answer", "Kampagne": [K1]}]
    out = _camp_report(
        src, [camp(Ende="2026-12-31", **changes)], guides=[], leads=[lead(1)], Find_calls=calls
    )
    name = "TEST Kampagne Eins" if "Kampagne" not in changes else key_id
    assert (
        f"• {name} ({key_id}): läuft nicht (Angaben der Kampagne ungültig) · Ende 31.12.2026\n"
        in out["text"]
    )
    assert "wählbare" not in out["text"].split("Hinweise:")[0]
    msg = (
        f"{name} hat den Status Aktiv, wird aber nicht gewählt, weil eine Pflichtangabe fehlt"
        f" oder ungültig ist ({fields})."
    )
    assert f"Hinweise:\n🟠 Kampagne ungültig: {msg}" in out["text"]
    # Ursache zuerst: kein Folgehinweis zu Leitfaden oder Leads, obwohl es keinen Leitfaden gibt.
    assert "Leitfaden fehlt" not in out["text"] and "ohne wählbare Leads" not in out["text"]
    assert out["log_entries"] == [
        {
            "Kurztext": f"Kampagne ungültig · {key_id} · 2026-12-10",
            "Zeit": "2026-12-10T06:30:00.000Z",
            "Stufe": "error",
            "Quelle": "n8n",
            "Workflow": REPORT_WF,
            "Meldung": msg,
            "Testdaten": False,
        }
    ]


def test_invalid_campaign_hint_is_written_once_while_its_entry_is_open(src: str) -> None:
    invalid = [camp(Produkt=None)]
    known = [_log("Kampagne ungültig · TEST_K1 · 2026-12-08", Stufe="error")]
    out = _camp_report(src, invalid, Find_errors=known)
    assert out["log_entries"] == [] and "🟠 Kampagne ungültig:" in out["text"]
    done = [_log("Kampagne ungültig · TEST_K1 · 2026-12-08", Stufe="error", Erledigt=True)]
    assert _keys(_camp_report(src, invalid, Find_errors=done)) == [
        "Kampagne ungültig · TEST_K1 · 2026-12-10"
    ]


def test_valid_campaign_gets_no_invalid_hint_and_content_stays_out(src: str) -> None:
    """Produkt und Ziel werden nur geprüft. Ihr Inhalt steht weder im Bericht noch im Fehler-Log."""
    valid = _camp_report(src, [camp(Ziel=ZIEL, Ende="2026-12-12")], guides=[], leads=[])
    assert "Kampagne ungültig" not in valid["text"]
    invalid = _camp_report(src, [camp(Ziel=ZIEL + "x" * 600, Ende="2026-12-12")])
    assert "🟠 Kampagne ungültig:" in invalid["text"]
    for out in (valid, invalid):
        dump = json.dumps(out, ensure_ascii=False)
        assert "GEHEIM" not in dump and "xxxx" not in dump


def test_invalid_campaign_in_test_status_gets_state_but_no_hint(src: str) -> None:
    out = _camp_report(src, [camp(Status="Test", Produkt=None)])
    assert "(TEST_K1): läuft nicht (Angaben der Kampagne ungültig)\n" in out["text"]
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_invalid_campaign_is_the_one_the_dispatcher_rejects(src: str) -> None:
    """Gleiche Daten an Dispatcher und Bericht: Wählt der Dispatcher wegen der Angaben der
    Kampagne nicht, zeigt der Bericht sie nicht als laufend."""
    select = extract_js(load_src("dispatcher.ts"), "Select calls")
    gate = {
        "max_parallel": 4,
        "max_call_seconds": 600,
        "ab_split": 100,
        "retry_slots": "",
        "timezone": "Europe/Berlin",
    }
    cases: list[dict[str, Any]] = [
        {},
        {"Ziel": ZIEL},
        {"Produkt": None},
        {"Produkt": "x" * 601},
        {"Ziel": "x" * 601},
        {"Kampagnen-ID": "test-klein"},
        {"Kampagne": "x" * 121},
        {"Rufnummer": "+4930000000001"},
        {"Rufnummer": "+4930000000001", "SIP-Trunk": "ST_TESTeins1"},
    ]
    for changes in cases:
        campaign = camp(**changes)
        nodes = {
            "Gate": [gate],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": [{**lead(1), "Telefon": "+4930100000001", "Status": "new"}],
            "Find campaigns": [campaign],
            "Find guides": [guide()],
            "Find actions": [],
            "Find calls today": [],
        }
        dialed = len(run_node(select, nodes=nodes, now=TODAY))
        text = _camp_report(src, [campaign])["text"]
        assert ("Angaben der Kampagne ungültig" in text) is (dialed == 0), changes
        assert ("): läuft · wählbare Leads 1" in text) is (dialed == 1), changes


# --- Testbetrieb: der Dispatcher wählt nur Test-Leads --------------------------------------------


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        ({"test_mode": "true"}, "Config.test_mode ist nicht „false“"),
        ({"test_mode": ""}, "Config.test_mode ist nicht „false“"),
        ({"anzeigenummer": ""}, "Config.anzeigenummer fehlt"),
        (
            {"test_mode": "true", "anzeigenummer": ""},
            "Config.test_mode ist nicht „false“; Config.anzeigenummer fehlt",
        ),
    ],
)
def test_test_mode_is_named_and_real_leads_are_not_shown_as_dialed(
    src: str, config: dict[str, str], reason: str
) -> None:
    leads = [lead(1), lead(2), lead(3, Testdaten=True)]
    out = _camp_report(src, leads=leads, config=config)
    assert (
        "Kampagnen (Zahlen für 09.12.2026, Zustand von heute):\n"
        f"Testbetrieb: gewählt werden nur Test-Leads. Grund: {reason}.\n"
        "• TEST Kampagne Eins (TEST_K1): läuft · wählbare Test-Leads 1 · echte Leads 2"
        " (im Testbetrieb nicht gewählt)\n" in out["text"]
    )
    # Der Testbetrieb allein löst keinen Hinweis aus: sonst käme an jedem Testtag einer je Kampagne.
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_missing_config_keys_count_as_test_mode_like_in_the_gate(src: str) -> None:
    """Wie im „Gate“: test_mode nicht „false“ oder anzeigenummer leer heißt Testbetrieb."""
    gate = extract_js(load_src("dispatcher.ts"), "Gate")
    assert "const testOnly = cfg.test_mode !== 'false' || !offerable || !cfg.anzeigenummer;" in gate
    code = extract_js(src, "Build report")
    assert "if (cfg.test_mode !== 'false') testReasons.push(" in code
    assert "if (!cfg.anzeigenummer) testReasons.push(" in code
    nodes = {
        "Report window": [WINDOW_K],
        "Load config": config_rows(telegram_chat_id="-100123"),
        "Find campaigns": [camp()],
    }
    text = first_json(run_node(code, nodes=nodes, now=TODAY))["text"]
    assert (
        "Testbetrieb: gewählt werden nur Test-Leads. Grund: Config.test_mode ist nicht „false“;"
        " Config.anzeigenummer fehlt." in text
    )
    # Der Grund aus Config steht fest; die nicht gelesenen Kanäle ändern daran nichts.
    assert "unklar" not in text


def test_no_test_mode_line_outside_test_mode_and_without_campaigns(src: str) -> None:
    assert "Testbetrieb" not in _camp_report(src)["text"]
    assert "Testbetrieb" not in _report(src, **LEGACY_NODES)["text"]  # test_mode fehlt, kein Block


def test_test_mode_does_not_change_the_rule_for_missing_leads(src: str) -> None:
    """Der Hinweis hängt nur am Bestand echter Leads, im Testbetrieb wie sonst."""
    only_test = [lead(1, Testdaten=True)]
    for config in ({}, {"test_mode": "true"}):
        out = _camp_report(src, leads=only_test, config=config)
        assert _keys(out) == ["Kampagne ohne wählbare Leads · TEST_K1 · 2026-12-10"], config
    with_real = [lead(1), lead(2, Testdaten=True)]
    for config in ({}, {"test_mode": "true"}):
        assert _camp_report(src, leads=with_real, config=config)["log_entries"] == [], config


# --- keine doppelten Meldungen -------------------------------------------------------------------


def _log(key: str, **extra: Any) -> dict[str, Any]:
    """Fehler-Log-Zeile mit fester Datensatz-ID je Schlüssel (``hash()`` wäre je Prozess anders)."""
    rec = "recLOG" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:11]
    return {"id": rec, "Kurztext": key, "Stufe": "warn", **extra}


@pytest.mark.parametrize("state", [{}, {"Alert gesendet": True}, {"Erledigt": True}])
def test_dated_hint_is_written_once_per_end_date(src: str, state: dict[str, Any]) -> None:
    """Steht der Schlüssel schon im Fehler-Log, gibt es keinen zweiten, auch nach „Erledigt“."""
    known = [_log("Kampagne endet bald · TEST_K1 · 2026-12-12", **state)]
    out = _camp_report(src, [camp(Ende="2026-12-12")], Find_errors=known)
    assert out["log_entries"] == []
    assert "🟡 Kampagne endet bald:" in out["text"]  # der Bericht nennt den Zustand weiter
    # Neues Enddatum: neuer Schlüssel, neuer Eintrag.
    moved = _camp_report(src, [camp(Ende="2026-12-15")], Find_errors=known)
    assert _keys(moved) == ["Kampagne endet bald · TEST_K1 · 2026-12-15"]


def test_action_hint_is_written_once_per_action_and_end_date(src: str) -> None:
    known = [_log("Aktion läuft aus · recAKTTEST000001 · 2026-12-12")]
    assert _camp_report(src, actions=[action()], Find_errors=known)["log_entries"] == []
    other = action(id="recAKTTEST000002")
    out = _camp_report(src, actions=[action(), other], Find_errors=known)
    assert _keys(out) == ["Aktion läuft aus · recAKTTEST000002 · 2026-12-12"]


@pytest.mark.parametrize(
    ("known", "written"),
    [
        # offen seit vorgestern: kein zweiter Eintrag, solange niemand „Erledigt“ setzt
        ([_log("Leitfaden fehlt · TEST_K1 · 2026-12-08", Stufe="error")], False),
        ([_log("Leitfaden fehlt · TEST_K1 · 2026-12-08", **{"Alert gesendet": True})], False),
        # erledigt und wieder da: neuer Eintrag mit dem heutigen Tag
        ([_log("Leitfaden fehlt · TEST_K1 · 2026-12-08", Erledigt=True)], True),
        # heute schon geschrieben und erledigt: nicht noch einmal am selben Tag
        ([_log("Leitfaden fehlt · TEST_K1 · 2026-12-10", Erledigt=True)], False),
        # Eintrag einer anderen Kampagne, deren ID mit derselben Zeichenfolge beginnt
        ([_log("Leitfaden fehlt · TEST_K10 · 2026-12-08")], True),
        ([_log("Kampagne ohne wählbare Leads · TEST_K1 · 2026-12-08")], True),
    ],
)
def test_state_hint_is_written_once_while_its_entry_is_open(
    src: str, known: list[dict[str, Any]], written: bool
) -> None:
    out = _camp_report(src, guides=[], Find_errors=known)
    assert _keys(out) == (["Leitfaden fehlt · TEST_K1 · 2026-12-10"] if written else [])
    assert "🟠 Leitfaden fehlt:" in out["text"]


def test_second_run_on_the_same_day_writes_nothing_new(src: str) -> None:
    kwargs: dict[str, Any] = {
        "campaigns": [camp(Ende="2026-12-12")],
        "guides": [],
        "leads": [],
        "actions": [action()],
    }
    first = _camp_report(src, **kwargs)
    assert len(first["log_entries"]) == 4
    as_rows = [{"id": f"recLOG{i:08d}", **e} for i, e in enumerate(first["log_entries"])]
    second = _camp_report(src, **kwargs, Find_errors=as_rows)
    assert second["log_entries"] == []
    assert second["text"].count("\n🟡 ") + second["text"].count("\n🟠 ") == 4


def test_log_entries_never_touch_sent_or_done(src: str) -> None:
    """„Alert gesendet“ und „Erledigt“ setzt nie der Bericht: sonst käme ein Alert doppelt."""
    out = _camp_report(src, [camp(Ende="2026-12-12")], guides=[], leads=[], actions=[action()])
    for entry in out["log_entries"]:
        assert set(entry) == {
            "Kurztext",
            "Zeit",
            "Stufe",
            "Quelle",
            "Workflow",
            "Meldung",
            "Testdaten",
        }
    start = src.index("name: 'Write campaign notices'")
    block = src[start : src.index("\n});", start)]
    assert "operation: 'upsert'" in block and "columns: LOG_MATCH" in block
    assert "matchingColumns: ['Kurztext']" in src


def test_many_hints_are_capped_in_report_and_log(src: str) -> None:
    campaigns = [
        camp(f"recKAMPTEST{i:05d}", **{"Kampagnen-ID": f"TEST_K{i:02d}", "Ende": "2026-12-12"})
        for i in range(25)
    ]
    out = _camp_report(src, campaigns, guides=[], leads=[])
    assert len(out["log_entries"]) == 20
    assert out["text"].count("\n🟡 ") + out["text"].count("\n🟠 ") == 15
    assert "… und 60 weitere Hinweise." in out["text"]
    assert len(out["telegram_text"]) <= 3900 + 50


# --- ruhig bei Lesefehlern -----------------------------------------------------------------------

ERR = [{"error": "TEST 422 Unknown field name"}]
# Annahme zur Form des Fehler-Eintrags (README): Feld „error“. Andere Formen ohne „id“ zählen auch.
ERR_SHAPES = [ERR, [{"message": "TEST 422", "error": {"status": 422}}], [{"message": "TEST 422"}]]


@pytest.mark.parametrize("err", ERR_SHAPES)
def test_unreadable_campaigns_give_one_line_and_no_hint(
    src: str, err: list[dict[str, Any]]
) -> None:
    out = _report(src, **LEGACY_NODES, Find_campaigns=err)
    line = (
        "Kampagnen: Daten nicht lesbar – Kennzahlen und Hinweise je Kampagne fehlen in"
        " diesem Bericht."
    )
    assert out["text"] == LEGACY_TEXT.replace("\n\nDashboard:", f"\n\n{line}\n\nDashboard:")
    assert out["log_entries"] == []


@pytest.mark.parametrize("err", ERR_SHAPES)
def test_unreadable_guides_do_not_report_missing_guides(
    src: str, err: list[dict[str, Any]]
) -> None:
    campaigns = [camp(K1), camp(K2)]
    out = _camp_report(src, campaigns, leads=[lead(1), lead(2, K2)], Find_guides=err)
    assert "Leitfaden fehlt" not in out["text"] and out["log_entries"] == []
    assert "wählbare Leads 1" in out["text"]


def test_nodes_that_did_not_run_give_no_hint(src: str) -> None:
    """Lief ein Lese-Node nicht (anderer Aufbau in n8n), entsteht daraus kein Hinweis."""
    nodes = {
        "Report window": [WINDOW_K],
        "Load config": config_rows(telegram_chat_id="-100123", **LIVE),
        "Find campaigns": [camp(Ende="2026-12-31")],
    }
    out = first_json(run_node(extract_js(src, "Build report"), nodes=nodes, now=TODAY))
    assert "• TEST Kampagne Eins (TEST_K1): läuft · Ende 31.12.2026\n" in out["text"]
    assert "· Zahlungen nicht zuordenbar" in out["text"]
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_unreadable_leads_do_not_report_empty_campaigns(src: str) -> None:
    out = _camp_report(src, [camp(K1), camp(K2)], Find_dialable_leads=ERR)
    assert "ohne wählbare Leads" not in out["text"] and "wählbare Leads" not in out["text"]
    # Ohne Leads bleibt die Prüfung „gar kein Leitfaden“: Kampagne 2 hat keinen.
    assert _keys(out) == ["Leitfaden fehlt · TEST_K2 · 2026-12-10"]


def test_unreadable_actions_and_paid_offers_do_not_break_the_report(src: str) -> None:
    pays = [{"id": "p1", "Betrag erhalten": 100, "Angebot": ["recOFFERTEST00009"]}]
    out = _camp_report(src, Find_actions=ERR, Find_paid_offers=ERR, Find_payments=pays)
    assert "Zahlungen: 1 · 100,00 €" in out["text"]
    assert "· Zahlungen nicht zuordenbar" in out["text"]
    assert out["log_entries"] == []


def test_invalid_timezone_gives_one_line_and_no_hint(src: str) -> None:
    out = _camp_report(
        src, [camp(Ende="2026-12-12")], guides=[], config={"timezone": "Kaputt/Zone"}
    )
    assert "Kampagnen: Config.timezone ist nicht lesbar" in out["text"]
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_invalid_max_attempts_gives_no_lead_hint(src: str) -> None:
    out = _camp_report(src, config={"max_attempts": "viele"})
    assert "ohne wählbare Leads" not in out["text"] and "Leitfaden fehlt" not in out["text"]
    assert out["log_entries"] == []


# --- keine Personendaten -------------------------------------------------------------------------


def test_report_and_log_name_campaigns_and_numbers_only(src: str) -> None:
    """Auch wenn ein Datensatz mehr Felder trüge: Der Code liest sie nicht."""
    secret = {
        "Firma": "TEST Geheim GmbH",
        "Ansprechpartner": "TEST Person",
        "Telefon": "+4930100000001",
        "E-Mail": "test@example.com",
    }
    out = _camp_report(
        src,
        [camp(Ende="2026-12-12")],
        guides=[],
        leads=[{**lead(1), **secret}],
        actions=[action()],
        Find_calls=[{"id": "c1", "Kampagne": [K1], "Ergebnis": "closed", **secret}],
    )
    dump = json.dumps(out, ensure_ascii=False)
    assert len(out["log_entries"]) == 3 and "TEST Kampagne Eins" in dump
    for value in (*secret.values(), "recTESTLEAD"):
        assert value not in dump


def test_new_read_nodes_load_fixed_fields_without_personal_data(src: str) -> None:
    fields = _field_lists(src)
    assert fields["Find dialable leads"] == ["Kampagne", "Testdaten", "Versuche", "Strategie"]
    assert fields["Find campaigns"] == [
        "Kampagne",
        "Kampagnen-ID",
        "Status",
        "Ziel",
        "Produkt",
        "Start",
        "Ende",
        "Priorität",
        "Rechtsgrundlage",
        "Testdaten",
        # #224: nur für die Textversion
        "Inbound-Bezug",
        "Inbound-Hinweise",
        # #243: nur für campaignOk
        "Rufnummer",
        "SIP-Trunk",
    ]
    # Genau die Felder, die campaignOk des Dispatchers liest, kommen dazu, kein weiteres.
    ok = re.findall(
        r"const (?:lineOk|campaignOk) = \(c\) => (.*);", extract_js(src, "Build report")
    )
    assert len(ok) == 2 and set(re.findall(r"c\['([^']+)'\]", " ".join(ok))) == {
        "Kampagnen-ID",
        "Kampagne",
        "Produkt",
        "Ziel",
        "Rufnummer",
        "SIP-Trunk",
    }
    assert fields["Find actions"] == [
        "Aktion",
        "Kampagne",
        "Aktiv",
        "Gültig von",
        "Gültig bis",
        # #224: Textversion des Hinweises, den der Dispatcher wählt (pickHint)
        "Info für die Agentin",
        "Gilt für",
        "Portal",
        "Priorität",
    ]
    assert fields["Find paid offers"] == ["Kampagne"]
    assert fields["Find errors"] == ["Zeit", "Stufe", "Erledigt", "Testdaten", "Kurztext"]
    assert fields["Find offerable channels"] == ["Kanal"]
    assert fields["Find test calls"] == [
        "Typ",
        "Kampagne",
        "Strategie",
        "Prompt-Version",
        "Ergebnis",
        "Testdaten",
    ]


def test_campaign_names_are_html_safe_for_telegram(src: str) -> None:
    out = _camp_report(src, [camp(Kampagne="TEST <b>A & B</b>", Ende="2026-12-12")])
    assert "TEST &lt;b&gt;A &amp; B&lt;/b&gt;" in out["telegram_text"]
    assert "<b>" not in out["telegram_text"]
    assert "TEST <b>A & B</b>" in out["text"]


# --- gleiche Regeln wie Dispatcher und Follow-up-Sequenz -----------------------------------------


def _node_block(src: str, name: str) -> str:
    start = src.index(f"name: '{name}'")
    nxt = re.search(r"\nconst \w+ = (?:node|ifElse|sticky)\(", src[start:])
    assert nxt, name
    return src[start : start + nxt.start()]


def _field_lists(src: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for name in re.findall(r"name: '(Find [^']+|Load config)'", src):
        m = re.search(r"options: \{ fields: \[([^\]]*)\]", _node_block(src, name))
        assert m, name
        out[name] = re.findall(r"'([^']+)'", m.group(1))
    return out


def test_campaign_code_is_verbatim_copy_of_dispatcher(src: str) -> None:
    disp = load_src("dispatcher.ts").replace("\r\n", "\n")
    text = src.replace("\r\n", "\n")
    start = text.index("// ---- Kopie dispatcher.ts Anfang ----\n")
    copy = text[start : text.index("// ---- Kopie dispatcher.ts Ende ----")].split("\n", 1)[1]
    original = disp[
        disp.index("const today = local.toISODate();") : disp.index("const campaignBlock = ")
    ]
    assert copy.strip() == original.strip(), "tagesbericht.ts: Kampagnen-Code weicht ab"
    for rule in (
        "running = (c, test)",
        "campaignOk = (c)",
        "pickGuide = (c, lead, test)",
        "pickHint = (c, lead)",
        "campaignTextId = (c)",
    ):
        assert f"const {rule} =>" in copy, rule


def test_date_rule_is_the_one_of_the_follow_up_sequence(src: str) -> None:
    def helper(code: str) -> str:
        start = code.index("const day = (v) => {")
        return code[start : code.index("\n};", start) + 3]

    mine = helper(extract_js(src, "Build report"))
    planner = helper(extract_js(load_src("follow-up-sequenz.ts"), "Plan due follow-ups"))
    assert mine == planner
    assert r"/^\d{4}-\d{2}-\d{2}(T.*)?$/.test(raw)" in mine


def _top_level_args(call: str) -> list[str]:
    """Argumente von ``AND(a, b(c, d), e)`` auf oberster Ebene."""
    assert call.startswith("AND(") and call.endswith(")"), call
    args, depth, current = [], 0, ""
    for ch in call[4:-1]:
        if ch == "," and depth == 0:
            args.append(current.strip())
            current = ""
            continue
        depth += ch in "({"
        depth -= ch in ")}"
        current += ch
    return [*args, current.strip()]


def test_dialable_formula_is_the_dispatcher_formula_without_timing(src: str) -> None:
    """Dieselben Bedingungen wie „Find eligible leads“; es fehlen nur die drei, die vom Zeitpunkt
    abhängen, und der Zusatz für den Testbetrieb."""
    disp = _node_block(load_src("dispatcher.ts"), "Find eligible leads")
    theirs = re.search(r'filterByFormula: expr\("(AND\(.*\))"\)', disp)
    mine = re.search(
        r'filterByFormula: "(AND\(.*\))", options', _node_block(src, "Find dialable leads")
    )
    assert theirs and mine
    tail = "{{ $('Gate').first().json.test_only ? ', {Testdaten}' : '' }}"
    assert tail in theirs.group(1)
    dispatcher_args = _top_level_args(theirs.group(1).replace(tail, ""))
    # Nur Leads aus Kampagnen im Status Aktiv oder Test (#519); der Bericht zählt alle wählbaren.
    campaign = "{{ $('Lead filter').first().json.campaign }}"
    assert campaign in dispatcher_args
    dispatcher_args.remove(campaign)
    timing = [a for a in dispatcher_args if re.search(r"Versuche|Nächster Versuch|Reserviert", a)]
    assert len(timing) == 3
    assert _top_level_args(mine.group(1)) == [a for a in dispatcher_args if a not in timing]
    # Versuche prüft „Build report“ mit demselben Wert wie das „Gate“.
    assert "Math.max(1, Number(cfg.max_attempts || 12))" in extract_js(src, "Build report")
    assert "max_attempts: Math.max(1, Number(cfg.max_attempts || 12))" in load_src("dispatcher.ts")


def test_every_field_the_report_reads_exists_in_the_schema(src: str) -> None:
    """Ein Feldname, den es in Airtable nicht gibt, bräche den Lese-Node ab (Status 422)."""
    schema = json.loads((SRC_DIR.parents[2] / "airtable" / "schema.json").read_text("utf-8"))
    by_table = {t["name"]: {f["name"] for f in t["fields"]} for t in schema["tables"]}
    tables = dict(re.findall(r"const (T_\w+) = \{[^\n]*cachedResultName: '([^']+)'", src))
    seen = 0
    for name, fields in _field_lists(src).items():
        block = _node_block(src, name)
        table = tables[re.search(r"table: (T_\w+)", block).group(1)]  # type: ignore[union-attr]
        formula = re.search(r'filterByFormula: (?:expr\()?["\'](.*?)["\']\)?, options', block)
        named = set(re.findall(r"\{([^{}$]+)\}", formula.group(1))) if formula else set()
        for field in (*fields, *named):
            assert field in by_table[table], f"{name}: {table}.{field} fehlt in schema.json"
            seen += 1
    assert seen >= 60


# --- Zahlungen: Kampagne über das Angebot --------------------------------------------------------


def _filter(src: str, payments: list[dict[str, Any]]) -> dict[str, Any]:
    code = extract_js(src, "Paid offer filter")
    return first_json(run_node(code, nodes={"Find payments": payments}))


def test_paid_offer_filter_names_exactly_the_offers_of_the_payments(src: str) -> None:
    assert _filter(src, []) == {"formula": "RECORD_ID()='none'", "offers": 0}
    assert _filter(src, [{}]) == {"formula": "RECORD_ID()='none'", "offers": 0}  # alwaysOutputData
    pays = [
        {"id": "p1", "Angebot": ["recOFFERTEST00001"]},
        {"id": "p2", "Angebot": ["recOFFERTEST00002"]},
        {"id": "p3", "Angebot": ["recOFFERTEST00001"]},  # doppelt
        {"id": "p4"},  # ohne Angebot
        {"id": "p5", "Angebot": ["x') , TRUE(), ('"]},  # kein Datensatz: kommt nie in die Formel
    ]
    assert _filter(src, pays) == {
        "formula": "OR(RECORD_ID()='recOFFERTEST00001', RECORD_ID()='recOFFERTEST00002')",
        "offers": 2,
    }
    many = [{"id": f"p{i}", "Angebot": [f"recOFFERTEST{i:05d}"]} for i in range(130)]
    assert _filter(src, many)["offers"] == 100
    node = _node_block(src, "Find paid offers")
    assert "expr(\"{{ $('Paid offer filter').first().json.formula }}\")" in node


def test_payments_beyond_the_offer_limit_are_named_not_dropped(src: str) -> None:
    """Mehr als 100 Angebote: Die Zahlen je Kampagne sind unvollständig, der Bericht sagt es."""
    pays = [
        {"id": f"p{i}", "Betrag erhalten": 10, "Angebot": [f"recOFFERTEST{i:05d}"]}
        for i in range(130)
    ]
    asked = _filter(src, pays)
    assert asked["offers"] == 100
    read = [{"id": f"recOFFERTEST{i:05d}", "Kampagne": [K1]} for i in range(100)]
    assert all(f"'{o['id']}'" in asked["formula"] for o in read)
    out = _camp_report(src, Find_payments=pays, Find_paid_offers=read)
    assert "Zahlungen: 130 · 1.300,00 €" in out["text"]  # Summe oben bleibt vollständig
    assert "· Zahlungen 100 · 1.000,00 €" in out["text"]
    assert (
        "Zahlungen je Kampagne unvollständig: 30 Zahlungen fehlen, weil ihr Angebot nicht gelesen"
        " wurde (höchstens 100 Angebote je Bericht)." in out["text"]
    )
    # Vollständig gelesen: keine solche Zeile, auch nicht ohne Angebot oder ohne Kampagne.
    complete = _camp_report(
        src,
        Find_payments=[*pays[:2], {"id": "p_ohne", "Betrag erhalten": 5}],
        Find_paid_offers=[read[0], {"id": "recOFFERTEST00001"}],
    )
    assert "unvollständig" not in complete["text"]
    assert "· Zahlungen 1 · 10,00 €" in complete["text"]


# --- Verdrahtung ---------------------------------------------------------------------------------


def test_notice_payload_skips_the_write_when_nothing_is_new(src: str) -> None:
    code = extract_js(src, "Campaign notice payload")
    none = run_node(code, nodes={"Build report": [{"log_entries": []}]})
    assert none == [{"json": {"_skip": True}}]
    assert run_node(code, nodes={"Build report": [{}]}) == [{"json": {"_skip": True}}]
    entries = [{"Kurztext": "A"}, {"Kurztext": "B"}]
    out = run_node(code, nodes={"Build report": [{"log_entries": entries}]})
    assert [i["json"] for i in out] == entries


def test_new_nodes_cannot_stop_the_report(src: str) -> None:
    """Jeder neue Airtable-Node läuft weiter, wenn er scheitert; der Bericht geht immer raus."""
    for name in (
        "Find paid offers",
        "Find campaigns",
        "Find guides",
        "Find actions",
        "Find dialable leads",
        "Find offerable channels",
        "Find test calls",
    ):
        block = _node_block(src, name)
        assert "onError: 'continueRegularOutput'" in block, name
        assert "executeOnce: true" in block and "alwaysOutputData: true" in block, name
    assert "onError: 'continueRegularOutput'" in _node_block(src, "Write campaign notices")
    assert "const sendBranch = sendMail.to(hasTelegram.onTrue(sendTelegram));" in src
    flow = src[src.index("export default workflow(") :]
    assert ".onTrue(writeNotices.to(sendBranch))" in flow and ".onFalse(sendBranch)" in flow
    order = [
        "reportWindow",
        "loadConfig",
        "findCalls",
        "findOffers",
        "findPayments",
        "paidOfferFilter",
        "findPaidOffers",
        "findErrors",
        "findCampaigns",
        "findGuides",
        "findActions",
        "findDialableLeads",
        "findOfferable",
        "findTestCalls",
        "buildReport",
        "noticePayload",
        "hasNotices",
    ]
    positions = [
        flow.index(name + ".to(") if name != "hasNotices" else flow.index(name) for name in order
    ]
    assert positions == sorted(positions)
    # Die Sende-Nodes lesen aus „Build report“, nicht aus dem Vorgänger (der kann schreiben).
    for name in ("Send report mail", "Send report Telegram"):
        params = src[src.index(f"name: '{name}'") :].split("credentials:", 1)[0]
        assert "$('Build report').first().json" in params and "$json" not in params


def test_known_log_entries_of_the_report_are_read_back(src: str) -> None:
    """Der Bericht findet seine früheren Einträge wieder, auch erledigte und Warnungen."""
    formula = _node_block(src, "Find errors")
    assert "{Workflow}='StepSales – Tagesbericht'" in formula
    assert "'Workflow': 'StepSales – Tagesbericht'" in extract_js(src, "Build report")


# --- Testbetrieb, dritter Grund: kein anbietbarer Kanal (#219, statt Platzhalter-Paket) ---

OFFERABLE = [{"id": "recKANALTEST00001", "Kanal": "TEST_KANAL_GEHEIM"}]
NO_CHANNEL: list[dict[str, Any]] = []
NO_CHANNEL_REASON = "kein Kanal ist anbietbar (aktiv, mit Einkauf und Listenpreis)"
UNREADABLE_LINE = (
    "Testbetrieb unklar: Die Kanäle waren nicht lesbar. Ist kein Kanal anbietbar,"
    " wählt der Dispatcher nur Test-Leads."
)


def test_channel_query_is_the_one_of_the_dispatcher_and_the_dashboard(src: str) -> None:
    """Gleiche Tabelle, Formel, Grenze und Feldliste wie „Find offerable channels“ im Dispatcher;
    gleiche Formel wie im Dashboard. Läuft eine Seite davon, schlägt der Test fehl."""
    disp = load_src("dispatcher.ts")

    def params(text: str) -> str:
        block = _node_block(text, "Find offerable channels")
        found = re.search(r"parameters: (\{.*\}), *\n? *credentials", block, re.S)
        assert found
        return found.group(1).rstrip(", \n")

    formula = (
        "AND({Aktiv}, {Einkauf netto} > 0, {Listenpreis SC} > 0, "
        "{Verkaufspreis netto} >= {Einkauf netto})"
    )
    assert params(src) == params(disp)
    assert f"filterByFormula: '{formula}'" in params(src)
    assert "returnAll: false, limit: 1" in params(src)
    tables = r"const T_KANAELE = \{[^\n]*\};"
    assert re.search(tables, src).group(0) == re.search(tables, disp).group(0)  # type: ignore[union-attr]
    dashboard = (SRC_DIR.parents[2] / "dashboard" / "src" / "airtable.ts").read_text("utf-8")
    assert f"filterByFormula: '{formula}', maxRecords: 1" in dashboard
    assert "noOfferableChannel: offerable.records.length === 0," in dashboard
    # Bedingung: Testbetrieb, solange die Abfrage keinen Datensatz liefert, wie im „Gate“.
    gate = extract_js(disp, "Gate")
    assert (
        "const offerable = $('Find offerable channels').all().map((i) => flat(i.json))"
        ".filter((r) => r.id).length > 0;" in gate
    )
    assert "const testOnly = cfg.test_mode !== 'false' || !offerable || !cfg.anzeigenummer;" in gate
    code = extract_js(src, "Build report")
    assert "const offerable = rows('Find offerable channels').length > 0;" in code
    assert (
        "const rows = (name) => { try { return $(name).all().map((i) => flat(i.json))"
        ".filter((r) => r.id); }" in code
    )
    assert "if (channelsReadable && !offerable) testReasons.push(" in code


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        ({}, NO_CHANNEL_REASON),
        (
            {"test_mode": "true"},
            f"Config.test_mode ist nicht „false“; {NO_CHANNEL_REASON}",
        ),
        (
            {"anzeigenummer": ""},
            f"{NO_CHANNEL_REASON}; Config.anzeigenummer fehlt",
        ),
    ],
)
def test_no_offerable_channel_means_test_mode(
    src: str, config: dict[str, str], reason: str
) -> None:
    leads = [lead(1), lead(2), lead(3, Testdaten=True)]
    for channels in (NO_CHANNEL, [{}]):  # alwaysOutputData liefert ohne Treffer ein leeres Element
        out = _camp_report(src, leads=leads, config=config, Find_offerable_channels=channels)
        assert (
            f"Testbetrieb: gewählt werden nur Test-Leads. Grund: {reason}.\n"
            "• TEST Kampagne Eins (TEST_K1): läuft · wählbare Test-Leads 1 · echte Leads 2"
            " (im Testbetrieb nicht gewählt)\n" in out["text"]
        )
        assert "unklar" not in out["text"]
        # Der Testbetrieb allein löst keinen Hinweis aus.
        assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_offerable_channel_is_never_named_in_the_report(src: str) -> None:
    out = _camp_report(src, Find_offerable_channels=OFFERABLE)
    assert "Testbetrieb" not in out["text"]
    assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)


def test_dispatcher_and_report_agree_on_test_mode(src: str) -> None:
    """Gleiche Config und gleiche Kanäle an „Gate“ und Bericht: test_only und die Zeile stimmen."""
    gate = extract_js(load_src("dispatcher.ts"), "Gate")
    base = {
        "dial_enabled": "true",
        "livekit_api_key": "APITESTKEY0001",
        "timezone": "Europe/Berlin",
    }
    cases = [
        (LIVE, OFFERABLE, False),
        (LIVE, NO_CHANNEL, True),
        ({**LIVE, "test_mode": "true"}, OFFERABLE, True),
        ({**LIVE, "anzeigenummer": ""}, OFFERABLE, True),
        ({"test_mode": "false"}, OFFERABLE, True),  # anzeigenummer fehlt ganz
    ]
    for config, channels, expected in cases:
        nodes = {
            "Load config": config_rows(**{**base, **config}),
            "Find offerable channels": channels,
        }
        out = first_json(run_node(gate, nodes=nodes, now="2026-12-10T10:00:00+01:00"))
        assert out["test_only"] is expected, config
        text = _camp_report(src, config=config, Find_offerable_channels=channels)["text"]
        if "anzeigenummer" not in config:
            continue  # _camp_report setzt die Nummer; dieser Fall zählt nur für das „Gate“
        assert ("Testbetrieb: gewählt werden nur Test-Leads." in text) is expected, config


@pytest.mark.parametrize("err", ERR_SHAPES)
def test_unreadable_channels_are_named_and_no_claim_is_made(
    src: str, err: list[dict[str, Any]]
) -> None:
    out = _camp_report(src, leads=[lead(1), lead(2, Testdaten=True)], Find_offerable_channels=err)
    assert (
        "Kampagnen (Zahlen für 09.12.2026, Zustand von heute):\n"
        f"{UNREADABLE_LINE}\n"
        "• TEST Kampagne Eins (TEST_K1): läuft · wählbare Leads 1 (+1 Test)"
        " (echte nur, wenn ein Kanal anbietbar ist)\n" in out["text"]
    )
    assert "Testbetrieb: gewählt werden nur Test-Leads" not in out["text"]
    assert "Hinweise:" not in out["text"] and out["log_entries"] == []


def test_unreadable_channels_without_real_leads_need_no_reservation(src: str) -> None:
    out = _camp_report(src, leads=[lead(1, Testdaten=True)], Find_offerable_channels=ERR)
    assert "wählbare Leads 0 (+1 Test)\n" in out["text"]
    assert "echte nur" not in out["text"]


def test_unreadable_channels_do_not_hide_a_known_reason(src: str) -> None:
    out = _camp_report(src, config={"test_mode": "true"}, Find_offerable_channels=ERR)
    assert (
        "Testbetrieb: gewählt werden nur Test-Leads. Grund: Config.test_mode ist nicht „false“."
        in out["text"]
    )
    assert "wählbare Test-Leads 0 · echte Leads 1 (im Testbetrieb nicht gewählt)" in out["text"]
    assert "unklar" not in out["text"]


def test_channels_do_not_touch_the_report_without_campaigns(src: str) -> None:
    for channels in (NO_CHANNEL, ERR):
        out = _report(src, **LEGACY_NODES, Find_offerable_channels=channels)
        assert out["text"] == LEGACY_TEXT


def test_hint_for_missing_leads_stays_on_real_leads_without_offerable_channel(src: str) -> None:
    """Stand wie dokumentiert: Der Hinweis hängt am Bestand echter Leads, auch im Testbetrieb."""
    with_real = _camp_report(src, Find_offerable_channels=NO_CHANNEL)
    assert with_real["log_entries"] == []
    only_test = _camp_report(
        src, leads=[lead(1, Testdaten=True)], Find_offerable_channels=NO_CHANNEL
    )
    assert _keys(only_test) == ["Kampagne ohne wählbare Leads · TEST_K1 · 2026-12-10"]


# ---- #233: Kosten der Anrufe und Monatsbudget. Preise und Budgets sind fiktive Testwerte. ----

BUDGET_WINDOW = {
    "from": "2026-11-30T23:00:00.000Z",
    "to": "2026-12-09T23:00:00.000Z",
    "month": "2026-12",
    "label": "Dezember 2026",
}


def _budget_report(src: str, config: dict[str, str], **nodes: list[dict[str, Any]]) -> str:
    base: dict[str, list[dict[str, Any]]] = {
        "Report window": [WINDOW],
        "Load config": config_rows(telegram_chat_id="-100123", **config),
        "Find calls": [],
        "Find offers": [],
        "Find payments": [],
        "Find errors": [],
        "Budget window": [BUDGET_WINDOW],
        "Find month calls": [],
        "Find month runs": [],
        "Find month payments": [],
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return first_json(run_node(extract_js(src, "Build report"), nodes=base))["text"]


def test_no_prices_and_no_budgets_no_cost_lines(src: str) -> None:
    text = _budget_report(
        src,
        {},
        Find_calls=[{"id": "c1", "Dauer Sek": 120}],
        Find_month_calls=[{"id": "c1", "Dauer Sek": 120}],
    )
    assert "Kosten" not in text
    assert "Budget" not in text


def test_call_costs_of_the_window_from_config_prices(src: str) -> None:
    text = _budget_report(
        src,
        {"kosten_livekit_usd_je_min": "0,01", "kosten_openai_usd_je_min": "0.1"},
        Find_calls=[{"id": "c1", "Dauer Sek": 90}, {"id": "c2", "Dauer Sek": 30}, {"id": "c3"}],
    )
    assert "Kosten Anrufe (gerechnet, alle Daten): 0,22 USD · je Anruf 0,11 USD" in text
    assert "nicht alle Preise in Config" in text


def test_budget_levels_60_85_and_over(src: str) -> None:
    text = _budget_report(
        src,
        {
            "kosten_livekit_usd_je_min": "0.01",
            "budget_livekit_usd_monat": "1",
            "budget_theirstack_credits_monat": "200",
            "budget_apify_usd_monat": "19",
            "budget_openai_usd_monat": "5",
            "kosten_stripe_prozent": "1.5",
            "kosten_stripe_fix_eur": "0.25",
            "budget_stripe_eur_monat": "10",
        },
        # 90 Minuten im Monat × 0,01 USD = 0,90 USD von 1 USD.
        Find_month_calls=[{"id": "m1", "Dauer Sek": 5400}],
        Find_month_runs=[
            {"id": "r1", "Provider": "theirstack", "Credits verbraucht": 130},
            {"id": "r2", "Provider": "apify", "Kosten USD": 30},
        ],
        Find_month_payments=[{"id": "p1", "Betrag erhalten": 1000}],
    )
    assert (
        "Budget Dezember 2026 (bis Ende des Zeitraums, alle Daten; Stufen 60 % und 85 %):" in text
    )
    assert "🟠 LiveKit: 0,90 USD von 1,00 USD (90 %)" in text
    assert "🟡 TheirStack: 130 Credits von 200 Credits (65 %)" in text
    assert "🔴 Apify: 30,00 USD von 19,00 USD (157 %) – Budget überschritten" in text
    assert "⚪ OpenAI: kein Wert (Config.kosten_openai_usd_je_min fehlt)" in text
    # 1000 € × 1,5 % + 0,25 € = 15,25 € von 10 €.
    assert "🔴 Stripe: 15,25 € von 10,00 € (152 %)" in text
    # Ohne Budget keine Zeile.
    assert "Telefonie" not in text


def test_budget_below_first_level_has_no_icon_and_custom_levels(src: str) -> None:
    text = _budget_report(
        src,
        {"budget_theirstack_credits_monat": "200", "budget_warnstufen_prozent": "50,90"},
        Find_month_runs=[{"id": "r1", "Provider": "theirstack", "Credits verbraucht": 99}],
    )
    assert "Stufen 50 % und 90 %" in text
    assert "\nTheirStack: 99 Credits von 200 Credits (49 %)" in text


def test_budget_no_run_in_month_is_zero(src: str) -> None:
    text = _budget_report(src, {"budget_apify_usd_monat": "19"})
    assert "Apify: 0,00 USD von 19,00 USD (0 %)" in text


def _month_window(src: str, frm: str, to: str) -> dict[str, Any]:
    window = {"from": frm, "to": to, "label": "x"}
    return first_json(run_node(extract_js(src, "Budget window"), nodes={"Report window": [window]}))


def test_budget_month_window_starts_on_first_of_month(src: str) -> None:
    out = _month_window(src, "2026-12-03T23:00:00.000Z", "2026-12-04T23:00:00.000Z")
    assert (out["from"], out["month"]) == ("2026-11-30T23:00:00.000Z", "2026-12")
    # Dienstag, 1. Dezember: der Vortag (30. November) gehört zum November.
    out = _month_window(src, "2026-11-29T23:00:00.000Z", "2026-11-30T23:00:00.000Z")
    assert (out["from"], out["month"]) == ("2026-10-31T23:00:00.000Z", "2026-11")


def test_thousands_separator_is_rejected_not_read_as_decimal(src: str) -> None:
    # „1.500“ hieße sonst 1,5 Credits Budget und ein 1000-fach falscher Alarm.
    text = _budget_report(
        src,
        {"budget_theirstack_credits_monat": "1.500"},
        Find_month_runs=[{"id": "r1", "Provider": "theirstack", "Credits verbraucht": 100}],
    )
    assert "TheirStack" not in text
    text = _budget_report(
        src,
        {"budget_theirstack_credits_monat": "1500"},
        Find_month_runs=[{"id": "r1", "Provider": "theirstack", "Credits verbraucht": 100}],
    )
    assert "TheirStack: 100 Credits von 1.500 Credits (6 %)" in text


def test_stripe_needs_both_prices_and_missing_values_mark_lower_bound(src: str) -> None:
    pay = [{"id": "p1", "Betrag erhalten": 1000}, {"id": "p2"}]
    text = _budget_report(
        src,
        {"kosten_stripe_prozent": "1.5", "budget_stripe_eur_monat": "100"},
        Find_month_payments=pay,
    )
    assert "⚪ Stripe: kein Wert" in text
    text = _budget_report(
        src,
        {
            "kosten_stripe_prozent": "1.5",
            "kosten_stripe_fix_eur": "0",
            "budget_stripe_eur_monat": "100",
            "budget_apify_usd_monat": "19",
        },
        Find_month_payments=pay,
        Find_month_runs=[
            {"id": "r1", "Provider": "apify", "Kosten USD": 2},
            {"id": "r2", "Provider": "apify"},
        ],
    )
    assert "Stripe: 15,00 € von 100,00 € (15 %) · unvollständig" in text
    assert "Apify: 2,00 USD von 19,00 USD (10 %) · unvollständig" in text


def test_month_queries_include_the_first_instant_of_the_month(src: str) -> None:
    # Untergrenze einschließlich: ein Datensatz genau um 00:00 Uhr am Monatsersten zählt mit.
    for field in ("Start", "Gestartet", "Bezahlt am"):
        lower = "NOT(IS_BEFORE({%s}, DATETIME_PARSE('{{ $('Budget window').first().json.from }}')))"
        assert lower % field in src
    assert "IS_AFTER({Start}, DATETIME_PARSE('{{ $('Budget window')" not in src
