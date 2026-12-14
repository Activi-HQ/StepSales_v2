"""#213: Rabatte aus Aktionen in create_offer und kanaele_empfehlen. Daten fiktiv."""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import extract_js, first_json, load_src, run_node
from test_n8n_workflows import LEAD, PKG, _channel_nodes, _offer_nodes

SRC = load_src("agent-tools.ts")
OFFER = extract_js(SRC, "Offer: calculate")
CHANNELS = extract_js(SRC, "Channels result")
NOW = "2026-12-10T22:30:00+01:00"  # Abend: „heute“ nach Europe/Berlin
CAMP = "recKAMP1"


def akt(aid: str = "recAKT1", **kw: Any) -> dict:
    base = {
        "id": aid,
        "Aktion": "TEST Winteraktion",
        "Kampagne": [CAMP],
        "Aktiv": True,
        "Prozent": 8,
        "Art": "verhandlungsrabatt_bis",
        "Gültig von": "2026-12-01",
        "Gültig bis": "2026-12-12",
        "Gilt für": "kampagne",
    }
    base.update(kw)
    return base


def offer(actions: list, **args: Any) -> dict:
    lead = dict(LEAD, Kampagne=[CAMP], **{"Quelle Portal": "stepstone, indeed"})
    nodes = _offer_nodes(args={"package_id": "MULTI_M", **args})
    nodes["Get lead"] = [lead]
    nodes["Offer: find actions"] = actions
    return first_json(run_node(OFFER, nodes=nodes, now=NOW))


def test_no_action_keeps_old_rules() -> None:
    r = offer([], discount_percent=10, discount_reason="Entscheidung heute")
    assert r["_action"] == "create" and r["Rabatt"] == 0.1
    assert "Aktion" not in r and r["Gültig bis"] == "2026-12-17"
    assert "aktion" not in r["_response"]["data"]


def test_negotiation_action_sets_max_and_limits_validity() -> None:
    too = offer([akt()], discount_percent=10, discount_reason="x")
    assert too["_response"]["error"]["code"] == "discount_too_high"
    r = offer([akt()], discount_percent=8, discount_reason="Entscheidung heute")
    assert r["Aktion"] == ["recAKT1"] and r["Kampagne"] == [CAMP]
    assert r["Rabattgrund"] == "Aktion TEST Winteraktion: Entscheidung heute"
    assert r["Gültig bis"] == "2026-12-12"  # Ende der Aktion vor Tag 7
    assert r["_response"]["data"]["aktion"] == {
        "name": "TEST Winteraktion",
        "prozent": 8,
        "gueltig_bis": "2026-12-12",
    }


def test_negotiation_action_without_discount_is_not_linked() -> None:
    r = offer([akt()])
    assert r["_action"] == "create" and "Aktion" not in r and r["Gültig bis"] == "2026-12-17"


def test_fixed_action_applies_without_reason() -> None:
    r = offer([akt(Art="fester_aktionsrabatt", Prozent=5)])
    assert r["Rabatt"] == 0.05 and r["Endpreis"] == 1415.5
    assert r["Rabattgrund"] == "Aktion: TEST Winteraktion"


def test_overlapping_most_specific_wins() -> None:
    acts = [
        akt("recA1", Prozent=3),
        akt("recA2", Prozent=4, **{"Gilt für": "portal", "Portal": "StepStone"}),
        akt("recA3", Prozent=6, **{"Gilt für": "angebot", "Pakete": [PKG["id"]]}),
        akt("recA4", Prozent=9, **{"Gilt für": "angebot", "Pakete": ["recANDERES"]}),
    ]
    r = offer(acts, discount_percent=6, discount_reason="x")
    assert r["Aktion"] == ["recA3"]
    r = offer(acts[:2], discount_percent=4, discount_reason="x")
    assert r["Aktion"] == ["recA2"]


def test_same_level_priority_then_name() -> None:
    acts = [akt("recB", Prozent=2, Priorität=2), akt("recA", Prozent=3, Priorität=1)]
    assert offer(acts, discount_percent=1, discount_reason="x")["Aktion"] == ["recA"]


@pytest.mark.parametrize(
    "changes",
    [
        {"Gültig bis": "2026-12-09"},  # abgelaufen
        {"Gültig von": "2026-12-11"},  # noch nicht
        {"Aktiv": False},
        {"Kampagne": ["recANDERE"]},
        {"Prozent": 15},  # über dem Deckel (Paket-Max 10 %) → verworfen
        {"Prozent": 0},
        {"Art": "unbekannt"},
    ],
)
def test_action_not_applied(changes: dict) -> None:
    r = offer([akt(**{"Art": "fester_aktionsrabatt", **changes})])
    assert r["_action"] == "create" and r["Rabatt"] == 0 and "Aktion" not in r


def test_last_day_counts_fully_in_config_timezone() -> None:
    r = offer([akt(**{"Gültig bis": "2026-12-10"}, Art="fester_aktionsrabatt")])
    assert r["Aktion"] == ["recAKT1"] and r["Gültig bis"] == "2026-12-10"


def test_channels_show_action_per_channel() -> None:
    nodes = _channel_nodes({"branche": "Altenpflege", "region": "Berlin"})
    nodes["Get lead"] = [dict(LEAD, Kampagne=[CAMP])]
    nodes["Load config"].append(
        {"id": "recCFGX", "Schlüssel": "kanal_max_rabatt_prozent", "Wert": "10"}
    )
    nodes["Channels: find actions"] = [
        akt("recK", Prozent=7, **{"Gilt für": "kanal_art", "Kanal-Art": "Fachportal"}),
        akt("recZ", Prozent=12),  # über dem Deckel
    ]
    data = first_json(run_node(CHANNELS, nodes=nodes, now=NOW))["data"]
    by_id = {k["kanal_id"]: k["aktion"] for k in data["kanaele"]}
    assert by_id["recK2"] == {
        "name": "TEST Winteraktion",
        "prozent": 7,
        "gueltig_bis": "2026-12-12",
    }
    assert all(v is None for k, v in by_id.items() if k != "recK2")
