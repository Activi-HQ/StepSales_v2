"""Der Claude-Workflow startet nur für den Owner; das Repo ist öffentlich."""

from __future__ import annotations

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "claude-mentions.yml"


def test_every_job_is_limited_to_the_owner_and_reads_only() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    jobs = text.split("    if: >-\n")[1:]
    assert len(jobs) == 2 == text.count("anthropics/claude-code-action@")
    for job in jobs:
        condition = job.split("    runs-on:")[0]
        assert "||" not in condition
        assert "github.actor == 'dsactivi-2' &&" in condition
        assert "github.event.comment.user.login == github.actor &&" in condition
        assert "github.event.comment.author_association == 'OWNER' &&" in condition
        assert "contents: read" in job
        assert "contents: write" not in job
    # genau ein Job je Kommentar; die Action selbst prüft dasselbe Wort
    assert "startsWith(github.event.comment.body, '@claude ')" in jobs[0]
    assert "startsWith(github.event.comment.body, '/udri mujo ')" in jobs[1]
    assert "trigger_phrase: '/udri mujo'" in jobs[1]
