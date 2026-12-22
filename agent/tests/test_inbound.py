"""Inbound-Rolle (ADR-0021, #69): Konfiguration, Zuordnung, Strategien, Prompt, HTTP-Vertrag."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from aiohttp import web
from conftest import make_settings
from livekit.agents.llm import ToolError

from stepsales_agent.config import ConfigError, load_settings
from stepsales_agent.inbound import (
    INBOUND_STRATEGIES,
    InboundAgent,
    InboundState,
    inbound_strategy_block,
    inbound_strategy_id,
    match_to_context,
)
from stepsales_agent.main import inbound_allowed, inbound_call_id, inbound_situation
from stepsales_agent.n8n_client import InboundClient, ToolRejected, ToolsUnavailable
from stepsales_agent.prompts import backend_instructions, voice_instructions
from stepsales_agent.sales_agent import CallState

NOW = datetime(2026, 11, 25, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))
LEAD = "recTESTLEAD000001"
OTHER = "recTESTLEAD000002"
MATCH = {
    "lead_id": LEAD,
    "match": "telefon",
    "firma": "TEST Musterbau GmbH",
    "ansprechpartner": "Anna Test",
    "status": "reached",
    "dnc": False,
    "anrufhistorie": ["25.11. · outbound · Rückruf vereinbart"],
    "notizen_team": "bevorzugt vormittags",
}

ENV_KEYS = (
    "STEPSALES_VARIANT",
    "STEPSALES_ROLE",
    "LIVEKIT_AGENT_DEPLOYMENT",
    "N8N_TOOLS_WEBHOOK_URL",
    "N8N_TOOLS_WEBHOOK_SECRET",
    "N8N_INBOUND_WEBHOOK_URL",
    "STEPSALES_MODEL",
    "STEPSALES_VOICE",
    "STEPSALES_GEMINI_MODEL",
    "STEPSALES_WEB_TEST",
    "LIVEKIT_SIP_OUTBOUND_TRUNK_ID",
    "STEPSALES_INBOUND_TEST_NUMBERS",
)


def _env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    base = {
        "STEPSALES_VARIANT": "gptlive",
        "N8N_TOOLS_WEBHOOK_URL": "https://n8n.example/webhook/stepsales-tools",
        "N8N_TOOLS_WEBHOOK_SECRET": "secret",
        # #549: GPT-Live läuft per Voreinstellung direkt über OpenAI und braucht den Key
        "OPENAI_API_KEY": "sk-test-not-real",
    }
    base.update(values)
    for key, value in base.items():
        monkeypatch.setenv(key, value)


# ---------- Konfiguration ----------


def test_inbound_role_registers_own_name_and_derives_webhook(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_ROLE="inbound", STEPSALES_INBOUND_TEST_NUMBERS="+4930111, +4930222")
    s = load_settings()
    assert s.is_inbound
    assert s.agent_name == s.label == "stepsales-inbound"
    assert s.model == "openai/gpt-live-1.2"
    assert s.inbound_webhook_url == "https://n8n.example/webhook/stepsales-inbound"
    assert s.inbound_test_numbers == ("+4930111", "+4930222")


def test_inbound_needs_https_webhook_when_not_derivable(monkeypatch) -> None:
    _env(
        monkeypatch,
        STEPSALES_ROLE="inbound",
        N8N_TOOLS_WEBHOOK_URL="https://n8n.example/webhook/other",
    )
    with pytest.raises(ConfigError, match="N8N_INBOUND_WEBHOOK_URL"):
        load_settings()


def test_unknown_role_fails_fast(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_ROLE="both")
    with pytest.raises(ConfigError, match="STEPSALES_ROLE"):
        load_settings()


def test_gemini_deployment_switches_model_but_keeps_registered_name(monkeypatch) -> None:
    _env(monkeypatch, LIVEKIT_AGENT_DEPLOYMENT="gemini", STEPSALES_MODEL="openai/gpt-live-1")
    s = load_settings()
    assert s.agent_name == "stepsales-gptlive"
    assert s.label == "stepsales-gemini"
    assert s.variant == "gemini"
    # gemeinsame Secrets: STEPSALES_MODEL gilt nur für GPT-Live
    assert s.model == "google/gemini-3.8-live"
    assert not s.is_gptlive


def test_gemini_deployment_reads_own_model_key(monkeypatch) -> None:
    _env(monkeypatch, LIVEKIT_AGENT_DEPLOYMENT="gemini", STEPSALES_GEMINI_MODEL="google/x-live")
    assert load_settings().model == "google/x-live"


def test_production_deployment_is_unchanged(monkeypatch) -> None:
    _env(monkeypatch, LIVEKIT_AGENT_DEPLOYMENT="")
    s = load_settings()
    assert (s.agent_name, s.label, s.variant, s.role) == (
        "stepsales-gptlive",
        "stepsales-gptlive",
        "gptlive",
        "outbound",
    )


# ---------- Hilfsfunktionen Entrypoint ----------


def test_call_id_from_room_is_contract_safe() -> None:
    # #521 (M24): keine Anrufernummer in der Call-ID, aber eindeutig je Anruf
    first = inbound_call_id("call-_+4930123456789_abc")
    assert re.fullmatch(r"call-abc-[0-9a-f]{12}", first), first
    assert "4930" not in first and first != inbound_call_id("call-_+4930123456789_abc")
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,100}", inbound_call_id("x" * 300))
    assert re.fullmatch(r"inbound-[0-9a-f]{12}", inbound_call_id("+4930123456789"))
    formatted = inbound_call_id("call_0151-234-5678_xyz")
    assert not re.search(r"\d", formatted.rsplit("-", 1)[0]), formatted
    assert "--" not in inbound_call_id("a" * 59 + "-" + "b" * 10)


def test_inbound_only_test_numbers_until_pilot() -> None:
    s = make_settings()
    s_inbound = type(s)(**{**s.__dict__, "role": "inbound", "inbound_test_numbers": ("+4930111",)})
    assert inbound_allowed(s_inbound, "+4930111")
    assert not inbound_allowed(s_inbound, "+4930999")
    assert not inbound_allowed(s_inbound, "")
    opened = type(s)(**{**s_inbound.__dict__, "test_calls_only": False})
    assert inbound_allowed(opened, "+4930999")


def test_situation_from_lookup() -> None:
    assert inbound_situation({"identified": True, "matches": [MATCH]}) == "identified"
    assert inbound_situation({"identified": False, "matches": [MATCH]}) == "candidates"
    assert inbound_situation({}) == "unknown"


# ---------- Strategien ----------


@pytest.mark.parametrize(
    ("status", "known", "sid"),
    [
        (None, False, "inbound_neu_v1"),
        ("new", True, "inbound_rueckruf_v1"),
        ("reached", True, "inbound_rueckruf_v1"),
        ("closed_lost", True, "inbound_rueckruf_v1"),
        ("proposal_pending", True, "inbound_angebot_v1"),
        ("second_call_scheduled", True, "inbound_angebot_v1"),
        ("paid", True, "inbound_kunde_v1"),
        ("fulfilled", True, "inbound_kunde_v1"),
    ],
)
def test_strategy_by_lead_status(status: str | None, known: bool, sid: str) -> None:
    assert inbound_strategy_id(status, known) == sid
    assert sid in INBOUND_STRATEGIES


def test_open_offer_announces_invoice_by_mail() -> None:
    """#146: angekündigt wird die Rechnung per Mail, kein „Zahlungslink“ (Wortlaut Denis)."""
    block = inbound_strategy_block("inbound_angebot_v1", dnc=False)
    assert (
        "Bei Zustimmung die Rechnungsanschrift klären, "
        "dann kommt die Rechnung mit Bezahllink per Mail; "
        "sonst konkreten nächsten Schritt vereinbaren."
    ) in block
    for sid in INBOUND_STRATEGIES:
        assert "Zahlungslink" not in inbound_strategy_block(sid, dnc=False)


