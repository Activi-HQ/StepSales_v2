"""Backlog-Stufen: das Skript aus dem Workflow läuft hier gegen ein nachgestelltes ``gh``."""

from __future__ import annotations

import os
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "backlog-stufen.yml"
FAKE_GH = """#!/usr/bin/env bash
if [ "$2" = list ]; then
  while [ "$1" != --label ]; do shift; done
  cat "$FAKE/$2" 2>/dev/null || true
elif [ "$3" = 13 ]; then
  exit 1
elif [ "$2 $5" = "run issue=15" ]; then
  exit 1
else
  echo "$2 $3 ${*:4}" >> "$FAKE/log"
fi
"""


def run_script(tmp_path: Path, open_issues: dict[str, str]) -> tuple[int, list[str]]:
    script = textwrap.dedent(WORKFLOW.read_text(encoding="utf-8").split("run: |\n")[1])
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    for label, numbers in open_issues.items():
        (tmp_path / label).write_text(numbers + "\n", encoding="utf-8")
    env = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "FAKE": str(tmp_path)}
    result = subprocess.run(["bash", "-c", script], env=env, check=False)  # noqa: S603, S607
    log = tmp_path / "log"
    return result.returncode, log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def test_issue_returns_to_its_stage_when_opencode_cannot_be_started(tmp_path: Path) -> None:
    code, lines = run_script(tmp_path, {"Backlog 2": "15\n16"})
    assert code == 1
    assert [line for line in lines if " 15 " in line] == [
        "edit 15 --add-label Jetzt dran --remove-label Backlog 2",
        "edit 15 --add-label Backlog 2 --remove-label Jetzt dran",
    ]
    assert "run opencode.yml --field issue=16" in lines


@pytest.mark.parametrize(
    ("open_issues", "edited"),
    [
        ({"Jetzt dran": "5", "Backlog 1": "6"}, []),
        ({"Backlog 2": "7\n8", "Backlog 3": "9"}, [("7", 2), ("8", 2)]),
        ({}, []),
        ({"Backlog 12": "9"}, [("9", 12)]),
        # 13 scheitert: der Rest der Stufe rückt trotzdem nach, der Lauf meldet den Fehler
        ({"Backlog 1": "13\n14"}, [("14", 1)]),
    ],
)
def test_next_stage_moves_up_only_when_the_current_one_is_done(
    tmp_path: Path, open_issues: dict[str, str], edited: list[tuple[str, int]]
) -> None:
    code, lines = run_script(tmp_path, open_issues)
    assert code == int("13" in "".join(open_issues.values()))
    assert [line for line in lines if line.startswith("edit")] == [
        f"edit {nr} --add-label Jetzt dran --remove-label Backlog {stage}" for nr, stage in edited
    ]
    assert len([line for line in lines if line.startswith("comment")]) == len(edited)
    # Label-Änderungen mit GITHUB_TOKEN starten nichts, deshalb der direkte Aufruf je Issue
    assert [line for line in lines if line.startswith("run")] == [
        f"run opencode.yml --field issue={nr}" for nr, _ in edited
    ]
