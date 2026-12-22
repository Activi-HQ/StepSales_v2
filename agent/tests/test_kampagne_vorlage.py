"""Kampagnen-Aufnahme (#244): Die Vorlage erfüllt das Schema, und das Schema lehnt Gefährliches ab.

Bewusst ohne Zusatzpaket: Der kleine Prüfer unten kann nur die Schlüsselwörter, die
``docs/kampagnen/kampagne.schema.json`` benutzt. Ein unbekanntes Schlüsselwort lässt den Test
scheitern.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import load_src

from stepsales_agent.campaign import ITEM_MAX, LIST_MAX, NAME_MAX, TEXT_MAX

DIR = Path(__file__).resolve().parents[2] / "docs" / "kampagnen"
SCHEMA = json.loads((DIR / "kampagne.schema.json").read_text(encoding="utf-8"))
TEMPLATE = json.loads((DIR / "kampagne.vorlage.json").read_text(encoding="utf-8"))

KNOWN = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "const", "enum", "anyOf",
    "required", "properties", "additionalProperties", "items", "minItems", "maxItems",
    "minLength", "maxLength", "minimum", "maximum", "pattern",
}  # fmt: skip
TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "null": (type(None),),
}


def _is_type(value: Any, name: str) -> bool:
    if name in ("integer", "number") and isinstance(value, bool):
        return False
    if name == "integer" and isinstance(value, float):
        return value.is_integer()
    return isinstance(value, TYPES[name])


ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
# Rufnummer mit oder ohne Leerzeichen, Klammern, Schräg- und Bindestriche: beginnt mit ``+``,
# ``00`` oder einer ``0`` am Wortanfang oder nach einer Klammer und hat mindestens sieben Ziffern.
PHONE_LIKE = re.compile(r"(?:\+|\b00|(?<![\w-])\(?0)(?:[\s\-/().]*\d){6,}")


def phone_like(text: str) -> list[str]:
    """Stellen, die wie eine Rufnummer aussehen; ISO-Daten zählen nicht."""
    return PHONE_LIKE.findall(ISO_DATE.sub(" ", text))


def unknown_keywords(schema: dict[str, Any]) -> set[str]:
    """Alle Schlüsselwörter im ganzen Schema, die ``errors`` nicht auswertet."""
    found = set(schema) - KNOWN
    for early in ("$ref", "anyOf"):  # dort kehrt ``errors`` früh zurück
        if early in schema:
            found |= set(schema) - {early, "title", "description"}
            break
    for name in ("properties", "$defs"):
        for sub in schema.get(name, {}).values():
            found |= unknown_keywords(sub)
    for sub in schema.get("anyOf", []):
        found |= unknown_keywords(sub)
    if isinstance(schema.get("items"), dict):
        found |= unknown_keywords(schema["items"])
    return found


def _same(a: Any, b: Any) -> bool:
    """Gleichheit wie in JSON: ``0`` ist nicht ``false``, ``1`` ist nicht ``true``."""
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def errors(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    unknown = set(schema) - KNOWN
    assert not unknown, f"Schlüsselwort im Schema nicht geprüft: {unknown}"
    if "$ref" in schema:
        return errors(value, SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]], path)
    if "anyOf" in schema:
        if all(errors(value, option, path) for option in schema["anyOf"]):
            return [f"{path}: passt zu keiner Variante"]
        return []
    out: list[str] = []
    if "const" in schema and not _same(value, schema["const"]):
        out.append(f"{path}: muss {schema['const']!r} sein")
    if "enum" in schema and not any(_same(value, allowed) for allowed in schema["enum"]):
        out.append(f"{path}: {value!r} nicht erlaubt")
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, n) for n in names):
            return [*out, f"{path}: Typ {type(value).__name__} statt {names}"]
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10**9):
            out.append(f"{path}: Länge {len(value)}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            out.append(f"{path}: Muster passt nicht")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < schema.get("minimum", value) or value > schema.get("maximum", value):
            out.append(f"{path}: Wert {value} außerhalb der Grenzen")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10**9):
            out.append(f"{path}: Anzahl {len(value)}")
        for i, item in enumerate(value):
            out += errors(item, schema.get("items", {}), f"{path}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        out += [f"{path}.{k}: fehlt" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            out += [f"{path}.{k}: unbekanntes Feld" for k in value if k not in props]
        for key, sub in props.items():
            if key in value:
                out += errors(value[key], sub, f"{path}.{key}")
    return out


def test_schema_uses_only_keywords_the_checker_knows() -> None:
    """Auch dort, wo die Vorlage nicht hinkommt: leere Listen, weitere ``anyOf``-Varianten."""
    assert unknown_keywords(SCHEMA) == set()
    hidden = {"type": "array", "items": {"type": "string", "format": "date"}}
    assert errors([], hidden) == []  # die leere Liste erreicht ``items`` nicht
    assert unknown_keywords(hidden) == {"format"}
    assert unknown_keywords({"anyOf": [{"type": "null"}, {"not": {}}]}) == {"not"}
    assert unknown_keywords({"$defs": {"x": {"properties": {"y": {"oneOf": []}}}}}) == {"oneOf"}
    # neben ``$ref`` und ``anyOf`` wertet ``errors`` nichts weiter aus
    assert unknown_keywords({"$ref": "#/$defs/datum", "minLength": 3}) == {"minLength"}
    assert unknown_keywords({"anyOf": [{"type": "null"}], "type": "string"}) == {"type"}


def test_template_matches_schema() -> None:
    assert errors(TEMPLATE, SCHEMA) == []


def test_every_object_is_closed_and_fully_required() -> None:
    """Jedes Objekt verbietet unbekannte Felder und verlangt alle bekannten Felder."""

    def walk(schema: dict[str, Any], path: str) -> None:
        if schema.get("type") == "object":
            assert schema.get("additionalProperties") is False, path
            assert sorted(schema.get("required", [])) == sorted(schema.get("properties", {})), path
        for key, sub in schema.get("properties", {}).items():
            walk(sub, f"{path}.{key}")
        if isinstance(schema.get("items"), dict):
            walk(schema["items"], f"{path}[]")
        for i, sub in enumerate(schema.get("anyOf", [])):
            walk(sub, f"{path}|{i}")

    walk(SCHEMA, "$")
    for name, sub in SCHEMA["$defs"].items():
        walk(sub, f"$defs.{name}")


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("kampagne", "status"), "Aktiv"),  # Import legt nie eine aktive Kampagne an
        (("lead_regel", "scraping", "aktiv"), True),  # Import startet nie ein Scraping
        (("lead_regel", "scraping", "aktiv"), 0),  # 0 ist in JSON nicht false
        (("mails", "eigene_vorlagen"), 1),  # 1 ist in JSON nicht true
        (("auftritt", "anzeigenummer"), "030 1234567"),  # nur E.164
        (("aktionen", 0, "prozent"), 120),
        (("kampagne", "start"), "11.01.2027"),
        (("leitfaeden",), []),  # ohne Leitfaden keine Kampagne
        (("kampagne", "id"), "klein geschrieben"),
    ],
)
def test_schema_rejects(path: tuple[Any, ...], value: Any) -> None:
    data = copy.deepcopy(TEMPLATE)
    target = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    assert errors(data, SCHEMA), path


def test_whole_number_decimals_count_as_integer() -> None:
    """JSON kennt nur „Zahl“: ``1.0`` ist eine ganze Zahl, ``1.5`` nicht."""
    data = copy.deepcopy(TEMPLATE)
    data["kampagne"]["prioritaet"] = 1.0
    assert errors(data, SCHEMA) == []
    data["kampagne"]["prioritaet"] = 1.5
    assert errors(data, SCHEMA)


def test_schema_rejects_unknown_and_missing_fields() -> None:
    extra = copy.deepcopy(TEMPLATE)
    extra["auftritt"]["bankverbindung"] = "nie hier"
    assert errors(extra, SCHEMA)
    missing = copy.deepcopy(TEMPLATE)
    del missing["tests"]["freigabe_durch"]
    assert errors(missing, SCHEMA)


def test_template_holds_no_real_contact_data() -> None:
    """Die Vorlage ist fiktiv: keine Rufnummer, keine Mail-Adresse (AGENTS.md §7)."""
    text = json.dumps(TEMPLATE, ensure_ascii=False)
    assert "@" not in text
    assert phone_like(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "+4930123456",
        "+49 30 1234567",
        "0049 (30) 123 45 67",
        "030 / 123 45 67",
        "(030) 1234-567",
        "Rückruf unter 0171-1234567 erbeten",
        "+1 415 555 0100",
    ],
)
def test_phone_check_finds_formatted_numbers(text: str) -> None:
    assert phone_like(text), text


@pytest.mark.parametrize(
    "text",
    ["2027-01-11", "von 2027-01-11 bis 2027-01-31", "10 bis 249 Mitarbeitende", "0 bis 30 Tage"],
)
def test_phone_check_ignores_dates_and_plain_numbers(text: str) -> None:
    assert phone_like(text) == [], text


SKILL = (
    Path(__file__).resolve().parents[2]
    / ".claude"
    / "skills"
    / "stepsales-neue-kampagne"
    / "SKILL.md"
).read_text(encoding="utf-8")


def _schema_values(node: Any, key: str) -> list[Any]:
    found: list[Any] = []
    if isinstance(node, dict):
        if key in node:
            found.append(node[key])
        for value in node.values():
            found += _schema_values(value, key)
    elif isinstance(node, list):
        for value in node:
            found += _schema_values(value, key)
    return found


def test_skill_names_every_pattern_of_the_schema() -> None:
    """#240: Außerhalb des Repos fehlt das Schema; jedes Muster muss im Skill stehen."""
    missing = [p for p in _schema_values(SCHEMA, "pattern") if f"`{p}`" not in SKILL]
    assert not missing, f"Muster fehlen im Skill stepsales-neue-kampagne: {missing}"


