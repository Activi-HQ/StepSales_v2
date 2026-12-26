// GENERATED FROM n8n/workflows/templates/theirstack-import.template.ts – do not edit
// src/theirstack-import.ts by hand. Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py
// (embeds lib/lead-core.js, lib/theirstack-core.js, search terms, blocklist).
// Test agent/tests/test_theirstack_webhook.py checks it is up to date.
//
// "StepSales – TheirStack-Import" (#258, ADR-0030). In n8n since 2026-12-22 (ID bwVQgIeJ0JszhvjT), inactive (Stand 2026-12-25).
// Trigger 1 (hourly): reads unprocessed events from the buffer that "TheirStack-Eingang" fills,
// maps job.new through lead-core like "Lead-Quellen (TheirStack)", writes Quell-Läufe, Firmen,
// Stellenanzeigen (dataset attached), switches Stellenanzeigen.Online off for job.closed, marks the
// events as processed and writes one line to Fehler-Log. Creates no Leads, does not dial.
// Trigger 2 (daily): monitoring – credits below Config.theirstack_min_credits, days without an event
// above Config.theirstack_max_tage_ohne_ereignis, failed deliveries of the webhook
// Config.theirstack_webhook_id (all open, no value: check off) → Fehler-Log (error); "Alert" sends it.
// Cleans processed buffer rows after Config.theirstack_puffer_tage (open).
// TheirStack docs read 2026-12-11: "Receive TheirStack events", "Verify webhook signatures",
// "Test and recover webhook deliveries", API "List Webhook Events" (GET /v0/webhooks/{id}/events).
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_RUNS = { __rl: true, mode: 'id', value: 'tbl0K4k27sAczQhtM', cachedResultName: 'Quell-Läufe' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
// n8n-Data-Table „StepSales TheirStack-Puffer“ (angelegt am 2026-12-22, ID V8JJ4efvcfKlTKga; im Quelltext weiter über den Namen).
const BUFFER = { __rl: true, mode: 'name', value: 'StepSales TheirStack-Puffer' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const TS = { httpHeaderAuth: newCredential('Theirstack') };
const RUN_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Lauf-ID'], schema: [{ id: 'Lauf-ID', displayName: 'Lauf-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AD_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Anzeigen-Key'], schema: [{ id: 'Anzeigen-Key', displayName: 'Anzeigen-Key', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
// Each stage below returns its rows or one item { _skip: true }. The IF after it sends either all rows
// to the write node or the marker past it, so the next stage runs exactly once (no fan-in of two
// branches with items: that would run the next stage twice).
const NOT_SKIP = { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json._skip }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' };

const PRE = `__LIB__
__TSLIB__
`;

// ---------- Import (stündlich) ----------

const hourly = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.2,
  config: { name: 'Stündlich', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '7 * * * *' }] } } },
  output: [{ json: {} }]
});

const readBuffer = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Puffer lesen',
    notes: 'Höchstens 100 offene Ereignisse je Lauf, älteste zuerst. Ohne offenes Ereignis endet der Lauf hier.',
    parameters: {
      resource: 'row', operation: 'get', dataTableId: BUFFER, matchType: 'allConditions', returnAll: false, limit: 100,
      filters: { conditions: [{ keyName: 'processed', condition: 'isFalse' }] },
      orderBy: true, orderByColumn: 'received_at', orderByDirection: 'ASC'
    }
  },
  output: [{ json: { id: 1, event_id: '1', event_type: 'job.new', job_id: '1', body: '{}', received_at: '2026-12-11T10:00:00.000Z', processed: false } }]
});

const readClosed = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Geschlossene lesen',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Alle job.closed im Puffer, auch verarbeitete: geschlossen ist der Endzustand, auch wenn job.new erst danach kommt.',
    parameters: {
      resource: 'row', operation: 'get', dataTableId: BUFFER, matchType: 'allConditions', returnAll: true,
      filters: { conditions: [{ keyName: 'event_type', condition: 'eq', keyValue: 'job.closed' }] }
    }
  },
  output: [{ json: { id: 2, event_id: '2', event_type: 'job.closed', job_id: '2' } }]
});

const readKnown = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true, filterByFormula: "LEFT({Quell-ID}, 3) = 'ts-'", options: { fields: ['Anzeigen-Key', 'Quell-ID', 'Online', 'TheirStack Datensatz'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', 'Anzeigen-Key': 'indeed:ts-1', 'Quell-ID': 'ts-1', Online: true } }]
});

const readFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: { fields: ['Name', 'Firmen-Schlüssel', 'PLZ', 'Website-Domain', 'Website-Domain Quelle', 'Straße', 'Firmenadresse (Quelle)', 'Telefone', 'Ausschlüsse'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001', Name: 'TEST Alt GmbH', 'Firmen-Schlüssel': 'testalt' } }]
});

const readSwitch = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Schalter lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: '#306: Config.theirstack_original_url. Nur bei true schreibt der Import das Feld Original-URL. Fehlt der Schlüssel oder scheitert die Abfrage, läuft der Import ohne das Feld weiter.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, filterByFormula: "{Schlüssel}='theirstack_original_url'", options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCONFIG00000002', 'Schlüssel': 'theirstack_original_url', 'Wert': '' } }]
});

