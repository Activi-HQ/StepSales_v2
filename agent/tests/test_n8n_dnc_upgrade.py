"""#516: Ein Sperrwunsch geht in „Outcome: decide“ (Agent-Tools) nie verloren. Alle Daten fiktiv.

Befunde der Tiefenprüfung vom 2026-12-17: M2 (erstes Ergebnis gewinnt, ein späteres
dnc_requested wurde als already_logged verworfen) und M3 (Ergebnis gespeichert, Lead-Update
gescheitert, die Wiederholung trug die Sperre nicht nach).
"""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import CALL, LEAD, REQ


@pytest.fixture(scope="module")
def code() -> str:
    return extract_js(load_src("agent-tools.ts"), "Outcome: decide")


def _decide(
    code: str,
    outcome: str,
    call: dict[str, Any],
    lead: dict[str, Any] | None = None,
    **extra: Any,
) -> dict:
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=9,
        key="call-TEST-0001:log_call_outcome:9",
        args={"outcome": outcome, "summary": "Person will nicht mehr angerufen werden"} | extra,
    )
    return first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(timezone="Europe/Berlin"),
                "Get lead": [dict(LEAD) | (lead or {})],
                "Find call": [dict(CALL) | call],
            },
        )
    )


def test_dnc_after_callback_upgrades_the_outcome(code: str) -> None:
    out = _decide(
        code, "dnc_requested", {"Ergebnis": "callback_agreed", "Zusammenfassung": "Rückruf Do"}
    )
    assert out["_action"] == "store"
    assert out["Ergebnis"] == "dnc_requested"
    assert "Sperrwunsch nach Ergebnis callback_agreed" in out["Zusammenfassung"]
    assert out["Zusammenfassung"].startswith("Rückruf Do")
    lead = out["_lead"]
    assert lead["DNC"] is True and lead["Wählbar"] is False
    assert lead["Rückruf am"] is None and lead["Nächster Versuch"] is None
    assert lead["Status"] == "dnc"
    assert out["_response"]["data"]["upgraded_from"] == "callback_agreed"


def test_dnc_is_added_when_an_earlier_lead_update_failed(code: str) -> None:
    # Ergebnis dnc_requested steht am Anruf, der Lead hat aber kein DNC: Wiederholung trägt es nach.
    out = _decide(code, "dnc_requested", {"Ergebnis": "dnc_requested"}, {"DNC": False})
    assert out["_action"] == "store"
    assert out["_lead"]["DNC"] is True
    assert "Zusammenfassung" not in out
    assert out["_response"]["data"] == {
        "stored": True,
        "outcome": "dnc_requested",
        "repaired": True,
    }


def test_dnc_request_is_traced_on_the_call_even_if_the_lead_is_already_dnc(code: str) -> None:
    # Review PR #531: Ergebnis am Anruf zeigt den Sperrwunsch, auch wenn der Lead schon DNC hat.
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed"}, {"DNC": True})
    assert out["_action"] == "store" and out["Ergebnis"] == "dnc_requested"
    assert out["_response"]["data"]["upgraded_from"] == "closed"


def test_a_retry_of_any_outcome_repairs_a_missing_dnc(code: str) -> None:
    out = _decide(code, "closed", {"Ergebnis": "dnc_requested"}, {"DNC": False})
    assert out["_action"] == "store" and out["_lead"]["DNC"] is True


def test_dnc_already_set_stays_already_logged(code: str) -> None:
    out = _decide(code, "dnc_requested", {"Ergebnis": "dnc_requested"}, {"DNC": True})
    assert out["_action"] == "done"
    assert out["_response"]["data"]["already_logged"] is True
    assert "_lead" not in out


def test_other_second_outcomes_still_lose(code: str) -> None:
    out = _decide(code, "no_interest", {"Ergebnis": "callback_agreed"})
    assert out["_action"] == "done"
    assert out["_response"]["data"] == {
        "stored": False,
        "already_logged": True,
        "outcome": "callback_agreed",
    }


def test_paid_customer_keeps_status_but_gets_dnc(code: str) -> None:
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed"}, {"Status": "paid"})
    assert out["_lead"]["DNC"] is True
    assert "Status" not in out["_lead"]


def test_other_lead_on_the_call_is_rejected_before_the_upgrade(code: str) -> None:
    out = _decide(
        code, "dnc_requested", {"Ergebnis": "callback_agreed", "Lead": ["recOTHERLEAD00001"]}
    )
    assert out["_action"] == "reject"


def test_dnc_note_survives_a_full_summary(code: str) -> None:
    # Review PR #531: Hinweis auf den Sperrwunsch übersteht die 2000-Zeichen-Grenze.
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed", "Zusammenfassung": "x" * 2000})
    summary = out["Zusammenfassung"]
    assert len(summary) <= 2000
    assert "Sperrwunsch nach Ergebnis closed" in summary


def test_late_retry_does_not_restore_a_cleared_dnc(code: str) -> None:
    # Review PR #531: Eine späte Wiederholung setzt eine von Hand aufgehobene Sperre nicht zurück.
    out = _decide(
        code,
        "dnc_requested",
        {"Ergebnis": "dnc_requested", "Ende": "2026-01-01T10:00:00Z"},
        {"DNC": False},
    )
    assert out["_action"] == "done"
    assert out["_response"]["data"]["already_logged"] is True


def test_late_upgrade_does_not_restore_a_cleared_dnc(code: str) -> None:
    out = _decide(
        code,
        "dnc_requested",
        {"Ergebnis": "closed", "Ende": "2026-01-01T10:00:00Z"},
        {"DNC": False},
    )
    assert out["_action"] == "done"
    assert "_lead" not in out


def test_hang_up_replans_outbound_but_leaves_an_inbound_caller_alone(code: str) -> None:
    # #639: Aufgelegt nach unserem Anruf = neuer Versuch, Lead bleibt wählbar.
    ours = _decide(code, "no_answer", {}, {"Versuche": 1}, technical=True)["_lead"]
    assert ours["Nächster Versuch"] and "Wählbar" not in ours
    # Wer selbst anruft und auflegt, behält den schon vereinbarten Rückruf.
    theirs = _decide(code, "no_answer", {"Typ": "inbound"}, {"Versuche": 12}, technical=True)
    assert theirs["Ergebnis"] == "no_answer"
    assert theirs["_lead"] == {"id": LEAD["id"], "Reserviert bis": None}
