// GENERATED FROM n8n/workflows/templates/leads-aus-firmen.template.ts – do not edit src/leads-aus-firmen.ts by hand.
// Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py  (writes lead-quellen.ts and this workflow).
//
// "StepSales – Leads aus Firmen" (ADR-0015). Manual only. Reads Firmen, Stellenanzeigen, Leads;
// runs lead-core buildLeadRows (evaluateEligibility, scoreLead, routeStrategy) and upserts Leads.
// New leads always Wählbar = aus. Existing leads: only lead-intelligence fields. No Apify, no calls.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEAD_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const OP_IS_UPDATE = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._op }}'), rightValue: 'update', operator: { type: 'string', operation: 'equals' } }], combinator: 'and' } };
const OP_IS_CREATE = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._op }}'), rightValue: 'create', operator: { type: 'string', operation: 'equals' } }], combinator: 'and' } };
const STRIP_OP = 'return $input.all().map((i) => { const j = Object.assign({}, i.json); delete j._op; return { json: j }; });';

const PRE = `__LIB__
`;

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Lauf starten', parameters: {} },
  output: [{ json: {} }]
});

const readFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001', Name: 'TEST Muster GmbH' } }]
});

const readAnzeigen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', Titel: 'Buchhalter (m/w/d)' } }]
});

const readLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Leads lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, options: { fields: ['Firma', 'Telefon', 'Status', 'Nächster Schritt', 'DNC', 'Firmen-Schlüssel', 'Firma (Datensatz)', 'Anzeigen-Titel', 'Anzeige', 'Kampagne', 'Testdaten', 'Eligibility Gründe', 'Geprüft am', 'Prüfung Entscheidung', 'Prüfung am', 'Prüfung Gründe'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEADTEST00001', Firma: 'TEST Alt GmbH' } }]
});

const readKampagnen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagnen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Kampagnen, die neue Leads bekommen dürfen (#215). Start und Ende prüft lead-core.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')", options: { fields: ['Kampagnen-ID', 'Status', 'Start', 'Ende', 'Priorität'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', 'Kampagnen-ID': 'TEST_KAMPAGNE_1', Status: 'Test', Start: '2026-12-01', Priorität: 1 } }]
});

const readRegeln = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regeln lesen',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Aktive Lead-Regeln (#215, #216): entscheiden, ob eine Firma zur Kampagne passt, und liefern Größe, Alter, Anzeigenzahl und zusätzliche Ausschlüsse für die Eligibility.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEAD_REGELN, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Regel', 'Kampagne', 'Aktiv', 'Quellen', 'Anzeige Alter von Tage', 'Anzeige Alter bis Tage', 'Firmengröße von', 'Firmengröße bis', 'Max Anzeigen je Firma', 'Zusätzliche Ausschlüsse', 'Anrufbar Tage nach Abruf'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', Kampagne: ['recKAMPTEST00001'], Aktiv: true } }]
});

const build = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Leads berechnen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const TERMS = __TERMS__;
const BLOCKLIST = __BLOCKLIST__;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
const res = buildLeadRows(rows('Firmen lesen'), rows('Stellenanzeigen lesen'), rows('Leads lesen'), { now: DateTime.now().toISO(), shortageTerms: TERMS, blocklist: BLOCKLIST, campaigns: rows('Kampagnen lesen'), leadRules: rows('Lead-Regeln lesen') });
const out = [];
res.update.forEach((r) => out.push({ json: Object.assign({ _op: 'update' }, r) }));
res.create.forEach((r) => out.push({ json: Object.assign({ _op: 'create' }, r) }));
if (!out.length) out.push({ json: { _op: 'none', skipped: res.skipped } });
return out;`
    }
  },
  output: [{ json: { _op: 'create', Firma: 'TEST Muster GmbH' } }]
});

const isUpdate = node({
  type: 'n8n-nodes-base.filter',
  version: 2.2,
  config: { name: 'Nur bekannte', parameters: OP_IS_UPDATE },
  output: [{ json: {} }]
});

const isCreate = node({
  type: 'n8n-nodes-base.filter',
  version: 2.2,
  config: { name: 'Nur neue', parameters: OP_IS_CREATE },
  output: [{ json: {} }]
});

const stripUpdate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Update vorbereiten', parameters: { mode: 'runOnceForAllItems', jsCode: STRIP_OP } },
  output: [{ json: {} }]
});

const stripCreate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Anlegen vorbereiten', parameters: { mode: 'runOnceForAllItems', jsCode: STRIP_OP } },
  output: [{ json: {} }]
});

const updateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead aktualisieren',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEADTEST00001' } }]
});

const createLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead anlegen',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEADTEST00002' } }]
});

const note = sticky('## StepSales – Leads aus Firmen\nNur manuell (ADR-0015). Liest Firmen, Stellenanzeigen, Leads; lead-core buildLeadRows.\nNeue Leads nur für eligible / needs_review, immer Wählbar = aus (Mensch schaltet frei).\nBekannte Leads: nur Eligibility, Strategie, Score, Firma-Link – Status/Wählbar/DNC bleiben.\nKampagne (#215): neue Leads und bekannte ohne Kampagne bekommen die passende laufende Kampagne mit der höchsten Priorität; eine vorhandene Kampagne bleibt.\nKein Apify, keine Anrufe. Quelle: templates/leads-aus-firmen.template.ts → scripts/gen_lead_quellen.py', [start, build], { color: 4 });

export default workflow('stepsales-leads-aus-firmen', 'StepSales – Leads aus Firmen')
  .add(start)
  .to(readFirmen)
  .to(readAnzeigen)
  .to(readLeads)
  .to(readKampagnen)
  .to(readRegeln)
  .to(build)
  .to(isUpdate)
  .to(stripUpdate)
  .to(updateLead)
  .add(build)
  .to(isCreate)
  .to(stripCreate)
  .to(createLead)
  .add(note);
