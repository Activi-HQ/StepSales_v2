"""Mail-Vorlagen nennen Marke und Firma einheitlich (#66, ADR-0017).

Ab „#231“: „Mail senden“ wählt die Vorlage der Kampagne des Leads, sonst die allgemeine, und
füllt die Platzhalter der Aktion aus dem Angebot. Alle Vorlagen und Daten in diesen Tests sind
fiktiv („TEST …“) und keine freigegebenen Texte.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

DOC = Path(__file__).resolve().parents[2] / "airtable" / "mail-vorlagen.md"
BRAND = "StepSales, eine Marke der Step2Job GmbH"
IDS = {
    "offer_v1",
    "recap_v1",
    "material_v1",
    "fu1_v1",
    "fu2_v1",
    "fu3_v1",
    "payment_link_v1",
    "payment_confirmation_v1",
    "post_sale_request_v1",
    "appointment_confirmation_v1",
}


def _templates() -> dict[str, str]:
    text = DOC.read_text(encoding="utf-8")
    found = re.findall(
        r"## `(\w+)` \(\w+\)\n\n\*\*Betreff:\*\* [^\n]*\n\n```text\n(.*?)\n```", text, re.S
    )
    return dict(found)


def test_all_templates_documented() -> None:
    assert set(_templates()) == IDS


def test_every_template_names_brand_and_signature() -> None:
    for vid, body in _templates().items():
        assert body.endswith(f"{{{{absender_name}}}}\n{BRAND}\n\n{{{{signatur}}}}"), vid


def test_offer_and_payment_name_contract_partner() -> None:
    t = _templates()
    assert "Vertragspartner und Rechnungssteller ist die Step2Job GmbH" in t["offer_v1"]
    assert "Rechnungssteller ist die Step2Job GmbH" in t["payment_link_v1"]


def test_payment_link_names_only_offered_payment_methods() -> None:
    """Karte und Überweisung; SEPA-Lastschrift bleibt aus (#138, Owner 2026-12-05)."""
    body = _templates()["payment_link_v1"]
    assert "per Karte oder Überweisung" in body
    assert "SEPA" not in body
    assert "{{link}}" in body


# --- #231: Vorlage je Kampagne -----------------------------------------------------------------

CAMP_A = "recKAMPTEST00001"
CAMP_B = "recKAMPTEST00002"
OFFER_REC = "recOFFERTEST0001"
AKT_REC = "recAKTTEST000001"
ACTION_KEYS = ("aktion_name", "aktion_prozent", "aktion_gueltig_bis")

LEAD: dict[str, Any] = {
    "id": "recTESTLEAD000001",
    "Firma": "TEST Musterbau GmbH",
    "Ansprechpartner": "Anna Test",
    "Telefon": "+4930123456789",
    "Testdaten": True,
    "DNC": False,
}
GENERAL = {
    "id": "recTPLTEST000001",
    "Vorlagen-ID": "test_allgemein",
    "Betreff": "TEST allgemein für {{firma}}",
    "Text": "TEST allgemein\n{{signatur}}",
    "Aktiv": True,
}
FOR_A = {
    "id": "recTPLTEST000002",
    "Vorlagen-ID": "test_kampagne_a",
    "Betreff": "TEST Kampagne A für {{firma}}",
    "Text": "TEST Kampagne A\n{{signatur}}",
    "Aktiv": True,
    "Kampagne": [CAMP_A],
}
FOR_B = {**FOR_A, "id": "recTPLTEST000003", "Vorlagen-ID": "test_kampagne_b", "Kampagne": [CAMP_B]}
WITH_ACTION = {
    "id": "recTPLTEST000004",
    "Vorlagen-ID": "test_aktion",
    "Betreff": "TEST {{aktion_name}}",
    "Text": "TEST {{aktion_prozent}} bis {{aktion_gueltig_bis}}\n{{signatur}}",
    "Aktiv": True,
}
OFFER = {
    "id": OFFER_REC,
    "Angebot-ID": "call-TEST-0001:create_offer:2",
    "Lead": [LEAD["id"]],
    "Rabatt": 0.08,
    "Aktion": [AKT_REC],
}
ACTION = {
    "id": AKT_REC,
    "Aktion": "TEST Winteraktion",
    "Aktiv": True,
    "Gültig bis": "2026-12-12",
}
OVER_HINT = " (Aktion des Angebots ist vorbei oder abgeschaltet)"


@pytest.fixture(scope="module")
def mail_src() -> str:
    return load_src("mail-senden.ts")


def _render(
    mail_src: str,
    templates: list[dict[str, Any]],
    *,
    lead: dict[str, Any] | None = None,
    offer: dict[str, Any] | None = None,
    action: dict[str, Any] | None = None,
    angebot_id: str = "",
    zweck: str = "offer",
    extra_vars: dict[str, Any] | None = None,
    without_new_nodes: bool = False,
    now: str = "2026-11-26T10:00:00+01:00",
    config: dict[str, str] | None = None,
) -> dict[str, Any]:
    nodes: dict[str, list[dict[str, Any]]] = {
        "Start": [
            {
                "zweck": zweck,
                "lead_id": LEAD["id"],
                "empfaenger": "anna@example.invalid",
                "fu_id": "call-TEST-0001:send_followup:3",
                "angebot_id": angebot_id,
                "vars": extra_vars or {},
            }
        ],
        "Load config": config_rows(
            test_mode="true",
            mail_dienst="gmail",
            mail_signatur="TEST Signatur",
            absender_adresse="noreply@example.invalid",
            absender_name="TEST Absender",
            **(config or {}),
        ),
        "Find template": templates,
        "Find existing follow-up": [],
        "Get lead": [{**LEAD, **(lead or {})}],
    }
    if not without_new_nodes:
        nodes["Find offer"] = [offer] if offer else []
        nodes["Find action"] = [action] if action else []
    return first_json(run_node(extract_js(mail_src, "Render mail"), nodes=nodes, now=now))


def test_lead_without_campaign_template_gets_general_template(mail_src: str) -> None:
    """Akzeptanzkriterium #231."""
    out = _render(mail_src, [FOR_B, GENERAL], lead={"Kampagne": [CAMP_A]})
    assert out["_action"] == "send"
    assert out["Vorlage"] == [GENERAL["id"]]
    assert out["_subject"] == "TEST allgemein für TEST Musterbau GmbH"


@pytest.mark.parametrize("order", [(GENERAL, FOR_A), (FOR_A, GENERAL), (FOR_B, GENERAL, FOR_A)])
def test_campaign_template_wins_over_general(mail_src: str, order: tuple[dict, ...]) -> None:
    out = _render(mail_src, list(order), lead={"Kampagne": [CAMP_A]})
    assert out["_action"] == "send"
    assert out["Vorlage"] == [FOR_A["id"]]
    assert out["_body"].startswith("TEST Kampagne A")


def test_lead_without_campaign_gets_general_template(mail_src: str) -> None:
    out = _render(mail_src, [FOR_A, GENERAL])
    assert out["Vorlage"] == [GENERAL["id"]]


def test_template_of_other_campaign_is_never_used(mail_src: str) -> None:
    for lead in ({"Kampagne": [CAMP_A]}, {}):
        out = _render(mail_src, [FOR_B], lead=lead)
        assert out["_action"] == "block"
        assert out["_response"]["error"]["code"] == "template_missing"
        assert "Vorlage" not in out


def test_without_field_in_airtable_everything_is_general(mail_src: str) -> None:
    """Solange „Mail-Vorlagen.Kampagne“ fehlt, liefert Airtable den Schlüssel nie: wie vor #231."""
    second = {**GENERAL, "id": "recTPLTEST000009"}
    for lead in ({"Kampagne": [CAMP_A]}, {}):
        out = _render(mail_src, [GENERAL, second], lead=lead, without_new_nodes=True)
        assert out["_action"] == "send"
        assert out["Vorlage"] == [GENERAL["id"]]


def test_template_lookup_works_without_the_new_field(mail_src: str) -> None:
    """Die Formel darf „Kampagne“ nicht nennen: ein unbekanntes Feld bräche jede Mail ab."""
    start = mail_src.index("name: 'Find template'")
    block = mail_src[start : mail_src.index("const findExisting")]
    assert "{Kampagne}" not in block and "fields:" not in block
    assert "returnAll: true" in block and "limit:" not in block
    assert "{Zweck}=" in block and "{Aktiv}" in block


# --- #231: Platzhalter der Aktion --------------------------------------------------------------


def test_action_placeholders_come_from_offer_and_action(mail_src: str) -> None:
    out = _render(mail_src, [WITH_ACTION], offer=OFFER, action=ACTION, angebot_id=OFFER_REC)
    assert out["_action"] == "send"
    assert out["_subject"] == "TEST TEST Winteraktion"
    assert out["_body"] == "TEST 8 % bis 12.12.2026\nTEST Signatur"


def test_action_percent_is_the_discount_of_the_offer(mail_src: str) -> None:
    """Bei „verhandlungsrabatt_bis“ zählt der Rabatt des Angebots, nicht die Obergrenze."""
    offer = {**OFFER, "Rabatt": 0.075}
    action = {**ACTION, "Prozent": 10}
    out = _render(mail_src, [WITH_ACTION], offer=offer, action=action, angebot_id=OFFER_REC)
    assert out["_body"].startswith("TEST 7,5 % bis ")


@pytest.mark.parametrize(
    ("offer", "action", "angebot_id", "missing"),
    [
        (None, None, "", ACTION_KEYS),  # Mail ohne Angebot, z. B. recap
        ({**OFFER, "Aktion": []}, None, OFFER_REC, ACTION_KEYS),  # Angebot ohne Aktion
        (OFFER, None, OFFER_REC, ACTION_KEYS),  # Aktion nicht lesbar
        (OFFER, {**ACTION, "id": "recAKTTEST000002"}, OFFER_REC, ACTION_KEYS),  # falsche Aktion
        ({**OFFER, "Lead": ["recTESTLEAD000002"]}, ACTION, OFFER_REC, ACTION_KEYS),  # fremd
        (OFFER, ACTION, "recOFFERTEST0002", ACTION_KEYS),  # anderes Angebot als angefragt
        (OFFER, {**ACTION, "Gültig bis": None}, OFFER_REC, ("aktion_gueltig_bis",)),  # ohne Ende
        (OFFER, {**ACTION, "Aktion": " "}, OFFER_REC, ("aktion_name",)),
        ({**OFFER, "Rabatt": 0}, ACTION, OFFER_REC, ("aktion_prozent",)),
    ],
)
def test_missing_action_value_blocks_the_mail(
    mail_src: str,
    offer: dict[str, Any] | None,
    action: dict[str, Any] | None,
    angebot_id: str,
    missing: tuple[str, ...],
) -> None:
    """ADR-0010: kein halb gefülltes Mail."""
    out = _render(mail_src, [WITH_ACTION], offer=offer, action=action, angebot_id=angebot_id)
    assert out["_action"] == "block"
    assert out["Status"] == "failed"
    error = out["_response"]["error"]
    assert error["code"] == "placeholder_missing"
    assert error["message"] == "Fehlende Werte: " + ", ".join(missing)


def _blocked_as_over(out: dict[str, Any]) -> bool:
    error = out.get("_response", {}).get("error", {})
    return (
        out["_action"] == "block"
        and out["Status"] == "failed"
        and error.get("code") == "placeholder_missing"
        and error.get("message") == "Fehlende Werte: " + ", ".join(ACTION_KEYS) + OVER_HINT
    )


def _mail(mail_src: str, action: dict[str, Any], **kw: Any) -> dict[str, Any]:
    return _render(mail_src, [WITH_ACTION], offer=OFFER, action=action, angebot_id=OFFER_REC, **kw)


@pytest.mark.parametrize("until", ["2025-02-30", "2026-13-01", "2026-12-12x", "bald", "  "])
def test_unreadable_action_end_counts_as_over(mail_src: str, until: str) -> None:
    """Sieht aus wie ein Datum, ist keines: nie „Invalid DateTime“ in einer Mail; Aktion vorbei."""
    out = _mail(mail_src, {**ACTION, "Gültig bis": until})
    assert _blocked_as_over(out)
    assert "Invalid" not in str(out)


# --- Runde 3: auch die von Hand ausgelöste Mail nennt keine beendete Aktion ---------------------
# Dieselbe Regel wie in „Plan due follow-ups“ (test_n8n_follow_up_paket.py).


def test_ended_action_leaves_all_action_placeholders_empty(mail_src: str) -> None:
    """„Gültig bis“ 2026-12-12, heute 2026-12-13: Vorlage mit Aktions-Platzhaltern bleibt liegen."""
    assert _blocked_as_over(_mail(mail_src, ACTION, now="2026-12-13T10:00:00+01:00"))


def test_action_is_still_named_on_its_last_day(mail_src: str) -> None:
    out = _mail(mail_src, ACTION, now="2026-12-12T10:00:00+01:00")
    assert out["_action"] == "send"
    assert out["_body"] == "TEST 8 % bis 12.12.2026\nTEST Signatur"


@pytest.mark.parametrize(
    ("now", "sent"),
    [
        ("2026-12-12T23:30:00+01:00", True),  # noch der 12.12. in Berlin
        ("2026-12-13T00:30:00+01:00", False),
        ("2026-12-12T23:30:00Z", False),  # in Berlin schon 00:30 Uhr am 13.12.
    ],
)
def test_last_day_of_action_ends_at_midnight_in_config_timezone(
    mail_src: str, now: str, sent: bool
) -> None:
    out = _mail(mail_src, ACTION, now=now)
    assert (out["_action"] == "send") is sent
    assert _blocked_as_over(out) is not sent


def test_switched_off_action_leaves_action_placeholders_empty(mail_src: str) -> None:
    assert _blocked_as_over(_mail(mail_src, {**ACTION, "Aktiv": False}))
    off = dict(ACTION)
    del off["Aktiv"]  # Airtable lässt ein leeres Häkchen weg
    assert _blocked_as_over(_mail(mail_src, off))


def test_action_without_end_is_named_while_switched_on(mail_src: str) -> None:
    """Leeres Enddatum = Aktion ohne Ende: Name und Prozent sind da, nur das Datum fehlt."""
    template = {**WITH_ACTION, "Text": "TEST {{aktion_prozent}}\n{{signatur}}"}
    for until in (None, ""):
        out = _render(
            mail_src,
            [template],
            offer=OFFER,
            action={**ACTION, "Gültig bis": until},
            angebot_id=OFFER_REC,
            now="2027-06-01T10:00:00+02:00",
        )
        assert out["_action"] == "send"
        assert out["_subject"] == "TEST TEST Winteraktion"
        assert out["_body"] == "TEST 8 %\nTEST Signatur"


def test_invalid_timezone_names_no_action(mail_src: str) -> None:
    """Ohne lesbares „heute“ ist nicht prüfbar, ob die Aktion läuft: fail-closed."""
    assert _blocked_as_over(_mail(mail_src, ACTION, config={"timezone": "Kaputt/Zone"}))


def test_ended_action_does_not_block_templates_without_action_placeholders(mail_src: str) -> None:
    out = _render(
        mail_src,
        [GENERAL],
        offer=OFFER,
        action=ACTION,
        angebot_id=OFFER_REC,
        now="2026-12-13T10:00:00+01:00",
    )
    assert out["_action"] == "send"
    assert out["_subject"] == "TEST allgemein für TEST Musterbau GmbH"


def test_other_missing_placeholder_gets_no_action_hint(mail_src: str) -> None:
    """Der Hinweis steht nur, wenn ein Aktions-Platzhalter wegen der beendeten Aktion fehlt."""
    template = {**GENERAL, "Text": "TEST {{unbekannt}}\n{{signatur}}"}
    out = _render(
        mail_src,
        [template],
        offer=OFFER,
        action=ACTION,
        angebot_id=OFFER_REC,
        now="2026-12-13T10:00:00+01:00",
    )
    assert out["_response"]["error"]["message"] == "Fehlende Werte: unbekannt"


def _day_helper(src: str, node: str) -> str:
    code = extract_js(src, node)
    start = code.index("const day = (v) => {")
    return code[start : code.index("\n};", start) + 3]


def test_date_rule_is_the_same_in_both_workflows(mail_src: str) -> None:
    """Geplanter und von Hand ausgelöster Weg lesen ein Datum gleich. Im Code-Node kommt die Regex
    mit einfachen Backslashes an (in der .ts-Datei stehen im Template-Literal zwei)."""
    mail = _day_helper(mail_src, "Render mail")
    planner = _day_helper(load_src("follow-up-sequenz.ts"), "Plan due follow-ups")
    assert mail == planner
    assert r"/^\d{4}-\d{2}-\d{2}(T.*)?$/.test(raw)" in mail


def test_action_end_with_time_part_is_formatted_as_date(mail_src: str) -> None:
    action = {**ACTION, "Gültig bis": "2026-12-12T00:00:00.000Z"}
    out = _render(mail_src, [WITH_ACTION], offer=OFFER, action=action, angebot_id=OFFER_REC)
    assert out["_body"] == "TEST 8 % bis 12.12.2026\nTEST Signatur"


FAMILY = "\U0001f468\u200d\U0001f469\u200d\U0001f467"  # ein Zeichen aus fünf Codepunkten


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("TEST Winteraktion", "TEST Winteraktion"),
        ("A" * 80, "A" * 80),
        ("A" * 81, "A" * 80),
        # das 80. Zeichen ist ein Emoji: es bleibt ganz, statt in der Mitte geteilt zu werden
        ("A" * 79 + "\U0001f600" + "B" * 5, "A" * 79 + "\U0001f600"),
        ("A" * 79 + FAMILY + "B" * 5, "A" * 79 + FAMILY),
        ("A" * 79 + "e\u0301" + "B" * 5, "A" * 79 + "e\u0301"),  # e mit Akzent als Zusatzzeichen
        # das 81. Zeichen ist ein Emoji: es fällt ganz weg
        ("A" * 80 + "\U0001f600", "A" * 80),
    ],
)
def test_action_name_is_cut_at_80_characters_without_splitting_one(
    mail_src: str, name: str, expected: str
) -> None:
    """Ohne Marker am Ende; ob einer stehen soll, entscheidet Denis."""
    action = {**ACTION, "Aktion": name}
    out = _render(mail_src, [WITH_ACTION], offer=OFFER, action=action, angebot_id=OFFER_REC)
    assert out["_action"] == "send"
    assert out["_subject"] == "TEST " + expected
    out["_subject"].encode("utf-8")  # kein halbes Zeichen (einzelnes Surrogat)


