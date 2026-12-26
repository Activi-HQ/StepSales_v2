"""Löschfrist Leads (#154): Frist aus Config, Kunden geschützt, DNC behält die Nummer.

#257: TheirStack-Datensatz und Hiring-Team der verknüpften Anzeige werden mit geleert.
#257, Nachzug (Entscheidung des Owners vom 2026-12-10, 16:24 Uhr): Der Lauf liest den Inhalt der
zwei Felder nicht. Airtable filtert, welche Anzeigen gefüllt sind; nach n8n kommen nur ``id`` und
``Leads``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from n8n_code import config_rows, extract_js, first_json, load_src, run_node

NOW = "2026-12-08T03:15:00+01:00"


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("loeschfrist.ts")


def _plan(
    src: str,
    leads: list[dict[str, Any]],
    ads: list[dict[str, Any]] | None = None,
    calls: list[dict[str, Any]] | None = None,
    followups: list[dict[str, Any]] | None = None,
    appointments: list[dict[str, Any]] | None = None,
    **cfg: str,
) -> dict[str, Any]:
    nodes = {
        "Load config": config_rows(**cfg),
        "Find leads": leads,
        "Find ads": ads or [],
        "Find calls": calls or [],
        "Find follow-ups": followups or [],
        "Find appointments": appointments or [],
    }
    return first_json(run_node(extract_js(src, "Plan deletion"), nodes=nodes, now=NOW))


def _lead(rid: str, **f: Any) -> dict[str, Any]:
    base = {"id": rid, "Status": "closed_lost", "Ansprechpartner": "Max", "Telefon": "+4930123"}
    base.update(f)
    return base


def test_defaults_are_safe(src: str) -> None:
    leads = [_lead("recA", **{"Erstellt am": "2024-01-01T00:00:00.000Z"})]
    out = _plan(src, leads)
    assert out["active"] is False
    assert out["months"] == 60
    assert out["count"] == 0  # 2024 ist jünger als 5 Jahre
    assert "Probelauf" in out["log"]["Meldung"]


def test_due_after_configured_months(src: str) -> None:
    leads = [
        _lead("recOld", **{"Erstellt am": "2026-01-01T00:00:00.000Z"}),
        _lead("recNew", **{"Erstellt am": "2026-11-01T00:00:00.000Z"}),
    ]
    out = _plan(src, leads, loeschfrist_nicht_kunde_monate="6", loeschung_aktiv="true")
    assert out["active"] is True
    assert [u["id"] for u in out["updates"]] == ["recOld"]
    upd = out["updates"][0]
    assert upd["Ansprechpartner"] == "" and upd["Telefon"] == "" and upd["Wählbar"] is False
    assert "Personendaten geleert: 1" in out["log"]["Meldung"]


def test_last_contact_extends_deadline_unless_import(src: str) -> None:
    lead = _lead(
        "recA",
        **{
            "Erstellt am": "2026-01-01T00:00:00.000Z",
            "Letzter Versuch": "2026-10-01T09:00:00.000Z",
        },
    )
    assert _plan(src, [lead], loeschfrist_nicht_kunde_monate="6")["count"] == 0
    out = _plan(
        src, [lead], loeschfrist_nicht_kunde_monate="6", loeschfrist_nicht_kunde_ab="import"
    )
    assert out["count"] == 1


@pytest.mark.parametrize("status", ["paid", "fulfilled", "payment_pending", "verbally_closed"])
def test_customers_never_touched(src: str, status: str) -> None:
    lead = _lead("recK", Status=status, **{"Erstellt am": "2020-01-01T00:00:00.000Z"})
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1", loeschung_aktiv="true")
    assert out["count"] == 0 and out["skipped"] == 1


def test_dnc_keeps_phone(src: str) -> None:
    lead = _lead("recD", DNC=True, **{"Erstellt am": "2020-01-01T00:00:00.000Z"})
    upd = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")["updates"][0]
    assert "Telefon" not in upd
    assert upd["Ansprechpartner"] == ""


def test_reserved_lead_skipped(src: str) -> None:
    lead = _lead(
        "recR",
        **{"Erstellt am": "2020-01-01T00:00:00.000Z", "Reserviert bis": "2026-12-08T10:00:00.000Z"},
    )
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 0 and out["skipped"] == 1


@pytest.mark.parametrize("bad", ["0", "abc", "121", "6.5", ""])
def test_invalid_months_fall_back_to_placeholder(src: str, bad: str) -> None:
    assert _plan(src, [], loeschfrist_nicht_kunde_monate=bad)["months"] == 60


def test_active_only_with_exact_true(src: str) -> None:
    assert _plan(src, [], loeschung_aktiv="ja")["active"] is False


def test_cleared_dnc_lead_not_counted_again(src: str) -> None:
    lead = {
        "id": "recD",
        "Status": "dnc",
        "Telefon": "+4930123",
        "Erstellt am": "2020-01-01T00:00:00.000Z",
    }
    assert _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")["count"] == 0


# ---- #257: TheirStack-Datensatz und Hiring-Team der verknüpften Anzeige ----

OLD = {"Erstellt am": "2020-01-01T00:00:00.000Z"}
EMPTY_AD = {"TheirStack Datensatz": [], "Hiring-Team (TheirStack)": ""}
CONTENT_FIELDS = ("TheirStack Datensatz", "Hiring-Team (TheirStack)")
# Fiktiver Inhalt. Nur für den Test, dass "Plan deletion" ihn weder braucht noch weitergibt.
FICTIONAL_CONTENT = {
    "TheirStack Datensatz": [
        {"id": "attTEST0000000001", "filename": "theirstack-indeed-ts-1.json"}
    ],
    "Hiring-Team (TheirStack)": "TEST Person – TEST Rolle",
}


def _ad(rid: str, leads: list[str], **f: Any) -> dict[str, Any]:
    # So liefert "Find ads" eine Anzeige: nur id und Leads. Dass sie in der Liste steht, heißt:
    # Laut Airtable ist mindestens eines der zwei Felder gefüllt.
    base: dict[str, Any] = {"id": rid, "Leads": leads}
    base.update(f)
    return base


def _node_block(src: str, name: str) -> str:
    start = src.index(f"name: '{name}'")
    return src[start : src.index("credentials: AT", start)]


def test_ad_data_cleared_together_with_its_lead(src: str) -> None:
    out = _plan(
        src,
        [_lead("recOld", **OLD)],
        [_ad("recAd1", ["recOld"])],
        loeschfrist_nicht_kunde_monate="1",
    )
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]
    assert out["ad_count"] == 1
    # Die Firma bleibt: es gibt nur Änderungen am Lead und an der Anzeige.
    assert [u["id"] for u in out["updates"]] == ["recOld"]


# Dass ein gefülltes Feld reicht (nur Anhang oder nur Hiring-Team), entscheidet seit dem Nachzug der
# Filter in Airtable: test_find_ads_asks_airtable_which_ads_are_filled. "Plan deletion" sieht nicht
# mehr, welches der zwei Felder gefüllt ist, und leert immer beide.


@pytest.mark.parametrize("ads", [[], [{}]], ids=["keine Items", "leeres Item von n8n"])
def test_ad_without_theirstack_data_is_not_touched(src: str, ads: list[dict[str, Any]]) -> None:
    # Eine Anzeige mit zwei leeren Feldern liefert "Find ads" nicht (Filter in Airtable). Findet
    # der Node nichts, gibt n8n wegen alwaysOutputData ein leeres Item weiter; es zählt nicht.
    out = _plan(src, [_lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == [] and out["ad_count"] == 0
    assert out["ads_held"] == out["ads_waiting"] == out["ads_without_lead"] == 0
    assert out["count"] == 1


def test_ad_of_a_lead_that_is_not_due_stays(src: str) -> None:
    leads = [_lead("recNew", **{"Erstellt am": "2026-11-01T00:00:00.000Z"})]
    out = _plan(src, leads, [_ad("recAd1", ["recNew"])], loeschfrist_nicht_kunde_monate="6")
    assert out["count"] == 0 and out["ad_updates"] == []


def test_ad_shared_with_a_lead_that_is_not_cleared_stays(src: str) -> None:
    # recKunde hat bezahlt und steht deshalb gar nicht in "Find leads".
    ads = [_ad("recAd1", ["recOld", "recKunde"])]
    out = _plan(src, [_lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == []
    assert out["ads_held"] == 1
    assert out["count"] == 1  # der Lead selbst wird geleert


def test_ad_without_lead_is_reported_not_cleared(src: str) -> None:
    out = _plan(src, [], [_ad("recAd1", [])], loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == []
    assert out["ads_without_lead"] == 1
    assert "ohne Lead: 1" in out["log"]["Meldung"]


def test_dry_run_counts_the_ad_fields(src: str) -> None:
    ads = [_ad("recAd1", ["recOld"]), _ad("recAd2", ["recOld"])]
    out = _plan(src, [_lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["active"] is False
    assert "Probelauf" in out["log"]["Meldung"]
    assert "Anzeigen mit TheirStack-Daten: 2" in out["log"]["Meldung"]


def test_cleared_dnc_lead_releases_its_ad_without_being_counted_again(src: str) -> None:
    # Der DNC-Lead ist schon geleert (nur die Nummer steht noch). Seine Anzeige wird geleert; er
    # selbst steht nicht in der Zählung und wird nicht beschrieben (Graphify, PR #379).
    lead = {"id": "recD", "Status": "dnc", "Telefon": "+4930123", **OLD}
    out = _plan(src, [lead], [_ad("recAd1", ["recD"])], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 0 and out["updates"] == []
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]
    assert "fällig wären: 0 Leads" in out["log"]["Meldung"]
    assert "Anzeigen mit TheirStack-Daten: 1 fällig" in out["log"]["Meldung"]


def test_ads_are_cleared_even_when_no_lead_is_due(src: str) -> None:
    # Sonst bliebe die Anzeige eines schon geleerten Leads stehen: "Deletion active?" ließe den
    # Lauf ohne fälligen Lead gar nicht bis "Clear ad data" kommen.
    node = src[src.index("name: 'Deletion active?'") :].split("\n")[0]
    assert "json.active && (" in node
    assert "json.count > 0 || $('Plan deletion').first().json.ad_count > 0 ||" in node
    # #640: ebenso, wenn nur noch Anrufe oder Follow-ups fällig sind
    for key in ("call_updates", "followup_updates"):
        assert f"json.{key}.length > 0" in node


def test_ads_are_read_and_cleared_in_the_ad_table(src: str) -> None:
    find = _node_block(src, "Find ads")
    assert "table: T_ANZEIGEN" in find and "LEFT({Quell-ID}, 3) = 'ts-'" in find
    assert "table: T_ANZEIGEN" in _node_block(src, "Clear ad data")


def test_the_only_way_to_the_leads_runs_through_the_ads(src: str) -> None:
    # Verbindungen, nicht Reihenfolge im Text: "Clear personal data" hängt nur an "Split updates",
    # und dorthin führt nur "Clear ad data" oder der Zweig "keine Anzeige zu leeren".
    # Scheitert das Leeren der Anzeige, stoppt der Lauf vor den Leads; sie bleiben fällig.
    chain = "".join(src[src.index("export default workflow") :].split())
    wiring = (
        ".to(isActive.onTrue(splitAds)).add(splitAds).to(hasAds.onTrue(updateAds).onFalse(split))"
        ".add(updateAds).to(split).add(split).to(updateLeads)"
        ".add(splitAds).to(splitCalls).to(updateCalls)"
        ".add(splitAds).to(splitFollowups).to(updateFollowups).add(note)"
    )
    # Die Gruppe (#334) nennt die Nodes noch einmal, verbindet aber nichts: gezählt wird davor.
    wired = chain.split(".group(")[0]
    assert wired.endswith(wiring)
    assert wired.count("updateLeads") == 1
    # Kein weiterer Weg zu den Leads oder an "Clear ad data" vorbei, auch nicht weiter vorn:
    # split und updateAds kommen nur an den Stellen der Verdrahtung oben vor.
    assert wired.count("(split)") == 3
    assert wired.count("(updateAds)") == 2


def test_group_as_read_from_n8n(src: str) -> None:
    # #334: Die Gruppe wurde am 2026-12-10 aus n8n gelesen (uacEgAhxJw4RBGwt, Version e0d34407…)
    # und steht seitdem auch im Quelltext. Der Test liest n8n nicht (Exporte gehören nicht ins
    # Repo); den Vergleich mit n8n macht scripts/compare_export.mjs.
    chain = "".join(src[src.index("export default workflow") :].split())
    assert chain.count(".group(") == 1
    members = chain.split(".group('Löschfrist',[")[1].split("]")[0].split(",")
    # Jeder Node der Verdrahtung außer Trigger und Notiz steht in der Gruppe.
    wired_nodes = set(re.findall(r"\.(?:add|to|onTrue|onFalse)\((\w+)", chain.split(".group(")[0]))
    assert wired_nodes - {"nightly", "note"} == set(members)
    assert members == [
        "loadConfig", "findLeads", "findAds", "findCalls", "findFollowups",
        "findAppointments", "plan", "logRun", "isActive",
        "splitAds", "hasAds", "updateAds", "split", "updateLeads",
        "splitCalls", "updateCalls", "splitFollowups", "updateFollowups",
    ]  # fmt: skip


def test_no_error_workflow_is_attached(src: str) -> None:
    assert "errorWorkflow" not in src


def test_ads_whose_leads_are_not_due_or_not_in_the_run_are_counted(src: str) -> None:
    # recKunde hat bezahlt und steht nicht in "Find leads"; recNew ist noch nicht fällig.
    leads = [_lead("recNew", **{"Erstellt am": "2026-11-01T00:00:00.000Z"})]
    ads = [_ad("recAd1", ["recKunde"]), _ad("recAd2", ["recNew"])]
    out = _plan(src, leads, ads, loeschfrist_nicht_kunde_monate="6")
    assert out["ad_updates"] == [] and out["ads_held"] == 0
    assert out["ads_waiting"] == 2
    assert "wartend (kein Lead daran fällig): 2" in out["log"]["Meldung"]


def test_cleared_dnc_lead_stays_out_while_its_ad_is_held_by_another_lead(src: str) -> None:
    # Die Anzeige kann nicht geleert werden (recKunde hängt daran). Der schon geleerte DNC-Lead
    # darf dann nicht jede Nacht als fällig gezählt werden.
    lead = {"id": "recD", "Status": "dnc", "Telefon": "+4930123", **OLD}
    out = _plan(
        src, [lead], [_ad("recAd1", ["recD", "recKunde"])], loeschfrist_nicht_kunde_monate="1"
    )
    assert out["count"] == 0 and out["updates"] == []
    assert out["ad_updates"] == [] and out["ads_waiting"] == 1


def test_two_cleared_dnc_leads_on_one_ad_are_cleared_together(src: str) -> None:
    leads = [
        {"id": "recD1", "Status": "dnc", "Telefon": "+4930123", **OLD},
        {"id": "recD2", "DNC": True, "Status": "new", "Telefon": "+4930456", **OLD},
    ]
    out = _plan(src, leads, [_ad("recAd1", ["recD1", "recD2"])], loeschfrist_nicht_kunde_monate="1")
    assert out["updates"] == [] and out["count"] == 0
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]


def test_log_does_not_claim_the_ad_data_is_cleared_before_the_update(src: str) -> None:
    out = _plan(
        src,
        [_lead("recOld", **OLD)],
        [_ad("recAd1", ["recOld"])],
        loeschfrist_nicht_kunde_monate="1",
        loeschung_aktiv="true",
    )
    assert out["active"] is True
    assert "Anzeigen mit TheirStack-Daten: 1 zu leeren" in out["log"]["Meldung"]
    assert "1 geleert," not in out["log"]["Meldung"]


# ---- #257, Nachzug: Der Lauf liest den Inhalt der zwei Felder nicht ----

# "gefüllt" aus drei Signalen, von denen eines reicht: Anhang als Wert, Hiring-Team ungleich leer,
# Länge beider Felder als Text. Kein Vergleich am Anhang-Feld (Belege und Annahmen: README).
AD_FILLED = (
    "OR({TheirStack Datensatz}, {Hiring-Team (TheirStack)} != '', "
    "LEN({TheirStack Datensatz} & {Hiring-Team (TheirStack)}) > 0)"
)
# Fail-closed: Kann Airtable die Prüfung für eine Anzeige nicht auswerten, gilt sie als gefüllt.
# Ohne diese Klammer ließe Airtable einen Datensatz mit #Error! weg (API-Doku zu filterByFormula).
ADS_FILTER = (
    "AND(LEFT({Quell-ID}, 3) = 'ts-', IF(ISERROR(" + AD_FILLED + "), TRUE(), " + AD_FILLED + "))"
)


def test_find_ads_does_not_request_the_content_fields(src: str) -> None:
    find = _node_block(src, "Find ads")
    assert "options: { fields: ['Leads'] }" in find
    lists = re.findall(r"fields:\s*\[([^\]]*)\]", find)
    assert lists == ["'Leads'"]


def test_find_ads_asks_airtable_which_ads_are_filled(src: str) -> None:
    find = _node_block(src, "Find ads")
    formula = re.search(r'filterByFormula: "([^"]*)"', find)
    assert formula is not None
    assert formula.group(1) == ADS_FILTER
    assert formula.group(1).count("(") == formula.group(1).count(")")
    # Ein gefülltes Feld reicht (ODER), und das Anhang-Feld wird nie mit '' oder BLANK() verglichen.
    assert AD_FILLED.startswith("OR(") and all("{" + f + "}" in AD_FILLED for f in CONTENT_FIELDS)
    assert not re.search(r"\{TheirStack Datensatz\}\s*(!=|=)", ADS_FILTER)
    assert "BLANK()" not in ADS_FILTER


def test_no_node_reads_the_content_of_the_two_fields(src: str) -> None:
    # 1. Jeder Such-Node nennt seine Felder (ohne Liste liefert Airtable alle), keiner die zwei
    #    Inhaltsfelder und keiner die Nachschlagefelder am Lead, die denselben Inhalt zeigen.
    lists = re.findall(r"options: \{ fields: \[([^\]]*)\] \}", src)
    assert len(lists) == src.count("operation: 'search'") == 6
    for names in lists:
        assert "TheirStack" not in names and "Hiring-Team" not in names
    assert "downloadFields" not in src
    # 2. In Code und Ausdrücken stehen die Feldnamen nur dort, wo beide Felder geleert werden:
    #    als Schlüssel mit leerem Wert. Kein Zugriff wie a['TheirStack Datensatz'].
    code = "\n".join(
        extract_js(src, name) for name in ("Plan deletion", "Split ad updates", "Split updates")
    )
    assert re.findall(r"'TheirStack Datensatz'(.{0,4})", code) == [": []"]
    assert re.findall(r"'Hiring-Team \(TheirStack\)'(.{0,4})", code) == [": ''"]
    assert "['TheirStack" not in code and "['Hiring-Team" not in code
    assert "TheirStack Datensatz (Anzeige)" not in src and "Hiring-Team (Anzeige)" not in src
    for line in src.splitlines():
        if "expr(" in line:
            assert "TheirStack" not in line and "Hiring-Team" not in line
    # 3. Beispielausgaben: "Find ads" zeigt nur id und Leads; wo die Feldnamen sonst in einer
    #    Beispielausgabe stehen, sind die Werte leer.
    outputs = re.findall(r"^  output: (\[.*\])$", src, flags=re.MULTILINE)
    assert len(outputs) == src.count("output: [") > 0
    assert "output: [{ json: { id: 'recTESTAD00000001', Leads: ['recTESTLEAD000001'] } }]" in src
    for sample in outputs:
        assert re.findall(r"'TheirStack Datensatz': (\S+)", sample) in ([], ["[],"])
        assert re.findall(r"'Hiring-Team \(TheirStack\)': (\S+)", sample) in ([], ["''"])


@pytest.mark.parametrize(
    "extra",
    [{}, FICTIONAL_CONTENT, EMPTY_AD],
    ids=["nur id und Leads", "mit Inhalt", "mit leeren Feldern"],
)
def test_plan_needs_only_id_and_leads_of_an_ad(src: str, extra: dict[str, Any]) -> None:
    # Das Ergebnis hängt nicht davon ab, ob und welcher Inhalt mitkommt: "Plan deletion" liest ihn
    # nicht. Ohne den Nachzug schlägt "nur id und Leads" fehl (die Anzeige galt dann als leer).
    leads = [_lead("recOld", **OLD), _lead("recNew", **{"Erstellt am": "2026-11-01T00:00:00.000Z"})]
    ads = [
        _ad("recAd1", ["recOld"], **extra),
        _ad("recAd2", ["recOld", "recKunde"], **extra),
        _ad("recAd3", ["recNew"], **extra),
        _ad("recAd4", [], **extra),
    ]
    out = _plan(src, leads, ads, loeschfrist_nicht_kunde_monate="6")
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]
    counts = [out[k] for k in ("ad_count", "ads_held", "ads_waiting", "ads_without_lead")]
    assert counts == [1, 1, 1, 1]
    assert (
        "Anzeigen mit TheirStack-Daten: 1 fällig, zurückgehalten (weiterer Lead): 1, "
        "wartend (kein Lead daran fällig): 1, ohne Lead: 1" in out["log"]["Meldung"]
    )
    dumped = json.dumps(out, ensure_ascii=False)
    assert "TEST Person" not in dumped and "attTEST" not in dumped


# ---- #288: freie Notiz zur Prüfung ----


# Notiz eines Menschen und Adresse der Person aus dem Dashboard
REVIEW_TEXT = ["Prüfung Notiz", "Prüfung Voice Control"]


@pytest.mark.parametrize("field", REVIEW_TEXT)
def test_review_note_is_cleared_with_the_lead(src: str, field: str) -> None:
    lead = _lead("recOld", **OLD, **{field: "TEST Notiz mit Namen"})
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="6", loeschung_aktiv="true")
    assert out["updates"][0][field] == ""


@pytest.mark.parametrize("field", REVIEW_TEXT)
def test_cleared_dnc_lead_with_only_a_review_note_is_due(src: str, field: str) -> None:
    # Bei DNC bleibt die Nummer; steht nur noch die Notiz da, muss der Lead trotzdem fällig sein.
    lead = {"id": "recD", "Status": "dnc", "Telefon": "+4930123", field: "TEST", **OLD}
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 1


@pytest.mark.parametrize("field", REVIEW_TEXT)
def test_review_note_is_read_and_decides_whether_a_lead_is_cleared(src: str, field: str) -> None:
    # Seit dem Rest von #257 filtert "Find leads" nicht mehr nach Personendaten; ob ein Lead noch
    # welche trägt, entscheidet "Plan deletion". Die Notiz muss dafür gelesen werden.
    node = src.split("name: 'Find leads'")[1].split("name: '")[0]
    assert f"'{field}'" in node.split("fields:")[1]
    lead = {"id": "recN", "Status": "closed_lost", field: "TEST", **OLD}
    assert _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")["count"] == 1


# ---- #257, Rest: ein früher geleerter Lead hält die Anzeige nicht fest ----

# So steht ein Lead in Airtable, den ein früherer Lauf geleert hat: keine Personendaten, auch keine
# Nummer. Bis zu dieser Änderung kam er nicht mehr in den Lauf und sah damit aus wie ein Kunde.
CLEARED = {"id": "recCleared", "Status": "closed_lost", **OLD}


def test_find_leads_also_returns_cleared_leads(src: str) -> None:
    node = _node_block(src, "Find leads")
    formula = re.search(r'filterByFormula: "([^"]*)"', node)
    assert formula is not None
    # Nur Kunden (mit Zahlung) bleiben draußen. Kein Filter auf Personendaten: Ein geleerter Lead
    # muss im Lauf stehen, damit er von einem Kunden zu unterscheiden ist.
    assert formula.group(1) == "COUNTA({Zahlungen})=0"


def test_ad_is_cleared_when_its_other_lead_was_cleared_in_an_earlier_run(src: str) -> None:
    out = _plan(
        src,
        [CLEARED, _lead("recOld", **OLD)],
        [_ad("recAd1", ["recCleared", "recOld"])],
        loeschfrist_nicht_kunde_monate="1",
    )
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]
    assert out["ads_held"] == 0
    # Gezählt und beschrieben wird nur der Lead, an dem noch etwas zu leeren ist.
    assert [u["id"] for u in out["updates"]] == ["recOld"] and out["count"] == 1


def test_refilled_ad_of_a_cleared_lead_is_cleared_again(src: str) -> None:
    # Die Anzeige hat ihre Felder erst bekommen (oder wieder), nachdem der Lead geleert war.
    out = _plan(src, [CLEARED], [_ad("recAd1", ["recCleared"])], loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]
    assert out["updates"] == [] and out["count"] == 0


def test_cleared_lead_without_ad_data_is_not_counted_again(src: str) -> None:
    out = _plan(src, [CLEARED], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 0 and out["updates"] == [] and out["skipped"] == 0


def test_cleared_lead_does_not_release_an_ad_held_by_a_customer(src: str) -> None:
    # Entscheidung des Owners vom 2026-12-10, 16:24 Uhr, Punkt 2: Die Anzeige bleibt, solange einer
    # ihrer Leads nicht geleert wird. recKunde hat bezahlt und steht nicht in "Find leads".
    ads = [_ad("recAd1", ["recCleared", "recKunde"])]
    out = _plan(src, [CLEARED], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 0 and out["ad_updates"] == []
    assert out["ads_waiting"] == 1


@pytest.mark.parametrize("status", ["verbally_closed", "payment_pending", "onboarding_pending"])
def test_lead_in_a_running_deal_without_payment_still_holds_the_ad(src: str, status: str) -> None:
    keep = {"id": "recDeal", "Status": status, **OLD}
    ads = [_ad("recAd1", ["recDeal", "recOld"])]
    out = _plan(src, [keep, _lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == [] and out["ads_held"] == 1


def test_lead_without_personal_data_inside_the_deadline_holds_the_ad(src: str) -> None:
    fresh = {"id": "recFresh", "Status": "new", "Erstellt am": "2026-11-01T00:00:00.000Z"}
    ads = [_ad("recAd1", ["recFresh", "recOld"])]
    out = _plan(src, [fresh, _lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="6")
    assert out["ad_updates"] == [] and out["ads_held"] == 1
    assert [u["id"] for u in out["updates"]] == ["recOld"]


def test_lead_with_only_an_invoice_address_is_still_cleared(src: str) -> None:
    # Seit "Find leads" alle Leads ohne Zahlung liest, darf ein Lead nicht als geleert gelten,
    # an dem noch die Rechnungsanschrift steht (Graphify, PR #379).
    node = _node_block(src, "Find leads")
    for field in ("Rechnung Straße", "Rechnung PLZ", "Rechnung Ort"):
        assert f"'{field}'" in node.split("fields:")[1]
        lead = {"id": "recAddr", "Status": "closed_lost", field: "TEST", **OLD}
        out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")
        assert out["count"] == 1 and out["updates"][0][field] == ""


# ---- #257, Rest: Was die TheirStack-Importe schreiben, ist einer Löschregel zugeordnet ----

# Jedes Feld, das "Lead-Quellen (TheirStack)" und "TheirStack-Import" in `Stellenanzeigen`
# schreiben, steht in genau einer dieser drei Gruppen. Schreibt ein Import ein neues Feld, schlägt
# test_every_field_the_theirstack_imports_write_to_an_ad_is_classified fehl, bis es hier steht:
# also bis jemand entschieden hat, ob es Personendaten enthält und welche Regel es leert.
AD_FIELDS_CLEARED_HERE = {"TheirStack Datensatz", "Hiring-Team (TheirStack)"}
# Personendaten oder Text mit Personendaten aus der Anzeige selbst. Kein Feld von TheirStack: Apify
# füllt dieselben. Fristen je Anzeige sind offen (#153); diese Regel leert sie nicht.
AD_FIELDS_ISSUE_153 = {
    "Anzeigentext",
    "Kontakt Name",
    "Kontakt Rolle",
    "Kontakt Telefon",
    "Kontakt E-Mail",
}
AD_FIELDS_COMPANY_OR_TECHNICAL = {
    "Anzeigen-Key", "Quelle", "Quell-ID", "URL", "Titel", "Firma (wie gedruckt)", "Sprache",
    "Abgerufen am", "Zuletzt gesehen", "Online", "Fehler", "Testdaten", "Adresse (Quelle)",
    "Straße", "Ort", "PLZ", "Veröffentlicht am", "Firma", "Quell-Lauf",
    "Original-URL",  # #306: Adresse der Stellenanzeige bei der Firma, wie "URL"
    "Anzahl Anzeigen 30 Tage",  # #499: Firmenzahl aus TheirStack, keine Personendaten
    "Anzahl Anzeigen Stand",  # #499: Stand-Datum des Abrufs
}  # fmt: skip
ATTACHMENT_FIELD_ID = "fldb5eKbkZ2GkK87U"
THEIRSTACK_WRITERS = ("lead-quellen-theirstack.ts", "theirstack-import.ts")
REPO = Path(__file__).resolve().parents[2]


def _ad_fields_written(writer: str) -> set[str]:
    code = load_src(writer)
    start = code.index("b.postings.map((p) => {\n  const row = {")
    # Bis zum Ende der Funktion, die eine Zeile baut: die erste Zeile "});" nach dem Anfang.
    block = code[start : code.index("\n});", start)]
    assert "return" in block.splitlines()[-1]
    names = set(re.findall(r"^    '([^']+)':", block, flags=re.MULTILINE))
    names |= set(re.findall(r"row\['([^']+)'\]", block))
    # Der Anhang kommt über einen eigenen Aufruf (uploadAttachment) mit der Feld-ID. Lädt ein
    # Import ihn nicht mehr hoch, fehlt das Feld hier, und der Test unten meldet es.
    if f"/{ATTACHMENT_FIELD_ID}/uploadAttachment" in code:
        names.add("TheirStack Datensatz")
    return names


def _schema_fields(table: str) -> dict[str, dict[str, Any]]:
    tables = json.loads((REPO / "airtable" / "schema.json").read_text(encoding="utf-8"))["tables"]
    return {f["name"]: f for f in next(t for t in tables if t["name"] == table)["fields"]}


@pytest.mark.parametrize("writer", THEIRSTACK_WRITERS)
def test_every_field_the_theirstack_imports_write_to_an_ad_is_classified(writer: str) -> None:
    groups = (AD_FIELDS_CLEARED_HERE, AD_FIELDS_ISSUE_153, AD_FIELDS_COMPANY_OR_TECHNICAL)
    assert sum(len(g) for g in groups) == len(set().union(*groups))  # keine Überschneidung
    written = _ad_fields_written(writer)
    assert written - set().union(*groups) == set()
    assert AD_FIELDS_CLEARED_HERE | AD_FIELDS_ISSUE_153 <= written


def test_every_theirstack_field_of_an_ad_is_cleared(src: str) -> None:
    # Vom Schema her: Jedes nach TheirStack benannte Feld in `Stellenanzeigen` wird geleert.
    ads = _schema_fields("Stellenanzeigen")
    assert {n for n in ads if "TheirStack" in n} == AD_FIELDS_CLEARED_HERE
    assert ads["TheirStack Datensatz"]["id"] == ATTACHMENT_FIELD_ID
    out = _plan(
        src,
        [_lead("recOld", **OLD)],
        [_ad("recAd1", ["recOld"])],
        loeschfrist_nicht_kunde_monate="1",
    )
    assert set(out["ad_updates"][0]) - {"id"} == AD_FIELDS_CLEARED_HERE
    assert all(not out["ad_updates"][0][f] for f in AD_FIELDS_CLEARED_HERE)


def test_theirstack_fields_at_the_lead_are_lookups_only() -> None:
    # Am Lead gibt es keine eigene Kopie: Die zwei Felder dort sind Nachschlagefelder über `Anzeige`
    # und werden leer, sobald die Anzeige geleert ist. Ein Feld mit eigenem Inhalt müsste
    # "Plan deletion" selbst leeren.
    leads = _schema_fields("Leads")
    named = {n: f["type"] for n, f in leads.items() if "TheirStack" in n or "Hiring" in n}
    assert named == {
        "TheirStack Datensatz (Anzeige)": "multipleLookupValues",
        "Hiring-Team (Anzeige)": "multipleLookupValues",
    }
    for table in ("Firmen", "Quell-Läufe"):
        assert [n for n in _schema_fields(table) if "Hiring" in n or "Datensatz" in n] == []


def test_data_documentation_names_every_place() -> None:
    # docs/technik/02-datenmodell.md, Abschnitt "Personendaten": jedes Feld mit seiner Regel.
    doc = (REPO / "docs" / "technik" / "02-datenmodell.md").read_text(encoding="utf-8")
    # Nur dieser Abschnitt, bis zur nächsten Überschrift derselben Ebene.
    section = doc.split("\n## Personendaten\n", 1)[1].split("\n## ", 1)[0]
    lookups = {"TheirStack Datensatz (Anzeige)", "Hiring-Team (Anzeige)"}
    for name in AD_FIELDS_CLEARED_HERE | AD_FIELDS_ISSUE_153 | lookups:
        assert f"`{name}`" in section, name
    for word in ("StepSales TheirStack-Puffer", "theirstack_puffer_tage", "#153", "#258"):
        assert word in section, word


# ---- #629: Nach einem Neuanlauf (Wiederansprache, #501) beginnt die Frist neu ----

LONG_AGO = {
    "Erstellt am": "2026-01-10T10:00:00.000Z",
    "Letzter Versuch": "2026-01-12T10:00:00.000Z",
}


@pytest.mark.parametrize("start", ["letzter_kontakt", "import"])
def test_restart_starts_the_period_anew(src: str, start: str) -> None:
    cfg = {"loeschfrist_nicht_kunde_monate": "6", "loeschfrist_nicht_kunde_ab": start}
    lead = _lead("recA", Status="new", **LONG_AGO)
    assert _plan(src, [lead], **cfg)["count"] == 1
    fresh = lead | {"Neuanlauf am": "2026-12-07T10:00:00.000+01:00"}
    assert _plan(src, [fresh], **cfg)["count"] == 0
    # auch nach einem Neuanlauf läuft die Frist ab
    assert _plan(src, [lead | {"Neuanlauf am": "2026-05-01T10:00:00.000Z"}], **cfg)["count"] == 1
    # ein späterer Anruf zählt weiter, ein alter Neuanlauf verkürzt nichts
    called = lead | {"Neuanlauf am": "2026-02-01T10:00:00.000Z"}
    called["Letzter Versuch"] = "2026-10-01T10:00:00.000Z"
    assert (
        _plan(src, [called], **(cfg | {"loeschfrist_nicht_kunde_ab": "letzter_kontakt"}))["count"]
        == 0
    )


def test_find_leads_reads_the_restart_time(src: str) -> None:
    assert "'Neuanlauf am'" in _node_block(src, "Find leads")


def test_restarted_lead_survives_the_next_night(src: str) -> None:
    """Ganze Kette: Neuanlauf aus lead-core, danach der nächtliche Lauf."""
    from test_lead_core import _re_build, _re_lead, _re_new_ad, _re_old_ad, _re_update

    lead = _re_lead(**LONG_AGO)
    after = lead | _re_update(_re_build([_re_old_ad(), _re_new_ad()], [lead]))
    assert after["Status"] == "new"
    out = _plan(src, [after], loeschfrist_nicht_kunde_monate="6", loeschung_aktiv="true")
    assert out["count"] == 0


# ---- #640, Punkt 9: Anrufe und Follow-ups mit derselben Frist ----

SIX = {"loeschfrist_nicht_kunde_monate": "6"}
OLD_DAY = "2026-01-10T10:00:00.000Z"
NEW_DAY = "2026-11-20T10:00:00.000Z"


def _call(rid: str, leads: list[str] | None, day: str = OLD_DAY) -> dict[str, Any]:
    return {"id": rid, "Start": day} | ({"Lead": leads} if leads else {})


def _followup(rid: str, leads: list[str], day: str = OLD_DAY) -> dict[str, Any]:
    return {"id": rid, "Gesendet am": day, "Lead": leads}


def test_calls_and_followups_are_cleared_with_the_lead(src: str) -> None:
    out = _plan(
        src,
        [_lead("recOld", **OLD)],
        calls=[_call("recC", ["recOld"])],
        followups=[_followup("recF", ["recOld"])],
        **SIX,
    )
    # Nur diese Felder: Datum, Dauer und Ergebnis bleiben für die Statistik.
    assert out["call_updates"] == [{"id": "recC", "Anrufer-Nummer": "", "Zusammenfassung": ""}]
    assert out["followup_updates"] == [{"id": "recF", "Empfänger": ""}]
    assert "Anrufe: 1 fällig, Follow-ups: 1 fällig." in out["log"]["Meldung"]


@pytest.mark.parametrize(
    "lead",
    [
        None,  # hat bezahlt: steht nicht in "Find leads"
        _lead("recL", Status="fulfilled", **OLD),
        _lead("recL", **OLD, **{"Reserviert bis": "2026-12-08T10:00:00.000Z"}),
        _lead("recL", **{"Erstellt am": NEW_DAY}),
        _lead("recL", **OLD, **{"Neuanlauf am": NEW_DAY}),
    ],
    ids=["Zahlung", "Kunde", "reserviert", "Frist läuft", "Neuanlauf"],
)
def test_calls_and_followups_stay_while_the_lead_stays(
    src: str, lead: dict[str, Any] | None
) -> None:
    out = _plan(
        src,
        [lead] if lead else [],
        calls=[_call("recC", ["recL"])],
        followups=[_followup("recF", ["recL"])],
        **SIX,
    )
    assert out["call_updates"] == [] and out["followup_updates"] == []


def test_recent_inbound_call_of_an_expired_lead_stays(src: str) -> None:
    # Frist ab Import: Anrufe verlängern sie nicht, das eigene Alter schützt den neuen Anruf.
    calls = [_call("recNew", ["recOld"], NEW_DAY), _call("recAlt", ["recOld"])]
    cfg = {**SIX, "loeschfrist_nicht_kunde_ab": "import"}
    out = _plan(src, [_lead("recOld", **OLD)], calls=calls, **cfg)
    assert [u["id"] for u in out["call_updates"]] == ["recAlt"]


def test_call_of_an_already_cleared_lead_is_cleared_later(src: str) -> None:
    out = _plan(src, [CLEARED], calls=[_call("recC", ["recCleared"])], **SIX)
    assert out["count"] == 0
    assert [u["id"] for u in out["call_updates"]] == ["recC"]


def test_call_without_lead_counts_from_the_call(src: str) -> None:
    calls = [
        _call("recAlt", None),
        _call("recNeu", None, NEW_DAY),
        {"id": "recOhneStart", "createdTime": OLD_DAY},
        {"id": "recVerschachtelt", "createdTime": OLD_DAY, "fields": {}},
        {"id": "recOhneDatum"},  # ohne jedes Datum bleibt der Anruf stehen
        {},  # leeres Item von n8n
    ]
    out = _plan(src, [], calls=calls, **SIX)
    assert [u["id"] for u in out["call_updates"]] == [
        "recAlt",
        "recOhneStart",
        "recVerschachtelt",
    ]


def test_followup_without_lead_stays(src: str) -> None:
    # Entschieden ist die Frist ohne Lead nur für Anrufe.
    out = _plan(src, [], followups=[_followup("recF", [])], **SIX)
    assert out["followup_updates"] == []


def test_calls_and_followups_are_not_read_with_content(src: str) -> None:
    for name, fields, table in (
        ("Find calls", "['Lead', 'Start']", "T_ANRUFE"),
        ("Find follow-ups", "['Lead', 'Gesendet am']", "T_FU"),
    ):
        node = _node_block(src, name)
        assert f"options: {{ fields: {fields} }}" in node and f"table: {table}," in node
    assert "table: T_ANRUFE," in _node_block(src, "Clear call data")
    assert "table: T_FU," in _node_block(src, "Clear follow-up recipient")


# ---- Audit Fund 5 (Entscheidung Denis, 2026-12-26): Anruf und künftiger Termin schützen ----


def _old_lead() -> dict[str, Any]:
    return {"id": "recL", "Status": "reached", "E-Mail": "a@example.invalid", **OLD}


def test_a_recent_call_of_the_lead_restarts_the_period(src: str) -> None:
    for start, count in (("2026-12-01T09:00:00.000Z", 0), ("2020-02-01T09:00:00.000Z", 1)):
        call = {"id": "recC", "Lead": ["recL"], "Start": start}
        out = _plan(src, [_old_lead()], calls=[call], loeschfrist_nicht_kunde_monate="6")
        assert out["count"] == count, start
        assert len(out["call_updates"]) == count


def test_a_future_appointment_protects_the_lead(src: str) -> None:
    booked = [{"id": "recT", "Lead": ["recL"]}]
    out = _plan(src, [_old_lead()], appointments=booked, loeschfrist_nicht_kunde_monate="6")
    assert out["count"] == 0 and out["skipped"] == 1
    block = src[src.index("name: 'Find appointments'") :].split("\n});")[0]
    assert "{Status}='scheduled'" in block and "IS_AFTER({Start}, NOW())" in block
    assert src.index(".to(findAppointments)") < src.index(".to(plan)")
