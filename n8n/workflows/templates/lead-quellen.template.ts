// GENERATED FROM n8n/workflows/templates/lead-quellen.template.ts – do not edit src/lead-quellen.ts by hand.
// Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py  (embeds lib/lead-core.js, config/sources.json,
// search terms from config/berufsfilter.json). Test agent/tests/test_lead_quellen.py checks it is up to date.
//
// "StepSales – Lead-Quellen (Apify)" (T5, ADR-0015). Manual only. Writes Quell-Läufe, Firmen, Stellenanzeigen.
// Does NOT create or change Leads and does not dial. Eligibility/Leads import is a later step.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_RUNS = { __rl: true, mode: 'id', value: 'tbl0K4k27sAczQhtM', cachedResultName: 'Quell-Läufe' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const APIFY = { apifyApi: newCredential('Apify account') };
const RUN_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Lauf-ID'], schema: [{ id: 'Lauf-ID', displayName: 'Lauf-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AD_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Anzeigen-Key'], schema: [{ id: 'Anzeigen-Key', displayName: 'Anzeigen-Key', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const PRE = `__LIB__
`;

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Lauf starten', parameters: {} },
  output: [{ json: {} }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Quellen planen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const SOURCES = __SOURCE_IDS__;
const CFG = __SOURCES__;
const TERMS = __TERMS__;
const stamp = DateTime.now().setZone('Europe/Berlin').toFormat('yyyyLLdd-HHmmss');
const fill = (tpl, term) => JSON.parse(JSON.stringify(tpl).split('"$SUCHBEGRIFFE"').join(JSON.stringify(TERMS)).split('$SUCHBEGRIFF').join(String(term || '').replace(/"/g, '')));
const TEST = CFG.test_modus && CFG.test_modus.aktiv === true ? CFG.test_modus : null;
const runTerms = TEST ? TERMS.slice(0, Math.max(1, Number(TEST.max_suchbegriffe) || 1)) : TERMS;
const out = [];
CFG.quellen.filter((q) => q.enabled === true && SOURCES.includes(q.source)).forEach((q) => {
  const t = TEST ? ((TEST.quellen || {})[q.source] || {}) : {};
  const maxCost = Number(TEST && t.max_cost_usd != null ? t.max_cost_usd : q.max_cost_usd) || 0;
  const runId = q.source + ':n8n-' + (TEST ? 'test-' : '') + stamp;
  const terms = q.pro_suchbegriff ? runTerms : [null];
  const capPerCall = Math.max(0.01, Math.floor(maxCost / terms.length * 100) / 100);
  terms.forEach((term) => {
    const body = fill(q.input_template, term);
    if (body.searchQueries) body.searchQueries = runTerms;
    Object.assign(body, t.input_overrides || {});
    out.push({ json: { source: q.source, actor: q.actor, run_id: runId, body: body, cap_per_call: capPerCall, cap_total: maxCost, test_mode: !!TEST, started_at: DateTime.now().toISO() } });
  });
});
return out;`
    }
  },
  output: [{ json: { source: 'stepstone', actor: 'valig~stepstone-jobs-scraper', run_id: 'stepstone:n8n-TEST', body: { keywords: 'Controller' }, cap_per_call: 0.05, cap_total: 1 } }]
});