def test_open_offer_dnc_gets_no_invoice_step() -> None:
    """#146: Gesperrter Kontakt mit offenem Angebot: keine Rechnung zusagen (Hinweis in PR #624)."""
    block = inbound_strategy_block("inbound_angebot_v1", dnc=True)
    assert "nichts verkaufen" in block
    assert "Rechnung" not in block and "Bezahllink" not in block
    assert "Offene Fragen" in block


def test_dnc_rule_added_to_strategy() -> None:
    assert "nichts verkaufen" in inbound_strategy_block("inbound_rueckruf_v1", dnc=True)
    assert "nichts verkaufen" not in inbound_strategy_block("inbound_rueckruf_v1", dnc=False)


# ---------- Agent: Zuordnung ----------


class FakeTools:
    def __init__(self) -> None:
        self.lead_id = ""
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def set_lead_id(self, lead_id: str) -> None:
        self.lead_id = lead_id

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((tool, args or {}))
        return {"offer_id": "OFF-1"} if tool == "create_offer" else {}


class FakeInbound:
    def __init__(self, responses: dict[str, Any]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((tool, args or {}))
        result = self.responses.get(tool, {})
        if isinstance(result, Exception):
            raise result
        return result


def _agent(responses: dict[str, Any]) -> tuple[InboundAgent, FakeTools, FakeInbound, InboundState]:
    tools, inbound_client, inbound = (
        FakeTools(),
        FakeInbound(responses),
        InboundState(caller_number="+4930123456789"),
    )
    agent = InboundAgent(
        instructions="x",
        tools_client=tools,  # type: ignore[arg-type]
        inbound_client=inbound_client,  # type: ignore[arg-type]
        state=CallState(),
        inbound=inbound,
    )
    return agent, tools, inbound_client, inbound


async def test_sales_tools_blocked_until_caller_linked() -> None:
    agent, tools, _, _ = _agent({})
    with pytest.raises(ToolError, match="noch keinem Lead zugeordnet"):
        await agent.kanal_suchen(None, suchbegriff="TEST-Portal")
    assert tools.calls == []


def test_identified_lookup_links_lead_and_adds_strategy() -> None:
    agent, tools, _, inbound = _agent({})
    out = agent._after_lookup({"identified": True, "lead_id": LEAD, "matches": [MATCH]})
    assert tools.lead_id == inbound.lead_id == LEAD
    assert "inbound_rueckruf_v1" in out["strategie"]


async def test_link_only_accepts_offered_lead() -> None:
    agent, tools, client, _ = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {"linked": True, "lead": dict(MATCH, status="paid"), "dnc": False},
        }
    )
    with pytest.raises(ToolError, match="nicht aus lookup_caller"):
        await agent.link_inbound_call(None, lead_id=OTHER)
    assert client.calls == []
    await agent.lookup_caller(None, firma="TEST Musterbau")
    assert client.calls[0][1]["caller_number"] == "+4930123456789"
    out = await agent.link_inbound_call(None, lead_id=LEAD)
    assert tools.lead_id == LEAD
    assert "inbound_kunde_v1" in out["strategie"]
    await agent.kanal_suchen(None, suchbegriff="TEST-Portal")
    assert tools.calls == [("kanal_suchen", {"suchbegriff": "TEST-Portal"})]


