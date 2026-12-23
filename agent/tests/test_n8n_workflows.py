"""Regressionstests der n8n-Code-Nodes aus PR #25 (fail-closed, Idempotenz, Validierung)."""

from __future__ import annotations

import base64
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, get_args

import pytest
from kampagne_fixture import SEL_CAMPAIGN, with_campaign
from n8n_code import (
    N8N_DIR,
    SRC_DIR,
    config_rows,
    extract_js,
    first_json,
    load_src,
    run_node,
)

from stepsales_agent.config import AGENT_NAMES, INBOUND_AGENT_NAME
from stepsales_agent.sales_agent import Objection, Outcome, SalesAgent

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "airtable" / "schema.json"
TECHNICAL_OUTCOMES = {"no_answer", "voicemail", "failed"}
AGENT_TOOLS = [
    "get_packages",
    "qualify_lead",
    "create_offer",
    "send_followup",
    "schedule_second_call",
    "send_payment_link",
    "log_call_outcome",
    "kanaele_empfehlen",
    "save_billing_address",
    "kanal_suchen",
    "report_error",
    "report_call_quality",
]


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _choices(schema: dict, table: str, field: str) -> set[str]:
    for tbl in schema["tables"]:
        if tbl["name"] == table:
            for col in tbl["fields"]:
                if col["name"] == field:
                    return set(col.get("choices") or [])
    raise AssertionError(f"Feld {table}.{field} fehlt in airtable/schema.json")


def _table_id(schema: dict, name: str) -> str:
    for tbl in schema["tables"]:
        if tbl["name"] == name:
            return tbl["id"]
    raise AssertionError(f"Tabelle {name} fehlt")


LEAD = {
    "id": "recTESTLEAD000001",
    "Firma": "TEST Musterbau GmbH",
    "Ansprechpartner": "Anna Test",
    "Status": "new",
    "E-Mail": "anna@example.invalid",
    "Telefon": "+4930123456789",
    "Testdaten": True,
    "Versuche": 1,
    "DNC": False,
}

CALL = {
    "id": "recCALL0000000001",
    "Call-ID": "call-TEST-0001",
    "Lead": ["recTESTLEAD000001"],
    "Start": "2026-11-26T09:00:00.000Z",
}

REQ = {
    "valid": True,
    "tool": "create_offer",
    "call_id": "call-TEST-0001",
    "lead_id": "recTESTLEAD000001",
    "agent": "stepsales-gemini",
    "seq": 2,
    "key": "call-TEST-0001:create_offer:2",
    "args": {},
}

PKG = {
    "id": "recPAKET000000001",
    "Paket-ID": "MULTI_M",
    "Name": "Paket M",
    "Listenpreis netto": 1490,
    "Max Rabatt": 0.1,
    "Aktiv": True,
}


def _offer_nodes(**overrides: Any) -> dict[str, list[dict[str, Any]]]:
    req = dict(REQ)
    req["args"] = dict(overrides.get("args") or {})
    nodes = {
        "Validate request": [req],
        "Load config": config_rows(
            default_max_rabatt_prozent="10",
            angebot_gueltig_tage="7",
            timezone="Europe/Berlin",
        ),
        "Get lead": [dict(LEAD)],
        "Find call": [dict(CALL)],
        "Offer: find existing": [],
        "Offer: find package": [dict(PKG)],
    }
    for key, value in overrides.items():
        if key != "args":
            nodes[key] = value
    nodes["Validate request"] = [req]
    return nodes


@pytest.fixture(scope="session")
def agent_tools_src() -> str:
    return load_src("agent-tools.ts")


@pytest.fixture(scope="session")
def dispatcher_src() -> str:
    return load_src("dispatcher.ts")


@pytest.fixture(scope="session")
def mail_src() -> str:
    return load_src("mail-senden.ts")


@pytest.fixture(scope="session")
def reconcile_src() -> str:
    return load_src("ergebnisabgleich.ts")


def test_workflow_table_ids_match_airtable_schema(
    agent_tools_src: str, dispatcher_src: str
) -> None:
    schema = _schema()
    expected = {
        "T_LEADS": _table_id(schema, "Leads"),
        "T_PAKETE": _table_id(schema, "Pakete"),
        "T_ANRUFE": _table_id(schema, "Anrufe"),
        "T_ANGEBOTE": _table_id(schema, "Angebote"),
        "T_TERMINE": _table_id(schema, "Termine"),
        "T_CONFIG": _table_id(schema, "Config"),
        "T_KANAELE": _table_id(schema, "Kanäle"),
    }
    for src in (agent_tools_src, dispatcher_src):
        base = re.search(r"value: '(app[A-Za-z0-9]+)'", src)
        assert base and base.group(1) == schema["baseId"]
        for const, table_id in expected.items():
            if f"const {const} " not in src:
                continue
            found = re.search(rf"const {const} = \{{[^}}]*value: '([^']+)'", src)
            assert found, const
            assert found.group(1) == table_id, const


def test_agent_tool_names_match_n8n_router(agent_tools_src: str) -> None:
    tools = re.search(
        r"const TOOLS = \[([^\]]+)\]",
        extract_js(agent_tools_src, "Validate request"),
    )
    assert tools
    listed = [t.strip().strip("'") for t in tools.group(1).split(",")]
    assert listed == AGENT_TOOLS
    # #440: get_packages gibt es nur noch in n8n, bis der Paket-Pfad dort entfällt.
    # #697/#313: report_error und report_call_quality ruft nur der Code am Gesprächsende auf;
    # das Modell kennt sie nicht.
    missing = [name for name in AGENT_TOOLS if not hasattr(SalesAgent, name)]
    assert missing == ["get_packages", "report_error", "report_call_quality"]
    assert not hasattr(SalesAgent, "mark_payment_received")


