"""Löschfrist Leads (#154): Frist aus Config, Kunden geschützt, DNC behält die Nummer."""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

NOW = "2026-12-08T03:15:00+01:00"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("loeschfrist.ts")


def _plan(src: str, leads: list[dict[str, Any]], **cfg: str) -> dict[str, Any]:
    nodes = {"Load config": config_rows(**cfg), "Find leads": leads}
    return first_json(run_node(extract_js(src, "Plan deletion"), nodes=nodes, now=NOW))


def _lead(rid: str, **f: Any) -> dict[str, Any]:
    base = {"id": rid, "Status": "closed_lost", "Ansprechpartner": "Max", "Telefon": "+4930123"}
    base.update(f)
    return base


def test_defaults_are_safe(src: str) -> None:
    leads = [_lead("recA", **{"Erstellt am": "2024-01-01T00:00:00.000Z"})]
    out = _plan(src, leads)
    assert out["active"] is False
    assert out["months"] == 60
    assert out["count"] == 0  # 2024 ist jünger als 5 Jahre
    assert "Probelauf" in out["log"]["Meldung"]


def test_due_after_configured_months(src: str) -> None:
    leads = [
        _lead("recOld", **{"Erstellt am": "2026-01-01T00:00:00.000Z"}),
        _lead("recNew", **{"Erstellt am": "2026-11-01T00:00:00.000Z"}),
    ]
    out = _plan(src, leads, loeschfrist_nicht_kunde_monate="6", loeschung_aktiv="true")
    assert out["active"] is True
    assert [u["id"] for u in out["updates"]] == ["recOld"]
    upd = out["updates"][0]
    assert upd["Ansprechpartner"] == "" and upd["Telefon"] == "" and upd["Wählbar"] is False
    assert "Personendaten geleert: 1" in out["log"]["Meldung"]


def test_last_contact_extends_deadline_unless_import(src: str) -> None:
    lead = _lead(
        "recA",
        **{
            "Erstellt am": "2026-01-01T00:00:00.000Z",
            "Letzter Versuch": "2026-10-01T09:00:00.000Z",
        },
    )
    assert _plan(src, [lead], loeschfrist_nicht_kunde_monate="6")["count"] == 0
    out = _plan(
        src, [lead], loeschfrist_nicht_kunde_monate="6", loeschfrist_nicht_kunde_ab="import"
    )
    assert out["count"] == 1


@pytest.mark.parametrize("status", ["paid", "fulfilled", "payment_pending", "verbally_closed"])
def test_customers_never_touched(src: str, status: str) -> None:
    lead = _lead("recK", Status=status, **{"Erstellt am": "2020-01-01T00:00:00.000Z"})
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1", loeschung_aktiv="true")
    assert out["count"] == 0 and out["skipped"] == 1


def test_dnc_keeps_phone(src: str) -> None:
    lead = _lead("recD", DNC=True, **{"Erstellt am": "2020-01-01T00:00:00.000Z"})
    upd = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")["updates"][0]
    assert "Telefon" not in upd
    assert upd["Ansprechpartner"] == ""


def test_reserved_lead_skipped(src: str) -> None:
    lead = _lead(
        "recR",
        **{"Erstellt am": "2020-01-01T00:00:00.000Z", "Reserviert bis": "2026-12-08T10:00:00.000Z"},
    )
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 0 and out["skipped"] == 1


@pytest.mark.parametrize("bad", ["0", "abc", "121", "6.5", ""])
def test_invalid_months_fall_back_to_placeholder(src: str, bad: str) -> None:
    assert _plan(src, [], loeschfrist_nicht_kunde_monate=bad)["months"] == 60


def test_active_only_with_exact_true(src: str) -> None:
    assert _plan(src, [], loeschung_aktiv="ja")["active"] is False


def test_cleared_dnc_lead_not_counted_again(src: str) -> None:
    lead = {
        "id": "recD",
        "Status": "dnc",
        "Telefon": "+4930123",
        "Erstellt am": "2020-01-01T00:00:00.000Z",
    }
    assert _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")["count"] == 0
