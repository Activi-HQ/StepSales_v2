"""Tests für n8n/workflows/src/lib/theirstack-core.js (#254, ADR-0030). Alle Daten fiktiv.

Geprüft werden die Töpfe aus ``Lead-Regeln``, die Aufteilung des Budgets, die Seiten je Abruf und
die festen Grenzen, die eine Eingabe in Airtable nicht aufheben darf.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from n8n_code import N8N_DIR, SRC_DIR, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
TS_PATH = SRC_DIR / "lib" / "theirstack-core.js"
CONFIG_PATH = N8N_DIR / "config" / "theirstack.json"

CAMPAIGNS = [
    {"id": "recKAMP1", "Kampagnen-ID": "K1_TEST"},
    {"id": "recKAMP2", "Kampagnen-ID": "K2_TEST"},
]
TERMS = ["TEST Buchhalter", "TEST Sachbearbeiter"]
SEARCH = {
    "land": "DE",
    "nur_offene": True,
    "nur_direkte_arbeitgeber": True,
    "telefon_im_text": True,
    "ohne_ausgeschlossene_branchen": True,
}
RECEIVERS = ["K2_TEST"]


def call(expr: str) -> Any:
    return run_node(LIB + "\n" + TS_PATH.read_text(encoding="utf-8") + "\nreturn " + expr + ";")


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def rule(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "recREGEL1",
        "Regel": "TEST K1",
        "Kampagne": ["recKAMP1"],
        "Aktiv": True,
        "Scraping aktiv": True,
        "Lieferant": "theirstack",
        "Quellen": ["indeed", "stepstone", "stellenanzeigen"],
        "Anzeige Alter bis Tage": 7,
        "Firmengröße bis": 249,
        "Limit Anzeigen je Lauf": 134,
    }
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def k2(rule_id: str, start: int, end: int, limit: int = 67) -> dict[str, Any]:
    return rule(
        id=rule_id,
        Regel=f"TEST K2 {start}-{end}",
        Kampagne=["recKAMP2"],
        **{
            "Anzeige Alter von Tage": start,
            "Anzeige Alter bis Tage": end,
            "Limit Anzeigen je Lauf": limit,
        },
    )


THREE_RULES = [rule(), k2("recREGEL2", 60, 90), k2("recREGEL3", 91, 180)]


def pots(rules: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
    o = {"terms": TERMS, "search": SEARCH}
    o.update(opts)
    return call(f"theirStackPots({js(rules)}, {js(CAMPAIGNS)}, {js(o)})")


def budget(
    rules: list[dict[str, Any]],
    counts: dict[str, int],
    total: int,
    receivers: list[str] | None = None,
) -> dict[str, Any]:
    o = {"budget": total, "receivers": RECEIVERS if receivers is None else receivers}
    p = {"terms": TERMS, "search": SEARCH}
    return call(
        f"theirStackBudget(theirStackPots({js(rules)}, {js(CAMPAIGNS)}, {js(p)}).pots, "
        f"{js(counts)}, {js(o)})"
    )


def by_key(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["key"]: p for p in result["pots"]}


# Zählung vom 2026-12-10, 00:29 bis 00:32 Uhr (Anzeigen je Topf, vor den Ausschlussregeln).
COUNTS = {
    "K1_TEST|0-7|indeed": 1263,
    "K1_TEST|0-7|stepstone": 4,
    "K1_TEST|0-7|stellenanzeigen": 2,
    "K2_TEST|60-90|indeed": 2110,
    "K2_TEST|60-90|stepstone": 0,
    "K2_TEST|60-90|stellenanzeigen": 0,
    "K2_TEST|91-180|indeed": 4243,
    "K2_TEST|91-180|stepstone": 0,
    "K2_TEST|91-180|stellenanzeigen": 0,
}


# ---------- Töpfe ----------


def test_one_pot_per_rule_and_fundort() -> None:
    res = pots(THREE_RULES)
    assert res["errors"] == []
    assert [p["key"] for p in res["pots"]] == list(COUNTS)
    first = res["pots"][0]
    assert first["campaign_id"] == "recKAMP1"
    assert first["campaign_key"] == "K1_TEST"
    assert first["rule_id"] == "recREGEL1"
    assert first["fundort"] == "indeed"
    assert first["rule_limit"] == 134
    assert first["label"] == "K1_TEST · letzte 7 Tage · indeed"
    assert res["pots"][3]["label"] == "K2_TEST · 60 bis 90 Tage · indeed"


def test_filters_of_a_fresh_pot() -> None:
    f = pots([rule()])["pots"][0]["filters"]
    assert f["job_country_code_or"] == ["DE"]
    assert f["posted_at_max_age_days"] == 7
    assert "posted_at_min_age_days" not in f
    assert f["job_title_or"] == TERMS
    assert f["url_domain_or"] == ["indeed.com"]
    assert f["url_domain_not"] == ["linkedin.com"]
    assert f["company_type"] == "direct_employer"
    assert f["max_employee_count_or_null"] == 249
    assert f["is_closed"] is False
    assert len(f["job_description_pattern_or"]) == 1
    assert "limit" not in f and "page" not in f


def test_filters_of_an_age_window() -> None:
    f = pots([k2("recREGEL2", 60, 90)])["pots"][0]["filters"]
    assert f["posted_at_min_age_days"] == 60
    assert f["posted_at_max_age_days"] == 90


def test_phone_pattern_is_the_one_lead_core_uses_without_the_lookahead() -> None:
    pattern = pots([rule()])["pots"][0]["filters"]["job_description_pattern_or"][0]
    full = call("PHONE_IN_TEXT.source")
    lookahead = r"(?![ \t]+[\/-][ \t]+(?:0|\+))"
    assert lookahead in full
    assert pattern == full.replace(lookahead, "")


def test_no_pattern_sent_uses_syntax_theirstack_rejects() -> None:
    # #641: TheirStack runs RE2; lookaround or a backreference answers every search with 422.
    f = pots([rule()], search={**SEARCH, "ohne_ausbildung_praktikum": True})["pots"][0]["filters"]
    patterns = [p for key, value in f.items() if "_pattern_" in key for p in value]
    assert len(patterns) > 1
    for p in patterns:
        assert not re.search(r"\(\?<?[=!]|\\[1-9]", p), p


@pytest.mark.parametrize(
    "text", ["Tel. 030 1234567 / 0171 2345678", "+49 (0)30 1234567", "Tel.: (030) 123-4567"]
)
def test_search_pattern_finds_every_ad_lead_core_reads_a_phone_from(text: str) -> None:
    pattern = pots([rule()])["pots"][0]["filters"]["job_description_pattern_or"][0]
    assert call(f"phonesInText({json.dumps(text)})")
    assert re.search(pattern, text)


@pytest.mark.parametrize(
    ("setting", "filter_name"),
    [
        ("nur_offene", "is_closed"),
        ("nur_direkte_arbeitgeber", "company_type"),
        ("telefon_im_text", "job_description_pattern_or"),
        ("ohne_ausgeschlossene_branchen", "industry_id_not_or_null"),
    ],
)
def test_search_settings_switch_their_filter_off(setting: str, filter_name: str) -> None:
    f = pots([rule()], search={**SEARCH, setting: False})["pots"][0]["filters"]
    assert filter_name not in f


def test_own_search_terms_replace_the_repo_terms_and_lose_commas() -> None:
    f = pots([rule(Suchbegriffe="TEST Lagerist\n\nTEST Fahrer, Nahverkehr\n")])["pots"][0][
        "filters"
    ]
    assert f["job_title_or"] == ["TEST Lagerist", "TEST Fahrer Nahverkehr"]


def test_size_limit_of_the_rule_and_never_a_lower_bound() -> None:
    f = pots([rule(**{"Firmengröße bis": 100, "Firmengröße von": 10})])["pots"][0]["filters"]
    assert f["max_employee_count_or_null"] == 100
    assert not [k for k in f if k.startswith("min_employee")]
    assert (
        pots([rule(**{"Firmengröße bis": None})])["pots"][0]["filters"][
            "max_employee_count_or_null"
        ]
        == 249
    )


@pytest.mark.parametrize(
    "over",
    [
        {"Lieferant": None},
        {"Lieferant": "apify"},
        {"Aktiv": False},
        {"Scraping aktiv": False},
        {"Aktiv": None},
    ],
)
def test_rules_that_are_not_for_theirstack_are_left_alone(over: dict[str, Any]) -> None:
    assert pots([rule(**over)]) == {"pots": [], "errors": []}


@pytest.mark.parametrize(
    ("over", "error"),
    [
        ({"Kampagne": []}, "kampagne_fehlt"),
        ({"Kampagne": ["recKAMP1", "recKAMP2"]}, "kampagne_nicht_eindeutig"),
        ({"Kampagne": ["recFREMD"]}, "kampagne_unbekannt"),
        ({"Quellen": []}, "fundorte_fehlen"),
        ({"Anzeige Alter bis Tage": None}, "alter_bis_fehlt"),
        ({"Anzeige Alter von Tage": 30}, "alter_von_nach_bis"),
        ({"Anzeige Alter bis Tage": -1}, "alter_bis_fehlt"),
        ({"Limit Anzeigen je Lauf": None}, "limit_fehlt"),
        ({"Limit Anzeigen je Lauf": 0}, "limit_fehlt"),
        ({"Limit Anzeigen je Lauf": -5}, "limit_fehlt"),
        ({"Limit Anzeigen je Lauf": 12.5}, "limit_fehlt"),
        ({"Region": "Bayern"}, "region_nicht_unterstuetzt"),
    ],
)
def test_broken_rule_gives_no_pot_and_an_error(over: dict[str, Any], error: str) -> None:
    res = pots([rule(**over)])
    assert res["pots"] == []
    assert res["errors"] == [{"rule_id": "recREGEL1", "rule": "TEST K1", "error": error}]


@pytest.mark.parametrize("region", ["", "bundesweit", "Deutschland", " DE "])
def test_region_germany_is_accepted(region: str) -> None:
    assert len(pots([rule(Region=region)])["pots"]) == 3


@pytest.mark.parametrize("fundort", ["linkedin", "xing", "karriereseite", "LinkedIn"])
def test_unknown_or_blocked_fundort_is_off_and_reported(fundort: str) -> None:
    res = pots([rule(Quellen=["indeed", fundort])])
    assert [p["fundort"] for p in res["pots"]] == ["indeed"]
    assert res["errors"] == [
        {
            "rule_id": "recREGEL1",
            "rule": "TEST K1",
            "error": "fundort_nicht_erlaubt:" + fundort.lower(),
        }
    ]


def test_linkedin_is_blocked_in_every_filter_whatever_the_rule_says() -> None:
    res = pots(THREE_RULES)
    assert all(p["filters"]["url_domain_not"] == ["linkedin.com"] for p in res["pots"])
    assert not any("linkedin" in d for p in res["pots"] for d in p["filters"]["url_domain_or"])


def test_every_fundort_domain_is_recognised_by_the_adapter() -> None:
    # Was die Suche als Fundort filtert, muss der Adapter (#253) demselben Portal zuordnen.
    assert call(
        "Object.keys(THEIRSTACK_FUNDORT_DOMAINS).sort().join() === SOURCES.slice().sort().join()"
    )
    pairs = call(
        "Object.entries(THEIRSTACK_FUNDORT_DOMAINS).map(([k, ds]) => "
        "[k, ds.map((d) => portalOfUrl('https://de.' + d + '/TEST').portal)])"
    )
    for portal, found in pairs:
        assert found and set(found) == {portal}


# ---------- Budget ----------


def test_budget_of_the_owner_decision_from_00_31() -> None:
    res = budget(THREE_RULES, COUNTS, 268)
    p = by_key(res)
    assert [p[k]["planned"] for k in COUNTS] == [45, 45, 44, 23, 22, 22, 23, 22, 22]
    assert [p[k]["read"] for k in COUNTS] == [45, 4, 2, 108, 0, 0, 109, 0, 0]
    assert [p[k]["moved"] for k in COUNTS] == [0, -41, -42, 85, -22, -22, 86, -22, -22]
    assert [p[k]["available"] for k in COUNTS] == list(COUNTS.values())
    assert res["total_read"] == 268
    assert res["unused"] == 0
    assert res["budget"] == 268


def test_free_credits_never_go_to_a_campaign_that_is_not_a_receiver() -> None:
    p = by_key(budget(THREE_RULES, COUNTS, 268))
    assert p["K1_TEST|0-7|indeed"]["read"] == 45  # 1.263 vorhanden, bekommt trotzdem nichts dazu


def test_without_receivers_nothing_is_moved() -> None:
    res = budget(THREE_RULES, COUNTS, 268, receivers=[])
    assert [p["read"] for p in res["pots"]] == [45, 4, 2, 23, 0, 0, 23, 0, 0]
    assert res["unused"] == 268 - 97


def test_receivers_without_supply_leave_credits_unused() -> None:
    counts = {**COUNTS, "K2_TEST|60-90|indeed": 10, "K2_TEST|91-180|indeed": 5}
    res = budget(THREE_RULES, counts, 268)
    assert res["total_read"] == 51 + 15
    assert res["unused"] == 268 - 66


def test_one_receiver_runs_dry_the_other_takes_the_rest() -> None:
    counts = {**COUNTS, "K2_TEST|60-90|indeed": 30}
    p = by_key(budget(THREE_RULES, counts, 268))
    assert p["K2_TEST|60-90|indeed"]["read"] == 30
    assert p["K2_TEST|91-180|indeed"]["read"] == 125  # Grenze je Suche, siehe nächster Test


def test_a_pot_never_reads_more_than_one_search_can_page() -> None:
    counts = dict.fromkeys(COUNTS, 0) | {"K2_TEST|91-180|indeed": 4243}
    res = budget(THREE_RULES, counts, 268)
    assert by_key(res)["K2_TEST|91-180|indeed"]["read"] == 125
    assert res["unused"] == 268 - 125
    assert call("THEIRSTACK_PAGE_SIZE * THEIRSTACK_MAX_PAGES") == 125


def test_missing_count_reads_nothing_and_is_reported() -> None:
    counts = {k: v for k, v in COUNTS.items() if k != "K1_TEST|0-7|indeed"}
    res = budget(THREE_RULES, counts, 268)
    pot = by_key(res)["K1_TEST|0-7|indeed"]
    assert pot["read"] == 0 and pot["available"] is None
    assert res["errors"] == [{"key": "K1_TEST|0-7|indeed", "error": "zaehlung_fehlt"}]


@pytest.mark.parametrize("total", [0, 1, 7, 50, 100, 134, 200, 267, 268])
def test_never_reads_more_than_the_budget(total: int) -> None:
    res = budget(THREE_RULES, COUNTS, total)
    assert res["total_read"] <= total
    assert res["total_read"] == sum(p["read"] for p in res["pots"])
    assert all(p["read"] >= 0 and p["read"] <= (p["available"] or 0) for p in res["pots"])
    assert res["unused"] == res["budget"] - res["total_read"]


def test_smaller_budget_keeps_the_shares_of_the_rules() -> None:
    res = budget(THREE_RULES, COUNTS, 134)
    planned: dict[str, int] = {}
    for p in res["pots"]:
        planned[p["rule_id"]] = planned.get(p["rule_id"], 0) + p["planned"]
    assert planned == {"recREGEL1": 67, "recREGEL2": 34, "recREGEL3": 33}


def test_budget_above_the_sum_of_the_limits_is_not_spent() -> None:
    res = budget(THREE_RULES, COUNTS, 1000)
    assert res["total_read"] == 268


def test_hard_cap_per_run_beats_rules_and_budget() -> None:
    cap = call("THEIRSTACK_MAX_CREDITS_PER_RUN")
    big = [rule(**{"Limit Anzeigen je Lauf": 5000, "Quellen": ["indeed"]})]
    counts = {"K1_TEST|0-7|indeed": 100000}
    res = budget(big, counts, 999999)
    assert res["budget"] == cap
    assert res["total_read"] <= cap


@pytest.mark.parametrize("bad", [None, -1, 12.5, "268", float("nan")])
def test_budget_that_is_not_a_whole_number_reads_nothing(bad: Any) -> None:
    res = call(
        f"theirStackBudget(theirStackPots({js(THREE_RULES)}, {js(CAMPAIGNS)}, "
        f"{js({'terms': TERMS, 'search': SEARCH})}).pots, {js(COUNTS)}, "
        f"{{ budget: {js(bad)}, receivers: {js(RECEIVERS)} }})"
    )
    assert res["budget"] == 0 and res["total_read"] == 0


# ---------- Abrufe je Topf ----------


@pytest.mark.parametrize(
    ("n", "requests"),
    [
        (0, []),
        (4, [[0, 4]]),
        (25, [[0, 25]]),
        (26, [[0, 1], [1, 25]]),
        (108, [[0, 8], [8, 25], [33, 25], [58, 25], [83, 25]]),
        (125, [[0, 25], [25, 25], [50, 25], [75, 25], [100, 25]]),
    ],
)
def test_requests_read_exactly_n_without_gap_or_overlap(n: int, requests: list[list[int]]) -> None:
    pot = pots([rule()])["pots"][0]
    res = call(f"theirStackRequests({js(pot)}, {n}, [])")["requests"]
    assert [[r["offset"], r["limit"]] for r in res] == requests
    assert sum(r["limit"] for r in res) == n
    assert all("page" not in r for r in res)
    position = 0
    for r in res:
        assert r["offset"] == position
        # Kostenloser Tarif: der Versatz muss unter dem Fünffachen von limit bleiben.
        assert r["offset"] < 5 * r["limit"]
        assert 1 <= r["limit"] <= 25
        position += r["limit"]


def test_more_than_one_search_can_deliver_is_refused() -> None:
    pot = pots([rule()])["pots"][0]
    res = call(f"theirStackRequests({js(pot)}, 126, [])")
    assert res["requests"] == []
    assert res["error"] == "mehr_als_eine_suche_liefert"


def test_request_body_carries_filters_and_known_ids() -> None:
    pot = pots([rule()])["pots"][0]
    known = ["ts-111", "ts-222", "stepstone:999", "ts-abc", "", "ts-111"]
    res = call(f"theirStackRequests({js(pot)}, 30, {js(known)})")
    body = res["requests"][0]
    assert body["job_id_not"] == [111, 222]
    assert body["url_domain_not"] == ["linkedin.com"]
    assert body["posted_at_max_age_days"] == 7
    assert body["limit"] == 5 and body["offset"] == 0
    assert "include_total_results" not in body
    assert res["unsafe_ids"] == 0


def test_no_known_ids_means_no_exclusion_filter() -> None:
    pot = pots([rule()])["pots"][0]
    body = call(f"theirStackRequests({js(pot)}, 5, [])")["requests"][0]
    assert "job_id_not" not in body


def test_id_too_long_for_an_exact_number_is_not_sent_but_counted() -> None:
    # Über 2^53 rundet JavaScript; in job_id_not stünde dann eine andere Anzeige (Graphify, #278).
    pot = pots([rule()])["pots"][0]
    known = ["ts-111", "ts-9007199254740993", "ts-99999999999999999999"]
    res = call(f"theirStackRequests({js(pot)}, 5, {js(known)})")
    assert res["requests"][0]["job_id_not"] == [111]
    assert res["unsafe_ids"] == 2
    assert call(f"theirStackJobIds({js(known)})") == [111]


def test_rule_without_record_id_gives_no_pot() -> None:
    # Zwei Regeln ohne id würden im Budget als eine Regel gerechnet (Graphify, #278).
    res = pots([rule(id=None), k2("recREGEL2", 60, 90)])
    assert {p["rule_id"] for p in res["pots"]} == {"recREGEL2"}
    assert res["errors"] == [{"rule_id": "", "rule": "TEST K1", "error": "regel_ohne_id"}]


# ---------- Startwerte im Repo ----------


def test_config_start_values_give_the_decided_plan() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    start = cfg["startwerte"]
    res = call(
        f"theirStackPots({js(start['lead_regeln'])}, {js(start['kampagnen'])}, "
        f"{js({'terms': TERMS, 'search': cfg['suche']})})"
    )
    assert res["errors"] == []
    assert len(res["pots"]) == 9
    limits = {p["rule_id"]: p["rule_limit"] for p in res["pots"]}
    assert sorted(limits.values()) == [67, 67, 134]
    keys = {p["campaign_key"] for p in res["pots"]}
    assert keys == {"K1_MULTIPOSTING", "K2_REPOSTING"}
    assert set(cfg["umlegen_an_kampagnen"]) == {"K2_REPOSTING"}
    assert cfg["suche"] == TRAINING_SEARCH  # seit #325 mit Ausschluss im Titel


def test_config_start_values_are_drafts_and_fit_the_hard_cap() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    start = cfg["startwerte"]
    assert all(c["Status"] == "Entwurf" for c in start["kampagnen"])
    assert all(r["Zeitplan"] == "manuell" for r in start["lead_regeln"])
    assert all(r["Lieferant"] == "theirstack" for r in start["lead_regeln"])
    total = sum(r["Limit Anzeigen je Lauf"] for r in start["lead_regeln"])
    assert total == call("THEIRSTACK_MAX_CREDITS_PER_RUN")


def test_config_names_no_secret_and_no_contact_data() -> None:
    text = CONFIG_PATH.read_text(encoding="utf-8")
    for needle in ("Bearer", "Authorization", "@", "+49", "api_key", "token"):
        assert needle not in text


def test_rule_without_any_search_term_gives_no_pot() -> None:
    # Ohne Titel-Filter träfe die Suche jede Anzeige des Fundorts.
    res = pots([rule()], terms=[])
    assert res["pots"] == []
    assert res["errors"][0]["error"] == "suchbegriffe_fehlen"


def test_two_rules_for_the_same_pot_read_it_once() -> None:
    res = pots([rule(), rule(id="recREGEL9", Regel="TEST K1 doppelt", Quellen=["indeed"])])
    assert [p["key"] for p in res["pots"]].count("K1_TEST|0-7|indeed") == 1
    assert res["errors"] == [
        {
            "rule_id": "recREGEL9",
            "rule": "TEST K1 doppelt",
            "error": "topf_doppelt:K1_TEST|0-7|indeed",
        }
    ]


def test_same_ad_stored_under_two_spellings_is_not_counted_as_unsafe() -> None:
    # Graphify, #287: „ts-01“ neben „ts-1“ ist dieselbe Anzeige und wird ausgeschlossen.
    pot = pots([rule()])["pots"][0]
    res = call(f"theirStackRequests({js(pot)}, 5, {js(['ts-1', 'ts-01', 'ts-1'])})")
    assert res["requests"][0]["job_id_not"] == [1]
    assert res["unsafe_ids"] == 0


def test_request_bodies_share_no_array_with_each_other_or_the_pot() -> None:
    # Graphify, #287: Wer einen Abruf ändert, darf die anderen nicht mitändern.
    pot = pots([rule()])["pots"][0]
    out = call(
        f"(() => {{ const pot = {js(pot)};"
        " const r = theirStackRequests(pot, 30, ['ts-1']).requests;"
        " r[0].job_title_or.push('X'); r[0].job_id_not.push(9); r[0].url_domain_not.push('x.test');"
        " return [r[1].job_title_or.length, r[1].job_id_not.length, r[1].url_domain_not.length,"
        " pot.filters.job_title_or.length]; })()"
    )
    assert out == [2, 1, 1, 2]


# ---------- Start, Zeitplan und Kostendeckel (#217) ----------


def cfg(**values: Any) -> list[dict[str, Any]]:
    return [{"Schlüssel": k, "Wert": v} for k, v in values.items()]


def test_config_keeps_only_known_keys_and_a_double_key_is_unclear() -> None:
    rows = cfg(scraping_enabled="true", dial_enabled="true") + cfg(scraping_schreiben="true")
    rows += cfg(scraping_schreiben="false")
    out = call(f"theirStackConfig({js(rows)})")
    assert out["scraping_enabled"] == "true" and out["scraping_schreiben"] is None
    assert "dial_enabled" not in out and out["theirstack_usd_je_credit"] is None


@pytest.mark.parametrize(
    ("trigger", "values", "hour", "go", "reason"),
    [
        ("manuell", {}, 3, True, ""),
        ("webhook", {}, 3, False, "scraping_enabled_aus"),
        ("webhook", {"scraping_enabled": "TRUE"}, 3, True, ""),
        ("zeitplan", {"scraping_enabled": "true"}, 6, False, "zeitplan_stunde_fehlt"),
        (
            "zeitplan",
            {"scraping_enabled": "true", "scraping_zeitplan_stunde": "24"},
            6,
            False,
            "zeitplan_stunde_fehlt",
        ),
        (
            "zeitplan",
            {"scraping_enabled": "true", "scraping_zeitplan_stunde": "6"},
            7,
            False,
            "nicht_faellig",
        ),
        ("zeitplan", {"scraping_enabled": "true", "scraping_zeitplan_stunde": "06"}, 6, True, ""),
        ("sonstwas", {"scraping_enabled": "true"}, 6, False, "trigger_unbekannt"),
    ],
)
def test_start_is_fail_closed_for_webhook_and_schedule(
    trigger: str, values: dict[str, str], hour: int, go: bool, reason: str
) -> None:
    c = call(f"theirStackConfig({js(cfg(**values))})")
    out = call(f"theirStackStart({js(c)}, {js(trigger)}, {js({'hour': hour, 'weekday': 1})}, true)")
    assert (out["go"], out["reason"]) == (go, reason)


def test_manual_start_keeps_its_own_switch_and_automatic_needs_scraping_schreiben() -> None:
    c = call(f"theirStackConfig({js(cfg(scraping_enabled='true', scraping_schreiben='true'))})")
    assert call(f"theirStackStart({js(c)}, 'manuell', null, false)")["nur_zaehlen"] is False
    assert call(f"theirStackStart({js(c)}, 'manuell', null, true)")["nur_zaehlen"] is True
    assert call(f"theirStackStart({js(c)}, 'webhook', null, true)")["nur_zaehlen"] is False
    c2 = call(f"theirStackConfig({js(cfg(scraping_enabled='true'))})")
    assert call(f"theirStackStart({js(c2)}, 'webhook', null, false)")["nur_zaehlen"] is True


@pytest.mark.parametrize(
    ("value", "usd"),
    [("0,012", 0.012), ("0.5", 0.5), ("0", None), ("-1", None), ("abc", None), ("", None)],
)
def test_price_per_credit_is_a_positive_number_or_nothing(value: str, usd: Any) -> None:
    c = call(f"theirStackConfig({js(cfg(theirstack_usd_je_credit=value))})")
    assert call(f"theirStackStart({js(c)}, 'manuell', null, true)")["usd_per_credit"] == usd


def test_run_id_maps_to_campaign_and_age_window() -> None:
    # Läufe von vor #217 tragen keine Regel-ID; seitdem steht sie am Ende.
    old = call("theirStackRunRule('indeed:ts-20261210-162514-K2_TEST-60-90')")
    assert old == {"key": "K2_TEST|60-90|indeed", "rule_id": None}
    new = call("theirStackRunRule('indeed:ts-20261211-060500-K2_TEST-60-90-recABCDEFGHIJ1234')")
    assert new == {"key": "K2_TEST|60-90|indeed", "rule_id": "recABCDEFGHIJ1234"}
    assert call("theirStackRunRule('stepstone:n8n-1234')") is None


def test_month_spend_follows_the_rule_when_its_window_or_fundorte_change() -> None:
    month = {"Kostendeckel USD je Monat": 1.0}
    r = rule(id="recABCDEFGHIJ1234", **month)  # heute: letzte 7 Tage
    runs = [
        # derselbe Monat, als die Regel noch „letzte 14 Tage“ und nur StepStone hatte
        {
            "Lauf-ID": "stepstone:ts-20261201-060500-K1_TEST-0-14-recABCDEFGHIJ1234",
            "Credits verbraucht": 98,
        },
    ]
    out = caps([r], runs, usd_per_credit=0.01)
    assert out["pots"] == [] and out["errors"][0]["error"] == "monatsdeckel_erreicht"


def caps(
    rules: list[dict[str, Any]],
    runs: list[dict[str, Any]] | None = None,
    campaigns: list[dict[str, Any]] | None = None,
    **start: Any,
) -> dict[str, Any]:
    camps = CAMPAIGNS if campaigns is None else campaigns
    pots = call(
        f"theirStackPots({js(rules)}, {js(camps)}, {{ terms: {js(TERMS)}, search: {js(SEARCH)} }})"
    )["pots"]
    s = {
        "trigger": "manuell",
        "usd_per_credit": None,
        "weekday": None,
        "regel_ids": [],
        "clock": {"hour": 6, "weekday": 1},
    }
    s.update(start)
    return call(f"theirStackCaps({js(pots)}, {js(rules)}, {js(camps)}, {js(runs or [])}, {js(s)})")


def test_manual_start_without_caps_keeps_the_rule_limit() -> None:
    out = caps([rule()])
    assert len(out["pots"]) == 3 and {p["rule_limit"] for p in out["pots"]} == {134}
    assert out["errors"] == []


def test_cap_without_price_stops_the_rule() -> None:
    out = caps([rule(**{"Kostendeckel USD je Lauf": 1.0})])
    assert out["pots"] == [] and out["errors"][0]["error"] == "usd_je_credit_fehlt"


def test_run_cap_and_month_left_lower_the_limit_with_one_credit_per_count() -> None:
    r = rule(**{"Kostendeckel USD je Lauf": 1.0, "Kostendeckel USD je Monat": 2.0})
    out = caps([r], usd_per_credit=0.01)
    assert {p["rule_limit"] for p in out["pots"]} == {
        97
    }  # 100 Credits je Lauf, 3 für die Zählungen
    runs = [
        {"Lauf-ID": "indeed:ts-20261201-060500-K1_TEST-0-7", "Credits verbraucht": 120},
        {"Lauf-ID": "stepstone:ts-20261202-060500-K1_TEST-0-7", "Credits verbraucht": 30},
        {"Lauf-ID": "indeed:ts-20261202-060500-K2_TEST-0-7", "Credits verbraucht": 99},
    ]
    out = caps([r], runs, usd_per_credit=0.01)
    assert {p["rule_limit"] for p in out["pots"]} == {47}  # 200 − 150 − 3
    assert out["pots"][0]["month_left_credits"] == 50


def test_month_cap_reached_stops_the_rule_before_any_count() -> None:
    r = rule(**{"Kostendeckel USD je Monat": 1.0})
    runs = [{"Lauf-ID": "indeed:ts-20261201-060500-K1_TEST-0-7", "Credits verbraucht": 98}]
    out = caps([r], runs, usd_per_credit=0.01)
    assert out["pots"] == [] and out["errors"][0]["error"] == "monatsdeckel_erreicht"


def test_automatic_start_needs_a_month_cap() -> None:
    out = caps([rule(Zeitplan="taeglich")], trigger="zeitplan", usd_per_credit=0.01)
    assert out["pots"] == [] and out["errors"][0]["error"] == "monatsdeckel_fehlt"


@pytest.mark.parametrize(
    ("plan", "weekday", "clock_day", "pots", "outcome"),
    [
        ("taeglich", None, 3, 3, None),
        ("woechentlich", 1, 1, 3, None),
        ("woechentlich", 1, 2, 0, "nicht_faellig"),
        ("woechentlich", None, 1, 0, "zeitplan_wochentag_fehlt"),
        ("manuell", 1, 1, 0, "nicht_im_zeitplan"),
        (None, 1, 1, 0, "nicht_im_zeitplan"),
    ],
)
def test_schedule_takes_only_the_rules_that_are_due(
    plan: Any, weekday: Any, clock_day: int, pots: int, outcome: Any
) -> None:
    r = rule(Zeitplan=plan, **{"Kostendeckel USD je Monat": 5.0})
    out = caps(
        [r],
        trigger="zeitplan",
        usd_per_credit=0.01,
        weekday=weekday,
        clock={"hour": 6, "weekday": clock_day},
    )
    assert len(out["pots"]) == pots
    found = [e["error"] for e in out["errors"]] + [s["reason"] for s in out["skipped"]]
    assert found == ([outcome] if outcome else [])


def test_webhook_takes_only_the_asked_rules_and_reports_unknown_ones() -> None:
    month = {"Kostendeckel USD je Monat": 5.0}
    rules = [rule(**month), k2("recREGEL2", 60, 90) | month]
    out = caps(rules, trigger="webhook", usd_per_credit=0.01, regel_ids=["recREGEL2", "recFEHLT"])
    assert {p["rule_id"] for p in out["pots"]} == {"recREGEL2"}
    assert [e["error"] for e in out["errors"]] == ["regel_nicht_planbar"]
    assert [s["reason"] for s in out["skipped"]] == ["nicht_angefragt"]


@pytest.mark.parametrize(
    ("status", "reason"), [("Pausiert", "kampagne_pausiert"), ("Beendet", "kampagne_beendet")]
)
def test_paused_or_ended_campaign_gives_no_pot(status: str, reason: str) -> None:
    campaigns = [dict(CAMPAIGNS[0], Status=status), CAMPAIGNS[1]]
    out = caps([rule()], campaigns=campaigns)
    assert out["pots"] == [] and out["skipped"][0]["reason"] == reason


@pytest.mark.parametrize(
    ("body", "ok", "ids"),
    [
        ({}, True, []),
        (None, True, []),
        ({"regel_ids": ["recABCDEFGHIJ1234", "recABCDEFGHIJ1234"]}, True, ["recABCDEFGHIJ1234"]),
        ({"regel_ids": []}, False, []),
        ({"regel_ids": ["recKURZ"]}, False, []),
        ({"regel_ids": ["recABCDEFGHIJ1234"] * 21}, False, []),
        ({"trigger": "zeitplan"}, False, []),
        ("text", False, []),
    ],
)
def test_start_request_accepts_only_rule_ids(body: Any, ok: bool, ids: list[str]) -> None:
    out = call(f"theirStackStartRequest({js(body)})")
    assert (out["ok"], out["regel_ids"]) == (ok, ids)


def test_moving_free_credits_never_exceeds_the_cost_cap_of_a_rule() -> None:
    # K1 findet nichts; freie Credits gehen an K2 (Empfänger), aber nie über dessen Laufdeckel.
    cap = {"Kostendeckel USD je Lauf": 0.13}  # 13 Credits, 3 für die Zählungen → 10 zum Lesen
    rules = [rule(), k2("recREGEL2", 60, 90, limit=10) | cap]
    out = caps(rules, usd_per_credit=0.01)
    k2_pots = [p for p in out["pots"] if p["rule_id"] == "recREGEL2"]
    assert {p["rule_hard_cap"] for p in k2_pots} == {10}
    counts = {p["key"]: (0 if p["rule_id"] == "recREGEL1" else 500) for p in out["pots"]}
    res = call(
        f"theirStackBudget({js(out['pots'])}, {js(counts)}, "
        f"{{ budget: 268, receivers: {js(RECEIVERS)} }})"
    )
    assert sum(p["read"] for p in res["pots"] if p["rule_id"] == "recREGEL2") == 10
    # Ohne Deckel nimmt K2 die freien Credits auf (Verhalten aus #254).
    free = call(
        f"theirStackBudget({js(caps([rule(), k2('recREGEL2', 60, 90, limit=10)])['pots'])}, "
        f"{js(counts)}, {{ budget: 268, receivers: {js(RECEIVERS)} }})"
    )
    assert sum(p["read"] for p in free["pots"] if p["rule_id"] == "recREGEL2") > 10


# ---------- Sperre gegen parallele Läufe ----------

LOCK = "Lead-Quellen (TheirStack) · Start · "


def winner(rows: list[dict[str, Any]], mine: str) -> dict[str, Any]:
    return call(f"theirStackLockWinner({js(rows)}, {js(mine)}, '2026-12-10T13:00:00.000Z')")


def test_lock_earliest_line_wins_and_ties_go_by_record_id() -> None:
    a = {"id": "recA", "Kurztext": LOCK + "a", "Zeit": "2026-12-10T12:59:00.000Z"}
    b = {"id": "recB", "Kurztext": LOCK + "b", "Zeit": "2026-12-10T12:59:30.000Z"}
    assert winner([b, a], LOCK + "a")["go"] is True
    assert winner([b, a], LOCK + "b") == {
        "go": False,
        "reason": "anderer_lauf_aktiv",
        "winner": LOCK + "a",
    }
    same = dict(b, Zeit=a["Zeit"])
    assert (
        winner([same, a], LOCK + "a")["go"] is True and winner([same, a], LOCK + "b")["go"] is False
    )


def test_lock_created_time_of_airtable_beats_the_written_time() -> None:
    a = {
        "id": "recA",
        "Kurztext": LOCK + "a",
        "Zeit": "2026-12-10T12:59:00.000Z",
        "createdTime": "2026-12-10T12:59:40.000Z",
    }
    b = {
        "id": "recB",
        "Kurztext": LOCK + "b",
        "Zeit": "2026-12-10T12:59:30.000Z",
        "createdTime": "2026-12-10T12:59:35.000Z",
    }
    assert winner([a, b], LOCK + "b")["go"] is True


def test_lock_older_than_30_minutes_and_other_lines_do_not_count() -> None:
    old = {"id": "recA", "Kurztext": LOCK + "a", "Zeit": "2026-12-10T12:29:00.000Z"}
    other = {
        "id": "recC",
        "Kurztext": "Lead-Quellen (TheirStack) · ts-1",
        "Zeit": "2026-12-10T12:50:00.000Z",
    }
    mine = {"id": "recB", "Kurztext": LOCK + "b", "Zeit": "2026-12-10T12:59:30.000Z"}
    assert winner([old, other, mine], LOCK + "b")["go"] is True


def test_lock_without_own_line_does_not_go_on() -> None:
    a = {"id": "recA", "Kurztext": LOCK + "a", "Zeit": "2026-12-10T12:59:00.000Z"}
    assert winner([a], LOCK + "b") == {
        "go": False,
        "reason": "sperre_nicht_gelesen",
        "winner": None,
    }
    assert winner([], LOCK + "b")["go"] is False


def test_month_spend_of_another_rule_with_other_fundorte_does_not_count() -> None:
    month = {"Kostendeckel USD je Monat": 1.0}
    indeed = rule(id="recREGEL1", Quellen=["indeed"], **month)
    stepstone = rule(id="recREGEL3", Regel="TEST K1 StepStone", Quellen=["stepstone"], **month)
    runs = [{"Lauf-ID": "stepstone:ts-20261201-060500-K1_TEST-0-7", "Credits verbraucht": 99}]
    out = caps([indeed, stepstone], runs, usd_per_credit=0.01)
    assert [p["rule_id"] for p in out["pots"]] == ["recREGEL1"]
    assert out["pots"][0]["rule_limit"] == 99  # 100 − 0 − 1 Zählung
    assert [(e["rule_id"], e["error"]) for e in out["errors"]] == [
        ("recREGEL3", "monatsdeckel_erreicht")
    ]


def test_lock_window_uses_zeit_like_the_airtable_filter() -> None:
    # Zeit im Fenster (wie der Filter in Airtable), createdTime älter: die Zeile zählt trotzdem.
    other = {
        "id": "recA",
        "Kurztext": LOCK + "a",
        "Zeit": "2026-12-10T12:45:00.000Z",
        "createdTime": "2026-12-10T12:20:00.000Z",
    }
    mine = {"id": "recB", "Kurztext": LOCK + "b", "Zeit": "2026-12-10T12:59:30.000Z"}
    assert winner([other, mine], LOCK + "b") == {
        "go": False,
        "reason": "anderer_lauf_aktiv",
        "winner": LOCK + "a",
    }


# ---------- #325: Ausbildung, Praktikum und ähnliche schon in der Suche ausschließen ----------

TRAINING_SEARCH = {**SEARCH, "ohne_ausbildung_praktikum": True}
# JS: Titel -> true, wenn die Suche die Anzeige ausschließt (wie TheirStack: ohne Groß/Klein).
SEARCH_EXCLUDES = (
    "const __res = theirStackTitleExclusions().patterns.map((p) => new RegExp(p, 'i'));\n"
    "const searchExcludes = (t) => __res.some((re) => re.test(t));\n"
)


def search_js(body: str) -> Any:
    return run_node(
        LIB + "\n" + TS_PATH.read_text(encoding="utf-8") + "\n" + SEARCH_EXCLUDES + body
    )


def training_cases() -> list[tuple[str, str]]:
    """Die Titel aus dem Test der Wortliste (test_lead_core.py), nicht abgeschrieben."""
    import test_lead_core

    mark = next(m for m in test_lead_core.test_training_ad_kind.pytestmark if m.args)
    return list(mark.args[1])


def test_training_ads_are_excluded_in_the_search_filter() -> None:
    f = pots([rule()], search=TRAINING_SEARCH)["pots"][0]["filters"]
    assert f["job_title_pattern_not"] == call("theirStackTitleExclusions().patterns")
    assert len(f["job_title_pattern_not"]) >= 10
    # die Suchbegriffe bleiben daneben stehen
    assert f["job_title_or"] == TERMS


@pytest.mark.parametrize("value", [False, None, "true", 1])
def test_training_filter_is_off_without_the_exact_setting(value: Any) -> None:
    search = {**SEARCH, "ohne_ausbildung_praktikum": value}
    assert "job_title_pattern_not" not in pots([rule()], search=search)["pots"][0]["filters"]
    assert "job_title_pattern_not" not in pots([rule()])["pots"][0]["filters"]


def test_repo_config_switches_the_training_filter_on() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    assert cfg["suche"]["ohne_ausbildung_praktikum"] is True
    f = pots([rule()], search=cfg["suche"])["pots"][0]["filters"]
    assert f["job_title_pattern_not"]


def test_training_filter_reaches_every_request_and_stays_a_copy() -> None:
    pot = pots([rule()], search=TRAINING_SEARCH)["pots"][0]
    reqs = call(f"theirStackRequests({js(pot)}, 30, ['ts-1'])")["requests"]
    assert len(reqs) == 2
    for body in reqs:
        assert body["job_title_pattern_not"] == pot["filters"]["job_title_pattern_not"]


def test_search_and_word_list_of_lead_core_do_not_drift_apart() -> None:
    """Schlägt fehl, wenn lead-core eine Gruppe oder ein Wort bekommt, das die Suche nicht kennt.

    Die Muster entstehen aus TRAINING_AD_HEADS. Ein neuer Eintrag dort wird entweder übersetzt
    oder steht unter „skipped“; mehr als die drei bekannten Einträge ohne Übersetzung
    (Ausbildung mit Adjektiven davor, zwei Werbesätze) sind eine Entscheidung und kein Zufall.
    """
    out = call("theirStackTitleExclusions()")
    heads = call("TRAINING_AD_HEADS.map(([kind, re]) => [kind, re.source])")
    assert len(out["patterns"]) + len(out["skipped"]) == len(heads)
    assert sorted(out["kinds"]) == sorted({kind for kind, _ in heads})
    assert [(s["index"], s["kind"]) for s in out["skipped"]] == [
        (1, "ausbildung"),
        (17, "ausbildung"),
        (18, "ausbildung"),
    ]
    for s in out["skipped"]:
        assert "(?!" in heads[s["index"]][1] or "(?<" in heads[s["index"]][1]


def test_search_patterns_need_no_lookaround() -> None:
    # Der Regex-Dialekt von TheirStack ist nicht dokumentiert: nur, was jeder Dialekt kann.
    for p in call("theirStackTitleExclusions().patterns"):
        assert p.startswith("^")
        for banned in ("(?!", "(?=", "(?<", "\\b", "\\1", "(?i"):
            assert banned not in p, (banned, p)


@pytest.mark.parametrize(
    "title",
    [
        "Ausbildung zum Industriekaufmann (m/w/d) 2027",
        "Ausbildung zur Kauffrau für Büromanagement",
        "Ausbildung als Koch (m/w/d)",
        "AUSBILDUNG ZUM KOCH",
        "Duale Ausbildung zum Koch",
        "Ausbildung 2027: Fachinformatiker",
        "IHK-Berufsausbildung zum Lageristen",
        "Ausbildungsplatz als Tischler",
        "Ausbildungsplätze 2027",
        "Auszubildende/r zur Kauffrau",
        "Azubi (m/w/d)",
        "Azubi zum Mechatroniker",
        "Praktikum im Marketing",
        "Pflichtpraktikum im Bereich Personal",
        "Praktikant (m/w/d) im Vertrieb",
        "Praktikant*in für das Controlling",
        "Praktikum / Werkstudent Vertrieb",
        "Duales Studium (B.A.)",
        "Duales Bachelorstudium (m/w/d)",
        "Werkstudent (m/w/d)",
        "Werkstudent/in im Marketing",
        "Werkstudententätigkeit im Einkauf",
        "Working Student (m/w/d)",
        "Trainee (m/w/d)",
        "Traineeprogramm im Vertrieb",
        "Abschlussarbeit im Bereich Logistik",
        "Abschlußarbeit im Bereich Logistik",
        "Bachelorarbeit im Bereich Logistik",
        "Masterand/in",
        "Thesis im Bereich Vertrieb",
        "(Junior) Trainee (m/w/d)",
        # #517: neue Anfänge aus lead-core kommen von selbst in die Suche
        "IT-Praktikum im Bereich Support",
        "IT-Praktikum",
        "Studentische Abschlussarbeit im Bereich Logistik",
        "Bachelor- oder Masterarbeit",
        "Intern (m/f/d)",
        "Internship im Marketing",
    ],
)
def test_search_excludes_typical_training_titles(title: str) -> None:
    assert call(f"trainingAdKind({js(title)})") != ""
    assert search_js(f"return searchExcludes({js(title)});") is True


@pytest.mark.parametrize(
    "title",
    [
        # gewöhnliche Stellen und Personal für Auszubildende: bleiben in der Suche
        "Buchhalter (m/w/d)",
        "Ausbilder (m/w/d)",
        "Ausbildungsleiter (m/w/d)",
        "Azubi-Betreuer (m/w/d)",
        "Azubi (m/w/d) Betreuer",
        "Praktikant/in Betreuer",
        "Trainee Manager (m/w/d)",
        "Trainer (m/w/d) Vertrieb",
        "Praktikumsbetreuer (m/w/d)",
        "Elektriker (m/w/d) mit abgeschlossener Ausbildung",
        "Abgeschlossene Ausbildung als Kaufmann (m/w/d)",
        # Zusatzangabe (Entscheidung vom 2026-12-10, 20:56 Uhr)
        "Werkstudent möglich",
        "Praktikum auch möglich",
        # Die Suche schaut nur auf den Anfang; diese sortiert lead-core nach dem Lesen aus.
        "Kaufmann – Ausbildung zur Kauffrau",
        "Controlling: Werkstudent (m/w/d)",
        "Werkstudent Controlling",
        "Auszubildender Mechatroniker",
        "Starte deine Ausbildung als Koch",
        # #517: Wort am Titelende oder in Klammern erkennt nur lead-core
        "Mechatroniker Ausbildung 2027",
        "Sales Trainee",
        "Kaufmann für Büromanagement (Ausbildung)",
        "Interne Revision (m/w/d)",
    ],
)
def test_search_keeps_what_it_cannot_be_sure_about(title: str) -> None:
    assert search_js(f"return searchExcludes({js(title)});") is False


def test_search_never_excludes_a_title_from_the_lead_core_cases_that_lead_core_keeps() -> None:
    cases = training_cases()
    assert len(cases) > 100
    titles = [t for t, _ in cases]
    got = search_js(f"return {js(titles)}.map((t) => searchExcludes(t));")
    wrong = [t for (t, kind), hit in zip(cases, got, strict=True) if hit and not kind]
    assert wrong == []
    # und sie greift bei einem spürbaren Teil der Titel, die lead-core ausschließt
    hits = sum(1 for (_, kind), hit in zip(cases, got, strict=True) if hit and kind)
    assert hits >= 20


BUILT_TITLES = {
    "starts": ["", "Duale ", "2027 ", "(Junior) ", "Freie "],
    "words": [
        "Ausbildung",
        "Berufsausbildung",
        "IHK-Ausbildung",
        "Ausbildungsplatz",
        "Ausbildungsplätze",
        "Ausbildungsstelle",
        "Azubi",
        "Azubis",
        "Auszubildende",
        "Auszubildender",
        "Praktikum",
        "Pflichtpraktikum",
        "Praktika",
        "Praktikant",
        "Praktikantin",
        "Praktikantenstelle",
        "Praktikumsplatz",
        "Duales Studium",
        "Dualstudium",
        "Dualer Student",
        "Dual Studierende",
        "Werkstudent",
        "Werkstudentin",
        "Werkstudententätigkeit",
        "Werkstudierende",
        "Working Student",
        "Trainee",
        "Traineeprogramm",
        "Trainee-Programm",
        "Abschlussarbeit",
        "Abschlußarbeit",
        "Diplomarbeit",
        "Bachelorarbeit",
        "Masterand",
        "Master Thesis",
        "Thesis",
        "Student zur Erstellung einer Abschlussarbeit",
        # keine Wörter der Liste
        "Ausbilder",
        "Ausbildungsleiter",
        "Trainer",
        "Praktikumsbetreuer",
        "Studium",
        "Student",
        "Lehrling",
        "Volontariat",
    ],
    "endings": ["", "/in", "*in", ":in", "/r", "_innen", "/innen", "/n", "s", "e"],
    "brackets": ["", " (m/w/d)", "(m/w/d)"],
    "tails": [
        "",
        " zum Kaufmann",
        " zur Kauffrau",
        " als Koch",
        " im Marketing",
        " in Teilzeit",
        " für Büromanagement",
        " fuer Betreuer",
        " bei uns",
        " ab sofort",
        " und Studium",
        " Betreuer",
        "-Betreuer",
        " - Betreuer",
        " -Betreuer",
        ": Betreuer",
        ":Betreuer",
        "/Betreuer",
        " / Betreuer",
        ", Betreuer",
        " – Betreuer",
        "|Betreuer",
        "; Betreuer",
        "Betreuer",
        " Manager",
        " Leiterin",
        " Koordinatorin",
        " Mentor",
        " Coach",
        " Recruiter",
        " Beauftragte",
        " möglich",
        " auch möglich",
        " ist möglich",
        " ebenfalls möglich",
        " Vertrieb",
        " 2027",
        "2027",
        " 2027 Betreuer",
        " zum",
        " zumindest",
        " inklusive",
        " imker",
        " alsbald",
        " - möglich",
        " / in",
    ],
}
BUILT_TITLES_JS = """
const wrong = []; let total = 0; let hits = 0;
for (const a of P.starts) for (const w of P.words) for (const e of P.endings)
  for (const b of P.brackets) for (const t of P.tails) {
    const title = a + w + e + b + t;
    total += 1;
    if (!searchExcludes(title)) continue;
    hits += 1;
    if (!trainingAdKind(title) && wrong.length < 20) wrong.push(title);
  }
