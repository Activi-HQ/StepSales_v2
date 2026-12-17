"""Nach Zahlung (#62, ADR-0018): Einladung, Erinnerung, Warnung, Bestätigung, Formular."""

from __future__ import annotations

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
    assert [x["fieldName"] for x in f] == ["q1", "q2", "q3", "q4"]
    assert f[0] == {
        "fieldLabel": "Stellentitel (z. B. Koch)",
        "fieldName": "q1",
        "fieldType": "text",
        "requiredField": True,
    }
    assert f[1]["fieldType"] == "file"
    assert f[2]["fieldOptions"] == {"values": [{"option": "Vollzeit"}, {"option": "Teilzeit"}]}
    assert f[3]["fieldType"] == "radio"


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
        ],
    }
    code = extract_js(src, "Collect answers")
    item = {"json": {"q1": "Koch (m/w/d)", "q3": ""}, "binary": {"q2_0": {"fileName": "logo.png"}}}
    code = code.replace("$input.first()", "(" + json.dumps(item) + ")")
    out = first_json(run_node(code, nodes={"Build form": [built]}, now=NOW))
    assert out["files"] == ["q2_0"]
    assert out["text"] == "Stellentitel:\nKoch (m/w/d)\n\nLogo:\nlogo.png\n\nGehalt:\n–"
    assert out["sub"]["Status"] == "eingereicht" and out["sub"]["id"] == "recSUB"


def test_submission_without_token_is_ignored(src: str) -> None:
    out = _plan(src, Find_submissions=[_sub(Token=""), _sub(id="recSUB2", Token="TEST")])
    assert out["mails"] == [] and out["logs"] == []
