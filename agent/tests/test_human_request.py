"""#637: Person will einen Menschen sprechen – Agent und „Outcome: decide“. Alle Daten fiktiv."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest
from livekit.agents.llm import ToolError
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import CALL, LEAD, REQ
from test_sales_agent_tools import FakeClient, _agent

from stepsales_agent.human_guard import HUMAN_PROMISE, detects_human_request
from stepsales_agent.main import (
    _report_technical_outcome,
    fallback_outcome,
    on_conversation_item,
)
from stepsales_agent.n8n_client import ToolsUnavailable
from stepsales_agent.sales_agent import CallState

# ---------- Erkennung ----------


@pytest.mark.parametrize(
    "text",
    [
        "Ich möchte mit einem Menschen sprechen.",
        "Kann ich bitte mit einem echten Menschen reden?",
        "Nein. Verbinden Sie mich mit einem richtigen Mitarbeiter!",
        "Ich will nicht mit einer Maschine, sondern mit einem Menschen sprechen",
        "Kann ich nicht mit einem Menschen sprechen?",
        "Ich möchte mit einem Menschen sprechen, ob das möglich ist.",
        "Ich würde gern, wenn es geht, mit einem Menschen sprechen",
        "Ich möchte mit einem Ihrer Mitarbeiter sprechen",
        "Kann ich mit einer Ihrer Kolleginnen reden?",
        "Ich will mit einem Mitarbeiter von Ihnen sprechen",
        "Kann ich bitte nicht mit einem Menschen sprechen?",
        "Können Sie mich nicht mit einem Menschen verbinden?",
        "Ich brauche einen Menschen zum Sprechen",
        "Wir brauchen nichts, ich will mit einem Menschen sprechen",
        "Ich möchte mit einem Menschen sprechen, wir suchen gerade niemanden",
    ],
)
def test_wish_is_detected(text: str) -> None:
    assert detects_human_request("user", text)


@pytest.mark.parametrize(
    "text",
    [
        "Spreche ich mit einem Menschen?",
        "Ich möchte wissen, ob ich mit einem Menschen spreche",
        "Wir wollen einen Menschen einstellen, der reden kann",
        "Wir wollen einen Menschen, der reden kann, einstellen",
        "Wir wollen jemanden finden, der mit einem echten Menschen reden kann",
        "Wir brauchen einen Menschen zum Telefonieren",
        "Wir möchten mit Bewerbern sprechen",
        "Leider kann ich gerade nicht mit einem Ihrer Kollegen sprechen",
        "Ich möchte nicht mit einem echten Mitarbeiter sprechen.",
        "Ich möchte nicht unbedingt mit einem Ihrer Kollegen sprechen",
        "Ich will keinen Menschen sprechen",
        # eigene Mitarbeiter der Firma
        "Sie können mit einem Mitarbeiter sprechen",
        "Dann möchten Sie mit einem Mitarbeiter von uns sprechen",
        "Ich muss nicht mit einem Menschen sprechen, ich will nur den Preis",
        "",
        None,
    ],
)
def test_other_sentences_are_not_a_wish(text: str | None) -> None:
    assert not detects_human_request("user", text)


def test_promise_counts_only_from_the_agent() -> None:
    assert detects_human_request("assistant", f"Verstehe. {HUMAN_PROMISE}")
    assert not detects_human_request("user", HUMAN_PROMISE)
    assert not detects_human_request("assistant", "Ein Kollege meldet sich nicht.")
    assert not detects_human_request("assistant", "Ein Kollege meldet sich bei Ihnen nicht.")
    assert not detects_human_request("assistant", "Möchten Sie mit einem Menschen sprechen?")


# ---------- Agent ----------


async def test_tool_reports_the_wish_without_a_callback_time() -> None:
    client = FakeClient()
    agent, state = _agent(client)
    await agent.log_call_outcome(
        None,
        outcome="callback_agreed",
        summary="x",
        callback_iso="2026-12-09",
        human_requested=True,
    )
    args = client.calls[0][1]
    assert args["human_requested"] is True and args["callback_iso"] is None
    assert state.human_reported
    # Ohne den Wunsch bleibt die Bestätigung aus #592 Pflicht
    agent, _ = _agent(FakeClient())
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await agent.log_call_outcome(None, outcome="callback_agreed", summary="x")


async def test_dnc_wins_over_the_wish() -> None:
    client = FakeClient()
    agent, state = _agent(client)
    await agent.log_call_outcome(None, outcome="dnc_requested", summary="x", human_requested=True)
    assert "human_requested" not in client.calls[0][1]
    await _report_technical_outcome(client, state, "failed", "x")  # type: ignore[arg-type]
    assert len(client.calls) == 1
    technical = {"outcome": "failed", "reason": "x", "dnc_detected": "true"}
    technical["human_requested"] = "true"
    state = CallState()
    client = FakeClient()
    await _report_technical_outcome(client, state, *fallback_outcome(technical, state))  # type: ignore[arg-type]
    assert client.calls[0][1]["outcome"] == "dnc_requested"
    assert "human_requested" not in client.calls[0][1]


@pytest.mark.parametrize(
    ("role", "text"),
    [("user", "Ich will mit einem Menschen sprechen"), ("assistant", HUMAN_PROMISE)],
)
@pytest.mark.parametrize("logged", [False, True])
async def test_wish_survives_hang_up(role: str, text: str, logged: bool) -> None:
    """Aufgelegt, bevor (oder nachdem) das Modell ein Ergebnis ohne den Wunsch gespeichert hat."""
    technical = {"outcome": "failed", "reason": "x", "hung_up": "true"}
    on_conversation_item(SimpleNamespace(role=role, text_content=text), technical)
    state = CallState(outcome_logged=logged, outcome="offer_promised" if logged else None)
    client = FakeClient()
    for _ in range(2):  # nur einmal melden
        await _report_technical_outcome(client, state, *fallback_outcome(technical, state))  # type: ignore[arg-type]
    [(tool, args)] = client.calls
    assert tool == "log_call_outcome" and args["human_requested"] is True
    assert args["outcome"] == "callback_agreed" and args["callback_iso"] is None
    assert state.outcome == ("offer_promised" if logged else "callback_agreed")


async def test_failed_save_is_reported_again_at_the_end() -> None:
    client = FakeClient({"log_call_outcome": ToolsUnavailable("timeout")})
    agent, state = _agent(client)
    with pytest.raises(ToolError):
        await agent.log_call_outcome(
            None, outcome="callback_agreed", summary="x", human_requested=True
        )
    client.responses = {}
    technical = {"outcome": "failed", "reason": "x"}
    await _report_technical_outcome(client, state, *fallback_outcome(technical, state))  # type: ignore[arg-type]
    assert client.calls[-1][1]["human_requested"] is True


# ---------- n8n ----------

SRC = load_src("agent-tools.ts")


def _decide(
    outcome: str,
    *,
    lead: dict[str, Any] | None = None,
    call: dict[str, Any] | None = None,
    now: str = "2026-11-26T10:00:00+01:00",  # Donnerstag
    cfg: dict[str, str] | None = None,
    **args: Any,
) -> dict[str, Any]:
    req = dict(REQ, tool="log_call_outcome", args={"outcome": outcome, "summary": "S"} | args)
    nodes = {
        "Validate request": [req],
        "Load config": config_rows(timezone="Europe/Berlin", **(cfg or {})),
        "Get lead": [dict(LEAD) | (lead or {})],
        "Find call": [dict(CALL) | (call or {})],
    }
    return first_json(run_node(extract_js(SRC, "Outcome: decide"), nodes=nodes, now=now))


@pytest.mark.parametrize(
    "outcome", ["callback_agreed", "offer_promised", "second_appointment_booked"]
)
def test_wish_locks_the_lead_and_writes_the_log(outcome: str) -> None:
    out = _decide(outcome, human_requested=True, callback_iso="2026-11-30", lead={"Wählbar": True})
    lead = out["_lead"]
    assert out["Ergebnis"] == outcome
    assert lead["Wählbar"] is False
    assert lead["Nächster Versuch"] is None and lead["Rückruf am"] is None
    assert "Person möchte einen Menschen sprechen" in lead["Fehlernotiz"]
    log = out["_log"]
    assert log["Stufe"] == "error" and log["Alert gesendet"] is False  # „Alert“ schickt es
    assert "bis Ende Fr, 27.11.2026" in log["Meldung"]
    assert log["Meldung"].endswith("/tblaT64e3mBSfULhx/" + LEAD["id"])
    assert len(log["Meldung"]) <= 200  # „Alert“ kürzt danach, der Link muss ganz bleiben
    # Regel 17: keine Kontaktdaten, kein Gesprächsinhalt
    dump = json.dumps(log, ensure_ascii=False)
    private = [str(LEAD[k]) for k in ("Firma", "Telefon", "Ansprechpartner") if LEAD.get(k)]
    assert private and not any(v in dump for v in private)


@pytest.mark.parametrize(
    ("now", "blocked", "due"),
    [
        ("2026-11-27T16:00:00+01:00", "", "Mo, 30.11.2026"),
        ("2026-11-27T16:00:00+01:00", "2026-11-30", "Di, 01.12.2026"),
        ("2026-11-28T12:00:00+01:00", "", "Mo, 30.11.2026"),
    ],
)
def test_due_date_is_the_next_working_day(now: str, blocked: str, due: str) -> None:
    out = _decide("callback_agreed", human_requested=True, now=now, cfg={"sperrtage": blocked})
    assert f"bis Ende {due}" in out["_log"]["Meldung"]


@pytest.mark.parametrize(
    ("iso", "text"),
    [
        ("2026-12-01T09:00:00Z", "Vereinbart: Di, 01.12.2026, 10:00 Uhr."),
        ("2026-12-01", "Vereinbart: Di, 01.12.2026."),
        ("2026-W49", "Vereinbart: Woche ab Mo, 30.11.2026."),
    ],
)
def test_agreed_time_reaches_the_colleague(iso: str, text: str) -> None:
    # in diesem Aufruf gemeldet oder vorher am Lead gespeichert
    saved = {"call": {"Ergebnis": "callback_agreed"}, "lead": {"Rückruf am": iso}}
    for out in (
        _decide("callback_agreed", human_requested=True, callback_iso=iso),
        _decide("callback_agreed", human_requested=True, **saved),
    ):
        assert text in out["_log"]["Meldung"] and text in out["_lead"]["Fehlernotiz"]
        assert len(out["_log"]["Meldung"]) <= 200
        assert out["_lead"]["Rückruf am"] is None and out["_lead"]["Wählbar"] is False


def test_no_invented_or_past_time() -> None:
    # der Rückruf, der gerade geführt wird (NOW ist 10:00 Uhr)
    past = {"Rückruf am": "2026-11-26T08:55:00.000Z"}
    out = _decide("callback_agreed", human_requested=True, lead=past)
    assert "Vereinbart" not in out["_log"]["Meldung"]
    assert "Standard-Rückruf" not in out["_lead"]["Fehlernotiz"]
    out = _decide("second_appointment_booked", human_requested=True)
    assert "Zweittermin in Termine." in out["_log"]["Meldung"]


@pytest.mark.parametrize(
    ("outcome", "note"), [("wrong_person", "Falsche Person"), ("failed", "Technischer Abbruch")]
)
def test_new_note_is_kept_beside_the_wish(outcome: str, note: str) -> None:
    for out in (
        _decide(outcome, technical=True, lead=OPEN),
        _decide(outcome, technical=True, human_requested=True),
    ):
        assert note in out["_lead"]["Fehlernotiz"]
        assert "Person möchte einen Menschen sprechen" in out["_lead"]["Fehlernotiz"]


def test_wish_never_changes_a_saved_outcome() -> None:
    out = _decide("callback_agreed", human_requested=True, call={"Ergebnis": "no_interest"})
    assert out["Ergebnis"] == "no_interest"
    assert out["_response"]["data"]["outcome"] == "no_interest"
    assert "Status" not in out["_lead"] and "Zusammenfassung" not in out


def test_wish_after_a_saved_outcome_is_added() -> None:
    out = _decide(
        "callback_agreed",
        human_requested=True,
        technical=True,
        call={"Ergebnis": "offer_promised"},
        lead={"Wählbar": True},
    )
    assert out["_action"] == "store" and out["Ergebnis"] == "offer_promised"
    assert out["_lead"]["Wählbar"] is False and out["_log"]
    # nach einem Sperrwunsch im selben Anruf nicht
    out = _decide(
        "callback_agreed",
        human_requested=True,
        call={"Ergebnis": "dnc_requested"},
        lead={"DNC": True},
    )
    assert out["_action"] == "done"


OPEN = {
    "Wählbar": False,
    "Fehlernotiz": "26.11.2026 09:00 Person möchte einen Menschen sprechen – …",
}


def test_only_a_human_releases_the_lead() -> None:
    out = _decide("callback_agreed", callback_iso="2026-11-30", lead=OPEN)
    assert out["_lead"]["Wählbar"] is False and out["_lead"]["Nächster Versuch"] is None
    assert "Fehlernotiz" not in out["_lead"] and out["_log"] is None
    # ein Mensch hat Wählbar eingeschaltet: normaler Ablauf
    freed = _decide("callback_agreed", callback_iso="2026-11-30", lead=OPEN | {"Wählbar": True})
    assert freed["_lead"]["Wählbar"] is True and freed["_log"] is None


@pytest.mark.parametrize("call", [{}, {"Ergebnis": "callback_agreed"}])
def test_dnc_after_the_wish_tells_the_colleague_not_to_call(call: dict[str, Any]) -> None:
    out = _decide("dnc_requested", human_requested=True, lead=OPEN, call=call)
    assert out["_lead"]["DNC"] is True and out["_lead"]["Fehlernotiz"] is None
    assert out["_log"]["Meldung"].startswith("Nicht mehr anrufen")
    assert out["_log"]["Alert gesendet"] is False
    # derselbe Eintrag wie beim Wunsch, die alte Aufgabe wird überschrieben
    wish = _decide("callback_agreed", human_requested=True)["_log"]
    assert out["_log"]["Kurztext"] == wish["Kurztext"]


def test_wish_of_a_blocked_lead_carries_a_warning() -> None:
    out = _decide("callback_agreed", human_requested=True, lead={"DNC": True})
    assert "Sperrwunsch" in out["_log"]["Meldung"] and out["_lead"]["Wählbar"] is False


def test_log_is_written_after_the_lead_and_never_breaks_the_answer() -> None:
    assert ".add(outcomeUpdateLead)\n  .to(outcomeHuman.to(outcomeHumanLog))" in SRC
    block = SRC[SRC.index("name: 'Outcome: log human request'") :][:900]
    assert "onError: 'continueRegularOutput'" in block and "T_FEHLERLOG" in block
    store = SRC[SRC.index("name: 'Outcome: store call'") :][:900]
    assert "ignoreFields: '_action,_lead,_log,_teamLog,_response,_questions'" in store
    code = extract_js(SRC, "Outcome: human request")
    assert run_node(code, nodes={"Outcome: decide": [{"_log": None}]}) == []
    assert run_node(code, nodes={"Outcome: decide": [{}]}) == []
    assert first_json(run_node(code, nodes={"Outcome: decide": [{"_log": {"a": 1}}]})) == {"a": 1}
