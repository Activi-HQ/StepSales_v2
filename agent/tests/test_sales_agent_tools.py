"""Deterministische Tests der Tool-Wächter und des Zustands – ohne Modell."""

from __future__ import annotations

import asyncio
import inspect
from typing import Any

import pytest
from livekit.agents.llm import ToolError

from stepsales_agent.main import _report_technical_outcome
from stepsales_agent.n8n_client import ToolRejected, ToolsUnavailable
from stepsales_agent.sales_agent import MAX_MAILS_PER_CALL, CallState, SalesAgent


class FakeClient:
    def __init__(self, responses: dict[str, Any] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.responses = responses or {}

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((tool, args or {}))
        result = self.responses.get(tool, {})
        if isinstance(result, Exception):
            raise result
        return result

    async def aclose(self) -> None:
        return None


ADDRESS_ARGS = {
    "company_name": "TEST Musterbau GmbH",
    "street": "Teststraße 1",
    "postal_code": "10115",
    "city": "Berlin",
}


def _agent(client: FakeClient, state: CallState | None = None) -> tuple[SalesAgent, CallState]:
    st = state or CallState()
    return SalesAgent(instructions="x", tools_client=client, state=st), st  # type: ignore[arg-type]


async def test_discount_requires_reason_and_is_not_sent() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.create_offer(None, kanal_ids=["recK1"], discount_percent=10)
    assert client.calls == []


@pytest.mark.parametrize(
    ("rabatte", "percent", "error"),
    [
        ({}, 1, "discount_not_allowed"),  # kein Rabatt im JSON
        ({"recK1": 10}, 1, "discount_not_allowed"),  # für recK2 fehlt er
        ({"recK1": 10, "recK2": 5}, 6, "discount_too_high"),
        ({"recK1": 10, "recK2": 5}, 5, None),
    ],
)
async def test_discount_only_up_to_the_json_value(
    rabatte: dict[str, float], percent: float, error: str | None
) -> None:
    """#460: Der Rabatt aus dem JSON vor dem Anruf gilt, bevor etwas an n8n geht."""
    client = FakeClient()
    agent, _ = _agent(client, CallState(rabatte=rabatte))
    offer = agent.create_offer(
        None, kanal_ids=["recK1", "recK2"], discount_percent=percent, discount_reason="x"
    )
    if error:
        with pytest.raises(ToolError, match=error):
            await offer
        assert client.calls == []
    else:
        await offer
        assert client.calls[0][1]["discount_percent"] == percent


async def test_tool_results_never_show_more_discount_than_the_json() -> None:
    k1 = {"kanal_id": "recK1", "max_rabatt_prozent": 10}
    k2 = {"kanal_id": "recK2", "max_rabatt_prozent": 10}
    client = FakeClient(
        {
            "kanaele_empfehlen": {"kanaele": [k1, k2]},
            "kanal_suchen": {"treffer": [{"name": "TEST"}], "alternative": k1},
        }
    )
    agent, _ = _agent(client, CallState(rabatte={"recK1": 5}))
    data = await agent.kanaele_empfehlen(None, branche="Bau", region="Köln")
    assert [k["max_rabatt_prozent"] for k in data["kanaele"]] == [5, 0]
    found = await agent.kanal_suchen(None, suchbegriff="TEST")
    assert found["alternative"]["max_rabatt_prozent"] == 5
    assert found["treffer"] == [{"name": "TEST"}]


async def test_negative_discount_rejected() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.create_offer(None, kanal_ids=["recK1"], discount_percent=-5)
    assert client.calls == []


async def test_offer_id_tracked_for_payment_link() -> None:
    client = FakeClient({"create_offer": {"offer_id": "OFF-1", "final_price": 1490}})
    agent, state = _agent(client)
    await agent.create_offer(None, kanal_ids=["recK1"])
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.save_billing_address(None, confirmed=True, **ADDRESS_ARGS)
    await agent.send_payment_link(
        None, offer_id="OFF-1", email="a@example.com", purchase_confirmed=True
    )
    assert state.offer_ids == ["OFF-1"]
    assert state.payment_link_sent is True
    assert [c[0] for c in client.calls] == [
        "create_offer",
        "save_billing_address",
        "send_payment_link",
    ]


async def test_payment_link_for_unknown_offer_refused() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.send_payment_link(
            None, offer_id="OFF-INVENTED", email="a@example.com", purchase_confirmed=True
        )
    assert client.calls == []


async def test_offer_followup_needs_offer_id() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.send_followup(None, email="a@example.com", followup_type="offer")
    assert client.calls == []


async def test_business_rejection_becomes_tool_error() -> None:
    client = FakeClient({"create_offer": ToolRejected("discount_too_high", "max 10 %")})
    agent, state = _agent(client, CallState(rabatte={"recK1": 50}))
    with pytest.raises(ToolError, match="discount_too_high"):
        await agent.create_offer(
            None, kanal_ids=["recK1"], discount_percent=20, discount_reason="x"
        )
    assert state.offer_ids == []


async def test_backend_down_becomes_honest_tool_error() -> None:
    client = FakeClient({"kanaele_empfehlen": ToolsUnavailable("401", unclear=False)})
    agent, state = _agent(client)
    with pytest.raises(ToolError, match="Nichts wurde gespeichert"):
        await agent.kanaele_empfehlen(None, branche="Bau", region="Köln")
    assert state.tool_failures == 1


NO_CONFIRMATION = "„Ich bekomme gerade keine Bestätigung vom System."
CHECK_INBOX = "Bitte schauen Sie kurz in Ihr Postfach, ob die Mail angekommen ist.“"


@pytest.mark.parametrize("answer", [ToolsUnavailable("timeout"), {"status": "sending"}])
async def test_unclear_mail_is_neither_claimed_nor_sent_again(answer: Any) -> None:
    """#639: Nach einer Zeitüberschreitung kann die Mail raus sein. Zählt mit, kein zweites Mal."""
    client = FakeClient({"send_followup": answer})
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    for _ in range(2):
        with pytest.raises(ToolError) as exc:
            await agent.send_followup(None, email="a@example.com", followup_type="recap")
        text = str(exc.value)
        assert NO_CONFIRMATION in text and CHECK_INBOX in text and "Rückruftermin" in text
        assert "Nichts wurde" not in text
    # auch nicht an eine andere Adresse
    await agent.confirm_email(None, email="b@example.com", confirmed=True)
    with pytest.raises(ToolError, match="Postfach"):
        await agent.send_followup(None, email="b@example.com", followup_type="recap")
    assert len(client.calls) == 1 and state.mails_sent == 1
    # eine andere Mail bleibt möglich
    client.responses = {}
    await agent.send_followup(None, email="b@example.com", followup_type="offer", offer_id="OFF-1")
    assert state.mails_sent == 2


async def test_unclear_payment_link_and_appointment() -> None:
    down = ToolsUnavailable("timeout")
    client = FakeClient({"send_payment_link": down, "schedule_second_call": down})
    agent, state = _agent(
        client,
        CallState(offer_ids=["OFF-1"], billing_confirmed=True, confirmed_email="a@example.com"),
    )
    for _ in range(2):
        with pytest.raises(ToolError, match="Postfach"):
            await agent.send_payment_link(
                None, offer_id="OFF-1", email="a@example.com", purchase_confirmed=True
            )
        # Termin ohne Mail: nur der erste Satz
        with pytest.raises(ToolError) as exc:
            await agent.schedule_second_call(None, start_iso="2026-12-01T10:30:00+01:00", topic="x")
        assert NO_CONFIRMATION in str(exc.value) and "Postfach" not in str(exc.value)
    assert [c[0] for c in client.calls] == ["send_payment_link", "schedule_second_call"]
    assert state.mails_sent == 1 and not state.payment_link_sent and not state.second_call_booked


async def test_unclear_repeat_ignores_order_and_channels() -> None:
    down = ToolsUnavailable("timeout")
    client = FakeClient({"create_offer": down, "send_followup": down})
    agent, _ = _agent(client, CallState(confirmed_email="a@example.com"))
    for ids in (["recK1", "recK2"], ["recK2", "recK1"]):
        with pytest.raises(ToolError, match="Nicht noch einmal"):
            await agent.create_offer(None, kanal_ids=ids)
        with pytest.raises(ToolError, match="Nicht noch einmal"):
            await agent.send_followup(
                None, email="a@example.com", followup_type="material", kanal_ids=ids[:1]
            )
    assert [c[0] for c in client.calls] == ["create_offer", "send_followup"]
    # anderes Angebot ist eine andere Aktion
    client.responses = {}
    await agent.create_offer(None, kanal_ids=["recK3"])


@pytest.mark.parametrize("answer", [{"status": "sent"}, ToolRejected("test_mode", "x")])
async def test_parallel_send_runs_once_and_is_free_afterwards(answer: Any) -> None:
    release = asyncio.Event()

    class SlowClient(FakeClient):
        async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
            self.calls.append((tool, args or {}))
            await release.wait()
            if isinstance(answer, Exception):
                raise answer
            return answer

    client = SlowClient()
    agent, _ = _agent(client, CallState(confirmed_email="a@example.com"))

    def send() -> Any:
        return agent.send_followup(None, email="a@example.com", followup_type="recap")

    first = asyncio.create_task(send())
    await asyncio.sleep(0)
    with pytest.raises(ToolError, match="Läuft schon"):
        await send()
    release.set()
    await asyncio.gather(first, return_exceptions=True)
    assert len(client.calls) == 1
    # Ergebnis ist bekannt: ein bewusster zweiter Versand bleibt möglich wie bisher
    await asyncio.gather(send(), return_exceptions=True)
    assert len(client.calls) == 2


@pytest.mark.parametrize("cancel", [True, False])
@pytest.mark.parametrize("mail", [True, False])
async def test_interrupted_action_stays_blocked_as_unclear(cancel: bool, mail: bool) -> None:
    """Abbruch oder unerwarteter Fehler: Der Request kann n8n erreicht haben."""
    started = asyncio.Event()

    class BrokenClient(FakeClient):
        async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
            self.calls.append((tool, args or {}))
            started.set()
            if cancel:
                await asyncio.Event().wait()
            raise KeyError("unerwartet")

    client = BrokenClient()
    agent, state = _agent(client, CallState(confirmed_email="a@example.com"))

    def run() -> Any:
        if mail:
            return agent.send_followup(None, email="a@example.com", followup_type="recap")
        return agent.schedule_second_call(None, start_iso="2026-12-01T10:30:00+01:00", topic="x")

    task = asyncio.create_task(run())
    await started.wait()
    if cancel:
        task.cancel()
    with pytest.raises(asyncio.CancelledError if cancel else KeyError):
        await task
    with pytest.raises(ToolError, match="Nicht noch einmal") as exc:
        await run()
    assert NO_CONFIRMATION in str(exc.value) and ("Postfach" in str(exc.value)) is mail
    assert len(client.calls) == 1 and state.mails_sent == int(mail)


async def test_mail_that_surely_did_not_run_can_be_sent_later() -> None:
    client = FakeClient({"send_followup": ToolsUnavailable("refused", unclear=False)})
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    with pytest.raises(ToolError, match="Nichts wurde gespeichert"):
        await agent.send_followup(None, email="a@example.com", followup_type="recap")
    assert state.mails_sent == 0
    client.responses = {}
    await agent.send_followup(None, email="a@example.com", followup_type="recap")
    assert state.mails_sent == 1


async def test_outcome_marked_only_after_successful_write() -> None:
    client = FakeClient({"log_call_outcome": ToolsUnavailable("down")})
    agent, state = _agent(client)
    with pytest.raises(ToolError):
        await agent.log_call_outcome(None, outcome="no_interest", summary="kein Bedarf")
    assert state.outcome_logged is False

    client.responses["log_call_outcome"] = {"ok": True}
    await agent.log_call_outcome(None, outcome="no_interest", summary="kein Bedarf")
    assert state.outcome_logged is True and state.outcome == "no_interest"


async def test_a_second_different_outcome_is_not_reported_as_saved() -> None:
    """n8n behält das erste Ergebnis; die Agentin darf den Rückruf nicht zusagen."""
    kept = {"stored": False, "already_logged": True, "outcome": "no_interest"}
    client = FakeClient({"log_call_outcome": kept})
    agent, state = _agent(client)
    await agent.confirm_callback(None, start_iso="2026-12-09", confirmed=True)
    with pytest.raises(ToolError, match="no_interest"):
        await agent.log_call_outcome(None, outcome="callback_agreed", summary="Rückruf")
    assert state.outcome_logged is True and state.outcome == "no_interest"
    # dasselbe Ergebnis noch einmal ist eine Wiederholung, kein Fehler
    await agent.log_call_outcome(None, outcome="no_interest", summary="kein Bedarf")
    assert state.outcome == "no_interest"


async def test_human_wish_counts_even_if_the_first_outcome_stays() -> None:
    kept = {"stored": True, "outcome": "no_interest", "human_requested": True}
    agent, state = _agent(FakeClient({"log_call_outcome": kept}))
    with pytest.raises(ToolError, match="Wunsch nach einem Menschen ist gespeichert"):
        await agent.log_call_outcome(
            None, outcome="callback_agreed", summary="Kollege", human_requested=True
        )
    assert state.outcome == "no_interest" and state.human_reported is True


async def test_qualify_omits_unmentioned_fields() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    await agent.qualify_lead(None, urgency="high", number_of_roles=3)
    _, args = client.calls[0]
    assert {k: v for k, v in args.items() if v is not None} == {
        "urgency": "high",
        "number_of_roles": 3,
    }


async def test_technical_fallback_only_when_model_did_not_log() -> None:
    client = FakeClient()
    state = CallState(outcome_logged=True, outcome="closed")
    await _report_technical_outcome(client, state, "failed", "x")  # type: ignore[arg-type]
    assert client.calls == []

    state = CallState()
    await _report_technical_outcome(client, state, "voicemail", "Mailbox")  # type: ignore[arg-type]
    tool, args = client.calls[0]
    assert tool == "log_call_outcome"
    assert args["outcome"] == "voicemail" and args["technical"] is True
    assert state.outcome_logged is True


async def test_dnc_fallback_goes_out_even_after_another_outcome() -> None:
    # #516: Rückruf gespeichert, dann „rufen Sie nicht mehr an“: der Sperrwunsch geht trotzdem raus.
    client = FakeClient()
    state = CallState(outcome_logged=True, outcome="callback_agreed")
    await _report_technical_outcome(client, state, "dnc_requested", "Sperrwunsch")  # type: ignore[arg-type]
    tool, args = client.calls[0]
    assert tool == "log_call_outcome" and args["outcome"] == "dnc_requested"
    assert state.outcome == "dnc_requested"

    # schon als DNC gespeichert: nichts doppelt senden
    client = FakeClient()
    state = CallState(outcome_logged=True, outcome="dnc_requested")
    await _report_technical_outcome(client, state, "dnc_requested", "Sperrwunsch")  # type: ignore[arg-type]
    assert client.calls == []


async def test_technical_fallback_swallows_backend_failure() -> None:
    client = FakeClient({"log_call_outcome": ToolsUnavailable("down")})
    state = CallState()
    await _report_technical_outcome(client, state, "failed", "x")  # type: ignore[arg-type]
    assert state.outcome_logged is False


async def test_recap_followup_does_not_need_offer_id() -> None:
    client = FakeClient({"send_followup": {"status": "queued"}})
    agent, _ = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.send_followup(None, email="a@example.com", followup_type="recap", summary="kurz")
    assert client.calls == [
        (
            "send_followup",
            {
                "email": "a@example.com",
                "email_confirmed": True,
                "followup_type": "recap",
                "offer_id": None,
                "summary": "kurz",
                "agreed_next_contact": None,
            },
        )
    ]


async def test_material_sends_recommended_channels() -> None:
    """#627: n8n bekommt nur die IDs; Name, Leistung und Laufzeit holt es selbst."""
    client = FakeClient({"send_followup": {"status": "sent"}})
    agent, _ = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.send_followup(
        None, email="a@example.com", followup_type="material", kanal_ids=["recK1", "recK2"]
    )
    assert client.calls[0][1]["kanal_ids"] == ["recK1", "recK2"]


@pytest.mark.parametrize("ids", [None, [], ["a", "a"], ["a", "b", "c", "d"]])
async def test_material_without_channels_is_a_fixable_error(ids: list[str] | None) -> None:
    client = FakeClient()
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    with pytest.raises(ToolError, match="kanaele_empfehlen"):
        await agent.send_followup(
            None, email="a@example.com", followup_type="material", kanal_ids=ids
        )
    assert client.calls == [] and state.mails_sent == 0


async def test_offer_response_without_id_is_not_tracked() -> None:
    client = FakeClient({"create_offer": {"final_price": 1490}})
    agent, state = _agent(client)
    await agent.create_offer(None, kanal_ids=["recK1"])
    assert state.offer_ids == []


async def test_schedule_second_call_requires_topic_and_forwards_args() -> None:
    client = FakeClient({"schedule_second_call": {"termin_id": "T-1"}})
    agent, _ = _agent(client)
    params = inspect.signature(SalesAgent.schedule_second_call).parameters
    assert params["topic"].default is inspect.Parameter.empty
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.schedule_second_call(
        None,
        start_iso="2026-12-01T10:30:00+01:00",
        topic="Paket M, GF-Freigabe",
        email="a@example.com",
    )
    tool, args = client.calls[0]
    assert tool == "schedule_second_call"
    assert args["start_iso"] == "2026-12-01T10:30:00+01:00"
    assert args["topic"] == "Paket M, GF-Freigabe"
    assert args["email"] == "a@example.com"
    assert args["email_confirmed"] is True


def test_payment_received_is_not_an_agent_tool() -> None:
    assert not hasattr(SalesAgent, "mark_payment_received")


async def test_billing_address_needs_confirmation_and_is_not_sent() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError, match="bestätigt"):
        await agent.save_billing_address(
            None,
            company_name="TEST Musterbau GmbH",
            street="Teststraße 1",
            postal_code="10115",
            city="Berlin",
            confirmed=False,
        )
    assert client.calls == []


