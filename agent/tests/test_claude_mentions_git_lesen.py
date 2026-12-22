"""Der Analyse-Job von ``@claude`` darf Git nur lesen: kein Commit, kein Push."""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "claude-mentions.yml"


def test_analysis_job_can_only_read_git() -> None:
    # Der Analyse-Job steht als erster in der Datei; re.search nimmt den ersten Treffer.
    job = WORKFLOW.read_text(encoding="utf-8").split("\n  claude:\n")[1]

    def rules(flag: str) -> list[str]:
        match = re.search(rf'--{flag} "([^"]*)"', job)
        assert match, flag
        return match.group(1).split(",")

    # Die Action erlaubt ihre Skripte für diese vier Befehle selbst und sperrt sie nur mit genau
    # diesen Regeln (wrapperDenyRules in claude-code-action).
    git_writes = {f"Bash(git {command}:*)" for command in ("add", "commit", "push", "rm")}
    assert git_writes | {"Edit", "Write", "NotebookEdit", "PowerShell", "Read(./.git/**)"} <= set(
        rules("disallowedTools")
    )
    # „git show:*“ oder „git log:*“ ließe --output=<datei> zu, also Schreiben.
    assert rules("allowedTools") == ["Bash(git merge-tree --write-tree origin/main HEAD)"]
