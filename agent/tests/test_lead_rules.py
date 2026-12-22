"""#216: Lead-Regeln je Kampagne als Parameter der Eligibility. Alle Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import SRC_DIR, run_node
from test_lead_campaign import build, camp, rule
from test_lead_creation import LIB, NOW, ad, firma

SPERRLISTE = json.loads((SRC_DIR.parent / "config" / "sperrliste.json").read_text(encoding="utf-8"))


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
    assert lead["Regel-Version"].startswith("eligibility ")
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


@pytest.mark.parametrize(
    ("group", "term"),
    [("personaldienstleister", "Randstad"), ("konzern_verbund", "EDEKA")],
)
def test_blocklist_stays_global_with_widest_rule(group: str, term: str) -> None:
    """Die Sperrliste (config/sperrliste.json) gilt auch mit der weitesten Regel.
    „Leads aus Firmen“ gibt sie als opts.blocklist an buildLeadRows; eine Lead-Regel hat kein Feld,
    das sie abschaltet."""
    assert term in SPERRLISTE[group]
    name = f"TEST {term} Nord GmbH"
    wide = rule(
        "recKA",
        **{
            "Firmengröße von": 0,
            "Firmengröße bis": 100000,
            "Max Anzeigen je Firma": 1000,
            "Anzeige Alter bis Tage": 1000,
            "Zusätzliche Ausschlüsse": "",
        },
    )
    # Gegenprobe ohne Sperrliste: Der Name allein löst keinen harten Ausschluss aus.
    assert lead_of([wide], Name=name)["Kampagne"] == ["recKA"]

    def run(leads: list) -> Any:
        rows = ([firma(Name=name)], [ad()], leads)
        args = ", ".join(json.dumps(x, ensure_ascii=False) for x in rows)
        opts: dict[str, Any] = {"now": NOW, "campaigns": [camp("recKA")], "leadRules": [wide]}
        opts["blocklist"] = {k: SPERRLISTE[k] for k in ("personaldienstleister", "konzern_verbund")}
        js_opts = json.dumps(opts, ensure_ascii=False)
        return run_node(LIB + f"\nreturn buildLeadRows({args}, {js_opts});")

    r = run([])
    assert not r["create"] and f"excluded_{group}" in r["skipped"][0]["reasons"]
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = run([existing])["update"][0]
    assert upd["Eligibility Status"] == "blocked"
    assert f"excluded_{group}" in upd["Eligibility Gründe"].split("\n")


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


def test_saved_too_many_postings_flag_stays_with_wider_rule() -> None:
    """Graphify (PR #275): TheirStack-Flag bleibt auch bei weiterer Regel."""
    flagged = {"Ausschlüsse": ["zu_viele_anzeigen"]}
    wide = lead_of([rule("recKA", **{"Max Anzeigen je Firma": 50})], **flagged)
    assert "excluded_zu_viele_anzeigen" in wide["skipped"]


def test_rule_without_age_uses_default_30_days_for_fit() -> None:
    """Graphify (PR #275): Regel ohne Alter nimmt keine Firma mit zu alter Anzeige."""
    old = "2026-10-15T09:00:00+01:00"
    stale = [ad(**{"Zuletzt gesehen": old, "Abgerufen am": old, "Veröffentlicht am": "2026-10-15"})]
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"]}
    r = build([firma()], stale, [existing], [camp("recKA")], [rule("recKA")])
    assert "Kampagne" not in r["update"][0]


# ---- #215: „Anrufbar Tage nach Abruf“ trennt Alter der Anzeige und Frist nach dem Abruf ----

CALLABLE = "Anrufbar Tage nach Abruf"


def seen_ad(published: str, seen_day: str) -> list:
    """Eine Anzeige, veröffentlicht am Tag `published`, zuletzt gesehen am Tag `seen_day`."""
    seen = seen_day + "T09:00:00+01:00"
    return [ad(**{"Veröffentlicht am": published, "Abgerufen am": seen, "Zuletzt gesehen": seen})]


def k1(**kw: Any) -> dict:
    return rule("recKA", **{"Anzeige Alter bis Tage": 14, **kw})


def k2(**kw: Any) -> dict:
    return rule("recKA", **{"Anzeige Alter von Tage": 90, "Anzeige Alter bis Tage": 180, **kw})


def test_lead_drops_out_when_the_age_limit_has_passed() -> None:
    """Entscheidung Denis, 2026-12-22: Beim Abruf 3 Tage alt, heute (2026-12-01) 21 Tage: Die Regel
    erlaubt 14, der Lead scheidet aus, auch wenn „Anrufbar Tage nach Abruf“ noch läuft."""
    ads = seen_ad("2026-11-10", "2026-11-13")
    assert "Kampagne" not in lead_of([k1(**{CALLABLE: 30})], anzeigen=ads)
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], ads, [existing], [camp("recKA")], [k1(**{CALLABLE: 30})])["update"][0]
    assert upd["Eligibility Status"] == "blocked"
    assert upd["Eligibility Gründe"] == "anzeige_zu_alt"
    # am 14. Tag gilt die Regel noch
    ok = lead_of([k1(**{CALLABLE: 30})], anzeigen=seen_ad("2026-11-17", "2026-11-18"))
    assert ok["Kampagne"] == ["recKA"] and ok["Eligibility Status"] == "eligible"


