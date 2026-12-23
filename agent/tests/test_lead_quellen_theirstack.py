"""#254: Workflow „StepSales – Lead-Quellen (TheirStack)“: generierte Quelle und Code-Nodes.

Alle Daten fiktiv. Kein Test ruft TheirStack, Airtable oder n8n auf.
"""

from __future__ import annotations

import base64
import importlib.util
import json
import re
from typing import Any

import pytest
from n8n_code import N8N_DIR, extract_js, load_src, run_node
from test_lead_core import ts_item

GEN = N8N_DIR / "scripts" / "gen_lead_quellen.py"
NAME = "lead-quellen-theirstack"
NOW = "2026-12-10T14:00:00+01:00"
CONFIG = json.loads((N8N_DIR / "config" / "theirstack.json").read_text(encoding="utf-8"))
START = CONFIG["startwerte"]
SETTINGS = {
    "nur_zaehlen": True,
    "trigger": "manuell",
    "regel_ids": [],
    "started_at": NOW,
    "stamp": "20261210-140000",
    "monat": "2026-12",
    "clock": {"hour": 14, "weekday": 4},
    "ausfuehrung": "ohne-id",
}
# Ausgabe von „Start prüfen“ beim Hand-Start ohne Config-Werte.
START_MANUAL = {
    "_op": "go",
    "go": True,
    "reason": "",
    "log": False,
    "trigger": "manuell",
    "nur_zaehlen": True,
    "usd_per_credit": None,
    "weekday": None,
    "regel_ids": [],
    "clock": {"hour": 14, "weekday": 4},
    "monat": "2026-12",
}

# Zählung vom 2026-12-10, 00:29 bis 00:32 Uhr, in der Reihenfolge der Töpfe.
NIGHT = [1263, 4, 2, 2110, 0, 0, 4243, 0, 0]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GEN)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


SRC = load_src(f"{NAME}.ts")


def code(node: str) -> str:
    return extract_js(SRC, node)


def jsons(items: Any) -> list[dict[str, Any]]:
    return [i["json"] for i in items]