def test_validate_request_rejects_bad_contract(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Validate request")

    def body(**overrides: Any) -> dict[str, Any]:
        data = {
            "tool": "get_packages",
            "call_id": "call-TEST-0001",
            "lead_id": "recTESTLEAD000001",
            "agent": "stepsales-gemini",
            "seq": 1,
            "args": {},
        }
        data.update(overrides)
        return {
            "headers": {"idempotency-key": f"{data['call_id']}:{data['tool']}:{data['seq']}"},
            "body": data,
        }

    ok = first_json(run_node(code, input_json=body()))
    assert ok["valid"] is True
    assert ok["key"] == "call-TEST-0001:get_packages:1"

    bad_tool = first_json(run_node(code, input_json=body(tool="delete_lead")))
    assert bad_tool["valid"] is False
    assert bad_tool["response"]["error"]["code"] == "bad_request"

    bad_lead = first_json(run_node(code, input_json=body(lead_id="lead-1")))
    assert bad_lead["valid"] is False

    mismatched = first_json(
        run_node(
            code,
            input_json={
                "headers": {"idempotency-key": "other:get_packages:1"},
                "body": body()["body"],
            },
        )
    )
    assert mismatched["valid"] is False

    seq_zero = first_json(run_node(code, input_json=body(seq=0)))
    assert seq_zero["valid"] is False

    args_list = first_json(run_node(code, input_json=body(args=["x"])))
    assert args_list["valid"] is False


def test_gate_kill_switch_and_missing_livekit_key(dispatcher_src: str) -> None:
    code = extract_js(dispatcher_src, "Gate")
    channels: list[dict[str, Any]] = [{"id": "recKANAL000000001", "Kanal": "TEST Kanal"}]

    def gate(now: str | None = None, **cfg: str) -> Any:
        values = {
            "dial_enabled": "true",
            "timezone": "Europe/Berlin",
            "call_days": "1,2,3,4,5",
            "call_window_start": "09:00",
            "call_window_end": "17:00",
            "livekit_api_key": "APItestkey01",
            "test_mode": "true",
            "anzeigenummer": "STEP-1",
        }
        values.update(cfg)
        extra = {"now": now} if now else {}
        return run_node(
            code,
            nodes={"Load config": config_rows(**values), "Find offerable channels": channels},
            **extra,
        )

    assert gate(dial_enabled="false") == []
    # #508: Samstag und Sonntag sind fest gesperrt, auch wenn call_days sie enthält.
    week = "1,2,3,4,5,6,7"
    assert gate(now="2026-11-28T10:00:00+01:00", call_days=week) == []  # Samstag
    assert gate(now="2026-11-29T10:00:00+01:00", call_days=week) == []  # Sonntag
    assert first_json(gate(now="2026-11-27T10:00:00+01:00", call_days=week))  # Freitag
    # #508: Ein ungültiger Sperrtag stoppt das Wählen (Fehler statt still übergangen).
    for bad in ("2026-13-01", "2027-02-30", "24.12.2026", "2026-12-24,heiligabend", "2026-12-1"):
        with pytest.raises(RuntimeError, match="sperrtage"):
            gate(sperrtage=bad)
    assert first_json(gate(sperrtage=" 2026-12-24 , 2026-12-31 "))  # Leerzeichen sind erlaubt
    # Auch Leerzeichen, Semikolon oder Zeilenumbruch trennen Einträge; der Sperrtag greift weiter.
    assert first_json(gate(sperrtage="2026-12-24 2026-12-31;2027-01-01\n2027-01-06"))
    assert gate(sperrtage="2026-12-24 2026-11-26") == []
    assert gate(sperrtage="2026-11-26") == []
    # #529: Ein ungültiger Eintrag in call_days stoppt das Wählen (Fehler statt still verworfen).
    for bad in ("Mo,Di", "1;2;3", "1,2,8", "1,,x", "1,,2", "1,2,", "0,1", "1.5"):
        with pytest.raises(RuntimeError, match="call_days"):
            gate(call_days=bad)
    assert first_json(gate(call_days=" 1, 2 ,3,4,5 "))  # Leerzeichen sind erlaubt
    assert first_json(gate(call_days="   "))  # nur Leerzeichen = Standard Mo–Fr
    assert gate(call_window_start="12:00", call_window_end="17:00") == []
    with pytest.raises(RuntimeError, match="livekit_api_key"):
        gate(livekit_api_key="")
    opened = first_json(gate())
    assert opened["test_only"] is True
    assert opened["livekit_http_url"] == "https://stepsalesv2-walghbs5.livekit.cloud"
    # #232 (N3): Token und Lead-Daten gehen nur an eine LiveKit-Cloud-Adresse, sonst wählt niemand.
    other = first_json(gate(livekit_http_url="https://anderes-projekt.livekit.cloud/"))
    assert other["livekit_http_url"] == "https://anderes-projekt.livekit.cloud"
    # Rechnernamen unterscheiden keine Groß- und Kleinschreibung.
    assert first_json(gate(livekit_http_url="https://Anderes-Projekt.LiveKit.cloud"))
    for bad in (
        "https://example.com",
        "http://stepsalesv2-walghbs5.livekit.cloud",
        "https://stepsalesv2-walghbs5.livekit.cloud.example.com",
        "https://example.com/stepsalesv2.livekit.cloud",
        "https://user@example.com#.livekit.cloud",
        "https://stepsalesv2-walghbs5.livekit.cloud:8443",
        "https://stepsalesv2-walghbs5.livekit.cloud/pfad",
        "https://livekit.cloud",
    ):
        with pytest.raises(RuntimeError, match="livekit_http_url"):
            gate(livekit_http_url=bad)


def test_gate_test_mode_without_offerable_channel(dispatcher_src: str) -> None:
    """#219: Ohne anbietbaren Kanal bleibt der Dispatcher im Testbetrieb; mit einem nicht."""
    code = extract_js(dispatcher_src, "Gate")
    values = {
        "dial_enabled": "true",
        "timezone": "Europe/Berlin",
        "call_days": "1,2,3,4,5",
        "call_window_start": "09:00",
        "call_window_end": "17:00",
        "livekit_api_key": "APItestkey01",
        "test_mode": "false",
        "anzeigenummer": "STEP-1",
    }

    def gate(channels: list[dict[str, Any]]) -> dict[str, Any]:
        rows = {"Load config": config_rows(**values), "Find offerable channels": channels}
        return first_json(run_node(code, nodes=rows))

    assert gate([{"id": "recKANAL000000001", "Kanal": "TEST Kanal"}])["test_only"] is False
    assert gate([])["test_only"] is True
    # alwaysOutputData liefert ohne Treffer ein leeres Element: zählt nicht als Kanal.
    assert gate([{}])["test_only"] is True


OFFERABLE = (
    "AND({Aktiv}, {Einkauf netto} > 0, {Listenpreis SC} > 0, "
    "{Verkaufspreis netto} >= {Einkauf netto})"
)


def test_offerable_channels_query_matches_decision(dispatcher_src: str) -> None:
    """#219/#435/#460: anbietbar = Aktiv, Einkauf netto > 0, Listenpreis SC > 0, VK >= Einkauf.

    Tabelle Kanäle, höchstens ein Datensatz. Dieselbe Regel wie ``kanalPreis`` in Agent-Tools.
    """
    start = dispatcher_src.index("name: 'Find offerable channels'")
    block = dispatcher_src[start : dispatcher_src.index("});", start)]
    assert "table: T_KANAELE" in block
    assert f"filterByFormula: '{OFFERABLE}'" in block
    assert "limit: 1" in block and "returnAll: false" in block
    assert "options: { fields: ['Kanal'] }" in block
    assert "value: 'tblRCiOn7gjjChedo'" in dispatcher_src
    assert "Find placeholder packages" not in dispatcher_src


def test_select_calls_respects_retry_slot_and_recent_same_phone(dispatcher_src: str) -> None:
    code = extract_js(dispatcher_src, "Select calls")
    gate = {
        "max_parallel": 3,
        "max_call_seconds": 600,
        "ab_split": 50,
        "retry_slots": "09:00-11:30,13:00-15:00",
        "timezone": "Europe/Berlin",
    }
    leads = [
        {"id": "recSLOTOUT0000001", "Telefon": "+4930100000001", "Status": "new", "Slot": 1},
        {"id": "recSLOTIN00000001", "Telefon": "+4930100000002", "Status": "new", "Slot": 0},
        {"id": "recSAMEPHONE00001", "Telefon": "+4930100000003", "Status": "new"},
    ]
    recent = [
        {
            "id": "recOTHERLEAD00001",
            "Telefon normalisiert": "+4930100000003",
            "Letzter Versuch": "2026-11-26T08:00:00Z",
        }
    ]
    result = run_node(
        code,
        nodes=with_campaign(
            {
                "Gate": [gate],
                "Find active calls": recent,
                "Find due appointments": [],
                "Find eligible leads": leads,
            }
        ),
        now="2026-11-26T10:00:00+01:00",
    )
    assert [item["json"]["lead_id"] for item in result] == ["recSLOTIN00000001"]


def test_select_calls_skips_invalid_phone_and_prefers_second_call(dispatcher_src: str) -> None:
    code = extract_js(dispatcher_src, "Select calls")
    result = run_node(
        code,
        nodes=with_campaign(
            {
                "Gate": [{"max_parallel": 2, "max_call_seconds": 600, "ab_split": 50}],
                "Find active calls": [],
                "Find due appointments": [
                    {
                        "id": "recTERMIN00000001",
                        "Lead": ["recTESTLEAD000001"],
                        "Kontext für Agent": "Paket M, GF-Freigabe",
                        "Erstgespräch": ["recCALL0000000001"],
                    }
                ],
                "Find eligible leads": [
                    {
                        "id": "recBADPHONE000001",
                        "Telefon": "030 123",
                        "Status": "new",
                        "Agent": "stepsales-gemini",
                        "Versuche": 0,
                    },
                    {
                        "id": "recTESTLEAD000001",
                        "Telefon": "+4930123456789",
                        "Status": "qualified",
                        "Agent": "stepsales-gemini",
                        "Versuche": 1,
                    },
                    {
                        "id": "recFRESHLEAD00001",
                        "Telefon": "+4930987654321",
                        "Status": "new",
                        "Agent": "stepsales-gptlive",
                        "Versuche": 0,
                        "Anzeigen-Datum": "2026-11-25",
                    },
                ],
            }
        ),
    )
    picked = [item["json"] for item in result]
    assert [p["lead_id"] for p in picked] == ["recTESTLEAD000001", "recFRESHLEAD00001"]
    assert picked[0]["call_type"] == "zweittermin"
    assert picked[0]["termin_kontext"] == "Paket M, GF-Freigabe"
    assert picked[1]["call_type"] == "erstgespraech"
    assert picked[0]["agent"] == "stepsales-gemini"


def test_build_dispatch_fails_closed_without_second_call_context(dispatcher_src: str) -> None:
    code = extract_js(dispatcher_src, "Build dispatch")
    sel = {
        "lead_id": "recTESTLEAD000001",
        "phone": "+4930123456789",
        "room": "call-TESTLEAD000001-abc",
        "agent": "stepsales-gemini",
        "call_type": "zweittermin",
        "termin_kontext": "",
        "first_call_id": "",
        **SEL_CAMPAIGN,
    }
    with pytest.raises(RuntimeError, match="ohne Thema"):
        run_node(
            code,
            nodes={
                "Select calls": [sel],
                "Find first calls": [],
                "Confirm reservation": [dict(LEAD)],
            },
        )
    sel["termin_kontext"] = "Paket M"
    out = first_json(
        run_node(
            code,
            nodes={
                "Select calls": [sel],
                "Find first calls": [],
                "Confirm reservation": [dict(LEAD)],
            },
        )
    )
    meta = json.loads(out["_metadata"])
    assert meta["previous_summary"] == "Thema: Paket M"
    assert meta["call_type"] == "zweittermin"
    assert meta["test"] is True


def test_offer_enforces_max_discount_and_computes_price(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Offer: calculate")
    too_high = first_json(
        run_node(code, nodes=_offer_nodes(args={"package_id": "MULTI_M", "discount_percent": 15}))
    )
    assert too_high["_action"] == "reject"
    assert too_high["_response"]["error"]["code"] == "discount_too_high"

    ok = first_json(
        run_node(
            code,
            nodes=_offer_nodes(
                args={
                    "package_id": "MULTI_M",
                    "discount_percent": 5,
                    "discount_reason": "Entscheidung diese Woche",
                }
            ),
        )
    )
    assert ok["_action"] == "create"
    assert ok["_response"]["data"]["final_price"] == 1415.5
    assert ok["_response"]["data"]["offer_id"] == "call-TEST-0001:create_offer:2"
    assert ok["_lead"]["Status"] == "proposal_pending"

    no_reason = first_json(
        run_node(code, nodes=_offer_nodes(args={"package_id": "MULTI_M", "discount_percent": 5}))
    )
    assert no_reason["_response"]["error"]["code"] == "discount_reason_missing"


# #460: Einkauf netto und Listenpreis SC (= Marktpreis) sind intern;
# Verkaufspreis netto ist der Preis der Agentin.
CHANNELS = [
    {
        "id": "recK1",
        "Kanal": "StepStone",
        "Laufzeit Tage": 30,
        "Einkauf netto": 700,
        "Listenpreis SC": 1200,
        "Verkaufspreis netto": 980,
    },
    {
        "id": "recK4",
        "Kanal": "Kleinanzeigen Basis",
        "Laufzeit Tage": 30,
        "Einkauf netto": 50,
        "Listenpreis SC": 90,
        "Verkaufspreis netto": 70,
    },
    {"id": "recK5", "Kanal": "BDKV", "Einkauf netto": 0},
    # Verkaufspreis unter Einkauf → nie anbietbar (#460)
    {
        "id": "recK6",
        "Kanal": "Unter Einkauf",
        "Einkauf netto": 700,
        "Listenpreis SC": 1200,
        "Verkaufspreis netto": 693,
    },
    # ohne Verkaufspreis bzw. ohne Marktpreis → nie anbietbar
    {"id": "recK7", "Kanal": "Ohne VK", "Einkauf netto": 700, "Listenpreis SC": 1200},
    {"id": "recK8", "Kanal": "Ohne MP", "Einkauf netto": 700, "Verkaufspreis netto": 980},
]


def _channel_offer(args: dict[str, Any], **cfg: str) -> dict[str, Any]:
    nodes = _offer_nodes(
        args=args,
        **{"Offer: find package": [], "Offer: find channels": [dict(c) for c in CHANNELS]},
    )
    nodes["Load config"] = config_rows(
        **{
            "angebot_gueltig_tage": "7",
            "timezone": "Europe/Berlin",
            # #460: werden für Kanal-Angebote nicht mehr gelesen; stehen hier, um das zu belegen
            "aufschlag_prozent": "40",
            "kanal_max_rabatt_prozent": "10",
            **cfg,
        }
    )
    return nodes


def test_offer_from_channels_prices_server_side(agent_tools_src: str) -> None:
    """#136/#460: create_offer mit kanal_ids; Preis = Verkaufspreis netto, kein Rabatt."""
    code = extract_js(agent_tools_src, "Offer: calculate")
    ok = first_json(run_node(code, nodes=_channel_offer({"kanal_ids": ["recK1", "recK4"]})))
    assert ok["_action"] == "create"
    data = ok["_response"]["data"]
    assert data["list_price"] == 1050  # 980 + 70, nicht aus Einkauf und Aufschlag gerechnet
    assert data["final_price"] == 1050
    assert data["discount_percent"] == 0
    assert data["package_name"] == "StepStone + Kleinanzeigen Basis"
    assert [p["preis_netto"] for p in data["positionen"]] == [980, 70]
    assert ok["Kanäle"] == ["recK1", "recK4"]
    assert "Paket" not in ok
    assert "Empfohlenes Paket" not in ok["_lead"]
    stored = json.loads(ok["Positionen"])
    assert stored[0] == {
        "kanal_id": "recK1",
        "name": "StepStone",
        "laufzeit_tage": 30,
        "preis_netto": 980,
    }
    text = json.dumps(ok)
    for secret in ("Einkauf", "Listenpreis SC", "700", "1200"):
        assert secret not in text


def test_offer_from_channels_keeps_cents(agent_tools_src: str) -> None:
    """#460: Der Verkaufspreis aus Airtable gilt genau, auch mit Cent; n8n rundet nicht auf."""
    code = extract_js(agent_tools_src, "Offer: calculate")
    nodes = _channel_offer({"kanal_ids": ["recK1", "recK4"]})
    nodes["Offer: find channels"][0]["Verkaufspreis netto"] = 989.99
    nodes["Offer: find channels"][1]["Verkaufspreis netto"] = 70.1
    data = first_json(run_node(code, nodes=nodes))["_response"]["data"]
    assert [p["preis_netto"] for p in data["positionen"]] == [989.99, 70.1]
    assert data["list_price"] == data["final_price"] == 1060.09


def test_offer_from_channels_never_below_sale_price(agent_tools_src: str) -> None:
    """#460: Ohne Eintrag in „Max Rabatt %“ kein Rabatt, auch nicht mit fester Aktion."""
    code = extract_js(agent_tools_src, "Offer: calculate")
    out = first_json(
        run_node(
            code,
            nodes=_channel_offer(
                {"kanal_ids": ["recK1"], "discount_percent": 5, "discount_reason": "Sofort"}
            ),
        )
    )
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == "discount_not_allowed"
    nodes = _channel_offer({"kanal_ids": ["recK1"]})
    nodes["Get lead"] = [dict(nodes["Get lead"][0], Kampagne=["recKAMP1"])]
    nodes["Offer: find actions"] = [
        {
            "id": "recAKT1",
            "Aktion": "TEST Fest",
            "Kampagne": ["recKAMP1"],
            "Aktiv": True,
            "Prozent": 10,
            "Art": "fester_aktionsrabatt",
            "Gilt für": "kampagne",
        }
    ]
    fixed = first_json(run_node(code, nodes=nodes))
    assert fixed["_action"] == "create"
    assert fixed["_response"]["data"]["final_price"] == 980
    assert "Aktion" not in fixed


@pytest.mark.parametrize(
    ("args", "cfg", "code"),
    [
        (
            {"kanal_ids": ["recK1"], "discount_percent": 15, "discount_reason": "x"},
            {},
            "discount_not_allowed",
        ),
        ({"kanal_ids": ["recK1"], "package_id": "MULTI_M"}, {}, "offer_args_conflict"),
        ({"kanal_ids": ["recK1", "recK1"]}, {}, "kanal_ids_invalid"),
        ({"kanal_ids": "recK1"}, {}, "kanal_ids_invalid"),
        ({"kanal_ids": ["recK1", "recK4", "recK2", "recK3"]}, {}, "kanal_ids_invalid"),
        ({"kanal_ids": ["recK5"]}, {}, "kanal_not_found"),
        ({"kanal_ids": ["recNOPE"]}, {}, "kanal_not_found"),
        ({"kanal_ids": ["recK6"]}, {}, "kanal_not_found"),  # Verkaufspreis unter Einkauf
        ({"kanal_ids": ["recK7"]}, {}, "kanal_not_found"),  # ohne Verkaufspreis
        ({"kanal_ids": ["recK8"]}, {}, "kanal_not_found"),  # ohne Marktpreis
        ({"kanal_ids": ["recK1", "recK6"]}, {}, "kanal_not_found"),
    ],
)
def test_offer_from_channels_rejects(
    agent_tools_src: str, args: dict, cfg: dict, code: str
) -> None:
    js = extract_js(agent_tools_src, "Offer: calculate")
    out = first_json(run_node(js, nodes=_channel_offer(args, **cfg)))
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == code


def _discount_offer(js: str, cap: Any, percent: float, ids: tuple[str, ...] = ("recK1",)) -> dict:
    nodes = _channel_offer(
        {"kanal_ids": list(ids), "discount_percent": percent, "discount_reason": "Sofort"}
    )
    nodes["Offer: find channels"][0]["Max Rabatt %"] = cap
    return first_json(run_node(js, nodes=nodes))


@pytest.mark.parametrize(
    ("cap", "percent", "price"),
    [(10, 10, 882), (10, 4, 940.8), ("7,5", 7.5, 906.5), (28, 28, 705.6)],
)
def test_offer_channel_discount_within_cap(
    agent_tools_src: str, cap: Any, percent: float, price: float
) -> None:
    """#460 (Denis, 2026-12-22): Höchstrabatt je Kanal aus „Max Rabatt %“."""
    out = _discount_offer(extract_js(agent_tools_src, "Offer: calculate"), cap, percent)
    assert out["_action"] == "create" and out["Endpreis"] == price
    assert out["Listenpreis"] == 980 and out["Rabattgrund"] == "Sofort"
    assert out["_response"]["data"]["positionen"][0]["preis_netto"] == 980


@pytest.mark.parametrize(
    ("cap", "percent", "code"),
    [
        (10, 11, "discount_too_high"),
        (29, 1, "discount_not_allowed"),  # 29 % von 980 läge unter Einkauf 700: gar kein Rabatt
        (0, 1, "discount_not_allowed"),
        (None, 1, "discount_not_allowed"),
        ("viel", 1, "discount_not_allowed"),
        (150, 1, "discount_not_allowed"),
        (-5, 1, "discount_not_allowed"),
    ],
)
def test_offer_channel_discount_rejected(
    agent_tools_src: str, cap: Any, percent: float, code: str
) -> None:
    out = _discount_offer(extract_js(agent_tools_src, "Offer: calculate"), cap, percent)
    assert out["_action"] == "reject" and out["_response"]["error"]["code"] == code
    assert "700" not in json.dumps(out)


def test_offer_channel_discount_never_below_purchase_price(agent_tools_src: str) -> None:
    """Fall aus #460: Einkauf 700, Verkauf 770, 10 % eingetragen → kein Rabatt, nie 693 €."""
    js = extract_js(agent_tools_src, "Offer: calculate")

    def run(percent: float, cap: float = 10) -> dict[str, Any]:
        nodes = _channel_offer(
            {"kanal_ids": ["recK1"], "discount_percent": percent, "discount_reason": "Sofort"}
        )
        nodes["Offer: find channels"][0].update({"Verkaufspreis netto": 770, "Max Rabatt %": cap})
        return first_json(run_node(js, nodes=nodes))

    assert run(10)["_response"]["error"]["code"] == "discount_not_allowed"
    # auch 1 % nicht: Ein abgeleiteter Wert verriete den Einkauf
    assert run(1)["_response"]["error"]["code"] == "discount_not_allowed"
    assert run(9, cap=9)["Endpreis"] == 700.7


@pytest.mark.parametrize("caps", [(10, 5), (5, 10)])
def test_offer_with_two_channels_uses_the_smaller_cap(agent_tools_src: str, caps: Any) -> None:
    js = extract_js(agent_tools_src, "Offer: calculate")

    def run(percent: float, second: Any) -> dict[str, Any]:
        nodes = _channel_offer(
            {"kanal_ids": ["recK1", "recK4"], "discount_percent": percent, "discount_reason": "x"}
        )
        nodes["Offer: find channels"][0]["Max Rabatt %"] = caps[0]
        nodes["Offer: find channels"][1]["Max Rabatt %"] = second
        return first_json(run_node(js, nodes=nodes))

    assert run(5, caps[1])["Endpreis"] == 997.5
    assert run(6, caps[1])["_response"]["error"]["code"] == "discount_too_high"
    # ein Kanal ohne Höchstrabatt: kein Rabatt auf das ganze Angebot
    assert run(1, None)["_response"]["error"]["code"] == "discount_not_allowed"


def test_offer_reads_channels_without_a_field_list(agent_tools_src: str) -> None:
    """Fehlt „Max Rabatt %“ noch in Airtable, darf die Abfrage nicht scheitern."""
    start = agent_tools_src.index("name: 'Offer: find channels'")
    query = agent_tools_src[start : agent_tools_src.index("credentials", start)]
    assert "T_KANAELE" in query and "fields" not in query


def test_offer_duplicate_from_channels_returns_positions(agent_tools_src: str) -> None:
    js = extract_js(agent_tools_src, "Offer: calculate")
    pos = [{"kanal_id": "recK1", "name": "StepStone", "laufzeit_tage": 30, "preis_netto": 980}]
    existing = {
        "id": "recOFFER000000001",
        "Angebot-ID": REQ["key"],
        "Rabatt": 0,
        "Listenpreis": 980,
        "Endpreis": 980,
        "Gültig bis": "2026-12-03",
        "Positionen": json.dumps(pos),
    }
    out = first_json(
        run_node(
            js,
            nodes=_channel_offer({"kanal_ids": ["recK1"]}, **{})
            | {"Offer: find existing": [existing]},
        )
    )
    assert out["_action"] == "done"
    assert out["_response"]["data"]["duplicate"] is True
    assert out["_response"]["data"]["package_name"] == "StepStone"


@pytest.mark.parametrize(
    ("sperrtage", "allowed"),
    [("2026-11-27", False), ("2026-12-24; 2026-11-27", False), ("2026-11-30", True), ("", True)],
)
def test_second_call_not_on_blocked_day(
    agent_tools_src: str, sperrtage: str, allowed: bool
) -> None:
    """#639: An Sperrtagen wählt der Dispatcher nicht, also gibt es dort keinen Zweittermin."""
    args = {"start_iso": "2026-11-27T10:30:00+01:00", "topic": "Stand"}
    nodes = {
        "Validate request": [dict(REQ, tool="schedule_second_call", args=args)],
        "Load config": config_rows(sperrtage=sperrtage),
        "Get lead": [dict(LEAD)],
        "Find call": [dict(CALL)],
        "Appointment: find existing": [],
    }
    out = first_json(run_node(extract_js(agent_tools_src, "Appointment: check slot"), nodes=nodes))
    if allowed:
        assert out["_action"] == "create"
    else:
        assert out["_response"]["error"]["code"] == "outside_call_hours"
        assert "27.11.2026 ist gesperrt" in out["_response"]["error"]["message"]


def test_second_call_requires_topic_and_stays_in_call_window(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Appointment: check slot")

    def nodes(args: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        req = dict(REQ)
        req.update(
            tool="schedule_second_call",
            seq=4,
            key="call-TEST-0001:schedule_second_call:4",
            args=args,
        )
        return {
            "Validate request": [req],
            "Load config": config_rows(
                timezone="Europe/Berlin",
                call_days="1,2,3,4,5",
                call_window_start="09:00",
                call_window_end="17:00",
                termin_dauer_min="20",
                kalender_dienst="none",
            ),
            "Get lead": [dict(LEAD)],
            "Find call": [dict(CALL)],
            "Appointment: find existing": [],
        }

    missing = first_json(run_node(code, nodes=nodes({"start_iso": "2026-11-27T10:30:00+01:00"})))
    assert missing["_response"]["error"]["code"] == "topic_missing"

    late = first_json(
        run_node(
            code,
            nodes=nodes({"start_iso": "2026-11-27T16:50:00+01:00", "topic": "Paket M"}),
        )
    )
    assert late["_response"]["error"]["code"] == "outside_call_hours"

    ok = first_json(
        run_node(
            code,
            nodes=nodes(
                {"start_iso": "2026-11-27T10:30:00+01:00", "topic": "Paket M, GF-Freigabe"}
            ),
        )
    )
    assert ok["_action"] == "create"
    assert ok["topic"] == "Paket M, GF-Freigabe"


ADDRESS = {
    "Rechnungsempfänger": "TEST Musterbau GmbH",
    "Rechnung Straße": "Teststraße 1",
    "Rechnung PLZ": "10115",
    "Rechnung Ort": "Berlin",
    "Rechnungsanschrift bestätigt am": "2026-11-26T08:30:00.000Z",
}


def _payment_check(
    agent_tools_src: str,
    *,
    cfg: dict[str, str] | None = None,
    lead: dict[str, Any] | None = None,
    args: dict[str, Any] | None = None,
) -> dict[str, Any]:
    req = dict(REQ, tool="send_payment_link", key="call-TEST-0001:send_payment_link:5", seq=5)
    req["args"] = (
        {
            "offer_id": "call-TEST-0001:create_offer:2",
            "email": "anna@example.invalid",
            "email_confirmed": True,
            "purchase_confirmed": True,
        }
        if args is None
        else args
    )
    return first_json(
        run_node(
            extract_js(agent_tools_src, "Payment link: check"),
            nodes={
                "Validate request": [req],
                "Load config": config_rows(**({"payment_enabled": "true"} if cfg is None else cfg)),
                "Get lead": [dict(LEAD, **ADDRESS) if lead is None else lead],
            },
        )
    )


@pytest.mark.parametrize("cfg", [{}, {"payment_enabled": "false"}, {"payment_enabled": "TRUE"}])
def test_payment_link_stays_disabled(agent_tools_src: str, cfg: dict[str, str]) -> None:
    data = _payment_check(agent_tools_src, cfg=cfg)
    assert data["_action"] == "reply"
    assert data["_response"]["ok"] is False
    assert data["_response"]["error"]["code"] == "payment_not_enabled"


def test_payment_link_calls_invoice_workflow_when_enabled(agent_tools_src: str) -> None:
    data = _payment_check(agent_tools_src)
    assert data == {
        "_action": "invoice",
        "angebot_id": "call-TEST-0001:create_offer:2",
        "email": "anna@example.invalid",
        "lead_id": LEAD["id"],
    }
    start = agent_tools_src.index("name: 'Payment link: create invoice'")
    block = agent_tools_src[start : start + 400]
    assert "workflowId: ZAHLUNG_WF" in block and "waitForSubWorkflow: true" in block
    assert "value: 'w3giwJuK4l2xNV4D'" in agent_tools_src


def test_payment_link_rejects_before_invoice_workflow(agent_tools_src: str) -> None:
    def code(**kw: Any) -> str:
        out = _payment_check(agent_tools_src, **kw)
        assert out["_action"] == "reply"
        return out["_response"]["error"]["code"]

    assert code(args={"email": "anna@example.invalid"}) == "offer_not_found"
    assert code(args={"offer_id": "x:create_offer:2", "email": "kein-at"}) == "invalid_email"
    # #523 (M17): ohne Kaufzusage bzw. ohne bestätigte Adresse keine Rechnung
    full = {
        "offer_id": "x:create_offer:2",
        "email": "anna@example.invalid",
        "email_confirmed": True,
        "purchase_confirmed": True,
    }
    assert code(args=full | {"purchase_confirmed": "true"}) == "purchase_not_confirmed"
    assert code(args={k: v for k, v in full.items() if k != "purchase_confirmed"}) == (
        "purchase_not_confirmed"
    )
    assert code(args={k: v for k, v in full.items() if k != "email_confirmed"}) == (
        "email_not_confirmed"
    )
    # Anschrift am Lead ohne „Rechnungsanschrift bestätigt am“ zählt nicht
    unconfirmed = {k: v for k, v in ADDRESS.items() if k != "Rechnungsanschrift bestätigt am"}
    assert code(lead=dict(LEAD, **unconfirmed)) == "billing_address_missing"
    assert code(lead=dict(LEAD, **ADDRESS, DNC=True)) == "lead_dnc"
    assert code(lead=dict(LEAD)) == "billing_address_missing"
    for field in ("Rechnung Straße", "Rechnung Ort"):
        assert code(lead=dict(LEAD, **dict(ADDRESS, **{field: " "}))) == "billing_address_missing"
    assert code(lead=dict(LEAD, **dict(ADDRESS, **{"Rechnung PLZ": "101"}))) == (
        "billing_address_missing"
    )


def _payment_result(agent_tools_src: str, check: dict[str, Any], sub: Any) -> dict[str, Any]:
    nodes: dict[str, list[dict[str, Any]]] = {"Payment link: check": [check]}
    executed = {}
    if sub is None:
        nodes["Payment link: create invoice"] = []
        executed["Payment link: create invoice"] = False
    else:
        nodes["Payment link: create invoice"] = [sub]
    return first_json(
        run_node(extract_js(agent_tools_src, "Payment link result"), nodes=nodes, executed=executed)
    )


def test_payment_link_result_hides_link_and_reports_status(agent_tools_src: str) -> None:
    check = {"_action": "invoice"}
    data = {
        "payment_ref": "in_TEST000000001",
        "invoice_number": "SA-0001",
        "link": "https://invoice.stripe.com/i/test",
        "amount": 1773.1,
        "due_date": "2026-12-10",
        "existing": False,
        "sent": True,
        "sent_to": "anna@example.invalid",
    }
    sent = _payment_result(agent_tools_src, check, {"ok": True, "data": data})
    assert sent == {
        "ok": True,
        "data": {
            "payment_ref": "in_TEST000000001",
            "status": "sent",
            "invoice_number": "SA-0001",
            "amount": 1773.1,
            "due_date": "2026-12-10",
        },
    }
    again = _payment_result(agent_tools_src, check, {"ok": True, "data": dict(data, existing=True)})
    assert again["data"]["status"] == "already_sent"
    # offene Rechnung, deren Versand gescheitert oder nicht belegt ist: kein „verschickt“
    # ebenso eine neue Rechnung ohne belegten Versand (#523, Graphify PR #569)
    for unsent in (
        dict(data, existing=True, sent=False),
        {"payment_ref": "in_x", "existing": True},
        dict(data, existing=False, sent=False),
        {"payment_ref": "in_x", "existing": False},
        {"payment_ref": "in_x"},
    ):
        retry = _payment_result(agent_tools_src, check, {"ok": True, "data": unsent})
        assert retry["ok"] is False
        assert retry["error"]["code"] == "invoice_send_failed"
    failed = {"ok": False, "error": {"code": "invoice_send_failed", "message": "x"}}
    assert _payment_result(agent_tools_src, check, failed) == failed
    silent = _payment_result(agent_tools_src, check, {})
    assert silent["error"]["code"] == "payment_failed"
    rejected = {"_action": "reply", "_response": {"ok": False, "error": {"code": "lead_dnc"}}}
    assert _payment_result(agent_tools_src, rejected, None) == rejected["_response"]


def _billing(agent_tools_src: str, args: dict[str, Any]) -> dict[str, Any]:
    req = dict(REQ, tool="save_billing_address", key="call-TEST-0001:save_billing_address:4", seq=4)
    req["args"] = args
    return first_json(
        run_node(
            extract_js(agent_tools_src, "Billing address: compute"),
            nodes={"Validate request": [req], "Load config": config_rows(), "Get lead": [LEAD]},
        )
    )


GOOD_ADDRESS = {
    "company_name": "  TEST Musterbau   GmbH ",
    "street": "Teststraße 1",
    "postal_code": "10115",
    "city": "Berlin",
    "confirmed": True,
}


def test_billing_address_is_stored_on_lead(agent_tools_src: str) -> None:
    out = _billing(agent_tools_src, GOOD_ADDRESS)
    assert out["_action"] == "save"
    assert out["id"] == LEAD["id"]
    assert out["Rechnungsempfänger"] == "TEST Musterbau GmbH"
    assert out["Rechnung Straße"] == "Teststraße 1"
    assert out["Rechnung PLZ"] == "10115"
    assert out["Rechnung Ort"] == "Berlin"
    assert out["Rechnungsanschrift bestätigt am"].startswith("2026-11-26T09:00:00")
    assert out["_response"] == {
        "ok": True,
        "data": {
            "lead_id": LEAD["id"],
            "company_name": "TEST Musterbau GmbH",
            "street": "Teststraße 1",
            "postal_code": "10115",
            "city": "Berlin",
        },
    }
    assert set(out) - {"_action", "_response", "id"} == set(ADDRESS) | {
        "Rechnungsanschrift bestätigt am"
    }


@pytest.mark.parametrize(
    ("change", "code", "hint"),
    [
        ({"confirmed": False}, "address_not_confirmed", ""),
        ({"confirmed": "true"}, "address_not_confirmed", ""),
        ({"street": " "}, "address_incomplete", "street"),
        ({"postal_code": "1011"}, "address_incomplete", "postal_code"),
        ({"postal_code": "D-10115"}, "address_incomplete", "postal_code"),
        ({"city": ""}, "address_incomplete", "city"),
        ({"company_name": None}, "address_incomplete", "company_name"),
    ],
)
def test_billing_address_rejects_unconfirmed_or_incomplete(
    agent_tools_src: str, change: dict[str, Any], code: str, hint: str
) -> None:
    out = _billing(agent_tools_src, dict(GOOD_ADDRESS, **change))
    assert out["_action"] == "reply"
    assert out["_response"]["error"]["code"] == code
    assert hint in out["_response"]["error"]["message"]
    assert "id" not in out


def test_billing_address_update_ignores_helper_fields(agent_tools_src: str) -> None:
    start = agent_tools_src.index("name: 'Billing address: update lead'")
    block = agent_tools_src[start : start + 400]
    assert "table: T_LEADS" in block and "operation: 'update'" in block
    assert "ignoreFields: '_response,_action'" in block


def test_qualify_does_not_downgrade_and_ignores_current_channels(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Qualify: compute")
    req = dict(REQ)
    req.update(
        tool="qualify_lead",
        seq=1,
        key="call-TEST-0001:qualify_lead:1",
        args={
            "active_hiring": True,
            "urgency": "high",
            "interest_level": "high",
            "number_of_roles": 2,
            "current_channels": "Indeed",
        },
    )
    lead = dict(LEAD)
    lead["Status"] = "qualified"
    out = first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(),
                "Get lead": [lead],
            },
        )
    )
    assert out["_response"]["data"]["score"] == 95
    assert out["_response"]["data"]["status"] == "qualified"
    assert "Status" not in out
    assert out["_response"]["data"]["ignored"] == ["current_channels"]


def test_dnc_outcome_locks_lead(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Outcome: decide")
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=5,
        key="call-TEST-0001:log_call_outcome:5",
        args={"outcome": "dnc_requested", "summary": "nicht mehr anrufen", "technical": False},
    )
    out = first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(
                    timezone="Europe/Berlin", retry_hours="24", max_attempts="3"
                ),
                "Get lead": [dict(LEAD)],
                "Find call": [dict(CALL)],
            },
        )
    )
    assert out["_lead"]["DNC"] is True
    assert out["_lead"]["Wählbar"] is False
    assert out["_lead"]["Status"] == "dnc"
    already = dict(CALL)
    already["Ergebnis"] = "no_interest"
    dup = first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(),
                "Get lead": [dict(LEAD)],
                "Find call": [already],
            },
        )
    )
    # #516: Ein Sperrwunsch nach einem gespeicherten Ergebnis stuft hoch statt verworfen zu werden.
    assert dup["_action"] == "store"
    assert dup["_lead"]["DNC"] is True
    assert dup["_response"]["data"]["upgraded_from"] == "no_interest"