const build = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Aufbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const TERMS = __TERMS__;
const BLOCKLIST = __BLOCKLIST__;
const now = DateTime.now();
const nowIso = now.toISO();
// #499: Stand-Datum des Abrufs, einheitlich in Europe/Berlin (Stichtag der Agentin).
const today = now.setZone('Europe/Berlin').toISODate();
const run = 'tswh-' + now.setZone('Europe/Berlin').toFormat('yyyyLLdd-HHmmss');
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const digits = (v) => (v != null && /^[0-9]{1,20}$/.test(String(v)) ? String(v) : '');
const switches = $('Schalter lesen').all().map((i) => flat(i.json || {})).filter((r) => r['Schlüssel'] === 'theirstack_original_url');
const withOriginalUrl = switches.length === 1 && cleanText(switches[0]['Wert']) === 'true';
const buffer = $('Puffer lesen').all().map((i) => i.json || {}).filter((r) => r.event_id);
const known = $('Stellenanzeigen lesen').all().map((i) => flat(i.json)).filter((r) => r.id);
const knownByQid = Object.create(null);
known.forEach((r) => { if (r['Quell-ID']) knownByQid[r['Quell-ID']] = r; });
// Closed is the final state (order of delivery is not guaranteed): every job.closed ever buffered counts.
const closed = new Set();
$('Geschlossene lesen').all().forEach((i) => { const j = i.json || {}; if (j.event_type === 'job.closed' && digits(j.job_id)) closed.add(digits(j.job_id)); });
const result = Object.create(null);
const seenEvents = new Set();
const seenJobs = new Set();
const jobs = [];
const count = { events: buffer.length, neu: 0, geschlossen: 0, nicht_gespeichert: 0, andere: 0, wiederholt: 0 };
const giveUp = [];
buffer.forEach((r) => {
  if (seenEvents.has(r.event_id)) { result[r.event_id] = result[r.event_id] || 'doppelt im Puffer'; return; }
  seenEvents.add(r.event_id);
  let ev = null;
  try { ev = JSON.parse(r.body); } catch (e) { ev = null; }
  if (!ev || typeof ev !== 'object' || Array.isArray(ev)) { result[r.event_id] = 'unlesbar'; count.andere += 1; return; }
  const p = ev.payload && typeof ev.payload === 'object' ? ev.payload : {};
  const jid = digits(p.id);
  if (ev.type === 'job.closed') {
    count.geschlossen += 1;
    if (!jid) { result[r.event_id] = 'geschlossen ohne Anzeigen-id'; return; }
    closed.add(jid);
    result[r.event_id] = 'geschlossen';
    return;
  }
  if (ev.type !== 'job.new') { result[r.event_id] = 'Art nicht verarbeitet: ' + String(ev.type).slice(0, 40); count.andere += 1; return; }
  count.neu += 1;
  if (!jid) { result[r.event_id] = 'Anzeige ohne id'; return; }
  // Same ad twice (two webhooks or a retry with a new event id): one row; Anzeigen-Key does the rest.
  if (seenJobs.has(jid)) { result[r.event_id] = 'Anzeige doppelt geliefert'; return; }
  seenJobs.add(jid);
  // Schon im letzten Lauf gespeichert und gezählt, nur der Anhang fehlte: kein zweiter Credit.
  const again = String(r.result || '').startsWith('Anhang nicht hochgeladen');
  if (again) count.wiederholt += 1;
  if (again && now.diff(DateTime.fromISO(String(r.received_at || '')), 'hours').hours >= 24) giveUp.push(r.event_id);
  jobs.push({ event_id: r.event_id, job: p, again: again });
});
const runs = Object.create(null);
const runOf = (f) => (runs[f] = runs[f] || { fundort: f, run_id: f + ':' + run, gelesen: 0, credits: 0, gueltig: 0, errors: [] });
const postings = [];
const extras = Object.create(null);
const raw = Object.create(null);
const eventOf = Object.create(null);
jobs.forEach(({ event_id, job, again }) => {
  const m = mapTheirStackItem(job, {});
  // Every delivered ad is paid, so it is stored with its reason when it does not fit (like the API import).
  // The adapter leaves the source empty for LinkedIn (ADR-0015); then the permitted portal of the other URL
  // is the Quelle and the error stays. No permitted portal at all: no valid Quelle, so no row.
  const source = m.source || [job.source_url, job.url].map((u) => portalOfUrl(u).portal).find((x) => SOURCES.includes(x)) || '';
  if (!source) { count.nicht_gespeichert += 1; result[event_id] = 'nicht gespeichert: ' + (m.errors.join(', ') || 'fundort_unbekannt'); return; }
  const st = runOf(source);
  st.gelesen += 1;
  if (!again) st.credits += 1;
  const res = normalizePosting(m.item, { source: source, fetched_at: nowIso, provider_run_id: st.run_id });
  const key = source + ':' + res.posting.source_posting_id;
  const errors = res.errors.concat(m.errors);
  if (!res.posting.company_key) errors.push('company_key_missing');
  const old = knownByQid[res.posting.source_posting_id];
  res.posting.source = source;
  res.posting.anzeigen_key = key;
  res.posting.errors = [...new Set(errors)];
  res.posting.online = m.extra.online !== false && !closed.has(digits(job.id)) && !(old && old['Online'] === false);
  res.posting.hiring_team_text = m.extra.hiring_team_text || '';
  res.posting.original_url = withOriginalUrl ? m.extra.original_url : '';
  res.posting.firm_ads_30_days = m.extra.posting_count_30d;
  res.posting.firm_ads_stand = today;
  if (!res.posting.errors.length) st.gueltig += 1;
  else st.errors.push(key + ': ' + res.posting.errors.join(', '));
  postings.push(res.posting);
  extras[key] = m.extra;
  raw[key] = job;
  eventOf[key] = event_id;
  result[event_id] = res.posting.errors.length ? 'gespeichert mit Fehler: ' + res.posting.errors.join(', ') : 'gespeichert';
});
const existing = $('Firmen lesen').all().map((i) => flat(i.json)).filter((r) => r.id).map((r) => ({ id: r.id, name: r['Name'] || '', company_key: r['Firmen-Schlüssel'] || '', postal_code: r['PLZ'] || '', website_domain: r['Website-Domain'] || '', website_domain_source: r['Website-Domain Quelle'] || '', street: r['Straße'] || '', company_address_text: r['Firmenadresse (Quelle)'] || '', phones: String(r['Telefone'] || '').split('\\n') }));
// What an earlier run excluded stays excluded (same rule as "Lead-Quellen (TheirStack)").
const knownEx = Object.create(null);
$('Firmen lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r.id) knownEx[r.id] = arr(r['Ausschlüsse']).map(cleanText).filter(Boolean); });
const valid = postings.filter((p) => !p.errors.length);
const byKey = Object.create(null);
valid.forEach((p) => { byKey[p.source + ':' + p.source_posting_id] = p; });
const companies = groupCompanies(valid, existing).map((c) => {
  const ps = c.postings.map((k) => byKey[k]).filter(Boolean).map((p) => Object.assign({}, p, { last_seen_at: p.fetched_at }));
  const signals = extractSignals(ps, { now: nowIso, shortageTerms: TERMS });
  const size = ps.map((p) => p.company_size_hint).find(Boolean) || '';
  const ex = detectExclusions(c.name, ps.map((p) => p.title), BLOCKLIST);
  ps.forEach((p) => { ((extras[p.anzeigen_key] || {}).exclusions || []).forEach((x) => ex.push(x)); });
  (c.id ? knownEx[c.id] || [] : []).forEach((x) => ex.push(x));
  if (c.postings.length > MAX_POSTINGS_PER_COMPANY) ex.push('zu_viele_anzeigen');
  const sz = parseSize(size);
  if (sz && sz.min > SIZE_MAX) ex.push('zu_gross');
  return Object.assign(c, {
    city: (ps.find((p) => p.location_city) || {}).location_city || '',
    legal_form: (ps.find((p) => p.legal_form) || {}).legal_form || '',
    size_hint: size,
    size_source: size ? 'theirstack' : '',
    exclusions: [...new Set(ex)],
    signals: signals,
  });
});
// job.closed for ads stored earlier: Online off. Ads written in this run already carry it.
const writing = new Set(postings.map((p) => p.anzeigen_key));
const closeRows = known.filter((r) => {
  const m = String(r['Quell-ID'] || '').match(/^ts-([0-9]{1,20})$/);
  return m && closed.has(m[1]) && r['Online'] !== false && !writing.has(r['Anzeigen-Key']);
}).map((r) => ({ id: r.id, 'Online': false }));
const closedUnknown = [...closed].filter((id) => !knownByQid['ts-' + id] && !postings.some((p) => p.source_posting_id === 'ts-' + id)).length;
return [{ json: {
  now: nowIso, run: run, runs: Object.values(runs), postings: postings, companies: companies, raw: raw,
  close_rows: closeRows, closed_unknown: closedUnknown, count: count,
  results: buffer.map((r) => ({ event_id: r.event_id, result: result[r.event_id] || 'unbekannt' })),
  event_of: eventOf, give_up: giveUp,
} }];`
    }
  },
  output: [{ json: { now: '2026-12-11T10:07:00+01:00', run: 'tswh-20261211-100700', runs: [], postings: [], companies: [], raw: {}, close_rows: [], closed_unknown: 0, count: {}, results: [] } }]
});

const runRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Läufe vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const LEAD_CORE_VERSION = '__LIB_VERSION__';
const THEIRSTACK_CORE_VERSION = '__TS_VERSION__';
const b = $('Aufbereiten').first().json;
// One run per Fundort and import, like one run per pot in "Lead-Quellen (TheirStack)".
const out = b.runs.map((r) => ({
  'Lauf-ID': r.run_id,
  'Quelle': r.fundort,
  'Provider': 'theirstack',
  'Provider Run-ID': r.run_id,
  'Status': r.errors.length ? (r.gueltig ? 'partial' : 'failed') : 'succeeded',
  'Gestartet': b.now,
  'Beendet': DateTime.now().toISO(),
  'Anzeigen gelesen': r.gelesen,
  'Anzeigen gültig': r.gueltig,
  'Fehler': r.errors.slice(0, 20).join('\\n'),
  'Lib-Version': LEAD_CORE_VERSION + ' / theirstack-core ' + THEIRSTACK_CORE_VERSION,
  'Testdaten': false,
  'Topf': 'Webhook',
  // One credit per delivered job.new (TheirStack bills on finding, also over the webhook); computed, not read.
  'Credits verbraucht': r.credits,
}));
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { 'Lauf-ID': 'indeed:tswh-20261211-100700', Provider: 'theirstack' } }]
});

const hasRuns = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Läufe?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});

const saveRuns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quell-Läufe speichern',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, columns: RUN_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUNTEST000001', fields: { 'Lauf-ID': 'indeed:tswh-20261211-100700' } } }]
});

const knownRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Bekannte Firmen',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const KNOWN = true;
const b = $('Aufbereiten').first().json;
const out = b.companies.filter((c) => !!c.id === KNOWN).map((c) => {
  const row = {
    'Name': c.name,
    'Firmen-Schlüssel': c.company_key,
    'PLZ': c.postal_code,
    'Website-Domain': c.website_domain,
    'Telefone': c.phones.join('\\n'),
    'Signale': c.signals.map((s) => s.id),
    'Signal-Belege': JSON.stringify(c.signals).slice(0, 90000),
    'Zuletzt gesehen': b.now,
    'Testdaten': false,
  };
  if (c.website_domain_source) row['Website-Domain Quelle'] = c.website_domain_source;
  if (c.street) row['Straße'] = c.street;
  if (c.company_address_text) row['Firmenadresse (Quelle)'] = c.company_address_text;
  if (c.city) row['Ort'] = c.city;
  if (c.legal_form) row['Rechtsform'] = c.legal_form;
  if (c.size_hint) { row['Größe'] = c.size_hint; row['Größe Quelle'] = c.size_source; }
  if (c.exclusions.length) row['Ausschlüsse'] = c.exclusions;
  // #518: the review note of a known company is a human's to change; only a new company gets one
  if (c.id) row.id = c.id; else { row['Zuerst gesehen'] = b.now; row['Abgleich'] = c.status; row['Prüfen gegen'] = c.needs_review_with || ''; }
  return row;
});
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const newRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Neue Firmen',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const KNOWN = false;
const b = $('Aufbereiten').first().json;
const out = b.companies.filter((c) => !!c.id === KNOWN).map((c) => {
  const row = {
    'Name': c.name,
    'Firmen-Schlüssel': c.company_key,
    'PLZ': c.postal_code,
    'Website-Domain': c.website_domain,
    'Telefone': c.phones.join('\\n'),
    'Signale': c.signals.map((s) => s.id),
    'Signal-Belege': JSON.stringify(c.signals).slice(0, 90000),
    'Zuletzt gesehen': b.now,
    'Testdaten': false,
  };
  if (c.website_domain_source) row['Website-Domain Quelle'] = c.website_domain_source;
  if (c.street) row['Straße'] = c.street;
  if (c.company_address_text) row['Firmenadresse (Quelle)'] = c.company_address_text;
  if (c.city) row['Ort'] = c.city;
  if (c.legal_form) row['Rechtsform'] = c.legal_form;
  if (c.size_hint) { row['Größe'] = c.size_hint; row['Größe Quelle'] = c.size_source; }
  if (c.exclusions.length) row['Ausschlüsse'] = c.exclusions;
  // #518: the review note of a known company is a human's to change; only a new company gets one
  if (c.id) row.id = c.id; else { row['Zuerst gesehen'] = b.now; row['Abgleich'] = c.status; row['Prüfen gegen'] = c.needs_review_with || ''; }
  return row;
});
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const hasKnown = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Bekannte Firmen?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});
const hasNew = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Neue Firmen?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});

const updateFirma = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firma aktualisieren',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001' } }]
});

const createFirma = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firma anlegen',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00002' } }]
});

const rereadFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen neu lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: { fields: ['Firmen-Schlüssel', 'PLZ', 'Website-Domain', 'Website-Domain Quelle'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00002', 'Firmen-Schlüssel': 'testmuster', PLZ: '50667' } }]
});

const postingRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anzeigen vorbereiten',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const firmen = $('Firmen neu lesen').all().map((i) => flat(i.json)).filter((r) => r.id);
const runIds = Object.create(null);
if ($('Quell-Läufe speichern').isExecuted) $('Quell-Läufe speichern').all().map((i) => flat(i.json)).forEach((r) => { if (r.id && r['Lauf-ID']) runIds[r['Lauf-ID']] = r.id; });
const firmaFor = Object.create(null);
b.companies.forEach((c) => {
  let f = c.id ? firmen.find((x) => x.id === c.id) : null;
  if (!f && c.website_domain && ['website', 'theirstack'].includes(c.website_domain_source)) f = firmen.find((x) => x['Website-Domain'] === c.website_domain && x['Website-Domain Quelle'] !== 'email');
  if (!f && c.postal_code) f = firmen.find((x) => x['Firmen-Schlüssel'] === c.company_key && x['PLZ'] === c.postal_code);
  if (!f) {
    const same = firmen.filter((x) => x['Firmen-Schlüssel'] === c.company_key);
    if (same.length === 1) f = same[0];
    else if (!c.postal_code) { const noPlz = same.filter((x) => !x['PLZ']); if (noPlz.length === 1) f = noPlz[0]; }
  }
  c.postings.forEach((k) => { if (f) firmaFor[k] = f.id; });
});
const out = b.postings.map((p) => {
  const row = {
    'Anzeigen-Key': p.anzeigen_key,
    'Quelle': p.source,
    'Quell-ID': p.source_posting_id,
    'URL': p.source_url,
    'Titel': p.title,
    'Firma (wie gedruckt)': p.company_name,
    'Sprache': p.language || 'unbekannt',
    'Abgerufen am': p.fetched_at,
    'Zuletzt gesehen': p.fetched_at,
    'Online': p.online !== false,
    'Fehler': p.errors.join('\\n'),
    'Testdaten': false,
  };
  if (p.posting_text) row['Anzeigentext'] = p.posting_text;
  if (p.address_text) row['Adresse (Quelle)'] = p.address_text;
  if (p.address_street) row['Straße'] = p.address_street;
  if (p.location_city) row['Ort'] = p.location_city;
  if (p.postal_code) row['PLZ'] = p.postal_code;
  if (p.published_at) row['Veröffentlicht am'] = p.published_at;
  if (p.contact_name) row['Kontakt Name'] = p.contact_name;
  if (p.contact_role) row['Kontakt Rolle'] = p.contact_role;
  if (p.contact_phone) row['Kontakt Telefon'] = p.contact_phone;
  if (p.contact_email) row['Kontakt E-Mail'] = p.contact_email;
  // Stored for comparison only; never a contact for the call (ADR-0014 F1, ADR-0030).
  if (p.hiring_team_text) row['Hiring-Team (TheirStack)'] = p.hiring_team_text;
  // #306: only with Config theirstack_original_url = true; Airtable refuses a field that does not exist.
  if (p.original_url) row['Original-URL'] = p.original_url;
  // #499: Anzahl der Anzeigen der Firma bei TheirStack in den letzten 30 Tagen (company_object.num_jobs_last_30_days),
  // Momentaufnahme beim Abruf dieser Anzeige. Fehlt oder ungültig (z. B. Apify): Felder bleiben leer.
  if (Number.isInteger(p.firm_ads_30_days) && p.firm_ads_30_days >= 0 && p.firm_ads_stand) {
    row['Anzahl Anzeigen 30 Tage'] = p.firm_ads_30_days;
    row['Anzahl Anzeigen Stand'] = p.firm_ads_stand;
  }
  if (firmaFor[p.anzeigen_key]) row['Firma'] = [firmaFor[p.anzeigen_key]];
  if (runIds[p.provider_run_id]) row['Quell-Lauf'] = [runIds[p.provider_run_id]];
  return row;
});
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { 'Anzeigen-Key': 'indeed:ts-1' } }]
});

const hasPostings = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Anzeigen?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});

const savePostings = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen speichern',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, columns: AD_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001' } }]
});

const attachRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anhänge vorbereiten',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// The upload adds a file; an ad that already has its dataset gets no second one.
const has = Object.create(null);
$('Stellenanzeigen lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r['Anzeigen-Key'] && Array.isArray(r['TheirStack Datensatz']) && r['TheirStack Datensatz'].length) has[r['Anzeigen-Key']] = true; });
const out = [];
if ($('Stellenanzeigen speichern').isExecuted) $('Stellenanzeigen speichern').all().map((i) => flat(i.json)).forEach((r) => {
  const key = r['Anzeigen-Key'];
  const data = key ? b.raw[key] : null;
  if (!r.id || !data || has[key]) return;
  out.push({
    record_id: r.id,
    anzeigen_key: key,
    filename: 'theirstack-' + key.replace(/[^A-Za-z0-9-]+/g, '-') + '.json',
    // Complete and unchanged, as TheirStack delivered it (owner decision 2026-12-09, 23:57).
    file: Buffer.from(JSON.stringify(data, null, 2), 'utf8').toString('base64'),
  });
});
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { record_id: 'recADTEST0000001', anzeigen_key: 'indeed:ts-1', filename: 'theirstack-indeed-ts-1.json', file: 'e30=' } }]
});

const hasUpload = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Anhänge?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});

const upload = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Datensatz hochladen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: expr('https://content.airtable.com/v0/appLXW1HK6fe213yO/{{ $json.record_id }}/fldb5eKbkZ2GkK87U/uploadAttachment'), authentication: 'predefinedCredentialType', nodeCredentialType: 'airtableTokenApi',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr("{{ JSON.stringify({ contentType: 'application/json', filename: $json.filename, file: $json.file }) }}"),
      options: { batching: { batch: { batchSize: 4, batchInterval: 1000 } }, timeout: 60000 }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', fields: {} } }]
});

const closeRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Geschlossene vorbereiten',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `const out = $('Aufbereiten').first().json.close_rows;
return out.length ? out.map((j) => ({ json: j })) : [{ json: { _skip: true } }];` }
  },
  output: [{ json: { id: 'recADTEST0000001', Online: false } }]
});

const hasClose = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: { name: 'Geschlossene?', parameters: { conditions: NOT_SKIP } },
  output: [{ json: {} }]
});

const setOffline = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Online aus',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001' } }]
});

const bufferRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Puffer-Ergebnis',
    executeOnce: true,
    notes: 'Erst nach allen Schreibschritten: Bricht der Lauf vorher ab, bleiben die Ereignisse offen und der nächste Lauf nimmt sie wieder (Upsert über Anzeigen-Key, kein zweiter Anhang).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const at = DateTime.now().toUTC().toISO();
const idxOf = (pi) => (Array.isArray(pi) ? (pi[0] && pi[0].item) : (pi && pi.item)) || 0;
// A failed upload leaves its event open: the next run upserts the same ad again and uploads the
// dataset then (the ad has no attachment yet, so no second one).
const retry = new Set();
if ($('Datensatz hochladen').isExecuted) {
  const sent = $('Anhänge vorbereiten').all();
  $('Datensatz hochladen').all().forEach((it) => {
    if (!(it.json && it.json.error)) return;
    const key = ((sent[idxOf(it.pairedItem)] || {}).json || {}).anzeigen_key;
    const ev = key && (b.event_of || {})[key];
    if (ev) retry.add(ev);
  });
}
// Nach 24 Stunden ohne Erfolg aufgeben, sonst belegen solche Ereignisse die 100 Plätze je Lauf.
const giveUp = new Set(b.give_up || []);
return b.results.map((r) => {
  const failed = retry.has(r.event_id);
  const open = failed && !giveUp.has(r.event_id);
  return { json: {
    event_id: r.event_id,
    processed: !open,
    processed_at: open ? '' : at,
    result: open ? 'Anhang nicht hochgeladen, nächster Lauf versucht es wieder' : failed ? 'Anhang fehlt, nach 24 Stunden aufgegeben' : String(r.result).slice(0, 500),
  } };
});`
    }
  },
  output: [{ json: { event_id: '1', processed: true, processed_at: '2026-12-11T09:08:00.000Z', result: 'gespeichert' } }]
});

