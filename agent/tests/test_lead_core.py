"""Tests for n8n/workflows/src/lib/lead-core.js (T4). All data fictional."""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import SRC_DIR, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
CTX = {
    "source": "stepstone",
    "fetched_at": "2026-11-30T09:00:00+01:00",
    "provider_run_id": "RUN-TEST-1",
}


def call(expr: str) -> Any:
    return run_node(LIB + "\nreturn " + expr + ";")


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("TEST Müller GmbH", "testmueller"),
        ("TEST Müller GmbH & Co. KG", "testmueller"),
        ("Test Mueller GmbH & Co KG", "testmueller"),
        ("TEST Müller UG (haftungsbeschränkt)", "testmueller"),
        ("TEST Müller e.K.", "testmueller"),
        ("TEST Müller AG", "testmueller"),
        ("TEST Müller Holding GmbH", "testmueller"),
        ("  TEST   Müller\nGmbH ", "testmueller"),
        ("TEST Bau & Plan GmbH", "testbauplan"),
        ("AG", ""),
        ("", ""),
    ],
)
def test_company_key(name: str, key: str) -> None:
    assert call(f"companyKey({js(name)})") == key


@pytest.mark.parametrize(
    ("raw", "e164"),
    [
        ("030 0000001", "+49300000001"),
        ("+49 (0) 30 / 000 0001", "+49300000001"),
        ("0049 30 0000001", "+49300000001"),
        ("abc", ""),
        ("", ""),
    ],
)
def test_norm_phone(raw: str, e164: str) -> None:
    assert call(f"normPhone({js(raw)})") == e164


def test_norm_domain_ignores_job_boards() -> None:
    assert (
        call('normDomain("https://www.test-mueller.example.com/karriere")')
        == "test-mueller.example.com"
    )
    assert call('normDomain("https://www.stepstone.de/firma/x")') == ""
    assert call('normDomain("")') == ""


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Finanzbuchhalter (m/w/d) für unser Team in Köln", "de"),
        ("Sachbearbeiter Versicherung und Vertrieb", "de"),
        ("Accountant – join our team and grow your skills", "en"),
        ("", ""),
        # #299 (A): ein Umlaut zählt einfach; Ortsname allein macht Englisch nicht deutsch.
        ("Engineer for München team", "en"),
        ("Büro", ""),
        ("Engineer Düsseldorf", ""),
        ("Büro und Verwaltung", "de"),
        ("Manager, Standort Köln", "en"),
    ],
)
def test_detect_language(text: str, lang: str) -> None:
    assert call(f"detectLanguage({js(text)})") == lang


def raw_item(**over: Any) -> dict[str, Any]:
    item = {
        "id": "SS-1",
        "url": "https://www.stepstone.de/stellenangebote--TEST-1",
        "title": "Finanzbuchhalter (m/w/d)",
        "company": "TEST Müller GmbH",
        "description": "Wir suchen für unser Team in Köln einen Buchhalter.",
        "location": "50667 Köln",
        "datePosted": "28.11.2026",
        "contact_phone": "0221 0000001",
        "companyUrl": "https://test-mueller.example.com",
    }
    item.update(over)
    return item


def test_normalize_posting_ok() -> None:
    res = call(f"normalizePosting({js(raw_item())}, {js(CTX)})")
    assert res["errors"] == []
    p = res["posting"]
    assert p["source"] == "stepstone" and p["language"] == "de"
    assert p["company_key"] == "testmueller" and p["legal_form"] == "GmbH"
    assert p["postal_code"] == "50667" and p["published_at"] == "2026-11-28"
    assert p["contact_phone"] == "+492210000001"
    assert p["company_website_domain"] == "test-mueller.example.com"


def test_normalize_posting_rejects_bad_input() -> None:
    bad = raw_item(url="", title="Accountant", description="Join our team and grow your skills")
    res = call(f"normalizePosting({js(bad)}, {js({'source': 'linkedin'})})")
    assert set(res["errors"]) >= {
        "source_not_permitted",
        "source_url_missing",
        "fetched_at_missing",
        "provider_run_id_missing",
        "language_not_de",
    }


def posting(**over: Any) -> dict[str, Any]:
    p = call(f"normalizePosting({js(raw_item())}, {js(CTX)}).posting")
    p.update(over)
    return p


def test_group_companies_merges_across_sources() -> None:
    a = posting()
    b = posting(source="indeed", source_posting_id="IN-9", company_name="TEST Müller GmbH & Co. KG")
    c = posting(
        source="stellenanzeigen",
        source_posting_id="SA-3",
        company_website_domain="",
        postal_code="",
        contact_phone="+492210000001",
    )
    other = posting(
        source_posting_id="SS-2",
        company_name="TEST Anders GmbH",
        company_key="testanders",
        company_website_domain="",
        contact_phone="+492210000099",
    )
    res = call(f"groupCompanies({js([a, b, c, other])}, [])")
    assert len(res) == 2
    mueller = next(x for x in res if x["company_key"] == "testmueller")
    assert sorted(mueller["sources"]) == ["indeed", "stellenanzeigen", "stepstone"]
    assert len(mueller["postings"]) == 3 and mueller["status"] == "ok"


def test_group_companies_matches_existing_and_flags_ambiguous() -> None:
    existing = [
        {
            "id": "recCOMPTEST00001",
            "name": "TEST Müller GmbH",
            "postal_code": "50667",
            "website_domain": "",
        },
        {"id": "recCOMPTEST00002", "name": "TEST Schmidt GmbH", "postal_code": "10115"},
    ]
    same = posting(company_website_domain="")
    namesake = posting(
        source_posting_id="SS-7",
        company_name="TEST Schmidt KG",
        company_key="testschmidt",
        postal_code="80331",
        company_website_domain="",
        contact_phone="",
    )
    res = call(f"groupCompanies({js([same, namesake])}, {js(existing)})")
    hit = next(x for x in res if x["id"] == "recCOMPTEST00001")
    assert hit["existing"] and hit["match"] == "name_plz"
    flagged = next(x for x in res if x["company_key"] == "testschmidt")
    assert flagged["id"] == "" and flagged["status"] == "needs_review"
    assert flagged["needs_review_with"] == "recCOMPTEST00002"


def test_duplicate_posting_counted_once() -> None:
    a = posting()
    res = call(f"groupCompanies({js([a, a])}, [])")
    assert len(res) == 1 and len(res[0]["postings"]) == 1


# ---- T7 signals and score ----

NOW = "2026-11-30T10:00:00+01:00"
TERMS = ["Finanzbuchhalter", "Controller"]


def pst(**over: Any) -> dict[str, Any]:
    p = {
        "source": "stepstone",
        "title": "Finanzbuchhalter (m/w/d)",
        "published_at": "2026-11-25",
        "last_seen_at": "2026-11-29T08:00:00+01:00",
        "online": True,
        "source_url": "https://www.stepstone.de/TEST-1",
        "fetched_at": "2026-11-29T08:00:00+01:00",
        "contact_name": "",
    }
    p.update(over)
    return p


def signals(postings: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    res = call(f"extractSignals({js(postings)}, {js({'now': NOW, 'shortageTerms': TERMS})})")
    return {s["id"]: s for s in res}


def test_single_fresh_posting() -> None:
    s = signals([pst()])
    assert set(s) == {"active_recruiting", "shortage_occupation"}
    assert all(x["kind"] == "fact" and x["evidence"][0]["source_url"] for x in s.values())


def test_multi_platform_and_multiple_openings() -> None:
    s = signals(
        [
            pst(),
            pst(source="indeed", source_url="https://de.indeed.com/TEST-2"),
            pst(title="Controller (w/m/d)", source_url="https://www.stepstone.de/TEST-3"),
        ]
    )
    assert {"multi_platform", "multiple_openings", "active_recruiting"} <= set(s)
    assert "possible_reach_gap" not in s


def test_long_running_single_source_is_inference() -> None:
    s = signals([pst(published_at="2026-10-01")])
    assert s["long_running"]["kind"] == "fact"
    assert s["possible_reach_gap"]["kind"] == "inference"


def test_stale_posting_is_not_active() -> None:
    s = signals(
        [pst(last_seen_at="2026-11-01T08:00:00+01:00", fetched_at="2026-11-01T08:00:00+01:00")]
    )
    assert "active_recruiting" not in s and "long_running" not in s


def test_recurring_title() -> None:
    s = signals(
        [
            pst(published_at="2026-08-01", online=False, source_url="https://www.stepstone.de/OLD"),
            pst(published_at="2026-11-20"),
        ]
    )
    assert "recurring" in s


def test_missing_now_fails_closed() -> None:
    with pytest.raises(RuntimeError):
        call(f"extractSignals({js([pst()])}, {{}})")


def test_score_weights() -> None:
    sig = [
        {"id": i}
        for i in [
            "active_recruiting",
            "multiple_openings",
            "multi_platform",
            "long_running",
            "shortage_occupation",
        ]
    ]
    full = call(f"scoreLead({js(sig)}, {js([pst(contact_name='Anna Test')])})")
    assert full["score"] == 100 and full["version"]
    one = call(f"scoreLead({js([{'id': 'active_recruiting'}])}, [])")
    assert one["score"] == 30 and one["parts"] == ["active_recruiting"]
    assert call("scoreLead([], [])")["score"] == 0


# ---- T8 eligibility ----


@pytest.mark.parametrize(
    ("name", "ids"),
    [
        ("TEST Kanzlei Muster Rechtsanwälte", ["rechtsnah"]),
        ("TEST Steuerberatung Müller", ["rechtsnah"]),
        ("TEST Sparkasse Musterstadt", ["konzern_verbund"]),
        ("Stadt Teststadt", ["oeffentlich"]),
        # #387: "gemeinde" inside a word, "Zweckverband" also after a hyphen
        ("TEST Samtgemeinde Musterheide", ["oeffentlich"]),
        ("TEST Abwasser-Zweckverband Musterland", ["oeffentlich"]),
        ("TEST Zweckverband Wasser Muster", ["oeffentlich"]),
        # #320 decision 2026-12-14: no general hyphen rule
        ("TEST Muster-Stadtwerke Service GmbH", []),
        ("TEST Samtweberei Muster GmbH", []),
        # Graphify an PR #388: nur am Wortanfang oder nach einem Bindestrich
        ("TEST Gesamtgemeinde Services GmbH", []),
        ("TEST Zweckverbandstechnik GmbH", ["oeffentlich"]),
        ("TEST Personaldienstleistungen GmbH", ["personaldienstleister"]),
        ("TEST Zeitarbeit Nord GmbH", ["personaldienstleister"]),
        ("TEST Muster Maschinenbau GmbH", []),
        ("TEST Pflegedienst Sonnenschein gGmbH", []),
    ],
)
def test_detect_exclusions(name: str, ids: list[str]) -> None:
    assert call(f"detectExclusions({js(name)})") == ids


@pytest.mark.parametrize(
    ("hint", "rng"),
    [
        ("50-249 Mitarbeiter", {"min": 50, "max": 249}),
        ("10 bis 49", {"min": 10, "max": 49}),
        ("über 1.000", {"min": 1000, "max": None}),
        ("", None),
    ],
)
def test_parse_size(hint: str, rng: Any) -> None:
    assert call(f"parseSize({js(hint)})") == rng  # Infinity → null in JSON


def elig(lead=None, company=None, postings=None, sigs=None, now=NOW) -> dict[str, Any]:
    lead = {"phone_from_ad": "+492210000001", "status": "new"} | (lead or {})
    company = {"name": "TEST Muster GmbH", "size_hint": "", "match_status": "ok"} | (company or {})
    postings = postings if postings is not None else [pst(language="de")]
    sigs = sigs if sigs is not None else [{"id": "active_recruiting"}]
    return call(
        f"evaluateEligibility({js(lead)}, {js(company)}, {js(postings)}, "
        f"{js(sigs)}, {js({'now': now})})"
    )


def test_eligible_happy_path() -> None:
    r = elig()
    assert r["status"] == "eligible" and r["reasons"] == []
    assert r["legal_basis"] == "uwg7_b2b_presumed_consent_job_ad" and r["version"]


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"lead": {"phone_from_ad": ""}}, "no_phone_from_ad"),
        ({"lead": {"dnc": True}}, "dnc"),
        ({"company": {"dnc": True}}, "dnc"),
        ({"lead": {"status": "no_fit"}}, "previously_objected"),
        ({"lead": {"next_step": "no_interest"}}, "previously_objected"),
        ({"company": {"name": "TEST Notariat Muster"}}, "excluded_rechtsnah"),
        ({"company": {"exclusions": ["oeffentlich"]}}, "excluded_oeffentlich"),
        ({"company": {"posting_count": 10}}, "excluded_zu_viele_anzeigen"),
        ({"company": {"size_hint": "250-499"}}, "size_out_of_range"),
        ({"company": {"size_hint": "1-9"}}, "size_out_of_range"),
        ({"postings": []}, "no_posting"),
        ({"postings": [pst(language="en")]}, "language_not_de"),
        ({"postings": [pst(language="de", source="linkedin")]}, "source_not_permitted"),
        (
            {"postings": [pst(language="de", last_seen_at="2026-10-01T08:00:00+01:00")]},
            "data_too_old",
        ),
        ({"sigs": []}, "not_active_recruiting"),
    ],
)
def test_blocked_reasons(kwargs: dict[str, Any], reason: str) -> None:
    r = elig(**kwargs)
    assert r["status"] == "blocked" and reason in r["reasons"] and r["legal_basis"] == ""


def test_unknown_size_is_kept() -> None:
    assert elig(company={"size_hint": "k.A."})["status"] == "eligible"


def test_needs_review_company_match() -> None:
    r = elig(company={"match_status": "needs_review"})
    assert r["status"] == "needs_review" and r["legal_basis"] == ""


def test_missing_now_blocks() -> None:
    r = elig(now="")
    assert r["status"] == "blocked" and r["reasons"][0].startswith("error_")


# ---- T10 routing ----


@pytest.mark.parametrize(
    ("sources", "signals", "expected"),
    [
        (["stepstone", "indeed"], [], "multi_source_v1"),
        (["stepstone"], ["multi_platform"], "multi_source_v1"),
        (["careerpage"], ["career_page_direct"], "career_page_v1"),
        (["stepstone"], [], "stepstone_v1"),
        (["indeed"], [], "indeed_v1"),
        (["meinestadt"], [], "regional_v1"),
        (["stellenanzeigen"], [], "jobboard_generic_v1"),
        ([], [], "default_v1"),
        (["unbekannt"], [], "default_v1"),
    ],
)
def test_route_strategy(sources: list[str], signals: list[str], expected: str) -> None:
    r = call(f"routeStrategy({js(sources)}, {js(signals)})")
    assert r["strategy_id"] == expected and r["rule"] and r["version"]


def test_strategy_ids_match_agent() -> None:
    from stepsales_agent.call_context import STRATEGIES as PARSED
    from stepsales_agent.strategies import STRATEGIES as TEXTS

    ids = set(call("STRATEGY_IDS"))
    assert ids == set(PARSED) == set(TEXTS)


# ---- OPEN_ITEMS F1–F4 (Funde aus dem ersten Testlauf 2026-12-01; Namen fiktiv) ----

BLOCK = {
    "personaldienstleister": ["DIS AG", "Randstad"],
    "konzern_verbund": ["Deutsche Bahn", "EDEKA"],
}


@pytest.mark.parametrize(
    ("name", "titles", "expected"),
    [
        ("TEST Muster & Partner PartGmbB", [], ["rechtsnah"]),  # F1
        ("TEST Muster Partnerschaftsgesellschaft", [], ["rechtsnah"]),
        ("TEST Muster GmbH", ["Steuerfachangestellte/r (m/w/d)"], ["rechtsnah"]),  # F1 per Titel
        ("TEST Muster GmbH", ["Finanzbuchhalter (m/w/d)"], []),
        ("DIS AG Germany", [], ["personaldienstleister"]),  # F3
        ("Deutsche Bahn AG", [], ["konzern_verbund"]),
        ("EDEKA Südwest Stiftung & Co. KG", [], ["konzern_verbund"]),
        ("TEST Disco GmbH", [], []),  # kein Teilwort-Treffer
    ],
)
def test_detect_exclusions_with_titles_and_blocklist(
    name: str, titles: list[str], expected: list[str]
) -> None:
    assert call(f"detectExclusions({js(name)}, {js(titles)}, {js(BLOCK)})") == expected


def test_detect_exclusions_without_blocklist_still_works() -> None:
    assert call('detectExclusions("TEST Steuerberatung Müller")') == ["rechtsnah"]


def test_large_legal_form_without_size_needs_review() -> None:  # F2
    r = elig(company={"name": "TEST Muster AG", "legal_form": "AG"})
    assert r["status"] == "needs_review"
    assert r["reasons"] == ["large_legal_form_unknown_size"]
    assert elig(company={"name": "TEST Muster SE", "size_hint": "50-249"})["status"] == "eligible"
    assert elig(company={"name": "TEST Muster GmbH"})["status"] == "eligible"


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("Herr Tollkötter Siegenbeckstr", "Herr Tollkötter"),  # F4
        ("Frau Anna Test Hauptstraße 5", "Frau Anna Test"),
        ("Herr Max Test", "Herr Max Test"),
        ("Herr", ""),
        ("", ""),
    ],
)
def test_clean_contact_name(raw: str, clean: str) -> None:
    assert call(f"cleanContactName({js(raw)})") == clean