async def test_billing_address_is_sent_as_spoken() -> None:
    client = FakeClient({"save_billing_address": {"lead_id": "recTESTLEAD000001"}})
    agent, _ = _agent(client)
    await agent.save_billing_address(
        None,
        company_name="TEST Musterbau GmbH",
        street="Teststraße 1",
        postal_code="10115",
        city="Berlin",
        confirmed=True,
    )
    assert client.calls == [
        (
            "save_billing_address",
            {
                "company_name": "TEST Musterbau GmbH",
                "street": "Teststraße 1",
                "postal_code": "10115",
                "city": "Berlin",
                "confirmed": True,
            },
        )
    ]


async def test_kanaele_empfehlen_validates_and_omits_missing_budget() -> None:
    client = FakeClient({"kanaele_empfehlen": {"kanaele": []}})
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.kanaele_empfehlen(None, branche="Pflege", region="Köln", dringlichkeit="sofort")
    with pytest.raises(ToolError):
        await agent.kanaele_empfehlen(None, branche="Pflege", region="Köln", budget=0)
    assert client.calls == []
    await agent.kanaele_empfehlen(None, branche="Pflege", region="Köln")
    await agent.kanaele_empfehlen(
        None, branche="Pflege", region="Köln", dringlichkeit="hoch", budget=500
    )
    assert client.calls == [
        ("kanaele_empfehlen", {"branche": "Pflege", "region": "Köln", "dringlichkeit": "mittel"}),
        (
            "kanaele_empfehlen",
            {"branche": "Pflege", "region": "Köln", "dringlichkeit": "hoch", "budget": 500},
        ),
    ]


