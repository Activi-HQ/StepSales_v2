"""Tests für die Entscheidung der Prüfung in lead-core.js (#288). Alle Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

from n8n_code import SRC_DIR, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
NOW = "2026-12-01T10:00:00+01:00"
LAST_RUN = "2026-11-30T10:00:00+01:00"
AFTER_LAST_RUN = "2026-11-30T15:00:00.000Z"
BEFORE_LAST_RUN = "2026-11-29T15:00:00.000Z"
SIZE = "size_in_ad_text_above_max"
MATCH = "company_match_needs_review"

FIRMA = {
    "id": "recF1",
    "Name": "TEST Muster GmbH",
    "Firmen-Schlüssel": "testmuster",
    "Abgleich": "ok",
}
AD = {
    "id": "recA1",
    "Quelle": "stepstone",
    "Titel": "Kfz-Mechatroniker (m/w/d)",
    "URL": "https://example.test/recA1",
    "Veröffentlicht am": "2026-11-25",
    "Abgerufen am": "2026-11-30T09:00:00+01:00",
    "Zuletzt gesehen": "2026-11-30T09:00:00+01:00",
    "Online": True,
    "Sprache": "de",
    "Kontakt Telefon": "030 0000001",
    "Firma": ["recF1"],
    "Anzeigentext": "Wir vereinen 18 Standorte mit über 1.100 Mitarbeitern unter einem Dach.",
}
SMALL_AD = dict(AD, Anzeigentext="Wir sind ein Team von 20 Mitarbeitern.")


def lead(**fields: Any) -> dict[str, Any]:
    base = {
        "id": "recL1",
        "Firma": "TEST Muster GmbH",
        "Telefon": "+49300000001",
        "Status": "new",
        "Firma (Datensatz)": ["recF1"],
        "Eligibility Status": "needs_review",
        "Eligibility Gründe": SIZE,
        "Geprüft am": LAST_RUN,
    }
    return base | fields


def update(existing: dict[str, Any], ad: dict[str, Any] = AD, firma: dict[str, Any] = FIRMA) -> Any:
    args = ", ".join(json.dumps(x, ensure_ascii=False) for x in ([firma], [ad], [existing]))
    res = run_node(LIB + f"\nreturn buildLeadRows({args}, {{ now: {json.dumps(NOW)} }});")
    assert res["create"] == [] and len(res["update"]) == 1
    return res["update"][0]


def approved(**fields: Any) -> dict[str, Any]:
    return lead(**({"Prüfung Entscheidung": "freigegeben", "Prüfung am": AFTER_LAST_RUN} | fields))


def test_without_decision_the_lead_stays_in_review() -> None:
    row = update(lead())
    assert row["Eligibility Status"] == "needs_review"
    assert row["Eligibility Gründe"] == SIZE
    assert "Prüfung Entscheidung" not in row and "Prüfung Gründe" not in row


def test_fresh_approval_makes_the_lead_eligible_and_records_the_reasons() -> None:
    row = update(approved())
    assert row["Eligibility Status"] == "eligible"
    assert row["Eligibility Gründe"] == "review_approved: " + SIZE
    assert row["Rechtsgrundlage"] == "uwg7_b2b_presumed_consent_job_ad"
    assert row["Prüfung Gründe"] == SIZE
    assert "Prüfung Entscheidung" not in row


def test_approval_holds_on_later_runs() -> None:
    # Die Entscheidung ist älter als der letzte Lauf, die Gründe sind dieselben.
    row = update(
        approved(
            **{
                "Prüfung am": BEFORE_LAST_RUN,
                "Prüfung Gründe": SIZE,
                "Eligibility Status": "eligible",
                "Eligibility Gründe": "review_approved: " + SIZE,
            }
        )
    )
    assert row["Eligibility Status"] == "eligible"
    assert "Prüfung Entscheidung" not in row and "Prüfung Gründe" not in row


def test_new_reason_after_approval_sends_the_lead_back_to_review() -> None:
    firma = dict(FIRMA, Abgleich="needs_review")
    row = update(
        approved(
            **{
                "Prüfung am": BEFORE_LAST_RUN,
                "Prüfung Gründe": SIZE,
                "Eligibility Status": "eligible",
                "Eligibility Gründe": "review_approved: " + SIZE,
            }
        ),
        firma=firma,
    )
    assert row["Eligibility Status"] == "needs_review"
    assert set(row["Eligibility Gründe"].split("\n")) == {SIZE, MATCH}
    assert row["Rechtsgrundlage"] is None
    # Entscheidung geleert, damit ein neuer Klick zählt
    assert row["Prüfung Entscheidung"] is None


def test_approval_covers_only_reasons_shown_at_the_click() -> None:
    # Beim Klick stand nur der Firmen-Abgleich da; die große Zahl kam erst mit diesem Lauf.
    row = update(approved(**{"Eligibility Gründe": MATCH}))
    assert row["Eligibility Status"] == "needs_review"
    assert row["Eligibility Gründe"] == SIZE
    assert row["Prüfung Entscheidung"] is None


def test_second_approval_replaces_the_recorded_reasons() -> None:
    firma = dict(FIRMA, Abgleich="needs_review")
    seen = SIZE + "\n" + MATCH
    row = update(approved(**{"Prüfung Gründe": SIZE, "Eligibility Gründe": seen}), firma=firma)
    assert row["Eligibility Status"] == "eligible"
    assert set(row["Prüfung Gründe"].split("\n")) == {SIZE, MATCH}


def test_approval_older_than_the_last_run_without_recorded_reasons_does_not_count() -> None:
    # Graphify, PR #293 (P1): Seit dem Klick lief schon ein Lauf, festgehalten ist nichts.
    # Was jetzt in den Gründen steht, kann neuer sein als der Klick. Die Freigabe zählt dann nicht.
    row = update(approved(**{"Prüfung am": BEFORE_LAST_RUN}))
    assert row["Eligibility Status"] == "needs_review"
    assert row["Eligibility Gründe"] == SIZE
    assert row["Prüfung Entscheidung"] is None


def test_approval_never_lifts_a_block() -> None:
    row = update(approved(DNC=True))
    assert row["Eligibility Status"] == "blocked"
    assert "dnc" in row["Eligibility Gründe"].split("\n")
    assert "Prüfung Entscheidung" not in row


def test_rejected_lead_stays_blocked() -> None:
    rejected = lead(**{"Prüfung Entscheidung": "abgelehnt", "Prüfung am": AFTER_LAST_RUN})
    row = update(rejected)
    assert row["Eligibility Status"] == "blocked"
    # die Prüfgründe bleiben sichtbar, damit eine spätere Freigabe weiß, was sie abdeckt
    assert row["Eligibility Gründe"] == "review_rejected\n" + SIZE
    assert row["Rechtsgrundlage"] is None
    # auch wenn die Regeln den Lead inzwischen durchlassen würden
    row = update(rejected, ad=SMALL_AD)
    assert row["Eligibility Status"] == "blocked"
    assert row["Eligibility Gründe"] == "review_rejected"


def test_approval_is_idle_when_the_rules_pass_anyway() -> None:
    row = update(approved(**{"Prüfung Gründe": SIZE}), ad=SMALL_AD)
    assert row["Eligibility Status"] == "eligible"
    assert row["Eligibility Gründe"] == ""
    assert "Prüfung Entscheidung" not in row
    # Der Grund ist weg: die Freigabe deckt ihn nicht mehr ab, falls er wiederkommt.
    assert row["Prüfung Gründe"] == ""


def test_the_lead_builder_never_sets_the_dial_switch_on_existing_leads() -> None:
    for existing in (lead(), approved(), lead(**{"Prüfung Entscheidung": "abgelehnt"})):
        assert "Wählbar" not in update(existing)


def test_rejected_then_approved_counts_on_the_first_run_after_the_click() -> None:
    # Graphify, PR #293: nach einer Ablehnung stand nur review_rejected in den Gründen.
    after_rejection = update(lead(**{"Prüfung Entscheidung": "abgelehnt"}))
    row = update(
        approved(
            **{
                "Eligibility Status": after_rejection["Eligibility Status"],
                "Eligibility Gründe": after_rejection["Eligibility Gründe"],
            }
        )
    )
    assert row["Eligibility Status"] == "eligible"
    assert row["Prüfung Gründe"] == SIZE
    assert "Prüfung Entscheidung" not in row


def test_approved_then_rejected_then_approved_again_between_two_runs() -> None:
    # Beim Klick stand der Text der alten Freigabe da.
    row = update(approved(**{"Eligibility Gründe": "review_approved: " + SIZE}))
    assert row["Eligibility Status"] == "eligible"
    assert row["Prüfung Gründe"] == SIZE


def test_rejection_marker_only_when_nothing_else_blocks() -> None:
    # Die Automation "Freigabe nach Ablehnung" verlässt sich darauf: review_rejected steht nur da,
    # wenn allein die Ablehnung sperrt. Bei einer harten Sperre bleibt es bei deren Gründen.
    row = update(lead(**{"Prüfung Entscheidung": "abgelehnt", "DNC": True}))
    assert row["Eligibility Status"] == "blocked"
    reasons = row["Eligibility Gründe"].split("\n")
    assert "dnc" in reasons and "review_rejected" not in reasons


def test_reason_that_disappeared_and_returns_needs_a_new_click() -> None:
    # Graphify, PR #293: freigegeben für einen Grund, der Grund verschwindet, kommt später wieder.
    gone = update(approved(**{"Prüfung am": BEFORE_LAST_RUN, "Prüfung Gründe": SIZE}), ad=SMALL_AD)
    assert gone["Prüfung Gründe"] == ""
    back = update(
        approved(
            **{
                "Prüfung am": BEFORE_LAST_RUN,
                "Prüfung Gründe": gone["Prüfung Gründe"],
                "Eligibility Status": gone["Eligibility Status"],
                "Eligibility Gründe": gone["Eligibility Gründe"],
            }
        )
    )
    assert back["Eligibility Status"] == "needs_review"
    assert back["Prüfung Entscheidung"] is None


def test_recorded_reasons_shrink_to_what_still_applies() -> None:
    firma = dict(FIRMA, Abgleich="needs_review")
    both = SIZE + "\n" + MATCH
    row = update(
        approved(**{"Prüfung am": BEFORE_LAST_RUN, "Prüfung Gründe": both}),
        ad=SMALL_AD,
        firma=firma,
    )
    assert row["Eligibility Status"] == "eligible"
    assert row["Prüfung Gründe"] == MATCH


def test_block_drops_the_recorded_reasons_so_a_later_review_needs_a_new_click() -> None:
    # Graphify, PR #293: Während einer harten Sperre ist nicht bekannt,
    # ob der Prüfgrund weiter besteht.
    old = {"Prüfung am": BEFORE_LAST_RUN, "Prüfung Gründe": SIZE}
    blocked = update(approved(**old, DNC=True))
    assert blocked["Eligibility Status"] == "blocked"
    assert blocked["Prüfung Gründe"] == ""
    assert "Prüfung Entscheidung" not in blocked
    after = update(
        approved(
            **{
                "Prüfung am": BEFORE_LAST_RUN,
                "Prüfung Gründe": blocked["Prüfung Gründe"],
                "Eligibility Status": blocked["Eligibility Status"],
                "Eligibility Gründe": blocked["Eligibility Gründe"],
            }
        )
    )
    assert after["Eligibility Status"] == "needs_review"
    assert after["Prüfung Entscheidung"] is None


def test_decision_time_from_airtable_is_a_full_timestamp() -> None:
    # Graphify fragte nach einem reinen Datum: "Prüfung am" ist in Airtable "zuletzt geändert am"
    # mit Uhrzeit (schema.json). Ein Klick am selben Tag nach dem letzten Lauf gilt als frisch.
    same_day_later = "2026-11-30T09:00:01.000Z"  # LAST_RUN ist 2026-11-30T10:00:00+01:00
    row = update(approved(**{"Prüfung am": same_day_later}))
    assert row["Eligibility Status"] == "eligible"
