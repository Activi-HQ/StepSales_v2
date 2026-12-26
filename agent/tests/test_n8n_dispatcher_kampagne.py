"""#212: Dispatcher wählt nur laufende Kampagnen, mit Anteil und Tageslimit je Kampagne.

Alle Daten fiktiv. „Heute“ ist der 2026-12-10 in Europe/Berlin.
"""

from __future__ import annotations

import copy
import json
import re
from typing import Any

import pytest
from kampagne_fixture import (
    CAMPAIGN_REC,
    CAMPAIGN_ROW,
    GUIDE_ROW,
    SEL_CAMPAIGN,
    text_id,
    with_campaign,
)
from n8n_code import extract_js, first_json, load_src, run_node

from stepsales_agent.call_context import parse_metadata
from stepsales_agent.campaign import call_labels, parse_campaign

NOW = "2026-12-10T10:00:00+01:00"
GATE = {
    "max_parallel": 4,
    "max_call_seconds": 600,
    "ab_split": 100,
    "retry_slots": "",
    "timezone": "Europe/Berlin",
}


@pytest.fixture(scope="module")
def select_code() -> str:
    return extract_js(load_src("dispatcher.ts"), "Select calls")


@pytest.fixture(scope="module")
def build_code() -> str:
    return extract_js(load_src("dispatcher.ts"), "Build dispatch")


def lead(n: int, **extra: Any) -> dict[str, Any]:
    return {
        "id": f"recLEAD{n:010d}",
        "Telefon": f"+49301000000{n:02d}",
        "Status": "new",
        "Agent": "stepsales-gptlive",
        **extra,
    }


def pick(
    code: str,
    leads: list[dict[str, Any]],
    gate: dict[str, Any] | None = None,
    active: list | None = None,
    **kw: Any,
) -> list[dict[str, Any]]:
    nodes = with_campaign(
        {
            "Gate": [gate or GATE],
            "Find active calls": active or [],
            "Find due appointments": [],
            "Find eligible leads": leads,
        },
        **kw,
    )
    return [i["json"] for i in run_node(code, nodes=nodes, now=NOW)]


def camp(**changes: Any) -> dict[str, Any]:
    c = copy.deepcopy(CAMPAIGN_ROW)
    for k, v in changes.items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    return c


def guide(**changes: Any) -> dict[str, Any]:
    g = copy.deepcopy(GUIDE_ROW)
    g.update(changes)
    return g


def test_running_campaign_is_dialed_with_campaign_block(select_code: str) -> None:
    out = pick(select_code, [lead(1)])
    assert len(out) == 1
    assert out[0]["campaign_record_id"] == CAMPAIGN_REC
    assert out[0]["campaign"] == SEL_CAMPAIGN["campaign"]


COMPANY = {"Firma (Datensatz)": ["recFIRMA1"], "Firmen-Schlüssel": "test musterbau"}


@pytest.mark.parametrize(
    ("blocked_leads", "blocked_companies"),
    [
        ([{"id": "recDNC", "Firma (Datensatz)": ["recFIRMA1"]}], []),
        ([{"id": "recDNC", "Telefon": "+49 (0)30 100000001"}], []),
        ([{"id": "recDNC", "Firmen-Schlüssel": "test musterbau"}], []),
        ([], [{"id": "recFIRMA1"}]),
        ([], [{"id": "recFIRMA2", "Telefone": "+493099\n+4930100000001"}]),
    ],
)
def test_dnc_of_the_company_blocks_its_other_leads(
    select_code: str, blocked_leads: list, blocked_companies: list
) -> None:
    # #687: sofort, ohne Lauf von „Leads aus Firmen“; auch der gewünschte Rückruf (#639)
    callback = {
        "Nächster Schritt": "callback_agreed",
        "Rückruf am": "2026-12-10T10:00:00+01:00",
        "Eligibility Gründe": "inbound_requested",
    }
    other = lead(2)
    for r in (lead(1, **COMPANY), lead(1, **COMPANY, **callback)):
        nodes = with_campaign(
            {
                "Gate": [GATE],
                "Find active calls": [],
                "Find due appointments": [],
                "Find eligible leads": [r, other],
            }
        )
        nodes |= {
            "Find blocked leads": blocked_leads,
            "Find blocked companies": blocked_companies,
        }
        out = [i["json"]["lead_id"] for i in run_node(select_code, nodes=nodes, now=NOW)]
        assert out == [other["id"]]  # der nächste Lead kommt dran, nichts bleibt hängen