def test_gmail_error_text_is_cut_without_splitting_a_character(mail_src: str) -> None:
    code = extract_js(mail_src, "Prepare failed record")
    message = "x" * 499 + "\U0001f600" + "y" * 10
    out = first_json(
        run_node(
            code,
            nodes={"Render mail": [{"FU-ID": "call-TEST-0001:send_followup:3", "Status": "sent"}]},
            input_json={"error": {"message": message}},
        )
    )
    assert out["Fehler"] == "mail_failed: " + "x" * 499 + "\U0001f600"
    assert out["Status"] == "failed"


def test_caller_cannot_set_action_placeholders(mail_src: str) -> None:
    forged = {"aktion_name": "TEST erfunden", "aktion_prozent": "99 %", "aktion_gueltig_bis": "x"}
    blocked = _render(mail_src, [WITH_ACTION], extra_vars=forged)
    assert blocked["_response"]["error"]["code"] == "placeholder_missing"
    sent = _render(
        mail_src,
        [WITH_ACTION],
        offer=OFFER,
        action=ACTION,
        angebot_id=OFFER_REC,
        extra_vars=forged,
    )
    assert sent["_subject"] == "TEST TEST Winteraktion"
    assert "99" not in sent["_body"]


def test_template_without_action_placeholders_is_sent_without_offer(mail_src: str) -> None:
    out = _render(mail_src, [GENERAL], zweck="recap")
    assert out["_action"] == "send"