def plan(
    known: list[dict[str, Any]] | None = None,
    rules: Any = None,
    *,
    start: dict[str, Any] | None = None,
    runs: list[dict[str, Any]] | None = None,
    campaigns: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    nodes = {
        "Einstellungen": [SETTINGS],
        "Start prüfen": [START_MANUAL if start is None else start],
        "Lead-Regeln lesen": START["lead_regeln"] if rules is None else rules,
        "Kampagnen lesen": START["kampagnen"] if campaigns is None else campaigns,
        "Stellenanzeigen lesen": known or [],
        "Quell-Läufe des Monats lesen": runs or [],
    }
    return jsons(run_node(code("Töpfe planen"), nodes=nodes, now=NOW))


def allocate(
    counts: list[Any],
    *,
    settings: dict[str, Any] | None = None,
    balance: dict[str, Any] | None = None,
    known: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    planned = plan(known)
    einst = SETTINGS if settings is None else settings
    nodes = {
        "Einstellungen": [einst],
        "Start prüfen": [dict(START_MANUAL, nur_zaehlen=einst["nur_zaehlen"])],
        "Töpfe planen": planned,
        "Zählen": [
            c if isinstance(c, dict) else {"total_jobs": c, "total_companies": 0} for c in counts
        ],
        "Guthaben vorher": [{"credits_left": 268} if balance is None else balance],
        "Stellenanzeigen lesen": known or [],
    }
    paired = {"Zählen": list(range(len(counts)))}
    return jsons(run_node(code("Budget verteilen"), nodes=nodes, paired=paired, now=NOW))


# ---------- generierte Quelle und feste Eigenschaften ----------


def test_generated_source_is_up_to_date() -> None:
    expected = _gen().render(template=NAME)
    assert SRC.replace("\r\n", "\n") == expected, (
        f"src/{NAME}.ts veraltet – scripts/gen_lead_quellen.py ausführen"
    )


def test_embeds_both_libraries_and_only_the_search_settings() -> None:
    assert "function mapTheirStackItem" in SRC and "function theirStackBudget" in SRC
    assert not re.search(r"__[A-Z_]+__", SRC)
    # Die Startwerte gehören nicht in den Workflow: Die Regeln kommen aus Airtable.
    assert "K1_MULTIPOSTING" not in SRC and "rec2r6OBbsHsvpVNi" not in SRC


@pytest.mark.parametrize(
    "node",
    [
        "Firmen vorbereiten",
    ],
)
def test_storage_code_is_the_same_as_in_the_apify_import(node: str) -> None:
    assert code(node) == extract_js(load_src("lead-quellen.ts"), node)


def test_count_only_is_the_default_of_the_manual_start() -> None:
    assert "const NUR_ZAEHLEN = true;" in code("Einstellungen")
    out = jsons(run_node(code("Einstellungen"), now=NOW))
    assert out == [dict(SETTINGS, started_at="2026-12-10T14:00:00.000+01:00")]


def test_three_starts_and_only_the_webhook_is_public() -> None:
    assert SRC.count("trigger({") == 3
    assert "n8n-nodes-base.manualTrigger" in SRC and "n8n-nodes-base.scheduleTrigger" in SRC
    # Stündlich; ob ein Lauf fällig ist, entscheidet Config scraping_zeitplan_stunde.
    assert "field: 'cronExpression', expression: '5 * * * *'" in SRC
    assert SRC.count("path: 'stepsales-scraping-start'") == 1


@pytest.mark.parametrize(
    ("executed", "trigger", "ids"),
    [
        ({}, "manuell", []),
        ({"Zeitplan": True}, "zeitplan", []),
        ({"Start per Webhook": True}, "webhook", ["recREGELTEST00001"]),
    ],
)
def test_settings_know_which_start_ran(
    executed: dict[str, bool], trigger: str, ids: list[str]
) -> None:
    nodes = {"Anfrage prüfen": [{"ok": True, "regel_ids": ["recREGELTEST00001"]}]}
    flags = {"Start per Webhook": False, "Zeitplan": False, "Anfrage prüfen": True, **executed}
    for name in ("Start per Webhook", "Zeitplan"):
        nodes[name] = [{}]
    out = jsons(run_node(code("Einstellungen"), nodes=nodes, executed=flags, now=NOW))[0]
    assert (out["trigger"], out["regel_ids"]) == (trigger, ids)
    assert out["clock"] == {"hour": 14, "weekday": 4} and out["monat"] == "2026-12"


def cfg_rows(**values: str) -> list[dict[str, Any]]:
    return [
        {"id": f"recCFG{i:011d}", "Schlüssel": k, "Wert": v}
        for i, (k, v) in enumerate(values.items())
    ]


def start_check(trigger: str, rows: list[dict[str, Any]], hour: int = 14) -> list[dict[str, Any]]:
    einst = dict(SETTINGS, trigger=trigger, clock={"hour": hour, "weekday": 4})
    nodes = {"Einstellungen": [einst], "Config lesen": rows}
    return jsons(run_node(code("Start prüfen"), nodes=nodes, now=NOW))


def test_manual_start_needs_no_config_and_keeps_its_switch() -> None:
    out = start_check("manuell", [])
    assert out[0]["_op"] == "go" and out[0]["nur_zaehlen"] is True


@pytest.mark.parametrize("value", [None, "false", "ja", "1"])
def test_webhook_without_scraping_enabled_is_refused_and_logged(value: Any) -> None:
    rows = cfg_rows(scraping_enabled=value) if value is not None else []
    out = start_check("webhook", rows)
    assert len(out) == 1 and "_op" not in out[0]
    assert out[0]["Stufe"] == "warn" and "scraping_enabled_aus" in out[0]["Kurztext"]


def test_unreadable_config_refuses_the_webhook() -> None:
    out = start_check("webhook", [{"error": {"message": "TEST 500"}}])
    assert "Config nicht lesbar" in out[0]["Meldung"]


def test_schedule_tick_outside_the_hour_does_nothing_and_logs_nothing() -> None:
    rows = cfg_rows(scraping_enabled="true", scraping_zeitplan_stunde="6")
    assert start_check("zeitplan", rows, hour=14) == []
    assert start_check("zeitplan", cfg_rows(scraping_enabled="true"), hour=14) == []


def test_price_per_credit_is_read_by_the_embedded_code() -> None:
    # Prüft das Escaping der eingebetteten Bibliothek im Template-Literal (Befund Graphify).
    for value, usd in (("0.02", 0.02), ("0,5", 0.5), ("abc", None)):
        out = start_check("manuell", cfg_rows(theirstack_usd_je_credit=value))
        assert out[0]["usd_per_credit"] == usd


def test_capped_rules_overrides_replace_the_defaults() -> None:
    rules = capped_rules(Zeitplan="woechentlich", **{"Kostendeckel USD je Monat": 1.0})
    assert {r["Zeitplan"] for r in rules} == {"woechentlich"}
    assert {r["Kostendeckel USD je Monat"] for r in rules} == {1.0}


@pytest.mark.parametrize(("write", "count_only"), [("true", False), (None, True), ("nein", True)])
def test_automatic_start_writes_only_with_scraping_schreiben(write: Any, count_only: bool) -> None:
    values = {"scraping_enabled": "true", "scraping_zeitplan_stunde": "14"}
    if write is not None:
        values["scraping_schreiben"] = write
    out = start_check("zeitplan", cfg_rows(**values), hour=14)
    assert out[0]["_op"] == "go" and out[0]["nur_zaehlen"] is count_only


def auto_start(**over: Any) -> dict[str, Any]:
    base = dict(START_MANUAL, trigger="zeitplan", nur_zaehlen=True, usd_per_credit=0.01, weekday=1)
    base.update(over)
    return base


def capped_rules(**over: Any) -> list[dict[str, Any]]:
    base = {"Zeitplan": "taeglich", "Kostendeckel USD je Monat": 5.0}
    return [{**r, **base, **over} for r in START["lead_regeln"]]


def test_automatic_plan_without_monthly_cap_reads_nothing_and_alerts() -> None:
    out = plan(
        rules=[dict(r, Zeitplan="taeglich") for r in START["lead_regeln"]], start=auto_start()
    )
    assert len(out) == 1 and "pot" not in out[0]
    assert out[0]["Stufe"] == "error" and "monatsdeckel_fehlt" in out[0]["Meldung"]


def test_automatic_plan_with_caps_limits_the_rule() -> None:
    runs = [
        {
            "id": "recRUN1",
            "Lauf-ID": "indeed:ts-20261201-060500-K1_MULTIPOSTING-0-7",
            "Credits verbraucht": 498,
        }
    ]
    out = plan(rules=capped_rules(), start=auto_start(), runs=runs)
    pots = [o["pot"] for o in out if "pot" in o]
    assert (
        len(pots) == 6 and len(out) == 7
    )  # K1 hat den Monatsdeckel (500 Credits) bis auf 2 verbraucht, 3 Zählungen passen nicht mehr
    assert {p["rule_limit"] for p in pots} == {67}
    assert "K1 – letzte 7 Tage: monatsdeckel_erreicht" in out[-1]["Meldung"]
    # Echter Zeilenumbruch, kein „\\n“ als Text.
    assert "\n- K1 – letzte 7 Tage" in out[-1]["Meldung"] and "\\n" not in out[-1]["Meldung"]


def test_unreadable_month_runs_stop_every_rule() -> None:
    out = plan(rules=capped_rules(), start=auto_start(), runs=[{"error": {"message": "TEST"}}])
    assert len(out) == 1 and "quell_laeufe_nicht_lesbar" in out[0]["Meldung"]


def test_paused_campaign_is_not_scraped_and_nothing_due_is_silent() -> None:
    campaigns = [dict(c, Status="Pausiert") for c in START["kampagnen"]]
    # Nichts fällig: kein Eintrag im Fehler-Log, nur das Signal zum Freigeben der Sperre.
    assert plan(rules=capped_rules(), start=auto_start(), campaigns=campaigns) == [{"_op": "frei"}]
    with pytest.raises(RuntimeError, match="kampagne_pausiert"):
        plan(campaigns=campaigns)


def test_run_rows_carry_cost_and_cap_when_the_price_is_known() -> None:
    b = build()
    start = dict(START_MANUAL, usd_per_credit=0.02)
    planned = plan()
    planned[0]["pot"]["cap_run_usd"] = 3.0
    nodes = {"Aufbereiten": [b], "Start prüfen": [start], "Töpfe planen": planned}
    first = jsons(run_node(code("Läufe vorbereiten"), nodes=nodes, now=NOW))[0]
    assert first["Kosten USD"] == 0.1 and first["Kostendeckel USD"] == 3.0


# ---------- Webhook ----------


@pytest.mark.parametrize(
    ("body", "ok"),
    [
        ({}, True),
        (None, True),
        ({"regel_ids": ["recREGELTEST00001"]}, True),
        ({"regel_ids": "recREGELTEST0001"}, False),
        ({"regel_ids": ["DROP TABLE"]}, False),
        ({"nur_zaehlen": False}, False),
        ([], False),
    ],
)
def test_webhook_body_is_checked_before_anything_runs(body: Any, ok: bool) -> None:
    out = jsons(run_node(code("Anfrage prüfen"), input_json={"body": body}, now=NOW))[0]
    assert out["ok"] is ok


def test_webhook_answers_before_the_run_and_refuses_a_bad_body() -> None:
    chain = SRC[SRC.index("export default") :]
    assert (
        ".add(hook)\n  .to(checkRequest)\n"
        "  .to(isValidRequest.onTrue(respondAccepted).onFalse(respond400))" in chain
    )
    assert ".add(respondAccepted)\n  .to(settings)" in chain
    # Kein Abruf und kein Schreiben vor „Start frei?“.
    assert ".to(startCheck)\n  .to(isGo.onTrue(lockRow).onFalse(logRefused))" in chain
    # Sperre gegen parallele Läufe vor dem ersten Aufruf bei TheirStack.
    assert (
        ".add(lockRow)\n  .to(lockWrite)\n  .to(lockWait)\n  .to(lockRead)\n  .to(lockCheck)\n"
        "  .to(isLockFree.onTrue(balanceBefore).onFalse(logLockRefused))\n"
        "  .add(logLockRefused)\n  .to(releaseRow)"
    ) in chain


MINE = "Lead-Quellen (TheirStack) · Start · ts-20261210-140000 · 1001"
OTHER = "Lead-Quellen (TheirStack) · Start · ts-20261210-135959 · 1000"


def lock_check(
    read: list[dict[str, Any]], wrote: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    nodes = {
        "Einstellungen": [dict(SETTINGS, ausfuehrung="1001")],
        "Sperre vorbereiten": [{"Kurztext": MINE}],
        "Sperre setzen": [{"id": "recLOCK1"}] if wrote is None else wrote,
        "Sperren lesen": read,
    }
    return jsons(run_node(code("Sperre prüfen"), nodes=nodes, now=NOW))[0]


def test_lock_row_names_run_and_execution() -> None:
    nodes = {"Einstellungen": [dict(SETTINGS, ausfuehrung="1001")]}
    row = jsons(run_node(code("Sperre vorbereiten"), nodes=nodes, now=NOW))[0]
    assert row["Kurztext"] == MINE and row["Ausführungs-ID"] == "1001"
    assert row["Stufe"] == "info" and row["Erledigt"] is True and "_op" not in row


def test_only_the_first_start_goes_on() -> None:
    mine = {"id": "recLOCK2", "Kurztext": MINE, "Zeit": "2026-12-10T12:59:58.000Z"}
    other = {"id": "recLOCK1", "Kurztext": OTHER, "Zeit": "2026-12-10T12:59:50.000Z"}
    assert lock_check([mine]) == {"_op": "go"}
    refused = lock_check([mine, other])
    assert "_op" not in refused and refused["Stufe"] == "warn"
    assert "anderer_lauf_aktiv" in refused["Kurztext"] and OTHER in refused["Meldung"]


def release(executed: dict[str, bool], nodes: dict[str, list[dict[str, Any]]]) -> list[Any]:
    base = {
        "Einstellungen": [dict(SETTINGS, ausfuehrung="1001")],
        "Sperre setzen": [{"id": "recLOCK1"}],
    }
    flags = {
        n: False
        for n in ("Budget verteilen", "Aufbereiten", "Quell-Läufe speichern", "Lauf protokollieren")
    }
    flags.update({"Einstellungen": True, "Sperre setzen": True, **executed})
    return jsons(
        run_node(code("Freigabe vorbereiten"), nodes={**base, **nodes}, executed=flags, now=NOW)
    )


def test_lock_is_released_after_planning_and_after_a_count_run() -> None:
    out = release({}, {})
    assert out == [
        {
            "id": "recLOCK1",
            "Kurztext": "Lead-Quellen (TheirStack) · Ende · ts-20261210-140000 · 1001",
            "Meldung": out[0]["Meldung"],
        }
    ]
    # Der neue Kurztext fällt aus dem Filter der Sperren heraus.
    assert not out[0]["Kurztext"].startswith("Lead-Quellen (TheirStack) · Start · ")
    count_run = release({"Budget verteilen": True}, {"Budget verteilen": [{"_op": "summary"}]})
    assert len(count_run) == 1


def test_refused_start_frees_its_own_lock_line() -> None:
    # Abbruch wegen fremder Sperre: die eigene Zeile wird sofort freigegeben, sonst sperrte sie
    # spätere Starts bis zu 30 Minuten.
    out = release({"Sperre-Abbruch protokollieren": True}, {})
    assert len(out) == 1 and out[0]["id"] == "recLOCK1"
    # Ohne geschriebene Sperre (Ablehnung vor dem Setzen) gibt es nichts freizugeben.
    assert release({"Sperre setzen": False}, {"Sperre setzen": []}) == []


def test_write_run_keeps_the_lock_until_it_has_logged() -> None:
    summary = [{"_op": "summary"}, {"_op": "read", "body": {}}]
    valid = {"postings": [{"errors": []}]}
    assert release({"Budget verteilen": True}, {"Budget verteilen": summary}) == []
    mid = {"Budget verteilen": True, "Aufbereiten": True, "Quell-Läufe speichern": True}
    nodes = {"Budget verteilen": summary, "Aufbereiten": [valid], "Quell-Läufe speichern": [{}]}
    assert release(mid, nodes) == []
    # Ohne gültige Anzeige endet der Lauf nach „Quell-Läufe speichern“: dort freigeben.
    nodes_none = dict(nodes, **{"Aufbereiten": [{"postings": [{"errors": ["x"]}]}]})
    assert len(release(mid, nodes_none)) == 1
    done = dict(mid, **{"Lauf protokollieren": True})
    assert len(release(done, dict(nodes, **{"Lauf protokollieren": [{}]}))) == 1


def test_every_regular_end_leads_to_the_release() -> None:
    chain = SRC[SRC.index("export default") :]
    for part in (
        ".onFalse(hasNotice.onTrue(logPlan).onFalse(releaseRow))",
        ".add(logPlan)\n  .to(releaseRow)",
        ".to(isRead.onTrue(reserveRows).onFalse(releaseRow))",
        ".to(saveRuns)\n  .to(releaseRow)",
        ".to(logRun)\n  .to(releaseRow)",
        ".add(releaseRow)\n  .to(release)",
    ):
        assert part in chain, part


@pytest.mark.parametrize(
    ("read", "wrote"),
    [([{"error": {"message": "TEST 500"}}], None), ([], None), ([], [{"error": "TEST"}])],
)
def test_lock_fails_closed(read: list[dict[str, Any]], wrote: Any) -> None:
    out = lock_check(read, wrote)
    assert "_op" not in out and out["Stufe"] == "warn"


def test_no_secret_and_no_error_workflow_in_the_source() -> None:
    assert "Bearer" not in SRC and "headerParameters" not in SRC
    assert "newCredential('Theirstack')" in SRC
    # „Fehler-Stopp“ als Error-Workflow würde das Wählen abschalten.
    assert "errorWorkflow" not in SRC


def test_only_the_verified_endpoints_are_called() -> None:
    urls = set(re.findall(r"https://[^'\" ]+", SRC.split("const start = trigger")[1]))
    assert urls == {
        "https://api.theirstack.com/v1/billing/credit-balance",
        "https://api.theirstack.com/v1/jobs/search/count",
        "https://api.theirstack.com/v1/jobs/search",
        "https://content.airtable.com/v0/appLXW1HK6fe213yO/{{",
        "https://de.indeed.com/viewjob?jk=TEST",
    }
    schema = json.loads((N8N_DIR.parents[1] / "airtable" / "schema.json").read_text("utf-8"))
    ads = next(t for t in schema["tables"] if t["name"] == "Stellenanzeigen")
    field = next(f for f in ads["fields"] if f["name"] == "TheirStack Datensatz")
    assert f"/{field['id']}/uploadAttachment" in SRC


# ---------- Töpfe planen ----------


def test_plan_gives_one_item_per_pot_with_a_count_body() -> None:
    items = plan()
    assert len(items) == 9
    body = items[0]["count_body"]
    assert body["url_domain_not"] == ["linkedin.com"]
    assert "limit" not in body and "offset" not in body and "job_id_not" not in body
    assert len(body["job_title_or"]) == len(_gen().terms())


def test_plan_excludes_stored_ads_from_the_count() -> None:
    known = [{"id": "recAD1", "Quell-ID": "ts-5"}, {"id": "recAD2", "Quell-ID": "12345"}]
    assert plan(known)[0]["count_body"]["job_id_not"] == [5]


def test_plan_stops_the_run_when_no_rule_is_for_theirstack() -> None:
    rules = [dict(r, Lieferant="apify") for r in START["lead_regeln"]]
    with pytest.raises(RuntimeError, match="Kein Topf für TheirStack"):
        plan(rules=rules)


# ---------- Budget verteilen ----------


def test_count_run_returns_only_the_overview() -> None:
    out = allocate(NIGHT)
    assert len(out) == 1
    s = out[0]
    assert s["_op"] == "summary" and s["nur_zaehlen"] is True
    assert s["guthaben_vorher"] == 268
    assert s["kosten_zaehlen"] == 5  # fünf Töpfe mit Treffern, je 1 Credit
    assert s["budget_lesen"] == 263
    assert s["zu_lesen"] + s["ungenutzt"] == 263
    assert [t["vorhanden"] for t in s["toepfe"]] == NIGHT
    assert s["fehler"] == []


@pytest.mark.parametrize("switch", [True, None, "false", 0, "nein"])
def test_anything_but_an_explicit_false_reads_nothing(switch: Any) -> None:
    out = allocate(NIGHT, settings=dict(SETTINGS, nur_zaehlen=switch))
    assert [o["_op"] for o in out] == ["summary"]


def test_write_run_plans_exactly_the_budget() -> None:
    out = allocate(NIGHT, settings=dict(SETTINGS, nur_zaehlen=False))
    s, reads = out[0], out[1:]
    assert s["nur_zaehlen"] is False
    assert reads and all(r["_op"] == "read" for r in reads)
    assert sum(r["body"]["limit"] for r in reads) == s["zu_lesen"] <= 263
    assert s["zu_lesen"] + s["kosten_zaehlen"] <= 268
    for r in reads:
        assert r["body"]["url_domain_not"] == ["linkedin.com"]
        assert 1 <= r["body"]["limit"] <= 25 and r["body"]["offset"] < 5 * r["body"]["limit"]
    per_pot: dict[str, int] = {}
    for r in reads:
        per_pot[r["pot_key"]] = per_pot.get(r["pot_key"], 0) + r["body"]["limit"]
    assert per_pot == {t["key"]: t["zu_lesen"] for t in s["toepfe"] if t["zu_lesen"]}
    # Kampagne 1 bekommt nichts dazu; freie Credits gehen an die zwei Fenster von Kampagne 2.
    k1 = [t for t in s["toepfe"] if t["key"].startswith("K1_MULTIPOSTING|")]
    assert [t["zu_lesen"] for t in k1] == [44, 4, 2] and all(t["umgelegt"] <= 0 for t in k1)


def test_unreadable_balance_reads_nothing() -> None:
    out = allocate(
        NIGHT,
        settings=dict(SETTINGS, nur_zaehlen=False),
        balance={"error": {"message": "401 TEST"}},
    )
    assert len(out) == 1
    assert out[0]["budget_lesen"] == 0 and out[0]["zu_lesen"] == 0
    assert any("Guthaben vorher nicht lesbar" in e for e in out[0]["fehler"])


def test_balance_below_the_cap_limits_the_budget() -> None:
    s = allocate(NIGHT, balance={"credits_left": 40})[0]
    assert s["budget_lesen"] == 35 and s["zu_lesen"] <= 35


def test_failed_count_reads_nothing_from_that_pot_and_is_reported() -> None:
    counts: list[Any] = list(NIGHT)
    counts[0] = {"error": {"message": "422 TEST"}}
    out = allocate(counts, settings=dict(SETTINGS, nur_zaehlen=False))
    s = out[0]
    assert s["toepfe"][0]["vorhanden"] is None and s["toepfe"][0]["zu_lesen"] == 0
    assert [e for e in s["fehler"] if "K1_MULTIPOSTING|0-7|indeed" in e] == [
        "Zählung K1_MULTIPOSTING|0-7|indeed: 422 TEST"
    ]
    assert not [r for r in out[1:] if r["pot_key"] == "K1_MULTIPOSTING|0-7|indeed"]
    assert s["kosten_zaehlen"] == 4


# ---------- Verbrauch vor dem Lesen vormerken (#217) ----------


def reserve(usd: float | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    out = allocate(NIGHT, settings=dict(SETTINGS, nur_zaehlen=False))
    nodes = {
        "Budget verteilen": out,
        "Start prüfen": [dict(START_MANUAL, usd_per_credit=usd)],
        "Töpfe planen": plan(),
    }
    return out, jsons(run_node(code("Verbrauch vormerken"), nodes=nodes, now=NOW))


def test_spend_is_reserved_before_anything_is_paid() -> None:
    chain = SRC[SRC.index("export default") :]
    order = ".add(reserveRows)\n  .to(saveReserve)\n  .to(requests)\n  .to(readAds)"
    assert order in chain and chain.count(".to(readAds)") == 1
    # Scheitert das Vormerken, bricht der Lauf ab, bevor er Anzeigen kauft.
    node = SRC[SRC.index("const saveReserve = node(") : SRC.index("const requests = node(")]
    assert "onError" not in node and "operation: 'upsert'" in node and "columns: RUN_MATCH" in node


def test_reserved_spend_is_the_most_the_run_can_cost() -> None:
    out, rows = reserve(usd=0.02)
    s = out[0]
    assert sum(r["Credits verbraucht"] for r in rows) == s["zu_lesen"] + s["kosten_zaehlen"]
    first = rows[0]
    # Regel-ID am Ende: der Monatsverbrauch bleibt bei der Regel.
    assert first["Lauf-ID"] == "indeed:ts-20261210-140000-K1_MULTIPOSTING-0-7-recuhZoq07BWQB15C"
    assert (first["Status"], first["Credits verbraucht"], first["Kosten USD"]) == (
        "running",
        45,
        0.9,
    )
    assert [r["Lauf-ID"] for r in rows] == [t["run_id"] for t in s["toepfe"]]


def test_a_run_that_breaks_off_counts_for_the_monthly_cap() -> None:
    _, rows = reserve()
    stored = [{"id": f"recRUN{i}", **row} for i, row in enumerate(rows)]
    # K1 darf 2 USD bei 0,04 USD je Credit = 50 Credits, vorgemerkt sind 53.
    rules = capped_rules(**{"Kostendeckel USD je Monat": 2.0})
    start = auto_start(usd_per_credit=0.04)
    stopped = "K1 – letzte 7 Tage: monatsdeckel_erreicht"
    assert not any(stopped in o.get("Meldung", "") for o in plan(rules=rules, start=start))
    assert stopped in plan(rules=rules, start=start, runs=stored)[-1]["Meldung"]


def test_requests_keep_their_order_for_the_index() -> None:
    out = allocate(NIGHT, settings=dict(SETTINGS, nur_zaehlen=False))
    assert jsons(run_node(code("Abrufe"), nodes={"Budget verteilen": out}, now=NOW)) == out[1:]


# ---------- Aufbereiten und Speichern ----------


def build(original_url: bool = False) -> dict[str, Any]:
    planned = plan()
    key = planned[0]["pot"]["key"]
    summary = {
        "_op": "summary",
        "run": "ts-20261210-140000",
        "started_at": NOW,
        "toepfe": [
            {
                "key": p["pot"]["key"],
                "run_id": f"TEST-Lauf {p['pot']['key']}",
                "topf": p["pot"]["label"],
                "vorhanden": None if i == 8 else 10,
                "geplant": 3,
                "umgelegt": 0,
                "zu_lesen": 3,
            }
            for i, p in enumerate(planned)
        ],
    }
    reads = [
        {"_op": "read", "pot_key": key, "request": 1, "body": {}},
        {"_op": "read", "pot_key": key, "request": 2, "body": {}},
    ]
    good = ts_item(
        id=101,
        hiring_team=[{"full_name": "TEST Person", "role": "HR"}],
        final_url="https://karriere.test-mueller.example.com/jobs/101",
    )
    linkedin = ts_item(
        id=102,
        source_url="https://www.linkedin.com/jobs/view/TESTFIKTIV02",
        url="https://www.linkedin.com/jobs/view/TESTFIKTIV02",
    )
    closed = ts_item(id=103, closed_at="2026-12-09")
    nodes = {
        "Start prüfen": [{**START_MANUAL, "original_url": original_url}],
        "Budget verteilen": [summary, *reads],
        "Töpfe planen": planned,
        "Anzeigen lesen": [
            {"data": [good, linkedin, closed, good], "metadata": {}},
            {"error": {"message": "402 TEST"}},
        ],
        "Firmen lesen": [],
    }
    out = run_node(code("Aufbereiten"), nodes=nodes, paired={"Anzeigen lesen": [0, 1]}, now=NOW)
    return jsons(out)[0]


def test_build_stores_every_paid_ad_with_its_reason() -> None:
    b = build()
    by_key = {p["anzeigen_key"]: p for p in b["postings"]}
    assert set(by_key) == {"indeed:ts-101", "indeed:ts-102", "indeed:ts-103"}
    assert by_key["indeed:ts-101"]["errors"] == []
    assert "linkedin_excluded" in by_key["indeed:ts-102"]["errors"]
    assert by_key["indeed:ts-103"]["online"] is False
    assert set(b["raw"]) == set(by_key)
    assert b["raw"]["indeed:ts-101"]["id"] == 101
    pot = b["pots"][0]
    assert pot["gelesen"] == 4 and pot["gueltig"] == 2
    assert pot["errors"] == ["doppelt geliefert: indeed:ts-101", "Abruf 2: 402 TEST"]
    # Dieselbe Lauf-ID wie beim Vormerken, sonst zählte der Verbrauch doppelt (#217).
    assert pot["run_id"] == "TEST-Lauf K1_MULTIPOSTING|0-7|indeed"


def test_build_groups_the_company_with_the_domain_from_theirstack() -> None:
    companies = build()["companies"]
    assert len(companies) == 1
    assert companies[0]["website_domain"] == "test-mueller.example.com"
    assert companies[0]["website_domain_source"] == "theirstack"
    assert companies[0]["size_source"] == "theirstack"
    assert sorted(companies[0]["postings"]) == ["indeed:ts-101", "indeed:ts-103"]


def test_hiring_team_never_becomes_a_contact() -> None:
    p = next(x for x in build()["postings"] if x["anzeigen_key"] == "indeed:ts-101")
    assert "TEST Person" in p["hiring_team_text"]
    assert "TEST Person" not in (p.get("contact_name") or "")


def test_run_rows_use_the_exact_provider_value_and_one_row_per_pot() -> None:
    b = build()
    nodes = {"Aufbereiten": [b], "Start prüfen": [START_MANUAL], "Töpfe planen": plan()}
    rows = jsons(run_node(code("Läufe vorbereiten"), nodes=nodes, now=NOW))
    assert len(rows) == 9
    first = rows[0]
    # Airtable legt den Auswahlwert beim ersten Schreiben an (typecast, #252): genaue Schreibweise.
    assert {r["Provider"] for r in rows} == {"theirstack"}
    assert first["Quelle"] == "indeed" and first["Status"] == "partial"
    assert first["Kampagne"] == ["rec2r6OBbsHsvpVNi"]
    assert first["Topf"] == "K1_MULTIPOSTING · letzte 7 Tage · indeed"
    assert (first["Anzeigen vorhanden"], first["Credits geplant"], first["Credits umgelegt"]) == (
        10,
        3,
        0,
    )
    # Gelesene Anzeigen plus 1 Credit für die Zählung mit Treffern.
    assert (first["Anzeigen gelesen"], first["Credits verbraucht"]) == (4, 5)
    assert "Anzeigen vorhanden" not in rows[8]
    assert rows[1]["Status"] == "succeeded" and rows[1]["Anzeigen gelesen"] == 0
    assert "Actor" not in first and "Kostendeckel USD" not in first and "Kosten USD" not in first


def test_company_rows_write_the_exact_domain_source_value() -> None:
    b = build()
    rows = jsons(run_node(code("Firmen vorbereiten"), nodes={"Aufbereiten": [b]}, now=NOW))
    assert rows[0]["Website-Domain Quelle"] == "theirstack"
    assert rows[0]["Größe Quelle"] == "theirstack"


def test_posting_rows_carry_hiring_team_online_and_links() -> None:
    b = build()
    nodes = {
        "Aufbereiten": [b],
        "Firmen neu lesen": [
            {
                "id": "recFIRMA1",
                "Firmen-Schlüssel": "testmueller",
                "PLZ": "50667",
                "Website-Domain": "test-mueller.example.com",
                "Website-Domain Quelle": "theirstack",
            }
        ],
        "Quell-Läufe speichern": [{"id": "recLAUF1", "Lauf-ID": b["pots"][0]["run_id"]}],
    }
    rows = {
        r["Anzeigen-Key"]: r
        for r in jsons(run_node(code("Anzeigen vorbereiten"), nodes=nodes, now=NOW))
    }
    good = rows["indeed:ts-101"]
    assert good["Quelle"] == "indeed" and good["Quell-ID"] == "ts-101"
    assert good["Firma"] == ["recFIRMA1"] and good["Quell-Lauf"] == ["recLAUF1"]
    assert "TEST Person" in good["Hiring-Team (TheirStack)"]
    assert good["Online"] is True and rows["indeed:ts-103"]["Online"] is False
    assert "linkedin_excluded" in rows["indeed:ts-102"]["Fehler"]
    assert "Firma" not in rows["indeed:ts-102"]
    assert "Kontakt Name" not in good or "TEST Person" not in good["Kontakt Name"]


def test_original_url_is_written_only_with_the_switch() -> None:
    """#306: Ohne Schalter fehlt das Feld ganz (Airtable lehnt unbekannte Feldnamen ab)."""

    def rows(b: dict[str, Any]) -> dict[str, dict[str, Any]]:
        nodes = {"Aufbereiten": [b], "Firmen neu lesen": [], "Quell-Läufe speichern": []}
        out = jsons(run_node(code("Anzeigen vorbereiten"), nodes=nodes, now=NOW))
        return {r["Anzeigen-Key"]: r for r in out}

    assert all("Original-URL" not in r for r in rows(build()).values())
    on = rows(build(original_url=True))
    good = on["indeed:ts-101"]
    assert good["Original-URL"] == "https://karriere.test-mueller.example.com/jobs/101"
    assert good["URL"] == "https://de.indeed.com/viewjob?jk=TESTFIKTIV01"
    # ohne eigene Adresse der Firma bleibt das Feld weg, statt eine bekannte Adresse zu leeren
    assert "Original-URL" not in on["indeed:ts-103"]


def build_one(item: dict[str, Any]) -> dict[str, Any]:
    """Aufbereiten mit genau einer gelesenen Anzeige."""
    planned = plan()
    key = planned[0]["pot"]["key"]
    summary = {
        "_op": "summary",
        "run": "ts-20261210-140000",
        "started_at": NOW,
        "toepfe": [
            {
                "key": p["pot"]["key"],
                "run_id": f"TEST-Lauf {p['pot']['key']}",
                "topf": p["pot"]["label"],
                "vorhanden": None if i == 8 else 10,
                "geplant": 3,
                "umgelegt": 0,
                "zu_lesen": 3,
            }
            for i, p in enumerate(planned)
        ],
    }
    nodes = {
        "Start prüfen": [{**START_MANUAL, "original_url": False}],
        "Budget verteilen": [summary, {"_op": "read", "pot_key": key, "request": 1, "body": {}}],
        "Töpfe planen": planned,
        "Anzeigen lesen": [{"data": [item], "metadata": {}}],
        "Firmen lesen": [],
    }
    out = run_node(code("Aufbereiten"), nodes=nodes, paired={"Anzeigen lesen": [0]}, now=NOW)
    return jsons(out)[0]


def test_posting_rows_write_firm_ad_count_and_stand_from_theirstack() -> None:
    """#499: Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum des Abrufs."""
    b = build()
    good = b["postings"][0]
    assert good["firm_ads_30_days"] == 2  # ts_item: num_jobs_last_30_days = 2
    assert good["firm_ads_stand"] == "2026-12-10"
    nodes = {"Aufbereiten": [b], "Firmen neu lesen": [], "Quell-Läufe speichern": []}
    rows = {
        r["Anzeigen-Key"]: r
        for r in jsons(run_node(code("Anzeigen vorbereiten"), nodes=nodes, now=NOW))
    }
    assert rows["indeed:ts-101"]["Anzahl Anzeigen 30 Tage"] == 2
    assert rows["indeed:ts-101"]["Anzahl Anzeigen Stand"] == "2026-12-10"
    # LinkedIn-Anzeige wird mit Grund gespeichert, trägt aber dieselbe Zahl wie ihr Datensatz.
    assert rows["indeed:ts-102"]["Anzahl Anzeigen 30 Tage"] == 2

    for bad in (None, -1, 1.5, "2"):
        item = ts_item(
            id=191, company_object={"name": "TEST Müller GmbH", "num_jobs_last_30_days": bad}
        )
        b2 = build_one(item)
        row = jsons(
            run_node(
                code("Anzeigen vorbereiten"),
                nodes={"Aufbereiten": [b2], "Firmen neu lesen": [], "Quell-Läufe speichern": []},
                now=NOW,
            )
        )[0]
        assert row["Anzeigen-Key"] == "indeed:ts-191"
        assert "Anzahl Anzeigen 30 Tage" not in row
        assert "Anzahl Anzeigen Stand" not in row


@pytest.mark.parametrize(
    ("value", "on"), [("true", True), (None, False), ("", False), ("false", False), ("ja", False)]
)
def test_start_check_passes_the_original_url_switch(value: Any, on: bool) -> None:
    out = start_check("manuell", cfg_rows(theirstack_original_url=value) if value else [])
    assert out[0]["_op"] == "go" and out[0]["original_url"] is on
    assert "{Schlüssel} = 'theirstack_original_url'" in load_src("lead-quellen-theirstack.ts")


def test_attachment_is_the_unchanged_dataset_and_never_added_twice() -> None:
    b = build()
    nodes = {
        "Aufbereiten": [b],
        "Stellenanzeigen lesen": [
            {
                "id": "recAD103",
                "Anzeigen-Key": "indeed:ts-103",
                "TheirStack Datensatz": [{"id": "attTEST"}],
            }
        ],
        "Stellenanzeigen speichern": [
            {"id": "recAD101", "fields": {"Anzeigen-Key": "indeed:ts-101"}},
            {"id": "recAD103", "fields": {"Anzeigen-Key": "indeed:ts-103"}},
            {"id": "recADX", "fields": {"Anzeigen-Key": "indeed:ts-999"}},
        ],
    }
    out = jsons(run_node(code("Anhänge vorbereiten"), nodes=nodes, now=NOW))
    assert [o["record_id"] for o in out] == ["recAD101"]
    assert out[0]["filename"] == "theirstack-indeed-ts-101.json"
    assert json.loads(base64.b64decode(out[0]["file"]).decode("utf-8")) == b["raw"]["indeed:ts-101"]


def overview(after: Any, uploads: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    b = build()
    summary = {
        "guthaben_vorher": 268,
        "kosten_zaehlen": 5,
        "budget_lesen": 263,
        "zu_lesen": 4,
        "ungenutzt": 259,
        "fehler": [],
    }
    for pot in b["pots"]:
        pot["errors"] = []
    nodes = {
        "Aufbereiten": [b],
        "Budget verteilen": [summary],
        "Guthaben nachher": [after],
        "Datensatz hochladen": uploads or [],
    }
    executed = {"Datensatz hochladen": uploads is not None}
    return jsons(run_node(code("Übersicht"), nodes=nodes, executed=executed, now=NOW))[0]


def test_overview_is_info_when_balance_and_reads_agree() -> None:
    o = overview({"credits_left": 259}, uploads=[{"id": "recAD101"}])
    assert o["Stufe"] == "info" and o["Quelle"] == "n8n" and o["Testdaten"] is False
    assert o["Workflow"] == "StepSales – Lead-Quellen (TheirStack)"
    assert "Guthaben vorher 268, nachher 259, Differenz 9" in o["Meldung"]
    assert "K1_MULTIPOSTING · letzte 7 Tage · indeed: 10 / 3 / 0 / 4 / 2" in o["Meldung"]
    assert "Anhänge 1" in o["Meldung"]


@pytest.mark.parametrize(
    ("after", "uploads", "needle"),
    [
        ({"credits_left": 250}, None, "Guthaben-Differenz 18 weicht ab"),
        ({"error": {"message": "500 TEST"}}, None, "Guthaben nachher nicht lesbar"),
        (
            {"credits_left": 259},
            [{"error": {"message": "413 TEST"}}],
            "Anhänge nicht hochgeladen: 1",
        ),
    ],
)
def test_overview_warns_when_something_does_not_add_up(
    after: Any, uploads: Any, needle: str
) -> None:
    o = overview(after, uploads)
    assert o["Stufe"] == "warn" and needle in o["Meldung"]


def test_other_workflows_generate_without_the_theirstack_files(tmp_path: Any) -> None:
    # Graphify, #287: Die drei bestehenden Workflows dürfen nicht an TheirStack-Dateien hängen.
    import shutil

    root = tmp_path / "workflows"
    for part in ("templates", "config", "src/lib"):
        shutil.copytree(N8N_DIR / part, root / part)
    (root / "src" / "lib" / "theirstack-core.js").unlink()
    (root / "config" / "theirstack.json").unlink()
    mod = _gen()
    mod.ROOT = root
    for name in ("lead-quellen", "leads-aus-firmen", "anzeigentext-nachtragen"):
        assert mod.render(template=name) == load_src(f"{name}.ts").replace("\r\n", "\n")
    with pytest.raises(FileNotFoundError):
        mod.render(template=NAME)


def test_generator_refuses_a_misspelled_placeholder(tmp_path: Any) -> None:
    # Graphify, #287: Ein vertippter Platzhalter darf keinen Workflow ohne Bibliothek ergeben.
    import shutil

    root = tmp_path / "workflows"
    for part in ("templates", "config", "src/lib"):
        shutil.copytree(N8N_DIR / part, root / part)
    tpl = root / "templates" / f"{NAME}.template.ts"
    tpl.write_text(tpl.read_text("utf-8").replace("__TSLIB__", "__TS_LIB__"), encoding="utf-8")
    mod = _gen()
    mod.ROOT = root
    with pytest.raises(ValueError, match="__TS_LIB__"):
        mod.render(template=NAME)


def test_known_exclusions_of_a_company_are_kept() -> None:
    # Graphify, #287: Ein neuer Lauf darf einen früheren Ausschluss nicht überschreiben.
    assert "'Ausschlüsse'" in SRC.split("name: 'Firmen lesen'")[1].split("credentials")[0]
    planned = plan()
    key = planned[0]["pot"]["key"]
    summary = {
        "_op": "summary",
        "run": "ts-20261210-140000",
        "started_at": NOW,
        "toepfe": [
            {
                "key": p["pot"]["key"],
                "run_id": f"TEST-Lauf {p['pot']['key']}",
                "topf": p["pot"]["label"],
                "vorhanden": 1,
                "geplant": 1,
                "umgelegt": 0,
                "zu_lesen": 1,
            }
            for p in planned
        ],
    }
    known = {
        "id": "recFIRMA1",
        "Name": "TEST Müller GmbH",
        "Firmen-Schlüssel": "testmueller",
        "PLZ": "50667",
        "Website-Domain": "test-mueller.example.com",
        "Website-Domain Quelle": "theirstack",
        "Ausschlüsse": ["personaldienstleister"],
    }
    big = ts_item(id=201)
    big["company_object"]["employee_count"] = 900
    nodes = {
        "Start prüfen": [START_MANUAL],
        "Budget verteilen": [summary, {"_op": "read", "pot_key": key, "request": 1, "body": {}}],
        "Töpfe planen": planned,
        "Anzeigen lesen": [{"data": [big], "metadata": {}}],
        "Firmen lesen": [known],
    }
    out = jsons(run_node(code("Aufbereiten"), nodes=nodes, paired={"Anzeigen lesen": [0]}, now=NOW))
    companies = out[0]["companies"]
    assert [c["id"] for c in companies] == ["recFIRMA1"]
    assert set(companies[0]["exclusions"]) >= {"personaldienstleister", "zu_gross"}
