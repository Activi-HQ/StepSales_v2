"""Airtable-Aufrufe je Workflow (#226): Die Zählung in ``airtable_calls.py`` folgt dem Quelltext.

Ohne diese Tests veraltet die Tabelle in ``docs/runbooks/airtable-api-verbrauch.md`` still: Ein
neuer Airtable-Node oder ein anderer Zeitplan ändert den Monatsverbrauch, und niemand merkt es.
Kein Netz, kein Aufruf gegen n8n oder Airtable.
"""

from __future__ import annotations

import re
from pathlib import Path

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
        "kampagnen-import.ts": ["Aufnahme-Datei anhängen"],
        "lead-quellen-theirstack.ts": ["Datensatz hochladen"],
        "nach-zahlung.ts": ["Upload file"],
        "theirstack-import.ts": ["Datensatz hochladen"],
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
    ("expr", "workday", "saturday", "sunday"),
    [
        ("*/2 8-17 * * 1-5", 300, 0, 0),
        ("*/10 * * * *", 144, 144, 144),
        ("*/10 8-19 * * 1-5", 72, 0, 0),
        ("30 7 * * 1-5", 1, 0, 0),
        ("15 3 * * *", 1, 1, 1),
        ("0 0-7,20-23 * * 1-5", 12, 0, 0),
        ("0 * * * 0,6", 0, 24, 24),
        ("0 9 * * 6", 0, 1, 0),
        ("0 9 * * 0", 0, 0, 1),
        ("0 9 * * 7", 0, 0, 1),
        ("0 9 * * 1-6", 1, 1, 0),
    ],
)
def test_schedule_counts_runs(expr: str, workday: int, saturday: int, sunday: int) -> None:
    s = ac.Schedule.of(expr)
    assert (s.per_workday, s.per_saturday, s.per_sunday) == (workday, saturday, sunday)
    assert s.per_month(22, 4, 4) == 22 * workday + 4 * saturday + 4 * sunday
    # Ungleich verteilte Wochenendtage: jeder Tag zählt mit seiner eigenen Zahl.
    assert s.per_month(22, 5, 3) == 22 * workday + 5 * saturday + 3 * sunday


def test_sunday_only_schedule_is_not_counted_as_zero() -> None:
    """Früher zählte nur der Samstag: ein Zeitplan nur für Sonntag ergab 0 Läufe im Monat."""
    a = ac.Assumptions()
    assert ac._runs(("0 9 * * 0",), a) == a.sundays == 4
    assert ac._runs(("0 9 * * 6",), a) == a.saturdays == 4
    assert ac._runs(("0 9 * * 0", "0 9 * * 6"), a) == ac._runs(("0 9 * * 0,6",), a) == 8


def test_weekend_days_are_split_between_saturday_and_sunday() -> None:
    a = ac.Assumptions()
    assert (a.workdays, a.saturdays, a.sundays, a.days) == (22, 4, 4, 30)


@pytest.mark.parametrize(
    "expr",
    ["* * *", "0 0 1 * *", "0 0 * 1 *", "61 * * * *", "0 9 * * 3", "0 9 * * 1-4", "0 9 * * 5,6"],
)
def test_schedule_rejects_what_it_cannot_count(expr: str) -> None:
    """Auch einzelne Tage aus Mo–Fr: Arbeitstage werden nicht einzeln gezählt."""
    with pytest.raises(ValueError):
        ac.Schedule.of(expr)


def test_dispatcher_ticks_inside_the_call_window() -> None:
    assert ac.call_window() == (9 * 60, 16 * 60 + 45)
    assert ac.window_minutes() == 465
    assert ac._dispatcher_ticks() == (233, 67)


def test_schedules_in_source_match_the_readme() -> None:
    """Der Cron-Ausdruck steht an zwei Stellen: im Quelltext und in der Übersicht des README."""
    readme = N8N_README.read_text(encoding="utf-8")
    scheduled = ac.cron_triggers(FILES)
    # Zehn Dateien haben genau einen Zeitplan, „TheirStack-Import“ (#258) zwei:
    # Import und Überwachung. Seit #217 hat auch „Lead-Quellen (TheirStack)“ einen.
    assert len(scheduled) == 12
    assert len({f for f, _ in scheduled}) == 11
    for filename, cron in scheduled:
        assert f"Cron `{cron}`" in readme, f"{filename}: {cron} fehlt im README"
        if filename != "theirstack-import.ts":
            assert ac.cron_of(filename) == ac.Schedule.of(cron)
    # Graphify, PR #349: auch die zwei Zeitpläne des TheirStack-Imports gegen das Modell prüfen.
    ts = [c for f, c in scheduled if f == "theirstack-import.ts"]
    assert ts == ["7 * * * *", "41 6 * * *"]
    # cron_of kennt genau einen Zeitplan je Datei und lehnt diese Datei ab (Graphify, PR #349);
    # die zwei Zeitpläne werden stattdessen einzeln über Schedule.of geprüft.
    with pytest.raises(AssertionError, match="genau ein Zeitplan"):
        ac.cron_of("theirstack-import.ts")
    hourly, daily = (ac.Schedule.of(c) for c in ts)
    assert (hourly.per_workday, hourly.per_saturday, hourly.per_sunday) == (24, 24, 24)
    assert (daily.per_workday, daily.per_saturday, daily.per_sunday) == (1, 1, 1)


