"""Config-Schlüssel (#218): Was ein Workflow aus ``Config`` liest, steht in ``airtable/schema.md``.

Ohne diesen Test kann ein neuer Schlüssel im Quelltext landen, der in keiner Doku steht und in
Airtable fehlt. Dann gilt still der Standard im Code, und niemand kann ihn per Klick ändern.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "n8n" / "workflows" / "src"
SCHEMA_MD = ROOT / "airtable" / "schema.md"

# Wege, auf denen die Workflows einen Config-Wert lesen.
READ_PATTERNS = (
    re.compile(r"\bcfg\.([a-z][a-z0-9_]+)"),
    re.compile(r"\bcfg\['([a-z][a-z0-9_]+)'\]"),
    re.compile(r"\bval\('([a-z][a-z0-9_]+)'\)"),
    re.compile(r"\bby\.([a-z][a-z0-9_]+)"),
    re.compile(r"\{Schlüssel\}='([a-z][a-z0-9_]+)'"),
)
# Gleiche Schreibweise, aber kein Config-Schlüssel: Schalter des Einmal-Workflows
# „Anzeigentext nachtragen“, die im Workflow selbst stehen.
NOT_CONFIG = {"nur_zaehlen", "von", "bis", "eintraege_limit"}


def keys_read_by_workflows() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in sorted(SRC.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        for pattern in READ_PATTERNS:
            for key in pattern.findall(text):
                if key not in NOT_CONFIG:
                    found.setdefault(key, set()).add(path.name)
    return found


def keys_documented() -> set[str]:
    text = SCHEMA_MD.read_text(encoding="utf-8")
    section = text.split("## Config-Schlüssel", 1)[1].split("\n## ", 1)[0]
    keys: set[str] = set()
    for line in section.splitlines():
        if not line.startswith("| ") or line.startswith("| ---") or line.startswith("| Schlüssel"):
            continue
        cell = line.split("|")[1].strip()
        if " / _" in cell:  # „call_window_start / _end“
            first, suffix = cell.split(" / _", 1)
            keys.update({first, first.rsplit("_", 1)[0] + "_" + suffix})
            continue
        keys.update(k.strip() for k in cell.split(","))
    return keys


def test_every_key_read_by_a_workflow_is_documented() -> None:
    read = keys_read_by_workflows()
    missing = {key: sorted(files) for key, files in read.items() if key not in keys_documented()}
    assert not missing, f"in airtable/schema.md, Abschnitt „Config-Schlüssel“, fehlen: {missing}"


def test_reader_finds_the_known_keys() -> None:
    """Der Test oben wäre wertlos, wenn die Muster nichts mehr fänden."""
    read = keys_read_by_workflows()
    assert len(read) >= 50
    for key in ("dial_enabled", "test_mode", "max_parallel_calls", "callback_overdue_minutes"):
        assert key in read, key


def test_documented_keys_are_wellformed() -> None:
    for key in keys_documented():
        assert re.fullmatch(r"[a-z][a-z0-9_]+", key), key
