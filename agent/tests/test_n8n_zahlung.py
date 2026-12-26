"""Stripe-Zahlung (#20, ADR-0006/0018): Rechnung, Webhook-Echtheit, Buchung, täglicher Abgleich."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import pytest
from n8n_code import (
    N8N_DIR,
    SRC_DIR,
    config_rows,
    ensure_luxon,
    extract_js,
    first_json,
    load_src,
    run_node,
)

NOW_TS = 1795683600  # 2026-11-26T09:00:00Z = NOW aus n8n_code
OFFER = {
    "id": "recOFFER000000001",
    "Angebot-ID": "call-TEST-0001:create_offer:2",
    "Endpreis": 1490,
    "Status": "sent",
    "Gültig bis": "2026-12-10",
    "Lead": ["recTESTLEAD000001"],
    "Testdaten": True,
}
LEAD = {
    "id": "recTESTLEAD000001",
    "Firma": "TEST Musterbau GmbH",
    "Testdaten": True,
    "Rechnungsempfänger": "TEST Musterbau GmbH",
    "Rechnung Straße": "Teststraße 1",
    "Rechnung PLZ": "10115",
    "Rechnung Ort": "Berlin",
}
PAY = {
    "id": "recPAY0000000001",
    "Zahlungs-Ref": "in_TEST000000001",
    "Betrag erwartet": 1773.1,
    "Status": "pending",
    "Testdaten": True,
    "Lead": ["recTESTLEAD000001"],
    "Angebot": ["recOFFER000000001"],
}
CFG = {"payment_enabled": "true", "stripe_tax_rate_id": "txr_TEST123", "zahlungsziel_tage": "14"}


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("zahlung.ts")


# ---------- A) Rechnung ----------


def _prepare(src: str, cfg: dict[str, str] | None = None, **nodes: Any) -> dict[str, Any]:
    base = {
        "Create invoice": [{"angebot_id": OFFER["Angebot-ID"], "email": "kunde@example.com"}],
        "Invoice: load config": config_rows(**(CFG if cfg is None else cfg)),
        "Invoice: find offer": [dict(OFFER)],
        "Invoice: find payment": [],
        "Invoice: find follow-up": [],
        "Invoice: get lead": [dict(LEAD)],
    }
    base.update(
        {
            k.replace("_", " ")
            .replace("Invoice ", "Invoice: ")
            .replace("follow up", "follow-up"): v
            for k, v in nodes.items()
        }
    )
    return first_json(run_node(extract_js(src, "Invoice: prepare"), nodes=base))


def test_invoice_disabled_without_config_flag(src: str) -> None:
    out = _prepare(src, cfg={k: v for k, v in CFG.items() if k != "payment_enabled"})
    assert out["response"]["error"]["code"] == "payment_not_enabled"


def test_invoice_requires_tax_rate_and_valid_offer(src: str) -> None:
    no_tax = _prepare(src, cfg={k: v for k, v in CFG.items() if k != "stripe_tax_rate_id"})
    assert no_tax["response"]["error"]["code"] == "tax_rate_missing"
    expired = _prepare(src, Invoice_find_offer=[dict(OFFER, **{"Gültig bis": "2026-11-20"})])
    assert expired["response"]["error"]["code"] == "offer_expired"
    rejected = _prepare(src, Invoice_find_offer=[dict(OFFER, Status="rejected")])
    assert rejected["response"]["error"]["code"] == "offer_not_open"
    assert "rejected" in rejected["response"]["error"]["message"]


def test_draft_offer_names_the_missing_step(src: str) -> None:
    """#640 Punkt 8: Die Meldung sagt, dass das Angebot erst verschickt werden muss."""
    error = _prepare(src, Invoice_find_offer=[dict(OFFER, Status="draft")])["response"]["error"]
    assert error["code"] == "offer_not_open"
    assert "Entwurf" in error["message"] and "send_followup" in error["message"]


def test_draft_offer_with_open_invoice_returns_that_invoice(src: str) -> None:
    """Nur durch Handarbeit in Airtable möglich: Die Rechnung gibt es schon, also keine zweite."""
    open_pay = dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")
    out = _prepare(
        src, Invoice_find_offer=[dict(OFFER, Status="draft")], Invoice_find_payment=[open_pay]
    )
    assert out["_action"] == "reply"
    assert out["response"]["data"]["payment_ref"] == PAY["Zahlungs-Ref"]
    assert out["response"]["data"]["existing"] is True


def test_paid_offer_with_pending_payment_counts_as_paid(src: str) -> None:
    """#640 Punkt 14: Zwischenstand des Webhooks (Angebot gebucht, Zahlung noch nicht)."""
    open_pay = dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")
    out = _prepare(
        src, Invoice_find_offer=[dict(OFFER, Status="paid")], Invoice_find_payment=[open_pay]
    )
    assert out["response"]["error"]["code"] == "already_paid"


