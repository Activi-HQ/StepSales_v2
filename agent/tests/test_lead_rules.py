"""#216: Lead-Regeln je Kampagne als Parameter der Eligibility. Alle Daten fiktiv."""

from __future__ import annotations

from typing import Any

import pytest
from test_lead_campaign import build, camp, rule
from test_lead_creation import ad, firma


def lead_of(
    rules: list, anzeigen: list | None = None, campaigns: list | None = None, **firm: Any
) -> dict:
    """Ein Lauf mit einer Firma; gibt den neuen Lead oder den Grund fürs Überspringen zurück."""
    r = build([firma(**firm)], anzeigen or [ad()], [], campaigns or [camp("recKA")], rules)
    if r["create"]:
        return r["create"][0]
    return {"skipped": r["skipped"][0]["reasons"]}


def test_without_rule_defaults_unchanged() -> None:
    lead = lead_of([])
    assert lead["Eligibility Status"] == "eligible" and "Kampagne" not in lead
    assert lead["Regel-Version"].startswith("eligibility 2026-12-10.1 / lead-core ")
    assert "/ regel" not in lead["Regel-Version"]


def test_rule_named_in_regel_version() -> None:
    lead = lead_of([rule("recKA", Regel="TEST Regel Pflege")])
    assert lead["Kampagne"] == ["recKA"] and lead["Regel-Version"].endswith(
        " / regel TEST Regel Pflege"
    )


@pytest.mark.parametrize(
    ("changes", "fits"),
    [
        ({"Firmengröße bis": 49}, False),  # Firma 50-249
        ({"Firmengröße von": 250}, False),
        ({"Firmengröße von": 10, "Firmengröße bis": 500}, True),
        ({"Max Anzeigen je Firma": 0}, False),
        ({"Max Anzeigen je Firma": 1}, True),
    ],
)
def test_size_and_postings_decide_fit(changes: dict, fits: bool) -> None:
    lead = lead_of([rule("recKA", **changes)])
    assert ("Kampagne" in lead) is fits


def test_rule_widens_size_range() -> None:
    """Größere Firma: ohne Regel blockiert, mit Regel bis 999 passend."""
    assert "size_out_of_range" in lead_of([], **{"Größe": "250-999"})["skipped"]
    lead = lead_of([rule("recKA", **{"Firmengröße bis": 999})], **{"Größe": "250-999"})
    assert lead["Eligibility Status"] == "eligible" and lead["Kampagne"] == ["recKA"]


def test_rule_max_postings_widens_default() -> None:
    many = [ad(f"recA{i}", Titel=f"Rolle {i} (m/w/d)") for i in range(10)]
    assert "excluded_zu_viele_anzeigen" in lead_of([], anzeigen=many)["skipped"]
    lead = lead_of([rule("recKA", **{"Max Anzeigen je Firma": 12})], anzeigen=many)
    assert lead["Eligibility Status"] == "eligible"


def test_rule_max_age_controls_data_too_old() -> None:
    """Strengere Regel: zuletzt gesehen vor 1 Tag, erlaubt 0 Tage → data_too_old.
    Weiter als 14 Tage bringt nichts: „aktiv am Rekrutieren“ (14 Tage) bleibt global."""
    assert lead_of([rule("recKA")])["Eligibility Status"] == "eligible"
    strict = rule("recKA", **{"Anzeige Alter bis Tage": 0})
    assert "Kampagne" not in lead_of([strict])  # neue Firma passt nicht zur Regel
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], [ad()], [existing], [camp("recKA")], [strict])["update"][0]
    assert upd["Eligibility Status"] == "blocked" and "data_too_old" in upd["Eligibility Gründe"]
    old = "2026-10-15T09:00:00+01:00"
    stale = [ad(**{"Zuletzt gesehen": old, "Abgerufen am": old, "Veröffentlicht am": "2026-10-15"})]
    reasons = lead_of([rule("recKA", **{"Anzeige Alter bis Tage": 60})], anzeigen=stale)["skipped"]
    assert reasons == ["not_active_recruiting"]


def test_extra_exclusions_only_add() -> None:
    """Neue Firma: Regel passt wegen des Ausschlusses nicht, also keine Kampagne.
    Bekannter Lead der Kampagne: blockiert mit excluded_kampagne."""
    r = rule("recKA", **{"Zusätzliche Ausschlüsse": "Muster\n"})
    assert "Kampagne" not in lead_of([r])
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], [ad()], [existing], [camp("recKA")], [r])["update"][0]
    assert upd["Eligibility Status"] == "blocked"
    assert "excluded_kampagne" in upd["Eligibility Gründe"]


