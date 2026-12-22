"""Sicherungen in n8n, die die Mutationsprobe vom 2026-12-17 nicht erkannte (#526).

Je Eingriff ein Test, der ihn umwirft: Kill-Switch, Anrufzeit, Wochentag, „Verify and reserve“,
Versuchs-Obergrenze, Ergebnisabgleich und die IF-Weichen in Agent-Tools. Fehler-Stopp: siehe
``test_n8n_fehler_stopp.py`` (#520). Alle Daten fiktiv.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import _fresh_lead, _selection, _verify

DISPATCHER = load_src("dispatcher.ts")
RECONCILE = load_src("ergebnisabgleich.ts")
TOOLS = load_src("agent-tools.ts")
CHANNELS = [{"id": "recKANAL000000001", "Kanal": "TEST Kanal"}]


def _gate(now: str = "2026-11-26T10:00:00+01:00", **cfg: str) -> list[Any]:
    values = {
        "dial_enabled": "true",
        "timezone": "Europe/Berlin",
        "call_days": "1,2,3,4,5",
        "call_window_start": "09:00",
        "call_window_end": "17:00",
        "livekit_api_key": "APItestkey01",
        "test_mode": "true",
        "anzeigenummer": "STEP-1",
    }
    values.update(cfg)
    return run_node(
        extract_js(DISPATCHER, "Gate"),
        nodes={"Load config": config_rows(**values), "Find offerable channels": CHANNELS},
        now=now,
    )


# ---------- Dispatcher: Gate ----------


@pytest.mark.parametrize("value", ["", "TRUE", "ja", "1", "true ", "on"])
def test_kill_switch_dials_only_on_exact_true(value: str) -> None:
    """Fail-closed: nur genau „true“ wählt. Vorher fiel „nur 'false' stoppt“ nicht auf."""
    expected_open = value.strip() == "true"  # der Code trimmt den Wert
    assert bool(_gate(dial_enabled=value)) is expected_open


def test_kill_switch_missing_key_does_not_dial() -> None:
    rows = [
        r for r in config_rows(timezone="Europe/Berlin") if r.get("Schlüssel") != "dial_enabled"
    ]
    out = run_node(
        extract_js(DISPATCHER, "Gate"),
        nodes={"Load config": rows, "Find offerable channels": CHANNELS},
        now="2026-11-26T10:00:00+01:00",
    )
    assert out == []


@pytest.mark.parametrize(
    ("now", "open_"),
    [
        ("2026-11-26T08:59:00+01:00", False),
        ("2026-11-26T09:00:00+01:00", True),
        ("2026-11-26T16:45:00+01:00", True),
        ("2026-11-26T16:46:00+01:00", False),  # letzter Start 15 Minuten vor Fensterende
        ("2026-11-26T18:00:00+01:00", False),
    ],
)
def test_call_window_both_ends(now: str, open_: bool) -> None:
    assert bool(_gate(now=now)) is open_


def test_call_days_exclude_weekdays() -> None:
    # Do 26.11.2026: nur Mo–Mi erlaubt → kein Lauf
    assert _gate(call_days="1,2,3") == []
    assert _gate(call_days="4")


# ---------- Dispatcher: Verify and reserve ----------


@pytest.mark.parametrize(
    "change",
    [{"DNC": True}, {"Wählbar": False}, {"Wählbar": None}],
    ids=["dnc", "nicht_waehlbar", "waehlbar_leer"],
)
def test_verify_never_reserves_blocked_lead(change: dict[str, Any]) -> None:
    lead = _fresh_lead() | change
    sel = _selection(lead["id"], "call-TESTLEAD000001-runA")
    assert _verify(DISPATCHER, lead, sel) == []


@pytest.mark.parametrize("campaign", [["recANDERE00000001"], [], None])
def test_verify_does_not_reserve_after_a_campaign_change(campaign: Any) -> None:
    """#215: Wechselt der Lead nach der Auswahl die Kampagne, passt der Leitfaden nicht mehr."""
    lead = _fresh_lead() | {"Kampagne": campaign}
    sel = _selection(lead["id"], "call-TESTLEAD000001-runA")
    assert _verify(DISPATCHER, lead, sel) == []


