"""T5: Workflow „StepSales – Lead-Quellen (Apify)“: generierte Quelle, Code-Nodes. Fiktiv."""

from __future__ import annotations

import importlib.util
import json
from typing import Any

import pytest
from n8n_code import N8N_DIR, SRC_DIR, extract_js, load_src, run_node

GEN = N8N_DIR / "scripts" / "gen_lead_quellen.py"
NOW = "2026-11-30T10:00:00+01:00"


def _gen():
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GEN)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_generated_source_is_up_to_date() -> None:
    expected = _gen().render()
    actual = (SRC_DIR / "lead-quellen.ts").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert actual == expected, (
        "src/lead-quellen.ts veraltet – scripts/gen_lead_quellen.py ausführen"
    )


def _plan(sources: dict | None = None) -> list[dict[str, Any]]:
    code = extract_js(_gen().render(sources), "Quellen planen")
    return [i["json"] for i in run_node(code, now=NOW)]


def _config(test_mode: bool) -> dict:
    cfg = json.loads((N8N_DIR / "config" / "sources.json").read_text(encoding="utf-8"))
    cfg["test_modus"]["aktiv"] = test_mode
    return cfg


def test_full_mode_respects_enabled_sources_and_caps() -> None:
    items = _plan(_config(False))
    assert {i["source"] for i in items} == {"stellenanzeigen", "stepstone"}  # indeed ist aus
    terms = _gen().terms()
    stell = [i for i in items if i["source"] == "stellenanzeigen"]
    assert len(stell) == 1 and len(stell[0]["body"]["searchQueries"]) == len(terms)
    step = [i for i in items if i["source"] == "stepstone"]
    assert len(step) == len(terms) and all(i["body"]["fdl"] == "de" for i in step)
    assert sum(i["cap_per_call"] for i in step) <= 1.0 + 1e-9
    assert len({i["run_id"] for i in step}) == 1 and not any(i["test_mode"] for i in items)


def test_test_mode_is_default_and_small() -> None:
    items = _plan()  # Konfiguration wie committet
    assert all(i["test_mode"] for i in items)
    assert all(":n8n-test-" in i["run_id"] for i in items)
    stell = next(i for i in items if i["source"] == "stellenanzeigen")
    assert stell["body"]["maxResults"] == 10 and len(stell["body"]["searchQueries"]) == 3
    step = [i for i in items if i["source"] == "stepstone"]
    assert len(step) == 3 and all(i["body"]["limit"] == 3 for i in step)
    total = sum(i["cap_per_call"] for i in items)
    assert total <= 0.5, total


def _stellen_item(**over: Any) -> dict[str, Any]:
    item = {
        "id": "SA-1",
        "source_url": "https://www.stellenanzeigen.de/job/TEST-1",
        "title": "Pflegefachkraft (m/w/d)",
        "company": "TEST Muster GmbH",
        "location": "Köln",
        "work_address": "Teststr. 1, 50667 Köln",
        "posted_at": "2026-11-28",
        "description_full": "Wir suchen für unser Team eine Pflegefachkraft mit Erfahrung.",
        "contact_phone": "+492210000001",
        "contact_salutation": "Frau",
        "contact_lastname": "Test",
    }
    item.update(over)
    return item


def _stepstone_item(**over: Any) -> dict[str, Any]:
    item = {
        "id": 777,
        "url": "https://www.stepstone.de/stellenangebote--TEST-777",
        "title": "Controller (m/w/d)",
        "datePosted": "2026-11-27T08:00:00+01:00",
        "location": {"location": "Köln", "postCode": "50667"},
        "company": {"name": "TEST Muster GmbH & Co. KG", "employees": "50-249"},
        "textSections": [
            {
                "name": "description",
                "content": "<p>Wir suchen Sie für unser Team.</p>"
                "<p>Ihr Ansprechpartner: Herr Max Test, Tel. 0221 0000001</p>",
            }
        ],
    }
    item.update(over)
    return item