@pytest.mark.parametrize(
    "name",
    [
        "TEST Rechtsanwälte Muster",
        "TEST Notariat Muster",
        "Stadt Teststadt",
        "TEST Zeitarbeit GmbH",
    ],
)
def test_hard_exclusions_stay_global(name: str) -> None:
    """Auch die weiteste Regel hebt harte Ausschlüsse (Rechtsanwälte, Notare, …) nicht auf."""
    wide = rule(
        "recKA",
        **{
            "Firmengröße von": 0,
            "Firmengröße bis": 100000,
            "Max Anzeigen je Firma": 1000,
            "Anzeige Alter bis Tage": 1000,
        },
    )
    reasons = lead_of([wide], **{"Name": name})["skipped"]
    assert any(x.startswith("excluded_") for x in reasons), reasons


def test_dnc_and_sources_stay_global() -> None:
    wide = rule("recKA", **{"Firmengröße bis": 100000})
    assert "dnc" in lead_of([wide], DNC=True)["skipped"]
    bad = [ad(Quelle="linkedin")]
    assert "source_not_permitted" in lead_of([wide], anzeigen=bad)["skipped"]


def test_invalid_numbers_fall_back_to_defaults() -> None:
    r = rule("recKA", **{"Firmengröße bis": -5, "Max Anzeigen je Firma": "9"})
    lead = lead_of([r])
    assert lead["Eligibility Status"] == "eligible" and lead["Kampagne"] == ["recKA"]


def test_existing_lead_uses_its_campaign_rule() -> None:
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKB"]}
    rules = [rule("recKB", **{"Firmengröße bis": 999})]
    r = build([firma(**{"Größe": "250-999"})], [ad()], [existing], [camp("recKA")], rules)
    upd = r["update"][0]
    assert upd["Eligibility Status"] == "eligible" and "/ regel" in upd["Regel-Version"]
    assert "Kampagne" not in upd


def test_first_fitting_rule_of_campaign_wins_by_name() -> None:
    rules = [
        rule("recKA", Regel="B weit", **{"Firmengröße bis": 999}),
        rule("recKA", Regel="A eng"),
    ]
    lead = lead_of(rules)
    assert lead["Regel-Version"].endswith(" / regel A eng")


def test_rule_min_age_blocks_existing_lead() -> None:
    """Graphify (PR #275): „Anzeige Alter von Tage“ wirkt auch in der Eligibility."""
    young = rule("recKA", **{"Anzeige Alter von Tage": 10})  # Anzeige ist 6 Tage alt
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], [ad()], [existing], [camp("recKA")], [young])["update"][0]
    assert upd["Eligibility Status"] == "blocked" and "anzeige_zu_neu" in upd["Eligibility Gründe"]
    ok = rule("recKA", **{"Anzeige Alter von Tage": 5})
    upd = build([firma()], [ad()], [existing], [camp("recKA")], [ok])["update"][0]
    assert upd["Eligibility Status"] == "eligible"


def test_extra_exclusion_moves_company_to_next_campaign() -> None:
    """Graphify (PR #275): Ausschluss gehört zur Zuordnung; die nächste Kampagne nimmt die Firma."""
    rules = [rule("recKA", **{"Zusätzliche Ausschlüsse": "Muster"}), rule("recKB")]
    lead = lead_of(rules, campaigns=[camp("recKA", 1), camp("recKB", 2)])
    assert lead["Kampagne"] == ["recKB"] and lead["Eligibility Status"] == "eligible"


def test_each_exclusion_line_counts() -> None:
    """Graphify (PR #275): mehrere Zeilen sind einzelne Begriffe, nicht ein Satz."""
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    r = rule("recKA", **{"Zusätzliche Ausschlüsse": "Beispiel\nMuster\nNochwas"})
    upd = build([firma()], [ad()], [existing], [camp("recKA")], [r])["update"][0]
    assert "excluded_kampagne" in upd["Eligibility Gründe"]


def test_wider_rule_overrides_saved_too_many_postings_flag() -> None:
    """Graphify (PR #275): weitere Regel hebt das TheirStack-Flag zu_viele_anzeigen auf."""
    flagged = {"Ausschlüsse": ["zu_viele_anzeigen"]}
    assert "excluded_zu_viele_anzeigen" in lead_of([], **flagged)["skipped"]
    lead = lead_of([rule("recKA", **{"Max Anzeigen je Firma": 50})], **flagged)
    assert lead["Eligibility Status"] == "eligible"
    same = lead_of([rule("recKA", **{"Max Anzeigen je Firma": 9})], **flagged)
    assert "excluded_zu_viele_anzeigen" in same["skipped"]


def test_rule_without_age_uses_default_30_days_for_fit() -> None:
    """Graphify (PR #275): Regel ohne Alter nimmt keine Firma mit zu alter Anzeige."""
    old = "2026-10-15T09:00:00+01:00"
    stale = [ad(**{"Zuletzt gesehen": old, "Abgerufen am": old, "Veröffentlicht am": "2026-10-15"})]
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"]}
    r = build([firma()], stale, [existing], [camp("recKA")], [rule("recKA")])
    assert "Kampagne" not in r["update"][0]
