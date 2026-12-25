"""Der Claude-Workflow startet nur für den Owner; das Repo ist öffentlich."""

from __future__ import annotations

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "claude-mentions.yml"


def test_the_job_is_limited_to_the_owner_and_cannot_touch_its_own_rules() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    jobs = text.split("    if: >-\n")[1:]
    assert len(jobs) == 1 == text.count("anthropics/claude-code-action@")
    condition = jobs[0].split("    runs-on:")[0]
    assert condition.split()[:2] == ["false", "&&"]  # abgeschaltet; beim Wiedereinschalten löschen
    assert "||" not in condition
    assert "github.actor == 'dsactivi-2' &&" in condition
    assert "github.event.comment.user.login == github.actor &&" in condition
    assert (
        """contains(fromJSON('["OWNER","MEMBER"]'), """
        "github.event.comment.author_association) &&"
    ) in condition
    # ohne Leerzeichen dahinter: „@claude“ allein oder mit Zeilenumbruch zählt auch;
    # „@claudexyz“ sortiert die Action selbst aus
    assert "startsWith(github.event.comment.body, '@claude') &&" in condition
    # Sonnet ist der Standard, Opus nur auf Zuruf; Kommentartext landet nie in den Argumenten
    assert (
        "--model ${{ startsWith(github.event.comment.body, '@claude opus')"
        " && 'claude-opus-5-6' || 'claude-sonnet-5-6' }}"
    ) in jobs[0]
    assert jobs[0].split("claude_args:")[1].count("${{") == 1
    assert "contents: read" in jobs[0]
    assert "contents: write" not in jobs[0]
    denied = jobs[0].split('--disallowedTools "')[1].split('"')[0].split(",")
    for folder in (".github", ".claude"):
        assert {f"Edit(./{folder}/**)", f"Write(./{folder}/**)"} <= set(denied)
