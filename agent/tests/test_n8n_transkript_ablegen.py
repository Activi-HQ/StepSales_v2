"""Tests der Code-Nodes aus „StepSales – Transkript ablegen“ (transkript-ablegen.ts, #483)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import extract_js, first_json, load_src, run_node

ROOT = Path(__file__).resolve().parents[2]
CALL_ID = "call-TEST-0001"
ITEMS = [
    {"role": "agent", "text": " TEST Guten Tag. ", "at": "2026-12-01T08:30:02.000Z"},
    {"role": "user", "text": "TEST Antwort", "at": None, "extra": "fällt weg"},
    {"role": "tool", "text": "send_followup", "at": "gestern"},
]


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("transkript-ablegen.ts")


def body(**over: Any) -> dict[str, Any]:
    args = {
        "version": 1,
        "started_at": "2026-12-01T08:30:00.000Z",
        "ended_at": "2026-12-01T08:33:04.000Z",
        "test": True,
        "items": ITEMS,
    }
    args.update(over.pop("args", {}))
    base = {
        "tool": "store_transcript",
        "call_id": CALL_ID,
        "agent": "stepsales-gptlive",
        "args": args,
    }
    base.update(over)
    return base


def validate(src: str, payload: dict[str, Any]) -> dict[str, Any]:
    return first_json(
        run_node(extract_js(src, "Validate transcript"), input_json={"body": payload})
    )


def build(
    src: str, valid: dict[str, Any], row: dict[str, Any] | list[dict[str, Any]]
) -> dict[str, Any]:
    """``row``: was „Find call“ liefert. Eine Zeile, mehrere (gleiche Call-ID) oder ``{}`` (kein
    Treffer, alwaysOutputData). Der erste Node der Liste ist der Eingang des Code-Nodes."""
    rows = row if isinstance(row, list) else [row]
    return first_json(
        run_node(
            extract_js(src, "Build file"),
            nodes={"Find call": rows, "Validate transcript": [valid]},
        )
    )


def test_valid_request_keeps_only_contract_fields(src: str) -> None:
    out = validate(src, body())
    assert out["valid"] is True
    assert out["call_id"] == CALL_ID and out["agent"] == "stepsales-gptlive"
    # Zeiten bleiben erhalten (Graphify, PR #485: die Prüfung der ISO-Zeit greift wirklich)
    assert out["started_at"] == "2026-12-01T08:30:00.000Z"
    assert out["ended_at"] == "2026-12-01T08:33:04.000Z"
    assert out["items"] == [
        {"role": "agent", "text": "TEST Guten Tag.", "at": "2026-12-01T08:30:02.000Z"},
        {"role": "user", "text": "TEST Antwort", "at": None},
        {"role": "tool", "text": "send_followup", "at": None},
    ]


@pytest.mark.parametrize(
    "payload",
    [
        body(tool="log_call_outcome"),
        body(call_id=""),
        body(call_id="../geheim"),
        body(call_id="call/1"),
        body(call_id="x' OR 1=1 OR '"),
        body(call_id=12345),
        body(args={"version": 2}),
        body(args={"items": []}),
        body(args={"items": "text"}),
        body(args={"items": [{"role": "system", "text": "TEST Anweisung"}]}),
        body(args={"items": [{"role": "user", "text": 5}]}),
        body(args={"items": [{"role": "user", "text": "x" * 4001}]}),
        body(args={"items": [{"role": "user", "text": "   "}]}),
        body(args={"items": [{"role": "user", "text": "x"}] * 1001}),
        # Werkzeug mit Argumenten: dort stünden Telefonnummer und E-Mail
        body(
            args={
                "items": [
                    {"role": "tool", "text": 'send_followup {"email": "kontakt@example.com"}'}
                ]
            }
        ),
    ],
)
def test_invalid_requests_are_rejected(src: str, payload: dict[str, Any]) -> None:
    out = validate(src, payload)
    assert out["valid"] is False
    assert out["response"]["ok"] is False and out["response"]["error"]["code"] == "bad_request"


def test_text_limit_counts_characters_like_the_agent(src: str) -> None:
    """Graphify, PR #485: 4000 Emoji sind in Python 4000 Zeichen, in JavaScript 8000 Einheiten."""
    ok = validate(src, body(args={"items": [{"role": "user", "text": "😀" * 4000}]}))
    assert ok["valid"] is True and len(ok["items"][0]["text"]) == 4000
    assert (
        validate(src, body(args={"items": [{"role": "user", "text": "😀" * 4001}]}))["valid"]
        is False
    )


@pytest.mark.parametrize(
    ("value", "kept"),
    [
        ("2026-12-01T08:30:02Z", True),
        ("2026-12-01T08:30:02.123456Z", True),
        ("2026-12-01T08:30:02.000+01:00", False),
        ("2026-12-01 08:30:02Z", False),
        ("2026-13-45T99:99:99Z", False),
        ("\\d{4}", False),
        (1796113802, False),
    ],
)
def test_times_are_kept_only_in_iso_utc(src: str, value: Any, kept: bool) -> None:
    out = validate(src, body(args={"items": [{"role": "user", "text": "TEST", "at": value}]}))
    assert out["items"][0]["at"] == (value if kept else None)