return { total, hits, wrong };
"""


def test_search_never_excludes_more_than_lead_core_over_built_titles() -> None:
    """Gegenprobe über zusammengesetzte Titel: Anfang × Wort × Endung × Klammer × Fortsetzung.

    Was die Suche ausschließt, muss auch lead-core ausschließen (trainingAdKind). Umgekehrt
    nicht: Die Suche darf weniger ausschließen.
    """
    out = search_js(f"const P = {js(BUILT_TITLES)};\n" + BUILT_TITLES_JS)
    assert out["wrong"] == []
    assert out["total"] > 50000
    assert out["hits"] > 2000


@pytest.mark.parametrize(
    "title",
    ["Ausbildung zum Kaufmann erforderlich", "Praktikum im Marketing erwünscht"],
)
def test_known_difference_requirement_after_a_leading_training_word(title: str) -> None:
    # Bekannte Abweichung, im Kommentar von theirStackTitleExclusions und im PR genannt: Der
    # Titel beginnt mit dem Wort und nennt es im selben Teil als Anforderung. lead-core behält
    # die Anzeige, die Suche schließt sie aus. Ohne Vorausschau lässt sich das nicht ausdrücken.
    assert call(f"trainingAdKind({js(title)})") == ""
    assert search_js(f"return searchExcludes({js(title)});") is True


@pytest.mark.parametrize("workflow", ["lead-quellen-theirstack.ts", "theirstack-import.ts"])
def test_patterns_carry_one_anchor_also_in_the_generated_workflow(workflow: str) -> None:
    # Graphify zu PR #380: Die Bibliothek steht im erzeugten Workflow in einem Template-Literal.
    # Sie muss dort dieselben Muster und dieselben ausgelassenen Einträge liefern wie die Datei.
    from n8n_code import extract_preamble

    src = (SRC_DIR / workflow).read_text(encoding="utf-8")
    generated = run_node(extract_preamble(src) + "\nreturn theirStackTitleExclusions();")
    assert generated == call("theirStackTitleExclusions()")
    assert len(generated["skipped"]) == 3
    for p in generated["patterns"]:
        assert "^" not in p[1:].replace("[^", "")
    assert search_js("return searchExcludes('(m/w/d) Ausbildung zum Koch');") is True
    assert search_js("return searchExcludes('  Ausbildung zum Koch');") is True


# ---------- #498: ausgeschlossene Branchen schon in der Suche ----------

# Erwartete Ids je Gruppe (LinkedIn Industry Codes V2, TheirStack-Katalog gelesen 2026-12-17).
INDUSTRY_GROUPS = {
    "rechtsnah": {10, 9, 120},
    "steuer_buchhaltung": {47},
    "banken": {1673, 41, 1678, 45},
    "versicherer": {42, 1725},
    "oeffentlich": {
        75,
        79,
        76,
        72,
        73,
        77,
        3065,
        3068,
        2391,
        74,
        71,
        2369,
        2374,
        3081,
        2375,
        3085,
        3086,
    },
    "personaldienstleister": {104, 1923, 1925},
}
# Bewusst nicht ausgeschlossen: Firmen aus Zielgruppen können sie tragen (siehe Quelltext).
INDUSTRIES_KEPT = {2353, 69, 2358, 2360, 78, 3070, 3089, 388, 2368, 2366, 1737, 1738, 1696, 141}


def test_excluded_industries_go_into_every_pot_and_keep_unknown_industries() -> None:
    result = pots([rule(), k2("recREGEL2", 60, 90)])
    expected = sorted(set().union(*INDUSTRY_GROUPS.values()))
    for pot in result["pots"]:
        f = pot["filters"]
        assert sorted(f["industry_id_not_or_null"]) == expected
        # industry_id_not would also drop companies without a known industry
        assert "industry_id_not" not in f


def test_excluded_industry_groups_are_as_decided() -> None:
    groups = call("THEIRSTACK_EXCLUDED_INDUSTRIES")
    assert {k: set(v) for k, v in groups.items()} == INDUSTRY_GROUPS


def test_excluded_industry_ids_are_unique_whole_numbers() -> None:
    ids = call("theirStackExcludedIndustryIds()")
    assert all(isinstance(i, int) and i > 0 for i in ids)
    assert len(ids) == len(set(ids))


def test_target_group_industries_stay_in_the_search() -> None:
    ids = set(call("theirStackExcludedIndustryIds()"))
    assert not ids & INDUSTRIES_KEPT


def test_repo_config_switches_the_industry_filter_on() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    assert cfg["suche"]["ohne_ausgeschlossene_branchen"] is True