def test_stellenanzeigen_contact_is_cleaned() -> None:
    item = {
        "id": "SA-9",
        "source_url": "https://www.stellenanzeigen.de/job/TEST-9",
        "title": "Bilanzbuchhalter (m/w/d)",
        "company": "TEST Muster GmbH",
        "contact_salutation": "Herr",
        "contact_firstname": "Test",
        "contact_lastname": "Musterstr",
    }
    assert call(f"mapApifyItem('stellenanzeigen', {js(item)}).contact_name") == "Herr Test"


def test_same_name_both_without_plz_is_same_company() -> None:
    # Fund aus dem 2. Testlauf: gleiche Firma ohne PLZ/Telefon/Domain wurde doppelt angelegt.
    existing = [{"id": "recCOMPTEST00009", "name": "TEST Mesa GmbH", "postal_code": ""}]
    p = posting(
        company_name="TEST Mesa GmbH",
        company_key="testmesa",
        postal_code="",
        company_website_domain="",
        contact_phone="",
    )
    res = call(f"groupCompanies({js([p])}, {js(existing)})")
    assert len(res) == 1
    assert res[0]["id"] == "recCOMPTEST00009" and res[0]["match"] == "name_no_plz"
    assert res[0]["status"] == "ok"


def test_same_name_different_plz_still_needs_review() -> None:
    existing = [{"id": "recCOMPTEST00009", "name": "TEST Mesa GmbH", "postal_code": "79853"}]
    p = posting(
        company_name="TEST Mesa GmbH",
        company_key="testmesa",
        postal_code="",
        company_website_domain="",
        contact_phone="",
    )
    res = call(f"groupCompanies({js([p])}, {js(existing)})")
    assert res[0]["id"] == "" and res[0]["status"] == "needs_review"


# ---- #149: Anzeigentext, Anschrift, Domain aus der E-Mail-Adresse ----


def test_clean_multiline_keeps_line_breaks() -> None:
    raw = "Wir suchen Sie.\r\n\r\n\r\n  Ihre   Aufgaben:\n- Buchen​\n\n"
    assert call(f"cleanMultiline({js(raw)})") == "Wir suchen Sie.\n\nIhre Aufgaben:\n- Buchen"


@pytest.mark.parametrize(
    ("email", "domain"),
    [
        ("Frau.Test@Test-Mueller.example.com", "test-mueller.example.com"),
        ("bewerbung@www.test-mueller.example.com", "test-mueller.example.com"),
        ("test.person@gmail.com", ""),
        ("test.person@gmx.de", ""),
        ("test.person@t-online.de", ""),
        ("jobs@stepstone.de", ""),
        ("kein-at-zeichen", ""),
        ("", ""),
    ],
)
def test_email_domain(email: str, domain: str) -> None:
    assert call(f"emailDomain({js(email)})") == domain


@pytest.mark.parametrize(
    ("text", "street", "plz", "city"),
    [
        ("50667 Köln", "", "50667", "Köln"),
        ("Teststraße 14 50667 Köln", "Teststraße 14", "50667", "Köln"),
        ("Teststraße 50667 Köln", "Teststraße", "50667", "Köln"),
        ("Testweg 1, 26632 Testdorf Riepe, Deutschland", "Testweg 1", "26632", "Testdorf Riepe"),
        ("Köln, Deutschland", "", "", "Köln"),
        ("50735 Köln - Niehl", "", "50735", "Köln - Niehl"),
        (
            "Teststr. 71Teststr. 71 10961 Berlin, 10961 Berlin, Deutschland",
            "Teststr. 71",
            "10961",
            "Berlin",
        ),
        ("", "", "", ""),
    ],
)
def test_parse_address(text: str, street: str, plz: str, city: str) -> None:
    res = call(f"parseAddress({js(text)})")
    assert (res["street"], res["postal_code"], res["city"]) == (street, plz, city)


def test_normalize_posting_keeps_text_and_address() -> None:
    item = raw_item(
        description="Wir suchen in Köln einen Buchhalter.\n\nIhre Aufgaben:\n- Buchen",
        location="Teststraße 14, 50667 Köln, Deutschland",
        company_address="Testallee 2, Köln",
    )
    p = call(f"normalizePosting({js(item)}, {js(CTX)}).posting")
    assert p["posting_text"].count("\n") == 3
    assert p["address_text"] == "Teststraße 14, 50667 Köln, Deutschland"
    assert p["address_street"] == "Teststraße 14" and p["postal_code"] == "50667"
    assert p["company_address_text"] == "Testallee 2, Köln"


def test_normalize_posting_caps_text_length() -> None:
    item = raw_item(description="Wir suchen und bieten. " * 6000)
    p = call(f"normalizePosting({js(item)}, {js(CTX)}).posting")
    assert len(p["posting_text"]) == 95000


def test_email_domain_only_fills_when_no_website() -> None:
    with_site = raw_item(contact_email="jobs@andere-domain.example.org")
    p = call(f"normalizePosting({js(with_site)}, {js(CTX)}).posting")
    assert p["company_website_domain"] == "test-mueller.example.com"
    assert p["company_email_domain"] == "andere-domain.example.org"
    no_site = raw_item(companyUrl="", contact_email="jobs@test-mueller.example.com")
    p = call(f"normalizePosting({js(no_site)}, {js(CTX)}).posting")
    assert (
        p["company_website_domain"] == ""
        and p["company_email_domain"] == "test-mueller.example.com"
    )


def test_map_apify_item_passes_address_fields() -> None:
    sa = {
        "id": "SA-1",
        "source_url": "https://www.stellenanzeigen.de/job/TEST-1",
        "title": "Buchhalter (m/w/d)",
        "company": "TEST Muster GmbH",
        "work_address": "Teststraße 14 50667 Köln",
        "location": "Köln, Nordrhein-Westfalen",
    }
    assert call(f"mapApifyItem('stellenanzeigen', {js(sa)}).location") == "Teststraße 14 50667 Köln"
    ss = {
        "id": 1,
        "url": "https://www.stepstone.de/stellenangebote--TEST-1",
        "title": "Buchhalter (m/w/d)",
        "company": {"name": "TEST Muster GmbH", "address": "Testallee 2, Köln"},
        "location": {"location": "Köln", "addressText": "Testweg 1, 50667 Köln, Deutschland"},
    }
    res = call(f"mapApifyItem('stepstone', {js(ss)})")
    assert res["location"] == "Testweg 1, 50667 Köln, Deutschland"
    assert res["company_address"] == "Testallee 2, Köln"


def test_email_domain_never_merges_companies() -> None:
    # Ein Personaldienstleister schreibt für zwei verschiedene Firmen mit derselben E-Mail-Domain.
    a = posting(
        company_website_domain="", company_email_domain="vermittler.example.org", contact_phone=""
    )
    b = posting(
        company_name="TEST Andere AG",
        company_key="testandere",
        postal_code="10115",
        company_website_domain="",
        company_email_domain="vermittler.example.org",
        contact_phone="",
        source_posting_id="SS-2",
    )
    res = call(f"groupCompanies({js([a, b])}, [])")
    assert len(res) == 2
    assert all(c["website_domain"] == "vermittler.example.org" for c in res)
    assert all(c["website_domain_source"] == "email" for c in res)


def test_existing_email_derived_domain_is_not_a_match_key() -> None:
    existing = [
        {
            "id": "recCOMPTEST00010",
            "name": "TEST Erste GmbH",
            "postal_code": "10115",
            "website_domain": "vermittler.example.org",
            "website_domain_source": "email",
        }
    ]
    p = posting(company_website_domain="vermittler.example.org", contact_phone="")
    res = call(f"groupCompanies({js([p])}, {js(existing)})")
    assert res[0]["id"] == "" and res[0]["match"] == "new"
    assert res[0]["website_domain_source"] == "website"


def test_real_website_wins_over_email_domain() -> None:
    p = posting(company_email_domain="andere-domain.example.org")
    res = call(f"groupCompanies({js([p])}, [])")
    assert res[0]["website_domain"] == "test-mueller.example.com"
    assert res[0]["website_domain_source"] == "website"


def test_company_street_only_with_matching_postal_code() -> None:
    a = posting(address_street="Teststraße 14", company_address_text="Testallee 2, Köln")
    res = call(f"groupCompanies({js([a])}, [])")
    assert res[0]["street"] == "Teststraße 14" and res[0]["postal_code"] == "50667"
    assert res[0]["company_address_text"] == "Testallee 2, Köln"
    # Bestehende Firma mit anderer PLZ (über die Domain gefunden): Straße passt nicht zur PLZ.
    existing = [
        {
            "id": "recCOMPTEST00011",
            "name": "TEST Müller GmbH",
            "postal_code": "10115",
            "website_domain": "test-mueller.example.com",
        }
    ]
    res = call(f"groupCompanies({js([a])}, {js(existing)})")
    assert res[0]["id"] == "recCOMPTEST00011" and res[0]["street"] == ""


# ---- #253: TheirStack als Lieferant (ADR-0030). Alle Datensätze fiktiv. ----

TS_CTX = {"fetched_at": "2026-12-10T09:00:00+01:00", "provider_run_id": "TS-RUN-TEST-1"}


def ts_item(**over: Any) -> dict[str, Any]:
    item = {
        "id": 900001,
        "job_title": "Finanzbuchhalter (m/w/d)",
        "url": "https://de.indeed.com/viewjob?jk=TESTFIKTIV01",
        "source_url": "https://de.indeed.com/viewjob?jk=TESTFIKTIV01",
        "final_url": None,
        "date_posted": "2026-12-05",
        "discovered_at": "2026-12-05T08:00:00",
        "company": "TEST Müller GmbH",
        "company_domain": "test-mueller.example.com",
        "location": "Köln",
        "postal_code": "50667",
        "description": (
            "Wir suchen für unser Team in Köln einen Buchhalter.\n\n"
            "Rückfragen unter Telefon 0221 0000001."
        ),
        "closed_at": None,
        "hiring_team": [],
        "company_object": {
            "name": "TEST Müller GmbH",
            "domain": "test-mueller.example.com",
            "employee_count": 120,
            "num_jobs_last_30_days": 2,
            "is_recruiting_agency": False,
        },
    }
    item.update(over)
    return item


def ts_map(item: dict[str, Any], opts: dict[str, Any] | None = None) -> dict[str, Any]:
    return call(f"mapTheirStackItem({js(item)}, {js(opts or {})})")


def ts_posting(item: dict[str, Any], opts: dict[str, Any] | None = None) -> dict[str, Any]:
    """Adapter und normalizePosting hintereinander, wie im Import-Workflow."""
    return call(
        f"(() => {{ const m = mapTheirStackItem({js(item)}, {js(opts or {})});"
        f" const ctx = Object.assign({{ source: m.source }}, {js(TS_CTX)});"
        " const r = normalizePosting(m.item, ctx);"
        " return { posting: r.posting, errors: m.errors.concat(r.errors), extra: m.extra }; })()"
    )


def test_theirstack_item_maps_to_posting() -> None:
    res = ts_posting(ts_item())
    assert res["errors"] == []
    p = res["posting"]
    assert p["source"] == "indeed"
    assert p["source_posting_id"] == "ts-900001"
    assert p["source_url"] == "https://de.indeed.com/viewjob?jk=TESTFIKTIV01"
    assert p["title"] == "Finanzbuchhalter (m/w/d)" and p["language"] == "de"
    assert p["company_name"] == "TEST Müller GmbH" and p["company_key"] == "testmueller"
    assert p["published_at"] == "2026-12-05"
    assert p["postal_code"] == "50667" and p["location_city"] == "Köln"
    assert "Rückfragen unter Telefon" in p["posting_text"]
    assert res["extra"]["provider"] == "theirstack"
    assert res["extra"]["fundort_host"] == "de.indeed.com"
    assert res["extra"]["online"] is True


@pytest.mark.parametrize(
    ("source_url", "portal"),
    [
        ("https://de.indeed.com/viewjob?jk=TESTFIKTIV01", "indeed"),
        ("https://www.indeed.com/viewjob?jk=TESTFIKTIV02", "indeed"),
        ("https://www.stepstone.de/stellenangebote--TEST-1", "stepstone"),
        ("https://www.stellenanzeigen.de/job/test-fiktiv-1/", "stellenanzeigen"),
        ("https://www.arbeitsagentur.de/jobsuche/jobdetail/TEST-1", ""),
        ("https://karriere.test-mueller.example.com/jobs/1", ""),
    ],
)
def test_theirstack_portal_comes_from_where_the_ad_was_found(source_url: str, portal: str) -> None:
    assert ts_map(ts_item(source_url=source_url, url=source_url))["source"] == portal


@pytest.mark.parametrize(
    ("over", "original"),
    [
        (
            {"final_url": "https://karriere.firma.example/jobs/1"},
            "https://karriere.firma.example/jobs/1",
        ),
        ({"url": "https://firma.jobs.personio.de/job/1"}, "https://firma.jobs.personio.de/job/1"),
        # die Seite der Firma vor der Adresse der Anzeige
        (
            {"url": "https://a.example/1", "final_url": "https://b.example/2"},
            "https://b.example/2",
        ),
        ({}, ""),  # nur die Adresse auf dem Portal: steht schon in „URL“
        ({"final_url": "https://www.stepstone.de/job/1"}, ""),
        ({"final_url": "https://www.linkedin.com/jobs/view/1"}, ""),
        ({"final_url": "https://app.theirstack.com/jobs/1"}, ""),
        (
            {"final_url": "https://www.stepstone.de/1", "url": "https://a.example/1"},
            "https://a.example/1",
        ),
        ({"final_url": "javascript:alert(1)"}, ""),
        ({"final_url": "https://a.example/" + "x" * 2000}, ""),
    ],
)
def test_theirstack_original_url_is_the_companys_own_page(over: dict, original: str) -> None:
    res = ts_posting(ts_item(**over))
    assert res["extra"]["original_url"] == original
    assert res["posting"]["source"] == "indeed"
    assert res["posting"]["source_url"] == "https://de.indeed.com/viewjob?jk=TESTFIKTIV01"


def test_theirstack_portal_falls_back_to_url_without_source_url() -> None:
    item = ts_item(source_url=None, url="https://www.stepstone.de/stellenangebote--TEST-2")
    assert ts_map(item)["source"] == "stepstone"


def test_theirstack_unknown_fundort_is_rejected() -> None:
    url = "https://www.arbeitsagentur.de/jobsuche/jobdetail/TEST-1"
    res = ts_posting(ts_item(source_url=url, url=url))
    assert "source_not_permitted" in res["errors"]


def test_theirstack_linkedin_ad_is_rejected() -> None:
    url = "https://www.linkedin.com/jobs/view/0000000001"
    res = ts_posting(ts_item(source_url=url, url=url))
    assert "linkedin_excluded" in res["errors"] and res["posting"]["source"] == ""


def test_theirstack_fundort_not_allowed_for_campaign() -> None:
    url = "https://www.stepstone.de/stellenangebote--TEST-1"
    item = ts_item(source_url=url, url=url)
    assert "fundort_not_allowed" in ts_map(item, {"allowedSources": ["indeed"]})["errors"]
    assert ts_map(item, {"allowedSources": ["indeed", "stepstone"]})["errors"] == []
    # Ohne Liste entscheidet nur SOURCES.
    assert ts_map(item)["errors"] == []


def test_theirstack_phone_only_from_ad_text() -> None:
    assert ts_posting(ts_item())["posting"]["contact_phone"] == "+492210000001"
    no_phone = ts_item(description="Wir suchen für unser Team in Köln einen Buchhalter.")
    assert ts_posting(no_phone)["posting"]["contact_phone"] == ""


# ---- #306: E-Mail aus dem Anzeigentext, Anzeigen von Sammelportalen (2026-12-10) ----

TS_AGGREGATOR = "https://jobs.sammelportal.example.com/anzeige/TEST-1"


