"""Airtable-Aufrufe je Workflow (#226): Die Zählung in ``airtable_calls.py`` folgt dem Quelltext.

Ohne diese Tests veraltet die Tabelle in ``docs/runbooks/airtable-api-verbrauch.md`` still: Ein
neuer Airtable-Node oder ein anderer Zeitplan ändert den Monatsverbrauch, und niemand merkt es.
Kein Netz, kein Aufruf gegen n8n oder Airtable.
"""

from __future__ import annotations

import re

import airtable_calls as ac
import pytest

FILES = ac.workflow_files()
N8N_README = ac.ROOT / "n8n" / "workflows" / "README.md"
DASHBOARD = ac.ROOT / "dashboard"


def _src(filename: str) -> str:
    return (ac.SRC_DIR / filename).read_text(encoding="utf-8")


# ---- Quelltext lesen ---------------------------------------------------------------------------


def test_every_workflow_file_has_a_model() -> None:
    assert len(FILES) >= 19
    assert set(FILES) == set(ac.PATHS), "neue oder entfernte Workflow-Datei: PATHS nachziehen"


@pytest.mark.parametrize("filename", FILES)
def test_parser_finds_every_airtable_node(filename: str) -> None:
    """Gegenprobe mit einer einfachen Textsuche: Der Parser übersieht keinen Node."""
    text = _src(filename)
    wf = ac.parse(filename)
    assert len(wf.airtable) == text.count(f"type: '{ac.AIRTABLE_TYPE}'")
    assert len({n.name for n in wf.airtable}) == len(wf.airtable), "Node-Namen doppelt"
    assert len(wf.sub_calls) == text.count(f"type: '{ac.SUB_TYPE}'")
    assert wf.triggers, "Workflow ohne Auslöser"
    for node in wf.airtable:
        assert node.table != "?" and not node.table.startswith("T_"), node


@pytest.mark.parametrize("filename", FILES)
def test_every_airtable_node_is_on_a_path(filename: str) -> None:
    """Kommt ein Node dazu oder fällt einer weg, sind PATHS und das Dokument nachzuziehen."""
    wf = ac.parse(filename)
    on_paths = {
        step.node
        for path in ac.PATHS[filename].values()
        for step in path.steps
        if isinstance(step, ac.Step)
    }
    http_on_paths = {
        step.node
        for path in ac.PATHS[filename].values()
        for step in path.steps
        if isinstance(step, ac.Http)
    }
    assert on_paths == {n.name for n in wf.airtable}
    assert http_on_paths == {h.name for h in wf.http_airtable}


@pytest.mark.parametrize("filename", FILES)
def test_every_path_can_be_counted(filename: str) -> None:
    for name in ac.PATHS[filename]:
        assert ac.requests(filename, name) >= 1
    if ac.PATHS[filename]:
        assert ac.usual(filename) <= ac.longest(filename)


def test_sub_workflow_calls_are_on_a_path() -> None:
    """Jeder Aufruf eines anderen Workflows zählt mit: als Sub im Weg oder als Sofort-Lauf."""
    file_of = {ac.parse(f).title: f for f in FILES}
    for filename in FILES:
        wf = ac.parse(filename)
        subs = {
            step.file
            for path in ac.PATHS[filename].values()
            for step in path.steps
            if isinstance(step, ac.Sub)
        }
        for call in wf.sub_calls:
            assert call.target in file_of, call
            if call.target == "Dispatcher":
                # Läuft ohne zu warten und liest alles neu: eigener Verbraucher in der Hochrechnung.
                assert call.waits is False
            else:
                assert file_of[call.target] in subs, f"{filename}: {call.name} fehlt in PATHS"


def test_rules_the_model_relies_on() -> None:
    """Die einfache Rechnung gilt nur, solange diese Eigenschaften im Quelltext stehen."""
    for filename in FILES:
        for node in ac.parse(filename).airtable:
            if node.operation == "search":
                # Sonst liefe die Suche je Eingabe-Eintrag einmal (Node ab Version 2.1).
                assert node.execute_once, f"{filename}: {node.name} ohne executeOnce"
                assert node.return_all or (node.limit or 0) <= ac.PAGE_SIZE, node
            if node.operation == "update":
                # Ohne id läse der Node vor dem Schreiben die ganze Tabelle.
                assert node.match_on_id is True, f"{filename}: {node.name} ohne id-Abgleich"


