"""Rückruf absichern (#60): Planung in Agent-Tools, Überwachung im Ergebnisabgleich.

Der Testanruf endet Do 26.11.2026 10:00 Berlin (= 09:00 UTC). Anruffenster 09:00-17:00, Mo-Fr.
"""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import CALL, LEAD, REQ


@pytest.fixture(scope="module")
def agent_tools_src() -> str:
    return load_src("agent-tools.ts")


@pytest.fixture(scope="module")
def reconcile_src() -> str:
    return load_src("ergebnisabgleich.ts")


def _callback(src: str, callback_iso: str | None, **config: str) -> dict[str, Any]:
    args: dict[str, Any] = {"outcome": "callback_agreed", "summary": "Rückruf vereinbart"}
    if callback_iso is not None:
        args["callback_iso"] = callback_iso
    req = dict(REQ)
    req.update(tool="log_call_outcome", seq=5, key="call-TEST-0001:log_call_outcome:5", args=args)
    out = first_json(
        run_node(
            extract_js(src, "Outcome: decide"),
            nodes={
                "Validate request": [req],
                "Load config": config_rows(timezone="Europe/Berlin", **config),
                "Get lead": [dict(LEAD)],
                "Find call": [dict(CALL)],
            },
        )
    )
    lead = out["_lead"]
    assert lead["Wählbar"] is True, lead
    assert lead["Versuche"] == 0
    assert lead["Nächster Versuch"] == lead["Rückruf am"]
    assert lead["Nächster Schritt"] == "callback_agreed"
    return lead


def test_exact_time_is_kept(agent_tools_src: str) -> None:
    lead = _callback(agent_tools_src, "2026-11-27T14:30:00+01:00")
    assert lead["Rückruf am"] == "2026-11-27T13:30:00.000Z"
    assert "Fehlernotiz" not in lead


def test_day_without_time_uses_default_time(agent_tools_src: str) -> None:
    lead = _callback(agent_tools_src, "2026-11-30")
    assert lead["Rückruf am"] == "2026-11-30T09:00:00.000Z"
    assert "Fehlernotiz" not in lead
    later = _callback(agent_tools_src, "2026-11-30", callback_default_time="14:15")
    assert later["Rückruf am"] == "2026-11-30T13:15:00.000Z"


def test_next_week_is_planned_instead_of_locked(agent_tools_src: str) -> None:
    lead = _callback(agent_tools_src, "2026-W49")
    assert lead["Rückruf am"] == "2026-11-30T09:00:00.000Z"
    assert "Fehlernotiz" not in lead


def test_current_week_already_started_calls_back_soon(agent_tools_src: str) -> None:
    lead = _callback(agent_tools_src, "2026-W48")
    assert lead["Rückruf am"] == "2026-11-26T10:00:00.000Z"


def test_missing_time_uses_default_and_flags(agent_tools_src: str) -> None:
    lead = _callback(agent_tools_src, None)
    assert lead["Rückruf am"] == "2026-12-03T09:00:00.000Z"
    assert "ohne Zeitangabe" in lead["Fehlernotiz"]
    shorter = _callback(agent_tools_src, "", callback_default_days="3")
    assert shorter["Rückruf am"] == "2026-11-30T09:00:00.000Z"  # So 29.11. -> Mo


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("nächste Woche", "ungültiger Angabe"),
        ("2026-02-30", "ungültiger Angabe"),
        ("2026-11-20T10:00:00+01:00", "Vergangenheit"),
        ("2026-11-20", "Vergangenheit"),
    ],
)
def test_invalid_or_past_value_falls_back(agent_tools_src: str, value: str, reason: str) -> None:
    lead = _callback(agent_tools_src, value)
    assert lead["Rückruf am"] == "2026-12-03T09:00:00.000Z"
    assert reason in lead["Fehlernotiz"]


def test_outside_call_hours_moves_to_next_window(agent_tools_src: str) -> None:
    evening = _callback(agent_tools_src, "2026-11-27T19:00:00+01:00")
    assert evening["Rückruf am"] == "2026-11-30T08:00:00.000Z"  # Fr abends -> Mo 09:00
    assert "verschoben" in evening["Fehlernotiz"]
    early = _callback(agent_tools_src, "2026-11-27T07:30:00+01:00")
    assert early["Rückruf am"] == "2026-11-27T08:00:00.000Z"
    blocked = _callback(agent_tools_src, "2026-11-30", sperrtage="2026-11-30")
    assert blocked["Rückruf am"] == "2026-12-01T09:00:00.000Z"  # Sperrtag -> Di 10:00


def _overdue(src: str, leads: list[dict[str, Any]], minutes: str | None = None) -> list[Any]:
    cfg = config_rows(callback_overdue_minutes=minutes) if minutes else []
    return run_node(
        extract_js(src, "Build overdue callback log"),
        nodes={"Load callback config": cfg, "Find overdue callbacks": leads},
    )


def test_overdue_callback_writes_error_log(reconcile_src: str) -> None:
    due = {"id": "recTESTLEAD000001", "Rückruf am": "2026-11-26T08:00:00.000Z", "Wählbar": True}
    out = _overdue(reconcile_src, [dict(due, Testdaten=True)])
    assert len(out) == 1
    log = out[0]["json"]
    assert log["Stufe"] == "error"
    assert log["Quelle"] == "n8n"
    assert log["Lead-ID"] == "recTESTLEAD000001"
    assert log["Kurztext"] == "Rückruf überfällig · recTESTLEAD000001 · 2026-11-26T08:00:00.000Z"
    assert log["Zeit"] == "2026-11-26T08:30:00.000Z"
    assert log["Testdaten"] is True
    assert "26.11.2026 09:00" in log["Meldung"]


def test_overdue_ignores_dialed_or_not_yet_late(reconcile_src: str) -> None:
    dialed = {
        "id": "recTESTLEAD000001",
        "Rückruf am": "2026-11-26T08:00:00.000Z",
        "Letzter Versuch": "2026-11-26T08:02:00.000Z",
    }
    early_try = dict(
        dialed, id="recTESTLEAD000002", **{"Letzter Versuch": "2026-11-25T10:00:00.000Z"}
    )
    recent = {"id": "recTESTLEAD000003", "Rückruf am": "2026-11-26T08:45:00.000Z"}
    out = _overdue(reconcile_src, [dialed, early_try, recent])
    assert [i["json"]["Lead-ID"] for i in out] == ["recTESTLEAD000002"]
    assert (
        _overdue(reconcile_src, [dict(dialed, id="recX", **{"Letzter Versuch": None})], "90") == []
    )