def test_action_lookup_reads_only_existing_fields(mail_src: str) -> None:
    offer_start = mail_src.index("name: 'Find offer'")
    offer_block = mail_src[offer_start : mail_src.index("const findAction")]
    assert "fields: ['Angebot-ID', 'Lead', 'Rabatt', 'Aktion']" in offer_block
    assert "RECORD_ID()=" in offer_block and "angebot_id" in offer_block
    action_start = mail_src.index("name: 'Find action'")
    action_block = mail_src[action_start : mail_src.index("const renderMail")]
    assert "fields: ['Aktion', 'Aktiv', 'Gültig bis']" in action_block
    assert "$('Find offer')" in action_block
    chain = mail_src[mail_src.index("export default workflow") :]
    assert ".to(getLead)\n  .to(findOffer)\n  .to(findAction)\n  .to(renderMail)" in chain


def test_action_placeholders_are_documented(mail_src: str) -> None:
    doc = DOC.read_text(encoding="utf-8")
    code = extract_js(mail_src, "Render mail")
    for key in ACTION_KEYS:
        assert f"akt.{key} = " in code, key
        assert f"`{{{{{key}}}}}`" in doc, key
    # kein Text einer Vorlage nutzt die neuen Platzhalter, solange der Owner keinen freigegeben hat
    for vid, body in _templates().items():
        assert "{{aktion_" not in body, vid


