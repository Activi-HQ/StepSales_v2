"""#523 (M17): Anruf↔Lead zentral für alle schreibenden Tools; Versand nur mit Bestätigung."""

from __future__ import annotations

from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

LEAD_ID = "recTESTLEAD000001"
OTHER = "recOTHERLEAD00001"
LEAD = {"id": LEAD_ID, "Firma": "TEST Musterbau GmbH", "Testdaten": True, "DNC": False}
WRITING = [
    "qualify_lead",
    "create_offer",
    "send_followup",
    "schedule_second_call",
    "send_payment_link",
    "log_call_outcome",
    "save_billing_address",
    "report_call_quality",
]
READING = ["kanaele_empfehlen", "kanal_suchen"]


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("agent-tools.ts")


def _req(tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "valid": True,
        "tool": tool,
        "call_id": "call-TEST-0001",
        "lead_id": LEAD_ID,
        "agent": "stepsales-gptlive",
        "seq": 3,
        "key": f"call-TEST-0001:{tool}:3",
        "args": args or {},
    }


def _check(src: str, tool: str, call: list[dict[str, Any]]) -> dict[str, Any]:
    source = "Quality: find call" if tool == "report_call_quality" else "Find call"
    nodes = {"Validate request": [_req(tool)], source: call}
    return first_json(run_node(extract_js(src, "Check call lead"), nodes=nodes))


@pytest.mark.parametrize("tool", WRITING)
def test_foreign_lead_is_rejected_for_every_writing_tool(src: str, tool: str) -> None:
    out = _check(src, tool, [{"id": "recCALL0000000001", "Lead": [OTHER]}])
    assert out["_match"] is False
    assert out["_response"] == {
        "ok": False,
        "error": {"code": "call_lead_mismatch", "message": "Anruf gehört zu einem anderen Lead"},
    }


@pytest.mark.parametrize("tool", WRITING + READING)
def test_own_lead_and_unknown_call_pass(src: str, tool: str) -> None:
    assert _check(src, tool, [{"id": "recCALL0000000001", "Lead": [LEAD_ID]}]) == {"_match": True}
    # kein Anruf-Datensatz (alwaysOutputData liefert ein leeres Item) oder Anruf ohne Lead
    assert _check(src, tool, [{}]) == {"_match": True}
    assert _check(src, tool, [{"id": "recCALL0000000001"}]) == {"_match": True}


@pytest.mark.parametrize("tool", READING)
def test_reading_tools_are_not_blocked(src: str, tool: str) -> None:
    assert _check(src, tool, [{"id": "recCALL0000000001", "Lead": [OTHER]}]) == {"_match": True}


def test_quality_report_for_unknown_caller_passes_assigned_call(src: str) -> None:
    req = _req("report_call_quality")
    req["lead_id"] = ""
    nodes = {
        "Validate request": [req],
        "Quality: find call": [{"id": "recCALL0000000001", "Lead": [OTHER]}],
    }
    assert first_json(run_node(extract_js(src, "Check call lead"), nodes=nodes)) == {"_match": True}


def test_check_covers_exactly_the_writing_tools(src: str) -> None:
    """Ein neues Tool muss bewusst als schreibend oder lesend eingeordnet werden."""
    validate = extract_js(src, "Validate request")
    tools = validate.split("const TOOLS = [", 1)[1].split("]", 1)[0]
    known = {t.strip().strip("'") for t in tools.split(",")}
    # report_error (#697) zweigt vorher ab: kein Lead nötig
    assert known == set(WRITING) | set(READING) | {"report_error"}
    check = extract_js(src, "Check call lead")
    listed = check.split("const WRITING = [", 1)[1].split("]", 1)[0]
    assert {t.strip().strip("'") for t in listed.split(",")} == set(WRITING)


def test_check_sits_between_find_call_and_the_router(src: str) -> None:
    flow = src.split("export default workflow(", 1)[1]
    assert "findCall.to(checkCallLead.to(callMatchesLead.onTrue(routeTool" in flow
    assert ".onFalse(respondMismatch)" in flow
    # kein Tool-Zweig hängt direkt an „Find call“
    assert "findCall.to(routeTool" not in flow
    start = src.index("name: 'Respond mismatch'")
    assert "{{ $json._response }}" in src[start : start + 300]


def _followup(src: str, args: dict[str, Any]) -> dict[str, Any]:
    nodes = {
        "Validate request": [_req("send_followup", args)],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Get lead": [dict(LEAD)],
        "Follow-up: find offer": [{}],
        "Follow-up: list packages": [],
        "Follow-up: list channels": [],
    }
    return first_json(run_node(extract_js(src, "Follow-up: prepare"), nodes=nodes))


@pytest.mark.parametrize("flag", [None, False, "true", 1])
def test_followup_without_confirmation_is_rejected(src: str, flag: Any) -> None:
    """Versand ohne Bestätigung abgelehnt: nur das Kennzeichen true aus dem Agent-Code zählt."""
    args: dict[str, Any] = {"followup_type": "recap", "email": "anna@example.invalid"}
    if flag is not None:
        args["email_confirmed"] = flag
    out = _followup(src, args)
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == "email_not_confirmed"


