"""„/oc“ unter Issues und eigenen PRs startet OpenCode; Schreibrechte bleiben getrennt (#711)."""

from __future__ import annotations

import json
import os
import subprocess
import textwrap
from pathlib import Path

import pytest

GITHUB = Path(__file__).resolve().parents[2] / ".github"
TEXT = (GITHUB / "workflows" / "opencode.yml").read_text(encoding="utf-8")
GUARD, REST = TEXT.split("\n  pruefen:\n")[1].split("\n  arbeiten:\n")
WORK, PUBLISH = REST.split("\n  veroeffentlichen:\n")
CONFIG = json.loads((GITHUB / "opencode.json").read_text(encoding="utf-8"))
CONDITION = GUARD.split("    runs-on:")[0]
FAKE_GH = """#!/usr/bin/env bash
# Antwort je Pfad aus einer Datei, --jq wie beim echten gh
[ "$1" = api ] || exit 2
shift
jq_filter=.
while [ $# -gt 0 ]; do
  case "$1" in
    --jq) jq_filter=$2; shift ;;
    --paginate) ;;
    *) path=$1 ;;
  esac
  shift
done
case "$path" in
  */comments) file=comments ;;
  */pulls*) file=pulls ;;
  */runs*) file=runs ;;
  */issues/7) file=issue ;;
  *) exit 2 ;;
esac
jq -r "$jq_filter" "$FAKE/$file"
"""


def test_new_owner_issues_and_oc_comments_start_a_run() -> None:
    assert "issues:\n    types: [opened, unlabeled]" in TEXT
    assert "needs: pruefen\n    if: needs.pruefen.outputs.start == 'true'\n" in WORK
    assert "issue_comment:\n    types: [created]" in TEXT
    for part in (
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
        "(startsWith(github.event.comment.body, '/oc ') || github.event.comment.body == '/oc' ||",
        "startsWith(github.event.comment.body, '/ocb ') || github.event.comment.body == '/ocb' ||",
        "startsWith(github.event.comment.body, '/oce ') || github.event.comment.body == '/oce' ||",
        "startsWith(github.event.comment.body, 'bestätige Empfehlung') ||",
        "startsWith(github.event.comment.body, 'Bestätige Empfehlung')) &&",
        # PR-Kommentare nur bei eigenen PRs des Owners, nicht bei fremden PRs.
        "(!github.event.issue.pull_request ||",
        "github.event.issue.user.login == github.actor &&",
        "github.event.issue.author_association == 'OWNER')))",
    ):
        assert part in CONDITION
    assert "!github.event.issue.pull_request &&" not in CONDITION
    assert CONDITION.count("||") == 11
    assert CONDITION.count("github.actor == 'dsactivi-2' &&") == 2
    assert """'["github-actions[bot]","dsactivi-2"]'), github.actor)""" in CONDITION


OWNER = "dsactivi-2"
BOT = ("github-actions[bot]", "fertig [Lauf ansehen](https://x)")


@pytest.mark.parametrize(
    ("change", "starts"),
    [
        ({}, True),
        ({"labels": ["Backlog 3", "Jetzt dran"]}, False),
        ({"labels": ["Jetzt dran"]}, True),
        ({"state": "closed"}, False),
        ({"author": "fremd"}, False),
        ({"comments": [BOT]}, False),
        ({"comments": [(OWNER, BOT[1])]}, True),
        ({"comments": [(OWNER, "/oc"), BOT]}, False),
        # Fragen zählen nicht als Lauf, ein Lauf nach einer Frage schon
        ({"comments": [(OWNER, "/oc ask"), BOT, (OWNER, "/ocb pitaj warum?"), BOT]}, True),
        ({"comments": [(OWNER, "/oc ask"), BOT, BOT]}, False),
        ({"comments": [(OWNER, "/oc ask"), BOT, (OWNER, "/oc bestätige"), BOT]}, False),
        ({"branch": "opencode/7-123"}, False),
        ({"branch": "feat/7-kurz"}, False),
        ({"branch": "feat/77-kurz"}, True),
        ({"branch": "docs/stand-2026-7-1"}, True),
        ({"run": (1, "in_progress", "OpenCode #7: x")}, False),
        ({"run": (1, "completed", "OpenCode #7: x")}, True),
        ({"run": (1, "in_progress", "OpenCode #77: x")}, True),
        ({"run": (100, "in_progress", "OpenCode #7: x")}, True),
        # /oc ist ein ausdrücklicher Auftrag und gilt auch im Backlog
        ({"event": "issue_comment", "labels": ["Backlog 3"]}, True),
    ],
)
def test_issue_starts_once_and_only_without_a_backlog_label(
    tmp_path: Path, change: dict, starts: bool
) -> None:
    run_id, status, title = change.get("run", (1, "completed", "x"))
    answers = {
        "issue": {
            "state": change.get("state", "open"),
            "user": {"login": change.get("author", "dsactivi-2")},
            "labels": [{"name": name} for name in change.get("labels", [])],
        },
        "comments": [
            {"user": {"login": user}, "body": body} for user, body in change.get("comments", [])
        ],
        "pulls": [{"number": 1, "head": {"ref": change.get("branch", "main")}}],
        "runs": {"workflow_runs": [{"id": run_id, "status": status, "display_title": title}]},
    }
    for name, answer in answers.items():
        (tmp_path / name).write_text(json.dumps(answer), encoding="utf-8")
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    output = tmp_path / "output"
    output.touch()
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "FAKE": str(tmp_path),
        "GH_REPO": "dsactivi-2/StepSales_v2",
        "GITHUB_OUTPUT": str(output),
        "NR": "7",
        "EREIGNIS": change.get("event", "issues"),
        "LAUF_ID": "100",
    }
    script = textwrap.dedent(GUARD.split("run: |\n")[1].split("\n  # Hier läuft")[0])
    subprocess.run(["bash", "-c", script], env=env, check=True)  # noqa: S603, S607
    assert (output.read_text(encoding="utf-8") == "start=true\n") is starts


