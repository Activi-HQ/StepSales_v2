"""LiveKit-Ereignisse: room_finished gibt Leitungen frei, wenn kein Ergebnis kam (#201)."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from n8n_code import extract_js, load_src, run_node

ROOM = "call-TESTLEAD000001-mabc12xyz"
LEAD = "recTESTLEAD000001"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("livekit-ereignisse.ts")


def _check(src: str, body: dict[str, Any] | str, *, auth: str = "eyJ.a.b") -> Any:
    raw = body if isinstance(body, str) else json.dumps(body)
    return run_node(
        extract_js(src, "Check event"),
        nodes={"LiveKit webhook": [{"headers": {"authorization": auth}}]},
        input_json={},
        binary={"data": raw},
    )


def _sig(src: str, claim: str, got: str = "abc=") -> Any:
    return run_node(
        extract_js(src, "Check signature"),
        nodes={"Hash body": [{"room": ROOM, "token": "t", "body_sha256": got}]},
        # So gibt der JWT-Node die Claims aus (gelesen in Ausführung 226324, #532).
        input_json={"payload": {"iss": "APITEST", "sha256": claim}},
    )


def _event(room: str = ROOM, event: str = "room_finished") -> dict[str, Any]:
    return {"event": event, "room": {"name": room}}


def test_check_accepts_room_finished(src: str) -> None:
    out = _check(src, _event(), auth="Bearer eyJ.a.b")
    # „Hash body“ braucht den Rohtext: Er muss unverändert mit hinaus (#532).
    raw = {"data": json.dumps(_event())}
    assert out == [{"json": {"room": ROOM, "token": "eyJ.a.b"}, "binary": raw}]


def test_signature_must_match_body_hash(src: str) -> None:
    assert _sig(src, "abc=") == [{"json": {"room": ROOM}}]
    assert _sig(src, "xyz=") == []
    assert _sig(src, "") == []
    assert _sig(src, "", got="") == []


@pytest.mark.parametrize(
    ("kwargs", "body"),
    [
        ({"auth": ""}, _event()),
        ({}, _event(event="room_started")),
        ({}, _event(event="participant_left")),
        ({}, _event(room="sim-1234")),
        ({}, _event(room="call-x' OR 1=1")),
        ({}, "kein json"),
    ],
)
def test_check_rejects(src: str, kwargs: dict[str, str], body: Any) -> None:
    assert _check(src, body, **kwargs) == []


def _decide(src: str, leads: list[dict[str, Any]], calls: list[dict[str, Any]]) -> Any:
    return run_node(
        extract_js(src, "Decide"),
        nodes={
            "Check event": [{"room": ROOM}],
            "Find reserved lead": leads,
            "Find call": calls,
        },
    )


def test_decide_releases_lead_without_result(src: str) -> None:
    out = _decide(
        src,
        [{"id": LEAD, "Reservierung": ROOM}],
        [{"id": "recCALL1", "Call-ID": ROOM}],
    )
    data = out[0]["json"]
    assert data["lead"]["id"] == LEAD
    assert data["lead"]["Reserviert bis"] is None
    assert data["lead"]["Wählbar"] is False
    assert ROOM in data["lead"]["Fehlernotiz"]
    assert data["call"]["id"] == "recCALL1"
    assert data["call"]["Ergebnis"] == "failed"


def test_decide_without_call_record_still_releases(src: str) -> None:
    out = _decide(src, [{"id": LEAD, "Reservierung": ROOM}], [{}])
    assert out[0]["json"]["lead"]["id"] == LEAD
    assert out[0]["json"]["call"] is None


def test_decide_noop_when_outcome_logged(src: str) -> None:
    out = _decide(
        src,
        [{"id": LEAD, "Reservierung": ROOM}],
        [{"id": "recCALL1", "Call-ID": ROOM, "Ergebnis": "no_answer"}],
    )
    assert out == []


def test_decide_noop_when_reservation_gone_or_foreign(src: str) -> None:
    assert _decide(src, [{}], [{"id": "recCALL1", "Call-ID": ROOM}]) == []
    other = [{"id": LEAD, "Reservierung": "call-TESTLEAD000001-other1"}]
    assert _decide(src, other, [{"id": "recCALL1", "Call-ID": ROOM}]) == []


def test_wiring(src: str) -> None:
    assert "responseMode: 'onReceived'" in src
    assert "rawBody: true" in src
    # Vor der Signaturprüfung darf kein Fehler den Fehler-Stopp auslösen (leerer POST von außen).
    for name in ("Hash body", "Verify signature"):
        block = src[src.index(f"name: '{name}'") :][:400]
        assert "onError: 'continueErrorOutput'" in block, name
    assert "waitForSubWorkflow: false" in src
    assert "24V2NkLhWgBrSgWW" in src
    chain = src[src.index("export default") :]
    order = [
        # Der Crypto-Node gibt das Binary nicht weiter: Der Rohtext wird vorher gelesen (#532).
        "checkEvent",
        "hashBody",
        "verifyJwt",
        "checkSig",
        "grace",
        "findCall",
        "decide",
        "recheckCall",
        "recheckLead",
        "confirmFresh",
        "callPayload",
    ]
    pos = [chain.index(f".to({n})") for n in order]
    assert pos == sorted(pos)
    # #282: Anruf zuerst markieren, dann Lead neu lesen, erst danach sperren.
    tail = chain[chain.index(".to(callPayload)") :]
    steps = [
        ".to(hasCall.onTrue(updateCall).onFalse(recheckAfterCall))",
        ".add(updateCall)",
        ".to(recheckAfterCall)",
        ".to(afterCall)",
        ".to(isReserved.onTrue(leadPayload).onFalse(alertPayload))",
        ".add(leadPayload)",
        ".to(updateLead)",
        ".to(refill)",
        ".add(alertPayload)",
        ".to(writeAlert)",
    ]
    idx = [tail.index(x) for x in steps]
    assert idx == sorted(idx)


def _confirm(src: str, leads: list[dict[str, Any]], calls: list[dict[str, Any]]) -> Any:
    decided = {"lead": {"id": LEAD, "Wählbar": False}, "call": {"id": "recCALL1"}}
    return run_node(
        extract_js(src, "Confirm still open"),
        nodes={
            "Check event": [{"room": ROOM}],
            "Decide": [decided],
            "Re-check lead": leads,
            "Re-check call": calls,
        },
    )


def test_confirm_writes_when_still_open(src: str) -> None:
    out = _confirm(src, [{"id": LEAD, "Reservierung": ROOM}], [{"id": "recCALL1", "Call-ID": ROOM}])
    assert out[0]["json"]["lead"]["id"] == LEAD


def test_confirm_skips_late_outcome(src: str) -> None:
    """Graphify PR #202: Ergebnis kam nach „Decide“ an – nicht als failed überschreiben."""
    late = [{"id": "recCALL1", "Call-ID": ROOM, "Ergebnis": "interested"}]
    assert _confirm(src, [{"id": LEAD, "Reservierung": ROOM}], late) == []