@pytest.mark.parametrize("extra", [{}, {CALLABLE: 30}])
def test_example_of_the_decision_ad_still_online_but_20_days_old(extra: dict) -> None:
    """Beispiel aus der Frage an Denis: höchstens 14 Tage, Anzeige 20 Tage alt, noch online."""
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    ads = seen_ad("2026-11-11", "2026-11-30")
    upd = build([firma()], ads, [existing], [camp("recKA")], [k1(**extra)])["update"][0]
    assert upd["Eligibility Status"] == "blocked"
    assert "anzeige_zu_alt" in upd["Eligibility Gründe"].split("\n")
    # ein Lead ohne Kampagne hat keine Regel und damit kein Höchstalter
    free = build([firma()], ads, [{**existing, "Kampagne": []}], [], [])["update"][0]
    assert free["Eligibility Status"] == "eligible"


@pytest.mark.parametrize(
    ("lead", "status"),
    [
        ({"Nächster Schritt": "callback_agreed", "Rückruf am": "2026-12-03T09:00:00Z"}, "eligible"),
        ({"Status": "second_call_scheduled"}, "eligible"),
        ({"Status": "proposal_pending"}, "eligible"),
        ({"Status": "negotiating"}, "eligible"),
        ({"Status": "verbally_closed"}, "eligible"),
        ({"Status": "payment_pending"}, "eligible"),
        ({"Reserviert bis": "2026-12-01T09:20:00Z"}, "eligible"),
        ({"Status": "reached"}, "blocked"),
        ({"Status": "qualified"}, "blocked"),
        ({"Nächster Schritt": "callback_agreed"}, "blocked"),  # ohne Termin
        (
            {"Nächster Schritt": "callback_agreed", "Rückruf am": "2026-12-03", "DNC": True},
            "blocked",
        ),
    ],
)
@pytest.mark.parametrize("extra", [{}, {CALLABLE: 30}])
def test_agreed_calls_and_open_offers_survive_the_age_limit(
    lead: dict, status: str, extra: dict
) -> None:
    """Annahme, offen für Denis: Vereinbartes scheidet nicht aus, wenn die Anzeige altert."""
    base = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"], "Status": "new"}
    ads = seen_ad("2026-11-15", "2026-11-25")
    # recKB mit niedrigerer Priorität passt, nimmt den vereinbarten Rückruf aber nicht weg
    camps = [camp("recKA", 1), camp("recKB", 2)]
    rules = [k1(**extra), rule("recKB")]
    upd = build([firma()], ads, [{**base, **lead}], camps[:1], rules)["update"][0]
    assert upd["Eligibility Status"] == status
    both = build([firma()], ads, [{**base, **lead}], camps, rules)["update"][0]
    moves = status == "blocked" and "DNC" not in lead
    assert both.get("Kampagne") == (["recKB"] if moves else None)