def test_no_interest_outcome_is_not_dnc(agent_tools_src: str) -> None:
    """#503 (Entscheidung E1, Denis 2026-12-17): „Kein Interesse“ sperrt nicht dauerhaft.

    Der Lead wird ``closed_lost`` und nicht wählbar, ``DNC`` bleibt aus, damit die Firma
    bei einer neuen Anzeige wieder angesprochen werden darf. Nur ``dnc_requested`` setzt DNC.
    """
    code = extract_js(agent_tools_src, "Outcome: decide")
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=5,
        key="call-TEST-0001:log_call_outcome:5",
        args={"outcome": "no_interest", "summary": "kein Bedarf", "technical": False},
    )
    out = first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(
                    timezone="Europe/Berlin", retry_hours="24", max_attempts="3"
                ),
                "Get lead": [dict(LEAD)],
                "Find call": [dict(CALL)],
            },
        )
    )
    assert out["_lead"].get("DNC") is not True
    assert out["_lead"]["Wählbar"] is False
    assert out["_lead"]["Status"] == "closed_lost"


def _no_answer(
    agent_tools_src: str,
    attempts: int,
    start: str = CALL["Start"],
    status: str = "new",
    **config: str,
) -> dict[str, Any]:
    code = extract_js(agent_tools_src, "Outcome: decide")
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=5,
        key="call-TEST-0001:log_call_outcome:5",
        args={"outcome": "no_answer", "summary": "keine Antwort", "technical": True},
    )
    lead = dict(LEAD)
    lead.update(Versuche=attempts, Status=status)
    call = dict(CALL)
    call["Start"] = start
    return first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(timezone="Europe/Berlin", **config),
                "Get lead": [lead],
                "Find call": [call],
            },
        )
    )


