"""Vorschläge zu den Suchbegriffen (#205, ADR-0031): ``schema.json`` passt zur Doku.

Die Tabellen ``Suchbegriff-Vorschläge`` und ``Berufsgruppen-Berichte`` sind seit dem 2026-12-10
in Airtable angelegt. Ein Workflow, der sie liest, kommt später; bis dahin sichert dieser Test,
dass IDs, Felder, Auswahlwerte und Verknüpfungen in ``schema.json`` und ``schema.md`` gleich sind.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "airtable" / "schema.json"
SCHEMA_MD = ROOT / "airtable" / "schema.md"

TABLES = ("Suchbegriff-Vorschläge", "Berufsgruppen-Berichte")
# Tabelle.Feld -> Zieltabelle.Gegenfeld
LINKS = {
    ("Suchbegriff-Vorschläge", "Lead-Regel"): ("Lead-Regeln", "Suchbegriff-Vorschläge"),
    ("Suchbegriff-Vorschläge", "Bericht"): ("Berufsgruppen-Berichte", "Suchbegriff-Vorschläge"),
}
CHOICES = {
    ("Suchbegriff-Vorschläge", "Art"): ["aufnehmen", "streichen"],
    ("Suchbegriff-Vorschläge", "Status"): [
        "vorgeschlagen",
        "angenommen",
        "abgelehnt",
        "verfallen",
        "umgesetzt",
    ],
}


def _schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def _tables() -> dict[str, dict[str, dict]]:
    return {t["name"]: {f["name"]: f for f in t["fields"]} for t in _schema()["tables"]}


def _md_section() -> str:
    text = SCHEMA_MD.read_text(encoding="utf-8")
    return text.split("## Berufsgruppen: Vorschläge und Berichte (ADR-0031", 1)[1].split(
        "\n## ", 1
    )[0]


def test_tables_exist_with_ids_and_one_primary_field() -> None:
    by_name = {t["name"]: t for t in _schema()["tables"]}
    for name in TABLES:
        table = by_name[name]
        assert re.fullmatch(r"tbl[A-Za-z0-9]{14}", table["id"]), name
        assert [f["name"] for f in table["fields"] if f.get("primary")] == [
            table["fields"][0]["name"]
        ]
        for col in table["fields"]:
            assert re.fullmatch(r"fld[A-Za-z0-9]{14}", col["id"]), f"{name}.{col['name']}"


def test_every_link_has_its_counterpart() -> None:
    tables = _tables()
    for (table, name), (target, back) in LINKS.items():
        forward = tables[table][name]
        assert forward["type"] == "multipleRecordLinks" and forward["linksTo"] == target
        reverse = tables[target][back]
        assert reverse["type"] == "multipleRecordLinks" and reverse["linksTo"] == table


def test_choices_are_the_documented_ones() -> None:
    tables, section = _tables(), _md_section()
    for (table, name), expected in CHOICES.items():
        assert tables[table][name]["choices"] == expected
        for value in expected:
            assert f"`{value}`" in section, f"{table}.{name}: {value} fehlt in schema.md"


def test_schema_md_documents_every_field() -> None:
    tables, section = _tables(), _md_section()
    for table in TABLES:
        assert f"### `{table}`" in section
        for name in tables[table]:
            assert f"\n| {name} | " in section, f"{table}.{name} fehlt in schema.md"
    assert "tblNHhlFqTheKuzhK" in section and "tblaOE1GWoLvJMkhw" in section


def test_rule_field_the_workflow_will_write_exists() -> None:
    # Angenommene Vorschläge landen in Lead-Regeln.Suchbegriffe (ein Begriff je Zeile).
    assert _tables()["Lead-Regeln"]["Suchbegriffe"]["type"] == "multilineText"
