"""Nach Zahlung (#62, ADR-0018): Einladung, Erinnerung, Warnung, Bestätigung, Formular."""

from __future__ import annotations

import base64
import json
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

NOW = "2026-12-10T10:00:00+01:00"
LEAD = {
    "id": "recLEAD0000000001",
    "Firma": "Muster GmbH",
    "E-Mail": "lead@example.com",
    "Status": "paid",
    "Testdaten": True,
}
PAY = {"id": "recPAY00000000001", "Zahlungs-Ref": "in_1", "Lead": [LEAD["id"]], "Testdaten": True}
Q_REAL = [{"id": "recQ1", "Frage": "Stellentitel", "Platzhalter": False}]
Q_PH = [{"id": "recQ1", "Frage": "PLATZHALTER: Titel", "Platzhalter": True}]


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("nach-zahlung.ts")


def _sub(**kw: Any) -> dict[str, Any]:
    base = {
        "id": "recSUB00000000001",
        "Token": "a" * 32,
        "Status": "offen",
        "Lead": [LEAD["id"]],
        "Zahlung": [PAY["id"]],
        "Testdaten": True,
    }
    base.update(kw)
    return base


def _plan(src: str, **nodes: list[dict[str, Any]]) -> dict[str, Any]:
    base: dict[str, list[dict[str, Any]]] = {
        "Load config": config_rows(onboarding_reminder_days="3"),
        "Find paid payments": [],
        "Find submissions": [],
        "Find paid leads": [LEAD],
        "Find payment mails": [],
        "Find questions": Q_REAL,
    }
    base.update({k.replace("_", " "): v for k, v in nodes.items()})
    return first_json(run_node(extract_js(src, "Plan"), nodes=base, now=NOW))


def test_paid_payment_creates_submission_and_sets_onboarding(src: str) -> None:
    out = _plan(src, Find_paid_payments=[PAY])
    assert len(out["creates"]) == 1
    c = out["creates"][0]
    assert c["Status"] == "offen" and c["Lead"] == [LEAD["id"]] and c["Zahlung"] == [PAY["id"]]
    # Das Token setzt danach der Crypto-Node „Generate token“, nicht der Code-Node (#62).
    assert "Token" not in c and c["Testdaten"] is True
    assert out["lead_updates"] == [{"id": LEAD["id"], "Status": "onboarding_pending"}]
    assert out["mails"] == []


def test_existing_submission_is_not_created_again_and_gets_invite(src: str) -> None:
    out = _plan(
        src,
        Find_paid_payments=[PAY],
        Find_submissions=[_sub()],
        Find_payment_mails=[
            {
                "id": "recFU1",
                "Empfänger": "kauf@example.com",
                "Lead": [LEAD["id"]],
                "Gesendet am": "2026-12-01T10:00:00Z",
            }
        ],
    )
    assert out["creates"] == []
    (m,) = out["mails"]
    assert m["zweck"] == "post_sale_request" and m["fu_id"] == "post_sale:" + "a" * 32
    assert m["empfaenger"] == "kauf@example.com"  # Adresse aus dem Zahlungslink geht vor
    assert m["vars"]["link"] == "https://n8n.activi.io/form/stepsales-angaben?token=" + "a" * 32
    assert "Eingeladen am" in m["_set"]


def test_placeholder_questions_block_real_customers_only(src: str) -> None:
    real = dict(LEAD, Testdaten=False)
    out = _plan(
        src, Find_paid_leads=[real], Find_submissions=[_sub(Testdaten=False)], Find_questions=Q_PH
    )
    assert out["mails"] == []
    assert out["logs"][0]["Kurztext"] == "Formular nicht freigegeben · recSUB00000000001"
    out = _plan(src, Find_submissions=[_sub()], Find_questions=Q_PH)
    assert len(out["mails"]) == 1 and out["logs"] == []


