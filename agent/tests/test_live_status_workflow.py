"""Tests für den Live-Status-Workflow (#794): fester Issue-Text, zwei Läufe dasselbe Issue."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/live-status.yml"
SCRIPT = ROOT / "dashboard/scripts/live-status.sh"


def _write_executable(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def _fake_tools(tmp_path: Path, status_text: str) -> tuple[Path, Path, Path]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    state = tmp_path / "issue_number"
    log = tmp_path / "gh.log"
    _write_executable(
        bin_dir / "curl",
        "#!/usr/bin/env bash\n"
        'out=""\nprev=""\n'
        'for arg in "$@"; do\n'
        '  if [ "$prev" = "-o" ]; then out="$arg"; fi\n'
        '  prev="$arg"\n'
        "done\n"
        'printf "%s" "$FAKE_STATUS" > "$out"\n',
    )
    _write_executable(
        bin_dir / "gh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'printf "%s\\n" "$*" >> "$FAKE_GH_LOG"\n'
        'if [ "$1" = "api" ]; then\n'
        '  case "$*" in\n'
        '    *commits/main*) [ -z "${FAKE_MAIN_FAILS:-}" ] || exit 1; echo "abcdef12" ;;\n'
        '    *"issues?state=all"*) [ -z "${FAKE_ISSUES_FAIL:-}" ] || exit 1;'
        ' cat "$FAKE_GH_ISSUES" ;;\n'
        "    *) exit 8 ;;\n"
        "  esac\n"
        "  exit 0\n"
        "fi\n"
        'body=""\nprev=""\n'
        'for arg in "$@"; do\n'
        '  if [ "$prev" = "--body-file" ]; then body="$arg"; fi\n'
        '  prev="$arg"\n'
        "done\n"
        'cp "$body" "$FAKE_GH_STATE.body"\n'
        'if [ "$1 $2" = "issue edit" ]; then\n'
        '  [ "$3" = "$(cat "$FAKE_GH_STATE")" ] || { echo "falsche Issue-Nummer" >&2; exit 9; }\n'
        "  exit 0\n"
        "fi\n"
        'if [ "$1 $2" = "issue create" ]; then\n'
        '  printf "42" > "$FAKE_GH_STATE"\n'
        '  echo "https://github.com/dsactivi-2/StepSales_v2/issues/42"\n'
        "  exit 0\n"
        "fi\n"
        "exit 8\n",
    )
    return bin_dir, state, log


def _issue(number: int, title: str, user: str, labels: tuple[str, ...] = (), **extra) -> dict:
    return {
        "number": number,
        "title": title,
        "state": "open",
        "user": {"login": user},
        "labels": [{"name": name} for name in labels],
        **extra,
    }


ISSUES = [
    _issue(1, "TEST Eins", "dsactivi-2", ("Backlog 1", "prio:p0")),
    _issue(2, "TEST Zwei", "dsactivi-2", ("Backlog 1",)),
    _issue(3, "TEST Drei", "dsactivi-2", ("Backlog 10",)),
    _issue(4, "TEST Vier", "dsactivi-2", ("Backlog 2",)),
    _issue(5, "TEST PR", "dsactivi-2", ("Backlog 1",), pull_request={}),
    _issue(6, "TEST Zu", "dsactivi-2", ("Backlog 1",), state="closed"),
    # Fremdes Issue mit demselben Titel: wird nie überschrieben.
    _issue(7, "Live-Status", "fremd"),
]
GITHUB_TEXT = (
    "\n## GitHub\n- main: abcdef12\n\n## Offene Issues\n"
    "- Backlog 1: 2\n- Backlog 2: 1\n- Backlog 10: 1\n- ohne Backlog: 1\n"
)


def _run_script(
    tmp_path: Path,
    status_text: str,
    state: Path | None = None,
    log: Path | None = None,
    **extra: str,
):
    bin_dir, default_state, default_log = _fake_tools(tmp_path, status_text)
    state = state or default_state
    log = log or default_log
    issues = list(ISSUES)
    if state.exists():
        issues.append(_issue(42, "Live-Status", "github-actions[bot]"))
    # gh api --paginate liefert je Seite ein Array hintereinander.
    pages = tmp_path / "issues.json"
    pages.write_text(json.dumps(issues[:3]) + json.dumps(issues[3:]), encoding="utf-8")
    env = {
        **os.environ,
        **extra,
        "FAKE_GH_ISSUES": str(pages),
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "GH_TOKEN": "test",
        "GH_REPO": "dsactivi-2/StepSales_v2",
        "STATUS_URL": "https://vc.activi.test/api/status",
        "CF_ACCESS_CLIENT_ID": "client.access",
        "CF_ACCESS_CLIENT_SECRET": "secret",
        "FAKE_STATUS": status_text,
        "FAKE_GH_STATE": str(state),
        "FAKE_GH_LOG": str(log),
    }
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False
    )
    return result, state, log


GOOD = "# Live-Status\n\nStand: 2026-12-25T06:00:00.000Z\n"
GOOD2 = "# Live-Status\n\nStand: 2026-12-25T07:00:00.000Z\n"


def test_workflow_hat_knoepfe_zeitplan_und_fester_issue_nummer() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in text
    assert "schedule:" in text
    assert "cron: '0 6 * * *'" in text
    assert "issues: write" in text
    assert "CF_ACCESS_CLIENT_ID" in text and "CF_ACCESS_CLIENT_SECRET" in text
    assert "bash dashboard/scripts/live-status.sh" in text
    assert "issue comment" not in text and "gh pr" not in text
    assert "dashboard/scripts/live-status.sh" in text


def test_zwei_laeufe_aktualisieren_dasselbe_issue(tmp_path: Path) -> None:
    first, state, log = _run_script(tmp_path, GOOD)
    assert first.returncode == 0, first.stderr
    assert "Live-Status-Issue angelegt" in first.stdout
    assert state.read_text(encoding="utf-8") == "42"
    assert log.read_text(encoding="utf-8").count("issue create") == 1
    body = Path(f"{state}.body")
    assert body.read_text(encoding="utf-8") == GOOD + GITHUB_TEXT

    second, state2, log2 = _run_script(tmp_path, GOOD2, state=state, log=log)
    assert second.returncode == 0, second.stderr
    assert "Live-Status-Issue #42 aktualisiert" in second.stdout
    assert state2.read_text(encoding="utf-8") == "42"
    entries = log2.read_text(encoding="utf-8").splitlines()
    assert sum(1 for line in entries if line.startswith("issue create")) == 1
    assert sum(1 for line in entries if line.startswith("issue edit 42 ")) == 1
    assert not any("issue comment" in line for line in entries)
    assert body.read_text(encoding="utf-8") == GOOD2 + GITHUB_TEXT


def test_main_nicht_lesbar_steht_als_nicht_gelesen(tmp_path: Path) -> None:
    result, state, _ = _run_script(tmp_path, GOOD, FAKE_MAIN_FAILS="1")
    assert result.returncode == 0, result.stderr
    assert "- main: nicht gelesen\n" in Path(f"{state}.body").read_text(encoding="utf-8")


def test_issue_liste_nicht_lesbar_kein_schreibzugriff(tmp_path: Path) -> None:
    result, state, log = _run_script(tmp_path, GOOD, FAKE_ISSUES_FAIL="1")
    assert result.returncode != 0
    assert not state.exists()
    assert "issue " not in log.read_text(encoding="utf-8")


def test_kein_status_kein_schreibzugriff(tmp_path: Path) -> None:
    result, state, log = _run_script(tmp_path, "<html>Access login</html>")
    assert result.returncode != 0
    assert "kein Live-Status" in result.stderr
    assert not state.exists()
    assert not log.exists()