def test_every_cron_trigger_of_a_file_is_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Zwei Zeitpläne in einer Datei: beide zählen. Ein Dict je Datei behielte nur den letzten."""
    (tmp_path / "zwei-zeitplaene.ts").write_text(
        """const morning = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: {
    name: 'Morning',
    parameters: {
      rule: { interval: [{ field: 'cronExpression', expression: '0 8 * * 1-5' }] }
    }
  }
});

const night = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: {
    name: 'Night',
    parameters: {
      rule: { interval: [{ field: 'cronExpression', expression: '0 3 * * *' }] }
    }
  }
});

export default workflow('test-zwei-zeitplaene', 'StepSales – TEST zwei Zeitpläne')
  .add(morning)
  .add(night);
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(ac, "SRC_DIR", tmp_path)
    assert ac.cron_triggers(["zwei-zeitplaene.ts"]) == [
        ("zwei-zeitplaene.ts", "0 8 * * 1-5"),
        ("zwei-zeitplaene.ts", "0 3 * * *"),
    ]


# ---- Gezählte Wege -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("filename", "path", "values", "expected"),
    [
        ("dispatcher.ts", "gate_closed", {}, 3),
        ("dispatcher.ts", "no_lead", {}, 6),
        ("dispatcher.ts", "lines_full", {}, 14),
        ("dispatcher.ts", "lines_full", {"pa": 2, "pc": 6}, 20),
        ("dispatcher.ts", "dial", {"k": 1}, 21),
        ("dispatcher.ts", "dial", {"k": 3}, 27),
        ("dispatcher.ts", "refill", {"k": 1}, 22),
        ("dispatcher.ts", "dial_failed", {"k": 1}, 22),
        ("agent-tools.ts", "log_call_outcome", {}, 5),
        ("agent-tools.ts", "create_offer", {}, 8),
        ("agent-tools.ts", "send_followup", {}, 14),  # darin „Mail senden“ mit 8
        ("agent-tools.ts", "send_payment_link_failed", {}, 14),
        ("mail-senden.ts", "sent", {}, 8),  # seit #231 mit „Find offer“ und „Find action“
        ("inbound.ts", "lookup_known", {}, 11),
        ("alert.ts", "quiet", {}, 4),
        ("alert.ts", "alert", {"d": 3, "a": 5}, 12),
        ("ergebnisabgleich.ts", "quiet", {}, 5),
        ("nach-zahlung.ts", "quiet", {}, 6),
        ("nach-zahlung.ts", "new_customer", {"n": 2}, 30),  # zwei Mails mit je 8
        ("zahlung.ts", "invoice", {}, 10),
        ("zahlung.ts", "webhook_paid", {}, 4),
        # seit #223 mit fünf weiteren Lese-Nodes (Kampagnen, Leitfäden, Aktionen, Leads, Angebote)
        # mit „Find offerable channels“ und den drei Monatsabfragen für Kosten und Budget (#233)
        ("tagesbericht.ts", "report", {}, 17),
        ("tagesbericht.ts", "report", {"pc": 4}, 26),
        ("tagesbericht.ts", "report", {"pc": 4, "pl": 3}, 28),
        ("tagesbericht.ts", "report", {"pc": 4, "pl": 3, "pm": 20}, 47),
        # #224: „Find test calls“ liest alle Testanrufe mit Kampagne, je 100 eine Anfrage
        ("tagesbericht.ts", "report", {"pt": 3}, 19),
        ("tagesbericht.ts", "report", {"pc": 4, "pl": 3, "pm": 20, "pt": 3}, 49),
        ("tagesbericht.ts", "report_notice", {"m": 4}, 21),
        ("livekit-ereignisse.ts", "result_known", {}, 2),
        # seit #501 mit „Config lesen“
        ("leads-aus-firmen.ts", "build", ac.EXAMPLE_VARS["leads-aus-firmen.ts"], 65),
        ("kampagnen-import.ts", "check", {}, 4),  # „nur prüfen“ liest vier Tabellen
        ("kampagnen-import.ts", "create", {"lf": 1, "ak": 1}, 11),
        ("kampagnen-import.ts", "create", ac.EXAMPLE_VARS["kampagnen-import.ts"], 59),
        ("kampagnen-import.ts", "add", {"lf": 2, "ak": 0}, 11),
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
        "channels",
        "leads",
        "calls",
        "offers",
        "payments",
        "errors",
        "campaigns",
    }
    assert ac.dashboard_requests_per_load(leads=59, calls_8_days=0) == len(tables) == 8
    limits = ac.parse_max_pages(source)
    assert limits == ac.dashboard_max_pages()
    # Ganze Werte: Das Dokument nennt 20 Seiten je Tabelle und höchstens 46 Anfragen je Abruf.
    assert (limits["leads"], limits["calls"]) == (20, 20)
    most = ac.dashboard_requests_per_load(leads=10**6, calls_8_days=10**6)
    assert most == 6 + limits["leads"] + limits["calls"] == 46
    app = (DASHBOARD / "public" / "app.js").read_text(encoding="utf-8")
    assert "const REFRESH_MS = 60_000;" in app
    assert '"CACHE_TTL_SECONDS": "60"' in (DASHBOARD / "wrangler.jsonc").read_text(encoding="utf-8")
    assert ac.Assumptions().dashboard_loads_per_hour == 60


