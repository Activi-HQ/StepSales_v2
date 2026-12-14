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


def _md_table(table: str) -> str:
    """Der Unterabschnitt genau einer Tabelle, damit ein Treffer bei der anderen nicht zählt.

    Die beiden neuen Tabellen stehen im Abschnitt „Berufsgruppen“. Jede andere Tabelle (Ziel einer
    Verknüpfung, etwa ``Lead-Regeln``) wird in der ganzen Datei gesucht.
    """
    text = _md_section() if table in TABLES else SCHEMA_MD.read_text(encoding="utf-8")
    parts = text.split(f"\n### `{table}`\n")
    assert len(parts) == 2, f"Abschnitt für {table} fehlt oder steht doppelt in schema.md"
    return re.split(r"\n#{2,3} ", parts[1], maxsplit=1)[0]


def _md_rows(table: str) -> dict[str, list[str]]:
    """Feldname -> Zellen der Zeile (Feld, Typ, Zweck) aus der Feldtabelle des Unterabschnitts."""
    rows: dict[str, list[str]] = {}
    for line in _md_table(table).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) == 3 and cells != ["Feld", "Typ", "Zweck"]:
            assert cells[0] not in rows, f"{table}.{cells[0]} steht doppelt in schema.md"
            rows[cells[0]] = cells
    return rows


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
    tables = _tables()
    for (table, name), expected in CHOICES.items():
        assert tables[table][name]["choices"] == expected
        # Die Werte stehen in der Zeile des Felds, in derselben Reihenfolge, und keine weiteren.
        purpose = _md_rows(table)[name][2]
        assert re.findall(r"`([^`]+)`", purpose) == expected, f"{table}.{name} in schema.md"


def test_schema_md_documents_exactly_the_fields_of_each_table() -> None:
    tables = _tables()
    for table in TABLES:
        rows = _md_rows(table)
        assert list(rows) == list(tables[table]), f"Felder von {table} in schema.md"
        assert "primär" in rows[next(iter(tables[table]))][1]


def test_schema_md_names_the_table_ids_from_schema_json() -> None:
    section = _md_section()
    by_name = {t["name"]: t for t in _schema()["tables"]}
    for table in TABLES:
        table_id, count = by_name[table]["id"], len(by_name[table]["fields"])
        assert f"`{table}` (`{table_id}`, {count} Felder)" in section, table
    back = _tables()["Lead-Regeln"]["Suchbegriff-Vorschläge"]["id"]
    assert f"`Lead-Regeln.Suchbegriff-Vorschläge` (`{back}`)" in section


def test_schema_md_documents_every_link_at_its_field() -> None:
    for (table, name), (target, back) in LINKS.items():
        assert _md_rows(table)[name][1] == f"Link → `{target}`", f"{table}.{name}"
        # Auch das Gegenfeld in einer Tabelle außerhalb von TABLES (Lead-Regeln) wird geprüft.
        assert _md_rows(target)[back][1] == f"Link → `{table}`", f"{target}.{back}"


def test_rule_field_the_workflow_will_write_exists() -> None:
    # Angenommene Vorschläge landen in Lead-Regeln.Suchbegriffe (ein Begriff je Zeile).
    assert _tables()["Lead-Regeln"]["Suchbegriffe"]["type"] == "multilineText"
