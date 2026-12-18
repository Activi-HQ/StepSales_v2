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
