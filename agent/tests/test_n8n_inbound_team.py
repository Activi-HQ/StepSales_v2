"""#597: Eingehende Anrufe mit Zusage an das Team – „Outcome: decide“ meldet sie per Fehler-Log."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import CALL, LEAD, REQ

SRC = load_src("agent-tools.ts")


def _decide(
    outcome: str,
    *,
    lead: dict[str, Any] | None = None,
    call: dict[str, Any] | None = None,
    args: dict[str, Any] | None = None,
) -> dict[str, Any]:
    req = dict(
        REQ,
        tool="log_call_outcome",
        args={"outcome": outcome, "summary": "S"} | (args or {}),
    )
    nodes = {
        "Validate request": [req],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Get lead": [dict(LEAD) | (lead or {})],
        "Find call": [dict(CALL) | (call or {})],
    }
    return first_json(run_node(extract_js(SRC, "Outcome: decide"), nodes=nodes))


@pytest.mark.parametrize("status", ["paid", "onboarding_pending", "fulfilled"])
@pytest.mark.parametrize("outcome", ["material_promised", "offer_promised"])
def test_paying_customer_inbound_is_reported(status: str, outcome: str) -> None:
    out = _decide(
        outcome,
        lead={"Status": status, "Wählbar": True},
        call={"Typ": "inbound"},
    )
    log = out["_log"]
    assert log["Stufe"] == "error" and log["Alert gesendet"] is False
    assert "Zahlender Kunde" in log["Kurztext"]
    assert "Team meldet sich" in log["Meldung"]
    assert log["Lead-ID"] == LEAD["id"]
    assert log["Meldung"].endswith("/tblaT64e3mBSfULhx/" + LEAD["id"])
    assert len(log["Meldung"]) <= 200
    dump = json.dumps(log, ensure_ascii=False)
    private = [str(LEAD[k]) for k in ("Firma", "Telefon", "Ansprechpartner") if LEAD.get(k)]
    assert private and not any(v in dump for v in private)
    assert out["_lead"].get("Wählbar") is False


@pytest.mark.parametrize("outcome", ["material_promised", "offer_promised"])
def test_dnc_contact_with_explicit_offer_is_reported_and_stays_blocked(outcome: str) -> None:
    out = _decide(
        outcome,
        lead={"DNC": True, "Status": "dnc", "Wählbar": True},
        call={"Typ": "inbound"},
    )
    log = out["_log"]
    assert log["Stufe"] == "error" and log["Alert gesendet"] is False
    assert "Sperrliste" in log["Kurztext"]
    assert "Angebot" in log["Meldung"] and "Sperre bleibt" in log["Meldung"]
    assert "kein Anruf geplant" in log["Meldung"]
    assert len(log["Meldung"]) <= 200
    lead = out["_lead"]
    assert lead["DNC"] is True and "Status" not in lead
    assert lead["Wählbar"] is False
    assert lead["Nächster Versuch"] is None and lead["Rückruf am"] is None


@pytest.mark.parametrize("outcome", ["material_promised", "offer_promised"])
def test_paying_customer_inbound_alert_survives_human_request(outcome: str) -> None:
    out = _decide(
        outcome,
        lead={"Status": "paid", "Wählbar": True},
        call={"Typ": "inbound"},
        args={"human_requested": True},
    )
    logs = [out["_log"], out["_teamLog"]]
    assert all(log and log["Stufe"] == "error" for log in logs)
    kinds = {log["Kurztext"].split(" · ")[0] for log in logs}
    assert kinds == {"Person möchte einen Menschen sprechen", "Zahlender Kunde ruft an"}
    lead = out["_lead"]
    assert lead["Wählbar"] is False and "Person möchte" in lead["Fehlernotiz"]


@pytest.mark.parametrize("outcome", ["material_promised", "offer_promised"])
def test_dnc_offer_alert_survives_human_request_and_stays_blocked(outcome: str) -> None:
    out = _decide(
        outcome,
        lead={"DNC": True, "Status": "dnc", "Wählbar": True},
        call={"Typ": "inbound"},
        args={"human_requested": True},
    )
    logs = [out["_log"], out["_teamLog"]]
    assert all(log and log["Stufe"] == "error" for log in logs)
    kinds = {log["Kurztext"].split(" · ")[0] for log in logs}
    assert kinds == {
        "Person möchte einen Menschen sprechen",
        "Kontakt auf der Sperrliste will ausdrücklich ein Angebot",
    }
    lead = out["_lead"]
    assert lead["DNC"] is True and "Status" not in lead
    assert lead["Wählbar"] is False
    assert lead["Nächster Versuch"] is None and lead["Rückruf am"] is None


def test_paying_customer_inbound_alert_survives_open_human_note() -> None:
    out = _decide(
        "offer_promised",
        lead={
            "Status": "paid",
            "Wählbar": False,
            "Fehlernotiz": "20.12.2026 10:00 Person möchte einen Menschen sprechen – offen",
        },
        call={"Typ": "inbound"},
    )
    assert out["_log"]["Kurztext"].startswith("Zahlender Kunde ruft an · ")
    assert out["_teamLog"] is None


def test_outcome_human_request_returns_human_and_team_log() -> None:
    js = extract_js(SRC, "Outcome: human request")
    human = {"Kurztext": "Person möchte einen Menschen sprechen · recTESTLEAD000001"}
    team = {"Kurztext": "Zahlender Kunde ruft an · recTESTLEAD000001"}
    out = run_node(js, nodes={"Outcome: decide": [{"_log": human, "_teamLog": team}]})
    assert [item["json"] for item in out] == [human, team]
    only = run_node(js, nodes={"Outcome: decide": [{"_log": human, "_teamLog": None}]})
    assert [item["json"] for item in only] == [human]


@pytest.mark.parametrize(
    ("outcome", "lead", "call"),
    [
        ("material_promised", {"Status": "paid"}, {}),
        ("material_promised", {"Status": "paid"}, {"Typ": "outbound"}),
        ("callback_agreed", {"Status": "paid"}, {"Typ": "inbound"}),
        ("material_promised", {"DNC": True, "Status": "dnc"}, {}),
        ("closed", {"DNC": True, "Status": "dnc"}, {"Typ": "inbound"}),
        ("material_promised", {"Status": "reached"}, {"Typ": "inbound"}),
    ],
)
def test_other_calls_are_not_reported(
    outcome: str, lead: dict[str, Any], call: dict[str, Any]
) -> None:
    out = _decide(outcome, lead=lead, call=call)
    assert out["_log"] is None and out["_teamLog"] is None