def test_followup_with_confirmation_goes_to_that_address(src: str) -> None:
    out = _followup(
        src,
        {"followup_type": "recap", "email": " anna@example.invalid ", "email_confirmed": True},
    )
    assert out["_action"] == "send" and out["empfaenger"] == "anna@example.invalid"


def _appointment(src: str, args: dict[str, Any]) -> dict[str, Any]:
    nodes = {
        "Validate request": [_req("schedule_second_call", args)],
        "Load config": config_rows(
            timezone="Europe/Berlin",
            call_days="1,2,3,4,5",
            call_window_start="09:00",
            call_window_end="17:00",
            kalender_dienst="none",
        ),
        "Get lead": [dict(LEAD)],
        "Find call": [{}],
        "Appointment: find existing": [],
    }
    return first_json(run_node(extract_js(src, "Appointment: check slot"), nodes=nodes))


def test_appointment_mail_needs_confirmed_address(src: str) -> None:
    base = {"start_iso": "2026-11-27T10:30:00+01:00", "topic": "Stand des Gesprächs"}
    out = _appointment(src, base | {"email": "anna@example.invalid"})
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == "email_not_confirmed"
    ok = _appointment(src, base | {"email": "anna@example.invalid", "email_confirmed": True})
    assert ok["_action"] == "create" and ok["email"] == "anna@example.invalid"
    # ohne Mail braucht der Termin keine Bestätigung
    plain = _appointment(src, base)
    assert plain["_action"] == "create" and plain["email"] == ""


# ---------- Zweittermin: Wiederholung nach gescheitertem Lead-Update ----------

BOOKED = {
    "id": "recTERMIN00000001",
    "Termin-ID": "k",
    "Start": "2026-11-27T09:30:00.000Z",
    "Status": "scheduled",
    "Kalender-Event-ID": "evt1",
}


def _repeat_appointment(src: str, lead: dict[str, Any], booked: dict[str, Any]) -> dict[str, Any]:
    args = {"start_iso": "2026-11-27T10:30:00+01:00", "topic": "Stand"}
    nodes = {
        "Validate request": [_req("schedule_second_call", args)],
        "Load config": config_rows(timezone="Europe/Berlin", kalender_dienst="google_calendar"),
        "Get lead": [{**LEAD, **lead}],
        "Find call": [{"id": "recCALL0000000001", "Start": "2026-11-26T09:00:00.000Z"}],
        "Appointment: find existing": [booked],
    }
    return first_json(run_node(extract_js(src, "Appointment: check slot"), nodes=nodes))


def _held(src: str) -> dict[str, Any]:
    call_id = _req("schedule_second_call", {})["call_id"]
    return {"Reservierung": call_id, "Reserviert bis": "2026-11-26T09:20:00.000Z"}


def test_repeated_appointment_repairs_the_lead_without_a_second_calendar_event() -> None:
    src = load_src("agent-tools.ts")
    out = _repeat_appointment(src, _held(src), BOOKED)
    assert out["_action"] == "create"
    assert out["calendar"] is False and out["event_id"] == "evt1"
    rec = first_json(
        run_node(
            extract_js(src, "Appointment: build records"),
            nodes={
                "Appointment: check slot": [out],
                "Validate request": [_req("schedule_second_call", {})],
                "Appointment: calendar event": [],
            },
            executed={"Appointment: calendar event": False},
        )
    )
    assert rec["Kalender-Event-ID"] == "evt1"
    # Upsert über die Termin-ID: kein zweiter Termin
    block = src[src.index("name: 'Appointment: create record'") :]
    block = block[: block.index("\n});")]
    assert "operation: 'upsert'" in block and "matchingColumns: ['Termin-ID']" in block


def test_repeated_appointment_changes_nothing_when_the_lead_is_free_or_it_was_cancelled() -> None:
    src = load_src("agent-tools.ts")
    for lead, booked in (({}, BOOKED), (_held(src), {**BOOKED, "Status": "cancelled"})):
        out = _repeat_appointment(src, lead, booked)
        assert out["_action"] == "done" and out["_response"]["data"]["duplicate"] is True


def test_repeated_appointment_keeps_the_booked_time() -> None:
    """Der Kalendereintrag bleibt stehen, also auch die Zeit in Airtable und in der Mail."""
    src = load_src("agent-tools.ts")
    out = _repeat_appointment(src, _held(src), {**BOOKED, "Start": "2026-11-30T13:00:00.000Z"})
    assert out["_action"] == "create" and out["start"] == "2026-11-30T14:00:00.000+01:00"
    assert "30.11.2026" in out["termin_label"]


@pytest.mark.parametrize(
    ("file", "name"),
    [
        ("agent-tools.ts", "Outcome: update lead"),
        ("agent-tools.ts", "Appointment: update lead"),
        ("mail-senden.ts", "Store sent follow-up"),
    ],
)
def test_writes_that_must_not_get_lost_are_retried(file: str, name: str) -> None:
    src = load_src(file)
    block = src[src.index(f"name: '{name}'") :]
    assert "retryOnFail: true" in block[: block.index("\n});")]