def test_build_merges_sources_into_one_company() -> None:
    src = load_src("lead-quellen.ts")
    code = extract_js(src, "Aufbereiten")
    plans = [
        {
            "source": "stellenanzeigen",
            "actor": "a",
            "run_id": "stellenanzeigen:n8n-T",
            "started_at": NOW,
            "cap_total": 3,
        },
        {
            "source": "stepstone",
            "actor": "b",
            "run_id": "stepstone:n8n-T",
            "started_at": NOW,
            "cap_total": 1,
        },
    ]
    english = _stellen_item(
        id="SA-2",
        title="Accountant",
        description_full="Join our team and grow your skills",
        contact_phone="",
    )
    apify = [
        dict(_stellen_item(), **{}),
        dict(_stepstone_item(), **{}),
        english,
        {"error": {"message": "actor timeout"}},
    ]
    # pairedItem: 0,1 → Plan 0/1; Englisch → Plan 0; Fehler → Plan 1
    paired = [0, 1, 0, 1]
    result = run_node(
        code,
        now=NOW,
        nodes={
            "Quellen planen": plans,
            "Apify-Actor ausführen": apify,
            "Firmen lesen": [],
        },
        paired={"Apify-Actor ausführen": paired},
    )
    out = result[0]["json"]
    assert len(out["postings"]) == 3
    bad = next(p for p in out["postings"] if p["title"] == "Accountant")
    assert "language_not_de" in bad["errors"]
    assert len(out["companies"]) == 1
    c = out["companies"][0]
    assert sorted(c["sources"]) == ["stellenanzeigen", "stepstone"]
    assert c["size_hint"] == "50-249" and c["size_source"] == "stepstone"
    ids = {s["id"] for s in c["signals"]}
    assert {
        "active_recruiting",
        "multi_platform",
        "multiple_openings",
        "shortage_occupation",
    } <= ids
    step = next(p for p in out["postings"] if p["source"] == "stepstone")
    assert step["contact_phone"] == "+492210000001" and step["contact_name"] == "Herr Max Test"
    runs = {r["source"]: r for r in out["runs"]}
    assert runs["stepstone"]["errors"] == ["actor timeout"]
    assert runs["stellenanzeigen"]["read"] == 2 and runs["stellenanzeigen"]["valid"] == 1


def test_recruiter_mail_domain_keeps_companies_apart() -> None:
    # #149: Die Domain aus der E-Mail der Anzeige füllt die Website-Domain, ist aber kein
    # Schlüssel. Zwei Firmen mit derselben Vermittler-Adresse bleiben zwei Firmen.
    src = load_src("lead-quellen.ts")
    plans = [
        {
            "source": "stellenanzeigen",
            "actor": "a",
            "run_id": "stellenanzeigen:n8n-T",
            "started_at": NOW,
            "cap_total": 3,
        }
    ]
    first = _stellen_item(contact_email="jobs@vermittler.example.org")
    second = _stellen_item(
        id="SA-3",
        source_url="https://www.stellenanzeigen.de/job/TEST-3",
        company="TEST Andere AG",
        work_address="10115 Berlin",
        contact_phone="+49300000002",
        contact_email="jobs@vermittler.example.org",
    )
    built = run_node(
        extract_js(src, "Aufbereiten"),
        now=NOW,
        nodes={
            "Quellen planen": plans,
            "Apify-Actor ausführen": [first, second],
            "Firmen lesen": [],
        },
        paired={"Apify-Actor ausführen": [0, 0]},
    )[0]["json"]
    assert len(built["companies"]) == 2
    assert {c["website_domain_source"] for c in built["companies"]} == {"email"}

    firm_rows = run_node(
        extract_js(src, "Firmen vorbereiten"), now=NOW, nodes={"Aufbereiten": [built]}
    )
    muster = next(r["json"] for r in firm_rows if r["json"]["Firmen-Schlüssel"] == "testmuster")
    assert muster["Website-Domain"] == "vermittler.example.org"
    assert muster["Website-Domain Quelle"] == "email"
    assert muster["Straße"] == "Teststr. 1" and muster["PLZ"] == "50667"

    firmen = [
        {
            "id": "recFIRMTEST00001",
            "Firmen-Schlüssel": "testmuster",
            "PLZ": "50667",
            "Website-Domain": "vermittler.example.org",
            "Website-Domain Quelle": "email",
        },
        {
            "id": "recFIRMTEST00002",
            "Firmen-Schlüssel": "testandere",
            "PLZ": "10115",
            "Website-Domain": "vermittler.example.org",
            "Website-Domain Quelle": "email",
        },
    ]
    ad_rows = run_node(
        extract_js(src, "Anzeigen vorbereiten"),
        now=NOW,
        nodes={"Aufbereiten": [built], "Firmen neu lesen": firmen, "Quell-Läufe speichern": []},
    )
    by_key = {r["json"]["Anzeigen-Key"]: r["json"] for r in ad_rows}
    assert by_key["stellenanzeigen:SA-1"]["Firma"] == ["recFIRMTEST00001"]
    assert by_key["stellenanzeigen:SA-3"]["Firma"] == ["recFIRMTEST00002"]
    one = by_key["stellenanzeigen:SA-1"]
    assert one["Anzeigentext"].startswith("Wir suchen")
    assert one["Adresse (Quelle)"] == "Teststr. 1, 50667 Köln" and one["Straße"] == "Teststr. 1"
    assert "Straße" not in by_key["stellenanzeigen:SA-3"]
    # #499: TheirStack-Zahlen der Firma bleiben bei Apify-Anzeigen leer.
    assert "Anzahl Anzeigen 30 Tage" not in one and "Anzahl Anzeigen Stand" not in one


