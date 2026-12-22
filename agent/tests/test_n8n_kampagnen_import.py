"""#245: Workflow „StepSales – Kampagnen-Import“ und ``lib/kampagnen-import-core.js``.

Alle Daten sind fiktiv und als TEST benannt. Kein Test ruft Airtable oder n8n auf.

Geprüft wird vor allem:

* Die Prüfung im Workflow ist dieselbe wie ``docs/kampagnen/kampagne.schema.json``: Das Schema ist
  eingebettet (generierte Datei), und der Prüfer in JavaScript kommt bei jeder Abwandlung der
  Vorlage zum selben Ergebnis wie der Prüfer aus ``test_kampagne_vorlage.py``.
* Der Import aktiviert nichts: Was er anlegt, greift weder der Dispatcher noch die Zuordnung der
  Leads, der TheirStack-Abruf oder ``create_offer`` auf.
* Ohne ausdrücklichen Schalter wird nichts geschrieben; eine vorhandene Kampagne wird nie
  überschrieben, eine Kampagne außerhalb von „Entwurf“ nie angefasst.
* Bricht ein Schreibschritt ab, steht das in Antwort, Fehler-Log und Notiz der Kampagne.
* Meldungen und Protokoll nennen keinen Inhalt der Datei.
"""

from __future__ import annotations

import base64
import copy
import importlib.util
import json
import re
from typing import Any

import pytest
from kampagne_fixture import with_campaign
from n8n_code import N8N_DIR, SRC_DIR, extract_js, first_json, load_src, run_node
from test_kampagne_vorlage import KNOWN, SCHEMA, TEMPLATE
from test_kampagne_vorlage import errors as py_errors

from stepsales_agent.campaign import ITEM_MAX, parse_campaign

GEN = N8N_DIR / "scripts" / "gen_lead_quellen.py"
NAME = "kampagnen-import"
ROOT = N8N_DIR.parents[1]
LIB = (SRC_DIR / "lib" / "kampagnen-import-core.js").read_text(encoding="utf-8")
SRC = load_src(f"{NAME}.ts")
AIRTABLE = json.loads((ROOT / "airtable" / "schema.json").read_text(encoding="utf-8"))
TABLES = {t["name"]: {f["name"]: f for f in t["fields"]} for t in AIRTABLE["tables"]}
NOW = "2026-12-10T14:00:00+01:00"
SHA = "ab" * 32
CAMP_REC = "recIMPORTKAMP0001"
# Kommt nur in Feldern der Testdatei vor. Taucht es in einer Meldung auf, wurde Inhalt kopiert.
MARKER = "TESTINHALT-7391"
NODE_TABLE = {
    "Kampagne anlegen": "Kampagnen",
    "Kampagne ergänzen": "Kampagnen",
    "Kampagne abschließen": "Kampagnen",
    "Leitfäden anlegen": "Leitfäden",
    "Lead-Regel anlegen": "Lead-Regeln",
    "Aktionen anlegen": "Aktionen",
    "Import protokollieren": "Fehler-Log",
}
# Hängt die Datei an (Airtable „Upload attachment“), kein Airtable-Node.
UPLOAD = "Aufnahme-Datei anhängen"
# Feld-ID wie nach dem Anlegen von Kampagnen.Aufnahme-Datei; heute steht im Quelltext ''.
FIELD = "fldDATEITEST00001"
FILE_NAME = f"TEST_IMPORT_1-{SHA[:16]}.json"


def _gen() -> Any:
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GEN)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


CHOICES = _gen().ki_choices()


def js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def lib(expr: str) -> Any:
    """Wertet einen Ausdruck mit der Bibliothek aus (wie in einem Code-Node)."""
    return run_node(LIB + "\nreturn " + expr + ";", now=NOW)


def code(node: str) -> str:
    return extract_js(SRC, node)


def datei(**sections: Any) -> dict[str, Any]:
    """Gültige Aufnahme-Datei mit fiktivem Inhalt. ``sections`` ersetzt ganze Abschnitte."""
    data = copy.deepcopy(TEMPLATE)
    data["kampagne"].update(
        id="TEST_IMPORT_1",
        name=f"TEST Kampagne {MARKER}",
        ziel=f"TEST Ziel {MARKER}",
        verantwortlich="TEST Person",
        start="2027-01-11",
        ende="2027-03-31",
        prioritaet=3,
    )
    data["produkt"]["beschreibung"] = f"TEST Produkt {MARKER}"
    data["produkt"]["nach_dem_kauf"] = f"TEST Nacharbeit {MARKER}"
    data["lead_regel"].update(
        quellen=["stellenanzeigen", "stepstone"],
        suchbegriffe=["TEST Begriff A", "TEST Begriff B"],
        zusaetzliche_ausschluesse=["TEST Ausschluss"],
        rechtsgrundlage=f"TEST Rechtsgrundlage {MARKER}",
    )
    data["lead_regel"]["scraping"].update(limit_anzeigen_je_lauf=40, kostendeckel_usd_je_lauf=1.5)
    data["leitfaeden"] = [
        {
            "name": "TEST Standard",
            "portal": None,
            "ziel": f"TEST Gesprächsziel {MARKER}",
            "einstieg": "TEST Einstieg",
            "fragen": ["TEST Frage 1", "TEST Frage\n2"],
            "positionierung": "TEST Nutzen",
            "einwaende": [{"einwand": "TEST Einwand", "antwort": "TEST Antwort"}],
            "verboten": ["TEST Verbot"],
            "rabatt_modus": "nie_als_einstieg",
        },
        {
            "name": "TEST Indeed",
            "portal": "Indeed",
            "ziel": "TEST Gesprächsziel 2",
            "einstieg": "TEST Einstieg 2",
            "fragen": [],
            "positionierung": "TEST Nutzen 2",
            "einwaende": [],
            "verboten": [],
            "rabatt_modus": "nie_als_einstieg",
        },
    ]
    data["inbound"] = {"bezug": "TEST Bezug", "hinweise": ["TEST Hinweis 1", "TEST Hinweis 2"]}
    data["aktionen"] = [
        {
            "name": "TEST Aktion Kampagne",
            "info_fuer_agentin": f"TEST Info {MARKER}",
            "prozent": 8,
            "art": "fester_aktionsrabatt",
            "gueltig_von": "2026-12-01",
            "gueltig_bis": "2026-12-31",
            "gilt_fuer": {"ebene": "kampagne", "wert": None},
        },
        {
            "name": "TEST Aktion Portal",
            "info_fuer_agentin": "TEST Info 2",
            "prozent": None,
            "art": "verhandlungsrabatt_bis",
            "gueltig_von": "2027-01-11",
            "gueltig_bis": "2027-01-31",
            "gilt_fuer": {"ebene": "portal", "wert": "stepstone"},
        },
    ]
    data["anrufregeln"].update(anteil_leitungen_prozent=50, tageslimit_anrufe=20)
    data["erfolg"]["budget_eur_je_monat"] = 73910
    data["offene_punkte"] = [f"TEST offen {MARKER}"]
    for key, value in sections.items():
        data[key] = value
    return data


def put(data: dict[str, Any], path: tuple[Any, ...], value: Any) -> dict[str, Any]:
    out = copy.deepcopy(data)
    target = out
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return out


def request(body: Any) -> dict[str, Any]:
    """Node „Anfrage prüfen“ mit einem Webhook-Aufruf."""
    return first_json(run_node(code("Anfrage prüfen"), input_json={"body": body}, now=NOW))


def req(file: dict[str, Any] | None = None, **fields: Any) -> dict[str, Any]:
    out = request({"datei": datei() if file is None else file, **fields})
    assert out["valid"] is True, out
    return out


def write_req(file: dict[str, Any] | None = None, **fields: Any) -> dict[str, Any]:
    return req(file, nur_pruefen=False, ausgeloest_von="Denis", **fields)


def decide(
    request_: dict[str, Any],
    kampagnen: list[dict[str, Any]] | None = None,
    leitfaeden: list[dict[str, Any]] | None = None,
    regeln: list[dict[str, Any]] | None = None,
    aktionen: list[dict[str, Any]] | None = None,
    sha: str = SHA,
    feld: str = FIELD,
) -> dict[str, Any]:
    """Node „Entscheiden“ mit dem Bestand, den Airtable geliefert hätte."""
    nodes = {
        "Anfrage prüfen": [request_],
        "Datei-Fingerabdruck": [{"datei_sha256": sha}],
        "Kampagne suchen": kampagnen or [{}],
        "Leitfäden lesen": leitfaeden or [{}],
        "Lead-Regeln lesen": regeln or [{}],
        "Aktionen lesen": aktionen or [{}],
    }
    source, n = re.subn(
        r"^const DATEI_FELD = '\w*';$",
        f"const DATEI_FELD = '{feld}';",
        code("Entscheiden"),
        flags=re.M,
    )
    assert n == 1
    return first_json(run_node(source, nodes=nodes, now=NOW))


def rec(prefix: str, n: int) -> str:
    return f"rec{prefix}{n:0{14 - len(prefix)}d}"


def created(rows: list[dict[str, Any]], prefix: str) -> list[dict[str, Any]]:
    """So antwortet der Airtable-Node nach dem Anlegen: ``id`` und ``fields``."""
    return [{"id": rec(prefix, i + 1), "fields": row} for i, row in enumerate(rows)]


