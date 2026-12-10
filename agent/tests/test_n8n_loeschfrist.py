"""Löschfrist Leads (#154): Frist aus Config, Kunden geschützt, DNC behält die Nummer.

#257: TheirStack-Datensatz und Hiring-Team der verknüpften Anzeige werden mit geleert.
"""

from __future__ import annotations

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
    **cfg: str,
) -> dict[str, Any]:
    nodes = {"Load config": config_rows(**cfg), "Find leads": leads, "Find ads": ads or []}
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
FILE = [{"id": "attTEST0000000001", "filename": "theirstack-indeed-ts-1.json"}]
EMPTY_AD = {"TheirStack Datensatz": [], "Hiring-Team (TheirStack)": ""}


def _ad(rid: str, leads: list[str], **f: Any) -> dict[str, Any]:
    base = {
        "id": rid,
        "Leads": leads,
        "TheirStack Datensatz": FILE,
        "Hiring-Team (TheirStack)": "TEST Person – TEST Rolle",
    }
    base.update(f)
    return base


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


@pytest.mark.parametrize(
    "fields",
    [{"Hiring-Team (TheirStack)": ""}, {"TheirStack Datensatz": []}],
    ids=["nur Anhang", "nur Hiring-Team"],
)
def test_ad_with_one_of_the_two_fields_is_cleared(src: str, fields: dict[str, Any]) -> None:
    ads = [_ad("recAd1", ["recOld"], **fields)]
    out = _plan(src, [_lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]


def test_ad_without_theirstack_data_is_not_touched(src: str) -> None:
    ads = [_ad("recAd1", ["recOld"], **EMPTY_AD)]
    out = _plan(src, [_lead("recOld", **OLD)], ads, loeschfrist_nicht_kunde_monate="1")
    assert out["ad_updates"] == [] and out["ad_count"] == 0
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


def test_cleared_dnc_lead_is_due_again_while_its_ad_holds_data(src: str) -> None:
    lead = {"id": "recD", "Status": "dnc", "Telefon": "+4930123", **OLD}
    out = _plan(src, [lead], [_ad("recAd1", ["recD"])], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 1
    assert "Telefon" not in out["updates"][0]
    assert out["ad_updates"] == [{"id": "recAd1", **EMPTY_AD}]


def test_ads_are_read_and_cleared_in_the_ad_table(src: str) -> None:
    assert "name: 'Find ads'" in src and "LEFT({Quell-ID}, 3) = 'ts-'" in src
    clear = src[src.index("name: 'Clear ad data'") :]
    assert "table: T_ANZEIGEN" in clear[: clear.index("credentials: AT")]


def test_the_only_way_to_the_leads_runs_through_the_ads(src: str) -> None:
    # Verbindungen, nicht Reihenfolge im Text: "Clear personal data" hängt nur an "Split updates",
    # und dorthin führt nur "Clear ad data" oder der Zweig "keine Anzeige zu leeren".
    # Scheitert das Leeren der Anzeige, stoppt der Lauf vor den Leads; sie bleiben fällig.
    chain = "".join(src[src.index("export default workflow") :].split())
    wiring = (
        ".to(isActive.onTrue(splitAds)).add(splitAds).to(hasAds.onTrue(updateAds).onFalse(split))"
        ".add(updateAds).to(split).add(split).to(updateLeads).add(note);"
    )
    assert wiring in chain
    assert chain.count("updateLeads") == 1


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
    assert sorted(u["id"] for u in out["updates"]) == ["recD1", "recD2"]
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


# ---- #288: freie Notiz zur Prüfung ----


def test_review_note_is_cleared_with_the_lead(src: str) -> None:
    lead = _lead("recOld", **OLD, **{"Prüfung Notiz": "TEST Notiz mit Namen"})
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="6", loeschung_aktiv="true")
    assert out["updates"][0]["Prüfung Notiz"] == ""


def test_cleared_dnc_lead_with_only_a_review_note_is_due(src: str) -> None:
    # Bei DNC bleibt die Nummer; steht nur noch die Notiz da, muss der Lead trotzdem fällig sein.
    lead = {"id": "recD", "Status": "dnc", "Telefon": "+4930123", "Prüfung Notiz": "TEST", **OLD}
    out = _plan(src, [lead], loeschfrist_nicht_kunde_monate="1")
    assert out["count"] == 1


def test_review_note_is_read_and_part_of_the_filter(src: str) -> None:
    node = src.split("name: 'Find leads'")[1].split("name: '")[0]
    assert "{Prüfung Notiz}!=''" in node
    assert "'Prüfung Notiz'" in node.split("fields:")[1]