def test_verify_in_test_mode_reserves_only_test_data() -> None:
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    real = _fresh_lead() | {"Testdaten": False, "Eligibility Status": "eligible"}
    assert _verify(DISPATCHER, real, sel) == []  # _gate_run: test_only = True
    assert first_json(_verify(DISPATCHER, _fresh_lead(), sel))["Versuche"] == 1


def test_lead_queries_respect_max_attempts() -> None:
    clause = "{Versuche}<{{ $('Gate').first().json.max_attempts }}"
    for name in ("Find eligible leads", "Find priority leads"):
        start = DISPATCHER.index(f"name: '{name}'")
        block = DISPATCHER[start : DISPATCHER.index("\n});", start)]
        assert clause in block, name
    assert "{Versuche}<999" not in DISPATCHER


def test_verify_rejects_changed_attempt_count() -> None:
    """Versuche wurden seit der Auswahl hochgezählt (anderer Lauf): nicht reservieren."""
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    lead = _fresh_lead() | {"Versuche": 99}
    code = extract_js(DISPATCHER, "Verify and reserve")
    gate = {"test_only": True, "retry_hours": 24, "max_attempts": 3, "settle_seconds": 8}
    out = run_node(
        code,
        nodes={"Gate": [gate], "Select calls": [sel]},
        input_json=lead,
        now="2026-11-26T09:00:01Z",
    )
    assert out == []


# ---------- Ergebnisabgleich ----------

STALE = [
    {"id": "recCALL0000000001", "Call-ID": "call-TEST-0001", "Lead": ["recTESTLEAD000001"]},
    {"id": "recCALL0000000002", "Call-ID": "call-TEST-0002", "Lead": ["recTESTLEAD000001"]},
]


def test_reconcile_marks_call_failed() -> None:
    # $input.all() liest im Test-Runner die Items des ersten Nodes
    out = run_node(
        extract_js(RECONCILE, "Build call updates"), nodes={"Find calls without result": STALE}
    )
    rows = [i["json"] for i in out]
    assert [r["Ergebnis"] for r in rows] == ["failed", "failed"]
    assert all("vom Ergebnisabgleich gesetzt" in r["Zusammenfassung"] for r in rows)


def test_reconcile_locks_lead_once() -> None:
    out = run_node(
        extract_js(RECONCILE, "Build lead updates"), nodes={"Find calls without result": STALE}
    )
    [lead] = [i["json"] for i in out]
    assert lead["id"] == "recTESTLEAD000001"
    assert lead["Wählbar"] is False and lead["Reserviert bis"] is None
    assert "ohne Ergebnis" in lead["Fehlernotiz"]


# ---------- Agent-Tools: IF-Weichen ----------


def _if_block(src: str, name: str) -> str:
    start = src.index(f"name: '{name}'")
    return src[start : src.index("\n});", start)]


def test_request_valid_switch_routes_valid_requests_on() -> None:
    block = _if_block(TOOLS, "Request valid?")
    assert "leftValue: expr('{{ $json.valid }}')" in block
    assert "operation: 'true'" in block
    chain = re.sub(r"\s+", "", TOOLS[TOOLS.index("export default workflow") :])
    # #697: Fehlermeldungen der Agentin zweigen vorher ab, alles andere geht weiter wie bisher
    assert ".to(isValid.onTrue(isErrorReport.onTrue(errorEntry" in chain
    assert ".onFalse(loadConfig" in chain
    assert ".onFalse(respondBad))" in chain


def test_payment_switch_creates_invoice_only_for_invoice_action() -> None:
    block = _if_block(TOOLS, "Payment link: create?")
    assert "leftValue: expr('{{ $json._action }}')" in block
    assert "operation: 'equals' }, rightValue: 'invoice'" in block
    chain = re.sub(r"\s+", "", TOOLS[TOOLS.index("export default workflow") :])
    assert (
        "paymentCheck.to(paymentCanInvoice.onTrue(paymentInvoice.to(paymentResult.to(respond)))"
        ".onFalse(paymentResult))" in chain
    )