def test_file_follows_the_contract(src: str) -> None:
    valid = validate(src, body())
    out = build(src, valid, {"id": "recCALL0000000001", "Call-ID": CALL_ID, "Testdaten": True})
    assert out["store"] is True
    assert out["file_name"] == f"transkripte/v1/{CALL_ID}.json"
    file = json.loads(out["content"])
    assert list(file) == ["version", "call_id", "agent", "started_at", "ended_at", "test", "items"]
    assert file["version"] == 1 and file["call_id"] == CALL_ID and file["test"] is True
    assert file["items"] == valid["items"]
    assert out["response"] == {"ok": True, "data": {"stored": True, "items": 3}}


def test_only_test_calls_are_stored_whatever_the_agent_says(src: str) -> None:
    valid = validate(src, body(args={"test": True}))
    for row in (
        {"id": "recCALL0000000001", "Call-ID": CALL_ID, "Testdaten": False},
        {"id": "recCALL0000000001", "Call-ID": CALL_ID},
        {"id": "recCALL0000000001", "Call-ID": CALL_ID, "Testdaten": "true"},
    ):
        out = build(src, valid, row)
        assert out["store"] is False and out["response"]["error"]["code"] == "not_test", row
        assert "content" not in out and "file_name" not in out


def test_duplicate_call_id_needs_every_row_to_be_test(src: str) -> None:
    """Graphify, PR #485: Bei doppelter Call-ID entscheidet nicht die zufällig erste Zeile."""
    valid = validate(src, body())
    test_row = {"id": "recCALL0000000001", "Call-ID": CALL_ID, "Testdaten": True}
    real_row = {"id": "recCALL0000000002", "Call-ID": CALL_ID}
    for rows in ([test_row, real_row], [real_row, test_row]):
        out = build(src, valid, rows)
        assert out["store"] is False and out["response"]["error"]["code"] == "not_test"
    both = build(src, valid, [test_row, {**test_row, "id": "recCALL0000000003"}])
    assert both["store"] is True
    # zehn Treffer = Grenze der Suche erreicht: es kann weitere geben, also nicht ablegen
    ten = [{**test_row, "id": f"recCALL00000000{i:02d}"} for i in range(10)]
    full = build(src, valid, ten)
    assert full["store"] is False and full["response"]["error"]["code"] == "call_ambiguous"
    assert build(src, valid, ten[:9])["store"] is True
    assert "limit: 10" in src and "limit: 1," not in src.split("name: 'Find call'", 1)[1][:900]


def test_unknown_call_is_not_stored(src: str) -> None:
    valid = validate(src, body())
    for row in ({}, {"id": "recCALL0000000002", "Call-ID": "call-ANDERER-0001", "Testdaten": True}):
        out = build(src, valid, row)
        assert out["store"] is False and out["response"]["error"]["code"] == "call_unknown", row


def test_too_large_is_not_stored(src: str) -> None:
    items = [{"role": "user", "text": "ä" * 4000, "at": None}] * 200  # > 1 MB in UTF-8
    valid = validate(src, body(args={"items": items}))
    assert valid["valid"] is True
    out = build(src, valid, {"id": "recCALL0000000001", "Call-ID": CALL_ID, "Testdaten": True})
    assert out["store"] is False and out["response"]["error"]["code"] == "too_large"


def test_same_rules_as_dashboard_and_contract(src: str) -> None:
    dashboard = (ROOT / "dashboard" / "src" / "transcripts.ts").read_text(encoding="utf-8")
    contract = (ROOT / "docs" / "contracts" / "transkript-ablage.md").read_text(encoding="utf-8")
    pattern = "^[A-Za-z0-9][A-Za-z0-9_-]{2,119}$"
    assert pattern in src and pattern in dashboard
    assert "'transkripte/v1/'" in src and "transkripte/v1/" in dashboard
    assert "transkripte/v1/<Call-ID>.json" in contract
    assert "const BUCKET = 'stepsales-transkripte';" in src
    assert '"bucket_name": "stepsales-transkripte"' in (
        ROOT / "dashboard" / "wrangler.jsonc"
    ).read_text(encoding="utf-8")


def test_table_id_matches_airtable_schema(src: str) -> None:
    schema = json.loads((ROOT / "airtable" / "schema.json").read_text(encoding="utf-8"))
    tables = schema["tables"] if isinstance(schema, dict) else schema
    ids = {t["name"]: t["id"] for t in tables}
    match = re.search(r"const T_ANRUFE = \{[^}]*value: '(tbl[A-Za-z0-9]+)'", src)
    assert match and match.group(1) == ids["Anrufe"]


def test_workflow_guards(src: str) -> None:
    assert "authentication: 'headerAuth'" in src
    assert "newCredential('StepSales R2 Transkripte')" in src
    # Antwort 500 trägt keinen Fehlertext nach außen
    # über Zeilenumbrüche hinweg, aber nur innerhalb dieses einen Nodes (bis zum nächsten „node(“)
    block = src.split("name: 'Antwort 500'", 1)[1].split("node(", 1)[0]
    assert "respondWith: 'noData'" in block and "responseBody" not in block
    assert "const ONLY_TEST = true;" in src
