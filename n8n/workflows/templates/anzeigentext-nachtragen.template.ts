// GENERATED FROM n8n/workflows/templates/anzeigentext-nachtragen.template.ts – do not edit src/anzeigentext-nachtragen.ts by hand.
// Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py  (embeds lib/lead-core.js and lib/backfill-core.js).
//
// "StepSales – Anzeigentext nachtragen (einmalig)" (#149, ADR-0023). Manual only, one-off.
// Reads the stored Apify results of the lead runs (no new Actor run), maps them with lead-core
// (same logic as "Lead-Quellen") and fills empty fields in Stellenanzeigen and Firmen.
// Default NUR_ZAEHLEN = true: counts only, writes nothing. Never overwrites a filled field.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const APIFY = { apifyApi: newCredential('Apify account') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const OP_IS_AD = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._op }}'), rightValue: 'anzeige', operator: { type: 'string', operation: 'equals' } }], combinator: 'and' } };
const OP_IS_FIRM = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._op }}'), rightValue: 'firma', operator: { type: 'string', operation: 'equals' } }], combinator: 'and' } };
const OP_IS_SUMMARY = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._op }}'), rightValue: 'summary', operator: { type: 'string', operation: 'equals' } }], combinator: 'and' } };
const STRIP_OP = 'return $input.all().map((i) => { const j = Object.assign({}, i.json); delete j._op; return { json: j }; });';

const PRE = `__LIB__
__BACKFILL__
`;

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Lauf starten', parameters: {} },
  output: [{ json: {} }]
});

const settings = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Einstellungen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Schalter: true = nur zählen, nichts schreiben. Für den Schreiblauf in n8n auf false stellen
// (eigene Freigabe des Owners). Im Repo bleibt der Wert true.
const NUR_ZAEHLEN = true;
// Zeitraum der Apify-Läufe (Starttag in UTC, beide Tage eingeschlossen).
const VON = '2026-12-01';
const BIS = '2026-12-04';
// Muss gleich dem Wert „limit“ im Node „Einträge lesen“ sein (ein Test prüft das).
const EINTRAEGE_LIMIT = 1000;
const QUELLEN = [
  { source: 'stellenanzeigen', actor: 'santamaria-automations~stellenanzeigen-de-scraper', act_id: 'Dfb75WHoMMYf9f1hW' },
  { source: 'stepstone', actor: 'valig~stepstone-jobs-scraper', act_id: 'gj3aMAOzl6dC6bpzP' },
];
return QUELLEN.map((q) => ({ json: Object.assign({ nur_zaehlen: NUR_ZAEHLEN, von: VON, bis: BIS, eintraege_limit: EINTRAEGE_LIMIT }, q) }));`
    }
  },
  output: [{ json: { nur_zaehlen: true, von: '2026-12-01', bis: '2026-12-04', eintraege_limit: 1000, source: 'stepstone', actor: 'valig~stepstone-jobs-scraper', act_id: 'gj3aMAOzl6dC6bpzP' } }]
});

const readRuns = node({
  type: '@apify/n8n-nodes-apify.apify',
  version: 2,
  config: {
    name: 'Läufe lesen',
    parameters: {
      resource: 'Actor runs',
      operation: 'Get runs',
      userActorId: { __rl: true, mode: 'id', value: expr('{{ $json.actor }}') },
      offset: 0,
      limit: 200,
      desc: true,
      authentication: 'apifyApi'
    },
    credentials: APIFY
  },
  output: [{ json: { id: 'RUNTEST0000000001', actId: 'gj3aMAOzl6dC6bpzP', status: 'SUCCEEDED', startedAt: '2026-12-04T09:00:00.000Z', defaultDatasetId: 'DATASETTEST000001' } }]
});

const pick = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Datensätze wählen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const cfg = $('Einstellungen').first().json;
const known = Object.create(null);
$('Einstellungen').all().forEach((i) => { known[i.json.act_id] = i.json.source; });
// The Apify node may return one item per run or one item with the list; accept both.
const runs = [];
const take = (r) => { if (r && r.defaultDatasetId && r.startedAt) runs.push(r); };
$('Läufe lesen').all().forEach((item) => {
  const j = item.json || {};
  if (Array.isArray(j.items)) j.items.forEach(take);
  else if (j.data && Array.isArray(j.data.items)) j.data.items.forEach(take);
  else take(j);
});
const seen = new Set();
const out = [];
runs.forEach((r) => {
  const day = String(r.startedAt).slice(0, 10);
  if (day < cfg.von || day > cfg.bis) return;
  if (!known[r.actId] || seen.has(r.defaultDatasetId)) return;
  seen.add(r.defaultDatasetId);
  out.push({ json: { dataset_id: r.defaultDatasetId, source: known[r.actId], run_status: r.status || '', started_at: r.startedAt } });
});
// Fail closed: without stored results there is nothing to fill.
if (!out.length) throw new Error('Keine Apify-Läufe im Zeitraum ' + cfg.von + ' bis ' + cfg.bis + ' gefunden');
return out;`
    }
  },
  output: [{ json: { dataset_id: 'DATASETTEST000001', source: 'stepstone', run_status: 'SUCCEEDED', started_at: '2026-12-04T09:00:00.000Z' } }]
});