def _between(value: str, low: str, high: str) -> bool:
    return low <= value <= high


# ADR-0016. Der Testanruf beginnt Do 26.11.2026 10:00 Berlin.
# Fenster: 0 = 09:00-11:30, 1 = 13:00-15:00, 2 = 15:00-16:45 (Berlin = UTC+1).


def test_no_answer_second_try_same_day_in_other_window(agent_tools_src: str) -> None:
    out = _no_answer(agent_tools_src, attempts=1)
    lead = out["_lead"]
    assert lead["Slot"] == 1
    assert "Wählbar" not in lead
    assert "Status" not in lead
    assert lead["Reserviert bis"] is None
    assert _between(
        lead["Nächster Versuch"], "2026-11-26T12:00:00.000Z", "2026-11-26T13:12:00.000Z"
    )
    assert out["_response"]["data"]["next_attempt"] == lead["Nächster Versuch"]


def test_no_answer_second_call_day_is_two_workdays_later(agent_tools_src: str) -> None:
    # Do -> übernächster Werktag ist Mo 30.11., wieder im ersten Fenster des Zyklus
    lead = _no_answer(agent_tools_src, attempts=2)["_lead"]
    assert lead["Slot"] == 0
    assert _between(
        lead["Nächster Versuch"], "2026-11-30T08:00:00.000Z", "2026-11-30T09:30:00.000Z"
    )


def test_no_answer_next_cycle_starts_seven_days_after_first_day(agent_tools_src: str) -> None:
    # Tag 2 = Do 26.11., also Tag 1 = Di 24.11.; nächster Zyklus Di 01.12., Fenster 1 und 2
    cycle2 = _no_answer(agent_tools_src, attempts=4)["_lead"]
    assert cycle2["Slot"] == 1
    assert _between(
        cycle2["Nächster Versuch"], "2026-12-01T12:00:00.000Z", "2026-12-01T13:12:00.000Z"
    )
    # dritter Zyklus: zuerst vormittags, zweiter Versuch spätnachmittags
    cycle3 = _no_answer(agent_tools_src, attempts=8)["_lead"]
    assert cycle3["Slot"] == 0
    assert cycle3["Nächster Versuch"].startswith("2026-12-01T0")
    cycle3_second = _no_answer(agent_tools_src, attempts=9)["_lead"]
    assert cycle3_second["Slot"] == 2
    assert _between(
        cycle3_second["Nächster Versuch"],
        "2026-11-26T14:00:00.000Z",
        "2026-11-26T15:03:00.000Z",
    )


