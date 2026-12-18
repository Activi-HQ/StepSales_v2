"""Tests für contactInText und sizeInText in lead-core.js (#279). Alle Daten fiktiv."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import SRC_DIR, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
NOW = "2026-12-01T10:00:00+01:00"


def call(expr: str) -> Any:
    return run_node(LIB + "\nreturn " + expr + ";")


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def contact(text: str, company: str = "") -> str:
    return call(f"contactInText({js(text)}, {js(company)})")


# ---- Ansprechpartner ----


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # bisherige Form bleibt
        ("Ihr Ansprechpartner: Herr Max Test, Tel. 030 0000001", "Herr Max Test"),
        ("Ansprechpartnerin: Frau Dr. Anna Test", "Frau Dr. Anna Test"),
        ("Kontaktperson - Frau Test", "Frau Test"),
        # Anrede nach „Fragen“, „Rückfragen“, „Kontakt“, auch eine Zeile tiefer
        ("Fragen beantwortet Frau Test gerne unter 030 0000001.", "Frau Test"),
        ("Bei Rückfragen steht Ihnen Herr Test zur Verfügung.", "Herr Test"),
        ("Kontakt:\nHaben Sie Fragen?\nHerr Test, Leitung Technik, hilft weiter.", "Herr Test"),
        (
            "Ihre Ansprechpartnerin bei Fragen ist\n\nFrau A. Test-Muster, Tel.: 030 0000001.",
            "Frau A. Test-Muster",
        ),
        (
            "Bei Rückfragen wenden Sie sich an Frau PD Dr. Anna Test, Tel.: 030 0000001",
            "Frau PD Dr. Anna Test",
        ),
        ("Dein Ansprechpartner Herrn Max Test unter 030 0000001.", "Herr Max Test"),
        # Titel statt Anrede
        ("Bei Rückfragen steht Ihnen Dr. Max Test gerne zur Verfügung.", "Dr. Max Test"),
        ("Bei Rückfragen hilft Ihnen Dr. Test weiter.", "Dr. Test"),
        # Anrede direkt vor der Nummer, ohne Stichwort
        ("Bitte per Mail.\nHerr Max Test , Tel. 030 0000001", "Herr Max Test"),
        # Wort nach dem Namen wird abgeschnitten
        ("Ansprechpartner: Frau Test Telefon 030 0000001", "Frau Test"),
        ("Ansprechpartner: Herr Test Personalabteilung", "Herr Test"),
    ],
)
def test_contact_with_salutation_or_title(text: str, expected: str) -> None:
    assert contact(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Block: Stichwort, darunter der Name, darunter die Nummer (Markdown wie von TheirStack)
        (
            "**Kontakt**\nAnna Test-Muster\n\n+49 30 0000001\n\n**TEST Bau GmbH**\nTeststraße 1",
            "Anna Test-Muster",
        ),
        ("Ansprechpartner:\nMax Test\n+49 30 / 000 0001", "Max Test"),
        (
            "### Kontakt\n\nMax Test  \n\n### Referenz\n\nT-1\n\n### Beraterkontakt\n\n+4930000001",
            "Max Test",
        ),
        (
            "Dein Kontakt:\nAnna Test   \nTalent Acquisition Partner\nHotline: +4930 00000 01",
            "Anna Test",
        ),
        (
            "Dein Kontakt im Recruiting Team\nMax Test\nTEST Technik GmbH\n(+49) 30 0000001",
            "Max Test",
        ),
        ("Deine Ansprechpartnerin\nAnna Test\nBewerbermanagement\n- 0800 000 000 01", "Anna Test"),
        # Stichwort und Name in einer Zeile
        (
            "Dein Ansprechpartner: Max Test - Recruiter Tel.: 030 0000 – 01 E-Mail: j@example.test",
            "Max Test",
        ),
        ("Kontakt: Anna von Test, anna@example.test", "Anna von Test"),
        # „wenden Sie sich an … unter …“
        ("Bei Fragen wenden Sie sich bitte an Anna Test unter 030 0000001.", "Anna Test"),
        ("Bei Fragen wende dich bitte an Max Test | Telefon: +49 30 000 0001", "Max Test"),
        (
            "Du hast Fragen? Dann melde dich bei Anna Test telefonisch unter +49 1500000001",
            "Anna Test",
        ),
        ("Gerne kannst du bei Anna Test direkt anrufen: (030) 00 00 00 1.", "Anna Test"),
        (
            "Melde Dich bei Deiner Ansprechpartnerin, Anna von Test, unter 030/0000-1.",
            "Anna von Test",
        ),
    ],
)
def test_contact_without_salutation(text: str, expected: str) -> None:
    assert contact(text, "TEST Bau GmbH") == expected


@pytest.mark.parametrize(
    ("text", "company"),
    [
        # Firmenzeile im Adressblock ist keine Person
        ("Kontakt\nTestbau Muster\n030 0000001", "Testbau Muster GmbH & Co. KG"),
        # Abteilungen und Teams
        ("Kontakt: Recruiting Team 030 0000001 | jobs@example.test", "TEST Bau GmbH"),
        ("Ansprechpartner:\nUnser Personalwesen\n030 0000001", "TEST Bau GmbH"),
        ("Bei Fragen wenden Sie sich an unser Recruiting Team unter 030 0000001.", "TEST Bau GmbH"),
        # Name ohne Anrede zählt nur mit Nummer oder E-Mail in der Nähe
        ("Kontakt\nAnna Test\nWir freuen uns auf Ihre Bewerbung.", "TEST Bau GmbH"),
        # ein einzelnes Wort ist kein Name
        ("Kontakt\nBewerbung\n030 0000001", "TEST Bau GmbH"),
        # Stichwort nur als Wortteil
        (
            "Sie haben täglich Kundenkontakt. Frau und Herr Muster gründeten die Firma 1990.",
            "TEST Bau GmbH",
        ),
        # keine Kontaktangabe
        ("Für Fragen stehen wir gerne zur Verfügung unter Tel. 030 0000001.", "TEST Bau GmbH"),
        ("Jetzt auch Kurzbewerbung via WhatsApp: 0150 00000001", "TEST Bau GmbH"),
        ("", ""),
    ],
)
def test_contact_rejects_non_persons(text: str, company: str) -> None:
    assert contact(text, company) == ""


FILLER = "\n".join(f"Vorteil {n}: fiktiver Text ohne Kontaktangabe." for n in range(1, 9))


@pytest.mark.parametrize(
    "text",
    [
        # Graphify, PR #280: "Fragen" in der Nähe macht eine erwähnte Person nicht zum Kontakt
        "Haben Sie Fragen zum Ablauf?\nUnsere Auszubildende Frau Test berichtet vom ersten Jahr.",
        "Häufige Fragen\nSo erlebt Herr Test seinen Arbeitstag bei uns.",
        "Sie haben täglich Kontakt mit Kunden.\nFrau Test aus dem Team sagt: Hier bleibe ich.",
        "Auskunft über die Aufgaben gibt Ihnen das Team. Frau Test leitet die Werkstatt.",
    ],
)
def test_person_near_a_weak_label_needs_contact_data(text: str) -> None:
    assert contact(text + "\n" + FILLER + "\nTel. 030 0000001", "TEST Bau GmbH") == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # schwaches Stichwort, aber Nummer oder E-Mail bei dem Namen
        ("Fragen?\nFrau Anna Test hilft gerne weiter.\nTel. 030 0000001", "Frau Anna Test"),
        ("Bei Rückfragen:\nHerr Max Test\nmax@example.test", "Herr Max Test"),
        # schwaches Stichwort direkt vor dem Namen: wie bisher ohne Nummer
        ("Ihr Kontakt: Frau Anna Test", "Frau Anna Test"),
        # starkes Stichwort: wie bisher ohne Nummer
        ("Ihre Ansprechpartnerin ist Frau Anna Test.", "Frau Anna Test"),
    ],
)
def test_person_after_label_with_contact_data(text: str, expected: str) -> None:
    assert contact(text, "TEST Bau GmbH") == expected


@pytest.mark.parametrize(
    "text",
    [
        # Graphify, PR #280: der erste Fund ist kein Name, der zweite schon
        "Ansprechpartner: Frau Personalleitung\n" + FILLER + "\nFrau Anna Test, Tel. 030 0000001",
        # erster Fund ohne Kontaktangabe in der Nähe, der zweite mit Nummer
        "Haben Sie Fragen?\nHerr Muster erzählt von seinem Start.\n"
        + FILLER
        + "\nFrau Anna Test, Tel. 030 0000001",
    ],
)
def test_later_candidate_is_tried_when_the_first_is_rejected(text: str) -> None:
    assert contact(text, "TEST Bau GmbH") == "Frau Anna Test"


def test_contact_shares_a_word_with_the_company_name() -> None:
    # Inhabergeführte Firma: der Nachname steht auch im Firmennamen.
    text = "Kontakt\nAnna Muster\nTel. 030 0000001"
    assert contact(text, "Muster Elektrotechnik GmbH") == "Anna Muster"


# ---- #480: Inhaber im Firmennamen, Adressblock nach „Bewerbung an:“ (fiktive Daten) ----

OWNER_COMPANY = "KFZ Reparaturen Max Testmann – Meisterbetrieb"


@pytest.mark.parametrize(
    "text",
    [
        "Kontaktperson: Max Testmann\nTelefon: 030 / 0000001",
        "Ansprechpartner: Max Testmann\nTelefon: 030 / 0000001",
        "Ihre Kontaktperson\nMax Testmann\nTel. 030 0000001",
    ],
)
def test_owner_named_in_company_is_a_person(text: str) -> None:
    # Der Inhaber steht auch im Firmennamen; die Zeile ist trotzdem keine Firmenzeile.
    assert contact(text, OWNER_COMPANY) == "Max Testmann"


@pytest.mark.parametrize(
    ("text", "company"),
    [
        ("Kontakt\nTestbau Muster\n030 0000001", "Testbau Muster GmbH & Co. KG"),
        # Graphify, PR #481: verkürzter Firmenname bleibt Firmenzeile
        (
            "Bewerbung bitte an:\nTestbau Muster\nTeststraße 1\n030 0000001",
            "Testbau Muster Bau GmbH",
        ),
        ("Bewerbung bitte an:\nMuster Bau\nTeststraße 1\n030 0000001", "KFZ Muster Bau GmbH"),
        # Graphify, PR #481 (zweite Prüfung): Firmenzeilen im Adressblock
        ("Bewerbung an:\nThomas Test Elektro\nTeststr. 1\n030 0000001", "Thomas Test Elektro GmbH"),
        ("Bewerbung an:\nThomas Test Elektro\nTeststr. 1\n030 0000001", ""),
        ("Bewerbung an:\nTestbau Muster\nTeststr. 1\n030 0000001", ""),
        ("Bewerbung an:\nPeter Test GmbH\nTeststr. 1\n030 0000001", ""),
        # ganzer Firmenname ohne Rechtsform: Inhaber oder Firma nicht zu unterscheiden
        ("Bewerbung an:\nPeter Test\nTeststr. 1\n030 0000001", "Peter Test GmbH"),
    ],
)
def test_company_line_stays_out(text: str, company: str) -> None:
    assert contact(text, company) == ""


@pytest.mark.parametrize(
    ("text", "company", "expected"),
    [
        # Graphify, PR #481: zweibuchstabiger Vorname aus der Liste
        ("Kontakt\nJo Muster\n030 0000001", "Muster GmbH", "Jo Muster"),
        # Graphify, PR #481: Doppelvorname
        ("Bewerbung an:\nHans-Peter Muster\n030 0000001", "Muster Bau GmbH", "Hans-Peter Muster"),
        # Anrede macht den Namen zur Person
        ("Bewerbungen an:\nHerr Max Muster\n030 0000001", "Max Muster GmbH", "Herr Max Muster"),
    ],
)
def test_first_name_or_salutation_marks_a_person(text: str, company: str, expected: str) -> None:
    assert contact(text, company) == expected


def test_owner_with_unknown_first_name_stays_out() -> None:
    # Vorname nicht in der Liste: lieber kein Name als ein falscher (Weg 1, Denis 2026-12-16)
    assert contact("Kontakt\nZorbax Muster\n030 0000001", "Zorbax Muster Bau GmbH") == ""


@pytest.mark.parametrize(
    ("text", "company", "expected"),
    [
        # Fall aus #480: Name ohne Anrede, darunter Anschrift und Nummer
        (
            "**Interesse?**\n\nDann senden Sie Ihre Bewerbung bitte an:\n\nMax Testmann\n\n"
            "Teststraße 19\n  \n10115 Berlin\n\nTelefon: 030 / 0000001",
            OWNER_COMPANY,
            "Max Testmann",
        ),
        # Firmenzeile vor dem Namen wird übersprungen
        (
            "Bewerbungen bitte an:\nTEST Bau GmbH\nHerr Max Test\nTeststraße 1\n10115 Berlin\n"
            "Tel. 030 0000001",
            "TEST Bau GmbH",
            "Herr Max Test",
        ),
        (
            "Ihre Unterlagen richten Sie an:\nAnna Test\nanna@example.test",
            "TEST Bau GmbH",
            "Anna Test",
        ),
    ],
)
def test_contact_in_application_address_block(text: str, company: str, expected: str) -> None:
    assert contact(text, company) == expected


@pytest.mark.parametrize(
    "text",
    [
        # kein Name nach „Bewerbung an“, nur Firma, Adresse oder E-Mail
        "Senden Sie Ihre Bewerbung an:\nTEST Bau GmbH\nTeststraße 1\n030 0000001",
        "Bewerbung bitte an:\ninfo@example.test\nTel. 030 0000001",
        "Bitte senden Sie Ihre Bewerbung an info@example.test oder rufen Sie an: 030 0000001",
        # Graphify, PR #481: ohne Doppelpunkt kein Adressblock
        "Bewerbung bitte an\nAnna Test\n030 0000001",
        # Name, aber keine Nummer oder E-Mail in der Nähe
        "Bewerbung bitte an:\nAnna Test\nTeststraße 1\n10115 Berlin",
    ],
)
def test_application_line_without_name_or_contact_data(text: str) -> None:
    assert contact(text, "TEST Bau GmbH") == ""


def test_adapters_use_the_new_recognition() -> None:
    text = "Wir suchen Verstärkung.\n\n**Kontakt**\nAnna Test\n\n+49 30 0000001"
    ts = {
        "id": 1,
        "job_title": "Elektriker (m/w/d)",
        "source_url": "https://de.indeed.com/viewjob?jk=test",
        "description": text,
        "company_object": {"name": "TEST Bau GmbH"},
    }
    item = call(f"mapTheirStackItem({js(ts)}).item")
    assert item["contact_name"] == "Anna Test" and item["contact_phone"] == "+49300000001"
    step = {
        "id": 2,
        "title": "Elektriker (m/w/d)",
        "company": {"name": "TEST Bau GmbH"},
        "textSections": [{"content": "Kontakt<br>Anna Test<br>030 0000001"}],
    }
    assert call(f"mapApifyItem('stepstone', {js(step)}).contact_name") == "Anna Test"


def test_hiring_team_is_still_not_a_contact() -> None:
    # ADR-0014 F1, Entscheidung vom 2026-12-10: Ansprechpartner nur aus dem Text der Anzeige.
    ts = {
        "id": 3,
        "job_title": "Elektriker (m/w/d)",
        "source_url": "https://de.indeed.com/viewjob?jk=test3",
        "description": "Wir freuen uns auf Ihre Bewerbung. Tel. 030 0000001",
        "hiring_team": [{"full_name": "Erika Beispiel", "role": "Recruiter"}],
        "company_object": {"name": "TEST Bau GmbH"},
    }
    assert call(f"mapTheirStackItem({js(ts)}).item.contact_name") == ""


# ---- #494: Formen ohne Anrede aus gespeicherten TheirStack-Anzeigen (fiktive Daten) ----


@pytest.mark.parametrize(
    ("text", "company", "expected"),
    [
        # Stichwort mit Gender-Form oder im Plural
        (
            "**TEST Auto Muster GmbH**\n\nAnsprechpartner/-in: Sandra Muster\n\n"
            "Teststraße 2, 00000 Testort\n\nTel.: 030/0000001",
            "TEST Auto Muster GmbH",
            "Sandra Muster",
        ),
        ("Ansprechpartner(in): Anna Test, Tel. 030 0000001", "", "Anna Test"),
        # „*“ und „_“ entfernt contactLines vor jedem Muster (Graphify, PR #497)
        ("Ansprechpartner*in: Anna Test, Tel. 030 0000001", "", "Anna Test"),
        ("Ansprechpartner_in: Anna Test, Tel. 030 0000001", "", "Anna Test"),
        ("Ansprechpartner\\*innen: Anna Test, Tel. 030 0000001", "", "Anna Test"),
        (
            "**Deine** **Ansprechpartner:innen** **freuen sich auf deine Bewerbung!**\n\n"
            "Anna Test, +49 (30) 0000001",
            "TEST Versicherung",
            "Anna Test",
        ),
        # „steht Ihnen … unter Tel. … zur Verfügung“
        (
            "**Kontakt:**\n\nFür Rückfragen steht ihnen gerne Isabel Test unter "
            "Tel. 030/00 00 00 1 zur Verfügung.",
            "TEST Träger gGmbH",
            "Isabel Test",
        ),
        (
            "Bei Fragen stehen Ihnen Max Test und sein Team unter 030 0000001 bereit.",
            "",
            "Max Test",
        ),
        # ohne Nummer im Satz, mit „zur Verfügung“
        ("Bei Fragen steht dir Doreen Test gerne zur Verfügung.", "", "Doreen Test"),
        (
            "Für Fragen vorab steht Dir Monique Test gerne vorab telefonisch unter 030 0000001 "
            "oder über o.g. Mailadresse zur Verfügung.",
            "",
            "Monique Test",
        ),
        ("Bei Fragen steht Ihnen Nora Test unter 030 0000001 zur Verfügung.", "", "Nora Test"),
        (
            "**Bei Fragen vorab wenden Sie sich gerne an:**\n"
            "**Stefani Test,** Einrichtungsleitung\n"
            "TEST Jugendhilfezentrum, Testort\nTelefon: 0 30 / 00 00-1",
            "TEST Jugendfürsorge e.V.",
            "Stefani Test",
        ),
        # „wenden Sie sich bitte an:“ und der Name in der nächsten Zeile
        (
            "**Ihr Ansprechpartner**\n\nBei inhaltlichen Fragen zum Stellenangebot wenden Sie "
            "sich bitte an:\n\nPatricia Test, Pflegedienstleitung\n\nTel: 030-0000001",
            "TEST Landesverein",
            "Patricia Test",
        ),
        # „an … unter …“, das Verb steht am Satzende
        (
            "Fühlen Sie sich eingeladen, sich bei Fragen auch telefonisch an Mandy Test unter "
            "030 0000001 oder an Marcus Muster unter der Telefonnummer 030 0000002 zu wenden.",
            "TEST Pflege GmbH",
            "Mandy Test",
        ),
        ("Rufen Sie bei Anna Test unter der Durchwahl 030 0000001 an.", "", "Anna Test"),
        # „Ansprechpartner ist …“, auch mit Funktion davor
        (
            "Dein Ansprechpartner ist unser Geschäftsführer, Christian Test.\n\n"
            "#### **Anschrift:**\n\nChristian Test\n\nTEST Tiefbau GmbH",
            "TEST Tiefbau GmbH",
            "Christian Test",
        ),
        ("Ihre Ansprechpartnerin ist unsere Personalleiterin Anna Test.", "", "Anna Test"),
        ("Ihr Ansprechpartner ist Max von Test, Tel. 030 0000001", "", "Max von Test"),
        ("Ihre Ansprechpartnerinnen sind Anna Test und Lisa Muster.", "", "Anna Test"),
        # Überschrift endet auf das Stichwort, der Name steht weiter unten in einer Liste
        (
            "#### Fragen oder Unklarheiten? **Ihre Ansprechpartnerin**\n\n"
            "Sie haben Fragen zu einer Stelle?\n\nMelden Sie sich gerne bei uns.\n\n"
            "- **test gmbh**\n- Teststr. 72 in 00000 Testort\n- 030 / 00000-0\n"
            "- personal@test.example\n- www.test.example\n\n"
            "- **Luisa Test**\n- Teststraße 72 00000 Testort\n- 030 / 00000-183\n"
            "- luisa.test@test.example",
            "test GmbH",
            "Luisa Test",
        ),
    ],
)
def test_contact_forms_from_stored_theirstack_ads(text: str, company: str, expected: str) -> None:
    assert contact(text, company) == expected


@pytest.mark.parametrize(
    ("text", "company"),
    [
        # kein gängiger Vorname: lieber kein Name als ein falscher
        ("Auskunft erhalten Sie bei Testbau Muster unter 030 0000001.", ""),
        ("Für Rückfragen steht Ihnen Testwerk Nord unter 030 0000001 zur Verfügung.", ""),
        ("Ihr Ansprechpartner ist unser Team Personal.", ""),
        ("Ihr Ansprechpartner ist die Personalabteilung, Tel. 030 0000001", ""),
        # Straße, Platz oder Einrichtung mit dem Namen einer Person
        (
            "Für Fragen stehen Ihnen am Konrad Adenauer Platz 3 unter 030 0000001 Kollegen bereit.",
            "",
        ),
        ("Wir stehen Ihnen in der Martin Luther Straße unter 030 0000001 zur Verfügung.", ""),
        ("Für Fragen steht Ihnen im Paul Ehrlich Institut unter 030 0000001 jemand bereit.", ""),
        ("Bewerbung an Maria Hilf Krankenhaus unter 030 0000001.", ""),
        ("Ihr Ansprechpartner ist Thomas Schmidt Elektro GmbH.", ""),
        # „stehen dir … zur Verfügung“ ohne Person
        ("Für die Erholung stehen dir standardmäßig 30 Urlaubstage pro Jahr zur Verfügung.", ""),
        ("Bei Fragen steht Ihnen unser Team Personal gerne zur Verfügung.", ""),
        ("Bei Fragen steht Ihnen Testwerk Nord gerne zur Verfügung.", ""),
        # Firmen- oder Gewerbewort statt Nachname, anderes Wort vor dem Namen (Graphify, PR #497)
        ("Auskunft erhalten Sie bei Hans Bau unter 030 0000001.", ""),
        ("Auskunft erhalten Sie bei Hans Holzbau unter 030 0000001.", ""),
        ("Für Fragen stehen Ihnen am Konrad Adenauer Ring unter 030 0000001 Kollegen bereit.", ""),
        ("Bei Fragen steht Ihnen Peter Elektrotechnik unter 030 0000001 zur Verfügung.", ""),
        ("Du erreichst uns bei Testmarkt Michael Test unter 030 0000001.", ""),
        ("Ihr Ansprechpartner ist im Haus Anna Katharina.", ""),
        # der Name darf nicht aus zwei Zeilen zusammengesetzt werden (Graphify, PR #497)
        ("Bei Fragen steht Ihnen Anna\nTest unter 030 0000001 zur Verfügung.", ""),
        ("Schreiben Sie an Anna\nTest unter 030 0000001.", ""),
        ("Schreiben Sie an Anna Test unter 030\n0000001.", ""),
        # „Hagen“ ist auch ein Ort
        ("Bei Fragen steht Ihnen Hagen Kunststoffe unter 030 0000001 zur Verfügung.", ""),
        # Stichwort ohne Person
        ("Sie sind erster Ansprechpartner beim Kunden.\n\nTEST GmbH\n\n030 0000001", "TEST GmbH"),
        ("**Ansprechpartner sein:** Zusammenarbeit mit den Eltern", ""),
        ("ein individueller Einarbeitungsplan mit festem/-r Ansprechpartner/-in,", ""),
        # „Anmelden … an:“ ist keine Aufforderung, sich an jemanden zu wenden
        ("Zum Newsletter anmelden Sie sich an:\n\nAnna Test\n\ninfo@test.example", ""),
        # „wenden Sie sich an:“ ohne Namen darunter
        ("Bei Fragen wenden Sie sich bitte an:\n\nTEST GmbH\n\ninfo@test.example", "TEST GmbH"),
        # Überschrift mit Stichwort: nur Firma, Name ohne Kontaktdaten oder zu weit entfernt
        ("Ihre Ansprechpartnerin\n\n- TEST GmbH\n- 030 0000001\n- info@test.example", "TEST GmbH"),
        ("Ihre Ansprechpartnerin\n\n- Luisa Test\n- Teststraße 1\n- 00000 Testort", ""),
        (
            "Ihre Ansprechpartnerin\n\n" + "\n".join(f"Zeile {n}" for n in range(12)) + "\n"
            "Luisa Test\n030 0000001",
            "",
        ),
        # die Firmenzeile ist kein Mensch
        ("Ihre Ansprechpartnerin\n\nAnna Test\n\n030 0000001", "Anna Test GmbH"),
    ],
)
def test_new_contact_forms_reject_non_persons(text: str, company: str) -> None:
    assert contact(text, company) == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Nachnamen, die wie eine Straße enden (Graphify, PR #497)
        ("Bei Fragen steht Ihnen Anna Döring unter 030 0000001 zur Verfügung.", "Anna Döring"),
        ("Ihr Ansprechpartner ist Max Hellweg.", "Max Hellweg"),
        ("Ansprechpartner: Herr Max Hering, Tel. 030 0000001", "Herr Max Hering"),
        ("Ansprechpartnerin: Frau Döring", "Frau Döring"),
        ("Ansprechpartner: Herr Ring, Tel. 030 0000001", "Herr Ring"),
        ("Ihr Ansprechpartner ist Max Weg.", "Max Weg"),
        # „Handel“ und „Hof“ sind auch Nachnamen
        ("Bei Fragen steht Ihnen Max Hof unter 030 0000001 zur Verfügung.", "Max Hof"),
        ("Bei Fragen steht Ihnen Mario Handel unter 030 0000001 zur Verfügung.", "Mario Handel"),
        ("Ihre Ansprechpartnerin: Anna von Döring, Tel. 030 0000001", "Anna von Döring"),
        # die Straße hinter dem Namen fällt weiter weg
        ("Ansprechpartner: Frau Test Mühlenweg 3, Tel. 030 0000001", "Frau Test"),
        ("Ansprechpartner: Herr Max Test Hansaring 5", "Herr Max Test"),
        ("Ansprechpartner: Frau Test Ring 3, Tel. 030 0000001", "Frau Test"),
        ("Ansprechpartner: Frau Anna Test Hauptstraße 5", "Frau Anna Test"),
    ],
)
def test_surname_that_ends_like_a_street(text: str, expected: str) -> None:
    assert contact(text) == expected


def test_street_word_before_a_house_number_is_no_surname() -> None:
    assert call('cleanContactName("Anna Hansaring 12")') == "Anna"
    assert call('cleanContactName("Anna Döring")') == "Anna Döring"
    assert call('cleanContactName("Anna Test Hauptstraße 5")') == "Anna Test"


def test_list_marker_before_a_name_is_ignored() -> None:
    assert contact("Kontakt:\n- Anna Test\n- 030 0000001") == "Anna Test"


# ---- Mitarbeiterzahl aus dem Anzeigentext ----


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Die Gruppe umfasst 28 Unternehmen mit über 3000 Mitarbeitern.", 3000),
        ("Standorte mit über 1.100 Mitarbeitern unter einem Dach", 1100),
        ("Unser Team aus etwa 480 Mitarbeitenden", 480),
        ("ein Krankenhaus mit 650 Mitarbeiterinnen und Mitarbeitern", 650),
        ("Mit rund 8.700 Mitarbeitenden einer der größten Arbeitgeber", 8700),
        ("weltweit 100 000 Beschäftigte", 100000),
        ("mehr als 10.000+ Mitarbeiter:innen", 10000),
        ("1.100 Mitarbeiter\\*innen", 1100),
        ("3000 engagierten Mitarbeitern und 20 Mitarbeiter am Standort", 3000),
        ("Wir sind ein Team von 14 Kolleginnen", 14),
        # keine Größenangabe der Firma
        ("Unsere Kunden sind Unternehmen mit über 500 Mitarbeitern.", None),
        ("Seit 1990 Mitarbeiter des Jahres", None),
        ("30 Tage Urlaub, 13 Gehälter, Rabatte auf über 250 Topmarken", None),
        ("250 Mitarbeiterrabatte", None),
        ("", None),
    ],
)
def test_size_in_text(text: str, expected: int | None) -> None:
    assert call(f"sizeInText({js(text)})") == expected


def elig(company: dict) -> dict[str, Any]:
    lead = {"phone_from_ad": "+492210000001", "status": "new"}
    comp = {"name": "TEST Muster GmbH", "size_hint": "", "match_status": "ok"} | company
    posting = {
        "source": "stepstone",
        "language": "de",
        "fetched_at": "2026-11-30T09:00:00+01:00",
        "last_seen_at": "2026-11-30T09:00:00+01:00",
    }
    sigs = [{"id": "active_recruiting"}]
    return call(
        f"evaluateEligibility({js(lead)}, {js(comp)}, {js([posting])}, "
        f"{js(sigs)}, {js({'now': NOW})})"
    )


def test_large_size_in_ad_text_needs_review_not_block() -> None:
    r = elig({"size_in_text": 3000})
    assert r["status"] == "needs_review"
    assert r["reasons"] == ["size_in_ad_text_above_max"]
    assert r["legal_basis"] == ""


def test_size_in_ad_text_at_or_below_limit_changes_nothing() -> None:
    assert elig({"size_in_text": 249})["status"] == "eligible"
    assert elig({"size_in_text": 14})["status"] == "eligible"
    assert elig({"size_in_text": None})["status"] == "eligible"
    assert elig({})["status"] == "eligible"


def test_text_size_overrides_a_small_source_size_only_as_review() -> None:
    # Die Quelle nennt 126, die Anzeige selbst 4.800: ein Mensch entscheidet.
    r = elig({"size_hint": "126", "size_in_text": 4800})
    assert r["status"] == "needs_review" and r["reasons"] == ["size_in_ad_text_above_max"]


def test_source_size_out_of_range_still_blocks() -> None:
    r = elig({"size_hint": "über 1.000", "size_in_text": 3000})
    assert r["status"] == "blocked" and r["reasons"] == ["size_out_of_range"]


def build(firmen: list, anzeigen: list) -> Any:
    args = ", ".join(json.dumps(x, ensure_ascii=False) for x in (firmen, anzeigen, []))
    return run_node(LIB + f"\nreturn buildLeadRows({args}, {{ now: {json.dumps(NOW)} }});")


def test_lead_build_reads_size_from_stored_ad_text() -> None:
    firma = {
        "id": "recF1",
        "Name": "TEST Muster GmbH",
        "Firmen-Schlüssel": "testmuster",
        "Abgleich": "ok",
    }
    ad = {
        "id": "recA1",
        "Quelle": "stepstone",
        "Titel": "Kfz-Mechatroniker (m/w/d)",
        "URL": "https://example.test/recA1",
        "Veröffentlicht am": "2026-11-25",
        "Abgerufen am": "2026-11-30T09:00:00+01:00",
        "Zuletzt gesehen": "2026-11-30T09:00:00+01:00",
        "Online": True,
        "Sprache": "de",
        "Kontakt Telefon": "030 0000001",
        "Firma": ["recF1"],
        "Anzeigentext": "Wir vereinen 18 Standorte mit über 1.100 Mitarbeitern unter einem Dach.",
    }
    lead = build([firma], [ad])["create"][0]
    assert lead["Eligibility Status"] == "needs_review"
    assert lead["Eligibility Gründe"] == "size_in_ad_text_above_max"
    assert lead["Wählbar"] is False
    small = dict(ad, Anzeigentext="Wir sind ein Team von 20 Mitarbeitern.")
    assert build([firma], [small])["create"][0]["Eligibility Status"] == "eligible"
    without = {k: v for k, v in ad.items() if k != "Anzeigentext"}
    assert build([firma], [without])["create"][0]["Eligibility Status"] == "eligible"


# #494, Stichprobe 2026-12-18 (53 Erkennungen aus echten TheirStack-Anzeigen, von Hand gelesen):
# 9 waren falsch. Die Formen sind hier mit fiktiven Daten nachgebaut.
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Ansprechpartner/-in: Petra Muster Hans-Sachs-Str. 119-129, "
            "12345 Musterstadt Tel. 0123 456789",
            "Petra Muster",
        ),
        (
            "## **Ansprechperson:** ### **Herr Max Beispiel** Geschäftsführer "
            "**Fragen vorab?** bewerbung@muster.de",
            "Herr Max Beispiel",
        ),
        (
            "**Ihre persönliche Ansprechpartnerin:** Frau Erika Muster "
            "#### **Über uns** Wir von Muster",
            "Frau Erika Muster",
        ),
        (
            "Rückfragen beantwortet Ihnen gerne Frau Erika Muster von der "
            "Personalabteilung unter 0123 456789.",
            "Frau Erika Muster",
        ),
    ],
)
def test_contact_without_trailing_address_role_or_filler(text: str, expected: str) -> None:
    assert contact(text, "Muster GmbH") == expected


@pytest.mark.parametrize(
    "text",
    [
        "**Kontakt und Fragen**\n\n**Name Vorname - Funktion Bereich**\n\n"
        "Telefonnummer: +49 231 1234-5678\n\n**Über uns**",
        "## **Deine** **Ansprechpartnerin**\n\n**Filiale Musterstadt**\n\n"
        "E-Mail: personal@muster.de  \nTel.: 012345678900",
        "**Kontakt** Familienzentrum Musterschule Tel. 0123 456789",
    ],
)
def test_contact_placeholder_branch_or_school_is_no_person(text: str) -> None:
    assert contact(text, "Muster GmbH") == ""


# Graphify zu PR #548: Die Straße zählt nur direkt hinter dem Namen, nicht derselbe Name anderswo
# in der Anzeige oder als Ende eines längeren Straßennamens.
@pytest.mark.parametrize(
    "text",
    [
        "Ansprechpartnerin: Frau Anna Bach, Tel. 0123 456789. "
        "Firmensitz: Seebach Strasse 3, 12345 Ort",
        "Ansprechpartnerin: Frau Anna Bach, Tel. 0123 456789. Firmensitz: Bach-Str. 3, 12345 Ort",
    ],
)
def test_contact_keeps_surname_when_a_street_elsewhere_shares_it(text: str) -> None:
    assert contact(text, "Muster GmbH") == "Frau Anna Bach"


def test_contact_without_salutation_needs_two_words_after_street_cut() -> None:
    text = "Ihre Bewerbung an:\nAnna Muster Str. 7, 12345 Musterstadt\nTel. 0123 456789"
    # Ohne Anrede braucht es Vor- und Nachname; der Pfad hier findet keinen sicheren Namen.
    assert contact(text, "Muster GmbH") == ""


def test_contact_keeps_last_word_when_street_is_on_the_next_line() -> None:
    text = "Ihre Ansprechpartnerin:\nFrau Anna Maria Muster\nStraße 5, 12345 Ort\nTel. 0123 456789"
    assert contact(text, "Muster GmbH") == "Frau Anna Maria Muster"


def test_contact_bare_place_word_can_be_a_surname() -> None:
    text = "Ansprechpartner: Herr Max Schule, Tel. 0123 456789"
    assert contact(text, "Muster GmbH") == "Herr Max Schule"


def test_contact_keeps_full_name_when_a_street_elsewhere_has_the_same_name() -> None:
    # Fiktive Daten. Eine Straße mit dem vollen Namen an anderer Stelle
    # kürzt den Kontakt nicht (Graphify, PR #548).
    text = (
        "Ansprechpartnerin: Frau Anna Maria Muster, Tel. 0123 456789.\n"
        "Unser Standort: Anna Maria Muster Straße 3, 12345 Musterstadt"
    )
    assert contact(text, "Muster GmbH") == "Frau Anna Maria Muster"


def test_clean_contact_name_drops_a_street_of_several_words() -> None:
    # Fiktive Daten. "Hans Sachs Straße" ist die Straße, nicht der Name (Graphify, PR #548).
    assert call('cleanContactName("Anna Muster Hans Sachs Straße 7")') == "Anna Muster"
    assert call('cleanContactName("Frau Anna Muster Hans Sachs Straße 7")') == "Frau Anna Muster"
    # Ein Name ohne weiteres Wort vor der Straße bleibt ganz (Graphify, PR #548, vierte Runde).
    assert call('cleanContactName("Petra Muster Str. 7")') == "Petra Muster"
    assert call('cleanContactName("Frau Muster Straße 5")') == "Frau Muster"
    assert call('cleanContactName("Anna Muster Hans-Sachs-Straße, 7")') == "Anna Muster"


def test_clean_contact_name_keeps_first_names_and_one_surname_before_a_street() -> None:
    # Fiktive Daten. Vor einer Straße aus mehreren Wörtern bleiben die Vornamen und ein Nachname
    # (Graphify, PR #548, dritte Runde).
    assert call('cleanContactName("Frau Anna Maria Muster Hans-Sachs Str. 7")') == (
        "Frau Anna Maria Muster"
    )
    assert call('cleanContactName("Max Anna Muster Hans Str. 7")') == "Max Anna Muster"
    assert call('cleanContactName("Herr Muster Hans-Sachs Str. 7")') == "Herr Muster"


def test_clean_contact_name_comma_ends_the_name_before_a_street() -> None:
    # Fiktive Daten. Ein Komma trennt den Namen von der Adresse (Graphify, PR #548, dritte Runde).
    assert call('cleanContactName("Frau Anna Muster, Straße 5")') == "Frau Anna Muster"
    assert call('cleanContactName("Anna Muster, Hans Sachs Straße 7")') == "Anna Muster"
    assert call('cleanContactName("Anna, Muster Straße 5")') == "Anna"
    text = "Ansprechpartnerin: Frau Anna Muster, Straße 5, 12345 Musterstadt, Tel. 0123 456789"
    assert contact(text, "Muster GmbH") == "Frau Anna Muster"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Fiktive Daten. Vorname + Nachname direkt vor der Straße bleiben ganz
        # (Graphify, PR #548, fünfte Runde).
        (
            "Ansprechpartner: Herr Anna Muster Str. 5, 12345 Ort, Tel. 0123 456789",
            "Herr Anna Muster",
        ),
        (
            "Ansprechpartnerin: Frau Anna Maria Muster Straße 5, 12345 Ort, Tel. 0123 456789",
            "Frau Anna Maria Muster",
        ),
    ],
)
def test_contact_keeps_surname_directly_before_a_street(text: str, expected: str) -> None:
    assert contact(text, "Muster GmbH") == expected