def test_return_all_defaults_to_true_when_missing() -> None:
    """„Find active calls“ nennt returnAll nicht; es gilt der Standard des Nodes."""
    assert "returnAll" not in _src("dispatcher.ts").split("name: 'Find active calls'")[1][:400]
    assert ac.parse("dispatcher.ts").node("Find active calls").return_all is True


def test_direct_http_calls_to_airtable() -> None:
    found = {f: [h.name for h in ac.parse(f).http_airtable] for f in FILES}
    assert {f: names for f, names in found.items() if names} == {
        "lead-quellen-theirstack.ts": ["Datensatz hochladen"],
        "nach-zahlung.ts": ["Upload file"],
    }


# ---- Regeln je Anfrage -------------------------------------------------------------------------


def _node(**kw: object) -> ac.AirtableNode:
    base: dict[str, object] = {
        "name": "x",
        "operation": "search",
        "table": "Leads",
        "return_all": True,
        "limit": None,
        "execute_once": True,
        "always_output": True,
        "filtered": False,
        "match_on_id": None,
    }
    return ac.AirtableNode(**{**base, **kw})  # type: ignore[arg-type]


def test_reading_costs_one_request_per_hundred_records() -> None:
    assert [ac.pages(n) for n in (0, 1, 100, 101, 216, 2000)] == [1, 1, 1, 2, 3, 20]
    assert ac.step_requests(_node(), items=7, pages=3) == 3
    assert ac.step_requests(_node(return_all=False, limit=50), items=7, pages=3) == 1
    assert ac.step_requests(_node(execute_once=False), items=7, pages=3) == 21


def test_writing_costs_one_request_per_item() -> None:
    for op in ("create", "upsert", "get", "deleteRecord"):
        assert ac.step_requests(_node(operation=op, execute_once=False), items=4, pages=1) == 4
    update = _node(operation="update", execute_once=False, match_on_id=True)
    assert ac.step_requests(update, items=4, pages=1) == 4
    with pytest.raises(AssertionError, match="ganze Tabelle"):
        ac.step_requests(_node(operation="update", match_on_id=False), items=1, pages=1)


# ---- Zeitpläne ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expr", "workday", "weekend"),
    [
        ("*/2 8-17 * * 1-5", 300, 0),
        ("*/10 * * * *", 144, 144),
        ("*/10 8-19 * * 1-5", 72, 0),
        ("30 7 * * 1-5", 1, 0),
        ("15 3 * * *", 1, 1),
        ("0 0-7,20-23 * * 1-5", 12, 0),
        ("0 * * * 0,6", 0, 24),
    ],
)
def test_schedule_counts_runs(expr: str, workday: int, weekend: int) -> None:
    s = ac.Schedule.of(expr)
    assert (s.per_workday, s.per_weekend_day) == (workday, weekend)
    assert s.per_month(22, 30) == 22 * workday + 8 * weekend


@pytest.mark.parametrize("expr", ["* * *", "0 0 1 * *", "0 0 * 1 *", "61 * * * *"])
def test_schedule_rejects_what_it_cannot_count(expr: str) -> None:
    with pytest.raises(ValueError):
        ac.Schedule.of(expr)


def test_dispatcher_ticks_inside_the_call_window() -> None:
    assert ac.call_window() == (9 * 60, 16 * 60 + 45)
    assert ac.window_minutes() == 465
    assert ac._dispatcher_ticks() == (233, 67)


def test_schedules_in_source_match_the_readme() -> None:
    """Der Cron-Ausdruck steht an zwei Stellen: im Quelltext und in der Übersicht des README."""
    readme = N8N_README.read_text(encoding="utf-8")
    scheduled = {f: t.cron for f in FILES for t in ac.parse(f).triggers if t.cron}
    assert len(scheduled) == 8
    for filename, cron in scheduled.items():
        assert f"Cron `{cron}`" in readme, f"{filename}: {cron} fehlt im README"