def test_lead_too_old_for_one_campaign_moves_to_the_one_for_old_ads() -> None:
    """Beide Entscheidungen zusammen: zu alt für recKA, passend für recKB."""
    rules = [k1(**{CALLABLE: 30}), {**k2(**{CALLABLE: 30}), "id": "recRB", "Kampagne": ["recKB"]}]
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    ads = seen_ad("2026-08-20", "2026-11-28")
    camps = [camp("recKA", 1), camp("recKB", 2)]
    upd = build([firma()], ads, [existing], camps, rules)["update"][0]
    assert upd["Kampagne"] == ["recKB"] and upd["Eligibility Status"] == "eligible"


def test_old_ad_campaign_is_callable_beyond_14_days_after_the_fetch() -> None:
    """Kampagne für alte Anzeigen: beim Abruf 120 Tage alt, Abruf vor 20 Tagen."""
    ads = seen_ad("2026-07-14", "2026-11-11")
    lead = lead_of([k2(**{CALLABLE: 30})], anzeigen=ads)
    assert lead["Kampagne"] == ["recKA"] and lead["Eligibility Status"] == "eligible"
    assert lead_of([k2()], anzeigen=ads) == {"skipped": ["not_active_recruiting"]}


def test_callable_days_end_the_lead() -> None:
    """Zuletzt gesehen vor 31 Tagen, erlaubt sind 30: neue Firma bekommt die Kampagne nicht,
    ein Lead der Kampagne wird gesperrt."""
    ads = seen_ad("2026-10-29", "2026-10-31")
    rules = [k1(**{"Anzeige Alter bis Tage": 60, CALLABLE: 30})]
    assert lead_of(rules, anzeigen=ads) == {"skipped": ["data_too_old", "not_active_recruiting"]}
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], ads, [existing], [camp("recKA")], rules)["update"][0]
    assert upd["Eligibility Status"] == "blocked"
    assert "data_too_old" in upd["Eligibility Gründe"]
    assert "not_active_recruiting" in upd["Eligibility Gründe"]
    # am 30. Tag gilt die Frist noch
    assert lead_of(rules, anzeigen=seen_ad("2026-10-29", "2026-11-01"))["Kampagne"] == ["recKA"]


@pytest.mark.parametrize(
    ("published", "fits"),
    [
        ("2026-08-22", True),  # am Tag des Abrufs 90 Tage alt
        ("2026-08-27", False),  # 85 Tage beim Abruf, heute 96: zählt nicht als alt genug
        ("2026-06-04", True),  # heute 180 Tage: die Obergrenze zählt heute (Denis, 2026-12-22)
        ("2026-06-03", False),  # heute 181 Tage, beim Abruf 170
    ],
)
def test_ad_age_counts_on_the_day_it_was_seen(published: str, fits: bool) -> None:
    """Abruf am 2026-11-20, heute 2026-12-01. Das Mindestalter zählt am Tag des Abrufs."""
    lead = lead_of([k2(**{CALLABLE: 30})], anzeigen=seen_ad(published, "2026-11-20"))
    assert (lead.get("Kampagne") == ["recKA"]) is fits


def test_min_age_of_existing_lead_counts_on_the_day_it_was_seen() -> None:
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    young = seen_ad("2026-08-27", "2026-11-20")  # 85 Tage beim Abruf
    rules = [k2(**{CALLABLE: 30})]
    upd = build([firma()], young, [existing], [camp("recKA")], rules)["update"][0]
    assert upd["Eligibility Status"] == "blocked" and "anzeige_zu_neu" in upd["Eligibility Gründe"]


@pytest.mark.parametrize("value", [0, -5, 91, 7.5, "30", None, True])
def test_invalid_callable_days_behave_like_an_empty_field(value: Any) -> None:
    ads = seen_ad("2026-11-10", "2026-11-13")
    assert lead_of([k1(**{CALLABLE: value})], anzeigen=ads) == lead_of([k1()], anzeigen=ads)


