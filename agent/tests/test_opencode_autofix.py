"""OpenCode-Autofix: Scanner startet den Runner nur bei Konflikt oder relevantem CI-Fehler."""

from __future__ import annotations

import json
import os
import subprocess
import textwrap
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

GITHUB = Path(__file__).resolve().parents[2] / ".github"
WORKFLOW = GITHUB / "workflows" / "opencode-autofix.yml"
OPENCODE = GITHUB / "workflows" / "opencode.yml"
OPENCODE_JSON = json.loads((GITHUB / "opencode.json").read_text(encoding="utf-8"))
FAKE_GH = """#!/usr/bin/env bash
set -euo pipefail
case "$1 $2" in
  "pr list")
    cat "$FAKE/prs.json"
    ;;
  "api --paginate")
    if [ -f "$FAKE/fail-runs" ]; then exit 1; fi
    cat "$FAKE/runs.json"
    ;;
  "workflow run")
    case "$*" in
      *"pr=730 "*) [ -f "$FAKE/fail-workflow-730" ] && exit 1 ;;
    esac
    echo "$*" >> "$FAKE/log"
    ;;
  *)
    echo "unerwartet: $*" >&2
    exit 2
    ;;
esac
"""


def _pr(
    number: int,
    *,
    draft: bool = False,
    ref: str = "feat/test",
    sha: str = "aaaa",
    mergeable: str = "MERGEABLE",
    state: str = "CLEAN",
    checks: list[dict] | None = None,
    author: str = "dsactivi-2",
    fork: bool = False,
) -> dict:
    return {
        "number": number,
        "author": {"login": author},
        "isCrossRepository": fork,
        "isDraft": draft,
        "headRefName": ref,
        "headRefOid": sha,
        "mergeable": mergeable,
        "mergeStateStatus": state,
        "statusCheckRollup": checks or [],
    }


def _api_runs(runs: list[dict]) -> dict:
    return {
        "workflow_runs": [
            {
                "status": run.get("status", ""),
                "display_title": run.get("displayTitle", ""),
                "created_at": run.get("createdAt", ""),
            }
            for run in runs
        ]
    }