def test_max_pages_are_read_as_whole_numbers() -> None:
    """``leads: 200`` ist 200 und nicht 20: eine Textsuche nach „leads: 20“ träfe beides."""
    text = """export const MAX_PAGES = {
  config: 2, leads: 200, calls: 20, offers: 10,
  // Seiten (#222): nur gelesen, wenn die jeweilige Seite offen ist.
  campaignCalls: 20, actions: 1,
} as const;"""
    limits = ac.parse_max_pages(text)
    assert limits == {
        "config": 2,
        "leads": 200,
        "calls": 20,
        "offers": 10,
        "campaignCalls": 20,
        "actions": 1,
    }
    assert "leads: 20" in text and limits["leads"] != 20
    # Die Rechnung folgt dem gelesenen Wert.
    assert ac.dashboard_requests_per_load(10**6, 10**6, limits) == 6 + 200 + 20
    assert ac.dashboard_requests_per_load(15_000, 0, limits) == 6 + 150 + 1
    with pytest.raises(AssertionError, match="MAX_PAGES"):
        ac.parse_max_pages("export const PAGE_SIZE = 100;")


# ---- Hochrechnung ------------------------------------------------------------------------------


def test_fixed_base_without_a_single_call() -> None:
    a = ac.Assumptions()
    today, off, on = (ac.fixed_base(a, mode) for mode in ("today", "off", "on"))
    assert today["Alert"] == 144 * 30 * 4 == 17_280
    assert today["Nach Zahlung"] == 0 and off["Nach Zahlung"] == 144 * 30 * 6 == 25_920
    assert off["Ergebnisabgleich"] == 72 * 22 * 5 == 7_920
    assert off["Dispatcher im Takt"] == 300 * 22 * 3 == 19_800
    assert on["Dispatcher im Takt"] == 22 * (67 * 3 + 233 * 6) == 35_178
    assert (
        today["Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme)"]
        == 22 * 60 * 8
        == 10_560
    )
    assert sum(today.values()) < sum(off.values()) < sum(on.values()) < ac.MONTHLY_LIMIT


def test_proposal_workflow_is_in_the_sums_with_waiting_runs_and_changes() -> None:
    """„Vorschlag umsetzen“ (#205): jeder Lauf findet wartende Vorschläge, dazu die Änderungen."""
    a = ac.Assumptions()
    runs = ac._monthly("vorschlag-umsetzen.ts", a)
    assert runs == 11 * 22
    assert runs * ac.requests("vorschlag-umsetzen.ts", "idle") == 242
    waiting = ac.requests("vorschlag-umsetzen.ts", "waiting")
    apply = ac.requests("vorschlag-umsetzen.ts", "apply")
    # Der Vermerk am Vorschlag kostet vor dem Schreiben der Regel eine Anfrage mehr.
    assert (waiting, apply) == (4, 9)
    # Ein Lauf mit Änderung kostet mehr als ein wartender Lauf: Das steht in der Summe
    # (Graphify, PR #326). 8 ist der Standard von suchbegriffe_max_aenderungen_monat.
    assert a.proposal_changes_per_month == 8
    total = runs * waiting + a.proposal_changes_per_month * (apply - waiting)
    assert total == 968 + 40 == 1_008
    assert ac.proposal_workflow_month(a) == total
    # In n8n läuft der Workflow heute nicht.
    assert ac.fixed_base(a, "today")[ac.VORSCHLAG_KEY] == 0
    assert ac.fixed_base(a, "off")[ac.VORSCHLAG_KEY] == total
    assert ac.fixed_base(a, "on")[ac.VORSCHLAG_KEY] == total
    # Er hängt nicht an den Anrufen: in jeder Hochrechnung derselbe Betrag.
    for attempts in (0, 93, 558, 1860):
        assert ac.project_attempts(attempts, a).consumers[ac.VORSCHLAG_KEY] == total
    # Die Zahl ist eine Annahme und keine Obergrenze: So heißt der Verbraucher, und unter
    # „Offen“ steht genau eine Zeile mit der Rechnung und dem, was fehlt.
    assert "Annahme" in ac.VORSCHLAG_KEY and "Obergrenze" not in ac.VORSCHLAG_KEY
    rows = [
        line
        for line in ac.DOC.read_text(encoding="utf-8").splitlines()
        if line.startswith("| „Vorschlag umsetzen“ in n8n (#205) |")
    ]
    assert len(rows) == 1
    assert "11 Läufe je Arbeitstag × 22 × 4 = 968" in rows[0]
    assert "8 Änderungen × 5 = 40" in rows[0] and "zusammen 1.008" in rows[0]
    assert "ohne offene Vorschläge 242 (11 × 22 × 1)" in rows[0]
    assert "Nicht eingerechnet" in rows[0]
    assert "inaktiv" in rows[0]


