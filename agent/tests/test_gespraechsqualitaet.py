"""#313: Kennzahlen zur Gesprächsqualität am Gesprächsende. Alle Daten fiktiv."""

from __future__ import annotations

import inspect
import json
from types import SimpleNamespace
from typing import Any

from livekit.agents.llm import ChatContext, ChatMessage, FunctionCallOutput
from n8n_code import extract_js, first_json, load_src, run_node

from stepsales_agent import main, session_tags
from stepsales_agent.call_quality import (
    build_quality_args,
    note_agent_state,
    note_user_state,
    report_call_quality,
)
from stepsales_agent.n8n_client import ToolRejected, ToolsUnavailable
from stepsales_agent.sales_agent import CallState
from stepsales_agent.session_tags import on_session_end, tag_session_start
from stepsales_agent.web_test import FakeToolsClient

QUALITY_FIELDS = [
    "LiveKit Session-ID",
    "Antwortzeit Median ms",
    "Antwortzeit Max ms",
    "Antwortzeit Messwerte",
    "Antworten Agentin",
    "Überlappungen",
    "Tool-Fehler",
    "Tool-Ausfälle",
]


def _report(items: list[Any], room_id: Any = "RM_QUALITYabc12") -> SimpleNamespace:
    return SimpleNamespace(room_id=room_id, chat_history=ChatContext(items=items))


def _assistant(latency: float | None = None, text: str = "Hallo") -> ChatMessage:
    metrics: dict[str, Any] = {}
    if latency is not None:
        metrics["e2e_latency"] = latency
    return ChatMessage(role="assistant", content=[text], metrics=metrics)  # type: ignore[arg-type]


def test_metrics_from_session_report_and_state() -> None:
    state = CallState(overlaps=2, tool_failures=3)
    report = _report(
        [
            ChatMessage(role="user", content=["TEST Person fragt nach dem Preis"]),
            _assistant(1.169, "TEST Angebot"),
            _assistant(0.970, "TEST Rückfrage"),
            _assistant(None, "TEST ohne Messwert"),
            FunctionCallOutput(
                call_id="c1", name="create_offer", output="TEST Fehler", is_error=True
            ),
            FunctionCallOutput(call_id="c2", name="qualify_lead", output="{}", is_error=False),
        ]
    )
    args = build_quality_args(report, state)
    assert args == {
        "response_ms_count": 2,
        "assistant_messages": 3,
        "overlaps": 2,
        "tool_errors": 1,
        "tool_failures": 3,
        "response_ms_median": 1070,
        "response_ms_max": 1169,
        "livekit_session_id": "RM_QUALITYabc12",
    }


def test_without_measurement_median_and_max_are_omitted_not_zero() -> None:
    args = build_quality_args(_report([_assistant(), _assistant()]), CallState())
    assert args["response_ms_count"] == 0
    assert args["assistant_messages"] == 2
    assert "response_ms_median" not in args and "response_ms_max" not in args


def test_only_valid_finite_numbers_count_as_latency() -> None:
    def msg(value: Any) -> SimpleNamespace:
        return SimpleNamespace(type="message", role="assistant", metrics={"e2e_latency": value})

    report = _report(
        [
            msg(0.5),
            msg(float("nan")),
            msg(float("inf")),
            msg(-1.0),
            msg(True),  # bool ist keine Zahl
            msg("1.2"),
            msg(None),
            SimpleNamespace(type="message", role="assistant", metrics={}),
        ]
    )
    args = build_quality_args(report, CallState())
    assert args["response_ms_count"] == 1
    assert args["response_ms_median"] == 500
    assert args["response_ms_max"] == 500


def test_session_id_must_look_like_livekit_room_id() -> None:
    for bad in (None, "", "TEST-Raum", "+4930123456789", "RM_", "RM_x y", "RM_" + "a" * 100):
        args = build_quality_args(_report([_assistant()], room_id=bad), CallState())
        assert "livekit_session_id" not in args, bad
    assert (
        build_quality_args(_report([], room_id="RM_abc-123_X"), CallState())["livekit_session_id"]
        == "RM_abc-123_X"
    )


