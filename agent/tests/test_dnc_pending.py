"""#532: Ein gescheitertes Hochstufen auf ``dnc_requested`` bleibt nicht unbemerkt.

Weg: Agent legt ``dnc_pending`` in den Raum-Metadaten ab → LiveKit schickt den Raum in
``room_finished`` mit → „LiveKit-Ereignisse“ trägt die Sperre nach und schreibt ins Fehler-Log →
Alert meldet den Eintrag. Alle Daten fiktiv, kein Netz.
"""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import make_metadata, make_settings
from n8n_code import extract_js, load_src, run_node
from test_main_lifecycle import FakeCtx, FakeSession, Recorder, fakes  # noqa: F401 - Fixture

from stepsales_agent import dnc_marker, main
from stepsales_agent.dnc_marker import DncMarker
from stepsales_agent.n8n_client import ToolsUnavailable

LEAD = "recTESTLEAD000001"
ROOM = "call-TESTLEAD000001-mabc12xyz"
CALL = {
    "id": "recCALL0000000001",
    "Call-ID": ROOM,
    "Ergebnis": "callback_agreed",
    "Zusammenfassung": "Rückruf Donnerstag",
    "Lead": [LEAD],
}
DETECTED = {"dnc_detected": "true"}


class RoomApi:
    def __init__(self, error: Exception | None = None, hang: bool = False) -> None:
        self.updates: list[tuple[str, dict[str, Any]]] = []
        self.error = error
        self.hang = hang

    async def update_room_metadata(self, req: Any) -> None:
        if self.hang:
            await asyncio.sleep(60)
        if self.error:
            raise self.error
        self.updates.append((req.room, json.loads(req.metadata)))


def _ctx(room_api: RoomApi, name: str = ROOM) -> Any:
    return SimpleNamespace(room=SimpleNamespace(name=name), api=SimpleNamespace(room=room_api))


# ---------- Agent: Merkmal ----------


async def test_marker_is_written_once_and_follows_a_changed_lead() -> None:
    room_api = RoomApi()
    client = SimpleNamespace(lead_id="")
    marker = DncMarker(_ctx(room_api, "inbound-raum"), client, call_id="inbound-abc")
    marker.schedule({})
    assert marker._task is None  # noqa: SLF001 - ohne Sperrwunsch kein Merkmal
    await marker.ensure({})
    assert room_api.updates == []

    marker.schedule(DETECTED)
    marker.schedule(DETECTED)
    await marker.ensure(DETECTED)
    first = {"dnc_pending": {"call_id": "inbound-abc", "lead_id": ""}}
    assert room_api.updates == [("inbound-raum", first)]

    client.lead_id = LEAD  # Zuordnung erst nach dem Sperrwunsch
    await marker.ensure(DETECTED)
    assert room_api.updates[1][1]["dnc_pending"]["lead_id"] == LEAD


@pytest.mark.parametrize("room_api", [RoomApi(error=RuntimeError("weg")), RoomApi(hang=True)])
async def test_marker_failure_never_raises(
    monkeypatch: pytest.MonkeyPatch, room_api: RoomApi
) -> None:
    monkeypatch.setattr(dnc_marker, "MARK_TIMEOUT_S", 0.01)
    marker = DncMarker(_ctx(room_api), SimpleNamespace(lead_id=LEAD), call_id=ROOM)
    await marker.ensure(DETECTED)
    # gescheitert heißt: beim nächsten Mal noch einmal versuchen
    room_api.error, room_api.hang = None, False
    await marker.ensure(DETECTED)
    assert len(room_api.updates) == 1


async def test_next_utterance_retries_and_picks_up_a_new_lead() -> None:
    """Graphify PR #607: nicht erst beim Beenden nachholen."""
    room_api = RoomApi(error=RuntimeError("weg"))
    client = SimpleNamespace(lead_id="")
    marker = DncMarker(_ctx(room_api, "inbound-raum"), client, call_id="inbound-abc")

    async def utterance() -> None:
        marker.schedule(DETECTED)
        assert marker._task is not None  # noqa: SLF001
        await marker._task  # noqa: SLF001

    await utterance()
    assert room_api.updates == []
    room_api.error = None
    await utterance()
    client.lead_id = LEAD
    await utterance()
    await utterance()  # unverändert: kein weiterer Aufruf
    assert [m["dnc_pending"]["lead_id"] for _, m in room_api.updates] == ["", LEAD]


