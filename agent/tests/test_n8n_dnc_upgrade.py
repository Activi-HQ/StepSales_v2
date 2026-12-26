"""#516: Ein Sperrwunsch geht in „Outcome: decide“ (Agent-Tools) nie verloren. Alle Daten fiktiv.

Befunde der Tiefenprüfung vom 2026-12-17: M2 (erstes Ergebnis gewinnt, ein späteres
dnc_requested wurde als already_logged verworfen) und M3 (Ergebnis gespeichert, Lead-Update
gescheitert, die Wiederholung trug die Sperre nicht nach).
"""

from __future__ import annotations

import importlib.util
from typing import Any

import pytest
from n8n_code import N8N_DIR, config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import CALL, LEAD, REQ


@pytest.fixture(scope="module")
def code() -> str:
    return extract_js(load_src("agent-tools.ts"), "Outcome: decide")


def _decide(
    code: str,
    outcome: str,
    call: dict[str, Any],
    lead: dict[str, Any] | None = None,
    campaign: dict[str, Any] | None = None,
    **extra: Any,
) -> dict:
    req = dict(REQ)
    req.update(
        tool="log_call_outcome",
        seq=9,
        key="call-TEST-0001:log_call_outcome:9",
        args={"outcome": outcome, "summary": "Person will nicht mehr angerufen werden"} | extra,
    )
    return first_json(
        run_node(
            code,
            nodes={
                "Validate request": [req],
                "Load config": config_rows(
                    timezone="Europe/Berlin", inbound_kampagne="recKAMPINBOUND001"
                ),
                "Get lead": [dict(LEAD) | (lead or {})],
                "Find call": [dict(CALL) | call],
                **({"Outcome: find campaign": [campaign]} if campaign is not None else {}),
            },
        )
    )


def test_dnc_after_callback_upgrades_the_outcome(code: str) -> None:
    out = _decide(
        code, "dnc_requested", {"Ergebnis": "callback_agreed", "Zusammenfassung": "Rückruf Do"}
    )
    assert out["_action"] == "store"
    assert out["Ergebnis"] == "dnc_requested"
    assert "Sperrwunsch nach Ergebnis callback_agreed" in out["Zusammenfassung"]
    assert out["Zusammenfassung"].startswith("Rückruf Do")
    lead = out["_lead"]
    assert lead["DNC"] is True and lead["Wählbar"] is False
    assert lead["Rückruf am"] is None and lead["Nächster Versuch"] is None
    assert lead["Status"] == "dnc"
    assert out["_response"]["data"]["upgraded_from"] == "callback_agreed"


def test_dnc_is_added_when_an_earlier_lead_update_failed(code: str) -> None:
    # Ergebnis dnc_requested steht am Anruf, der Lead hat aber kein DNC: Wiederholung trägt es nach.
    out = _decide(code, "dnc_requested", {"Ergebnis": "dnc_requested"}, {"DNC": False})
    assert out["_action"] == "store"
    assert out["_lead"]["DNC"] is True
    assert "Zusammenfassung" not in out
    assert out["_response"]["data"] == {
        "stored": True,
        "outcome": "dnc_requested",
        "repaired": True,
    }


def test_dnc_request_is_traced_on_the_call_even_if_the_lead_is_already_dnc(code: str) -> None:
    # Review PR #531: Ergebnis am Anruf zeigt den Sperrwunsch, auch wenn der Lead schon DNC hat.
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed"}, {"DNC": True})
    assert out["_action"] == "store" and out["Ergebnis"] == "dnc_requested"
    assert out["_response"]["data"]["upgraded_from"] == "closed"


def test_a_retry_of_any_outcome_repairs_a_missing_dnc(code: str) -> None:
    out = _decide(code, "closed", {"Ergebnis": "dnc_requested"}, {"DNC": False})
    assert out["_action"] == "store" and out["_lead"]["DNC"] is True


def test_dnc_already_set_stays_already_logged(code: str) -> None:
    out = _decide(code, "dnc_requested", {"Ergebnis": "dnc_requested"}, {"DNC": True})
    assert out["_action"] == "done"
    assert out["_response"]["data"]["already_logged"] is True
    assert "_lead" not in out


# --- Ergebnis steht am Anruf, das Lead-Update ist gescheitert: Die Wiederholung holt es nach ---

HELD = {"Reservierung": "call-TEST-0001", "Reserviert bis": "2026-11-26T09:20:00.000Z"}