@pytest.mark.parametrize(
    ("other", "blocked"),
    [
        ({"Status": "sent", "Gesendet am": "2026-11-26T08:00:00.000Z"}, True),
        ({"Status": "accepted", "Gesendet am": "2026-11-26T08:00:00.000Z"}, True),
        ({"Status": "sent", "Gesendet am": "2026-11-24T08:00:00.000Z"}, False),  # älter
        ({"Status": "rejected", "Gesendet am": "2026-11-26T08:00:00.000Z"}, False),
        ({"Status": "draft"}, False),  # nie verschickt
    ],
)
def test_invoice_only_for_the_newest_offer(src: str, other: dict[str, Any], blocked: bool) -> None:
    """Audit Fund 7 (Entscheidung Denis, 2026-12-26)."""
    own = dict(OFFER, **{"Gesendet am": "2026-11-25T08:00:00.000Z"})
    out = _prepare(
        src,
        Invoice_find_offer=[own],
        Invoice_find_lead_offers=[own, {"id": "recOTHER000000001", **other}],
        Invoice_find_payment=[dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")],
    )
    if blocked:
        assert out["response"]["error"]["code"] == "offer_superseded"
    else:
        assert out["response"]["data"]["existing"] is True


def test_invoice_reuses_open_payment_link(src: str) -> None:
    open_pay = dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")
    out = _prepare(src, Invoice_find_payment=[open_pay])
    assert out["_action"] == "reply"
    assert out["response"]["data"]["existing"] is True
    assert out["response"]["data"]["link"] == "https://invoice.stripe.com/i/test"
    paid = _prepare(src, Invoice_find_payment=[dict(PAY, Status="paid")])
    assert paid["response"]["error"]["code"] == "already_paid"


def test_invoice_request_has_deadline_tax_brand_and_net_amount(src: str) -> None:
    out = _prepare(src)
    assert out["_action"] == "create"
    inv = parse_qs(out["invoice_form"])
    assert inv["collection_method"] == ["send_invoice"]
    assert inv["days_until_due"] == ["14"]
    assert inv["currency"] == ["eur"]
    assert inv["default_tax_rates[]"] == ["txr_TEST123"]
    assert inv["footer"] == ["StepSales, eine Marke der Step2Job GmbH"]
    assert inv["metadata[stepsales]"] == ["1"]
    assert inv["metadata[angebot_id]"] == [OFFER["Angebot-ID"]]
    assert inv["custom_fields[0][name]"] == ["Leistungsdatum"]
    assert inv["custom_fields[0][value]"] == ["26.11.2026"]  # § 14 Abs. 4 Nr. 6 UStG
    assert inv["rendering[pdf][page_size]"] == ["a4"]  # sonst Letter (#134)
    assert len(out["items"]) == 1
    item = parse_qs(out["items"][0]["form"])
    assert item["amount"] == ["149000"]
    assert out["items"][0]["key"].endswith(
        "-item"
    )  # Schlüssel wie vor #136, Wiederholungen bleiben idempotent
    assert parse_qs(out["customer_form"])["email"] == ["kunde@example.com"]
    assert out["test"] is True


POS = [
    {"kanal_id": "recK1", "name": "StepStone", "laufzeit_tage": 30, "preis_netto": 980},
    {"kanal_id": "recK4", "name": "Kleinanzeigen Basis", "laufzeit_tage": 30, "preis_netto": 70},
]


def test_invoice_has_one_line_per_channel_and_discount_line(src: str) -> None:
    """#136 Schritt 5: Position je Kanal, Rabatt als Minus-Position, Summe = Endpreis."""
    offer = dict(
        OFFER,
        Positionen=json.dumps(POS),
        Rabatt=0.05,
        Rabattgrund="Sofortentscheid",
        Endpreis=997.5,
    )
    out = _prepare(src, Invoice_find_offer=[offer])
    assert out["_action"] == "create"
    forms = [parse_qs(i["form"]) for i in out["items"]]
    assert [f["amount"][0] for f in forms] == ["98000", "7000", "-5250"]
    assert forms[0]["description"][0].startswith("StepStone, 30 Tage (")
    assert forms[2]["description"][0] == "Rabatt 5 %: Sofortentscheid"
    assert sum(int(f["amount"][0]) for f in forms) == 99750
    assert len({i["key"] for i in out["items"]}) == 3
    assert out["items"][0]["key"].endswith("-item")

    no_discount = _prepare(
        src, Invoice_find_offer=[dict(OFFER, Positionen=json.dumps(POS), Endpreis=1050)]
    )
    assert len(no_discount["items"]) == 2

    named = [dict(POS[0], name="Portal 60 Tage", laufzeit_tage=60)]
    one = _prepare(
        src, Invoice_find_offer=[dict(OFFER, Positionen=json.dumps(named), Endpreis=980)]
    )
    desc = parse_qs(one["items"][0]["form"])["description"][0]
    assert desc.startswith("Portal 60 Tage (")  # Laufzeit nicht doppelt

    too_high = _prepare(
        src, Invoice_find_offer=[dict(OFFER, Positionen=json.dumps(POS), Endpreis=2000)]
    )
    assert too_high["response"]["error"]["code"] == "price_mismatch"


def test_invoice_blocks_dnc_lead_before_any_stripe_call(src: str) -> None:
    out = _prepare(src, Invoice_get_lead=[dict(LEAD, DNC=True)])
    assert out["_action"] == "reply"
    assert out["response"]["error"]["code"] == "lead_dnc"
    assert out["_log"]["Stufe"] == "warn"
    assert out["_log"]["Lead-ID"] == LEAD["id"]
    by_status = _prepare(src, Invoice_get_lead=[dict(LEAD, Status="dnc")])
    assert by_status["response"]["error"]["code"] == "lead_dnc"


@pytest.mark.parametrize("test_mode", [None, "true", "TRUE", ""])
def test_invoice_test_mode_only_for_test_leads(src: str, test_mode: str | None) -> None:
    cfg = dict(CFG) if test_mode is None else dict(CFG, test_mode=test_mode)
    real_offer = dict(OFFER, Testdaten=False)
    real_lead = dict(LEAD, Testdaten=False)
    blocked = _prepare(src, cfg=cfg, Invoice_find_offer=[real_offer], Invoice_get_lead=[real_lead])
    assert blocked["response"]["error"]["code"] == "test_mode"
    assert blocked["_log"]["Kurztext"].startswith("Rechnung gesperrt")
    assert _prepare(src, cfg=cfg)["_action"] == "create"


def test_invoice_real_lead_allowed_when_test_mode_is_off(src: str) -> None:
    out = _prepare(
        src,
        cfg=dict(CFG, test_mode="false"),
        Invoice_find_offer=[dict(OFFER, Testdaten=False)],
        Invoice_get_lead=[dict(LEAD, Testdaten=False)],
    )
    assert out["_action"] == "create"
    assert out["test"] is False


@pytest.mark.parametrize(
    "missing",
    [
        {"Rechnung Straße": ""},
        {"Rechnung PLZ": "1011"},
        {"Rechnung PLZ": None},
        {"Rechnung Ort": " "},
    ],
)
def test_invoice_needs_complete_billing_address(src: str, missing: dict[str, Any]) -> None:
    out = _prepare(src, Invoice_get_lead=[dict(LEAD, **missing)])
    assert out["_action"] == "reply"
    assert out["response"]["error"]["code"] == "billing_address_missing"
    assert "_log" not in out


def test_invoice_customer_carries_billing_address(src: str) -> None:
    cus = parse_qs(_prepare(src)["customer_form"])
    assert cus["name"] == ["TEST Musterbau GmbH"]
    assert cus["address[line1]"] == ["Teststraße 1"]
    assert cus["address[postal_code]"] == ["10115"]
    assert cus["address[city]"] == ["Berlin"]
    assert cus["address[country]"] == ["DE"]
    holding = dict(LEAD, **{"Rechnungsempfänger": "TEST Holding AG"})
    other = _prepare(src, Invoice_get_lead=[holding])
    assert parse_qs(other["customer_form"])["name"] == ["TEST Holding AG"]
    fallback = _prepare(src, Invoice_get_lead=[dict(LEAD, **{"Rechnungsempfänger": ""})])
    assert parse_qs(fallback["customer_form"])["name"] == ["TEST Musterbau GmbH"]


def test_invoice_memo_names_brand_and_offer(src: str) -> None:
    inv = parse_qs(_prepare(src)["invoice_form"])
    assert inv["description"] == [
        "StepSales, eine Marke der Step2Job GmbH · Angebot " + OFFER["Angebot-ID"]
    ]


def test_invoice_rejects_offer_of_other_lead(src: str) -> None:
    call = {"angebot_id": OFFER["Angebot-ID"], "email": "kunde@example.com"}
    other = _prepare(src, Create_invoice=[dict(call, lead_id="recOTHERLEAD00001")])
    assert other["response"]["error"]["code"] == "offer_lead_mismatch"
    same = _prepare(src, Create_invoice=[dict(call, lead_id=LEAD["id"])])
    assert same["_action"] == "create"


def test_invoice_existing_link_is_not_sent_again(src: str) -> None:
    open_pay = dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")
    out = _prepare(src, Invoice_find_payment=[open_pay])
    assert out["_action"] == "reply"  # kein Weg zu „Stripe: send invoice“
    assert out["response"]["data"]["existing"] is True
    assert out["response"]["data"]["sent"] is False  # kein Nachweis in Follow-ups


FU_ID = PAY["Zahlungs-Ref"] + ":payment_link"


@pytest.mark.parametrize(
    ("followups", "sent"),
    [
        ([{"id": "recFU00000000001", "FU-ID": FU_ID, "Status": "sent"}], True),
        ([{"id": "recFU00000000001", "FU-ID": FU_ID, "Status": "failed"}], False),
        ([{"id": "recFU00000000001", "FU-ID": FU_ID, "Status": "planned"}], False),
        # Nachweis einer früheren Rechnung zum selben Angebot zählt nicht für die offene
        (
            [
                {
                    "id": "recFU00000000002",
                    "FU-ID": "in_OLD0000000001:payment_link",
                    "Status": "sent",
                }
            ],
            False,
        ),
        ([{"id": "recFU00000000003", "Status": "sent"}], False),
        ([], False),
    ],
)
def test_existing_invoice_reports_whether_it_was_sent(
    src: str, followups: list[dict[str, Any]], sent: bool
) -> None:
    """Graphify-Befund zu #171: Ein gescheiterter Versand darf beim zweiten Aufruf nicht als
    verschickt gelten."""
    open_pay = dict(PAY, Zahlungslink="https://invoice.stripe.com/i/test")
    out = _prepare(src, Invoice_find_payment=[open_pay], Invoice_find_follow_up=followups)
    assert out["response"]["data"]["existing"] is True
    assert out["response"]["data"]["sent"] is sent


def _after_send(src: str, send: dict[str, Any]) -> dict[str, Any]:
    return first_json(
        run_node(
            extract_js(src, "Invoice: after send"),
            nodes={
                "Invoice: prepare": [
                    {
                        "test": True,
                        "ref": "SS-recOFFER000000001-x",
                        "email": "kunde@example.com",
                        "lead_id": LEAD["id"],
                        "offer_id": OFFER["id"],
                    }
                ],
                "Invoice: build records": [
                    {
                        "response": {
                            "ok": True,
                            "data": {"payment_ref": "in_TEST000000001", "existing": False},
                        }
                    }
                ],
                "Stripe: send invoice": [send],
            },
        )
    )


def test_sent_invoice_is_recorded_as_payment_link_followup(src: str) -> None:
    out = _after_send(src, {"statusCode": 200, "body": {"id": "in_TEST000000001"}})
    fu = out["followup"]
    assert fu["FU-ID"] == "in_TEST000000001:payment_link"  # je Stripe-Rechnung eindeutig
    assert fu["Stufe"] == "payment_link" and fu["Status"] == "sent"
    assert fu["Empfänger"] == "kunde@example.com"  # „Nach Zahlung“ liest die Adresse von hier
    assert fu["Lead"] == [LEAD["id"]] and fu["Angebot"] == [OFFER["id"]]
    assert fu["Gesendet am"].startswith("2026-11-26T09:00:00")
    assert fu["Testdaten"] is True
    assert out["sent"] is True
    assert out["response"]["ok"] is True
    assert out["response"]["data"]["sent"] is True
    assert "log" not in out


@pytest.mark.parametrize(
    "send",
    [
        {"statusCode": 400, "body": {"error": {"message": "Invoice cannot be sent"}}},
        {"statusCode": 200, "body": {"id": "in_OTHER00000001"}},
        {},
    ],
)
def test_failed_send_is_logged_and_reported(src: str, send: dict[str, Any]) -> None:
    out = _after_send(src, send)
    assert out["sent"] is False
    assert out["followup"]["Status"] == "failed"
    assert "Gesendet am" not in out["followup"]
    assert out["followup"]["Fehler"]
    assert out["log"]["Stufe"] == "error" and out["log"]["Quelle"] == "stripe"
    assert out["log"]["Kurztext"] == "Rechnungsversand fehlgeschlagen · in_TEST000000001"
    assert out["log"]["Lead-ID"] == LEAD["id"]
    assert out["response"]["ok"] is False
    assert out["response"]["error"]["code"] == "invoice_send_failed"


def test_send_node_calls_stripe_send_with_own_idempotency_key(src: str) -> None:
    start = src.index("name: 'Stripe: send invoice'")
    block = src[start : start + 900]
    assert "/send" in block and "method: 'POST'" in block
    assert "}}-send" in block
    assert "neverError: true" in block
    assert "credentials: STRIPE" in block
    # kein zweiter Versand über „Mail senden“ für dieselbe Rechnung
    assert "9uPWJkD0fqWwTC2R" not in src and "payment_link_v1" not in src


def _record(src: str, livemode: bool, prior: list[dict[str, Any]] | None = None) -> Any:
    return run_node(
        extract_js(src, "Invoice: build records"),
        nodes={
            "Invoice: recheck payment": prior or [],
            "Invoice: prepare": [
                {"test": True, "lead_id": LEAD["id"], "offer_id": OFFER["id"], "idem": "x"}
            ],
            "Invoice: get lead": [dict(LEAD, Status="proposal_pending")],
            "Stripe: finalize invoice": [
                {
                    "id": "in_TEST000000001",
                    "status": "open",
                    "total": 177310,
                    "livemode": livemode,
                    "hosted_invoice_url": "https://invoice.stripe.com/i/test",
                    "due_date": NOW_TS + 14 * 86400,
                }
            ],
        },
    )


def test_invoice_records_expected_gross_amount(src: str) -> None:
    out = first_json(_record(src, livemode=False))
    assert out["payment"]["Betrag erwartet"] == 1773.1
    assert out["payment"]["Status"] == "pending"
    assert out["payment"]["Zahlungs-Ref"] == "in_TEST000000001"
    assert out["lead_update"] is True
    assert out["offer_update"] is True
    assert out["offer"]["Status"] == "payment_pending"
    assert out["response"]["data"]["due_date"] == "2026-12-10"


def test_late_retry_does_not_reset_booked_payment(src: str) -> None:
    """Graphify, PR #539: Webhook hat schon gebucht, ein verspäteter Lauf schreibt danach."""
    paid = {"id": "recPAY0000000001", "Zahlungs-Ref": "in_TEST000000001", "Status": "paid"}
    out = first_json(_record(src, livemode=False, prior=[paid]))
    assert "Status" not in out["payment"]
    assert out["offer_update"] is False
    assert out["lead_update"] is False
    other = {"id": "recPAY0000000009", "Zahlungs-Ref": "in_OTHER", "Status": "paid"}
    assert first_json(_record(src, livemode=False, prior=[other]))["payment"]["Status"] == "pending"
    chain = src[src.index("export default workflow") :]
    assert "invFinalize.to(invRecheck.to(invRecord" in chain


@pytest.mark.parametrize("status", ["pending", "amount_mismatch", "paid"])
def test_existing_payment_row_keeps_all_statuses(src: str, status: str) -> None:
    """#543: Gibt es die Zeile schon, schreibt nur noch der Webhook Status.

    Bucht der Webhook zwischen „Invoice: recheck payment“ und „Invoice: store payment“, sieht der
    Lauf noch `pending`. Weil er dann weder Zahlung noch Angebot noch Lead anfasst, bleibt die
    Buchung erhalten; auch `amount_mismatch` setzt das Angebot nicht mehr zurück.
    """
    row = {"id": "recPAY0000000001", "Zahlungs-Ref": "in_TEST000000001", "Status": status}
    out = first_json(_record(src, livemode=False, prior=[row]))
    assert "Status" not in out["payment"]
    assert out["offer_update"] is False
    assert out["lead_update"] is False
    chain = src[src.index("export default workflow") :]
    assert "invStorePayment.to(invOfferNeeded" in chain
    assert "invOfferNeeded\n      .onTrue(invOfferPayload" in chain


def test_invoice_refuses_live_invoice_for_test_lead(src: str) -> None:
    with pytest.raises(RuntimeError, match="Stripe-Modus"):
        _record(src, livemode=True)


# ---------- B) Webhook ----------


def _event(**obj: Any) -> str:
    invoice = {"id": "in_TEST000000001", "amount_paid": 177310, "currency": "eur"}
    invoice.update(obj)
    return json.dumps(
        {
            "id": "evt_TEST000000001",
            "type": "invoice.paid",
            "livemode": False,
            "data": {"object": invoice},
        }
    )


def _parse(src: str, body: Any) -> dict[str, Any]:
    # Rohtext nach bestandener Signaturprüfung (test_n8n_webhook_auth.py), Zeitstempel davor
    raw = body if isinstance(body, str) else json.dumps(body)
    nodes = {"Read signature": [{"signed_payload": "1764147600." + raw}]}
    return first_json(run_node(extract_js(src, "Parse event"), nodes=nodes))


def test_parse_takes_only_event_id(src: str) -> None:
    assert _parse(src, json.loads(_event())) == {"ok": True, "event_id": "evt_TEST000000001"}


@pytest.mark.parametrize("body", [{}, {"id": "in_123"}, {"id": "evt_x'"}, None, "kein JSON"])
def test_parse_rejects_bad_id(src: str, body: Any) -> None:
    assert _parse(src, body) == {"ok": False, "reason": "event_id_invalid"}


def _verify(src: str, res: dict[str, Any]) -> dict[str, Any]:
    return first_json(
        run_node(
            extract_js(src, "Verify event"),
            input_json=res,
            nodes={"Parse event": [{"ok": True, "event_id": "evt_TEST000000001"}]},
        )
    )


def test_event_from_stripe_is_used(src: str) -> None:
    out = _verify(src, {"statusCode": 200, "body": json.loads(_event())})
    assert out["valid"] is True and out["type"] == "invoice.paid"
    assert out["object"]["id"] == "in_TEST000000001" and out["livemode"] is False


@pytest.mark.parametrize(
    ("res", "reason"),
    [
        ({"statusCode": 404, "body": {"error": {}}}, "event_not_found"),
        (
            {"statusCode": 200, "body": dict(json.loads(_event()), id="evt_OTHER0000001")},
            "event_invalid",
        ),
        ({"statusCode": 200, "body": {"id": "evt_TEST000000001"}}, "event_invalid"),
    ],
)
def test_event_rejected(src: str, res: dict[str, Any], reason: str) -> None:
    assert _verify(src, res) == {"valid": False, "reason": reason}


def _decide(src: str, payments: list[dict[str, Any]], **obj: Any) -> dict[str, Any]:
    invoice = {"id": "in_TEST000000001", "amount_paid": 177310, "currency": "eur"}
    invoice.update(obj)
    ev = {
        "valid": True,
        "event_id": "evt_TEST000000001",
        "type": "invoice.paid",
        "livemode": obj.pop("livemode", False) if "livemode" in obj else False,
        "object": invoice,
    }
    return first_json(
        run_node(
            extract_js(src, "Webhook: decide"),
            nodes={"Verify event": [ev], "Webhook: find payment": payments},
        )
    )


def test_paid_when_amount_matches(src: str) -> None:
    out = _decide(src, [dict(PAY)], status_transitions={"paid_at": NOW_TS - 60})
    assert out["_action"] == "paid"
    assert out["payment"]["Status"] == "paid"
    assert out["payment"]["Betrag erhalten"] == 1773.1
    assert out["payment"]["Stripe Event-ID"] == "evt_TEST000000001"
    assert out["payment"]["Bezahlt am"] == "2026-11-26T08:59:00.000Z"
    assert out["offer"] == {"id": "recOFFER000000001", "Status": "paid"}
    assert out["lead"] == {"id": "recTESTLEAD000001", "Status": "paid"}


def test_external_payment_without_attempt_counts_as_bank_transfer(src: str) -> None:
    # Neuere Stripe-API: kein paid_out_of_band mehr, extern bezahlt = nie versucht
    out = _decide(src, [dict(PAY)], attempted=False, attempt_count=0)
    assert out["payment"]["Methode"] == "bank_transfer"
    out = _decide(src, [dict(PAY)], attempted=True, attempt_count=1)
    assert "Methode" not in out["payment"]


def test_out_of_band_counts_as_bank_transfer(src: str) -> None:
    out = _decide(src, [dict(PAY)], paid_out_of_band=True)
    assert out["payment"]["Methode"] == "bank_transfer"
    assert out["payment"]["Status"] == "paid"


def test_amount_mismatch_never_marks_paid(src: str) -> None:
    out = _decide(src, [dict(PAY)], amount_paid=100000)
    assert out["_action"] == "mismatch"
    assert out["payment"]["Status"] == "amount_mismatch"
    assert "offer" not in out
    assert out["_log"]["Stufe"] == "error"
    wrong_currency = _decide(src, [dict(PAY)], currency="usd")
    assert wrong_currency["payment"]["Status"] == "amount_mismatch"


def test_duplicate_event_is_idempotent(src: str) -> None:
    again = _decide(src, [dict(PAY, **{"Stripe Event-ID": "evt_TEST000000001"})])
    assert again["_action"] == "reply"
    assert again["response"]["duplicate"] is True
    done = _decide(src, [dict(PAY, Status="paid", **{"Stripe Event-ID": "evt_OTHER"})])
    assert done["response"]["duplicate"] is True


def test_unknown_invoice_and_live_mode_for_test_payment_are_logged(src: str) -> None:
    unknown = _decide(src, [])
    assert unknown["_action"] == "log"
    assert "ohne Zuordnung" in unknown["_log"]["Kurztext"]
    live = _decide(src, [dict(PAY)], livemode=True)
    assert live["_action"] == "log"
    assert live["_log"]["Stufe"] == "critical"
    assert "payment" not in live


# ---------- #640 Punkt 14: Teilfehler und Wiederholung durch Stripe ----------

UPDATES = {
    "Webhook: update offer": "offer",
    "Webhook: update lead": "lead",
    "Webhook: update payment": "payment",
    "Webhook: mark mismatch": "payment",
}


@pytest.fixture(scope="module")
def edges(tmp_path_factory: pytest.TempPathFactory) -> dict[tuple[str, int], str]:
    """Verbindungen aus dem Quelltext, gelesen mit compare_export.mjs gegen einen leeren Export."""
    ensure_luxon()
    export = tmp_path_factory.mktemp("zahlung") / "export.json"
    dummy = {"name": "Dummy", "type": "n8n-nodes-base.noOp", "typeVersion": 1, "parameters": {}}
    export.write_text(json.dumps({"nodes": [dummy], "connections": {}}), encoding="utf-8")
    script: Path = N8N_DIR / "scripts" / "compare_export.mjs"
    source = SRC_DIR / "zahlung.ts"
    proc = subprocess.run(
        ["node", str(script), "--export", str(export), "--source", str(source), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1, proc.stderr
    pattern = re.compile(r"nur im Quelltext: (.+) \[main (\d+)\] → (.+) \[main 0\]")
    found: dict[tuple[str, int], str] = {}
    for finding in json.loads(proc.stdout)["findings"]:
        match = pattern.fullmatch(finding["text"])
        if match:
            key = (match[1], int(match[2]))
            assert key not in found, f"{key} verzweigt parallel"
            found[key] = match[3]
    return found


def _state() -> dict[str, Any]:
    return {
        "payment": dict(PAY),
        "offer": {"id": OFFER["id"], "Status": "payment_pending"},
        "lead": {"id": LEAD["id"], "Status": "payment_pending"},
        "logs": {},
    }


def _deliver(
    src: str,
    edges: dict[tuple[str, int], str],
    state: dict[str, Any],
    amount: int,
    fail: str | None = None,
    written: bool = False,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Eine Zustellung von Stripe ab „Webhook: find payment“.

    ``fail``: Dieser Node bricht den Lauf ab; mit ``written`` erst nach dem Schreiben (Antwort von
    Airtable verloren). Rückgabe: Antwort an Stripe (None = Abbruch, Stripe wiederholt) und die
    Schreib-Nodes in ihrer Reihenfolge.
    """
    decision = _decide(src, [dict(state["payment"])], amount_paid=amount)
    routes = {"paid": 0, "mismatch": 1, "log": 2, "reply": 3}
    node = edges["Webhook: route", routes[decision["_action"]]]
    data: dict[str, Any] = {}
    writes: list[str] = []
    while node != "Respond 200":
        output = 0
        if node.endswith(" payload"):
            data = first_json(
                run_node(extract_js(src, node), nodes={"Webhook: decide": [decision]})
            )
        elif node == "Webhook: mismatch?":
            output = 0 if decision["_action"] == "mismatch" else 1
        else:
            writes.append(node)
            if node == fail and not written:
                return None, writes
            if node == "Webhook: write log":
                state["logs"][data["Kurztext"]] = data
            else:
                row = state[UPDATES[node]]
                assert data["id"] == row["id"]
                row.update(data)
            if node == fail:
                return None, writes
        node = edges[node, output]
    return decision["response"], writes


@pytest.mark.parametrize("written", [False, True])
@pytest.mark.parametrize(
    "fail", ["Webhook: update offer", "Webhook: update lead", "Webhook: update payment"]
)
def test_retry_completes_booking_after_partial_failure(
    src: str, edges: dict[tuple[str, int], str], fail: str, written: bool
) -> None:
    state = _state()
    response, _ = _deliver(src, edges, state, 177310, fail=fail, written=written)
    assert response is None  # keine Antwort 200, Stripe stellt erneut zu
    # „Nach Zahlung“, Dashboard und Tagesbericht lesen die Zahlung: Sie darf nie vor Angebot und
    # Lead auf paid stehen, sonst laufen Einladung und Status auf halbem Stand.
    if state["payment"]["Status"] == "paid":
        assert state["offer"]["Status"] == state["lead"]["Status"] == "paid"
    response, _ = _deliver(src, edges, state, 177310)
    assert response is not None and response["ok"] is True
    assert {state[k]["Status"] for k in ("payment", "offer", "lead")} == {"paid"}
    assert state["payment"]["Betrag erhalten"] == 1773.1
    assert state["logs"] == {}

    # „Nach Zahlung“ hat inzwischen übernommen: Eine dritte Zustellung schreibt nichts mehr.
    state["lead"]["Status"] = "onboarding_pending"
    response, writes = _deliver(src, edges, state, 177310)
    assert response == {"ok": True, "duplicate": True}
    assert writes == []
    assert state["lead"]["Status"] == "onboarding_pending"


def test_mismatch_route_writes_log_and_marks_payment(
    src: str, edges: dict[tuple[str, int], str]
) -> None:
    """Weg der Aktion ``mismatch`` über die Verbindungen; ``log`` teilt die Nodes ohne Buchung."""
    state = _state()
    response, writes = _deliver(src, edges, state, 100000)
    assert response == {"ok": True, "status": "amount_mismatch"}
    assert writes == ["Webhook: write log", "Webhook: mark mismatch"]
    assert state["payment"]["Status"] == "amount_mismatch"
    assert state["payment"]["Betrag erhalten"] == 1000
    assert list(state["logs"]) == ["Zahlungsbetrag weicht ab · in_TEST000000001"]

    wrong_mode = _state()
    wrong_mode["payment"]["Testdaten"] = False
    response, writes = _deliver(src, edges, wrong_mode, 177310)
    assert response == {"ok": True, "mode_mismatch": True}
    assert writes == ["Webhook: write log"]
    assert wrong_mode["payment"]["Status"] == "pending"


@pytest.mark.parametrize("written", [False, True])
@pytest.mark.parametrize("fail", ["Webhook: write log", "Webhook: mark mismatch"])
def test_retry_keeps_log_entry_of_amount_mismatch(
    src: str, edges: dict[tuple[str, int], str], fail: str, written: bool
) -> None:
    state = _state()
    response, _ = _deliver(src, edges, state, 100000, fail=fail, written=written)
    assert response is None
    if fail == "Webhook: write log":
        # Zahlung unberührt: Die nächste Zustellung erkennt die Abweichung noch.
        assert state["payment"] == PAY
    response, _ = _deliver(src, edges, state, 100000)
    assert response is not None and response["ok"] is True
    assert state["payment"]["Status"] == "amount_mismatch"
    assert list(state["logs"]) == ["Zahlungsbetrag weicht ab · in_TEST000000001"]
    assert state["offer"]["Status"] == state["lead"]["Status"] == "payment_pending"


# ---------- C) Täglicher Abgleich ----------


def test_daily_reports_overdue_and_missed_webhook_without_booking(src: str) -> None:
    meta = {"stepsales": "1", "lead_id": "recTESTLEAD000001"}
    overdue = {
        "id": "in_OVERDUE0000001",
        "due_date": NOW_TS - 86400,
        "amount_remaining": 177310,
        "livemode": False,
        "metadata": meta,
    }
    not_due = dict(overdue, id="in_NOTDUE00000001", due_date=NOW_TS + 86400)
    foreign = dict(overdue, id="in_FOREIGN0000001", metadata={})
    paid = {"id": "in_TEST000000001", "livemode": False, "metadata": meta}
    out = run_node(
        extract_js(src, "Daily: build log"),
        nodes={
            "Stripe: open invoices": [{"data": [overdue, not_due, foreign]}],
            "Stripe: paid invoices": [{"data": [paid]}],
            "Daily: pending payments": [dict(PAY)],
        },
    )
    logs = {i["json"]["Kurztext"]: i["json"] for i in out}
    assert set(logs) == {
        "Rechnung überfällig · in_OVERDUE0000001",
        "Zahlung ohne Webhook · in_TEST000000001",
    }
    assert logs["Rechnung überfällig · in_OVERDUE0000001"]["Stufe"] == "warn"
    assert logs["Zahlung ohne Webhook · in_TEST000000001"]["Stufe"] == "error"
    assert all("Status" not in v for v in logs.values())


def test_idempotency_key_differs_per_offer(src: str) -> None:
    long_a = "call-recABCDEFGHIJKLMN-mhx1abcd:create_offer:2"
    long_b = "call-recZYXWVUTSRQPONM-mhx9wxyz:create_offer:2"
    a = _prepare(src, Invoice_find_offer=[dict(OFFER, **{"Angebot-ID": long_a})])
    b = _prepare(
        src, Invoice_find_offer=[dict(OFFER, id="recOFFER000000002", **{"Angebot-ID": long_b})]
    )
    assert a["idem"] != b["idem"]
    assert a["idem"].startswith("SS-recOFFER000000001-")
    assert len(a["idem"]) <= 255


# ---------- #522 (M15, M16) ----------


def test_payment_of_other_offer_is_not_reused(src: str) -> None:
    """„…:2“ steckt in „…:20“: die Suche ist exakt, und „prepare“ prüft die Verknüpfung."""
    other = dict(PAY, Angebot=["recOFFER000000020"], Zahlungslink="https://x.example/i")
    out = _prepare(src, Invoice_find_payment=[other])
    assert out["_action"] == "create"
    paid_other = dict(PAY, Angebot=["recOFFER000000020"], Status="paid")
    assert _prepare(src, Invoice_find_payment=[paid_other])["_action"] == "create"


def test_payment_and_follow_up_search_matches_whole_offer_id(src: str) -> None:
    for name in ("Invoice: find payment", "Invoice: find follow-up"):
        start = src.index(f"name: '{name}'")
        block = src[start : src.index("credentials", start)]
        assert "ARRAYJOIN({Angebot}, ',')" in block, name
        assert "FIND(',{{" in block and "}},', ','" in block, name


def test_payment_record_is_upserted_by_ref(src: str) -> None:
    start = src.index("name: 'Invoice: store payment'")
    block = src[start : src.index("credentials", start)]
    assert "operation: 'upsert'" in block and "columns: REF_MATCH" in block
    ref = src[src.index("const REF_MATCH") :]
    assert "matchingColumns: ['Zahlungs-Ref']" in ref[: ref.index("\n")]


@pytest.mark.parametrize(("livemode", "test"), [(True, True), (False, False)])
def test_stripe_mode_checked_before_invoice(src: str, livemode: bool, test: bool) -> None:
    code = extract_js(src, "Stripe: check mode")
    nodes = {"Invoice: prepare": [{"test": test}]}
    with pytest.raises(RuntimeError, match="Stripe-Modus passt nicht"):
        run_node(code, nodes=nodes, input_json={"id": "cus_TEST", "livemode": livemode})
    ok = run_node(code, nodes=nodes, input_json={"id": "cus_TEST", "livemode": not livemode})
    assert first_json(ok)["id"] == "cus_TEST"
    chain = src[src.index("export default workflow") :]
    assert "invCustomer.to(invCheckMode.to(invInvoice" in chain


def test_duplicate_rows_of_same_invoice_are_booked_once(src: str) -> None:
    out = _decide(src, [dict(PAY), dict(PAY, id="recPAY0000000002")])
    assert out["_action"] == "paid"
    assert out["payment"]["id"] == "recPAY0000000001"


def test_differing_rows_of_same_invoice_stay_unassigned(src: str) -> None:
    out = _decide(src, [dict(PAY), dict(PAY, id="recPAY0000000002", **{"Betrag erwartet": 10})])
    assert out["response"].get("unknown_invoice") is True


@pytest.mark.parametrize("value", ["vierzehn", "14 Tage", "abc"])
def test_unreadable_payment_term_falls_back_to_14_days(src: str, value: str) -> None:
    out = _prepare(src, cfg={**CFG, "zahlungsziel_tage": value})
    form = parse_qs(out["invoice_form"])
    assert form["days_until_due"] == ["14"]