def test_arguments_contain_no_message_content_or_person_data() -> None:
    report = _report(
        [
            ChatMessage(
                role="user", content=["TEST Person Herr Muster 0151 2345678 anna@example.invalid"]
            ),
            _assistant(0.8, "TEST Gesprächsinhalt geheim"),
            FunctionCallOutput(
                call_id="c1",
                name="send_followup",
                output="TEST Fehler an anna@example.invalid",
                is_error=True,
            ),
        ]
    )
    args = build_quality_args(report, CallState(tool_failures=1))
    text = json.dumps(args, ensure_ascii=False)
    for secret in ("TEST", "Herr Muster", "0151", "anna@example", "geheim", "Gesprächsinhalt"):
        assert secret not in text
    assert all(isinstance(k, str) for k in args)
    assert all(isinstance(v, (int, str)) for v in args.values())


def test_overlaps_count_only_when_person_starts_while_agent_speaks() -> None:
    state = CallState()
    note_agent_state(state, "speaking")
    note_user_state(state, "speaking", "listening")
    assert state.overlaps == 1
    note_user_state(state, "speaking", "speaking")  # kein neuer Beginn
    note_user_state(state, "listening", "speaking")
    assert state.overlaps == 1
    note_agent_state(state, "thinking")
    note_user_state(state, "speaking", "listening")  # Agentin spricht nicht mehr
    assert state.overlaps == 1
    note_agent_state(state, "speaking")
    note_user_state(state, "speaking", "away")
    assert state.overlaps == 2
    note_agent_state(state, "listening")


def test_main_hooks_count_overlaps_in_both_paths() -> None:
    for fn in (main._run_call, main._run_inbound):
        assert "_attach_events(session, state, technical, hangup, marker)" in inspect.getsource(fn)
    src = inspect.getsource(main._attach_events)
    assert "note_agent_state(state, ev.new_state)" in src
    assert "note_user_state(state, ev.new_state" in src


class FakeClient:
    def __init__(self, error: Exception | None = None) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.error = error

    async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((tool, args))
        if self.error:
            raise self.error
        return {"stored": True}


class FakeTagger:
    def __init__(self) -> None:
        self.tags: list[str] = []

    def add(self, tag: str, *, metadata: object = None) -> None:
        self.tags.append(tag)


def _ctx(job_id: str = "AJ_QUALITY1", *, report_error: bool = False) -> SimpleNamespace:
    def make_session_report() -> SimpleNamespace:
        if report_error:
            raise RuntimeError("Recorder läuft noch")
        return _report([_assistant(0.75), _assistant(1.25)])

    return SimpleNamespace(
        job=SimpleNamespace(id=job_id), tagger=FakeTagger(), make_session_report=make_session_report
    )


async def test_on_session_end_sends_quality_after_tags_and_clears_state() -> None:
    from conftest import ROOM, make_metadata, make_settings

    from stepsales_agent.call_context import parse_metadata

    session_tags._STATES.clear()
    call = parse_metadata(make_metadata(), room_name=ROOM)
    state = CallState(overlaps=1, tool_failures=2)
    client = FakeClient()
    ctx = _ctx()
    tag_session_start(ctx, make_settings(), call, state, client=client)
    state.outcome_logged = True
    state.outcome = "no_interest"
    await on_session_end(ctx)
    assert [t for t in ctx.tagger.tags if t.startswith("outcome:")] == ["outcome:no_interest"]
    [(tool, args)] = client.sent
    assert tool == "report_call_quality"
    assert args["response_ms_count"] == 2
    assert args["response_ms_median"] == 1000 and args["response_ms_max"] == 1250
    assert args["assistant_messages"] == 2 and args["overlaps"] == 1 and args["tool_failures"] == 2
    assert args["livekit_session_id"] == "RM_QUALITYabc12"
    assert session_tags._STATES == {}
    # zweiter Aufruf sendet nicht noch einmal
    await on_session_end(ctx)
    assert len(client.sent) == 1


async def test_quality_errors_never_break_the_end_of_the_call() -> None:
    from conftest import ROOM, make_metadata, make_settings

    from stepsales_agent.call_context import parse_metadata

    session_tags._STATES.clear()
    call = parse_metadata(make_metadata(), room_name=ROOM)
    for client in (
        FakeClient(ToolsUnavailable("n8n weg")),
        FakeClient(ToolRejected("bad_request", "kaputt")),
    ):
        ctx = _ctx()
        tag_session_start(ctx, make_settings(), call, CallState(), client=client)
        await on_session_end(ctx)  # darf nicht werfen
        assert any(t.startswith("outcome:") for t in ctx.tagger.tags)
    # Session-Bericht nicht verfügbar: Tags laufen weiter, kein Versand.
    client = FakeClient()
    ctx = _ctx(report_error=True)
    tag_session_start(ctx, make_settings(), call, CallState(), client=client)
    await on_session_end(ctx)
    assert client.sent == [] and any(t.startswith("outcome:") for t in ctx.tagger.tags)
    # ohne Client: nur Tags, kein Fehler
    ctx = SimpleNamespace(job=SimpleNamespace(id="AJ_OHNE"), tagger=FakeTagger())
    tag_session_start(ctx, make_settings(), call, CallState())
    await on_session_end(ctx)
    await report_call_quality(SimpleNamespace(), CallState(), None)