def test_no_answer_with_weekend_only_call_days_terminates(agent_tools_src: str) -> None:
    # #508 (Graphify-Befund zu PR #528): call_days = 6,7 lässt nach der Wochenend-Sperre keinen
    # Werktag übrig. Die Planung darf nicht hängen, sondern plant mit Mo–Fr.
    lead = _no_answer(agent_tools_src, attempts=4, call_days="6,7")["_lead"]
    assert lead.get("Wählbar") is not False
    nxt = datetime.fromisoformat(lead["Nächster Versuch"].replace("Z", "+00:00"))
    assert nxt.weekday() < 5  # Mo–Fr
    assert nxt - datetime.fromisoformat("2026-11-26T09:00:00+00:00") < timedelta(days=14)


def test_no_answer_second_try_keeps_minimum_gap(agent_tools_src: str) -> None:
    # 2. Zyklus, erster Versuch 14:50 Berlin -> zweiter frühestens 90 Min. später (16:20)
    late = _no_answer(agent_tools_src, attempts=5, start="2026-11-26T13:50:00.000Z")
    assert late["_lead"]["Nächster Versuch"] == "2026-11-26T15:20:00.000Z"
    assert late["_lead"]["Slot"] == 2
    # passt der Abstand nicht mehr ins Fenster, dann am nächsten Anruftag im selben Fenster
    over = _no_answer(agent_tools_src, attempts=5, start="2026-11-26T15:30:00.000Z")
    assert _between(
        over["_lead"]["Nächster Versuch"],
        "2026-11-27T14:00:00.000Z",
        "2026-11-27T15:03:00.000Z",
    )


def test_no_answer_skips_blocked_days(agent_tools_src: str) -> None:
    # Mo 30.11. gesperrt -> übernächster Werktag nach Do ist Di 01.12.
    lead = _no_answer(agent_tools_src, attempts=2, sperrtage="2026-11-30")["_lead"]
    assert lead["Nächster Versuch"].startswith("2026-12-01T")


def test_no_answer_makes_lead_inactive_after_three_cycles(agent_tools_src: str) -> None:
    assert "Wählbar" not in _no_answer(agent_tools_src, attempts=11)["_lead"]

    out = _no_answer(agent_tools_src, attempts=12)
    lead = out["_lead"]
    assert lead["Wählbar"] is False
    assert lead["Slot"] is None
    assert lead["Status"] == "inactive"
    assert "Nach 12 Versuchen" in lead["Fehlernotiz"]
    assert "Nächster Versuch" not in lead
    assert out["_response"]["data"]["next_attempt"] is None

    # ein kleinerer Config-Wert begrenzt früher; ein größerer hebt die 3 Zyklen nicht auf
    assert _no_answer(agent_tools_src, attempts=5, max_attempts="5")["_lead"]["Wählbar"] is False
    assert _no_answer(agent_tools_src, attempts=12, max_attempts="50")["_lead"]["Wählbar"] is False

    # ein weiter fortgeschrittener Lead behält seinen Status und wird nur gesperrt
    offer = _no_answer(agent_tools_src, attempts=12, status="proposal_pending")["_lead"]
    assert offer["Wählbar"] is False
    assert "Status" not in offer


