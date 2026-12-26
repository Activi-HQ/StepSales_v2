"""Feste Werte in ``n8n/workflows/README.md`` gegen Quelltext und Übersicht prüfen (#793).

Ein Datei-Touch allein sagt nichts über den Inhalt: Am 2026-12-24 wurde der Kopf der
n8n-README aktualisiert, die Übersicht blieb falsch. Diese Tests vergleichen deshalb
konkrete Werte: Workflow-Namen, IDs, Querverweise und Cron-Ausdrücke je Zeile.
"""

from __future__ import annotations

import re
from pathlib import Path

import airtable_calls as ac

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "n8n/workflows/README.md"
SRC_DIR = ROOT / "n8n/workflows/src"

EXPORT_RE = re.compile(r"^export default workflow\('[^']+', 'StepSales – ([^']+)'\)", re.M)
REF_RE = re.compile(
    r"^const (\w+_WF) = \{ __rl: true, mode: 'id', value: '([^']+)', "
    r"cachedResultName: 'StepSales – ([^']+)' \}",
    re.M,
)
ID_RE = re.compile(r"`([A-Za-z0-9]{12,24})`")
ARCHIVED_RE = re.compile(r"\bin n8n archiviert\b", re.IGNORECASE)
NOT_ARCHIVED_RE = re.compile(r"\bnicht\s+(?:in\s+n8n\s+)?archiviert\b", re.IGNORECASE)


def _is_archived_marked(cells: list[str]) -> bool:
    """Nur ein positiver Vermerk in der Aufgaben-Zelle zählt; „nicht archiviert“ nicht."""
    task = cells[3] if len(cells) > 3 else ""
    text = " ".join(cells)
    return bool(ARCHIVED_RE.search(task)) and not NOT_ARCHIVED_RE.search(text)


