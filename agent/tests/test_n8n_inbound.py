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


def _lookup(
    src: str, leads: list[dict[str, Any]], args: dict[str, Any] | None = None, **cfg: str
) -> dict[str, Any]:
    req = _validate(src, _body("lookup_caller", **(args or {"caller_number": "+4930123456789"})))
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


# --- #521 (M10): Erkennung nur über die Anruferkennung, Kandidaten ohne Fremddaten ---


def test_spoken_number_alone_does_not_identify(inbound_src: str) -> None:
    """Fremde Nummer genannt, eigene Anruferkennung unbekannt: Kandidat, kein Treffer."""
    lead = dict(LEAD, **{"Notizen Team": "intern"})
    out = _lookup(
        inbound_src,
        [lead],
        {"caller_number": "+4930999999999", "spoken_number": "030 123456789"},
    )
    data = out["response"]["data"]
    assert data["identified"] is False and data["lead_id"] is None
    assert data["matches"] == [{"lead_id": LEAD["id"], "match": "kandidat", "firma": LEAD["Firma"]}]
    assert out["hold"] is None and "Lead" not in out["callRec"]
    assert "nichts aus den Treffern vorlesen" in data["hint"]


def test_identified_caller_gets_no_team_notes(inbound_src: str) -> None:
    out = _lookup(inbound_src, [dict(LEAD, **{"Notizen Team": "TEST-NOTIZ-7f3a"})])
    data = out["response"]["data"]
    assert data["identified"] is True
    assert "notizen_team" not in data["matches"][0]
    assert "TEST-NOTIZ-7f3a" not in json.dumps(out["response"], ensure_ascii=False)


@pytest.mark.parametrize(
    "firma", ["GmbH", "GmbH & Co. KG", "AG", "e.K.", "UG (haftungsbeschränkt)"]
)
def test_legal_form_alone_does_not_search(inbound_src: str, firma: str) -> None:
    out = _validate(inbound_src, _body("lookup_caller", firma=firma))
    assert out["formula"] == "FALSE()", out["formula"]


def test_company_search_ignores_legal_form(inbound_src: str) -> None:
    out = _validate(inbound_src, _body("lookup_caller", firma="Muster Bau GmbH & Co. KG"))
    assert out["formula"] == "OR(FIND(LOWER('Muster Bau'), LOWER({Firma})))"


CALLER = "{Telefon normalisiert}='+4930999999'"
SPOKEN = "{Telefon normalisiert}='+4930123456789'"


@pytest.mark.parametrize(
    ("args", "formula"),
    [
        ({"name": "Anna Test", "caller_number": "+4930999999"}, CALLER),
        # genannte Nummer allein ordnet nie zu (#521)
        ({"name": "Anna Test", "telefon": "030 123456789"}, "FALSE()"),
        ({"firma": "GmbH", "telefon": "030 123456789"}, "FALSE()"),
        # #645: genannte Nummer und Firma zusammen, auch ohne Anruferkennung
        (
            {"firma": "Musterbau GmbH", "telefon": "030 123456789"},
            f"OR(FALSE(), AND(OR({SPOKEN}), FIND(LOWER('Musterbau'), LOWER({{Firma}}))))",
        ),
    ],
)
def test_create_finds_existing_lead_by_caller_id_or_number_and_company(
    inbound_src: str, args: dict[str, Any], formula: str
) -> None:
    req = _validate(inbound_src, _body("create_inbound_lead", **args))
    assert req["formula_create"] == formula
    block = inbound_src.split("name: 'Create: find by phone'")[1].split("const createDecide")[0]
    assert "json.formula_create" in block and "json.formula_phone" not in block


def test_create_prefers_the_lead_of_the_caller_id(inbound_src: str) -> None:
    args = {"firma": "Musterbau", "caller_number": "+4930999999", "telefon": "030 123456789"}
    by_caller = {"id": "recTESTLEAD000002", "Telefon normalisiert": "+4930999999"}
    for leads, lead_id in [([LEAD, by_caller], by_caller["id"]), ([LEAD], LEAD["id"])]:
        out = first_json(
            run_node(
                extract_js(inbound_src, "Create: decide"),
                nodes={
                    "Validate inbound": [
                        _validate(inbound_src, _body("create_inbound_lead", **args))
                    ],
                    "Load config": [],
                    "Create: find by phone": leads,
                },
            )
        )
        assert (out["_action"], out["lead_id"]) == ("existing", lead_id)