# --- #627: Mail „Unterlagen“ mit den empfohlenen Kanälen, ohne Preis ----------------------------


def _channel(n: int, **extra: Any) -> dict[str, Any]:
    return {
        "id": f"recKANALTEST0000{n}",
        "Kanal": f"TEST-Portal {n}",
        "Laufzeit Tage": 30,
        "Leistungen": "- schnelle TEST-Rückmeldung\n• social TEST-Media",
        "Einkauf netto": 701,
        "Listenpreis SC": 1203,
        "Verkaufspreis netto": 997,
        "Max Rabatt %": 7,
        "Aktiv": True,
        **extra,
    }


CHANNELS = [
    _channel(1),
    _channel(2, Kanal="TEST-Portal 2 (60 Tage)", **{"Laufzeit Tage": 60}),
    _channel(3, Leistungen=None),
    _channel(4, **{"Verkaufspreis netto": 500}),  # unter Einkauf: nicht anbietbar
]
IDS_627 = [c["id"] for c in CHANNELS]


def _material(
    kanal_ids: Any = None, channels: list[dict[str, Any]] = CHANNELS, **args: Any
) -> dict[str, Any]:
    """„Follow-up: prepare“ für material; kein Paket ist aktiv (Stand in Airtable)."""
    base = {"followup_type": "material", "email": "anna@example.invalid", "email_confirmed": True}
    if kanal_ids is not None:
        base["kanal_ids"] = kanal_ids
    nodes = {
        "Validate request": [
            {"tool": "send_followup", "key": "call-TEST-0001:send_followup:3", "args": base | args}
        ],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Get lead": [LEAD],
        "Follow-up: find offer": [{}],
        "Follow-up: list channels": channels,
    }
    return first_json(
        run_node(extract_js(load_src("agent-tools.ts"), "Follow-up: prepare"), nodes=nodes)
    )


