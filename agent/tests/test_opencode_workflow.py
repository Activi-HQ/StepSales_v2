"""Neue Owner-Issues und „/oc“ starten OpenCode; Schreibrechte bleiben getrennt (#711)."""

from __future__ import annotations

import json
from pathlib import Path

GITHUB = Path(__file__).resolve().parents[2] / ".github"
TEXT = (GITHUB / "workflows" / "opencode.yml").read_text(encoding="utf-8")
WORK, PUBLISH = TEXT.split("\n  arbeiten:\n")[1].split("\n  veroeffentlichen:\n")
CONFIG = json.loads((GITHUB / "opencode.json").read_text(encoding="utf-8"))
CONDITION = WORK.split("    runs-on:")[0]


def test_new_owner_issues_and_oc_comments_start_a_run() -> None:
    assert "issues:\n    types: [opened]" in TEXT
    assert "issue_comment:\n    types: [created]" in TEXT
    for part in (
        "!github.event.issue.pull_request &&",
        "github.actor == 'dsactivi-2' &&",
        "github.triggering_actor == github.actor &&",
        "github.event_name == 'issues' &&",
        "github.event.issue.user.login == github.actor &&",
        "github.event.issue.user.type == 'User' &&",
        "github.event.issue.author_association == 'OWNER'",
        "github.event_name == 'issue_comment' &&",
        "github.event.comment.user.login == github.actor &&",
        "github.event.comment.user.type == 'User' &&",
        "github.event.comment.author_association == 'OWNER' &&",
        "(startsWith(github.event.comment.body, '/oc ') || github.event.comment.body == '/oc') &&",
    ):
        assert part in CONDITION
    assert CONDITION.count("||") == 2


def test_the_model_never_runs_next_to_write_access() -> None:
    assert "contents: write" not in WORK and "issues: write" not in WORK
    assert "pull-requests: write" not in WORK
    assert "persist-credentials: false" in WORK
    assert "OPENROUTER_API_KEY" not in PUBLISH and "OPEN_ROUTER_API_KEY" not in PUBLISH
    assert "opencode run" not in PUBLISH
    # Fremde Kommentare und fremde Issues sind im öffentlichen Repo kein Auftrag.
    assert 'select(.user.login == "dsactivi-2")' in WORK


def test_openrouter_receives_the_repo_secret() -> None:
    assert "ANTHROPIC_API_KEY" not in TEXT
    assert "OPENROUTER_API_KEY: ${{ secrets.OPEN_ROUTER_API_KEY }}" in WORK
    assert '--model "openrouter/$MODELL" --variant high' in WORK
    assert "'anthropic/claude-opus-5.6'" in WORK and "'deepseek/deepseek-v4.1-flash-1214'" in WORK
    assert "'anthropic/claude-sonnet-5.6'" not in WORK
    assert CONFIG["enabled_providers"] == ["openrouter"]
    assert CONFIG["small_model"] == "openrouter/deepseek/deepseek-v4.1-flash-1214"
    assert set(CONFIG["provider"]["openrouter"]["models"]) == {
        "deepseek/deepseek-v4.1-flash-1214",
        "anthropic/claude-opus-5.6",
    }


def test_agent_gets_a_clear_order_and_leaves_the_pr_to_the_workflow() -> None:
    for part in (
        "setze nur den Umfang dieses Issues um",
        "Ziel ist ein fertiger, prüfbarer PR",
        "Technische Entscheidungen im Rahmen von AGENTS.md triffst du selbst",
        "Arbeite in dieser Reihenfolge:",
        "1. Issue und Owner-Kommentare lesen",
        "4. Mit den erlaubten Befehlen prüfen",
        "5. Auf Deutsch berichten",
        "Bei einer Rückfrage beginne die letzte Nachricht mit @dsactivi-2",
        "Kein Commit, kein Push, kein PR durch dich:",
        "Bei einem neuen Issue öffnet der Workflow automatisch den Pull Request",
    ):
        assert part in WORK


def test_agent_never_merges() -> None:
    assert "Kein Merge und kein Auto-Merge: Mergen entscheidet ausschließlich der Owner." in WORK
    assert "gh pr merge" not in TEXT
    assert "/merge" not in TEXT


def test_new_issue_gets_a_pull_request_comment_gets_the_link() -> None:
    assert "pull-requests: write" in PUBLISH
    assert 'if [ "$EREIGNIS" = "issues" ]; then' in PUBLISH
    assert (
        'gh pr create --base main --head "$BRANCH" --title "OpenCode: Umsetzung zu #$NR"' in PUBLISH
    )
    assert "compare/main...$BRANCH?quick_pull=1" in PUBLISH
    # Scheitert der PR, bleibt der Kommentar lesbar und der Job wird trotzdem rot.
    assert 'fuss="PR konnte nicht erstellt werden · $fuss"' in PUBLISH
    assert 'fuss="[Pull Request]($pr_url) · $fuss"' in PUBLISH
    assert "pr_fehler=1" in PUBLISH and 'exit "$pr_fehler"' in PUBLISH


def test_shell_and_own_rules_are_locked() -> None:
    rules = CONFIG["permission"]
    # Die letzte passende Regel gilt, das Verbot steht deshalb vorn.
    assert next(iter(rules.items())) == ("*", "deny")
    assert next(iter(rules["bash"].items())) == ("*", "deny")
    assert all("*" not in command for command in list(rules["bash"])[1:])
    assert rules["edit"][".github/**"] == rules["edit"][".claude/**"] == "deny"
    assert "webfetch" not in rules
