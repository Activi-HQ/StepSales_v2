"""#460, Variante C (Denis, 2026-12-24): Rabatt je Kampagne, Obergrenze je Kanal. Daten fiktiv."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from kampagne_fixture import CAMPAIGN_REC, CAMPAIGN_ROW, GUIDE_ROW
from n8n_code import N8N_DIR, SRC_DIR, extract_js, first_json, load_src, run_node
from test_n8n_dispatcher_kampagne import NOW, lead, pick
from test_n8n_inbound_kampagne import KLEAD, link, lookup
from test_n8n_workflows import _channel_nodes, _channel_offer

from stepsales_agent.campaign import parse_campaign

SELECT = extract_js(load_src("dispatcher.ts"), "Select calls")
TOOLS = load_src("agent-tools.ts")
K1 = {
    "id": "recK1",
    "Kanal": "TEST Portal",
    "Art": "Jobbörse",
    "Laufzeit Tage": 30,
    "Einkauf netto": 701,
    "Listenpreis SC": 1203,
    "Verkaufspreis netto": 980,
    "Max Rabatt %": 10,
}


def action(**extra: Any) -> dict[str, Any]:
    row = {"id": "recAKT1", "Kampagne": [CAMPAIGN_REC], "Aktiv": True, "Prozent": 5}
    return {**row, **extra}


def rabatt(actions: list[dict[str, Any]], channel: dict[str, Any] = K1, **fields: Any) -> float:
    out = pick(SELECT, [lead(1, **fields)], actions=actions, channels=[channel])
    return out[0]["campaign"]["angebot"][0]["max_rabatt_prozent"]


def test_discount_code_is_identical_in_all_workflows() -> None:
    def block(name: str) -> str:
        src = load_src(name)
        return src[src.index("// ---- Rabatt Anfang") : src.index("// ---- Rabatt Ende")]

    assert block("agent-tools.ts") == block("dispatcher.ts") == block("inbound.ts")


def test_leads_of_two_campaigns_get_different_discounts() -> None:
    second = "recKAMPAGNE00002"
    out = pick(
        SELECT,
        [lead(1), lead(2, Kampagne=[second])],
        campaigns=[CAMPAIGN_ROW, {**CAMPAIGN_ROW, "id": second, "Kampagnen-ID": "TEST_KAMPAGNE_2"}],
        guides=[GUIDE_ROW, {**GUIDE_ROW, "id": "recLEITFADEN0002", "Kampagne": [second]}],
        actions=[action(), action(id="recAKT2", Kampagne=[second], Prozent=8)],
        channels=[K1],
    )
    got = {o["campaign"]["id"]: parse_campaign(o["campaign"]).rabatte for o in out}
    assert got == {"TEST_KAMPAGNE_1": {"recK1": 5}, "TEST_KAMPAGNE_2": {"recK1": 8}}


def test_offer_in_json_has_price_but_never_the_purchase_price() -> None:
    no_price = {**K1, "id": "recK2", "Verkaufspreis netto": None}
    out = pick(SELECT, [lead(1)], actions=[action()], channels=[K1, no_price])
    assert out[0]["campaign"]["angebot"] == [
        {
            "kanal_id": "recK1",
            "name": "TEST Portal",
            "laufzeit_tage": 30,
            "preis_netto": 980,
            "max_rabatt_prozent": 5,
        }
    ]
    text = json.dumps(out)
    assert "701" not in text and "1203" not in text


@pytest.mark.parametrize(
    ("actions", "cap", "expected"),
    [
        ([action(Prozent=5)], 10, 5),
        ([action(Prozent=20)], 10, 10),  # der Deckel des Kanals gewinnt
        ([], 10, 0),
        ([action()], None, 0),
        ([action(Prozent=None)], 10, 0),
        ([action(Prozent=150)], 10, 0),
        ([action()], 29, 0),  # Deckel läge unter Einkauf: gar kein Rabatt
        ([action(Aktiv=False)], 10, 0),
        ([action(**{"Gültig bis": "2026-12-09"})], 10, 0),
        ([action(**{"Gültig von": "2026-12-11"})], 10, 0),
        ([action(**{"Gültig von": "2026-12-10", "Gültig bis": "2026-12-10"})], 10, 5),
        ([action(**{"Gilt für": "angebot"})], 10, 0),
        ([action(Kampagne=["recANDERE"])], 10, 0),
    ],
)
def test_smaller_value_counts_and_missing_means_none(
    actions: list[dict[str, Any]], cap: float | None, expected: float
) -> None:
    assert rabatt(actions, {**K1, "Max Rabatt %": cap}) == expected


def test_most_specific_action_wins_then_priority() -> None:
    camp = action(Prozent=1)
    portal = action(id="a2", Prozent=2, Portal="Indeed", **{"Gilt für": "portal"})
    art = action(id="a3", Prozent=3, **{"Gilt für": "kanal_art", "Kanal-Art": "Jobbörse"})
    kanal = action(id="a4", Prozent=4, **{"Gilt für": "kanal", "Kanäle": ["recK1"]})
    on_indeed = {"Quelle Portal": "indeed, stepstone"}
    assert rabatt([camp, portal, art, kanal], **on_indeed) == 4
    assert rabatt([camp, portal, art], **on_indeed) == 3
    assert rabatt([camp, portal], **on_indeed) == 2
    assert rabatt([camp, portal]) == 1
    # speziellste Aktion ohne Prozent: kein Rabatt, kein Rückfall auf die Kampagne
    assert rabatt([camp, {**kanal, "Prozent": None}]) == 0
    first = action(id="a5", Prozent=6, **{"Priorität": 1})
    assert rabatt([{**camp, "Priorität": 2}, first]) == 6


@pytest.mark.parametrize("build", [lookup, link])
def test_inbound_caller_gets_the_same_offer(build: Any) -> None:
    k = build(KLEAD, **{"Find actions": [action()], "Find channels": [K1]})["kampagne"]
    assert parse_campaign(k).rabatte == {"recK1": 5}


def _offer(percent: float, **act: Any) -> dict[str, Any]:
    nodes = _channel_offer(
        {"kanal_ids": ["recK1"], "discount_percent": percent, "discount_reason": "x"}
    )
    nodes["Get lead"] = [dict(nodes["Get lead"][0], Kampagne=[CAMPAIGN_REC])]
    nodes["Offer: find channels"] = [dict(K1)]
    nodes["Offer: find actions"] = [action(**act)]
    return first_json(run_node(extract_js(TOOLS, "Offer: calculate"), nodes=nodes, now=NOW))


def test_create_offer_checks_the_campaign_discount_again() -> None:
    assert _offer(5)["Endpreis"] == 931
    assert _offer(6)["_response"]["error"]["code"] == "discount_too_high"
    assert _offer(1, Aktiv=False)["_response"]["error"]["code"] == "discount_not_allowed"


def test_discounted_offer_ends_with_the_action() -> None:
    end = {"Gültig bis": "2026-12-12"}
    assert _offer(5, **end)["Gültig bis"] == "2026-12-12"
    assert _offer(0, **end)["Gültig bis"] == "2026-12-17"
    assert _offer(5)["Gültig bis"] == "2026-12-17"


def test_channel_tools_show_the_discount_of_the_lead() -> None:
    nodes = _channel_nodes({"branche": "Büro", "region": "Berlin"})
    nodes["Get lead"] = [dict(nodes["Get lead"][0], Kampagne=[CAMPAIGN_REC])]
    nodes["List active channels"] = [dict(K1)]
    nodes["Channels: find actions"] = [action()]
    data = first_json(run_node(extract_js(TOOLS, "Channels result"), nodes=nodes, now=NOW))
    assert data["data"]["kanaele"][0]["max_rabatt_prozent"] == 5


def test_both_channel_tools_run_through_the_actions_node(tmp_path: Path) -> None:
    """kanal_suchen mündet in „find statements“ und läuft von dort durch „find actions“."""
    if shutil.which("node") is None:
        pytest.skip("node fehlt")
    export = tmp_path / "leer.json"
    dummy = {"name": "TEST", "type": "n8n-nodes-base.noOp", "typeVersion": 1, "parameters": {}}
    export.write_text(json.dumps({"nodes": [dummy], "connections": {}}), encoding="utf-8")
    script = N8N_DIR / "scripts" / "compare_export.mjs"
    args = ["--export", str(export), "--source", str(SRC_DIR / "agent-tools.ts"), "--json"]
    proc = subprocess.run(
        ["node", str(script), *args], capture_output=True, encoding="utf-8", check=False
    )
    texts = [f["text"] for f in json.loads(proc.stdout)["findings"]]
    for start, end in (
        ("List active channels", "Channels: find statements"),
        ("Search: list catalog", "Channels: find statements"),
        ("Channels: find statements", "Channels: find actions"),
    ):
        assert any(start in x and end in x for x in texts), (start, end)


def test_search_without_the_actions_node_gives_no_discount() -> None:
    nodes = _channel_nodes({"suchbegriff": "TEST Portal"})
    nodes["Validate request"][0]["tool"] = "kanal_suchen"
    nodes["Get lead"] = [dict(nodes["Get lead"][0], Kampagne=[CAMPAIGN_REC])]
    nodes["Search: list catalog"] = [dict(K1, Aktiv=True)]
    nodes["Channels: find actions"] = [action()]
    js = extract_js(TOOLS, "Channels result")
    for ran, expected in ((True, 5), (False, 0)):
        done = {"Channels: find actions": ran}
        data = first_json(run_node(js, nodes=nodes, now=NOW, executed=done))["data"]
        assert data["treffer"][0]["max_rabatt_prozent"] == expected


def test_campaign_stays_hashable() -> None:
    raw = pick(SELECT, [lead(1)], actions=[action()], channels=[K1])[0]["campaign"]
    hash(parse_campaign(raw))


@pytest.mark.parametrize(
    ("angebot", "expected"),
    [
        (None, {}),
        ("kaputt", {}),
        ([{"kanal_id": "recK1", "max_rabatt_prozent": True}], {}),
        ([{"kanal_id": "recK1", "max_rabatt_prozent": 101}], {}),
        ([None, {"kanal_id": "recK2", "max_rabatt_prozent": 7.5}], {"recK2": 7.5}),
    ],
)
def test_invalid_offer_means_no_discount_but_the_call_runs(angebot: Any, expected: dict) -> None:
    raw = pick(SELECT, [lead(1)])[0]["campaign"]
    assert parse_campaign({**raw, "angebot": angebot}).rabatte == expected