def _material_mail(mail_src: str, prepared: dict[str, Any]) -> dict[str, Any]:
    template = {
        "id": "recTPLTEST000005",
        "Betreff": "TEST Infos",
        "Text": _templates()["material_v1"],
        "Aktiv": True,
    }
    return _render(mail_src, [template], zweck="material", extra_vars=prepared["vars"])


@pytest.mark.parametrize("count", [1, 2, 3])
def test_material_mail_lists_channels_without_price(mail_src: str, count: int) -> None:
    prepared = _material(IDS_627[:count], agreed_next_contact="12.01.2027")
    assert prepared["_action"] == "send", prepared
    lines = [
        "- TEST-Portal 1, 30 Tage: schnelle TEST-Rückmeldung; social TEST-Media",
        # Laufzeit nicht doppelt
        "- TEST-Portal 2 (60 Tage): schnelle TEST-Rückmeldung; social TEST-Media",
        "- TEST-Portal 3, 30 Tage",  # Leistungen noch leer: Mail geht trotzdem raus
    ][:count]
    out = _material_mail(mail_src, prepared)
    assert out["_action"] == "send", out
    callback = "Wir hatten für den Rückruf vereinbart: 12.01.2027."
    assert "\n".join([*lines, "", callback]) in out["_body"]
    for internal in ("701", "1203", "997", "€", "netto", "Rabatt", "Paket"):
        assert internal not in out["_body"]