def test_reminder_after_three_days_and_warning_after_seven(src: str) -> None:
    out = _plan(src, Find_submissions=[_sub(**{"Eingeladen am": "2026-12-06T09:00:00.000Z"})])
    (m,) = out["mails"]
    assert m["fu_id"].endswith(":reminder") and "Erinnert am" in m["_set"]
    assert out["logs"] == []
    out = _plan(
        src,
        Find_submissions=[
            _sub(
                **{
                    "Eingeladen am": "2026-12-02T09:00:00.000Z",
                    "Erinnert am": "2026-12-05T09:00:00.000Z",
                }
            )
        ],
    )
    assert out["mails"] == []
    # #232 (N6): Im Fehler-Log steht die ID der Einreichung, kein Teil des Tokens.
    assert out["logs"][0]["Kurztext"] == "Angaben fehlen · recSUB00000000001"
    assert "aaaaaaaa" not in json.dumps(out["logs"])
    assert out["logs"][0]["Stufe"] == "warn"


def test_published_sends_confirmation_and_fulfills_once(src: str) -> None:
    out = _plan(src, Find_submissions=[_sub(Status="veröffentlicht")])
    (m,) = out["mails"]
    assert m["zweck"] == "published_confirmation" and m["_lead_status"] == "fulfilled"
    out = _plan(
        src,
        Find_submissions=[
            _sub(Status="veröffentlicht", **{"Bestätigt am": "2026-12-09T10:00:00Z"})
        ],
    )
    assert out["mails"] == []


def test_mark_payload_only_marks_successful_mails(src: str) -> None:
    plan = {
        "creates": [],
        "logs": [],
        "lead_updates": [],
        "mails": [
            {"sub_id": "recA", "lead_id": "recL1", "_set": {"Eingeladen am": "x"}},
            {
                "sub_id": "recB",
                "lead_id": "recL2",
                "_set": {"Bestätigt am": "y"},
                "_lead_status": "fulfilled",
            },
        ],
    }
    res = [{"ok": False, "error": {"code": "test_mode"}}, {"ok": True}]
    code = extract_js(src, "Mark payload").replace(
        "$input.all()", json.dumps([{"json": r} for r in res])
    )
    out = first_json(run_node(code, nodes={"Plan": [plan]}))
    assert out["subs"] == [{"id": "recB", "Bestätigt am": "y"}]
    assert out["leads"] == [{"id": "recL2", "Status": "fulfilled"}]


QUESTIONS = [
    {"id": "recQ2", "Frage": "Logo", "Reihenfolge": 20, "Typ": "datei", "Pflicht": False},
    {
        "id": "recQ1",
        "Frage": "PLATZHALTER: Stellentitel",
        "Reihenfolge": 10,
        "Typ": "text_kurz",
        "Pflicht": True,
        "Hilfetext": "z. B. Koch",
        "Platzhalter": True,
    },
    {
        "id": "recQ3",
        "Frage": "Anstellung",
        "Reihenfolge": 30,
        "Typ": "auswahl",
        "Auswahloptionen": "Vollzeit\nTeilzeit\n",
    },
    {"id": "recQ4", "Frage": "Remote?", "Reihenfolge": 40, "Typ": "ja_nein"},
    {"id": "recQ5", "Frage": "TEST-Rechte", "Reihenfolge": 50, "Typ": "bestaetigung"},
]


def _form(src: str, sub: dict[str, Any] | None, token: str = "a" * 32) -> dict[str, Any]:
    nodes = {
        "Form start": [{"token": token}],
        "Form: find submission": [sub] if sub else [{}],
        "Form: find questions": QUESTIONS,
    }
    return first_json(run_node(extract_js(src, "Build form"), nodes=nodes))


def test_form_built_from_question_list(src: str) -> None:
    out = _form(src, _sub())
    assert out["ok"] is True
    f = out["fields"]
    assert [x["fieldName"] for x in f] == ["q1", "q2", "q3", "q4", "q5"]
    assert f[0] == {
        "fieldLabel": "Stellentitel (z. B. Koch)",
        "fieldName": "q1",
        "fieldType": "text",
        "requiredField": True,
    }
    assert f[1]["fieldType"] == "file"
    assert f[2]["fieldOptions"] == {"values": [{"option": "Vollzeit"}, {"option": "Teilzeit"}]}
    assert f[3]["fieldType"] == "radio"
    # #72: ein Kästchen, Pflicht auch ohne „Pflicht“ in Airtable
    assert f[4] == {
        "fieldLabel": "TEST-Rechte",
        "fieldName": "q5",
        "fieldType": "checkbox",
        "requiredField": True,
        "fieldOptions": {"values": [{"option": "Ja, ich bestätige das."}]},
    }