# ---- #162: Anzeige ohne PLZ, Firmenname kommt mehrfach vor ----

_STEPSTONE_PLAN = [
    {
        "source": "stepstone",
        "actor": "b",
        "run_id": "stepstone:n8n-T",
        "started_at": NOW,
        "cap_total": 1,
    }
]
_NO_PHONE = [{"name": "description", "content": "<p>Wir suchen Sie für unser Team.</p>"}]


def _ad_links(items: list[dict[str, Any]], existing: list[dict[str, Any]]) -> dict[str, Any]:
    """Aufbereiten → Firmen vorbereiten → Anzeigen vorbereiten. „Firmen neu lesen“ liefert die
    bekannten Zeilen und je neuer Firma eine Zeile mit eigener ID, wie nach dem Anlegen."""
    src = load_src("lead-quellen.ts")
    built = run_node(
        extract_js(src, "Aufbereiten"),
        now=NOW,
        nodes={
            "Quellen planen": _STEPSTONE_PLAN,
            "Apify-Actor ausführen": items,
            "Firmen lesen": existing,
        },
        paired={"Apify-Actor ausführen": [0] * len(items)},
    )[0]["json"]
    firm_rows = run_node(
        extract_js(src, "Firmen vorbereiten"), now=NOW, nodes={"Aufbereiten": [built]}
    )
    firmen = list(existing)
    for n, row in enumerate((r["json"] for r in firm_rows if not r["json"].get("id")), 1):
        firmen.append(
            {
                "id": f"recNEWTEST{n:07d}",
                "Firmen-Schlüssel": row["Firmen-Schlüssel"],
                "PLZ": row.get("PLZ", ""),
            }
        )
    ads = run_node(
        extract_js(src, "Anzeigen vorbereiten"),
        now=NOW,
        nodes={"Aufbereiten": [built], "Firmen neu lesen": firmen, "Quell-Läufe speichern": []},
    )
    return {
        "companies": built["companies"],
        "firmen": firmen,
        "firma": {r["json"]["Anzeigen-Key"]: r["json"].get("Firma") for r in ads},
    }


def test_ad_without_postal_code_is_linked_when_name_occurs_twice_in_one_run() -> None:
    with_plz = _stepstone_item(id=1, textSections=_NO_PHONE)
    without_plz = _stepstone_item(
        id=2, location={"location": "Frankfurt-Kriftel"}, textSections=_NO_PHONE
    )
    r = _ad_links([with_plz, without_plz], [])
    # Zwei Firmen-Zeilen: kein automatisches Zusammenführen ohne passende PLZ (bleibt so).
    assert [(c["postal_code"], c["status"]) for c in r["companies"]] == [
        ("50667", "ok"),
        ("", "needs_review"),
    ]
    assert r["firma"]["stepstone:1"] == ["recNEWTEST0000001"]
    assert r["firma"]["stepstone:2"] == ["recNEWTEST0000002"]


