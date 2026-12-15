"""#360 Teil 2: Dispatcher und Inbound geben den Schalter des Hormon-Moduls weiter.

``Config.hormones_enabled`` → „Gate“ → „Build dispatch“ → Metadaten → ``parse_metadata``;
``Config.hormones_enabled`` → „Lookup: build“ → Antwort von ``lookup_caller``. Alle Daten fiktiv.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from kampagne_fixture import SEL_CAMPAIGN
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_inbound import LEAD, _lookup

from stepsales_agent.call_context import parse_metadata

GATE_BASE = {
    "dial_enabled": "true",
    "timezone": "Europe/Berlin",
    "call_days": "1,2,3,4,5",
    "call_window_start": "09:00",
    "call_window_end": "17:00",
    "livekit_api_key": "APItestkey01",
    "test_mode": "true",
    "anzeigenummer": "STEP-1",
}


@pytest.fixture(scope="module")
def dispatcher_src() -> str:
    return load_src("dispatcher.ts")


@pytest.fixture(scope="module")
def inbound_src() -> str:
    return load_src("inbound.ts")


def _gate(src: str, **cfg: str) -> dict[str, Any]:
    return first_json(
        run_node(
            extract_js(src, "Gate"),
            nodes={
                "Load config": config_rows(**{**GATE_BASE, **cfg}),
                "Find offerable channels": [{"id": "recKANAL000000001", "Kanal": "TEST Kanal"}],
            },
        )
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, False), ("false", False), ("", False), ("TRUE", False), ("ja", False), ("true", True)],
)
def test_gate_reads_switch_only_when_exactly_true(
    dispatcher_src: str, value: str | None, expected: bool
) -> None:
    cfg = {} if value is None else {"hormones_enabled": value}
    assert _gate(dispatcher_src, **cfg)["hormones_enabled"] is expected


def _build(src: str, gate: list[dict[str, Any]]) -> dict[str, Any]:
    sel = {
        "lead_id": "recLEAD0000000001",
        "phone": "+4930100000001",
        "room": "call-LEAD0000000001-x",
        "agent": "stepsales-gptlive",
        "call_type": "erstgespraech",
        **SEL_CAMPAIGN,
    }
    out = first_json(
        run_node(
            extract_js(src, "Build dispatch"),
            nodes={
                "Gate": gate,
                "Select calls": [sel],
                "Find first calls": [],
                "Find postings": [],
                "Confirm reservation": [
                    {"id": "recLEAD0000000001", "Firma": "TEST GmbH", "Testdaten": True}
                ],
            },
        )
    )
    return {"out": out, "room": sel["room"]}


@pytest.mark.parametrize(
    ("gate", "expected"),
    [
        ([{"hormones_enabled": True}], True),
        ([{"hormones_enabled": False}], False),
        ([{"hormones_enabled": "true"}], False),
        ([{}], False),
        ([], False),
    ],
)
def test_build_dispatch_passes_switch_to_agent(
    dispatcher_src: str, gate: list[dict[str, Any]], expected: bool
) -> None:
    r = _build(dispatcher_src, gate)
    meta = json.loads(r["out"]["_metadata"])
    assert meta["hormones_enabled"] is expected
    ctx = parse_metadata(r["out"]["_metadata"], room_name=r["room"])
    assert ctx.hormones_enabled is expected
    assert not ctx.context_warnings


@pytest.mark.parametrize(("value", "expected"), [(None, False), ("false", False), ("true", True)])
def test_inbound_lookup_returns_switch(inbound_src: str, value: str | None, expected: bool) -> None:
    cfg = {} if value is None else {"hormones_enabled": value}
    data = _lookup(inbound_src, [LEAD], **cfg)["response"]["data"]
    assert data["hormones_enabled"] is expected
    # auch ohne Treffer, damit der Agent den Schalter vor der Begrüßung kennt
    assert _lookup(inbound_src, [], **cfg)["response"]["data"]["hormones_enabled"] is expected