def test_the_model_never_runs_next_to_write_access() -> None:
    assert ": write" not in GUARD and "secrets." not in GUARD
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
        "Bei einem neuen Issue oder /oc öffnet der Workflow automatisch den Pull Request",
    ):
        assert part in WORK


def test_agent_never_merges() -> None:
    assert "Kein Merge und kein Auto-Merge: Mergen entscheidet ausschließlich der Owner." in WORK
    assert "gh pr merge" not in TEXT
    assert "/merge" not in TEXT


def test_every_run_with_changes_gets_a_pull_request() -> None:
    assert "pull-requests: write" in PUBLISH
    assert (
        'gh pr create --base main --head "$BRANCH" --title "OpenCode: Umsetzung zu #$NR"' in PUBLISH
    )
    assert "compare/main...$BRANCH?quick_pull=1" not in PUBLISH
    # Scheitert der PR, bleibt der Kommentar lesbar und der Job wird trotzdem rot.
    assert 'fuss="PR konnte nicht erstellt werden · $fuss"' in PUBLISH
    assert 'fuss="[Pull Request]($pr_url) · $fuss"' in PUBLISH
    assert "pr_fehler=1" in PUBLISH and 'exit "$pr_fehler"' in PUBLISH


def test_oc_comments_on_owner_prs_work_on_the_pr_branch() -> None:
    for part in (
        "if: github.event_name == 'issue_comment' && github.event.issue.pull_request",
        'gh api "repos/$GH_REPO/pulls/$NR"',
        "OpenCode arbeitet nur auf PR-Branches im selben Repo, nicht auf Fork-Branches.",
        "ref: ${{ steps.pr.outputs.head_sha || github.sha }}",
        "fetch-depth: 0",
        "git merge --no-commit --no-ff origin/main",
        "git diff --name-only --diff-filter=U",
        # Erst stagen, dann die bearbeiteten Konfliktdateien auf Marker prüfen.
        'konflikt_dateien="$(git diff --name-only --diff-filter=U || true)"',
        "if ! git add --all; then code=1; fi",
        "grep -nE '^(<<<<<<<|=======|>>>>>>>)' -- \"$datei\"",
        "Es sind noch ungelöste Merge-Konflikte offen:",
        'git push --quiet origin "HEAD:refs/heads/$HEAD_REF"',
        'gh pr comment "$NR" --body-file "$RUNNER_TEMP/kommentar.md"',
        # Die Konfiguration mit den gesperrten Werkzeugen kommt aus main, nicht aus dem PR-Branch.
        'git show origin/main:.github/opencode.json > "$RUNNER_TEMP/opencode.json"',
        "OPENCODE_CONFIG: ${{ runner.temp }}/opencode.json",
    ):
        assert part in TEXT
    assert "ref: ${{ needs.arbeiten.outputs.head_sha }}" in PUBLISH
    aktualisiert = (
        'fuss="[Pull Request #$NR](https://github.com/$GH_REPO/pull/$NR) aktualisiert · $fuss"'
    )
    assert aktualisiert in PUBLISH


def test_pr_order_mentions_conflict_markers_and_no_new_pr() -> None:
    for part in (
        "Du arbeitest auf dem Branch eines bestehenden Pull Requests von dsactivi-2.",
        "Löse alle Konflikte auf, entferne die Marker",
        "Kein Commit, kein Push, kein neuer PR durch dich:",
        "Der Workflow committet deine Änderungen und pusht sie auf den bestehenden PR-Branch.",
        "Deine letzte Nachricht wird als Kommentar unter dem Pull Request gepostet.",
        "REGELN_PR",
    ):
        assert part in WORK