def test_same_name_alone_does_not_block_a_lead_released_by_a_human(select_code: str) -> None:
    nodes = with_campaign(
        {
            "Gate": [GATE],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": [lead(1, **COMPANY, **{"Prüfung Entscheidung": "freigegeben"})],
        }
    )
    nodes["Find blocked leads"] = [{"id": "recDNC", "Firmen-Schlüssel": "test musterbau"}]
    assert len(run_node(select_code, nodes=nodes, now=NOW)) == 1


def test_lead_without_campaign_is_not_dialed(select_code: str) -> None:
    assert pick(select_code, [lead(1, Kampagne=[])]) == []
    assert pick(select_code, [lead(1, Kampagne=["recANDEREKAMPAGNE"])]) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"Status": "Entwurf"},
        {"Status": "Pausiert"},
        {"Status": "Beendet"},
        {"Start": "2026-12-11"},  # beginnt erst morgen
        {"Start": None},
        {"Ende": "2026-12-09"},  # gestern beendet
        {"Rechtsgrundlage": None},
        {"Kampagnen-ID": "test-klein"},
        {"Produkt": None},
        {"Produkt": "x" * 601},
    ],
)
def test_not_running_or_invalid_campaign_is_not_dialed(
    select_code: str, changes: dict[str, Any]
) -> None:
    assert pick(select_code, [lead(1)], campaigns=[camp(**changes)]) == []


def test_campaign_ending_today_still_runs(select_code: str) -> None:
    assert len(pick(select_code, [lead(1)], campaigns=[camp(Ende="2026-12-10")])) == 1


def test_test_status_only_for_test_leads(select_code: str) -> None:
    c = [camp(Status="Test")]
    assert pick(select_code, [lead(1)], campaigns=c) == []
    assert len(pick(select_code, [lead(1, Testdaten=True)], campaigns=c)) == 1


def test_guide_in_test_status_only_for_test_leads(select_code: str) -> None:
    g = [guide(Status="Test")]
    assert pick(select_code, [lead(1)], guides=g) == []
    assert len(pick(select_code, [lead(1, Testdaten=True)], guides=g)) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"Kampagne": ["recANDEREKAMPAGNE"]},
        {"Version": "1 2"},
        {"Einstieg": ""},
        {"Einwände": "ohne Pfeil"},
        {"Rabatt-Modus": "rabatt_als_einstieg"},
        {"Fragen": "\n".join(["F?"] * 9)},
    ],
)
def test_without_valid_guide_no_call(select_code: str, changes: dict[str, Any]) -> None:
    assert pick(select_code, [lead(1)], guides=[guide(**changes)]) == []


@pytest.mark.parametrize(
    ("value", "sent"),
    [
        (None, "nie_als_einstieg"),
        ("nie_als_einstieg", "nie_als_einstieg"),
        ("aktion_darf_genannt_werden", "aktion_darf_genannt_werden"),
    ],
)
def test_discount_mode_reaches_the_agent(select_code: str, value: Any, sent: str) -> None:
    """#229: Beide Werte sind gültig; leer bleibt beim Standard."""
    out = pick(select_code, [lead(1)], guides=[guide(**{"Rabatt-Modus": value})])
    assert parse_campaign(out[0]["campaign"]).leitfaden.rabatt_modus == sent


def test_guide_follows_lead_strategy_else_standard(select_code: str) -> None:
    guides = [
        guide(),
        guide(
            id="recLEITFADEN0002", Einsatz="indeed", Leitfaden="TEST Indeed", Version="2026-12-10.2"
        ),
    ]
    by_lead = {
        o["lead_id"]: o["campaign"]["leitfaden"]["einsatz"]
        for o in pick(
            select_code,
            [lead(1, Strategie="indeed_v1"), lead(2, Strategie="stepstone_v1"), lead(3)],
            guides=guides,
        )
    }
    assert by_lead == {
        "recLEAD0000000001": "indeed",
        "recLEAD0000000002": "standard",
        "recLEAD0000000003": "standard",
    }