async def test_kanaele_empfehlen_accepts_capitalised_urgency() -> None:
    client = FakeClient({"kanaele_empfehlen": {"kanaele": []}})
    agent, _ = _agent(client)
    await agent.kanaele_empfehlen(None, branche="Bau", region="Köln", dringlichkeit=" Hoch ")
    assert client.calls[0][1]["dringlichkeit"] == "hoch"


async def test_channel_tools_send_only_named_arguments() -> None:
    """ADR-0038: ``berufsfeld`` optional; ``kanal_suchen`` prüft die Länge vor dem Aufruf."""
    client = FakeClient({"kanaele_empfehlen": {"kanaele": []}, "kanal_suchen": {"treffer": []}})
    agent, _ = _agent(client)
    for bad in ("", " x ", "a" * 81):
        with pytest.raises(ToolError):
            await agent.kanal_suchen(None, suchbegriff=bad)
    assert client.calls == []
    await agent.kanaele_empfehlen(None, branche="Bau", region="Köln", berufsfeld="handwerk_bau")
    await agent.kanal_suchen(None, suchbegriff=" TEST-Portal ")
    await agent.kanal_suchen(None, suchbegriff="TEST-Portal", berufsfeld="it", region="Köln")
    assert client.calls[0][1]["berufsfeld"] == "handwerk_bau"
    assert client.calls[1:] == [
        ("kanal_suchen", {"suchbegriff": "TEST-Portal"}),
        ("kanal_suchen", {"suchbegriff": "TEST-Portal", "berufsfeld": "it", "region": "Köln"}),
    ]