@pytest.mark.parametrize(
    ("sub", "token", "msg"),
    [
        (None, "a" * 32, "ungültig"),
        (_sub(), "", "ungültig"),
        # #232 (N6): Ein kurzes Token öffnet nichts, auch wenn es so in Airtable steht.
        (_sub(Token="abc123"), "abc123", "ungültig"),
        (_sub(Token="a" * 15), "a" * 15, "ungültig"),
        (_sub(Status="eingereicht"), "a" * 32, "bereits vor"),
        (_sub(Testdaten=False), "a" * 32, "nicht verfügbar"),  # Platzhalter + echter Kunde
    ],
)
def test_form_rejects_bad_links(src: str, sub: dict[str, Any] | None, token: str, msg: str) -> None:
    out = _form(src, sub, token)
    assert out["ok"] is False and msg in out["message"]


def test_collect_answers_text_and_files(src: str) -> None:
    built = {
        "sub_id": "recSUB",
        "questions": [
            {"name": "q1", "frage": "Stellentitel", "typ": "text_kurz"},
            {"name": "q2", "frage": "Logo", "typ": "datei"},
            {"name": "q3", "frage": "Gehalt", "typ": "text_kurz"},
            {"name": "q4", "frage": "Rechte", "typ": "bestaetigung"},
        ],
    }
    code = extract_js(src, "Collect answers")
    item = {
        "json": {"q1": "Koch (m/w/d)", "q3": "", "q4": ["Ja, ich bestätige das."]},
        "binary": {"q2_0": {"fileName": "logo.png"}},
    }
    code = code.replace("$input.first()", "(" + json.dumps(item) + ")")
    out = first_json(run_node(code, nodes={"Build form": [built]}, now=NOW))
    assert out["files"] == ["q2_0"]
    assert out["text"].split("\n\n") == [
        "Stellentitel:\nKoch (m/w/d)",
        "Logo:\nlogo.png",
        "Gehalt:\n–",
        "Rechte:\nJa, ich bestätige das.",
    ]
    assert out["sub"]["Status"] == "eingereicht" and out["sub"]["id"] == "recSUB"


def test_submission_without_token_is_ignored(src: str) -> None:
    out = _plan(src, Find_submissions=[_sub(Token=""), _sub(id="recSUB2", Token="TEST")])
    assert out["mails"] == [] and out["logs"] == []


# --- #523 (M18): Fälle, die vorher still blieben ---


def _log(out: dict[str, Any], prefix: str) -> dict[str, Any]:
    (hit,) = [entry for entry in out["logs"] if entry["Kurztext"].startswith(prefix)]
    assert hit["Workflow"] == "StepSales – Nach Zahlung" and hit["Quelle"] == "n8n"
    return hit


def test_invite_without_lead_is_logged(src: str) -> None:
    """Bezahlt, aber der Lead steht nicht mehr auf paid/onboarding_pending: vorher kein Eintrag."""
    out = _plan(src, Find_paid_leads=[], Find_submissions=[_sub()])
    assert out["mails"] == []
    hit = _log(out, "Einladung nicht möglich · ")
    assert hit["Kurztext"].endswith("recSUB00000000001") and hit["Stufe"] == "warn"
    assert hit["Lead-ID"] == LEAD["id"] and hit["Testdaten"] is True


def test_published_without_lead_is_logged(src: str) -> None:
    out = _plan(src, Find_paid_leads=[], Find_submissions=[_sub(Status="veröffentlicht")])
    assert out["mails"] == []
    assert _log(out, "Bestätigung nicht möglich · ")["Stufe"] == "warn"