const markBuffer = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Puffer markieren',
    alwaysOutputData: true,
    parameters: {
      resource: 'row', operation: 'update', dataTableId: BUFFER, matchType: 'allConditions',
      filters: { conditions: [{ keyName: 'event_id', condition: 'eq', keyValue: expr('{{ $json.event_id }}') }] },
      columns: {
        mappingMode: 'defineBelow',
        value: { processed: expr('{{ $json.processed }}'), processed_at: expr('{{ $json.processed_at }}'), result: expr('{{ $json.result }}') },
        schema: [
          { id: 'processed', displayName: 'processed', required: false, defaultMatch: false, display: true, type: 'boolean', canBeUsedToMatch: true },
          { id: 'processed_at', displayName: 'processed_at', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'result', displayName: 'result', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true }
        ]
      }
    }
  },
  output: [{ json: { id: 1 } }]
});

const overview = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Übersicht',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const c = b.count;
let uploads = 0;
let uploadErrors = 0;
if ($('Datensatz hochladen').isExecuted) $('Datensatz hochladen').all().forEach((i) => { if (i.json && i.json.error) uploadErrors += 1; else uploads += 1; });
const read = b.runs.reduce((s, r) => s + r.gelesen, 0);
const valid = b.runs.reduce((s, r) => s + r.gueltig, 0);
const problems = b.runs.reduce((s, r) => s.concat(r.errors), []);
if (uploadErrors) problems.push('Anhänge nicht hochgeladen: ' + uploadErrors + ' (nächster Lauf versucht es wieder, nach 24 Stunden wird aufgegeben)');
if (c.nicht_gespeichert) problems.push('job.new ohne erlaubten Fundort (kein Portal aus SOURCES), nicht gespeichert: ' + c.nicht_gespeichert);
if (c.andere) problems.push('Ereignisse unlesbar oder anderer Art: ' + c.andere);
const lines = [
  'Import ' + b.run + ': Ereignisse ' + c.events + ' (job.new ' + c.neu + ', job.closed ' + c.geschlossen + ', andere ' + c.andere + ')',
  'Anzeigen gespeichert ' + read + ', davon gültig ' + valid + ', Firmen ' + b.companies.length + ', Anhänge ' + uploads,
  'Online aus gesetzt ' + b.close_rows.length + ', job.closed für noch unbekannte Anzeige ' + b.closed_unknown + ' (kein Fehler: Reihenfolge ist nicht garantiert)',
  'Credits (gerechnet): ' + (c.neu + c.geschlossen - (c.wiederholt || 0)) + ' = je Zustellung von job.new und job.closed einer',
].concat(b.runs.map((r) => r.fundort + ': gelesen ' + r.gelesen + ', gültig ' + r.gueltig));
if (problems.length) lines.push('', 'Auffälligkeiten:');
problems.slice(0, 50).forEach((p) => lines.push('- ' + p));
return [{ json: {
  'Kurztext': 'TheirStack-Import · ' + b.run,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': problems.length ? 'warn' : 'info',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – TheirStack-Import',
  'Meldung': lines.join('\\n').slice(0, 90000),
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { Kurztext: 'TheirStack-Import · tswh-20261211-100700', Stufe: 'info' } }]
});