def test_highest_guide_version_wins(select_code: str) -> None:
    guides = [guide(Version="2026-12-09.1"), guide(id="recLEITFADEN0002", Version="2026-12-10.3")]
    assert (
        pick(select_code, [lead(1)], guides=guides)[0]["campaign"]["leitfaden"]["version"]
        == "2026-12-10.3"
    )


def test_guide_lines_become_lists(select_code: str) -> None:
    g = guide(Fragen="A?\r\n\nB?", Einwände="Zu teuer => Antwort", Verboten="Nie X")
    lf = pick(select_code, [lead(1)], guides=[g])[0]["campaign"]["leitfaden"]
    assert (lf["fragen"], lf["einwaende"], lf["verboten"]) == (
        ["A?", "B?"],
        ["Zu teuer => Antwort"],
        ["Nie X"],
    )


def action(**extra: Any) -> dict[str, Any]:
    return {
        "id": "recAKTION0000001",
        "Aktion": "TEST Winter",
        "Kampagne": [CAMPAIGN_REC],
        "Aktiv": True,
        "Info für die Agentin": "TEST Winteraktion.",
        "Gilt für": "kampagne",
        **extra,
    }


def test_action_hint_portal_before_campaign_and_by_priority(select_code: str) -> None:
    actions = [
        action(id="recAKTION0000001", **{"Info für die Agentin": "Kampagne P2", "Priorität": 2}),
        action(id="recAKTION0000002", **{"Info für die Agentin": "Kampagne P1", "Priorität": 1}),
        action(
            id="recAKTION0000003",
            **{"Info für die Agentin": "Portal Indeed", "Gilt für": "portal", "Portal": "indeed"},
        ),
    ]
    out = {
        o["lead_id"]: o["campaign"]["aktionshinweis"]
        for o in pick(
            select_code,
            [lead(1, **{"Quelle Portal": "indeed"}), lead(2, **{"Quelle Portal": "stepstone"})],
            actions=actions,
        )
    }
    assert out == {"recLEAD0000000001": "Portal Indeed", "recLEAD0000000002": "Kampagne P1"}


@pytest.mark.parametrize(
    "extra",
    [
        {"Aktiv": False},
        {"Gültig von": "2026-12-11"},
        {"Gültig bis": "2026-12-09"},
        {"Kampagne": ["recANDEREKAMPAGNE"]},
        {"Gilt für": "kanal"},  # gilt nur fürs Angebot (#213), kein Hinweis beim Anruf
        {"Info für die Agentin": ""},
    ],
)
def test_action_not_hinted(select_code: str, extra: dict[str, Any]) -> None:
    assert (
        pick(select_code, [lead(1)], actions=[action(**extra)])[0]["campaign"]["aktionshinweis"]
        is None
    )


def test_line_share_per_campaign(select_code: str) -> None:
    # 4 Leitungen, Anteil 50 % → höchstens 2 gleichzeitig; einer läuft schon.
    active = [
        {
            "id": "recBUSY000000001",
            "Reserviert bis": "2026-12-10T12:00:00Z",
            "Telefon normalisiert": "+4930999",
            "Kampagne": [CAMPAIGN_REC],
        }
    ]
    out = pick(
        select_code,
        [lead(1), lead(2), lead(3)],
        active=active,
        campaigns=[camp(**{"Anteil Leitungen %": 50})],
    )
    assert len(out) == 1


def test_zero_share_dials_nothing(select_code: str) -> None:
    assert pick(select_code, [lead(1)], campaigns=[camp(**{"Anteil Leitungen %": 0})]) == []


