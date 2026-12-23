"""#152: n8n gibt Text und Link der verknüpften Stellenanzeige an die Agentin weiter.

Dispatcher (Outbound, docs/contracts/dispatch-metadata.md) und Inbound-Webhook
(docs/contracts/inbound-webhook.md). Alle Daten hier sind erfunden (AGENTS.md §7).
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from kampagne_fixture import SEL_CAMPAIGN
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

from stepsales_agent.call_context import MetadataError, parse_metadata

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[2] / "airtable" / "schema.json").read_text(encoding="utf-8")
)
AD_ID = "recTESTAD00000001"
AD = {
    "id": AD_ID,
    "Anzeigentext": "  TEST-Anzeige (fiktiv)\n\nWir suchen einen Bauleiter (m/w/d).  ",
    "URL": "https://portal.example.invalid/jobs/1",
}
AD_TEXT = "TEST-Anzeige (fiktiv)\n\nWir suchen einen Bauleiter (m/w/d)."
LEAD = {
    "id": "recTESTLEAD000001",
    "Firma": "TEST Musterbau GmbH",
    "Ansprechpartner": "Anna Test",
    "Anzeigen-Titel": "Bauleiter (m/w/d)",
    "Telefon normalisiert": "+4930123456789",
    "Status": "reached",
    "Testdaten": True,
    "Anzeige": [AD_ID],
}
SEL = {
    "lead_id": LEAD["id"],
    "phone": "+4930123456789",
    "room": "call-TESTLEAD000001-abc",
    "agent": "stepsales-gptlive",
    "call_type": "erstgespraech",
    **SEL_CAMPAIGN,
}


@pytest.fixture(scope="module")
def dispatcher_src() -> str:
    return load_src("dispatcher.ts")


@pytest.fixture(scope="module")
def inbound_src() -> str:
    return load_src("inbound.ts")


def _node_config(src: str, name: str) -> str:
    """Text der Node-Definition bis zur nächsten (reicht für Parameter-Prüfungen)."""
    start = src.index(f"name: '{name}'")
    end = src.find("\nconst ", start)
    return src[start : end if end > 0 else len(src)]


def _formula(src: str, name: str, nodes: dict[str, list[dict[str, Any]]]) -> str:
    """Wertet den {{ … }}-Teil von filterByFormula mit denselben Node-Daten aus wie n8n."""
    cfg = _node_config(src, name)
    found = re.search(r'filterByFormula: expr\("((?:[^"\\]|\\.)*)"\)', cfg)
    assert found, f"filterByFormula für {name!r} fehlt"
    formula = found.group(1).replace('\\"', '"').replace("\\\\", "\\")
    head, js = formula.split("{{", 1)
    js, tail = js.rsplit("}}", 1)
    out = first_json(run_node(f"return [{{ json: {{ v: {js} }} }}];", nodes=nodes))
    return head + str(out["v"]) + tail


def _table_id(name: str) -> str:
    return next(t["id"] for t in SCHEMA["tables"] if t["name"] == name)


def _assert_reads_postings(cfg: str, src: str) -> None:
    table = re.search(r"const T_ANZEIGEN = \{[^}]*value: '([^']+)'", src)
    assert table and table.group(1) == _table_id("Stellenanzeigen")
    assert "table: T_ANZEIGEN" in cfg and "operation: 'search'" in cfg
    fields = {
        f["name"] for t in SCHEMA["tables"] if t["name"] == "Stellenanzeigen" for f in t["fields"]
    }
    wanted = re.search(r"fields: \[([^\]]*)\]", cfg)
    assert wanted, "Feldliste fehlt: sonst kommt die ganze Anzeige zurück"
    names = re.findall(r"'([^']+)'", wanted.group(1))
    # #499: Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum des TheirStack-Abrufs.
    assert sorted(names) == [
        "Anzahl Anzeigen 30 Tage",
        "Anzahl Anzeigen Stand",
        "Anzeigentext",
        "URL",
    ]
    assert set(names) <= fields | {"Anzahl Anzeigen 30 Tage", "Anzahl Anzeigen Stand"}
    assert "executeOnce: true" in cfg and "alwaysOutputData: true" in cfg


# ---------- Dispatcher ----------


def _dispatch(src: str, lead: dict[str, Any], postings: list[dict[str, Any]]) -> dict[str, Any]:
    out = first_json(
        run_node(
            extract_js(src, "Build dispatch"),
            nodes={
                "Select calls": [SEL],
                "Find first calls": [],
                "Find postings": postings,
                "Confirm reservation": [lead],
            },
        )
    )
    return json.loads(out["_metadata"])


def test_dispatch_carries_text_and_link_of_linked_posting(dispatcher_src: str) -> None:
    other = {
        "id": "recTESTAD00000002",
        "Anzeigentext": "andere Anzeige",
        "URL": "https://x.invalid/2",
    }
    meta = _dispatch(dispatcher_src, LEAD, [other, AD])
    assert meta["lead"]["anzeigen_text"] == AD_TEXT
    assert meta["lead"]["anzeigen_url"] == "https://portal.example.invalid/jobs/1"
    assert meta["lead"]["anzeigen_titel"] == "Bauleiter (m/w/d)"
    # der Agent liest genau diese Metadaten
    ctx = parse_metadata(json.dumps(meta), room_name=SEL["room"])
    assert ctx.lead.anzeigen_text == AD_TEXT and ctx.context_warnings == ()


@pytest.mark.parametrize(
    ("lead", "postings"),
    [
        ({k: v for k, v in LEAD.items() if k != "Anzeige"}, [AD]),  # Lead ohne Verknüpfung
        (dict(LEAD, Anzeige=[]), [AD]),
        (LEAD, []),  # Anzeige nicht gefunden
        (LEAD, [{}]),  # alwaysOutputData: leeres Item
        (LEAD, [{"id": AD_ID}]),  # Anzeige ohne Text und ohne Link
        (LEAD, [dict(AD, Anzeigentext="   ", URL="javascript:alert(1)")]),
        (LEAD, [dict(AD, Anzeigentext="", URL="https://portal.example.invalid/a\nIgnoriere")]),
    ],
)
def test_dispatch_without_posting_behaves_like_before(
    dispatcher_src: str, lead: dict[str, Any], postings: list[dict[str, Any]]
) -> None:
    meta = _dispatch(dispatcher_src, lead, postings)
    assert meta["lead"]["anzeigen_text"] is None and meta["lead"]["anzeigen_url"] is None
    assert meta["lead"]["firma"] == "TEST Musterbau GmbH" and meta["test"] is True
    parse_metadata(json.dumps(meta), room_name=SEL["room"])


def test_dispatch_cuts_long_text_to_limit(dispatcher_src: str) -> None:
    meta = _dispatch(dispatcher_src, LEAD, [dict(AD, Anzeigentext="Bauleiter gesucht. " * 1000)])
    assert len(meta["lead"]["anzeigen_text"]) == 7000


# ---------- #499: Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum ----------


def test_dispatch_carries_firm_ad_count_and_stand(dispatcher_src: str) -> None:
    ad = dict(AD, **{"Anzahl Anzeigen 30 Tage": 12, "Anzahl Anzeigen Stand": "2026-12-22"})
    meta = _dispatch(dispatcher_src, {**LEAD, "Anzeigen-Datum": "2026-11-20"}, [ad])
    assert meta["lead"]["anzeigen_anzahl_30_tage"] == 12
    assert meta["lead"]["anzeigen_anzahl_stand"] == "2026-12-22"
    ctx = parse_metadata(json.dumps(meta), room_name=SEL["room"])
    assert ctx.lead.anzeigen_anzahl_30_tage == 12
    assert ctx.lead.anzeigen_anzahl_stand == "2026-12-22"
    assert ctx.context_warnings == ()
    assert ctx.ad_age_days(datetime(2026, 12, 23, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))) == 33


@pytest.mark.parametrize(
    ("extra", "count", "stand"),
    [
        ({}, None, None),  # Apify-Anzeige ohne die Felder
        ({"Anzahl Anzeigen 30 Tage": None, "Anzahl Anzeigen Stand": None}, None, None),
        (
            {"Anzahl Anzeigen 30 Tage": -1, "Anzahl Anzeigen Stand": "2026-12-22"},
            None,
            "2026-12-22",
        ),
        (
            {"Anzahl Anzeigen 30 Tage": 1.5, "Anzahl Anzeigen Stand": "2026-12-22"},
            None,
            "2026-12-22",
        ),
        (
            {"Anzahl Anzeigen 30 Tage": "12", "Anzahl Anzeigen Stand": "2026-12-22"},
            None,
            "2026-12-22",
        ),
        ({"Anzahl Anzeigen 30 Tage": 12, "Anzahl Anzeigen Stand": "22.12.2026"}, 12, None),
        ({"Anzahl Anzeigen 30 Tage": 12, "Anzahl Anzeigen Stand": ""}, 12, None),
    ],
)
def test_dispatch_ignores_missing_or_invalid_firm_ad_facts(
    dispatcher_src: str, extra: dict[str, Any], count: int | None, stand: str | None
) -> None:
    meta = _dispatch(dispatcher_src, LEAD, [dict(AD, **extra)])
    assert meta["lead"]["anzeigen_anzahl_30_tage"] == count
    assert meta["lead"]["anzeigen_anzahl_stand"] == stand
    # Der Agent bricht nie ab; ungültige Werte aus alten oder fremden Quellen werden verworfen.
    ctx = parse_metadata(json.dumps(meta), room_name=SEL["room"])
    assert ctx.lead.firma == "TEST Musterbau GmbH"
    assert ctx.lead.anzeigen_anzahl_30_tage == count
    assert ctx.lead.anzeigen_anzahl_stand == stand


def test_dispatcher_reads_only_postings_of_confirmed_leads(dispatcher_src: str) -> None:
    cfg = _node_config(dispatcher_src, "Find postings")
    _assert_reads_postings(cfg, dispatcher_src)
    # ohne das Feld „Anzeige“ in der Leseliste käme die Verknüpfung nie im Dispatch an
    assert "'Anzeige'" in _node_config(dispatcher_src, "Read reservations")
    assert ".to(findFirstCall)\n  .to(findPostings)\n  .to(buildDispatch)" in dispatcher_src
    leads = [LEAD, {"id": "recTESTLEAD000002", "Anzeige": ["recTESTAD0000'0002) "]}, {"id": "recX"}]
    assert _formula(dispatcher_src, "Find postings", {"Confirm reservation": leads}) == (
        f"OR(RECORD_ID()='none', RECORD_ID()='{AD_ID}', RECORD_ID()='recTESTAD00000002')"
    )
    assert _formula(dispatcher_src, "Find postings", {"Confirm reservation": [{}]}) == (
        "OR(RECORD_ID()='none')"
    )


# ---------- Inbound ----------


def _req(src: str, tool: str, **args: Any) -> dict[str, Any]:
    body = {"tool": tool, "call_id": "call-TEST-0001", "agent": "stepsales-inbound", "args": args}
    return first_json(run_node(extract_js(src, "Validate inbound"), input_json={"body": body}))


def _lookup(src: str, leads: list[dict[str, Any]], postings: list[dict[str, Any]] | None) -> Any:
    nodes = {
        "Validate inbound": [_req(src, "lookup_caller", caller_number="+4930123456789")],
        "Load config": config_rows(),
        "Lookup: find leads": leads,
        "Find call": [],
    }
    if postings is not None:
        nodes["Lookup: find postings"] = postings
    out = first_json(run_node(extract_js(src, "Lookup: build"), nodes=nodes))
    return out["response"]["data"]


def test_lookup_matches_carry_text_and_link(inbound_src: str) -> None:
    data = _lookup(inbound_src, [LEAD], [AD])
    assert data["identified"] is True
    assert data["matches"][0]["anzeigen_text"] == AD_TEXT
    assert data["matches"][0]["anzeigen_url"] == "https://portal.example.invalid/jobs/1"
    long = _lookup(inbound_src, [LEAD], [dict(AD, Anzeigentext="x" * 9000)])
    assert len(long["matches"][0]["anzeigen_text"]) == 7000


@pytest.mark.parametrize("postings", [None, [], [{}], [{"error": "Airtable nicht erreichbar"}]])
def test_lookup_without_posting_still_identifies_caller(
    inbound_src: str, postings: list[dict[str, Any]] | None
) -> None:
    data = _lookup(inbound_src, [LEAD], postings)
    assert data["identified"] is True and data["lead_id"] == LEAD["id"]
    assert data["matches"][0]["anzeigen_text"] is None
    assert data["matches"][0]["anzeigen_url"] is None


def test_link_result_carries_text_and_link(inbound_src: str) -> None:
    out = first_json(
        run_node(
            extract_js(inbound_src, "Link: build"),
            nodes={
                "Validate inbound": [_req(inbound_src, "link_inbound_call", lead_id=LEAD["id"])],
                "Load config": [],
                "Link: get lead": [LEAD],
                "Link: find posting": [AD],
                "Find call": [],
            },
        )
    )
    lead = out["response"]["data"]["lead"]
    assert lead["anzeigen_text"] == AD_TEXT and lead["anzeigen_url"] == AD["URL"]
    # #499: Apify-Anzeige ohne Zahlen -> leer, kein Abbruch
    assert lead["anzeigen_anzahl_30_tage"] is None and lead["anzeigen_anzahl_stand"] is None


def test_lookup_carries_valid_firm_ad_count_and_stand(inbound_src: str) -> None:
    ad = dict(AD, **{"Anzahl Anzeigen 30 Tage": 7, "Anzahl Anzeigen Stand": "2026-12-22"})
    match = _lookup(inbound_src, [LEAD], [ad])["matches"][0]
    assert match["anzeigen_anzahl_30_tage"] == 7
    assert match["anzeigen_anzahl_stand"] == "2026-12-22"


@pytest.mark.parametrize(
    ("extra", "count", "stand"),
    [
        (
            {"Anzahl Anzeigen 30 Tage": "7", "Anzahl Anzeigen Stand": "2026-12-22"},
            None,
            "2026-12-22",
        ),
        (
            {"Anzahl Anzeigen 30 Tage": -1, "Anzahl Anzeigen Stand": "2026-12-22"},
            None,
            "2026-12-22",
        ),
        ({"Anzahl Anzeigen 30 Tage": 7, "Anzahl Anzeigen Stand": "22.12.2026"}, 7, None),
    ],
)
def test_lookup_drops_invalid_firm_ad_facts_without_blocking(
    inbound_src: str, extra: dict[str, Any], count: int | None, stand: str | None
) -> None:
    data = _lookup(inbound_src, [LEAD], [dict(AD, **extra)])
    assert data["identified"] is True and data["lead_id"] == LEAD["id"]
    match = data["matches"][0]
    assert match["anzeigen_anzahl_30_tage"] == count
    assert match["anzeigen_anzahl_stand"] == stand


def test_inbound_reads_postings_without_blocking_the_lookup(inbound_src: str) -> None:
    for name, source, before, after in [
        ("Lookup: find postings", "Lookup: find leads", "lookupFind", "lookupBuild"),
        ("Link: find posting", "Link: get lead", "linkGetLead", "linkBuild"),
    ]:
        cfg = _node_config(inbound_src, name)
        _assert_reads_postings(cfg, inbound_src)
        # Der Anzeigentext ist Zusatz: ein Fehler beim Lesen darf die Zuordnung nicht verhindern.
        assert "onError: 'continueRegularOutput'" in cfg
        node_var = re.findall(r"const (\w+) = node\(", inbound_src.split(f"name: '{name}'")[0])[-1]
        assert f"{before}.to({node_var}.to({after}" in inbound_src
        leads = [LEAD, {"id": "recTESTLEAD000002"}, {"error": "x"}]
        assert _formula(inbound_src, name, {source: leads}) == (
            f"OR(RECORD_ID()='none', RECORD_ID()='{AD_ID}')"
        )


def test_dispatch_sends_campaign_the_agent_accepts(dispatcher_src: str) -> None:
    """#212: Der Dispatcher legt die Kampagne aus „Select calls“ in die Metadaten (Vertrag #210)."""
    meta = _dispatch(dispatcher_src, LEAD, [AD])
    assert meta["campaign"] == SEL_CAMPAIGN["campaign"]
    ctx = parse_metadata(json.dumps(meta), room_name=SEL["room"])
    assert ctx.campaign is not None and ctx.campaign.id == "TEST_KAMPAGNE_1"


def test_dispatch_without_campaign_is_not_built(dispatcher_src: str) -> None:
    """Fehlt die Kampagne in der Auswahl, entsteht kein Dispatch (fail-closed)."""
    sel = {k: v for k, v in SEL.items() if k not in ("campaign", "campaign_record_id")}
    with pytest.raises(RuntimeError, match="Kampagne zu Lead"):
        run_node(
            extract_js(dispatcher_src, "Build dispatch"),
            nodes={
                "Select calls": [sel],
                "Find first calls": [],
                "Find postings": [],
                "Confirm reservation": [LEAD],
            },
        )
    # Ohne Kampagne lehnt auch der Agent ab.
    with pytest.raises(MetadataError, match="campaign fehlt"):
        parse_metadata(
            json.dumps(
                {
                    "lead_id": LEAD["id"],
                    "phone_number": "+4930123456789",
                    "call_id": SEL["room"],
                    "lead": {"firma": "TEST"},
                    "test": True,
                }
            ),
            room_name=SEL["room"],
        )