const apify = node({
  type: '@apify/n8n-nodes-apify.apify',
  version: 2,
  config: {
    name: 'Apify-Actor ausführen',
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'Actors',
      operation: 'Run actor and get dataset',
      actorSource: 'store',
      actorId: { __rl: true, mode: 'id', value: expr('{{ $json.actor }}') },
      actorInputMode: 'json',
      customBody: expr('{{ JSON.stringify($json.body) }}'),
      maxTotalChargeUsd: expr('{{ $json.cap_per_call }}'),
      timeout: 300,
      memory: 1024,
      authentication: 'apifyApi'
    },
    credentials: APIFY
  },
  output: [{ json: { id: 123, title: 'TEST Controller (m/w/d)', url: 'https://www.stepstone.de/TEST', company: { name: 'TEST Muster GmbH' } } }]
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

const build = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Aufbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const TERMS = __TERMS__;
const BLOCKLIST = __BLOCKLIST__;
const plans = $('Quellen planen').all().map((i) => i.json);
const nowIso = DateTime.now().toISO();
const runs = Object.create(null);
plans.forEach((p) => { runs[p.run_id] = runs[p.run_id] || { run_id: p.run_id, source: p.source, actor: p.actor, started_at: p.started_at, cap_total: p.cap_total, read: 0, valid: 0, errors: [] }; });
const idxOf = (pi) => (Array.isArray(pi) ? (pi[0] && pi[0].item) : (pi && pi.item)) || 0;
const postings = [];
const seen = new Set();
$('Apify-Actor ausführen').all().forEach((item) => {
  const p = plans[idxOf(item.pairedItem)];
  if (!p) return;
  const run = runs[p.run_id];
  const o = item.json || {};
  if (o.error) { run.errors.push(String((o.error && (o.error.message || o.error.description)) || o.error).slice(0, 200)); return; }
  if (!Object.keys(o).length) return;
  run.read += 1;
  const res = normalizePosting(mapApifyItem(p.source, o), { source: p.source, fetched_at: nowIso, provider_run_id: p.run_id });
  const key = res.posting.source + ':' + res.posting.source_posting_id;
  if (!res.posting.source_posting_id || seen.has(key)) return;
  seen.add(key);
  if (!res.posting.company_key) res.errors.push('company_key_missing');
  res.posting.anzeigen_key = key;
  res.posting.errors = res.errors;
  if (!res.errors.length) run.valid += 1;
  postings.push(res.posting);
});
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const existing = $('Firmen lesen').all().map((i) => flat(i.json)).filter((r) => r.id).map((r) => ({ id: r.id, name: r['Name'] || '', company_key: r['Firmen-Schlüssel'] || '', postal_code: r['PLZ'] || '', website_domain: r['Website-Domain'] || '', website_domain_source: r['Website-Domain Quelle'] || '', street: r['Straße'] || '', company_address_text: r['Firmenadresse (Quelle)'] || '', phones: String(r['Telefone'] || '').split('\\n') }));
// #299: Was ein früherer Lauf ausgeschlossen hat, bleibt ausgeschlossen (das Update ersetzt das ganze Feld;
// TheirStack kennt z. B. personaldienstleister, Apify nicht). Gleiche Vereinigung wie im TheirStack-Import.
const knownEx = Object.create(null);
$('Firmen lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r.id) knownEx[r.id] = arr(r['Ausschlüsse']).map(cleanText).filter(Boolean); });
const valid = postings.filter((p) => !p.errors.length);
const byKey = Object.create(null);
valid.forEach((p) => { byKey[p.source + ':' + p.source_posting_id] = p; });
const companies = groupCompanies(valid, existing).map((c) => {
  const ps = c.postings.map((k) => byKey[k]).filter(Boolean).map((p) => Object.assign({}, p, { last_seen_at: p.fetched_at, online: true }));
  const signals = extractSignals(ps, { now: nowIso, shortageTerms: TERMS });
  const size = ps.map((p) => p.company_size_hint).find(Boolean) || '';
  return Object.assign(c, {
    city: (ps.find((p) => p.location_city) || {}).location_city || '',
    legal_form: (ps.find((p) => p.legal_form) || {}).legal_form || '',
    size_hint: size,
    size_source: size ? (ps.find((p) => p.company_size_hint) || {}).source : '',
    exclusions: (() => {
      const ex = detectExclusions(c.name, ps.map((p) => p.title), BLOCKLIST);
      (c.id ? knownEx[c.id] || [] : []).forEach((x) => ex.push(x));
      if (c.postings.length > MAX_POSTINGS_PER_COMPANY) ex.push('zu_viele_anzeigen');
      const sz = parseSize(size);
      if (sz && sz.min > SIZE_MAX) ex.push('zu_gross');
      return [...new Set(ex)];
    })(),
    signals: signals,
  });
});
return [{ json: { now: nowIso, runs: Object.values(runs), postings: postings, companies: companies } }];`
    }
  },
  output: [{ json: { now: '2026-11-30T10:00:00+01:00', runs: [], postings: [], companies: [] } }]
});

const runRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Läufe vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const LEAD_CORE_VERSION = '__LIB_VERSION__';
const b = $('Aufbereiten').first().json;
return b.runs.map((r) => ({ json: {
  'Lauf-ID': r.run_id,
  'Quelle': r.source,
  'Provider': 'apify',
  'Provider Run-ID': r.run_id,
  'Actor': r.actor,
  'Status': r.errors.length ? (r.read ? 'partial' : 'failed') : 'succeeded',
  'Gestartet': r.started_at,
  'Beendet': b.now,
  'Anzeigen gelesen': r.read,
  'Anzeigen gültig': r.valid,
  'Kostendeckel USD': r.cap_total,
  'Fehler': r.errors.slice(0, 20).join('\\n'),
  'Lib-Version': LEAD_CORE_VERSION,
  'Testdaten': false,
} }));`
    }
  },
  output: [{ json: { 'Lauf-ID': 'stepstone:n8n-TEST' } }]
});

const saveRuns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quell-Läufe speichern',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, columns: RUN_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUNTEST000001', fields: { 'Lauf-ID': 'stepstone:n8n-TEST' } } }]
});

const companyRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Firmen vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
return b.companies.map((c) => {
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
  return { json: row };
});`
    }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

// Erst alle bekannten, dann alle neuen Firmen: Liefen zwei Zweige zusammen, liefe alles danach zweimal.
const knownRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Bekannte Firmen',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `const out = $('Firmen vorbereiten').all().filter((i) => !!i.json.id).map((i) => ({ json: i.json }));
return out.length ? out : [{ json: { _skip: true } }];` }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const newRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Neue Firmen',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `const out = $('Firmen vorbereiten').all().filter((i) => !i.json.id).map((i) => ({ json: i.json }));
return out.length ? out : [{ json: { _skip: true } }];` }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const hasKnown = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Bekannte Firmen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json._skip }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: {} }]
});

const hasNew = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Neue Firmen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json._skip }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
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
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const firmen = $('Firmen neu lesen').all().map((i) => flat(i.json)).filter((r) => r.id);
const runIds = Object.create(null);
$('Quell-Läufe speichern').all().map((i) => flat(i.json)).forEach((r) => { if (r.id && r['Lauf-ID']) runIds[r['Lauf-ID']] = r.id; });
const firmaFor = Object.create(null);
b.companies.forEach((c) => {
  let f = c.id ? firmen.find((x) => x.id === c.id) : null;
  // An e-mail-derived domain is not a company key: one recruiter address can stand for several companies.
  if (!f && c.website_domain && c.website_domain_source === 'website') f = firmen.find((x) => x['Website-Domain'] === c.website_domain && x['Website-Domain Quelle'] !== 'email');
  if (!f && c.postal_code) f = firmen.find((x) => x['Firmen-Schlüssel'] === c.company_key && x['PLZ'] === c.postal_code);
  if (!f) {
    const same = firmen.filter((x) => x['Firmen-Schlüssel'] === c.company_key);
    if (same.length === 1) f = same[0];
    // #162: a company without a postal code whose name occurs more than once belongs to the one
    // row without a postal code (same rule as groupCompanies). Several such rows: no guess.
    else if (!c.postal_code) { const noPlz = same.filter((x) => !x['PLZ']); if (noPlz.length === 1) f = noPlz[0]; }
  }
  c.postings.forEach((k) => { if (f) firmaFor[k] = f.id; });
});
return b.postings.map((p) => {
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
    'Online': true,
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
  if (firmaFor[p.anzeigen_key]) row['Firma'] = [firmaFor[p.anzeigen_key]];
  if (runIds[p.provider_run_id]) row['Quell-Lauf'] = [runIds[p.provider_run_id]];
  return { json: row };
});`
    }
  },
  output: [{ json: { 'Anzeigen-Key': 'stepstone:123' } }]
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

const note = sticky('## StepSales – Lead-Quellen (Apify)\nNur manuell (T5, ADR-0015). Quellen, Actor, Kostendeckel: config/sources.json im Repo, eingebettet beim Generieren.\nSchreibt Quell-Läufe, Firmen, Stellenanzeigen. Legt KEINE Leads an und wählt nicht.\nNur deutsche Anzeigen und freigegebene Quellen (lead-core normalizePosting). Indeed ist aus, bis DE-Unterstützung geprüft ist.\nFirmen mit gleichem Namen, aber anderer PLZ: Abgleich = needs_review, kein Zusammenführen.\nQuelle im Repo: n8n/workflows/templates/lead-quellen.template.ts → scripts/gen_lead_quellen.py', [start, plan], { color: 4 });

export default workflow('stepsales-lead-quellen', 'StepSales – Lead-Quellen (Apify)')
  .add(start)
  .to(plan)
  .to(apify)
  .to(readFirmen)
  .to(build)
  .to(runRows)
  .to(saveRuns)
  .to(companyRows)
  .to(knownRows)
  .to(hasKnown.onTrue(updateFirma).onFalse(newRows))
  .add(updateFirma)
  .to(newRows)
  .to(hasNew.onTrue(createFirma).onFalse(rereadFirmen))
  .add(createFirma)
  .to(rereadFirmen)
  .add(rereadFirmen)
  .to(postingRows)
  .to(savePostings)
  .add(note)
  .group('Abruf', [plan, apify], { description: 'Je Quelle (und ggf. Suchbegriff) ein Apify-Lauf mit Kostendeckel; Fehler einer Quelle stoppen die anderen nicht.' })
  .group('Aufbereitung', [readFirmen, build], { description: 'Mapping je Actor, normalizePosting, Firmen-Abgleich, Signale, Ausschlüsse (lead-core).' })
  .group('Speichern', [runRows, saveRuns, companyRows, knownRows, hasKnown, updateFirma, newRows, hasNew, createFirma, rereadFirmen, postingRows, savePostings], { description: 'Quell-Läufe, Firmen (bekannt: Update, neu: Anlegen), Stellenanzeigen mit Links.' });