def test_daily_limit_counts_only_today_in_timezone(select_code: str) -> None:
    calls = [
        {"id": "recCALLA00000001", "Start": "2026-12-10T07:00:00Z", "Kampagne": [CAMPAIGN_REC]},
        # 23:30 UTC am 9. ist 00:30 am 10. in Berlin → zählt
        {"id": "recCALLB00000001", "Start": "2026-12-09T23:30:00Z", "Kampagne": [CAMPAIGN_REC]},
        # gestern in Berlin → zählt nicht
        {"id": "recCALLC00000001", "Start": "2026-12-09T20:00:00Z", "Kampagne": [CAMPAIGN_REC]},
    ]
    c = [camp(**{"Tageslimit Anrufe": 3})]
    assert len(pick(select_code, [lead(1), lead(2), lead(3)], campaigns=c, calls_today=calls)) == 1
    assert (
        pick(
            select_code, [lead(1)], campaigns=[camp(**{"Tageslimit Anrufe": 2})], calls_today=calls
        )
        == []
    )


def test_limits_are_per_campaign(select_code: str) -> None:
    other = camp(
        id="recKAMPAGNE00002", **{"Kampagnen-ID": "TEST_KAMPAGNE_2", "Tageslimit Anrufe": 0}
    )
    guides = [guide(), guide(id="recLEITFADEN0002", Kampagne=["recKAMPAGNE00002"])]
    out = pick(
        select_code,
        [lead(1, Kampagne=["recKAMPAGNE00002"]), lead(2)],
        campaigns=[camp(), other],
        guides=guides,
    )
    assert [o["lead_id"] for o in out] == ["recLEAD0000000002"]


def test_build_dispatch_writes_campaign_to_call_and_metadata(build_code: str) -> None:
    sel = {
        "lead_id": "recLEAD0000000001",
        "phone": "+4930100000001",
        "room": "call-LEAD0000000001-x",
        "agent": "stepsales-gptlive",
        "call_type": "erstgespraech",
        **SEL_CAMPAIGN,
    }
    out = first_json(
        run_node(
            build_code,
            nodes={
                "Select calls": [sel],
                "Find first calls": [],
                "Find postings": [],
                "Confirm reservation": [
                    {"id": "recLEAD0000000001", "Firma": "TEST GmbH", "Testdaten": True}
                ],
            },
        )
    )
    assert out["Kampagne"] == [CAMPAIGN_REC]
    ctx = parse_metadata(out["_metadata"], room_name=sel["room"])
    assert ctx.campaign is not None
    # gleiches Format wie im Agent
    assert (out["Strategie"], out["Prompt-Version"]) == call_labels(ctx.campaign)
    text = SEL_CAMPAIGN["campaign"]["textversion"]
    assert out["Prompt-Version"] == f"2026-12-10.1+{text}"
    assert json.loads(out["_metadata"])["campaign"]["id"] == "TEST_KAMPAGNE_1"


def test_text_version_follows_the_wording(select_code: str) -> None:
    """#224: Jede Änderung an Produkt, Ziel oder Hinweis gibt ohne Zutun eine neue Kennung."""

    def version(campaign: dict[str, Any], actions: list[dict[str, Any]] | None = None) -> str:
        out = pick(select_code, [lead(1)], campaigns=[campaign], actions=actions)
        return out[0]["campaign"]["textversion"]

    base = version(camp(Ziel="TEST Ziel für Büros – neu."))
    assert base == text_id("k", "TEST Produkt.", "TEST Ziel für Büros – neu.")
    assert version(camp(Ziel="TEST Ziel für Büros – neu!")) != base
    assert version(camp(Produkt="TEST Produkt?", Ziel="TEST Ziel für Büros – neu.")) != base
    # Text von einem Feld ins andere verschoben ist eine andere Fassung
    assert version(camp(Produkt="A B")) != version(camp(Produkt="A", Ziel="B"))
    # nur Leerraum: gleicher Prompt, gleiche Kennung; Felder ohne Prompt-Text zählen nicht
    same = camp(Ziel=" TEST Ziel  für\nBüros – neu. ", Notiz="TEST", **{"Priorität": 3})
    assert version(same) == base
    hint = text_id("a", "TEST Winteraktion.")
    assert version(camp(), [action()]) == text_id("k", "TEST Produkt.", "") + "." + hint