async def test_dnc_on_link_adds_rule() -> None:
    agent, _, _, inbound = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {"linked": True, "lead": MATCH, "dnc": True},
        }
    )
    await agent.lookup_caller(None, name="Anna Test")
    out = await agent.link_inbound_call(None, lead_id=LEAD)
    assert inbound.dnc is True
    assert "nichts verkaufen" in out["strategie"]


async def test_new_lead_uses_new_caller_strategy() -> None:
    agent, tools, client, _ = _agent(
        {"create_inbound_lead": {"lead_id": OTHER, "created": True, "existing": False}}
    )
    out = await agent.create_inbound_lead(None, firma="TEST Neu GmbH", anliegen="Info")
    assert tools.lead_id == OTHER
    assert "inbound_neu_v1" in out["strategie"]
    assert client.calls[0][1]["caller_number"] == "+4930123456789"


async def test_existing_dnc_lead_from_create_is_not_sold_to() -> None:
    """#521 (M10): Die Anrufernummer gehört zu einem DNC-Lead: Strategie ohne Verkauf."""
    agent, tools, _, inbound = _agent(
        {
            "create_inbound_lead": {
                "lead_id": OTHER,
                "created": False,
                "existing": True,
                "status": "dnc",
                "dnc": True,
            }
        }
    )
    out = await agent.create_inbound_lead(None, firma="TEST Neu GmbH")
    assert tools.lead_id == OTHER
    assert inbound.dnc is True and inbound.lead_status == "dnc"
    assert "nichts verkaufen" in out["strategie"]


