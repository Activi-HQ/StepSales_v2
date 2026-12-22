"""#438 (ADR-0038, Schritt A): ``kanaele_empfehlen`` liefert ``leistungen`` und ``aussagen``.

Aussagen kommen nur aus der Tabelle ``Marketing-Aussagen`` und nur, wenn alles stimmt
(fail-closed). Ohne Eintrag gibt es keine Aussage. Alle Daten fiktiv.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import extract_js, first_json, load_src, run_node
from test_n8n_workflows import _channel_nodes

SRC = load_src("agent-tools.ts")
CHANNELS = extract_js(SRC, "Channels result")
NOW = "2026-12-21T22:30:00+01:00"  # Abend: „heute“ nach Europe/Berlin
ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "airtable" / "schema.json").read_text(encoding="utf-8"))
TABLES = {t["name"]: t for t in SCHEMA["tables"]}
STATEMENTS = "Channels: find statements"


def aussage(sid: str = "recS1", **kw: Any) -> dict:
    base = {
        "id": sid,
        "Aussage": "TEST: rund 10 Prozent mehr Bewerbungen als im Basis-Tarif",
        "Kanäle": ["recK2"],
        "Art": "herstellerangabe",
        "Quelle Name": "TEST-Anbieter",
        "Quelle URL": "https://example.invalid/produkt",
        "Gelesen am": "2026-12-15",
        "Aktiv": True,
        "Priorität": 1,
        "Notiz": "INTERN-NOTIZ nur für das Team",
    }
    base.update(kw)
    return base


def channels(statements: list | None = None, **rows: dict) -> dict[str, dict]:
    """Ergebnis für Altenpflege in Nürnberg (drei Kanäle, darunter recK2 und recK3), je kanal_id."""
    nodes = _channel_nodes({"branche": "Altenpflege", "region": "Nürnberg"})
    for row in nodes["List active channels"]:
        row.update(rows.get(row["id"], {}))
    if statements is not None:
        nodes[STATEMENTS] = statements
    data = first_json(run_node(CHANNELS, nodes=nodes, now=NOW))
    assert data["ok"] is True, data
    return {k["kanal_id"]: k for k in data["data"]["kanaele"]}


def test_without_entries_no_statement_and_no_services() -> None:
    """Akzeptanzkriterium: ohne Eintrag keine Aussage. Leere Tabelle und leeres Feld = []."""
    for statements in (None, []):
        out = channels(statements)
        assert out and all(k["aussagen"] == [] and k["leistungen"] == [] for k in out.values())


def test_active_statement_is_delivered_with_source_name_only() -> None:
    out = channels([aussage()])
    assert out["recK2"]["aussagen"] == [
        {
            "text": "TEST: rund 10 Prozent mehr Bewerbungen als im Basis-Tarif",
            "art": "herstellerangabe",
            "quelle": "TEST-Anbieter",
        }
    ]
    assert all(k["aussagen"] == [] for kid, k in out.items() if kid != "recK2")
    # URL, Lesedatum und Notiz bleiben in Airtable
    text = json.dumps(out, ensure_ascii=False)
    for hidden in ("example.invalid", "2026-12-15", "INTERN-NOTIZ", "Quelle URL", "Gelesen am"):
        assert hidden not in text


@pytest.mark.parametrize(
    "changes",
    [
        {"Aktiv": False},
        {"Aktiv": None},
        {"Aussage": "   "},
        {"Kanäle": []},
        {"Kanäle": None},
        {"Art": None},  # ohne Art ist unklar, ob eine Quelle nötig wäre
        {"Art": "unbekannt"},
        {"Quelle Name": ""},
        {"Quelle URL": None},
        {"Quelle URL": "www.example.invalid"},  # keine Adresse mit http(s)
        {"Quelle URL": "https://"},
        {"Art": "slogan", "Quelle Name": None},
        {"Art": "slogan", "Quelle URL": ""},
        {"Gültig bis": "2026-12-20"},  # gestern
    ],
)
def test_incomplete_statement_is_never_delivered(changes: dict) -> None:
    assert channels([aussage(**changes)])["recK2"]["aussagen"] == []


def test_last_valid_day_counts_fully() -> None:
    assert channels([aussage(**{"Gültig bis": "2026-12-21"})])["recK2"]["aussagen"]
    assert channels([aussage(**{"Gültig bis": "2026-12-22T00:00:00.000Z"})])["recK2"]["aussagen"]


def test_own_statement_needs_no_source() -> None:
    own = aussage(Art="eigene_aussage", **{"Quelle Name": None, "Quelle URL": None})
    assert channels([own])["recK2"]["aussagen"] == [
        {"text": own["Aussage"], "art": "eigene_aussage", "quelle": None}
    ]


def test_at_most_two_per_channel_by_priority_then_text() -> None:
    rows = [
        aussage("recS1", Aussage="TEST C", Priorität=3),
        aussage("recS2", Aussage="TEST B", Priorität=None),  # ohne Priorität zuletzt
        aussage("recS3", Aussage="TEST Z", Priorität=1),
        aussage("recS4", Aussage="TEST A", Priorität=1),
    ]
    got = [a["text"] for a in channels(rows)["recK2"]["aussagen"]]
    assert got == ["TEST A", "TEST Z"]


def test_statement_applies_only_to_linked_channels() -> None:
    """Eine Aussage zu einem Kanal ist keine Aussage zu einem anderen (ADR-0038 1.2)."""
    out = channels(
        [
            aussage("recS1", Aussage="TEST nur Fachportal"),
            aussage("recS2", Aussage="TEST beide", Kanäle=["recK3", "recK2"], Priorität=2),
            aussage("recS3", Aussage="TEST fremder Kanal", Kanäle=["recFREMD"]),
        ]
    )
    assert [a["text"] for a in out["recK2"]["aussagen"]] == ["TEST nur Fachportal", "TEST beide"]
    assert [a["text"] for a in out["recK3"]["aussagen"]] == ["TEST beide"]
    assert all(k["aussagen"] == [] for kid, k in out.items() if kid not in ("recK2", "recK3"))


def test_unreadable_table_still_returns_channels() -> None:
    """Node mit ``onError: continueRegularOutput``: ein Fehler-Item hat keine id und zählt nicht."""
    out = channels([{"error": "Could not find table"}])
    assert len(out) == 3 and all(k["aussagen"] == [] for k in out.values())
    block = SRC[SRC.index(f"name: '{STATEMENTS}'") :][:900]
    assert "onError: 'continueRegularOutput'" in block and "alwaysOutputData: true" in block


def test_services_are_a_list_of_at_most_five_lines() -> None:
    text = (
        "- dreißig Tage Laufzeit\r\n• Auffrischung nach fünfzehn Tagen\n\n"
        "  * Logo im Kopf \n4\n5\n6"
    )
    out = channels(recK2={"Leistungen": text})
    assert out["recK2"]["leistungen"] == [
        "dreißig Tage Laufzeit",
        "Auffrischung nach fünfzehn Tagen",
        "Logo im Kopf",
        "4",
        "5",
    ]
    assert out["recK3"]["leistungen"] == []


def test_internal_field_enthaelt_still_not_delivered() -> None:
    """``Enthält`` bleibt interne Notiz; ``Leistungen`` ersetzt es für das Gespräch."""
    out = channels(recK2={"Enthält": "INTERN wie Pro, ca. 99 % mehr", "Leistungen": "eine Zeile"})
    assert "INTERN" not in json.dumps(out, ensure_ascii=False)
    assert out["recK2"]["leistungen"] == ["eine Zeile"]


def test_cheapest_channel_outside_budget_carries_the_same_keys() -> None:
    nodes = _channel_nodes({"branche": "Büro", "region": "Köln", "budget": 20})
    nodes[STATEMENTS] = [aussage(Kanäle=["recK4"], Art="eigene_aussage")]
    data = first_json(run_node(CHANNELS, nodes=nodes, now=NOW))["data"]
    assert data["kanaele"] == []
    assert data["guenstigster"]["kanal_id"] == "recK4"
    assert data["guenstigster"]["leistungen"] == []
    assert [a["art"] for a in data["guenstigster"]["aussagen"]] == ["eigene_aussage"]


def test_purchase_and_market_price_still_never_leave() -> None:
    out = channels([aussage()], recK2={"Leistungen": "eine Zeile"})
    text = json.dumps(out, ensure_ascii=False)
    for secret in ("Einkauf", "Listenpreis", "Verkaufspreis", "700", "1200", "500"):
        assert secret not in text


# --- Quelltext und Schema ---------------------------------------------------------------------


def _fields(node_name: str) -> list[str]:
    block = SRC[SRC.index(f"name: '{node_name}'") :]
    return re.findall(r"'([^']+)'", re.search(r"fields: \[([^\]]*)\]", block).group(1))


def _table_id(node_name: str) -> str:
    block = SRC[SRC.index(f"name: '{node_name}'") :]
    const = re.search(r"table: (T_\w+)", block).group(1)
    return re.search(rf"const {const} = \{{[^\n]*value: '(tbl\w+)'", SRC).group(1)


def test_statement_node_reads_only_existing_fields_of_the_new_table() -> None:
    table = TABLES["Marketing-Aussagen"]
    assert _table_id(STATEMENTS) == table["id"]
    names = {f["name"] for f in table["fields"]}
    assert set(_fields(STATEMENTS)) <= names
    # was nicht an die Agentin geht und was die Regel nicht braucht, wird gar nicht gelesen
    assert not {"Notiz", "Gelesen am"} & set(_fields(STATEMENTS))
    block = SRC[SRC.index(f"name: '{STATEMENTS}'") :][:900]
    assert "filterByFormula: '{Aktiv}'" in block and "executeOnce: true" in block


def test_channel_node_reads_leistungen_from_schema() -> None:
    """Ohne feste Feldliste: noch nicht angelegte Felder (ADR-0038 B und C) sind kein Fehler."""
    names = {f["name"] for f in TABLES["Kanäle"]["fields"]}
    block = SRC[SRC.index("name: 'List active channels'") :]
    assert "fields:" not in block[: block.index("credentials:")]
    assert {"Leistungen", "Quelle Inhalt", "Geprüft am", "Marketing-Aussagen"} <= names


def test_schema_table_matches_code_and_doc() -> None:
    table = TABLES["Marketing-Aussagen"]
    by_name = {f["name"]: f for f in table["fields"]}
    assert list(by_name) == [
        "Aussage",
        "Kanäle",
        "Art",
        "Quelle Name",
        "Quelle URL",
        "Gelesen am",
        "Gültig bis",
        "Aktiv",
        "Priorität",
        "Notiz",
    ]
    assert by_name["Aussage"].get("primary") is True
    assert by_name["Kanäle"]["linksTo"] == "Kanäle"
    back = next(f for f in TABLES["Kanäle"]["fields"] if f["name"] == "Marketing-Aussagen")
    assert back["linksTo"] == "Marketing-Aussagen"
    # Auswahlwerte in Airtable = Arten, die der Code kennt
    arten = re.search(r"const ARTEN = \[([^\]]*)\]", SRC).group(1)
    assert re.findall(r"'(\w+)'", arten) == by_name["Art"]["choices"]
    doc = (ROOT / "airtable" / "schema.md").read_text(encoding="utf-8")
    assert f"`{table['id']}`" in doc
    for field in table["fields"]:
        assert f"`{field['id']}`" in doc, f"{field['name']} fehlt in schema.md"
    for name in ("Leistungen", "Quelle Inhalt", "Geprüft am", "Marketing-Aussagen"):
        fid = next(f["id"] for f in TABLES["Kanäle"]["fields"] if f["name"] == name)
        assert f"`{fid}`" in doc, f"Kanäle.{name} fehlt in schema.md"


def test_contract_names_the_new_keys() -> None:
    contract = (ROOT / "docs" / "contracts" / "tools-webhook.md").read_text(encoding="utf-8")
    row = next(line for line in contract.splitlines() if line.startswith("| kanaele_empfehlen |"))
    for key in ("leistungen", "aussagen", "text, art, quelle", "Marketing-Aussagen"):
        assert key in row, key