def test_build_dispatch_without_text_version_keeps_the_guide_version(build_code: str) -> None:
    campaign = {k: v for k, v in SEL_CAMPAIGN["campaign"].items() if k != "textversion"}
    sel = {
        "lead_id": "recLEAD0000000001",
        "phone": "+4930100000001",
        "room": "call-LEAD0000000001-x",
        "agent": "stepsales-gptlive",
        "call_type": "erstgespraech",
        "campaign_record_id": CAMPAIGN_REC,
        "campaign": campaign,
    }
    nodes = {
        "Select calls": [sel],
        "Find first calls": [],
        "Find postings": [],
        "Confirm reservation": [{"id": "recLEAD0000000001", "Firma": "TEST GmbH"}],
    }
    assert first_json(run_node(build_code, nodes=nodes))["Prompt-Version"] == "2026-12-10.1"


def test_campaign_nodes_read_only_needed_fields() -> None:
    src = load_src("dispatcher.ts")
    for name in (
        "Find campaigns",
        "Find guides",
        "Find actions",
        "Find channels",
        "Find calls today",
    ):
        cfg = src[src.index(f"name: '{name}'") :]
        cfg = cfg[: cfg.find("\nconst ")]
        assert "executeOnce: true" in cfg and "alwaysOutputData: true" in cfg and "fields: [" in cfg
    assert "{Kampagne}!=''" in src[src.index("name: 'Find eligible leads'") :]


@pytest.mark.parametrize(
    ("lines", "pct", "expected"), [(1, 50, 1), (3, 30, 1), (4, 50, 2), (4, 0, 0)]
)
def test_positive_share_gets_at_least_one_line(
    select_code: str, lines: int, pct: int, expected: int
) -> None:
    """Double check #269: abgerundet auf 0 würde eine Kampagne mit 50 % bei 1 Leitung nie wählen."""
    leads = [lead(1), lead(2), lead(3)]
    gate = {**GATE, "max_parallel": lines}
    out = pick(select_code, leads, gate=gate, campaigns=[camp(**{"Anteil Leitungen %": pct})])
    assert len(out) == expected


def test_guide_version_compares_numbers(select_code: str) -> None:
    guides = [guide(Version="2026-12-10.9"), guide(id="recLEITFADEN0002", Version="2026-12-10.10")]
    assert (
        pick(select_code, [lead(1)], guides=guides)[0]["campaign"]["leitfaden"]["version"]
        == "2026-12-10.10"
    )


# --- #520 (M8): drei Fehlschläge in Folge stoppen das Wählen -------------------------------------


def _call(minutes_ago: int, result: str | None, n: int = 0) -> dict[str, Any]:
    from datetime import datetime, timedelta

    start = datetime.fromisoformat(NOW) - timedelta(minutes=minutes_ago, seconds=n)
    row: dict[str, Any] = {"id": f"recCALL{minutes_ago:04d}{n:06d}", "Kampagne": [CAMPAIGN_REC]}
    row["Start"] = start.isoformat()
    if result:
        row["Ergebnis"] = result
    return row


def test_three_failed_calls_in_a_row_stop_dialing(select_code: str) -> None:
    calls = [_call(2, "failed"), _call(5, "failed"), _call(9, "failed"), _call(12, "closed")]
    with pytest.raises(RuntimeError, match="3 Anrufe in Folge fehlgeschlagen"):
        pick(select_code, [lead(1)], calls_today=calls)


@pytest.mark.parametrize(
    "calls",
    [
        # ein anderes Ergebnis unterbricht die Folge
        [_call(2, "failed"), _call(5, "no_answer"), _call(9, "failed"), _call(12, "failed")],
        # zwei reichen nicht
        [_call(2, "failed"), _call(5, "failed")],
        # laufende Anrufe ohne Ergebnis zählen nicht, die Folge bleibt bei zwei
        [_call(1, None), _call(2, "failed"), _call(5, "failed"), _call(8, "closed")],
        # älter als 30 Minuten zählt nicht
        [_call(2, "failed"), _call(5, "failed"), _call(31, "failed")],
        # jüngster Fehlschlag älter als 10 Minuten: nach dem Wiedereinschalten kein erneuter Stopp
        [_call(11, "failed"), _call(14, "failed"), _call(18, "failed")],
    ],
)
def test_no_stop_without_three_recent_failures(select_code: str, calls: list[Any]) -> None:
    assert pick(select_code, [lead(1)], calls_today=calls)