const logRun = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Import protokollieren',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000001' } }]
});

// ---------- Überwachung (täglich) ----------

const daily = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.2,
  config: { name: 'Täglich', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '41 6 * * *' }] } } },
  output: [{ json: {} }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Config lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, filterByFormula: "LEFT({Schlüssel}, 11) = 'theirstack_'", options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'theirstack_min_credits', 'Wert': '' } }]
});

const balance = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Guthaben lesen',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: { method: 'GET', url: 'https://api.theirstack.com/v1/billing/credit-balance', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', options: {} },
    credentials: TS
  },
  output: [{ json: { credits: 350, used_credits: 92, credits_left: 258 } }]
});

const webhookIdNode = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Webhook-ID',
    executeOnce: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const row = $('Config lesen').all().map((i) => flat(i.json)).find((r) => r['Schlüssel'] === 'theirstack_webhook_id') || {};
const v = String(row['Wert'] || '').trim();
// Empty or not a number: no request to TheirStack at all.
return [{ json: { webhook_id: /^[0-9]{1,12}$/.test(v) ? v : '' } }];`
    }
  },
  output: [{ json: { webhook_id: '123' } }]
});

const hasWebhookId = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Webhook-ID gesetzt?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.webhook_id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { webhook_id: '123' } }]
});

const failedEvents = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Fehlzustellungen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'GET /v0/webhooks/{id}/events?status=FAILED (API-Referenz „List Webhook Events“, gelesen 2026-12-11): Liste von WebhookEvent mit status, response_status_code, response_body. Ein Aufruf am Tag; ob er Credits kostet, sagt die Referenz nicht.',
    parameters: {
      method: 'GET',
      url: expr('https://api.theirstack.com/v0/webhooks/{{ $json.webhook_id }}/events'),
      authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth',
      sendQuery: true, queryParameters: { parameters: [{ name: 'status', value: 'FAILED' }, { name: 'limit', value: '100' }] },
      options: {}
    },
    credentials: TS
  },
  output: [{ json: { id: 7, webhook_id: 123, event_type: 'job.new', status: 'FAILED', response_status_code: 500, response_body: 'TEST', triggered_at: '2026-12-11T08:00:00Z' } }]
});

const lastEvent = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Letztes Ereignis',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'row', operation: 'get', dataTableId: BUFFER, returnAll: false, limit: 1, orderBy: true, orderByColumn: 'received_at', orderByDirection: 'DESC' }
  },
  output: [{ json: { id: 1, event_id: '1', received_at: '2026-12-11T10:00:00.000Z' } }]
});

const check = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Prüfen',
    notes: 'Schwellen und Webhook-ID aus Config. Ohne Wert ist die Prüfung aus (Werte entscheidet Denis). Meldungen als Fehler-Log-Zeilen mit Stufe error; „Alert“ sendet sie.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const cfg = {};
$('Config lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = r; });
// Whole number >= 0 from Config (up to 12 digits, like the webhook id in „Webhook-ID“), else null
// (= check off). No default: the thresholds are open (#258).
const num = (k) => { const v = String((cfg[k] && cfg[k]['Wert']) || '').trim(); return /^[0-9]{1,12}$/.test(v) ? Number(v) : null; };
const minCredits = num('theirstack_min_credits');
const maxQuiet = num('theirstack_max_tage_ohne_ereignis');
const keepDays = num('theirstack_puffer_tage');
const webhookId = num('theirstack_webhook_id');
const now = DateTime.now();
const day = now.setZone('Europe/Berlin').toFormat('yyyy-LL-dd');
const rows = [];
const add = (kurz, meldung) => rows.push({ 'Kurztext': kurz + ' · ' + day, 'Zeit': now.toUTC().toISO(), 'Stufe': 'error', 'Quelle': 'n8n', 'Workflow': 'StepSales – TheirStack-Import', 'Meldung': meldung, 'Testdaten': false });
const bal = $('Guthaben lesen').first().json || {};
const left = typeof bal.credits_left === 'number' ? bal.credits_left : null;
if (minCredits !== null) {
  if (left === null) add('TheirStack-Guthaben nicht lesbar', 'Die Abfrage des Guthabens ist gescheitert. Credential „Theirstack“ und Erreichbarkeit prüfen.');
  else if (left < minCredits) add('TheirStack-Guthaben niedrig', 'Noch ' + left + ' Credits, Schwelle ' + minCredits + ' (Config.theirstack_min_credits). Ist das Guthaben leer, steht die Beobachtung still.');
}
const last = ($('Letztes Ereignis').first().json || {}).received_at;
const lastAt = last ? DateTime.fromISO(String(last)) : null;
if (maxQuiet !== null) {
  const quiet = lastAt && lastAt.isValid ? Math.floor(now.diff(lastAt, 'days').days) : null;
  // Empty buffer: no event yet, or the cleanup removed the last one (older than theirstack_puffer_tage).
  if (quiet === null) add('TheirStack: kein Ereignis im Puffer', 'Im Puffer liegt kein Ereignis: noch keins angekommen oder alle älter als Config.theirstack_puffer_tage und gelöscht. Webhook aktiv? Guthaben? Tageslimit? Suche trifft Neues? (Skill stepsales-theirstack-betrieb)');
  else if (quiet > maxQuiet) add('TheirStack: ' + quiet + ' Tage ohne Ereignis', 'Letztes Ereignis am ' + lastAt.setZone('Europe/Berlin').toFormat('dd.LL.yyyy HH:mm') + ', Schwelle ' + maxQuiet + ' Tage (Config.theirstack_max_tage_ohne_ereignis).');
}
// Failed deliveries (status FAILED): TheirStack retries hourly for 2 days, then they stay failed until
// resent. Any failed event is reported; there is no threshold to decide here.
if (webhookId !== null && $('Fehlzustellungen lesen').isExecuted) {
  const got = $('Fehlzustellungen lesen').all().map((i) => i.json || {});
  const failed = got.filter((e) => e.status === 'FAILED' && e.webhook_id === webhookId);
  if (got.some((e) => e.error)) add('TheirStack-Zustellungen nicht lesbar', 'Die Abfrage der fehlgeschlagenen Zustellungen von Webhook ' + webhookId + ' ist gescheitert. Credential „Theirstack“ und Config.theirstack_webhook_id prüfen.');
  else if (failed.length) {
    const codes = [...new Set(failed.map((e) => String(e.response_status_code == null ? 'keine Antwort' : e.response_status_code)))].slice(0, 5).join(', ');
    const last = failed.map((e) => String(e.triggered_at || '')).sort().pop() || '';
    add('TheirStack: ' + (failed.length >= 100 ? 'mindestens 100' : failed.length) + ' fehlgeschlagene Zustellungen', 'Webhook ' + webhookId + ': Status FAILED, Antworten ' + codes + ', letzte ' + last + '. Wird 2 Tage stündlich wiederholt, danach nur von Hand nachsenden (Skill stepsales-theirstack-betrieb).');
  }
}
// Cleanup of processed buffer rows only with a value; empty = keep everything.
const cutoff = keepDays !== null && keepDays > 0 ? now.minus({ days: keepDays }).toUTC().toISO() : '';
return [{ json: { rows: rows, cutoff: cutoff, credits_left: left, last_event: last || '' } }];`
    }
  },
  output: [{ json: { rows: [], cutoff: '', credits_left: 258, last_event: '2026-12-11T10:00:00.000Z' } }]
});