async def test_offer_from_channels_sends_kanal_ids_only() -> None:
    """#136 Schritt 5: Angebot nur aus Kanälen, nie mit package_id (#440)."""
    client = FakeClient({"create_offer": {"offer_id": "OFF-2", "final_price": 1050}})
    agent, state = _agent(client)
    await agent.create_offer(None, kanal_ids=["recK1", "recK4"])
    assert client.calls[0][0] == "create_offer"
    args = client.calls[0][1]
    assert args["kanal_ids"] == ["recK1", "recK4"]
    assert "package_id" not in args
    assert state.offer_ids == ["OFF-2"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"kanal_ids": []},
        {"kanal_ids": ["recK1", "recK1"]},
        {"kanal_ids": ["a", "b", "c", "d"]},
    ],
)
async def test_offer_needs_one_to_three_different_channels(kwargs: dict) -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    with pytest.raises(ToolError):
        await agent.create_offer(None, **kwargs)
    assert client.calls == []


# --- #523 (M17): Bestätigung als Zustand, Empfänger gebunden, Obergrenze ---


async def test_send_without_confirmation_is_rejected() -> None:
    """Versand ohne Bestätigung abgelehnt: kein confirm_email, also geht nichts an n8n."""
    client = FakeClient({"create_offer": {"offer_id": "OFF-1"}})
    agent, state = _agent(client)
    await agent.create_offer(None, kanal_ids=["recK1"])
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await agent.send_followup(None, email="a@example.com", followup_type="recap")
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await agent.send_followup(
            None, email="a@example.com", followup_type="offer", offer_id="OFF-1"
        )
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await agent.schedule_second_call(
            None, start_iso="2026-12-01T10:30:00+01:00", topic="x", email="a@example.com"
        )
    assert [c[0] for c in client.calls] == ["create_offer"]
    assert state.mails_sent == 0