def test_long_failed_call_counts_by_its_end(select_code: str) -> None:
    """Begann vor 12 Minuten, endete eben mit failed: zählt als frischer Fehlschlag."""
    from datetime import datetime

    newest = _call(12, "failed") | {"Ende": datetime.fromisoformat(NOW).isoformat()}
    calls = [newest, _call(15, "failed"), _call(20, "failed")]
    with pytest.raises(RuntimeError, match="in Folge fehlgeschlagen"):
        pick(select_code, [lead(1)], calls_today=calls)


def test_calls_today_reads_result() -> None:
    src = load_src("dispatcher.ts")
    start = src.index("name: 'Find calls today'")
    block = src[start : src.index("\n});", start)]
    fields = re.search(r"fields: \[([^\]]*)\]", block)
    assert fields and {"'Start'", "'Ende'", "'Ergebnis'"} <= set(
        fields.group(1).replace(" ", "").split(",")
    )


# --- #519: Zeitbudget ab der Auswahl, Rückrufe in eigener Abfrage, nur laufende Kampagnen ---------


def test_selection_carries_its_own_timestamp(select_code: str) -> None:
    """M5: Das Zeitbudget für Reservieren und Bestätigen beginnt nach allen Lese-Aufrufen."""
    out = pick(select_code, [lead(1)])
    assert out and all(o["selected_at"] == "2026-12-10T09:00:00.000Z" for o in out)


def test_callback_outside_the_first_50_is_still_called(select_code: str) -> None:
    """M6: 60 wählbare Leads, der fällige Rückruf an Stelle 55. „Find eligible leads“ liefert nur
    50, der Rückruf kommt über „Find priority leads“ und wird zuerst gewählt."""
    leads = [lead(n) for n in range(1, 61)]
    callback = {**leads[54], "Nächster Schritt": "callback_agreed", "Rückruf am": "2026-12-10"}
    nodes = with_campaign(
        {
            "Gate": [{**GATE, "max_parallel": 1}],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": leads[:50],
            "Find priority leads": [callback],
        }
    )
    out = [i["json"] for i in run_node(select_code, nodes=nodes, now=NOW)]
    assert [o["lead_id"] for o in out] == [callback["id"]]


def test_lead_in_both_lists_is_called_once(select_code: str) -> None:
    callback = lead(1, **{"Nächster Schritt": "callback_agreed", "Rückruf am": "2026-12-10"})
    nodes = with_campaign(
        {
            "Gate": [GATE],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": [callback, lead(2)],
            "Find priority leads": [callback],
        }
    )
    ids = [i["json"]["lead_id"] for i in run_node(select_code, nodes=nodes, now=NOW)]
    assert sorted(ids) == sorted([callback["id"], lead(2)["id"]])


@pytest.fixture(scope="module")
def filter_code() -> str:
    return extract_js(load_src("dispatcher.ts"), "Lead filter")


def test_lead_filter_names_running_campaigns_only(filter_code: str) -> None:
    rows = [
        camp(Kampagne='TEST "Frühjahr"\\ A'),
        {**camp(Kampagne="TEST Pause"), "id": "recKAMPAGNE00002", "Status": "Pausiert"},
        {**camp(Kampagne="TEST Probe"), "id": "recKAMPAGNE00003", "Status": "Test"},
    ]
    out = first_json(run_node(filter_code, nodes={"Find campaigns": rows}))
    assert out["campaigns"] == 2
    assert out["campaign"] == (
        'OR(ARRAYJOIN({Kampagne})="TEST \\"Frühjahr\\"\\\\ A", ARRAYJOIN({Kampagne})="TEST Probe")'
    )


