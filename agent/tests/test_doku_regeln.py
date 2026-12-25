"""Tests für die Pflicht-Folgestellen-Regeln im PR-Diff (#793)."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import doku_regeln
import pytest

ROOT = Path(__file__).resolve().parents[2]


def _example(pattern: str) -> str:
    return pattern.replace("**", "probe").replace("*", "probe")


def _findings(result: doku_regeln.Result, rule_id: str) -> list[doku_regeln.Finding]:
    return [f for f in (*result.errors, *result.warnings) if f.rule.id == rule_id]


@pytest.mark.parametrize("rule", doku_regeln.RULES, ids=lambda rule: rule.id)
def test_rule_is_fulfilled(rule: doku_regeln.Rule) -> None:
    changed = [_example(rule.when[0])]
    changed += [_example(group[0]) for group in rule.needs]
    result = doku_regeln.check(changed)
    assert _findings(result, rule.id) == []


@pytest.mark.parametrize("rule", doku_regeln.RULES, ids=lambda rule: rule.id)
def test_rule_is_missing(rule: doku_regeln.Rule) -> None:
    source = _example(rule.when[0])
    result = doku_regeln.check([source])
    findings = _findings(result, rule.id)
    assert len(findings) == 1
    finding = findings[0]
    assert finding.source == source
    assert finding.rule.severity in (doku_regeln.ERROR, doku_regeln.WARNING)
    text = finding.render()
    assert rule.id in text
    assert rule.title in text
    assert source in text
    assert "fehlt:" in text
    assert rule.hint in text
    if rule.severity == doku_regeln.ERROR:
        assert finding in result.errors
        assert not result.ok
    else:
        assert finding in result.warnings
        assert result.ok


def test_rule_ids_are_unique_and_severity_is_valid() -> None:
    ids = [rule.id for rule in doku_regeln.RULES]
    assert len(ids) == len(set(ids))
    assert {rule.severity for rule in doku_regeln.RULES} <= {
        doku_regeln.ERROR,
        doku_regeln.WARNING,
    }
    assert any(rule.severity == doku_regeln.ERROR for rule in doku_regeln.RULES)
    assert any(rule.severity == doku_regeln.WARNING for rule in doku_regeln.RULES)


def test_warning_does_not_fail() -> None:
    result = doku_regeln.check(["n8n/workflows/src/probe.ts"])
    assert result.ok
    assert not result.errors
    assert [finding.rule.id for finding in result.warnings] == ["n8n-workflow-doku"]


def test_exception_with_reason_in_pr_body_passes() -> None:
    body = (
        "## Was\n\n"
        "Doku-Ausnahme: prompt-changelog – Tippfehler in einem Kommentar, "
        "kein Prompttext geändert.\n"
    )
    result = doku_regeln.check(["agent/src/stepsales_agent/prompts.py"], body)
    assert result.ok
    assert result.errors == ()
    assert result.accepted_exceptions == (
        "prompt-changelog für agent/src/stepsales_agent/prompts.py: "
        "Tippfehler in einem Kommentar, kein Prompttext geändert.",
    )
    assert "Ausnahme anerkannt: prompt-changelog" in doku_regeln.render(result)


@pytest.mark.parametrize(
    "body",
    [
        "",
        "Doku-Ausnahme: prompt-changelog – ok\n",
        "Doku-Ausnahme: prompt-changelog\n",
        "Doku-Ausnahme: prompt-changelog – \n",
        "Doku-Ausnahme: andere-regel – ein ausreichend langer, sichtbarer Grund\n",
    ],
)
def test_invalid_or_unknown_exception_does_not_suppress_error(body: str) -> None:
    result = doku_regeln.check(["agent/src/stepsales_agent/prompts.py"], body)
    assert not result.ok
    assert [finding.rule.id for finding in result.errors] == ["prompt-changelog"]
    assert result.accepted_exceptions == ()


def test_unknown_exception_and_missing_reason_are_reported() -> None:
    body = (
        "Doku-Ausnahme: gibt-es-nicht – ein ausreichend langer, sichtbarer Grund\n"
        "Doku-Ausnahme: prompt-changelog – kurz\n"
    )
    result = doku_regeln.check(["agent/src/stepsales_agent/prompts.py"], body)
    rendered = doku_regeln.render(result)
    assert "unbekannte Regel ignoriert: gibt-es-nicht" in rendered
    assert "ohne Begründung zählt nicht: prompt-changelog" in rendered


def test_visible_exception_applies_to_warning_too() -> None:
    body = "Doku-Ausnahme: n8n-workflow-doku – reine Umbenennung einer lokalen Variable.\n"
    result = doku_regeln.check(["n8n/workflows/src/probe.ts"], body)
    assert result.ok
    assert result.warnings == ()
    assert "Ausnahme anerkannt: n8n-workflow-doku" in doku_regeln.render(result)


@pytest.mark.parametrize("prefix", ["- ", "* ", "+ ", "> ", "  - "])
def test_exception_in_markdown_bullet_or_quote_is_accepted(prefix: str) -> None:
    body = f"{prefix}Doku-Ausnahme: prompt-changelog – Tippfehler im Kommentar, kein Prompttext.\n"
    result = doku_regeln.check(["agent/src/stepsales_agent/prompts.py"], body)
    assert result.ok
    assert "prompt-changelog" in result.accepted_exceptions[0]


def test_deleted_skill_triggers_plugin_rule(tmp_path: Path) -> None:
    """Ein gelöschter Skill muss die Plugin-Regel auslösen (Graphify-Befund zu PR #799)."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        process = subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
        )
        return process.stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    skill = repo / ".claude/skills/probe/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: probe\n---\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    git("rm", "-q", str(skill.relative_to(repo)))
    git("commit", "-q", "-m", "skill entfernt")
    head = git("rev-parse", "HEAD")

    changed = doku_regeln.git_changed_files(base, head, repo)
    assert ".claude/skills/probe/SKILL.md" in changed
    result = doku_regeln.check(changed)
    assert not result.ok
    assert any(finding.rule.id == "plugin-paket" for finding in result.errors)


