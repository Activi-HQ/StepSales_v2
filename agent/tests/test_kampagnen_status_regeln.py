"""#224: Regeln je Status einer Kampagne und eines Leitfadens. Alle Daten sind fiktiv.

Die Tabellen in ``docs/kampagnen/STATUS-REGELN.md`` sind die Regel. Dieser Test liest sie und prüft
jede Zeile gegen den Dispatcher („Select calls“) und den Inbound („Lookup: build“, „Link: build“).
Dazu: Die Kampagnen-Szenarien in ``docs/testing/SCENARIOS.md`` nennen nur Tests, die es gibt.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

import pytest
from kampagne_fixture import CAMPAIGN_REC, CAMPAIGN_ROW, GUIDE_ROW
from n8n_code import extract_js, load_src
from test_n8n_dispatcher_kampagne import lead as dial_lead
from test_n8n_dispatcher_kampagne import pick
from test_n8n_inbound import LEAD
from test_n8n_inbound_kampagne import link, lookup

from stepsales_agent.campaign import parse_campaign

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "docs" / "kampagnen" / "STATUS-REGELN.md"
SCENARIOS = ROOT / "docs" / "testing" / "SCENARIOS.md"
TESTS = Path(__file__).resolve().parent

CAMPAIGN_STATES = ("Entwurf", "Test", "Aktiv", "Pausiert", "Beendet")
GUIDE_STATES = ("Entwurf", "Test", "Aktiv", "Archiv")
DIAL = {"ja": True, "nein": False}
CALLBACK = {"mit Kampagne": True, "neutral": False}

Row = tuple[str, bool, bool, bool, bool]


def _table(name: str) -> list[Row]:
    text = RULES.read_text(encoding="utf-8")
    begin, end = f"<!-- status-{name}:begin -->", f"<!-- status-{name}:end -->"
    assert text.count(begin) == 1 and text.count(end) == 1, name
    lines = [x.strip() for x in text.split(begin, 1)[1].split(end, 1)[0].strip().splitlines()]
    cells = [[c.strip() for c in x.strip("|").split("|")] for x in lines]
    assert cells[0][1:] == [
        "Echter Lead wird gewählt",
        "Test-Lead wird gewählt",
        "Rückruf eines echten Leads",
        "Rückruf eines Test-Leads",
    ], f"Spalten der Tabelle {name} geändert: Test anpassen"
    assert set(cells[1]) == {"---"}
    return [
        (c[0].strip("`"), DIAL[c[1]], DIAL[c[2]], CALLBACK[c[3]], CALLBACK[c[4]]) for c in cells[2:]
    ]


CAMPAIGN_RULES = _table("kampagne")
GUIDE_RULES = _table("leitfaden")


@pytest.fixture(scope="module")
def select_code() -> str:
    return extract_js(load_src("dispatcher.ts"), "Select calls")


def _observed(
    select_code: str, campaign: dict[str, Any], guide: dict[str, Any]
) -> tuple[bool, ...]:
    """Was der Quelltext tut: gewählt (echt, Test), Rückruf mit Kampagne (echt, Test)."""
    nodes = {"campaigns": [campaign], "guides": [guide]}
    dialed = [
        len(pick(select_code, [dial_lead(1, Testdaten=test)], **nodes)) == 1
        for test in (False, True)
    ]
    callback = []
    for test in (False, True):
        caller = dict(LEAD, Kampagne=[CAMPAIGN_REC], Testdaten=test)
        inbound = {"Find campaigns": [campaign], "Find guides": [guide]}
        by_number = lookup(caller, **inbound)["kampagne"]
        by_link = link(caller, **inbound)["kampagne"]
        assert (by_number is None) == (by_link is None), "Lookup und Link sind sich nicht einig"
        if by_number is not None:
            parse_campaign(by_number)  # der Agent nimmt sie an
        callback.append(by_number is not None)
    return (*dialed, *callback)


def test_tables_name_every_status_of_the_schema() -> None:
    """Jeder Auswahlwert aus Airtable hat genau eine Zeile; ein neuer Status fällt hier auf."""
    assert tuple(r[0] for r in CAMPAIGN_RULES) == CAMPAIGN_STATES
    assert tuple(r[0] for r in GUIDE_RULES) == GUIDE_STATES
    schema = (ROOT / "airtable" / "schema.md").read_text(encoding="utf-8")
    assert "Werte: `Entwurf`, `Test`, `Aktiv`, `Pausiert`, `Beendet`." in schema
    assert "Werte: `Entwurf`, `Test`, `Aktiv`, `Archiv`." in schema


@pytest.mark.parametrize("rule", CAMPAIGN_RULES, ids=[r[0] for r in CAMPAIGN_RULES])
def test_campaign_status_rule_is_what_the_source_does(select_code: str, rule: Row) -> None:
    campaign = dict(CAMPAIGN_ROW, Status=rule[0])
    assert _observed(select_code, campaign, dict(GUIDE_ROW)) == rule[1:]


@pytest.mark.parametrize("rule", GUIDE_RULES, ids=[r[0] for r in GUIDE_RULES])
def test_guide_status_rule_is_what_the_source_does(select_code: str, rule: Row) -> None:
    guide = dict(GUIDE_ROW, Status=rule[0])
    assert _observed(select_code, dict(CAMPAIGN_ROW), guide) == rule[1:]


def test_test_status_never_reaches_a_real_lead(select_code: str) -> None:
    """Akzeptanzkriterium aus #224: Im Status „Test“ wählt der Dispatcher nur Leads mit Testdaten.

    Auch wenn echte und Test-Leads zusammen anstehen und wenn nur der Leitfaden auf „Test“ steht.
    """
    leads = [dial_lead(1), dial_lead(2, Testdaten=True), dial_lead(3)]
    for nodes in (
        {"campaigns": [dict(CAMPAIGN_ROW, Status="Test")]},
        {"guides": [dict(GUIDE_ROW, Status="Test")]},
        {
            "campaigns": [dict(CAMPAIGN_ROW, Status="Test")],
            "guides": [dict(GUIDE_ROW, Status="Test")],
        },
    ):
        out = pick(select_code, leads, **nodes)
        assert [o["lead_id"] for o in out] == [leads[1]["id"]], nodes


def test_readers_ask_airtable_only_for_active_and_test() -> None:
    """Entwurf, Pausiert, Beendet und Archiv liest kein Workflow, der wählt oder Rückrufe führt."""
    formula = "filterByFormula: \"OR({Status}='Aktiv', {Status}='Test')\""
    for name in ("dispatcher.ts", "inbound.ts"):
        assert load_src(name).count(formula) == 2, name


# --- Szenarien-Dokument --------------------------------------------------------------------------


def _test_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _ka_section() -> str:
    text = SCENARIOS.read_text(encoding="utf-8")
    return text.split("## Kampagnen (KA, #224)", 1)[1].split("\n## ", 1)[0]


def test_scenario_table_names_only_existing_tests() -> None:
    section = _ka_section()
    refs = re.findall(r"`(test_\w+\.py)(?:::(test_\w+))?`", section)
    assert len(refs) >= 12
    for file, name in refs:
        path = TESTS / file
        assert path.is_file(), f"SCENARIOS.md nennt {file}, die Datei gibt es nicht"
        if name:
            assert name in _test_names(path), (
                f"SCENARIOS.md nennt {file}::{name}, den gibt es nicht"
            )


def _ka_rows() -> list[tuple[str, str]]:
    return re.findall(r"^\| (KA\d\d) \| (Outbound|Inbound) \|", _ka_section(), re.M)


def _named_scenarios(text: str) -> set[str]:
    """Szenario-Nummern in einem Text; „KA01 bis KA05“ zählt als KA01, KA02, … KA05."""
    out = set(re.findall(r"\b((?:KA|B|V)\d\d)\b", text))
    for prefix, first, last in re.findall(r"\b(KA|B|V)(\d\d) bis (?:KA|B|V)(\d\d)\b", text):
        out |= {f"{prefix}{n:02d}" for n in range(int(first), int(last) + 1)}
    return out


def test_scenario_chapter_is_numbered_and_has_both_directions() -> None:
    """Die KA-Szenarien gelten für jede Kampagne gleich; je Kampagne gibt es keine eigene Zeile.

    Geprüft ist deshalb das Kapitel: fortlaufende Nummern, und beide Richtungen kommen vor. Dass
    eine neue Kampagne beide Richtungen fahren muss, prüft der nächste Test an den Pflichttests.
    """
    rows = _ka_rows()
    assert [r[0] for r in rows] == [f"KA{n:02d}" for n in range(1, len(rows) + 1)]
    assert {r[1] for r in rows} == {"Outbound", "Inbound"}


def test_new_campaign_must_run_every_outbound_and_inbound_scenario() -> None:
    """#224: je Kampagne ein Outbound- und ein Inbound-Szenario. Die Pflichttests für eine neue
    Kampagne in STATUS-REGELN.md nennen jedes KA-Szenario beider Richtungen."""
    rules = RULES.read_text(encoding="utf-8")
    line = [x for x in rules.splitlines() if x.startswith("| Neue Kampagne oder neuer Leitfaden")]
    assert len(line) == 1
    required = _named_scenarios(line[0])
    for direction in ("Outbound", "Inbound"):
        ids = {r[0] for r in _ka_rows() if r[1] == direction}
        assert ids and ids <= required, f"{direction}: {sorted(ids - required)} fehlt"


def test_rules_name_only_scenarios_that_exist() -> None:
    known = set(re.findall(r"^\| ((?:KA|B|V)\d\d) \|", SCENARIOS.read_text(encoding="utf-8"), re.M))
    rules = RULES.read_text(encoding="utf-8")
    named = _named_scenarios(rules)
    assert named and named <= known, sorted(named - known)