async def test_confirm_email_needs_true_and_a_valid_address() -> None:
    agent, state = _agent(FakeClient())
    with pytest.raises(ToolError):
        await agent.confirm_email(None, email="a@example.com", confirmed=False)
    with pytest.raises(ToolError):
        await agent.confirm_email(None, email="kein-at", confirmed=True)
    assert state.confirmed_email is None
    out = await agent.confirm_email(None, email=" Anna@Example.com ", confirmed=True)
    assert out == {"email": "anna@example.com", "confirmed": True}
    assert state.confirmed_email == "anna@example.com"


async def test_mail_goes_only_to_the_confirmed_address() -> None:
    client = FakeClient()
    agent, state = _agent(client)
    await agent.confirm_email(None, email="anna@example.com", confirmed=True)
    with pytest.raises(ToolError, match="weicht"):
        await agent.send_followup(None, email="fremd@example.org", followup_type="recap")
    assert client.calls == []
    # gleiche Adresse in anderer Schreibweise: gesendet wird die bestätigte Fassung
    await agent.send_followup(None, email="Anna@Example.com", followup_type="recap")
    assert client.calls[0][1]["email"] == "anna@example.com"
    # Korrektur im Gespräch: erst neu bestätigen, dann geht es an die neue Adresse
    await agent.confirm_email(None, email="anna.neu@example.com", confirmed=True)
    with pytest.raises(ToolError, match="weicht"):
        await agent.send_followup(None, email="anna@example.com", followup_type="recap")
    await agent.send_followup(None, email="anna.neu@example.com", followup_type="recap")
    assert [c[1]["email"] for c in client.calls] == ["anna@example.com", "anna.neu@example.com"]
    assert state.mails_sent == 2


