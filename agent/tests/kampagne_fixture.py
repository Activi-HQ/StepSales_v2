"""Fiktive Kampagne für Dispatcher-Tests (#212). Alle Werte sind Testdaten."""

from __future__ import annotations

import copy
from typing import Any

CAMPAIGN_REC = "recKAMPAGNE00001"

CAMPAIGN_ROW: dict[str, Any] = {
    "id": CAMPAIGN_REC,
    "Kampagne": "TEST Kampagne",
    "Kampagnen-ID": "TEST_KAMPAGNE_1",
    "Status": "Aktiv",
    "Produkt": "TEST Produkt.",
    "Start": "2026-11-01",
    "Rechtsgrundlage": "uwg7_b2b_presumed_consent_job_ad",
}

GUIDE_ROW: dict[str, Any] = {
    "id": "recLEITFADEN0001",
    "Leitfaden": "TEST Leitfaden",
    "Kampagne": [CAMPAIGN_REC],
    "Einsatz": "standard",
    "Ziel": "TEST Ziel.",
    "Einstieg": "TEST Einstieg.",
    "Positionierung": "TEST Positionierung.",
    "Version": "2026-12-10.1",
    "Status": "Aktiv",
}

# So gibt „Select calls“ die Kampagne weiter; für Tests, die erst bei „Build dispatch“ beginnen.
SEL_CAMPAIGN: dict[str, Any] = {
    "campaign_record_id": CAMPAIGN_REC,
    "campaign": {
        "id": "TEST_KAMPAGNE_1",
        "name": "TEST Kampagne",
        "produkt": "TEST Produkt.",
        "ziel": None,
        "aktionshinweis": None,
        "leitfaden": {
            "name": "TEST Leitfaden",
            "einsatz": "standard",
            "version": "2026-12-10.1",
            "ziel": "TEST Ziel.",
            "einstieg": "TEST Einstieg.",
            "positionierung": "TEST Positionierung.",
            "fragen": [],
            "einwaende": [],
            "verboten": [],
            "rabatt_modus": "nie_als_einstieg",
        },
    },
}


def campaign_nodes(
    campaigns: list[dict[str, Any]] | None = None,
    guides: list[dict[str, Any]] | None = None,
    actions: list[dict[str, Any]] | None = None,
    calls_today: list[dict[str, Any]] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    return {
        "Find campaigns": copy.deepcopy([CAMPAIGN_ROW] if campaigns is None else campaigns),
        "Find guides": copy.deepcopy([GUIDE_ROW] if guides is None else guides),
        "Find actions": copy.deepcopy(actions or []),
        "Find calls today": copy.deepcopy(calls_today or []),
    }


def with_campaign(nodes: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    """Ergänzt die Kampagnen-Nodes; Leads ohne Kampagne kommen in die Testkampagne."""
    out = {**campaign_nodes(**kwargs), **nodes}
    for name in ("Find eligible leads", "Find priority leads"):
        if name in nodes:
            out[name] = [{"Kampagne": [CAMPAIGN_REC], **lead} for lead in nodes[name]]
    if "Find eligible leads" not in out:
        out["Find eligible leads"] = []
    return out