async def test_hanging_background_write_delays_hangup_by_one_deadline_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dnc_marker, "MARK_TIMEOUT_S", 1.0)
    marker = DncMarker(_ctx(RoomApi(hang=True)), SimpleNamespace(lead_id=LEAD), call_id=ROOM)
    marker.schedule(DETECTED)
    await asyncio.sleep(0.1)
    loop = asyncio.get_running_loop()
    start = loop.time()
    await marker.ensure(DETECTED)
    # eine Frist: 1,0 s; getrennte Fristen für Warten und Schreiben ergäben 0,9 + 1,0 = 1,9 s
    assert loop.time() - start < 1.6


@pytest.mark.parametrize(
    ("existing", "kept"),
    [('{"andere": 1}', {"andere": 1}), ("kein json", {}), ("[1]", {}), ("", {}), (None, {})],
)
async def test_marker_keeps_other_room_metadata(existing: Any, kept: dict[str, Any]) -> None:
    room_api = RoomApi()
    ctx = _ctx(room_api)
    ctx.room.metadata = existing
    await DncMarker(ctx, SimpleNamespace(lead_id=LEAD), call_id=ROOM).ensure(DETECTED)
    mark = {"dnc_pending": {"call_id": ROOM, "lead_id": LEAD}}
    assert room_api.updates == [(ROOM, kept | mark)]


async def test_marker_is_off_in_web_test() -> None:
    room_api = RoomApi()
    marker = DncMarker(_ctx(room_api), SimpleNamespace(lead_id=LEAD), call_id=ROOM, enabled=False)
    marker.schedule(DETECTED)
    await marker.ensure(DETECTED)
    assert room_api.updates == []