def test_ask_and_pitaj_are_read_only_modes() -> None:
    for part in (
        'if [[ "$KOMMENTAR" =~ ^/ocb([[:space:]]|$) ]]; then',
        'elif [[ "$KOMMENTAR" =~ ^/oce([[:space:]]|$) ]]; then',
        'elif [[ "$KOMMENTAR" =~ ^/oc([[:space:]]|$) ]]; then',
        'if [[ "$rest" =~ ^[[:space:]]+ask([[:space:]]|$) ]]; then',
        'elif [[ "$rest" =~ ^[[:space:]]+pitaj([[:space:]]|$) ]]; then',
        'modus="ask"',
        'modus="pitaj"',
        'echo "modus=$modus" >> "$GITHUB_OUTPUT"',
        'echo "sprache=$sprache" >> "$GITHUB_OUTPUT"',
        "steps.modus.outputs.modus != 'ask'",
        "steps.modus.outputs.modus != 'pitaj'",
        'if [ "$MODUS" = "normal" ] || [ "$MODUS" = "confirm" ]; then',
        '"$MODUS" != "normal" ] && [ "$MODUS" != "confirm" ]',
        "modus: ${{ steps.modus.outputs.modus }}",
        "sprache: ${{ steps.modus.outputs.sprache }}",
        "Du bist im Modus /oc ask: Du antwortest nur und änderst nichts.",
        "Antworte auf Deutsch in einfachen Worten",
        "1. Das Problem in 1–2 einfachen Sätzen.",
        "Konkrete nächste Schritte; markiere klar, was der Owner selbst freigeben",
        "Ti si u modusu /oc pitaj: samo odgovaraš i ništa ne mijenjaš.",
        "Odgovori isključivo na bosanskom jeziku (latinica)",
        "1. Problem u 1–2 jednostavne rečenice.",
        "Konkretni sljedeći koraci; jasno označi šta vlasnik mora sam odobriti",
        "REGELN_ASK",
        "REGELN_PITAJ",
    ):
        assert part in TEXT


def test_language_commands_english_bosnian_german() -> None:
    for part in (
        'sprache="bs"',
        'sprache="en"',
        'sprache="de"',
        'if [ "$MODUS" = "pitaj" ] || { [ "$MODUS" = "ask" ] && [ "$SPRACHE" = "bs" ]; }; then',
        'elif [ "$MODUS" = "ask" ] && [ "$SPRACHE" = "en" ]; then',
        "You are in /oc ask mode with English as the response language:",
        "Answer in simple English without unnecessary jargon.",
        "1. The problem in 1–2 simple sentences.",
        "Concrete next steps; clearly mark what the owner must approve, activate or deploy",
        'if [ "$MODUS" = "normal" ] || [ "$MODUS" = "confirm" ]; then',
        'if [ "$SPRACHE" = "bs" ]; then',
        "Antworte vollständig auf Bosnisch (latinica)",
        'elif [ "$SPRACHE" = "en" ]; then',
        "Answer entirely in English",
        "The rule above about reporting in German does not apply",
        "REGELN_ASK_EN",
        "startsWith(github.event.comment.body, '/ocb opus')",
        "startsWith(github.event.comment.body, '/oce opus')",
    ):
        assert part in TEXT


def test_confirmed_recommendation_runs_as_write_mode() -> None:
    for part in (
        "startsWith(github.event.comment.body, 'bestätige Empfehlung')",
        "startsWith(github.event.comment.body, 'Bestätige Empfehlung')",
        "^(bestätige|Bestätige)[[:space:]]+Empfehlung",
        "[[:space:]]+(bestätige|bestaetige|potvrdi|confirm)",
        'modus="confirm"',
        'if [ "$MODUS" = "confirm" ]; then',
        "Bestätigung: Der Owner hat die zuletzt gegebene Empfehlung aus einer",
        "/oc-ask-Antwort bestätigt.",
        "Lies die letzte Bot-Antwort unten und setze genau die dort empfohlene Lösung um",
        "Setze im Repo um, was für den Auftrag technisch nötig ist.",
        'select(.user.login == "github-actions[bot]")',
        "| .[-3:][]",
        "mit `/oc bestätige` antworten",
        "odgovori sa `/ocb potvrdi`",
        "reply with `/oce confirm`",
    ):
        assert part in TEXT


def test_normal_mode_lists_what_only_the_owner_can_do() -> None:
    assert WORK.count("Setze im Repo um, was für den Auftrag technisch nötig ist.") == 2
    assert WORK.count("Was du noch tun musst") == 3


def test_shell_and_own_rules_are_locked() -> None:
    rules = CONFIG["permission"]
    # Die letzte passende Regel gilt, das Verbot steht deshalb vorn.
    assert next(iter(rules.items())) == ("*", "deny")
    assert next(iter(rules["bash"].items())) == ("*", "deny")
    assert all("*" not in command for command in list(rules["bash"])[1:])
    assert rules["edit"][".github/**"] == rules["edit"][".claude/**"] == "deny"
    assert "webfetch" not in rules