def test_confirm_skips_released_lead(src: str) -> None:
    assert _confirm(src, [{}], [{"id": "recCALL1", "Call-ID": ROOM}]) == []


def _after_call(src: str, leads: list[dict[str, Any]]) -> Any:
    decided = {"lead": {"id": LEAD, "Wählbar": False}, "call": {"id": "recCALL1"}}
    return run_node(
        extract_js(src, "Still reserved?"),
        nodes={
            "Check event": [{"room": ROOM}],
            "Decide": [decided],
            "Re-check lead after call": leads,
        },
    )


def test_after_call_locks_when_still_reserved(src: str) -> None:
    out = _after_call(src, [{"id": LEAD, "Reservierung": ROOM}])
    assert out == [{"json": {"still_reserved": True}}]


def test_after_call_outcome_in_window_does_not_lock_and_logs(src: str) -> None:
    """#282: Ergebnis kam zwischen Prüfung und „Mark call failed“ an (Reservierung weg)."""
    for leads in ([{}], [{"id": LEAD, "Reservierung": "call-TESTLEAD000001-other1"}]):
        out = _after_call(src, leads)
        data = out[0]["json"]
        assert data["still_reserved"] is False
        log = data["log"]
        assert log["Stufe"] == "warn"
        assert log["Lead-ID"] == LEAD
        assert log["Call-ID"] == ROOM
        assert "#282" in log["Meldung"]


def test_call_payload_without_call_record_continues(src: str) -> None:
    out = run_node(
        extract_js(src, "Call payload"), nodes={"Decide": [{"lead": {"id": LEAD}, "call": None}]}
    )
    assert out == [{"json": {"no_call": True}}]


def test_recheck_after_call_ignores_expiry_and_update_errors_continue(src: str) -> None:
    """Graphify #316: Ablauf ist kein spätes Ergebnis; Fehler beim Markieren stoppt nicht."""
    block = src[src.index("name: 'Re-check lead after call'") :][:600]
    assert "IS_AFTER" not in block and "{Reserviert bis})" in block
    mark = src[src.index("name: 'Mark call failed'") :][:400]
    assert "onError: 'continueRegularOutput'" in mark


def test_groups_as_read_from_n8n(src: str) -> None:
    # #334: Die drei Gruppen wurden am 2026-12-10 aus n8n gelesen (xuCd3R8o3PcI3Rjp, Version
    # f17c95fd…) und stehen seitdem auch im Quelltext. Der Test liest n8n nicht (Exporte gehören
    # nicht ins Repo); den Vergleich mit n8n macht scripts/compare_export.mjs.
    chain = "".join(src[src.index("export default") :].split())
    wired, *blocks = chain.split(".group(")
    names = [b.split("'")[1] for b in blocks]
    assert len(names) == len(set(names)), "Gruppenname doppelt"
    groups = {b.split("'")[1]: b.split("[")[1].split("]")[0].split(",") for b in blocks}
    assert groups == {
        "Echtheit": ["checkEvent", "hashBody", "verifyJwt", "checkSig"],
        "Prüfen": [
            "grace", "findLead", "findCall", "decide", "recheckCall", "recheckLead", "confirmFresh",
        ],
        "Freigeben": [
            "callPayload", "hasCall", "updateCall", "recheckAfterCall", "afterCall", "isReserved",
            "leadPayload", "updateLead", "refill", "alertPayload", "writeAlert",
        ],
        # #532, nur Quelltext: in n8n erst nach der nächsten Übernahme
        "Sperrwunsch": [
            "dncPending", "dncFindCall", "dncFindLeads", "dncDecide", "dncLeadPayload",
            "dncHasLead", "dncLockLead", "dncCallPayload", "dncHasCall", "dncUpdateCall",
            "dncLogPayload", "dncWriteLog",
        ],
    }  # fmt: skip
    # Jeder Node der Verdrahtung außer Webhook und Notiz steht in genau einer Gruppe:
    # Ein neuer Node ohne Gruppe lässt den Test fehlschlagen.
    members = [m for g in groups.values() for m in g]
    assert len(members) == len(set(members))
    wired_nodes = set(re.findall(r"\.(?:add|to|onTrue|onFalse)\((\w+)", wired))
    assert wired_nodes - {"hook", "note"} == set(members)
