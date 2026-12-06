"""Einmal-Workflow „StepSales – Anzeigentext nachtragen (einmalig)“ (#149): generierte Quelle,
buildBackfill und Code-Nodes. Alle Daten fiktiv."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import N8N_DIR, SRC_DIR, extract_js, load_src, run_node

GEN = N8N_DIR / "scripts" / "gen_lead_quellen.py"
SCHEMA_PATH = Path(__file__).resolve().parents[2] / "airtable" / "schema.json"
FILE = "anzeigentext-nachtragen.ts"
LIB = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
BACKFILL = (SRC_DIR / "lib" / "backfill-core.js").read_text(encoding="utf-8")
NOW = "2026-12-06T10:00:00+01:00"


def _gen():
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GEN)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def backfill(postings: list, anzeigen: list, firmen: list) -> dict:
    args = ", ".join(js(x) for x in (postings, anzeigen, firmen))
    return run_node(LIB + "\n" + BACKFILL + f"\nreturn buildBackfill({args});")


def posting(key: str = "stepstone:1", **kw: Any) -> dict:
    base = {
        "anzeigen_key": key,
        "source": key.split(":")[0],
        "posting_text": "TEST Anzeigentext",
        "address_text": "",
        "address_street": "",
        "postal_code": "",
        "company_email_domain": "",
        "company_website_domain": "",
        "company_address_text": "",
    }
    base.update(kw)
    return base


def anzeige(aid: str = "recA1", key: str = "stepstone:1", **kw: Any) -> dict:
    base = {"id": aid, "Anzeigen-Key": key, "Quelle": key.split(":")[0], "Firma": ["recF1"]}
    base.update(kw)
    return base


def firma(fid: str = "recF1", **kw: Any) -> dict:
    base = {"id": fid, "PLZ": "50667"}
    base.update(kw)
    return base


# ---- generierte Quelle ----


def test_generated_source_is_up_to_date() -> None:
    expected = _gen().render(template="anzeigentext-nachtragen")
    actual = (SRC_DIR / FILE).read_text(encoding="utf-8").replace("\r\n", "\n")
    assert actual == expected, f"src/{FILE} veraltet – scripts/gen_lead_quellen.py ausführen"
    assert "__LIB__" not in actual and "__BACKFILL__" not in actual


def test_workflow_is_manual_and_has_no_dataset_ids() -> None:
    src = load_src(FILE)
    assert "n8n-nodes-base.manualTrigger" in src
    assert "scheduleTrigger" not in src and "n8n-nodes-base.webhook" not in src
    # Kein neuer Actor-Lauf: nur gespeicherte Ergebnisse lesen.
    assert "Run actor" not in src
    ops = set(re.findall(r"operation: '([^']+)'", src)) - {"equals"}
    assert ops == {"Get items", "Get runs", "search", "update"}
    # Datensatz-IDs kommen zur Laufzeit aus Apify und stehen nicht im Quelltext.
    assert "datasetId: expr('{{ $json.dataset_id }}')" in src
    assert "datasetId: '" not in src


def test_tables_and_fields_match_airtable_schema() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    tables = {t["name"]: t for t in schema["tables"]}
    src = load_src(FILE)
    assert re.search(r"value: '(app[A-Za-z0-9]+)'", src).group(1) == schema["baseId"]
    for const, name in (("T_FIRMEN", "Firmen"), ("T_ANZEIGEN", "Stellenanzeigen")):
        found = re.search(rf"const {const} = \{{[^}}]*value: '([^']+)'", src)
        assert found and found.group(1) == tables[name]["id"], const
    read = {
        "Stellenanzeigen": re.search(
            r"name: 'Stellenanzeigen lesen'[\s\S]*?fields: \[([^\]]*)\]", src
        ),
        "Firmen": re.search(r"name: 'Firmen lesen'[\s\S]*?fields: \[([^\]]*)\]", src),
    }
    written = {
        "Stellenanzeigen": {"Anzeigentext", "Adresse (Quelle)", "Straße"},
        "Firmen": {"Straße", "Firmenadresse (Quelle)", "Website-Domain", "Website-Domain Quelle"},
    }
    for name, match in read.items():
        assert match, name
        fields = set(re.findall(r"'([^']+)'", match.group(1)))
        known = {f["name"] for f in tables[name]["fields"]}
        assert fields <= known, sorted(fields - known)
        assert written[name] <= known, sorted(written[name] - known)
        # Jedes Feld, das geschrieben werden kann, wird vorher gelesen (nur leere Felder füllen).
        assert written[name] <= fields, sorted(written[name] - fields)
    choices = next(f for f in tables["Firmen"]["fields"] if f["name"] == "Website-Domain Quelle")
    assert {"website", "email"} <= set(choices["choices"])


# ---- buildBackfill ----


def test_fills_empty_ad_fields() -> None:
    r = backfill(
        [posting(address_text="Teststraße 1, 50667 Köln", address_street="Teststraße 1")],
        [anzeige()],
        [],
    )
    assert r["anzeigen"] == [
        {
            "id": "recA1",
            "Anzeigentext": "TEST Anzeigentext",
            "Adresse (Quelle)": "Teststraße 1, 50667 Köln",
            "Straße": "Teststraße 1",
        }
    ]
    s = r["summary"]
    assert s["anzeigen_zu_aendern"] == 1 and s["anzeigen_ohne_firma"] == 1
    assert s["je_quelle"]["stepstone"]["text_neu"] == 1
    assert s["textlaenge"]["anzahl"] == 1


def test_never_overwrites_filled_ad_fields() -> None:
    r = backfill(
        [posting(address_text="NEU", address_street="NEU 1")],
        [anzeige(**{"Anzeigentext": "ALT", "Adresse (Quelle)": "ALT", "Straße": "ALT 1"})],
        [firma()],
    )
    assert r["anzeigen"] == []
    q = r["summary"]["je_quelle"]["stepstone"]
    assert q["text_schon_da"] == 1 and q["text_neu"] == 0 and q["adresse_neu"] == 0


def test_partly_filled_ad_gets_only_the_missing_field() -> None:
    r = backfill(
        [posting(address_text="Teststraße 1, 50667 Köln")],
        [anzeige(**{"Anzeigentext": "ALT"})],
        [firma()],
    )
    assert r["anzeigen"] == [{"id": "recA1", "Adresse (Quelle)": "Teststraße 1, 50667 Köln"}]


def test_unknown_and_unmatched_ads_are_counted_not_written() -> None:
    r = backfill(
        [posting("stepstone:1"), posting("stepstone:99"), posting("stellenanzeigen:TEST-1")],
        [anzeige("recA1", "stepstone:1"), anzeige("recA2", "stepstone:2")],
        [firma()],
    )
    assert [a["id"] for a in r["anzeigen"]] == ["recA1"]
    q = r["summary"]["je_quelle"]
    assert q["stepstone"]["gelesen"] == 2 and q["stepstone"]["nicht_in_airtable"] == 1
    assert q["stepstone"]["airtable_ohne_treffer"] == 1
    assert q["stellenanzeigen"]["nicht_in_airtable"] == 1


def test_duplicate_posting_counts_once_and_copy_with_text_wins() -> None:
    r = backfill(
        [posting(posting_text=""), posting(posting_text="TEST Text aus zweitem Lauf")],
        [anzeige()],
        [firma()],
    )
    assert r["anzeigen"] == [{"id": "recA1", "Anzeigentext": "TEST Text aus zweitem Lauf"}]
    q = r["summary"]["je_quelle"]["stepstone"]
    assert q["gelesen"] == 2 and q["eindeutig"] == 1 and q["ohne_text"] == 0


def test_posting_without_text_is_counted() -> None:
    r = backfill([posting(posting_text="")], [anzeige()], [firma()])
    assert r["anzeigen"] == []
    assert r["summary"]["je_quelle"]["stepstone"]["ohne_text"] == 1


def test_company_street_only_with_matching_postal_code() -> None:
    p = posting(
        address_street="Teststraße 1",
        postal_code="50667",
        company_address_text="TEST Firmenadresse",
    )
    ok = backfill([p], [anzeige()], [firma(PLZ="50667")])
    assert ok["firmen"] == [
        {"id": "recF1", "Straße": "Teststraße 1", "Firmenadresse (Quelle)": "TEST Firmenadresse"}
    ]
    other = backfill([p], [anzeige()], [firma(PLZ="10115")])
    assert other["firmen"] == [{"id": "recF1", "Firmenadresse (Quelle)": "TEST Firmenadresse"}]
    no_plz = backfill([p], [anzeige()], [firma(PLZ="")])
    assert "Straße" not in no_plz["firmen"][0]


def test_company_domain_rules() -> None:
    mail = posting(company_email_domain="test-mail.example")
    web = posting(company_website_domain="test-web.example")
    # leer → E-Mail-Domain füllt
    r = backfill([mail], [anzeige()], [firma()])
    assert r["firmen"] == [
        {"id": "recF1", "Website-Domain": "test-mail.example", "Website-Domain Quelle": "email"}
    ]
    assert r["summary"]["firmen"]["domain_email_neu"] == 1
    # gefüllt → E-Mail-Domain ändert nichts
    r = backfill([mail], [anzeige()], [firma(**{"Website-Domain": "alt.example"})])
    assert r["firmen"] == []
    # aus E-Mail abgeleitet → echte Website ersetzt (gleiche Regel wie im Import)
    r = backfill(
        [web],
        [anzeige()],
        [firma(**{"Website-Domain": "alt.example", "Website-Domain Quelle": "email"})],
    )
    assert r["firmen"] == [
        {"id": "recF1", "Website-Domain": "test-web.example", "Website-Domain Quelle": "website"}
    ]
    # Website gefüllt (Quelle website oder leer) → nichts überschreiben
    for quelle in ("website", ""):
        r = backfill(
            [web],
            [anzeige()],
            [firma(**{"Website-Domain": "alt.example", "Website-Domain Quelle": quelle})],
        )
        assert r["firmen"] == [], quelle


def test_company_select_value_as_object_and_link_as_object() -> None:
    r = backfill(
        [posting(company_website_domain="test-web.example")],
        [anzeige(Firma=[{"id": "recF1", "name": "TEST Muster GmbH"}])],
        [firma(**{"Website-Domain": "alt.example", "Website-Domain Quelle": {"name": "email"}})],
    )
    assert r["firmen"][0]["Website-Domain"] == "test-web.example"


def test_same_email_domain_for_several_companies_is_reported() -> None:
    r = backfill(
        [
            posting("stepstone:1", company_email_domain="test-vermittler.example"),
            posting("stepstone:2", company_email_domain="test-vermittler.example"),
        ],
        [
            anzeige("recA1", "stepstone:1", Firma=["recF1"]),
            anzeige("recA2", "stepstone:2", Firma=["recF2"]),
        ],
        [firma("recF1"), firma("recF2")],
    )
    assert len(r["firmen"]) == 2
    assert r["summary"]["firmen"]["domains_fuer_mehrere_firmen"] == 1


def test_text_length_summary() -> None:
    posts = [
        posting(f"stepstone:{i}", posting_text="x" * n) for i, n in enumerate((100, 3001, 6001), 1)
    ]
    ads = [anzeige(f"recA{i}", f"stepstone:{i}") for i in (1, 2, 3)]
    t = backfill(posts, ads, [firma()])["summary"]["textlaenge"]
    assert t["anzahl"] == 3 and t["kleinste"] == 100 and t["groesste"] == 6001
    assert t["ueber_3000"] == 2 and t["ueber_6000"] == 1


# ---- Code-Nodes ----


def _settings(src: str | None = None) -> list[dict[str, Any]]:
    code = extract_js(src or load_src(FILE), "Einstellungen")
    return [i["json"] for i in run_node(code, now=NOW)]


def test_settings_default_is_count_only() -> None:
    rows = _settings()
    assert [r["source"] for r in rows] == ["stellenanzeigen", "stepstone"]
    assert all(r["nur_zaehlen"] is True for r in rows)
    assert all(r["von"] == "2026-12-01" and r["bis"] == "2026-12-04" for r in rows)
    # Im Repo bleibt der Schalter auf „nur zählen“.
    assert "const NUR_ZAEHLEN = true;" in load_src(FILE)


RUNS = [
    {
        "id": "RUNTEST1",
        "actId": "gj3aMAOzl6dC6bpzP",
        "status": "SUCCEEDED",
        "startedAt": "2026-12-04T09:00:00.000Z",
        "defaultDatasetId": "DSTEST1",
    },
    {
        "id": "RUNTEST2",
        "actId": "Dfb75WHoMMYf9f1hW",
        "status": "TIMED-OUT",
        "startedAt": "2026-12-01T23:59:59.000Z",
        "defaultDatasetId": "DSTEST2",
    },
    {
        "id": "RUNTEST3",
        "actId": "gj3aMAOzl6dC6bpzP",
        "status": "SUCCEEDED",
        "startedAt": "2026-11-30T09:00:00.000Z",
        "defaultDatasetId": "DSTEST3",
    },
    {
        "id": "RUNTEST4",
        "actId": "gj3aMAOzl6dC6bpzP",
        "status": "SUCCEEDED",
        "startedAt": "2026-12-05T00:00:00.000Z",
        "defaultDatasetId": "DSTEST4",
    },
    {
        "id": "RUNTEST5",
        "actId": "FREMDERACTOR",
        "status": "SUCCEEDED",
        "startedAt": "2026-12-04T09:00:00.000Z",
        "defaultDatasetId": "DSTEST5",
    },
    {
        "id": "RUNTEST6",
        "actId": "gj3aMAOzl6dC6bpzP",
        "status": "SUCCEEDED",
        "startedAt": "2026-12-04T10:00:00.000Z",
        "defaultDatasetId": "DSTEST1",
    },
]


def _pick(run_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    code = extract_js(load_src(FILE), "Datensätze wählen")
    out = run_node(code, nodes={"Einstellungen": _settings(), "Läufe lesen": run_items}, now=NOW)
    return [i["json"] for i in out]


@pytest.mark.parametrize(
    "shape",
    [
        lambda runs: runs,
        lambda runs: [{"total": len(runs), "items": runs}],
        lambda runs: [{"data": {"items": runs}}],
    ],
    ids=["ein Item je Lauf", "items-Liste", "data.items"],
)
def test_pick_datasets_window_actor_and_dedupe(shape: Any) -> None:
    picked = _pick(shape(RUNS))
    assert [(p["dataset_id"], p["source"], p["run_status"]) for p in picked] == [
        ("DSTEST1", "stepstone", "SUCCEEDED"),
        ("DSTEST2", "stellenanzeigen", "TIMED-OUT"),
    ]


def test_pick_datasets_fails_closed_without_runs() -> None:
    with pytest.raises(RuntimeError, match="Keine Apify-Läufe"):
        _pick([])
    with pytest.raises(RuntimeError, match="Keine Apify-Läufe"):
        _pick([RUNS[2]])


ITEMS = [
    {
        "id": 111,
        "harmonisedId": "TEST-111",
        "url": "https://www.stepstone.de/TEST-111",
        "title": "TEST Controller (m/w/d)",
        "location": {
            "location": "Köln",
            "postCode": "50667",
            "addressText": "Teststraße 1, 50667 Köln",
        },
        "company": {
            "name": "TEST Muster GmbH",
            "website": "https://www.test-muster.example",
            "address": "Teststraße 1, 50667 Köln",
        },
        "textSections": [
            {"name": "tasks", "title": "Aufgaben", "content": "<p>TEST Aufgaben im Controlling</p>"}
        ],
    },
    {
        "id": "SDE-TEST-1",
        "title": "TEST Buchhalter (m/w/d)",
        "company": "TEST Beispiel AG",
        "source_url": "https://www.stellenanzeigen.de/job/TEST-1",
        "job_url": "https://www.stellenanzeigen.de/job/TEST-1",
        "description_full": "TEST Beschreibung der Stelle",
        "work_address": "Beispielweg 2, 10115 Berlin",
        "location": "Berlin",
        "contact_email": "bewerbung@test-beispiel.example",
    },
    {"title": "TEST ohne id", "textSections": []},
    {"id": "TEST-unklar", "foo": "bar"},
    {},
]
ADS = [
    {
        "id": "recA1",
        "Anzeigen-Key": "stepstone:111",
        "Quelle": "stepstone",
        "PLZ": "50667",
        "Firma": ["recF1"],
    },
    {
        "id": "recA2",
        "fields": {
            "Anzeigen-Key": "stellenanzeigen:SDE-TEST-1",
            "Quelle": "stellenanzeigen",
            "Firma": ["recF2"],
        },
    },
]
FIRMS = [{"id": "recF1", "PLZ": "50667"}, {"id": "recF2", "PLZ": "10115"}]


def _build(
    count_only: Any,
    *,
    items: list[dict[str, Any]] | None = None,
    limit: int | None = None,
    paired: list[int] | None = None,
) -> list[dict[str, Any]]:
    settings = _settings()
    for row in settings:
        if count_only == "missing":
            del row["nur_zaehlen"]
        else:
            row["nur_zaehlen"] = count_only
        if limit is not None:
            row["eintraege_limit"] = limit
    code = extract_js(load_src(FILE), "Nachtrag berechnen")
    out = run_node(
        code,
        nodes={
            "Einstellungen": settings,
            "Datensätze wählen": [{"dataset_id": "DSTEST1"}, {"dataset_id": "DSTEST2"}],
            "Einträge lesen": ITEMS if items is None else items,
            "Stellenanzeigen lesen": ADS,
            "Firmen lesen": FIRMS,
        },
        paired={"Einträge lesen": paired} if paired is not None else None,
        now=NOW,
    )
    return [i["json"] for i in out]


def test_item_limit_in_settings_matches_the_read_node() -> None:
    src = load_src(FILE)
    node_limit = re.search(r"name: 'Einträge lesen'[\s\S]*?limit: (\d+),", src).group(1)
    assert f"const EINTRAEGE_LIMIT = {node_limit};" in src
    assert all(r["eintraege_limit"] == int(node_limit) for r in _settings())


def test_build_stops_when_a_dataset_page_is_full() -> None:
    three = [ITEMS[0], ITEMS[1], ITEMS[0]]
    # Zuordnung bekannt: ein Datensatz mit vollem Lesefenster → Abbruch, auch im Schreibmodus.
    for flag in (True, False):
        with pytest.raises(RuntimeError, match="Es können Einträge fehlen"):
            _build(flag, items=three, limit=3, paired=[0, 0, 0])
    # Zuordnung bekannt, kein Datensatz voll → läuft, auch wenn die Summe über dem Limit liegt.
    out = _build(True, items=[*three, ITEMS[1]], limit=3, paired=[0, 0, 1, 1])
    assert out[0]["_op"] == "summary" and out[0]["eintraege_gelesen"] == 4
    # Zuordnung unbekannt → die Summe zählt.
    with pytest.raises(RuntimeError, match="Es können Einträge fehlen"):
        _build(True, items=three, limit=3)
    assert _build(True, items=three, limit=4)[0]["eintraege_gelesen"] == 3


@pytest.mark.parametrize("flag", [True, "missing", "false", 0, None])
def test_build_count_mode_returns_summary_only(flag: Any) -> None:
    out = _build(flag)
    assert len(out) == 1
    s = out[0]
    assert s["_op"] == "summary" and s["nur_zaehlen"] is True
    assert s["anzeigen_zu_aendern"] == 2 and s["firmen_zu_aendern"] == 2
    assert s["eintraege_ohne_id"] == 1 and s["eintraege_quelle_unklar"] == 1
    assert s["datensaetze"] == 2 and s["zeitraum"] == "2026-12-01 bis 2026-12-04"
    assert s["lead_core"] and s["backfill"]
    assert s["je_quelle"]["stepstone"]["text_neu"] == 1
    assert s["je_quelle"]["stellenanzeigen"]["text_neu"] == 1


def test_build_write_mode_returns_operations() -> None:
    out = _build(False)
    assert out[0]["_op"] == "summary" and out[0]["nur_zaehlen"] is False
    ads = {o["id"]: o for o in out if o["_op"] == "anzeige"}
    firms = {o["id"]: o for o in out if o["_op"] == "firma"}
    assert set(ads) == {"recA1", "recA2"} and set(firms) == {"recF1", "recF2"}
    assert "TEST Aufgaben im Controlling" in ads["recA1"]["Anzeigentext"]
    assert ads["recA1"]["Straße"] == "Teststraße 1"
    assert ads["recA2"]["Anzeigentext"] == "TEST Beschreibung der Stelle"
    assert firms["recF1"]["Website-Domain"] == "test-muster.example"
    assert firms["recF1"]["Website-Domain Quelle"] == "website"
    assert firms["recF1"]["Straße"] == "Teststraße 1"
    assert firms["recF2"]["Website-Domain"] == "test-beispiel.example"
    assert firms["recF2"]["Website-Domain Quelle"] == "email"
    # Nur Felder, die der Nachtrag füllen darf.
    assert set().union(*(set(a) for a in ads.values())) <= {
        "_op",
        "id",
        "Anzeigentext",
        "Adresse (Quelle)",
        "Straße",
    }
    assert set().union(*(set(f) for f in firms.values())) <= {
        "_op",
        "id",
        "Straße",
        "Firmenadresse (Quelle)",
        "Website-Domain",
        "Website-Domain Quelle",
    }


def test_strip_op_removes_marker_before_airtable() -> None:
    src = load_src(FILE)
    strip = re.search(r"const STRIP_OP = '([^']+)';", src).group(1)
    for name in ("Anzeige vorbereiten", "Firma vorbereiten", "Ergebnis"):
        assert re.search(
            rf"name: '{name}', parameters: \{{ mode: 'runOnceForAllItems', jsCode: STRIP_OP \}}",
            src,
        ), name
    out = run_node(strip, nodes={"x": [{"_op": "anzeige", "id": "recA1", "Anzeigentext": "TEST"}]})
    assert [i["json"] for i in out] == [{"id": "recA1", "Anzeigentext": "TEST"}]
