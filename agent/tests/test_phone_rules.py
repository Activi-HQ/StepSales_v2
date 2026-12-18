"""#515: phone numbers from ad texts and the dial check. All numbers fictional.

Three places decide whether a number may be called: the lead core
(n8n/workflows/src/lib/lead-core.js), the dispatcher (Select calls) and the agent
(call_context.py). They share one list of blocked prefixes.
"""

from __future__ import annotations

import json
import re

import pytest
from conftest import ROOM, make_metadata
from n8n_code import SRC_DIR, extract_js, load_src, run_node

from stepsales_agent.call_context import (
    BLOCKED_PHONE_PREFIXES,
    MetadataError,
    is_dialable,
    parse_metadata,
)

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")


def phones(text: str) -> list[str]:
    return run_node(LIB + "\nreturn phonesInText(" + json.dumps(text, ensure_ascii=False) + ");")


def dialable_js(phone: str) -> str:
    return run_node(LIB + "\nreturn dialablePhone(" + json.dumps(phone) + ");")


# Findings of the deep review of 2026-12-17 (M1 / LP-01, LP-02, LP-09, LP-10, AL-04, F10).
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Kontakt: Frau Test, Tel. 030 0000001", ["+49300000001"]),
        # A reference number before the phone must not win.
        ("Referenznummer 0471-0000-01. Kontakt: Frau Test, Tel. 030 0000001", ["+49300000001"]),
        # Tax, register and bank numbers are never phones.
        ("Steuernummer 02/000/00001", []),
        ("St.-Nr. 030/000/00001, Telefon 030 0000002", ["+49300000002"]),
        ("HRB 0000001 Amtsgericht Test", []),
        # Fax before phone: the phone wins, the fax is dropped.
        ("Fax 030 0000001, Telefon 030 0000002", ["+49300000002"]),
        ("Telefon 030 0000002 / Fax 030 0000001", ["+49300000002"]),
        # Foreign numbers keep their country code and are not called.
        ("Rufen Sie an: +41 (0)44 000 00 01", []),
        ("+43 1 0000001", []),
        ("Tel. +31 (0)20 0000001", []),
        # Opening hours after the number are not part of it.
        ("Tel. 030 0000001 (8-16 Uhr)", ["+49300000001"]),
        # A postcode on the next line is not part of the number.
        ("Tel. 030 0000001\n10115 Berlin", ["+49300000001"]),
        # Special services are never dialable.
        ("Service: 0900 0000001", []),
        ("Hotline 0180 5000001", []),
        ("Telefon 0800 0000001", []),
        ("Tel. 0137 0000001", []),
        ("Tel. 0700 00000001", []),
        ("Auskunft 11833", []),
        # Valid German formats.
        ("Telefon: +49 (0)30 0000001", ["+49300000001"]),
        ("(030) 0000 001", ["+49300000001"]),
        ("0049 30 0000001", ["+49300000001"]),
        ("Tel.: 06151/00000-0", ["+496151000000"]),
        ("Mobil 0171 0000001", ["+491710000001"]),
        # WhatsApp numbers come after labelled phones.
        ("WhatsApp 0171 0000001 oder Telefon 030 0000002", ["+49300000002", "+491710000001"]),
        # Dates and salaries are not phones.
        ("Gehalt 3000 bis 4000 Euro, Start 01.02.2027", []),
        # Review PR #530: labels are whole words, not fragments of other words.
        ("Lust auf mehr? Telefon 030 0000001", ["+49300000001"]),
        ("Start im August. Telefon 030 0000001", ["+49300000001"]),
        ("Steuerberater Test, Tel. 030 0000001", ["+49300000001"]),
        ("Industriekaufmann gesucht: 030 0000001", ["+49300000001"]),
        ("Mehrarbeit wird vergütet. 030 0000001", ["+49300000001"]),
        # "unter" does not turn a fax number into a phone.
        ("Fax unter 030 0000001, Telefon unter 030 0000002", ["+49300000002"]),
        # A WhatsApp label belongs only to the number right after it.
        ("WhatsApp 0171 0000001, 030 0000002", ["+49300000002", "+491710000001"]),
        # Non-breaking spaces inside the number.
        ("Telefon 030\u00a00000\u00a0001", ["+49300000001"]),
        # Two numbers next to each other are read one by one.
        ("Tel. 030 0000001 / 0151 0000002", ["+49300000001", "+491510000002"]),
        ("Tel. 030 / 1000001", ["+49301000001"]),
        # Label on the line above the number.
        ("Fax:\n030 0000001\nTelefon:\n030 0000002", ["+49300000002"]),
        # #533: compound labels and listed numbers.
        ("Faxnummer 030 0000001", []),
        ("Steuer-Nummer 030/000/00001", []),
        ("Steuer Nummer 030 0000001", []),
        ("Fax 030 0000001, 030 0000003, Telefon 030 0000002", ["+49300000002"]),
        ("Fax 030 0000001 und 030 0000003", []),
        ("Handynummer: 0171 0000001", ["+491710000001"]),
        ("Steuer-Identifikationsnummer 03 000 000 001", []),
        ("Steuer-ID 03 000 000 001", []),
        # Labels are whole words: "Handyman", "Mobilität", "Faxgerät" are no labels.
        (
            "Faxgerät vorhanden. WhatsApp 0171 0000001, Handyman 030 0000002",
            ["+49300000002", "+491710000001"],
        ),
        ("Mobilnummer 0171 0000001", ["+491710000001"]),
        ("Mobile: 0171 0000001", ["+491710000001"]),
        ("Telefon +49 030 0000001", ["+49300000001"]),
        # A number on the next line is not part of the fax list.
        ("Fax 030 0000001\n030 0000002", ["+49300000002"]),
    ],
)
def test_phones_in_ad_text(text: str, expected: list[str]) -> None:
    assert phones(text) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("030 0000001", "+49300000001"),
        ("+49 171 0000001", "+491710000001"),
        ("+41 44 0000001", ""),
        ("0900 0000001", ""),
        ("0180 5000001", ""),
        ("", ""),
    ],
)
def test_dialable_phone_in_lead_core(raw: str, expected: str) -> None:
    assert dialable_js(raw) == expected