@pytest.mark.parametrize("repeated", ["no_interest", "no_answer"])
def test_retry_repairs_a_failed_lead_update(code: str, repeated: str) -> None:
    """Auch der technische Rückfall beim Beenden (anderes Ergebnis) holt das gespeicherte nach."""
    out = _decide(code, repeated, {"Ergebnis": "no_interest"}, HELD, technical=True)
    assert out["_action"] == "store"
    assert out["_lead"]["Wählbar"] is False and out["_lead"]["Status"] == "closed_lost"
    assert out["_lead"]["Reserviert bis"] is None
    # Der Anruf behält Zusammenfassung und Ende der ersten Meldung
    assert out["Ergebnis"] == "no_interest"
    assert "Zusammenfassung" not in out and "Ende" not in out
    data = out["_response"]["data"]
    assert data["outcome"] == "no_interest" and data["repaired"] is True


def test_retry_repairs_a_lost_callback(code: str) -> None:
    out = _decide(
        code,
        "callback_agreed",
        {"Ergebnis": "callback_agreed"},
        HELD,
        callback_iso="2026-11-27T10:00:00+01:00",
    )
    assert out["_lead"]["Rückruf am"] == "2026-11-27T09:00:00.000Z"
    assert out["_lead"]["Wählbar"] is True


def test_retry_repairs_a_failed_lead_update_of_an_inbound_call(code: str) -> None:
    # Eingehend setzt n8n nur „Reserviert bis“; „Reservierung“ stammt vom letzten Anruf der Agentin.
    lead = {**HELD, "Reservierung": "call-ALT", "Letzter Versuch": "2026-11-20T09:00:00.000Z"}
    call = {"Ergebnis": "no_interest", "Typ": "inbound"}
    assert _decide(code, "no_interest", call, lead)["_action"] == "store"


@pytest.mark.parametrize(
    ("call", "lead"),
    [
        ({}, {"Reservierung": "call-TEST-0001", "Reserviert bis": None}),  # Lead ist fertig
        ({}, {**HELD, "Reservierung": "call-NEU"}),  # der nächste Anruf hält den Lead
        (
            {"Typ": "inbound"},
            {**HELD, "Reservierung": "call-NEU", "Letzter Versuch": "2026-11-26T09:05:00.000Z"},
        ),
        ({"Ende": "2026-11-24T09:00:00.000Z"}, HELD),  # zu alt
    ],
)
def test_retry_never_touches_a_finished_or_newly_reserved_lead(
    code: str, call: dict[str, Any], lead: dict[str, Any]
) -> None:
    out = _decide(code, "no_interest", {"Ergebnis": "no_interest", **call}, lead)
    assert out["_action"] == "done" and "_lead" not in out


def test_other_second_outcomes_still_lose(code: str) -> None:
    out = _decide(code, "no_interest", {"Ergebnis": "callback_agreed"})
    assert out["_action"] == "done"
    assert out["_response"]["data"] == {
        "stored": False,
        "already_logged": True,
        "outcome": "callback_agreed",
    }


def test_paid_customer_keeps_status_but_gets_dnc(code: str) -> None:
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed"}, {"Status": "paid"})
    assert out["_lead"]["DNC"] is True
    assert "Status" not in out["_lead"]


def test_other_lead_on_the_call_is_rejected_before_the_upgrade(code: str) -> None:
    out = _decide(
        code, "dnc_requested", {"Ergebnis": "callback_agreed", "Lead": ["recOTHERLEAD00001"]}
    )
    assert out["_action"] == "reject"


def test_dnc_note_survives_a_full_summary(code: str) -> None:
    # Review PR #531: Hinweis auf den Sperrwunsch übersteht die 2000-Zeichen-Grenze.
    out = _decide(code, "dnc_requested", {"Ergebnis": "closed", "Zusammenfassung": "x" * 2000})
    summary = out["Zusammenfassung"]
    assert len(summary) <= 2000
    assert "Sperrwunsch nach Ergebnis closed" in summary


def test_late_retry_does_not_restore_a_cleared_dnc(code: str) -> None:
    # Review PR #531: Eine späte Wiederholung setzt eine von Hand aufgehobene Sperre nicht zurück.
    out = _decide(
        code,
        "dnc_requested",
        {"Ergebnis": "dnc_requested", "Ende": "2026-01-01T10:00:00Z"},
        {"DNC": False},
    )
    assert out["_action"] == "done"
    assert out["_response"]["data"]["already_logged"] is True


def test_late_upgrade_does_not_restore_a_cleared_dnc(code: str) -> None:
    out = _decide(
        code,
        "dnc_requested",
        {"Ergebnis": "closed", "Ende": "2026-01-01T10:00:00Z"},
        {"DNC": False},
    )
    assert out["_action"] == "done"
    assert "_lead" not in out


