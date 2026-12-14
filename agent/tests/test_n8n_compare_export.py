"""Vergleich n8n-Export gegen Quelltext (#283): `n8n/workflows/scripts/compare_export.mjs`.

Alle Beispieldateien unter `fixtures/n8n_compare/` sind fiktiv. Echte Exporte aus n8n gehören
nicht ins Repo (Credential-IDs, Namen, Daten).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from n8n_code import N8N_DIR, SRC_DIR, extract_js

SCRIPT = N8N_DIR / "scripts" / "compare_export.mjs"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "n8n_compare"
SOURCE = FIXTURES / "example-workflow.ts"
EXPORT = FIXTURES / "example-export.json"
FAKE_CREDENTIAL_ID = "FIKTIVcred000001"


def _run(*args: str, script: Path = SCRIPT) -> subprocess.CompletedProcess[str]:
    if shutil.which("node") is None:
        pytest.skip("node fehlt – Vergleichsskript nicht ausführbar")
    return subprocess.run(["node", str(script), *args], capture_output=True, text=True, check=False)


def _export() -> dict[str, Any]:
    return json.loads(EXPORT.read_text(encoding="utf-8"))


def _node(data: dict[str, Any], name: str) -> dict[str, Any]:
    for node in data["workflow"]["nodes"]:
        if node["name"] == name:
            return node
    raise AssertionError(f"Node {name!r} fehlt im Beispiel")


def _compare(
    tmp_path: Path, data: Any, *extra: str, source: Path = SOURCE
) -> tuple[int, dict[str, Any]]:
    path = tmp_path / "export.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    proc = _run("--export", str(path), "--source", str(source), "--json", *extra)
    assert proc.returncode in (0, 1), proc.stderr
    return proc.returncode, json.loads(proc.stdout)


def _texts(result: dict[str, Any], area: str) -> list[str]:
    return [f["text"] for f in result["findings"] if f["area"] == area]


def test_equal_export_reports_length_and_sha256_per_code_node() -> None:
    proc = _run("--export", str(EXPORT), "--source", str(SOURCE))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Ergebnis: gleich" in proc.stdout
    assert "Code-Nodes: 2 von 2 gleich" in proc.stdout
    # Länge und SHA-256 stimmen mit dem überein, was die Test-Hilfe aus dem Quelltext liest.
    src = SOURCE.read_text(encoding="utf-8")
    for name in ("Plan", "Done"):
        code = extract_js(src, name)
        digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
        assert proc.stdout.count(f"{len(code):>6} Zeichen  {digest}") == 2, name
    # IDs aus dem Export gehören nicht in die Ausgabe des Vergleichs.
    assert FAKE_CREDENTIAL_ID not in proc.stdout


def test_length_counts_characters_not_utf16_units() -> None:
    code = extract_js(SOURCE.read_text(encoding="utf-8"), "Plan")
    assert "🔴" in code
    proc = _run("--source-only", "--source", str(SOURCE), "--json")
    assert proc.returncode == 0, proc.stderr
    rows = {r["node"]: r for r in json.loads(proc.stdout)["code"]}
    assert rows["Plan"]["length"] == len(code)
    assert rows["Plan"]["sha256"] == hashlib.sha256(code.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("shape", ["mcp_tool_output", "plain_export", "version"])
def test_accepts_the_shapes_n8n_hands_out(tmp_path: Path, shape: str) -> None:
    data = _export()
    wrapped: Any
    if shape == "mcp_tool_output":
        wrapped = [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]
    elif shape == "plain_export":
        wrapped = data["workflow"]
    else:
        wrapped = {"success": True, "version": data["workflow"]}
    code, result = _compare(tmp_path, wrapped)
    assert code == 0, result["findings"]
    assert result["equal"] is True
    assert result["counts"]["nodesN8n"] == 10


def test_changed_code_is_reported_with_position_and_both_hashes(tmp_path: Path) -> None:
    data = _export()
    params = _node(data, "Plan")["parameters"]
    params["jsCode"] = params["jsCode"].replace("'neu'", "'alt'")
    code, result = _compare(tmp_path, data)
    assert code == 1
    row = next(r for r in result["code"] if r["node"] == "Plan")
    assert row["equal"] is False
    assert row["source"]["length"] == row["n8n"]["length"]
    assert row["source"]["sha256"] != row["n8n"]["sha256"]
    assert row["firstDifference"]["line"] == 6
    assert _texts(result, "Code") == [
        f"Plan: jsCode weicht ab, erste Abweichung Zeile 6, "
        f"Spalte {row['firstDifference']['column']}"
    ]
    done = next(r for r in result["code"] if r["node"] == "Done")
    assert done["equal"] is True


def test_escaped_backtick_in_the_source_is_read_like_n8n_stores_it(tmp_path: Path) -> None:
    line = "const sep = ' · ';"
    text = SOURCE.read_text(encoding="utf-8")
    assert line in text
    source = tmp_path / "backtick.ts"
    source.write_text(text.replace(line, "const sep = '\\`';"), encoding="utf-8")
    data = _export()
    params = _node(data, "Plan")["parameters"]
    assert line in params["jsCode"]
    params["jsCode"] = params["jsCode"].replace(line, "const sep = '`';")
    code, result = _compare(tmp_path, data, source=source)
    assert code == 0, result["findings"]


def test_trailing_whitespace_in_code_counts_as_difference(tmp_path: Path) -> None:
    data = _export()
    _node(data, "Done")["parameters"]["jsCode"] += "\n"
    code, result = _compare(tmp_path, data)
    assert code == 1
    row = next(r for r in result["code"] if r["node"] == "Done")
    assert row["n8n"]["length"] == row["source"]["length"] + 1


def test_missing_and_extra_nodes(tmp_path: Path) -> None:
    data = _export()
    wf = data["workflow"]
    wf["nodes"] = [n for n in wf["nodes"] if n["name"] != "Failed"]
    wf["connections"]["Send"]["main"] = [wf["connections"]["Send"]["main"][0]]
    wf["nodes"].append(
        {
            "name": "Extra",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "parameters": {"jsCode": "return [];"},
        }
    )
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert _texts(result, "Nodes") == ["nur im Quelltext: Failed", "nur in n8n: Extra"]
    assert _texts(result, "Verbindungen") == ["nur im Quelltext: Send [main 1] → Failed [main 0]"]
    extra = next(r for r in result["code"] if r["node"] == "Extra")
    assert extra["source"] is None and extra["n8n"]["length"] == 10


def test_rewired_connection_and_merge_input(tmp_path: Path) -> None:
    data = _export()
    data["workflow"]["connections"]["Route kind"]["main"][1][0]["index"] = 0
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert _texts(result, "Verbindungen") == [
        "nur im Quelltext: Route kind [main 1] → Join [main 1]",
        "nur in n8n: Route kind [main 1] → Join [main 0]",
    ]
    assert _texts(result, "Nodes") == []


def test_parameter_difference_names_the_path_and_hides_values(tmp_path: Path) -> None:
    data = _export()
    params = _node(data, "Read rows")["parameters"]
    params["options"]["fields"] = ["Name", "Status", "GEHEIM-FIKTIV"]
    params["limit"] = 5
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert _texts(result, "Parameter") == [
        "Read rows: parameters.limit (Quelltext (fehlt), n8n number)",
        "Read rows: parameters.options.fields (Quelltext Liste mit 2, n8n Liste mit 3)",
    ]
    assert "GEHEIM-FIKTIV" not in json.dumps(result, ensure_ascii=False)
    _, with_values = _compare(tmp_path, data, "--values")
    assert "GEHEIM-FIKTIV" in json.dumps(with_values, ensure_ascii=False)


def test_key_order_does_not_matter_but_list_order_does(tmp_path: Path) -> None:
    data = _export()
    node = _node(data, "Read rows")
    node["parameters"] = dict(reversed(list(node["parameters"].items())))
    assert _compare(tmp_path, data)[0] == 0
    node["parameters"]["options"]["fields"].reverse()
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert len(_texts(result, "Parameter")) == 2


def test_credential_name_type_version_and_switches(tmp_path: Path) -> None:
    data = _export()
    _node(data, "Read rows")["credentials"]["airtableTokenApi"]["name"] = "Anderes Konto (fiktiv)"
    del _node(data, "Send")["onError"]
    _node(data, "Join")["typeVersion"] = 3
    _node(data, "Plan")["notes"] = "Anderer Hinweis"
    _node(data, "Done")["disabled"] = True
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert _texts(result, "Credentials") == [
        'Read rows: airtableTokenApi – Quelltext "Beispiel Airtable", n8n "Anderes Konto (fiktiv)"'
    ]
    assert _texts(result, "Nodes") == ["Join: Version 3.2 im Quelltext, 3 in n8n"]
    assert _texts(result, "Eigenschaften") == [
        "Plan: notes (Quelltext string, n8n string)",
        "Send: onError (Quelltext string, n8n (fehlt))",
        "Done: disabled (Quelltext (fehlt), n8n boolean)",
    ]
    assert FAKE_CREDENTIAL_ID not in json.dumps(result)


def test_ids_positions_and_note_size_are_ignored(tmp_path: Path) -> None:
    data = _export()
    for i, node in enumerate(data["workflow"]["nodes"]):
        node["id"] = f"anders-{i}"
        node["position"] = [i, i]
        node["webhookId"] = f"hook-{i}"
    note = _node(data, "Sticky Note 00000001")
    note["name"] = "Sticky Note ffffffff"
    note["parameters"]["width"] = 999
    assert _compare(tmp_path, data)[0] == 0


def test_notes_and_groups(tmp_path: Path) -> None:
    data = _export()
    _node(data, "Sticky Note 00000001")["parameters"]["content"] += " Zusatz."
    groups = data["workflow"]["nodeGroups"]
    groups[0]["nodeNames"] = ["Read rows"]
    groups[0]["description"] = "Anders."
    groups.append({"name": "Nur in n8n", "nodeNames": ["Done"], "description": ""})
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert len(_texts(result, "Notizen")) == 2
    assert _texts(result, "Gruppen") == [
        "nur in n8n: Nur in n8n",
        "Lesen: andere Nodes",
        "Lesen: Beschreibung weicht ab",
    ]


def test_groups_missing_in_export_are_reported(tmp_path: Path) -> None:
    data = _export()
    data["workflow"]["nodeGroups"] = []
    code, result = _compare(tmp_path, data)
    assert code == 1
    assert _texts(result, "Gruppen") == ["nur im Quelltext: Lesen"]


def test_settings_and_version_are_passed_through_for_the_manual_check(tmp_path: Path) -> None:
    _, result = _compare(tmp_path, _export())
    assert result["meta"]["versionId"] == "00000000-0000-4000-8000-000000000001"
    assert result["meta"]["settings"] == {"executionOrder": "v1", "timezone": "Europe/Berlin"}
    assert result["meta"]["isArchived"] is False


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("kein json", "kein gültiges JSON"),
        ('{"workflow": {"name": "ohne Nodes"}}', "keine Workflow-Definition gefunden"),
    ],
)
def test_unreadable_export_ends_with_2(tmp_path: Path, content: str, message: str) -> None:
    path = tmp_path / "export.json"
    path.write_text(content, encoding="utf-8")
    proc = _run("--export", str(path), "--source", str(SOURCE))
    assert proc.returncode == 2
    assert message in proc.stderr
    assert proc.stdout == ""


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "const tail = join.to(done);",
            "const tail = merge({}).to(done);",
            "merge() ist im Nachbau",
        ),
        (".add(tail)", ".add(tail)\n  .to([failed, empty])", "mit Liste"),
        ("config: { name: 'Failed' }", "config: {}", "ohne config.name"),
        ("export default workflow", "const unused = workflow", "export default workflow(…)“ fehlt"),
        ("const tail = join.to(done);", "const tail = join.to(done", "nicht auswertbar"),
    ],
)
def test_source_the_stand_in_cannot_read_ends_with_2_instead_of_guessing(
    tmp_path: Path, old: str, new: str, message: str
) -> None:
    text = SOURCE.read_text(encoding="utf-8")
    assert old in text
    broken = tmp_path / "broken.ts"
    broken.write_text(text.replace(old, new, 1), encoding="utf-8")
    proc = _run("--export", str(EXPORT), "--source", str(broken))
    assert proc.returncode == 2, proc.stdout
    assert message in proc.stderr


def _changed_export(tmp_path: Path) -> Path:
    data = _export()
    _node(data, "Done")["parameters"]["jsCode"] += " // anders"
    path = tmp_path / "changed.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def _assert_really_compares(script: Path, tmp_path: Path) -> None:
    """Gleich → 0 mit Ergebniszeile, abweichend → 1. Ein stilles Ende mit 0 fällt hier auf."""
    same = _run("--export", str(EXPORT), "--source", str(SOURCE), script=script)
    assert same.returncode == 0, same.stderr
    assert "Code-Nodes: 2 von 2 gleich" in same.stdout
    assert "Ergebnis: gleich" in same.stdout
    changed = _run(
        "--export", str(_changed_export(tmp_path)), "--source", str(SOURCE), script=script
    )
    assert changed.returncode == 1, changed.stdout + changed.stderr
    assert "ABWEICHUNG Done (jsCode)" in changed.stdout


def test_compares_when_started_from_a_path_with_url_special_characters(tmp_path: Path) -> None:
    folder = tmp_path / "ordner #1 100%"
    folder.mkdir()
    script = folder / "compare_export.mjs"
    shutil.copyfile(SCRIPT, script)
    _assert_really_compares(script, tmp_path)


def test_compares_when_started_through_a_symbolic_link(tmp_path: Path) -> None:
    link = tmp_path / "abgleich.mjs"
    try:
        link.symlink_to(SCRIPT)
    except OSError:
        pytest.skip("symbolische Links hier nicht möglich")
    _assert_really_compares(link, tmp_path)


def test_group_member_given_as_chain_contains_all_its_nodes(tmp_path: Path) -> None:
    text = SOURCE.read_text(encoding="utf-8")
    old = ".group('Lesen', [readRows, plan],"
    assert old in text
    source = tmp_path / "group-chain.ts"
    source.write_text(text.replace(old, ".group('Lesen', [readRows.to(plan)],"), encoding="utf-8")
    code, result = _compare(tmp_path, _export(), source=source)
    assert _texts(result, "Gruppen") == []
    assert code == 0, result["findings"]
    assert len(result["warnings"]) == 1
    assert "Gruppe „Lesen“" in result["warnings"][0]
    assert "alle 2 Nodes" in result["warnings"][0]
    # Gegenprobe: fehlt in n8n ein Node der Kette, wird das gemeldet.
    data = _export()
    data["workflow"]["nodeGroups"][0]["nodeNames"] = ["Read rows"]
    code, result = _compare(tmp_path, data, source=source)
    assert code == 1
    assert _texts(result, "Gruppen") == ["Lesen: andere Nodes"]


EMPTY_SOURCE = (
    "import { workflow } from '@n8n/workflow-sdk';\n"
    "export default workflow('leer', 'Beispiel – leer (fiktiv)');\n"
)
EMPTY_EXPORT = '{"name": "Beispiel – leer (fiktiv)", "nodes": [], "connections": {}}'


@pytest.mark.parametrize(
    ("empty_source", "empty_export", "message"),
    [
        (True, True, "der Workflow enthält keine Nodes"),
        (True, False, "der Workflow enthält keine Nodes"),
        (False, True, "die Definition enthält keine Nodes"),
    ],
)
def test_nothing_to_compare_never_ends_with_0(
    tmp_path: Path, empty_source: bool, empty_export: bool, message: str
) -> None:
    source = SOURCE
    export = EXPORT
    if empty_source:
        source = tmp_path / "leer.ts"
        source.write_text(EMPTY_SOURCE, encoding="utf-8")
    if empty_export:
        export = tmp_path / "leer.json"
        export.write_text(EMPTY_EXPORT, encoding="utf-8")
    proc = _run("--export", str(export), "--source", str(source))
    assert proc.returncode == 2, proc.stdout
    assert message in proc.stderr
    assert "gleich" not in proc.stdout


def test_empty_or_missing_files_end_with_2(tmp_path: Path) -> None:
    empty = tmp_path / "leer"
    empty.write_text("", encoding="utf-8")
    assert _run("--export", str(empty), "--source", str(SOURCE)).returncode == 2
    assert _run("--export", str(EXPORT), "--source", str(empty)).returncode == 2
    assert _run("--source-only", "--source", str(empty)).returncode == 2
    missing = tmp_path / "gibt-es-nicht"
    assert _run("--export", str(missing), "--source", str(SOURCE)).returncode == 2
    assert _run("--export", str(EXPORT), "--source", str(missing)).returncode == 2


def test_usage_errors_end_with_2() -> None:
    assert _run().returncode == 2
    assert _run("--export", str(EXPORT)).returncode == 2
    assert _run("--source-only", "--export", str(EXPORT), "--source", str(SOURCE)).returncode == 2
    assert _run("--unbekannt").returncode == 2


def test_script_reads_files_only() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    imports = [line for line in text.splitlines() if line.startswith("import ")]
    assert imports == [
        "import { createHash } from 'node:crypto';",
        "import { readFileSync } from 'node:fs';",
        "import { basename } from 'node:path';",
    ]
    for forbidden in ("fetch(", "writeFile", "process.env", "child_process", "import("):
        assert forbidden not in text, forbidden
    # Reine Kommandozeile: startet bei jedem Aufruf, exportiert nichts (kein stilles Ende mit 0).
    assert not [line for line in text.splitlines() if line.startswith("export ")]
    assert "process.exitCode = main(process.argv.slice(2));" in text


def test_fixtures_are_marked_fictitious() -> None:
    assert "FIKTIVES BEISPIEL" in SOURCE.read_text(encoding="utf-8")
    data = _export()
    assert "FIKTIVES BEISPIEL" in data["_hinweis"]
    text = EXPORT.read_text(encoding="utf-8")
    assert "appLXW1HK6fe213yO" not in text  # nicht die echte Base


def _source_files() -> list[Path]:
    return sorted(SRC_DIR.glob("*.ts"))


def _has_inline_code(src: str, node_name: str) -> bool:
    start = src.find(f"name: '{node_name}'")
    if start < 0:
        return False
    return re.match(r"jsCode:\s*(PRE \+ )?`", src[src.find("jsCode:", start) :]) is not None


@pytest.mark.parametrize("path", _source_files(), ids=lambda p: p.name)
def test_every_workflow_source_can_be_read_and_matches_the_test_helper(path: Path) -> None:
    """Schlägt fehl, sobald ein Quelltext etwas nutzt, das der Nachbau des SDK nicht kennt.

    Dann das Skript erweitern, statt den Vergleich für diesen Workflow auszulassen.
    """
    proc = _run("--source-only", "--source", str(path), "--json")
    assert proc.returncode == 0, proc.stderr
    summary = json.loads(proc.stdout)
    assert summary["warnings"] == []
    assert len(summary["nodes"]) == len(set(summary["nodes"]))
    src = path.read_text(encoding="utf-8")
    checked = 0
    for row in summary["code"]:
        if not _has_inline_code(src, row["node"]):
            continue  # jsCode aus einer Konstante: kennt `extract_js` nicht
        code = extract_js(src, row["node"])
        assert row["length"] == len(code), row["node"]
        assert row["sha256"] == hashlib.sha256(code.encode("utf-8")).hexdigest(), row["node"]
        checked += 1
    assert checked, "kein Code-Node gegengeprüft: Test anpassen"


def test_order_of_nodes_and_connections_does_not_matter(tmp_path: Path) -> None:
    data = copy.deepcopy(_export())
    data["workflow"]["nodes"].reverse()
    data["workflow"]["connections"] = dict(reversed(list(data["workflow"]["connections"].items())))
    code, result = _compare(tmp_path, data)
    assert code == 0, result["findings"]