def test_rule_without_the_field_is_unchanged() -> None:
    """Ohne das Feld: Alter am Tag der Bewertung, und „Alter bis“ begrenzt die Daten."""
    ads = seen_ad("2026-11-20", "2026-11-22")  # heute 11 Tage alt, vor 9 Tagen gesehen
    assert "Kampagne" not in lead_of([rule("recKA", **{"Anzeige Alter bis Tage": 7})], anzeigen=ads)
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    strict = rule("recKA", **{"Anzeige Alter bis Tage": 7})
    upd = build([firma()], ads, [existing], [camp("recKA")], [strict])["update"][0]
    assert upd["Eligibility Status"] == "blocked" and "data_too_old" in upd["Eligibility Gründe"]


def test_signals_default_window_is_14_days() -> None:
    expr = (
        "['2026-11-17', '2026-11-16'].map((day) => extractSignals("
        "[{source: 'stepstone', source_url: 'https://example.test/a', online: true,"
        " last_seen_at: day + 'T09:00:00+01:00'}],"
        " {now: '2026-12-01T10:00:00+01:00', activeDays: null})"
        ".some((s) => s.id === 'active_recruiting'))"
    )
    assert run_node(LIB + "\nreturn " + expr + ";") == [True, False]


def test_ad_without_publication_date_goes_to_a_human_under_a_minimum_age() -> None:
    """Entscheidung Denis (2026-12-11): Ohne Veröffentlichungsdatum ist nicht belegt, dass die
    Anzeige alt genug ist. Der Lead bekommt die Kampagne und geht in die Prüfung, statt
    auszuscheiden. Eine Regel ohne Mindestalter nimmt ihn wie bisher ohne Prüfung."""
    ads = seen_ad("", "2026-11-20")
    lead = lead_of([k2(**{CALLABLE: 30})], anzeigen=ads)
    assert lead["Kampagne"] == ["recKA"] and lead["Eligibility Status"] == "needs_review"
    assert lead["Eligibility Gründe"] == "ad_age_unknown" and lead["Wählbar"] is False
    fresh = lead_of([k1(**{CALLABLE: 30})], anzeigen=ads)
    assert fresh["Kampagne"] == ["recKA"] and fresh["Eligibility Status"] == "eligible"
    # ohne „Anrufbar Tage nach Abruf“ bleibt es beim alten Verhalten: keine Kampagne
    assert "Kampagne" not in lead_of([k2()], anzeigen=ads)


def test_unknown_ad_age_of_an_existing_lead_and_its_release() -> None:
    ads = seen_ad("", "2026-11-20")
    rules = [k2(**{CALLABLE: 30})]
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}
    upd = build([firma()], ads, [existing], [camp("recKA")], rules)["update"][0]
    assert upd["Eligibility Status"] == "needs_review"
    assert upd["Eligibility Gründe"] == "ad_age_unknown"
    # zu alte Daten sperren weiter, auch wenn das Alter der Anzeige unbekannt ist
    stale = build([firma()], seen_ad("", "2026-10-20"), [existing], [camp("recKA")], rules)
    assert stale["update"][0]["Eligibility Status"] == "blocked"
    # ein Mensch gibt frei (#288): der Lead wird anrufbar
    released = {
        **existing,
        "Eligibility Status": "needs_review",
        "Eligibility Gründe": "ad_age_unknown",
        "Geprüft am": "2026-11-30T10:00:00+01:00",
        "Prüfung Entscheidung": "freigegeben",
        "Prüfung am": "2026-11-30T15:00:00.000Z",
    }
    upd = build([firma()], ads, [released], [camp("recKA")], rules)["update"][0]
    assert upd["Eligibility Status"] == "eligible"


def test_publication_after_the_sighting_counts_as_zero_days() -> None:
    """Graphify (PR #356): Datum ohne Uhrzeit gegen einen Zeitstempel kann −1 Tage ergeben.
    Eine Regel mit „von“ 0 (Vorgabe der Aufnahme-Datei) muss die Anzeige trotzdem nehmen."""
    seen = "2026-11-30T23:30:00+01:00"
    ads = [ad(**{"Veröffentlicht am": "2026-12-01", "Abgerufen am": seen, "Zuletzt gesehen": seen})]
    rules = [
        rule("recKA", **{"Anzeige Alter von Tage": 0, "Anzeige Alter bis Tage": 14, CALLABLE: 30})
    ]
    assert lead_of(rules, anzeigen=ads)["Kampagne"] == ["recKA"]