@pytest.mark.parametrize("contact", [None, "", "  "])
def test_material_mail_without_callback_drops_the_sentence(
    mail_src: str, contact: str | None
) -> None:
    out = _material_mail(mail_src, _material(IDS_627[:1], agreed_next_contact=contact))
    assert out["_action"] == "send", out
    assert "Rückruf" not in out["_body"] and "{{" not in out["_body"]
    assert "social TEST-Media\n\nFreundliche Grüße\n" in out["_body"]


@pytest.mark.parametrize(
    ("ids", "code"),
    [
        (None, "kanal_ids_missing"),  # Agent-Stand vor #627
        ([], "kanal_ids_missing"),
        ("recKANALTEST00001", "kanal_ids_missing"),  # keine Liste
        ([IDS_627[0], IDS_627[0]], "kanal_ids_invalid"),
        (IDS_627, "kanal_ids_invalid"),  # vier
        (["recKANALTEST00009"], "kanal_not_found"),  # unbekannt; inaktive liefert Airtable nicht
        ([IDS_627[0], "Freitext des Modells"], "kanal_not_found"),
        ([IDS_627[3]], "kanal_not_found"),  # nicht anbietbar
    ],
)
def test_material_without_valid_channels_is_rejected(ids: Any, code: str) -> None:
    out = _material(ids)
    assert out["_action"] == "reject"
    assert out["_response"]["error"]["code"] == code
    if code == "kanal_ids_missing":
        assert "kanaele_empfehlen" in out["_response"]["error"]["message"]