async def test_existing_customer_from_create_gets_customer_strategy() -> None:
    """Graphify, PR #538: Ein zahlender Kunde bekommt nicht die Rückruf-Verkaufsstrategie."""
    agent, _, _, inbound = _agent(
        {
            "create_inbound_lead": {
                "lead_id": OTHER,
                "created": False,
                "existing": True,
                "status": "paid",
                "dnc": False,
            }
        }
    )
    out = await agent.create_inbound_lead(None, firma="TEST Neu GmbH")
    assert inbound.lead_status == "paid"
    assert "inbound_kunde_v1" in out["strategie"]


async def test_second_link_is_ignored() -> None:
    agent, _, client, _ = _agent(
        {"create_inbound_lead": {"lead_id": OTHER, "created": True, "existing": False}}
    )
    await agent.create_inbound_lead(None, firma="TEST Neu GmbH")
    again = await agent.create_inbound_lead(None, firma="TEST Neu GmbH")
    assert again == {"already_linked": True, "lead_id": OTHER}
    assert len(client.calls) == 1


async def test_rejection_becomes_tool_error() -> None:
    agent, _, _, _ = _agent({"create_inbound_lead": ToolRejected("bad_request", "firma fehlt")})
    with pytest.raises(ToolError, match="bad_request"):
        await agent.create_inbound_lead(None)


# ---------- Prompt ----------


@pytest.mark.parametrize("situation", ["identified", "candidates", "unknown"])
def test_inbound_opening_discloses_ai_and_brand(situation: str) -> None:
    ctx = match_to_context("call-1", "+4930123456789", MATCH if situation == "identified" else None)
    s = make_settings()
    s = type(s)(**{**s.__dict__, "role": "inbound"})
    text = voice_instructions(ctx, s, NOW, inbound_situation=situation)
    opening = text.split("# Gesprächsbeginn", 1)[1].split("# Gesprächsablauf", 1)[0]
    assert "„StepSales, hier ist Lena Berger" in opening
    assert "Step2Job" not in opening
    assert "KI-Assistentin" in opening
    assert "verkaufst du nichts" in opening


def test_inbound_context_shows_history_and_strategy() -> None:
    ctx = match_to_context("call-1", "+4930123456789", MATCH)
    s = make_settings()
    text = voice_instructions(
        ctx,
        type(s)(**{**s.__dict__, "role": "inbound"}),
        NOW,
        inbound_situation="identified",
        inbound_strategy=inbound_strategy_block("inbound_rueckruf_v1", False),
    )
    assert "Letzte Kontakte: 25.11. · outbound · Rückruf vereinbart" in text
    assert "bevorzugt vormittags" not in text  # #521: Notizen Team nie an die Agentin
    assert "# Inbound-Strategie: Rückruf auf unseren Anruf" in text


def test_backend_lists_inbound_tools_only_for_inbound() -> None:
    s = make_settings()
    assert "lookup_caller" not in backend_instructions(s)
    inbound = backend_instructions(type(s)(**{**s.__dict__, "role": "inbound"}))
    assert "link_inbound_call" in inbound and "create_inbound_lead" in inbound


# ---------- HTTP-Vertrag des Inbound-Webhooks ----------