async def test_fake_tools_client_accepts_report_call_quality() -> None:
    client = FakeToolsClient(call_id="call-TEST")
    data = await client.call(
        "report_call_quality", {"response_ms_count": 0, "assistant_messages": 0}
    )
    assert data["stored"] is True
    assert client.calls == [
        ("report_call_quality", {"response_ms_count": 0, "assistant_messages": 0})
    ]
    assert client.accepted == client.calls


# ---------- n8n ----------


def _src() -> str:
    return load_src("agent-tools.ts")


def _validate(src: str, **overrides: Any) -> dict[str, Any]:
    body = {
        "tool": "report_call_quality",
        "call_id": "call-TEST-0001",
        "lead_id": "",
        "agent": "stepsales-inbound",
        "seq": 5,
        "args": {
            "livekit_session_id": "RM_QUALITYabc12",
            "response_ms_median": 1070,
            "response_ms_max": 1169,
            "response_ms_count": 2,
            "assistant_messages": 3,
            "overlaps": 1,
            "tool_errors": 0,
            "tool_failures": 0,
        },
        **overrides,
    }
    headers = {"idempotency-key": f"{body['call_id']}:{body['tool']}:{body['seq']}"}
    return first_json(
        run_node(extract_js(src, "Validate request"), input_json={"headers": headers, "body": body})
    )


def _quality_nodes(src: str, args: dict[str, Any], calls: list[dict[str, Any]]) -> dict[str, Any]:
    req = _validate(src, args=args)
    assert req["valid"] is True
    nodes = {
        "Validate request": [req],
        "Quality: find call": calls,
    }
    prep = first_json(run_node(extract_js(src, "Quality: prepare"), nodes=nodes))
    return first_json(
        run_node(extract_js(src, "Quality: payload"), nodes={**nodes, "Quality: prepare": [prep]})
    )


def test_validation_accepts_quality_report_without_a_lead_and_rejects_bad_envelopes() -> None:
    src = _src()
    assert _validate(src)["valid"] is True
    assert _validate(src, lead_id="recTESTLEAD000001")["valid"] is True
    assert _validate(src, lead_id="falsch")["valid"] is False
    assert _validate(src, agent="stepsales-inbound")["valid"] is True


def test_quality_prepare_maps_fields_and_validates_args() -> None:
    src = _src()
    args = _validate(src)["args"]
    nodes = {"Validate request": [_validate(src)]}
    prep = first_json(run_node(extract_js(src, "Quality: prepare"), nodes=nodes))
    assert prep["_valid"] is True and prep["call_id"] == "call-TEST-0001"
    assert prep["fields"] == {
        "LiveKit Session-ID": "RM_QUALITYabc12",
        "Antwortzeit Median ms": 1070,
        "Antwortzeit Max ms": 1169,
        "Antwortzeit Messwerte": 2,
        "Antworten Agentin": 3,
        "Überlappungen": 1,
        "Tool-Fehler": 0,
        "Tool-Ausfälle": 0,
    }
    # Ohne Messwert bleiben Median und Max leer (null), nicht 0.
    no_ms = {k: v for k, v in args.items() if k not in ("response_ms_median", "response_ms_max")}
    no_ms["response_ms_count"] = 0
    prep = first_json(
        run_node(
            extract_js(src, "Quality: prepare"),
            nodes={"Validate request": [_validate(src, args=no_ms)]},
        )
    )
    assert prep["_valid"] is True
    assert prep["fields"]["Antwortzeit Median ms"] is None
    assert prep["fields"]["Antwortzeit Max ms"] is None
    assert "LiveKit Session-ID" in prep["fields"]

    bad_cases = [
        {**args, "response_ms_count": -1},
        {**args, "assistant_messages": 1.5},
        {**args, "overlaps": True},
        {**args, "tool_errors": "1"},
        {k: v for k, v in args.items() if k != "tool_failures"},
        {**args, "response_ms_median": None},
        {**args, "response_ms_count": 0},
        {**no_ms, "response_ms_max": 100},
        {**args, "livekit_session_id": "TEST-Raum"},
        {**args, "livekit_session_id": "+4930123456789"},
    ]
    for bad in bad_cases:
        out = first_json(
            run_node(
                extract_js(src, "Quality: prepare"),
                nodes={"Validate request": [_validate(src, args=bad)]},
            )
        )
        assert out["_valid"] is False, bad
        assert out["_response"]["error"]["code"] == "bad_request"


