"""Browser-Testmodus: fail-closed gegenüber SIP, simulierte Tools ohne Netz."""

from __future__ import annotations

import dataclasses
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import ROOM, make_metadata, make_settings
from test_entrypoint_guards import FakeCtx

from stepsales_agent.call_context import parse_metadata
from stepsales_agent.config import ConfigError, load_settings
from stepsales_agent.main import _run_call
from stepsales_agent.n8n_client import ToolRejected
from stepsales_agent.web_test import (
    FakeToolsClient,
    default_metadata,
    missing_data,
    on_simulation_end,
)


def _clear(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "N8N_TOOLS_WEBHOOK_URL",
        "N8N_TOOLS_WEBHOOK_SECRET",
        "LIVEKIT_SIP_OUTBOUND_TRUNK_ID",
        "STEPSALES_WEB_TEST",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("STEPSALES_VARIANT", "gemini")


def test_web_test_needs_no_webhook(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    settings = load_settings()
    assert settings.web_test is True
    assert settings.sip_outbound_trunk_id is None


def test_web_test_with_trunk_refused(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    monkeypatch.setenv("LIVEKIT_SIP_OUTBOUND_TRUNK_ID", "ST_x")
    with pytest.raises(ConfigError, match="schließen sich aus"):
        load_settings()


def test_web_test_off_by_default_still_requires_webhook(monkeypatch) -> None:
    _clear(monkeypatch)
    with pytest.raises(ConfigError, match="Pflicht"):
        load_settings()


async def test_run_call_refuses_web_test_with_trunk() -> None:
    ctx = FakeCtx(make_metadata())
    settings = dataclasses.replace(make_settings(), web_test=True)  # Trunk ST_TEST gesetzt
    await _run_call(ctx, settings)  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["web test with trunk"]
    assert ctx.sip_calls == 0


async def test_run_call_web_test_refuses_non_test_metadata() -> None:
    ctx = FakeCtx(make_metadata(test=False))
    settings = dataclasses.replace(
        make_settings(), web_test=True, test_calls_only=False, sip_outbound_trunk_id=None
    )
    await _run_call(ctx, settings)  # type: ignore[arg-type]
    assert ctx.shutdown_reasons == ["test calls only"]


def test_default_metadata_is_valid_test_call() -> None:
    call = parse_metadata(default_metadata(ROOM), room_name=ROOM)
    assert call.test is True
    assert call.lead.firma.startswith("TEST")


async def test_fake_channels_have_services_and_statements() -> None:
    """#438: gleiche Schlüssel wie n8n, damit der Web-Test Leistungen und Aussagen zeigt."""
    client = FakeToolsClient(call_id=ROOM)
    data = await client.call("kanaele_empfehlen", {"branche": "Bau", "region": "Köln"})
    assert data["test_data"] is True and len(data["kanaele"]) == 2
    for kanal in data["kanaele"]:
        assert "TEST" in kanal["name"]
        assert isinstance(kanal["leistungen"], list) and isinstance(kanal["aussagen"], list)
        assert all(set(a) == {"text", "art", "quelle"} for a in kanal["aussagen"])
    assert data["kanaele"][0]["aussagen"][0]["art"] == "herstellerangabe"
    none = await client.call("kanaele_empfehlen", {"branche": "Bau", "region": "Köln", "budget": 5})
    assert none["kanaele"] == [] and none["guenstigster"]["preis_netto"] == 400


async def test_fake_search_covers_yes_and_no() -> None:
    """ADR-0038: im Angebot, im Katalog ohne Angebot, unbekannt; Schlüssel wie in n8n."""
    client = FakeToolsClient(call_id=ROOM)
    yes = await client.call("kanal_suchen", {"suchbegriff": "Fachportal"})
    assert yes["treffer"][0]["kanal_id"] == "recWEBTESTKANAL02" and yes["alternative"] is None
    no = await client.call("kanal_suchen", {"suchbegriff": "Altportal"})
    assert no["gefunden"] is True and no["treffer"][0]["anbietbar"] is False
    assert "preis_netto" not in no["treffer"][0] and no["alternative"]["kanal_id"]
    unknown = await client.call("kanal_suchen", {"suchbegriff": "gibtsnicht"})
    assert unknown["gefunden"] is False and unknown["alternative"]
    with pytest.raises(ToolRejected) as exc:
        await client.call("kanal_suchen", {"suchbegriff": "-"})
    assert exc.value.code == "invalid_query"


async def test_fake_channel_offer_sums_prices_and_caps_discount() -> None:
    client = FakeToolsClient(call_id=ROOM)
    ids = ["recWEBTESTKANAL01", "recWEBTESTKANAL02"]
    ok = await client.call("create_offer", {"kanal_ids": ids, "discount_percent": 0})
    assert ok["final_price"] == 1300
    with pytest.raises(ToolRejected) as discount:
        await client.call("create_offer", {"kanal_ids": ids, "discount_percent": 5})
    assert discount.value.code == "discount_not_allowed"  # der kleinste Höchstwert zählt (0)
    one = await client.call("create_offer", {"kanal_ids": ids[:1], "discount_percent": 5})
    assert one["final_price"] == 855 and one["discount_percent"] == 5
    with pytest.raises(ToolRejected) as high:
        await client.call("create_offer", {"kanal_ids": ids[:1], "discount_percent": 6})
    assert high.value.code == "discount_too_high"
    with pytest.raises(ToolRejected) as negative:
        await client.call("create_offer", {"kanal_ids": ids[:1], "discount_percent": -10})
    assert negative.value.code == "discount_invalid"
    with pytest.raises(ToolRejected) as unknown:
        await client.call("create_offer", {"kanal_ids": ["recUNBEKANNT000001"]})
    assert unknown.value.code == "kanal_not_found"


async def test_fake_second_call_requires_topic() -> None:
    client = FakeToolsClient(call_id=ROOM)
    with pytest.raises(ToolRejected) as exc:
        await client.call("schedule_second_call", {"start_iso": "2026-12-01T10:00:00+01:00"})
    assert exc.value.code == "topic_missing"


async def test_fake_tools_log_without_reserved_record_keys(caplog) -> None:
    """Regression: extra={"args": ...} überschreibt LogRecord.args und wirft KeyError."""
    import logging

    caplog.set_level(logging.INFO, logger="stepsales.webtest")
    client = FakeToolsClient(call_id=ROOM)
    for tool, args in [
        ("kanaele_empfehlen", {}),
        ("qualify_lead", {"active_hiring": True}),
        (
            "send_followup",
            {"email": "test@example.invalid", "followup_type": "recap", "email_confirmed": True},
        ),
        (
            "save_billing_address",
            {"company_name": "TEST Musterbau GmbH", "street": "Teststraße 1", "confirmed": True},
        ),
        (
            "send_payment_link",
            {
                "offer_id": "x",
                "email": "test@example.invalid",
                "email_confirmed": True,
                "purchase_confirmed": True,
            },
        ),
        ("log_call_outcome", {"outcome": "no_answer", "summary": "x"}),
    ]:
        await client.call(tool, args)
    assert len(client.calls) == 6
    assert "KeyError" not in caplog.text


async def test_fake_unknown_tool_and_package_are_rejected() -> None:
    client = FakeToolsClient(call_id=ROOM)
    with pytest.raises(ToolRejected) as unknown:
        await client.call("delete_lead", {})
    assert unknown.value.code == "unknown_tool"
    for tool, args in (("get_packages", {}), ("create_offer", {"package_id": "MULTI_M"})):
        with pytest.raises(ToolRejected):
            await client.call(tool, args)


def test_web_test_true_is_case_insensitive(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "TRUE")
    assert load_settings().web_test is True
    assert load_settings().tools_webhook_url == ""


async def test_fake_material_mail_needs_known_channels_like_n8n() -> None:
    client = FakeToolsClient(call_id=ROOM)
    args = {"email": "t@example.invalid", "email_confirmed": True, "followup_type": "material"}
    for ids, code in (
        (None, "kanal_ids_missing"),
        (["recWEBTESTKANAL01"] * 2, "kanal_ids_invalid"),
        (["recUNBEKANNT000001"], "kanal_not_found"),
    ):
        with pytest.raises(ToolRejected) as exc:
            await client.call("send_followup", args | {"kanal_ids": ids})
        assert exc.value.code == code
    ok = await client.call("send_followup", args | {"kanal_ids": ["recWEBTESTKANAL01"]})
    assert ok == {"status": "sent"}


async def test_fake_tools_reject_unconfirmed_mail_like_n8n() -> None:
    """#523: Der Browser-Test lehnt wie n8n ab, wenn das Kennzeichen aus dem Agent-Code fehlt."""
    client = FakeToolsClient(call_id=ROOM)
    with pytest.raises(ToolRejected) as mail:
        await client.call("send_followup", {"email": "t@example.invalid", "followup_type": "recap"})
    assert mail.value.code == "email_not_confirmed"
    with pytest.raises(ToolRejected) as pay:
        await client.call(
            "send_payment_link",
            {"offer_id": "x", "email": "t@example.invalid", "email_confirmed": True},
        )
    assert pay.value.code == "purchase_not_confirmed"
    with pytest.raises(ToolRejected) as termin:
        await client.call(
            "schedule_second_call",
            {"start_iso": "2026-12-01T10:00:00+01:00", "topic": "x", "email": "t@example.invalid"},
        )
    assert termin.value.code == "email_not_confirmed"


# ---------- #692: Simulation vergleicht gespeicherte Werte ----------


async def test_only_accepted_calls_count_as_saved() -> None:
    client = FakeToolsClient(call_id=ROOM)
    with pytest.raises(ToolRejected):
        await client.call("schedule_second_call", {"start_iso": "2026-12-29T10:00:00+01:00"})
    await client.call("qualify_lead", {"number_of_roles": 3})
    assert client.accepted == [("qualify_lead", {"number_of_roles": 3})]


def test_missing_data_names_tool_and_field() -> None:
    accepted = [
        ("qualify_lead", {"number_of_roles": 2, "roles_hiring_for": ["Pflegefachkräfte"]}),
        ("qualify_lead", {"number_of_roles": 3}),
        ("save_billing_address", {"street": "Teststrasse 7", "city": "Musterstadt"}),
        ("send_followup", {"email": "nord.licht@example.invalid"}),
        ("log_call_outcome", {"outcome": "closed", "callback_iso": "2026-12-29T10:00:00+01:00"}),
    ]
    good = {
        "qualify_lead": {"number_of_roles": 3, "roles_hiring_for": "pflegefachkr"},
        "save_billing_address": {"street": "Teststraße 7"},
        "log_call_outcome": {"callback_iso": "T10:00", "outcome": ""},
    }
    assert missing_data(accepted, good) == []
    assert missing_data(accepted, {"create_offer": None}) == ["create_offer: nicht ausgeführt"]
    # Adresse genau, Ort falsch, Feld fehlt ganz
    bad = {
        "send_followup": {"email": "nordlicht@example.invalid"},
        "save_billing_address": {"city": "Teststadt"},
        "log_call_outcome": {"summary": ""},
    }
    problems = missing_data(accepted, bad)
    assert [p.split(":")[0] for p in problems] == [
        "send_followup.email",
        "save_billing_address.city",
        "log_call_outcome.summary",
    ]


@pytest.mark.parametrize(
    ("userdata", "failed"),
    [
        ({}, False),
        ({"expected_calls": {"log_call_outcome": {"outcome": "closed"}}}, False),
        ({"expected_calls": {"log_call_outcome": {"outcome": "dnc_requested"}}}, True),
    ],
)
async def test_simulation_fails_on_wrong_data(userdata: dict[str, Any], failed: bool) -> None:
    state = SimpleNamespace(web_test_accepted=[("log_call_outcome", {"outcome": "closed"})])
    reasons: list[str] = []
    ctx = SimpleNamespace(
        userdata=lambda: userdata,
        fail=reasons.append,
        job_context=SimpleNamespace(primary_session=SimpleNamespace(userdata=state)),
    )
    await on_simulation_end(ctx)  # type: ignore[arg-type]
    assert bool(reasons) is failed


async def test_simulation_without_session_fails_with_reason() -> None:
    class NoSession:
        @property
        def primary_session(self) -> Any:
            raise RuntimeError("No AgentSession was started for this job")

    reasons: list[str] = []
    ctx = SimpleNamespace(
        userdata=lambda: {"expected_calls": {"log_call_outcome": None}},
        fail=reasons.append,
        job_context=NoSession(),
    )
    await on_simulation_end(ctx)  # type: ignore[arg-type]
    assert reasons == ["Kein Gespräch zustande gekommen, nichts gespeichert"]