def run_chain(
    dec: dict[str, Any],
    fail: dict[str, Any] | None = None,
    file: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Spielt die Schreibkette nach. ``fail``: Node-Name -> Antworten statt der erfolgreichen.

    Rückgabe: die Zeilen, die jeder Schreib-Node bekommen hätte, und was er geantwortet hat.
    """
    fail = fail or {}
    outputs: dict[str, list[dict[str, Any]]] = {}
    sent: dict[str, list[dict[str, Any]]] = {}

    def call(node: str) -> list[dict[str, Any]]:
        call_in = {"body": {"datei": datei() if file is None else file}}
        nodes = {"Import-Aufruf": [call_in], "Entscheiden": [dec], **outputs}
        return [i["json"] for i in run_node(code(node), nodes=nodes, now=NOW)]

    def write(node: str, rows: list[dict[str, Any]], prefix: str) -> None:
        if not rows:
            return
        sent[node] = rows
        outputs[node] = fail[node] if node in fail else created(rows, prefix)

    first = call("Kampagne vorbereiten")
    assert len(first) == 1
    op = first[0]["_op"]
    if op == "create":
        write("Kampagne anlegen", first, "KAMP")
    elif op == "update":
        sent["Kampagne ergänzen"] = first
        outputs["Kampagne ergänzen"] = fail.get(
            "Kampagne ergänzen", [{"id": first[0]["id"], "fields": {}}]
        )
    upload = call("Datei vorbereiten")
    if upload:
        sent[UPLOAD] = upload
        outputs[UPLOAD] = fail.get(UPLOAD, [{"id": upload[0]["record_id"], "fields": {}}])
    write("Leitfäden anlegen", call("Leitfäden vorbereiten"), "LEIT")
    write("Lead-Regel anlegen", call("Lead-Regel vorbereiten"), "REGEL")
    write("Aktionen anlegen", call("Aktionen vorbereiten"), "AKT")
    finish = call("Abschluss vorbereiten")
    if finish:
        sent["Kampagne abschließen"] = finish
        outputs["Kampagne abschließen"] = fail.get(
            "Kampagne abschließen", [{"id": finish[0]["id"], "fields": {}}]
        )
    log = call("Protokoll vorbereiten")
    assert len(log) == 1
    sent["Import protokollieren"] = log
    outputs["Import protokollieren"] = fail.get("Import protokollieren", [{"id": rec("LOG", 1)}])
    result = call("Ergebnis")
    assert len(result) == 1
    return {"sent": sent, "outputs": outputs, "log": log[0], "result": result[0]}


def as_airtable(rows: list[dict[str, Any]], prefix: str, **extra: Any) -> list[dict[str, Any]]:
    """Zeilen so, wie ein Lese-Node sie später liefert (flach, mit id)."""
    return [{"id": rec(prefix, i + 1), **row, **extra} for i, row in enumerate(rows)]


# ---------- generierte Quelle: Schema und Auswahlwerte sind eingebettet ----------


def test_generated_source_is_up_to_date() -> None:
    expected = _gen().render(template=NAME)
    assert SRC.replace("\r\n", "\n") == expected, (
        f"src/{NAME}.ts veraltet – scripts/gen_lead_quellen.py ausführen"
    )
    assert "function kiSchemaErrors" in SRC and "function kiDecide" in SRC
    assert not re.search(r"__[A-Z][A-Z_]*__", SRC)


def _embedded(name: str) -> Any:
    line = next(
        row for row in code("Anfrage prüfen").splitlines() if row.startswith(f"const {name} = ")
    )
    return json.loads(line[len(f"const {name} = ") :].rstrip(";"))


def test_embedded_schema_is_the_schema_file() -> None:
    """Ändert jemand ``kampagne.schema.json``, ohne neu zu generieren, schlägt das hier fehl."""
    assert _embedded("SCHEMA") == SCHEMA


def test_embedded_choices_are_the_airtable_choices() -> None:
    assert _embedded("CHOICES") == {
        "quellen": TABLES["Lead-Regeln"]["Quellen"]["choices"],
        "einsatz": TABLES["Leitfäden"]["Einsatz"]["choices"],
        "kanal_art": TABLES["Aktionen"]["Kanal-Art"]["choices"],
    }


def test_checker_knows_exactly_the_keywords_of_the_reference_checker() -> None:
    assert set(lib("KI_KEYWORDS")) == KNOWN


@pytest.mark.parametrize(
    "schema",
    [
        {"type": "string", "format": "date"},
        {"type": "array", "items": {"type": "string", "format": "date"}},
        {"type": "object", "properties": {"x": {"oneOf": []}}},
        {"$ref": "#/$defs/datum", "minLength": 3},
        {"anyOf": [{"type": "null"}], "type": "string"},
        {"$ref": "#/$defs/gibt_es_nicht"},
        {"type": "zahl"},
    ],
)
def test_checker_refuses_a_schema_it_cannot_evaluate(schema: dict[str, Any]) -> None:
    """Eine Regel, die der Prüfer nicht kennt, darf nie als bestanden zählen."""
    root = {"$defs": {"datum": {"type": "string"}}, **schema}
    value = {"x": 1} if "properties" in schema else ["2027-01-11"] if "items" in schema else "x"
    with pytest.raises(RuntimeError, match="schema_"):
        lib(f"kiSchemaErrors({js(value)}, {js(root)})")


def _paths(obj: Any, prefix: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    out = [prefix] if prefix else []
    if isinstance(obj, dict):
        for key, value in obj.items():
            out += _paths(value, (*prefix, key))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            out += _paths(value, (*prefix, i))
    return out


def _variants() -> list[dict[str, Any]]:
    """Abwandlungen einer gültigen Datei: je Stelle fehlend, fremder Typ, Grenzwerte, Zusatzfeld."""
    base = datei()
    wrong = [None, "x", "", 5, -1, 1.5, 101, True, False, [], {}, ["x"], "y" * 2001, "2027-01-11"]
    out = [base, TEMPLATE]
    for path in _paths(base):
        parent = base
        for key in path[:-1]:
            parent = parent[key]
        if isinstance(parent, dict):
            gone = copy.deepcopy(base)
            target = gone
            for key in path[:-1]:
                target = target[key]
            del target[path[-1]]
            out.append(gone)
        out += [put(base, path, value) for value in wrong]
    for path in [(), *(p for p in _paths(base) if isinstance(_at(base, p), dict))]:
        extra = copy.deepcopy(base)
        _at(extra, path)["zusatz_feld"] = "x"
        out.append(extra)
    out += [
        put(base, ("kampagne", "status"), "Aktiv"),
        put(base, ("lead_regel", "scraping", "aktiv"), True),
        put(base, ("lead_regel", "scraping", "aktiv"), 0),
        put(base, ("mails", "eigene_vorlagen"), 1),
        put(base, ("auftritt", "anzeigenummer"), "030 1234567"),
        put(base, ("aktionen", 0, "prozent"), 120),
        put(base, ("kampagne", "start"), "11.01.2027"),
        put(base, ("leitfaeden",), []),
        put(base, ("kampagne", "id"), "klein geschrieben"),
        put(base, ("kampagne", "prioritaet"), 1.0),
        put(base, ("kampagne", "name"), "ä" * 120),
        put(base, ("kampagne", "name"), "ä" * 121),
        put(base, ("leitfaeden",), [base["leitfaeden"][0]] * 21),
        put(base, ("format_version",), "0.2"),
        put(base, ("produkt", "abschlussweg"), ["zweittermin", "bar"]),
    ]
    return out


def _at(obj: Any, path: tuple[Any, ...]) -> Any:
    for key in path:
        obj = obj[key]
    return obj


def test_js_checker_agrees_with_the_reference_checker_on_every_variant() -> None:
    """Gleichlauf: Läuft die Prüfung im Workflow von der Schema-Datei weg, zeigt es sich hier."""
    variants = _variants()
    assert len(variants) > 1500
    got = lib(f"{js(variants)}.map((v) => kiSchemaErrors(v, {js(SCHEMA)}).map((e) => e.pfad))")
    valid = 0
    for variant, js_paths in zip(variants, got, strict=True):
        py_paths = {line.split(": ", 1)[0] for line in py_errors(variant, SCHEMA)}
        assert set(js_paths) == py_paths, json.dumps(variant, ensure_ascii=False)[:300]
        valid += not py_paths
    # Die meisten Abwandlungen sind ungültig, einige bleiben gültig (z. B. ``null`` statt Text).
    assert 2 <= valid < len(variants) / 4


def test_js_checker_is_stricter_than_the_reference_about_a_trailing_line_break() -> None:
    """Der Prüfer im Test nimmt ``re.search`` mit ``$``; das lässt einen Zeilenumbruch am Ende
    durch. Im Workflow gilt das Muster wie in JSON Schema: ganze Zeichenkette."""
    broken = put(datei(), ("kampagne", "id"), "TEST_IMPORT_1\n")
    assert py_errors(broken, SCHEMA) == []
    assert lib(f"kiSchemaErrors({js(broken)}, {js(SCHEMA)})") == [
        {"pfad": "$.kampagne.id", "art": "muster"}
    ]


def _leaves(schema: dict[str, Any], prefix: str = "") -> set[str]:
    """Alle Feldpfade des Schemas, Listen als ``[]``."""
    if "$ref" in schema:
        schema = SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]]
    if schema.get("type") == "object":
        out: set[str] = set()
        for key, sub in schema["properties"].items():
            out |= _leaves(sub, f"{prefix}.{key}" if prefix else key)
        return out
    items = schema.get("items")
    if schema.get("type") == "array" and isinstance(items, dict):
        resolved = SCHEMA["$defs"][items["$ref"].rsplit("/", 1)[1]] if "$ref" in items else items
        if resolved.get("type") == "object":
            return _leaves(resolved, prefix + "[]")
    return {prefix}


def test_every_field_of_the_intake_file_is_stored_or_named_as_not_stored() -> None:
    """Ein neues Feld im Schema darf beim Import nicht still verschwinden."""
    maps = lib(
        "({ k: KI_MAP_KAMPAGNE, r: KI_MAP_REGEL, l: KI_MAP_LEITFADEN, a: KI_MAP_AKTION,"
        " s: KI_MAP_SPECIAL, f: KI_FIXED, n: KI_NOT_STORED })"
    )
    stored = (
        {m[0] for m in maps["k"]}
        | {m[0] for m in maps["r"]}
        | {f"leitfaeden[].{m[0]}" for m in maps["l"]}
        | {f"aktionen[].{m[0]}" for m in maps["a"]}
        | set(maps["s"])
    )
    not_stored = {n[0] for n in maps["n"]}
    fixed = set(maps["f"])
    leaves = _leaves(SCHEMA)
    # ``produkt.positionen`` wird als Ganzes nicht gespeichert.
    leaves = {p for p in leaves if not p.startswith("produkt.positionen[]")} | {
        "produkt.positionen"
    }
    assert stored | not_stored | fixed == leaves
    assert not (stored & not_stored) and not (stored & fixed) and not (not_stored & fixed)
    assert {n[1] for n in maps["n"]} == {"kein_feld", "feld_nicht_angelegt", "setzt_der_owner"}


# ---------- Anfrage prüfen: gültig, unvollständig, fehlerhaft ----------


def test_valid_file_is_accepted_and_only_checked_by_default() -> None:
    out = request({"datei": datei()})
    assert out["valid"] is True
    assert out["nur_pruefen"] is True and out["wahl"] == "nichts"
    assert out["kampagnen_id"] == "TEST_IMPORT_1" and out["lauf"] == "ki-20261210-140000"
    assert request({"datei": TEMPLATE})["valid"] is True


@pytest.mark.parametrize(
    ("missing", "paths"),
    [
        (("leitfaeden",), ["$.leitfaeden"]),
        (("kampagne", "start"), ["$.kampagne.start"]),
        (("lead_regel", "scraping"), ["$.lead_regel.scraping"]),
        (("aktionen", 0, "gilt_fuer", "ebene"), ["$.aktionen[0].gilt_fuer.ebene"]),
        (("offene_punkte",), ["$.offene_punkte"]),
    ],
)
def test_incomplete_file_is_refused_with_the_missing_path(
    missing: tuple[Any, ...], paths: list[str]
) -> None:
    data = datei()
    del _at(data, missing[:-1])[missing[-1]]
    out = request({"datei": data, "nur_pruefen": False, "ausgeloest_von": "Denis"})
    assert out["valid"] is False
    error = out["response"]["error"]
    assert error["code"] == "bad_request" and "nichts geschrieben" in error["message"]
    assert error["fehler"] == [{"pfad": p, "art": "fehlt"} for p in paths]


def test_empty_file_names_every_missing_section() -> None:
    error = request({"datei": {}})["response"]["error"]
    assert [e["pfad"] for e in error["fehler"]] == [f"$.{key}" for key in SCHEMA["required"]]
    assert {e["art"] for e in error["fehler"]} == {"fehlt"}


@pytest.mark.parametrize(
    ("path", "value", "art"),
    [
        (("kampagne", "status"), "Aktiv", "wert_nicht_erlaubt"),
        (("kampagne", "status"), "Test", "wert_nicht_erlaubt"),
        (("lead_regel", "scraping", "aktiv"), True, "wert_nicht_erlaubt"),
        (("lead_regel", "scraping", "aktiv"), 0, "wert_nicht_erlaubt"),
        (("kampagne", "id"), "klein", "muster"),
        (("kampagne", "start"), "11.01.2027", "muster"),
        (("kampagne", "start"), "2027-02-30", "kein_datum"),
        (("kampagne", "ende"), "2027-13-01", "kein_datum"),
        (("aktionen", 0, "gueltig_bis"), "2027-04-31", "kein_datum"),
        (("aktionen", 0, "prozent"), 120, "grenze"),
        (("aktionen", 0, "prozent"), 7.5, "keine_ganze_zahl"),
        (("anrufregeln", "tageslimit_anrufe"), 10.5, "keine_ganze_zahl"),
        (("lead_regel", "scraping", "limit_anzeigen_je_lauf"), 0.5, "keine_ganze_zahl"),
        (("leitfaeden",), [], "anzahl"),
        (("kampagne", "prioritaet"), "1", "typ"),
        (("lead_regel", "quellen"), ["stepstone", "TEST Portal"], "auswahlwert_unbekannt"),
        (("leitfaeden", 0, "portal"), "TEST Portal", "auswahlwert_unbekannt"),
        (("leitfaeden", 1, "name"), " test  standard ", "name_doppelt"),
        (("aktionen", 1, "name"), "TEST Aktion Kampagne", "name_doppelt"),
        (("kampagne", "name"), "   ", "leer"),
        (
            ("leitfaeden", 0, "einwaende"),
            [{"einwand": "A => B", "antwort": "C"}],
            "trennzeichen_im_text",
        ),
        (("leitfaeden", 0, "einwaende"), [{"einwand": "A", "antwort": " "}], "leer"),
        (("aktionen", 1, "gilt_fuer"), {"ebene": "portal", "wert": None}, "fehlt"),
        (
            ("aktionen", 1, "gilt_fuer"),
            {"ebene": "kanal_art", "wert": "TEST Art"},
            "auswahlwert_unbekannt",
        ),
    ],
)
def test_faulty_file_is_refused(path: tuple[Any, ...], value: Any, art: str) -> None:
    out = request({"datei": put(datei(), path, value)})
    assert out["valid"] is False, path
    kinds = {e["art"] for e in out["response"]["error"]["fehler"]}
    assert art in kinds, (path, kinds)
    assert "plan" not in out


def test_messages_name_path_and_kind_but_never_content() -> None:
    """Preise, Rabatte und Texte der Datei stehen in keiner Fehlermeldung."""
    secret = f"{MARKER} 4900 EUR"
    data = datei()
    data["kampagne"]["id"] = secret
    data["kampagne"]["start"] = secret
    data["aktionen"][0]["prozent"] = 739100
    data["lead_regel"]["quellen"] = [secret]
    data["leitfaeden"][0]["portal"] = secret
    data["auftritt"][secret] = secret
    data["auftritt"]["bankverbindung"] = secret
    out = request({"datei": data, secret: 1, "datei_name": secret})
    text = json.dumps(out, ensure_ascii=False)
    assert out["valid"] is False
    assert MARKER not in text and "4900" not in text and "7391" not in text
    out = request({"datei": data})
    text = json.dumps(out, ensure_ascii=False)
    assert MARKER not in text and "4900" not in text and "7391" not in text
    paths = {e["pfad"] for e in out["response"]["error"]["fehler"]}
    # Ein unbekanntes Feld wird nur beim Namen genannt, wenn der Name wie ein Feldname aussieht.
    assert {"$.auftritt.?", "$.auftritt.bankverbindung", "$.kampagne.id"} <= paths
    for entry in out["response"]["error"]["fehler"]:
        assert set(entry) <= {"pfad", "art", "erlaubt", "erwartet"}


def test_extra_checks_never_echo_content_either() -> None:
    data = datei()
    data["lead_regel"]["quellen"] = [f"{MARKER}"]
    data["leitfaeden"][0]["portal"] = MARKER
    data["aktionen"][1]["gilt_fuer"] = {"ebene": "kanal_art", "wert": MARKER}
    out = request({"datei": data})
    assert out["valid"] is False and MARKER not in json.dumps(out, ensure_ascii=False)
    allowed = {tuple(e["erlaubt"]) for e in out["response"]["error"]["fehler"]}
    assert allowed == {tuple(v) for v in CHOICES.values()}


def test_file_at_every_limit_gives_a_guide_the_agent_accepts() -> None:
    """#661: Eine Datei an allen Grenzen ergibt eine Kampagne, die der Agent annimmt."""
    data = datei()
    data["produkt"]["beschreibung"] = "p" * 600
    guide = data["leitfaeden"][0]
    guide.update(ziel="z" * 400, einstieg="e" * 600, positionierung="n" * 600)
    guide.update(fragen=["f" * 300] * 8, verboten=["v" * 300] * 8)
    guide["einwaende"] = [{"einwand": "e" * 100, "antwort": "a" * 196}] * 8
    data["inbound"] = {"bezug": "b" * 600, "hinweise": ["h" * 300] * 8}
    plan = req(data)["plan"]
    camp, row = plan["kampagne"], plan["leitfaeden"][0]
    parsed = parse_campaign(
        {
            "id": camp["Kampagnen-ID"],
            "name": camp["Kampagne"],
            "produkt": camp["Produkt"],
            "ziel": camp["Ziel"],
            "inbound_bezug": camp["Inbound-Bezug"],
            "inbound_hinweise": camp["Inbound-Hinweise"],
            "leitfaden": {
                "name": row["Leitfaden"],
                "version": "1",
                "ziel": row["Ziel"],
                "einstieg": row["Einstieg"],
                "positionierung": row["Positionierung"],
                "fragen": row["Fragen"],
                "einwaende": row["Einwände"],
                "verboten": row["Verboten"],
            },
        }
    )
    assert len(parsed.leitfaden.einwaende) == 8 and len(parsed.inbound_hinweise) == 8


def test_objection_line_over_the_limit_is_refused() -> None:
    data = datei()
    data["leitfaeden"][0]["einwaende"] = [{"einwand": "e" * 100, "antwort": "a" * 197}]
    out = request({"datei": data})
    assert out["response"]["error"]["fehler"] == [
        {"pfad": "$.leitfaeden[0].einwaende[0]", "art": "zeile_zu_lang"}
    ]
    assert lib("KI_ZEILE_MAX") == ITEM_MAX


@pytest.mark.parametrize(("emojis", "ok"), [(138, True), (139, False)])
def test_objection_line_is_counted_like_the_dispatcher_counts(emojis: int, ok: bool) -> None:
    """Ein Emoji zählt im Dispatcher doppelt (``.length``). Nach Codepoints gezählt käme die Zeile
    durch den Import, und der Dispatcher würde den Leitfaden später übergehen (#661)."""
    entry = {"einwand": "\U0001f600" * emojis, "antwort": "a" * 20}
    data = datei()
    data["leitfaeden"][0]["einwaende"] = [entry]
    assert request({"datei": data})["valid"] is ok
    line = f"{entry['einwand']} => {entry['antwort']}"
    assert len(line) < ITEM_MAX
    source = extract_js(load_src("dispatcher.ts"), "Select calls")
    helpers = re.findall(r"^const (?:lines|okLines) = .*$", source, re.M)
    assert len(helpers) == 2
    assert run_node("\n".join([*helpers, f"return okLines({js(line)});"])) is ok


def test_error_list_is_capped() -> None:
    data = datei()
    data["lead_regel"]["suchbegriffe"] = [1] * 500
    error = request({"datei": data})["response"]["error"]
    assert len(error["fehler"]) == 100 and error["weitere"] >= 400


@pytest.mark.parametrize(
    ("body", "path", "art"),
    [
        (None, "anfrage", "typ"),
        ([], "anfrage", "typ"),
        ({}, "anfrage.datei", "fehlt"),
        ({"datei": "DATEI", "nur_pruefen": "false"}, "anfrage.nur_pruefen", "typ"),
        ({"datei": "DATEI", "nur_pruefen": 0}, "anfrage.nur_pruefen", "typ"),
        ({"datei": "DATEI", "nur_pruefen": None}, "anfrage.nur_pruefen", "typ"),
        ({"datei": "DATEI", "nur_pruefen": False}, "anfrage.ausgeloest_von", "fehlt"),
        (
            {"datei": "DATEI", "nur_pruefen": False, "ausgeloest_von": " "},
            "anfrage.ausgeloest_von",
            "wert_nicht_erlaubt",
        ),
        (
            {"datei": "DATEI", "ausgeloest_von": "x" * 121},
            "anfrage.ausgeloest_von",
            "wert_nicht_erlaubt",
        ),
        ({"datei": "DATEI", "ausgeloest_von": 7}, "anfrage.ausgeloest_von", "wert_nicht_erlaubt"),
        (
            {"datei": "DATEI", "bei_vorhandener_kampagne": "ueberschreiben"},
            "anfrage.bei_vorhandener_kampagne",
            "wert_nicht_erlaubt",
        ),
        (
            {"datei": "DATEI", "bei_vorhandener_kampagne": True},
            "anfrage.bei_vorhandener_kampagne",
            "wert_nicht_erlaubt",
        ),
        ({"datei": "DATEI", "testdaten": "ja"}, "anfrage.testdaten", "typ"),
        ({"datei": "DATEI", "datei_name": "../../etc/passwd"}, "anfrage.datei_name", "muster"),
        ({"datei": "DATEI", "status": "Aktiv"}, "anfrage.status", "unbekanntes_feld"),
        ({"datei": "DATEI", "schreiben": True}, "anfrage.schreiben", "unbekanntes_feld"),
    ],
)
def test_bad_request_is_refused(body: Any, path: str, art: str) -> None:
    if isinstance(body, dict) and body.get("datei") == "DATEI":
        body = {**body, "datei": datei()}
    out = request(body)
    assert out["valid"] is False
    assert {"pfad": path, "art": art}.items() <= next(
        e for e in out["response"]["error"]["fehler"] if e["pfad"] == path
    ).items()


def test_empty_file_name_counts_as_missing() -> None:
    """Ein leerer ``datei_name`` ist „kein Name“, kein Musterfehler."""
    for name in ("", None):
        out = request({"datei": datei(), "datei_name": name})
        assert out["valid"] is True and out["datei_name"] == "", name
    assert req()["datei_name"] == ""
    # Ein Name mit unerlaubten Zeichen bleibt ein Fehler.
    assert request({"datei": datei(), "datei_name": "a/b"})["valid"] is False


@pytest.mark.parametrize("campaign_id", ["test_import_1", "Test_Import_1", "TEST_IMPORT_1 "])
def test_lower_case_campaign_id_is_refused_before_anything_is_looked_up(campaign_id: str) -> None:
    """Das Schema verlangt ``^[A-Z0-9_]{3,40}$``. Eine klein geschriebene ID kommt deshalb nie bis
    zur Suche in Airtable; der Vergleich dort muss sie nicht behandeln."""
    out = request({"datei": put(datei(), ("kampagne", "id"), campaign_id)})
    assert out["valid"] is False and "plan" not in out and "kampagnen_id" not in out
    assert out["response"]["error"]["fehler"] == [{"pfad": "$.kampagne.id", "art": "muster"}]


def test_only_an_explicit_false_switches_to_writing() -> None:
    assert req()["nur_pruefen"] is True
    assert req(nur_pruefen=True)["nur_pruefen"] is True
    assert write_req()["nur_pruefen"] is False


# ---------- Der Plan: was geschrieben würde ----------


def test_plan_maps_the_file_to_the_airtable_fields() -> None:
    plan = req(testdaten=True)["plan"]
    assert plan["kampagne"] == {
        "Kampagne": f"TEST Kampagne {MARKER}",
        "Kampagnen-ID": "TEST_IMPORT_1",
        "Ziel": f"TEST Ziel {MARKER}",
        "Produkt": f"TEST Produkt {MARKER}",
        "Verantwortlich": "TEST Person",
        "Start": "2027-01-11",
        "Ende": "2027-03-31",
        "Priorität": 3,
        "Anteil Leitungen %": 50,
        "Tageslimit Anrufe": 20,
        "Inbound-Bezug": "TEST Bezug",
        "Inbound-Hinweise": "TEST Hinweis 1\nTEST Hinweis 2",
        "Status": "Entwurf",
        "Testdaten": True,
    }
    assert plan["leitfaeden"][0] == {
        "Leitfaden": "TEST Standard",
        "Einsatz": "standard",
        "Ziel": f"TEST Gesprächsziel {MARKER}",
        "Einstieg": "TEST Einstieg",
        # Ein Eintrag bleibt eine Zeile, auch wenn er einen Zeilenumbruch enthält.
        "Fragen": "TEST Frage 1\nTEST Frage 2",
        "Positionierung": "TEST Nutzen",
        "Einwände": "TEST Einwand => TEST Antwort",
        "Verboten": "TEST Verbot",
        "Rabatt-Modus": "nie_als_einstieg",
        "Status": "Entwurf",
    }
    assert plan["leitfaeden"][1]["Einsatz"] == "indeed"
    assert "Fragen" not in plan["leitfaeden"][1] and "Einwände" not in plan["leitfaeden"][1]
    assert plan["lead_regel"] == {
        "Regel": "TEST_IMPORT_1 – Lead-Regel",
        "Aktiv": False,
        "Quellen": ["stellenanzeigen", "stepstone"],
        "Suchbegriffe": "TEST Begriff A\nTEST Begriff B",
        "Region": "bundesweit",
        "Anzeige Alter von Tage": 0,
        "Anzeige Alter bis Tage": 30,
        "Firmengröße von": 10,
        "Firmengröße bis": 249,
        "Max Anzeigen je Firma": 9,
        "Zusätzliche Ausschlüsse": "TEST Ausschluss",
        "Scraping aktiv": False,
        "Limit Anzeigen je Lauf": 40,
        "Kostendeckel USD je Lauf": 1.5,
        "Zeitplan": "manuell",
    }
    assert plan["aktionen"] == [
        {
            "Aktion": "TEST Aktion Kampagne",
            "Aktiv": False,
            "Info für die Agentin": f"TEST Info {MARKER}",
            "Prozent": 8,
            "Art": "fester_aktionsrabatt",
            "Gültig von": "2026-12-01",
            "Gültig bis": "2026-12-31",
            "Gilt für": "kampagne",
        },
        {
            "Aktion": "TEST Aktion Portal",
            "Aktiv": False,
            "Info für die Agentin": "TEST Info 2",
            "Art": "verhandlungsrabatt_bis",
            "Gültig von": "2027-01-11",
            "Gültig bis": "2027-01-31",
            "Gilt für": "portal",
            "Portal": "stepstone",
        },
    ]


def test_plan_names_what_has_no_place_in_airtable() -> None:
    plan = req()["plan"]
    named = {n["pfad"]: n["grund"] for n in plan["nicht_uebernommen"]}
    assert named["lead_regel.rechtsgrundlage"] == "setzt_der_owner"
    assert named["auftritt.anrufer_name"] == "kein_feld"
    assert (
        named["offene_punkte"] == "kein_feld" and named["erfolg.budget_eur_je_monat"] == "kein_feld"
    )
    # Leere Angaben werden nicht aufgezählt.
    assert "auftritt.anzeigenummer" not in named and "mails.follow_up_abstand_tage" not in named
    assert "mails.eigene_vorlagen" not in named
    data = datei()
    data["mails"] = {"eigene_vorlagen": True, "follow_up_abstand_tage": "3,6,10"}
    data["aktionen"][0]["gilt_fuer"] = {"ebene": "kanal", "wert": "TEST Kanal"}
    named = {n["pfad"]: n["grund"] for n in req(data)["plan"]["nicht_uebernommen"]}
    assert named["mails.follow_up_abstand_tage"] == "feld_nicht_angelegt"
    assert named["mails.eigene_vorlagen"] == "kein_feld"
    assert named["aktionen[0].gilt_fuer.wert"] == "verknuepfung_von_hand"
    # Die Liste nennt Pfade, keine Inhalte.
    assert MARKER not in json.dumps(plan["nicht_uebernommen"], ensure_ascii=False)


def test_kanal_art_is_taken_over_as_select_value() -> None:
    data = datei()
    data["aktionen"][1]["gilt_fuer"] = {"ebene": "kanal_art", "wert": "Jobbörse"}
    row = req(data)["plan"]["aktionen"][1]
    assert row["Gilt für"] == "kanal_art" and row["Kanal-Art"] == "Jobbörse" and "Portal" not in row


WRITABLE = {
    "singleLineText",
    "multilineText",
    "singleSelect",
    "multipleSelects",
    "number",
    "currency",
    "date",
    "dateTime",
    "checkbox",
}


def _check_row(table: str, row: dict[str, Any]) -> None:
    fields = TABLES[table]
    for name, value in row.items():
        if name in ("id", "_op"):
            continue
        assert name in fields, f"{table}.{name} steht nicht in airtable/schema.json"
        col = fields[name]
        if name == "Kampagne" and table != "Kampagnen":
            assert col["type"] == "multipleRecordLinks" and col["linksTo"] == "Kampagnen"
            assert isinstance(value, list) and len(value) == 1 and value[0].startswith("rec")
            continue
        assert col["type"] in WRITABLE, f"{table}.{name}: Typ {col['type']}"
        if col["type"] == "singleSelect":
            assert value in col["choices"], f"{table}.{name}"
        if col["type"] == "multipleSelects":
            assert value and set(value) <= set(col["choices"]), f"{table}.{name}"
        if col["type"] == "checkbox":
            assert isinstance(value, bool)
        if col["type"] in ("number", "currency"):
            assert isinstance(value, (int, float)) and not isinstance(value, bool)


def test_every_row_the_chain_sends_fits_the_airtable_schema() -> None:
    """Ohne ``typecast``: Feldnamen, Auswahlwerte und Typen müssen genau stimmen."""
    data = datei()
    data["aktionen"].append(
        {
            **data["aktionen"][0],
            "name": "TEST Aktion Art",
            "gilt_fuer": {"ebene": "kanal_art", "wert": "Regional"},
        }
    )
    run = run_chain(decide(write_req(data, testdaten=True)))
    assert set(run["sent"]) == set(NODE_TABLE) - {"Kampagne ergänzen"} | {UPLOAD}
    for node, rows in run["sent"].items():
        if node == UPLOAD:
            continue
        for row in rows:
            _check_row(NODE_TABLE[node], row)
    fill = run_chain(_ergaenzen(kampagne={"Notiz": ""}))
    assert "Kampagne ergänzen" in fill["sent"]
    for node, rows in fill["sent"].items():
        if node == UPLOAD:
            continue
        for row in rows:
            _check_row(NODE_TABLE[node], row)


def test_table_ids_match_the_airtable_schema() -> None:
    ids = {t["name"]: t["id"] for t in AIRTABLE["tables"]}
    assert f"value: '{AIRTABLE['baseId']}'" in SRC
    consts = re.findall(
        r"^const T_\w+ = \{[^\n]*value: '(tbl\w+)', cachedResultName: '([^']+)'", SRC, re.M
    )
    assert {name: tid for tid, name in consts} == {n: ids[n] for n in set(NODE_TABLE.values())}


# ---------- Der Import aktiviert nichts ----------


def test_import_never_sets_a_live_status_or_switch() -> None:
    plan = req()["plan"]
    assert plan["kampagne"]["Status"] == "Entwurf"
    assert "Rechtsgrundlage" not in plan["kampagne"]
    for guide in plan["leitfaeden"]:
        assert guide["Status"] == "Entwurf"
        assert not {"Version", "Freigegeben am", "Freigegeben von"} & set(guide)
    assert plan["lead_regel"]["Aktiv"] is False and plan["lead_regel"]["Scraping aktiv"] is False
    assert "Lieferant" not in plan["lead_regel"]
    assert all(action["Aktiv"] is False for action in plan["aktionen"])


def test_source_holds_no_other_status_and_no_switch_turned_on() -> None:
    """Am Quelltext: Kein Schreibweg setzt „Aktiv“, „Test“ oder einen Schalter auf an."""
    assert re.findall(r"\['Status'\] = '([^']+)'", LIB) == ["Entwurf", "Entwurf"]
    assert re.findall(r"\['(?:Aktiv|Scraping aktiv)'\] = (\w+)", LIB) == ["false", "false", "false"]
    for word in ("'Rechtsgrundlage'", "'Version'", "'Freigegeben", "'Lieferant'", "'Wählbar'"):
        assert word not in LIB, word
    assert "typecast" not in SRC
    assert "deleteRecord" not in SRC and "'upsert'" not in SRC
    # Geschrieben wird nur in diese Tabellen.
    writes = re.findall(r"operation: '(create|update)'[^\n]*table: (T_\w+)", SRC)
    assert sorted(writes) == sorted(
        [
            ("create", "T_KAMPAGNEN"),
            ("update", "T_KAMPAGNEN"),
            ("update", "T_KAMPAGNEN"),
            ("create", "T_LEITFAEDEN"),
            ("create", "T_REGELN"),
            ("create", "T_AKTIONEN"),
            ("create", "T_FEHLERLOG"),
        ]
    )


def _imported() -> dict[str, list[dict[str, Any]]]:
    """Der Bestand in Airtable direkt nach einem frischen Import, wie ihn Lese-Nodes liefern."""
    run = run_chain(decide(write_req()))
    assert run["result"]["status"] == 200
    camp = run["outputs"]["Kampagne anlegen"][0]["id"]
    sent = run["sent"]
    return {
        "kampagnen": [
            {"id": camp, **{k: v for k, v in sent["Kampagne anlegen"][0].items() if k != "_op"}}
        ],
        "leitfaeden": as_airtable(sent["Leitfäden anlegen"], "LEIT"),
        "regeln": as_airtable(sent["Lead-Regel anlegen"], "REGEL"),
        "aktionen": as_airtable(sent["Aktionen anlegen"], "AKT"),
    }


@pytest.mark.parametrize("testdaten", [False, True])
def test_dispatcher_does_not_dial_a_freshly_imported_campaign(testdaten: bool) -> None:
    """Auch ohne den Filter der Lese-Nodes: „Select calls“ wählt für die neue Kampagne nicht."""
    state = _imported()
    camp = state["kampagnen"][0]
    lead = {
        "id": "recTESTLEAD000001",
        "Telefon": "+4930100000001",
        "Status": "new",
        "Agent": "stepsales-gptlive",
        "Kampagne": [camp["id"]],
        "Testdaten": testdaten,
        "Strategie": "default_v1",
    }
    gate = {
        "max_parallel": 4,
        "max_call_seconds": 600,
        "ab_split": 100,
        "retry_slots": "",
        "timezone": "Europe/Berlin",
    }
    select = extract_js(load_src("dispatcher.ts"), "Select calls")

    def picked(campaigns: list[dict[str, Any]], guides: list[dict[str, Any]]) -> list[Any]:
        nodes = with_campaign(
            {
                "Gate": [gate],
                "Find active calls": [],
                "Find due appointments": [],
                "Find eligible leads": [lead],
            },
            campaigns=campaigns,
            guides=guides,
            actions=state["aktionen"],
        )
        return run_node(select, nodes=nodes, now="2027-01-12T10:00:00+01:00")

    assert picked(state["kampagnen"], state["leitfaeden"]) == []
    # Stellt ein Mensch nur die Kampagne um, fehlen Rechtsgrundlage und freigegebener Leitfaden.
    live = [{**camp, "Status": "Aktiv"}]
    assert picked(live, state["leitfaeden"]) == []
    legal = [{**live[0], "Rechtsgrundlage": "uwg7_b2b_presumed_consent_job_ad"}]
    assert picked(legal, state["leitfaeden"]) == []
    # Gegenprobe: Erst mit freigegebenem Leitfaden samt Version wird gewählt.
    released = [{**g, "Status": "Aktiv", "Version": "2027-01-12.1"} for g in state["leitfaeden"]]
    assert len(picked(legal, released)) == 1


def test_read_nodes_of_the_live_workflows_filter_what_the_import_creates() -> None:
    """Die Lese-Nodes von Dispatcher, Inbound, Agent-Tools und „Leads aus Firmen“ holen nur
    Kampagnen und Leitfäden mit Status Aktiv oder Test und nur Aktionen und Regeln mit ``Aktiv``."""
    live = "filterByFormula: \"OR({Status}='Aktiv', {Status}='Test')\""
    for filename in ("dispatcher.ts", "inbound.ts"):
        src = load_src(filename)
        for name in ("Find campaigns", "Find guides"):
            start = src.index(f"name: '{name}'")
            assert live in src[start : start + 700], f"{filename}: {name}"
        start = src.index("name: 'Find actions'")
        assert "filterByFormula: '{Aktiv}'" in src[start : start + 700], filename
    tools = load_src("agent-tools.ts")
    for name in ("Offer: find actions", "Channels: find actions"):
        start = tools.index(f"name: '{name}'")
        assert "filterByFormula: '{Aktiv}'" in tools[start : start + 700], name
    leads = load_src("leads-aus-firmen.ts")
    start = leads.index("name: 'Kampagnen lesen'")
    assert live in leads[start : start + 700]
    start = leads.index("name: 'Lead-Regeln lesen'")
    assert "filterByFormula: '{Aktiv}'" in leads[start : start + 700]


def test_lead_assignment_and_theirstack_ignore_the_imported_rule() -> None:
    state = _imported()
    core = (SRC_DIR / "lib" / "lead-core.js").read_text(encoding="utf-8")
    ts = (SRC_DIR / "lib" / "theirstack-core.js").read_text(encoding="utf-8")
    posting = {"source": "stepstone", "online": True, "published_at": "2027-01-10"}
    company = {"name": "TEST Muster GmbH", "size_hint": "50", "posting_count": 1}

    def pick(campaigns: list[dict[str, Any]], rules: list[dict[str, Any]], test: bool) -> Any:
        expr = (
            f"pickCampaign({js(campaigns)}, {js(rules)}, {js([posting])}, {js(test)},"
            f" '2027-01-12T10:00:00+01:00', {js(company)})"
        )
        return run_node(core + "\nreturn " + expr + ";")

    for test in (False, True):
        assert pick(state["kampagnen"], state["regeln"], test) == {"id": "", "rule": None}
    # Auch eine aktive Kampagne bekommt über die importierte Regel keinen Lead: Die Regel ist aus.
    active = [{**state["kampagnen"][0], "Status": "Aktiv"}]
    assert pick(active, state["regeln"], False) == {"id": "", "rule": None}
    on = [{**state["regeln"][0], "Aktiv": True}]
    assert pick(active, on, False)["id"] == active[0]["id"]  # Gegenprobe
    # TheirStack-Abruf: kein Topf, auch wenn jemand nur den Lieferanten einträgt.
    rules = [{**state["regeln"][0], "Lieferant": "theirstack"}]
    pots = run_node(
        core + "\n" + ts + f"\nreturn theirStackPots({js(rules)}, {js(state['kampagnen'])},"
        " { terms: ['TEST Begriff'], search: { land: 'DE' } });"
    )
    assert pots == {"pots": [], "errors": []}


def test_create_offer_does_not_apply_an_imported_action() -> None:
    from test_n8n_aktionen import CAMP, offer

    state = _imported()
    action = {**state["aktionen"][0], "Kampagne": [CAMP]}
    # Zeitraum und Prozent der importierten Aktion würden am Testtag passen (2026-12-10, 8 %).
    assert action["Gültig von"] <= "2026-12-10" <= action["Gültig bis"] and action["Prozent"] == 8
    result = offer([action])
    assert result["_action"] == "create" and result["Rabatt"] == 0 and "Aktion" not in result
    assert offer([{**action, "Aktiv": True}])["Aktion"] == [action["id"]]  # Gegenprobe


def test_action_for_a_channel_without_link_fits_no_offer_even_when_switched_on() -> None:
    """„Gilt für“ kanal oder angebot kommt ohne Verknüpfung an: Die Aktion passt dann nie."""
    from test_n8n_aktionen import CAMP, offer

    data = datei()
    data["aktionen"][0]["gilt_fuer"] = {"ebene": "angebot", "wert": "TEST Paket"}
    plan = req(data)["plan"]
    row = {"id": "recAKT00000000001", **plan["aktionen"][0], "Kampagne": [CAMP], "Aktiv": True}
    assert row["Gilt für"] == "angebot" and "Pakete" not in row
    result = offer([row])
    assert result["Rabatt"] == 0 and "Aktion" not in result


# ---------- Entscheiden: nur prüfen, neu, vorhanden ----------


def test_dry_run_shows_what_would_be_created_and_writes_nothing() -> None:
    dec = decide(req())
    assert dec["schreiben"] is False and dec["status"] == 200 and dec["fall"] == "neu"
    data = dec["response"]["data"]
    assert dec["response"]["ok"] is True and data["modus"] == "nur_pruefen"
    would = data["wuerde_anlegen"]
    assert [len(would[t]) for t in ("Kampagnen", "Leitfäden", "Lead-Regeln", "Aktionen")] == [
        1,
        2,
        1,
        2,
    ]
    assert would["Kampagnen"][0]["Status"] == "Entwurf"
    assert data["datei"] == {"name": "", "sha256": SHA, "format_version": "0.1"}
    assert data["nicht_uebernommen"]


def test_new_campaign_is_written_only_with_the_switch() -> None:
    dec = decide(write_req(datei_name="TEST-kampagne.json"))
    assert dec["schreiben"] is True and dec["fall"] == "neu" and "response" not in dec
    assert dec["wer"] == "Denis" and dec["datei"]["name"] == "TEST-kampagne.json"
    note = dec["anlegen"]["kampagne"]["Notiz"]
    assert note.startswith("Import unvollständig: Lauf ki-20261210-140000")
    assert "TEST-kampagne.json" in note and SHA[:16] in note and "Denis" in note


@pytest.mark.parametrize("sha", ["", "abc", None, "AB" * 32, "zz" * 32])
def test_without_fingerprint_nothing_is_decided(sha: Any) -> None:
    dec = decide(write_req(), sha=sha)
    assert dec["schreiben"] is False and dec["status"] == 500
    assert dec["response"]["error"]["code"] == "fingerabdruck_fehlt"


def _existing(**fields: Any) -> dict[str, Any]:
    return {
        "id": CAMP_REC,
        "Kampagne": "TEST Alt",
        "Kampagnen-ID": "TEST_IMPORT_1",
        "Status": "Entwurf",
        **fields,
    }


@pytest.mark.parametrize("nur_pruefen", [True, False])
def test_existing_campaign_is_not_touched_without_an_explicit_choice(nur_pruefen: bool) -> None:
    request_ = write_req() if not nur_pruefen else req()
    dec = decide(request_, kampagnen=[_existing(Ziel="TEST anderes Ziel")])
    assert dec["schreiben"] is False and dec["status"] == 200
    assert dec["response"]["ok"] is False
    assert dec["response"]["error"]["code"] == "kampagne_vorhanden"
    data = dec["response"]["data"]
    assert data["wahl_moeglich"] == ["fehlendes_ergaenzen"]
    assert data["vergleich"]["leitfaeden"] == {"fehlen": 2, "vorhanden": 0, "nur_in_airtable": 0}
    assert "Ziel" in data["vergleich"]["kampagne"]["abweichend"]
    assert MARKER not in json.dumps(dec["response"], ensure_ascii=False)


@pytest.mark.parametrize("status", ["Test", "Aktiv", "Pausiert", "Beendet", "", None, "entwurf"])
@pytest.mark.parametrize("wahl", ["nichts", "fehlendes_ergaenzen"])
@pytest.mark.parametrize("nur_pruefen", [True, False])
def test_campaign_outside_entwurf_is_never_changed(
    status: Any, wahl: str, nur_pruefen: bool
) -> None:
    fields = {"bei_vorhandener_kampagne": wahl}
    request_ = req(**fields) if nur_pruefen else write_req(**fields)
    row = _existing()
    if status is None:
        del row["Status"]
    else:
        row["Status"] = status
    dec = decide(request_, kampagnen=[row])
    assert dec["schreiben"] is False
    assert dec["response"]["error"]["code"] == "kampagne_nicht_entwurf"
    assert dec["anlegen"] == {
        "kampagne": None,
        "fuellen": None,
        "datei": None,
        "leitfaeden": [],
        "lead_regel": None,
        "aktionen": [],
    }


@pytest.mark.parametrize("second", ["TEST_IMPORT_1", " test_import_1 "])
def test_ambiguous_campaign_id_is_refused(second: str) -> None:
    rows = [_existing(), {**_existing(), "id": "recIMPORTKAMP0002", "Kampagnen-ID": second}]
    dec = decide(write_req(bei_vorhandener_kampagne="fehlendes_ergaenzen"), kampagnen=rows)
    assert dec["schreiben"] is False
    assert dec["response"]["error"]["code"] == "kampagnen_id_nicht_eindeutig"


def test_campaign_id_written_sloppily_in_airtable_still_counts_as_existing() -> None:
    dec = decide(write_req(), kampagnen=[_existing(**{"Kampagnen-ID": "test_import_1 "})])
    assert dec["response"]["error"]["code"] == "kampagne_vorhanden"
    # Eine andere Kampagne, die die Suche fälschlich lieferte, zählt nicht.
    dec = decide(write_req(), kampagnen=[_existing(**{"Kampagnen-ID": "TEST_IMPORT_10"})])
    assert dec["fall"] == "neu"


def _ergaenzen(
    kampagne: dict[str, Any] | None = None,
    nur_pruefen: bool = False,
    **existing: Any,
) -> dict[str, Any]:
    fields = {"bei_vorhandener_kampagne": "fehlendes_ergaenzen"}
    request_ = req(**fields) if nur_pruefen else write_req(**fields)
    return decide(request_, kampagnen=[_existing(**(kampagne or {}))], **existing)


def test_choice_adds_only_what_is_missing_and_overwrites_nothing() -> None:
    guides = [
        {"id": "recLEIT0000000001", "Leitfaden": " test STANDARD", "Kampagne": [CAMP_REC]},
        {"id": "recLEIT0000000002", "Leitfaden": "TEST Fremd", "Kampagne": [CAMP_REC]},
        # gleicher Name, andere Kampagne: zählt nicht
        {"id": "recLEIT0000000003", "Leitfaden": "TEST Indeed", "Kampagne": ["recANDEREKAMP0001"]},
    ]
    rules = [{"id": "recREGEL000000001", "Regel": "TEST Regel von Hand", "Kampagne": [CAMP_REC]}]
    actions = [{"id": "recAKT00000000001", "Aktion": "TEST Aktion Portal", "Kampagne": [CAMP_REC]}]
    current = {"Ziel": "TEST anderes Ziel", "Start": "2027-01-11", "Notiz": "TEST Notiz von Hand"}
    dec = _ergaenzen(kampagne=current, leitfaeden=guides, regeln=rules, aktionen=actions)
    assert dec["schreiben"] is True and dec["fall"] == "ergaenzen"
    todo = dec["anlegen"]
    assert todo["kampagne"] is None
    assert [g["Leitfaden"] for g in todo["leitfaeden"]] == ["TEST Indeed"]
    assert todo["lead_regel"]["Regel"] == "TEST_IMPORT_1 – Lead-Regel"
    assert [a["Aktion"] for a in todo["aktionen"]] == ["TEST Aktion Kampagne"]
    # Gefüllt wird nur, was in Airtable leer ist; Name, Schlüssel, Status und Notiz bleiben.
    fill = todo["fuellen"]
    assert "Ziel" not in fill and "Start" not in fill and "Notiz" not in fill
    assert not {"Kampagne", "Kampagnen-ID", "Status", "Testdaten"} & set(fill)
    assert fill["Produkt"] == f"TEST Produkt {MARKER}" and fill["Priorität"] == 3
    assert dec["notiz_eigen"] is False
    compare = dec["vergleich"]
    assert compare["kampagne"]["abweichend"] == ["Ziel"] and compare["kampagne"]["gleich"] == [
        "Start"
    ]
    assert compare["leitfaeden"] == {"fehlen": 1, "vorhanden": 1, "nur_in_airtable": 1}
    run = run_chain(dec)
    assert run["result"]["status"] == 200
    assert "Kampagne anlegen" not in run["sent"] and "Kampagne abschließen" not in run["sent"]
    update = run["sent"]["Kampagne ergänzen"][0]
    assert update["id"] == CAMP_REC and update["_op"] == "update"
    for rows in (run["sent"]["Leitfäden anlegen"], run["sent"]["Aktionen anlegen"]):
        assert all(row["Kampagne"] == [CAMP_REC] for row in rows)
    assert run["result"]["response"]["data"]["kampagne_record"] == CAMP_REC


def test_choice_in_dry_run_shows_the_additions_and_writes_nothing() -> None:
    dec = _ergaenzen(nur_pruefen=True)
    assert dec["schreiben"] is False and dec["response"]["ok"] is True
    data = dec["response"]["data"]
    assert data["fall"] == "ergaenzen" and "Kampagnen" not in data["wuerde_anlegen"]
    assert "Produkt" in data["wuerde_ergaenzen"]["Kampagnen"]
    assert data["vergleich"]["kampagne"]["leer_in_airtable"]


def test_choice_finishes_an_interrupted_import_and_replaces_only_its_own_note() -> None:
    plan = req()["plan"]
    current = {
        **plan["kampagne"],
        "Notiz": "Import unvollständig: Lauf ki-20261209-090000, Datei SHA-256 TEST.",
    }
    guides = as_airtable(plan["leitfaeden"][:1], "LEIT", Kampagne=[CAMP_REC])
    dec = _ergaenzen(kampagne=current, leitfaeden=guides)
    assert dec["schreiben"] is True and dec["notiz_eigen"] is True
    assert set(dec["anlegen"]["fuellen"]) == {"Notiz"}
    run = run_chain(dec)
    assert run["result"]["status"] == 200
    assert [g["Leitfaden"] for g in run["sent"]["Leitfäden anlegen"]] == ["TEST Indeed"]
    assert run["sent"]["Kampagne abschließen"][0]["Notiz"].startswith("Import abgeschlossen:")
    assert run["result"]["response"]["data"]["ergaenzte_felder"] == []


def test_choice_closes_the_note_when_only_the_final_step_was_missing() -> None:
    """Alles steht, nur die Notiz sagt noch „unvollständig“: Der zweite Lauf schließt sie."""
    plan = req()["plan"]
    dec = _ergaenzen(
        kampagne={**plan["kampagne"], "Notiz": "Import unvollständig: Lauf ki-TEST."},
        leitfaeden=as_airtable(plan["leitfaeden"], "LEIT", Kampagne=[CAMP_REC]),
        regeln=as_airtable([plan["lead_regel"]], "REGEL", Kampagne=[CAMP_REC]),
        aktionen=as_airtable(plan["aktionen"], "AKT", Kampagne=[CAMP_REC]),
    )
    assert dec["schreiben"] is True and dec["notiz_eigen"] is True
    run = run_chain(dec)
    assert set(run["sent"]) == {
        "Kampagne ergänzen",
        UPLOAD,
        "Kampagne abschließen",
        "Import protokollieren",
    }
    assert run["sent"]["Kampagne abschließen"][0]["Notiz"].startswith("Import abgeschlossen:")
    assert run["result"]["status"] == 200


def test_choice_with_nothing_missing_writes_nothing() -> None:
    plan = req()["plan"]
    dec = _ergaenzen(
        kampagne={
            **plan["kampagne"],
            "Notiz": "TEST Notiz",
            "Aufnahme-Datei": [{"id": "attTEST", "filename": FILE_NAME}],
        },
        leitfaeden=as_airtable(plan["leitfaeden"], "LEIT", Kampagne=[CAMP_REC]),
        regeln=as_airtable([plan["lead_regel"]], "REGEL", Kampagne=[CAMP_REC]),
        aktionen=as_airtable(plan["aktionen"], "AKT", Kampagne=[CAMP_REC]),
    )
    assert dec["schreiben"] is False and dec["response"]["data"]["nichts_zu_tun"] is True


# ---------- Entscheidung vom 2026-12-22: Datei an der Kampagne, Auslöser ----------


def test_file_is_attached_as_it_was_hashed() -> None:
    file = datei()
    run = run_chain(decide(write_req(file)), file=file)
    row = run["sent"][UPLOAD][0]
    assert row["record_id"] == rec("KAMP", 1) and row["field_id"] == FIELD
    assert row["filename"] == FILE_NAME
    text = base64.b64decode(row["file"]).decode()
    assert json.loads(text) == file
    # Derselbe Text wie im Fingerabdruck: Der SHA-256 im Protokoll passt zur Datei am Datensatz.
    assert text == json.dumps(file, ensure_ascii=False, indent=2)
    assert "JSON.stringify($('Import-Aufruf').first().json.body.datei, null, 2)" in _node(
        "Datei-Fingerabdruck"
    )
    node = _node(UPLOAD)
    assert "https://content.airtable.com/v0/appLXW1HK6fe213yO/{{ $json.record_id }}/" in node
    assert "{{ $json.field_id }}/uploadAttachment" in node


@pytest.mark.parametrize("wahl", ["neu", "ergaenzen"])
def test_without_the_attachment_field_nothing_is_written(wahl: str) -> None:
    kampagnen = None if wahl == "neu" else [_existing()]
    request_ = write_req(bei_vorhandener_kampagne="fehlendes_ergaenzen")
    dec = decide(request_, kampagnen=kampagnen, feld="")
    assert dec["schreiben"] is False and dec["response"]["ok"] is False
    assert dec["response"]["error"]["code"] == "feld_nicht_angelegt"
    assert dec["response"]["data"] == {"feld": "Kampagnen.Aufnahme-Datei"}
    # „Nur prüfen“ geht weiter und sagt, dass das Feld fehlt.
    data = decide(req(), feld="")["response"]["data"]
    assert data["wuerde_anhaengen"] == {"name": FILE_NAME, "feld_angelegt": False}


def test_embedded_field_id_is_the_one_from_the_airtable_schema() -> None:
    field = TABLES["Kampagnen"].get("Aufnahme-Datei", {"id": ""})
    assert f"const DATEI_FELD = '{field['id']}';" in code("Entscheiden")


def test_second_run_attaches_a_file_only_when_this_one_is_missing() -> None:
    same = [{"id": "attTEST", "filename": FILE_NAME}]
    dec = _ergaenzen(kampagne={"Aufnahme-Datei": same})
    assert dec["anlegen"]["datei"] is None and UPLOAD not in run_chain(dec)["sent"]
    # Eine andere Datei bleibt liegen, diese kommt dazu: Der Aufruf von Airtable ersetzt nichts.
    dec = _ergaenzen(kampagne={"Aufnahme-Datei": [{"id": "attALT", "filename": "TEST-alt.json"}]})
    assert (
        dec["anlegen"]["datei"] == FILE_NAME and "Aufnahme-Datei" not in dec["anlegen"]["fuellen"]
    )
    assert run_chain(dec)["sent"][UPLOAD][0]["record_id"] == CAMP_REC


def test_file_too_big_for_an_attachment_is_refused() -> None:
    data = datei()
    data["produkt"]["abschlussweg"] = ["angebot_per_mail"] * 200_000
    out = request({"datei": data})
    assert out["valid"] is False
    assert out["response"]["error"]["fehler"] == [{"pfad": "$", "art": "datei_zu_gross"}]


@pytest.mark.parametrize("name", ["Denis", "Adel"])
def test_denis_and_adel_may_write(name: str) -> None:
    assert request({"datei": datei(), "nur_pruefen": False, "ausgeloest_von": name})["wer"] == name


@pytest.mark.parametrize("name", ["Claude", "denis", "Denis ", "TEST Person", "", 7, ["Denis"]])
def test_nobody_else_may_write(name: Any) -> None:
    out = request({"datei": datei(), "nur_pruefen": False, "ausgeloest_von": name})
    assert out["valid"] is False
    assert out["response"]["error"]["fehler"] == [
        {
            "pfad": "anfrage.ausgeloest_von",
            "art": "wert_nicht_erlaubt",
            "erlaubt": ["Denis", "Adel"],
        }
    ]


# ---------- Schreibkette: Reihenfolge, Abbruch, Protokoll ----------


def test_write_chain_creates_everything_linked_and_closes_the_note() -> None:
    run = run_chain(decide(write_req(datei_name="TEST-kampagne.json", testdaten=True)))
    sent = run["sent"]
    camp = run["outputs"]["Kampagne anlegen"][0]["id"]
    assert sent["Kampagne anlegen"][0]["_op"] == "create"
    assert sent["Kampagne anlegen"][0]["Notiz"].startswith("Import unvollständig:")
    assert len(sent["Leitfäden anlegen"]) == 2 and len(sent["Aktionen anlegen"]) == 2
    for node in ("Leitfäden anlegen", "Lead-Regel anlegen", "Aktionen anlegen"):
        assert all(row["Kampagne"] == [camp] for row in sent[node]), node
    assert sent["Kampagne abschließen"] == [
        {"id": camp, "Notiz": sent["Kampagne abschließen"][0]["Notiz"]}
    ]
    final = sent["Kampagne abschließen"][0]["Notiz"]
    assert final.startswith("Import abgeschlossen: Lauf ki-20261210-140000")
    assert "lead_regel.rechtsgrundlage" in final and MARKER not in final
    result = run["result"]
    assert result["status"] == 200 and result["response"]["ok"] is True
    data = result["response"]["data"]
    assert data["protokoll"] is True and "fehlgeschlagen" not in data
    assert {k: len(v) for k, v in data["geschrieben"].items()} == {
        "kampagne": 1,
        "datei": 1,
        "leitfaeden": 2,
        "lead_regel": 1,
        "aktionen": 2,
        "abschluss": 1,
    }


def test_log_says_who_when_and_which_file_without_any_content() -> None:
    run = run_chain(decide(write_req(datei_name="TEST-kampagne.json", testdaten=True)))
    log = run["log"]
    assert log["Kurztext"] == "Kampagnen-Import: TEST_IMPORT_1 angelegt (Entwurf)"
    assert log["Stufe"] == "info" and log["Quelle"] == "n8n" and log["Erledigt"] is True
    assert log["Workflow"] == "StepSales – Kampagnen-Import" and log["Testdaten"] is True
    assert log["Erledigt von"] == "Kampagnen-Import" and "Ausführungs-ID" not in log
    message = json.loads(log["Meldung"])
    assert message["wer"] == "Denis"
    assert message["wann"] == "2026-12-10T13:00:00.000Z" == log["Zeit"]
    assert message["datei"] == {
        "name": "TEST-kampagne.json",
        "sha256": SHA,
        "format_version": "0.1",
    }
    assert message["kampagnen_id"] == "TEST_IMPORT_1" and message["fehlgeschlagen"] is None
    assert message["geschrieben"]["leitfaeden"] == [rec("LEIT", 1), rec("LEIT", 2)]
    # Nur Kennungen und Feldpfade: kein Text, kein Preis, kein Rabatt aus der Datei.
    text = json.dumps(log, ensure_ascii=False)
    assert MARKER not in text and "73910" not in text and "TEST Aktion" not in text
    assert set(log) <= set(TABLES["Fehler-Log"])


@pytest.mark.parametrize(
    ("node", "answers", "step", "later"),
    [
        (
            "Kampagne anlegen",
            [{"error": "x"}],
            "kampagne",
            [UPLOAD, "Leitfäden anlegen", "Lead-Regel anlegen", "Aktionen anlegen"],
        ),
        (
            UPLOAD,
            [{"error": "x"}],
            "datei",
            ["Leitfäden anlegen", "Lead-Regel anlegen", "Aktionen anlegen"],
        ),
        (
            "Leitfäden anlegen",
            [{"id": "recLEIT0000000001"}, {"message": "x", "error": {}}],
            "leitfaeden",
            ["Lead-Regel anlegen", "Aktionen anlegen"],
        ),
        (
            "Leitfäden anlegen",
            [{"id": "recLEIT0000000001"}],
            "leitfaeden",
            ["Lead-Regel anlegen", "Aktionen anlegen"],
        ),
        ("Lead-Regel anlegen", [{}], "lead_regel", ["Aktionen anlegen"]),
        ("Aktionen anlegen", [{"error": "x"}, {"id": "recAKT00000000002"}], "aktionen", []),
        ("Aktionen anlegen", [{"id": "kein-record"}, {"id": "recAKT00000000002"}], "aktionen", []),
    ],
)
def test_failed_step_stops_the_chain_and_is_reported(
    node: str, answers: list[dict[str, Any]], step: str, later: list[str]
) -> None:
    """Kein stiller halber Zustand: Antwort 500, Eintrag der Stufe error, Notiz bleibt offen."""
    run = run_chain(decide(write_req()), fail={node: answers})
    for name in [*later, "Kampagne abschließen"]:
        assert name not in run["sent"], name
    result = run["result"]
    assert result["status"] == 500 and result["response"]["ok"] is False
    assert result["response"]["error"]["code"] == "import_unvollstaendig"
    data = result["response"]["data"]
    assert data["fehlgeschlagen"] == step
    assert "fehlendes_ergaenzen" in data["aufraeumen"] and "löscht nichts" in data["aufraeumen"]
    log = run["log"]
    assert log["Stufe"] == "error" and log["Erledigt"] is False and "Erledigt von" not in log
    assert log["Kurztext"] == f"Kampagnen-Import: TEST_IMPORT_1 UNVOLLSTÄNDIG, Schritt {step}"
    message = json.loads(log["Meldung"])
    assert message["fehlgeschlagen"] == step and message["aufraeumen"] == data["aufraeumen"]
    # Was schon steht, ist mit Datensatz-ID genannt, damit man es findet.
    written = message["geschrieben"]
    if step != "kampagne":
        assert written["kampagne"] == [rec("KAMP", 1)] and message["kampagne_record"] == rec(
            "KAMP", 1
        )
    assert written[step] == [a["id"] for a in answers if str(a.get("id", "")).startswith("rec")]
    assert MARKER not in json.dumps([log, result], ensure_ascii=False)


def test_alert_workflow_picks_up_the_error_entry_of_a_broken_import() -> None:
    """Der Eintrag der Stufe error bleibt offen; der Workflow „Alert“ meldet solche Einträge."""
    run = run_chain(decide(write_req()), fail={"Lead-Regel anlegen": [{"error": "x"}]})
    alert = load_src("alert.ts")
    assert (
        "['error', 'critical'].includes(r['Stufe']) && r['Alert gesendet'] !== true"
        " && r['Erledigt'] !== true" in alert
    )
    assert run["log"]["Stufe"] == "error" and run["log"]["Erledigt"] is False


def test_failed_final_note_leaves_the_marker_and_is_reported() -> None:
    run = run_chain(decide(write_req()), fail={"Kampagne abschließen": [{"error": "x"}]})
    assert run["result"]["status"] == 500
    assert run["result"]["response"]["data"]["fehlgeschlagen"] == "abschluss"
    assert run["log"]["Stufe"] == "error"


def test_failed_fill_of_an_existing_campaign_stops_before_any_new_record() -> None:
    run = run_chain(_ergaenzen(), fail={"Kampagne ergänzen": [{"error": "x"}]})
    assert set(run["sent"]) == {"Kampagne ergänzen", "Import protokollieren"}
    assert run["result"]["status"] == 500
    assert run["result"]["response"]["data"]["fehlgeschlagen"] == "kampagne"


def test_missing_log_entry_is_named_in_the_answer() -> None:
    run = run_chain(decide(write_req()), fail={"Import protokollieren": [{"error": "x"}]})
    data = run["result"]["response"]["data"]
    assert run["result"]["status"] == 200 and data["protokoll"] is False
    assert "Notiz der Kampagne" in data["hinweis"]


def test_execution_id_goes_into_the_log_when_n8n_provides_it() -> None:
    dec = decide(write_req())
    row = lib(f"kiLogRow({js(dec)}, {{}}, {{ now_iso: 'x', execution_id: '4711' }})")
    assert row["Ausführungs-ID"] == "4711"
    assert "typeof $execution !== 'undefined'" in code("Protokoll vorbereiten")


def test_outputs_of_nodes_that_did_not_run_count_as_nothing() -> None:
    names = lib("KI_NODES")
    assert set(names.values()) == set(NODE_TABLE) | {UPLOAD}
    for name in names.values():
        assert f"name: '{name}'" in SRC, name
    out = run_node(
        LIB + "\nreturn kiOutputs($);",
        nodes={"Kampagne anlegen": [{"id": "recKAMP0000000001"}], "Leitfäden anlegen": []},
        executed={"Leitfäden anlegen": False},
    )
    assert out["kampagne_neu"] == [{"id": "recKAMP0000000001"}]
    assert out["leitfaeden"] == [] and out["aktionen"] == []


# ---------- Aufbau des Workflows ----------


def _chain() -> str:
    return SRC[SRC.index("export default") :]


def _node(name: str) -> str:
    start = SRC.index(f"name: '{name}'")
    return SRC[start : SRC.index("\n});", start)]


def test_nothing_touches_airtable_before_the_request_is_valid() -> None:
    chain = _chain()
    head = chain[: chain.index(".onTrue(")]
    assert ".add(importCall)" in head and ".to(validate)" in head and ".to(isValid" in head
    assert ".onFalse(respondBad)" in chain
    # Alles, was Airtable liest oder schreibt, hängt am „wahr“-Zweig der Prüfung.
    gate = chain.index(".to(isValid")
    for handle in (
        "fingerprint",
        "findCampaign",
        "findGuides",
        "findRules",
        "findActions",
        "decide",
    ):
        assert chain.index(handle) > gate, handle
    for name in ("Anfrage prüfen", "Anfrage gültig?", "Antwort 400", "Datei-Fingerabdruck"):
        assert "credentials:" not in _node(name), name
    assert "responseCode: 400" in _node("Antwort 400")
    assert "$(" not in code("Anfrage prüfen").split("const SCHEMA = ")[1]


def test_every_write_node_comes_after_the_write_switch() -> None:
    chain = _chain()
    gate = chain.index("shouldWrite")
    assert ".onFalse(respond)" in chain[gate:]
    for handle in (
        "createCampaign",
        "fillCampaign",
        "uploadFile",
        "createGuides",
        "createRule",
        "createActions",
        "finishCampaign",
        "writeLog",
    ):
        assert chain.index(handle) > gate, handle
    assert "leftValue: expr('{{ $json.schreiben === true }}')" in _node("Schreiben?")
    # Vor dem Schalter stehen nur Lese-Nodes.
    before = SRC[: SRC.index("const shouldWrite")]
    assert re.findall(r"resource: 'record', operation: '(\w+)'", before) == ["search"] * 4


def test_write_nodes_report_errors_instead_of_stopping_silently() -> None:
    for name in [*NODE_TABLE, UPLOAD]:
        node = _node(name)
        assert "onError: 'continueRegularOutput'" in node, name
        assert "typecast" not in node, name
    assert "ignoreFields: '_op'" in _node("Kampagne anlegen")
    assert "ignoreFields: '_op'" in _node("Kampagne ergänzen")
    for name in ("Kampagne ergänzen", "Kampagne abschließen"):
        assert "columns: ID_MATCH" in _node(name), name


def test_campaign_search_cannot_be_bent_by_the_request() -> None:
    node = _node("Kampagne suchen")
    assert "UPPER(TRIM({Kampagnen-ID}))='{{" in node
    assert ".replace(/[^A-Z0-9_]/g, '') || '-' }}'" in node
    assert "executeOnce: true" in node and "limit: 10" in node


def test_callable_days_go_into_the_lead_rule() -> None:
    """#215: Das Feld ist seit 2026-12-11 angelegt. Eine Zahl kommt in die Lead-Regel,
    eine leere Angabe wird nicht geschrieben und nicht als „nicht übernommen“ gemeldet."""
    plan = req()["plan"]
    assert "Anrufbar Tage nach Abruf" not in plan["lead_regel"]
    assert "lead_regel.anrufbar_tage_nach_abruf" not in {
        n["pfad"] for n in plan["nicht_uebernommen"]
    }
    data = datei()
    data["lead_regel"]["anrufbar_tage_nach_abruf"] = 30
    plan = req(data)["plan"]
    assert plan["lead_regel"]["Anrufbar Tage nach Abruf"] == 30
    assert "lead_regel.anrufbar_tage_nach_abruf" not in {
        n["pfad"] for n in plan["nicht_uebernommen"]
    }