def test_hang_up_replans_outbound_but_leaves_an_inbound_caller_alone(code: str) -> None:
    # #639: Aufgelegt nach unserem Anruf = neuer Versuch, Lead bleibt wählbar.
    ours = _decide(code, "no_answer", {}, {"Versuche": 1}, technical=True)["_lead"]
    assert ours["Nächster Versuch"] and "Wählbar" not in ours
    # Wer selbst anruft und auflegt, behält den schon vereinbarten Rückruf.
    theirs = _decide(code, "no_answer", {"Typ": "inbound"}, {"Versuche": 12}, technical=True)
    assert theirs["Ergebnis"] == "no_answer"
    assert theirs["_lead"] == {"id": LEAD["id"], "Reserviert bis": None}


@pytest.mark.parametrize("outcome", ["no_answer", "voicemail"])
def test_hang_up_keeps_an_appointment_booked_in_the_same_call(code: str, outcome: str) -> None:
    # #640: schedule_second_call lief in die Zeitüberschreitung, n8n hat den Termin gespeichert.
    booked = {
        "Status": "second_call_scheduled",
        "Nächster Schritt": "second_appointment_booked",
        "Nächster Versuch": "2026-11-27T10:00:00+01:00",
        "Wählbar": True,
        "Versuche": 0,
    }
    lead = _decide(code, outcome, {}, booked, technical=True)["_lead"]
    assert lead == {"id": LEAD["id"], "Reserviert bis": None}
    # Der Zweittermin selbst (Dispatcher zählt den Versuch) wird bei Nichterreichen neu geplant.
    missed = _decide(code, outcome, {}, booked | {"Versuche": 1}, technical=True)["_lead"]
    assert missed["Nächster Versuch"] and missed["Slot"] is not None


@pytest.mark.parametrize("call", [{}, {"Typ": "inbound"}])
@pytest.mark.parametrize("status", ["verbally_closed", "payment_pending"])
def test_hang_up_after_an_invoice_is_no_new_cold_call(
    code: str, status: str, call: dict[str, Any]
) -> None:
    # #640: send_payment_link blieb unklar, die Rechnung ist raus. Wie „closed“: nicht wählen.
    sold = {"Status": status, "Wählbar": True, "Versuche": 1}
    lead = _decide(code, "no_answer", call, sold, technical=True)["_lead"]
    assert lead["Wählbar"] is False and "Nächster Versuch" not in lead
    assert "Rechnung" in lead["Fehlernotiz"] and "Status" not in lead
    # Ein vereinbarter Rückruf an einen Käufer wird weiter nachgeholt.
    agreed = sold | {"Nächster Schritt": "callback_agreed"}
    again = _decide(code, "no_answer", call, agreed, technical=True)["_lead"]
    assert "Wählbar" not in again and ("Nächster Versuch" in again) is not bool(call)


INBOUND = {"Typ": "inbound"}


def test_inbound_callback_is_released_for_the_dispatcher(code: str) -> None:
    # #639: neuer Anrufer ohne Kampagne und Freigabe, der einen Rückruf vereinbart
    out = _decide(code, "callback_agreed", INBOUND, {"Status": "reached", "Wählbar": False})
    lead = out["_lead"]
    assert lead["Wählbar"] is True and lead["Rückruf am"]
    assert lead["Kampagne"] == ["recKAMPINBOUND001"]
    assert lead["Eligibility Status"] == "eligible"
    assert lead["Eligibility Gründe"] == "inbound_requested"
    assert "Rechtsgrundlage" not in lead  # eine eingetragene bleibt stehen
    # eigene Kampagne bleibt; ein früheres Nein öffnet der Anrufer selbst wieder
    back = {"Status": "closed_lost", "Kampagne": ["recKAMPALT0000001"]}
    lead = _decide(code, "callback_agreed", INBOUND, back)["_lead"]
    assert "Kampagne" not in lead and lead["Status"] == "reached"
    # alter Zweittermin: den Status überspringt der Dispatcher, der Rückruf braucht reached
    moved = _decide(code, "callback_agreed", INBOUND, {"Status": "second_call_scheduled"})["_lead"]
    assert moved["Status"] == "reached"


@pytest.mark.parametrize(
    ("campaign", "moved"),
    [
        ({"id": "recKAMPALT0000001", "Status": "Beendet"}, True),
        ({"id": "recKAMPALT0000001", "Status": "Aktiv", "Ende": "2020-01-31"}, True),
        ({"id": "recKAMPALT0000001", "Status": "Aktiv", "Ende": "2099-01-31"}, False),
        ({"id": "recKAMPALT0000001", "Status": "Pausiert"}, False),  # Pause ist gewollt
        ({"error": "Airtable nicht erreichbar"}, False),  # hält das Ergebnis nicht auf
    ],
)
def test_callback_leaves_an_ended_campaign(
    code: str, campaign: dict[str, Any], moved: bool
) -> None:
    lead = {"Kampagne": ["recKAMPALT0000001"]}
    out = _decide(code, "callback_agreed", INBOUND, lead, campaign)["_lead"]
    assert out["Eligibility Status"] == "eligible"
    assert out.get("Kampagne") == (["recKAMPINBOUND001"] if moved else None)


