"""#252: Die TheirStack-Felder ändern keinen bestehenden Workflow (Feldlisten geprüft).

Zehn Lese-Nodes auf ``Leads``, ``Stellenanzeigen`` und ``Firmen`` haben keine feste Feldliste.
Airtable liefert ihnen deshalb auch die Felder aus #252 mit: am Lead die zwei Nachschlagefelder
``TheirStack Datensatz (Anzeige)`` und ``Hiring-Team (Anzeige)``, an der Anzeige den Anhang
``TheirStack Datensatz`` und ``Hiring-Team (TheirStack)``.

Die Tests halten fest:

1. Welche Lese-Nodes ohne Feldliste es gibt. Kommt einer dazu, schlägt der Test fehl, bis der
   neue Node geprüft und in ``airtable/schema.md`` (Abschnitt „TheirStack als Lieferant“)
   nachgetragen ist.
2. Dass nur die Importe und die Löschfrist die vier Felder beim Namen nennen.
3. Dass die Code-Nodes hinter diesen Lese-Nodes den Inhalt der Felder nicht weiterreichen:
   nicht in die Antwort an die Agentin, nicht in die Auswahl des Dispatchers, nicht in die Mail,
   nicht in die Rechnung, nicht in neue oder geänderte Leads.

Alle Daten fiktiv.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from airtable_calls import _TABLE_CONST, AIRTABLE_TYPE, READ_OPS, SRC_DIR, _blocks, _name
from n8n_code import config_rows, extract_js, first_json, load_src, run_node
from test_lead_creation import ad, firma
from test_mail_vorlagen import GENERAL, _render
from test_n8n_dispatcher_kampagne import lead as dial_lead
from test_n8n_dispatcher_kampagne import pick
from test_n8n_inbound import LEAD as INBOUND_LEAD
from test_n8n_inbound_kampagne import link, lookup
from test_n8n_workflows import LEAD as TOOLS_LEAD
from test_n8n_workflows import REQ, _fresh_lead, _selection, _verify
from test_n8n_zahlung import LEAD as INVOICE_LEAD
from test_n8n_zahlung import _prepare

MARK = "SENTINEL252"

# Felder aus #252, wie Airtable sie an einem Lead bzw. an einer Anzeige mitliefert.
LEAD_FIELDS = {
    "TheirStack Datensatz (Anzeige)": [
        {
            "id": "attTEST0000000001",
            "url": f"https://example.invalid/{MARK}-datensatz.json",
            "filename": f"{MARK}-datensatz.json",
            "type": "application/json",
        }
    ],
    "Hiring-Team (Anzeige)": [f"{MARK} Erika Test, Recruiterin, https://example.invalid/in/test"],
}
AD_FIELDS = {
    "TheirStack Datensatz": LEAD_FIELDS["TheirStack Datensatz (Anzeige)"],
    "Hiring-Team (TheirStack)": LEAD_FIELDS["Hiring-Team (Anzeige)"][0],
    # #306: Adresse der Anzeige bei der Firma, nur zum Nachsehen; geht nie an Agentin oder Kunden
    "Original-URL": f"https://example.invalid/{MARK}-original",
}
PERSONAL_FIELDS = (*LEAD_FIELDS, *AD_FIELDS)

TABLES = {"Leads", "Stellenanzeigen", "Quell-Läufe", "Firmen"}

# Lese-Nodes ohne feste Feldliste, Stand 2026-12-14. ``get`` kennt im Airtable-Node keine Feldliste.
READS_WITHOUT_FIELD_LIST = {
    ("agent-tools.ts", "Get lead", "Leads", "get"),
    ("dispatcher.ts", "Find eligible leads", "Leads", "search"),
    ("dispatcher.ts", "Find more leads", "Leads", "search"),
    ("dispatcher.ts", "Find priority leads", "Leads", "search"),
    ("dispatcher.ts", "Re-read lead", "Leads", "get"),
    ("inbound.ts", "Lookup: find leads", "Leads", "search"),
    ("inbound.ts", "Lookup: find caller", "Leads", "search"),
    ("inbound.ts", "Link: get lead", "Leads", "get"),
    ("inbound.ts", "Create: find by phone", "Leads", "search"),
    ("leads-aus-firmen.ts", "Firmen lesen", "Firmen", "search"),
    ("leads-aus-firmen.ts", "Stellenanzeigen lesen", "Stellenanzeigen", "search"),
    ("mail-senden.ts", "Get lead", "Leads", "get"),
    ("zahlung.ts", "Invoice: get lead", "Leads", "get"),
}

# Nur diese Quelltexte dürfen die vier Felder nennen: die zwei Importe schreiben sie, die Löschfrist
# leert sie (#257).
MAY_NAME_THE_FIELDS = {"lead-quellen-theirstack.ts", "theirstack-import.ts", "loeschfrist.ts"}


def _reads() -> list[tuple[str, str, str, str, bool]]:
    """(Datei, Node, Tabelle, Operation, hat Feldliste) je Lese-Node auf den vier Tabellen."""
    out = []
    for path in sorted(SRC_DIR.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        tables = dict(_TABLE_CONST.findall(text))
        for typ, block in _blocks(text):
            if typ != AIRTABLE_TYPE:
                continue
            params = block[block.index("parameters:") :]
            op = re.search(r"operation: '(\w+)'", params)
            table = re.search(r"\btable: (\w+)", params)
            name = tables.get(table.group(1), "?") if table else "?"
            if not op or op.group(1) not in READ_OPS or name not in TABLES:
                continue
            has_list = re.search(r"\bfields: (\[|[A-Z_]+\b)", params) is not None
            out.append((path.name, _name(block), name, op.group(1), has_list))
    return out


def _clean(value: Any) -> None:
    text = json.dumps(value, ensure_ascii=False)
    assert MARK not in text, text[:400]
    for field in PERSONAL_FIELDS:
        assert field not in text, field


# ---- 1. Bestand der Lese-Nodes ----------------------------------------------------------------


def test_reads_without_field_list_are_the_checked_ones() -> None:
    reads = _reads()
    assert len(reads) >= 30, "Lese-Nodes nicht gefunden: Aufbau des Quelltexts geändert?"
    without = {(f, n, t, op) for f, n, t, op, has_list in reads if not has_list}
    assert without == READS_WITHOUT_FIELD_LIST, (
        "Lese-Node ohne feste Feldliste dazugekommen oder weggefallen. Ein neuer Node bekommt alle "
        "Felder der Tabelle, auch TheirStack-Datensatz und Hiring-Team: prüfen, was ihm folgt, und "
        "in airtable/schema.md (Abschnitt „TheirStack als Lieferant“) nachtragen."
    )


def test_get_nodes_cannot_be_narrowed() -> None:
    """Jeder ``get`` steht in der Liste: Die Operation liest immer den ganzen Datensatz."""
    gets = {(f, n, t, op) for f, n, t, op, _ in _reads() if op == "get"}
    assert gets <= READS_WITHOUT_FIELD_LIST


def test_quell_laeufe_are_only_read_with_field_list() -> None:
    runs = [r for r in _reads() if r[2] == "Quell-Läufe"]
    assert runs and all(has_list for *_, has_list in runs)


# ---- 2. Wer die Felder beim Namen nennt -------------------------------------------------------


def test_only_imports_and_retention_name_the_fields() -> None:
    naming = set()
    for path in sorted(SRC_DIR.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        if any(field in text for field in ("TheirStack Datensatz", "Hiring-Team")):
            naming.add(path.name)
    assert naming == MAY_NAME_THE_FIELDS


def test_no_workflow_requests_the_lookup_fields_at_the_lead() -> None:
    for path in sorted(SRC_DIR.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        assert "TheirStack Datensatz (Anzeige)" not in text, path.name
        assert "Hiring-Team (Anzeige)" not in text, path.name


# ---- 3. Der Inhalt geht nicht weiter ----------------------------------------------------------


def test_inbound_lookup_answer_carries_no_theirstack_data() -> None:
    data = lookup({**INBOUND_LEAD, **LEAD_FIELDS})
    assert data["identified"] is True
    assert data["matches"][0]["firma"] == INBOUND_LEAD["Firma"]
    _clean(data)


def test_inbound_link_answer_carries_no_theirstack_data() -> None:
    data = link({**INBOUND_LEAD, **LEAD_FIELDS})
    assert data["linked"] is True
    _clean(data)


def test_dispatcher_selection_carries_no_theirstack_data() -> None:
    code = extract_js(load_src("dispatcher.ts"), "Select calls")
    picked = pick(code, [dial_lead(1, **LEAD_FIELDS)])
    assert len(picked) == 1 and picked[0]["lead_id"] == dial_lead(1)["id"]
    _clean(picked)


def test_dispatcher_reservation_carries_no_theirstack_data() -> None:
    lead = {**_fresh_lead(), **LEAD_FIELDS}
    out = _verify(load_src("dispatcher.ts"), lead, _selection(lead["id"], "call-TEST-0001"))
    assert len(out) == 1 and out[0]["json"]["Reservierung"] == "call-TEST-0001"
    _clean(out)


def test_dispatch_metadata_is_built_from_reads_with_field_list() -> None:
    """„Build dispatch“ liest Leads und Anzeigen nur aus Nodes mit fester Feldliste."""
    src = load_src("dispatcher.ts")
    code = extract_js(src, "Build dispatch")
    sources = set(re.findall(r"\$\('([^']+)'\)", code))
    assert not sources & {
        "Find eligible leads",
        "Find more leads",
        "Find priority leads",
        "Re-read lead",
        "Reserve lead",
    }, sources
    with_list = {(n, t) for f, n, t, _, has_list in _reads() if f == "dispatcher.ts" and has_list}
    assert ("Read reservations", "Leads") in with_list
    assert ("Find postings", "Stellenanzeigen") in with_list


def test_mail_carries_no_theirstack_data() -> None:
    out = _render(load_src("mail-senden.ts"), [GENERAL], lead=dict(LEAD_FIELDS))
    assert out["_action"] == "send"
    _clean(out)


def test_invoice_carries_no_theirstack_data() -> None:
    out = _prepare(load_src("zahlung.ts"), Invoice_get_lead=[{**INVOICE_LEAD, **LEAD_FIELDS}])
    assert out["_action"] == "create", out
    _clean(out)


def test_qualify_carries_no_theirstack_data() -> None:
    """„Qualify: compute“ mischt den ganzen Lead in eine Hilfsvariable; hinaus geht nur ``u``."""
    code = extract_js(load_src("agent-tools.ts"), "Qualify: compute")
    req = {**REQ, "tool": "qualify_lead", "seq": 1, "key": "call-TEST-0001:qualify_lead:1"}
    req["args"] = {"active_hiring": True, "urgency": "high"}
    nodes = {
        "Validate request": [req],
        "Load config": config_rows(),
        "Get lead": [{**TOOLS_LEAD, **LEAD_FIELDS}],
    }
    out = first_json(run_node(code, nodes=nodes))
    assert out["_response"]["ok"] is True
    _clean(out)


@pytest.mark.parametrize("existing", [False, True])
def test_leads_from_companies_carry_no_theirstack_data(existing: bool) -> None:
    code = extract_js(load_src("leads-aus-firmen.ts"), "Leads berechnen")
    leads = (
        [{"id": "recLEADTEST000001", "Firma (Datensatz)": ["recF1"], "Status": "new"}]
        if existing
        else []
    )
    nodes = {
        "Firmen lesen": [firma()],
        "Stellenanzeigen lesen": [ad(**AD_FIELDS)],
        "Leads lesen": [{**row, **LEAD_FIELDS} for row in leads],
        "Kampagnen lesen": [],
        "Lead-Regeln lesen": [],
        "Config lesen": config_rows(leads_nur_testdaten="false"),
    }
    out = run_node(code, nodes=nodes, now="2026-12-01T10:00:00+01:00")
    assert out[0]["json"]["_op"] == ("update" if existing else "create"), out
    _clean(out)
