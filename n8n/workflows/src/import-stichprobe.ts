// Export (read-only) of n8n workflow "StepSales – Import Stichprobe → Leads" (zq90oBsDDCghpxYQ),
// version c3ed2773, 2026-11-30. Inactive, manual only. Content = live state in n8n, unchanged,
// except credentials: in n8n both Airtable nodes still use "Airtable – Lina Outbound" (wrong project).
// Writes Leads fields "Firmen-Schlüssel" and "Notizen Team" (exist live; documented in schema.json since 2026-11-30).
import { workflow, node, trigger, newCredential, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const SAMPLE_TABLE = { __rl: true, mode: 'id', value: 'wRIkZrZTEPOyx6gx', cachedResultName: 'StepSales Lead-Stichprobe' };

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Import starten', parameters: {} },
  output: [{ json: {} }]
});

const readSample = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Stichprobe lesen',
    parameters: {
      resource: 'row', operation: 'get', dataTableId: SAMPLE_TABLE, matchType: 'allConditions', returnAll: true,
      filters: { conditions: [{ keyName: 'hat_telefon', condition: 'isTrue' }, { keyName: 'ausschluss_grund', condition: 'isEmpty' }] }
    }
  },
  output: [{ json: { quelle: 'meinestadt', firma: 'TEST Muster GmbH', telefon_gefunden: '+493000000001' } }]
});

const readLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Alle Leads lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, options: { fields: ['Firma', 'Telefon normalisiert', 'Firmen-Schlüssel'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Firma: 'TEST Alt GmbH' } }]
});