def test_quality_payload_updates_found_call_and_skips_missing_call() -> None:
    src = _src()
    args = _validate(src)["args"]
    req = _validate(src)
    prep = first_json(
        run_node(extract_js(src, "Quality: prepare"), nodes={"Validate request": [req]})
    )
    found = _quality_nodes(src, args, [{"id": "recCALL0000000001", "Call-ID": "call-TEST-0001"}])
    assert found["id"] == "recCALL0000000001"
    assert found["Antwortzeit Median ms"] == 1070
    assert "_match" not in found
    missing = _quality_nodes(src, args, [])
    assert missing == {"_skip": True}
    # #523: Dieselbe Anruf↔Lead-Prüfung wie „Check call lead“ gilt auch für report_call_quality.
    # Eine fremde, nicht-leere lead_id wird mit call_lead_mismatch abgelehnt. Ohne lead_id
    # (unbekannter Anrufer) bleiben die Kennzahlen am Anruf erhalten, auch bei zugeordnetem Lead.
    assert extract_js(src, "Check quality call lead") == extract_js(src, "Check call lead")
    check = extract_js(src, "Check quality call lead")
    for lead_id, owner, mismatch in (
        ("recTESTLEAD000001", ["recTESTLEAD000001"], False),
        ("recTESTLEAD000002", ["recTESTLEAD000001"], True),
        ("", ["recTESTLEAD000001"], False),
        ("", [], False),  # unbekannter Anrufer
    ):
        nodes = {
            "Validate request": [_validate(src, lead_id=lead_id)],
            "Quality: find call": [{"id": "recCALL0000000001", "Lead": owner}],
        }
        result = first_json(run_node(check, nodes=nodes))
        assert result["_match"] is (not mismatch)
        if mismatch:
            assert result["_response"] == {
                "ok": False,
                "error": {
                    "code": "call_lead_mismatch",
                    "message": "Anruf gehört zu einem anderen Lead",
                },
            }
            assert "id" not in result and "Antwortzeit Median ms" not in result
        else:
            assert result == {"_match": True}
    # payload braucht nur das Ergebnis des prepare-Nodes, der Test oben nutzt ihn direkt
    assert prep["_valid"] is True
    # Der interne Schalter _match darf nicht als Airtable-Feld mitgeschickt werden.
    update = src[src.index("name: 'Quality: update call'") :][:700]
    assert "ignoreFields: '_match'" in update


def test_quality_branch_sits_before_config_and_never_stops_dialing() -> None:
    src = _src()
    flow = src.split("export default workflow(", 1)[1]
    assert ".onFalse(isQualityReport" in flow
    assert ".onTrue(qualityPrepare.to(qualityValid" in flow
    assert ".onTrue(qualityFindCall.to(qualityCheckCallLead.to(qualityLeadOk" in flow
    assert ".onTrue(qualityPayload.to(qualityFound" in flow
    assert ".onTrue(qualityUpdate.to(respondQuality))" in flow
    assert ".onFalse(respondQualityMissing)" in flow
    assert ".onFalse(respondQualityMismatch)" in flow
    assert flow.index("isQualityReport") < flow.index("loadConfig.to(getLead")
    find = src[src.index("name: 'Quality: find call'") :][:500]
    update = src[src.index("name: 'Quality: update call'") :][:600]
    assert (
        "onError: 'continueRegularOutput'" in find and "onError: 'continueRegularOutput'" in update
    )
    # Der Schreibweg nutzt die Call-ID-Suche und den ID-Abgleich, nicht eine neue Tabelle.
    assert "table: T_ANRUFE" in update and "columns: ID_MATCH" in update
    assert "stored: !$json.error && !!$json.id" in src


def test_quality_fields_exist_in_schema_json_and_md() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    data = json.loads((root / "airtable" / "schema.json").read_text(encoding="utf-8"))
    anrufe = next(t for t in data["tables"] if t["name"] == "Anrufe")
    by_name = {f["name"]: f for f in anrufe["fields"]}
    for name in QUALITY_FIELDS:
        assert name in by_name, name
        assert "VORSCHLAG" not in by_name[name]["id"], name
    md = (root / "airtable" / "schema.md").read_text(encoding="utf-8")
    for name in QUALITY_FIELDS:
        assert f"`{name}`" in md, name