async def test_promises_are_remembered_only_after_n8n_stored_them() -> None:
    # #639: main.fallback_outcome meldet sie, wenn die Person danach auflegt
    client = FakeClient()
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.send_followup(None, email="a@example.com", followup_type="recap")
    assert not state.offer_sent
    await agent.send_followup(None, email="a@example.com", followup_type="offer", offer_id="OFF-1")
    await agent.schedule_second_call(None, start_iso="2026-12-01T10:30:00+01:00", topic="x")
    assert state.offer_sent and state.second_call_booked

    agent, state = _agent(FakeClient({"schedule_second_call": ToolsUnavailable("down")}))
    with pytest.raises(ToolError):
        await agent.schedule_second_call(None, start_iso="2026-12-01T10:30:00+01:00", topic="x")
    assert not state.second_call_booked


async def test_second_call_without_email_needs_no_confirmation() -> None:
    client = FakeClient({"schedule_second_call": {"termin_id": "T-1"}})
    agent, state = _agent(client)
    await agent.schedule_second_call(None, start_iso="2026-12-01T10:30:00+01:00", topic="x")
    assert client.calls == [
        ("schedule_second_call", {"start_iso": "2026-12-01T10:30:00+01:00", "topic": "x"})
    ]
    assert state.mails_sent == 0


def test_payment_link_description_announces_invoice_by_mail() -> None:
    doc = inspect.getdoc(SalesAgent.send_payment_link) or ""
    assert "Zahlungslink" not in doc
    assert "die Rechnung mit Bezahllink per Mail" in doc