def test_submitted_but_never_published_is_logged(src: str) -> None:
    fresh = _sub(Status="eingereicht", **{"Eingereicht am": "2026-12-09T09:00:00.000Z"})
    assert _plan(src, Find_submissions=[fresh])["logs"] == []
    old = _sub(Status="eingereicht", **{"Eingereicht am": "2026-12-07T09:00:00.000Z"})
    out = _plan(src, Find_submissions=[old])
    hit = _log(out, "Veröffentlichung offen · ")
    assert hit["Stufe"] == "warn"
    assert "3 Tagen" in hit["Meldung"] and "Muster GmbH" in hit["Meldung"]
    assert out["mails"] == []
    # Schwelle aus Config.onboarding_publish_warn_days
    late = _plan(
        src,
        Find_submissions=[old],
        Load_config=config_rows(onboarding_publish_warn_days="5"),
    )
    assert late["logs"] == []
    # ohne „Eingereicht am“ zählt die Einladung, damit der Fall nicht ewig still bleibt
    undated = _sub(Status="eingereicht", **{"Eingeladen am": "2026-12-01T09:00:00.000Z"})
    assert _log(_plan(src, Find_submissions=[undated]), "Veröffentlichung offen · ")


def _mark(src: str, mails: list[dict[str, Any]], res: list[dict[str, Any]]) -> dict[str, Any]:
    plan = {"creates": [], "logs": [], "lead_updates": [], "mails": mails}
    code = extract_js(src, "Mark payload").replace(
        "$input.all()", json.dumps([{"json": r} for r in res])
    )
    return first_json(run_node(code, nodes={"Plan": [plan]}, now=NOW))


def test_blocked_invitation_is_logged(src: str) -> None:
    mails = [
        {
            "sub_id": "recA",
            "lead_id": "recL1",
            "zweck": "post_sale_request",
            "fu_id": "post_sale:" + "a" * 32,
            "empfaenger": "kunde@example.com",
            "_set": {"Eingeladen am": "x"},
            "_test": False,
        },
        {
            "sub_id": "recB",
            "lead_id": "recL2",
            "zweck": "post_sale_request",
            "fu_id": "post_sale:" + "b" * 32 + ":reminder",
            "_set": {"Erinnert am": "x"},
            "_test": True,
        },
        {
            "sub_id": "recC",
            "lead_id": "recL3",
            "zweck": "published_confirmation",
            "fu_id": "published:" + "c" * 32,
            "_set": {"Bestätigt am": "y"},
            "_lead_status": "fulfilled",
        },
        {"sub_id": "recD", "lead_id": "recL4", "zweck": "post_sale_request", "_set": {"x": 1}},
    ]
    res = [
        {"ok": False, "error": {"code": "lead_dnc", "message": "Lead steht auf DNC"}},
        {"ok": False, "error": {"code": "test_mode"}},
        {"error": "Workflow could not be started"},  # continueRegularOutput nach einem Absturz
        {"ok": True},
    ]
    out = _mark(src, mails, res)
    assert out["subs"] == [{"id": "recD", "x": 1}] and out["leads"] == []
    logs = {entry["Kurztext"]: entry for entry in out["logs"]}
    assert set(logs) == {
        "Einladung blockiert · recA",
        "Einladung (Erinnerung) blockiert · recB",
        "Bestätigung blockiert · recC",
    }
    a = logs["Einladung blockiert · recA"]
    assert a["Stufe"] == "warn" and "(lead_dnc)" in a["Meldung"] and a["Lead-ID"] == "recL1"
    assert a["Testdaten"] is False and logs["Einladung (Erinnerung) blockiert · recB"]["Testdaten"]
    assert "(mail_failed)" in logs["Bestätigung blockiert · recC"]["Meldung"]
    # Regel 17: keine Kontaktdaten, kein Token, kein Meldungstext des Mail-Bausteins
    dump = json.dumps(out["logs"], ensure_ascii=False)
    assert "kunde@example.com" not in dump and "aaaa" not in dump and "steht auf DNC" not in dump


