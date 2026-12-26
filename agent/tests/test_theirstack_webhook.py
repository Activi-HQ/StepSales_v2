"""#258: TheirStack-Webhook – „TheirStack-Eingang“ (Puffer, Dubletten) und „TheirStack-Import“.

Die Signaturprüfung selbst steht in ``test_n8n_webhook_auth.py``. Alle Daten fiktiv. Kein Test ruft
TheirStack, Airtable oder n8n auf.
"""

from __future__ import annotations

import importlib.util
import json
import re
from typing import Any

import pytest
from n8n_code import N8N_DIR, config_rows, extract_js, load_src, run_node
from test_lead_core import ts_item

GEN = N8N_DIR / "scripts" / "gen_lead_quellen.py"
NOW = "2026-12-11T10:07:00+01:00"
EINGANG = load_src("theirstack-eingang.ts")
IMPORT = load_src("theirstack-import.ts")
STAGES = (
    "Läufe vorbereiten",
    "Bekannte Firmen",
    "Neue Firmen",
    "Anzeigen vorbereiten",
    "Anhänge vorbereiten",
    "Geschlossene vorbereiten",
)


def _gen():
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GEN)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def jsons(items: Any) -> list[dict[str, Any]]:
    return [i["json"] for i in items]


def chain(src: str) -> str:
    return src[src.index("export default") :]


def event(eid: Any, typ: str, payload: dict[str, Any], **row: Any) -> dict[str, Any]:
    """Eine Zeile im Puffer, wie „Ereignis speichern“ sie schreibt."""
    body = json.dumps({"id": eid, "type": typ, "version": "1", "payload": payload})
    base = {
        # Fest aus der Ereignis-id (Graphify, PR #349: hash() wechselt je Prozess).
        "id": (int(eid) if str(eid).isdigit() else 9_000) + (5_000 if typ == "job.closed" else 0),
        "event_id": str(eid),
        "event_type": typ,
        "job_id": str(payload.get("id", "")),
        "body": body,
        "received_at": "2026-12-11T08:00:00.000Z",
        "processed": False,
    }
    base.update(row)
    return base