def _limit(path: str) -> dict[str, Any]:
    """Teilschema zu einem Pfad wie ``leitfaeden[].fragen``, mit aufgelöstem ``$ref``."""
    node: dict[str, Any] = SCHEMA
    for key in path.replace("[]", ".[]").split("."):
        node = node["items"] if key == "[]" else node["properties"][key]
        if "$ref" in node:
            node = SCHEMA["$defs"][node["$ref"].rsplit("/", 1)[1]]
    return node


TEXTS = (
    "produkt.beschreibung",
    "kampagne.ziel",
    "leitfaeden[].ziel",
    "leitfaeden[].einstieg",
    "leitfaeden[].positionierung",
    "inbound.bezug",
    "aktionen[].info_fuer_agentin",
)
LISTS = ("leitfaeden[].fragen", "leitfaeden[].verboten", "inbound.hinweise")


def test_schema_allows_nothing_the_agent_would_reject() -> None:
    """#661: Was die Datei erlaubt, nimmt auch der Agent an (``campaign.py``)."""
    for path in TEXTS:
        assert _limit(path)["maxLength"] <= TEXT_MAX, path
    for path in ("kampagne.name", "leitfaeden[].name"):
        assert _limit(path)["maxLength"] == NAME_MAX, path
    for path in LISTS:
        node = _limit(path)
        assert (node["maxItems"], node["items"]["maxLength"]) == (LIST_MAX, ITEM_MAX), path
    # Ein Einwand steht mit seiner Antwort in einer Zeile; die Summe prüft der Import.
    assert _limit("leitfaeden[].einwaende")["maxItems"] == LIST_MAX
    for part in ("einwand", "antwort"):
        assert _limit(f"leitfaeden[].einwaende[].{part}")["maxLength"] == ITEM_MAX - len("x => ")