def test_missing_mail_result_is_logged(src: str) -> None:
    mails = [{"sub_id": "recA", "lead_id": "recL1", "zweck": "post_sale_request", "_set": {}}]
    out = _mark(src, mails, [])
    assert out["subs"] == []
    assert "(keine_antwort)" in out["logs"][0]["Meldung"]


def test_log_payload_merges_plan_and_mail_warnings(src: str) -> None:
    code = extract_js(src, "Log payload")
    plan = {"logs": [{"Kurztext": "Angaben fehlen · recA"}]}
    mark = {"logs": [{"Kurztext": "Einladung blockiert · recB"}]}
    both = run_node(code, nodes={"Plan": [plan], "Mark payload": [mark]})
    assert [i["json"]["Kurztext"] for i in both] == [
        "Angaben fehlen · recA",
        "Einladung blockiert · recB",
    ]
    only_mail = run_node(code, nodes={"Plan": [{"logs": []}], "Mark payload": [mark]})
    assert [i["json"]["Kurztext"] for i in only_mail] == ["Einladung blockiert · recB"]
    assert first_json(run_node(code, nodes={"Plan": [{"logs": []}]})) == {"_skip": True}


def _task(src: str, result: dict[str, Any], chat: str = "-100123") -> dict[str, Any]:
    nodes = {
        "Task text": [{"chat": chat, "text": "Neue Anzeige"}],
        "Build form": [{"sub_id": "recSUB00000000001", "lead_id": LEAD["id"], "test": True}],
    }
    return first_json(
        run_node(extract_js(src, "Task sent?"), nodes=nodes, input_json=result, now=NOW)
    )


def test_telegram_success_writes_nothing(src: str) -> None:
    assert _task(src, {"ok": True, "result": {"message_id": 7}}) == {"_skip": True}


@pytest.mark.parametrize(
    ("result", "chat"),
    [
        ({"error": "Bad Request: chat not found"}, "-100123"),
        ({"ok": False, "description": "Forbidden"}, "-100123"),
        ({}, "-100123"),
        ({"ok": True, "result": {}}, ""),
    ],
)
def test_telegram_failure_is_logged(src: str, result: dict[str, Any], chat: str) -> None:
    out = _task(src, result, chat)
    assert out["Kurztext"] == "Telegram-Aufgabe gescheitert · recSUB00000000001"
    assert out["Stufe"] == "error"  # error löst den Alert aus (schema.md, Fehler-Log.Stufe)
    assert out["Workflow"] == "StepSales – Nach Zahlung" and out["Quelle"] == "n8n"
    assert out["Lead-ID"] == LEAD["id"] and out["Testdaten"] is True
    assert ("telegram_chat_id ist leer" in out["Meldung"]) is (chat == "")
    assert "chat not found" not in out["Meldung"]


def test_telegram_failure_still_shows_thanks_page(src: str) -> None:
    flow = src.split("const afterSave = ", 1)[1].split(";", 1)[0]
    assert flow == (
        "tgText.to(sendTask.to(taskCheck.to(taskFailed"
        ".onTrue(writeTaskLog.to(thanks)).onFalse(thanks))))"
    )
    start = src.index("name: 'Form: write warning'")
    block = src[start : start + 300]
    # ein Fehler beim Schreiben ins Fehler-Log darf dem Kunden keine Fehlerseite zeigen
    assert "onError: 'continueRegularOutput'" in block and "T_FEHLERLOG" in block


def _collect_files(src: str, sizes: dict[str, int]) -> dict[str, Any]:
    """„Collect answers“ mit Dateien am Input. -1 = Datei am Item, aber von n8n nicht lesbar."""
    built = {"sub_id": "recSUB", "questions": [{"name": "q2", "frage": "Logo", "typ": "datei"}]}
    files = {k: {"fileName": f"Anna {k}.png", "mimeType": "image/png"} for k in sizes}
    item = json.dumps({"json": {}, "binary": files})
    code = extract_js(src, "Collect answers").replace("$input.first()", f"({item})")
    binary = {k: "x" * n for k, n in sizes.items() if n >= 0}
    return first_json(run_node(code, nodes={"Build form": [built]}, binary=binary, now=NOW))