def _run(
    tmp_path: Path,
    prs: list[dict],
    runs: list[dict] | None = None,
    *,
    pages: list[list[dict]] | None = None,
) -> list[str]:
    script = textwrap.dedent(WORKFLOW.read_text(encoding="utf-8").split("run: |\n")[1])
    gh = tmp_path / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    (tmp_path / "prs.json").write_text(json.dumps(prs), encoding="utf-8")
    (tmp_path / "log").unlink(missing_ok=True)
    if pages is not None:
        (tmp_path / "runs.json").write_text(
            json.dumps([_api_runs(p) for p in pages]), encoding="utf-8"
        )
    elif runs is not None:
        (tmp_path / "runs.json").write_text(json.dumps([_api_runs(runs)]), encoding="utf-8")
    else:
        (tmp_path / "runs.json").write_text("[]", encoding="utf-8")
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "FAKE": str(tmp_path),
        "GH_REPO": "dsactivi-2/StepSales_v2",
    }
    result = subprocess.run(["bash", "-c", script], env=env, check=False)  # noqa: S603, S607
    assert result.returncode == 0
    log = tmp_path / "log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def _iso(minutes_ago: int) -> str:
    return (datetime.now(UTC) - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_workflow_prueft_alle_zehn_minuten_ohne_modell_oder_secret() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "schedule:\n    - cron: '*/10 * * * *'" in text
    assert "workflow_dispatch:" in text
    assert "opencode run" not in text
    assert "secrets." not in text
    assert "actions: write" in text
    assert "contents: write" not in text
    assert "Graphify" not in text.split("run: |\n")[1]


def test_conflict_and_relevant_check_failures_start_opencode(tmp_path: Path) -> None:
    lines = _run(
        tmp_path,
        [
            _pr(730, sha="sha-conflict", mergeable="CONFLICTING", state="DIRTY"),
            _pr(
                731,
                sha="sha-tests",
                checks=[
                    {
                        "name": "Tests und ruff (agent, n8n-Code-Nodes)",
                        "status": "COMPLETED",
                        "conclusion": "FAILURE",
                    }
                ],
            ),
            _pr(
                732,
                sha="sha-dashboard",
                checks=[
                    {
                        "name": "Dashboard (Typen, Tests, Probe-Build)",
                        "status": "COMPLETED",
                        "conclusion": "FAILURE",
                    }
                ],
            ),
            _pr(
                733,
                sha="sha-ruff-s",
                checks=[
                    {
                        "name": "Code-Prüfung (ruff, Regelgruppe S)",
                        "status": "COMPLETED",
                        "conclusion": "TIMED_OUT",
                    }
                ],
            ),
            # Graphify, Secret-Scan, Audit und Erfolge lösen keinen Autofix aus.
            _pr(
                734,
                sha="sha-graphify",
                checks=[
                    {"name": "Graphify", "status": "COMPLETED", "conclusion": "FAILURE"},
                    {
                        "name": "Secret-Scan (gitleaks)",
                        "status": "COMPLETED",
                        "conclusion": "FAILURE",
                    },
                    {
                        "name": "Tests und ruff (agent, n8n-Code-Nodes)",
                        "status": "COMPLETED",
                        "conclusion": "SUCCESS",
                    },
                ],
            ),
            # Kein Autofix für Entwürfe oder main.
            _pr(735, draft=True, sha="sha-draft", mergeable="CONFLICTING", state="DIRTY"),
            _pr(736, ref="main", sha="sha-main", mergeable="CONFLICTING", state="DIRTY"),
        ],
    )
    assert lines == [
        "workflow run opencode.yml --repo dsactivi-2/StepSales_v2 --ref main "
        "-f pr=730 -f autofix=conflict -f sha=sha-conflict",
        "workflow run opencode.yml --repo dsactivi-2/StepSales_v2 --ref main "
        "-f pr=731 -f autofix=checks -f sha=sha-tests",
        "workflow run opencode.yml --repo dsactivi-2/StepSales_v2 --ref main "
        "-f pr=732 -f autofix=checks -f sha=sha-dashboard",
        "workflow run opencode.yml --repo dsactivi-2/StepSales_v2 --ref main "
        "-f pr=733 -f autofix=checks -f sha=sha-ruff-s",
    ]


def test_opencode_prs_of_the_bot_are_repaired_but_no_foreign_ones(tmp_path: Path) -> None:
    broken = {"mergeable": "CONFLICTING", "state": "DIRTY"}
    bot = {"author": "app/github-actions", **broken}
    lines = _run(
        tmp_path,
        [
            _pr(740, ref="opencode/258-1", sha="sha-bot", **bot),
            _pr(741, ref="feat/x", sha="sha-other-branch", **bot),
            _pr(742, ref="opencode/258-2", sha="sha-fork", fork=True, **bot),
            _pr(743, ref="opencode/258-3", sha="sha-foreign", author="fremd", **broken),
        ],
        [],
    )
    assert len(lines) == 1 and "pr=740" in lines[0]


def test_running_cooldown_and_attempt_limit_block_duplicate_runs(tmp_path: Path) -> None:
    pr = _pr(730, sha="sha-1", mergeable="CONFLICTING", state="DIRTY")
    title = "OpenCode #730: Autofix conflict sha-1"
    assert (
        _run(
            tmp_path,
            [pr],
            [{"status": "in_progress", "displayTitle": title, "createdAt": _iso(120)}],
        )
        == []
    )
    assert (
        _run(
            tmp_path, [pr], [{"status": "completed", "displayTitle": title, "createdAt": _iso(10)}]
        )
        == []
    )
    assert (
        _run(
            tmp_path,
            [pr],
            [
                {"status": "completed", "displayTitle": title, "createdAt": _iso(120)},
                {"status": "failure", "displayTitle": title, "createdAt": _iso(90)},
            ],
        )
        == []
    )
    # Ein Lauf eines anderen PRs zählt nicht als Versuch für diesen PR-Commit; ein alter Lauf
    # eines anderen Commits zählt aber zum Gesamtlimit je PR.
    lines = _run(
        tmp_path,
        [pr],
        [
            {
                "status": "completed",
                "displayTitle": "OpenCode #731: Autofix conflict sha-1",
                "createdAt": _iso(5),
            },
            {
                "status": "completed",
                "displayTitle": "OpenCode #730: Autofix conflict sha-2",
                "createdAt": _iso(120),
            },
        ],
    )
    assert len(lines) == 1
    assert (
        _run(
            tmp_path,
            [pr],
            [
                {
                    "status": "completed",
                    "displayTitle": "OpenCode #730: Autofix conflict sha-2",
                    "createdAt": _iso(5),
                }
            ],
        )
        == []
    )
    many = [
        {
            "status": "completed",
            "displayTitle": f"OpenCode #730: Autofix conflict sha-old-{i}",
            "createdAt": _iso(120 + i),
        }
        for i in range(6)
    ]
    assert _run(tmp_path, [pr], many) == []
    # Gewöhnliche /oc-Läufe verbrauchen weder Limit noch Cooldown, ein laufender sperrt aber.
    oc = {"status": "completed", "displayTitle": "OpenCode #730: feat: x", "createdAt": _iso(5)}
    assert len(_run(tmp_path, [pr], [oc] * 6)) == 1
    assert _run(tmp_path, [pr], [{**oc, "status": "in_progress"}]) == []


def test_opencode_accepts_dispatch_for_pr_autofix_and_keeps_guard() -> None:
    text = OPENCODE.read_text(encoding="utf-8")
    for part in (
        "pr:\n        description: Nummer des Pull Requests (nur Autofix)",
        'autofix:\n        description: "Autofix-Grund: conflict oder checks"',
        "sha:\n        description: Erwarteter PR-Kopf-Commit für Autofix",
        "format('Autofix {0} {1}', inputs.autofix, inputs.sha)",
        "github.event_name == 'workflow_dispatch' && inputs.pr != ''",
        'if [ "$EREIGNIS" = "workflow_dispatch" ] && [ -n "${PR_INPUT:-}" ]; then',
        'gh api "repos/$GH_REPO/pulls/$PR_INPUT"',
        '.user.login == "dsactivi-2"',
        '.head.repo.full_name == "dsactivi-2/StepSales_v2"',
        '.head.ref != "main" and .head.ref != "master"',
        "SHA_INPUT: ${{ inputs.sha }}",
        "Der PR-Kopf hat sich seit dem Scan bewegt; bitte den nächsten Lauf abwarten.",
        "AUTOFIX: ${{ inputs.autofix }}",
        "Grund: Merge-Konflikt mit main. Löse die Konfliktmarker",
        "Grund: Mindestens ein relevanter CI-Check ist fehlgeschlagen",
        "Der Auftrag kommt nicht aus einem /oc-Kommentar.",
    ):
        assert part in text
    # Das Modell bekommt für den Dashboard-Check dieselben erlaubten Befehle wie der Workflow.
    bash = OPENCODE_JSON["permission"]["bash"]
    assert bash["npm ci --ignore-scripts --prefix dashboard"] == "allow"
    assert bash["npm run check --prefix dashboard"] == "allow"
    assert "npm ci --ignore-scripts --prefix dashboard" in text
    assert "npm run check --prefix dashboard" in text


def test_publish_restarts_checks_without_push_token_and_uses_native_events_with_pat() -> None:
    publish = OPENCODE.read_text(encoding="utf-8").split("\n  veroeffentlichen:\n")[1]
    for part in (
        "actions: write # ohne OPENCODE_PUSH_TOKEN CI/Dashboard/Security per "
        "workflow_dispatch neu starten",
        "token: ${{ secrets.OPENCODE_PUSH_TOKEN || github.token }}",
        "GH_TOKEN: ${{ secrets.OPENCODE_PUSH_TOKEN || github.token }}",
        "PUSH_TOKEN: ${{ secrets.OPENCODE_PUSH_TOKEN }}",
        "checks_neu_starten() {",
        'gh workflow run "$wf" --repo "$GH_REPO" --ref "$1"',
        "for wf in ci.yml security.yml dashboard.yml; do",
        'checks_neu_starten "$HEAD_REF"',
        'checks_neu_starten "$BRANCH"',
    ):
        assert part in publish
    # Modell-Job bleibt ohne Schreibrechte und ohne Push-Secret.
    work = (
        OPENCODE.read_text(encoding="utf-8")
        .split("\n  arbeiten:\n")[1]
        .split("\n  veroeffentlichen:\n")[0]
    )
    assert "OPENCODE_PUSH_TOKEN" not in work
    assert "contents: write" not in work


@pytest.mark.parametrize(
    ("pr", "start"),
    [
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "feat/x"},
            },
            True,
        ),
        (
            {
                "state": "closed",
                "merged": False,
                "draft": False,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "feat/x"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "fremd", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "feat/x"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "fremd/StepSales_v2"}, "ref": "feat/x"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": True,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "feat/x"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "main"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "dsactivi-2", "type": "User"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "master"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "opencode/258-1"},
            },
            True,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "feat/x"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "fremd/StepSales_v2"}, "ref": "opencode/258-1"},
            },
            False,
        ),
        (
            {
                "state": "open",
                "merged": False,
                "draft": False,
                "user": {"login": "renovate[bot]", "type": "Bot"},
                "base": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}},
                "head": {"repo": {"full_name": "dsactivi-2/StepSales_v2"}, "ref": "opencode/258-1"},
            },
            False,
        ),
    ],
)
def test_dispatch_guard_allows_only_open_owner_prs_from_same_repo(
    tmp_path: Path, pr: dict, start: bool
) -> None:
    text = OPENCODE.read_text(encoding="utf-8")
    guard = text.split("\n  pruefen:\n")[1].split("\n  arbeiten:\n")[0]
    script = textwrap.dedent(guard.split("run: |\n")[1].split("\n  # Hier läuft")[0])
    fake = tmp_path / "gh"
    fake.write_text(
        '#!/usr/bin/env bash\n[ "$1" = api ] || exit 2\n'
        '[ "$2" = "repos/dsactivi-2/StepSales_v2/pulls/730" ] || exit 2\n'
        'cat "$FAKE/pr.json"\n',
        encoding="utf-8",
    )
    fake.chmod(0o755)
    (tmp_path / "pr.json").write_text(json.dumps(pr), encoding="utf-8")
    output = tmp_path / "output"
    output.touch()
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "FAKE": str(tmp_path),
        "GH_REPO": "dsactivi-2/StepSales_v2",
        "GITHUB_OUTPUT": str(output),
        "NR": "730",
        "EREIGNIS": "workflow_dispatch",
        "PR_INPUT": "730",
    }
    subprocess.run(["bash", "-c", script], env=env, check=True)  # noqa: S603, S607
    assert (output.read_text(encoding="utf-8") == "start=true\n") is start


