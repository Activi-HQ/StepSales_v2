"""T5: Workflow „StepSales – Lead-Quellen (Apify)“: generierte Quelle, Code-Nodes. Fiktiv."""

from __future__ import annotations

import importlib.util
import json
from typing import Any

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
        "title": "Finanzbuchhalter (m/w/d)",
        "company": "TEST Muster GmbH",
        "location": "Köln",
        "work_address": "Teststr. 1, 50667 Köln",
        "posted_at": "2026-11-28",
        "description_full": "Wir suchen für unser Team einen Buchhalter mit Erfahrung.",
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
