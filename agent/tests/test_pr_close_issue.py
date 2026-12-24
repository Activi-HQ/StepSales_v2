"""Gemergter PR schließt die per Closes/Fixes/Resolves verknüpften Issues."""

from __future__ import annotations

import os
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-close-issue.yml"
FAKE_GH = """#!/usr/bin/env bash
set -euo pipefail
if [ "$1" = issue ] && [ "$2" = view ]; then
  cat "$FAKE/state-$3" 2>/dev/null || echo OPEN
elif [ "$1" = issue ] && [ "$2" = close ]; then
  echo "close $3 ${*:4}" >> "$FAKE/log"
  [ ! -f "$FAKE/fail-$3" ]
else
  echo "unerwartet: $*" >&2
  exit 2
fi
"""


def test_workflow_laeuft_nur_bei_gemergtem_pr_und_darf_issues_schreiben() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "pull_request:\n    types: [closed]" in text
    assert "    if: github.event.pull_request.merged\n" in text
    assert "permissions: {}\n" in text
    assert "issues: write" in text
    assert "contents: write" not in text and "pull-requests: write" not in text


@pytest.mark.parametrize(
    ("body", "states", "fail", "closed", "returncode"),
    [
        ("Closes #7", {}, [], ["7"], 0),
        ("Fixes #5, resolves #6\nCloses: #7", {}, [], ["5", "6", "7"], 0),
        ("Siehe #7 und #8", {}, [], [], 0),
        ("Closes #9", {"9": "CLOSED"}, [], [], 0),
        ("Closes #13\nFixes #14", {}, ["13"], ["13", "14"], 1),
    ],
)
def test_verknuepfte_issues_werden_geschlossen(
    tmp_path: Path,
    body: str,
    states: dict[str, str],
    fail: list[str],
    closed: list[str],
    returncode: int,
) -> None:
    script = textwrap.dedent(WORKFLOW.read_text(encoding="utf-8").split("run: |\n")[1])
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    for nr, state in states.items():
        (tmp_path / f"state-{nr}").write_text(state + "\n", encoding="utf-8")
    for nr in fail:
        (tmp_path / f"fail-{nr}").write_text("", encoding="utf-8")
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "FAKE": str(tmp_path),
        "GH_REPO": "dsactivi-2/StepSales_v2",
        "PR_NR": "42",
        "PR_BODY": body,
    }
    result = subprocess.run(["bash", "-c", script], env=env, check=False)  # noqa: S603, S607
    assert result.returncode == returncode
    log = tmp_path / "log"
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    assert [line.split()[1] for line in lines] == closed
    assert all("weil PR #42 gemergt wurde" in line for line in lines)
