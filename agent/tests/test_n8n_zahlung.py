"""Stripe-Zahlung (#20, ADR-0006/0018): Rechnung, Webhook-Signatur, Buchung, täglicher Abgleich."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any
from urllib.parse import parse_qs

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

SECRET = "whsec_" + "fiktiv"  # Testwert, kein echtes Stripe-Secret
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
LEAD = {"id": "recTESTLEAD000001", "Firma": "TEST Musterbau GmbH", "Testdaten": True}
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
        "Invoice: get lead": [dict(LEAD)],
    }
    base.update({k.replace("_", " ").replace("Invoice ", "Invoice: "): v for k, v in nodes.items()})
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
    item = parse_qs(out["item_form"])
    assert item["amount"] == ["149000"]
    assert parse_qs(out["customer_form"])["email"] == ["kunde@example.com"]
    assert out["test"] is True


def _record(src: str, livemode: bool) -> Any:
    return run_node(
        extract_js(src, "Invoice: build records"),
        nodes={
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
    assert out["response"]["data"]["due_date"] == "2026-12-10"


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


def _sign(raw: str, ts: int = NOW_TS, secret: str = SECRET) -> str:
    sig = hmac.new(secret.encode(), f"{ts}.{raw}".encode(), hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def _verify(src: str, raw: str, header: str, env: dict[str, str] | None = None) -> dict[str, Any]:
    return first_json(
        run_node(
            extract_js(src, "Verify signature"),
            input_json={"headers": {"stripe-signature": header}, "body": {}},
            env={"STRIPE_WEBHOOK_SECRET": SECRET} if env is None else env,
            binary={"data": raw},
        )
    )


def test_signature_valid(src: str) -> None:
    raw = _event()
    out = _verify(src, raw, _sign(raw))
    assert out["valid"] is True
    assert out["event_id"] == "evt_TEST000000001"
    assert out["type"] == "invoice.paid"


@pytest.mark.parametrize(
    ("case", "reason"),
    [
        ("tampered", "signature_mismatch"),
        ("old", "timestamp_out_of_tolerance"),
        ("wrong_secret", "signature_mismatch"),
        ("no_secret", "secret_missing"),
        ("no_header", "timestamp_missing"),
    ],
)
def test_signature_rejected(src: str, case: str, reason: str) -> None:
    raw = _event()
    header = _sign(raw)
    env = None
    if case == "tampered":
        raw = _event(amount_paid=1)
    elif case == "old":
        header = _sign(raw, ts=NOW_TS - 301)
    elif case == "wrong_secret":
        header = _sign(raw, secret="whsec_other")
    elif case == "no_secret":
        env = {}
    elif case == "no_header":
        header = ""
    out = _verify(src, raw, header, env)
    assert out == {"valid": False, "reason": reason}


def test_signature_accepts_any_of_several_v1(src: str) -> None:
    raw = _event()
    good = _sign(raw).split(",v1=")[1]
    assert _verify(src, raw, f"t={NOW_TS},v1={'0' * 64},v1={good}")["valid"] is True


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
            nodes={"Verify signature": [ev], "Webhook: find payment": payments},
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