def test_lead_filter_finds_nothing_without_running_campaign(filter_code: str) -> None:
    out = first_json(run_node(filter_code, nodes={"Find campaigns": [{}]}))
    assert out == {"campaign": "FALSE()", "campaigns": 0}


def _calls(n: int, campaign: str, start: str = "2026-12-10T08:00:00.000Z") -> list[dict[str, Any]]:
    return [{"id": f"recC{i}", "Kampagne": [campaign], "Start": start} for i in range(n)]


FULL = "recKAMPAGNE00002"


def _refill(changes: dict[str, Any], calls: list, leads: int = 50) -> dict[str, Any]:
    """50 Leads der Kampagne „Voll“; daneben läuft „Frei“."""
    full = {**camp(Kampagne='TEST "Voll"'), "id": FULL, **changes}
    nodes = {
        "Gate": [GATE],
        "Find campaigns": [camp(Kampagne='TEST "Frei"'), full],
        "Find calls today": calls,
        "Find eligible leads": [lead(n, Kampagne=[FULL]) for n in range(1, leads + 1)],
    }
    code = extract_js(load_src("dispatcher.ts"), "Refill filter")
    return first_json(run_node(code, nodes=nodes, now=NOW))


@pytest.mark.parametrize(
    ("changes", "calls"),
    [
        ({"Tageslimit Anrufe": 2}, _calls(2, FULL)),
        ({"Tageslimit Anrufe": 0}, []),
        ({"Anteil Leitungen %": 0}, []),
        ({"Start": "2026-12-11"}, []),
        ({"Ende": "2026-12-09"}, []),
    ],
)
def test_campaign_that_cannot_dial_today_does_not_starve_the_others(
    changes: dict[str, Any], calls: list[dict[str, Any]]
) -> None:
    out = _refill(changes, calls)
    assert out["refill"] is True
    assert out["campaign"].startswith('AND(OR(ARRAYJOIN({Kampagne})="TEST \\"Frei\\""), NOT(')


def test_no_second_query_when_it_would_not_help() -> None:
    """Jede Abfrage zählt gegen das Monatslimit von Airtable."""
    assert _refill({"Tageslimit Anrufe": 3}, _calls(2, FULL))["refill"] is False
    assert _refill({"Tageslimit Anrufe": 2}, _calls(2, FULL), leads=49)["refill"] is False


def test_day_limit_counts_only_calls_of_today_in_berlin() -> None:
    limit = {"Tageslimit Anrufe": 1}
    assert _refill(limit, _calls(1, FULL, "2026-12-09T22:30:00.000Z"))["refill"] is False  # 23:30
    assert _refill(limit, _calls(1, FULL, "2026-12-09T23:30:00.000Z"))["refill"] is True  # 00:30


def test_refilled_leads_are_dialed(select_code: str) -> None:
    full = {**camp(Kampagne="TEST Voll"), "id": FULL, "Tageslimit Anrufe": 0}
    leads = [lead(n, Kampagne=[FULL]) for n in range(1, 51)]
    assert pick(select_code, leads, campaigns=[camp(), full]) == []
    nodes = with_campaign(
        {
            "Gate": [GATE],
            "Find active calls": [],
            "Find due appointments": [],
            "Find eligible leads": leads,
            "Find more leads": [lead(51, Kampagne=[CAMPAIGN_REC])],
        },
        campaigns=[camp(), full],
    )
    out = [i["json"]["lead_id"] for i in run_node(select_code, nodes=nodes, now=NOW)]
    assert out == ["recLEAD0000000051"]


def test_refill_skips_leads_already_read() -> None:
    """Gleichnamige Kampagnen: Der Filter kennt nur Namen, sonst kämen dieselben Leads."""
    out = _refill({"Tageslimit Anrufe": 0, "Kampagne": 'TEST "Frei"'}, [])
    assert out["refill"] is True
    assert out["campaign"].count("RECORD_ID()=") == 50 and "NOT(OR(" in out["campaign"]