@pytest.mark.parametrize(
    ("ende", "moved"),
    [("2026-11-27", True), ("2026-11-30", False)],  # der letzte Tag zählt ganz
)
def test_campaign_must_last_until_the_agreed_call(code: str, ende: str, moved: bool) -> None:
    # heute ist der 2026-11-26, vereinbart ist der 2026-11-30
    lead = {"Kampagne": ["recKAMPALT0000001"], "Wählbar": True}
    campaign = {"id": "recKAMPALT0000001", "Status": "Aktiv", "Ende": ende}
    expected = ["recKAMPINBOUND001"] if moved else None
    when = "2026-11-30T10:00:00+01:00"
    out = _decide(code, "callback_agreed", INBOUND, lead, campaign, callback_iso=when)
    assert out["_lead"].get("Kampagne") == expected
    # Zweittermin: schedule_second_call hat die Zeit schon am Lead gespeichert
    booked = lead | {"Nächster Versuch": when}
    out = _decide(code, "second_appointment_booked", INBOUND, booked, campaign)
    assert out["_lead"].get("Kampagne") == expected


def test_past_attempt_on_the_lead_does_not_keep_an_ended_campaign(code: str) -> None:
    lead = {"Kampagne": ["recKAMPALT0000001"], "Wählbar": True}
    lead["Nächster Versuch"] = "2026-11-10T09:00:00.000Z"
    campaign = {"id": "recKAMPALT0000001", "Status": "Aktiv", "Ende": "2026-11-25"}
    out = _decide(code, "second_appointment_booked", INBOUND, lead, campaign)["_lead"]
    assert out["Kampagne"] == ["recKAMPINBOUND001"]


def test_inbound_appointment_is_released_only_when_the_agent_calls(code: str) -> None:
    booked = {"Status": "closed_lost", "Wählbar": True}
    lead = _decide(code, "second_appointment_booked", INBOUND, booked)["_lead"]
    assert lead["Status"] == "second_call_scheduled" and lead["Eligibility Status"] == "eligible"
    human = _decide(code, "second_appointment_booked", INBOUND, {"Wählbar": False})["_lead"]
    assert "Eligibility Status" not in human


@pytest.mark.parametrize(
    "lead",
    [
        {"DNC": True},
        {"Eligibility Gründe": "data_too_old\ndnc"},
        {"Prüfung Entscheidung": "abgelehnt"},
        {"Status": "paid"},
        {"Telefon": ""},
        # ausgeschlossene Firma (Entscheidung Denis, 2026-12-22, 18:38 Uhr): gespeicherter Grund,
        # Name nach Muster, Name aus der Sperrliste
        {"Eligibility Gründe": "data_too_old\nexcluded_zu_viele_anzeigen"},
        {"Eligibility Gründe": "size_out_of_range"},
        {"Firma": "TEST Zeitarbeit Muster GmbH"},
        {"Firma": "Randstad TEST"},
        {"Offene Rollen": "Bürokraft (m/w/d)\nSteuerfachangestellte (m/w/d)"},
    ],
)
def test_inbound_callback_needs_a_human(code: str, lead: dict[str, Any]) -> None:
    out = _decide(code, "callback_agreed", INBOUND, lead)["_lead"]
    assert out["Wählbar"] is False and "Eligibility Status" not in out
    assert "nicht automatisch gewählt" in out["Fehlernotiz"]


@pytest.mark.parametrize("outcome", ["callback_agreed", "second_appointment_booked"])
def test_wish_for_a_human_beats_the_inbound_release(code: str, outcome: str) -> None:
    # #637 vor #639: Der Kollege ruft an, nicht die Agentin
    lead = _decide(code, outcome, INBOUND, {"Wählbar": True}, human_requested=True)["_lead"]
    assert lead["Wählbar"] is False and lead["Nächster Versuch"] is None
    assert "Person möchte einen Menschen sprechen" in lead["Fehlernotiz"]


def test_outbound_callback_keeps_campaign_and_eligibility(code: str) -> None:
    out = _decide(code, "callback_agreed", {"Typ": "erstgespraech"})["_lead"]
    assert out["Wählbar"] is True and "Eligibility Status" not in out and "Kampagne" not in out


def test_company_filter_is_the_one_from_lead_core() -> None:
    path = N8N_DIR / "scripts" / "gen_lead_quellen.py"
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", path)
    assert spec and spec.loader
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    src = load_src("agent-tools.ts").replace("\r\n", "\n")
    assert gen.agent_tools(src) == src, "agent-tools.ts veraltet – gen_lead_quellen.py ausführen"