@pytest.fixture
async def n8n():
    seen: list[dict[str, Any]] = []
    replies: list[tuple[int, Any]] = []

    async def handle(request: web.Request) -> web.StreamResponse:
        seen.append({"headers": dict(request.headers), "body": await request.json()})
        status, payload = replies.pop(0) if replies else (200, {"ok": True, "data": {}})
        return web.json_response(payload, status=status)

    app = web.Application()
    app.router.add_post("/hook", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
    yield f"http://127.0.0.1:{port}/hook", seen, replies
    await runner.cleanup()


async def test_inbound_client_sends_contract_and_reads_400_rejection(n8n) -> None:
    url, seen, replies = n8n
    replies += [
        (200, {"ok": True, "data": {"identified": False, "matches": []}}),
        (400, {"ok": False, "error": {"code": "bad_request", "message": "agent ungültig"}}),
    ]
    client = InboundClient(url=url, secret="s3cret", call_id="call-1", timeout_s=2)
    data = await client.call("lookup_caller", {"caller_number": "+4930123", "firma": None})
    assert data == {"identified": False, "matches": []}
    body = seen[0]["body"]
    assert body == {
        "tool": "lookup_caller",
        "call_id": "call-1",
        "agent": "stepsales-inbound",
        "args": {"caller_number": "+4930123"},
    }
    assert seen[0]["headers"]["X-StepSales-Secret"] == "s3cret"
    assert "Idempotency-Key" not in seen[0]["headers"]
    with pytest.raises(ToolRejected, match="bad_request"):
        await client.call("link_inbound_call", {"lead_id": "x"})
    await client.aclose()


def test_outbound_reports_label_not_registered_name() -> None:
    # Gemini-Deployment registriert sich als stepsales-gptlive, muss in Airtable/Tracing aber als
    # stepsales-gemini erscheinen (ADR-0021). Registrierung bleibt agent_name.
    import inspect

    from stepsales_agent import main

    src = inspect.getsource(main._run_call)
    assert "settings.agent_name" not in src
    assert "agent=settings.label" in src
    assert (
        "rtc_session(agent_name=settings.agent_name, on_session_end=on_session_end)"
        in inspect.getsource(main.build_server)
    )


def test_unknown_caller_has_no_placeholder_company() -> None:
    ctx = match_to_context("call-1", "", None)
    s = make_settings()
    text = voice_instructions(ctx, type(s)(**{**s.__dict__, "role": "inbound"}), NOW)
    assert "unbekannt" not in text.split("<<<LEAD-DATEN", 1)[1]
    assert "- Firma:" not in text


# ---- #214: Kampagne des Leads im Inbound ----


def _kampagne() -> dict:
    import copy

    from kampagne_fixture import SEL_CAMPAIGN

    return copy.deepcopy(SEL_CAMPAIGN["campaign"])


def test_identified_lookup_adds_campaign_block_and_hides_raw() -> None:
    agent, _, _, _ = _agent({})
    data = {"identified": True, "lead_id": LEAD, "matches": [MATCH], "kampagne": _kampagne()}
    out = agent._after_lookup(data)
    assert "inbound_rueckruf_v1" in out["strategie"]
    assert "# Kampagne: TEST Kampagne (TEST_KAMPAGNE_1" in out["strategie"]
    assert "TEST Einstieg." in out["strategie"]
    assert "kampagne" not in out


async def test_link_adds_campaign_block() -> None:
    agent, _, _, _ = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {
                "linked": True,
                "lead": MATCH,
                "dnc": False,
                "kampagne": _kampagne(),
            },
        }
    )
    await agent.lookup_caller(None, firma="TEST Musterbau")
    out = await agent.link_inbound_call(None, lead_id=LEAD)
    assert "# Kampagne: TEST Kampagne" in out["strategie"] and "kampagne" not in out


