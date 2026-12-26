"""Abdeckung: Was gibt es im System, und was davon erreicht das Dashboard (Voice Control)?

Neue Tabelle, neuer Workflow, neues Agent-Tool oder neue Dashboard-Route ohne Zuordnung macht
den Test rot. Bekannte Lücken stehen unten; ist eine geschlossen, muss sie dort raus.
Geprüft wird nur der Quelltext, nicht der Live-Stand in n8n, LiveKit oder Airtable.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from airtable_calls import SRC_DIR, workflow_files
from test_doku_werte import agent_tools

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "dashboard"

# Tabellen, die das Dashboard noch nicht liest.
OFFENE_TABELLEN = {
    "Abfrageliste",
    "Einkaufspreise",
    "Einreichungen",
    "Follow-ups",
    "Leitfäden",
    "Mail-Vorlagen",
    "Marketing-Aussagen",
    "Pakete",  # Altbestand bis zur Löschung (#440)
    "Stellenanzeigen",
    "Termine",
}

# Agent-Tool -> Tabelle, in der sein Ergebnis steht. None: wirkt nur im Gespräch.
TOOL_TABELLE = {
    "confirm_callback": None,
    "confirm_email": None,
    "create_inbound_lead": "Leads",
    "create_offer": "Angebote",
    "kanaele_empfehlen": "Kanäle",
    "kanal_suchen": "Kanäle",
    "link_inbound_call": "Anrufe",
    "log_call_outcome": "Anrufe",
    "lookup_caller": "Anrufe",
    "qualify_lead": "Leads",
    "report_call_quality": "Anrufe",
    "report_error": "Fehler-Log",
    "save_billing_address": "Leads",
    "schedule_second_call": "Termine",
    "send_followup": "Follow-ups",
    "send_payment_link": "Zahlungen",
    "update_hormones": None,
}

# Routen ohne Oberfläche: /api/status liest die GitHub Action live-status.yml (#794).
ROUTEN_OHNE_OBERFLAECHE = {"/api/status"}


def _read(folder: Path, pattern: str) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob(pattern)))


def _tables() -> dict[str, str]:
    schema = json.loads((ROOT / "airtable/schema.json").read_text(encoding="utf-8"))
    return {t["name"]: t["id"] for t in schema["tables"]}


def _uses(route: str, code: str) -> bool:
    return re.search(re.escape(route) + r"(?![\w/-])", code) is not None


def test_every_table_is_in_the_dashboard_or_a_known_gap() -> None:
    code = _read(DASHBOARD / "src", "*.ts")
    assert {name for name, tid in _tables().items() if tid not in code} == OFFENE_TABELLEN


def test_every_workflow_is_shown_in_the_dashboard() -> None:
    config = (DASHBOARD / "wrangler.jsonc").read_text(encoding="utf-8")
    prefix = re.search(r'"N8N_NAME_PREFIX": "([^"]+)"', config)
    assert prefix
    names = {
        f: re.search(
            r"^export default workflow\('[^']+', '([^']+)'",
            (SRC_DIR / f).read_text(encoding="utf-8"),
            re.M,
        )
        for f in workflow_files()
    }
    assert names
    assert [f for f, m in names.items() if not m or not m[1].startswith(prefix[1])] == []


def test_every_agent_tool_has_a_place_for_its_result() -> None:
    assert agent_tools() == set(TOOL_TABELLE)
    assert {t for t in TOOL_TABELLE.values() if t} <= set(_tables())


def test_every_dashboard_route_is_tested_and_used() -> None:
    source = _read(DASHBOARD / "src", "index.ts") + _read(DASHBOARD / "src", "page-routes.ts")
    routes = set(re.findall(r"'(/api/[a-z/-]*[a-z])'", source))
    assert {"/api/summary", "/api/control/options", "/api/quality"} <= routes
    tests = _read(DASHBOARD / "test", "*.ts")
    ui = _read(DASHBOARD / "public", "*.js")
    assert sorted(r for r in routes if not _uses(r, tests)) == []
    assert {r for r in routes if not _uses(r, ui)} == ROUTEN_OHNE_OBERFLAECHE
