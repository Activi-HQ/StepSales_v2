"""#224: Der Tagesbericht meldet Kampagnen, die ohne Testlauf aktiv sind. Alle Daten sind fiktiv.

Testlauf heißt hier: ein Anruf mit ``Testdaten``, derselben Kampagne, demselben Einsatz und
derselben Version des Leitfadens, der ein Gespräch war. Ob der Lauf bestanden ist, steht nicht in
Airtable; das bewertet der Coach am Transkript (ADR-0022).
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from kampagne_fixture import GUIDE_ROW
from n8n_code import extract_js, load_src
from test_n8n_tagesbericht import K1, K2, REPORT_WF, _camp_report, _keys, camp, guide

UNTESTED = "Aktiv ohne Testlauf"
VERSION = GUIDE_ROW["Version"]


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("tagesbericht.ts")


def tcall(**changes: Any) -> dict[str, Any]:
    """Fiktiver Testanruf, wie ihn „Build dispatch“ im Dispatcher schreibt."""
    return {
        "id": "recCALLTEST000001",
        "Kampagne": [K1],
        "Strategie": "TEST_K1/standard",
        "Prompt-Version": VERSION,
        "Ergebnis": "callback_agreed",
        "Testdaten": True,
        **changes,
    }


def test_active_campaign_without_test_call_is_reported(src: str) -> None:
    out = _camp_report(src, Find_test_calls=[])
    line = (
        "🟡 Aktiv ohne Testlauf: TEST Kampagne Eins läuft für echte Leads, aber es gibt keinen"
        f" Testanruf mit Gespräch für: standard {VERSION} (Einsatz und Version des Leitfadens)."
    )
    assert line in out["text"]
    assert _keys(out) == [f"{UNTESTED} · TEST_K1 · standard {VERSION}"]
    assert out["log_entries"][0]["Stufe"] == "warn"


def test_test_call_with_conversation_for_this_guide_clears_the_hint(src: str) -> None:
    out = _camp_report(src, Find_test_calls=[tcall()])
    assert UNTESTED not in out["text"] and out["log_entries"] == []


@pytest.mark.parametrize(
    "changes",
    [
        {"Ergebnis": "no_answer"},  # kein Gespräch
        {"Ergebnis": None},
        {"Testdaten": False},  # ein Anruf an einen echten Lead ist kein Testlauf
        {"Prompt-Version": "2026-12-01.1"},  # andere Fassung des Leitfadens
        {"Strategie": "TEST_K1/indeed"},  # anderer Einsatz
        {"Kampagne": [K2]},  # andere Kampagne
        {"Kampagne": []},
    ],
)
def test_only_a_test_conversation_with_the_same_guide_counts(
    src: str, changes: dict[str, Any]
) -> None:
    out = _camp_report(src, Find_test_calls=[tcall(**changes)])
    assert UNTESTED in out["text"]


def test_each_guide_real_leads_would_get_needs_its_own_test_call(src: str) -> None:
    guides = [guide(), guide(id="recLEITTESTINDEED", Einsatz="indeed", Version="2026-12-10.2")]
    one = _camp_report(src, guides=guides, Find_test_calls=[tcall()])
    assert "für: indeed 2026-12-10.2 (" in one["text"]
    both = _camp_report(src, guides=guides, Find_test_calls=[])
    assert f"für: indeed 2026-12-10.2, standard {VERSION} (" in both["text"]
    assert _keys(both) == [f"{UNTESTED} · TEST_K1 · indeed 2026-12-10.2, standard {VERSION}"]


def test_superseded_guide_version_needs_no_test_call(src: str) -> None:
    """Bei gleichem Einsatz gewinnt die höchste Version; nur sie geht an echte Leads."""
    guides = [guide(), guide(id="recLEITTESTNEU001", Version="2026-12-11.1")]
    old_only = _camp_report(src, guides=guides, Find_test_calls=[tcall()])
    assert "für: standard 2026-12-11.1 (" in old_only["text"]
    newest = tcall(**{"Prompt-Version": "2026-12-11.1"})
    assert UNTESTED not in _camp_report(src, guides=guides, Find_test_calls=[newest])["text"]


def test_guide_in_test_status_is_not_required(src: str) -> None:
    """Ein Leitfaden im Status Test geht nicht an echte Leads und wird hier nicht verlangt."""
    guides = [guide(), guide(id="recLEITTESTNEU001", Version="2026-12-11.1", Status="Test")]
    out = _camp_report(src, guides=guides, Find_test_calls=[tcall()])
    assert UNTESTED not in out["text"]


@pytest.mark.parametrize(
    "campaign",
    [
        {"Status": "Test"},
        {"Status": "Entwurf"},
        {"Status": "Pausiert"},
        {"Status": "Beendet"},
        {"Start": "2026-12-11"},
        {"Rechtsgrundlage": None},
        {"Produkt": None},  # ungültig: Ursache zuerst, kein Folgehinweis
    ],
)
def test_only_campaigns_running_for_real_leads_are_checked(
    src: str, campaign: dict[str, Any]
) -> None:
    out = _camp_report(src, [camp(**campaign)], Find_test_calls=[])
    assert UNTESTED not in out["text"]
    assert not [k for k in _keys(out) if k.startswith(UNTESTED)]


def test_unreadable_or_missing_test_calls_give_no_hint(src: str) -> None:
    """Lesefehler oder eine Fassung in n8n ohne den Node: kein Hinweis statt eines falschen."""
    failed = _camp_report(src, Find_test_calls=[{"error": "TEST Lesefehler"}])
    assert UNTESTED not in failed["text"] and failed["log_entries"] == []
    missing = _camp_report(src)
    assert UNTESTED not in missing["text"] and missing["log_entries"] == []
    no_guides = _camp_report(src, Find_guides=[{"error": "TEST Lesefehler"}], Find_test_calls=[])
    assert UNTESTED not in no_guides["text"]


def test_hint_is_written_once_per_guide_version(src: str) -> None:
    key = f"{UNTESTED} · TEST_K1 · standard {VERSION}"
    known = [{"id": "recLOG1", "Kurztext": key, "Workflow": REPORT_WF, "Erledigt": True}]
    out = _camp_report(src, Find_test_calls=[], Find_errors=known)
    assert UNTESTED in out["text"] and out["log_entries"] == []
    newer = _camp_report(
        src, guides=[guide(Version="2026-12-11.1")], Find_test_calls=[], Find_errors=known
    )
    assert _keys(newer) == [f"{UNTESTED} · TEST_K1 · standard 2026-12-11.1"]


def test_hint_names_no_content_of_the_guide(src: str) -> None:
    secret = guide(Einstieg="TEST GEHEIM-E.", Positionierung="TEST GEHEIM-POS.")
    out = _camp_report(src, guides=[secret], Find_test_calls=[])
    assert UNTESTED in out["text"]
    assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)


def test_rule_reads_what_the_dispatcher_writes_to_the_call() -> None:
    """Der Hinweis liest Strategie und Prompt-Version so, wie „Build dispatch“ sie schreibt."""
    build = extract_js(load_src("dispatcher.ts"), "Build dispatch")
    assert "'Strategie': sel.campaign.id + '/' + sel.campaign.leitfaden.einsatz," in build
    assert "'Prompt-Version': sel.campaign.leitfaden.version," in build
    assert "'Kampagne': [sel.campaign_record_id]," in build