@pytest.mark.parametrize(
    ("text", "emails"),
    [
        ("Kein Kontakt genannt.", []),
        ("Mail: Jobs@Test-Mueller.example.com.", ["jobs@test-mueller.example.com"]),
        (
            "a@test.example.com oder b@test.example.com, nochmal A@test.example.com",
            ["a@test.example.com", "b@test.example.com"],
        ),
        (
            "vorname.nachname+jobs@sub.test-firma.example.com",
            ["vorname.nachname+jobs@sub.test-firma.example.com"],
        ),
        # Dateinamen von Bildern sind keine Adressen.
        ("Logo: bild@2x.png, icon@3x.jpg, banner@2x.webp", []),
        ("E-Mail:info@test.example.com;Telefon 0221 0000001", ["info@test.example.com"]),
        # Graphify (PR #344): Umlaute gehören zur Adresse; sie wird nie verkürzt gespeichert.
        ("Kontakt: Müller@test-firma.example.com", ["müller@test-firma.example.com"]),
        ("Kontakt: jörg.größe@test-firma.example.com", ["jörg.größe@test-firma.example.com"]),
        ("Kontakt: rené@test-firma.example.com", ["rené@test-firma.example.com"]),
        ("Kontakt: info@müller-bau.example.com", ["info@müller-bau.example.com"]),
        # Mehr als 64 Zeichen vor dem @ sind keine Adresse; auch dann wird nichts verkürzt.
        ("x" * 70 + "@test.example.com", []),
        ("x" * 64 + "@test.example.com", ["x" * 64 + "@test.example.com"]),
        # Rechts endet die Adresse mit dem letzten Buchstaben ihrer Endung (eine Endung hat nur
        # Buchstaben). Was ohne Leerzeichen folgt, gehört zum Text. Bewusst so (Graphify, PR #344,
        # 3. Prüfung): Eine Grenze nach rechts würde diese Adressen ganz verwerfen.
        ("Mail an max@test-firma.example.com-Team", ["max@test-firma.example.com"]),
        ("Bewerbung: jobs@test-firma.example.com_2026", ["jobs@test-firma.example.com"]),
        ("Kontakt (jobs@test-firma.example.com)/Telefon", ["jobs@test-firma.example.com"]),
        # Endung in Punycode-Schreibweise: ganz, nicht bei „xn“ abgeschnitten (4. Prüfung)
        ("Kontakt: info@test-firma.xn--p1ai.", ["info@test-firma.xn--p1ai"]),
        ("Kontakt: info@test-firma.xn--80asehdb", ["info@test-firma.xn--80asehdb"]),
        # Satzende ohne Leerzeichen: das nächste Wort gehört nicht zur Adresse (5. Prüfung)
        ("Schreiben Sie an max@test-firma.de.Wir freuen uns", ["max@test-firma.de"]),
        (
            "An bewerbung@test-firma.example.com.Bitte mit Lebenslauf",
            ["bewerbung@test-firma.example.com"],
        ),
        # ... aber eine groß geschriebene Endung nach einem Firmennamen bleibt Teil der Adresse
        ("Kontakt: Info@Jobs.Test-Firma.De", ["info@jobs.test-firma.de"]),
        ("Kontakt: info@jobs.test-firma.De", ["info@jobs.test-firma.de"]),
        ("Kontakt: info@test-firma.co.Uk", ["info@test-firma.co.uk"]),
        # Wort ohne Punkt direkt an der Endung: am Wechsel von klein zu groß endet sie (6. Prüfung)
        ("Schreiben Sie an max@test-firma.deWir freuen uns", ["max@test-firma.de"]),
        (
            "An bewerbung@test-firma.example.comBitte mit Lebenslauf",
            ["bewerbung@test-firma.example.com"],
        ),
        # ... eine ganz groß oder mit großem Anfang geschriebene Endung bleibt
        ("Kontakt: INFO@TEST-FIRMA.DE", ["info@test-firma.de"]),
        ("Kontakt: info@test-firma.De", ["info@test-firma.de"]),
    ],
)
def test_emails_in_text(text: str, emails: list[str]) -> None:
    assert call(f"emailsInText({js(text)})") == emails


def test_emails_in_text_stays_fast_on_long_unbroken_text() -> None:
    """Graphify (PR #344): ein langer Text ohne Leerzeichen darf den Lauf nicht aufhalten.

    Die Grenze ist bewusst weit: Die Suche braucht für diesen Text wenige Millisekunden, die
    frühere Fassung (jede Stelle neu von vorn) brauchte dafür über 30 Sekunden. Eine langsame
    oder belastete Maschine lässt den Test deshalb nicht scheitern.
    """
    blob = "a" * 200000
    res = call(
        f"(() => {{ const t = {js(blob)} + ' personal@test.example.com ' + {js(blob)};"
        " const t0 = Date.now(); const found = emailsInText(t);"
        " return { found, ms: Date.now() - t0 }; })()"
    )
    assert res["found"] == ["personal@test.example.com"]
    assert res["ms"] < 5000, res["ms"]


def test_theirstack_email_with_umlaut_is_stored_whole() -> None:
    text = (
        "Wir suchen für unser Team in Köln einen Buchhalter.\n"
        "Kontakt: müller@test-mueller.example.com"
    )
    p = ts_posting(ts_item(description=text))["posting"]
    assert p["contact_email"] == "müller@test-mueller.example.com"
    assert p["company_email_domain"] == "test-mueller.example.com"


def test_theirstack_email_only_from_ad_text() -> None:
    text = (
        "Wir suchen für unser Team in Köln einen Buchhalter.\n\n"
        "Rückfragen unter Telefon 0221 0000001.\n"
        "Ihre Bewerbung an Bewerbung@Test-Mueller.example.com"
    )
    p = ts_posting(ts_item(description=text))["posting"]
    assert p["contact_email"] == "bewerbung@test-mueller.example.com"
    assert p["company_email_domain"] == "test-mueller.example.com"
    # Ohne Adresse im Text bleibt das Feld leer; nichts kommt aus der TheirStack-Datenbank.
    plain = ts_posting(ts_item())["posting"]
    assert plain["contact_email"] == "" and plain["company_email_domain"] == ""


def test_theirstack_email_takes_the_first_address_like_the_phone() -> None:
    text = (
        "Wir suchen für unser Team in Köln einen Buchhalter.\n"
        "Fragen an personal@test-mueller.example.com, Bewerbung an jobs@test-mueller.example.com."
    )
    assert (
        ts_posting(ts_item(description=text))["posting"]["contact_email"]
        == "personal@test-mueller.example.com"
    )


@pytest.mark.parametrize(
    "skipped",
    [
        "noreply@test-mueller.example.com",
        "no-reply@test-mueller.example.com",
        "donotreply@test-mueller.example.com",
        "datenschutz@test-mueller.example.com",
        "Datenschutzbeauftragter@test-mueller.example.com",
        "dsb@test-mueller.example.com",
        "privacy@test-mueller.example.com",
    ],
)
def test_theirstack_email_skips_addresses_that_take_no_offer(skipped: str) -> None:
    base = "Wir suchen für unser Team in Köln einen Buchhalter.\n"
    only = ts_posting(ts_item(description=base + "Hinweis: " + skipped))["posting"]
    assert only["contact_email"] == "" and only["company_email_domain"] == ""
    both = base + "Hinweis: " + skipped + "\nKontakt: personal@test-mueller.example.com"
    assert (
        ts_posting(ts_item(description=both))["posting"]["contact_email"]
        == "personal@test-mueller.example.com"
    )


def test_theirstack_email_from_html_text_not_from_markup() -> None:
    html = (
        "<p>Wir suchen für unser Team in Köln einen Buchhalter.</p>"
        "<p>Kontakt: <b>personal@test-mueller.example.com</b></p>"
    )
    assert (
        ts_posting(ts_item(description=html))["posting"]["contact_email"]
        == "personal@test-mueller.example.com"
    )


@pytest.mark.parametrize(
    "html",
    [
        "<p>Hallo</p><script>var a = 'versteckt@test.example.com';</script><p>Welt</p>",
        '<p>Hallo</p><SCRIPT type="module">versteckt@test.example.com</SCRIPT ><p>Welt</p>',
        "<p>Hallo</p><style>.versteckt@test.example.com { color: red }</style><p>Welt</p>",
    ],
)
def test_strip_html_drops_script_and_style_blocks(html: str) -> None:
    """Graphify (PR #344): nur sichtbarer Text der Anzeige zählt."""
    text = call(f"stripHtml({js(html)})")
    assert "Hallo" in text and "Welt" in text
    assert "versteckt" not in text and "color" not in text and "var a" not in text


def test_strip_html_keeps_text_that_only_mentions_script() -> None:
    text = call("stripHtml(" + js("<p>Kenntnisse in JavaScript und <b>Style-Guides</b></p>") + ")")
    assert "JavaScript" in text and "Style-Guides" in text


@pytest.mark.parametrize(
    "html",
    [
        # nie geschlossen: wie im Browser ist der Rest versteckt
        "<p>Hallo</p><script>versteckt@test.example.com",
        # „</scriptx>“ schließt den Block nicht (Graphify, PR #344, zweite Prüfung)
        "<p>Hallo</p><script>versteckt@test.example.com</scriptx><p>auch versteckt</p>",
        "<p>Hallo</p><style>versteckt@test.example.com</style-x>",
        # das „>“ des Endes fehlt
        "<p>Hallo</p><script>versteckt@test.example.com</script",
    ],
)
def test_strip_html_hides_the_rest_after_a_block_that_is_never_closed(html: str) -> None:
    text = call(f"stripHtml({js(html)})")
    assert "Hallo" in text and "versteckt" not in text


@pytest.mark.parametrize(
    "html",
    [
        # „<script>“ in einem Kommentar ist kein Block (Graphify, PR #344, 4. Prüfung)
        "<p>Hallo</p><!-- <script> --><p>Welt</p>",
        "<p>Hallo</p><!-- <style> alt --><p>Welt</p>",
        # ein „>“ im Kommentar beendet ihn nicht
        "<p>Hallo</p><!-- versteckt > auch versteckt --><p>Welt</p>",
        # Kommentar aus einer Textverarbeitung mit style-Block
        "<p>Hallo</p><!--[if gte mso 9]><style>p { versteckt }</style><![endif]--><p>Welt</p>",
        # ein Kommentar-Anfang im script-Block gehört zum Block
        "<p>Hallo</p><script><!-- versteckt --> auch versteckt</script><p>Welt</p>",
    ],
)
def test_strip_html_drops_comments_and_reads_no_blocks_in_them(html: str) -> None:
    text = call(f"stripHtml({js(html)})")
    assert "Hallo" in text and "Welt" in text
    assert "versteckt" not in text and "script" not in text and "-->" not in text


def test_strip_html_hides_the_rest_after_a_comment_that_is_never_closed() -> None:
    html = "<p>Hallo</p><!-- offen <p>versteckt@test.example.com</p>"
    text = call(f"stripHtml({js(html)})")
    assert "Hallo" in text and "versteckt" not in text


def test_strip_html_wrong_closer_does_not_end_the_block() -> None:
    html = "<script>eins@test.example.com</scriptx>zwei@test.example.com</script><p>Welt</p>"
    text = call(f"stripHtml({js(html)})")
    assert "Welt" in text and "eins" not in text and "zwei" not in text


def test_strip_html_other_tags_starting_like_script_or_style_stay() -> None:
    html = "<p>Hallo</p><styled-box>sichtbar</styled-box><scripts>auch sichtbar</scripts>"
    text = call(f"stripHtml({js(html)})")
    assert "sichtbar" in text and "auch sichtbar" in text


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        # „İ“ wird klein geschrieben zwei Zeichen lang; die Schnittstellen dürfen nicht wandern.
        ("İ<script>versteckt@test.example.com</script>Tel sichtbar", "İTel sichtbar"),
        ("İİİ<STYLE>x</STYLE>A<script>y</script>B", "İİİAB"),
    ],
)
def test_strip_html_cuts_at_the_right_place_after_special_letters(html: str, expected: str) -> None:
    """Graphify (PR #344, zweite Prüfung)."""
    assert call(f"stripHtml({js(html)})") == expected


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("Kontakt: personal&#64;test.example.com", "Kontakt: personal@test.example.com"),
        ("Kontakt: personal&#x40;test.example.com", "Kontakt: personal@test.example.com"),
        ("Kontakt: personal&#X40;test.example.com", "Kontakt: personal@test.example.com"),
        ("Tel. &#43;49 221 0000001", "Tel. +49 221 0000001"),
        ("K&#246;ln &#38; Bonn", "Köln & Bonn"),
        # doppelt kodiert: der Text zeigt „&#64;“, also bleibt es so stehen
        ("Schreibweise: &amp;#64;", "Schreibweise: &#64;"),
        # keine gültigen Zeichen: unverändert
        ("a&#0;b &#xD800; &#99999999; &#; &#x;", "a&#0;b &#xD800; &#99999999; &#; &#x;"),
        # ein kodiertes „<“ ist sichtbarer Text und wird nicht als Tag gelesen
        ("&#60;script&#62;sichtbar&#60;/script&#62;", "<script>sichtbar</script>"),
    ],
)
def test_strip_html_decodes_numeric_character_references(html: str, expected: str) -> None:
    """Graphify (PR #344, 3. Prüfung): kodierte Zeichen sind sichtbarer Text der Anzeige."""
    assert call(f"stripHtml({js(html)})") == expected


def test_theirstack_email_with_encoded_at_sign_is_read() -> None:
    html = (
        "<p>Wir suchen für unser Team in Köln einen Buchhalter.</p>"
        "<p>Kontakt: personal&#64;test-mueller.example.com</p>"
    )
    p = ts_posting(ts_item(description=html))["posting"]
    assert p["contact_email"] == "personal@test-mueller.example.com"
    assert p["company_email_domain"] == "test-mueller.example.com"


def test_theirstack_email_in_hidden_html_is_never_the_contact() -> None:
    base = "<p>Wir suchen für unser Team in Köln einen Buchhalter.</p>"
    hidden = "<script>var t = 'tracking@test-dienst.example.com';</script>"
    only = ts_posting(ts_item(description=base + hidden))["posting"]
    assert only["contact_email"] == "" and only["company_email_domain"] == ""
    both = base + hidden + "<p>Kontakt: personal@test-mueller.example.com</p>"
    assert ts_posting(ts_item(description=both))["posting"]["contact_email"] == (
        "personal@test-mueller.example.com"
    )


def test_theirstack_aggregator_ad_counts_for_the_portal_it_stands_on() -> None:
    """Fundort ist ein Sammelportal, die Anzeige selbst liegt auf einem erlaubten Portal."""
    ad = "https://www.stepstone.de/stellenangebote--TEST-3"
    res = ts_posting(ts_item(source_url=TS_AGGREGATOR, url=ad))
    assert res["errors"] == []
    assert res["posting"]["source"] == "stepstone"
    # Gespeichert wird die Adresse der Anzeige auf dem Portal, nicht die des Sammelportals.
    assert res["posting"]["source_url"] == ad
    # Der Fundort bleibt, was er war: dort hat TheirStack die Anzeige gelesen.
    assert res["extra"]["fundort_host"] == "jobs.sammelportal.example.com"


def test_theirstack_portal_of_the_fundort_wins_over_url() -> None:
    found = "https://de.indeed.com/viewjob?jk=TESTFIKTIV09"
    res = ts_posting(
        ts_item(source_url=found, url="https://www.stepstone.de/stellenangebote--TEST-4")
    )
    assert res["errors"] == []
    assert res["posting"]["source"] == "indeed" and res["posting"]["source_url"] == found


def test_theirstack_aggregator_ad_on_unknown_site_stays_rejected() -> None:
    career = "https://karriere.test-mueller.example.com/jobs/1"
    res = ts_posting(ts_item(source_url=TS_AGGREGATOR, url=career))
    assert "source_not_permitted" in res["errors"] and res["posting"]["source"] == ""
    assert res["posting"]["source_url"] == TS_AGGREGATOR


@pytest.mark.parametrize(
    ("source_url", "url"),
    [
        (TS_AGGREGATOR, "https://www.linkedin.com/jobs/view/0000000002"),
        (
            "https://www.linkedin.com/jobs/view/0000000003",
            "https://www.stepstone.de/stellenangebote--TEST-5",
        ),
    ],
)
def test_theirstack_linkedin_stays_out_for_aggregator_ads(source_url: str, url: str) -> None:
    res = ts_posting(ts_item(source_url=source_url, url=url))
    assert "linkedin_excluded" in res["errors"] and res["posting"]["source"] == ""


def test_theirstack_aggregator_ad_respects_the_campaigns_fundorte() -> None:
    item = ts_item(source_url=TS_AGGREGATOR, url="https://www.stepstone.de/stellenangebote--TEST-6")
    assert "fundort_not_allowed" in ts_map(item, {"allowedSources": ["indeed"]})["errors"]
    assert ts_map(item, {"allowedSources": ["stepstone"]})["errors"] == []


def test_theirstack_hiring_team_is_stored_but_never_a_contact() -> None:
    team = [
        {
            "full_name": "Testa Fiktiv",
            "first_name": "Testa",
            "role": "Personalleitung",
            "linkedin_url": "https://www.linkedin.com/in/testa-fiktiv-000",
        }
    ]
    item = ts_item(
        hiring_team=team, description="Wir suchen für unser Team in Köln einen Buchhalter."
    )
    res = ts_posting(item)
    p = res["posting"]
    assert p["contact_name"] == "" and p["contact_role"] == "" and p["contact_phone"] == ""
    text = res["extra"]["hiring_team_text"]
    assert "Testa Fiktiv" in text and "Personalleitung" in text
    assert "https://www.linkedin.com/in/testa-fiktiv-000" in text
    assert ts_posting(ts_item())["extra"]["hiring_team_text"] == ""