@pytest.mark.parametrize("name", ["dispatcher.ts", "inbound.ts", "tagesbericht.ts"])
def test_workflows_apply_the_limits_of_the_agent(name: str) -> None:
    """#661: Die Kopien der Prüfung in n8n haben dieselben Zahlen wie ``campaign.py``."""
    src = load_src(name)
    assert f"l.length <= {LIST_MAX} && l.every((x) => x.length <= {ITEM_MAX})" in src
    limits = dict(re.findall(r"okText\(\w+\['([^']+)'\], (\d+), \w+\)", src))
    assert limits == {
        "Leitfaden": str(NAME_MAX),
        "Kampagne": str(NAME_MAX),
        **dict.fromkeys(
            ("Ziel", "Einstieg", "Positionierung", "Produkt", "Info für die Agentin"),
            str(TEXT_MAX),
        ),
    }
    if name == "inbound.ts":
        assert (
            f"(k.inbound_bezug || '').length <= {TEXT_MAX} && k.inbound_hinweise.length <= "
            f"{LIST_MAX} && k.inbound_hinweise.every((x) => x.length <= {ITEM_MAX})" in src
        )


def test_skill_and_checklist_name_the_limits_of_the_schema() -> None:
    checklist = (DIR / "AUFNAHME.md").read_text(encoding="utf-8")
    for text in (SKILL, checklist):
        rows = [line for line in text.splitlines() if line.startswith("- `")]
        for path in TEXTS:
            pattern = (
                re.escape(f"`{path}`") + f"[^:]*: höchstens {_limit(path)['maxLength']} Zeichen"
            )
            assert any(re.search(pattern, row) for row in rows), path
        for path in LISTS:
            want = f"höchstens {LIST_MAX} Einträge zu je {ITEM_MAX} Zeichen"
            assert any(f"`{path}`" in row and want in row for row in rows), path
        want = (
            f"`leitfaeden[].einwaende`: höchstens {LIST_MAX} Einträge; Einwand und Antwort "
            f"zusammen höchstens {ITEM_MAX - len(' => ')} Zeichen"
        )
        assert any(want in row for row in rows)


