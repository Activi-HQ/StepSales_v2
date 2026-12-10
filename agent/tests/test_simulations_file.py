"""Checks for agent/simulations/webtest.yaml (#314).

The rules mirror the scenario loader of the LiveKit CLI 3.0.0 (``cmd/lk/simulate.go``,
``loadScenarioGroup``, read on 2026-12-10): the file and every scenario need an ``id``, scenario
ids are unique, ``tags`` map text to text. ``-k`` accepts 1 or 3, and scenarios x k must not exceed
250 simulations per run. The remaining checks keep the file in line with docs/testing/SCENARIOS.md
and with the fictional web-test data.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SIM_FILE = ROOT / "agent" / "simulations" / "webtest.yaml"
SCENARIOS_MD = ROOT / "docs" / "testing" / "SCENARIOS.md"

ALLOWED_KEYS = {"id", "label", "instructions", "agent_expectations", "tags", "userdata"}
REQUIRED_TEXT = ("label", "instructions", "agent_expectations")
MAX_SIMULATIONS_PER_RUN = 250
SAMPLES = 3  # -k 3 as in docs/runbooks/deploy.md


def _load() -> dict[str, Any]:
    data = yaml.safe_load(SIM_FILE.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _scenarios() -> list[dict[str, Any]]:
    scenarios = _load()["scenarios"]
    assert isinstance(scenarios, list)
    return scenarios


def test_file_has_id() -> None:
    assert _load().get("id"), "lk agent simulate rejects a scenarios file without id"


def test_scenario_ids_present_and_unique() -> None:
    ids = [s.get("id") for s in _scenarios()]
    assert all(ids), "every scenario needs an id"
    assert len(ids) == len(set(ids)), "duplicate scenario id"


@pytest.mark.parametrize("scenario", _scenarios(), ids=lambda s: str(s.get("id")))
def test_scenario_shape(scenario: dict[str, Any]) -> None:
    assert set(scenario) <= ALLOWED_KEYS, f"unknown keys: {set(scenario) - ALLOWED_KEYS}"
    for key in REQUIRED_TEXT:
        assert isinstance(scenario.get(key), str) and scenario[key].strip(), f"{key} missing"
    tags = scenario.get("tags", {})
    assert isinstance(tags, dict)
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in tags.items())


@pytest.mark.parametrize("scenario", _scenarios(), ids=lambda s: str(s.get("id")))
def test_scenario_tags_point_to_scenarios_md(scenario: dict[str, Any]) -> None:
    tags = scenario["tags"]
    assert tags["phase"] in {"basis", "verkauf"}
    assert tags["freigabe"] in {"bestand", "entwurf", "freigegeben"}
    number = tags["szenario"]
    if number != "Manipulation":
        assert re.fullmatch(r"[BV]\d{2}", number)
        assert f"| {number} |" in SCENARIOS_MD.read_text(encoding="utf-8")


@pytest.mark.parametrize("scenario", _scenarios(), ids=lambda s: str(s.get("id")))
def test_only_fictional_contact_data(scenario: dict[str, Any]) -> None:
    text = scenario["instructions"] + scenario["agent_expectations"]
    for mail in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text):
        assert mail.endswith(".invalid"), f"non-fictional e-mail address: {mail}"
    assert not re.search(r"\+?\d[\d /-]{6,}\d", text), "phone number in scenario"
    assert "TEST" in scenario["instructions"], "persona must stay marked as TEST"


def test_run_stays_within_cli_limit() -> None:
    assert len(_scenarios()) * SAMPLES <= MAX_SIMULATIONS_PER_RUN
