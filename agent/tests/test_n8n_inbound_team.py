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
) -> dict[str, Any]:
    req = dict(REQ, tool="log_call_outcome", args={"outcome": outcome, "summary": "S"})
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
    assert _decide(outcome, lead=lead, call=call)["_log"] is None
