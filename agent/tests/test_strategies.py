"""T10: Strategien im Prompt (ADR-0015). Fiktive Daten."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent.call_context import parse_metadata
from stepsales_agent.prompts import combined_instructions, voice_instructions
from stepsales_agent.strategies import (
    STRATEGIES,
    STRATEGY_TO_EINSATZ,
    campaign_from_strategy,
    get_strategy,
)

NOW = datetime(2026, 11, 30, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))
STRATEGY_EINSATZ = set(STRATEGY_TO_EINSATZ.values())
TOOL_NAMES = ["kanaele_empfehlen", "create_offer", "send_followup", "log_call_outcome", "end_call"]


def ctx_for(strategy_id: str, signals: list[str] | None = None):
    return parse_metadata(
        make_metadata(
            strategy_id=strategy_id,
            lead_context={"signals": signals or []},
            campaign=campaign_from_strategy(strategy_id),
        ),
        room_name=ROOM,
    )


@pytest.mark.parametrize("strategy_id", sorted(STRATEGIES))
@pytest.mark.parametrize("variant", ["gptlive", "gemini"])
def test_every_strategy_keeps_compliance_and_order(strategy_id: str, variant: str) -> None:
    text = combined_instructions(ctx_for(strategy_id), make_settings(variant), NOW)
    lf = campaign_from_strategy(strategy_id)["leitfaden"]
    assert f"Version {lf['version']})" in text and lf["einsatz"] in STRATEGY_EINSATZ
    assert "KI-Assistentin" in text
    # Reihenfolge: Ablauf → Strategie → Regeln → Daten
    i_flow = text.index("# Gesprächsablauf")
    i_strat = text.index("# Kampagne:")
    i_rules = text.index("# Ablehnung und Grenzen")
    i_data = text.index("<<<LEAD-DATEN")
    assert i_flow < i_strat < i_rules < i_data
    assert "Keine Behauptung, die Person sei unzufrieden" in text


@pytest.mark.parametrize("strategy_id", sorted(STRATEGIES))
def test_strategy_has_no_prices_or_tools(strategy_id: str) -> None:
    text = voice_instructions(ctx_for(strategy_id), make_settings(), NOW)
    block = text.split("# Kampagne:", 1)[1].split("\n", 2)[2].split("# E-Mail-Adresse", 1)[0]
    assert "€" not in block and "Euro" not in block and "Rabatt" not in block
    assert not [t for t in TOOL_NAMES if t in block]


def test_unknown_strategy_falls_back() -> None:
    assert get_strategy("x").id == "default_v1"
    assert get_strategy(None).id == "default_v1"


def test_long_running_hint_only_with_signal() -> None:
    without = voice_instructions(ctx_for("indeed_v1"), make_settings(), NOW)
    with_sig = voice_instructions(ctx_for("indeed_v1", ["long_running"]), make_settings(), NOW)
    assert "schon eine Weile online" not in without
    assert "schon eine Weile online" in with_sig