@pytest.mark.parametrize(
    ("employees", "hint"),
    [(None, ""), (0, ""), (5, ""), (9, ""), (10, "10"), (120, "120"), (249, "249"), (300, "300")],
)
def test_theirstack_size_below_ten_counts_as_unknown(employees: Any, hint: str) -> None:
    item = ts_item(company_object={"name": "TEST Müller GmbH", "employee_count": employees})
    res = ts_posting(item)
    assert res["posting"]["company_size_hint"] == hint
    assert res["extra"]["size_source"] == ("theirstack" if hint else "")
    assert res["extra"]["employee_count"] == employees


def test_theirstack_size_only_blocks_above_249() -> None:
    def status(employees: int) -> dict[str, Any]:
        item = ts_item(company_object={"name": "TEST Müller GmbH", "employee_count": employees})
        hint = ts_posting(item)["posting"]["company_size_hint"]
        return elig(company={"size_hint": hint})

    assert "size_out_of_range" in status(300)["reasons"]
    assert status(5)["status"] == "eligible"
    assert status(120)["status"] == "eligible"


@pytest.mark.parametrize(("count", "blocked"), [(None, False), (9, False), (10, True)])
def test_theirstack_too_many_ads_in_30_days(count: Any, blocked: bool) -> None:
    co = {"name": "TEST Müller GmbH", "num_jobs_last_30_days": count}
    extra = ts_map(ts_item(company_object=co))["extra"]
    assert ("zu_viele_anzeigen" in extra["exclusions"]) is blocked
    assert extra["posting_count_30d"] == count


def test_theirstack_recruiting_agency_is_excluded() -> None:
    co = {"name": "TEST Müller GmbH", "is_recruiting_agency": True}
    assert "personaldienstleister" in ts_map(ts_item(company_object=co))["extra"]["exclusions"]
    assert ts_map(ts_item())["extra"]["exclusions"] == []


def test_theirstack_closed_ad_is_not_online() -> None:
    extra = ts_map(ts_item(closed_at="2026-12-08T10:00:00"))["extra"]
    assert extra["online"] is False and extra["closed_at"] == "2026-12-08T10:00:00"


def test_theirstack_company_name_prefers_company_object() -> None:
    item = ts_item(company="Veralteter Name", company_object={"name": "TEST Müller GmbH"})
    assert ts_posting(item)["posting"]["company_name"] == "TEST Müller GmbH"
    assert ts_posting(ts_item(company_object={}))["posting"]["company_name"] == "TEST Müller GmbH"


def test_theirstack_domain_is_a_match_key_with_its_own_origin() -> None:
    a = ts_posting(ts_item())["posting"]
    assert a["company_website_domain"] == "test-mueller.example.com"
    assert a["company_website_domain_source"] == "theirstack"
    # Zweite Anzeige derselben Firma: anderer Name, keine PLZ, gleiche Domain -> eine Firma.
    b_item = ts_item(id=900002, company="TEST Mueller Gruppe", postal_code=None, company_object={})
    b = ts_posting(b_item)["posting"]
    res = call(f"groupCompanies({js([a, b])}, [])")
    assert len(res) == 1 and res[0]["website_domain_source"] == "theirstack"
    assert res[0]["postings"] == ["indeed:ts-900001", "indeed:ts-900002"]


def test_domain_from_the_ad_keeps_origin_website() -> None:
    p = call(f"normalizePosting({js(raw_item())}, {js(CTX)})")["posting"]
    assert p["company_website_domain_source"] == "website"
    assert call(f"groupCompanies({js([p])}, [])")[0]["website_domain_source"] == "website"
    no_site = call(f"normalizePosting({js(raw_item(companyUrl=''))}, {js(CTX)})")["posting"]
    assert no_site["company_website_domain_source"] == ""


def test_existing_theirstack_domain_keeps_its_origin_and_matches() -> None:
    existing = [
        {
            "id": "recCOMPTEST00021",
            "name": "TEST Müller GmbH",
            "postal_code": "10115",
            "website_domain": "test-mueller.example.com",
            "website_domain_source": "theirstack",
        }
    ]
    res = call(f"groupCompanies({js([ts_posting(ts_item())['posting']])}, {js(existing)})")
    assert res[0]["id"] == "recCOMPTEST00021" and res[0]["match"] == "domain"
    assert res[0]["website_domain_source"] == "theirstack"


# ---- #320: Anzeigen für Ausbildung, Praktikum, duales Studium, Werkstudenten, Trainees und
# Abschlussarbeiten führen zu keinem neuen Lead ----
# Alle Titel und Firmen sind erfunden (TEST).


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        # Ausbildung
        ("Ausbildung zum Industriekaufmann (m/w/d) TEST", "ausbildung"),
        ("Ausbildung zur Kauffrau für Büromanagement (m/w/d) 2027", "ausbildung"),
        ("Ausbildung Fachinformatiker (m/w/d)", "ausbildung"),
        ("Ausbildung als Koch (m/w/d)", "ausbildung"),
        ("Duale Ausbildung Mechatroniker (m/w/d)", "ausbildung"),
        ("Berufsausbildung zum Elektroniker (m/w/d)", "ausbildung"),
        ("Start 2027: Ausbildung zum Koch (m/w/d)", "ausbildung"),
        ("Industriekaufmann (m/w/d) – Ausbildung 2027", "ausbildung"),
        ("Ausbildungsplatz Bankkaufmann (m/w/d)", "ausbildung"),
        ("Freie Ausbildungsplätze 2027", "ausbildung"),
        ("Ausbildungsstelle Tischler (m/w/d)", "ausbildung"),
        ("Azubi Kaufmann im Einzelhandel (m/w/d)", "ausbildung"),
        ("Azubis gesucht (m/w/d)", "ausbildung"),
        ("Auszubildende/r Industriemechaniker", "ausbildung"),
        ("Auszubildender zum Fachlageristen (m/w/d)", "ausbildung"),
        ("Auszubildende (m/w/d) Hotelfach", "ausbildung"),
        ("AUSBILDUNG ZUM KOCH (M/W/D)", "ausbildung"),
        # Praktikum
        ("Praktikum im Marketing (m/w/d)", "praktikum"),
        ("Pflichtpraktikum Personalwesen", "praktikum"),
        ("Schülerpraktikum Werkstatt", "praktikum"),
        ("Praktikant/in Controlling", "praktikum"),
        ("Praktikant*in Vertrieb", "praktikum"),
        ("Praktikant (m/w/d) Einkauf", "praktikum"),
        ("Praktikantin im Bereich Finanzen", "praktikum"),
        ("Praktikanten (m/w/d) gesucht", "praktikum"),
        ("Praktikumsplatz Buchhaltung", "praktikum"),
        ("Praktika im Sommer 2027", "praktikum"),
        ("Praktikum / Werkstudent (m/w/d) Vertrieb", "praktikum"),
        # Personal, das ausbildet oder betreut: keine Azubi- oder Praktikumsstelle
        ("Ausbilder/in Metalltechnik", ""),
        ("Ausbilder (m/w/d) für unsere Azubis", ""),
        ("Ausbildungsleiter (m/w/d)", ""),
        ("Ausbildungsbeauftragte/r Pflege", ""),
        ("Azubi-Betreuer (m/w/d)", ""),
        ("Azubi Recruiter (m/w/d)", ""),
        ("Praktikumsbetreuer (m/w/d)", ""),
        ("Praktikantenbetreuer (m/w/d)", ""),
        ("Referent Ausbildung (m/w/d)", ""),
        ("Leiter Aus- und Weiterbildung (m/w/d)", ""),
        # Ausbildung als Voraussetzung im Titel
        ("Elektriker (m/w/d) mit abgeschlossener Ausbildung", ""),
        ("Abgeschlossene Ausbildung als Kaufmann (m/w/d)", ""),
        ("Mitarbeiter (m/w/d) mit abgeschlossener Ausbildung zur MFA", ""),
        ("Quereinsteiger mit Ausbildung zum Kaufmann (m/w/d)", ""),
        # Entscheidung vom 2026-12-10, 20:46 Uhr: diese vier Gruppen ebenfalls
        ("Duales Studium BWL (m/w/d)", "duales_studium"),
        ("Werkstudent (m/w/d) Controlling", "werkstudent"),
        ("Trainee Vertrieb (m/w/d)", "trainee"),
        ("Abschlussarbeit Bachelor / Master Logistik", "abschlussarbeit"),
        ("Duales Bachelorstudium Informatik (m/w/d)", "duales_studium"),
        ("Dualer Student/Duale Studentin BWL", "duales_studium"),
        ("Duale Studentin (m/w/d) Wirtschaftsinformatik", "duales_studium"),
        ("Dual Studierende (m/w/d) Maschinenbau", "duales_studium"),
        ("Informatik (B.Sc.) – Duales Studium 2027", "duales_studium"),
        ("Werkstudent/in Marketing", "werkstudent"),
        ("Werkstudentin (m/w/d) Personal", "werkstudent"),
        ("Werkstudierende (m/w/d) Einkauf", "werkstudent"),
        ("Working Student (m/w/d) Finance", "werkstudent"),
        ("Controlling: Werkstudent (m/w/d)", "werkstudent"),
        ("Werkstudent Management Consulting (m/w/d)", "werkstudent"),
        ("Trainee (m/w/d)", "trainee"),
        ("Traineeprogramm Vertrieb (m/w/d)", "trainee"),
        ("Trainee-Programm Finanzen", "trainee"),
        ("Trainee Management (m/w/d)", "trainee"),
        ("Bachelorarbeit im Bereich Logistik", "abschlussarbeit"),
        ("Masterarbeit Produktionsplanung", "abschlussarbeit"),
        ("Bachelor-/Masterarbeit Qualitätsmanagement", "abschlussarbeit"),
        ("Bachelorand (m/w/d) Entwicklung", "abschlussarbeit"),
        ("Masterand/in Controlling", "abschlussarbeit"),
        ("Thesis im Bereich Vertrieb", "abschlussarbeit"),
        ("Master Thesis Supply Chain", "abschlussarbeit"),
        ("Masterthesis Supply Chain", "abschlussarbeit"),
        # Gegenproben zu den vier Gruppen
        ("Trainer (m/w/d) Vertrieb", ""),
        ("Trainee-Betreuer (m/w/d)", ""),
        ("Betreuer Werkstudenten (m/w/d)", ""),
        ("Referent Duales Studium (m/w/d)", ""),
        ("Ingenieur (m/w/d) – abgeschlossenes duales Studium", ""),
        ("Abgeschlossenes duales Studium BWL (m/w/d)", ""),
        ("Entwickler (m/w/d) – Masterarbeit von Vorteil", ""),
        ("Bachelor Professional Vertrieb (m/w/d)", ""),
        ("Master of Science Informatik (m/w/d)", ""),
        ("Studentische Aushilfe (m/w/d)", ""),
        # Entscheidung vom 2026-12-10, 20:46 Uhr: bleiben drin
        ("Lehrstelle Koch (m/w/d)", ""),
        ("Lehrling Tischler (m/w/d)", ""),
        ("Umschulung zum Kaufmann (m/w/d)", ""),
        ("FSJ im Rettungsdienst", ""),
        ("BFD in der Pflege", ""),
        ("Volontariat Redaktion (m/w/d)", ""),
        # Das Wort ist nur Anforderung oder Zusatz, nicht das Angebot (Graphify, PR #323)
        ("Buchhalter (m/w/d) – Praktikum von Vorteil", ""),
        ("Sachbearbeiter (m/w/d) - mit Praktikum im Vertrieb", ""),
        ("Pflegefachkraft (m/w/d) – Ausbildung zur Pflegefachkraft erwünscht", ""),
        ("Lagerist – eine Ausbildung zum Fachlagerist", ""),
        ("Kaufmann (m/w/d) - mit einer Berufsausbildung zur Kauffrau", ""),
        ("Azubi Betreuer (m/w/d)", ""),
        # Entscheidung 2026-12-10, 20:56 Uhr: „… möglich“ direkt nach dem Wort ist Zusatzangabe
        ("Mitarbeiter Vertrieb, Werkstudent möglich", ""),
        ("Buchhalter – Praktikum möglich", ""),
        ("Sachbearbeiter (m/w/d) / Werkstudent/in möglich", ""),
        ("Kaufmann (m/w/d) – Ausbildung auch möglich", ""),
        # … aber nicht, wenn der Titelteil selbst das Angebot ist
        ("Praktikum im Marketing – Übernahme möglich", "praktikum"),
        ("Praktikum im Marketing mit Übernahme möglich", "praktikum"),
        ("Ausbildung zum Koch, Teilzeit möglich", "ausbildung"),
        ("Werkstudent Vertrieb (m/w/d) Homeoffice möglich", "werkstudent"),
        # Entscheidung vom 2026-12-10, 20:56 Uhr: zwei weitere Schreibweisen, zwei bleiben draußen
        ("Dualstudium BWL (m/w/d)", "duales_studium"),
        ("Dualstudium 2027: Wirtschaftsinformatik", "duales_studium"),
        ("Diplomarbeit Logistik", "abschlussarbeit"),
        ("Bachelor-/Master-/Diplomarbeit Konstruktion", "abschlussarbeit"),
        ("Studienarbeit Technik", ""),
        ("Praxissemester Marketing", ""),
        # Dritte Fassung: Tätigkeitsfeld nach dem Wort ist kein Personal
        ("Werkstudent Recruiting (m/w/d)", "werkstudent"),
        ("Werkstudent Koordination Events", "werkstudent"),
        ("Trainee Leitung Logistik (m/w/d)", "trainee"),
        ("Praktikant Coaching und Entwicklung", "praktikum"),
        # … eine Rolle, die solche Leute betreut, schon
        ("Werkstudent Betreuer (m/w/d)", ""),
        # Graphify, PR #323: a staff role after the word, also with a space or hyphen
        ("Praktikum Betreuer (m/w/d)", ""),
        ("Praktikum-Betreuer (m/w/d)", ""),
        ("Praktikanten Betreuer (m/w/d)", ""),
        ("Praktikumsplatz Koordinator (m/w/d)", ""),
        ("Ausbildung Leiter (m/w/d)", ""),
        ("Ausbildung Koordinatorin (m/w/d)", ""),
        ("Berufsausbildung Verantwortlicher (m/w/d)", ""),
        ("Ausbildung zum Koch - Ausbildungsbeauftragter", "ausbildung"),
        ("Praktikum Marketing", "praktikum"),
        ("Ausbildung Kaufmann 2027", "ausbildung"),
        ("Azubi-Koordinator/in", ""),
        ("Trainee Manager (m/w/d)", ""),
        ("Azubi Leiter (m/w/d)", ""),
        ("Werkstudentenbetreuer (m/w/d)", ""),
        # Zusammensetzungen
        ("Werkstudentenstelle Marketing", "werkstudent"),
        ("Werkstudentenjob im Einkauf", "werkstudent"),
        ("Praktikantenstelle Buchhaltung", "praktikum"),
        ("Traineeship Finance (m/w/d)", "trainee"),
        # Muster aus dem Bestand (Titel erfunden): Adjektive vor „Ausbildung zum/zur/als“
        ("Praxisintegrierte vergütete Ausbildung zur Erzieherin (m/w/d)", "ausbildung"),
        ("Kaufmännische Ausbildung als Industriekaufmann", "ausbildung"),
        ("Verkürzte Berufsausbildung zum Koch (m/w/d)", "ausbildung"),
        # Vorsilbe mit Bindestrich
        ("IHK-Berufsausbildung Fachinformatiker (m/w/d)", "ausbildung"),
        ("IHK-Ausbildung zum Koch", "ausbildung"),
        # „für … Ausbildung zum …“
        ("Teilnehmer (m/w/d) für berufsbegleitende Ausbildung zum Erzieher", "ausbildung"),
        # werbender Vorspann
        ("Jumpstart in Deine Ausbildung zum Kaufmann (m/w/d)", "ausbildung"),
        ("Starte deine Ausbildung als Koch (m/w/d)", "ausbildung"),
        ("Starte Ihre duale Berufsausbildung zur Kauffrau", "ausbildung"),
        ("Student (m/w/d) zur Erstellung einer Abschlussarbeit", "abschlussarbeit"),
        ("Studentin für die Anfertigung einer Masterarbeit", "abschlussarbeit"),
        # Gegenproben zur dritten Fassung
        ("Helfer ohne Ausbildung als Lagerhelfer", ""),
        ("Meister oder Ausbildung als Techniker", ""),
        ("Leiter Ausbildung als Stabsstelle (m/w/d)", ""),
        ("Lehrkraft für praktische Ausbildung zur Pflegefachkraft", ""),
        ("Ausbilder für die Ausbildung zum Koch", ""),
        ("Kaufmann – Ihre Ausbildung als Kaufmann ist Voraussetzung", ""),
        ("Student Assistant Vertrieb", ""),
        ("Fachkraft für Abschlussarbeiten im Jahresabschluss", ""),
        # Das Angebot trägt den Titel; Wörter für Personal im Rest heben es nicht auf
        ("Ausbildung zum Industriekaufmann – Ausbilderschein vorteilhaft", "ausbildung"),
        ("Ausbildung zum Kaufmann – Ausbildungsbeauftragter", "ausbildung"),
        ("Kaufmann – Ausbildung zur Kauffrau", "ausbildung"),
        ("Duale Ausbildung zum Koch", "ausbildung"),
        ("Praktikum / Werkstudent Vertrieb", "praktikum"),
        # gewöhnliche Stellen
        ("Buchhalter (m/w/d)", ""),
        ("Kaufmann für Büromanagement (m/w/d)", ""),
        ("", ""),
    ],
)
def test_training_ad_kind(title: str, kind: str) -> None:
    assert call(f"trainingAdKind({js(title)})") == kind


