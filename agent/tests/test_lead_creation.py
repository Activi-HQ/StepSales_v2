"""Tests for buildLeadRows in lead-core.js (lead creation). All data fictional."""

from __future__ import annotations

import json
from typing import Any

from n8n_code import SRC_DIR, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
NOW = "2026-12-01T10:00:00+01:00"


def build(firmen: list, anzeigen: list, leads: list) -> Any:
    args = ", ".join(json.dumps(x, ensure_ascii=False) for x in (firmen, anzeigen, leads))
    return run_node(LIB + f"\nreturn buildLeadRows({args}, {{ now: {json.dumps(NOW)} }});")


def firma(fid: str = "recF1", **kw: Any) -> dict:
    base = {
        "id": fid,
        "Name": "TEST Muster GmbH",
        "Firmen-Schlüssel": "testmuster",
        "Abgleich": "ok",
        "Größe": "50-249",
    }
    base.update(kw)
    return base


def ad(aid: str = "recA1", fid: str = "recF1", **kw: Any) -> dict:
    base = {
        "id": aid,
        "Quelle": "stepstone",
        "Titel": "Buchhalter (m/w/d)",
        "URL": f"https://example.test/{aid}",
        "Veröffentlicht am": "2026-11-25",
        "Abgerufen am": "2026-11-30T09:00:00+01:00",
        "Zuletzt gesehen": "2026-11-30T09:00:00+01:00",
        "Online": True,
        "Sprache": "de",
        "Kontakt Name": "Frau Test",
        "Kontakt Telefon": "030 0000001",
        "Firma": [fid],
    }
    base.update(kw)
    return base


def test_eligible_company_creates_lead_not_dialable() -> None:
    r = build([firma()], [ad()], [])
    assert len(r["create"]) == 1 and not r["update"]
    lead = r["create"][0]
    assert lead["Wählbar"] is False
    assert lead["Status"] == "new"
    assert lead["Eligibility Status"] == "eligible"
    assert lead["Rechtsgrundlage"] == "uwg7_b2b_presumed_consent_job_ad"
    assert lead["Telefon"] == "+49300000001"
    assert lead["Firma (Datensatz)"] == ["recF1"]
    assert lead["Strategie"] == "stepstone_v1"


def test_blocked_company_creates_no_lead() -> None:
    r = build([firma(Name="TEST Steuerberatung PartGmbB")], [ad()], [])
    assert not r["create"]
    assert r["skipped"][0]["reasons"]


def test_no_phone_is_skipped() -> None:
    r = build([firma()], [ad(**{"Kontakt Telefon": ""})], [])
    assert not r["create"] and "no_phone_from_ad" in r["skipped"][0]["reasons"]


def test_existing_lead_only_gets_intelligence_fields() -> None:
    old = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Status": "qualified", "Wählbar": True}
    r = build([firma()], [ad()], [old])
    assert not r["create"]
    upd = r["update"][0]
    assert upd["id"] == "recL1"
    for forbidden in ("Status", "Wählbar", "DNC", "Telefon"):
        assert forbidden not in upd


def test_existing_dnc_lead_is_blocked() -> None:
    old = {"id": "recL1", "Firmen-Schlüssel": "testmuster", "DNC": True}
    r = build([firma()], [ad()], [old])
    assert r["update"][0]["Eligibility Status"] == "blocked"
    assert "dnc" in r["update"][0]["Eligibility Gründe"]


def test_match_by_phone() -> None:
    old = {"id": "recL9", "Telefon": "+49 30 0000001", "Status": "closed_lost"}
    r = build([firma()], [ad()], [old])
    assert r["update"][0]["id"] == "recL9"
    assert "previously_objected" in r["update"][0]["Eligibility Gründe"]


def test_needs_review_company_creates_lead() -> None:
    r = build([firma(Abgleich="needs_review")], [ad()], [])
    assert r["create"][0]["Eligibility Status"] == "needs_review"
    assert r["create"][0]["Rechtsgrundlage"] is None


def test_old_data_blocked() -> None:
    old = "2026-10-01T09:00:00+01:00"
    r = build([firma()], [ad(**{"Zuletzt gesehen": old, "Abgerufen am": old})], [])
    assert "data_too_old" in r["skipped"][0]["reasons"]


def test_workflow_code_node_runs() -> None:
    import importlib.util

    from n8n_code import N8N_DIR, extract_js

    gen = N8N_DIR / "scripts" / "gen_lead_quellen.py"
    spec = importlib.util.spec_from_file_location("gen", gen)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    src = mod.render(template="leads-aus-firmen")
    actual = (SRC_DIR / "leads-aus-firmen.ts").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert actual == src, "src/leads-aus-firmen.ts veraltet – gen_lead_quellen.py ausführen"
    code = extract_js(src, "Leads berechnen")
    nodes = {
        "Firmen lesen": [firma()],
        "Stellenanzeigen lesen": [ad()],
        "Leads lesen": [],
        "Kampagnen lesen": [
            {"id": "recKAMP1", "Kampagnen-ID": "TEST_K1", "Status": "Aktiv", "Start": "2026-11-01"}
        ],
        "Lead-Regeln lesen": [{"id": "recREGEL1", "Kampagne": ["recKAMP1"], "Aktiv": True}],
    }
    out = run_node(code, nodes=nodes, now="2026-12-01T10:00:00+01:00")
    assert out[0]["json"]["_op"] == "create", out
    assert out[0]["json"]["Wählbar"] is False
    assert out[0]["json"]["Kampagne"] == ["recKAMP1"]


# ---- #149: Lead zeigt direkt auf die Anzeige, für die angerufen wird ----


def test_new_lead_links_newest_posting() -> None:
    older = ad(
        "recA1",
        **{"Zuletzt gesehen": "2026-11-28T09:00:00+01:00", "Titel": "Lohnbuchhalter (m/w/d)"},
    )
    newer = ad("recA2", **{"Zuletzt gesehen": "2026-11-30T09:00:00+01:00"})
    lead = build([firma()], [older, newer], [])["create"][0]
    assert lead["Anzeige"] == ["recA2"] and lead["Anzeigen-Titel"] == "Buchhalter (m/w/d)"


def test_existing_lead_without_link_gets_posting_of_its_title() -> None:
    older = ad(
        "recA1",
        **{"Zuletzt gesehen": "2026-11-28T09:00:00+01:00", "Titel": "Lohnbuchhalter (m/w/d)"},
    )
    newer = ad("recA2", **{"Zuletzt gesehen": "2026-11-30T09:00:00+01:00"})
    old = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Anzeigen-Titel": "Lohnbuchhalter (m/w/d)",
    }
    upd = build([firma()], [older, newer], [old])["update"][0]
    assert upd["Anzeige"] == ["recA1"]
    assert "Anzeigen-Titel" not in upd


def test_existing_lead_keeps_its_link_and_unknown_title_gets_none() -> None:
    linked = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Anzeigen-Titel": "Buchhalter (m/w/d)",
        "Anzeige": ["recA9"],
    }
    assert "Anzeige" not in build([firma()], [ad()], [linked])["update"][0]
    other = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Anzeigen-Titel": "Ganz anderer Titel"}
    assert "Anzeige" not in build([firma()], [ad()], [other])["update"][0]
