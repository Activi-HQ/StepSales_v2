"""Follow-up-Sequenz: {{paket}} auch für Angebote aus Kanal-Positionen (#136); Abstände je
Kampagne und kein Follow-up nach dem Ende der Aktion (#231). Alle Daten sind fiktiv."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, load_src, run_node

NOW = "2026-12-08T10:00:00+01:00"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("follow-up-sequenz.ts")


def _plan(
    src: str,
    offer: dict[str, Any],
    *,
    lead: dict[str, Any] | None = None,
    campaigns: list[dict[str, Any]] | None = None,
    actions: list[dict[str, Any]] | None = None,
    sent_stages: tuple[str, ...] = (),
    without_new_nodes: bool = False,
    more_offers: tuple[dict[str, Any], ...] = (),
) -> list[dict[str, Any]]:
    base = {
        "id": "recO",
        "Angebot-ID": "call-1:create_offer:1",
        "Status": "sent",
        "Gesendet am": "2026-12-01T10:00:00.000Z",
        "Gültig bis": "2026-12-31",
        "Lead": ["recL"],
        "Positionen": json.dumps([{"kanal_id": "recK1", "name": "StepStone"}]),
    }
    base.update(offer)
    fus = [
        {
            "id": f"recF{stage}",
            "Angebot": ["recO"],
            "Stufe": stage,
            "Status": "sent",
            "Empfänger": "a@example.com",
        }
        for stage in ("offer", *sent_stages)
    ]
    nodes = {
        "Load config": config_rows(fu_abstand_tage="2,4,7"),
        "Find sent offers": [base, *more_offers],
        "Find follow-ups": fus,
        "Find open leads": [{"id": "recL", **(lead or {})}],
    }
    if not without_new_nodes:
        nodes["Find campaigns"] = campaigns or []
        nodes["Find actions"] = actions or []
    out = run_node(extract_js(src, "Plan due follow-ups"), nodes=nodes, now=NOW)
    return [i["json"] for i in out]


def test_legacy_offer_without_positions_has_no_package_name(src: str) -> None:
    assert _plan(src, {"Positionen": ""})[0]["vars"]["paket"] == ""


def test_channel_offer_uses_channel_names(src: str) -> None:
    pos = [{"kanal_id": "recK1", "name": "StepStone"}, {"kanal_id": "recK2", "name": "Indeed"}]
    out = _plan(src, {"Positionen": json.dumps(pos)})
    assert out[0]["vars"]["paket"] == "StepStone + Indeed"


def test_broken_positions_do_not_fall_back_to_package(src: str) -> None:
    assert _plan(src, {"Positionen": "{kaputt"})[0]["vars"]["paket"] == ""


# --- #231: Abstände je Kampagne ---------------------------------------------------------------
# Der Planer zählt Kalendertage in Config.timezone (hier der Standard Europe/Berlin), nicht Stunden:
# NOW ist der 2026-12-08, 10:00 Uhr; das Angebot ging am 2026-12-01 um 10:00 Uhr UTC raus, also um
# 11:00 Uhr Berliner Zeit. Zwischen den Zeitstempeln liegen 6 Tage und 23 Stunden, gerechnet werden
# 7 Tage (Tagesanfang 08.12. minus Tagesanfang 01.12.). Global gilt 2,4,7.

CAMP = "recKAMPTEST00001"
GAP_FIELD = "Follow-up Abstände Tage"


def _stages(out: list[dict[str, Any]]) -> list[str]:
    return [o["zweck"] for o in out]


def test_global_gaps_apply_without_campaign(src: str) -> None:
    assert _stages(_plan(src, {})) == ["fu1"]
    # ohne die neuen Nodes (Stand vor #231) rechnet der Node genauso
    assert _stages(_plan(src, {}, without_new_nodes=True)) == ["fu1"]


def test_campaign_gaps_replace_global_gaps(src: str) -> None:
    lead = {"Kampagne": [CAMP]}
    late = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: "10,12,14"}]
    assert _plan(src, {}, lead=lead, campaigns=late) == []
    early = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: "3, 6, 10"}]
    assert _stages(_plan(src, {}, lead=lead, campaigns=early)) == ["fu1"]
    # FU2 nach 6 Tagen fällig, FU3 erst nach 10
    assert _stages(_plan(src, {}, lead=lead, campaigns=early, sent_stages=("fu1",))) == ["fu2"]
    assert _plan(src, {}, lead=lead, campaigns=early, sent_stages=("fu1", "fu2")) == []


@pytest.mark.parametrize(
    ("gaps", "sent", "due"),
    [
        ("7,20,30", (), ["fu1"]),  # erste Stufe: Abstand genau erreicht
        ("8,20,30", (), []),  # ein Tag zu früh
        ("1,7,30", ("fu1",), ["fu2"]),  # zweite Stufe genau erreicht
        ("1,8,30", ("fu1",), []),
        ("1,2,7", ("fu1", "fu2"), ["fu3"]),  # dritte Stufe genau erreicht
        ("1,2,8", ("fu1", "fu2"), []),
    ],
)
def test_campaign_gap_boundary_is_inclusive(
    src: str, gaps: str, sent: tuple[str, ...], due: list[str]
) -> None:
    """7 Tage seit dem Versand: fällig bei Abstand 7, nicht fällig bei Abstand 8 (je Stufe)."""
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: gaps}]
    out = _plan(src, {}, lead={"Kampagne": [CAMP]}, campaigns=camp, sent_stages=sent)
    assert _stages(out) == due


@pytest.mark.parametrize(
    ("sent_at", "due"),
    [
        ("2026-12-01T22:30:00.000Z", ["fu1"]),  # 23:30 Uhr in Berlin, noch der 01.12.: 7 Tage
        ("2026-12-01T23:30:00.000Z", []),  # 00:30 Uhr in Berlin, schon der 02.12.: 6 Tage
    ],
)
def test_campaign_gap_counts_calendar_days_in_config_timezone(
    src: str, sent_at: str, due: list[str]
) -> None:
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: "7,20,30"}]
    offer = {"Gesendet am": sent_at}
    out = _plan(src, offer, lead={"Kampagne": [CAMP]}, campaigns=camp)
    assert _stages(out) == due


@pytest.mark.parametrize("value", ["10,3,6", "8,8,9", "8,9,9", "8,10,9", "8,10,9,12", "9,8,7"])
def test_campaign_gaps_must_be_strictly_ascending(src: str, value: str) -> None:
    """Sonst gilt Config (2,4,7): fu1 ist nach 7 Tagen fällig. Mit dem Wert käme nichts."""
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: value}]
    out = _plan(src, {}, lead={"Kampagne": [CAMP]}, campaigns=camp)
    assert _stages(out) == ["fu1"]


@pytest.mark.parametrize("value", ["8,10,12,14", "8,10,12,14,20", "8,10", "8"])
def test_campaign_gaps_need_exactly_three_values(src: str, value: str) -> None:
    """Mehr oder weniger als drei Werte: es gilt Config (fu1 nach 7 Tagen fällig). Würden bei vier
    Werten die ersten drei genommen, käme hier nichts (7 Tage sind weniger als 8)."""
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: value}]
    out = _plan(src, {}, lead={"Kampagne": [CAMP]}, campaigns=camp)
    assert _stages(out) == ["fu1"]


def test_descending_campaign_gaps_do_not_release_later_stages_early(src: str) -> None:
    """„1,3,2“: Nach FU1 und FU2 wäre FU3 schon am Tag 2 fällig. Es gilt Config."""
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: "1,3,2"}]
    offer = {"Gesendet am": "2026-12-05T10:00:00.000Z"}  # 3 Tage
    out = _plan(src, offer, lead={"Kampagne": [CAMP]}, campaigns=camp, sent_stages=("fu1", "fu2"))
    assert out == []  # Config 2,4,7: FU3 erst nach 7 Tagen


@pytest.mark.parametrize(
    ("value", "due"),
    [
        ("7.5,9,12", []),  # 7 Kalendertage sind weniger als 7,5
        ("6.5,9,12", ["fu1"]),
    ],
)
def test_campaign_gaps_may_be_decimal_like_the_config_value(
    src: str, value: str, due: list[str]
) -> None:
    """Wie bei Config.fu_abstand_tage sind Kommazahlen (mit Punkt) erlaubt."""
    camp = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: value}]
    out = _plan(src, {}, lead={"Kampagne": [CAMP]}, campaigns=camp)
    assert _stages(out) == due


def test_campaign_gaps_only_for_leads_of_that_campaign(src: str) -> None:
    late = [{"id": CAMP, "Kampagne": "TEST Kampagne", GAP_FIELD: "10,12,14"}]
    other = {"Kampagne": ["recKAMPTEST00002"]}
    assert _stages(_plan(src, {}, lead=other, campaigns=late)) == ["fu1"]
    assert _stages(_plan(src, {}, campaigns=late)) == ["fu1"]


@pytest.mark.parametrize("value", [None, "", "  ", "10", "10,12", "10;12;14", "10,x,14", "0,12,14"])
def test_empty_or_invalid_campaign_gaps_fall_back_to_config(src: str, value: str | None) -> None:
    """Auch der Fall, dass das Feld in Airtable noch fehlt (kein Schlüssel im Datensatz)."""
    camp: dict[str, Any] = {"id": CAMP, "Kampagne": "TEST Kampagne"}
    if value is not None:
        camp[GAP_FIELD] = value
    out = _plan(src, {}, lead={"Kampagne": [CAMP]}, campaigns=[camp])
    assert _stages(out) == ["fu1"]


# --- #231: kein Follow-up nach dem Ende der Aktion ---------------------------------------------

AKT = "recAKTTEST000001"


def _action(**kw: Any) -> dict[str, Any]:
    base = {"id": AKT, "Aktion": "TEST Winteraktion", "Aktiv": True, "Gültig bis": "2026-12-07"}
    base.update(kw)
    return base


@pytest.mark.parametrize("sent", [(), ("fu1",), ("fu1", "fu2")])
def test_no_follow_up_after_action_ended(src: str, sent: tuple[str, ...]) -> None:
    """Aktion bis 2026-12-07, heute 2026-12-08: keine Stufe mehr, auch nicht FU3."""
    offer = {"Aktion": [AKT], "Gültig bis": "2026-12-07"}
    assert _plan(src, offer, actions=[_action()], sent_stages=sent) == []


def test_follow_up_still_sent_on_last_day_of_action(src: str) -> None:
    offer = {"Aktion": [AKT], "Gültig bis": "2026-12-08"}
    out = _plan(src, offer, actions=[_action(**{"Gültig bis": "2026-12-08"})])
    assert _stages(out) == ["fu1"]
    assert out[0]["angebot_id"] == "recO"  # „Mail senden“ liest die Aktion über das Angebot


def test_action_without_end_does_not_stop_follow_ups(src: str) -> None:
    action = _action()
    del action["Gültig bis"]
    out = _plan(src, {"Aktion": [AKT]}, actions=[action])
    assert _stages(out) == ["fu1"]


def test_switched_off_or_unreadable_action_stops_follow_ups(src: str) -> None:
    """Fail-closed: ohne lesbare, aktive Aktion kein Follow-up mit dem Aktionspreis."""
    offer = {"Aktion": [AKT]}
    running = {"Gültig bis": "2026-12-31"}
    assert _plan(src, offer, actions=[_action(Aktiv=False, **running)]) == []
    off = _action(**running)
    del off["Aktiv"]  # Airtable lässt ein leeres Häkchen weg
    assert _plan(src, offer, actions=[off]) == []
    assert _plan(src, offer, actions=[]) == []
    assert _plan(src, offer, actions=[_action(id="recAKTTEST000002", **running)]) == []


BAD_DATES = ["2027-02-30", "2026-13-01", "2026-12-31x", "bald", "31.12.2026", "  "]


@pytest.mark.parametrize("until", BAD_DATES)
def test_unreadable_action_end_stops_follow_ups(src: str, until: str) -> None:
    """Ein Enddatum, das kein Datum ist, zählt als vorbei (fail-closed)."""
    offer = {"Aktion": [AKT]}
    assert _plan(src, offer, actions=[_action(**{"Gültig bis": until})]) == []


@pytest.mark.parametrize("until", [None, ""])
def test_empty_action_end_means_no_end(src: str, until: str | None) -> None:
    """Leer bleibt erlaubt: Aktion ohne Enddatum, Follow-ups laufen."""
    out = _plan(src, {"Aktion": [AKT]}, actions=[_action(**{"Gültig bis": until})])
    assert _stages(out) == ["fu1"]


def test_action_end_with_time_part_is_read_as_date(src: str) -> None:
    running = _action(**{"Gültig bis": "2026-12-08T00:00:00.000Z"})
    assert _stages(_plan(src, {"Aktion": [AKT]}, actions=[running])) == ["fu1"]
    over = _action(**{"Gültig bis": "2026-12-07T00:00:00.000Z"})
    assert _plan(src, {"Aktion": [AKT]}, actions=[over]) == []


@pytest.mark.parametrize("until", ["2026-12-31", "2026-12-08", "2026-12-31T00:00:00.000Z"])
def test_offer_with_valid_date_gets_fu2(src: str, until: str) -> None:
    """Ein echtes „Gültig bis“ wird als Datum gelesen: FU2 kommt und nennt es als TT.MM.JJJJ."""
    out = _plan(src, {"Gültig bis": until}, sent_stages=("fu1",))
    assert _stages(out) == ["fu2"]
    assert out[0]["vars"]["gueltig_bis"] == f"{until[8:10]}.{until[5:7]}.{until[0:4]}"


def test_expired_offer_skips_fu2(src: str) -> None:
    out = _plan(src, {"Gültig bis": "2026-12-07"}, sent_stages=("fu1",))
    assert _stages(out) == ["fu3"]


def test_date_check_reaches_the_code_node_with_single_backslashes(src: str) -> None:
    """In der .ts-Datei stehen im Template-Literal zwei Backslashes; im Code-Node kommt einer an."""
    code = extract_js(src, "Plan due follow-ups")
    assert r"/^\d{4}-\d{2}-\d{2}(T.*)?$/.test(raw)" in code
    assert "\\\\d" not in code


# --- gleichartige Stellen im selben Node: Datumswerte ohne Gültigkeitsprüfung ---------------------


@pytest.mark.parametrize("sent_at", ["kaputt", "2026-02-30T10:00:00.000Z", "", None])
def test_unreadable_send_date_plans_nothing(src: str, sent_at: str | None) -> None:
    """Ohne lesbares Versanddatum sind die Tage unbekannt: kein Follow-up."""
    assert _plan(src, {"Gesendet am": sent_at}) == []


def test_invalid_timezone_plans_nothing(src: str) -> None:
    nodes = {
        "Load config": config_rows(fu_abstand_tage="2,4,7", timezone="Kaputt/Zone"),
        "Find sent offers": [
            {
                "id": "recO",
                "Angebot-ID": "call-1:create_offer:1",
                "Gesendet am": "2026-12-01T10:00:00.000Z",
                "Gültig bis": "2026-12-31",
                "Lead": ["recL"],
            }
        ],
        "Find follow-ups": [
            {
                "id": "recF",
                "Angebot": ["recO"],
                "Stufe": "offer",
                "Status": "sent",
                "Empfänger": "a@example.com",
            }
        ],
        "Find open leads": [{"id": "recL"}],
        "List packages": [{"id": "recP", "Name": "Paket M"}],
    }
    assert run_node(extract_js(src, "Plan due follow-ups"), nodes=nodes, now=NOW) == []


@pytest.mark.parametrize("until", ["2026-02-30", "bald"])
def test_unreadable_offer_validity_never_reaches_the_mail(src: str, until: str) -> None:
    """„Gültig bis“ des Angebots ohne Datum: {{gueltig_bis}} bleibt leer, FU2 entfällt."""
    offer = {"Gültig bis": until}
    first = _plan(src, offer)
    assert _stages(first) == ["fu1"]
    assert first[0]["vars"]["gueltig_bis"] == ""
    after_fu1 = _plan(src, offer, sent_stages=("fu1",))
    assert _stages(after_fu1) == ["fu3"]
    assert "Invalid" not in json.dumps(first + after_fu1)


def test_offer_without_action_ignores_ended_actions(src: str) -> None:
    out = _plan(src, {}, actions=[_action()])
    assert _stages(out) == ["fu1"]


def _node_block(src: str, name: str) -> str:
    """Quelltext eines Nodes: ab seinem Namen bis zum nächsten ``const … = node(``."""
    start = src.index(f"name: '{name}'")
    nxt = re.search(r"\nconst \w+ = node\(", src[start:])
    assert nxt, name
    return src[start : start + nxt.start()]


def test_new_nodes_do_not_name_fields_missing_in_airtable(src: str) -> None:
    """„Find campaigns“ hat keine Feldliste: ein unbekannter Feldname bräche den Lauf ab."""
    campaigns = _node_block(src, "Find campaigns")
    assert "fields:" not in campaigns and "filterByFormula" not in campaigns
    actions = _node_block(src, "Find actions")
    assert "fields: ['Aktion', 'Aktiv', 'Gültig bis']" in actions
    assert "name: 'Plan due follow-ups'" not in actions  # Block endet vor dem nächsten Node


@pytest.mark.parametrize(
    ("status", "sent_at", "count"),
    [
        ("sent", "2026-12-02T10:00:00.000Z", 0),
        ("accepted", "2026-12-02T10:00:00.000Z", 0),
        ("paid", "2026-12-02T10:00:00.000Z", 0),
        ("sent", "2026-11-30T10:00:00.000Z", 1),  # älter
    ],
)
def test_follow_up_only_for_the_newest_offer(
    src: str, status: str, sent_at: str, count: int
) -> None:
    """Audit Fund 7 (Entscheidung Denis, 2026-12-26)."""
    other = {"id": "recO2", "Lead": ["recL"], "Status": status, "Gesendet am": sent_at}
    out = _plan(src, {}, more_offers=(other,))
    assert len(out) == count and all(o["angebot_id"] == "recO" for o in out)
    block = src[src.index("name: 'Find sent offers'") :].split("\n});")[0]
    assert all(
        f"{{Status}}='{s}'" in block for s in ("sent", "accepted", "payment_pending", "paid")
    )