# ---- #517: Ausschlüsse erweitert, Wortgrenzen (Denis 2026-12-18, E5 Option A; M13) ----
# Alle Namen und Titel sind erfunden.


@pytest.mark.parametrize(
    ("name", "ids"),
    [
        # rechtsnah: bisher durchgerutscht
        ("TEST Anwaltsbüro Muster", ["rechtsnah"]),
        ("TEST Anwälte Muster & Kollegen", ["rechtsnah"]),
        ("TEST Fachanwälte für Arbeitsrecht Muster", ["rechtsnah"]),
        ("TEST Sozietät Muster und Beispiel", ["rechtsnah"]),
        ("TEST Steuerkanzlei Muster", ["rechtsnah"]),
        ("TEST Notare Muster & Beispiel", ["rechtsnah"]),
        ("TEST Notarin Dr. Muster", ["rechtsnah"]),
        ("TEST Notar- und Anwaltskanzlei Muster", ["rechtsnah"]),
        ("TEST KANZLEI MUSTER", ["rechtsnah"]),
        # E5: Patentanwälte
        ("TEST Patentanwälte Muster PartG mbB", ["rechtsnah"]),
        ("TEST Patentanwaltskanzlei Muster", ["rechtsnah"]),
        # öffentlich: bisher durchgerutscht
        ("Landratsamt Musterkreis", ["oeffentlich"]),
        ("Landeshauptstadt Musterstadt", ["oeffentlich"]),
        ("Hansestadt Musterhafen", ["oeffentlich"]),
        ("Freie und Hansestadt Musterhafen", ["oeffentlich"]),
        ("Große Kreisstadt Musterberg", ["oeffentlich"]),
        ("Universitätsstadt Mustertal", ["oeffentlich"]),
        ("TEST Hochschule Musterstadt", ["oeffentlich"]),
        ("TEST Fachhochschule Musterstadt", ["oeffentlich"]),
        ("Finanzamt Musterstadt", ["oeffentlich"]),
        ("Jobcenter Musterkreis", ["oeffentlich"]),
        # Stadt und Kreis als ganzes Wort an der Stelle, die die Körperschaft nennt
        ("Stadt Musterstadt", ["oeffentlich"]),
        ("STADT MUSTERSTADT", ["oeffentlich"]),
        ("Magistrat der Stadt Musterstadt", ["oeffentlich"]),
        ("Stadtverwaltung Musterstadt", ["oeffentlich"]),
        ("TEST Stadtwerke Musterstadt GmbH", ["oeffentlich"]),
        ("Kreis Musterland", ["oeffentlich"]),
        ("Landkreis Musterland", ["oeffentlich"]),
        ("Rhein-Muster-Kreis", ["oeffentlich"]),
        ("Muster-Kreis Beispielstadt", ["oeffentlich"]),
        ("Kreisverwaltung Musterland", ["oeffentlich"]),
        # E5: Kammern
        ("IHK Musterstadt", ["oeffentlich"]),
        ("Industrie- und Handelskammer Musterstadt", ["oeffentlich"]),
        ("Handwerkskammer Musterland", ["oeffentlich"]),
        ("HWK Musterland", ["oeffentlich"]),
        ("Ärztekammer Musterland", ["oeffentlich"]),
        ("Landeszahnärztekammer Musterland", ["oeffentlich"]),
        ("Steuerberaterkammer Musterland", ["rechtsnah", "oeffentlich"]),
        ("Architektenkammer Musterland", ["oeffentlich"]),
        # E5: Krankenkassen
        ("TEST Krankenkasse Musterland", ["oeffentlich"]),
        ("AOK Musterland", ["oeffentlich"]),
        ("BKK Musterwerk", ["oeffentlich"]),
        ("IKK Musterland", ["oeffentlich"]),
        ("TEST Ersatzkasse Muster", ["oeffentlich"]),
        # E5: Kirchengemeinden
        ("Evangelische Kirchengemeinde Musterdorf", ["oeffentlich"]),
        ("Kath. Kirchengemeinde St. Muster", ["oeffentlich"]),
        ("Katholische Pfarrei St. Muster", ["oeffentlich"]),
        ("Ev.-luth. Pfarramt Musterdorf", ["oeffentlich"]),
        # bisher fälschlich ausgeschlossen
        ("TEST Notarzt Musterstadt GmbH", []),
        ("TEST Notarztbörse GmbH", []),
        ("TEST Stadtbäckerei Muster GmbH", []),
        ("Stadtbäckerei Muster", []),
        ("Stadtapotheke Musterstadt", []),
        ("Hotel Stadt Musterstadt", []),
        ("Autohaus Kreis", []),
        ("TEST Autohaus Kreis GmbH", []),
        ("TEST Kreisel Fördertechnik GmbH", []),
        # Gegenproben zu den neuen Wörtern
        ("TEST Schatzkammer Schmuck GmbH", []),
        ("TEST Kältekammer Technik GmbH", []),
        ("TEST Daktari Tierbedarf GmbH", []),
        ("TEST Hochschulsport Service GmbH", []),
        ("TEST Kanzleibedarf Muster GmbH", []),
        ("TEST Anwaltssoftware Muster GmbH", ["rechtsnah"]),  # bewusst: jedes „…anwalt…“
        ("TEST Kirchenmusikverlag GmbH", []),
        ("TEST Pfarrer-Muster-Stift gGmbH", []),
        ("TEST Diakonie Musterland gGmbH", []),
        ("TEST Bikkel Fahrradhandel GmbH", []),
        # Graphify zu PR #567
        ("TEST Bio-Kreis GmbH", []),
        ("TEST Naturkost-Kreis e.K.", []),
        ("Rhein-Muster-Kreis Der Landrat", ["oeffentlich"]),
        ("TEST Finanzamtsberatung Muster GmbH", []),
        ("TEST Jobcenterberatung GmbH", []),
        ("Apotheke der Stadt Musterstadt", []),
        ("Hotel der Stadt Musterstadt", []),
        ("Verwaltung der Stadt Musterstadt", ["oeffentlich"]),
        ("Eigenbetrieb der Stadt Musterstadt", ["oeffentlich"]),
        ("Klinikum der Stadt Musterstadt", ["oeffentlich"]),
        ("Kreisfreie Stadt Musterstadt", ["oeffentlich"]),
        ("Jobcenter Stadt Musterstadt", ["oeffentlich"]),
        ("TEST Volkshochschule Musterstadt", ["oeffentlich"]),
        ("TEST Muster Maschinenbau GmbH", []),
    ],
)
def test_exclusions_extended_and_whole_words(name: str, ids: list[str]) -> None:
    assert call(f"detectExclusions({js(name)})") == ids


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        # Ausschlusswort am Ende des Titels
        ("Mechatroniker (m/w/d) Ausbildung 2027", "ausbildung"),
        ("Kaufmann für Büromanagement Ausbildung 2027", "ausbildung"),
        ("Kauffrau im Einzelhandel Ausbildung ab 2027", "ausbildung"),
        ("Fachinformatiker Systemintegration Ausbildung", "ausbildung"),
        ("Industriekaufmann Azubi (m/w/d)", "ausbildung"),
        ("Fachlagerist Ausbildungsplatz 2027", "ausbildung"),
        ("Sales Trainee", "trainee"),
        ("Sales Trainee (m/w/d)", "trainee"),
        ("Vertrieb Traineeprogramm 2027", "trainee"),
        ("Marketing Praktikum", "praktikum"),
        ("Marketing Praktikant/in", "praktikum"),
        ("Controlling Werkstudent (m/w/d)", "werkstudent"),
        ("Informatik Duales Studium 2027", "duales_studium"),
        ("Logistik Bachelorarbeit", "abschlussarbeit"),
        # in Klammern
        ("Kaufmann für Büromanagement (Ausbildung)", "ausbildung"),
        ("Koch (m/w/d) (Ausbildung 2027)", "ausbildung"),
        ("Mediengestalter (Azubi)", "ausbildung"),
        ("Marketing Assistent (Praktikum)", "praktikum"),
        ("Vertriebsmitarbeiter (Trainee)", "trainee"),
        ("Controlling (Werkstudent/in)", "werkstudent"),
        ("BWL (Duales Studium)", "duales_studium"),
        ("Supply Chain (Masterarbeit)", "abschlussarbeit"),
        ("Marketing (Internship)", "praktikum"),
        # Praktikum mit Vorsilbe und Bindestrich
        ("IT-Praktikum", "praktikum"),
        ("IT-Praktikum im Bereich Support (m/w/d)", "praktikum"),
        ("HR-Praktikum 2027", "praktikum"),
        # Abschlussarbeiten
        ("Studentische Abschlussarbeit", "abschlussarbeit"),
        ("Studentische Abschlussarbeit im Bereich Logistik", "abschlussarbeit"),
        ("Bachelor- oder Masterarbeit Produktion", "abschlussarbeit"),
        ("Bachelor- und Masterarbeiten im Vertrieb", "abschlussarbeit"),
        ("Bachelorarbeit / Masterarbeit Einkauf", "abschlussarbeit"),
        # E5: Intern, Internship
        ("Intern Marketing (m/w/d)", "praktikum"),
        ("Intern (m/f/d) Sales", "praktikum"),
        ("Internship Finance", "praktikum"),
        ("Marketing Intern", "praktikum"),
        ("Sales Internship 2027", "praktikum"),
        ("Internship - Business Development", "praktikum"),
        # Gegenproben: Personal, das ausbildet oder betreut
        ("Referent Ausbildung", ""),
        ("Leiter Ausbildung", ""),
        ("Teamleiter kaufmännische Ausbildung", ""),
        ("Personalreferent (Ausbildung)", ""),
        ("Koordinator Praktikum", ""),
        ("Betreuer Werkstudenten", ""),
        ("Mentor Trainee", ""),
        ("Sachbearbeiter Ausbildung", ""),
        ("Junior Sales Manager (Trainee)", ""),
        # Gegenproben: das Wort ist Bedingung oder Zusatz
        ("Quereinsteiger ohne Ausbildung", ""),
        ("Lagerhelfer (m/w/d) auch ohne Ausbildung", ""),
        ("Kaufmann mit Ausbildung", ""),
        ("Übernahme nach der Ausbildung", ""),
        ("Studium oder Ausbildung", ""),
        ("Kaufmann (m/w/d) mit abgeschlossener Ausbildung 2027", ""),
        ("Kaufmann (Ausbildung oder Studium)", ""),
        # Graphify zu PR #567: Bedingung mit Wörtern dazwischen
        ("Buchhalter mit einer Ausbildung", ""),
        ("Elektroniker mit Schwerpunkt Automatisierungstechnik Ausbildung", "ausbildung"),
        ("Kaufmann mit Schwerpunkt Vertrieb ohne Ausbildung", ""),
        ("Sachbearbeiter mit kaufmännischer Ausbildung", ""),
        ("Quereinsteiger ohne abgeschlossene kaufmännische Berufsausbildung", ""),
        ("Lagerist nach erfolgreicher Ausbildung", ""),
        ("Elektriker (Ausbildung erwünscht)", ""),
        ("Buchhalter (abgeschlossene Ausbildung)", ""),
        # Gegenproben: „intern“ als deutsches Wort
        ("Interne Revision (m/w/d)", ""),
        ("Interner Vertrieb (m/w/d)", ""),
        ("Internal Auditor (m/w/d)", ""),
        ("Internist (m/w/d)", ""),
        ("Sachbearbeiter (intern)", ""),
        ("Internatsleiter (m/w/d)", ""),
        # Gegenproben: ähnliche Wörter
        ("Kaufmann für Weiterbildung", ""),
        ("Referent Aus- und Weiterbildung", ""),
        ("Fachkraft für Abschlussarbeiten im Jahresabschluss", ""),
        ("Studentische Aushilfe (m/w/d)", ""),
        ("Kaufmann für Büromanagement (m/w/d)", ""),
    ],
)
def test_training_word_at_title_end_and_in_brackets(title: str, kind: str) -> None:
    assert call(f"trainingAdKind({js(title)})") == kind


def test_training_ad_kind_handles_missing_title() -> None:
    assert call("trainingAdKind(null)") == ""
    assert call("trainingAdKind(undefined)") == ""


AZUBI = "Ausbildung zum Industriekaufmann (m/w/d) TEST"
PRAKTIKUM = "Praktikum im Marketing (m/w/d) TEST"
TRAINEE = "Trainee Vertrieb (m/w/d) TEST"


def test_only_training_ads_block_with_own_reason() -> None:
    r = elig(postings=[pst(language="de", title=AZUBI), pst(language="de", title=PRAKTIKUM)])
    assert r["status"] == "blocked"
    assert "only_training_ads" in r["reasons"]
    # welche Gruppen trafen, steht dabei
    assert "training_ad_ausbildung" in r["reasons"] and "training_ad_praktikum" in r["reasons"]
    assert "training_ad_trainee" not in r["reasons"]
    assert "no_posting" not in r["reasons"]
    assert r["legal_basis"] == ""


def test_training_ad_next_to_a_regular_ad_does_not_block() -> None:
    r = elig(postings=[pst(language="de", title=AZUBI), pst(language="de")])
    assert r["status"] == "eligible" and r["reasons"] == []


def test_training_ad_does_not_count_for_the_other_checks() -> None:
    # Die englische Praktikumsanzeige zählt nicht mit, die deutsche Stelle trägt den Lead.
    r = elig(postings=[pst(language="en", title="Praktikum Sales TEST"), pst(language="de")])
    assert r["status"] == "eligible"


def test_keep_training_ads_judges_like_before() -> None:
    # Für Leads, die es schon gibt: Bewertung wie vor #320.
    r = call(
        f"evaluateEligibility({js({'phone_from_ad': '+492210000001', 'status': 'new'})}, "
        f"{js({'name': 'TEST Muster GmbH', 'match_status': 'ok'})}, "
        f"{js([pst(language='de', title=AZUBI)])}, {js([{'id': 'active_recruiting'}])}, "
        f"{js({'now': NOW, 'keepTrainingAds': True})})"
    )
    assert r["status"] == "eligible" and r["reasons"] == []


def _firma(**kw: Any) -> dict[str, Any]:
    base = {
        "id": "recF1",
        "Name": "TEST Muster GmbH",
        "Firmen-Schlüssel": "testmuster",
        "Abgleich": "ok",
        "Größe": "50-249",
    }
    return base | kw


def _ad(aid: str, title: str, **kw: Any) -> dict[str, Any]:
    base = {
        "id": aid,
        "Quelle": "stepstone",
        "Titel": title,
        "URL": f"https://example.test/{aid}",
        "Veröffentlicht am": "2026-11-25",
        "Abgerufen am": "2026-11-30T09:00:00+01:00",
        "Zuletzt gesehen": "2026-11-30T09:00:00+01:00",
        "Online": True,
        "Sprache": "de",
        "Kontakt Name": "Frau Test",
        "Kontakt Telefon": "030 0000001",
        "Firma": ["recF1"],
    }
    return base | kw


def _build(firmen: list, anzeigen: list, leads: list) -> Any:
    args = ", ".join(js(x) for x in (firmen, anzeigen, leads))
    return call(f"buildLeadRows({args}, {{ now: {js(NOW)} }})")


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        (AZUBI, "ausbildung"),
        (PRAKTIKUM, "praktikum"),
        (TRAINEE, "trainee"),
        ("Duales Studium BWL (m/w/d) TEST", "duales_studium"),
        ("Werkstudent (m/w/d) Controlling TEST", "werkstudent"),
        ("Masterarbeit Produktionsplanung TEST", "abschlussarbeit"),
    ],
)
def test_company_with_only_training_ads_gets_no_lead(title: str, kind: str) -> None:
    r = _build([_firma()], [_ad("recA1", title)], [])
    assert not r["create"] and not r["update"]
    reasons = r["skipped"][0]["reasons"]
    assert "only_training_ads" in reasons and f"training_ad_{kind}" in reasons


def test_existing_lead_is_still_found_by_the_phone_of_a_training_ad() -> None:
    # Wie vor #320: Der Abgleich mit vorhandenen Leads nutzt alle Anzeigen der Firma.
    lead = {"id": "recL9", "Status": "new", "Telefon": "+49300000002"}
    ads = [
        _ad("recA1", "Buchhalter (m/w/d)", **{"Kontakt Telefon": ""}),
        _ad("recA2", AZUBI, **{"Kontakt Telefon": "030 0000002"}),
    ]
    r = _build([_firma()], ads, [lead])
    assert not r["create"] and r["update"][0]["id"] == "recL9"


