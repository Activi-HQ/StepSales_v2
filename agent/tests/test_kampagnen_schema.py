"""Kampagnen-Tabellen (#209, ADR-0028): Der Vorschlag passt zum Live-Schema und zum Quelltext.

``airtable/kampagnen.vorschlag.json`` beschreibt vier Tabellen und zehn Verknüpfungen, die in
Airtable noch nicht angelegt sind. Sobald sie angelegt sind, wandern sie mit Feld-IDs nach
``schema.json``; dann entfallen die Vorschlags-Datei und dieser Test.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from stepsales_agent.strategies import STRATEGIES

ROOT = Path(__file__).resolve().parents[2]
PROPOSAL = ROOT / "airtable" / "kampagnen.vorschlag.json"
SCHEMA = ROOT / "airtable" / "schema.json"
SCHEMA_MD = ROOT / "airtable" / "schema.md"
LEAD_CORE = ROOT / "n8n" / "workflows" / "src" / "lib" / "lead-core.js"
INTAKE_SCHEMA = ROOT / "docs" / "kampagnen" / "kampagne.schema.json"

pytestmark = pytest.mark.skipif(not PROPOSAL.exists(), reason="Tabellen sind angelegt")


def _proposal() -> dict:
    return json.loads(PROPOSAL.read_text(encoding="utf-8"))


def _live() -> dict[str, dict[str, dict]]:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return {t["name"]: {f["name"]: f for f in t["fields"]} for t in schema["tables"]}


def _new() -> dict[str, dict[str, dict]]:
    return {t["name"]: {f["name"]: f for f in t["fields"]} for t in _proposal()["tables"]}


def test_new_tables_do_not_exist_yet_and_have_one_primary_field() -> None:
    live = _live()
    tables = _proposal()["tables"]
    assert [t["name"] for t in tables] == ["Kampagnen", "Leitfäden", "Lead-Regeln", "Aktionen"]
    for table in tables:
        assert table["name"] not in live, table["name"]
        names = [f["name"] for f in table["fields"]]
        assert len(names) == len(set(names)), table["name"]
        assert [f["name"] for f in table["fields"] if f.get("primary")] == names[:1]


def test_field_types_are_types_the_base_already_uses() -> None:
    known = {f["type"] for fields in _live().values() for f in fields.values()}
    for table, fields in _new().items():
        for name, col in fields.items():
            assert col["type"] in known, f"{table}.{name}: {col['type']}"
            assert col["note"].strip(), f"{table}.{name} ohne Beschreibung"
            if col["type"] in {"singleSelect", "multipleSelects"}:
                assert col["choices"], f"{table}.{name} ohne Werte"
            if col["type"] == "formula":
                refs = set(re.findall(r"\{([^}]+)\}", col["formula"]))
                assert refs <= set(fields), (
                    f"{table}.{name}: unbekannte Felder {refs - set(fields)}"
                )


def test_links_point_to_existing_tables_and_do_not_collide() -> None:
    live, new = _live(), _new()
    taken = {t: set(fields) for t, fields in {**live, **new}.items()}
    links = _proposal()["links"]
    for link in links:
        for table, name in ((link["from"], link["field"]), (link["to"], link["inverse"])):
            assert table in taken, f"Tabelle {table} gibt es nicht"
            assert name not in taken[table], f"{table}.{name} gibt es schon"
            taken[table].add(name)
    expected = {
        ("Leads", "Kampagne"),
        ("Anrufe", "Kampagne"),
        ("Angebote", "Kampagne"),
        ("Angebote", "Aktion"),
        ("Quell-Läufe", "Kampagne"),
    }
    assert expected <= {(link["from"], link["field"]) for link in links}


def test_choices_match_the_fields_they_mirror() -> None:
    live, new = _live(), _new()
    assert new["Lead-Regeln"]["Quellen"]["choices"] == live["Quell-Läufe"]["Quelle"]["choices"]
    assert new["Aktionen"]["Kanal-Art"]["choices"] == live["Kanäle"]["Art"]["choices"]
    assert (
        new["Kampagnen"]["Rechtsgrundlage"]["choices"]
        == live["Leads"]["Rechtsgrundlage"]["choices"]
    )
    sources = re.search(r"SOURCES = \[(.*?)\]", LEAD_CORE.read_text(encoding="utf-8")).group(1)
    assert set(new["Lead-Regeln"]["Quellen"]["choices"]) == set(re.findall(r"'(\w+)'", sources))


def test_every_strategy_has_a_leitfaden_einsatz() -> None:
    mapping = _proposal()["uebernahme_strategien"]
    assert set(mapping) == set(STRATEGIES) == set(_live()["Leads"]["Strategie"]["choices"])
    einsatz = _new()["Leitfäden"]["Einsatz"]["choices"]
    assert sorted(mapping.values()) == sorted(einsatz)
    assert mapping["default_v1"] == "standard"


def test_lead_rule_defaults_named_in_the_notes_match_lead_core() -> None:
    text = LEAD_CORE.read_text(encoding="utf-8")
    fields = _new()["Lead-Regeln"]
    for field, const in (
        ("Anzeige Alter bis Tage", "MAX_DATA_AGE_DAYS"),
        ("Firmengröße von", "SIZE_MIN"),
        ("Firmengröße bis", "SIZE_MAX"),
        ("Max Anzeigen je Firma", "MAX_POSTINGS_PER_COMPANY"),
    ):
        value = re.search(rf"const {const} = (\d+);", text).group(1)
        assert f"Heute {value} (`{const}`)" in fields[field]["note"], field


def test_schema_md_documents_every_proposed_field_and_link() -> None:
    text = SCHEMA_MD.read_text(encoding="utf-8")
    section = text.split("## Kampagnen (ADR-0028", 1)[1].split("\n## ", 1)[0]
    for table, fields in _new().items():
        assert f"### `{table}`" in section
        for name in fields:
            assert f"\n| {name} | " in section, f"{table}.{name} fehlt in schema.md"
    for link in _proposal()["links"]:
        assert f"| `{link['from']}.{link['field']}` | `{link['to']}` |" in section


@pytest.mark.skipif(not INTAKE_SCHEMA.exists(), reason="Aufnahme-Datei (#244) noch nicht auf main")
def test_choices_match_the_intake_file() -> None:
    props = json.loads(INTAKE_SCHEMA.read_text(encoding="utf-8"))["properties"]
    new = _new()
    assert (
        props["kampagne"]["properties"]["status"]["const"] in new["Kampagnen"]["Status"]["choices"]
    )
    leitfaden = props["leitfaeden"]["items"]["properties"]
    assert leitfaden["rabatt_modus"]["enum"] == new["Leitfäden"]["Rabatt-Modus"]["choices"]
    aktion = props["aktionen"]["items"]["properties"]
    assert aktion["art"]["enum"] == new["Aktionen"]["Art"]["choices"]
    assert (
        aktion["gilt_fuer"]["properties"]["ebene"]["enum"] == new["Aktionen"]["Gilt für"]["choices"]
    )
    zeitplan = props["lead_regel"]["properties"]["scraping"]["properties"]["zeitplan"]["enum"]
    assert zeitplan == new["Lead-Regeln"]["Zeitplan"]["choices"]