def test_only_active_channels_are_read_for_material() -> None:
    src = load_src("agent-tools.ts")
    start = src.index("name: 'Follow-up: list channels'")
    assert "table: T_KANAELE" in src[start : start + 700]
    assert "filterByFormula: '{Aktiv}'" in src[start : start + 700]
    assert "fuChannels.to(fuPrepare" in src


def _followup_chain(src: str) -> list[str]:
    """Node-Namen des Zweigs send_followup bis zur Verzweigung, aus der echten Verdrahtung."""
    chain = re.search(r"\.onCase\(2, (fuFindOffer[\s\S]*?)\.onTrue\((fuSendMail)\b", src)
    assert chain
    names = []
    for var in re.findall(r"\bfu\w+", chain.group(1)):
        found = re.search(rf"const {var} = [\s\S]*?name: '([^']+)'", src)
        assert found, var
        names.append(found.group(1))
    return names


def _followup_with_broken_channels(args: dict[str, Any], broken: str) -> dict[str, Any]:
    """Läuft den Zweig ab; „Follow-up: list channels“ scheitert. Ohne onError hielte n8n dort an."""
    src = load_src("agent-tools.ts")
    offer = {
        "id": OFFER_REC,
        "Lead": [LEAD["id"]],
        "Status": "draft",
        "Endpreis": 100,
        "Gültig bis": "2026-12-03",
        "Positionen": '[{"name": "TEST-Portal", "laufzeit_tage": 30, "preis_netto": 100}]',
    }
    channel = {"id": "recPAKETTEST00001", "Name": "TEST-Paket"}
    nodes: dict[str, list[dict[str, Any]]] = {
        "Validate request": [
            {
                "key": "call-TEST-0001:send_followup:3",
                "args": {"email": "anna@example.invalid", "email_confirmed": True, **args},
            }
        ],
        "Load config": config_rows(timezone="Europe/Berlin"),
        "Get lead": [LEAD],
    }
    for name in _followup_chain(src):
        if name == "Follow-up: find offer":
            nodes[name] = [offer]
        elif name == "Follow-up: list channels":
            block = src[src.index(f"name: '{name}'") :].split("parameters:", 1)[0]
            assert "onError: 'continueRegularOutput'" in block, "Lesefehler hält den Zweig an"
            nodes[name] = [{"error": "TEST Airtable"}] if broken == "error_item" else [channel]
        elif name == "Follow-up: prepare":
            nodes[name] = [first_json(run_node(extract_js(src, name), nodes=nodes))]
        else:
            assert name == "Follow-up: send?"
    return nodes["Follow-up: prepare"][0]


