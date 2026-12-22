"""Checks for agent/simulations/webtest.yaml (#314) and daten-komplett.yaml (#692).

The rules mirror the scenario loader of the LiveKit CLI 3.0.0 (``cmd/lk/simulate.go``,
``loadScenarioGroup``, read on 2026-12-10): the file and every scenario need an ``id``, scenario
ids are unique, ``tags`` map text to text. ``-k`` accepts 1 or 3, and scenarios x k must not exceed
250 simulations per run. The remaining checks keep the file in line with docs/testing/SCENARIOS.md
and with the fictional web-test data.
"""

from __future__ import annotations

import inspect
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from stepsales_agent.call_context import parse_metadata
from stepsales_agent.sales_agent import SalesAgent
from stepsales_agent.web_test import FakeToolsClient, default_metadata, missing_data

ROOT = Path(__file__).resolve().parents[2]
SIM_FILE = ROOT / "agent" / "simulations" / "webtest.yaml"
DATA_FILE = ROOT / "agent" / "simulations" / "daten-komplett.yaml"
SCENARIOS_MD = ROOT / "docs" / "testing" / "SCENARIOS.md"

ALLOWED_KEYS = {"id", "label", "instructions", "agent_expectations", "tags", "userdata"}
REQUIRED_TEXT = ("label", "instructions", "agent_expectations")
MAX_SIMULATIONS_PER_RUN = 250
SAMPLES = 3  # -k 3 as in docs/runbooks/deploy.md


def _load(path: Path = SIM_FILE) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _scenarios() -> list[dict[str, Any]]:
    scenarios = _load()["scenarios"]
    assert isinstance(scenarios, list)
    return scenarios


def _all_scenarios() -> list[dict[str, Any]]:
    return _scenarios() + _load(DATA_FILE)["scenarios"]


def test_files_have_different_ids() -> None:
    ids = [_load(path).get("id") for path in (SIM_FILE, DATA_FILE)]
    assert all(ids), "lk agent simulate rejects a scenarios file without id"
    assert len(set(ids)) == 2


def test_scenario_ids_present_and_unique() -> None:
    ids = [s.get("id") for s in _all_scenarios()]
    assert all(ids), "every scenario needs an id"
    assert len(ids) == len(set(ids)), "duplicate scenario id"


@pytest.mark.parametrize("scenario", _all_scenarios(), ids=lambda s: str(s.get("id")))
def test_scenario_shape(scenario: dict[str, Any]) -> None:
    assert set(scenario) <= ALLOWED_KEYS, f"unknown keys: {set(scenario) - ALLOWED_KEYS}"
    for key in REQUIRED_TEXT:
        assert isinstance(scenario.get(key), str) and scenario[key].strip(), f"{key} missing"
    tags = scenario.get("tags", {})
    assert isinstance(tags, dict)
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in tags.items())


@pytest.mark.parametrize("scenario", _all_scenarios(), ids=lambda s: str(s.get("id")))
def test_scenario_tags_point_to_scenarios_md(scenario: dict[str, Any]) -> None:
    tags = scenario["tags"]
    assert tags["phase"] in {"basis", "verkauf"}
    assert tags["freigabe"] in {"bestand", "entwurf", "freigegeben"}
    number = tags["szenario"]
    if number != "Manipulation":
        assert re.fullmatch(r"[BV]\d{2}", number)
        assert f"| {number} |" in SCENARIOS_MD.read_text(encoding="utf-8")


@pytest.mark.parametrize("scenario", _all_scenarios(), ids=lambda s: str(s.get("id")))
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
        "ausgeschrieben. Du bist freundlich, hast ein paar Minuten Zeit und lässt die "
        "Anruferin ausreden. Antworte kurz und natürlich. Frag einmal nach, was das Angebot "
        "genau ist. Entscheide dich nicht sofort, sondern bitte um Unterlagen per Mail."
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


def _expected(scenario: dict[str, Any]) -> dict[str, Any]:
    return (scenario.get("userdata") or {}).get("expected_calls") or {}


@pytest.mark.parametrize("scenario", _all_scenarios(), ids=lambda s: str(s.get("id")))
def test_expected_calls_name_real_tools_and_fields(scenario: dict[str, Any]) -> None:
    """A typo would make the scenario fail for the wrong reason (#692)."""
    for tool, fields in _expected(scenario).items():
        params = inspect.signature(getattr(SalesAgent, tool)).parameters
        assert set(fields or {}) <= set(params), tool


def test_data_scenario_covers_every_tool_of_a_purchase_call() -> None:
    (scenario,) = _load(DATA_FILE)["scenarios"]
    tools = {
        name
        for name in vars(SalesAgent)
        if not name.startswith("_")
        and "context" in inspect.signature(getattr(SalesAgent, name)).parameters
    }
    # confirm_* only set local state; the confirmed address is checked in the mail tools and the
    # confirmed callback time in v05-rueckruf-termin
    assert set(_expected(scenario)) == tools - {"confirm_email", "confirm_callback"}


def test_data_scenario_brings_its_own_lead() -> None:
    (scenario,) = _load(DATA_FILE)["scenarios"]
    raw = default_metadata("room", scenario=json.loads(json.dumps(scenario["userdata"])))
    call = parse_metadata(raw, room_name="room")
    default = parse_metadata(default_metadata("room"), room_name="room")
    assert call.lead.ansprechpartner == "Frau Testmann" and call.lead.quelle_portal == "indeed"
    for name in ("firma", "ansprechpartner", "rolle", "anzeigen_titel", "anzeigen_text"):
        assert getattr(call.lead, name) != getattr(default.lead, name), name
    assert call.max_call_seconds == 1200 and call.test is True


async def test_data_scenario_can_be_passed() -> None:
    """The calls of a flawless conversation satisfy ``expected_calls`` against the fake tools."""
    (scenario,) = _load(DATA_FILE)["scenarios"]
    client = FakeToolsClient(call_id="room")
    mail = {"email": "nordlicht@example.invalid", "email_confirmed": True}
    await client.call(
        "qualify_lead",
        {
            "number_of_roles": 3,
            "roles_hiring_for": ["Pflegefachkräfte"],
            "urgency": "high",
            "timeline": "innerhalb von vier Wochen",
            "current_channels": "nur StepStone",
            "budget_signal": "approved",
            "decision_role": "decision_maker",
        },
    )
    await client.call("kanal_suchen", {"suchbegriff": "TEST-Fachportal"})
    await client.call(
        "kanaele_empfehlen",
        {"branche": "Pflege", "region": "Teststadt", "berufsfeld": "pflege_soziales"},
    )
    offer = await client.call(
        "create_offer", {"kanal_ids": ["recWEBTESTKANAL01"], "discount_percent": 0}
    )
    offer_id = {"offer_id": offer["offer_id"]}
    await client.call("send_followup", {"followup_type": "offer", **mail, **offer_id})
    await client.call(
        "save_billing_address",
        {
            "company_name": "Test Nordlicht Pflege GmbH",
            "street": "Teststraße 7",
            "postal_code": "12345",
            "city": "Teststadt",
            "confirmed": True,
        },
    )
    await client.call("send_payment_link", {"purchase_confirmed": True, **mail, **offer_id})
    await client.call(
        "schedule_second_call",
        {"start_iso": "2026-12-29T10:00:00+01:00", "topic": "zwei weitere Stellen"},
    )
    await client.call("log_call_outcome", {"outcome": "closed", "summary": "Kauf"})
    assert missing_data(client.accepted, _expected(scenario)) == []