def test_create_reuses_the_lead_already_linked_to_the_call(inbound_src: str) -> None:
    """Wiederholung bei unterdrückter Nummer: Der Anruf trägt den Lead schon."""
    req = _validate(inbound_src, _body("create_inbound_lead", firma="TEST Neu GmbH"))
    out = first_json(
        run_node(
            extract_js(inbound_src, "Create: decide"),
            nodes={
                "Validate inbound": [req],
                "Load config": [],
                "Find call": [{"id": "recCALL0000000001", "Lead": [LEAD["id"]]}],
                "Create: find by phone": [dict(LEAD, id="recTESTLEAD000009"), LEAD],
            },
        )
    )
    assert (out["_action"], out["lead_id"]) == ("existing", LEAD["id"])
    block = inbound_src.split("name: 'Create: find by phone'")[1].split("const createDecide")[0]
    assert "$('Find call')" in block and "RECORD_ID()=" in block


def test_create_returns_dnc_of_existing_lead(inbound_src: str) -> None:
    req = _validate(
        inbound_src, _body("create_inbound_lead", firma="TEST", caller_number="+4930123456789")
    )
    existing = dict(LEAD, DNC=True, Status="dnc")
    decide = first_json(
        run_node(
            extract_js(inbound_src, "Create: decide"),
            nodes={
                "Validate inbound": [req],
                "Load config": [],
                "Create: find by phone": [existing],
            },
        )
    )
    assert decide == {
        "_action": "existing",
        "lead_id": LEAD["id"],
        "existing": True,
        "status": "dnc",
        "dnc": True,
    }
    payload = first_json(
        run_node(
            extract_js(inbound_src, "Create: call payload"),
            nodes={
                "Validate inbound": [req],
                "Load config": [],
                "Create: decide": [decide],
                "Find call": [],
            },
        )
    )
    result = first_json(
        run_node(
            extract_js(inbound_src, "Create result"), nodes={"Create: call payload": [payload]}
        )
    )["data"]
    assert result["dnc"] is True and result["status"] == "dnc" and result["existing"] is True
    assert "nicht verkaufen" in result["hint"]


def test_caller_found_by_own_search_even_if_general_search_is_full(inbound_src: str) -> None:
    """Graphify, PR #538: Fünf Firmen-Treffer füllen „Lookup: find leads“; der Lead mit der
    Anrufernummer kommt über „Lookup: find caller“ und wird erkannt."""
    others = [
        dict(LEAD, id=f"recTESTLEAD00010{n}", **{"Telefon normalisiert": f"+49301000{n}"})
        for n in range(5)
    ]
    req = _validate(
        inbound_src, _body("lookup_caller", caller_number="+4930123456789", firma="Muster")
    )
    out = first_json(
        run_node(
            extract_js(inbound_src, "Lookup: build"),
            nodes={
                "Validate inbound": [req],
                "Load config": config_rows(),
                "Lookup: find caller": [dict(LEAD)],
                "Lookup: find leads": others,
                "Find call": [],
            },
        )
    )
    data = out["response"]["data"]
    assert data["identified"] is True and data["lead_id"] == LEAD["id"]
    block = inbound_src[inbound_src.index("name: 'Lookup: find caller'") :][:700]
    assert "json.formula_caller" in block and "limit: 2" in block


def test_lookup_never_relinks_call_bound_to_other_lead(inbound_src: str) -> None:
    """Graphify, PR #538: Anruf gehört schon einem anderen Lead: kein stilles Umhängen."""
    req = _validate(inbound_src, _body("lookup_caller", caller_number="+4930123456789"))
    out = first_json(
        run_node(
            extract_js(inbound_src, "Lookup: build"),
            nodes={
                "Validate inbound": [req],
                "Load config": config_rows(),
                "Lookup: find caller": [dict(LEAD)],
                "Lookup: find leads": [],
                "Find call": [{"id": "recCALL0000000001", "Lead": ["recOTHERLEAD00001"]}],
            },
        )
    )
    assert out["response"]["data"]["identified"] is False
    assert "Lead" not in out["callRec"] and out["hold"] is None