async def _call_with_failed_upgrade(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Rückruf gespeichert, dann Sperrwunsch, dann fällt n8n aus. Gibt die Raum-Metadaten zurück."""
    handlers: dict[str, Any] = {}

    def on(_self: Any, event: str) -> Any:
        return lambda fn: handlers.setdefault(event, fn)

    async def down(self: Any, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((tool, args))
        raise ToolsUnavailable("n8n nicht erreichbar")

    monkeypatch.setattr(FakeSession, "on", on)
    monkeypatch.setattr(Recorder, "call", down)
    ctx = FakeCtx(make_metadata(lead_id=LEAD, call_id=ROOM))
    ctx.room.name = ROOM
    room_api = RoomApi()
    ctx.api.room = room_api
    await main._run_call(ctx, make_settings())  # type: ignore[arg-type]
    state = FakeSession.instances[0].kwargs["userdata"]
    state.outcome_logged, state.outcome = True, "callback_agreed"
    item = SimpleNamespace(role="user", text_content="Rufen Sie mich nie wieder an.")
    handlers["conversation_item_added"](SimpleNamespace(item=item))
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    # schon im Gespräch abgelegt, nicht erst beim Beenden
    assert len(room_api.updates) == 1

    await ctx.finish()
    [(_, client)] = Recorder.created
    # dazu die Meldung ans Fehler-Log (#697), weil das Hochstufen gescheitert ist
    assert [(tool, a.get("outcome")) for tool, a in client.sent] == [
        ("log_call_outcome", "dnc_requested"),
        ("report_error", None),
    ]
    assert state.outcome == "callback_agreed", "Hochstufen ist gescheitert"
    assert ctx.deleted == 1
    [(room, metadata)] = room_api.updates
    assert room == ROOM
    return metadata


# ---------- n8n: LiveKit-Ereignisse ----------


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("livekit-ereignisse.ts")


def _check(src: str, room: str, metadata: Any) -> list[dict[str, Any]]:
    raw = metadata if isinstance(metadata, str) else json.dumps(metadata)
    body = {"event": "room_finished", "room": {"name": room, "metadata": raw}}
    out = run_node(
        extract_js(src, "Check event"),
        nodes={"LiveKit webhook": [{"headers": {"authorization": "eyJ.a.b"}}]},
        input_json={"body_sha256": "abc="},
        binary={"data": json.dumps(body)},
    )
    return [i["json"] for i in out]


def _decide(
    src: str,
    leads: list[dict[str, Any]],
    call: dict[str, Any] | None,
    dnc: dict[str, str] | None = None,
) -> dict[str, Any] | None:
    out = run_node(
        extract_js(src, "DNC: decide"),
        nodes={
            "Check event": [{"room": ROOM, "dnc": dnc or {"call_id": ROOM, "lead_id": LEAD}}],
            "DNC: find call": [call or {}],
            "DNC: find leads": leads or [{}],
        },
    )
    return out[0]["json"] if out else None


async def test_failed_upgrade_locks_the_lead_and_reaches_the_alert(
    monkeypatch: pytest.MonkeyPatch, src: str
) -> None:
    """Akzeptanz #532: Hochstufen scheitert, der Fall taucht danach im Alert auf."""
    metadata = await _call_with_failed_upgrade(monkeypatch)
    [event] = _check(src, ROOM, metadata)
    assert event["dnc"] == {"call_id": ROOM, "lead_id": LEAD}

    out = _decide(src, [{"id": LEAD, "Status": "reached"}], CALL, event["dnc"])
    assert out is not None
    [lead] = out["leads"]
    assert lead["id"] == LEAD and lead["DNC"] is True and lead["Wählbar"] is False
    assert lead["Status"] == "dnc"
    assert lead["Rückruf am"] is None and lead["Nächster Versuch"] is None
    assert out["call"]["Ergebnis"] == "dnc_requested"
    assert out["call"]["Zusammenfassung"].startswith(
        "Rückruf Donnerstag\nSperrwunsch nach Ergebnis"
    )

    alert = run_node(
        extract_js(load_src("alert.ts"), "Collect alerts"),
        nodes={
            "Load config": [{}],
            "Find recent log": [{"id": "recLOG00000000001", **out["log"]}],
            "Find failed mails": [{}],
            "Find calls without result": [{}],
        },
    )[0]["json"]
    assert alert["send"] is True
    assert f"Sperrwunsch nachgetragen · {ROOM}" in alert["text"]


def test_without_marker_the_event_stays_as_before(src: str) -> None:
    for metadata in ("", "kein json", "null", {"anderes": 1}, {"dnc_pending": None}):
        assert _check(src, ROOM, metadata) == [
            {"room": ROOM, "token": "eyJ.a.b", "body_sha256": "abc="}
        ]
        assert _check(src, "stepsales-inbound-raum", metadata) == []


def test_marker_in_a_call_room_works_without_usable_ids(src: str) -> None:
    for mark in (True, {}, {"call_id": "x' OR 1=1", "lead_id": "rec') OR 1=1"}):
        [event] = _check(src, ROOM, {"dnc_pending": mark})
        assert event["dnc"] == {"call_id": ROOM, "lead_id": LEAD}


def test_inbound_room_uses_the_marker_and_hides_the_room_name(src: str) -> None:
    room = "stepsales-inbound-_+4900000000000_abc"  # fiktiv; der Name trägt die Rufnummer
    mark = {"call_id": "stepsales-inbound-abc-0123456789ab", "lead_id": LEAD}
    [event] = _check(src, room, {"dnc_pending": mark})
    assert event["dnc"] == mark and event["room"] == ""
    assert "4900000000000" not in json.dumps(event)
    bad = {"call_id": "x' OR 1=1", "lead_id": LEAD}
    assert _check(src, room, {"dnc_pending": bad}) == []
    [event] = _check(src, room, {"dnc_pending": {**mark, "lead_id": "rec') OR 1=1"}})
    assert event["dnc"]["lead_id"] == ""


def test_nothing_to_do_when_the_outcome_arrived(src: str) -> None:
    done = {**CALL, "Ergebnis": "dnc_requested"}
    assert _decide(src, [{"id": LEAD, "DNC": True, "Status": "dnc"}], done) is None


def test_half_written_outcome_is_repaired(src: str) -> None:
    # Ergebnis steht am Anruf, das Lead-Update war gescheitert
    out = _decide(src, [{"id": LEAD}], {**CALL, "Ergebnis": "dnc_requested"})
    assert out is not None and out["leads"][0]["DNC"] is True and out["call"] is None
    # Lead ist gesperrt, am Anruf steht noch das alte Ergebnis
    out = _decide(src, [{"id": LEAD, "DNC": True, "Status": "dnc"}], CALL)
    assert out is not None and out["call"]["Ergebnis"] == "dnc_requested"
    assert out["leads"][0]["DNC"] is True


def test_call_without_result_becomes_dnc_not_failed(src: str) -> None:
    out = _decide(src, [{"id": LEAD}], {"id": "recCALL0000000001", "Call-ID": ROOM, "Lead": [LEAD]})
    assert out is not None
    assert out["call"]["Ergebnis"] == "dnc_requested"
    assert out["leads"][0]["Reserviert bis"] is None


def test_paid_customer_keeps_status_but_is_locked(src: str) -> None:
    out = _decide(src, [{"id": LEAD, "Status": "paid"}], CALL)
    assert out is not None
    assert out["leads"][0]["DNC"] is True and "Status" not in out["leads"][0]


def test_mismatching_leads_are_both_locked(src: str) -> None:
    out = _decide(src, [{"id": LEAD}, {"id": "recOTHERLEAD00001", "DNC": True}], CALL)
    assert out is not None
    assert [u["id"] for u in out["leads"]] == [LEAD, "recOTHERLEAD00001"]
    assert "beide gesperrt" in out["log"]["Meldung"]


def test_no_lead_is_reported_for_manual_locking(src: str) -> None:
    dnc = {"call_id": "stepsales-inbound-abc", "lead_id": ""}
    out = _decide(src, [], None, dnc)
    assert out is not None
    assert out["leads"] == [] and out["call"] is None
    assert out["log"]["Stufe"] == "error"
    assert out["log"]["Kurztext"] == "Sperrwunsch ohne Lead · stepsales-inbound-abc"


def test_old_event_does_not_restore_a_cleared_dnc(src: str) -> None:
    old = {**CALL, "Ergebnis": "dnc_requested", "Ende": "2026-11-24T10:00:00Z"}
    assert _decide(src, [{"id": LEAD, "DNC": False}], old) is None


def test_long_summary_keeps_the_note(src: str) -> None:
    out = _decide(src, [{"id": LEAD}], {**CALL, "Zusammenfassung": "x" * 2000})
    assert out is not None
    summary = out["call"]["Zusammenfassung"]
    assert len(summary) <= 2000 and "Sperrwunsch nach Ergebnis callback_agreed" in summary


def test_payload_nodes_keep_the_chain_running(src: str) -> None:
    def run(name: str, decided: dict[str, Any]) -> list[Any]:
        out = run_node(extract_js(src, name), nodes={"DNC: decide": [decided]})
        return [i["json"] for i in out]

    empty = {"leads": [], "call": None, "log": {"Kurztext": "x"}}
    assert run("DNC: lead payload", empty) == [{"no_lead": True}]
    assert run("DNC: lead payload", {**empty, "leads": [{"id": "a"}, {"id": "b"}]}) == [
        {"id": "a"},
        {"id": "b"},
    ]
    assert run("DNC: call payload", empty) == [{"no_call": True}]
    assert run("DNC: log payload", empty) == [{"Kurztext": "x"}]


def test_wiring_locks_first_then_logs(src: str) -> None:
    chain = src[src.index("export default") :]
    steps = [
        ".to(dncPending.onTrue(dncFindCall).onFalse(findLead))",
        ".to(dncFindLeads)",
        ".to(dncDecide)",
        ".to(dncHasLead.onTrue(dncLockLead).onFalse(dncCallPayload))",
        ".to(dncHasCall.onTrue(dncUpdateCall).onFalse(dncLogPayload))",
        ".to(dncWriteLog)\n  .to(refill)",
    ]
    pos = [chain.index(s) for s in steps]
    assert pos == sorted(pos)
    lock = src[src.index("name: 'DNC: lock lead'") :][:500]
    assert "onError" not in lock  # Fehler → Fehler-Stopp
    call = src[src.index("name: 'DNC: store call result'") :][:400]
    assert "onError: 'continueRegularOutput'" in call
