"""#243: eigene Rufnummer je Kampagne, ausgehend und eingehend. Alle Nummern und Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

import pytest
from conftest import make_metadata
from kampagne_fixture import CAMPAIGN_REC, CAMPAIGN_ROW, GUIDE_ROW, campaign_nodes
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_call_opening import HUMAN, DialCtx, dial
from test_inbound import LEAD as LEAD_ID
from test_inbound import MATCH, OTHER, _agent
from test_n8n_dispatcher_kampagne import NOW, camp, guide, lead, pick
from test_n8n_inbound import LEAD, _body, _validate

from stepsales_agent.call_context import MetadataError, parse_metadata

SHARED = "+4930000000000"
NUM_1, NUM_2 = "+4930000000001", "+4930000000002"
TRUNK_1, TRUNK_2 = "ST_TESTeins1", "ST_TESTzwei2"
REC_2 = "recKAMPAGNE00002"
ROW_1 = dict(CAMPAIGN_ROW, **{"Rufnummer": NUM_1, "SIP-Trunk": TRUNK_1})
ROW_2 = dict(
    CAMPAIGN_ROW,
    **{
        "id": REC_2,
        "Kampagne": "TEST Kampagne Zwei",
        "Kampagnen-ID": "TEST_KAMPAGNE_2",
        "Rufnummer": NUM_2,
        "SIP-Trunk": TRUNK_2,
    },
)
GUIDES = [GUIDE_ROW, guide(id="recLEITFADEN0002", Kampagne=[REC_2])]
DISPATCHER, INBOUND = load_src("dispatcher.ts"), load_src("inbound.ts")
SELECT = extract_js(DISPATCHER, "Select calls")


# ---- ausgehend --------------------------------------------------------------------------------


def test_each_campaign_dials_with_its_own_number_and_trunk() -> None:
    leads = [lead(1), lead(2, Kampagne=[REC_2])]
    picked = pick(SELECT, leads, campaigns=[ROW_1, ROW_2], guides=GUIDES)
    rows = [{"id": s["lead_id"], "Firma": "TEST GmbH", "Testdaten": True} for s in picked]
    nodes = {
        "Select calls": picked,
        "Find first calls": [],
        "Find postings": [],
        "Confirm reservation": rows,
    }
    out = run_node(extract_js(DISPATCHER, "Build dispatch"), nodes=nodes)
    calls = [parse_metadata(o["json"]["_metadata"], room_name=o["json"]["Call-ID"]) for o in out]
    assert {(c.campaign.id, c.sip_number, c.sip_trunk_id) for c in calls if c.campaign} == {
        ("TEST_KAMPAGNE_1", NUM_1, TRUNK_1),
        ("TEST_KAMPAGNE_2", NUM_2, TRUNK_2),
    }


def test_campaign_without_own_number_uses_the_shared_one() -> None:
    [sel] = pick(SELECT, [lead(1)])
    assert (sel["sip_number"], sel["sip_trunk_id"]) == (None, None)
    call = parse_metadata(make_metadata(), room_name=json.loads(make_metadata())["call_id"])
    assert (call.sip_number, call.sip_trunk_id) == (None, None)


BAD_LINES: list[tuple[Any, Any]] = [
    (NUM_1, None),
    (None, TRUNK_1),
    ("030 0000001", TRUNK_1),
    ("+41440000001", TRUNK_1),
    (NUM_1, "TRUNK"),
    (" ", TRUNK_1),
]


@pytest.mark.parametrize(("number", "trunk"), BAD_LINES)
def test_incomplete_own_number_is_never_dialed(number: Any, trunk: Any) -> None:
    row = camp(**{"Rufnummer": number, "SIP-Trunk": trunk})
    assert pick(SELECT, [lead(1)], campaigns=[row]) == []
    # zweite Sicherung im Agent: nie still auf die gemeinsame Nummer ausweichen
    data = dict(json.loads(make_metadata()), sip_number=number, sip_trunk_id=trunk)
    with pytest.raises(MetadataError, match="der Kampagne"):
        parse_metadata(json.dumps(data), room_name=data["call_id"])


async def test_agent_dials_through_the_line_of_the_campaign(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = DialCtx()
    assert (await dial(monkeypatch, ctx, HUMAN))[0]
    assert (ctx.requests[0][0].sip_trunk_id, ctx.requests[0][0].sip_number) == ("ST_TEST", "")
    ctx = DialCtx()
    assert (await dial(monkeypatch, ctx, HUMAN, sip_number=NUM_2, sip_trunk_id=TRUNK_2))[0]
    assert (ctx.requests[0][0].sip_trunk_id, ctx.requests[0][0].sip_number) == (TRUNK_2, NUM_2)


def test_do_not_call_holds_across_all_numbers() -> None:
    """Sperrwunsch aus Kampagne 1, Lead derselben Firma in Kampagne 2 mit eigener Nummer."""
    blocked = lead(1, DNC=True, **{"Firma (Datensatz)": ["recTESTFIRMA00001"]})
    other = lead(2, Kampagne=[REC_2], **{"Firma (Datensatz)": ["recTESTFIRMA00001"]})
    nodes = {
        "Gate": [{"max_parallel": 4, "max_call_seconds": 600, "ab_split": 100, "retry_slots": ""}],
        "Find active calls": [],
        "Find due appointments": [],
        "Find priority leads": [],
        "Find eligible leads": [other],
        **campaign_nodes(campaigns=[ROW_1, ROW_2], guides=GUIDES),
    }
    assert len(run_node(SELECT, nodes=nodes, now=NOW)) == 1
    assert run_node(SELECT, nodes={**nodes, "Find blocked leads": [blocked]}, now=NOW) == []


# ---- eingehend --------------------------------------------------------------------------------


def _inbound(node: str, tool: str, args: dict[str, Any], **nodes: Any) -> dict[str, Any]:
    all_nodes = {
        "Validate inbound": [_validate(INBOUND, _body(tool, **args))],
        "Load config": config_rows(anzeigenummer=SHARED, test_mode="false"),
        "Find call": [],
        **campaign_nodes(campaigns=[ROW_1, ROW_2], guides=GUIDES),
        **nodes,
    }
    return first_json(run_node(extract_js(INBOUND, node), nodes=all_nodes, now=NOW))


def _lookup(called: str | None, rec: str = CAMPAIGN_REC, **nodes: Any) -> dict[str, Any] | None:
    args = {"caller_number": "+4930123456789", "called_number": called}
    leads = [dict(LEAD, Kampagne=[rec])]
    out = _inbound("Lookup: build", "lookup_caller", args, **{"Lookup: find leads": leads}, **nodes)
    assert out["response"]["data"]["identified"] is True
    return out["response"]["data"]["kampagne"]


def test_called_number_decides_the_campaign() -> None:
    assert _lookup(NUM_1)["id"] == "TEST_KAMPAGNE_1"
    assert _lookup(NUM_2, REC_2)["id"] == "TEST_KAMPAGNE_2"
    # Lead aus Kampagne 1 ruft die Nummer von Kampagne 2 an
    assert _lookup(NUM_2)["id"] == "TEST_KAMPAGNE_2"
    assert _lookup("0" + NUM_2[3:])["id"] == "TEST_KAMPAGNE_2"


@pytest.mark.parametrize("called", [None, "", "unbekannt", SHARED, "+4930000000009"])
def test_other_numbers_leave_the_campaign_of_the_lead(called: str | None) -> None:
    assert _lookup(called, REC_2)["id"] == "TEST_KAMPAGNE_2"


def test_ambiguous_numbers_leave_the_campaign_of_the_lead() -> None:
    twice = [ROW_1, dict(ROW_2, Rufnummer=NUM_1)]
    assert _lookup(NUM_1, REC_2, **{"Find campaigns": twice})["id"] == "TEST_KAMPAGNE_2"
    # die gemeinsame Nummer sagt nichts aus, auch wenn sie an einer Kampagne eingetragen ist
    shared = [dict(ROW_1, Rufnummer=SHARED), dict(ROW_2, Rufnummer="", **{"SIP-Trunk": ""})]
    for spelling in (SHARED, SHARED.replace("+49", "0"), SHARED.replace("+49", "0049 ")):
        nodes = {
            "Find campaigns": shared,
            "Load config": config_rows(anzeigenummer=spelling, test_mode="false"),
        }
        assert _lookup(SHARED, REC_2, **nodes)["id"] == "TEST_KAMPAGNE_2", spelling


def test_foreign_campaign_announces_no_action() -> None:
    """create_offer rechnet mit der Kampagne des Leads: keine fremde Aktion zusagen."""
    act = {"id": "recAKT1", "Aktiv": True, "Kampagne": [REC_2], "Info für die Agentin": "TEST X"}
    assert _lookup(NUM_2, REC_2, **{"Find actions": [act]})["aktionshinweis"] == "TEST X"
    assert _lookup(NUM_2, **{"Find actions": [act]})["aktionshinweis"] is None


def test_link_uses_the_called_number() -> None:
    args = {"lead_id": LEAD["id"], "called_number": NUM_2}
    nodes = {"Link: get lead": [dict(LEAD, Kampagne=[CAMPAIGN_REC])]}
    out = _inbound("Link: build", "link_inbound_call", args, **nodes)
    assert out["response"]["data"]["kampagne"]["id"] == "TEST_KAMPAGNE_2"


def _create(called: str | None, found: list[dict[str, Any]]) -> tuple[dict, dict, dict]:
    args = {"firma": "TEST Neu GmbH", "caller_number": "+4930123456789", "called_number": called}
    nodes: dict[str, Any] = {"Create: find by phone": found}
    decide = _inbound("Create: decide", "create_inbound_lead", args, **nodes)
    nodes |= {"Create: decide": [decide]}
    if decide["_action"] == "create":
        nodes["Create: lead record"] = [{"id": OTHER}]
    payload = _inbound("Create: call payload", "create_inbound_lead", args, **nodes)
    result = run_node(
        extract_js(INBOUND, "Create result"), nodes={"Create: call payload": [payload]}
    )
    return decide, payload, first_json(result)["data"]


def test_unknown_caller_lands_in_the_campaign_of_the_called_number() -> None:
    decide, payload, data = _create(NUM_2, [])
    assert decide["Kampagne"] == [REC_2]
    assert data["kampagne"]["id"] == "TEST_KAMPAGNE_2"
    assert payload["Strategie"] == "TEST_KAMPAGNE_2/standard"
    # ohne eigene Nummer wie bisher
    decide, payload, data = _create(SHARED, [])
    assert "Kampagne" not in decide and "Strategie" not in payload and data["kampagne"] is None


def test_existing_lead_keeps_its_campaign_in_airtable() -> None:
    decide, _, data = _create(NUM_2, [dict(LEAD, Kampagne=[CAMPAIGN_REC])])
    assert "Kampagne" not in decide
    assert data["existing"] is True and data["kampagne"]["id"] == "TEST_KAMPAGNE_2"


def test_internal_fields_are_not_written_to_airtable() -> None:
    assert "ignoreFields: '_lead_id,_existing,_status,_dnc,_kampagne'" in INBOUND


async def test_agent_sends_the_called_number_with_every_lookup() -> None:
    kampagne = _lookup(NUM_2)
    agent, _, client, inbound = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "create_inbound_lead": {"lead_id": OTHER, "created": True, "kampagne": kampagne},
        }
    )
    inbound.called_number = NUM_2
    await agent.lookup_caller(None, firma="TEST")
    out = await agent.create_inbound_lead(None, firma="TEST Neu GmbH")
    assert [args["called_number"] for _, args in client.calls] == [NUM_2, NUM_2]
    # Kampagne nur geprüft über die Strategie, nie roh ans Modell
    assert "kampagne" not in out and "TEST Kampagne Zwei" in out["strategie"]
    agent, _, client, inbound = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {"linked": True, "lead": MATCH, "dnc": False},
        }
    )
    inbound.called_number = NUM_1
    await agent.lookup_caller(None, firma="TEST")
    await agent.link_inbound_call(None, lead_id=LEAD_ID)
    assert client.calls[1][1]["called_number"] == NUM_1
