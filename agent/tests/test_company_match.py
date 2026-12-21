"""#518 (Befund M12): Firmen-Abgleich und DNC an der Firma. Alle Daten sind erfunden.

Fälle aus der Tiefenprüfung vom 2026-12-17:
- geteilte Domains (Portale, Bewerbersysteme, Social Media, Freemail) legen Firmen zusammen,
- die gleiche Nummer allein legt Firmen zusammen und hängt einen Lead um,
- DNC gilt nur am einen Lead,
- der Prüfvermerk „Abgleich“ wird beim nächsten Abruf überschrieben.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from n8n_code import SRC_DIR, extract_js, run_node

LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
NOW = "2026-12-01T10:00:00+01:00"
CTX = {
    "source": "stepstone",
    "fetched_at": "2026-11-30T09:00:00+01:00",
    "provider_run_id": "RUN-TEST-518",
}


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def call(expr: str) -> Any:
    return run_node(LIB + "\nreturn " + expr + ";")


# ---------- geteilte Domains ----------


@pytest.mark.parametrize(
    "url",
    [
        "https://www.facebook.com/testmuster",
        "facebook.com",
        "https://de-de.facebook.com/testmuster",
        "https://www.instagram.com/testmuster",
        "https://join.com/companies/testmuster",
        "https://testmuster.jobs.personio.de",
        "https://testmuster.jobs.personio.com/job/1",
        "https://testmuster.softgarden.io",
        "https://testmuster.recruitee.com",
        "https://boards.greenhouse.io/testmuster",
        "https://testmuster.wixsite.com/home",
        "https://linktr.ee/testmuster",
        "https://www.kununu.com/de/testmuster",
        "https://www.xing.com/pages/testmuster",
        "https://de.indeed.com/cmp/testmuster",
        "https://www.gmx.de",
        "https://gmail.com",
    ],
)
def test_shared_domain_is_no_company_domain(url: str) -> None:
    assert call(f"normDomain({js(url)})") == ""


@pytest.mark.parametrize(
    ("url", "host"),
    [
        ("https://www.test-muster.example.com/karriere", "test-muster.example.com"),
        ("test-facebook-agentur.example.com", "test-facebook-agentur.example.com"),
        ("https://joinery-test.example.com", "joinery-test.example.com"),
        ("https://personio-partner-test.example.com", "personio-partner-test.example.com"),
        # nur die genaue Domain zählt, nicht jede Endung mit demselben Namen
        ("https://join.example.com", "join.example.com"),
    ],
)
def test_real_company_domain_stays(url: str, host: str) -> None:
    assert call(f"normDomain({js(url)})") == host


@pytest.mark.parametrize(
    "email",
    ["bewerbung@testmuster.jobs.personio.de", "jobs@join.com", "info@facebook.com", "a@gmx.de"],
)
def test_email_at_a_shared_domain_gives_no_company_domain(email: str) -> None:
    assert call(f"emailDomain({js(email)})") == ""


def raw(**over: Any) -> dict[str, Any]:
    item = {
        "id": "SS-1",
        "url": "https://www.stepstone.de/stellenangebote--test-1",
        "title": "Buchhalter (m/w/d)",
        "company": "TEST Alpha GmbH",
        "description": "Wir suchen für unser Team einen Buchhalter mit Erfahrung.",
        "postalCode": "50667",
        "city": "Köln",
        "companyUrl": "",
        "phone": "",
    }
    item.update(over)
    return item


def group(items: list[dict[str, Any]], existing: list[dict[str, Any]] | None = None) -> Any:
    return run_node(
        LIB
        + f"\nconst ps = {js(items)}.map((i) => normalizePosting(i, {js(CTX)}).posting);"
        + f"\nreturn groupCompanies(ps, {js(existing or [])});"
    )


def test_two_companies_with_the_same_social_media_page_stay_apart() -> None:
    a = raw(companyUrl="https://www.facebook.com/testalpha")
    b = raw(
        id="SS-2",
        company="TEST Beta GmbH",
        postalCode="80331",
        companyUrl="https://www.facebook.com/testbeta",
    )
    res = group([a, b])
    assert sorted(c["company_key"] for c in res) == ["testalpha", "testbeta"]
    assert all(c["website_domain"] == "" and c["status"] == "ok" for c in res)


@pytest.mark.parametrize(
    "url", ["https://join.com/companies/x", "https://x.jobs.personio.de", "facebook.com"]
)
def test_stored_shared_domain_of_a_known_company_matches_nobody(url: str) -> None:
    existing = [
        {
            "id": "recFIRMTEST0001",
            "name": "TEST Alpha GmbH",
            "postal_code": "50667",
            "website_domain": url,
            "website_domain_source": "website",
        }
    ]
    res = group(
        [raw(id="SS-2", company="TEST Beta GmbH", postalCode="80331", companyUrl=url)], existing
    )
    assert len(res) == 1
    assert res[0]["id"] == "" and res[0]["company_key"] == "testbeta"
    assert res[0]["match"] == "new" and res[0]["status"] == "ok"


def test_known_company_with_a_stored_shared_domain_loses_it() -> None:
    existing = [
        {
            "id": "recFIRMTEST0001",
            "name": "TEST Alpha GmbH",
            "postal_code": "50667",
            "website_domain": "facebook.com",
            "website_domain_source": "website",
        }
    ]
    res = group([raw()], existing)
    assert res[0]["id"] == "recFIRMTEST0001" and res[0]["match"] == "name_plz"
    assert res[0]["website_domain"] == ""


# ---------- gleiche Nummer allein ----------


def test_same_phone_with_another_name_is_not_merged_and_goes_to_review() -> None:
    a = raw(phone="030 0000001")
    b = raw(id="SS-2", company="TEST Beta GmbH", postalCode="80331", phone="030 0000001")
    res = group([a, b])
    assert len(res) == 2
    alpha = next(c for c in res if c["company_key"] == "testalpha")
    beta = next(c for c in res if c["company_key"] == "testbeta")
    assert alpha["status"] == "ok"
    assert beta["status"] == "needs_review" and beta["needs_review_with"] == "TEST Alpha GmbH"
    assert beta["match"] == "new"


def test_same_phone_as_a_known_company_with_another_name_goes_to_review() -> None:
    existing = [
        {
            "id": "recFIRMTEST0001",
            "name": "TEST Alpha GmbH",
            "postal_code": "50667",
            "phones": ["+49300000001"],
        }
    ]
    res = group(
        [raw(id="SS-2", company="TEST Beta GmbH", postalCode="80331", phone="030 0000001")],
        existing,
    )
    assert len(res) == 1
    assert res[0]["id"] == "" and res[0]["company_key"] == "testbeta"
    assert res[0]["status"] == "needs_review"
    assert res[0]["needs_review_with"] == "recFIRMTEST0001"


def test_same_phone_and_same_name_in_another_postal_code_is_one_company() -> None:
    a = raw(phone="030 0000001")
    b = raw(id="SS-2", postalCode="80331", phone="030 0000001")
    res = group([a, b])
    assert len(res) == 1 and len(res[0]["postings"]) == 2


def test_three_postings_without_postal_code_stay_one_company() -> None:
    # Graphify zu PR #570: die dritte Anzeige ohne PLZ legte eine zweite Firma an
    items = [raw(id=f"SS-{n}", postalCode="", city="") for n in (1, 2, 3)]
    res = group(items)
    assert len(res) == 1 and len(res[0]["postings"]) == 3
    assert res[0]["status"] == "ok"


def test_domain_still_joins_two_names_of_one_company() -> None:
    a = raw(companyUrl="https://www.test-alpha.example.com")
    b = raw(
        id="SS-2",
        company="TEST Alpha Services GmbH",
        postalCode="80331",
        companyUrl="https://test-alpha.example.com/jobs",
    )
    res = group([a, b])
    assert len(res) == 1 and res[0]["status"] == "ok"


# ---------- DNC an der Firma, über Schlüssel, Domain und Nummer ----------


def build(firmen: list, anzeigen: list, leads: list) -> Any:
    args = ", ".join(js(x) for x in (firmen, anzeigen, leads))
    return run_node(LIB + f"\nreturn buildLeadRows({args}, {{ now: {js(NOW)} }});")


def firma(fid: str, name: str, key: str, **kw: Any) -> dict[str, Any]:
    base = {"id": fid, "Name": name, "Firmen-Schlüssel": key, "Abgleich": "ok", "Größe": "50-249"}
    base.update(kw)
    return base


def ad(aid: str, fid: str, phone: str, **kw: Any) -> dict[str, Any]:
    base = {
        "id": aid,
        "Quelle": "stepstone",
        "Titel": "Buchhalter (m/w/d)",
        "URL": f"https://example.test/{aid}",
        "Veröffentlicht am": "2026-11-25",
        "Abgerufen am": "2026-11-30T09:00:00+01:00",
        "Zuletzt gesehen": "2026-11-30T09:00:00+01:00",
        "Online": True,
        "Sprache": "de",
        "Kontakt Name": "Frau Test",
        "Kontakt Telefon": phone,
        "Firma": [fid],
    }
    base.update(kw)
    return base


ALPHA = firma("recFA", "TEST Alpha GmbH", "testalpha", PLZ="50667")
DNC_LEAD_ALPHA = {
    "id": "recLA",
    "Firma (Datensatz)": ["recFA"],
    "Firmen-Schlüssel": "testalpha",
    "Telefon": "+49300000001",
    "Status": "dnc",
    "DNC": True,
}


def reasons_of(result: Any, fid: str) -> list[str]:
    return next(s["reasons"] for s in result["skipped"] if s["firma_id"] == fid)


def test_same_company_under_another_name_and_number_is_blocked_by_the_domain() -> None:
    alpha = dict(
        ALPHA, **{"Website-Domain": "test-alpha.example.com", "Website-Domain Quelle": "website"}
    )
    beta = firma(
        "recFB",
        "TEST Beta Services GmbH",
        "testbetaservices",
        PLZ="80331",
        **{"Website-Domain": "test-alpha.example.com", "Website-Domain Quelle": "theirstack"},
    )
    r = build([alpha, beta], [ad("recA2", "recFB", "030 0000002")], [DNC_LEAD_ALPHA])
    assert not r["create"]
    assert "dnc" in reasons_of(r, "recFB")


def test_other_company_with_the_number_of_a_dnc_lead_is_blocked_and_the_lead_stays() -> None:
    beta = firma("recFB", "TEST Beta GmbH", "testbeta", PLZ="80331")
    r = build([ALPHA, beta], [ad("recA2", "recFB", "030 0000001")], [DNC_LEAD_ALPHA])
    assert not r["create"]
    assert "dnc" in reasons_of(r, "recFB")
    # der Lead der Firma Alpha wird nicht zur Firma Beta umgehängt
    assert [u["Firma (Datensatz)"] for u in r["update"] if u["id"] == "recLA"] == [["recFA"]]


def test_number_in_the_company_record_of_a_dnc_company_blocks_too() -> None:
    alpha = dict(ALPHA, DNC=True, Telefone="+49300000007\n+49300000008")
    beta = firma("recFB", "TEST Beta GmbH", "testbeta", PLZ="80331")
    r = build([alpha, beta], [ad("recA2", "recFB", "030 0000008")], [])
    assert not r["create"]
    assert "dnc" in reasons_of(r, "recFB")


def test_two_leads_with_the_same_key_one_dnc_give_no_new_lead() -> None:
    leads = [
        {"id": "recL1", "Firmen-Schlüssel": "testalpha", "Status": "new"},
        {"id": "recL2", "Firmen-Schlüssel": "testalpha", "Status": "dnc", "DNC": True},
    ]
    r = build([ALPHA], [ad("recA1", "recFA", "030 0000003")], leads)
    assert not r["create"] and not r["update"]
    assert "dnc" in reasons_of(r, "recFA")


def test_dnc_company_blocks_a_second_record_with_the_same_key() -> None:
    alpha = dict(ALPHA, DNC=True)
    twin = firma("recFT", "TEST Alpha GmbH & Co. KG", "testalpha")  # ohne PLZ
    same_plz = firma("recFS", "TEST Alpha KG", "testalpha", PLZ="50667")
    ads = [ad("recA2", "recFT", "030 0000004"), ad("recA3", "recFS", "030 0000005")]
    r = build([alpha, twin, same_plz], ads, [])
    assert not r["create"]
    assert "dnc" in reasons_of(r, "recFT")
    assert "dnc" in reasons_of(r, "recFS")


def test_same_key_in_another_postal_code_goes_to_review_not_to_dnc() -> None:
    alpha = dict(ALPHA, DNC=True)
    namesake = firma("recFN", "TEST Alpha GmbH", "testalpha", PLZ="80331")
    r = build([alpha, namesake], [ad("recA2", "recFN", "030 0000006")], [])
    assert len(r["create"]) == 1
    lead = r["create"][0]
    assert lead["Eligibility Status"] == "needs_review"
    assert lead["Eligibility Gründe"] == "dnc_same_name_other_plz"
    assert lead["Wählbar"] is False and lead["Rechtsgrundlage"] is None


def test_shared_domain_does_not_carry_dnc_to_another_company() -> None:
    alpha = dict(
        ALPHA, DNC=True, **{"Website-Domain": "facebook.com", "Website-Domain Quelle": "website"}
    )
    beta = firma(
        "recFB",
        "TEST Beta GmbH",
        "testbeta",
        PLZ="80331",
        **{"Website-Domain": "facebook.com", "Website-Domain Quelle": "website"},
    )
    r = build([alpha, beta], [ad("recA2", "recFB", "030 0000009")], [])
    assert len(r["create"]) == 1 and r["create"][0]["Eligibility Status"] == "eligible"


def test_email_derived_domain_does_not_carry_dnc() -> None:
    alpha = dict(
        ALPHA,
        DNC=True,
        **{"Website-Domain": "test-hr.example.com", "Website-Domain Quelle": "email"},
    )
    beta = firma(
        "recFB",
        "TEST Beta GmbH",
        "testbeta",
        PLZ="80331",
        **{"Website-Domain": "test-hr.example.com", "Website-Domain Quelle": "email"},
    )
    r = build([alpha, beta], [ad("recA2", "recFB", "030 0000009")], [])
    assert len(r["create"]) == 1 and r["create"][0]["Eligibility Status"] == "eligible"


# ---------- zwei Firmen mit gleicher Nummer: Lead wird nicht umgehängt ----------


def test_lead_of_another_company_is_not_moved_by_the_same_number() -> None:
    beta = firma("recFB", "TEST Beta GmbH", "testbeta", PLZ="80331")
    lead = {
        "id": "recLA",
        "Firma (Datensatz)": ["recFA"],
        "Firmen-Schlüssel": "testalpha",
        "Telefon": "+49300000001",
        "Status": "new",
    }
    ads = [ad("recA1", "recFA", "030 0000001"), ad("recA2", "recFB", "030 0000001")]
    r = build([ALPHA, beta], ads, [lead])
    assert [(u["id"], u["Firma (Datensatz)"], u["Firmen-Schlüssel"]) for u in r["update"]] == [
        ("recLA", ["recFA"], "testalpha")
    ]
    assert len(r["create"]) == 1
    new = r["create"][0]
    assert new["Firma (Datensatz)"] == ["recFB"]
    assert new["Eligibility Status"] == "needs_review"
    assert new["Eligibility Gründe"].split("\n")[0] == "phone_of_other_company"
    assert new["Wählbar"] is False and new["Rechtsgrundlage"] is None


def test_lead_with_another_key_and_no_link_is_not_moved_either() -> None:
    lead = {
        "id": "recLX",
        "Firmen-Schlüssel": "testgamma",
        "Telefon": "+49300000001",
        "Status": "new",
    }
    r = build([ALPHA], [ad("recA1", "recFA", "030 0000001")], [lead])
    assert not r["update"]
    assert r["create"][0]["Eligibility Gründe"].split("\n")[0] == "phone_of_other_company"


def test_lead_without_link_and_key_is_still_found_by_the_number() -> None:
    lead = {"id": "recL9", "Telefon": "+49 30 0000001", "Status": "new"}
    r = build([ALPHA], [ad("recA1", "recFA", "030 0000001")], [lead])
    assert not r["create"]
    assert r["update"][0]["id"] == "recL9" and r["update"][0]["Firma (Datensatz)"] == ["recFA"]


def test_blocked_company_stays_blocked_when_the_number_belongs_to_another_lead() -> None:
    kanzlei = firma("recFK", "TEST Kanzlei Muster", "testkanzleimuster", PLZ="80331")
    lead = {
        "id": "recLA",
        "Firma (Datensatz)": ["recFA"],
        "Telefon": "+49300000001",
        "Status": "new",
    }
    r = build([kanzlei], [ad("recA2", "recFK", "030 0000001")], [lead])
    assert not r["create"]
    assert "excluded_rechtsnah" in reasons_of(r, "recFK")
    assert "phone_of_other_company" not in reasons_of(r, "recFK")


# ---------- Prüfvermerk „Abgleich“ ----------

COMPANY = {
    "name": "TEST Alpha GmbH",
    "company_key": "testalpha",
    "postal_code": "50667",
    "website_domain": "",
    "website_domain_source": "",
    "phones": ["+49300000001"],
    "status": "ok",
    "needs_review_with": "",
    "signals": [],
    "exclusions": [],
    "street": "",
    "company_address_text": "",
    "city": "",
    "legal_form": "",
    "size_hint": "",
    "size_source": "",
}


@pytest.mark.parametrize(
    ("workflow", "nodes"),
    [
        ("lead-quellen-theirstack.ts", ["Firmen vorbereiten"]),
        ("lead-quellen.ts", ["Firmen vorbereiten"]),
        ("theirstack-import.ts", ["Bekannte Firmen", "Neue Firmen"]),
    ],
)
def test_review_note_of_a_known_company_is_not_written_again(
    workflow: str, nodes: list[str]
) -> None:
    src = (SRC_DIR / workflow).read_text(encoding="utf-8")
    known = dict(COMPANY, id="recFIRMTEST0001")
    new = dict(COMPANY, id="", name="TEST Beta GmbH", company_key="testbeta", status="needs_review")
    new["needs_review_with"] = "recFIRMTEST0001"
    built = {"now": NOW, "companies": [known, new]}
    rows: list[dict[str, Any]] = []
    for name in nodes:
        out = run_node(extract_js(src, name), now=NOW, nodes={"Aufbereiten": [built]})
        rows.extend(i["json"] for i in out)
    old = next(r for r in rows if r.get("id") == "recFIRMTEST0001")
    fresh = next(r for r in rows if r.get("Name") == "TEST Beta GmbH")
    assert "Abgleich" not in old and "Prüfen gegen" not in old
    assert fresh["Abgleich"] == "needs_review" and fresh["Prüfen gegen"] == "recFIRMTEST0001"
    assert "id" not in fresh
