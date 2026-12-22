"""ADR-0038, Schritte B bis D (#435, #438): ``kanal_suchen``, Berufsfeld, Empfehlungsregeln und
Listenpreis des Anbieters. Alle Kanäle, Preise und Regeln sind fiktiv.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, get_args

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_n8n_workflows import _channel_nodes

from stepsales_agent.sales_agent import Berufsfeld

ROOT = Path(__file__).resolve().parents[2]
SRC = load_src("agent-tools.ts")
RESULT = extract_js(SRC, "Channels result")
OPTIONS = extract_js(SRC, "Channels: options")
RULES = "Channels: find rules"
CAMPAIGN = "recKAMPTEST00001"
TABLE_ID = "tblTESTREGELN0001"


def _run(nodes: dict) -> dict:
    return first_json(run_node(RESULT, nodes=nodes))


# --- kanal_suchen -----------------------------------------------------------------------------


def kanal(kid: str, name: str, *, vk: float | None = 400, aktiv: bool = True, **kw: Any) -> dict:
    row = {"id": kid, "Kanal": name, "Art": "Jobbörse", "Laufzeit Tage": 30, "Aktiv": aktiv}
    if vk is not None:
        row |= {"Einkauf netto": 123.45, "Listenpreis SC": 4321, "Verkaufspreis netto": vk}
    return row | kw


KATALOG = [
    kanal("recPRO", "stepboerse.de Pro", vk=900, Leistungen="dreißig Tage\nLogo"),
    kanal("recPLUS", "stepboerse.de Pro Plus", vk=1200),
    kanal("recCAMPUS", "stepboerse.de Pro Campus", vk=219, aktiv=False),
    kanal("recKLEIN", "Kleinmarkt + Suche", vk=200, Aliasse="Bay Kleinmarkt\n- Kleinanzeiger"),
    kanal("recXIN", "XINO", aktiv=False),
    kanal("recAMT", "Jobbörse der Behörde", vk=None, Aliasse="Arbeitsbehörde\nBA"),
    kanal("recSTADT", "deinestadt.de", aktiv=False),
    kanal(
        "recBUNDLE",
        "Bundle Regional I",
        vk=700,
        Art="Bundle",
        Bestandteile=["recSTADT", "recKLEIN"],
    ),
    kanal("recMUE", "Münchner Stellenmarkt", vk=300, Art="Regional"),
    kanal("recPFL", "pflegestellen.net", aktiv=False, Alternative=["recPLUS"]),
    kanal("recITX", "Italienische Jobs", vk=50, aktiv=False),
]


def suche(begriff: Any, katalog: list | None = None, cfg: dict | None = None, **args: Any) -> dict:
    nodes = _channel_nodes({"suchbegriff": begriff, **args})
    nodes["Validate request"][0]["tool"] = "kanal_suchen"
    del nodes["List active channels"]  # läuft auf diesem Weg nicht
    nodes["Search: list catalog"] = KATALOG if katalog is None else katalog
    nodes["Load config"] = config_rows(**(cfg or {}))
    return _run(nodes)


def ids(data: dict) -> list[str]:
    """Namen → IDs, weil nicht anbietbare Treffer nur den Namen tragen."""
    by_name = {r["Kanal"]: r["id"] for r in KATALOG}
    return [by_name[t["name"]] for t in data["data"]["treffer"]]


@pytest.mark.parametrize(
    ("frage", "erster"),
    [
        ("stepboerse.de Pro", "recPRO"),
        ("Stepbörse Pro", "recPRO"),
        ("Step Börse Pro", "recPRO"),
        ("STEPBOERSE PRO PLUS", "recPLUS"),
        ("stepboerse pro-plus", "recPLUS"),
        ("Pro Plus", "recPLUS"),
        ("Stepboerse", "recPRO"),
        ("Stepboerse Punkt de", "recPRO"),
        ("Stebboerse", "recPRO"),  # Tippfehler
        ("Pro Campus", "recCAMPUS"),
        ("Bay Kleinmarkt", "recKLEIN"),  # alter Name als Alias
        ("Kleinanzeiger", "recKLEIN"),
        ("Kleinanzeigr", "recKLEIN"),
        ("kleinmarkt", "recKLEIN"),
        ("Xino", "recXIN"),
        ("x i n o", "recXIN"),
        ("Arbeitsbehoerde", "recAMT"),
        ("BA", "recAMT"),
        ("Deine Stadt", "recSTADT"),
        ("deinestat", "recSTADT"),
        ("Muenchner Stellenmarkt", "recMUE"),
        ("Bundle Regional", "recBUNDLE"),
        ("Pflegestellen", "recPFL"),
    ],
)
def test_search_finds_names_aliases_and_typos(frage: str, erster: str) -> None:
    data = suche(frage)
    assert data["ok"] is True and data["data"]["gefunden"] is True, data
    assert ids(data)[0] == erster


@pytest.mark.parametrize("frage", ["IT", "Xina", "AB", "Monsterportal", "Steppe"])
def test_search_does_not_guess(frage: str) -> None:
    """Unter 5 Zeichen nie unscharf; „IT“ trifft nicht „Italienische Jobs“."""
    data = suche(frage)["data"]
    assert data["gefunden"] is False and data["treffer"] == []
    assert data["alternative"]["kanal_id"] and "Nicht im Angebot" in data["hint"]


def test_offerable_hit_carries_offer_data() -> None:
    hit = suche("stepboerse pro")["data"]["treffer"][0]
    assert hit["anbietbar"] is True
    assert (hit["kanal_id"], hit["preis_netto"], hit["laufzeit_tage"]) == ("recPRO", 900, 30)
    assert hit["leistungen"] == ["dreißig Tage", "Logo"]
    assert hit["aussagen"] == [] and hit["aktion"] is None and hit["enthalten_in"] == []
    assert "bestandteile" not in hit


def test_offerable_first_within_same_rank_and_at_most_three() -> None:
    data = suche("Stepboerse")
    assert ids(data) == ["recPRO", "recPLUS", "recCAMPUS"]
    assert data["data"]["alternative"] is None
    many = [kanal(f"recM{i}", f"Portal {i}", vk=200 + i) for i in range(6)]
    assert len(suche("Portal", many)["data"]["treffer"]) == 3


def test_not_offerable_hit_has_name_only_and_an_alternative() -> None:
    data = suche("Xino")["data"]
    assert data["treffer"] == [{"name": "XINO", "anbietbar": False, "enthalten_in": []}]
    assert data["alternative"]["kanal_id"] == "recKLEIN"  # günstigster ohne weitere Angaben
    assert data["hint"].startswith("Nicht im Angebot.")


def test_maintained_alternative_wins_if_offerable() -> None:
    assert suche("Pflegestellen")["data"]["alternative"]["kanal_id"] == "recPLUS"
    katalog = [dict(r, Aktiv=r["Aktiv"] and r["id"] != "recPLUS") for r in KATALOG]
    assert suche("Pflegestellen", katalog)["data"]["alternative"]["kanal_id"] == "recKLEIN"


def test_bundle_is_named_instead_of_an_alternative() -> None:
    data = suche("deinestadt")["data"]
    assert data["treffer"][0]["enthalten_in"] == [
        {"kanal_id": "recBUNDLE", "name": "Bundle Regional I", "preis_netto": 700}
    ]
    assert data["alternative"] is None and "Bundle" in data["hint"]
    bundle = suche("Bundle Regional I")["data"]["treffer"][0]
    assert bundle["bestandteile"] == ["deinestadt.de", "Kleinmarkt + Suche"]


def test_first_hit_not_offerable_but_another_is() -> None:
    katalog = [kanal("recA", "Portal", aktiv=False), kanal("recB", "Portal Plus")]
    data = suche("Portal", katalog)["data"]
    assert [t["anbietbar"] for t in data["treffer"]] == [False, True]
    assert data["alternative"] is None and "erste Treffer ist nicht im Angebot" in data["hint"]


def test_similar_name_asks_first() -> None:
    assert "erst nachfragen" in suche("Stebboerse")["data"]["hint"]
    assert "erst nachfragen" not in suche("Stepboerse")["data"]["hint"]


@pytest.mark.parametrize("frage", ["", " x ", None, "a" * 81, "...", ".de"])
def test_invalid_query(frage: Any) -> None:
    assert suche(frage)["error"]["code"] == "invalid_query"


def test_no_offerable_channel_at_all() -> None:
    assert suche("Xino", [kanal("recXIN", "XINO", aktiv=False)])["error"]["code"] == "no_channels"


def test_search_works_without_the_new_fields() -> None:
    """Stand heute: keine Aliasse, Bestandteile, Alternative, Berufsfelder, Region, Gebiet."""
    neu = {"Aliasse", "Bestandteile", "Alternative", "Berufsfelder", "Region", "Gebiet"}
    heute = [{k: v for k, v in r.items() if k not in neu} for r in KATALOG]
    assert suche("Stepbörse Pro", heute)["data"]["treffer"][0]["kanal_id"] == "recPRO"
    nein = suche("deinestadt", heute, berufsfeld="handwerk_bau", region="Köln")["data"]
    assert nein["treffer"][0]["enthalten_in"] == [] and nein["alternative"]


# --- Preise -----------------------------------------------------------------------------------


@pytest.mark.parametrize("schalter", [None, "", "false", "true"])
def test_purchase_price_never_leaves(schalter: str | None) -> None:
    cfg = {} if schalter is None else {"kanal_listenpreis_nennen": schalter}
    out = [suche(f, cfg=cfg) for f in ("Stepboerse", "Pro Campus", "deinestadt", "gibtsnicht")]
    nodes = _channel_nodes({"branche": "Büro", "region": "Nürnberg"})
    nodes["Load config"] = config_rows(**cfg)
    for row in nodes["List active channels"]:
        row["Einkauf netto"] = 123.45 if row.get("Verkaufspreis netto", 0) >= 123.45 else 0
    out.append(_run(nodes))
    text = json.dumps(out, ensure_ascii=False)
    assert "123.45" not in text and "Einkauf" not in text and "Listenpreis SC" not in text
    # nicht anbietbar: überhaupt kein Preis, auch nicht mit Schalter
    assert out[1]["data"]["treffer"][0] == {
        "name": "stepboerse.de Pro Campus",
        "anbietbar": False,
        "enthalten_in": [],
    }
    if schalter != "true":
        assert "listenpreis" not in text and "ersparnis" not in text


def _preis(vk: float, lp: float, schalter: str = "true") -> dict:
    row = {"Einkauf netto": 50, "Listenpreis SC": lp, "Verkaufspreis netto": vk}
    data = suche("Testportal", [kanal("recT", "Testportal") | row], {SCHALTER: schalter})
    return data["data"]["treffer"][0]


SCHALTER = "kanal_listenpreis_nennen"


def test_list_price_and_saving_only_with_switch() -> None:
    hit = _preis(900, 1200)
    assert (hit["listenpreis_anbieter_netto"], hit["ersparnis_prozent"]) == (1200, 25)
    assert _preis(1000, 1500)["ersparnis_prozent"] == 33  # abgerundet
    for aus in ("", "false", "1", "ja"):
        assert "ersparnis_prozent" not in _preis(900, 1200, aus)
        assert "listenpreis_anbieter_netto" not in _preis(900, 1200, aus)


@pytest.mark.parametrize("lp", [900, 800, 903])
def test_no_saving_but_still_offered_when_not_cheaper(lp: float) -> None:
    """Entscheidung Denis (2026-12-22): keine Sperre über dem Listenpreis; unter 1 % keine Zahl."""
    hit = _preis(900, lp)
    assert hit["anbietbar"] is True and hit["preis_netto"] == 900
    assert "listenpreis_anbieter_netto" not in hit and "ersparnis_prozent" not in hit


# --- Berufsfeld und Empfehlungsregeln -----------------------------------------------------------


def regel(rid: str = "recR1", **kw: Any) -> dict:
    return {
        "id": rid,
        "Regel": "TEST Pflege",
        "Berufsfeld": "pflege_soziales",
        "Region": "egal",
        "Dringlichkeit": "egal",
        "Kanal 1": ["recK4"],
        "Kanal 2": ["recK1"],
        "Begründung": "TEST Begründung.",
        "Aktiv": True,
        "Priorität": 1,
    } | kw


def empfehlen(rules: list | None = None, felder: dict | None = None, **args: Any) -> dict:
    base = {"branche": "Büro", "region": "Köln", "berufsfeld": "pflege_soziales"}
    nodes = _channel_nodes(base | args)
    nodes["Get lead"][0]["Kampagne"] = [CAMPAIGN]
    for row in nodes["List active channels"]:
        row.update((felder or {}).get(row["id"], {}))
    if rules is not None:
        nodes[RULES] = rules
    data = _run(nodes)
    assert data["ok"] is True, data
    return data["data"]


def order(data: dict) -> list[str]:
    return [k["kanal_id"] for k in data["kanaele"]]


def test_without_rules_and_fields_same_as_before() -> None:
    ohne = empfehlen(berufsfeld=None)
    assert order(ohne) == ["recK1", "recK4", "recK2"] and ohne["regel"] is None
    assert empfehlen() == ohne  # berufsfeld ohne gepflegte Felder ändert nichts
    assert empfehlen(rules=[]) == ohne
    assert empfehlen(rules=[{"error": "Could not find table"}]) == ohne


def test_rule_sets_order_reason_and_name() -> None:
    data = empfehlen([regel()])
    assert order(data) == ["recK4", "recK1", "recK2"] and data["regel"] == "TEST Pflege"
    assert data["kanaele"][0]["warum"] == "TEST Begründung."
    assert data["kanaele"][1]["warum"] == "Bürokräfte und kaufmännische Stellen."


def test_reason_belongs_to_first_channel_only() -> None:
    """Fällt Kanal 1 weg, darf seine Begründung nicht an Kanal 2 hängen."""
    data = empfehlen([regel(**{"Kanal 1": ["recK5"]})])  # K5: kein Preis, nicht anbietbar
    assert order(data)[0] == "recK1" and data["regel"] == "TEST Pflege"
    assert "TEST Begründung." not in json.dumps(data, ensure_ascii=False)


def test_rule_channel_over_budget_is_dropped() -> None:
    data = empfehlen([regel(**{"Kanal 1": ["recK1"], "Kanal 2": []})], budget=500)
    assert "recK1" not in order(data) and data["regel"] is None


@pytest.mark.parametrize(
    "changes",
    [
        {"Aktiv": False},
        {"Aktiv": None},
        {"Regel": " "},
        {"Berufsfeld": "it"},
        {"Berufsfeld": None},  # halb ausgefüllt gilt nicht für alle Stellen
        {"Berufsfeld": "unbekannt"},
        {"Region": "bundesweit"},
        {"Dringlichkeit": "hoch"},
        {"Budget bis": 1000},  # kein Budget genannt
        {"Kampagne": ["recANDEREKAMP0001"]},
    ],
)
def test_rule_that_does_not_fit_is_ignored(changes: dict) -> None:
    assert empfehlen([regel(**changes)]) == empfehlen()


@pytest.mark.parametrize(
    ("changes", "args"),
    [
        ({"Berufsfeld": "alle"}, {"berufsfeld": None}),
        ({"Berufsfeld": "alle"}, {"berufsfeld": "gibt_es_nicht"}),
        ({"Region": "regional"}, {}),
        ({"Region": "bundesweit"}, {"region": "bundesweit"}),
        ({"Region": "bundesweit"}, {"region": "Deutschland"}),
        ({"Dringlichkeit": "hoch"}, {"dringlichkeit": "hoch"}),
        ({"Budget bis": 1000}, {"budget": 1000}),
        ({"Kampagne": [CAMPAIGN]}, {}),
        ({"Region": None, "Dringlichkeit": None}, {}),
    ],
)
def test_rule_that_fits_wins(changes: dict, args: dict) -> None:
    assert empfehlen([regel(**changes)], **args)["regel"] == "TEST Pflege"


def test_most_specific_rule_wins_then_campaign_priority_name() -> None:
    def win(*rules: dict) -> str:
        return empfehlen(list(rules))["regel"]

    alle = regel(Regel="alle", Berufsfeld="alle", Priorität=0)
    genau = regel(Regel="genau", Region="regional", Priorität=9)
    kamp = regel(Regel="kampagne", Kampagne=[CAMPAIGN], Priorität=5)
    assert win(alle, regel(), genau) == "genau"
    assert win(regel(), kamp) == "kampagne"
    assert win(regel(Regel="b", Priorität=2), regel(Regel="c", Priorität=1)) == "c"
    assert win(regel(Regel="b"), regel(Regel="a")) == "a"


def test_occupation_field_ranks_strong_and_all_weak() -> None:
    felder = {
        "recK4": {"Berufsfelder": ["alle"]},
        "recK2": {"Berufsfelder": ["it", "pflege_soziales"]},
    }
    assert order(empfehlen(felder=felder, branche="x")) == ["recK2", "recK4", "recK1"]
    assert order(empfehlen(felder=felder, branche="x", berufsfeld=None))[0] == "recK4"


def test_area_field_makes_regional_channel_match() -> None:
    assert "recK3" not in order(empfehlen(region="Bamberg"))
    felder = {"recK3": {"Region": "regional", "Gebiet": "Nürnberg, Fürth, Bamberg"}}
    assert order(empfehlen(felder=felder, region="Bamberg", branche="x"))[0] == "recK3"


def test_search_alternative_uses_rules_without_urgency() -> None:
    nodes = _channel_nodes({"suchbegriff": "gibtsnicht", "berufsfeld": "pflege_soziales"})
    nodes["Validate request"][0]["tool"] = "kanal_suchen"
    nodes["Search: list catalog"] = KATALOG
    rule = regel(**{"Kanal 1": ["recPLUS"], "Kanal 2": []})
    nodes[RULES] = [rule]
    alt = _run(nodes)["data"]["alternative"]
    assert (alt["kanal_id"], alt["warum"]) == ("recPLUS", "TEST Begründung.")
    nodes[RULES] = [rule | {"Dringlichkeit": "mittel"}]
    assert _run(nodes)["data"]["alternative"]["kanal_id"] == "recKLEIN"


# --- Quelltext: fehlende Tabelle und Felder -----------------------------------------------------


@pytest.mark.parametrize(
    ("wert", "ready"),
    [
        (None, False),
        ("", False),
        ("Empfehlungsregeln", False),
        ("tblkurz", False),
        (TABLE_ID, True),
    ],
)
def test_rules_table_is_only_read_with_a_valid_id(wert: str | None, ready: bool) -> None:
    nodes = _channel_nodes({})
    nodes["Load config"] = config_rows(**({"empfehlungsregeln_tabelle": wert} if wert else {}))
    out = first_json(run_node(OPTIONS, nodes=nodes))
    assert out == {"_regeln": ready, "regeln_tabelle": wert if ready else ""}


def _block(node: str) -> str:
    text = SRC[SRC.index(f"name: '{node}'") :]
    return text[: text.index("credentials:")]


def test_nodes_cannot_fail_on_missing_fields_or_table() -> None:
    for node in ("List active channels", "Search: list catalog", RULES):
        assert "fields:" not in _block(node), node
    assert "filterByFormula" not in _block("Search: list catalog")
    assert "onError: 'continueRegularOutput'" in _block(RULES)
    # keine erfundene Tabellen-ID
    const = next(line for line in SRC.splitlines() if line.startswith("const T_REGELN"))
    assert "regeln_tabelle" in const and not re.search(r"tbl[A-Za-z0-9]{14}", const)


def test_wiring() -> None:
    chain = re.sub(r"\s+", "", SRC[SRC.index("export default workflow") :])
    assert ".onCase(9,searchCatalog.to(channelsFindStatements))" in chain
    assert (
        "channelsOptions.to(channelsRulesReady.onTrue(channelsFindRules.to(channelsResult" in chain
    )
    assert ".onFalse(channelsResult)" in chain
    # Nodes, die auf einem Weg nicht laufen, nur über rowsIf lesen (sonst Fehler in n8n)
    for node in ("Channels: find actions", RULES):
        assert f"rowsIf('{node}')" in RESULT and f" rows('{node}')" not in RESULT


def test_occupation_fields_are_the_same_everywhere() -> None:
    agent = list(get_args(Berufsfeld))
    assert len(agent) == 13
    code = re.search(r"const BERUFSFELDER = \[([^\]]*)\]", SRC).group(1)
    assert re.findall(r"'(\w+)'", code) == agent
    schema = (ROOT / "airtable" / "schema.md").read_text(encoding="utf-8")
    row = next(line for line in schema.splitlines() if line.startswith("| Berufsfelder |"))
    assert re.findall(r"`(\w+)`", row.split("Werte:")[1]) == [*agent, "alle"]
    adr = (ROOT / "docs/adr/0038-wissensdatenbank-kanaele.md").read_text(encoding="utf-8")
    line = next(x for x in adr.splitlines() if x.startswith("`pflege_soziales` ·"))
    assert re.findall(r"`(\w+)`", line) == agent


def test_contract_names_tool_and_keys() -> None:
    contract = (ROOT / "docs/contracts/tools-webhook.md").read_text(encoding="utf-8")
    row = next(x for x in contract.splitlines() if x.startswith("| kanal_suchen |"))
    for key in ("suchbegriff", "gefunden", "treffer", "enthalten_in", "alternative", "hint"):
        assert key in row, key
    for key in ("invalid_query", "listenpreis_anbieter_netto", "ersparnis_prozent"):
        assert key in contract, key