def test_validate_request_accepts_inbound_agent(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Validate request")

    def call(agent: str) -> dict[str, Any]:
        data = {
            "tool": "get_packages",
            "call_id": "call-TEST-0001",
            "lead_id": "recTESTLEAD000001",
            "agent": agent,
            "seq": 1,
            "args": {},
        }
        headers = {"idempotency-key": "call-TEST-0001:get_packages:1"}
        return first_json(run_node(code, input_json={"headers": headers, "body": data}))

    assert call("stepsales-inbound")["valid"] is True
    assert call("stepsales-other")["valid"] is False


def test_mail_blocks_missing_signature_and_duplicate_planned(mail_src: str) -> None:
    code = extract_js(mail_src, "Render mail")
    start = {
        "zweck": "offer",
        "lead_id": "recTESTLEAD000001",
        "empfaenger": "anna@example.invalid",
        "fu_id": "call-TEST-0001:send_followup:3",
        "angebot_id": "recOFFER000000001",
        "vars": {
            "paket": "Paket M",
            "leistungen": "Portale",
            "endpreis": "1.415,50 €",
            "gueltig_bis": "03.12.2026",
        },
    }
    template = {
        "id": "recTPL00000000001",
        "Betreff": "Angebot für {{firma}}",
        "Text": "Preis {{endpreis}}\n{{signatur}}",
        "Aktiv": True,
    }
    missing = first_json(
        run_node(
            code,
            nodes={
                "Start": [start],
                "Load config": config_rows(
                    test_mode="true",
                    mail_dienst="gmail",
                    absender_name="Lena Berger",
                    mail_signatur="",
                ),
                "Find template": [template],
                "Find existing follow-up": [],
                "Get lead": [dict(LEAD)],
            },
        )
    )
    assert missing["_action"] == "block"
    assert missing["_response"]["error"]["code"] == "placeholder_missing"

    sending = first_json(
        run_node(
            code,
            nodes={
                "Start": [start],
                "Load config": config_rows(
                    test_mode="true", mail_dienst="gmail", mail_signatur="Lena"
                ),
                "Find template": [template],
                "Find existing follow-up": [
                    {
                        "id": "recFU000000000001",
                        "FU-ID": start["fu_id"],
                        "Status": "planned",
                        "Geplant für": "2026-11-26T09:58:00.000+01:00",
                    }
                ],
                "Get lead": [dict(LEAD)],
            },
        )
    )
    assert sending["_action"] == "done"
    assert sending["_response"]["data"]["status"] == "sending"

    sent = first_json(
        run_node(
            code,
            nodes={
                "Start": [start],
                "Load config": config_rows(
                    test_mode="true",
                    mail_dienst="gmail",
                    mail_signatur="Lena",
                    reply_to="info@stepsales.net",
                    absender_adresse="noreply@stepsales.net",
                    absender_name="Lena Berger | StepSales",
                ),
                "Find template": [template],
                "Find existing follow-up": [],
                "Get lead": [dict(LEAD)],
            },
        )
    )
    assert sent["_action"] == "send"
    assert sent["_reply_to"] == "info@stepsales.net"
    assert sent["_from"] == "noreply@stepsales.net"

    mime_code = extract_js(mail_src, "Build MIME")
    raw = first_json(run_node(mime_code, nodes={"Render mail": [sent]}))["raw"]
    msg = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8")
    head, _, body = msg.partition("\r\n\r\n")
    assert 'From: "Lena Berger | StepSales" <noreply@stepsales.net>' in head
    assert "Reply-To: info@stepsales.net" in head
    assert "To: anna@example.invalid" in head
    assert "Subject: =?UTF-8?B?" in head  # "für" ist nicht ASCII
    assert "Preis 1.415,50 €" in base64.b64decode(body).decode("utf-8")

    no_sender = first_json(
        run_node(
            code,
            nodes={
                "Start": [start],
                "Load config": config_rows(
                    test_mode="true", mail_dienst="gmail", mail_signatur="Lena"
                ),
                "Find template": [template],
                "Find existing follow-up": [],
                "Get lead": [dict(LEAD)],
            },
        )
    )
    assert no_sender["_response"]["error"]["code"] == "sender_missing"


def test_missed_second_call_done_if_held_else_rescheduled(reconcile_src: str) -> None:
    code = extract_js(reconcile_src, "Build missed updates")
    appt = {
        "id": "recTERMIN00000001",
        "Start": "2026-11-26T08:00:00.000Z",
        "Lead": ["recTESTLEAD000001"],
    }
    missed = first_json(
        run_node(
            code,
            nodes={"Find missed appointments": [appt], "Find second calls": []},
        )
    )
    assert missed["Status"] == "rescheduled"
    held = first_json(
        run_node(
            code,
            nodes={
                "Find missed appointments": [appt],
                "Find second calls": [
                    {
                        "id": "recCALL0000000002",
                        "Lead": ["recTESTLEAD000001"],
                        "Start": "2026-11-26T07:50:00.000Z",
                        "Ergebnis": "offer_promised",
                    }
                ],
            },
        )
    )
    assert held["Status"] == "done"


def test_agent_literals_are_valid_airtable_choices() -> None:
    schema = _schema()
    allowed_outcomes = _choices(schema, "Anrufe", "Ergebnis")
    missing = (set(get_args(Outcome)) | TECHNICAL_OUTCOMES) - allowed_outcomes
    assert not missing, sorted(missing)
    extra_obj = set(get_args(Objection)) - _choices(schema, "Leads", "Einwand-Typ") - {"none"}
    assert not extra_obj, sorted(extra_obj)
    names = set(AGENT_NAMES.values())
    assert names == _choices(schema, "Leads", "Agent")
    assert names | {INBOUND_AGENT_NAME} == _choices(schema, "Anrufe", "Agent")


def test_luxon_is_a_test_only_dependency() -> None:
    pkg = json.loads((N8N_DIR / "package.json").read_text(encoding="utf-8"))
    assert "dependencies" not in pkg or not pkg["dependencies"]
    assert "luxon" in pkg["devDependencies"]
    assert SRC_DIR.exists()


@pytest.mark.parametrize(
    ("testdaten", "eligibility", "reserved"),
    [
        (True, None, True),  # Testdaten bleiben wählbar (nur interne Nummern)
        (False, "eligible", True),
        (False, None, False),  # leer = nicht anrufbar (fail-closed)
        (False, "blocked", False),
        (False, "needs_review", False),
    ],
)
def test_verify_requires_eligibility(
    dispatcher_src: str, testdaten: bool, eligibility: str | None, reserved: bool
) -> None:
    code = extract_js(dispatcher_src, "Verify and reserve")
    lead: dict[str, Any] = {
        "id": "recTESTLEAD000001",
        "Wählbar": True,
        "DNC": False,
        "Testdaten": testdaten,
        "Telefon": "+4930123456789",
        "Versuche": 0,
    }
    if eligibility:
        lead["Eligibility Status"] = eligibility
    nodes = {
        "Gate": [
            {
                "test_only": False,
                "retry_hours": 24,
                "started_at": "2026-11-26T09:00:00.000Z",
                "settle_seconds": 8,
            }
        ],
        "Select calls": [
            {
                "lead_id": "recTESTLEAD000001",
                "phone": "+4930123456789",
                "room": "call-TESTLEAD000001-abc123",
                "attempts": 1,
                "reserve_until": "2026-11-26T09:20:00.000Z",
                "selected_at": "2026-11-26T09:00:00.000Z",
                "agent": "stepsales-gemini",
                "agent_was_set": False,
            }
        ],
    }
    result = run_node(code, nodes=nodes, input_json=lead)
    assert (len(result) == 1) is reserved


def test_find_eligible_formula_requires_eligibility(dispatcher_src: str) -> None:
    assert "OR({Testdaten}, {Eligibility Status}='eligible')" in dispatcher_src


def test_import_stichprobe_dedupe_and_not_dialable() -> None:
    code = extract_js(load_src("import-stichprobe.ts"), "Dubletten entfernen")
    sample = [
        {
            "quelle": "stepstone",
            "firma": "TEST Muster GmbH",
            "titel": "Buchhalter",
            "telefon_gefunden": "030 0000001",
            "anzeigen_datum": "2026-11-20",
        },
        {
            "quelle": "indeed",
            "firma": "TEST Muster",
            "titel": "Controller",
            "telefon_gefunden": "+49 30 0000002",
            "anzeigen_datum": "2026-11-21",
        },
        {
            "quelle": "stepstone",
            "firma": "TEST Alt GmbH & Co. KG",
            "titel": "Sachbearbeiter",
            "telefon_gefunden": "+49 30 0000003",
        },
        {
            "quelle": "stepstone",
            "firma": "TEST Ohne Nummer GmbH",
            "titel": "Assistenz",
            "telefon_gefunden": "",
        },
    ]
    leads = [{"id": "recTESTLEAD000001", "Firma": "TEST Alt GmbH"}]
    result = run_node(code, nodes={"Stichprobe lesen": sample, "Alle Leads lesen": leads})
    rows = [item["json"] for item in result]
    assert len(rows) == 1  # same company merged, known company skipped, no phone skipped
    row = rows[0]
    assert row["Wählbar"] is False and row["Status"] == "new"
    assert row["Telefon"].startswith("+49")
    assert "stepstone" in row["Notizen Team"] and "indeed" in row["Notizen Team"]
    stats = row["_stats"]
    assert (
        stats["zusammengefasst"] == 1 and stats["schon_in_leads"] == 1 and stats["ohne_nummer"] == 1
    )


# --- Ticket #59: Sofort-Lauf, Obergrenze der Leitungen, Reservierung ohne Doppelwahl (ADR-0020) ---

DISPATCHER_ID = "24V2NkLhWgBrSgWW"
RUN_START = "2026-11-26T09:00:00.000Z"  # = NOW in UTC


def _at(seconds: float) -> str:
    """Zeitpunkt n Sekunden nach Laufbeginn, als ISO-Zeit für den eingefrorenen Test-Takt."""
    from datetime import UTC, datetime, timedelta

    start = datetime(2026, 11, 26, 9, 0, 0, tzinfo=UTC)
    return (start + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def _gate_values(**cfg: str) -> dict[str, str]:
    values = {
        "dial_enabled": "true",
        "timezone": "Europe/Berlin",
        "call_days": "1,2,3,4,5",
        "call_window_start": "09:00",
        "call_window_end": "17:00",
        "livekit_api_key": "APItestkey01",
        "test_mode": "true",
        "anzeigenummer": "STEP-1",
    }
    values.update(cfg)
    return values


@pytest.mark.parametrize(
    ("cfg", "expected", "limit"),
    [
        ({}, 1, 3),  # Standard: 1 Leitung, Obergrenze 3
        ({"max_parallel_calls": "3"}, 3, 3),
        ({"max_parallel_calls": "5"}, 3, 3),  # Wunsch über der Obergrenze wird gedeckelt
        ({"max_parallel_calls": "5", "max_parallel_hard_limit": "10"}, 5, 10),
        ({"max_parallel_calls": "40", "max_parallel_hard_limit": "50"}, 20, 20),  # nie über 20
        ({"max_parallel_calls": "0"}, 0, 3),
        ({"max_parallel_calls": "2", "max_parallel_hard_limit": "0"}, 0, 0),
        ({"max_parallel_calls": "-4"}, 0, 3),
        ({"max_parallel_calls": "viele"}, 1, 3),  # unlesbar → Standard, nicht unbegrenzt
        ({"max_parallel_calls": "3", "max_parallel_hard_limit": "x"}, 3, 3),
        ({"max_parallel_calls": "2.9"}, 2, 3),
    ],
)
def test_gate_caps_lines_at_hard_limit(
    dispatcher_src: str, cfg: dict[str, str], expected: int, limit: int
) -> None:
    code = extract_js(dispatcher_src, "Gate")
    out = first_json(
        run_node(
            code,
            nodes={
                "Load config": config_rows(**_gate_values(**cfg)),
                "Find offerable channels": [{"id": "recKANAL000000001", "Kanal": "TEST Kanal"}],
            },
        )
    )
    assert out["max_parallel"] == expected
    assert out["max_parallel_hard_limit"] == limit
    assert out["max_parallel"] <= out["max_parallel_hard_limit"] <= 20
    # Wartezeit hängt nur an der Leitungszahl, damit gleichzeitige Läufe dieselbe verwenden.
    assert out["settle_seconds"] == max(8, 4 + 2 * expected)
    assert out["started_at"] == RUN_START


def _selection(lead_id: str, room: str, **extra: Any) -> dict[str, Any]:
    sel = {
        "lead_id": lead_id,
        "phone": "+4930123456789",
        "room": room,
        "agent": "stepsales-gemini",
        "agent_was_set": False,
        "attempts": 1,
        "reserve_until": "2026-11-26T09:20:00.000Z",
        "selected_at": RUN_START,
        **SEL_CAMPAIGN,
    }
    sel.update(extra)
    return sel


def _fresh_lead(lead_id: str = "recTESTLEAD000001") -> dict[str, Any]:
    return {
        "id": lead_id,
        "Wählbar": True,
        "DNC": False,
        "Testdaten": True,
        "Telefon": "+4930123456789",
        "Versuche": 0,
        "Firma": "TEST Musterbau GmbH",
        "Kampagne": [SEL_CAMPAIGN["campaign_record_id"]],
    }


def _gate_run(max_parallel: int = 1) -> dict[str, Any]:
    return {
        "test_only": True,
        "retry_hours": 24,
        "max_parallel": max_parallel,
        "started_at": RUN_START,
        "settle_seconds": max(8, 4 + 2 * max_parallel),
    }


def _verify(src: str, lead: dict[str, Any], sel: dict[str, Any], *, at: float = 1) -> list[Any]:
    return run_node(
        extract_js(src, "Verify and reserve"),
        nodes={"Gate": [_gate_run()], "Select calls": [sel]},
        input_json=lead,
        now=_at(at),
    )


SWITCH_ON = [{"id": "recCFG00000001", "Schlüssel": "dial_enabled", "Wert": "true"}]


def _confirm(
    src: str,
    table: list[dict[str, Any]],
    sel: dict[str, Any],
    *,
    at: float = 10,
    max_parallel: int = 1,
    switch: list[dict[str, Any]] | None = None,
) -> list[str]:
    result = run_node(
        extract_js(src, "Confirm reservation"),
        nodes={
            "Read reservations": table,
            "Gate": [_gate_run(max_parallel)],
            "Select calls": [sel],
            "Re-check kill switch": SWITCH_ON if switch is None else switch,
        },
        now=_at(at),
    )
    return [item["json"]["id"] for item in result]


def test_verify_writes_run_token(dispatcher_src: str) -> None:
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    update = first_json(_verify(dispatcher_src, _fresh_lead(), sel))
    assert update["Reservierung"] == "call-TESTLEAD000001-runA"
    assert update["Reserviert bis"] == sel["reserve_until"]
    assert update["Versuche"] == 1


@pytest.mark.parametrize("raw", ["+49 (0)30 123456789", "+49 030 123456789"])
def test_verify_reads_trunk_zero_like_select_calls(dispatcher_src: str, raw: str) -> None:
    # #533: "Verify and reserve" liest die Nummer wie "Select calls" (sonst fällt der Lead raus).
    lead = _fresh_lead() | {"Telefon": raw}
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    assert first_json(_verify(dispatcher_src, lead, sel))["Versuche"] == 1


@pytest.mark.parametrize("last_writer", ["A", "B"])
def test_two_runs_on_same_lead_dial_exactly_once(dispatcher_src: str, last_writer: str) -> None:
    """Takt (A) und Sofort-Lauf (B) lesen denselben freien Lead und reservieren beide.
    Airtable behält den zuletzt geschriebenen Stand. Genau ein Lauf darf wählen."""
    lead = _fresh_lead()
    sels = {
        "A": _selection(lead["id"], "call-TESTLEAD000001-runA"),
        "B": _selection(lead["id"], "call-TESTLEAD000001-runB"),
    }
    # Beide prüfen den Stand von vor dem Schreiben des jeweils anderen.
    writes = {name: first_json(_verify(dispatcher_src, lead, sel)) for name, sel in sels.items()}
    order = ["B", "A"] if last_writer == "A" else ["A", "B"]
    stored = dict(lead)
    for name in order:
        stored.update(writes[name])

    confirmed = {name: _confirm(dispatcher_src, [stored], sel) for name, sel in sels.items()}
    assert confirmed[last_writer] == [lead["id"]]
    other = "B" if last_writer == "A" else "A"
    assert confirmed[other] == []


def test_second_run_after_reservation_does_not_reserve(dispatcher_src: str) -> None:
    lead = _fresh_lead()
    sel_a = _selection(lead["id"], "call-TESTLEAD000001-runA")
    stored = {**lead, **first_json(_verify(dispatcher_src, lead, sel_a))}
    sel_b = _selection(lead["id"], "call-TESTLEAD000001-runB")
    assert _verify(dispatcher_src, stored, sel_b) == []


def _reserved(lead_id: str, room: str, written_at: float) -> dict[str, Any]:
    return {
        **_fresh_lead(lead_id),
        "Reserviert bis": "2026-11-26T09:20:00.000Z",
        "Reservierung": room,
        "Letzter Versuch": _at(written_at),
        "Versuche": 1,
        "Agent": "stepsales-gemini",
    }


def test_two_runs_on_different_leads_never_exceed_line_count(dispatcher_src: str) -> None:
    """Jeder Lauf sah eine freie Leitung und hat einen anderen Lead reserviert.
    Bei einer Leitung darf nur die ältere Reservierung wählen, bei zwei beide."""
    table = [
        _reserved("recTESTLEAD000002", "call-TESTLEAD000002-runB", written_at=1.4),
        _reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1.1),
    ]
    sel_a = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    sel_b = _selection("recTESTLEAD000002", "call-TESTLEAD000002-runB")

    one_line = _confirm(dispatcher_src, table, sel_a) + _confirm(dispatcher_src, table, sel_b)
    assert one_line == ["recTESTLEAD000001"]
    # Reihenfolge der Zeilen aus Airtable ändert die Entscheidung nicht.
    flipped = list(reversed(table))
    assert _confirm(dispatcher_src, flipped, sel_a) + _confirm(dispatcher_src, flipped, sel_b) == [
        "recTESTLEAD000001"
    ]
    two_lines = _confirm(dispatcher_src, table, sel_a, max_parallel=2) + _confirm(
        dispatcher_src, table, sel_b, max_parallel=2
    )
    assert sorted(two_lines) == ["recTESTLEAD000001", "recTESTLEAD000002"]


def test_running_call_keeps_its_line(dispatcher_src: str) -> None:
    running = _reserved("recTESTLEAD000009", "call-TESTLEAD000009-old", written_at=-300)
    mine = _reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1)
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    assert _confirm(dispatcher_src, [mine, running], sel) == []
    assert _confirm(dispatcher_src, [mine, running], sel, max_parallel=2) == ["recTESTLEAD000001"]


@pytest.mark.parametrize(
    "change",
    [
        {"Reservierung": "call-TESTLEAD000001-other"},
        {"Reservierung": None},
        {"Versuche": 2},
        {"Agent": "stepsales-gptlive"},
        {"Reserviert bis": "2026-11-26T09:25:00.000Z"},
        {"Reserviert bis": None},
        {"Reserviert bis": "2026-11-26T08:59:00.000Z"},  # schon abgelaufen
    ],
)
def test_confirm_rejects_anything_but_own_reservation(
    dispatcher_src: str, change: dict[str, Any]
) -> None:
    row = {**_reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1), **change}
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    assert _confirm(dispatcher_src, [row], sel) == []


def test_slow_or_unwaited_run_does_not_dial(dispatcher_src: str) -> None:
    row = _reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1)
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    # Eine Leitung: Wartezeit 8 Sekunden.
    assert _confirm(dispatcher_src, [row], sel, at=8) == ["recTESTLEAD000001"]
    assert _confirm(dispatcher_src, [row], sel, at=16) == ["recTESTLEAD000001"]
    assert _confirm(dispatcher_src, [row], sel, at=16.5) == []  # länger als doppelte Wartezeit
    assert _confirm(dispatcher_src, [row], sel, at=7) == []  # Wartezeit nicht eingehalten
    # Schon vor dem Schreiben zu langsam: nichts reservieren.
    assert _verify(dispatcher_src, _fresh_lead(), sel, at=4) != []
    assert _verify(dispatcher_src, _fresh_lead(), sel, at=4.5) == []


