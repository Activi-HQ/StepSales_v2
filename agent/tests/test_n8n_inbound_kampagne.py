"""#214: „Inbound“ liefert Kampagne, Leitfaden und Aktionshinweis des Leads. Daten fiktiv."""

from __future__ import annotations

import re
from typing import Any

import pytest
from kampagne_fixture import (
    CAMPAIGN_REC,
    CAMPAIGN_ROW,
    GUIDE_ROW,
    SEL_CAMPAIGN,
    campaign_nodes,
    text_id,
)
from n8n_code import SRC_DIR, config_rows, extract_js, first_json, load_src, run_node
from test_n8n_inbound import LEAD

from stepsales_agent.campaign import call_labels, parse_campaign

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


def _lookup_out(lead: dict, **nodes: Any) -> dict:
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
    return first_json(run_node(extract_js(SRC, "Lookup: build"), nodes=all_nodes, now=NOW))


def lookup(lead: dict, **nodes: Any) -> dict:
    return _lookup_out(lead, **nodes)["response"]["data"]


def _link_out(lead: dict, **nodes: Any) -> dict:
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
    return first_json(run_node(extract_js(SRC, "Link: build"), nodes=all_nodes, now=NOW))


def link(lead: dict, **nodes: Any) -> dict:
    return _link_out(lead, **nodes)["response"]["data"]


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
        r"findCall\.to\(findCampaigns\.to\(findGuides\.to\(findActions\.to\(findChannels\.to\(routeTool",
        SRC,
    )


def test_inbound_fields_are_passed() -> None:
    row = dict(CAMPAIGN_ROW, **{"Inbound-Bezug": "TEST Bezug.", "Inbound-Hinweise": "A\n\nB"})
    k = lookup(KLEAD, **{"Find campaigns": [row]})["kampagne"]
    assert k["inbound_bezug"] == "TEST Bezug." and k["inbound_hinweise"] == ["A", "B"]
    assert parse_campaign(k).inbound_hinweise == ("A", "B")


# --- #224: Am Rückruf steht, mit welchen Texten er lief -------------------------------------------

INBOUND_ROW = dict(CAMPAIGN_ROW, **{"Inbound-Bezug": "TEST Bezug.", "Inbound-Hinweise": "A\n\nB"})


@pytest.mark.parametrize("build", [_lookup_out, _link_out])
def test_callback_records_guide_and_text_version(build: Any) -> None:
    plain = build(KLEAD)
    assert plain["callRec"]["Strategie"] == "TEST_KAMPAGNE_1/standard"
    k = text_id("k", "TEST Produkt.", "")
    assert plain["callRec"]["Prompt-Version"] == f"2026-12-10.1+{k}"
    own = build(KLEAD, **{"Find campaigns": [INBOUND_ROW]})
    i = text_id("i", "TEST Bezug.", "A", "B")
    assert own["callRec"]["Prompt-Version"] == f"2026-12-10.1+{k}.{i}"
    for out in (plain, own):
        # gleiches Format wie im Agent; keine Kampagne, sonst zählt der Rückruf ins Tageslimit
        labels = call_labels(parse_campaign(out["response"]["data"]["kampagne"]))
        assert (out["callRec"]["Strategie"], out["callRec"]["Prompt-Version"]) == labels
        assert "Kampagne" not in out["callRec"]


@pytest.mark.parametrize("build", [_lookup_out, _link_out])
@pytest.mark.parametrize(
    "campaign",
    [
        dict(CAMPAIGN_ROW, Status="Pausiert"),
        # der Agent lehnt zu lange Inbound-Texte ab und bleibt neutral
        dict(CAMPAIGN_ROW, **{"Inbound-Bezug": "x" * 601}),
        dict(CAMPAIGN_ROW, **{"Inbound-Hinweise": "\n".join(["H"] * 9)}),
        dict(CAMPAIGN_ROW, **{"Inbound-Hinweise": "x" * 301}),
    ],
)
def test_neutral_callback_records_no_version(build: Any, campaign: dict) -> None:
    rec = build(KLEAD, **{"Find campaigns": [campaign]})["callRec"]
    assert not {"Strategie", "Prompt-Version"} & set(rec)


@pytest.mark.parametrize("build", [_lookup_out, _link_out])
def test_callback_of_a_dnc_lead_records_no_version(build: Any) -> None:
    """Bei DNC bekommt die Agentin keinen Kampagnen-Block (inbound-webhook.md)."""
    rec = build(dict(KLEAD, DNC=True))["callRec"]
    assert not {"Strategie", "Prompt-Version"} & set(rec)


def test_callback_gets_the_discount_mode_of_the_guide() -> None:
    row = dict(GUIDE_ROW, **{"Rabatt-Modus": "aktion_darf_genannt_werden"})
    k = lookup(KLEAD, **{"Find guides": [row]})["kampagne"]
    assert parse_campaign(k).leitfaden.rabatt_modus == "aktion_darf_genannt_werden"
