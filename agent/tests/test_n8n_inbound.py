"""Tests der Code-Nodes aus „StepSales – Inbound“ (n8n/workflows/src/inbound.ts, #65)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "airtable" / "schema.json"
INBOUND_TOOLS = ["lookup_caller", "link_inbound_call", "create_inbound_lead"]

LEAD = {
    "id": "recTESTLEAD000001",
    "Firma": "TEST Musterbau GmbH",
    "Ansprechpartner": "Anna Test",
    "Telefon normalisiert": "+4930123456789",
    "Status": "proposal_pending",
    "Testdaten": True,
    "Anrufhistorie": "25.11. Angebot M besprochen\n26.11. Rückruf vereinbart",
}


@pytest.fixture(scope="module")
def inbound_src() -> str:
    return load_src("inbound.ts")


def _validate(src: str, body: dict[str, Any]) -> dict[str, Any]:
    return first_json(run_node(extract_js(src, "Validate inbound"), input_json={"body": body}))


def _body(tool: str, **args: Any) -> dict[str, Any]:
    return {"tool": tool, "call_id": "call-TEST-0001", "agent": "stepsales-inbound", "args": args}


def test_table_ids_match_airtable_schema(inbound_src: str) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    ids = {t["name"]: t["id"] for t in schema["tables"]}
    base = re.search(r"value: '(app[A-Za-z0-9]+)'", inbound_src)
    assert base and base.group(1) == schema["baseId"]
    for const, table in {"T_LEADS": "Leads", "T_ANRUFE": "Anrufe", "T_CONFIG": "Config"}.items():
        found = re.search(rf"const {const} = \{{[^}}]*value: '([^']+)'", inbound_src)
        assert found and found.group(1) == ids[table], const


def test_router_knows_exactly_the_three_tools(inbound_src: str) -> None:
    routed = re.findall(r"outputKey: '(\w+)'", inbound_src)
    assert [t for t in routed if t in INBOUND_TOOLS] == INBOUND_TOOLS


def test_validate_rejects_bad_requests(inbound_src: str) -> None:
    assert _validate(inbound_src, _body("get_packages"))["valid"] is False
    other_agent = dict(_body("lookup_caller"), agent="stepsales-gemini")
    assert _validate(inbound_src, other_agent)["valid"] is False
    bad_call = dict(_body("lookup_caller"), call_id="x y")
    assert _validate(inbound_src, bad_call)["valid"] is False
    assert _validate(inbound_src, _body("link_inbound_call", lead_id="nope"))["valid"] is False
    assert _validate(inbound_src, _body("create_inbound_lead"))["valid"] is False


def test_validate_normalises_phone_and_strips_formula_chars(inbound_src: str) -> None:
    out = _validate(
        inbound_src,
        _body("lookup_caller", caller_number="030 1234 56789", firma="Muster'bau\"{}", name="A"),
    )
    assert out["valid"] is True
    assert out["phones"] == ["+4930123456789"]
    assert out["firma"] == "Musterbau"
    assert "'" not in out["firma"]
    assert out["formula"] == (
        "OR({Telefon normalisiert}='+4930123456789', FIND(LOWER('Musterbau'), LOWER({Firma})))"
    )
    assert out["formula_phone"] == "OR({Telefon normalisiert}='+4930123456789')"


def _lookup(src: str, leads: list[dict[str, Any]], **cfg: str) -> dict[str, Any]:
    req = _validate(src, _body("lookup_caller", caller_number="+4930123456789"))
    return first_json(
        run_node(
            extract_js(src, "Lookup: build"),
            nodes={
                "Validate inbound": [req],
                "Load config": config_rows(**cfg),
                "Lookup: find leads": leads,
                "Find call": [],
            },
        )
    )


def test_lookup_identifies_unique_phone_match_and_holds_lead(inbound_src: str) -> None:
    out = _lookup(inbound_src, [LEAD], inbound_hold_minutes="30")
    data = out["response"]["data"]
    assert data["identified"] is True
    assert data["lead_id"] == LEAD["id"]
    assert data["matches"][0]["anrufhistorie"] == [
        "25.11. Angebot M besprochen",
        "26.11. Rückruf vereinbart",
    ]
    assert out["callRec"]["Lead"] == [LEAD["id"]]
    assert out["callRec"]["Typ"] == "inbound"
    assert out["hold"]["id"] == LEAD["id"]
    assert out["hold"]["Reserviert bis"] == "2026-11-26T09:30:00.000Z"


def test_lookup_without_unique_match_asks_for_confirmation(inbound_src: str) -> None:
    out = _lookup(inbound_src, [LEAD, dict(LEAD, id="recTESTLEAD000002")])
    data = out["response"]["data"]
    assert data["identified"] is False
    assert data["confirm_needed"] is True
    assert out["hold"] is None
    assert "Lead" not in out["callRec"]
    none = _lookup(inbound_src, [])
    assert "create_inbound_lead" in none["response"]["data"]["hint"]
    assert none["callRec"]["Testdaten"] is True


def test_link_rejects_call_bound_to_other_lead(inbound_src: str) -> None:
    req = _validate(inbound_src, _body("link_inbound_call", lead_id=LEAD["id"]))
    out = first_json(
        run_node(
            extract_js(inbound_src, "Link: build"),
            nodes={
                "Validate inbound": [req],
                "Load config": [],
                "Link: get lead": [LEAD],
                "Find call": [{"id": "recCALL0000000001", "Lead": ["recOTHERLEAD00001"]}],
            },
        )
    )
    assert out["_action"] == "reject"
    assert out["response"]["error"]["code"] == "call_lead_mismatch"


def test_create_new_lead_is_not_dialable(inbound_src: str) -> None:
    req = _validate(
        inbound_src,
        _body(
            "create_inbound_lead",
            firma="TEST Neu GmbH",
            caller_number="+4930999999",
            email="x@example.com",
        ),
    )
    out = first_json(
        run_node(
            extract_js(inbound_src, "Create: decide"),
            nodes={
                "Validate inbound": [req],
                "Load config": [],
                "Create: find by phone": [],
            },
        )
    )
    assert out["_action"] == "create"
    assert out["Wählbar"] is False
    assert out["Quelle Portal"] == "inbound"
    assert out["E-Mail"] == "x@example.com"
    assert out["Telefon"] == "+4930999999"