const dedupe = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Dubletten entfernen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const UML = { 'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss' };
const LEGAL = /\\b(gmbh|mbh|ag|kg|ohg|ug|ek|ev|gbr|se|co|kgaa|partg|partgmbb|haftungsbeschraenkt|und|the|group|gruppe|holding|deutschland|germany)\\b/g;
const firmKey = (f) => String(f || '').toLowerCase().replace(/[äöüß]/g, (c) => UML[c]).replace(/\\(.*?\\)/g, ' ').replace(/e\\.\\s?k\\.|e\\.\\s?v\\./g, ' ').replace(/&/g, ' ').replace(/[^a-z0-9]+/g, ' ').replace(LEGAL, ' ').replace(/[^a-z0-9]+/g, '');
const normPhone = (p) => { let d = String(p || '').replace(/[^0-9+]/g, ''); if (d.startsWith('00')) d = '+' + d.slice(2); else if (d.startsWith('0')) d = '+49' + d.slice(1); return /^[+][1-9][0-9]{6,14}$/.test(d) ? d : ''; };
const toDate = (s) => { const t = String(s || '').trim(); if (!t) return null; const m = t.match(/^(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4})/); if (m) return m[3] + '-' + m[2].padStart(2, '0') + '-' + m[1].padStart(2, '0'); const d = DateTime.fromISO(t); return d.isValid ? d.toISODate() : null; };
const MAX_NEW = 200;
const leads = $('Alle Leads lesen').all().map((i) => flat(i.json)).filter((r) => r.id);
const knownPhones = new Set(leads.map((l) => normPhone(l['Telefon normalisiert'])).filter(Boolean));
const knownKeys = new Set(leads.map((l) => l['Firmen-Schlüssel'] || firmKey(l['Firma'])).filter((k) => k && k.length >= 3));
const rows = $('Stichprobe lesen').all().map((i) => i.json).sort((a, b) => String(toDate(b.anzeigen_datum) || '').localeCompare(String(toDate(a.anzeigen_datum) || '')));
const byPhone = {};
const byKey = {};
const out = [];
const stats = { gelesen: rows.length, schon_in_leads: 0, zusammengefasst: 0, ohne_nummer: 0, neu: 0, ueber_limit: 0 };
const now = DateTime.now().setZone('Europe/Berlin').toFormat('dd.MM.yyyy');
rows.forEach((r) => {
  const phone = normPhone(String(r.telefon_gefunden || '').split(',')[0]);
  const key = firmKey(r.firma);
  if (!phone) { stats.ohne_nummer += 1; return; }
  if (knownPhones.has(phone) || (key.length >= 3 && knownKeys.has(key))) { stats.schon_in_leads += 1; return; }
  const hit = byPhone[phone] || (key.length >= 3 ? byKey[key] : null);
  const line = (r.quelle || '') + ': ' + (r.titel || '') + (r.url ? ' (' + r.url + ')' : '');
  if (hit) { hit._ads.push(line); stats.zusammengefasst += 1; return; }
  if (out.length >= MAX_NEW) { stats.ueber_limit += 1; return; }
  const c = {
    'Firma': String(r.firma || '').trim() || 'Unbekannte Firma',
    'Telefon': phone,
    'Firmen-Schlüssel': key,
    'Status': 'new',
    'Quelle Portal': r.quelle || '',
    'Anzeigen-Titel': String(r.titel || '').slice(0, 250),
    'Anzeigen-Datum': toDate(r.anzeigen_datum),
    'Wählbar': false,
    'Versuche': 0,
    'Testdaten': false,
    _ads: [line],
    _email: r.bewerbungs_email || '',
  };
  const ap = String(r.ansprechpartner_gefunden || '').replace(/^(Frau|Herr)\\s+/, '').trim();
  if (ap) c['Ansprechpartner'] = ap;
  out.push(c);
  byPhone[phone] = c;
  if (key.length >= 3) byKey[key] = c;
});
stats.neu = out.length;
return out.map((c) => {
  const notes = now + ' Import Stichprobe. Anzeigen: ' + c._ads.join(' | ') + (c._email ? ' | Bewerbungs-Mail: ' + c._email : '');
  const rec = Object.assign({}, c, { 'Notizen Team': notes.slice(0, 3000), _stats: stats });
  delete rec._ads; delete rec._email;
  if (!rec['Anzeigen-Datum']) delete rec['Anzeigen-Datum'];
  return { json: rec };
});`
    }
  },
  output: [{ json: { Firma: 'TEST Muster GmbH', Telefon: '+493000000001', 'Wählbar': false } }]
});

const create = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Neue Leads anlegen',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true, ignoreFields: '_stats' } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000002' } }]
});

const summary = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Zusammenfassung',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const s = $('Dubletten entfernen').first().json._stats;
return [{ json: Object.assign({}, s, { angelegt: $input.all().length, hinweis: 'Neue Leads sind Wählbar = aus. Erst nach Prüfung in Airtable freigeben.' }) }];`
    }
  },
  output: [{ json: { neu: 1, angelegt: 1 } }]
});

const note = sticky('## StepSales – Import Stichprobe → Leads\nNur manuell. Liest die Data Table "StepSales Lead-Stichprobe" (nur mit Telefon, ohne Ausschluss).\nDubletten-Schutz, in dieser Reihenfolge:\n1. Telefonnummer schon in Leads → übersprungen\n2. Firmen-Schlüssel (Name ohne Rechtsform) schon in Leads → übersprungen\n3. Gleiche Nummer oder Firma mehrfach im selben Lauf (z. B. kimeta + meinestadt) → ein Lead, alle Anzeigen in Notizen Team\nNeue Leads: Wählbar = aus, Status new. Höchstens 200 pro Lauf. Nicht zwei Läufe gleichzeitig starten.', [start, readSample], { color: 4 });

export default workflow('stepsales-import-stichprobe', 'StepSales – Import Stichprobe → Leads')
  .add(start)
  .to(readSample)
  .to(readLeads)
  .to(dedupe)
  .to(create)
  .to(summary)
  .add(note)
  .group('Abgleich und Anlage', [readLeads, dedupe, create, summary], { description: 'Gegen vorhandene Leads (Nummer, Firmen-Schlüssel) und im Lauf selbst abgleichen, nur Neue anlegen (nicht wählbar).' });