# ---- Gezählte Wege -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("filename", "path", "values", "expected"),
    [
        ("dispatcher.ts", "gate_closed", {}, 2),
        ("dispatcher.ts", "no_lead", {}, 4),
        ("dispatcher.ts", "lines_full", {}, 9),
        ("dispatcher.ts", "lines_full", {"pa": 2, "pc": 6}, 15),
        ("dispatcher.ts", "dial", {"k": 1}, 16),
        ("dispatcher.ts", "dial", {"k": 3}, 22),
        ("dispatcher.ts", "dial_failed", {"k": 1}, 17),
        ("agent-tools.ts", "log_call_outcome", {}, 5),
        ("agent-tools.ts", "create_offer", {}, 9),
        ("agent-tools.ts", "send_followup", {}, 12),
        ("agent-tools.ts", "send_payment_link_failed", {}, 13),
        ("mail-senden.ts", "sent", {}, 6),
        ("inbound.ts", "lookup_known", {}, 9),
        ("alert.ts", "quiet", {}, 4),
        ("alert.ts", "alert", {"d": 3, "a": 5}, 12),
        ("ergebnisabgleich.ts", "quiet", {}, 5),
        ("nach-zahlung.ts", "quiet", {}, 6),
        ("nach-zahlung.ts", "new_customer", {"n": 2}, 26),
        ("zahlung.ts", "invoice", {}, 9),
        ("zahlung.ts", "webhook_paid", {}, 4),
        ("tagesbericht.ts", "report", {"pc": 4}, 8),
        ("livekit-ereignisse.ts", "result_known", {}, 2),
        ("leads-aus-firmen.ts", "build", ac.EXAMPLE_VARS["leads-aus-firmen.ts"], 64),
    ],
)
def test_requests_per_path(filename: str, path: str, values: dict[str, int], expected: int) -> None:
    assert ac.requests(filename, path, **values) == expected


def test_unknown_node_on_a_path_fails_loudly() -> None:
    ac.PATHS["fehler-stopp.ts"]["broken"] = ac._p("kaputt", "Gibt es nicht")
    try:
        with pytest.raises(KeyError, match="Gibt es nicht"):
            ac.requests("fehler-stopp.ts", "broken")
    finally:
        del ac.PATHS["fehler-stopp.ts"]["broken"]


# ---- Dashboard ---------------------------------------------------------------------------------


def test_dashboard_overview_matches_its_source() -> None:
    """Acht Anfragen je Abruf, Seitengrenze 20 für Leads und Anrufe, Abruf alle 60 Sekunden."""
    source = (DASHBOARD / "src" / "airtable.ts").read_text(encoding="utf-8")
    load_raw = source.split("export async function loadRaw", 1)[1].split("\nexport ", 1)[0]
    # Eine Abfrage je Tabelle; liest das Dashboard eine weitere Tabelle, ändert sich die Rechnung.
    tables = set(re.findall(r"TABLES\.(\w+)", load_raw))
    assert tables == {
        "config",
        "packages",
        "leads",
        "calls",
        "offers",
        "payments",
        "errors",
        "campaigns",
    }
    assert ac.dashboard_requests_per_load(leads=59, calls_8_days=0) == len(tables) == 8
    limits = re.search(r"MAX_PAGES = \{([^}]*)\}", source)
    assert limits and "leads: 20" in limits.group(1) and "calls: 20" in limits.group(1)
    assert ac.dashboard_requests_per_load(leads=10**6, calls_8_days=10**6) == 6 + 20 + 20
    app = (DASHBOARD / "public" / "app.js").read_text(encoding="utf-8")
    assert "const REFRESH_MS = 60_000;" in app
    assert '"CACHE_TTL_SECONDS": "60"' in (DASHBOARD / "wrangler.jsonc").read_text(encoding="utf-8")
    assert ac.Assumptions().dashboard_loads_per_hour == 60


# ---- Hochrechnung ------------------------------------------------------------------------------


def test_fixed_base_without_a_single_call() -> None:
    a = ac.Assumptions()
    today, off, on = (ac.fixed_base(a, mode) for mode in ("today", "off", "on"))
    assert today["Alert"] == 144 * 30 * 4 == 17_280
    assert today["Nach Zahlung"] == 0 and off["Nach Zahlung"] == 144 * 30 * 6 == 25_920
    assert off["Ergebnisabgleich"] == 72 * 22 * 5 == 7_920
    assert off["Dispatcher im Takt"] == 300 * 22 * 2 == 13_200
    assert on["Dispatcher im Takt"] == 22 * (67 * 2 + 233 * 4) == 23_452
    assert (
        today["Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme)"]
        == 22 * 60 * 8
        == 10_560
    )
    assert sum(today.values()) < sum(off.values()) < sum(on.values()) < ac.MONTHLY_LIMIT