def test_projection_adds_up_per_attempt() -> None:
    a = ac.Assumptions()
    assert [ac.attempts_per_line(c) for _, c in a.cycle_seconds] == [93, 186, 372]
    p = ac.project(1, "mittel", a)
    assert p.attempts_per_day == 186 and p.call_records_per_month == 186 * 22
    # 186 Versuche: 93 aktive Leads (1 Seite), 298 Anrufe in zwei Tagen (3 Seiten).
    assert p.consumers["Dispatcher im Takt"] == 22 * (67 * 3 + 233 * (14 + 2))
    assert p.consumers["Dispatcher Sofort-Lauf je Anrufende"] == 186 * 22 * (21 + 2)
    assert p.consumers["Agent-Tools: Anrufergebnis"] == 186 * 22 * 5
    assert p.consumers["LiveKit-Ereignisse"] == 186 * 22 * 2
    assert p.total == sum(p.consumers.values())


LINES = (1, 3, 5)
LEVELS = ("niedrig", "mittel", "hoch")


def _order_violations(grid: dict[tuple[int, str], int]) -> list[str]:
    """Jede Stelle, an der mehr Leitungen oder mehr Tempo nicht mehr Aufrufe ergeben."""
    found = []
    for lines in LINES:
        for slow, fast in zip(LEVELS, LEVELS[1:], strict=False):
            if not grid[(lines, slow)] < grid[(lines, fast)]:
                found.append(f"{lines} Leitungen: {slow} >= {fast}")
    for level in LEVELS:
        for few, many in zip(LINES, LINES[1:], strict=False):
            if not grid[(few, level)] < grid[(many, level)]:
                found.append(f"{level}: {few} >= {many} Leitungen")
    return found


def test_projection_grows_with_lines_and_pace() -> None:
    """Je Leitungszahl niedrig < mittel < hoch, je Tempostufe 1 < 3 < 5: alle zwölf Vergleiche."""
    grid = {(lines, level): ac.project(lines, level).total for lines in LINES for level in LEVELS}
    assert len(grid) == 9
    assert _order_violations(grid) == []
    # Kernaussage des Dokuments: schon eine Leitung im langsamen Tempo liegt über der Grenze.
    assert min(grid.values()) > ac.MONTHLY_LIMIT
    # Drei Leitungen sind die Obergrenze (Config.max_parallel_hard_limit).
    # Fünf im hohen Tempo lägen seit #687 darüber.
    assert ac.project(3, "hoch").requests_per_second < ac.RATE_LIMIT_PER_SECOND


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        # Diese drei hätte der frühere Vergleich (nur eine Leitung, nur hohes Tempo) übersehen.
        ((3, "niedrig"), (3, "mittel"), "3 Leitungen: niedrig >= mittel"),
        ((5, "mittel"), (5, "hoch"), "5 Leitungen: mittel >= hoch"),
        ((1, "niedrig"), (3, "niedrig"), "niedrig: 1 >= 3 Leitungen"),
        ((3, "mittel"), (5, "mittel"), "mittel: 3 >= 5 Leitungen"),
        ((1, "mittel"), (1, "hoch"), "1 Leitungen: mittel >= hoch"),
    ],
)
def test_order_check_catches_every_swapped_pair(
    a: tuple[int, str], b: tuple[int, str], expected: str
) -> None:
    grid = {(lines, level): ac.project(lines, level).total for lines in LINES for level in LEVELS}
    grid[a], grid[b] = grid[b], grid[a]
    assert expected in _order_violations(grid)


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