def test_structured_contact_phone_is_checked_too() -> None:
    # stellenanzeigen.de delivers contact_phone as its own field: a hotline there is dropped too.
    item = {
        "id": "T1",
        "url": "https://example.com/job/1",
        "title": "Test",
        "company": "TEST GmbH",
        "description": "Test",
        "contact_phone": "0180 5000001",
    }
    ctx = {
        "source": "stellenanzeigen",
        "fetched_at": "2026-12-18T09:00:00+01:00",
        "provider_run_id": "R1",
    }
    p = run_node(LIB + f"\nreturn normalizePosting({json.dumps(item)}, {json.dumps(ctx)}).posting;")
    assert p["contact_phone"] == ""


def test_eligibility_rejects_a_special_number_already_on_the_lead() -> None:
    out = run_node(
        LIB
        + "\nreturn evaluateEligibility("
        + json.dumps({"phone_from_ad": "+491805000001", "status": "new"})
        + ", {}, [], [], { now: '2026-12-18T09:00:00+01:00' });"
    )
    assert "no_phone_from_ad" in out["reasons"]


@pytest.mark.parametrize(
    ("phone", "ok"),
    [
        ("+49300000001", True),
        ("+491710000001", True),
        ("+41440000001", False),
        ("+499000000001", False),
        ("+491805000001", False),
        ("+498000000001", False),
        ("+4930", False),
        # #533: trunk 0 after the country code ("+49 (0)180 …" without normalising).
        ("+4901805000001", False),
        ("+490300000001", False),
    ],
)
def test_agent_dial_check(phone: str, ok: bool) -> None:
    assert is_dialable(phone) is ok


def test_agent_refuses_a_special_number_in_the_metadata() -> None:
    with pytest.raises(MetadataError):
        parse_metadata(make_metadata(phone_number="+499000000001"), room_name=ROOM)


def _list_in(text: str, name: str) -> list[str]:
    m = re.search(name + r"\s*=\s*\[([^\]]*)\]", text)
    assert m, name + " fehlt"
    return re.findall(r"'([^']+)'", m.group(1))


def test_blocked_prefixes_are_the_same_in_all_three_places() -> None:
    dispatcher = extract_js(load_src("dispatcher.ts"), "Select calls")
    assert _list_in(LIB, "BLOCKED_PHONE_PREFIXES") == list(BLOCKED_PHONE_PREFIXES)
    assert _list_in(dispatcher, "BLOCKED_PHONE_PREFIXES") == list(BLOCKED_PHONE_PREFIXES)


def test_dispatcher_skips_special_numbers() -> None:
    # Review PR #530: run "Select calls" with a hotline lead and a normal lead.
    from test_n8n_dispatcher_kampagne import lead, pick

    code = extract_js(load_src("dispatcher.ts"), "Select calls")
    out = pick(code, [lead(1, Telefon="+491805000001"), lead(2)])
    assert [o["lead_id"] for o in out] == ["recLEAD0000000002"]
    assert pick(code, [lead(1, Telefon="+41440000001")]) == []


def test_lead_takes_the_first_dialable_phone_of_its_ads() -> None:
    # Review PR #530: a hotline on the newest ad must not hide a normal number on another ad.
    from test_lead_core import _ad, _build, _firma

    newest = _ad(
        "recA2",
        "Buchhalter (m/w/d)",
        **{"Zuletzt gesehen": "2026-11-30T12:00:00+01:00", "Kontakt Telefon": "0180 5000001"},
    )
    r = _build([_firma()], [_ad("recA1", "Buchhalter (m/w/d)"), newest], [])
    assert r["create"][0]["Telefon"] == "+49300000001"
    assert r["create"][0]["Eligibility Status"] == "eligible"


def test_dispatcher_reads_trunk_zero_in_brackets() -> None:
    # #533: "+49 (0)30 …" is the same number as "+4930 …", "+49 (0)180 …" stays blocked.
    from test_n8n_dispatcher_kampagne import lead, pick

    code = extract_js(load_src("dispatcher.ts"), "Select calls")
    out = pick(code, [lead(1, Telefon="+49 (0)180 5000001"), lead(2, Telefon="+49 (0)30 1000001")])
    assert [o["lead_id"] for o in out] == ["recLEAD0000000002"]