def test_ad_without_postal_code_is_linked_when_company_is_known_with_postal_code() -> None:
    known = [
        {
            "id": "recOLDTEST0000001",
            "Name": "TEST Muster GmbH & Co. KG",
            "Firmen-Schlüssel": "testmuster",
            "PLZ": "50667",
        }
    ]
    without_plz = _stepstone_item(
        id=2, location={"location": "Frankfurt-Kriftel"}, textSections=_NO_PHONE
    )
    r = _ad_links([without_plz], known)
    assert [c["status"] for c in r["companies"]] == ["needs_review"]
    assert r["firma"]["stepstone:2"] == ["recNEWTEST0000001"]


def test_ad_stays_unlinked_when_several_rows_without_postal_code_share_the_name() -> None:
    # Fail-safe: Gibt es mehrere gleichnamige Zeilen ohne PLZ, wird nicht geraten.
    known = [
        {
            "id": f"recOLDTEST000000{i}",
            "Name": "TEST Muster GmbH & Co. KG",
            "Firmen-Schlüssel": "testmuster",
            "PLZ": "",
        }
        for i in (1, 2)
    ]
    without_plz = _stepstone_item(
        id=2, location={"location": "Frankfurt-Kriftel"}, textSections=_NO_PHONE
    )
    r = _ad_links([without_plz], known)
    assert r["firma"]["stepstone:2"] is None


def test_build_keeps_exclusions_from_earlier_runs() -> None:
    """#299: Ausschlüsse früherer Läufe (z. B. TheirStack) bleiben beim Apify-Import."""
    code = extract_js(load_src("lead-quellen.ts"), "Aufbereiten")
    plans = [
        {
            "source": "stellenanzeigen",
            "actor": "a",
            "run_id": "stellenanzeigen:n8n-T",
            "started_at": NOW,
            "cap_total": 3,
        }
    ]
    known = [
        {
            "id": "recOLDTEST0000001",
            "Name": "TEST Muster GmbH",
            "Firmen-Schlüssel": "testmuster",
            "PLZ": "50667",
            "Telefone": "+492210000001",
            "Ausschlüsse": ["personaldienstleister", "zu_gross", "zu_viele_anzeigen"],
        }
    ]
    result = run_node(
        code,
        now=NOW,
        nodes={
            "Quellen planen": plans,
            "Apify-Actor ausführen": [_stellen_item()],
            "Firmen lesen": known,
        },
        paired={"Apify-Actor ausführen": [0]},
    )
    c = result[0]["json"]["companies"][0]
    assert c["id"] == "recOLDTEST0000001"
    assert "personaldienstleister" in c["exclusions"]
    # Ein Lauf sieht nur neue Anzeigen; gespeicherte Grenzen bleiben (Graphify #318).
    assert "zu_gross" in c["exclusions"] and "zu_viele_anzeigen" in c["exclusions"]


@pytest.mark.parametrize("name", ["lead-quellen.ts", "lead-quellen-theirstack.ts"])
def test_company_branches_run_one_after_the_other(name: str) -> None:
    """Liefen bekannte und neue Firmen über zwei Zweige zusammen, liefe alles danach zweimal."""
    src = load_src(name)
    chain = src[src.index("export default workflow(") :]
    for edge in (
        ".to(companyRows)\n  .to(knownRows)\n",
        ".to(hasKnown.onTrue(updateFirma).onFalse(newRows))",
        ".add(updateFirma)\n  .to(newRows)\n",
        ".to(hasNew.onTrue(createFirma).onFalse(rereadFirmen))",
        ".add(createFirma)\n  .to(rereadFirmen)\n",
    ):
        assert edge in chain, edge
    known, new = {"id": "recCOMPTEST00001", "Name": "TEST Alt"}, {"Name": "TEST Neu"}
    for rows, want_known, want_new in (
        ([known, new], [known], [new]),
        ([known], [known], [{"_skip": True}]),
        ([new], [{"_skip": True}], [new]),
    ):
        nodes = {"Firmen vorbereiten": rows}
        for node, want in (("Bekannte Firmen", want_known), ("Neue Firmen", want_new)):
            out = run_node(extract_js(src, node), nodes=nodes)
            assert [i["json"] for i in out] == want, node
            assert "executeOnce: true" in src[src.index(f"name: '{node}'") :][:80]