const isCleanup = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Puffer aufräumen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.cutoff }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: {} }]
});

const cleanup = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Puffer aufräumen',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Löscht nur verarbeitete Ereignisse, die älter als Config.theirstack_puffer_tage sind, nie job.closed: geschlossen bleibt geschlossen, auch wenn job.new erst Wochen später kommt (Graphify, PR #349). job.closed trägt nur id und closed_at. Ohne Wert läuft dieser Node nicht.',
    parameters: {
      resource: 'row', operation: 'deleteRows', dataTableId: BUFFER, matchType: 'allConditions',
      filters: { conditions: [{ keyName: 'processed', condition: 'isTrue' }, { keyName: 'event_type', condition: 'neq', keyValue: 'job.closed' }, { keyName: 'received_at', condition: 'lt', keyValue: expr("{{ $('Prüfen').first().json.cutoff }}") }] }
    }
  },
  output: [{ json: { id: 1 } }]
});

const alertRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Meldungen',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `return $('Prüfen').first().json.rows.map((r) => ({ json: r }));` }
  },
  output: [{ json: { Kurztext: 'TheirStack-Guthaben niedrig · 2026-12-11', Stufe: 'error' } }]
});

const writeAlerts = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Meldungen schreiben',
    notes: 'Upsert über Kurztext (mit Datum): je Prüfung und Tag höchstens eine Zeile.',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000002' } }]
});

