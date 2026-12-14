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
    re.compile(r"\bby\.([a-z][a-z0-9_]+)"),
    re.compile(r"\{Schlüssel\}='([a-z][a-z0-9_]+)'"),
)
# Hilfsfunktionen, die den Schlüssel als Text bekommen: ``const num = (k, d) => … cfg[k] …``.
# Ihre Aufrufe ``num('schluessel', 3)`` zählen als Lesezugriff.
KEY_HELPER = re.compile(r"const (\w+) = \((\w+)[^)]*\) => [^\n]*\b(?:cfg|by)\[\2\]")
# Gleiche Schreibweise, aber kein Config-Schlüssel: Schalter des Einmal-Workflows
# „Anzeigentext nachtragen“, die im Workflow selbst stehen.
NOT_CONFIG = {"nur_zaehlen", "von", "bis", "eintraege_limit"}


def keys_read_by_workflows() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in sorted(SRC.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        helpers = [
            re.compile(rf"\b{re.escape(name)}\('([a-z][a-z0-9_]+)'")
            for name, _ in KEY_HELPER.findall(text)
        ]
        for pattern in (*READ_PATTERNS, *helpers):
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


def test_reader_follows_helpers_that_take_the_key_as_text() -> None:
    """``val('x')`` in „Alert“ und ``num('x', 3)`` in „Nach Zahlung“ lesen ``cfg[k]``."""
    read = keys_read_by_workflows()
    assert read["alert_max_items"] == {"alert.ts"}
    assert read["onboarding_reminder_days"] == {"nach-zahlung.ts"}
    assert read["onboarding_warn_days"] == {"nach-zahlung.ts"}


def test_documented_keys_are_wellformed() -> None:
    for key in keys_documented():
        assert re.fullmatch(r"[a-z][a-z0-9_]+", key), key
