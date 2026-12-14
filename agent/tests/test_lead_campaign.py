"""#215: Jeder Lead in genau einer Kampagne, Priorität entscheidet. Alle Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import run_node
from test_lead_creation import LIB, NOW, ad, firma


def camp(cid: str, prio: Any = 1, **kw: Any) -> dict:
    return {
        "id": cid,
        "Kampagnen-ID": cid.upper().replace("REC", "K_"),
        "Status": "Aktiv",
        "Start": "2026-11-01",
        "Priorität": prio,
        **kw,
    }


def rule(cid: str, **kw: Any) -> dict:
    return {"id": "recR" + cid, "Kampagne": [cid], "Aktiv": True, **kw}


def build(firmen: list, anzeigen: list, leads: list, campaigns: list, rules: list) -> Any:
    args = ", ".join(json.dumps(x, ensure_ascii=False) for x in (firmen, anzeigen, leads))
    opts = json.dumps({"now": NOW, "campaigns": campaigns, "leadRules": rules}, ensure_ascii=False)
    return run_node(LIB + f"\nreturn buildLeadRows({args}, {opts});")


def new_campaign(campaigns: list, rules: list, anzeigen: list | None = None, **firm: Any) -> Any:
    r = build([firma(**firm)], anzeigen or [ad()], [], campaigns, rules)
    assert len(r["create"]) == 1, r
    return r["create"][0].get("Kampagne")


def test_highest_priority_wins() -> None:
    cs = [camp("recKB", 2), camp("recKA", 1), camp("recKC")]
    assert new_campaign(cs, [rule("recKA"), rule("recKB")]) == ["recKA"]


def test_tie_and_missing_priority() -> None:
    cs = [camp("recKB", None), camp("recKZ", 1), camp("recKA", 1)]
    assert new_campaign(cs, [rule(c["id"]) for c in cs]) == ["recKA"]
    assert new_campaign([camp("recKB", None)], [rule("recKB")]) == ["recKB"]


@pytest.mark.parametrize(
    "changes",
    [
        {"Status": "Entwurf"},
        {"Status": "Pausiert"},
        {"Status": "Beendet"},
        {"Status": "Test"},
        {"Start": "2026-12-02"},
        {"Start": None},
        {"Ende": "2026-11-30"},
    ],
)
def test_closed_campaign_gets_no_leads(changes: dict) -> None:
    assert new_campaign([camp("recKA", **changes)], [rule("recKA")]) is None


def test_test_campaign_only_for_test_data() -> None:
    cs = [camp("recKA", Status="Test")]
    assert new_campaign(cs, [rule("recKA")], Testdaten=True) == ["recKA"]


def test_campaign_without_active_rule_gets_no_leads() -> None:
    assert new_campaign([camp("recKA")], []) is None
    assert new_campaign([camp("recKA")], [rule("recKA", Aktiv=False)]) is None
    assert new_campaign([camp("recKA")], [rule("recKOTHER")]) is None


def test_rule_sources_must_match_online_posting() -> None:
    cs = [camp("recKA", 1), camp("recKB", 2)]
    rules = [rule("recKA", Quellen=["indeed"]), rule("recKB", Quellen=["stepstone", "indeed"])]
    assert new_campaign(cs, rules) == ["recKB"]  # Anzeige ist auf StepStone


@pytest.mark.parametrize(
    ("von", "bis", "expected"), [(None, 30, True), (0, 5, False), (7, None, False), (5, 7, True)]
)
def test_rule_age_window(von: Any, bis: Any, expected: bool) -> None:
    # Anzeige vom 2026-11-25, heute 2026-12-01 → 6 Tage alt
    r = rule("recKA", **{"Anzeige Alter von Tage": von, "Anzeige Alter bis Tage": bis})
    assert (new_campaign([camp("recKA")], [r]) == ["recKA"]) is expected


def existing(**kw: Any) -> dict:
    return {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Firmen-Schlüssel": "testmuster", **kw}


def test_existing_lead_keeps_its_campaign() -> None:
    cs = [camp("recKA", 1), camp("recKB", 2)]
    r = build([firma()], [ad()], [existing(Kampagne=["recKB"])], cs, [rule("recKA"), rule("recKB")])
    assert "Kampagne" not in r["update"][0]


def test_existing_lead_without_campaign_gets_one() -> None:
    r = build([firma()], [ad()], [existing()], [camp("recKA")], [rule("recKA")])
    assert r["update"][0]["Kampagne"] == ["recKA"]


def test_no_fitting_campaign_leaves_field_untouched() -> None:
    r = build([firma()], [ad()], [existing()], [], [])
    assert "Kampagne" not in r["update"][0]
    r = build([firma()], [ad()], [], [], [])
    assert "Kampagne" not in r["create"][0]


def test_duplicate_protection_is_global() -> None:
    """Dubletten-Schutz über alle Kampagnen: Lead einer anderen Kampagne wird gefunden."""
    lead = {"id": "recL9", "Telefon": "+49300000001", "Kampagne": ["recKB"]}
    r = build(
        [firma(**{"Firmen-Schlüssel": "anders"})], [ad()], [lead], [camp("recKA")], [rule("recKA")]
    )
    assert not r["create"] and r["update"][0]["id"] == "recL9" and "Kampagne" not in r["update"][0]


def test_duplicate_protection_by_company_key_is_global() -> None:
    """Dubletten-Schutz über den Firmen-Schlüssel: Der Lead einer anderen Kampagne wird gefunden,
    auch ohne Verknüpfung zur Firma und mit anderer Telefonnummer."""
    lead = {
        "id": "recL9",
        "Firmen-Schlüssel": "testmuster",
        "Telefon": "+49300000099",
        "Kampagne": ["recKB"],
    }
    r = build([firma("recF2")], [ad(fid="recF2")], [lead], [camp("recKA")], [rule("recKA")])
    assert not r["create"] and r["update"][0]["id"] == "recL9" and "Kampagne" not in r["update"][0]


def test_company_dnc_blocks_lead_of_another_campaign() -> None:
    """DNC an der Firma sperrt auch den Lead, der schon in einer anderen Kampagne steht."""
    r = build(
        [firma(DNC=True)],
        [ad()],
        [existing(Kampagne=["recKB"])],
        [camp("recKA")],
        [rule("recKA")],
    )
    upd = r["update"][0]
    assert upd["Eligibility Status"] == "blocked" and "Kampagne" not in upd
    assert "dnc" in upd["Eligibility Gründe"].split("\n")


def test_dnc_blocks_in_every_campaign() -> None:
    r = build(
        [firma()],
        [ad()],
        [existing(DNC=True, Kampagne=["recKB"])],
        [camp("recKA")],
        [rule("recKA")],
    )
    assert r["update"][0]["Eligibility Status"] == "blocked"
    r = build([firma(DNC=True)], [ad()], [], [camp("recKA")], [rule("recKA")])
    assert not r["create"] and r["skipped"]


def test_existing_test_lead_gets_test_campaign() -> None:
    """Graphify (PR #270): Testdaten nur am Lead zählt für Test-Kampagnen."""
    lead = existing(Testdaten=True)
    r = build([firma()], [ad()], [lead], [camp("recKA", Status="Test")], [rule("recKA")])
    assert r["update"][0]["Kampagne"] == ["recKA"]
    r = build([firma()], [ad()], [existing()], [camp("recKA", Status="Test")], [rule("recKA")])
    assert "Kampagne" not in r["update"][0]


def test_real_firm_matched_to_test_lead_by_phone_is_not_test() -> None:
    """Graphify (PR #276): Treffer nur über Telefon macht eine echte Firma nicht zu Testdaten."""
    lead = {"id": "recL9", "Telefon": "+49300000001", "Testdaten": True}
    firm = firma(**{"Firmen-Schlüssel": "anders"})
    r = build([firm], [ad()], [lead], [camp("recKA", Status="Test")], [rule("recKA")])
    assert r["update"][0]["id"] == "recL9" and "Kampagne" not in r["update"][0]