const note = sticky('## StepSales – TheirStack-Import (#258)\nStündlich: offene Ereignisse aus dem Puffer (gefüllt von „TheirStack-Eingang“) → lead-core → Quell-Läufe, Firmen, Stellenanzeigen mit Datensatz; job.closed → Online aus. Danach Ereignisse als verarbeitet markieren und eine Zeile ins Fehler-Log. Legt KEINE Leads an und wählt nicht.\nTäglich: Guthaben, fehlgeschlagene Zustellungen und Tage ohne Ereignis gegen Config (theirstack_min_credits, theirstack_webhook_id, theirstack_max_tage_ohne_ereignis; ohne Wert aus) → Fehler-Log (error), „Alert“ meldet. Puffer aufräumen nur mit Config.theirstack_puffer_tage.\nKein Error-Workflow „Fehler-Stopp“ anhängen: er würde das Wählen abschalten.', { color: 4 });

export default workflow('stepsales-theirstack-import', 'StepSales – TheirStack-Import')
  .add(hourly)
  .to(readBuffer)
  .to(readClosed)
  .to(readKnown)
  .to(readFirmen)
  .to(readSwitch)
  .to(build)
  .to(runRows)
  .to(hasRuns.onTrue(saveRuns).onFalse(knownRows))
  .add(saveRuns)
  .to(knownRows)
  .add(knownRows)
  .to(hasKnown.onTrue(updateFirma).onFalse(newRows))
  .add(updateFirma)
  .to(newRows)
  .add(newRows)
  .to(hasNew.onTrue(createFirma).onFalse(rereadFirmen))
  .add(createFirma)
  .to(rereadFirmen)
  .add(rereadFirmen)
  .to(postingRows)
  .to(hasPostings.onTrue(savePostings).onFalse(attachRows))
  .add(savePostings)
  .to(attachRows)
  .add(attachRows)
  .to(hasUpload.onTrue(upload).onFalse(closeRows))
  .add(upload)
  .to(closeRows)
  .add(closeRows)
  .to(hasClose.onTrue(setOffline).onFalse(bufferRows))
  .add(setOffline)
  .to(bufferRows)
  .add(bufferRows)
  .to(markBuffer)
  .to(overview)
  .to(logRun)
  .add(daily)
  .to(loadConfig)
  .to(balance)
  .to(webhookIdNode)
  .to(hasWebhookId.onTrue(failedEvents).onFalse(lastEvent))
  .add(failedEvents)
  .to(lastEvent)
  .add(lastEvent)
  .to(check)
  .to(isCleanup.onTrue(cleanup).onFalse(alertRows))
  .add(cleanup)
  .to(alertRows)
  .add(alertRows)
  .to(writeAlerts)
  .add(note)
  // Gruppen: n8n nimmt eine Gruppe nur an, wenn sie zusammenhängt, genau einen Eingangs-Node und
  // einen Ausgangs-Node hat und die Beschreibung höchstens 145 Zeichen lang ist. „Anhänge?“ verzweigt
  // in „Speichern“ und „Geschlossen und Abschluss“ und steht deshalb mit „Datensatz hochladen“ in der
  // zweiten Gruppe; so bleibt jede Gruppe zusammenhängend mit einem Eingang und einem Ausgang.
  .group('Lesen und aufbereiten', [readBuffer, readClosed, readKnown, readFirmen, readSwitch, build], { description: 'Offene Ereignisse, alle job.closed, TheirStack-Anzeigen und Firmen lesen; über lead-core abbilden.' })
  .group('Speichern', [runRows, hasRuns, saveRuns, knownRows, hasKnown, updateFirma, newRows, hasNew, createFirma, rereadFirmen, postingRows, hasPostings, savePostings, attachRows], { description: 'Quell-Läufe je Fundort, Firmen, Stellenanzeigen mit Links speichern. Jede Stufe läuft genau einmal.' })
  .group('Geschlossen und Abschluss', [hasUpload, upload, closeRows, hasClose, setOffline, bufferRows, markBuffer, overview, logRun], { description: 'Datensatz hochladen, job.closed → Online aus, Ereignisse markieren, Übersicht ins Fehler-Log.' })
  .group('Überwachung', [loadConfig, balance, webhookIdNode, hasWebhookId, failedEvents, lastEvent, check, isCleanup, cleanup, alertRows, writeAlerts], { description: 'Guthaben, fehlgeschlagene Zustellungen und Tage ohne Ereignis gegen Config; Meldung als error ins Fehler-Log.' });