def test_new_lead_is_built_from_the_regular_ad_only() -> None:
    # Die Azubi-Anzeige ist die neuere und hat einen eigenen Kontakt; der Lead nimmt die Stelle.
    azubi = _ad(
        "recA2",
        AZUBI,
        **{
            "Zuletzt gesehen": "2026-11-30T12:00:00+01:00",
            "Kontakt Name": "Herr Testausbilder",
            "Kontakt Telefon": "030 0000002",
        },
    )
    r = _build([_firma()], [_ad("recA1", "Buchhalter (m/w/d)"), azubi], [])
    assert len(r["create"]) == 1
    lead = r["create"][0]
    assert lead["Eligibility Status"] == "eligible"
    assert lead["Anzeigen-Titel"] == "Buchhalter (m/w/d)"
    assert lead["Anzeige"] == ["recA1"]
    assert lead["Offene Rollen"] == "Buchhalter (m/w/d)"
    assert lead["Anzahl Rollen"] == 1
    assert lead["Ansprechpartner"] == "Frau Test"
    assert lead["Telefon"] == "+49300000001"


def test_training_ads_still_count_for_too_many_ads() -> None:
    # 9 Stellen und 1 Azubi-Anzeige sind 10 Anzeigen: die Grenze von 9 zählt weiter alle.
    ads = [_ad(f"recA{i}", f"TEST Stelle {i} (m/w/d)") for i in range(9)]
    r = _build([_firma()], [*ads, _ad("recAz", AZUBI)], [])
    assert not r["create"]
    assert "excluded_zu_viele_anzeigen" in r["skipped"][0]["reasons"]


def test_existing_lead_from_a_training_ad_is_not_changed_by_the_new_rule() -> None:
    lead = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Status": "new",
        "Telefon": "+49300000001",
        "Anzeigen-Titel": AZUBI,
    }
    r = _build([_firma()], [_ad("recA1", AZUBI)], [lead])
    assert not r["create"] and not r["skipped"]
    upd = r["update"][0]
    assert upd["Eligibility Status"] == "eligible"
    assert upd["Eligibility Gründe"] == ""
    assert upd["Anzeige"] == ["recA1"]


def test_group_companies_handles_prototype_key_names() -> None:
    """#299: ein Firmen-Schlüssel wie „constructor“ darf den Lauf nicht abbrechen."""
    ps = [
        posting(
            source_posting_id=f"SS-{i}",
            company_name=name,
            company_key=key,
            company_website_domain="",
            contact_phone="",
        )
        for i, (name, key) in enumerate(
            [
                ("Constructor", "constructor"),
                ("Constructor", "constructor"),
                ("Proto", "__proto__"),
                ("ToString", "tostring"),
            ]
        )
    ]
    existing = [{"id": "recOLDTEST0000001", "name": "Constructor", "company_key": "constructor"}]
    res = call(f"groupCompanies({js(ps)}, {js(existing)})")
    keys = sorted(c["company_key"] for c in res)
    assert keys.count("constructor") >= 1 and "__proto__" in keys and "tostring" in keys


def test_only_training_ads_never_create_a_lead_even_with_ambiguous_match() -> None:
    # Zwei vorhandene Leads mit demselben Firmen-Schlüssel: sonst „needs_review“ und ein neuer Lead.
    leads = [
        {"id": "recL1", "Firmen-Schlüssel": "testmuster", "Status": "new"},
        {"id": "recL2", "Firmen-Schlüssel": "testmuster", "Status": "new"},
    ]
    r = _build([_firma()], [_ad("recA1", AZUBI)], leads)
    assert not r["create"] and not r["update"]
    assert "only_training_ads" in r["skipped"][0]["reasons"]


def test_ambiguous_match_with_a_regular_ad_still_needs_review() -> None:
    leads = [
        {"id": "recL1", "Firmen-Schlüssel": "testmuster", "Status": "new"},
        {"id": "recL2", "Firmen-Schlüssel": "testmuster", "Status": "new"},
    ]
    r = _build([_firma()], [_ad("recA1", "Buchhalter (m/w/d)"), _ad("recA2", AZUBI)], leads)
    assert len(r["create"]) == 1
    assert r["create"][0]["Eligibility Status"] == "needs_review"
    assert r["create"][0]["Eligibility Gründe"] == "multiple_existing_leads"


# ---- #357: eine Sperre bleibt, auch wenn mehrere vorhandene Leads passen ----

_TWO_LEADS_SAME_KEY = [
    {"id": "recL1", "Firmen-Schlüssel": "testmuster", "Status": "new"},
    {"id": "recL2", "Firmen-Schlüssel": "testmuster", "Status": "new"},
]


def test_dnc_company_stays_blocked_with_ambiguous_key_match() -> None:
    r = _build([_firma(DNC=True)], [_ad("recA1", "Buchhalter (m/w/d) TEST")], _TWO_LEADS_SAME_KEY)
    assert not r["create"] and not r["update"]
    assert len(r["skipped"]) == 1
    assert "dnc" in r["skipped"][0]["reasons"]
    assert "multiple_existing_leads" not in r["skipped"][0]["reasons"]


def test_dnc_company_stays_blocked_with_ambiguous_phone_match() -> None:
    leads = [
        {"id": "recL1", "Firmen-Schlüssel": "anderefirma1", "Telefon": "+49300000001"},
        {"id": "recL2", "Firmen-Schlüssel": "anderefirma2", "Telefon": "+49300000001"},
    ]
    r = _build([_firma(DNC=True)], [_ad("recA1", "Buchhalter (m/w/d) TEST")], leads)
    assert not r["create"] and not r["update"]
    assert "dnc" in r["skipped"][0]["reasons"]


def test_excluded_company_stays_blocked_with_ambiguous_match() -> None:
    # Jede Sperre zählt, nicht nur DNC: hier ein Ausschluss aus dem Firmennamen.
    firma = _firma(Name="TEST Zeitarbeit Muster GmbH")
    r = _build([firma], [_ad("recA1", "Buchhalter (m/w/d) TEST")], _TWO_LEADS_SAME_KEY)
    assert not r["create"] and not r["update"]
    assert r["skipped"][0]["reasons"] == ["excluded_personaldienstleister"]


def test_training_ad_with_requirement_in_same_title_part_is_a_known_limit() -> None:
    """#357, Punkt 2: unverändert, bis Denis über die Wortregel entscheidet.

    Beide Titel haben dieselbe Form (Angebotswort am Anfang, Anforderungswort im selben Teil).
    Der erste ist seit #320 bewusst keine Azubi-Anzeige; der zweite ist die bekannte Grenze.
    """
    wanted = "Pflegefachkraft – Ausbildung zur Pflegefachkraft erwünscht"
    assert call(f"trainingAdKind({js(wanted)})") == ""
    assert call(f"trainingAdKind({js('Ausbildung zum Koch Erfahrung erwünscht')})") == ""
    # mit Trenner wird das Angebot erkannt
    assert (
        call(f"trainingAdKind({js('Ausbildung zum Koch – Erfahrung erwünscht')})") == "ausbildung"
    )


def test_ambiguous_match_keeps_the_other_review_reasons() -> None:
    # Graphify an PR #378: der Grund, der schon in die Prüfung führt, bleibt neben dem neuen stehen.
    firma = _firma(Abgleich="needs_review")
    r = _build([firma], [_ad("recA1", "Buchhalter (m/w/d) TEST")], _TWO_LEADS_SAME_KEY)
    assert len(r["create"]) == 1
    assert r["create"][0]["Eligibility Status"] == "needs_review"
    reasons = r["create"][0]["Eligibility Gründe"].split("\n")
    assert reasons[0] == "multiple_existing_leads"
    assert reasons[1:] == ["company_match_needs_review"]
    assert r["create"][0]["Rechtsgrundlage"] is None


@pytest.mark.parametrize(
    "name", ["TEST Samtgemeinde Musterheide", "TEST Abwasser-Zweckverband Muster"]
)
def test_existing_lead_of_a_public_employer_is_blocked_on_the_next_run(name: str) -> None:
    # #387: bestehender Lead einer solchen Firma wird beim nächsten Lauf gesperrt, nicht gelöscht.
    lead = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Status": "new",
        "Telefon": "+49300000001",
        "Anzeigen-Titel": "Buchhalter (m/w/d)",
    }
    r = _build([_firma(Name=name)], [_ad("recA1", "Buchhalter (m/w/d)")], [lead])
    assert not r["create"]
    upd = r["update"][0]
    assert upd["id"] == "recL1"
    assert upd["Eligibility Status"] == "blocked"
    assert "excluded_oeffentlich" in upd["Eligibility Gründe"]


def test_new_public_employer_gets_no_lead() -> None:
    r = _build(
        [_firma(Name="TEST Samtgemeinde Musterheide")], [_ad("recA1", "Buchhalter (m/w/d)")], []
    )
    assert not r["create"] and not r["update"]
    assert "excluded_oeffentlich" in r["skipped"][0]["reasons"]


# ---- #501: Wiederansprache – neue Anzeige einer bekannten Firma bringt einen neuen Anruf ----
# Entscheidung Denis 2026-12-17 (#500, Option B; E1 in #503). Alle Daten fiktiv.

RE_FROM = "2026-11-20T00:00:00+01:00"  # Config wiederansprache_ab
RE_OLD = "2026-11-10T09:00:00.000Z"  # Anzeige, die vor dem Einbau importiert wurde
RE_NEW = "2026-11-29T09:00:00.000Z"  # Anzeige, die danach importiert wurde
RE_RESET = {
    "Status": "new",
    "Wählbar": False,
    "Versuche": 0,
    "Nächster Versuch": None,
    "Nächster Schritt": None,
    "Rückruf am": None,
    "Prüfung Entscheidung": None,
    "Prüfung Gründe": "",
}


def _re_camp(cid: str, prio: int = 1, **kw: Any) -> dict[str, Any]:
    return {
        "id": cid,
        "Kampagnen-ID": cid,
        "Status": "Aktiv",
        "Start": "2026-11-01",
        "Priorität": prio,
    } | kw


def _re_rule(cid: str, **kw: Any) -> dict[str, Any]:
    return {"id": "recR" + cid, "Regel": "Regel " + cid, "Kampagne": [cid], "Aktiv": True} | kw


def _re_lead(**kw: Any) -> dict[str, Any]:
    base = {
        "id": "recL1",
        "Firma (Datensatz)": ["recF1"],
        "Firmen-Schlüssel": "testmuster",
        "Status": "closed_lost",
        "Nächster Schritt": "no_interest",
        "Telefon": "+49300000001",
        "Ansprechpartner": "Herr Alt",
        "Wählbar": True,
        "Versuche": 3,
        "Letzter Versuch": "2026-11-12T10:00:00.000Z",
        "Erstellt am": "2026-11-10T10:00:00.000Z",
        "Kampagne": ["recKB"],
        "Anzeige": ["recA1"],
        "Anzeigen-Titel": "Buchhalter (m/w/d)",
        "Prüfung Entscheidung": "freigegeben",
    }
    return base | kw


def _re_old_ad() -> dict[str, Any]:
    return _ad("recA1", "Buchhalter (m/w/d)", createdTime=RE_OLD)


def _re_new_ad(aid: str = "recA2", title: str = "Lagerist (m/w/d)", **kw: Any) -> dict[str, Any]:
    return _ad(aid, title, **({"createdTime": RE_NEW, "Veröffentlicht am": "2026-11-28"} | kw))


def _re_build(anzeigen: list, leads: list, firmen: list | None = None, **opts: Any) -> Any:
    args = ", ".join(js(x) for x in (firmen or [_firma()], anzeigen, leads))
    base = {
        "now": NOW,
        "campaigns": [_re_camp("recKA", 1), _re_camp("recKB", 2)],
        "leadRules": [_re_rule("recKA"), _re_rule("recKB")],
        "reapproachFrom": RE_FROM,
        "maxAttempts": 12,
    }
    return call(f"buildLeadRows({args}, {js(base | opts)})")


def _re_update(r: Any) -> dict[str, Any]:
    assert not r["create"] and len(r["update"]) == 1, r
    return r["update"][0]


def _restarted(upd: dict[str, Any]) -> bool:
    return upd.get("Status") == "new"


def _untouched(upd: dict[str, Any]) -> bool:
    """Kein Feld, das nur ein Neuanlauf schreibt."""
    return not ({*RE_RESET, "Anzeige", "Anzeigen-Titel", "Telefon", "Kampagne"} & set(upd))


def test_new_ad_restarts_a_finished_lead() -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()]))
    assert upd["id"] == "recL1"
    for field, value in RE_RESET.items():
        assert upd[field] == value, field
    # zurück in die Prüfung wie ein neuer Lead: bewertet ohne die frühere Ablehnung
    assert upd["Eligibility Status"] == "eligible"
    assert "previously_objected" not in upd["Eligibility Gründe"]
    # der Anruf gilt der neuen Anzeige
    # sie steht vorn; die frühere Anzeige bleibt als Verlauf dahinter
    assert upd["Anzeige"] == ["recA2", "recA1"]
    assert upd["Anzeigen-Titel"] == "Lagerist (m/w/d)"
    assert upd["Anzeigen-Datum"] == "2026-11-28"
    # alte Anrufdaten bleiben: der letzte Versuch wird nicht angefasst
    assert "Letzter Versuch" not in upd
    # Kontaktdaten, die der Lead hat, bleiben
    assert "Telefon" not in upd and "Ansprechpartner" not in upd


def test_restart_picks_the_campaign_again_by_priority() -> None:
    # Der Lead war in recKB; recKA hat die höhere Priorität und passt.
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()]))
    assert upd["Kampagne"] == ["recKA"]
    assert "regel Regel recKA" in upd["Regel-Version"]


def test_restart_needs_a_campaign_whose_rule_fits_the_new_ad() -> None:
    # Fundort und Alter der neuen Anzeige entscheiden, nicht die alten Anzeigen der Firma.
    rules = [_re_rule("recKA", Quellen=["indeed"]), _re_rule("recKB", Quellen=["indeed"])]
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()], leadRules=rules))
    assert _untouched(upd), upd
    only_b = [_re_rule("recKA", Quellen=["indeed"]), _re_rule("recKB")]
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()], leadRules=only_b))
    assert _restarted(upd) and upd["Kampagne"] == ["recKB"]


@pytest.mark.parametrize(
    ("lead", "firm"),
    [
        ({"DNC": True}, {}),
        ({"Status": "dnc"}, {}),
        ({}, {"DNC": True}),
    ],
)
def test_dnc_at_lead_or_company_never_restarts(lead: dict, firm: dict) -> None:
    r = _re_build([_re_old_ad(), _re_new_ad()], [_re_lead(**lead)], [_firma(**firm)])
    upd = _re_update(r)
    assert _untouched(upd), upd
    assert upd["Eligibility Status"] == "blocked" and "dnc" in upd["Eligibility Gründe"]


def test_dnc_of_another_lead_with_the_same_number_blocks_the_restart() -> None:
    # #518: die Sperre gilt für die Firma, auch wenn sie an einem anderen Lead steht.
    other = {"id": "recL2", "Status": "dnc", "DNC": True, "Telefon": "+49300000001"}
    r = _re_build([_re_old_ad(), _re_new_ad()], [_re_lead(), other])
    mine = [u for u in r["update"] if u["id"] == "recL1"][0]
    assert _untouched(mine), mine


def test_two_new_ads_in_one_run_are_one_restart() -> None:
    later = _re_new_ad("recA3", "Disponent (m/w/d)", createdTime="2026-11-29T15:00:00.000Z")
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad(), later], [_re_lead()]))
    assert _restarted(upd) and upd["Versuche"] == 0
    # beide hängen am Lead, die zuletzt importierte zuerst (für sie wird angerufen)
    assert upd["Anzeige"] == ["recA3", "recA2", "recA1"]
    assert upd["Anzeigen-Titel"] == "Disponent (m/w/d)"
    assert upd["Anzahl Rollen"] == 3


@pytest.mark.parametrize(
    "lead",
    [
        {"Status": "new", "Nächster Schritt": None, "Versuche": 0},  # offen, noch nicht angerufen
        {"Status": "new", "Nächster Schritt": None, "Versuche": 3},  # Versuche laufen noch
        {"Status": "reached", "Nächster Schritt": "callback_agreed"},  # Termin
        {"Status": "second_call_scheduled", "Nächster Schritt": "second_appointment_booked"},
        {"Status": "proposal_pending", "Nächster Schritt": "offer_promised"},
        {"Status": "payment_pending", "Nächster Schritt": "closed"},
        {"Status": "paid", "Nächster Schritt": "closed"},  # Kauf läuft noch
        {"Status": "onboarding_pending", "Nächster Schritt": "closed"},
    ],
)
def test_running_lead_is_not_reset_the_new_ad_is_only_linked(lead: dict) -> None:
    # Nur die Kampagne des Leads läuft: der Wechsel nach Priorität (#215) ist ein eigenes Thema
    only_b: dict[str, Any] = {"campaigns": [_re_camp("recKB", 2)]}
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead(**lead)], **only_b))
    assert not ({*RE_RESET, "Kampagne", "Anzeigen-Titel", "Telefon"} & set(upd)), upd
    # die Anzeige, für die angerufen wird, bleibt vorn
    assert upd["Anzeige"] == ["recA1", "recA2"]