def _overview_rows() -> dict[str, list[str]]:
    text = README.read_text(encoding="utf-8")
    section = text.split("\n## Übersicht\n", 1)[1].split("\n## ", 1)[0]
    rows: dict[str, list[str]] = {}
    for line in section.splitlines():
        if not line.startswith("| StepSales – "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        name = cells[0].removeprefix("StepSales – ")
        if name in rows:
            raise AssertionError(f"Workflow doppelt in der Übersicht: {name}")
        rows[name] = cells
    return rows


def _source_titles() -> dict[str, str]:
    titles: dict[str, str] = {}
    for path in sorted(SRC_DIR.glob("*.ts")):
        match = EXPORT_RE.search(path.read_text(encoding="utf-8"))
        if not match:
            raise AssertionError(f"Kein export default workflow in {path.name}")
        titles[match.group(1)] = path.name
    return titles


def _stand_rows() -> dict[str, list[str]]:
    text = README.read_text(encoding="utf-8")
    section = text.split("\n## Stand in n8n\n", 1)[1].split("\n## ", 1)[0]
    rows: dict[str, list[str]] = {}
    for line in section.splitlines():
        if not line.startswith("| ") or line.startswith(("| Workflow", "| ---")):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[1].startswith("`"):
            rows[cells[0]] = cells
    return rows


def test_every_workflow_source_is_in_overview() -> None:
    titles = set(_source_titles())
    rows = _overview_rows()
    missing = sorted(titles - set(rows))
    assert not missing, f"In der Übersicht fehlen Workflows aus n8n/workflows/src: {missing}"


def test_archived_marker_requires_a_positive_phrase() -> None:
    good = ["StepSales – Alt", "`abc`", "Manuell", "Quelltext gelöscht; in n8n archiviert", "–"]
    assert _is_archived_marked(good)
    for text in (
        "nicht archiviert",
        "nicht in n8n archiviert",
        "Archivierung offen",
        "in n8n vorhanden",
    ):
        cells = ["StepSales – Alt", "`abc`", "Manuell", text, "–"]
        assert not _is_archived_marked(cells), text


def test_overview_rows_without_source_are_marked_archived() -> None:
    titles = set(_source_titles())
    rows = _overview_rows()
    unknown = {
        name: cells
        for name, cells in rows.items()
        if name not in titles and not _is_archived_marked(cells)
    }
    assert not unknown, (
        f"Zeilen ohne Quelltext und ohne positiven Vermerk „in n8n archiviert“: {sorted(unknown)}"
    )


def test_stand_table_and_overview_list_the_same_active_workflows() -> None:
    titles = set(_source_titles())
    overview_names = set(_overview_rows())
    stand_names = set(_stand_rows())
    assert stand_names == titles, f"Stand-Tabelle weicht von den Quellen ab: {stand_names ^ titles}"
    non_archived = {
        name for name in overview_names if not _is_archived_marked(_overview_rows()[name])
    }
    assert non_archived == stand_names


def test_overview_ids_are_unique_and_well_formed() -> None:
    ids: dict[str, str] = {}
    for name, cells in _overview_rows().items():
        match = ID_RE.search(cells[1])
        assert match, f"Keine Workflow-ID in der Übersicht bei {name}"
        workflow_id = match.group(1)
        assert workflow_id not in ids, f"ID {workflow_id} doppelt: {ids[workflow_id]} und {name}"
        ids[workflow_id] = name
    titles = set(_source_titles())
    assert set(ids.values()) >= titles


def test_workflow_references_use_the_id_from_overview() -> None:
    overview_ids = {}
    for name, cells in _overview_rows().items():
        match = ID_RE.search(cells[1])
        assert match, name
        overview_ids[name] = match.group(1)
    checked = 0
    for path in sorted(SRC_DIR.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        for match in REF_RE.finditer(text):
            const, workflow_id, name = match.groups()
            assert name in overview_ids, (
                f"{path.name}: {const} verweist auf unbekannten Workflow {name}"
            )
            assert workflow_id == overview_ids[name], (
                f"{path.name}: {const} nutzt {workflow_id}, in n8n/workflows/README.md "
                f"steht für „{name}“ {overview_ids[name]}"
            )
            checked += 1
    assert checked >= 6, f"Zu wenige Workflow-Referenzen gefunden: {checked}"


def test_cron_expressions_are_in_the_right_overview_row() -> None:
    rows = _overview_rows()
    checked = 0
    for filename in ac.workflow_files():
        workflow = ac.workflow(filename)
        name = workflow.title.removeprefix("StepSales – ")
        assert name in rows, f"{filename}: Workflow fehlt in der Übersicht ({workflow.title})"
        trigger_cell = rows[name][2]
        for trigger in workflow.triggers:
            if not trigger.cron:
                continue
            checked += 1
            assert f"Cron `{trigger.cron}`" in trigger_cell, (
                f"{filename}: Cron `{trigger.cron}` fehlt in der Auslöser-Zelle von „{name}“"
            )
    assert checked >= 12, f"Zu wenige Cron-Ausdrücke geprüft: {checked}"


def agent_tools() -> set[str]:
    code = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "agent/src/stepsales_agent").glob("*.py")
        if path.name != "web_test.py"
    )
    tools = set(re.findall(r"@function_tool\b[^\n]*\n\s+async def (\w+)", code))
    tools |= set(re.findall(r'function_tool\(\w+, name="(\w+)"', code))
    tools |= set(re.findall(r'\.call\(\s*"(\w+)"', code))
    return tools


def test_every_agent_tool_is_in_the_plan() -> None:
    tools = agent_tools()
    assert {"create_offer", "lookup_caller", "update_hormones", "report_error"} <= tools
    plan = (ROOT / "docs/PLAN.md").read_text(encoding="utf-8")
    section = plan.split("\n### Agent-Tools", 1)[1].split("\n### ", 1)[0]
    names = "\n".join(ln.split("|")[1] for ln in section.splitlines() if ln.startswith("| "))
    assert sorted(tool for tool in tools if f"`{tool}`" not in names) == []
