"""Pflicht-Folgestellen in einem Pull Request prüfen (#793).

Vergleicht die geänderten Dateien mit den Regeln aus ``AGENTS.md`` §6. Die Regeln
brauchen den PR-Diff; deshalb laufen sie als eigener Schritt in der bestehenden CI
(nicht bei Push auf ``main``) und nicht als Teil der statischen pytest-Sammlung.

Aufruf im Ordner ``agent/``::

    uv run python tests/doku_regeln.py --base origin/main --head HEAD

In CI werden ``--base`` und ``--head`` gesetzt; der PR-Text kommt aus ``PR_BODY``.
Eine Ausnahme steht nur im PR-Text, eine Zeile je Regel (auch als Aufzählungspunkt
oder Zitat):

    Doku-Ausnahme: <regel-id> – <Begründung>

Ohne Begründung (mindestens 10 Zeichen) oder für eine unbekannte Regel zählt sie nicht.
Gelöschte Dateien zählen als geändert, damit z. B. ein gelöschter Skill die
Plugin-Aktualisierung nicht umgeht.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ERROR = "error"
WARNING = "warning"
MIN_REASON = 10

EXCEPTION_RE = re.compile(
    r"^\s*(?:[-*+]\s+|>\s*)*Doku-Ausnahme:\s*([a-z0-9][a-z0-9-]*)\s*"
    r"(?:–|—|-|:)\s*(.+?)\s*$",
    re.IGNORECASE,
)
EXCEPTION_PREFIX_RE = re.compile(
    r"^\s*(?:[-*+]\s+|>\s*)*doku-ausnahme\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Rule:
    """Eine Zeile der Regeltabelle: Quelle -> Pflicht-Folgestelle(n)."""

    id: str
    severity: str
    title: str
    when: tuple[str, ...]
    # Jede innere Gruppe ist eine Pflicht: mindestens eine Datei daraus muss geändert sein.
    needs: tuple[tuple[str, ...], ...]
    hint: str


RULES: tuple[Rule, ...] = (
    Rule(
        id="prompt-changelog",
        severity=ERROR,
        title="Agent-Prompt geändert",
        when=("agent/src/stepsales_agent/prompts.py",),
        needs=(("docs/testing/CHANGELOG.md",),),
        hint=(
            "Eintrag in docs/testing/CHANGELOG.md (AGENTS.md §6, "
            "Zeile „Agent-Prompt, Persona, Gesprächsregeln“)"
        ),
    ),
    Rule(
        id="schema-md",
        severity=ERROR,
        title="Airtable-Schema geändert",
        when=("airtable/schema.json",),
        needs=(("airtable/schema.md",),),
        hint="airtable/schema.md aktualisieren (AGENTS.md §6, Zeile „Airtable-Schema“)",
    ),
    Rule(
        id="plugin-paket",
        severity=ERROR,
        title="Skill geändert",
        when=(".claude/skills/*",),
        needs=(
            (".claude/plugin-src/plugin.json",),
            (".claude/plugin-src/stand.json",),
            ("plugins/stepsales/*",),
        ),
        hint=(
            "Version in .claude/plugin-src/plugin.json erhöhen und "
            "`python .claude/plugin-src/build_plugin.py --repo` ausführen "
            "(erzeugt plugins/stepsales/ und stand.json; AGENTS.md §6, ADR-0034)"
        ),
    ),
    Rule(
        id="n8n-workflow-doku",
        severity=WARNING,
        title="n8n-Workflow-Quelltext geändert",
        when=("n8n/workflows/src/*",),
        needs=(
            (
                "n8n/workflows/README.md",
                "n8n/workflows/CHRONIK.md",
                "CHANGELOG.md",
                "docs/contracts/*",
                "docs/technik/*",
                "docs/runbooks/*",
            ),
        ),
        hint=(
            "Prüfen, ob n8n/workflows/README.md (ID, Auslöser, Zeitplan, Credential, "
            "Einstellung, Aufgabe), CHRONIK.md, CHANGELOG.md oder passende Fachdoku "
            "nachzuziehen ist (AGENTS.md §6, n8n-Workflow)"
        ),
    ),
    Rule(
        id="dashboard-airtable-schema",
        severity=WARNING,
        title="Dashboard liest Airtable-Felder",
        when=("dashboard/src/airtable.ts",),
        needs=(("airtable/schema.md",),),
        hint="Airtable-Feld im Schema prüfen und airtable/schema.md nachziehen (AGENTS.md §6)",
    ),
    Rule(
        id="dispatcher-waehlregeln",
        severity=WARNING,
        title="Dispatcher geändert",
        when=("n8n/workflows/src/dispatcher.ts",),
        needs=(
            ("dashboard/src/summary.ts",),
            ("dashboard/test/*",),
        ),
        hint=(
            "Bei geänderten Wählregeln dashboard/src/summary.ts und die Tests "
            "nachziehen (AGENTS.md §6)"
        ),
    ),
)


@dataclass(frozen=True)
class Finding:
    rule: Rule
    source: str
    missing: tuple[str, ...]

    def render(self) -> str:
        level = "FEHLER" if self.rule.severity == ERROR else "WARNUNG"
        lines = [
            f"{level} [{self.rule.id}] {self.rule.title}: {self.source}",
            f"  fehlt: {'; '.join(self.missing)}",
            f"  Regel: {self.rule.hint}",
        ]
        return "\n".join(lines)


@dataclass(frozen=True)
class Result:
    errors: tuple[Finding, ...]
    warnings: tuple[Finding, ...]
    accepted_exceptions: tuple[str, ...]
    notes: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


def _matches(path: str, pattern: str) -> bool:
    # fnmatch: `*` passt auch über `/`, damit `docs/contracts/*` verschachtelte Dateien erfasst.
    return fnmatch.fnmatchcase(path, pattern)


def _matches_any(path: str, patterns: tuple[str, ...]) -> bool:
    return any(_matches(path, pattern) for pattern in patterns)


def _format_group(group: tuple[str, ...]) -> str:
    if len(group) == 1:
        return f"`{group[0]}`"
    return "eines von " + ", ".join(f"`{pattern}`" for pattern in group)


def parse_exceptions(pr_body: str) -> tuple[dict[str, str], list[str]]:
    """Liest sichtbare Ausnahmen aus dem PR-Text; ohne Begründung zählen sie nicht."""
    valid: dict[str, str] = {}
    notes: list[str] = []
    visible = re.sub(r"<!--.*?(?:-->|\Z)", "", pr_body or "", flags=re.DOTALL)
    for raw_line in visible.splitlines():
        line = raw_line.strip()
        if not EXCEPTION_PREFIX_RE.match(raw_line):
            continue
        match = EXCEPTION_RE.match(raw_line)
        if not match:
            notes.append(
                "Doku-Ausnahme nicht erkannt (Format: Doku-Ausnahme: <regel-id> – "
                f"<Begründung>): {line}"
            )
            continue
        rule_id = match.group(1).lower()
        reason = match.group(2).strip()
        if len(reason) < MIN_REASON:
            notes.append(f"Doku-Ausnahme ohne Begründung zählt nicht: {rule_id}")
            continue
        valid[rule_id] = reason
    return valid, notes


def check(changed_files: list[str] | tuple[str, ...], pr_body: str = "") -> Result:
    changed = list(dict.fromkeys(path.replace("\\", "/") for path in changed_files))
    exceptions, notes = parse_exceptions(pr_body)
    known_ids = {rule.id for rule in RULES}
    for rule_id in exceptions:
        if rule_id not in known_ids:
            notes.append(f"Doku-Ausnahme für unbekannte Regel ignoriert: {rule_id}")

    errors: list[Finding] = []
    warnings: list[Finding] = []
    accepted: list[str] = []
    for rule in RULES:
        for source in changed:
            if not _matches_any(source, rule.when):
                continue
            missing = [
                _format_group(group)
                for group in rule.needs
                if not any(_matches_any(path, group) for path in changed)
            ]
            if not missing:
                continue
            if rule.id in exceptions:
                accepted.append(f"{rule.id} für {source}: {exceptions[rule.id]}")
                continue
            finding = Finding(rule, source, tuple(missing))
            (errors if rule.severity == ERROR else warnings).append(finding)
    return Result(tuple(errors), tuple(warnings), tuple(accepted), tuple(notes))


def render(result: Result) -> str:
    lines: list[str] = []
    lines.extend(finding.render() for finding in result.errors)
    lines.extend(finding.render() for finding in result.warnings)
    lines.extend(f"Ausnahme anerkannt: {item}" for item in result.accepted_exceptions)
    lines.extend(f"Hinweis: {note}" for note in result.notes)
    if result.errors:
        lines.append(
            f"Doku-Prüfung ROT: {len(result.errors)} Fehler, {len(result.warnings)} Warnungen."
        )
    elif result.warnings:
        lines.append(
            f"Doku-Prüfung GRÜN: 0 Fehler, {len(result.warnings)} Warnungen (bitte prüfen)."
        )
    else:
        lines.append("Doku-Prüfung GRÜN: keine offenen Punkte.")
    return "\n".join(lines)


def git_changed_files(base: str, head: str, repo: Path) -> list[str]:
    process = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "diff",
            "--name-only",
            "--diff-filter=ACMRD",
            "-z",
            f"{base}...{head}",
        ],
        capture_output=True,
        check=False,
    )
    if process.returncode != 0:
        message = process.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git diff {base}...{head} fehlgeschlagen: {message}")
    return [item for item in process.stdout.decode("utf-8").split("\0") if item]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pflicht-Folgestellen im PR-Diff prüfen (#793)")
    parser.add_argument("--base", default="origin/main", help="Basis-Revision (PR-Basis)")
    parser.add_argument("--head", default="HEAD", help="Kopf-Revision (PR-Kopf)")
    parser.add_argument("--repo", default=str(ROOT), help="Pfad zum Repository")
    args = parser.parse_args(argv)
    try:
        changed = git_changed_files(args.base, args.head, Path(args.repo))
    except RuntimeError as error:
        print(f"Doku-Prüfung konnte nicht laufen: {error}", file=sys.stderr)
        return 2
    result = check(changed, os.environ.get("PR_BODY", ""))
    print(render(result))
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