def test_refill_query_has_the_same_conditions() -> None:
    src = load_src("dispatcher.ts")

    def formula(name: str) -> str:
        found = re.search(r'filterByFormula: expr\("(.*)"\)', src[src.index(f"name: '{name}'") :])
        assert found
        return found.group(1)

    assert formula("Find more leads") == formula("Find eligible leads").replace(
        "$('Lead filter')", "$('Refill filter')"
    )


# --- LiveKit nimmt den Auftrag nicht an: Lead sperren, dann Fehler-Stopp ---


def test_failed_dispatch_locks_the_lead_and_stops_dialing() -> None:
    src = load_src("dispatcher.ts")
    out = run_node(
        extract_js(src, "Dispatch failed: lead payload"),
        nodes={
            "Build dispatch": [{"Call-ID": "call-1", "Lead": ["recLEAD1"]}],
        },
        input_json={"error": {"message": "401 unauthorized"}},
        now=NOW,
    )
    payload = first_json(out)
    assert payload["id"] == "recLEAD1"
    assert payload["Wählbar"] is False and payload["Reserviert bis"] is None
    assert "Dispatch fehlgeschlagen (call-1)" in payload["Fehlernotiz"]
    assert "401 unauthorized" in payload["Fehlernotiz"]
    with pytest.raises(RuntimeError, match="Dispatch fehlgeschlagen: 401 unauthorized"):
        run_node(
            extract_js(src, "Dispatch failed: stop dialing"),
            nodes={"Dispatch failed: lead payload": [payload]},
        )
    # erst sperren, dann mit Fehler enden; ohne Fehlerausgang käme nichts davon an die Reihe
    assert "dispatch.onError(failurePayload.to(markFailed.to(stopRun)))" in src
    dispatch = src[src.index("name: 'Dispatch agent'") :]
    assert "onError: 'continueErrorOutput'" in dispatch[: dispatch.index("\n});")]


def test_lead_queries_use_campaign_filter_and_sort() -> None:
    src = load_src("dispatcher.ts")
    eligible = src[src.index("name: 'Find eligible leads'") : src.index("name: 'Refill filter'")]
    priority = src[src.index("name: 'Find priority leads'") : src.index("const findAppointments")]
    clause = "{{ $('Lead filter').first().json.campaign }}"
    assert clause in eligible and clause in priority
    assert "field: 'Anzeigen-Datum', direction: 'desc'" in eligible
    assert "alwaysOutputData" not in eligible  # ohne Lead endet der Lauf wie bisher
    assert "alwaysOutputData: true" in priority
    assert "{Nächster Schritt}='callback_agreed'" in priority
    chain = src[src.index(".to(gate)") :]
    order = [
        ".to(findCampaigns)",
        ".to(leadFilter)",
        ".to(findEligible)",
        ".to(findCallsToday)",
        ".to(refillFilter)",
        ".to(needsRefill.onTrue(findMore.to(findPriority)).onFalse(findPriority))",
    ]
    assert [chain.index(o) for o in order] == sorted(chain.index(o) for o in order)


def test_streak_stops_even_when_all_lines_are_busy(select_code: str) -> None:
    """Graphify, PR #537: Der Stopp wartet nicht, bis eine Leitung frei wird."""
    busy = [
        {
            "id": f"recBUSY00000000{n}",
            "Reserviert bis": "2026-12-10T12:00:00Z",
            "Telefon normalisiert": f"+4930999{n}",
        }
        for n in range(4)
    ]
    calls = [_call(2, "failed"), _call(5, "failed"), _call(9, "failed")]
    with pytest.raises(RuntimeError, match="in Folge fehlgeschlagen"):
        pick(select_code, [lead(1)], active=busy, calls_today=calls)


def test_later_finished_success_breaks_the_streak(select_code: str) -> None:
    """Graphify, PR #537: Paralleler Anruf, früher begonnen, später erfolgreich beendet."""
    from datetime import datetime, timedelta

    success = _call(20, "closed") | {
        "Ende": (datetime.fromisoformat(NOW) - timedelta(minutes=1)).isoformat()
    }
    calls = [_call(3, "failed"), _call(5, "failed"), _call(8, "failed"), success]
    assert pick(select_code, [lead(1)], calls_today=calls)
