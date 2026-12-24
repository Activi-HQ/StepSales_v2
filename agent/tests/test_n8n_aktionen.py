"""#460/#440: Eine Aktion allein gibt keinen Rabatt; der Paket-Pfad ist entfernt."""

from __future__ import annotations

from n8n_code import extract_js, first_json, load_src, run_node
from test_n8n_workflows import LEAD, _channel_nodes

SRC = load_src("agent-tools.ts")
CHANNELS = extract_js(SRC, "Channels result")
OFFER = extract_js(SRC, "Offer: calculate")


def test_action_without_channel_cap_gives_no_discount() -> None:
    """#460, Variante C: ohne „Max Rabatt %“ ist der Höchstrabatt 0."""
    nodes = _channel_nodes({"branche": "Altenpflege", "region": "Berlin"})
    nodes["Get lead"] = [dict(LEAD, Kampagne=["recKAMP1"])]
    nodes["Channels: find actions"] = [
        {
            "id": "recK",
            "Aktion": "TEST Aktion",
            "Kampagne": ["recKAMP1"],
            "Aktiv": True,
            "Prozent": 7,
            "Art": "verhandlungsrabatt_bis",
            "Gültig von": "2026-11-01",
            "Gültig bis": "2026-12-12",
            "Gilt für": "kanal_art",
            "Kanal-Art": "Fachportal",
        }
    ]
    data = first_json(run_node(CHANNELS, nodes=nodes))["data"]
    assert data["kanaele"]
    assert all(k["aktion"] is None and k["max_rabatt_prozent"] == 0 for k in data["kanaele"])


def test_create_offer_rejects_legacy_package_id() -> None:
    req = {
        "tool": "create_offer",
        "call_id": "call-TEST-0001",
        "lead_id": "recTESTLEAD000001",
        "agent": "stepsales-gptlive",
        "seq": 2,
        "key": "call-TEST-0001:create_offer:2",
        "args": {"package_id": "MULTI_M"},
    }
    nodes = {
        "Validate request": [req],
        "Load config": [],
        "Get lead": [dict(LEAD)],
        "Find call": [],
        "Offer: find existing": [],
        "Offer: find channels": [],
    }
    out = first_json(run_node(OFFER, nodes=nodes))
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == "package_not_supported"
