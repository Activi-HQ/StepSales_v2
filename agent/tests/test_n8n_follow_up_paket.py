"""Follow-up-Sequenz: {{paket}} auch für Angebote aus Kanal-Positionen (#136)."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, load_src, run_node

NOW = "2026-12-08T10:00:00+01:00"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("follow-up-sequenz.ts")


def _plan(src: str, offer: dict[str, Any]) -> list[dict[str, Any]]:
    base = {
        "id": "recO",
        "Angebot-ID": "call-1:create_offer:1",
        "Gesendet am": "2026-12-01T10:00:00.000Z",
        "Gültig bis": "2026-12-31",
        "Lead": ["recL"],
    }
    base.update(offer)
    nodes = {
        "Load config": config_rows(fu_abstand_tage="2,4,7"),
        "Find sent offers": [base],
        "Find follow-ups": [
            {
                "id": "recF",
                "Angebot": ["recO"],
                "Stufe": "offer",
                "Status": "sent",
                "Empfänger": "a@example.com",
            }
        ],
        "Find open leads": [{"id": "recL"}],
        "List packages": [{"id": "recP", "Name": "Paket M"}],
    }
    out = run_node(extract_js(src, "Plan due follow-ups"), nodes=nodes, now=NOW)
    return [i["json"] for i in out]


def test_package_offer_uses_package_name(src: str) -> None:
    assert _plan(src, {"Paket": ["recP"]})[0]["vars"]["paket"] == "Paket M"


def test_channel_offer_uses_channel_names(src: str) -> None:
    pos = [{"kanal_id": "recK1", "name": "StepStone"}, {"kanal_id": "recK2", "name": "Indeed"}]
    out = _plan(src, {"Positionen": json.dumps(pos)})
    assert out[0]["vars"]["paket"] == "StepStone + Indeed"


def test_broken_positions_fall_back_to_package(src: str) -> None:
    assert _plan(src, {"Positionen": "{kaputt", "Paket": ["recP"]})[0]["vars"]["paket"] == "Paket M"