@pytest.mark.parametrize(
    "switch",
    [
        [{"id": "recCFG00000001", "Schlüssel": "dial_enabled", "Wert": "false"}],
        [{"id": "recCFG00000001", "Schlüssel": "dial_enabled", "Wert": ""}],
        [{"id": "recCFG00000001", "Schlüssel": "dial_enabled"}],
        [{"id": "recCFG00000002", "Schlüssel": "test_mode", "Wert": "true"}],
        [{}],  # Airtable liefert nichts (alwaysOutputData)
        [],
    ],
)
def test_kill_switch_during_wait_stops_the_run(
    dispatcher_src: str, switch: list[dict[str, Any]]
) -> None:
    row = _reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1)
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    assert _confirm(dispatcher_src, [row], sel) == ["recTESTLEAD000001"]
    assert _confirm(dispatcher_src, [row], sel, switch=switch) == []


def test_reservation_fails_closed_without_run_start(dispatcher_src: str) -> None:
    # #519: Das Zeitbudget beginnt am Ende der Auswahl; fehlt der Zeitpunkt, wird nicht reserviert.
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA")
    sel.pop("selected_at")
    nodes = {"Gate": [_gate_run()], "Select calls": [sel]}
    assert (
        run_node(
            extract_js(dispatcher_src, "Verify and reserve"), nodes=nodes, input_json=_fresh_lead()
        )
        == []
    )
    row = _reserved("recTESTLEAD000001", "call-TESTLEAD000001-runA", written_at=1)
    assert (
        run_node(
            extract_js(dispatcher_src, "Confirm reservation"),
            nodes={"Read reservations": [row], "Re-check kill switch": SWITCH_ON, **nodes},
            now=_at(10),
        )
        == []
    )


def test_select_calls_gives_each_run_its_own_token(dispatcher_src: str) -> None:
    code = extract_js(dispatcher_src, "Select calls")
    gate = {
        "max_parallel": 1,
        "max_call_seconds": 600,
        "ab_split": 50,
        "retry_slots": "",
        "timezone": "Europe/Berlin",
    }
    nodes = with_campaign(
        {
            "Gate": [gate],
            "Find active calls": [],
            "Find eligible leads": [_fresh_lead()],
            "Find due appointments": [],
        }
    )
    rooms = {first_json(run_node(code, nodes=nodes))["room"] for _ in range(3)}
    assert len(rooms) == 3
    assert all(room.startswith("call-TESTLEAD000001-") for room in rooms)
    # Leitungszahl 0 wählt nichts.
    nodes["Gate"] = [{**gate, "max_parallel": 0}]
    assert run_node(code, nodes=nodes) == []


def test_dispatcher_runs_on_tick_and_on_call_end(dispatcher_src: str) -> None:
    # Der Takt bleibt als Sicherheitsnetz unverändert.
    assert "expression: '*/2 8-17 * * 1-5'" in dispatcher_src
    assert "type: 'n8n-nodes-base.executeWorkflowTrigger'" in dispatcher_src
    chain = dispatcher_src[dispatcher_src.index("export default workflow(") :]
    assert ".add(every2min)\n  .to(loadConfig)" in chain
    assert ".add(onCallEnded)\n  .to(loadConfig)" in chain
    order = [
        ".to(gate)",
        ".to(selectCalls)",
        ".to(reread)",
        ".to(verify)",
        ".to(reserve)",
        ".to(settle)",
        ".to(recheckSwitch)",
        ".to(readReservations)",
        ".to(confirm)",
        ".to(findFirstCall)",
        ".to(buildDispatch)",
        ".to(createCall)",
        ".to(signToken)",
        ".to(dispatch)",
    ]
    positions = [chain.index(step) for step in order]
    assert positions == sorted(positions)
    # Gewählt wird nur, was die Bestätigung durchlässt.
    assert "$('Confirm reservation').all()" in extract_js(dispatcher_src, "Build dispatch")
    assert "Reservation confirmed?" not in dispatcher_src
    assert "{{ $('Gate').first().json.settle_seconds }}" in dispatcher_src


def test_read_reservations_returns_what_dispatch_needs(dispatcher_src: str) -> None:
    start = dispatcher_src.index("name: 'Read reservations'")
    block = dispatcher_src[start : dispatcher_src.index("const confirm = node(")]
    assert "filterByFormula: 'IS_AFTER({Reserviert bis}, NOW())'" in block
    fields = set(re.findall(r"'([^']+)'", block[block.index("fields: [") : block.index("] }")]))
    used = set(re.findall(r"lead\['([^']+)'\]", extract_js(dispatcher_src, "Build dispatch")))
    used |= set(re.findall(r"lead\['([^']+)'\]", extract_js(dispatcher_src, "Confirm reservation")))
    used |= {"Letzter Versuch"}
    assert used and used <= fields, used - fields


def test_outcome_refills_lines_without_blocking_the_agent(agent_tools_src: str) -> None:
    assert f"value: '{DISPATCHER_ID}'" in agent_tools_src
    readme = (N8N_DIR / "README.md").read_text(encoding="utf-8")
    assert DISPATCHER_ID in readme
    start = agent_tools_src.index("name: 'Outcome: refill lines'")
    block = agent_tools_src[start : agent_tools_src.index("const note = sticky(")]
    assert "workflowId: DISPATCH_WF" in block
    assert "waitForSubWorkflow: false" in block  # Antwort an den Agent wartet nicht
    assert "onError: 'continueRegularOutput'" in block  # Fehler ändert die Antwort nicht
    chain = agent_tools_src[agent_tools_src.index("export default workflow(") :]
    # Nur nach gespeichertem Ergebnis, wenn der Lead schon freigegeben ist.
    assert ".add(outcomeUpdateLead)\n  .to(outcomeRefill)" in chain
    # n8n lehnt eine Gruppe ab, aus deren Mitte eine Kante nach außen führt (#106).
    groups = chain[chain.index(".group(") :]
    assert "outcomeRefill" not in groups
    assert "'Reserviert bis': null" in extract_js(agent_tools_src, "Outcome: decide")


@pytest.mark.parametrize(
    ("split", "expected", "was_set"),
    [(100, "stepsales-gptlive", False), (50, "stepsales-gemini", True)],
)
def test_gemini_leads_move_to_gptlive_at_full_split(
    dispatcher_src: str, split: int, expected: str, was_set: bool
) -> None:
    # ADR-0021: Gemini nur noch als Non-Production-Deployment
    gate = {
        "max_parallel": 1,
        "max_call_seconds": 600,
        "ab_split": split,
        "timezone": "Europe/Berlin",
    }
    lead = {
        "id": "recGEMINILEAD0001",
        "Telefon": "+4930100000009",
        "Status": "new",
        "Agent": "stepsales-gemini",
    }
    result = run_node(
        extract_js(dispatcher_src, "Select calls"),
        nodes=with_campaign(
            {
                "Gate": [gate],
                "Find active calls": [],
                "Find due appointments": [],
                "Find eligible leads": [lead],
            }
        ),
        now="2026-11-26T10:00:00+01:00",
    )
    sel = first_json(result)
    assert (sel["agent"], sel["agent_was_set"]) == (expected, was_set)


def _channel_nodes(args: dict, aufschlag: str | None = "40") -> dict:
    req = dict(REQ)
    req["args"] = args
    return {
        "Validate request": [req],
        "Load config": config_rows(aufschlag_prozent=aufschlag) if aufschlag is not None else [],
        "Get lead": [dict(LEAD)],
        "Find call": [dict(CALL)],
        "List active channels": [
            {
                "id": "recK1",
                "Kanal": "StepStone",
                "Art": "Jobbörse",
                "Laufzeit Tage": 30,
                "Einkauf netto": 700,
                "Listenpreis SC": 1200,
                "Verkaufspreis netto": 980,
                "Empfehlen wenn": "Bürokräfte und kaufmännische Stellen. Bundesweit.",
                "Pitch (1 Satz)": "Die bekannteste Börse für Bürokräfte.",
            },
            {
                "id": "recK2",
                "Kanal": "Pflegejobs.de",
                "Art": "Fachportal",
                "Laufzeit Tage": 30,
                "Einkauf netto": 300,
                "Listenpreis SC": 500,
                "Verkaufspreis netto": 420,
                "Empfehlen wenn": "Pflege, Altenpflege, Krankenhaus.",
            },
            {
                "id": "recK3",
                "Kanal": "Nürnberger Jobs",
                "Art": "Regional",
                "Laufzeit Tage": 28,
                "Einkauf netto": 150,
                "Listenpreis SC": 250,
                "Verkaufspreis netto": 210,
                "Empfehlen wenn": "Stellen in Nürnberg und Franken.",
            },
            {
                "id": "recK4",
                "Kanal": "Kleinanzeigen Basis",
                "Art": "Basis",
                "Laufzeit Tage": 30,
                "Einkauf netto": 50,
                "Listenpreis SC": 90,
                "Verkaufspreis netto": 70,
                "Empfehlen wenn": "Kleines Budget, alle Branchen.",
            },
            {"id": "recK5", "Kanal": "BDKV", "Art": "Fachportal", "Einkauf netto": 0},
        ],
    }


def test_channels_ignore_markup_config(agent_tools_src: str) -> None:
    """#460: Config.aufschlag_prozent spielt keine Rolle mehr; der Preis kommt aus Airtable."""
    code = extract_js(agent_tools_src, "Channels result")
    for val in (None, "", "abc", "-5", "10", "40"):
        data = first_json(
            run_node(code, nodes=_channel_nodes({"branche": "Pflege", "region": "Berlin"}, val))
        )
        assert data["ok"] is True, val
        preise = {k["kanal_id"]: k["preis_netto"] for k in data["data"]["kanaele"]}
        assert preise["recK2"] == 420, val


@pytest.mark.parametrize(
    "row",
    [
        {"Verkaufspreis netto": 693},  # unter Einkauf (700) → nie anbieten
        {"Verkaufspreis netto": None},  # ohne Verkaufspreis
        {"Verkaufspreis netto": 0},
        {"Listenpreis SC": None},  # ohne Marktpreis
        {"Einkauf netto": None},
    ],
)
def test_channels_skip_channel_without_valid_sale_price(agent_tools_src: str, row: dict) -> None:
    """#460: anbietbar nur mit Einkauf > 0, Marktpreis > 0 und Verkaufspreis >= Einkauf."""
    code = extract_js(agent_tools_src, "Channels result")
    nodes = _channel_nodes({"branche": "Büro", "region": "Köln"})
    nodes["List active channels"] = [dict(nodes["List active channels"][0], **row)]
    data = first_json(run_node(code, nodes=nodes))
    assert data["ok"] is False and data["error"]["code"] == "no_channels"


