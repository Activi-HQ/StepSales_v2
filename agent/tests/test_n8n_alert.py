"""Alert-Baustein (#64, ADR-0019): Fehler sammeln, einmal melden, erst nach Versand markieren.

#223: Hinweise je Kampagne aus dem Tagesbericht laufen über denselben Weg.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
import test_lead_quellen_theirstack as scraping
import test_n8n_tagesbericht as report
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

from stepsales_agent.main import SILENT_AGENT_SUMMARY


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("alert.ts")


def _collect(src: str, **nodes: list[dict[str, Any]]) -> list[Any]:
    base: dict[str, list[dict[str, Any]]] = {
        "Load config": config_rows(alarm_email="alarm@example.com", telegram_chat_id="-100123"),
        "Find recent log": [],
        "Find failed mails": [],
        "Find calls without result": [],
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return run_node(extract_js(src, "Collect alerts"), nodes=base)


def test_nothing_new_means_no_output(src: str) -> None:
    sent = {"id": "recLOG1", "Kurztext": "alt", "Stufe": "error", "Alert gesendet": True}
    assert _collect(src, Find_recent_log=[sent]) == []


def test_unsent_error_is_alerted_once(src: str) -> None:
    row = {
        "id": "recLOG1",
        "Kurztext": "Rückruf überfällig · recA · 2026-11-26T08:00:00.000Z",
        "Stufe": "error",
        "Meldung": "seit 30 Min.",
        "Testdaten": True,
    }
    warn = {"id": "recLOG2", "Kurztext": "Rechnung überfällig · in_1", "Stufe": "warn"}
    done = dict(row, id="recLOG3", Kurztext="erledigt", Erledigt=True)
    out = first_json(_collect(src, Find_recent_log=[row, warn, done]))
    assert out["send"] is True
    assert out["alerted"] == [row["Kurztext"]]
    assert out["mail_to"] == "alarm@example.com"
    assert out["telegram_chat"] == "-100123"
    assert out["subject"] == "StepSales: 1 Fehler"
    assert "[TEST] Rückruf überfällig" in out["text"]
    assert out["derived"] == []


def test_kill_switch_mail_and_call_failures_become_log_entries(src: str) -> None:
    cfg = config_rows(alarm_email="alarm@example.com")
    cfg.append(
        {
            "id": "recSW",
            "Schlüssel": "dial_enabled",
            "Wert": "false",
            "Beschreibung": "Kill-Switch. AUTO-STOP 26.11.2026 10:02: Dispatcher / x: 503",
        }
    )
    out = first_json(
        _collect(
            src,
            Load_config=cfg,
            Find_failed_mails=[
                {"id": "recFU1", "FU-ID": "call-1:send_followup:3", "Fehler": "mail_failed: quota"}
            ],
            Find_calls_without_result=[{"id": "recC1", "Call-ID": "call-2", "Lead": ["recL"]}],
        )
    )
    kinds = {d["Kurztext"]: d for d in out["derived"]}
    assert set(kinds) == {
        "Kill-Switch ausgelöst · 26.11.2026 10:02",
        "Mail fehlgeschlagen · call-1:send_followup:3",
        "Anruf ohne Ergebnis · call-2",
    }
    assert kinds["Kill-Switch ausgelöst · 26.11.2026 10:02"]["Stufe"] == "critical"
    assert kinds["Anruf ohne Ergebnis · call-2"]["Lead-ID"] == "recL"
    assert out["subject"] == "StepSales: 3 Fehler (1 kritisch)"
    assert out["mail_to"] == "alarm@example.com"


def test_known_derived_entry_is_not_repeated(src: str) -> None:
    known = {
        "id": "recLOG1",
        "Kurztext": "Anruf ohne Ergebnis · call-2",
        "Stufe": "error",
        "Alert gesendet": True,
    }
    out = _collect(
        src,
        Find_recent_log=[known],
        Find_calls_without_result=[{"id": "recC1", "Call-ID": "call-2"}],
    )
    assert out == []


def test_long_lists_are_capped(src: str) -> None:
    rows = [{"id": f"recLOG{i}", "Kurztext": f"Fehler {i}", "Stufe": "error"} for i in range(25)]
    out = first_json(_collect(src, Find_recent_log=rows))
    assert len(out["alerted"]) == 25
    assert "… und 5 weitere im Fehler-Log." in out["text"]


def _mark(
    src: str,
    mail: dict[str, Any] | None,
    tg: dict[str, Any] | None,
    collected: dict[str, Any] | None = None,
    written: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """„Mark sent payload“; mail=None heißt: nichts gesendet, written=None: nichts geschrieben."""
    default = {"send": True, "alerted": ["A", "B"], "mark_ids": ["recA", "recB"], "seen_ids": []}
    nodes = {
        "Collect alerts": [default if collected is None else collected],
        "Send alert mail": [mail or {}],
        "Send alert Telegram": [tg or {}],
        "Write new log entries": written or [],
    }
    executed = {
        "Send alert mail": mail is not None,
        "Send alert Telegram": tg is not None,
        "Write new log entries": written is not None,
    }
    out = run_node(extract_js(src, "Mark sent payload"), nodes=nodes, executed=executed)
    return [i["json"] for i in out]


def test_marked_only_after_successful_send(src: str) -> None:
    assert _mark(src, {"id": "m1"}, None) == [
        {"id": "recA", "Alert gesendet": True},
        {"id": "recB", "Alert gesendet": True},
    ]
    assert len(_mark(src, {"error": "quota"}, {"ok": True})) == 2
    with pytest.raises(RuntimeError, match="weder per Mail noch per Telegram"):
        _mark(src, {"error": "quota"}, {"error": "bot blocked"})


def test_new_entries_are_marked_by_the_id_airtable_returned(src: str) -> None:
    """Ein neuer Eintrag hat beim Sammeln noch keine ID. Einträge, die nicht gemeldet wurden
    (Stufe warn), bleiben ohne „Alert gesendet“."""
    collected = {"send": True, "alerted": ["neu"], "mark_ids": [], "seen_ids": []}
    written = [
        {"id": "recNEU", "fields": {"Kurztext": "neu"}},
        {"id": "recWARN", "Kurztext": "nur Hinweis"},
    ]
    assert [m["id"] for m in _mark(src, {"id": "m"}, None, collected, written)] == ["recNEU"]


def test_recent_log_window_uses_last_modified(src: str) -> None:
    # Eine Dauer-Quelle (Kill-Switch bleibt aus) wird per Upsert erneut geschrieben; das ändert nur
    # die letzte Änderung, nicht die Erstellzeit. Mit CREATED_TIME() käme der Alert alle 10 Min.
    start = src.index("name: 'Find recent log'")
    formula = src[start : src.index("options:", start)]
    assert "LAST_MODIFIED_TIME()" in formula
    assert "CREATED_TIME()" not in formula


def test_telegram_text_is_html_safe(src: str) -> None:
    row = {
        "id": "recLOG1",
        "Kurztext": "Fehler <b> & Co",
        "Stufe": "error",
        "Meldung": "a_b *c* [x]",
    }
    out = first_json(_collect(src, Find_recent_log=[row]))
    assert "Fehler &lt;b&gt; &amp; Co" in out["telegram_text"]
    assert "Fehler <b> & Co" in out["text"]  # Mail bleibt Klartext
    assert "parse_mode: 'HTML'" in src
    assert "json.telegram_text }}" in src


# ---- #223: Hinweise je Kampagne ---------------------------------------------------------------
# Der Tagesbericht schreibt sie ins Fehler-Log, „Alert“ meldet sie über den bestehenden Weg.
# Der Kostendeckel des Lead-Abrufs hat unten einen eigenen Abschnitt.


def _campaign_entries() -> list[dict[str, Any]]:
    """Fehler-Log-Zeilen, wie „Build report“ im Tagesbericht sie schreibt (fiktive Kampagne)."""
    out = report._camp_report(
        load_src("tagesbericht.ts"),
        [report.camp(Ende="2026-12-12")],
        guides=[],
        leads=[],
        actions=[report.action()],
    )
    return [{"id": f"recLOGTEST{i:07d}", **entry} for i, entry in enumerate(out["log_entries"])]


def test_campaign_notices_from_the_report_are_alerted_once(src: str) -> None:
    rows = _campaign_entries()
    assert sorted(r["Stufe"] for r in rows) == ["error", "warn", "warn", "warn"]
    out = first_json(_collect(src, Find_recent_log=rows))
    # Nur „Leitfaden fehlt“ ist error. Die drei Warnungen stehen im Tagesbericht und im Dashboard.
    assert out["alerted"] == ["Leitfaden fehlt · TEST_K1 · 2026-12-10"]
    assert out["subject"] == "StepSales: 1 Fehler"
    assert (
        "🟠 Leitfaden fehlt · TEST_K1 · 2026-12-10 – TEST Kampagne Eins läuft, hat aber keinen"
        " gültigen Leitfaden im Status Aktiv. Es wird nicht gewählt." in out["text"]
    )
    # „Alert“ legt dazu keinen eigenen Eintrag an: Der Schlüssel aus dem Bericht bleibt der einzige.
    assert out["derived"] == []
    # „Mark sent payload“ markiert genau diesen Schlüssel; danach meldet der nächste Lauf nichts.
    guide = next(r for r in rows if r["Kurztext"] == out["alerted"][0])
    marked = _mark(src, {"id": "m1"}, None, out)
    assert marked == [{"id": guide["id"], "Alert gesendet": True}]
    after = [{**r, **(marked[0] if r["id"] == guide["id"] else {})} for r in rows]
    assert _collect(src, Find_recent_log=after) == []


def test_done_campaign_notice_is_not_alerted(src: str) -> None:
    rows = [dict(r, Erledigt=True) for r in _campaign_entries()]
    assert _collect(src, Find_recent_log=rows) == []


def test_alert_reads_no_campaign_data(src: str) -> None:
    """„Alert“ läuft 144-mal am Tag (#226): vier Lese-Nodes wie bisher, keine Kampagnen-Tabelle."""
    assert src.count("operation: 'search'") == 4
    for table in ("Kampagnen", "Leitfäden", "Aktionen", "Lead-Regeln", "Leads"):
        assert f"cachedResultName: '{table}'" not in src


def test_calls_without_result_include_livekit_events(src: str) -> None:
    """#520 (M19): Beide Workflows, die einen Anruf ohne Ergebnis auf failed setzen, zählen.
    Der Suchtext muss zum Text passen, den sie in „Zusammenfassung“ schreiben."""
    start = src.index("name: 'Find calls without result'")
    formula = src[start : src.index("options:", start)]
    for name in ("ergebnisabgleich.ts", "livekit-ereignisse.ts"):
        markers = re.findall(r"vo[mn] [\w-]+ gesetzt", load_src(name))
        assert len(set(markers)) == 1, (name, markers)
        marker = re.search(r"(vo[mn] [\w-]+ gesetzt)", load_src(name))
        assert marker, name
        assert f"FIND('{marker.group(1)}', {{Zusammenfassung}})" in formula, name


def test_silent_inbound_agent_is_alerted_once(src: str) -> None:
    """#669: Der Agent meldet no_answer mit diesem Anfang; der Lead ist nicht gesperrt."""
    start = src.index("name: 'Find calls without result'")
    query = src[start : src.index("credentials:", start)]
    assert (
        f"AND({{Ergebnis}}='no_answer', FIND('{SILENT_AGENT_SUMMARY}', {{Zusammenfassung}}) = 1)"
        in query
    )
    assert "'Ergebnis'" in query[query.index("fields:") :]
    calls = [
        {"id": "recC1", "Call-ID": "in-1", "Lead": ["recL"], "Ergebnis": "no_answer"},
        {"id": "recC2", "Call-ID": "call-2", "Ergebnis": "failed"},
    ]
    derived = first_json(_collect(src, Find_calls_without_result=calls))["derived"]
    kinds = {d["Kurztext"]: d for d in derived}
    assert set(kinds) == {"Agentin stumm · in-1", "Anruf ohne Ergebnis · call-2"}
    silent = kinds["Agentin stumm · in-1"]
    assert (silent["Stufe"], silent["Lead-ID"], silent["Call-ID"]) == ("error", "recL", "in-1")
    assert "gesperrt" not in silent["Meldung"]
    known = {
        "id": "recLOG1",
        "Kurztext": "Agentin stumm · in-1",
        "Stufe": "error",
        "Alert gesendet": True,
    }
    assert _collect(src, Find_recent_log=[known], Find_calls_without_result=calls[:1]) == []


# ---- #536: Lebenszeichen des Dispatchers -------------------------------------------------------
# Der Dispatcher schreibt bei jedem Lauf Config.dispatcher_last_run; „Alert“ meldet, wenn es in der
# Anrufzeit bei dial_enabled = true älter als 10 Minuten ist. NOW ist Donnerstag, 10:00 Uhr Berlin.

HEARTBEAT_KEY = "Dispatcher läuft nicht · 2026-11-26"
HEARTBEAT_MISSING = "Dispatcher-Lebenszeichen nicht eingerichtet"


def _heartbeat(
    src: str, last_run: str | None, now: str = "2026-11-26T10:00:00+01:00", **cfg: str
) -> list[dict[str, Any]]:
    """Abgeleitete Einträge eines Laufs; last_run=None heißt: Schlüssel fehlt in Config."""
    values = {"alarm_email": "alarm@example.com", "dial_enabled": "true", **cfg}
    if last_run is not None:
        values["dispatcher_last_run"] = last_run
    out = run_node(
        extract_js(src, "Collect alerts"),
        nodes={
            "Load config": config_rows(**values),
            "Find recent log": [],
            "Find failed mails": [],
            "Find calls without result": [],
        },
        now=now,
    )
    return first_json(out)["derived"] if out else []


def test_fresh_heartbeat_is_not_alerted(src: str) -> None:
    assert _heartbeat(src, "2026-11-26T08:58:30.000Z") == []
    # Genau an der Grenze (10 Minuten) noch nicht; eine Uhr, die leicht vorgeht, auch nicht.
    assert _heartbeat(src, "2026-11-26T08:50:00.000Z") == []
    assert _heartbeat(src, "2026-11-26T09:00:20.000Z") == []


def test_stale_heartbeat_in_call_hours_is_alerted(src: str) -> None:
    out = run_node(
        extract_js(src, "Collect alerts"),
        nodes={
            "Load config": config_rows(
                alarm_email="alarm@example.com",
                dial_enabled="true",
                dispatcher_last_run="2026-11-26T08:40:00.000Z",
            ),
            "Find recent log": [],
            "Find failed mails": [],
            "Find calls without result": [],
        },
    )
    data = first_json(out)
    assert data["send"] is True
    assert data["alerted"] == [HEARTBEAT_KEY]
    (entry,) = data["derived"]
    assert entry["Stufe"] == "error"
    assert entry["Workflow"] == "StepSales – Dispatcher"
    assert "Letztes Lebenszeichen 26.11.2026 09:40 Uhr, vor 20 Min." in entry["Meldung"]
    assert "🟠 Dispatcher läuft nicht · 2026-11-26" in data["text"]


def test_stale_heartbeat_is_alerted_once_per_day(src: str) -> None:
    known = {"id": "recLOG1", "Kurztext": HEARTBEAT_KEY, "Stufe": "error", "Alert gesendet": True}
    out = run_node(
        extract_js(src, "Collect alerts"),
        nodes={
            "Load config": config_rows(
                dial_enabled="true", dispatcher_last_run="2026-11-26T08:40:00.000Z"
            ),
            "Find recent log": [known],
            "Find failed mails": [],
            "Find calls without result": [],
        },
    )
    assert out == []


@pytest.mark.parametrize(
    ("now", "cfg"),
    [
        ("2026-11-26T10:00:00+01:00", {"dial_enabled": "false"}),  # Kill-Switch aus
        ("2026-11-26T10:00:00+01:00", {"dial_enabled": "TRUE"}),  # nur genau true zählt
        ("2026-11-26T08:30:00+01:00", {}),  # vor der Anrufzeit
        ("2026-11-26T09:05:00+01:00", {}),  # Anlauf: die ersten 10 Minuten der Anrufzeit
        ("2026-11-26T17:10:00+01:00", {}),  # nach der Anrufzeit
        ("2026-11-26T23:30:00+01:00", {}),  # nachts
        ("2026-11-28T10:00:00+01:00", {}),  # Samstag
        ("2026-11-28T10:00:00+01:00", {"call_days": "1,2,3,4,5,6,7"}),  # Wochenende fest gesperrt
        ("2026-11-26T10:00:00+01:00", {"call_days": "1,2,3"}),  # Donnerstag kein Anruftag
        ("2026-11-26T10:00:00+01:00", {"sperrtage": "2026-12-24, 2026-11-26"}),  # Sperrtag
        # Anrufzeit laut Config weiter als der Takt des Dispatchers (Mo–Fr 8–18 Uhr): Takt gilt.
        ("2026-11-26T07:30:00+01:00", {"call_window_start": "07:00"}),
        ("2026-11-26T18:30:00+01:00", {"call_window_end": "20:00"}),
    ],
)
def test_stale_heartbeat_outside_call_hours_or_dialing_off_is_not_alerted(
    src: str, now: str, cfg: dict[str, str]
) -> None:
    for last_run in ("2026-11-20T08:40:00.000Z", "", None):
        assert _heartbeat(src, last_run, now=now, **cfg) == [], last_run


def test_heartbeat_follows_configured_call_window_and_timezone(src: str) -> None:
    stale = "2026-11-26T05:00:00.000Z"
    # Fenster bis 19:00 gesetzt, der Takt endet aber um 18:00 Uhr: 17:30 Uhr wird geprüft.
    late = _heartbeat(src, stale, now="2026-11-26T17:30:00+01:00", call_window_end="19:00")
    assert [d["Kurztext"] for d in late] == [HEARTBEAT_KEY]
    # Fenster ab 08:00: geprüft ab 08:10 Uhr.
    assert _heartbeat(src, stale, now="2026-11-26T08:09:00+01:00", call_window_start="08:00") == []
    early = _heartbeat(src, stale, now="2026-11-26T08:10:00+01:00", call_window_start="08:00")
    assert [d["Kurztext"] for d in early] == [HEARTBEAT_KEY]
    # Ungültige Zeitzone: Europe/Berlin, wie im Gate des Dispatchers der Standard.
    bad_tz = _heartbeat(src, stale, timezone="Mars/Olympus")
    assert [d["Kurztext"] for d in bad_tz] == [HEARTBEAT_KEY]


@pytest.mark.parametrize("value", ["", "   ", "gestern", "26.11.2026 09:58"])
def test_empty_or_unreadable_heartbeat_counts_as_not_running(src: str, value: str) -> None:
    """Schlüssel da, aber kein lesbarer Zeitpunkt: kein Beleg, dass der Dispatcher läuft."""
    (entry,) = _heartbeat(src, value)
    assert entry["Kurztext"] == HEARTBEAT_KEY
    assert entry["Stufe"] == "error"
    assert "Kein lesbares Lebenszeichen" in entry["Meldung"]


def test_missing_heartbeat_key_is_logged_as_warning_without_message(src: str) -> None:
    """Fehlt Config.dispatcher_last_run, steht ein Hinweis im Fehler-Log; gesendet wird nichts."""
    out = run_node(
        extract_js(src, "Collect alerts"),
        nodes={
            "Load config": config_rows(alarm_email="alarm@example.com", dial_enabled="true"),
            "Find recent log": [],
            "Find failed mails": [],
            "Find calls without result": [],
        },
    )
    data = first_json(out)
    assert data["send"] is False
    assert data["alerted"] == []
    (entry,) = data["derived"]
    assert entry["Kurztext"] == HEARTBEAT_MISSING
    assert entry["Stufe"] == "warn"
    # Schon vermerkt: kein zweiter Eintrag.
    known = {"id": "recLOG1", "Kurztext": HEARTBEAT_MISSING, "Stufe": "warn"}
    again = run_node(
        extract_js(src, "Collect alerts"),
        nodes={
            "Load config": config_rows(dial_enabled="true"),
            "Find recent log": [known],
            "Find failed mails": [],
            "Find calls without result": [],
        },
    )
    assert again == []


@pytest.mark.parametrize(
    "cfg",
    [
        {"call_window_start": "abc"},
        {"call_window_end": "xx:yy"},
        {"call_window_start": "25:00", "call_window_end": "17"},
        {"call_days": " 1 , 4 "},
        {"sperrtage": "morgen;;"},
    ],
)
def test_broken_config_values_do_not_break_the_alert_run(src: str, cfg: dict[str, str]) -> None:
    """Ein Wert, der keine Uhrzeit ist, darf „Collect alerts“ nicht abbrechen: Sonst käme gar kein
    Alert mehr, auch kein anderer. Dann gilt der Standard (09:00 bis 17:00 Uhr)."""
    out = _heartbeat(src, "2026-11-26T05:00:00.000Z", **cfg)
    assert [d["Kurztext"] for d in out] == [HEARTBEAT_KEY]
    assert _heartbeat(src, "2026-11-26T08:59:00.000Z", **cfg) == []


def test_heartbeat_limits_match_the_dispatcher_schedule(src: str) -> None:
    """Die Grenzen in „Collect alerts“ hängen am Takt des Dispatchers: bei Änderung nachziehen."""
    dispatcher = load_src("dispatcher.ts")
    assert "expression: '*/2 8-17 * * 1-5'" in dispatcher
    assert "const DISPATCHER_SCHEDULE = ['08:00', '18:00'];" in src
    limit = re.search(r"const HEARTBEAT_MAX_MINUTES = (\d+);", src)
    assert limit
    # Mindestens der Takt von „Alert“ (10 Min.) und ein Mehrfaches des Dispatcher-Takts (2 Min.).
    assert int(limit.group(1)) == 10
    assert "expression: '*/10 * * * *'" in src


def _heartbeat_payload(rows: list[dict[str, Any]]) -> list[Any]:
    return run_node(
        extract_js(load_src("dispatcher.ts"), "Heartbeat payload"), nodes={"Load config": rows}
    )


def test_dispatcher_writes_heartbeat_to_existing_key_only() -> None:
    rows = config_rows(dial_enabled="false", dispatcher_last_run="2026-11-25T16:58:00.000Z")
    out = first_json(_heartbeat_payload(rows))
    # Nur id und Wert: Schlüssel und Beschreibung bleiben, auch bei Kill-Switch aus.
    assert out == {"id": rows[1]["id"], "Wert": "2026-11-26T09:00:00.000Z"}
    # Airtable-Form mit fields
    nested = [{"id": "recHB", "fields": {"Schlüssel": "dispatcher_last_run", "Wert": ""}}]
    assert first_json(_heartbeat_payload(nested))["id"] == "recHB"
    # Doppelter Schlüssel: jede Zeile bekommt den Zeitpunkt, weil „Alert“ die letzte liest.
    twice = [*rows, {"id": "recDUP", "Schlüssel": "dispatcher_last_run", "Wert": ""}]
    assert [i["json"]["id"] for i in _heartbeat_payload(twice)] == [rows[1]["id"], "recDUP"]
    # Ohne den Schlüssel schreibt der Lauf nichts und legt nichts an.
    assert _heartbeat_payload(config_rows(dial_enabled="true")) == []


def test_dispatcher_heartbeat_is_a_side_branch_before_the_gate() -> None:
    """Das Lebenszeichen hängt direkt an „Load config“ und nicht am Gate: Es kommt bei jedem Lauf,
    und weder ein fehlender Schlüssel noch ein Schreibfehler hält das Wählen auf."""
    src = load_src("dispatcher.ts")
    assert "  .add(loadConfig)\n  .to(heartbeatPayload)\n  .to(writeHeartbeat)\n" in src
    assert "  .add(loadConfig)\n  .to(findOfferable)\n  .to(gate)\n" in src
    start = src.index("name: 'Write heartbeat'")
    block = src[start : src.index("});", start)]
    assert "onError: 'continueRegularOutput'" in block
    assert "operation: 'update'" in block and "table: T_CONFIG" in block
    assert "columns: ID_MATCH" in block
    # Der Schreib-Zweig ist kein Weg zum Fehler-Stopp und setzt dial_enabled nicht.
    assert "dial_enabled" not in extract_js(src, "Heartbeat payload")


# ---- #223: Kostendeckel des Lead-Abrufs --------------------------------------------------------
# „Lead-Quellen (TheirStack)“ schreibt eine gestoppte Regel als Zeile „- <Regel>: <Kennung>“ ins
# Fehler-Log (#217). „Alert“ macht daraus eine eigene, verständliche Meldung je Regel und Monat.
# Die Zeilen in diesen Tests kommen aus dem echten Code von „Töpfe planen“ und „Übersicht“.

CAP_RULE = "K1 – letzte 7 Tage"
CAP_KEY = f"Kostendeckel erreicht · {CAP_RULE} · 2026-12"
CAP_WORKFLOW = "StepSales – Lead-Quellen (TheirStack)"


def _stopped(rec: str = "recSTOP1", *, all_rules: bool = False, **over: Any) -> dict[str, Any]:
    """Zeile von „Planung melden“: K1 hat den Monatsdeckel erreicht (fiktive Werte)."""
    rules = scraping.capped_rules(**over)
    runs = [
        {
            "id": "recRUN1",
            "Lauf-ID": "indeed:ts-20261201-060500-K1_MULTIPOSTING-0-7",
            "Credits verbraucht": 498,
        }
    ]
    out = scraping.plan(rules=rules, start=scraping.auto_start(), runs=runs)
    assert "pot" not in out[-1]
    assert all_rules is (len(out) == 1)
    return {"id": rec, **out[-1]}


def _run(
    src: str, log: list[dict[str, Any]], *, mail_ok: bool = True, late: Any = None
) -> tuple[list[dict[str, Any]], list[str]]:
    """Ein ganzer Lauf: sammeln, schreiben, senden, markieren. Gibt Fehler-Log und Meldungen zurück.
    late: Zeile, die erst nach dem Lesen entsteht."""
    log = [dict(r) for r in log]
    items = _collect(src, Find_recent_log=log)
    if not items:
        return log, []
    out = first_json(items)
    written = [{"id": f"recNEW{len(log) + i}", **d} for i, d in enumerate(out["derived"])]
    log += written + ([late] if late else [])
    mail = ({"id": "m"} if mail_ok else {"error": "quota"}) if out["send"] else None
    try:
        marks = _mark(src, mail, None, out, written or None)
    except RuntimeError:
        return log, []
    by_id = {m["id"]: m for m in marks}
    return [{**r, **by_id.get(r["id"], {})} for r in log], out["alerted"]


def test_reached_monthly_cap_is_alerted_in_plain_words(src: str) -> None:
    row = _stopped()
    assert row["Kurztext"] == "Lead-Quellen (TheirStack) · Regel gestoppt · 1"
    out = first_json(_collect(src, Find_recent_log=[row]))
    # Genau eine Meldung: Die technische Zeile kommt nicht zusätzlich.
    assert out["alerted"] == [CAP_KEY]
    assert out["subject"] == "StepSales: 1 Fehler"
    assert (
        f"🟠 {CAP_KEY} – Der Kostendeckel je Monat ist erreicht. Diese Lead-Regel holt bis zum"
        " Monatsende keine neuen Anzeigen, außer der Deckel wird erhöht (Airtable, Lead-Regeln)."
        in out["text"]
    )
    assert "monatsdeckel_erreicht" not in out["text"]
    (entry,) = out["derived"]
    assert entry["Kurztext"] == CAP_KEY
    assert entry["Stufe"] == "error"
    assert entry["Workflow"] == CAP_WORKFLOW
    assert entry["Testdaten"] is False
    assert "Alert gesendet" not in entry
    # Die technische Zeile wird mit abgehakt, sonst bliebe sie für immer in der Abfrage.
    assert out["seen_ids"] == [row["id"]] and out["mark_ids"] == []


def test_cap_is_alerted_once_per_rule_and_month(src: str) -> None:
    # Versand gescheitert: Der Eintrag bleibt offen, der nächste Lauf meldet ihn, nur ihn.
    log, sent = _run(src, [_stopped()], mail_ok=False)
    assert sent == [] and not any(r.get("Alert gesendet") for r in log)
    log, sent = _run(src, log)
    assert sent == [CAP_KEY] and all(r["Alert gesendet"] for r in log) and len(log) == 2
    assert _collect(src, Find_recent_log=log) == []
    # Am nächsten Tag stoppt derselbe Deckel wieder, mit gleichem Kurztext: keine Nachricht,
    # die neue Zeile wird abgehakt.
    log, sent = _run(src, [*log, _stopped("recSTOP2")])
    assert sent == [] and all(r["Alert gesendet"] for r in log) and len(log) == 3
    assert _collect(src, Find_recent_log=log) == []
    # Neuer Monat, neue Meldung.
    january = _stopped("recSTOP3")
    january["Meldung"] = january["Meldung"].replace("ts-20261210-", "ts-20270104-")
    out = first_json(_collect(src, Find_recent_log=[*log, january]))
    assert out["alerted"] == [f"Kostendeckel erreicht · {CAP_RULE} · 2027-01"]


def test_cap_month_is_the_month_in_which_the_run_started(src: str) -> None:
    # Lauf vom 31.12., Übersicht erst nach Mitternacht geschrieben: Es gilt der Deckel vom Dezember.
    late = dict(_stopped(), Zeit="2026-12-31T23:30:00.000Z")
    assert "Lauf ts-202612" in late["Meldung"]
    assert first_json(_collect(src, Find_recent_log=[late]))["alerted"] == [CAP_KEY]
    # Ohne Lauf-Kennung zählt die Zeit der Zeile, in deutscher Zeit.
    bare = dict(late, Meldung=f"- {CAP_RULE}: monatsdeckel_erreicht")
    out = first_json(_collect(src, Find_recent_log=[bare]))
    assert out["alerted"] == [f"Kostendeckel erreicht · {CAP_RULE} · 2027-01"]


def test_run_cap_too_small_has_its_own_text(src: str) -> None:
    row = _stopped(all_rules=True, **{"Kostendeckel USD je Lauf": 0.01})
    assert "laufdeckel_zu_klein" in row["Meldung"]
    out = first_json(_collect(src, Find_recent_log=[row]))
    assert CAP_KEY in out["alerted"]
    small = [k for k in out["alerted"] if k.startswith("Kostendeckel zu niedrig · ")]
    assert len(small) == len(out["alerted"]) - 1 > 0
    assert "Der Kostendeckel je Lauf reicht nicht für eine einzige Anzeige." in out["text"]
    assert "Regel gestoppt" not in out["text"]


def test_other_reasons_stay_in_the_general_alert(src: str) -> None:
    row = _stopped()
    row["Meldung"] += "\n- K9: usd_je_credit_fehlt"
    out = first_json(_collect(src, Find_recent_log=[row]))
    assert out["alerted"] == [row["Kurztext"], CAP_KEY]
    general = next(x for x in out["text"].splitlines() if "Regel gestoppt" in x)
    assert "K9: usd_je_credit_fehlt" in general and "monatsdeckel" not in general
    # Sie geht als Nachricht raus und wird erst danach markiert.
    assert [d["Kurztext"] for d in out["derived"]] == [CAP_KEY]
    # Gar kein Deckel gesetzt ist kein erreichter Deckel: Die Zeile bleibt, wie sie war.
    plain = dict(row, Meldung="Start über zeitplan\n- K1: monatsdeckel_fehlt")
    out = first_json(_collect(src, Find_recent_log=[plain]))
    assert out["alerted"] == [row["Kurztext"]] and out["derived"] == []


def test_same_short_text_marks_only_the_rows_that_were_alerted(src: str) -> None:
    """„Regel gestoppt · 1“ entsteht je Lauf neu, auch mit anderem Grund. Markiert wird über die
    ID: jede gemeldete Zeile, aber keine, die erst nach dem Lesen entstand (Bugbot, PR #613)."""
    other = dict(_stopped("recSTOP2"), Meldung="Start\n- K9: usd_je_credit_fehlt")
    late = dict(other, id="recLATE")
    log, sent = _run(src, [_stopped(), other], late=late)
    assert sent == [other["Kurztext"], CAP_KEY]
    assert [r["id"] for r in log if not r.get("Alert gesendet")] == ["recLATE"]
    log, sent = _run(src, log)
    assert sent == [other["Kurztext"]]
    assert _collect(src, Find_recent_log=log) == []


def test_cap_in_the_overview_of_a_manual_run_is_alerted(src: str) -> None:
    """Hand-Start mit Schreiben: Der Grund steht nur in der Übersicht (warn), die ohnehin gelesen
    wird. Nach einer Zeile „Regel gestoppt“ desselben Laufs kommt keine zweite Meldung."""
    row = scraping.overview({"credits_left": 260})
    row = {
        **row,
        "id": "recOVER",
        "Stufe": "warn",
        "Meldung": f"{row['Meldung']}\n\nAuffälligkeiten:\n- {CAP_RULE}: monatsdeckel_erreicht",
    }
    out = first_json(_collect(src, Find_recent_log=[row]))
    assert out["alerted"] == [CAP_KEY]
    assert [d["Kurztext"] for d in out["derived"]] == [CAP_KEY]
    both = first_json(_collect(src, Find_recent_log=[_stopped(), row]))
    assert both["alerted"] == [CAP_KEY]


def test_cap_text_from_other_workflows_or_done_rows_is_ignored(src: str) -> None:
    foreign = dict(_stopped(), Workflow="StepSales – Tagesbericht")
    out = first_json(_collect(src, Find_recent_log=[foreign]))
    assert out["alerted"] == [foreign["Kurztext"]] and out["derived"] == []
    assert _collect(src, Find_recent_log=[dict(_stopped(), Erledigt=True)]) == []


def test_cap_codes_exist_in_the_scraping_workflow(src: str) -> None:
    """Ändert der Lead-Abruf eine Kennung, den Workflow-Namen oder die Zeilenform, fällt es auf."""
    source = load_src("lead-quellen-theirstack.ts")
    js = extract_js(src, "Collect alerts")
    for code in ("monatsdeckel_erreicht", "laufdeckel_zu_klein"):
        assert f"return fail('{code}')" in source
        assert f"{code}:" in js
    assert f"'Workflow': '{CAP_WORKFLOW}'" in source and f"'{CAP_WORKFLOW}'" in js


def test_cap_entries_of_the_month_stay_known(src: str) -> None:
    """Die Abfrage liest sonst nur drei Tage zurück; eine Regel, die an jedem Tag des Monats
    stoppt, käme sonst alle paar Tage wieder. Kein zusätzlicher Lese-Node."""
    start = src.index("name: 'Find recent log'")
    formula = src[start : src.index("options:", start)]
    assert (
        "AND(FIND('Kostendeckel ', {Kurztext}) = 1, IS_AFTER({Zeit}, DATEADD(NOW(), -32, 'days')))"
        in formula
    )
    assert src.count("operation: 'search'") == 4


def test_sent_flag_is_written_by_record_id(src: str) -> None:
    start = src.index("name: 'Mark alerts sent'")
    block = src[start : start + 300]
    assert "operation: 'update'" in block and "columns: ID_MATCH" in block
    # Auch ohne Nachricht läuft der Weg zum Abhaken.
    assert src.count(".onFalse(markPayload)") == 2