def test_ad_linked_to_a_running_lead_does_not_restart_it_later() -> None:
    # Die Anzeige kam, als der Lead lief. Endet er danach ohne neuen Wählversuch (eingehender
    # Anruf, Handänderung), ist sie nicht mehr neu.
    lead = _re_lead(Anzeige=["recA1", "recA2"])
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [lead]))
    assert _untouched(upd), upd


def test_restarted_lead_is_not_restarted_again_for_the_same_ad() -> None:
    # nächster Lauf nach dem Neuanlauf: der Lead läuft;
    # später wieder abgeschlossen: die Anzeige ist bekannt
    after = _re_lead(Status="new", Versuche=0, Anzeige=["recA2"], Kampagne=["recKA"])
    after["Nächster Schritt"] = None
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [after]))
    assert _untouched(upd), upd
    closed = _re_lead(Anzeige=["recA2"], Kampagne=["recKA"])
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [closed]))
    assert _untouched(upd), upd


@pytest.mark.parametrize(
    "opts",
    [
        {"reapproachFrom": ""},  # Config-Schlüssel fehlt: aus
        {"reapproachFrom": None},
        {"reapproachFrom": "bald"},
        {"reapproachFrom": "2026"},
        {
            "reapproachFrom": "2026-11-29T09:00:00.000Z"
        },  # genau der Zeitpunkt der Anzeige: nicht danach
        {"reapproachFrom": "2026-12-01"},  # Anzeige vor dem Einbau importiert
    ],
)
def test_no_restart_without_a_start_time_or_for_ads_imported_before_it(opts: dict) -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()], **opts))
    assert _untouched(upd), upd


def test_first_run_after_the_change_does_not_reset_existing_leads() -> None:
    # Bestand: viele abgeschlossene Leads, jede Firma mit Anzeigen, die nach dem letzten Anruf
    # importiert wurden – aber vor dem Einbau. Keiner wird zurückgesetzt.
    firmen, anzeigen, leads = [], [], []
    for i in range(1, 6):
        fid = f"recF{i}"
        firmen.append(_firma(id=fid, Name=f"TEST Muster {i} GmbH") | {"Firmen-Schlüssel": f"t{i}"})
        phone = f"030 000010{i}"
        anzeigen.append(
            _ad(f"recA{i}a", "Buchhalter (m/w/d)", Firma=[fid], createdTime=RE_OLD)
            | {"Kontakt Telefon": phone}
        )
        anzeigen.append(
            _ad(
                f"recA{i}b", "Lagerist (m/w/d)", Firma=[fid], createdTime="2026-11-19T09:00:00.000Z"
            )
            | {"Kontakt Telefon": phone}
        )
        leads.append(
            _re_lead(id=f"recL{i}", Anzeige=[f"recA{i}a"])
            | {
                "Firma (Datensatz)": [fid],
                "Firmen-Schlüssel": f"t{i}",
                "Telefon": f"+4930000010{i}",
            }
        )
    r = _re_build(anzeigen, leads, firmen)
    assert not r["create"] and len(r["update"]) == 5
    assert all(_untouched(u) for u in r["update"]), r["update"]


def test_ad_without_creation_time_never_counts_as_new() -> None:
    ad2 = _re_new_ad()
    del ad2["createdTime"]
    upd = _re_update(_re_build([_re_old_ad(), ad2], [_re_lead()]))
    assert _untouched(upd), upd


def test_ad_imported_before_the_last_attempt_is_not_new() -> None:
    lead = _re_lead(**{"Letzter Versuch": "2026-11-29T12:00:00.000Z"})
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [lead]))
    assert _untouched(upd), upd


@pytest.mark.parametrize(
    "ad2",
    [
        {"Titel": AZUBI},  # #320: keine reguläre Anzeige
        {"Online": False},
    ],
)
def test_training_or_offline_ad_does_not_restart(ad2: dict) -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad() | ad2], [_re_lead()]))
    assert _untouched(upd), upd


def test_company_blocked_as_a_new_lead_is_not_restarted() -> None:
    firm = _firma(Name="TEST Samtgemeinde Musterheide")
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()], [firm]))
    assert _untouched(upd), upd
    assert upd["Eligibility Status"] == "blocked"


@pytest.mark.parametrize("status", ["closed_lost", "no_fit", "fulfilled"])
def test_no_interest_no_fit_and_customers_are_approached_again(status: str) -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead(Status=status)]))
    assert _restarted(upd), upd


@pytest.mark.parametrize(
    ("lead", "restart"),
    [
        ({"Status": "new", "Versuche": 12}, True),
        ({"Status": "reached", "Versuche": 13}, True),
        ({"Status": "new", "Versuche": 11}, False),
        ({"Status": "new", "Versuche": 12, "Rückruf am": "2026-12-02T10:00:00+01:00"}, False),
        ({"Status": "new", "Versuche": 12, "Rückruf am": "2026-11-20T10:00:00+01:00"}, True),
        ({"Status": "qualified", "Versuche": 12}, False),
    ],
)
def test_lead_with_all_attempts_used_counts_as_finished(lead: dict, restart: bool) -> None:
    row = _re_lead(**lead)
    row["Nächster Schritt"] = None
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [row]))
    assert _restarted(upd) is restart, upd


def test_attempt_limit_unknown_means_running() -> None:
    row = _re_lead(Status="new", Versuche=40)
    row["Nächster Schritt"] = None
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [row], maxAttempts=None))
    assert not _restarted(upd)


def test_restart_fills_only_contact_data_the_lead_has_lost() -> None:
    # Löschfrist (#154) hat die Personendaten geleert:
    # Kontakt aus den Anzeigen, wie bei einem neuen Lead.
    lead = _re_lead(Telefon="", Ansprechpartner="", Wählbar=False)
    ad2 = _re_new_ad() | {"Kontakt Name": "Frau Neu", "Kontakt E-Mail": "neu@example.test"}
    upd = _re_update(_re_build([_re_old_ad(), ad2], [lead]))
    assert _restarted(upd)
    assert upd["Telefon"] == "+49300000001"
    assert upd["Ansprechpartner"] == "Frau Neu"
    assert upd["E-Mail"] == "neu@example.test"


def test_restart_does_not_take_a_number_of_another_companys_lead() -> None:
    # #518: Die Nummer aus der Anzeige gehört schon zum Lead einer anderen Firma.
    lead = _re_lead(Telefon="")
    other = {
        "id": "recL2",
        "Firma (Datensatz)": ["recF2"],
        "Firmen-Schlüssel": "testandere",
        "Status": "new",
        "Telefon": "+49300000001",
    }
    r = _re_build([_re_old_ad(), _re_new_ad()], [lead, other])
    upd = [u for u in r["update"] if u["id"] == "recL1"][0]
    assert _restarted(upd)
    assert "Telefon" not in upd
    assert upd["Eligibility Status"] == "needs_review"
    assert upd["Eligibility Gründe"].split("\n")[0] == "phone_of_other_company"
    assert upd["Rechtsgrundlage"] is None


def test_restart_clears_an_old_rejection() -> None:
    lead = _re_lead(**{"Prüfung Entscheidung": "abgelehnt", "Prüfung Gründe": "alt"})
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [lead]))
    assert _restarted(upd)
    assert upd["Prüfung Entscheidung"] is None and upd["Prüfung Gründe"] == ""
    assert upd["Eligibility Status"] == "eligible"


def test_leads_aus_firmen_passes_config_to_the_restart() -> None:
    """Der Code-Node liest wiederansprache_ab und die Versuchsgrenze aus „Config lesen“."""
    from n8n_code import config_rows, extract_js, load_src

    code = extract_js(load_src("leads-aus-firmen.ts"), "Leads berechnen")
    nodes = {
        "Firmen lesen": [_firma()],
        "Stellenanzeigen lesen": [_re_old_ad(), _re_new_ad()],
        "Leads lesen": [_re_lead(Testdaten=True)],
        "Kampagnen lesen": [_re_camp("recKA", 1)],
        "Lead-Regeln lesen": [_re_rule("recKA")],
    }

    def run(config: list | None) -> dict[str, Any]:
        full = nodes | ({} if config is None else {"Config lesen": config})
        out = run_node(code, nodes=full, now=NOW)
        # Test-Lead: ohne leads_nur_testdaten = false kommt eine Zeile mit dem Modus dazu (#650)
        assert out.pop()["json"]["_op"] == "none", out
        assert len(out) == 1 and out[0]["json"]["_op"] == "update", out
        return out[0]["json"]

    assert _restarted(run(config_rows(wiederansprache_ab=RE_FROM)))
    # fail-closed: Schlüssel fehlt, leer, doppelt, Config nicht lesbar oder Node fehlt
    assert _untouched(run([]))
    assert _untouched(run(config_rows(wiederansprache_ab="")))
    twice = config_rows(wiederansprache_ab=RE_FROM) + config_rows(wiederansprache_ab=RE_FROM)
    assert _untouched(run(twice))
    assert _untouched(run([{"error": "kaputt"}]))
    assert _untouched(run(None))
    # Versuchsgrenze wie in „Agent-Tools“: höchstens retry_cycles × 4
    nodes["Leads lesen"] = [
        _re_lead(Status="new", Versuche=4, Testdaten=True) | {"Nächster Schritt": None}
    ]
    assert not _restarted(run(config_rows(wiederansprache_ab=RE_FROM)))
    assert _restarted(run(config_rows(wiederansprache_ab=RE_FROM, retry_cycles="1")))
    assert _restarted(run(config_rows(wiederansprache_ab=RE_FROM, max_attempts="4")))
    # keine Zahl = Vorgabe (12 bzw. 3), nicht NaN: verbrauchte Leads zählen weiter als abgeschlossen
    nodes["Leads lesen"] = [
        _re_lead(Status="new", Versuche=12, Testdaten=True) | {"Nächster Schritt": None}
    ]
    for broken in ({"max_attempts": "zwölf"}, {"retry_cycles": "drei"}):
        assert _restarted(run(config_rows(wiederansprache_ab=RE_FROM, **broken))), broken
    # #629: ein geleerter Lead gilt nach der Frist aus Config als abgeschlossen
    emptied = _re_lead(
        **(RE_EMPTY | {"Status": "new", "Versuche": 0, "Nächster Schritt": None, "Testdaten": True})
    )
    nodes["Leads lesen"] = [emptied]
    assert _restarted(
        run(config_rows(wiederansprache_ab=RE_FROM, loeschfrist_nicht_kunde_monate="6"))
    )
    assert not _restarted(run(config_rows(wiederansprache_ab=RE_FROM)))
    src = load_src("leads-aus-firmen.ts")
    assert "{Schlüssel}='loeschfrist_nicht_kunde_monate'" in src and "'Neuanlauf am'" in src


def test_inactive_lead_is_restarted() -> None:
    # Agent-Tools setzt inactive, wenn die Wählversuche verbraucht sind (ADR-0016).
    lead = _re_lead(Status="inactive", Versuche=12) | {"Nächster Schritt": None}
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [lead]))
    assert _restarted(upd) and upd["Versuche"] == 0


def _re_twin() -> dict[str, Any]:
    """Zweiter Firmen-Datensatz mit demselben Schlüssel; der Lead hängt nur an recF1."""
    return _firma(id="recF2")


