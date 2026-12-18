"""#214: „Inbound“ liefert Kampagne, Leitfaden und Aktionshinweis des Leads. Daten fiktiv."""

from __future__ import annotations

import re
from typing import Any

import pytest
from kampagne_fixture import CAMPAIGN_REC, CAMPAIGN_ROW, GUIDE_ROW, SEL_CAMPAIGN, campaign_nodes
from n8n_code import SRC_DIR, config_rows, extract_js, first_json, load_src, run_node
from test_n8n_inbound import LEAD

from stepsales_agent.campaign import parse_campaign

SRC = load_src("inbound.ts")
NOW = "2026-12-10T10:00:00+01:00"
KLEAD = dict(LEAD, Kampagne=[CAMPAIGN_REC], Testdaten=False)


def _block(src: str, start: str, end: str) -> str:
    return src[src.index(start) : src.index(end)].strip()


def test_campaign_code_is_verbatim_copy_of_dispatcher() -> None:
    disp = (SRC_DIR / "dispatcher.ts").read_text(encoding="utf-8").replace("\r\n", "\n")
    copy = _block(
        SRC.replace("\r\n", "\n"),
        "// ---- Kopie dispatcher.ts Anfang ----\n",
        "// ---- Kopie dispatcher.ts Ende ----",
    )
    copy = copy.split("\n", 1)[1]
    original = _block(disp, "const today = local.toISODate();", "// Leitungen je Kampagne")
    assert copy == original, "inbound.ts: Kampagnen-Code weicht von dispatcher.ts ab"


def lookup(lead: dict, **nodes: Any) -> dict:
    req = {
        "valid": True,
        "tool": "lookup_caller",
        "call_id": "call-TEST-0001",
        "args": {},
        "phones": ["+4930123456789"],
        "caller_number": "+4930123456789",
        "caller_phone": "+4930123456789",  # #521: erkannt nur über die Anruferkennung
    }
    all_nodes = {
        "Validate inbound": [req],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Lookup: find leads": [lead],
        "Find call": [],
        **campaign_nodes(),
        **nodes,
    }
    return first_json(run_node(extract_js(SRC, "Lookup: build"), nodes=all_nodes, now=NOW))[
        "response"
    ]["data"]


def link(lead: dict, **nodes: Any) -> dict:
    req = {
        "valid": True,
        "tool": "link_inbound_call",
        "call_id": "call-TEST-0001",
        "lead_id": lead["id"],
        "args": {},
        "caller_number": "+4930123456789",
    }
    all_nodes = {
        "Validate inbound": [req],
        "Load config": [],
        "Link: get lead": [lead],
        "Find call": [],
        **campaign_nodes(),
        **nodes,
    }
    return first_json(run_node(extract_js(SRC, "Link: build"), nodes=all_nodes, now=NOW))[
        "response"
    ]["data"]


def test_identified_caller_gets_campaign_as_dispatcher_would() -> None:
    k = lookup(KLEAD)["kampagne"]
    assert k == dict(SEL_CAMPAIGN["campaign"], inbound_bezug=None, inbound_hinweise=[])
    parse_campaign(k)  # der Agent nimmt sie an


def test_link_returns_campaign_with_action_hint() -> None:
    act = {
        "id": "recAKT1",
        "Aktiv": True,
        "Kampagne": [CAMPAIGN_REC],
        "Info für die Agentin": "TEST Hinweis.",
    }
    assert link(KLEAD, **{"Find actions": [act]})["kampagne"]["aktionshinweis"] == "TEST Hinweis."


@pytest.mark.parametrize(
    "nodes",
    [
        {"Find campaigns": [dict(CAMPAIGN_ROW, Status="Pausiert")]},
        {"Find campaigns": [dict(CAMPAIGN_ROW, Ende="2026-12-09")]},
        {"Find campaigns": [dict(CAMPAIGN_ROW, Status="Test")]},  # Lead ist kein Testdaten-Lead
        {"Find guides": []},
        {"Find guides": [dict(GUIDE_ROW, Version="kaputt version")]},
        {"Find campaigns": []},  # Lesefehler: onError liefert nichts
    ],
)
def test_no_running_campaign_means_neutral(nodes: dict) -> None:
    assert lookup(KLEAD, **nodes)["kampagne"] is None
    assert link(KLEAD, **nodes)["kampagne"] is None


def test_lead_without_campaign_or_unknown_caller_is_neutral() -> None:
    assert link(dict(LEAD))["kampagne"] is None
    assert lookup(dict(KLEAD, **{"Telefon normalisiert": "+4930999"}))["kampagne"] is None


def test_campaign_reads_are_wired_before_route() -> None:
    assert re.search(
        r"findCall\.to\(findCampaigns\.to\(findGuides\.to\(findActions\.to\(routeTool", SRC
    )


def test_inbound_fields_are_passed() -> None:
    row = dict(CAMPAIGN_ROW, **{"Inbound-Bezug": "TEST Bezug.", "Inbound-Hinweise": "A\n\nB"})
    k = lookup(KLEAD, **{"Find campaigns": [row]})["kampagne"]
    assert k["inbound_bezug"] == "TEST Bezug." and k["inbound_hinweise"] == ["A", "B"]
    assert parse_campaign(k).inbound_hinweise == ("A", "B")
