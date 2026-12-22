"""Alert-Baustein (#64, ADR-0019): Fehler sammeln, einmal melden, erst nach Versand markieren.

#223: Hinweise je Kampagne aus dem Tagesbericht laufen über denselben Weg.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
import test_n8n_tagesbericht as report
from n8n_code import config_rows, extract_js, first_json, load_src, run_node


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
    src: str, mail: dict[str, Any], tg: dict[str, Any] | None, alerted: list[str] | None = None
) -> list[Any]:
    nodes = {
        "Collect alerts": [{"alerted": ["A", "B"] if alerted is None else alerted}],
        "Send alert mail": [mail],
        "Send alert Telegram": [tg or {}],
    }
    return run_node(
        extract_js(src, "Mark sent payload"),
        nodes=nodes,
        executed={"Send alert Telegram": tg is not None},
    )


def test_marked_only_after_successful_send(src: str) -> None:
    out = _mark(src, {"id": "m1"}, None)
    assert [i["json"] for i in out] == [
        {"Kurztext": "A", "Alert gesendet": True},
        {"Kurztext": "B", "Alert gesendet": True},
    ]
    assert len(_mark(src, {"error": "quota"}, {"ok": True})) == 2
    with pytest.raises(RuntimeError, match="weder per Mail noch per Telegram"):
        _mark(src, {"error": "quota"}, {"error": "bot blocked"})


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
# alert.ts selbst ist für #223 nicht geändert.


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
    marked = [i["json"] for i in _mark(src, {"id": "m1"}, None, alerted=out["alerted"])]
    assert marked == [
        {"Kurztext": "Leitfaden fehlt · TEST_K1 · 2026-12-10", "Alert gesendet": True}
    ]
    by_key = {m["Kurztext"]: m for m in marked}
    after = [dict(r, **by_key.get(r["Kurztext"], {})) for r in rows]
    assert [r["Kurztext"] for r in after if r.get("Alert gesendet")] == out["alerted"]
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