async def test_payment_link_needs_purchase_address_and_email_state() -> None:
    client = FakeClient({"create_offer": {"offer_id": "OFF-1"}})
    agent, state = _agent(client)
    await agent.create_offer(None, kanal_ids=["recK1"])

    async def send(**kw: Any) -> None:
        args = {"offer_id": "OFF-1", "email": "a@example.com", "purchase_confirmed": True} | kw
        await agent.send_payment_link(None, **args)

    with pytest.raises(ToolError, match="Kaufzusage"):
        await send(purchase_confirmed=False)
    with pytest.raises(ToolError, match="Rechnungsanschrift"):
        await send()
    # eine abgelehnte Anschrift zählt nicht als bestätigt
    with pytest.raises(ToolError):
        await agent.save_billing_address(None, confirmed=False, **ADDRESS_ARGS)
    assert state.billing_confirmed is False
    await agent.save_billing_address(None, confirmed=True, **ADDRESS_ARGS)
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await send()
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    with pytest.raises(ToolError, match="weicht"):
        await send(email="b@example.com")
    assert "send_payment_link" not in [c[0] for c in client.calls]
    await send()
    assert client.calls[-1] == (
        "send_payment_link",
        {
            "offer_id": "OFF-1",
            "email": "a@example.com",
            "email_confirmed": True,
            "purchase_confirmed": True,
        },
    )


async def test_billing_state_only_after_successful_write() -> None:
    client = FakeClient({"save_billing_address": ToolsUnavailable("down")})
    agent, state = _agent(client)
    with pytest.raises(ToolError):
        await agent.save_billing_address(None, confirmed=True, **ADDRESS_ARGS)
    assert state.billing_confirmed is False


async def test_mail_cap_per_call() -> None:
    client = FakeClient({"send_followup": ToolRejected("test_mode", "x")})
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    # eine abgelehnte Mail zählt nicht
    with pytest.raises(ToolError):
        await agent.send_followup(None, email="a@example.com", followup_type="recap")
    assert state.mails_sent == 0
    client.responses = {"schedule_second_call": {"termin_id": "T", "confirmation_mail": "sent"}}
    for _ in range(MAX_MAILS_PER_CALL - 1):
        await agent.send_followup(None, email="a@example.com", followup_type="recap")
    await agent.schedule_second_call(
        None, start_iso="2026-12-01T10:30:00+01:00", topic="x", email="a@example.com"
    )
    assert state.mails_sent == MAX_MAILS_PER_CALL
    sent = len(client.calls)
    with pytest.raises(ToolError, match="Obergrenze"):
        await agent.send_followup(None, email="a@example.com", followup_type="recap")
    with pytest.raises(ToolError, match="Obergrenze"):
        await agent.schedule_second_call(
            None, start_iso="2026-12-02T10:30:00+01:00", topic="x", email="a@example.com"
        )
    # eine neu bestätigte Adresse hebt die Obergrenze nicht auf
    await agent.confirm_email(None, email="b@example.com", confirmed=True)
    with pytest.raises(ToolError, match="Obergrenze"):
        await agent.send_followup(None, email="b@example.com", followup_type="recap")
    assert len(client.calls) == sent
    # ohne Mail bleibt der Termin möglich
    await agent.schedule_second_call(None, start_iso="2026-12-02T10:30:00+01:00", topic="x")


async def test_failed_appointment_mail_does_not_count() -> None:
    client = FakeClient(
        {"schedule_second_call": {"termin_id": "T", "confirmation_mail": "failed: test_mode"}}
    )
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.schedule_second_call(
        None, start_iso="2026-12-01T10:30:00+01:00", topic="x", email="a@example.com"
    )
    assert state.mails_sent == 0


async def test_duplicate_appointment_without_mail_status_counts() -> None:
    """Wiederholung mit demselben Idempotency-Key: n8n antwortet mit duplicate und ohne
    confirmation_mail. Ob die Mail im ersten Lauf rausging, ist dann offen; die Obergrenze
    zählt den unklaren Fall mit (fail-closed, Graphify PR #569)."""
    client = FakeClient({"schedule_second_call": {"termin_id": "T", "duplicate": True}})
    agent, state = _agent(client)
    await agent.confirm_email(None, email="a@example.com", confirmed=True)
    await agent.schedule_second_call(
        None, start_iso="2026-12-01T10:30:00+01:00", topic="x", email="a@example.com"
    )
    assert state.mails_sent == 1


async def test_callback_agreed_without_confirmation_is_rejected() -> None:
    """#592: „Rückruf vereinbart“ ohne im Gespräch bestätigte Zeit wird abgelehnt und nicht
    gespeichert – sonst steht eine falsche Einwilligung im Datensatz."""
    client = FakeClient()
    agent, state = _agent(client)
    with pytest.raises(ToolError, match="nicht bestätigt"):
        await agent.log_call_outcome(
            None, outcome="callback_agreed", summary="Rückruf morgen", callback_iso="2026-12-09"
        )
    assert client.calls == []
    assert state.outcome_logged is False