def test_git_diff_cli_red_without_and_green_with_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Simulierter Test-PR: fehlende Folgestelle macht rot, Begründung im PR-Text grün."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        process = subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
        )
        return process.stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    prompt = repo / "agent/src/stepsales_agent/prompts.py"
    prompt.parent.mkdir(parents=True)
    prompt.write_text("TEXT = 'alt'\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    prompt.write_text("TEXT = 'neu'\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "prompt changed")
    head = git("rev-parse", "HEAD")

    monkeypatch.delenv("PR_BODY", raising=False)
    code = doku_regeln.main(["--base", base, "--head", head, "--repo", str(repo)])
    out = capsys.readouterr().out
    assert code == 1
    assert "FEHLER [prompt-changelog]" in out
    assert "agent/src/stepsales_agent/prompts.py" in out
    assert "docs/testing/CHANGELOG.md" in out

    monkeypatch.setenv(
        "PR_BODY",
        "Doku-Ausnahme: prompt-changelog – reine Umformulierung, kein Prompttext geändert.\n",
    )
    code = doku_regeln.main(["--base", base, "--head", head, "--repo", str(repo)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Ausnahme anerkannt: prompt-changelog" in out
    assert "Doku-Prüfung GRÜN" in out


def test_every_rule_is_documented() -> None:
    doc = (ROOT / "docs/runbooks/doku-pruefung.md").read_text(encoding="utf-8")
    for rule in doku_regeln.RULES:
        assert f"`{rule.id}`" in doc


def test_required_check_names_are_unchanged() -> None:
    security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    line = next(line for line in security.splitlines() if line.startswith("| Pflichtprüfungen |"))
    names = set(re.findall(r"`([^`]+)`", line))
    assert names == {
        "Secret-Scan (gitleaks)",
        "Abhängigkeiten (pip-audit, npm audit)",
        "Code-Prüfung (ruff, Regelgruppe S)",
        "Tests und ruff (agent, n8n-Code-Nodes)",
    }
    workflows = "\n".join(
        path.read_text(encoding="utf-8") for path in (ROOT / ".github/workflows").glob("*.yml")
    )
    for name in names:
        assert f"name: {name}" in workflows


def test_exception_in_html_comment_is_invisible_and_does_not_count() -> None:
    line = "Doku-Ausnahme: prompt-changelog – nur ein Kommentar im Code geändert"
    assert doku_regeln.parse_exceptions(line)[0]
    for hidden in (f"<!--\n{line}\n-->", f"<!-- offen\n{line}"):
        assert doku_regeln.parse_exceptions(hidden) == ({}, [])


def test_ci_step_runs_for_opencode_and_reads_the_current_pr_text() -> None:
    """opencode.yml startet die CI per workflow_dispatch; dort darf der Schritt nicht fehlen."""
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "  workflow_dispatch:" in ci
    step = ci.split("- name: Doku-Folgestellen prüfen\n", 1)[1].split("\n      - ", 1)[0]
    assert "if: github.event_name != 'push'\n" in step
    assert "base.sha || 'origin/main'" in step
    assert "gh api" in step
    assert "github.event.pull_request.body" not in ci
