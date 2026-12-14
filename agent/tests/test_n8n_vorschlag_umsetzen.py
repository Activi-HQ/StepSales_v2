"""Vorschlag umsetzen (#205, ADR-0031): angenommene Vorschläge in ``Lead-Regeln.Suchbegriffe``.

Geprüft wird der Code-Node „Plan changes“ mit fiktiven Daten und der Aufbau des Workflows gegen
``airtable/schema.json``. Der Lauf ändert an einer Regel nur das Feld ``Suchbegriffe``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

NOW = "2026-12-10T14:20:00+01:00"
NOW_UTC = "2026-12-10T13:20:00.000Z"
SCHEMA = Path(__file__).resolve().parents[2] / "airtable" / "schema.json"
ON = {"suchbegriffe_automatik_aktiv": "true"}
RULE_ID = "recTESTREGEL00001"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("vorschlag-umsetzen.ts")


TERMS = "TEST Maurer\nTEST Zimmerer"


def _rule(rid: str = RULE_ID, terms: str = TERMS, **f: Any) -> dict[str, Any]:
    base = {"id": rid, "Regel": "TEST Regel", "Suchbegriffe": terms}
    base.update(f)
    return base


def _prop(pid: str, begriff: str = "TEST Dachdecker", **f: Any) -> dict[str, Any]:
    base = {
        "id": pid,
        "Vorschlag": "TEST " + pid,
        "Begriff": begriff,
        "Art": "aufnehmen",
        "Lead-Regel": [RULE_ID],
        "Status": "angenommen",
        "Verfällt am": "2026-12-24",
    }
    base.update(f)
    return base


def _plan(
    src: str,
    proposals: list[dict[str, Any]],
    rules: list[dict[str, Any]] | None = None,
    applied: list[dict[str, Any]] | None = None,
    cfg: dict[str, str] | None = None,
) -> dict[str, Any]:
    nodes = {
        "Find open proposals": proposals,
        "Load config": config_rows(**(ON if cfg is None else cfg)),
        "Find applied proposals": applied or [],
        "Find rules": [_rule()] if rules is None else rules,
    }
    return first_json(run_node(extract_js(src, "Plan changes"), nodes=nodes, now=NOW))


def _result(out: dict[str, Any], pid: str) -> dict[str, Any]:
    return next(r for r in out["results"] if r["id"] == pid)


def _update(out: dict[str, Any], pid: str) -> dict[str, Any]:
    return next(u for u in out["proposal_updates"] if u["id"] == pid)


# ---- aufnehmen und streichen ----


def test_accepted_add_appends_the_term_to_the_rule(src: str) -> None:
    out = _plan(src, [_prop("recP1")])
    assert out["rule_updates"] == [
        {"id": RULE_ID, "Suchbegriffe": "TEST Maurer\nTEST Zimmerer\nTEST Dachdecker"}
    ]


def test_applied_proposal_is_marked_done_with_times(src: str) -> None:
    upd = _update(_plan(src, [_prop("recP1")]), "recP1")
    assert upd == {
        "id": "recP1",
        "Status": "umgesetzt",
        "Entschieden am": NOW_UTC,
        "Umgesetzt am": NOW_UTC,
    }


def test_existing_decision_time_is_kept(src: str) -> None:
    prop = _prop("recP1", **{"Entschieden am": "2026-12-09T08:00:00.000Z"})
    assert "Entschieden am" not in _update(_plan(src, [prop]), "recP1")


def test_accepted_remove_drops_the_term_whatever_its_case(src: str) -> None:
    prop = _prop("recP1", "test maurer", Art="streichen")
    out = _plan(src, [prop])
    assert out["rule_updates"] == [{"id": RULE_ID, "Suchbegriffe": "TEST Zimmerer"}]
    assert _update(out, "recP1")["Status"] == "umgesetzt"


def test_term_is_written_without_surrounding_or_double_spaces(src: str) -> None:
    out = _plan(src, [_prop("recP1", "  TEST   Polier ")])
    assert out["rule_updates"][0]["Suchbegriffe"].split("\n")[-1] == "TEST Polier"


def test_other_lines_of_the_rule_stay_as_they_are(src: str) -> None:
    rule = _rule(terms="TEST Maurer \r\n\r\ntest  zimmerer\nTEST Maurer")
    out = _plan(src, [_prop("recP1")], rules=[rule])
    assert out["rule_updates"][0]["Suchbegriffe"] == (
        "TEST Maurer\ntest  zimmerer\nTEST Maurer\nTEST Dachdecker"
    )


def test_rule_update_carries_only_the_search_terms(src: str) -> None:
    other = {"Zusätzliche Ausschlüsse": "TEST GmbH", "Limit Anzeigen je Lauf": 5}
    rule = _rule(Aktiv=True, **other)
    out = _plan(src, [_prop("recP1")], rules=[rule])
    assert set(out["rule_updates"][0]) == {"id", "Suchbegriffe"}


def test_two_proposals_for_one_rule_give_one_update(src: str) -> None:
    out = _plan(src, [_prop("recP1"), _prop("recP2", "TEST Polier")])
    assert out["rule_updates"] == [
        {"id": RULE_ID, "Suchbegriffe": "TEST Maurer\nTEST Zimmerer\nTEST Dachdecker\nTEST Polier"}
    ]
    assert out["summary"]["applied"] == 2


def test_proposals_change_only_their_own_rule(src: str) -> None:
    other = _rule("recTESTREGEL00002", terms="TEST Gärtner")
    out = _plan(src, [_prop("recP1")], rules=[_rule(), other])
    assert [u["id"] for u in out["rule_updates"]] == [RULE_ID]


# ---- Regel zwischen Planen und Schreiben geändert ----


def _verify(
    src: str, before: dict[str, str], current: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    update = {"id": RULE_ID, "Suchbegriffe": "TEST Maurer\nTEST Zimmerer\nTEST Dachdecker"}
    nodes = {
        "Plan changes": [{"rule_updates": [update], "rule_before": before}],
        "Re-read rules": current,
    }
    return run_node(extract_js(src, "Verify rules unchanged"), nodes=nodes, now=NOW)


def test_plan_remembers_the_terms_it_started_from(src: str) -> None:
    rules = [_rule(terms="TEST Maurer \r\n\r\nTEST Zimmerer"), _rule("recTESTREGEL00002")]
    out = _plan(src, [_prop("recP1")], rules=rules)
    assert out["rule_before"] == {RULE_ID: "TEST Maurer\nTEST Zimmerer"}


def test_rule_is_written_when_its_terms_are_still_as_planned(src: str) -> None:
    out = _verify(src, {RULE_ID: TERMS}, [_rule(terms="TEST Maurer\n\nTEST Zimmerer ")])
    assert [i["json"]["id"] for i in out] == [RULE_ID]
    assert out[0]["json"]["Suchbegriffe"].endswith("TEST Dachdecker")


@pytest.mark.parametrize(
    "current",
    [
        [_rule(terms=TERMS + "\nTEST Polier")],  # anderer Lauf oder Hand hat ergänzt
        [_rule(terms="TEST Maurer")],  # gestrichen
        [_rule(terms="")],  # geleert
        [_rule("recTESTREGEL00002")],  # Regel nicht mehr da
        [{}],
    ],
)
def test_run_stops_before_writing_when_the_rule_changed(
    src: str, current: list[dict[str, Any]]
) -> None:
    with pytest.raises(RuntimeError, match="während des Laufs geändert"):
        _verify(src, {RULE_ID: TERMS}, current)


def test_rule_is_reread_and_checked_before_anything_is_written(src: str) -> None:
    """Erst lesen und prüfen, dann der Vermerk am Vorschlag, dann die Regel (Graphify, PR #326)."""
    chain = src[src.index("export default workflow(") :]
    steps = ("verifyRules", "splitMarks", "markProposals", "rulesAfterMark", "updateRules")
    order = r"\.add\(reReadRules\)" + "".join(rf"\s*\.to\({step}\)" for step in steps)
    assert re.search(order, chain)
    assert "onTrue(reReadRules)" in chain
    assert "onTrue(splitMarks)" not in chain and "onTrue(updateRules)" not in chain


def test_abort_at_the_check_leaves_no_mark_behind(src: str) -> None:
    """Der Text der Prüfung sagt „Nichts geschrieben“: Davor darf kein Schreibzugriff liegen."""
    chain = src[src.index("export default workflow(") :]
    assert chain.index(".to(verifyRules)") < chain.index(".to(markProposals)")
    assert "Nichts geschrieben" in extract_js(src, "Verify rules unchanged")


def test_rule_write_gets_the_rule_updates_and_not_the_marked_proposals(src: str) -> None:
    """Nach dem Vermerk kommen Vorschläge aus dem Airtable-Node; die Regel braucht ihre Liste."""
    update = {"id": RULE_ID, "Suchbegriffe": TERMS + "\nTEST Dachdecker"}
    out = run_node(
        extract_js(src, "Rule updates after mark"),
        nodes={
            "Plan changes": [{"rule_updates": [update], "premarks": [{"id": "recP1"}]}],
            "Mark proposals before write": [{"id": "recP1", "fields": {"Status": "angenommen"}}],
        },
        now=NOW,
    )
    assert [i["json"] for i in out] == [update]


# ---- Vermerk vor dem Schreiben der Regel (Zählung nach einem Abbruch) ----

STAMP = "2026-12-10T09:20:00.000Z"


def _marks(src: str, plan: dict[str, Any]) -> list[dict[str, Any]]:
    code = extract_js(src, "Split pre-marks")
    return run_node(code, nodes={"Plan changes": [plan]}, now=NOW)


def test_applied_proposal_is_marked_before_the_rule_is_written(src: str) -> None:
    out = _plan(src, [_prop("recP1"), _prop("recP2", "TEST Maurer")])
    # Nur der Vorschlag, der die Regel ändert; „ohne Änderung“ bekommt keinen Vermerk.
    assert out["premarks"] == [{"id": "recP1", "Umgesetzt am": NOW_UTC}]


def test_dry_run_marks_nothing(src: str) -> None:
    out = _plan(src, [_prop("recP1")], cfg={})
    assert out["premarks"] == []
    assert out["planned"]["premarks"] == [{"id": "recP1", "Umgesetzt am": NOW_UTC}]


@pytest.mark.parametrize("status", ["vorgeschlagen", "abgelehnt"])
def test_only_applied_proposals_are_marked(src: str, status: str) -> None:
    props = [_prop("recP1", Status=status), _prop("recP2", Art="ersetzen")]
    assert _plan(src, props)["premarks"] == []


def test_marks_are_passed_on_one_item_per_proposal(src: str) -> None:
    mark = {"id": "recP1", "Umgesetzt am": NOW_UTC}
    assert [i["json"] for i in _marks(src, {"premarks": [mark]})] == [mark]


def test_rule_is_not_written_without_a_mark(src: str) -> None:
    with pytest.raises(RuntimeError, match="ohne Vermerk"):
        _marks(src, {"premarks": [], "rule_updates": [{"id": RULE_ID}]})


@pytest.mark.parametrize(
    ("begriff", "art"),
    [("TEST Maurer", "aufnehmen"), ("TEST Polier", "streichen")],
)
def test_interrupted_proposal_is_finished_with_its_first_time(
    src: str, begriff: str, art: str
) -> None:
    # Die Regel ist schon geändert, der Vorschlag trägt den Vermerk, der Abschluss fehlte.
    prop = _prop("recP1", begriff, Art=art, **{"Umgesetzt am": STAMP, "Entschieden am": STAMP})
    out = _plan(src, [prop])
    assert out["rule_updates"] == [] and out["premarks"] == []
    upd = _update(out, "recP1")
    assert upd["Status"] == "umgesetzt" and "Umgesetzt am" not in upd
    assert "[Automatik] Abschluss nachgeholt" in upd["Notiz"]
    assert _result(out, "recP1")["outcome"] == "nachgeholt"
    assert out["summary"]["resumed"] == 1 and out["summary"]["noop"] == 0


def test_finished_proposal_counts_for_the_month_of_its_mark(src: str) -> None:
    cfg = {**ON, "suchbegriffe_max_aenderungen_monat": "1"}
    # recP0 sortiert vor recP1: Der nachgeholte Vorschlag zählt trotzdem zuerst.
    props = [
        _prop("recP0", "TEST Polier"),
        _prop("recP1", "TEST Maurer", **{"Umgesetzt am": STAMP}),
    ]
    out = _plan(src, props, cfg=cfg)
    assert _result(out, "recP1")["outcome"] == "nachgeholt"
    waiting = _result(out, "recP0")
    assert (waiting["outcome"], waiting["reason"]) == ("wartet", "monatsgrenze")
    assert out["rule_updates"] == []


def test_mark_of_an_earlier_month_does_not_use_this_months_limit(src: str) -> None:
    cfg = {**ON, "suchbegriffe_max_aenderungen_monat": "1"}
    old = "2026-11-20T09:20:00.000Z"
    props = [_prop("recP0", "TEST Polier"), _prop("recP1", "TEST Maurer", **{"Umgesetzt am": old})]
    out = _plan(src, props, cfg=cfg)
    assert out["summary"]["resumed"] == 1 and out["summary"]["applied"] == 1


def test_marked_proposal_whose_rule_was_not_written_is_applied_again(src: str) -> None:
    # Vermerk gesetzt, dann Abbruch vor dem Schreiben der Regel: Der Begriff fehlt noch.
    out = _plan(src, [_prop("recP1", **{"Umgesetzt am": STAMP})])
    assert out["rule_updates"][0]["Suchbegriffe"].endswith("TEST Dachdecker")
    assert out["premarks"] == [{"id": "recP1", "Umgesetzt am": NOW_UTC}]
    assert _update(out, "recP1")["Umgesetzt am"] == NOW_UTC
    assert out["summary"]["resumed"] == 0


def test_finished_proposal_is_logged(src: str) -> None:
    prop = _prop("recP1", "TEST Maurer", **{"Umgesetzt am": STAMP})
    log = _plan(src, [prop])["log"]
    assert log["Stufe"] == "info" and "Abschluss nachgeholt: 1" in log["Meldung"]
    assert "1 von 8" in log["Meldung"]


# ---- Schalter ----


@pytest.mark.parametrize("cfg", [{}, {"suchbegriffe_automatik_aktiv": "ja"}])
def test_without_the_exact_switch_nothing_is_written(src: str, cfg: dict[str, str]) -> None:
    out = _plan(src, [_prop("recP1")], cfg=cfg)
    assert out["active"] is False
    assert out["rule_updates"] == [] and out["proposal_updates"] == []
    assert out["summary"]["applied"] == 1
    assert "Probelauf" in out["log"]["Meldung"]


def test_dry_run_logs_once_per_day_as_info(src: str) -> None:
    log = _plan(src, [_prop("recP1")], cfg={})["log"]
    assert log["Kurztext"] == "Vorschlag umsetzen · Probelauf · 2026-12-10"
    assert log["Stufe"] == "info"


# ---- ohne Änderung erledigt ----


def test_adding_a_term_the_rule_already_has_changes_nothing(src: str) -> None:
    out = _plan(src, [_prop("recP1", "test MAURER")])
    assert out["rule_updates"] == []
    upd = _update(out, "recP1")
    assert upd["Status"] == "umgesetzt" and "Umgesetzt am" not in upd
    assert "stand schon in der Regel" in upd["Notiz"]


def test_removing_a_term_the_rule_does_not_have_changes_nothing(src: str) -> None:
    out = _plan(src, [_prop("recP1", "TEST Polier", Art="streichen")])
    assert out["rule_updates"] == []
    upd = _update(out, "recP1")
    assert upd["Status"] == "umgesetzt" and "Umgesetzt am" not in upd
    assert "stand nicht in der Regel" in upd["Notiz"]


def test_note_of_the_team_is_kept_when_the_run_adds_a_line(src: str) -> None:
    prop = _prop("recP1", "TEST Maurer", Notiz="TEST Notiz vom Team")
    note = _update(_plan(src, [prop]), "recP1")["Notiz"]
    assert note.startswith("TEST Notiz vom Team\n[Automatik] ")


# ---- nicht umgesetzt: die Regel bleibt, wie sie ist ----


def _refused(out: dict[str, Any], pid: str, reason: str) -> dict[str, Any]:
    res = _result(out, pid)
    assert (res["outcome"], res["reason"]) == ("nicht_umgesetzt", reason)
    assert out["rule_updates"] == []
    upd = _update(out, pid)
    assert "Status" not in upd and "Umgesetzt am" not in upd
    assert f"[Automatik] nicht umgesetzt ({reason})" in upd["Notiz"]
    return upd


@pytest.mark.parametrize("art", ["aufnehmen", "streichen"])
def test_rule_without_own_terms_is_never_changed(src: str, art: str) -> None:
    # Leeres Feld heißt: Liste aus dem Repo gilt. Ein Eintrag würde sie ersetzen.
    out = _plan(src, [_prop("recP1", Art=art)], rules=[_rule(terms=" \n")])
    _refused(out, "recP1", "regel_ohne_eigene_liste")


def test_last_term_of_a_rule_is_never_removed(src: str) -> None:
    # Ein leeres Feld würde die Liste aus dem Repo wieder einschalten.
    prop = _prop("recP1", "TEST Maurer", Art="streichen")
    out = _plan(src, [prop], rules=[_rule(terms="TEST Maurer\ntest maurer")])
    _refused(out, "recP1", "letzter_begriff")


def test_full_rule_takes_no_further_term(src: str) -> None:
    cfg = {**ON, "suchbegriffe_max_je_regel": "2"}
    _refused(_plan(src, [_prop("recP1")], cfg=cfg), "recP1", "regel_voll")


def test_default_limit_is_fifty_terms_per_rule(src: str) -> None:
    full = _rule(terms="\n".join(f"TEST Beruf {i}" for i in range(50)))
    out = _plan(src, [_prop("recP1")], rules=[full])
    assert out["max_per_rule"] == 50
    _refused(out, "recP1", "regel_voll")


@pytest.mark.parametrize(
    ("begriff", "reason"),
    [
        ("   ", "begriff_leer"),
        ("TEST Fahrer, Nahverkehr", "begriff_mit_komma"),
        ("TEST " + "x" * 80, "begriff_zu_lang"),
    ],
)
def test_unusable_term_is_refused(src: str, begriff: str, reason: str) -> None:
    _refused(_plan(src, [_prop("recP1", begriff)]), "recP1", reason)


def test_unknown_kind_is_refused(src: str) -> None:
    _refused(_plan(src, [_prop("recP1", Art="ersetzen")]), "recP1", "art_unbekannt")


@pytest.mark.parametrize(
    ("links", "reason"),
    [
        ([], "regel_fehlt"),
        ([RULE_ID, "recTESTREGEL00002"], "regel_nicht_eindeutig"),
        (["recTESTREGEL00009"], "regel_unbekannt"),
    ],
)
def test_proposal_needs_exactly_one_known_rule(src: str, links: list[str], reason: str) -> None:
    rules = [_rule(), _rule("recTESTREGEL00002")]
    out = _plan(src, [_prop("recP1", **{"Lead-Regel": links})], rules=rules)
    _refused(out, "recP1", reason)


def test_add_and_remove_of_one_term_in_one_run_are_both_refused(src: str) -> None:
    props = [_prop("recP1", "TEST Maurer", Art="streichen"), _prop("recP2", "test maurer")]
    out = _plan(src, props)
    assert out["rule_updates"] == []
    assert {r["reason"] for r in out["results"]} == {"widerspruch"}


def test_refusal_is_noted_and_reported_only_once(src: str) -> None:
    first = _plan(src, [_prop("recP1", Art="ersetzen")])
    assert first["log"]["Stufe"] == "error"
    again = _prop("recP1", Art="ersetzen", Notiz=_update(first, "recP1")["Notiz"])
    again["Entschieden am"] = NOW_UTC
    second = _plan(src, [again])
    assert second["proposal_updates"] == [] and second["log"] is None
    assert second["summary"]["blocked"] == 1


# ---- Grenze je Monat ----


def _applied(n: int, when: str) -> list[dict[str, Any]]:
    return [{"id": f"recA{i}", "Status": "umgesetzt", "Umgesetzt am": when} for i in range(n)]


def test_month_limit_lets_accepted_proposals_wait(src: str) -> None:
    props = [_prop("recP1", "TEST Polier"), _prop("recP2", "TEST Dachdecker")]
    out = _plan(src, props, applied=_applied(7, "2026-12-03T09:00:00.000Z"))
    assert out["max_month"] == 8 and out["applied_this_month"] == 7
    assert out["rule_updates"][0]["Suchbegriffe"].endswith("TEST Polier")
    waiting = _result(out, "recP2")
    assert (waiting["outcome"], waiting["reason"]) == ("wartet", "monatsgrenze")
    upd = _update(out, "recP2")
    assert "Status" not in upd
    assert "[Automatik] wartet (monatsgrenze 2026-12)" in upd["Notiz"]


def test_changes_of_other_months_do_not_count(src: str) -> None:
    # 30.11. 23:30 UTC ist in Berlin schon Dezember, 30.11. 22:30 UTC noch November.
    applied = _applied(8, "2026-11-30T22:30:00.000Z") + _applied(1, "2026-11-30T23:30:00.000Z")
    out = _plan(src, [_prop("recP1")], applied=applied)
    assert out["applied_this_month"] == 1 and out["summary"]["applied"] == 1


def test_done_without_change_does_not_use_the_month_limit(src: str) -> None:
    cfg = {**ON, "suchbegriffe_max_aenderungen_monat": "1"}
    props = [_prop("recP1", "TEST Maurer"), _prop("recP2", "TEST Polier")]
    out = _plan(src, props, cfg=cfg)
    assert out["summary"] == {
        "applied": 1,
        "noop": 1,
        "resumed": 0,
        "blocked": 0,
        "expired": 0,
        "stamped": 0,
    }


@pytest.mark.parametrize("bad", ["0", "abc", "", "7.5", "51"])
def test_invalid_month_limit_falls_back_to_eight(src: str, bad: str) -> None:
    cfg = {**ON, "suchbegriffe_max_aenderungen_monat": bad}
    assert _plan(src, [], cfg=cfg)["max_month"] == 8


# ---- verfallen und abgelehnt ----


def test_unanswered_proposal_expires_after_its_date(src: str) -> None:
    prop = _prop("recP1", Status="vorgeschlagen", **{"Verfällt am": "2026-12-09"})
    out = _plan(src, [prop])
    assert out["proposal_updates"] == [{"id": "recP1", "Status": "verfallen"}]
    assert out["rule_updates"] == []


def test_proposal_is_still_open_on_its_last_day(src: str) -> None:
    prop = _prop("recP1", Status="vorgeschlagen", **{"Verfällt am": "2026-12-10"})
    out = _plan(src, [prop])
    assert out["proposal_updates"] == [] and out["log"] is None


def test_open_proposal_is_never_applied(src: str) -> None:
    out = _plan(src, [_prop("recP1", Status="vorgeschlagen")])
    assert out["rule_updates"] == [] and out["proposal_updates"] == []


@pytest.mark.parametrize("date", [None, "", "24.12.2026"])
def test_open_proposal_without_readable_date_does_not_expire(src: str, date: Any) -> None:
    prop = _prop("recP1", Status="vorgeschlagen", **{"Verfällt am": date})
    out = _plan(src, [prop])
    upd = _update(out, "recP1")
    assert "Status" not in upd
    assert "[Automatik] verfällt nicht (frist_fehlt)" in upd["Notiz"]
    assert out["summary"]["blocked"] == 1 and out["log"]["Stufe"] == "error"


def test_rejected_proposal_only_gets_its_decision_time(src: str) -> None:
    out = _plan(src, [_prop("recP1", Status="abgelehnt")])
    assert out["proposal_updates"] == [{"id": "recP1", "Entschieden am": NOW_UTC}]
    assert out["rule_updates"] == [] and out["log"] is None
    assert out["summary"]["stamped"] == 1


@pytest.mark.parametrize("status", ["umgesetzt", "verfallen", "", "TEST unbekannt"])
def test_other_states_are_left_alone(src: str, status: str) -> None:
    out = _plan(src, [_prop("recP1", Status=status)])
    assert out["rule_updates"] == [] and out["proposal_updates"] == []


@pytest.mark.parametrize("empty", [[], [{}]], ids=["keine Items", "ein leeres Item"])
def test_empty_search_results_give_an_empty_plan(src: str, empty: list[dict[str, Any]]) -> None:
    # n8n liefert bei alwaysOutputData ein leeres Item statt einer leeren Liste.
    out = _plan(src, empty, rules=list(empty), applied=list(empty))
    assert out["rule_updates"] == [] and out["proposal_updates"] == [] and out["log"] is None


# ---- Protokoll ----


def test_applied_changes_are_logged_as_info_with_the_count_of_the_month(src: str) -> None:
    log = _plan(src, [_prop("recP1")], applied=_applied(2, "2026-12-03T09:00:00.000Z"))["log"]
    assert log["Kurztext"] == "Vorschlag umsetzen · 2026-12-10 14:20"
    assert log["Stufe"] == "info" and log["Quelle"] == "n8n"
    assert log["Workflow"] == "StepSales – Vorschlag umsetzen"
    assert "TEST Dachdecker" in log["Meldung"] and "3 von 8" in log["Meldung"]


# ---- Aufbau des Workflows ----


def _tables() -> dict[str, dict[str, Any]]:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return {t["name"]: t for t in schema["tables"]}


def test_table_ids_match_the_airtable_schema(src: str) -> None:
    tables = _tables()
    expected = {
        "T_CONFIG": "Config",
        "T_VORSCHLAEGE": "Suchbegriff-Vorschläge",
        "T_REGELN": "Lead-Regeln",
        "T_FEHLERLOG": "Fehler-Log",
    }
    found = dict(re.findall(r"const (T_[A-Z]+) = \{[^}]*value: '([^']+)'", src))
    assert found == {const: tables[name]["id"] for const, name in expected.items()}


def test_fields_read_and_written_exist_in_the_schema(src: str) -> None:
    tables = _tables()
    names = {t: {f["name"] for f in tables[t]["fields"]} for t in tables}
    read = {
        "Find open proposals": "Suchbegriff-Vorschläge",
        "Find applied proposals": "Suchbegriff-Vorschläge",
        "Find rules": "Lead-Regeln",
        "Re-read rules": "Lead-Regeln",
    }
    for upd in _plan(src, [_prop("recP1")])["premarks"]:
        assert set(upd) - {"id"} <= names["Suchbegriff-Vorschläge"]
    for node_name, table in read.items():
        block = src[src.index(f"name: '{node_name}'") :]
        fields = re.search(r"options: \{ fields: \[([^\]]*)\]", block)
        assert fields, node_name
        wanted = set(re.findall(r"'([^']+)'", fields.group(1)))
        assert wanted and wanted <= names[table], (node_name, wanted - names[table])
    out = _plan(src, [_prop("recP1"), _prop("recP2", Art="ersetzen")])
    for upd in out["proposal_updates"]:
        assert set(upd) - {"id"} <= names["Suchbegriff-Vorschläge"]
    assert set(out["log"]) - {"Testdaten"} <= names["Fehler-Log"]


def test_states_and_kinds_are_valid_airtable_choices(src: str) -> None:
    fields = {f["name"]: f for f in _tables()["Suchbegriff-Vorschläge"]["fields"]}
    code = extract_js(src, "Plan changes")
    for status in ("vorgeschlagen", "angenommen", "abgelehnt", "verfallen", "umgesetzt"):
        assert status in fields["Status"]["choices"] and f"'{status}'" in code
    for art in ("aufnehmen", "streichen"):
        assert art in fields["Art"]["choices"] and f"'{art}'" in code


def test_workflow_writes_only_rules_proposals_and_the_error_log(src: str) -> None:
    pattern = r"operation: '(update|upsert|create|deleteRecord)'[^\n]*table: (T_[A-Z]+)"
    writes = re.findall(pattern, src)
    assert sorted(writes) == [
        ("update", "T_REGELN"),
        ("update", "T_VORSCHLAEGE"),  # Vermerk vor dem Schreiben der Regel
        ("update", "T_VORSCHLAEGE"),  # Status, Zeitpunkte, Notiz
        ("upsert", "T_FEHLERLOG"),
    ]


def test_open_proposals_are_read_with_their_mark(src: str) -> None:
    # Ohne dieses Feld sähe der Lauf den Vermerk nie und könnte nichts nachholen.
    start = src.index("const findOpen = node({")
    block = src[start : src.index("\nconst ", start + 1)]
    assert "'Umgesetzt am'" in block


def test_idle_run_stops_after_the_first_search(src: str) -> None:
    # Ohne offene Vorschläge endet der Lauf nach einem Airtable-Aufruf (Kontingent, #150).
    start = src.index("const findOpen = node({")
    block = src[start : src.index("\nconst ", start + 1)]
    assert "name: 'Find open proposals'" in block and "alwaysOutputData" not in block