def build(
    buffer: list[dict[str, Any]],
    *,
    closed: list[dict[str, Any]] | None = None,
    known: list[dict[str, Any]] | None = None,
    firmen: list[dict[str, Any]] | None = None,
    switch: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    nodes = {
        "Schalter lesen": switch or [{}],
        "Puffer lesen": buffer,
        "Geschlossene lesen": closed or [{}],
        "Stellenanzeigen lesen": known or [{}],
        "Firmen lesen": firmen or [{}],
    }
    return jsons(run_node(extract_js(IMPORT, "Aufbereiten"), nodes=nodes, now=NOW))[0]


# ---------- Eingang: Puffer und Dubletten ----------


def test_receiver_answers_200_right_after_storing_and_once_per_event_id() -> None:
    c = chain(EINGANG)
    order = ["signBody", "checkSig", "isValid", "findEvent", "isNew", "saveEvent", "respond200"]
    pos = [c.index(n) for n in order]
    assert pos == sorted(pos)
    assert ".to(isNew.onTrue(saveEvent).onFalse(respond200dup))" in c
    assert ".add(saveEvent.onError(respond500))" in c
    # Graphify, PR #349: auch ein Fehler beim Lesen des Puffers endet mit 500, nie ohne Antwort.
    assert ".add(findEvent.onError(respond500))" in c
    # Nach der Antwort folgt auf dem gültigen Weg nichts mehr (TheirStack wartet 5 Sekunden).
    assert ".to(respond200)\n  .add(" in c
    find = EINGANG[EINGANG.index("name: 'Puffer prüfen'") :]
    find = find[: find.index("\n});")]
    assert "keyName: 'event_id', condition: 'eq'" in find and "limit: 1" in find
    assert "alwaysOutputData: true" in find
    assert "leftValue: expr('{{ !$json.id }}')" in EINGANG
    for name, code in (("Antwort 200", 200), ("Antwort 200 (Dublette)", 200), ("Antwort 500", 500)):
        node = EINGANG[EINGANG.index(f"name: '{name}'") :]
        assert f"responseCode: {code} }}" in node[: node.index("\n});")], name


def test_receiver_has_no_slow_step_and_no_error_workflow() -> None:
    assert "n8n-nodes-base.wait" not in EINGANG and "executeWorkflow" not in EINGANG
    assert "errorWorkflow" not in EINGANG and "errorWorkflow" not in IMPORT
    # Airtable nur für die Zeile bei falscher Signatur.
    assert EINGANG.count("type: 'n8n-nodes-base.airtable'") == 1


def test_buffer_columns_match_between_receiver_and_import() -> None:
    cols = set(re.findall(r"\{ id: '([a-z_]+)', displayName", EINGANG))
    assert cols == {
        "event_id",
        "event_type",
        "job_id",
        "body",
        "received_at",
        "processed",
        "processed_at",
        "result",
    }
    used = set(re.findall(r"keyName: '([a-z_]+)'", IMPORT)) | {"processed_at", "result"}
    assert used <= cols
    assert "value: 'StepSales TheirStack-Puffer'" in EINGANG
    assert "value: 'StepSales TheirStack-Puffer'" in IMPORT


# ---------- Import: generierte Quelle ----------


def test_generated_source_is_up_to_date() -> None:
    expected = _gen().render(template="theirstack-import")
    assert IMPORT.replace("\r\n", "\n") == expected, (
        "src/theirstack-import.ts veraltet – scripts/gen_lead_quellen.py ausführen"
    )


def test_import_embeds_both_libraries_and_no_secret() -> None:
    assert "function mapTheirStackItem" in IMPORT and "function normalizePosting" in IMPORT
    assert not re.search(r"__[A-Z_]+__", IMPORT)
    assert "Bearer" not in IMPORT and "headerParameters" not in IMPORT
    urls = set(re.findall(r"https://[^'\" ]+", IMPORT.split("const hourly = trigger")[1]))
    assert urls == {
        "https://content.airtable.com/v0/appLXW1HK6fe213yO/{{",
        "https://api.theirstack.com/v1/billing/credit-balance",
        # API-Referenz „List Webhook Events“, gelesen 2026-12-11.
        "https://api.theirstack.com/v0/webhooks/{{",
    }


def test_storage_code_matches_the_api_import() -> None:
    """Gleiche Zeilen für Stellenanzeigen wie „Lead-Quellen (TheirStack)“ (Felder und Regeln)."""
    ours = extract_js(IMPORT, "Anzeigen vorbereiten")
    theirs = extract_js(load_src("lead-quellen-theirstack.ts"), "Anzeigen vorbereiten")
    end = "if (runIds[p.provider_run_id]) row['Quell-Lauf'] = [runIds[p.provider_run_id]];"
    body = lambda code: code[code.index("const row = {") : code.index(end)]  # noqa: E731
    assert body(ours) == body(theirs)


# ---------- Import: Aufbereiten ----------


def test_new_ad_is_mapped_through_lead_core() -> None:
    b = build([event(1, "job.new", ts_item(id=101))])
    assert [p["anzeigen_key"] for p in b["postings"]] == ["indeed:ts-101"]
    assert b["event_of"] == {"indeed:ts-101": "1"}
    p = b["postings"][0]
    assert p["source"] == "indeed" and p["errors"] == [] and p["online"] is True
    assert b["raw"]["indeed:ts-101"]["id"] == 101
    assert b["runs"] == [
        {
            "fundort": "indeed",
            "run_id": "indeed:tswh-20261211-100700",
            "gelesen": 1,
            "credits": 1,
            "gueltig": 1,
            "errors": [],
        }
    ]
    assert b["results"] == [{"event_id": "1", "result": "gespeichert"}]
    assert b["companies"][0]["website_domain_source"] == "theirstack"


def test_same_event_twice_gives_one_row() -> None:
    ev = event(5, "job.new", ts_item(id=105))
    b = build([ev, dict(ev, id=999)])
    assert len(b["postings"]) == 1
    # Zwei Puffer-Zeilen (Zeilen-id 1 und 999) mit derselben Ereignis-id „5“: so sieht eine
    # doppelt gespeicherte Zustellung aus. „Puffer markieren“ setzt beide über die Ereignis-id.
    assert [r["event_id"] for r in b["results"]] == ["5", "5"]


def test_same_ad_in_two_events_gives_one_row() -> None:
    b = build([event(6, "job.new", ts_item(id=106)), event(7, "job.new", ts_item(id=106))])
    assert len(b["postings"]) == 1
    assert [r["result"] for r in b["results"]] == ["gespeichert", "Anzeige doppelt geliefert"]


def test_closed_before_new_stays_closed() -> None:
    # Reihenfolge ist nicht garantiert: job.closed kam in einem früheren Lauf, job.new erst jetzt.
    closed = [event(8, "job.closed", {"id": 108, "closed_at": "2026-12-10"}, processed=True)]
    b = build([event(9, "job.new", ts_item(id=108))], closed=closed)
    assert b["postings"][0]["online"] is False
    # Im selben Lauf ebenso.
    b = build(
        [
            event(10, "job.closed", {"id": 110, "closed_at": "2026-12-10"}),
            event(11, "job.new", ts_item(id=110)),
        ]
    )
    assert b["postings"][0]["online"] is False


def test_closed_switches_a_stored_ad_offline_once() -> None:
    known = [
        {
            "id": "recAD000000000001",
            "Anzeigen-Key": "indeed:ts-120",
            "Quell-ID": "ts-120",
            "Online": True,
        },
        {
            "id": "recAD000000000002",
            "Anzeigen-Key": "indeed:ts-121",
            "Quell-ID": "ts-121",
            "Online": False,
        },
        {
            "id": "recAD000000000003",
            "Anzeigen-Key": "indeed:ts-122",
            "Quell-ID": "ts-122",
            "Online": True,
        },
    ]
    buffer = [
        event(20, "job.closed", {"id": 120, "closed_at": "2026-12-10"}),
        event(21, "job.closed", {"id": 121, "closed_at": "2026-12-10"}),
        event(22, "job.closed", {"id": 999999, "closed_at": "2026-12-10"}),
    ]
    b = build(buffer, known=known)
    assert b["close_rows"] == [{"id": "recAD000000000001", "Online": False}]
    assert b["closed_unknown"] == 1
    assert b["postings"] == [] and b["runs"] == []
    assert {r["result"] for r in b["results"]} == {"geschlossen"}


def test_a_closed_ad_is_not_reopened_by_a_later_new_event() -> None:
    known = [
        {
            "id": "recAD000000000001",
            "Anzeigen-Key": "indeed:ts-130",
            "Quell-ID": "ts-130",
            "Online": False,
        }
    ]
    b = build([event(30, "job.new", ts_item(id=130))], known=known)
    assert b["postings"][0]["online"] is False


def test_linkedin_is_stored_with_its_reason_and_unknown_portal_is_not_stored() -> None:
    linked = ts_item(id=140, url="https://www.linkedin.com/jobs/view/1")
    other = ts_item(
        id=141,
        url="https://jobs.example.com/x",
        source_url="https://jobs.example.com/x",
    )
    b = build([event(40, "job.new", linked), event(41, "job.new", other)])
    assert [p["anzeigen_key"] for p in b["postings"]] == ["indeed:ts-140"]
    assert "linkedin_excluded" in b["postings"][0]["errors"]
    assert b["count"]["nicht_gespeichert"] == 1
    assert b["results"][1]["result"].startswith("nicht gespeichert")


def test_unreadable_and_other_events_are_marked_not_lost() -> None:
    bad = dict(event("hmac-abc", "unlesbar", {}), body="kein JSON")
    test = event(1, "webhook.test", {"id": 1})
    b = build([bad, test])
    assert [r["result"] for r in b["results"]] == [
        "unlesbar",
        "Art nicht verarbeitet: webhook.test",
    ]
    assert b["count"]["andere"] == 2


def test_hiring_team_is_never_a_contact() -> None:
    team = [{"full_name": "TEST Person", "role": "Recruiter", "linkedin_url": "https://x.example"}]
    b = build([event(50, "job.new", ts_item(id=150, hiring_team=team))])
    p = b["postings"][0]
    assert "TEST Person" in p["hiring_team_text"]
    assert "TEST Person" not in (p.get("contact_name") or "")


@pytest.mark.parametrize(
    ("switch", "on"),
    [
        (config_rows(theirstack_original_url="true"), True),
        (config_rows(theirstack_original_url="false"), False),
        (config_rows(theirstack_original_url="true") * 2, False),  # doppelter Schlüssel
        ([{}], False),  # Schlüssel nicht angelegt
        ([{"error": "TEST Airtable nicht erreichbar"}], False),
    ],
)
def test_original_url_only_with_the_switch(switch: list[dict[str, Any]], on: bool) -> None:
    url = "https://karriere.test-mueller.example.com/jobs/160"
    b = build([event(60, "job.new", ts_item(id=160, final_url=url))], switch=switch)
    nodes = {"Aufbereiten": [b], "Firmen neu lesen": [{}], "Quell-Läufe speichern": [{}]}
    row = jsons(run_node(extract_js(IMPORT, "Anzeigen vorbereiten"), nodes=nodes, now=NOW))[0]
    assert row["URL"] == "https://de.indeed.com/viewjob?jk=TESTFIKTIV01"
    assert row.get("Original-URL") == (url if on else None)
    assert ("Original-URL" in row) is on


# ---------- #499: Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum ----------


def _posting_row(b: dict[str, Any]) -> dict[str, Any]:
    nodes = {"Aufbereiten": [b], "Firmen neu lesen": [{}], "Quell-Läufe speichern": [{}]}
    return jsons(run_node(extract_js(IMPORT, "Anzeigen vorbereiten"), nodes=nodes, now=NOW))[0]


def test_firm_ad_count_and_stand_are_written_from_theirstack() -> None:
    co = {"name": "TEST Müller GmbH", "num_jobs_last_30_days": 12}
    b = build([event(70, "job.new", ts_item(id=170, company_object=co))])
    assert b["postings"][0]["firm_ads_30_days"] == 12
    assert b["postings"][0]["firm_ads_stand"] == "2026-12-11"
    row = _posting_row(b)
    assert row["Anzahl Anzeigen 30 Tage"] == 12
    assert row["Anzahl Anzeigen Stand"] == "2026-12-11"


def test_zero_firm_ad_count_is_a_valid_fact() -> None:
    co = {"name": "TEST Müller GmbH", "num_jobs_last_30_days": 0}
    row = _posting_row(build([event(71, "job.new", ts_item(id=171, company_object=co))]))
    assert row["Anzahl Anzeigen 30 Tage"] == 0
    assert row["Anzahl Anzeigen Stand"] == "2026-12-11"


@pytest.mark.parametrize("count", [None, -1, 1.5, "12", True])
def test_missing_or_invalid_firm_ad_count_writes_no_field(count: Any) -> None:
    co = {"name": "TEST Müller GmbH", "num_jobs_last_30_days": count}
    row = _posting_row(build([event(72, "job.new", ts_item(id=172, company_object=co))]))
    assert "Anzahl Anzeigen 30 Tage" not in row
    assert "Anzahl Anzeigen Stand" not in row
    assert row["Anzeigen-Key"] == "indeed:ts-172"  # Anzeige selbst wird weiter gespeichert


# ---------- Import: Stufen laufen genau einmal ----------


@pytest.mark.parametrize("name", STAGES)
def test_empty_stage_passes_a_skip_marker(name: str) -> None:
    empty = {
        "now": NOW,
        "run": "tswh-20261211-100700",
        "runs": [],
        "postings": [],
        "companies": [],
        "raw": {},
        "close_rows": [],
    }
    nodes = {
        "Aufbereiten": [empty],
        "Firmen neu lesen": [{}],
        "Stellenanzeigen lesen": [{}],
        "Quell-Läufe speichern": [{}],
        "Stellenanzeigen speichern": [{}],
    }
    executed = {"Quell-Läufe speichern": False, "Stellenanzeigen speichern": False}
    out = jsons(run_node(extract_js(IMPORT, name), nodes=nodes, executed=executed, now=NOW))
    assert out == [{"_skip": True}]


def test_every_stage_has_one_way_on_and_one_past_its_write_node() -> None:
    c = chain(IMPORT)
    for edge in (
        ".to(hasRuns.onTrue(saveRuns).onFalse(knownRows))",
        ".to(hasKnown.onTrue(updateFirma).onFalse(newRows))",
        ".to(hasNew.onTrue(createFirma).onFalse(rereadFirmen))",
        ".to(hasPostings.onTrue(savePostings).onFalse(attachRows))",
        ".to(hasUpload.onTrue(upload).onFalse(closeRows))",
        ".to(hasClose.onTrue(setOffline).onFalse(bufferRows))",
    ):
        assert edge in c, edge
    # Die Ereignisse werden erst nach allen Schreibschritten als verarbeitet markiert.
    assert c.index(".to(markBuffer)") > c.index(".add(setOffline)")
    assert c.index(".to(markBuffer)") < c.index(".to(overview)") < c.index(".to(logRun)")


def test_buffer_result_marks_every_read_event() -> None:
    b = {
        "results": [
            {"event_id": "1", "result": "gespeichert"},
            {"event_id": "2", "result": "x" * 900},
        ]
    }
    out = jsons(
        run_node(
            extract_js(IMPORT, "Puffer-Ergebnis"),
            nodes={"Aufbereiten": [b]},
            executed={"Datensatz hochladen": False},
            now=NOW,
        )
    )
    assert [o["event_id"] for o in out] == ["1", "2"]
    assert all(o["processed"] is True for o in out)
    assert len(out[1]["result"]) == 500


def test_failed_upload_leaves_its_event_open() -> None:
    """Graphify, PR #349: Ein gescheiterter Anhang lässt das Ereignis offen."""
    b = {
        "results": [
            {"event_id": "1", "result": "gespeichert"},
            {"event_id": "2", "result": "gespeichert"},
        ],
        "event_of": {"indeed:ts-1": "1", "indeed:ts-2": "2"},
    }
    sent = [
        {"record_id": "recAD000000000001", "anzeigen_key": "indeed:ts-1"},
        {"record_id": "recAD000000000002", "anzeigen_key": "indeed:ts-2"},
    ]
    nodes = {
        "Aufbereiten": [b],
        "Anhänge vorbereiten": sent,
        "Datensatz hochladen": [{"id": "recAD000000000001"}, {"error": {"message": "TEST"}}],
    }
    out = jsons(
        run_node(
            extract_js(IMPORT, "Puffer-Ergebnis"),
            nodes=nodes,
            paired={"Datensatz hochladen": [0, 1]},
            now=NOW,
        )
    )
    assert [(o["event_id"], o["processed"]) for o in out] == [("1", True), ("2", False)]
    assert out[1]["processed_at"] == "" and "nächster Lauf" in out[1]["result"]
    assert "value: { processed: expr('{{ $json.processed }}')" in IMPORT


RETRY = "Anhang nicht hochgeladen, nächster Lauf versucht es wieder"


def test_a_repeated_upload_costs_no_second_credit() -> None:
    b = build(
        [
            event(70, "job.new", ts_item(id=170), result=RETRY),
            event(71, "job.new", ts_item(id=171)),
        ]
    )
    nodes = {"Aufbereiten": [b], "Datensatz hochladen": []}
    runs = jsons(run_node(extract_js(IMPORT, "Läufe vorbereiten"), nodes=nodes, now=NOW))
    assert sum(r["Credits verbraucht"] for r in runs) == 1
    assert sum(r["Anzeigen gelesen"] for r in runs) == 2
    out = jsons(run_node(extract_js(IMPORT, "Übersicht"), nodes=nodes, now=NOW))[0]
    assert "Credits (gerechnet): 1 " in out["Meldung"]


@pytest.mark.parametrize(
    ("result", "received", "open_again"),
    [
        (RETRY, "2026-01-01T00:00:00.000Z", False),  # seit Tagen erfolglos: aufgeben
        ("", "2026-01-01T00:00:00.000Z", True),  # erster Versuch, auch nach langer Pause
        (RETRY, None, True),  # gerade erst eingegangen
    ],
)
def test_upload_gives_up_after_a_day(result: str, received: str | None, open_again: bool) -> None:
    b = build([event(72, "job.new", ts_item(id=172), result=result, received_at=received or NOW)])
    key = next(iter(b["event_of"]))
    nodes = {
        "Aufbereiten": [b],
        "Anhänge vorbereiten": [{"record_id": "recAD000000000001", "anzeigen_key": key}],
        "Datensatz hochladen": [{"error": {"message": "TEST"}}],
    }
    [out] = jsons(
        run_node(
            extract_js(IMPORT, "Puffer-Ergebnis"),
            nodes=nodes,
            paired={"Datensatz hochladen": [0]},
            now=NOW,
        )
    )
    assert out["processed"] is not open_again
    if not open_again:
        assert "aufgegeben" in out["result"] and out["processed_at"]


def test_overview_counts_credits_per_delivery() -> None:
    b = build(
        [
            event(60, "job.new", ts_item(id=160)),
            event(61, "job.closed", {"id": 161, "closed_at": "2026-12-10"}),
        ]
    )
    out = jsons(
        run_node(
            extract_js(IMPORT, "Übersicht"),
            nodes={"Aufbereiten": [b], "Datensatz hochladen": [{"id": "recAD000000000001"}]},
            now=NOW,
        )
    )[0]
    assert out["Stufe"] == "info" and out["Workflow"] == "StepSales – TheirStack-Import"
    assert "Credits (gerechnet): 2" in out["Meldung"]


# ---------- Überwachung ----------


def check(
    cfg: dict[str, str],
    *,
    balance: dict[str, Any] | None = None,
    last: str | None = None,
    failed: list[dict[str, Any]] | None = None,
):
    nodes = {
        "Config lesen": config_rows(**cfg) or [{}],
        "Guthaben lesen": [balance if balance is not None else {"credits_left": 50}],
        "Letztes Ereignis": [{"received_at": last} if last else {}],
        "Fehlzustellungen lesen": failed if failed is not None else [{}],
    }
    executed = {"Fehlzustellungen lesen": failed is not None}
    return jsons(run_node(extract_js(IMPORT, "Prüfen"), nodes=nodes, executed=executed, now=NOW))[0]


def failed_event(eid: int, code: int | None = 500, webhook: int = 123) -> dict[str, Any]:
    """Ein Eintrag aus GET /v0/webhooks/{id}/events (OpenAPI „WebhookEvent“), fiktiv."""
    return {
        "id": eid,
        "webhook_id": webhook,
        "event_type": "job.new",
        "status": "FAILED",
        "response_status_code": code,
        "response_body": "TEST",
        "triggered_at": f"2026-12-11T0{eid % 10}:00:00Z",
    }


def test_without_thresholds_nothing_is_reported_and_nothing_deleted() -> None:
    out = check({}, balance={}, last=None)
    assert out["rows"] == [] and out["cutoff"] == ""
    out = check({"theirstack_min_credits": "", "theirstack_max_tage_ohne_ereignis": "abc"})
    assert out["rows"] == []


def test_low_or_unreadable_balance_is_an_error() -> None:
    rows = check({"theirstack_min_credits": "100"})["rows"]
    assert [r["Kurztext"] for r in rows] == ["TheirStack-Guthaben niedrig · 2026-12-11"]
    assert rows[0]["Stufe"] == "error"
    assert check({"theirstack_min_credits": "10"})["rows"] == []
    rows = check({"theirstack_min_credits": "10"}, balance={"error": "401"})["rows"]
    assert rows[0]["Kurztext"].startswith("TheirStack-Guthaben nicht lesbar")


def test_days_without_event() -> None:
    cfg = {"theirstack_max_tage_ohne_ereignis": "2"}
    assert check(cfg, last="2026-12-10T08:00:00.000Z")["rows"] == []
    rows = check(cfg, last="2026-12-07T08:00:00.000Z")["rows"]
    assert rows[0]["Kurztext"] == "TheirStack: 4 Tage ohne Ereignis · 2026-12-11"
    assert check(cfg)["rows"][0]["Kurztext"].startswith("TheirStack: kein Ereignis im Puffer")


def test_buffer_cleanup_only_with_a_value() -> None:
    out = check({"theirstack_puffer_tage": "30"})
    assert out["cutoff"].startswith("2026-11-11T")
    assert check({"theirstack_puffer_tage": "0"})["cutoff"] == ""
    node = IMPORT[IMPORT.index("name: 'Puffer aufräumen'") :]
    node = node[: node.index("\n});")]
    assert "keyName: 'processed', condition: 'isTrue'" in node
    # job.closed bleibt im Puffer, sonst könnte ein spätes job.new die Anzeige wieder öffnen.
    assert "keyName: 'event_type', condition: 'neq', keyValue: 'job.closed'" in node
    assert ".to(isCleanup.onTrue(cleanup).onFalse(alertRows))" in chain(IMPORT)


def test_webhook_id_decides_whether_theirstack_is_asked() -> None:
    code = extract_js(IMPORT, "Webhook-ID")
    for value, expected in (("123", "123"), ("", ""), ("abc", ""), (" 42 ", "42")):
        out = jsons(
            run_node(code, nodes={"Config lesen": config_rows(theirstack_webhook_id=value)})
        )
        assert out == [{"webhook_id": expected}], value
    c = chain(IMPORT)
    assert ".to(hasWebhookId.onTrue(failedEvents).onFalse(lastEvent))" in c
    node = IMPORT[IMPORT.index("name: 'Fehlzustellungen lesen'") :]
    node = node[: node.index("\n});")]
    assert "{ name: 'status', value: 'FAILED' }" in node and "credentials: TS" in node
    assert "alwaysOutputData: true" in node and "onError: 'continueRegularOutput'" in node


def test_failed_deliveries_are_an_error() -> None:
    cfg = {"theirstack_webhook_id": "123"}
    rows = check(cfg, failed=[failed_event(1, 500), failed_event(2, None)])["rows"]
    assert [r["Kurztext"] for r in rows] == [
        "TheirStack: 2 fehlgeschlagene Zustellungen · 2026-12-11"
    ]
    assert "500" in rows[0]["Meldung"] and "keine Antwort" in rows[0]["Meldung"]
    # Leere Liste (HTTP-Node gibt dann ein leeres Item aus): nichts zu melden.
    assert check(cfg, failed=[{}])["rows"] == []
    # Einträge eines anderen Webhooks zählen nicht.
    assert check(cfg, failed=[failed_event(3, 500, webhook=999)])["rows"] == []
    rows = check(cfg, failed=[{"error": {"message": "401"}}])["rows"]
    assert rows[0]["Kurztext"].startswith("TheirStack-Zustellungen nicht lesbar")
    # Ohne ID wird nicht gefragt und nichts gemeldet.
    assert check({}, failed=None)["rows"] == []
    # Graphify, PR #349: auch eine 12-stellige ID wird geprüft, wie in „Webhook-ID“.
    big = 123456789012
    rows = check({"theirstack_webhook_id": str(big)}, failed=[failed_event(4, 500, webhook=big)])
    assert len(rows["rows"]) == 1
