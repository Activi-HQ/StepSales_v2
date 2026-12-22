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


# Role texts approved by Denis on 2026-12-22 (#112); changing them needs a new approval.
APPROVED_ROLE_TEXTS = {
    "B01": (
        "Du bist Personalleiterin in einem mittelgroßen Betrieb und hast eine Stelle "
        "ausgeschrieben. Du bist freundlich, hast ein paar Minuten Zeit und lässt die Anruferin ausreden. Antworte "
        "kurz und natürlich. Frag einmal nach, was das Angebot genau ist. Entscheide dich nicht "
        "sofort, sondern bitte um Unterlagen per Mail."
    ),
    "B05": (
        "Du bist Inhaber eines kleinen Betriebs und gut gelaunt. Beginne mit etwas Smalltalk und "
        "mach einen kleinen Witz. Schweige danach einmal etwa acht Sekunden. Gib auf eine Frage "
        "eine undeutliche, halbe Antwort. Wenn nachgefragt wird, antworte klar."
    ),
}


@pytest.mark.parametrize("number", sorted(APPROVED_ROLE_TEXTS))
def test_approved_role_text_is_verbatim(number: str) -> None:
    (scenario,) = [s for s in _scenarios() if s["tags"]["szenario"] == number]
    assert " ".join(scenario["instructions"].split()).startswith(APPROVED_ROLE_TEXTS[number])


def test_all_basis_scenarios_present() -> None:
    numbers = {s["tags"]["szenario"] for s in _scenarios()}
    assert {f"B{n:02d}" for n in range(1, 7)} <= numbers


def test_runbook_names_current_scenario_count() -> None:
    n = len(_scenarios())
    runbook = (ROOT / "docs" / "runbooks" / "deploy.md").read_text(encoding="utf-8")
    assert f"| alle {n} Szenarien, `-k {SAMPLES}` | {n * SAMPLES} |" in runbook