async def test_confirm_callback_needs_true_and_a_time() -> None:
    agent, state = _agent(FakeClient())
    with pytest.raises(ToolError):
        await agent.confirm_callback(None, start_iso="2026-12-09", confirmed=False)
    with pytest.raises(ToolError, match="Zeitangabe"):
        await agent.confirm_callback(None, start_iso="  ", confirmed=True)
    assert state.confirmed_callback_iso is None
    out = await agent.confirm_callback(
        None, start_iso=" 2026-12-09T14:30:00+01:00 ", confirmed=True
    )
    assert out == {"start_iso": "2026-12-09T14:30:00+01:00", "confirmed": True}
    assert state.confirmed_callback_iso == "2026-12-09T14:30:00+01:00"


@pytest.mark.parametrize(
    "when",
    ["nächste Woche", "morgen um 10", "2026-13-01", "2026-W60", "2026-12-09 14:30", "14:30"],
)
async def test_confirm_callback_rejects_what_n8n_cannot_read(when: str) -> None:
    # #645: n8n setzte sonst still den Standard-Rückruf
    agent, state = _agent(FakeClient())
    with pytest.raises(ToolError, match="ISO 8601"):
        await agent.confirm_callback(None, start_iso=when, confirmed=True)
    assert state.confirmed_callback_iso is None


@pytest.mark.parametrize(
    ("confirmed", "logged"),
    [
        ("2026-12-09T14:30:00+01:00", "2026-12-09T13:30:00Z"),
        ("2026-12-09T14:30:00+01:00", "2026-12-09T14:30"),  # ohne Zone: Europe/Berlin
        ("2026-W50", "2026-W50"),
    ],
)
async def test_same_callback_time_in_another_notation_is_accepted(
    confirmed: str, logged: str
) -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    await agent.confirm_callback(None, start_iso=confirmed, confirmed=True)
    await agent.log_call_outcome(
        None, outcome="callback_agreed", summary="Rückruf", callback_iso=logged
    )
    assert client.calls[0][1]["callback_iso"] == confirmed


async def test_callback_agreed_uses_the_confirmed_time() -> None:
    client = FakeClient()
    agent, state = _agent(client)
    await agent.confirm_callback(None, start_iso="2026-12-09T14:30:00+01:00", confirmed=True)
    # gleiche Zeit in anderer Schreibweise: gesendet wird die bestätigte Fassung
    await agent.log_call_outcome(
        None,
        outcome="callback_agreed",
        summary="Rückruf",
        callback_iso=" 2026-12-09T14:30:00+01:00 ",
    )
    assert client.calls == [
        (
            "log_call_outcome",
            {
                "outcome": "callback_agreed",
                "summary": "Rückruf",
                "next_step": None,
                "objection_type": "none",
                "interest_level": None,
                "callback_iso": "2026-12-09T14:30:00+01:00",
                "confidence": "medium",
            },
        )
    ]
    assert state.outcome_logged is True and state.outcome == "callback_agreed"


async def test_callback_agreed_without_argument_uses_confirmed_time() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    await agent.confirm_callback(None, start_iso="2026-12-09", confirmed=True)
    await agent.log_call_outcome(None, outcome="callback_agreed", summary="Rückruf")
    assert client.calls[0][1]["callback_iso"] == "2026-12-09"


async def test_callback_agreed_with_a_deviating_time_is_rejected() -> None:
    client = FakeClient()
    agent, _ = _agent(client)
    await agent.confirm_callback(None, start_iso="2026-12-09T14:30:00+01:00", confirmed=True)
    with pytest.raises(ToolError, match="weicht"):
        await agent.log_call_outcome(
            None,
            outcome="callback_agreed",
            summary="Rückruf",
            callback_iso="2026-12-10T09:00:00+01:00",
        )
    assert client.calls == []


async def test_second_appointment_booked_is_not_gated_yet() -> None:
    """#592, Akzeptanzkriterium 5: `second_appointment_booked` hat dieselbe Fehlerklasse, ist
    aber nicht abgesichert – hier festgehalten, nicht behoben. Wird das Gate ergänzt, fällt
    dieser Test weg."""
    client = FakeClient()
    agent, state = _agent(client)
    await agent.log_call_outcome(None, outcome="second_appointment_booked", summary="Termin")
    assert client.calls[0][1]["outcome"] == "second_appointment_booked"
    assert state.outcome_logged is True