def test_two_companies_with_the_same_key_are_one_restart() -> None:
    ads = [_re_old_ad(), _re_new_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    for firmen in ([_firma(), _re_twin()], [_re_twin(), _firma()]):
        upd = _re_update(_re_build(ads, [_re_lead()], firmen))
        assert _restarted(upd)
        # keine der neuen Anzeigen geht verloren, die frühere bleibt dahinter
        assert sorted(upd["Anzeige"][:2]) == ["recA2", "recA3"] and upd["Anzeige"][2:] == ["recA1"]


def test_two_companies_with_the_same_key_link_all_ads_to_a_running_lead() -> None:
    ads = [_re_old_ad(), _re_new_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    lead = _re_lead(Status="new", Versuche=3) | {"Nächster Schritt": None}
    r = _re_build(ads, [lead], [_firma(), _re_twin()])
    last = [u for u in r["update"] if u["id"] == "recL1"][-1]
    assert not _restarted(last)
    assert last["Anzeige"] == ["recA1", "recA2", "recA3"]


def test_two_restarts_in_one_run_do_not_get_the_same_number() -> None:
    # Beide Leads haben keine Nummer mehr; die neuen Anzeigen nennen dieselbe.
    phone = {"Kontakt Telefon": "+49 30 0000099"}
    ads = [
        _re_new_ad("recA2", **phone),
        _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"], **phone),
    ]
    leads = [
        _re_lead(Telefon="", Anzeige=[]),
        _re_lead(id="recL2", Telefon="", Anzeige=[])
        | {"Firma (Datensatz)": ["recF2"], "Firmen-Schlüssel": "testandere"},
    ]
    firmen = [
        _firma(),
        _firma(id="recF2", Name="TEST Andere GmbH") | {"Firmen-Schlüssel": "testandere"},
    ]
    r = _re_build(ads, leads, firmen)
    first, second = r["update"]
    assert _restarted(first) and _restarted(second)
    assert first["Telefon"] and "Telefon" not in second
    assert second["Eligibility Status"] == "needs_review"
    assert second["Eligibility Gründe"].startswith("phone_of_other_company")


def test_two_companies_with_the_same_key_give_one_update_row() -> None:
    # Die erste Firma hat keine neue Anzeige (normale Zeile), die zweite startet den Lead neu.
    ads = [_re_old_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    for firmen in ([_firma(), _re_twin()], [_re_twin(), _firma()]):
        upd = _re_update(_re_build(ads, [_re_lead()], firmen))
        assert _restarted(upd) and upd["Anzeige"] == ["recA3", "recA1"]
    # ohne neue Anzeige: zwei Firmen, weiter eine Zeile
    assert _untouched(_re_update(_re_build([_re_old_ad()], [_re_lead()], [_firma(), _re_twin()])))


def test_second_company_does_not_wipe_ad_links_of_a_running_lead() -> None:
    # Der Lead hat noch keine Anzeige verknüpft. Eine Firma bringt eine neue Anzeige, die andere
    # findet nur die Anzeige mit dem Titel des Leads.
    lead = _re_lead(Status="new", Versuche=3, Anzeige=[]) | {
        "Nächster Schritt": None,
        "Anzeigen-Titel": "Buchhalter (m/w/d)",
    }
    ads = [_re_new_ad(), _ad("recA1", "Buchhalter (m/w/d)", createdTime=RE_OLD, Firma=["recF2"])]
    for firmen in ([_firma(), _re_twin()], [_re_twin(), _firma()]):
        upd = _re_update(_re_build(ads, [lead], firmen))
        assert not _restarted(upd)
        assert "recA2" in upd["Anzeige"], upd["Anzeige"]
    # die Anzeige mit dem Titel des Leads bleibt vorn, wenn sie zuerst verknüpft wurde
    assert upd["Anzeige"] == ["recA1", "recA2"]


# Zwei Firmen-Datensätze, ein Lead: Das Ergebnis hängt nicht an der Reihenfolge der Datensätze.
_TWIN_ORDERS = [lambda a, b: [a, b], lambda a, b: [b, a]]


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_records_restart_once_with_all_new_ads_newest_first(order: Any) -> None:
    later = _re_new_ad(
        "recA3", "Disponent (m/w/d)", Firma=["recF2"], createdTime="2026-11-29T15:00:00.000Z"
    )
    r = _re_build([_re_old_ad(), _re_new_ad(), later], [_re_lead()], order(_firma(), _re_twin()))
    upd = _re_update(r)
    assert _restarted(upd) and upd["Versuche"] == 0
    assert upd["Anzeige"] == ["recA3", "recA2", "recA1"]
    assert upd["Anzeigen-Titel"] == "Disponent (m/w/d)"


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_record_with_dnc_blocks_the_restart(order: Any) -> None:
    # DNC an einem der Datensätze, die den Lead treffen: kein Neuanlauf, keine Verknüpfung.
    # Andere PLZ: über den Namen allein wäre recF1 nur möglicher Namensvetter, nicht gesperrt.
    twin = _re_twin() | {"DNC": True, "PLZ": "80331"}
    ads = [_re_old_ad(), _re_new_ad()]
    for lead in (_re_lead(), _re_lead(Status="new", Versuche=3) | {"Nächster Schritt": None}):
        upd = _re_update(_re_build(ads, [lead], order(_firma(PLZ="10115"), twin)))
        assert not _restarted(upd) and "Anzeige" not in upd and "Versuche" not in upd, upd
    # Gegenprobe: ohne DNC am zweiten Datensatz startet derselbe Fall neu
    free = _re_twin() | {"PLZ": "80331"}
    assert _restarted(_re_update(_re_build(ads, [_re_lead()], order(_firma(PLZ="10115"), free))))


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_records_link_all_new_ads_to_a_running_lead(order: Any) -> None:
    ads = [_re_old_ad(), _re_new_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    lead = _re_lead(Status="new", Versuche=3) | {"Nächster Schritt": None}
    upd = _re_update(_re_build(ads, [lead], order(_firma(), _re_twin())))
    assert not _restarted(upd)
    assert upd["Anzeige"] == ["recA1", "recA2", "recA3"]


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_record_without_own_new_ad_does_not_start_the_restart(order: Any) -> None:
    # Nur der Datensatz mit der neuen Anzeige startet neu; es bleibt bei einer Zeile.
    ads = [_re_old_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    upd = _re_update(_re_build(ads, [_re_lead()], order(_firma(), _re_twin())))
    for field, value in RE_RESET.items():
        assert upd[field] == value, field
    assert upd["Anzeige"] == ["recA3", "recA1"]
    assert upd["Firma (Datensatz)"] == ["recF2"]


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_records_first_run_does_not_reset_anything(order: Any) -> None:
    # ohne Stichtag: auch mit zwei Datensätzen je Lead passiert nichts
    ads = [_re_old_ad(), _re_new_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    r = _re_build(ads, [_re_lead()], order(_firma(), _re_twin()), reapproachFrom="")
    assert _untouched(_re_update(r))


def test_failed_restart_leaves_the_new_ad_new() -> None:
    # Keine Kampagne passt: Die neue Anzeige wird nicht über den Titel verknüpft, sonst wäre sie
    # beim nächsten Lauf nicht mehr neu.
    lead = _re_lead(Anzeige=[]) | {"Anzeigen-Titel": "Lagerist (m/w/d)"}
    upd = _re_update(_re_build([_re_new_ad()], [lead], campaigns=[]))
    assert _untouched(upd), upd
    # nächster Lauf mit Kampagne: Neuanlauf
    assert _restarted(_re_update(_re_build([_re_new_ad()], [lead])))


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_restart_and_new_lead_do_not_get_the_same_number(order: Any) -> None:
    phone = {"Kontakt Telefon": "+49 30 0000099"}
    other = _firma(id="recF3", Name="TEST Dritte GmbH") | {"Firmen-Schlüssel": "testdritte"}
    ads = [_re_new_ad(**phone), _re_new_ad("recA9", "Fahrer (m/w/d)", Firma=["recF3"], **phone)]
    r = _re_build(ads, [_re_lead(Telefon="", Anzeige=[])], order(_firma(), other))
    upd, new = _re_update({**r, "create": []}), r["create"][0]
    assert _restarted(upd) and len(r["create"]) == 1
    flagged = [
        x for x in (upd, new) if x["Eligibility Gründe"].startswith("phone_of_other_company")
    ]
    assert len(flagged) == 1 and flagged[0]["Eligibility Status"] == "needs_review"
    # die Nummer steht nur an einem der beiden, oder der andere wartet auf die Prüfung
    assert "Telefon" not in upd or new["Eligibility Status"] == "needs_review"


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_records_same_restart_in_either_order(order: Any) -> None:
    # Beide Datensätze haben eine neue Anzeige mit eigener Nummer; der Lead hat keine mehr.
    ads = [
        _re_old_ad(),
        _re_new_ad(**{"Kontakt Telefon": "+49 30 0000011"}),
        _re_new_ad(
            "recA3",
            "Disponent (m/w/d)",
            Firma=["recF2"],
            createdTime="2026-11-29T15:00:00.000Z",
            **{"Kontakt Telefon": "+49 30 0000022"},
        ),
    ]
    upd = _re_update(_re_build(ads, [_re_lead(Telefon="")], order(_firma(), _re_twin())))
    # der Datensatz mit der zuletzt importierten Anzeige startet neu
    assert _restarted(upd)
    assert upd["Firma (Datensatz)"] == ["recF2"]
    assert upd["Telefon"] == "+49300000022"
    assert upd["Anzeige"] == ["recA3", "recA2", "recA1"]


@pytest.mark.parametrize("order", _TWIN_ORDERS)
def test_twin_records_keep_the_ad_with_the_leads_title(order: Any) -> None:
    # Lead ohne Verknüpfung; ein Datensatz hat die Anzeige mit seinem Titel, der andere die neue.
    lead = _re_lead(Anzeige=[]) | {"Anzeigen-Titel": "Buchhalter (m/w/d)"}
    ads = [_re_old_ad(), _re_new_ad("recA3", "Disponent (m/w/d)", Firma=["recF2"])]
    upd = _re_update(_re_build(ads, [lead], order(_firma(), _re_twin())))
    assert _restarted(upd) and upd["Anzeige"] == ["recA3", "recA1"]


@pytest.mark.parametrize(
    "old",
    [
        {"Sprache": "en"},  # frühere Anzeige in anderer Sprache
        {"Quelle": "unbekanntes-portal"},  # Quelle nicht (mehr) erlaubt
        {"Online": False, "Zuletzt gesehen": "2026-08-01T09:00:00+02:00"},  # lange offline
    ],
)
def test_old_ads_do_not_block_the_restart(old: dict) -> None:
    # Bewertet wird der Neuanlauf nur nach den neuen Anzeigen.
    old_ad = _re_old_ad() | old
    upd = _re_update(_re_build([old_ad, _re_new_ad()], [_re_lead()]))
    assert _restarted(upd) and upd["Eligibility Status"] == "eligible", upd


@pytest.mark.parametrize("new", [{"Sprache": "en"}, {"Quelle": "unbekanntes-portal"}])
def test_new_ad_that_is_not_allowed_does_not_restart(new: dict) -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad(**new)], [_re_lead()]))
    assert not _restarted(upd) and "Anzeige" not in upd, upd


def test_restart_keeps_the_leads_number_when_the_new_ad_has_none() -> None:
    ads = [_re_old_ad() | {"Kontakt Telefon": ""}, _re_new_ad(**{"Kontakt Telefon": ""})]
    upd = _re_update(_re_build(ads, [_re_lead()]))
    assert _restarted(upd) and "Telefon" not in upd
    assert "no_phone_from_ad" not in upd["Eligibility Gründe"]
    # ohne Nummer am Lead und in den Anzeigen: kein Neuanlauf
    assert not _restarted(_re_update(_re_build(ads, [_re_lead(Telefon="")])))


# ---- #629: Neuanlauf und Löschfrist, #630: Portal der Anzeige ----

# So hinterlässt die Löschfrist einen Lead: ohne Kontaktdaten, letzter Kontakt vor über 6 Monaten.
RE_EMPTY = {
    "Telefon": "",
    "Ansprechpartner": "",
    "Rolle": "",
    "E-Mail": "",
    "Wählbar": False,
    "Erstellt am": "2026-01-10T10:00:00.000Z",
    "Letzter Versuch": "2026-01-12T10:00:00.000Z",
}


def _re_emptied(lead: dict, **opts: Any) -> dict[str, Any]:
    ads = [_re_old_ad(), _re_new_ad()]
    return _re_update(_re_build(ads, [lead], **({"deletionMonths": 6} | opts)))


@pytest.mark.parametrize(
    ("now", "last"),
    [
        # Monatsende: 31.8. + 6 Monate gibt es nicht; die Löschfrist rechnet mit dem 28.2.
        ("2027-02-28T12:00:00+00:00", "2026-08-28T11:00:00.000Z"),
        ("2027-03-01T03:15:00+01:00", "2026-08-31T10:00:00.000Z"),
        ("2027-08-31T12:00:00+00:00", "2027-02-28T10:00:00.000Z"),
        ("2027-08-31T12:00:00+00:00", "2027-03-01T10:00:00.000Z"),
        ("2026-12-01T12:00:00+00:00", "2026-06-01T11:59:00.000Z"),
        ("2026-12-01T12:00:00+00:00", "2026-06-01T12:01:00.000Z"),
    ],
)
def test_emptied_uses_the_same_end_as_the_deletion_workflow(now: str, last: str) -> None:
    from n8n_code import config_rows, extract_js, first_json, load_src

    row = {"id": "recL1", "Status": "new", "Letzter Versuch": last, "Erstellt am": last}
    nodes = {
        "Load config": config_rows(loeschfrist_nicht_kunde_monate="6"),
        "Find leads": [row | {"Ansprechpartner": "Frau Test"}],
        "Find ads": [],
    }
    plan = first_json(
        run_node(extract_js(load_src("loeschfrist.ts"), "Plan deletion"), nodes=nodes, now=now)
    )
    assert call(f"leadEmptied({js(row)}, {js(now)}, 6)") is (plan["count"] == 1)


def test_restart_records_its_time_for_the_deletion_period() -> None:
    upd = _re_update(_re_build([_re_old_ad(), _re_new_ad()], [_re_lead()]))
    assert upd["Neuanlauf am"] == NOW
    # nur ein Neuanlauf schreibt das Feld: weder ein laufender Lead noch ein neuer
    running = _re_lead(Status="qualified")
    assert "Neuanlauf am" not in _re_update(_re_build([_re_old_ad(), _re_new_ad()], [running]))
    assert "Neuanlauf am" not in _re_build([_re_new_ad()], [])["create"][0]


@pytest.mark.parametrize(
    "status",
    ["new", "reached", "qualified", "proposal_pending", "second_call_scheduled", "negotiating"],
)
def test_lead_emptied_by_the_deletion_period_restarts_with_a_new_ad(status: str) -> None:
    lead = _re_lead(**(RE_EMPTY | {"Status": status, "Versuche": 0, "Nächster Schritt": None}))
    upd = _re_emptied(lead)
    assert _restarted(upd) and upd["Telefon"] == "+49300000001", upd


@pytest.mark.parametrize(
    "kept",
    [
        {"Telefon": "+49300000001"},
        {"Ansprechpartner": "Frau Test"},
        {"Rolle": "Leitung"},
        {"E-Mail": "test@example.invalid"},
        {"Rückruf am": "2026-12-05T10:00:00.000Z"},
        {"Reserviert bis": "2026-12-05T10:00:00.000Z"},
        # Frist nicht abgelaufen: ein Lead, der nie Kontaktdaten hatte, ist nicht geleert
        {"Letzter Versuch": "2026-11-12T10:00:00.000Z"},
        {"Letzter Versuch": None, "Erstellt am": "2026-11-10T10:00:00.000Z"},
        {"Neuanlauf am": "2026-10-01T10:00:00.000Z"},
        {"Letzter Versuch": None, "Erstellt am": None},
        {"Status": "verbally_closed"},
        {"Status": "payment_pending"},
        {"Status": "paid"},
        {"Status": "onboarding_pending"},
    ],
)
def test_lead_with_contact_data_callback_or_purchase_keeps_running(kept: dict) -> None:
    lead = _re_lead(**(RE_EMPTY | {"Status": "new", "Versuche": 0, "Nächster Schritt": None}))
    upd = _re_emptied(lead | kept | {"Prüfung Entscheidung": "abgelehnt"})
    assert not _restarted(upd) and "Neuanlauf am" not in upd, upd
    assert "Prüfung Entscheidung" not in upd  # die Entscheidung eines Menschen bleibt


@pytest.mark.parametrize(
    ("months", "last", "restarts"),
    [
        (6, "2026-05-29T10:00:00.000Z", True),
        (6, "2026-06-02T10:00:00.000Z", False),
        (1, "2026-10-15T10:00:00.000Z", False),  # jünger als der späteste Zweittermin (60 Tage)
        (1, "2026-09-15T10:00:00.000Z", True),
        (None, "2026-01-12T10:00:00.000Z", False),  # Config fehlt: 60 Monate, wie in der Löschfrist
        (0, "2026-01-12T10:00:00.000Z", False),
    ],
)
def test_emptied_needs_the_configured_deletion_period(
    months: int | None, last: str, restarts: bool
) -> None:
    lead = _re_lead(**(RE_EMPTY | {"Status": "new", "Versuche": 0, "Letzter Versuch": last}))
    assert _restarted(_re_emptied(lead, deletionMonths=months)) is restarts


@pytest.mark.parametrize("lock", [{"DNC": True}, {"Status": "dnc"}])
def test_emptied_dnc_lead_stays_locked(lock: dict) -> None:
    lead = _re_lead(**(RE_EMPTY | {"Status": "new", "Versuche": 0} | lock))
    assert _untouched(_re_emptied(lead))


@pytest.mark.parametrize("old_online", [False, True])
def test_restart_names_only_the_portal_of_the_new_ad(old_online: bool) -> None:
    old = _re_old_ad() | {"Quelle": "stepstone", "Online": old_online}
    upd = _re_update(_re_build([old, _re_new_ad(Quelle="indeed")], [_re_lead()]))
    assert upd["Anzeigen-Titel"] == "Lagerist (m/w/d)"
    assert upd["Quelle Portal"] == "indeed"


def test_same_job_on_two_portals_names_both() -> None:
    twin = _re_new_ad("recA3", Quelle="stepstone", createdTime="2026-11-29T08:00:00.000Z")
    ads = [_re_old_ad(), _re_new_ad(Quelle="indeed"), twin]
    assert _re_update(_re_build(ads, [_re_lead()]))["Quelle Portal"] == "indeed, stepstone"
    ads[2] = twin | {"Online": False}
    assert _re_update(_re_build(ads, [_re_lead()]))["Quelle Portal"] == "indeed"


def test_new_lead_names_only_the_portal_of_its_ad() -> None:
    other = _re_old_ad() | {"Quelle": "stepstone", "Zuletzt gesehen": "2026-11-20T09:00:00+01:00"}
    new = _re_build([other, _re_new_ad(Quelle="indeed")], [])["create"][0]
    assert (new["Anzeigen-Titel"], new["Quelle Portal"]) == ("Lagerist (m/w/d)", "indeed")


def test_new_lead_from_an_offline_ad_prefers_the_portal_where_the_job_is_online() -> None:
    gone = _re_new_ad(Quelle="stepstone", Online=False)
    live = _re_new_ad("recA3", Quelle="indeed", **{"Zuletzt gesehen": "2026-11-29T09:00:00+01:00"})
    new = _re_build([gone, live], [])["create"][0]
    # #645: auch die verknüpfte Anzeige ist die, die online ist
    assert new["Anzeige"] == ["recA3"] and new["Quelle Portal"] == "indeed"


def test_new_lead_is_about_the_newest_ad_that_is_online() -> None:
    newest = _re_new_ad(Quelle="stepstone", Online=False)
    older = _re_old_ad() | {"Quelle": "indeed", "Zuletzt gesehen": "2026-11-20T09:00:00+01:00"}
    new = _re_build([newest, older | {"Online": True}], [])["create"][0]
    assert (new["Anzeigen-Titel"], new["Quelle Portal"]) == ("Buchhalter (m/w/d)", "indeed")
    assert new["Anzeige"] == [older["id"]]
    # ganz ohne Online-Anzeige entsteht kein Lead
    assert _re_build([newest, older | {"Online": False}], [])["create"] == []


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Ihre Ansprechpartnerin: Frau Anna Freitag", "Frau Anna Freitag"),
        ("Ihr Ansprechpartner: Herr Freitag, Tel. 030 0000000", "Herr Freitag"),
        ("Ihr Ansprechpartner: Peter Freitag, Tel. 030 0000000", "Peter Freitag"),
        ("Ihre Ansprechpartnerin: Frau Anna von Freitag", "Frau Anna von Freitag"),
        # Wochentag hinter dem Nachnamen
        ("Ihre Ansprechpartnerin: Frau Muster Freitag 9 bis 12 Uhr", "Frau Muster"),
        ("Ihre Ansprechpartnerin: Frau Anna Muster Freitag 9 bis 12 Uhr", "Frau Anna Muster"),
        ("Ihre Ansprechpartnerin: Frau Anna Freitag Montag bis Mittwoch", "Frau Anna Freitag"),
    ],
)
def test_surname_freitag_is_not_a_weekday(text: str, name: str) -> None:
    assert call(f"contactInText({js(text)}, 'TEST Musterbau GmbH')") == name


def test_portals_of_an_ad() -> None:
    def portals(*ads: tuple[str, str, bool]) -> str:
        rows = [{"source": s, "title": t, "online": o} for s, t, o in ads]
        return call(f"(() => {{ const p = {js(rows)}; return adPortals(p[0], p); }})()")

    assert portals(("indeed", "A", True), ("stepstone", "B", True)) == "indeed"
    # nirgends mehr online: das Portal, auf dem die Anzeige stand
    assert portals(("stepstone", "A", False), ("indeed", "B", True)) == "stepstone"
    # ohne Titel zählt nur die Anzeige selbst
    assert portals(("indeed", "", True), ("stepstone", "", True)) == "indeed"
    assert call("adPortals(undefined, [])") == ""


def test_opening_sentence_names_the_portal_the_ad_is_on(call_ctx: Any) -> None:
    from dataclasses import replace

    from stepsales_agent.prompts import _anlass

    old = _re_old_ad() | {"Quelle": "stepstone", "Online": False}
    upd = _re_update(_re_build([old, _re_new_ad(Quelle="indeed")], [_re_lead()]))
    lead = replace(
        call_ctx.lead, anzeigen_titel=upd["Anzeigen-Titel"], quelle_portal=upd["Quelle Portal"]
    )
    text = _anlass(replace(call_ctx, lead=lead))
    assert "Indeed" in text and "StepStone" not in text