def test_projection_adds_up_per_attempt() -> None:
    a = ac.Assumptions()
    assert [ac.attempts_per_line(c) for _, c in a.cycle_seconds] == [93, 186, 372]
    p = ac.project(1, "mittel", a)
    assert p.attempts_per_day == 186 and p.call_records_per_month == 186 * 22
    # 186 Versuche: 93 aktive Leads (1 Seite), 298 Anrufe in zwei Tagen (3 Seiten).
    assert p.consumers["Dispatcher im Takt"] == 22 * (67 * 2 + 233 * (9 + 2))
    assert p.consumers["Dispatcher Sofort-Lauf je Anrufende"] == 186 * 22 * (16 + 2)
    assert p.consumers["Agent-Tools: Anrufergebnis"] == 186 * 22 * 5
    assert p.consumers["LiveKit-Ereignisse"] == 186 * 22 * 2
    assert p.total == sum(p.consumers.values())


def test_projection_grows_with_lines_and_pace() -> None:
    totals = [
        ac.project(lines, level).total
        for lines in (1, 3, 5)
        for level in ("niedrig", "mittel", "hoch")
    ]
    assert totals[0] < totals[1] < totals[2] and totals[2] < totals[5] < totals[8]
    # Kernaussage des Dokuments: schon eine Leitung im langsamen Tempo liegt über der Grenze.
    assert min(totals) > ac.MONTHLY_LIMIT
    assert ac.project(5, "hoch").requests_per_second < ac.RATE_LIMIT_PER_SECOND


def test_proposals_only_ever_save() -> None:
    for lines in (1, 3, 5):
        base = ac.project(lines, "mittel")
        saved = {
            key: base.total - ac.project(lines, "mittel", what_if=what_if).total
            for key, (_, what_if) in ac.PROPOSALS.items()
        }
        assert all(v > 0 for v in saved.values()), saved
        combined = ac.project(lines, "mittel", what_if=ac.COMBINED)
        assert combined.total < base.total - max(saved.values())
    # V1 und V2 hängen nicht an der Zahl der Anrufe.
    assert (
        ac.project(1, "mittel").total - ac.project(1, "mittel", what_if=ac.PROPOSALS["V1"][1]).total
        == 25_920 - 22 * 11 * 6
    )
    assert (
        ac.project(1, "mittel").total - ac.project(1, "mittel", what_if=ac.PROPOSALS["V2"][1]).total
        == 17_280 - (22 * (72 + 12) + 8 * 24) * 4
    )


def test_capacity_within_the_monthly_limit() -> None:
    a = ac.Assumptions()
    # Stand main, Leitungen im Takt belegt: schon ohne Anruf über der Grenze.
    assert ac.max_attempts_per_day(ac.MONTHLY_LIMIT, a) == -1
    free = ac.max_attempts_per_day(ac.MONTHLY_LIMIT, a, busy_share=0.0)
    assert 0 < free < 30
    after = ac.max_attempts_per_day(ac.MONTHLY_LIMIT, a, ac.COMBINED)
    assert free < after < ac.attempts_per_line(300) + 10
    assert ac.project_attempts(after, a, ac.COMBINED).total <= ac.MONTHLY_LIMIT
    assert ac.project_attempts(after + 1, a, ac.COMBINED).total > ac.MONTHLY_LIMIT


# ---- Dokument ----------------------------------------------------------------------------------


def test_document_tables_are_current() -> None:
    """Die Tabellen im Dokument sind erzeugt. Nachziehen mit ``airtable_calls.py --write``."""
    text = ac.DOC.read_text(encoding="utf-8")
    assert text.count(ac.BEGIN) == 1 and text.count(ac.END) == 1
    block = ac.BEGIN + text.split(ac.BEGIN, 1)[1].split(ac.END, 1)[0] + ac.END
    assert block == ac.generated(), (
        "docs/runbooks/airtable-api-verbrauch.md ist veraltet: im Ordner agent/ "
        "``uv run python tests/airtable_calls.py --write`` ausführen und den Text prüfen"
    )
