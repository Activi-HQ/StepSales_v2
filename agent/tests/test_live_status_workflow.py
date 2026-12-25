"""Tests für den Live-Status-Workflow (#794): fester Issue-Text, zwei Läufe dasselbe Issue."""

from __future__ import annotations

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
        'if [ "$1 $2" = "issue list" ]; then\n'
        '  if [ -f "$FAKE_GH_STATE" ]; then cat "$FAKE_GH_STATE"; else printf ""; fi\n'
        "  exit 0\n"
        "fi\n"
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


def _run_script(
    tmp_path: Path, status_text: str, state: Path | None = None, log: Path | None = None
):
    bin_dir, default_state, default_log = _fake_tools(tmp_path, status_text)
    state = state or default_state
    log = log or default_log
    env = {
        **os.environ,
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


GOOD = "# Live-Status\n\nStand: 2026-12-25T06:00:00.000Z\nmain: `abcdef12`\n"
GOOD2 = "# Live-Status\n\nStand: 2026-12-25T07:00:00.000Z\nmain: `12345678`\n"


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

    second, state2, log2 = _run_script(tmp_path, GOOD2, state=state, log=log)
    assert second.returncode == 0, second.stderr
    assert "Live-Status-Issue #42 aktualisiert" in second.stdout
    assert state2.read_text(encoding="utf-8") == "42"
    entries = log2.read_text(encoding="utf-8").splitlines()
    assert sum(1 for line in entries if line.startswith("issue create")) == 1
    assert sum(1 for line in entries if line.startswith("issue edit 42 ")) == 1
    assert not any("issue comment" in line for line in entries)


def test_kein_status_kein_schreibzugriff(tmp_path: Path) -> None:
    result, state, log = _run_script(tmp_path, "<html>Access login</html>")
    assert result.returncode != 0
    assert "kein Live-Status" in result.stderr
    assert not state.exists()
    assert not log.exists()
