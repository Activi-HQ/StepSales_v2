"""#499: Kurzbrief vor dem Anruf – Alter der Anzeige und Anzahl Anzeigen der Firma aus TheirStack.

Alle Daten fiktiv. Geprüft werden der Kontext, die Zeilen im Datenblock und der von Denis
freigegebene Prompt-Wortlaut (2026-12-24).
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


# ---------- Prompt (Option C, Wortlaut freigegeben von Denis, 2026-12-24) ----------


def _line(ctx: Any, label: str) -> str | None:
    hits = [ln for ln in lead_block(ctx, NOW).splitlines() if ln.startswith(f"- {label}: ")]
    assert len(hits) <= 1
    return hits[0].split(": ", 1)[1] if hits else None


def test_ad_age_is_computed_for_the_day_of_the_call() -> None:
    assert _line(_ctx(), "Alter der Anzeige") == "33 Tage"
    for datum in (None, "2026-13-01", "2026-12-24"):
        assert _line(_ctx(anzeigen_datum=datum), "Alter der Anzeige") is None


@pytest.mark.parametrize(
    ("count", "stand", "shown"),
    [
        (2, "2026-12-22", "ja"),
        (12, "2026-11-23", "ja"),  # genau 30 Tage alt
        (12, "2026-11-22", None),  # veraltet
        (12, "2026-12-24", None),  # Stand in der Zukunft
        (12, None, None),
        (1, "2026-12-22", None),  # nur die Anzeige, um die es geht
        (0, "2026-12-22", None),
        (None, "2026-12-22", None),
    ],
)
def test_more_ads_only_with_a_recent_count(count: Any, stand: Any, shown: str | None) -> None:
    ctx = _ctx(anzeigen_anzahl_30_tage=count, anzeigen_anzahl_stand=stand)
    assert _line(ctx, "Weitere Anzeigen") == shown


@pytest.mark.parametrize("build", [voice_instructions, combined_instructions])
def test_prompt_uses_the_approved_wording_and_never_the_number(build: Any) -> None:
    ctx = _ctx(anzeigen_anzahl_30_tage=4711, anzeigen_anzahl_stand="2026-12-22")
    text = build(ctx, make_settings(), NOW)
    section = text.split("# Angaben zur Anzeige\n", 1)[1].split("\n\n", 1)[0]
    assert section == (
        "Stehen „Alter der Anzeige“ oder „Weitere Anzeigen“ in den Lead-Daten, darfst du sie je "
        "einmal im Gespräch nennen, wenn es zum Thema passt.\n"
        "- Alter immer gerundet, zum Beispiel „seit rund drei Monaten“. Unter 14 Tagen sagst du "
        "nichts zum Alter.\n"
        "- Weitere Anzeigen: „Ich habe gesehen, dass Sie zurzeit mehrere Anzeigen geschaltet "
        "haben.“ Nenne keine Zahl.\n"
        "- Sag es sachlich und ohne Wertung. Behaupte nicht, dass die Suche schlecht läuft.\n"
        "- Fragt jemand, woher du das weißt: „Aus Ihren öffentlichen Stellenanzeigen.“\n"
        "- Fehlt die Angabe, sprich das Thema nicht von dir aus an."
    )
    assert "- Alter der Anzeige: 33 Tage" in text and "- Weitere Anzeigen: ja" in text
    assert "4711" not in text and "TheirStack" not in text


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


def test_inbound_tool_result_for_model_hides_the_raw_count() -> None:
    data = {"matches": [dict(MATCH)], "lead": dict(MATCH)}
    out = for_model(data)
    for item in (*out["matches"], out["lead"]):
        assert "anzeigen_anzahl_30_tage" not in item
        assert "anzeigen_anzahl_stand" not in item
        assert "anzeigen_text" not in item and "anzeigen_url" not in item
    # die Rohdaten für den Kontext bleiben unberührt
    assert data["matches"][0]["anzeigen_anzahl_30_tage"] == 12