def test_file_bytes_reach_the_airtable_upload(src: str) -> None:
    collected = _collect_files(src, {"q2_0": 3})
    nodes = {"Collect answers": [collected], "Build form": [{"sub_id": "recSUB"}]}
    code = extract_js(src, "File payload")
    out = [i["json"] for i in run_node(code, nodes=nodes)]
    assert len(out) == 1 and "/recSUB/" in out[0]["url"]
    assert out[0]["body"] == {
        "contentType": "image/png",
        "filename": "Anna q2_0.png",
        "file": base64.b64encode(b"xxx").decode(),
    }
    # Der Input von „File payload“ ist die Airtable-Antwort ohne Dateien: dort nichts lesen
    assert "getBinaryDataBuffer" not in code
    nodes["Collect answers"] = [_collect_files(src, {})]
    assert first_json(run_node(code, nodes=nodes)) == {"_skip": True}


def test_lost_files_keep_their_reason_and_the_answers(src: str) -> None:
    limit = 5 * 1024 * 1024
    out = _collect_files(src, {"q2_0": limit + 1, "q2_1": limit, "q2_2": -1})
    assert [u["filename"] for u in out["uploads"]] == ["Anna q2_1.png"]
    assert out["lost"] == ["größer als 5 MB", "nicht lesbar: kein Binary q2_2"]
    assert out["sub"]["Status"] == "eingereicht"


@pytest.mark.parametrize(
    ("lost", "uploads", "reason"),
    [
        ([], [{"id": "recSUB"}, {"id": "recSUB"}], None),
        (
            [],
            [{"id": "recSUB"}, {"error": {"message": "413 Anna.png zu groß"}}],
            "1× Upload abgelehnt: 413 … zu groß",
        ),
        (["größer als 5 MB"], [{"id": "recSUB"}], "1× größer als 5 MB"),
        # systematischer Fehler: ein Grund für alle Dateien, „Upload file“ lief nicht
        (["nicht lesbar: x", "nicht lesbar: x"], None, "2× nicht lesbar: x"),
    ],
)
def test_lost_files_are_logged_with_reason_without_names(
    src: str, lost: list[str], uploads: list[dict[str, Any]] | None, reason: str | None
) -> None:
    build = {"sub_id": "recSUB", "lead_id": LEAD["id"], "test": True}
    collected = {
        "files": ["q2_0", "q2_1"],
        "uploads": [{"filename": "Anna.png"}],
        "lost": lost,
        "text": "Logo:\nAnna.png " + "x" * 9000,
    }
    nodes: dict[str, list[dict[str, Any]]] = {
        "Form: load config": config_rows(telegram_chat_id="-100123"),
        "Build form": [build],
        "Collect answers": [collected],
    }
    if uploads is not None:
        nodes["Upload file"] = uploads
    task = first_json(run_node(extract_js(src, "Task text"), nodes=nodes))
    count = len(task["lost"])
    # lange Antworten schneiden weder den Hinweis noch den Link ab
    assert f"Dateien: {2 - count} (in Airtable)" in task["text"]
    assert task["text"].endswith("/recSUB") and len(task["text"]) <= 4096

    def logs(result: dict[str, Any]) -> list[dict[str, Any]]:
        out = run_node(
            extract_js(src, "Task sent?"),
            nodes={"Task text": [task], "Build form": [build]},
            input_json=result,
            now=NOW,
        )
        return [i["json"] for i in out]

    ok = logs({"ok": True, "result": {"message_id": 7}})
    if reason is None:
        assert ok == [{"_skip": True}]
        return
    assert [entry["Kurztext"] for entry in ok] == ["Datei nicht gespeichert · recSUB"]
    assert ok[0]["Stufe"] == "error" and f"{count} Datei(en)" in ok[0]["Meldung"]
    assert f"Grund: {reason}." in ok[0]["Meldung"]
    assert "Anna" not in json.dumps(ok, ensure_ascii=False)
    # scheitert auch Telegram, stehen beide Einträge im Fehler-Log
    assert len(logs({"error": "x"})) == 2
