"""„/oc“ startet nur für den Owner; Modell und Schreibrechte liegen in getrennten Jobs (#711)."""

from __future__ import annotations

import json
from pathlib import Path

GITHUB = Path(__file__).resolve().parents[2] / ".github"
TEXT = (GITHUB / "workflows" / "opencode.yml").read_text(encoding="utf-8")
WORK, PUBLISH = TEXT.split("\n  arbeiten:\n")[1].split("\n  veroeffentlichen:\n")


def test_only_the_owner_starts_a_run() -> None:
    condition = WORK.split("    runs-on:")[0]
    assert "||" not in condition
    for part in (
        "!github.event.issue.pull_request &&",
        "github.actor == 'dsactivi-2' &&",
        "github.event.comment.user.login == github.actor &&",
        "github.event.comment.author_association == 'OWNER' &&",
    ):
        assert part in condition


def test_the_model_never_runs_next_to_write_access() -> None:
    assert "contents: write" not in WORK and "issues: write" not in WORK
    assert "persist-credentials: false" in WORK
    assert "ANTHROPIC_API_KEY" not in PUBLISH and "opencode run" not in PUBLISH
    # Fremde Kommentare sind im öffentlichen Repo kein Auftrag.
    assert 'select(.user.login == "dsactivi-2")' in WORK


def test_shell_and_own_rules_are_locked() -> None:
    rules = json.loads((GITHUB / "opencode.json").read_text(encoding="utf-8"))["permission"]
    # Die letzte passende Regel gilt, das Verbot steht deshalb vorn.
    assert next(iter(rules.items())) == ("*", "deny")
    assert next(iter(rules["bash"].items())) == ("*", "deny")
    assert all("*" not in command for command in list(rules["bash"])[1:])
    assert rules["edit"][".github/**"] == rules["edit"][".claude/**"] == "deny"
    assert "webfetch" not in rules
