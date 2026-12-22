// GENERATED FROM n8n/workflows/templates/leads-aus-firmen.template.ts – do not edit src/leads-aus-firmen.ts by hand.
// Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py  (writes lead-quellen.ts and this workflow).
//
// "StepSales – Leads aus Firmen" (ADR-0015). Manual only. Reads Firmen, Stellenanzeigen, Leads;
// runs lead-core buildLeadRows (evaluateEligibility, scoreLead, routeStrategy) and upserts Leads.
// New leads always Wählbar = aus. Existing leads: only lead-intelligence fields and the campaign (#215). No Apify, no calls.
// #501 (Wiederansprache): a new ad restarts a finished lead, only from the time in Config wiederansprache_ab.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEAD_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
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
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, options: { fields: ['Firma', 'Telefon', 'Status', 'Nächster Schritt', 'DNC', 'Firmen-Schlüssel', 'Firma (Datensatz)', 'Anzeigen-Titel', 'Anzeige', 'Kampagne', 'Testdaten', 'Eligibility Gründe', 'Geprüft am', 'Prüfung Entscheidung', 'Prüfung am', 'Prüfung Gründe', 'Versuche', 'Letzter Versuch', 'Rückruf am', 'Reserviert bis', 'Erstellt am', 'Neuanlauf am', 'Ansprechpartner', 'Rolle', 'E-Mail', 'Fehlernotiz'] } },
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

const readConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Config lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Wiederansprache (#501): wiederansprache_ab schaltet sie ein (leer oder nicht lesbar = aus); max_attempts und retry_cycles sagen, wann die Wählversuche eines Leads verbraucht sind: nach dem kleineren Wert aus max_attempts und retry_cycles × 4, wie in Agent-Tools; loeschfrist_nicht_kunde_monate sagt, ab wann ein Lead ohne Kontaktdaten als geleert gilt (#629); leads_nur_testdaten: nur der Wert false lässt echte Leads zu, sonst schreibt der Lauf nur Leads mit Testdaten (#650).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, filterByFormula: "OR({Schlüssel}='wiederansprache_ab', {Schlüssel}='max_attempts', {Schlüssel}='retry_cycles', {Schlüssel}='loeschfrist_nicht_kunde_monate', {Schlüssel}='leads_nur_testdaten')", options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCFGTEST000001', 'Schlüssel': 'wiederansprache_ab', Wert: '' } }]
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
// createdTime: when Airtable created the record; for an ad that is its first import (#501)
const flat = (j) => Object.assign({ id: j.id, createdTime: j.createdTime }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
// #501: Config for the Wiederansprache. Fail closed: not readable, a key twice or no time = no lead is restarted.
let cfg = {};
try {
  const items = $('Config lesen').all().map((i) => i.json || {});
  if (items.some((j) => j.error)) throw new Error('config');
  items.map(flat).forEach((r) => { const k = String(r['Schlüssel'] || '').trim(); if (k) cfg[k] = k in cfg ? '' : String(r['Wert'] == null ? '' : r['Wert']).trim(); });
} catch (e) { cfg = {}; }
// same limit as "Agent-Tools" (planRetry): at most retry_cycles x 4 attempts; that caps a larger max_attempts on purpose
// A value that is no number counts as missing: otherwise the limit is NaN and no lead ever counts as used up.
const numOr = (v, d) => { const n = Number(v || d); return Number.isFinite(n) ? n : d; };
const maxAttempts = Math.max(1, Math.min(numOr(cfg.max_attempts, 12), Math.max(1, numOr(cfg.retry_cycles, 3)) * 4));
const res = buildLeadRows(rows('Firmen lesen'), rows('Stellenanzeigen lesen'), rows('Leads lesen'), { now: DateTime.now().toISO(), shortageTerms: TERMS, blocklist: BLOCKLIST, campaigns: rows('Kampagnen lesen'), leadRules: rows('Lead-Regeln lesen'), reapproachFrom: cfg.wiederansprache_ab || '', maxAttempts: maxAttempts, deletionMonths: Number(cfg.loeschfrist_nicht_kunde_monate) });
const out = [];
// #650: only the value false lets real leads through. For a known lead its own Testdaten counts:
// a test company can match a real lead by phone or key.
const onlyTest = cfg.leads_nur_testdaten !== 'false';
const testIds = new Set(rows('Leads lesen').filter((l) => l['Testdaten'] === true).map((l) => l.id));
const update = res.update.filter((r) => !onlyTest || testIds.has(r.id));
const create = res.create.filter((r) => !onlyTest || r['Testdaten'] === true);
update.forEach((r) => out.push({ json: Object.assign({ _op: 'update' }, r) }));
create.forEach((r) => out.push({ json: Object.assign({ _op: 'create' }, r) }));
if (onlyTest || !out.length) out.push({ json: { _op: 'none', nur_testdaten: onlyTest, echte_ausgelassen: res.update.length + res.create.length - update.length - create.length, skipped: res.skipped } });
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

const note = sticky('## StepSales – Leads aus Firmen\nNur manuell (ADR-0015). Liest Firmen, Stellenanzeigen, Leads; lead-core buildLeadRows.\nTestschutz (#650): Schreibt nur Leads mit Testdaten, solange Config leads_nur_testdaten nicht false ist. Das Ergebnis von „Leads berechnen“ nennt die ausgelassenen echten Leads.\nNeue Leads nur für eligible / needs_review, immer Wählbar = aus (Mensch schaltet frei).\nBekannte Leads: nur Eligibility, Strategie, Score, Firma-Link – Status/Wählbar/DNC bleiben.\nAusnahme Wiederansprache (#501): Eine neue Anzeige (in Airtable angelegt nach Config wiederansprache_ab) startet einen abgeschlossenen Lead neu – Status new, Wählbar aus, Versuche 0, Kampagne neu nach Priorität. Nie bei DNC. Ohne wiederansprache_ab passiert nichts.\nKampagne (#215): neue Leads und bekannte ohne Kampagne bekommen die passende laufende Kampagne mit der höchsten Priorität; ein Lead wechselt jederzeit in die Kampagne, die nach Priorität gewinnt. Nicht bei DNC, laufendem Anruf, laufendem Kauf oder abgeschlossenem Lead.\nAlter (#215): Ist die Anzeige heute älter als „Anzeige Alter bis Tage“, wird der Lead gesperrt (anzeige_zu_alt); nicht bei vereinbartem Rückruf, Zweittermin, offenem Angebot oder Kauf.\nKein Apify, keine Anrufe. Quelle: templates/leads-aus-firmen.template.ts → scripts/gen_lead_quellen.py', [start, build], { color: 4 });

export default workflow('stepsales-leads-aus-firmen', 'StepSales – Leads aus Firmen')
  .add(start)
  .to(readFirmen)
  .to(readAnzeigen)
  .to(readLeads)
  .to(readKampagnen)
  .to(readRegeln)
  .to(readConfig)
  .to(build)
  .to(isUpdate)
  .to(stripUpdate)
  .to(updateLead)
  .add(build)
  .to(isCreate)
  .to(stripCreate)
  .to(createLead)
  .add(note);
