"""#499: Kurzbrief vor dem Anruf – Alter der Anzeige und Anzahl Anzeigen der Firma aus TheirStack.

Alle Daten fiktiv. Der Prompt-Wortlaut (ob und wie die Agentin die Fakten nennt) ist offene
Entscheidung von Denis; deshalb prüfen die Tests hier nur den Kontext und dass ohne Freigabe
keine neue Prompt-Zeile entsteht.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent.call_context import (
    ad_age_days,
    ad_count_30_days,
    ad_count_stand,
    parse_metadata,
)
from stepsales_agent.inbound import for_model, match_to_context
from stepsales_agent.prompts import combined_instructions, lead_block, voice_instructions

BERLIN = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 23, 10, 0, tzinfo=BERLIN)
LEAD = {
    "firma": "TEST Musterbau GmbH",
    "ansprechpartner": "Anna Test",
    "anzeigen_titel": "Bauleiter (m/w/d)",
    "anzeigen_datum": "2026-11-20",
}


def _ctx(**lead: Any):
    return parse_metadata(make_metadata(lead={**LEAD, **lead}), room_name=ROOM)


# ---------- Alter der Anzeige in Tagen ----------


def test_age_is_counted_in_calendar_days_on_the_day_of_the_call() -> None:
    assert ad_age_days("2026-11-20", NOW) == 33
    assert ad_age_days("2026-12-23", NOW) == 0
    # Die Uhrzeit am Stichtag ändert nichts.
    assert ad_age_days("2026-11-20", datetime(2026, 12, 23, 0, 0, tzinfo=BERLIN)) == 33
    assert ad_age_days("2026-11-20", datetime(2026, 12, 23, 23, 59, tzinfo=BERLIN)) == 33


def test_age_uses_the_berlin_calendar_day_not_utc() -> None:
    # 22.12. 23:30 UTC ist in Berlin schon der 23.12.
    utc_now = datetime(2026, 12, 22, 23, 30, tzinfo=UTC)
    assert ad_age_days("2026-12-22", utc_now) == 1
    assert ad_age_days("2026-12-22", datetime(2026, 12, 22, 22, 30, tzinfo=UTC)) == 0


def test_age_treats_a_naive_time_as_berlin_and_is_on_the_context() -> None:
    assert ad_age_days("2026-12-22", datetime(2026, 12, 23, 0, 1)) == 1
    ctx = _ctx()
    assert ctx.ad_age_days(NOW) == 33
    assert ctx.ad_age_days(datetime(2026, 11, 20, 12, 0, tzinfo=BERLIN)) == 0


@pytest.mark.parametrize(
    "datum",
    [None, "", "   ", "20.11.2026", "2026-02-30", "2026-11-20T10:00:00", "unbekannt", 20261120],
)
def test_missing_or_invalid_ad_date_gives_no_age_and_no_abort(datum: Any) -> None:
    assert ad_age_days(datum, NOW) is None
    ctx = _ctx(anzeigen_datum=datum)
    assert ctx.ad_age_days(NOW) is None
    assert ctx.lead.firma == "TEST Musterbau GmbH"


def test_future_ad_date_gives_no_negative_age() -> None:
    assert ad_age_days("2026-12-24", NOW) is None


# ---------- Anzahl Anzeigen der Firma in 30 Tagen ----------


def test_metadata_carries_firm_ad_count_and_stand() -> None:
    ctx = _ctx(anzeigen_anzahl_30_tage=12, anzeigen_anzahl_stand="2026-12-22")
    assert ctx.lead.anzeigen_anzahl_30_tage == 12
    assert ctx.lead.anzeigen_anzahl_stand == "2026-12-22"
    assert ctx.context_warnings == ()
    zero = _ctx(anzeigen_anzahl_30_tage=0, anzeigen_anzahl_stand="2026-12-22")
    assert zero.lead.anzeigen_anzahl_30_tage == 0 and zero.context_warnings == ()


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_firm_ad_facts_stay_none_without_warning(value: Any) -> None:
    ctx = _ctx(anzeigen_anzahl_30_tage=value, anzeigen_anzahl_stand=value)
    assert ctx.lead.anzeigen_anzahl_30_tage is None
    assert ctx.lead.anzeigen_anzahl_stand is None
    assert ctx.context_warnings == ()


@pytest.mark.parametrize("value", [True, False, -1, 1.5, "12", [], {"n": 1}])
def test_invalid_firm_ad_count_is_dropped_with_warning(value: Any) -> None:
    assert ad_count_30_days(value) is None
    ctx = _ctx(anzeigen_anzahl_30_tage=value, anzeigen_anzahl_stand="2026-12-22")
    assert ctx.lead.anzeigen_anzahl_30_tage is None
    assert ctx.lead.anzeigen_anzahl_stand == "2026-12-22"
    assert any("anzeigen_anzahl_30_tage" in w for w in ctx.context_warnings)
    assert ctx.lead.firma == "TEST Musterbau GmbH"


@pytest.mark.parametrize(
    "value",
    [
        "22.12.2026",
        "2026-02-30",
        "2026-13-01",
        "2026-12-22T10:00:00",
        "20261222",
        20261222,
        True,
        [],
    ],
)
def test_invalid_firm_ad_stand_is_dropped_with_warning(value: Any) -> None:
    assert ad_count_stand(value) is None
    ctx = _ctx(anzeigen_anzahl_30_tage=12, anzeigen_anzahl_stand=value)
    assert ctx.lead.anzeigen_anzahl_30_tage == 12
    assert ctx.lead.anzeigen_anzahl_stand is None
    assert any("anzeigen_anzahl_stand" in w for w in ctx.context_warnings)
    assert ctx.lead.firma == "TEST Musterbau GmbH"


# ---------- Prompt: noch keine Zeile ohne Freigabe des Wortlauts ----------


@pytest.mark.parametrize("build", [voice_instructions, combined_instructions])
def test_new_facts_do_not_change_the_prompt_before_owner_decision(build: Any) -> None:
    base = _ctx()
    with_facts = _ctx(anzeigen_anzahl_30_tage=12, anzeigen_anzahl_stand="2026-12-22")
    # Der Datenblock wird durch die neuen Werte nicht verändert; eine Zeile kommt erst nach
    # der Entscheidung von Denis (docs/testing/CHANGE-RULES.md).
    assert lead_block(with_facts) == lead_block(base)
    assert build(with_facts, make_settings(), NOW) == build(base, make_settings(), NOW)


# ---------- Inbound ----------

MATCH = {
    "lead_id": "recTESTLEAD000001",
    "match": "telefon",
    "firma": "TEST Musterbau GmbH",
    "anzeigen_datum": "2026-11-20",
    "anzeigen_text": "TEST-Anzeige (fiktiv)",
    "anzeigen_url": "https://portal.example.invalid/jobs/1",
    "anzeigen_anzahl_30_tage": 12,
    "anzeigen_anzahl_stand": "2026-12-22",
    "status": "reached",
    "dnc": False,
}


def test_inbound_match_fills_firm_ad_facts_and_drops_invalid() -> None:
    ctx = match_to_context("call-1", "+4930123456789", MATCH)
    assert ctx.lead.anzeigen_anzahl_30_tage == 12
    assert ctx.lead.anzeigen_anzahl_stand == "2026-12-22"
    assert ctx.ad_age_days(NOW) == 33
    bad = match_to_context(
        "call-1",
        "+4930123456789",
        dict(MATCH, anzeigen_anzahl_30_tage="viele", anzeigen_anzahl_stand="2026-02-30"),
    )
    assert bad.lead.anzeigen_anzahl_30_tage is None and bad.lead.anzeigen_anzahl_stand is None


def test_inbound_tool_result_for_model_hides_new_facts_until_prompt_is_approved() -> None:
    data = {"matches": [dict(MATCH)], "lead": dict(MATCH)}
    out = for_model(data)
    for item in (*out["matches"], out["lead"]):
        assert "anzeigen_anzahl_30_tage" not in item
        assert "anzeigen_anzahl_stand" not in item
        assert "anzeigen_text" not in item and "anzeigen_url" not in item
    # die Rohdaten für den Kontext bleiben unberührt
    assert data["matches"][0]["anzeigen_anzahl_30_tage"] == 12
