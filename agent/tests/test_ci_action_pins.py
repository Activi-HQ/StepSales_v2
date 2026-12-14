"""Fremde Actions in ``.github/workflows`` sind auf einen Commit festgelegt (#232, Befund N5).

Ein Versions-Tag lässt sich beim Anbieter verschieben; dann liefe fremder Code in einer
Pflichtprüfung. Ein Commit lässt sich nicht verschieben. Die Version steht als Kommentar dahinter.
"""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
# Auch die Kurzschreibweise in einer Zeile: ``- {uses: owner/action@v1, with: {...}}``.
USES = re.compile(r"""(?:^|[\s{,])["']?uses["']?:\s*["']?(?P<ref>[^\s,}"']+)""", re.MULTILINE)
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def _refs(text: str) -> list[str]:
    return [match.group("ref") for match in USES.finditer(text)]


def _uses() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for path in sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")]):
        found.extend((path.name, ref) for ref in _refs(path.read_text(encoding="utf-8")))
    return found


def test_every_way_to_write_uses_is_found() -> None:
    text = """
      - uses: a/one@v1
      - name: x
        uses: "a/two@v2"
      - {uses: a/three@v3, with: {x: 1}}
      - {name: y, uses: 'a/four@v4'}
    """
    assert _refs(text) == ["a/one@v1", "a/two@v2", "a/three@v3", "a/four@v4"]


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