# ---------- Tagesbericht ----------


def _tagesbericht_src() -> str:
    return load_src("tagesbericht.ts")


def test_tagesbericht_reports_quality_per_role_and_campaign() -> None:
    from test_n8n_tagesbericht import K1, TODAY, _camp_report

    src = _tagesbericht_src()
    calls = [
        {
            "id": "c1",
            "Typ": "erstgespraech",
            "Agent": "stepsales-gptlive",
            "Kampagne": [K1],
            "Dauer Sek": 100,
            "Ergebnis": "offer_promised",
            "Antwortzeit Median ms": 1000,
            "Antwortzeit Max ms": 1800,
            "Antwortzeit Messwerte": 3,
            "Antworten Agentin": 4,
            "Überlappungen": 1,
            "Tool-Fehler": 0,
            "Tool-Ausfälle": 0,
        },
        {
            "id": "c2",
            "Typ": "erstgespraech",
            "Agent": "stepsales-gptlive",
            "Kampagne": [K1],
            "Dauer Sek": 80,
            "Ergebnis": "no_interest",
            "Antwortzeit Median ms": 1400,
            "Antwortzeit Max ms": 2000,
            "Antwortzeit Messwerte": 2,
            "Antworten Agentin": 3,
            "Überlappungen": 2,
            "Tool-Fehler": 1,
            "Tool-Ausfälle": 1,
        },
        {
            "id": "c3",
            "Typ": "inbound",
            "Agent": "stepsales-inbound",
            "Dauer Sek": 60,
            "Ergebnis": "callback_agreed",
            "Antwortzeit Messwerte": 0,
            "Antworten Agentin": 2,
            "Überlappungen": 0,
            "Tool-Fehler": 0,
            "Tool-Ausfälle": 0,
        },
        {
            "id": "c4",
            "Typ": "erstgespraech",
            "Kampagne": [K1],
            "Dauer Sek": 20,
            "Ergebnis": "closed",
        },
    ]
    text = _camp_report(src, Find_calls=calls, Find_call_quality=calls, now=TODAY)["text"]
    assert "Gesprächsqualität (Anrufe mit Kennzahlen, 09.12.2026):" in text
    # Median aus den Anruf-Medianen: (1000 + 1400) / 2 = 1200, Max = 2000, Summen über beide Anrufe.
    assert (
        "• Ausgehend · TEST Kampagne Eins: Antwortzeit Median 1200 ms · Max 2000 ms · "
        "5 Messwerte · 7 Antworten · 3 Überlappungen · 1 Tool-Fehler · 1 Tool-Ausfälle (2 Anrufe)"
    ) in text
    # Inbound ohne Messwert: „–“ statt 0 ms, ohne Kampagne.
    assert (
        "• Eingehend · ohne Kampagne: Antwortzeit Median – · Max – · 0 Messwerte · 2 Antworten · "
        "0 Überlappungen · 0 Tool-Fehler · 0 Tool-Ausfälle (1 Anrufe)"
    ) in text
    # Lesefehler: Der Bericht kommt trotzdem und sagt, dass die Kennzahlen fehlen.
    broken = _camp_report(src, Find_calls=calls, Find_call_quality=[{"error": "x"}], now=TODAY)
    assert "Gesprächsqualität: Kennzahlen nicht lesbar." in broken["text"]
    # Alter Anruf ohne Kennzahlen wird nicht mitgezählt.
    assert "(3 Anrufe)" not in text


def test_tagesbericht_and_agent_tools_read_and_write_the_quality_fields() -> None:
    src = _tagesbericht_src()
    tools = _src()
    for field in QUALITY_FIELDS[1:]:
        assert f"'{field}'" in src, field
        assert field in tools, field
    # Eigene, tolerante Abfrage: Fehlende Felder halten den Bericht nicht auf.
    calls = src[src.index("name: 'Find calls'") : src.index("const findOffers")]
    assert "Antwortzeit" not in calls
    assert "onError: 'continueRegularOutput'" in src[src.index("name: 'Find call quality'") :][:200]
    assert "'Antwortzeit Median ms', 'Antwortzeit Max ms'" in src
    assert "'Tool-Fehler', 'Tool-Ausfälle'" in src