const readItems = node({
  type: '@apify/n8n-nodes-apify.apify',
  version: 2,
  config: {
    name: 'Einträge lesen',
    alwaysOutputData: true,
    parameters: {
      resource: 'Datasets',
      operation: 'Get items',
      datasetId: expr('{{ $json.dataset_id }}'),
      offset: 0,
      limit: 1000,
      options: {},
      authentication: 'apifyApi'
    },
    credentials: APIFY
  },
  output: [{ json: { id: 123, title: 'TEST Controller (m/w/d)', url: 'https://www.stepstone.de/TEST', company: { name: 'TEST Muster GmbH' }, textSections: [{ content: '<p>TEST</p>' }] } }]
});

const readAnzeigen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true, options: { fields: ['Anzeigen-Key', 'Quelle', 'PLZ', 'Firma', 'Anzeigentext', 'Adresse (Quelle)', 'Straße'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', 'Anzeigen-Key': 'stepstone:123' } }]
});

const readFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: { fields: ['PLZ', 'Website-Domain', 'Website-Domain Quelle', 'Straße', 'Firmenadresse (Quelle)'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001', PLZ: '50667' } }]
});

const build = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Nachtrag berechnen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const cfg = $('Einstellungen').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
const nowIso = DateTime.now().toISO();
// The source is read from the shape of the item, not from the order of the items.
const sourceOf = (o) => {
  if (Array.isArray(o.textSections) || o.harmonisedId !== undefined) return 'stepstone';
  if (o.description_full !== undefined || o.description_md !== undefined || o.job_url !== undefined) return 'stellenanzeigen';
  return '';
};
const eintraege = $('Einträge lesen').all();
// Fail closed: "Einträge lesen" reads one page per dataset. A full page means entries may be missing,
// so stop instead of filling only a part. Counted per dataset when n8n tells which dataset an item
// came from, otherwise over all items.
const LIMIT = Number(cfg.eintraege_limit) > 0 ? Number(cfg.eintraege_limit) : 1000;
const jeDatensatz = Object.create(null);
let zugeordnet = true;
eintraege.forEach((item) => {
  const pi = Array.isArray(item.pairedItem) ? item.pairedItem[0] : item.pairedItem;
  const idx = pi && typeof pi === 'object' ? pi.item : pi;
  if (typeof idx !== 'number') { zugeordnet = false; return; }
  jeDatensatz[idx] = (jeDatensatz[idx] || 0) + 1;
});
const voll = zugeordnet ? Object.values(jeDatensatz).some((n) => n >= LIMIT) : eintraege.length >= LIMIT;
if (voll) throw new Error('Einträge lesen: ' + LIMIT + ' oder mehr Einträge gelesen. Es können Einträge fehlen. Abbruch, nichts geschrieben.');
const postings = [];
let ohneId = 0;
let unklar = 0;
eintraege.forEach((item) => {
  const o = item.json || {};
  if (!Object.keys(o).length) return;
  if (o.id === undefined || o.id === null || o.id === '') { ohneId += 1; return; }
  const source = sourceOf(o);
  if (!source) { unklar += 1; return; }
  const res = normalizePosting(mapApifyItem(source, o), { source: source, fetched_at: nowIso, provider_run_id: 'nachtrag' });
  if (!res.posting.source_posting_id) { ohneId += 1; return; }
  res.posting.anzeigen_key = res.posting.source + ':' + res.posting.source_posting_id;
  postings.push(res.posting);
});
const res = buildBackfill(postings, rows('Stellenanzeigen lesen'), rows('Firmen lesen'));
const summary = Object.assign({
  _op: 'summary',
  nur_zaehlen: cfg.nur_zaehlen !== false,
  zeitraum: cfg.von + ' bis ' + cfg.bis,
  datensaetze: $('Datensätze wählen').all().length,
  eintraege_gelesen: eintraege.length,
  eintraege_ohne_id: ohneId,
  eintraege_quelle_unklar: unklar,
  lead_core: LEAD_CORE_VERSION,
  backfill: BACKFILL_VERSION,
}, res.summary);
const out = [{ json: summary }];
// Fail closed: only an explicit false writes.
if (cfg.nur_zaehlen !== false) return out;
res.anzeigen.forEach((r) => out.push({ json: Object.assign({ _op: 'anzeige' }, r) }));
res.firmen.forEach((r) => out.push({ json: Object.assign({ _op: 'firma' }, r) }));
return out;`
    }
  },
  output: [{ json: { _op: 'summary', nur_zaehlen: true, anzeigen_zu_aendern: 0, firmen_zu_aendern: 0 } }]
});

const isAd = node({
  type: 'n8n-nodes-base.filter',
  version: 2.2,
  config: { name: 'Nur Anzeigen', parameters: OP_IS_AD },
  output: [{ json: {} }]
});

const isFirm = node({
  type: 'n8n-nodes-base.filter',
  version: 2.2,
  config: { name: 'Nur Firmen', parameters: OP_IS_FIRM },
  output: [{ json: {} }]
});

const isSummary = node({
  type: 'n8n-nodes-base.filter',
  version: 2.2,
  config: { name: 'Nur Zusammenfassung', parameters: OP_IS_SUMMARY },
  output: [{ json: {} }]
});

const stripAd = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Anzeige vorbereiten', parameters: { mode: 'runOnceForAllItems', jsCode: STRIP_OP } },
  output: [{ json: {} }]
});

const stripFirm = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Firma vorbereiten', parameters: { mode: 'runOnceForAllItems', jsCode: STRIP_OP } },
  output: [{ json: {} }]
});

const result = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Ergebnis', parameters: { mode: 'runOnceForAllItems', jsCode: STRIP_OP } },
  output: [{ json: { nur_zaehlen: true } }]
});

const updateAd = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Anzeige aktualisieren',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001' } }]
});

const updateFirm = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firma aktualisieren',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001' } }]
});

const note = sticky('## StepSales – Anzeigentext nachtragen (einmalig)\nNur manuell, einmalig (#149, ADR-0023). Liest die gespeicherten Apify-Ergebnisse der Lead-Läufe (kein neuer Actor-Lauf)\nund füllt leere Felder: Stellenanzeigen (Anzeigentext, Adresse (Quelle), Straße) und Firmen (Straße, Firmenadresse (Quelle), Website-Domain).\nSchalter NUR_ZAEHLEN im Node „Einstellungen“: true = nur zählen, nichts schreiben (Standard). Ergebnis steht im Node „Ergebnis“.\nÜberschreibt nie ein gefülltes Feld. Legt nichts an, ändert keine Leads, wählt nicht.\nQuelle: templates/anzeigentext-nachtragen.template.ts → scripts/gen_lead_quellen.py', { color: 4, width: 1056, height: 256 });

export default workflow('stepsales-anzeigentext-nachtragen', 'StepSales – Anzeigentext nachtragen (einmalig)')
  .add(start)
  .to(settings)
  .to(readRuns)
  .to(pick)
  .to(readItems)
  .to(readAnzeigen)
  .to(readFirmen)
  .to(build)
  .to(isAd)
  .to(stripAd)
  .to(updateAd)
  .add(build)
  .to(isFirm)
  .to(stripFirm)
  .to(updateFirm)
  .add(build)
  .to(isSummary)
  .to(result)
  .add(note);
