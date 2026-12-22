"""#215: Jeder Lead in genau einer Kampagne, Priorität entscheidet. Alle Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import SRC_DIR, run_node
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


def test_existing_lead_keeps_its_campaign_with_the_higher_priority() -> None:
    cs = [camp("recKA", 1), camp("recKB", 2)]
    r = build([firma()], [ad()], [existing(Kampagne=["recKA"])], cs, [rule("recKA"), rule("recKB")])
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
    assert not r["create"] and r["update"][0]["id"] == "recL9"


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
    assert not r["create"] and r["update"][0]["id"] == "recL9"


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


# ---- #215: Wechsel „jederzeit nach Priorität“ (Entscheidung Denis, 2026-12-22, 13:28 Uhr) ----

CAMPS = [camp("recKA", 1), camp("recKB", 2)]
RULES = [rule("recKA"), rule("recKB")]
LATER = "2026-12-03T09:00:00.000Z"  # nach NOW (2026-12-01)


def move(lead: dict, campaigns: Any = None, rules: Any = None, **kw: Any) -> dict:
    """Ein Lauf mit einem Lead in recKB; gibt seine Zeile zurück."""
    r = build(
        kw.get("firmen") or [firma()],
        kw.get("anzeigen") or [ad()],
        [existing(**({"Kampagne": ["recKB"]} | lead))],
        CAMPS if campaigns is None else campaigns,
        RULES if rules is None else rules,
    )
    assert not r["create"] and len(r["update"]) == 1, r
    return r["update"][0]


@pytest.mark.parametrize(
    "lead",
    [
        {"Status": "new"},
        {"Status": "reached", "Nächster Schritt": "callback_agreed", "Rückruf am": LATER},
        {"Status": "second_call_scheduled", "Nächster Schritt": "second_appointment_booked"},
        {"Status": "proposal_pending"},
        {"Status": "negotiating"},
        {"Status": "new", "Reserviert bis": "2026-12-01T08:00:00.000Z"},  # Reservierung vorbei
    ],
)
def test_lead_moves_to_the_campaign_with_the_higher_priority(lead: dict) -> None:
    upd = move(lead)
    assert upd["Kampagne"] == ["recKA"] and upd["Eligibility Status"] == "eligible"
    # alles andere am Lead bleibt: Rückruf, Status, Freigabe, Versuche, Anzeige
    for field in ("Status", "Nächster Schritt", "Rückruf am", "Wählbar", "Versuche", "Anzeige"):
        assert field not in upd


@pytest.mark.parametrize(
    "lead",
    [
        {"DNC": True},
        {"Status": "dnc"},
        {"Status": "reached", "Reserviert bis": "2026-12-01T09:20:00.000Z"},  # Anruf läuft
        {"Status": "payment_pending"},
        {"Status": "paid"},
        {"Status": "onboarding_pending"},
        # abgeschlossen: zurück geht es nur über die Wiederansprache (#501)
        {"Status": "fulfilled"},
        {"Status": "closed_lost"},
        {"Status": "no_fit"},
        {"Status": "inactive"},
    ],
)
def test_lead_that_never_moves(lead: dict) -> None:
    assert "Kampagne" not in move(lead)


def test_company_dnc_never_moves() -> None:
    upd = move({}, firmen=[firma(DNC=True)])
    assert "Kampagne" not in upd and upd["Eligibility Status"] == "blocked"


def test_equal_priority_is_no_reason_to_move() -> None:
    cs = [camp("recKA", 2), camp("recKB", 2)]
    assert "Kampagne" not in move({}, cs)
    # passt die eigene Kampagne nicht mehr, zählt der Gleichstand nicht
    assert move({}, cs, [rule("recKA"), rule("recKB", Quellen=["indeed"])])["Kampagne"] == ["recKA"]


@pytest.mark.parametrize("changes", [{"Status": "Beendet"}, {"Ende": "2026-11-30"}])
def test_lead_of_a_closed_campaign_moves_also_to_a_lower_priority(changes: dict) -> None:
    cs = [camp("recKA", 3), camp("recKB", 2, **changes)]
    assert move({}, cs)["Kampagne"] == ["recKA"]
    assert "Kampagne" not in move({}, [cs[1]])  # keine andere Kampagne: bleibt


def test_real_lead_never_moves_to_a_test_campaign() -> None:
    cs = [camp("recKA", 1, Status="Test"), camp("recKB", 2)]
    assert "Kampagne" not in move({}, cs)
    assert move({"Testdaten": True}, cs)["Kampagne"] == ["recKA"]


def test_move_uses_the_rule_of_the_new_campaign() -> None:
    rules = [rule("recKA", Regel="Neu"), rule("recKB", Regel="Alt")]
    assert move({}, rules=rules)["Regel-Version"].endswith("/ regel Neu")


def test_move_of_a_negotiating_lead_uses_the_rule_that_fits_today() -> None:
    """Zwei Regeln der neuen Kampagne: Die erste passt nur nach dem Alter beim Abruf (6 Tage), heute
    ist die Anzeige 11 Tage alt. Es zählt die zweite, mit der der Wechsel begründet ist."""
    first = rule("recKA", id="recR1", Regel="A eng", **{"Anzeige Alter bis Tage": 7})
    first["Anrufbar Tage nach Abruf"] = 30
    rules = [first, rule("recKA", id="recR2", Regel="B weit"), rule("recKB")]
    seen = "2026-11-26T09:00:00+01:00"
    ads = [ad(**{"Veröffentlicht am": "2026-11-20", "Abgerufen am": seen, "Zuletzt gesehen": seen})]
    upd = move({"Status": "negotiating"}, rules=rules, anzeigen=ads)
    assert upd["Kampagne"] == ["recKA"] and upd["Regel-Version"].endswith("/ regel B weit")


def test_move_never_takes_a_callable_lead_into_review() -> None:
    """Ohne Veröffentlichungsdatum müsste recKA prüfen lassen; in recKB ist der Lead anrufbar."""
    old = rule("recKA", **{"Anzeige Alter von Tage": 90, "Anrufbar Tage nach Abruf": 30})
    ads = [ad(**{"Veröffentlicht am": ""})]
    upd = move({}, rules=[old, rule("recKB")], anzeigen=ads)
    assert "Kampagne" not in upd and upd["Eligibility Status"] == "eligible"


def test_training_ad_alone_does_not_move_a_lead() -> None:
    fresh = rule("recKA", **{"Anzeige Alter bis Tage": 3})
    ads = [
        ad(),
        ad("recA2", Titel="Ausbildung zum Kaufmann", **{"Veröffentlicht am": "2026-11-30"}),
    ]
    assert "Kampagne" not in move({}, rules=[fresh, rule("recKB")], anzeigen=ads)
    ads[1]["Titel"] = "Lagerist (m/w/d)"
    assert move({}, rules=[fresh, rule("recKB")], anzeigen=ads)["Kampagne"] == ["recKA"]


@pytest.mark.parametrize("order", [1, -1])
def test_twin_companies_move_a_lead_only_together(order: int) -> None:
    """Zwei Firmen-Datensätze, ein Lead: das Ergebnis hängt nicht an der Reihenfolge."""
    firms = [firma("recF1"), firma("recF2")][::order]
    lead = {"Firma (Datensatz)": []}
    both = [ad("recA1", "recF1"), ad("recA2", "recF2")]
    assert move(lead, firmen=firms, anzeigen=both)["Kampagne"] == ["recKA"]
    only_f1 = [rule("recKA", Quellen=["indeed"]), rule("recKB")]
    mixed = [ad("recA1", "recF1", Quelle="indeed"), ad("recA2", "recF2")]
    assert "Kampagne" not in move(lead, rules=only_f1, firmen=firms, anzeigen=mixed)
    dnc = [firma("recF1", DNC=True), firma("recF2", **{"PLZ": "10115"})][::order]
    assert "Kampagne" not in move(lead, firmen=dnc, anzeigen=both)


def test_workflow_reads_the_reservation() -> None:
    src = (SRC_DIR / "leads-aus-firmen.ts").read_text(encoding="utf-8")
    fields = src.split("name: 'Leads lesen'")[1].split("fields: [")[1].split("]")[0]
    assert "'Reserviert bis'" in fields and "'Kampagne'" in fields


def test_requested_inbound_call_keeps_its_release() -> None:
    # #639: Der nächtliche Lauf nimmt die Freigabe eines gewünschten Anrufs nicht zurück.
    lead = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Status": "reached",
        "Nächster Schritt": "callback_agreed",
        "Rückruf am": "2026-12-10T10:00:00+01:00",
        "Eligibility Gründe": "inbound_requested",
    }

    def status(firm: dict | None = None, **changes: Any) -> tuple[str, str]:
        r = build([firma(**(firm or {}))], [], [lead | changes], [], [])
        return r["update"][0]["Eligibility Status"], r["update"][0]["Eligibility Gründe"]

    assert status() == ("eligible", "inbound_requested")
    row = build([firma()], [], [lead], [], [])["update"][0]
    assert "Rechtsgrundlage" not in row  # eine eingetragene bleibt stehen
    termin = {"Status": "second_call_scheduled", "Nächster Schritt": "second_appointment_booked"}
    assert status(**termin) == ("eligible", "inbound_requested")
    # nach dem Gespräch bleibt der Status stehen, die Freigabe nicht
    assert status(**termin | {"Nächster Schritt": "material_promised"})[0] == "blocked"
    assert status(**{"Eligibility Gründe": ""})[0] == "blocked"
    assert status(**{"Nächster Schritt": "offer_promised"})[0] == "blocked"
    assert status(**{"Prüfung Entscheidung": "abgelehnt"})[0] == "blocked"
    assert status(DNC=True)[0] == "blocked"
    assert status({"DNC": True})[0] == "blocked"

    # ausgeschlossene Firma: ein Mensch ruft an, der Grund bleibt sichtbar
    for firm, reason in (
        ({"Größe": "über 5.000"}, "size_out_of_range"),
        ({"Name": "TEST Zeitarbeit GmbH"}, "excluded_personaldienstleister"),
    ):
        row = build([firma(**firm)], [], [lead | {"Wählbar": True}], [], [])["update"][0]
        assert row["Eligibility Status"] == "blocked" and reason in row["Eligibility Gründe"]
        assert "inbound_requested" not in row["Eligibility Gründe"]
        assert row["Wählbar"] is False and "ausgeschlossene Firma" in row["Fehlernotiz"]
    assert "Wählbar" not in build([firma()], [], [lead], [], [])["update"][0]
    # eine ältere Notiz bleibt stehen, z. B. der Wunsch nach einem Menschen (#637)
    noted = lead | {"Fehlernotiz": "Person möchte einen Menschen sprechen"}
    row = build([firma(**{"Größe": "über 5.000"})], [], [noted], [], [])["update"][0]
    assert row["Fehlernotiz"].startswith("Person möchte einen Menschen sprechen\n")