@pytest.mark.parametrize("raw", [None, {}, {"id": "kaputt"}])
def test_missing_or_invalid_campaign_keeps_neutral_flow(raw: Any) -> None:
    agent, _, _, inbound = _agent({})
    out = agent._after_lookup(
        {"identified": True, "lead_id": LEAD, "matches": [MATCH], "kampagne": raw}
    )
    assert inbound.lead_id == LEAD
    assert "inbound_rueckruf_v1" in out["strategie"] and "# Kampagne" not in out["strategie"]


async def test_dnc_caller_gets_no_campaign_block() -> None:
    agent, _, _, _ = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {
                "linked": True,
                "lead": MATCH,
                "dnc": True,
                "kampagne": _kampagne(),
            },
        }
    )
    await agent.lookup_caller(None, name="Anna Test")
    out = await agent.link_inbound_call(None, lead_id=LEAD)
    assert "nichts verkaufen" in out["strategie"] and "# Kampagne" not in out["strategie"]


def test_inbound_fields_of_campaign_reach_block() -> None:
    agent, _, _, _ = _agent({})
    k = dict(
        _kampagne(),
        inbound_bezug="TEST Bezug.",
        inbound_hinweise=["TEST Hinweis 1", "TEST Hinweis 2"],
    )
    out = agent._after_lookup(
        {"identified": True, "lead_id": LEAD, "matches": [MATCH], "kampagne": k}
    )
    assert "- Bezug bei einem Rückruf: TEST Bezug." in out["strategie"]
    assert "TEST Hinweis 1 TEST Hinweis 2" in out["strategie"]


# ---- #327: Kampagne des Inbound-Anrufers als Session Tag am Ende ----


def test_identified_campaign_id_lands_in_call_state_and_end_tags() -> None:
    from stepsales_agent.session_tags import end_tags

    agent, _, _, _ = _agent({})
    agent._after_lookup(
        {"identified": True, "lead_id": LEAD, "matches": [MATCH], "kampagne": _kampagne()}
    )
    assert agent._state.campaign_id == _kampagne()["id"]
    assert f"campaign:{_kampagne()['id']}" in end_tags(agent._state)


async def test_linked_campaign_id_lands_in_call_state() -> None:
    agent, _, _, _ = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {
                "linked": True,
                "lead": MATCH,
                "dnc": False,
                "kampagne": _kampagne(),
            },
        }
    )
    await agent.lookup_caller(None, firma="TEST Musterbau")
    assert agent._state.campaign_id is None
    await agent.link_inbound_call(None, lead_id=LEAD)
    assert agent._state.campaign_id == _kampagne()["id"]


@pytest.mark.parametrize("raw", [None, {}, {"id": "kaputt"}])
def test_no_campaign_tag_without_valid_campaign(raw: Any) -> None:
    from stepsales_agent.session_tags import end_tags

    agent, _, _, _ = _agent({})
    agent._after_lookup({"identified": True, "lead_id": LEAD, "matches": [MATCH], "kampagne": raw})
    assert agent._state.campaign_id is None
    assert not [t for t in end_tags(agent._state) if t.startswith("campaign:")]


async def test_dnc_caller_gets_no_campaign_tag() -> None:
    agent, _, _, _ = _agent(
        {
            "lookup_caller": {"identified": False, "matches": [MATCH]},
            "link_inbound_call": {
                "linked": True,
                "lead": MATCH,
                "dnc": True,
                "kampagne": _kampagne(),
            },
        }
    )
    await agent.lookup_caller(None, name="Anna Test")
    await agent.link_inbound_call(None, lead_id=LEAD)
    assert agent._state.campaign_id is None


async def test_unclear_lead_creation_is_not_repeated() -> None:
    """#639: Ohne Rufnummer erkennt n8n den ersten Lead nicht wieder und legte einen zweiten an."""

    agent, _, client, _ = _agent({"create_inbound_lead": ToolsUnavailable("timeout")})
    for _ in range(2):
        with pytest.raises(ToolError, match="keine Bestätigung vom System") as exc:
            await agent.create_inbound_lead(None, firma="TEST GmbH", email="a@example.com")
        assert "Postfach" not in str(exc.value)
    assert len(client.calls) == 1
    assert agent._state.mails_sent == 0  # noqa: SLF001
