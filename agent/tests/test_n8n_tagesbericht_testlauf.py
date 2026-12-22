"""#224: Der Tagesbericht meldet Kampagnen, die ohne Testlauf aktiv sind. Alle Daten sind fiktiv.

Testlauf heißt hier: ein Anruf mit ``Testdaten``, derselben Kampagne, demselben Einsatz und
derselben Version des Leitfadens, der ein Gespräch war. Ob der Lauf bestanden ist, steht nicht in
Airtable; das bewertet der Coach am Transkript (ADR-0022).
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from kampagne_fixture import CAMPAIGN_REC, GUIDE_ROW, SEL_CAMPAIGN, text_id
from n8n_code import extract_js, first_json, load_src, run_node
from test_n8n_tagesbericht import (
    K1,
    K2,
    PRODUKT,
    REPORT_WF,
    _camp_report,
    action,
    camp,
    guide,
    lead,
)

UNTESTED = "Aktiv ohne Testlauf"
VERSION = GUIDE_ROW["Version"]
TEXT = text_id("k", PRODUKT, "")


def _keys(out: dict[str, Any], title: str = UNTESTED) -> list[str]:
    """Schlüssel im Fehler-Log zu einem der vier Hinweise „… ohne Testlauf“."""
    return [e["Kurztext"] for e in out["log_entries"] if e["Kurztext"].startswith(title + " · ")]


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("tagesbericht.ts")


def tcall(**changes: Any) -> dict[str, Any]:
    """Fiktiver Testanruf, wie ihn „Build dispatch“ im Dispatcher schreibt."""
    return {
        "id": "recCALLTEST000001",
        "Kampagne": [K1],
        "Strategie": "TEST_K1/standard",
        "Prompt-Version": f"{VERSION}+{TEXT}",
        "Ergebnis": "callback_agreed",
        "Testdaten": True,
        **changes,
    }


def test_active_campaign_without_test_call_is_reported(src: str) -> None:
    out = _camp_report(src, Find_test_calls=[])
    line = (
        "🟡 Aktiv ohne Testlauf: TEST Kampagne Eins läuft für echte Leads, aber zum Leitfaden"
        f" standard {VERSION} (Einsatz und Version) gibt es keinen Testanruf mit Gespräch."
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
    assert _keys(one) == [f"{UNTESTED} · TEST_K1 · indeed 2026-12-10.2"]
    assert "zum Leitfaden indeed 2026-12-10.2 (" in one["text"]
    assert f"zum Leitfaden standard {VERSION} (" not in one["text"]
    both = _camp_report(src, guides=guides, Find_test_calls=[])
    assert _keys(both) == [
        f"{UNTESTED} · TEST_K1 · indeed 2026-12-10.2",
        f"{UNTESTED} · TEST_K1 · standard {VERSION}",
    ]


def test_every_untested_guide_gets_its_own_untruncated_log_key(src: str) -> None:
    """Sieben Leitfäden mit langen Versionen: sieben Schlüssel, keiner gekürzt, keiner doppelt.

    Ein Schlüssel für die ganze Liste müsste gekürzt werden; zwei verschiedene Listen hätten dann
    denselben Schlüssel, und der zweite Hinweis käme nie ins Fehler-Log.
    """
    uses = ["standard", "indeed", "stepstone", "jobboerse", "regional", "karriereseite"]
    uses.append("mehrere_quellen")
    long = "2026-12-10." + "9" * 29  # 40 Zeichen, die Grenze des Dispatchers
    guides = [guide(id=f"recLEITTEST{i:06d}", Einsatz=e, Version=long) for i, e in enumerate(uses)]
    out = _camp_report(src, guides=guides, Find_test_calls=[])
    assert sorted(_keys(out)) == sorted(f"{UNTESTED} · TEST_K1 · {e} {long}" for e in uses)
    # Schon gemeldet ist nur der Leitfaden mit genau diesem Schlüssel, kein anderer.
    known = [{"id": "recLOG1", "Kurztext": f"{UNTESTED} · TEST_K1 · indeed {long}"}]
    again = _camp_report(src, guides=guides, Find_test_calls=[], Find_errors=known)
    assert len(_keys(again)) == 6 and known[0]["Kurztext"] not in _keys(again)


def test_superseded_guide_version_needs_no_test_call(src: str) -> None:
    """Bei gleichem Einsatz gewinnt die höchste Version; nur sie geht an echte Leads."""
    guides = [guide(), guide(id="recLEITTESTNEU001", Version="2026-12-11.1")]
    old_only = _camp_report(src, guides=guides, Find_test_calls=[tcall()])
    assert _keys(old_only) == [f"{UNTESTED} · TEST_K1 · standard 2026-12-11.1"]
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
    assert UNTESTED in out["text"] and _keys(out) == []
    newer = _camp_report(
        src, guides=[guide(Version="2026-12-11.1")], Find_test_calls=[], Find_errors=known
    )
    assert _keys(newer) == [f"{UNTESTED} · TEST_K1 · standard 2026-12-11.1"]


def test_hint_names_no_content_of_the_guide(src: str) -> None:
    secret = guide(Einstieg="TEST GEHEIM-E.", Positionierung="TEST GEHEIM-POS.")
    out = _camp_report(src, guides=[secret], Find_test_calls=[])
    assert UNTESTED in out["text"]
    assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)


def _dispatched_call(guide_fields: dict[str, Any]) -> dict[str, Any]:
    """Die Zeile für ``Anrufe``, die „Build dispatch“ im Dispatcher für einen Test-Lead schreibt."""
    sel = {
        "lead_id": "recLEAD0000000001",
        "phone": "+4930100000001",
        "room": "call-LEAD0000000001-x",
        "agent": "stepsales-gptlive",
        "call_type": "erstgespraech",
        "campaign_record_id": CAMPAIGN_REC,
        "campaign": {
            **SEL_CAMPAIGN["campaign"],
            "leitfaden": {**SEL_CAMPAIGN["campaign"]["leitfaden"], **guide_fields},
        },
    }
    nodes = {
        "Select calls": [sel],
        "Find first calls": [],
        "Find postings": [],
        "Confirm reservation": [{"id": sel["lead_id"], "Firma": "TEST GmbH", "Testdaten": True}],
    }
    row = first_json(run_node(extract_js(load_src("dispatcher.ts"), "Build dispatch"), nodes=nodes))
    # Felder des Lese-Nodes „Find test calls“; das Ergebnis schreibt später „Agent-Tools“.
    fields = ("Kampagne", "Strategie", "Prompt-Version", "Testdaten")
    return {"id": "recCALLTEST000002", "Ergebnis": "callback_agreed", **{k: row[k] for k in fields}}


@pytest.mark.parametrize(
    ("use", "version"), [("standard", VERSION), ("indeed", "2026-12-10.2"), ("regional", "7")]
)
def test_report_accepts_the_call_the_dispatcher_writes(src: str, use: str, version: str) -> None:
    """Kette statt Wortlaut: Die Zeile aus „Build dispatch“ geht in den Bericht und löscht den
    Hinweis für genau diesen Leitfaden. Liest der Bericht ein Feld anders, als der Dispatcher es
    schreibt, bleibt der Hinweis stehen, und dieser Test wird rot."""
    campaign = camp(id=CAMPAIGN_REC)
    guides = [guide(CAMPAIGN_REC, Einsatz=use, Version=version)]
    leads = [lead(1, CAMPAIGN_REC)]
    call = _dispatched_call({"einsatz": use, "version": version})
    assert call["Testdaten"] is True and call["Kampagne"] == [CAMPAIGN_REC]
    kw: dict[str, Any] = {"guides": guides, "leads": leads}
    assert UNTESTED in _camp_report(src, [campaign], Find_test_calls=[], **kw)["text"]
    assert UNTESTED not in _camp_report(src, [campaign], Find_test_calls=[call], **kw)["text"]
    other = _dispatched_call({"einsatz": use, "version": version + "x"})
    assert UNTESTED in _camp_report(src, [campaign], Find_test_calls=[other], **kw)["text"]


# --- Texte der Kampagne: eigene Version, aus dem Wortlaut gerechnet (#224, Entscheidung 2026-12-22)

CAMPAIGN_TEXT = "Kampagnentext ohne Testlauf"
ACTION_TEXT = "Aktionstext ohne Testlauf"
CALLBACK_TEXT = "Rückruf-Text ohne Testlauf"
INFO = "TEST Hinweis GEHEIM-A."


def _with(*texts: str, **changes: Any) -> dict[str, Any]:
    return tcall(**{"Prompt-Version": "+".join([VERSION, ".".join(texts)]), **changes})


def _callback(*texts: str, **changes: Any) -> dict[str, Any]:
    """Rückruf, wie „Inbound“ ihn schreibt: ohne Kampagne, sie steht in ``Strategie``."""
    return _with(*texts, **{"Typ": "inbound", "Kampagne": [], **changes})


def test_changed_campaign_text_is_reported_without_anyone_raising_a_version(src: str) -> None:
    assert _camp_report(src, Find_test_calls=[tcall()])["log_entries"] == []
    out = _camp_report(src, [camp(Produkt=PRODUKT + " Neu.")], Find_test_calls=[tcall()])
    new = text_id("k", PRODUKT + " Neu.", "")
    assert [e["Kurztext"] for e in out["log_entries"]] == [f"{CAMPAIGN_TEXT} · TEST_K1 · {new}"]
    assert out["log_entries"][0]["Stufe"] == "warn"
    assert f"🟡 {CAMPAIGN_TEXT}: TEST Kampagne Eins läuft" in out["text"]
    assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)


@pytest.mark.parametrize(
    "call",
    [
        tcall(**{"Prompt-Version": VERSION}),  # Anruf aus der Zeit vor der Textversion
        tcall(Ergebnis="no_answer"),
        tcall(Testdaten=False),
        tcall(Kampagne=[K2]),
        _callback(TEXT),  # ein Rückruf prüft nur die Rückruf-Texte
    ],
)
def test_only_an_outbound_test_conversation_covers_the_campaign_text(
    src: str, call: dict[str, Any]
) -> None:
    assert len(_keys(_camp_report(src, Find_test_calls=[call]), CAMPAIGN_TEXT)) == 1


def test_action_hint_needs_a_test_call_only_while_the_action_is_used(src: str) -> None:
    text = {"Info für die Agentin": INFO, "Gültig bis": "2027-03-31"}
    hint = text_id("a", INFO)

    def keys(*calls: dict[str, Any], **changes: Any) -> list[str]:
        out = _camp_report(src, actions=[action(**{**text, **changes})], Find_test_calls=[*calls])
        assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)
        return _keys(out, ACTION_TEXT)

    assert keys(tcall()) == [f"{ACTION_TEXT} · TEST_K1 · {hint}"]
    assert keys(tcall(), **{"Gilt für": "portal", "Portal": "indeed"}) != []
    assert keys(_with(TEXT, hint)) == []
    assert keys(tcall(), **{"Gültig von": "2026-12-11"}) == []
    assert keys(tcall(), **{"Gilt für": "kanal"}) == []  # kommt nie zur Agentin


def test_unreadable_actions_give_no_action_text_hint(src: str) -> None:
    out = _camp_report(src, Find_actions=[{"error": "TEST"}], Find_test_calls=[tcall()])
    assert out["log_entries"] == []


def test_callback_test_is_required_only_for_own_inbound_texts(src: str) -> None:
    """Entscheidung Denis, 2026-12-22: Rückruf-Test nur, wenn die Kampagne eigene Texte hat."""
    assert _keys(_camp_report(src, Find_test_calls=[tcall()]), CALLBACK_TEXT) == []
    own = camp(**{"Inbound-Bezug": "TEST GEHEIM-B.", "Inbound-Hinweise": "A\n\nB"})
    i = text_id("i", "TEST GEHEIM-B.", "A", "B")

    def keys(*calls: dict[str, Any]) -> list[str]:
        out = _camp_report(src, [own], Find_test_calls=[tcall(), *calls])
        assert "GEHEIM" not in json.dumps(out, ensure_ascii=False)
        return _keys(out, CALLBACK_TEXT)

    missing = [f"{CALLBACK_TEXT} · TEST_K1 · {i}"]
    assert keys() == missing
    assert keys(_callback(TEXT, i)) == []
    assert keys(_callback(TEXT, "i00000000")) == missing
    assert keys(_callback(TEXT, i, Strategie="TEST_K2/standard")) == missing
    assert keys(_callback(TEXT, i, Ergebnis=None)) == missing


def test_callback_does_not_count_as_test_of_the_guide(src: str) -> None:
    assert _keys(_camp_report(src, Find_test_calls=[_callback(TEXT)])) != []


def test_unreadable_test_calls_give_no_text_hint(src: str) -> None:
    out = _camp_report(src, Find_test_calls=[{"error": "TEST Lesefehler"}])
    assert "ohne Testlauf" not in out["text"]