def test_channels_rank_price_and_hide_purchase(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Channels result")
    data = first_json(
        run_node(code, nodes=_channel_nodes({"branche": "Altenpflege", "region": "Nürnberg"}))
    )
    assert data["ok"] is True
    kanaele = data["data"]["kanaele"]
    assert len(kanaele) == 3
    # Fachportal und Regionalportal passen gleich gut; bei Gleichstand zuerst der günstigere
    assert [k["kanal_id"] for k in kanaele[:2]] == ["recK3", "recK2"]
    assert kanaele[1]["preis_netto"] == 420  # Verkaufspreis netto aus Airtable
    assert "recK5" not in {k["kanal_id"] for k in kanaele}  # 0 € wird nie angeboten
    text = json.dumps(data)
    for secret in ("Einkauf", "Listenpreis", "Verkaufspreis", "700", "1200", "500"):
        assert secret not in text


def test_channels_respect_budget(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Channels result")
    data = first_json(
        run_node(code, nodes=_channel_nodes({"branche": "Büro", "region": "Köln", "budget": 250}))
    )
    assert all(k["preis_netto"] <= 250 for k in data["data"]["kanaele"])
    none = first_json(
        run_node(code, nodes=_channel_nodes({"branche": "Büro", "region": "Köln", "budget": 20}))
    )
    assert none["data"]["kanaele"] == []
    assert none["data"]["guenstigster"]["kanal_id"] == "recK4"
    bad = first_json(
        run_node(code, nodes=_channel_nodes({"branche": "Büro", "region": "Köln", "budget": -1}))
    )
    assert bad["error"]["code"] == "invalid_budget"


def test_channels_regional_portal_only_for_its_region(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Channels result")
    data = first_json(
        run_node(code, nodes=_channel_nodes({"branche": "Büro", "region": "Hamburg"}))
    )
    ids = [k["kanal_id"] for k in data["data"]["kanaele"]]
    assert ids[0] == "recK1"
    assert "recK3" not in ids  # Nürnberger Portal passt nicht zu Hamburg


def test_channels_price_is_sale_price_exactly(agent_tools_src: str) -> None:
    """#460: n8n rechnet nicht; der Verkaufspreis gilt genau so, wie er in Airtable steht."""
    code = extract_js(agent_tools_src, "Channels result")
    nodes = _channel_nodes({"branche": "Büro", "region": "Köln"}, "10")
    nodes["List active channels"][0]["Verkaufspreis netto"] = 989.99
    data = first_json(run_node(code, nodes=nodes))
    preise = {k["kanal_id"]: k["preis_netto"] for k in data["data"]["kanaele"]}
    assert preise["recK1"] == 989.99  # nicht 770 (Einkauf + 10 %)


def test_channels_short_branche_matches_word_start_only(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Channels result")
    nodes = _channel_nodes({"branche": "IT", "region": "Köln"})
    nodes["List active channels"].append(
        {
            "id": "recK6",
            "Kanal": "Heise Jobs",
            "Art": "Fachportal",
            "Einkauf netto": 400,
            "Listenpreis SC": 700,
            "Verkaufspreis netto": 560,
            "Empfehlen wenn": "IT-Fachkräfte und Entwickler.",
        }
    )
    data = first_json(run_node(code, nodes=nodes))
    assert data["data"]["kanaele"][0]["kanal_id"] == "recK6"


def test_channels_never_offer_regional_portal_outside_region(agent_tools_src: str) -> None:
    code = extract_js(agent_tools_src, "Channels result")
    nodes = _channel_nodes({"branche": "Büro", "region": "Hamburg"})
    nodes["List active channels"] = [
        row for row in nodes["List active channels"] if row["id"] in ("recK3", "recK4")
    ]
    data = first_json(run_node(code, nodes=nodes))
    assert [k["kanal_id"] for k in data["data"]["kanaele"]] == ["recK4"]
    nodes["List active channels"] = [
        row for row in nodes["List active channels"] if row["id"] == "recK3"
    ]
    only_regional = first_json(run_node(code, nodes=nodes))
    assert only_regional["ok"] is False and only_regional["error"]["code"] == "no_channels"


def test_offer_mail_lists_channel_positions(agent_tools_src: str) -> None:
    """#136 Schritt 5: Angebotsmail nennt bei Kanal-Angeboten jeden Kanal mit Laufzeit und Preis."""
    js = extract_js(agent_tools_src, "Follow-up: prepare")
    pos = [
        {"kanal_id": "recK1", "name": "StepStone", "laufzeit_tage": 30, "preis_netto": 980},
        {
            "kanal_id": "recK4",
            "name": "Kleinanzeigen Basis",
            "laufzeit_tage": None,
            "preis_netto": 70,
        },
        {"kanal_id": "recK6", "name": "Portal 60 Tage", "laufzeit_tage": 60, "preis_netto": 630},
    ]
    offer = {
        "id": "recOFFER000000001",
        "Angebot-ID": REQ["key"],
        "Lead": [LEAD["id"]],
        "Status": "draft",
        "Endpreis": 1050,
        "Gültig bis": "2026-12-03",
        "Positionen": json.dumps(pos),
    }
    req = dict(
        REQ,
        tool="send_followup",
        args={
            "followup_type": "offer",
            "offer_id": REQ["key"],
            "email": "anna@example.invalid",
            "email_confirmed": True,
        },
    )
    nodes = {
        "Validate request": [req],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Get lead": [dict(LEAD)],
        "Find call": [dict(CALL)],
        "Follow-up: find offer": [offer],
        "Follow-up: list packages": [],
    }
    out = first_json(run_node(js, nodes=nodes))
    assert out["_action"] == "send"
    assert out["vars"]["paket"] == "StepStone + Kleinanzeigen Basis + Portal 60 Tage"
    lines = out["vars"]["leistungen"].strip().splitlines()
    assert lines[0].startswith("- StepStone, 30 Tage: 980,00") and lines[0].endswith("netto")
    assert lines[1].startswith("- Kleinanzeigen Basis: 70,00")
    assert lines[2].startswith("- Portal 60 Tage: 630,00")  # Laufzeit nicht doppelt


def test_reservation_budget_starts_at_selection_not_at_gate(dispatcher_src: str) -> None:
    """#519 (M5): Die acht Lese-Aufrufe vor der Auswahl zählen nicht gegen settle/2. Gate vor
    30 s, Auswahl vor 1 s: reservieren und bestätigen geht."""
    sel = _selection("recTESTLEAD000001", "call-TESTLEAD000001-runA", selected_at=_at(30))
    assert first_json(_verify(dispatcher_src, _fresh_lead(), sel, at=31))["Versuche"] == 1
    # Gemessen ab der Auswahl: nach settle/2 (4 s) ist es zu spät, wie bisher ab dem Gate.
    assert _verify(dispatcher_src, _fresh_lead(), sel, at=35) == []


# --- #522 (M14): Rabatt-Deckel als Zahl, nie über 100 %, Endpreis über 0 ---


def _offer_with(agent_tools_src: str, cap: str, max_rabatt: Any, **args: Any) -> dict[str, Any]:
    nodes = _offer_nodes(
        args={"package_id": "MULTI_M", "discount_reason": "Sofortentscheidung", **args}
    )
    nodes["Load config"] = config_rows(
        default_max_rabatt_prozent=cap, angebot_gueltig_tage="7", timezone="Europe/Berlin"
    )
    nodes["Offer: find package"] = [dict(PKG, **{"Max Rabatt": max_rabatt})]
    return first_json(run_node(extract_js(agent_tools_src, "Offer: calculate"), nodes=nodes))


@pytest.mark.parametrize(("cap", "allowed"), [("10,5", 10.5), ("10 %", 10), ("12", 12)])
def test_discount_cap_reads_comma_and_percent(
    agent_tools_src: str, cap: str, allowed: float
) -> None:
    ok = _offer_with(agent_tools_src, cap, None, discount_percent=allowed)
    assert ok["_action"] == "create", ok
    over = _offer_with(agent_tools_src, cap, None, discount_percent=allowed + 0.5)
    assert over["_response"]["error"]["code"] == "discount_too_high"


@pytest.mark.parametrize("cap", ["abc", "zehn", "NaN"])
def test_unreadable_cap_allows_no_discount(agent_tools_src: str, cap: str) -> None:
    """Vorher machte NaN den Deckel wirkungslos (d > NaN ist false): jeder Rabatt ging durch."""
    out = _offer_with(agent_tools_src, cap, None, discount_percent=50)
    assert out["_response"]["error"]["code"] == "discount_too_high"
    assert _offer_with(agent_tools_src, cap, None)["_action"] == "create"


def test_discount_never_reaches_100_percent(agent_tools_src: str) -> None:
    full = _offer_with(agent_tools_src, "10", 1.0, discount_percent=100)  # Max Rabatt 100 %
    assert full["_action"] == "reject"
    assert full["_response"]["error"]["code"] == "price_invalid"


@pytest.mark.parametrize("typo", [1.5, 10, -0.1])
def test_out_of_range_package_cap_allows_no_discount(agent_tools_src: str, typo: float) -> None:
    """Graphify, PR #539: „10“ statt 0,1 hieße 1000 %; das ist ein Tippfehler, kein Freibrief."""
    out = _offer_with(agent_tools_src, "10", typo, discount_percent=5)
    assert out["_response"]["error"]["code"] == "discount_too_high"


def test_package_cap_is_rounded_down(agent_tools_src: str) -> None:
    ok = _offer_with(agent_tools_src, "10", 0.1236, discount_percent=12.3)
    assert ok["_action"] == "create"
    over = _offer_with(agent_tools_src, "10", 0.1236, discount_percent=12.4)
    assert over["_response"]["error"]["code"] == "discount_too_high"


def test_package_list_shows_parsed_cap(agent_tools_src: str) -> None:
    nodes = {
        "Validate request": [dict(REQ)],
        "Load config": config_rows(default_max_rabatt_prozent="7,5"),
        "List active packages": [dict(PKG, **{"Max Rabatt": None})],
    }
    data = first_json(run_node(extract_js(agent_tools_src, "Packages result"), nodes=nodes))["data"]
    assert data["packages"][0]["max_rabatt_prozent"] == 7.5


def test_empty_package_cap_uses_default(agent_tools_src: str) -> None:
    """Graphify, PR #539: leeres „Max Rabatt“ gilt als nicht gesetzt (Standard 10 %)."""
    ok = _offer_with(agent_tools_src, "10", "", discount_percent=10)
    assert ok["_action"] == "create", ok


# Grenze des n8n-MCP-Werkzeugs update_workflow (gelesen 2026-12-21, #546)
GROUP_DESCRIPTION_MAX = 145


def _group_descriptions(text: str) -> list[tuple[str, str | None]]:
    """Name und entschlüsselte Beschreibung je `.group(`-Aufruf (ohne Beschreibung: None)."""
    out: list[tuple[str, str | None]] = []
    starts = [m.start() for m in re.finditer(r"\.group\(", text)]
    for i, start in enumerate(starts):
        segment = text[start : starts[i + 1] if i + 1 < len(starts) else len(text)]
        segment = segment[: _call_end(segment)]
        name = re.match(r"\.group\(\s*'([^']*)'", segment)
        desc = re.search(r"description:\s*'((?:[^'\\]|\\.)*)'", segment)
        assert name, segment[:80]
        out.append((name.group(1), _unescape_js(desc.group(1)) if desc else None))
    return out


def _call_end(segment: str) -> int:
    """Ende des `.group(`-Aufrufs: Klammer auf Tiefe 0; Text in Anführungszeichen zählt nicht."""
    depth, quote, i = 0, "", 0
    while i < len(segment):
        ch = segment[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = ""
        elif ch in "'\"`":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(segment)


def _unescape_js(raw: str) -> str:
    """Escapes eines JS-Strings auflösen (\\uXXXX, \\xXX, \\n, \\' usw.)."""
    simple = {"n": "\n", "t": "\t", "r": "\r"}

    def repl(m: re.Match[str]) -> str:
        code = m.group(1) or m.group(2)
        if code:
            return chr(int(code, 16))
        return simple.get(m.group(3), m.group(3))

    return re.sub(r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(.))", repl, raw)


def test_group_descriptions_fit_n8n_limit() -> None:
    """Längere Gruppenbeschreibungen lassen sich nicht nach n8n übernehmen.

    Quelltext und n8n liefen dann auseinander. Gezählt wird der Text, wie n8n ihn speichert
    (Escapes aufgelöst); jeder `.group(`-Aufruf wird einzeln betrachtet.
    """
    src = Path(__file__).resolve().parents[2] / "n8n" / "workflows" / "src"
    too_long = []
    for path in sorted(src.glob("*.ts")):
        for name, desc in _group_descriptions(path.read_text(encoding="utf-8")):
            if desc is not None and len(desc) > GROUP_DESCRIPTION_MAX:
                too_long.append(f"{path.name}: {name} ({len(desc)})")
    assert not too_long, too_long
    groups = _group_descriptions((src / "agent-tools.ts").read_text(encoding="utf-8"))
    assert len(groups) == 12 and all(d for _, d in groups)


def test_group_description_parser_handles_parens_and_escapes() -> None:
    text = (
        ".group('a', [x], { description: 'kurz (mit Klammer)' })\n"
        ".group('b', [f(y)], { description: 'it\\'s' })\n"
        ".group('c', [z])\n"
        ".group('d', [w], { description: 'Kan\\u00e4le \\x41' })\n"
        ".group('e', [v], { description: 'mit })-Zeichen' })\n"
        "const other = { description: 'gehört zu keiner Gruppe' };\n"
    )
    assert _group_descriptions(text) == [
        ("a", "kurz (mit Klammer)"),
        ("b", "it's"),
        ("c", None),
        ("d", "Kanäle A"),
        ("e", "mit })-Zeichen"),
    ]