def test_ad_age_never_uses_today_when_the_rule_counts_at_the_sighting() -> None:
    """Graphify (PR #356): eine Anzeige ohne eigenes „zuletzt gesehen“ zählt am jüngsten Abruf
    der Firma, nicht an heute; ganz ohne Abruf ist das Alter unbekannt."""
    expr = (
        "[adAge([{published_at: '2026-11-10'}, {published_at: '2026-11-01',"
        " last_seen_at: '2026-11-13T09:00:00+01:00'}], '2026-12-01T10:00:00+01:00', true),"
        " adAge([{published_at: '2026-11-10'}], '2026-12-01T10:00:00+01:00', true),"
        " adAge([{published_at: '2026-11-10'}], '2026-12-01T10:00:00+01:00', false)]"
    )
    assert run_node(LIB + "\nreturn " + expr + ";") == [3, None, 21]


def test_ad_age_counts_calendar_days_with_a_time_zone_offset() -> None:
    """Graphify (PR #356): 00:30 Uhr Ortszeit ist in UTC noch der Vortag. Gezählt wird Datum
    gegen Datum, sonst wäre die Anzeige einen Tag zu jung."""
    expr = (
        "[adAge([{published_at: '2026-12-01', last_seen_at: '2026-12-10T00:30:00+01:00'}],"
        " '2026-12-20T10:00:00+01:00', true),"
        " adAge([{published_at: '2026-12-01'}], '2026-12-10T00:30:00+01:00', false)]"
    )
    assert run_node(LIB + "\nreturn " + expr + ";") == [9, 9]


def test_empty_upper_age_keeps_the_default_of_30_days_for_the_fit() -> None:
    """Graphify (PR #356): „Anrufbar Tage nach Abruf“ ersetzt nicht das Höchstalter der Anzeige.
    Ohne „bis“ gilt die Vorgabe 30: eine Anzeige, die heute 31 Tage alt ist, passt nicht."""
    r = rule("recKA", **{CALLABLE: 60})
    assert "Kampagne" not in lead_of([r], anzeigen=seen_ad("2026-10-31", "2026-11-20"))
    assert lead_of([r], anzeigen=seen_ad("2026-11-01", "2026-11-20"))["Kampagne"] == ["recKA"]


def test_upper_age_of_an_existing_lead_at_the_limit_and_without_upper_age() -> None:
    """Genau an der Grenze bleibt der Lead; ohne „bis“ gilt wie bei der Zuordnung die Vorgabe 30."""
    existing = {"id": "recL1", "Firma (Datensatz)": ["recF1"], "Kampagne": ["recKA"]}

    def status(published: str, r: dict, **lead: Any) -> tuple[str, str]:
        ads = seen_ad(published, "2026-11-25")
        upd = build([firma()], ads, [{**existing, **lead}], [camp("recKA")], [r])["update"][0]
        return upd["Eligibility Status"], upd["Eligibility Gründe"]

    limit = k1(**{CALLABLE: 30})
    assert status("2026-11-17", limit)[0] == "eligible"  # heute 14 Tage
    assert status("2026-11-16", limit) == ("blocked", "anzeige_zu_alt")
    empty = rule("recKA", **{CALLABLE: 60})
    assert status("2026-11-01", empty)[0] == "eligible"  # heute 30 Tage
    assert status("2026-10-31", empty) == ("blocked", "anzeige_zu_alt")
    # etwas ist vereinbart: das Alter zählt am Tag des Abrufs (wie vor dem 2026-12-22)
    offer = {"Status": "proposal_pending"}
    assert status("2026-11-11", limit, **offer)[0] == "eligible"  # beim Abruf 14 Tage
    assert status("2026-11-10", limit, **offer) == ("blocked", "anzeige_zu_alt")