def _step(job: str, name: str) -> str:
    """Shell-Skript eines Schritts aus opencode.yml."""
    text = OPENCODE.read_text(encoding="utf-8").split(f"\n  {job}:\n")[1]
    body = text.split(f"      - name: {name}\n")[1].split("run: |\n")[1]
    return textwrap.dedent(body.split("\n      - ")[0])


@pytest.mark.parametrize("geschuetzt", [False, True])
def test_conflict_patch_reaches_the_pr_branch_without_protected_files(
    tmp_path: Path, geschuetzt: bool
) -> None:
    """Konflikt-Weg von Anfang bis Push, mit echtem git und ohne GitHub."""
    fake, temp, repo = tmp_path / "bin", tmp_path / "temp", tmp_path / "repo"
    for ordner in (fake, temp, repo):
        ordner.mkdir()
    # jq schneidet hier nur Text zu, gh schreibt nur den Kommentar.
    for name, body in (("jq", 'cat "${@: -1}"'), ("gh", "exit 0")):
        (fake / name).write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
        (fake / name).chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}",
        "RUNNER_TEMP": temp.as_posix(),
        "GIT_CONFIG_GLOBAL": os.devnull,
    }

    def git(*args: str) -> str:
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args]
        return subprocess.run(  # noqa: S603
            cmd, cwd=repo, env=env, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(text: str, workflow: str, **weitere: str) -> None:
        (repo / ".github").mkdir(exist_ok=True)
        (repo / "a.txt").write_bytes(f"{text}\n".encode())
        (repo / ".github" / "w.yml").write_bytes(f"{workflow}\n".encode())
        for name, inhalt in weitere.items():
            (repo / name).write_bytes(inhalt.encode())
        git("add", "--all")
        git("commit", "--quiet", "--message", text)

    git("init", "--quiet", "--initial-branch=main")
    git("config", "core.autocrlf", "false")
    git("init", "--quiet", "--bare", "../origin.git")
    git("remote", "add", "origin", "../origin.git")
    commit("basis", "basis")
    git("switch", "--quiet", "--create", "feat/x")
    commit("feat", "feat" if geschuetzt else "basis")
    head = git("rev-parse", "HEAD")
    git("switch", "--quiet", "main")
    commit("main", "main" if geschuetzt else "basis", neu="aus main")
    git("push", "--quiet", "origin", "main", "feat/x")
    git("switch", "--quiet", "--detach", head)

    def bash(script: str, **extra: str) -> int:
        cmd = ["bash", "-c", script]
        return subprocess.run(cmd, cwd=repo, env={**env, **extra}, check=False).returncode  # noqa: S603

    assert bash(_step("arbeiten", "Konflikte mit main bereitstellen")) == 0
    # OpenCode löst den Konflikt und fasst dabei auch eine gesperrte Datei an.
    (repo / "a.txt").write_bytes(b"beide\n")
    (repo / ".github" / "w.yml").write_bytes(b"manipuliert\n")
    git("add", "--all")
    basis = (temp / "merge_basis").read_text(encoding="utf-8").strip()
    patch = git("diff", "--cached", "--binary", basis) + "\n"
    (temp / "aus" / "aenderung.patch").write_bytes(patch.encode("utf-8"))
    (temp / "aus" / "antwort.md").write_text("fertig", encoding="utf-8")
    git("reset", "--quiet", "--hard", head)

    code = bash(
        _step("veroeffentlichen", "Branch, PR und Kommentar"),
        GH_REPO="x/y",
        NR="730",
        LAUF="lauf",
        BRANCH="opencode/730-1",
        IST_PR="true",
        HEAD_REF="feat/x",
        HEAD_SHA=head,
        MODUS="normal",
    )
    git("fetch", "--quiet", "origin")
    if geschuetzt:
        assert code == 1
        assert git("rev-parse", "origin/feat/x") == head
        assert "von Hand" in (temp / "kommentar.md").read_text(encoding="utf-8")
        return
    assert code == 0
    assert git("show", "origin/feat/x:a.txt") == "beide"
    assert git("show", "origin/feat/x:.github/w.yml") == "basis"
    assert git("show", "origin/feat/x:neu") == "aus main"
    assert len(git("rev-list", "--parents", "-n1", "origin/feat/x").split()) == 3


def test_conflict_path_has_history_and_reuses_the_output_folder() -> None:
    text = OPENCODE.read_text(encoding="utf-8")
    work, publish = text.split("\n  veroeffentlichen:\n")
    assert "fetch-depth: 0" in publish
    # Den Ordner legt bei Konflikten schon der Schritt davor an.
    assert 'mkdir "$RUNNER_TEMP/aus"' not in work