@pytest.mark.parametrize("broken", ["error_item", "input_passed_through"])
@pytest.mark.parametrize(
    "args",
    [
        {"followup_type": "offer", "offer_id": "call-TEST-0001:create_offer:2"},
        {"followup_type": "recap", "summary": "TEST Zusammenfassung"},
    ],
)
def test_unreadable_channels_do_not_stop_offer_and_recap(args: dict[str, Any], broken: str) -> None:
    out = _followup_with_broken_channels(args, broken)
    assert out["_action"] == "send" and out["zweck"] == args["followup_type"]


@pytest.mark.parametrize("broken", ["error_item", "input_passed_through"])
def test_unreadable_channels_reject_material_with_a_clear_error(broken: str) -> None:
    out = _followup_with_broken_channels(
        {"followup_type": "material", "kanal_ids": IDS_627[:1]}, broken
    )
    assert out["_action"] == "reject"
    # dieselbe Antwort geht über „Follow-up result“ an die Agentin
    result = extract_js(load_src("agent-tools.ts"), "Follow-up result")
    answer = first_json(run_node(result, nodes={"Follow-up: prepare": [out]}))
    assert answer["ok"] is False and answer["error"]["code"] == "channels_unavailable"


def test_material_without_any_active_channel_is_rejected() -> None:
    out = _material(IDS_627[:1], channels=[{}])
    assert out["_response"]["error"]["code"] == "channels_unavailable"


def test_lead_blocked_by_status_alone_gets_no_mail(mail_src: str) -> None:
    out = _render(mail_src, [GENERAL], lead={"DNC": False, "Status": "dnc"})
    assert out["_action"] != "send" and out["_response"]["error"]["code"] == "lead_dnc"