def _object_schemas(schema: dict[str, Any]) -> list[dict[str, Any]]:
    """Objekt-Schemas hinter ``$ref`` und ``anyOf`` (z. B. „Objekt oder leer“)."""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        return _object_schemas(SCHEMA["$defs"][name])
    if "anyOf" in schema:
        return [o for part in schema["anyOf"] for o in _object_schemas(part)]
    return [schema] if "properties" in schema else []


def _items_schema(schema: dict[str, Any]) -> dict[str, Any] | None:
    if "$ref" in schema:
        return _items_schema(SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]])
    for part in schema.get("anyOf", []):
        if (found := _items_schema(part)) is not None:
            return found
    return schema.get("items")


def _field_mismatches(node: Any, schema: dict[str, Any], path: str = "") -> list[str]:
    """Jedes Objekt, auch jeder Listeneintrag, hat genau die Felder aus dem Schema."""
    problems: list[str] = []
    if isinstance(node, dict):
        objects = _object_schemas(schema)
        if not objects:
            return [f"{path or '/'}: Objekt, das Schema erwartet keins"]
        matching = [o for o in objects if set(o["properties"]) == set(node)]
        props = (matching or objects)[0]["properties"]
        if set(node) != set(props):
            problems.append(
                f"{path or '/'}: fehlt {sorted(set(props) - set(node))}, "
                f"zu viel {sorted(set(node) - set(props))}"
            )
        for key in set(node) & set(props):
            problems += _field_mismatches(node[key], props[key], f"{path}/{key}")
    elif isinstance(node, list):
        items = _items_schema(schema)
        for index, item in enumerate(node):
            if items is not None:
                problems += _field_mismatches(item, items, f"{path}[{index}]")
    return problems


def test_skill_template_has_exactly_the_schema_fields() -> None:
    """Der JSON-Block unter „Aufbau der Datei“ im Skill hat in jedem Objekt die Schema-Felder."""
    block = SKILL.split("## Aufbau der Datei", 1)[1].split("```json", 1)[1].split("```", 1)[0]
    assert _field_mismatches(json.loads(block), SCHEMA) == []


def test_field_check_finds_extra_field_in_later_list_item() -> None:
    """Der Feldvergleich prüft auch den zweiten Listeneintrag (Hinweis Graphify, PR #400)."""
    template = copy.deepcopy(TEMPLATE)
    second = copy.deepcopy(template["leitfaeden"][0])
    second["unbekannt"] = 1
    template["leitfaeden"].append(second)
    assert _field_mismatches(TEMPLATE, SCHEMA) == []
    assert any("leitfaeden[1]" in p for p in _field_mismatches(template, SCHEMA))


def test_field_check_accepts_any_object_variant() -> None:
    """Bei mehreren Objekt-Varianten in ``anyOf`` zählt die passende (Hinweis Graphify, PR #400)."""
    schema = {
        "anyOf": [
            {"type": "object", "properties": {"a": {"type": "string"}}},
            {"type": "object", "properties": {"b": {"type": "string"}}},
        ]
    }
    assert _field_mismatches({"b": "x"}, schema) == []
    assert _field_mismatches({"c": "x"}, schema) != []
