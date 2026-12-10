"""Kampagnen-Tabellen (#209, ADR-0028): ``schema.json`` passt zum Quelltext und zur Doku.

Die Tabellen ``Kampagnen``, ``Leitfäden``, ``Lead-Regeln`` und ``Aktionen`` sind seit dem
2026-12-10 in Airtable angelegt. Auswahlwerte, die n8n liest, müssen gleich bleiben wie in den
Feldern, die sie spiegeln, und wie in der Aufnahme-Datei (#244).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from stepsales_agent.strategies import STRATEGIES

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "airtable" / "schema.json"
SCHEMA_MD = ROOT / "airtable" / "schema.md"
LEAD_CORE = ROOT / "n8n" / "workflows" / "src" / "lib" / "lead-core.js"
INTAKE_SCHEMA = ROOT / "docs" / "kampagnen" / "kampagne.schema.json"

NEW_TABLES = ("Kampagnen", "Leitfäden", "Lead-Regeln", "Aktionen")
# Strategie im Code -> Leitfäden.Einsatz (Übernahme in #211)
STRATEGY_TO_EINSATZ = {
    "default_v1": "standard",
    "indeed_v1": "indeed",
    "stepstone_v1": "stepstone",
    "jobboard_generic_v1": "jobboerse",
    "regional_v1": "regional",
    "career_page_v1": "karriereseite",
    "multi_source_v1": "mehrere_quellen",
}
# Tabelle.Feld -> Zieltabelle.Gegenfeld
LINKS = {
    ("Leitfäden", "Kampagne"): ("Kampagnen", "Leitfäden"),
    ("Lead-Regeln", "Kampagne"): ("Kampagnen", "Lead-Regeln"),
    ("Aktionen", "Kampagne"): ("Kampagnen", "Aktionen"),
    ("Aktionen", "Kanäle"): ("Kanäle", "Aktionen"),
    ("Aktionen", "Pakete"): ("Pakete", "Aktionen"),
    ("Leads", "Kampagne"): ("Kampagnen", "Leads"),
    ("Anrufe", "Kampagne"): ("Kampagnen", "Anrufe"),
    ("Angebote", "Kampagne"): ("Kampagnen", "Angebote"),
    ("Angebote", "Aktion"): ("Aktionen", "Angebote"),
    ("Quell-Läufe", "Kampagne"): ("Kampagnen", "Quell-Läufe"),
    # Vorschläge zu den Suchbegriffen einer Regel (ADR-0031, #205)
    ("Suchbegriff-Vorschläge", "Lead-Regel"): ("Lead-Regeln", "Suchbegriff-Vorschläge"),
}


def _tables() -> dict[str, dict[str, dict]]:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return {t["name"]: {f["name"]: f for f in t["fields"]} for t in schema["tables"]}


def _md_section() -> str:
    text = SCHEMA_MD.read_text(encoding="utf-8")
    return text.split("## Kampagnen (ADR-0028", 1)[1].split("\n## ", 1)[0]


def test_tables_exist_with_ids_and_one_primary_field() -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    by_name = {t["name"]: t for t in schema["tables"]}
    for name in NEW_TABLES:
        table = by_name[name]
        assert re.fullmatch(r"tbl[A-Za-z0-9]{14}", table["id"]), name
        assert [f["name"] for f in table["fields"] if f.get("primary")] == [
            table["fields"][0]["name"]
        ]
        for col in table["fields"]:
            assert re.fullmatch(r"fld[A-Za-z0-9]{14}", col["id"]), f"{name}.{col['name']}"
    ids = [t["id"] for t in schema["tables"]] + [
        f["id"] for t in schema["tables"] for f in t["fields"]
    ]
    assert len(ids) == len(set(ids))


def test_every_link_has_its_counterpart() -> None:
    tables = _tables()
    for (table, name), (target, back) in LINKS.items():
        forward = tables[table][name]
        assert forward["type"] == "multipleRecordLinks" and forward["linksTo"] == target
        reverse = tables[target][back]
        assert reverse["type"] == "multipleRecordLinks" and reverse["linksTo"] == table


def test_choices_match_the_fields_they_mirror() -> None:
    tables = _tables()
    quellen = tables["Lead-Regeln"]["Quellen"]["choices"]
    assert quellen == tables["Quell-Läufe"]["Quelle"]["choices"]
    assert tables["Aktionen"]["Kanal-Art"]["choices"] == tables["Kanäle"]["Art"]["choices"]
    assert (
        tables["Kampagnen"]["Rechtsgrundlage"]["choices"]
        == tables["Leads"]["Rechtsgrundlage"]["choices"]
    )
    sources = re.search(r"SOURCES = \[(.*?)\]", LEAD_CORE.read_text(encoding="utf-8")).group(1)
    assert set(quellen) == set(re.findall(r"'(\w+)'", sources))


def test_every_strategy_has_a_leitfaden_einsatz() -> None:
    tables = _tables()
    assert (
        set(STRATEGY_TO_EINSATZ) == set(STRATEGIES) == set(tables["Leads"]["Strategie"]["choices"])
    )
    assert sorted(STRATEGY_TO_EINSATZ.values()) == sorted(tables["Leitfäden"]["Einsatz"]["choices"])
    section = _md_section()
    for strategy, einsatz in STRATEGY_TO_EINSATZ.items():
        assert f"| `{strategy}` | `{einsatz}` |" in section


def test_formula_only_uses_fields_of_its_table() -> None:
    fields = _tables()["Kampagnen"]
    refs = set(re.findall(r"\{([^}]+)\}", fields["Läuft gerade"]["formula"]))
    assert refs and refs <= set(fields)


def test_lead_rule_defaults_named_in_schema_md_match_lead_core() -> None:
    text = LEAD_CORE.read_text(encoding="utf-8")
    section = _md_section()
    for field, const in (
        ("Anzeige Alter bis Tage", "MAX_DATA_AGE_DAYS"),
        ("Firmengröße von", "SIZE_MIN"),
        ("Firmengröße bis", "SIZE_MAX"),
        ("Max Anzeigen je Firma", "MAX_POSTINGS_PER_COMPANY"),
    ):
        value = re.search(rf"const {const} = (\d+);", text).group(1)
        assert f"\n| {field} | Zahl | Heute {value} (`{const}`) |" in section, field


def test_schema_md_documents_every_field_and_link() -> None:
    tables, section = _tables(), _md_section()
    linked = {name for (table, name) in LINKS} | {back for _, back in LINKS.values()}
    for table in NEW_TABLES:
        assert f"### `{table}`" in section
        for name, col in tables[table].items():
            if col["type"] == "multipleRecordLinks":
                assert name in linked, f"{table}.{name} steht nicht in LINKS"
            else:
                assert f"\n| {name} | " in section, f"{table}.{name} fehlt in schema.md"
    for (table, name), (target, back) in LINKS.items():
        assert f"| `{table}.{name}` | `{target}` | `{back}` |" in section


def test_choices_match_the_intake_file() -> None:
    props = json.loads(INTAKE_SCHEMA.read_text(encoding="utf-8"))["properties"]
    tables = _tables()
    status = props["kampagne"]["properties"]["status"]["const"]
    assert status in tables["Kampagnen"]["Status"]["choices"]
    leitfaden = props["leitfaeden"]["items"]["properties"]
    assert leitfaden["rabatt_modus"]["enum"] == tables["Leitfäden"]["Rabatt-Modus"]["choices"]
    aktion = props["aktionen"]["items"]["properties"]
    assert aktion["art"]["enum"] == tables["Aktionen"]["Art"]["choices"]
    assert (
        aktion["gilt_fuer"]["properties"]["ebene"]["enum"]
        == tables["Aktionen"]["Gilt für"]["choices"]
    )
    zeitplan = props["lead_regel"]["properties"]["scraping"]["properties"]["zeitplan"]["enum"]
    assert zeitplan == tables["Lead-Regeln"]["Zeitplan"]["choices"]
