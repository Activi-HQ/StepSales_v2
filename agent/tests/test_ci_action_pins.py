"""Fremde Actions in ``.github/workflows`` sind auf einen Commit festgelegt (#232, Befund N5).

Ein Versions-Tag lässt sich beim Anbieter verschieben; dann liefe fremder Code in einer
Pflichtprüfung. Ein Commit lässt sich nicht verschieben. Die Version steht als Kommentar dahinter.
"""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*(?P<ref>\S+)", re.MULTILINE)
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def _uses() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for path in sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")]):
        for match in USES.finditer(path.read_text(encoding="utf-8")):
            found.append((path.name, match.group("ref").strip("\"'")))
    return found


def test_workflows_use_actions() -> None:
    # Ohne Treffer würde der nächste Test nichts prüfen.
    assert len(_uses()) >= 5


def test_every_foreign_action_is_pinned_to_a_commit() -> None:
    loose = [
        f"{name}: {ref}"
        for name, ref in _uses()
        if not ref.startswith("./") and not PINNED.match(ref)
    ]
    assert loose == []
