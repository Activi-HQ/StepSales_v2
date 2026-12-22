// GENERATED FROM n8n/workflows/templates/kampagnen-import.template.ts – do not edit
// src/kampagnen-import.ts by hand. Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py
// (embeds lib/kampagnen-import-core.js, docs/kampagnen/kampagne.schema.json and the select values
// of Lead-Regeln.Quellen, Leitfäden.Einsatz and Aktionen.Kanal-Art from airtable/schema.json, and the
// id of the attachment field Kampagnen.Aufnahme-Datei, empty while schema.json does not have it).
// Test agent/tests/test_n8n_kampagnen_import.py checks it is up to date.
//
// "StepSales – Kampagnen-Import" (#245, ADR-0028). Source only: not in n8n, never run.
// Contract: docs/contracts/kampagnen-import.md
// Default "nur prüfen": checks the intake file and shows what would be created; writes nothing.
// Writes only with nur_pruefen = false: Kampagne (Status Entwurf), Leitfäden (Status Entwurf),
// the intake file as attachment, one Lead-Regel and Aktionen (Aktiv = false, Scraping aktiv = false),
// links, one line in Fehler-Log. Without the attachment field it refuses to write.
// Activates nothing, overwrites nothing, deletes nothing.
import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEITFAEDEN = { __rl: true, mode: 'id', value: 'tbl7dLbcDiAVM7ync', cachedResultName: 'Leitfäden' };
const T_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const PRE = `// StepSales Kampagnen-Import core (#245, ADR-0028). Pure functions, no I/O.
// Pasted into the Code nodes of "StepSales – Kampagnen-Import" (templates/kampagnen-import.template.ts).
// Unit-tested from agent/tests/test_n8n_kampagnen_import.py. Plain JS, same reason as lead-core.
//
// Rules that hold everywhere in this file:
// - A message never carries a value from the intake file: only the field path and the kind of error.
// - The import activates nothing: Kampagne and Leitfaden get Status "Entwurf", Aktion and Lead-Regel
//   get Aktiv = false, Scraping aktiv = false. Rechtsgrundlage and Leitfaden-Version are never set.
// - Nothing is overwritten and nothing is deleted.

const KAMPAGNEN_IMPORT_VERSION = '2026-12-22.2';

// The keywords docs/kampagnen/kampagne.schema.json uses. Same list as KNOWN in
// agent/tests/test_kampagne_vorlage.py; a test compares both. An unknown keyword throws: a rule
// this checker cannot evaluate must never count as passed.
const KI_KEYWORDS = ['$schema', '$id', '$defs', '$ref', 'title', 'description', 'type', 'const', 'enum', 'anyOf',
  'required', 'properties', 'additionalProperties', 'items', 'minItems', 'maxItems', 'minLength', 'maxLength',
  'minimum', 'maximum', 'pattern'];
const KI_MAX_ERRORS = 100;
const KI_REQUEST_FIELDS = ['datei', 'nur_pruefen', 'bei_vorhandener_kampagne', 'ausgeloest_von', 'datei_name', 'testdaten'];
// Who may trigger a write run (owner decision 2026-12-22, #245). The caller states the name; the
// webhook secret cannot tell people apart.
const KI_AUSLOESER = ['Denis', 'Adel'];
// The intake file is attached to the campaign (same decision). Airtable "Upload attachment" takes at
// most 5 MB per file; a bigger file is refused before anything is written.
const KI_DATEI_FELD = 'Aufnahme-Datei';
const KI_DATEI_MAX_BYTES = 5000000;
// Dispatcher and agent (ITEM_MAX in campaign.py) reject a guide with a longer line; an objection and its
// answer share one line, which the schema cannot express. Counted with .length like okLines in the
// dispatcher (an emoji counts twice): by code points a line could pass here and be skipped there.
const KI_ZEILE_MAX = 300;
const KI_FIELD_ID = /^fld[A-Za-z0-9]{14}$/;
// What a second run may do with a campaign that already exists: only add (same decision).
const KI_WAHL = ['nichts', 'fehlendes_ergaenzen'];
const KI_RECORD_ID = /^rec[A-Za-z0-9]{14}$/;
const KI_SHA256 = /^[a-f0-9]{64}$/;
const KI_NOTE_OPEN = 'Import unvollständig:';
const KI_NOTE_DONE = 'Import abgeschlossen:';
const KI_WORKFLOW = 'StepSales – Kampagnen-Import';
// Names of the write nodes in the workflow; kiOutputs reads what they returned.
const KI_NODES = {
  kampagne_neu: 'Kampagne anlegen',
  kampagne_fuellen: 'Kampagne ergänzen',
  datei: 'Aufnahme-Datei anhängen',
  leitfaeden: 'Leitfäden anlegen',
  lead_regel: 'Lead-Regel anlegen',
  aktionen: 'Aktionen anlegen',
  abschluss: 'Kampagne abschließen',
  protokoll: 'Import protokollieren',
};

// Intake path -> Airtable field. Kinds: raw (as is), line (one line), text (trimmed), lines (list -> one
// entry per line), set (list of select values, duplicates removed).
const KI_MAP_KAMPAGNE = [
  ['kampagne.name', 'Kampagne', 'line'],
  ['kampagne.id', 'Kampagnen-ID', 'raw'],
  ['kampagne.ziel', 'Ziel', 'text'],
  ['produkt.beschreibung', 'Produkt', 'text'],
  ['kampagne.verantwortlich', 'Verantwortlich', 'line'],
  ['kampagne.start', 'Start', 'raw'],
  ['kampagne.ende', 'Ende', 'raw'],
  ['kampagne.prioritaet', 'Priorität', 'raw'],
  ['anrufregeln.anteil_leitungen_prozent', 'Anteil Leitungen %', 'raw'],
  ['anrufregeln.tageslimit_anrufe', 'Tageslimit Anrufe', 'raw'],
  ['inbound.bezug', 'Inbound-Bezug', 'text'],
  ['inbound.hinweise', 'Inbound-Hinweise', 'lines'],
];
const KI_MAP_REGEL = [
  ['lead_regel.quellen', 'Quellen', 'set'],
  ['lead_regel.suchbegriffe', 'Suchbegriffe', 'lines'],
  ['lead_regel.region', 'Region', 'line'],
  ['lead_regel.anzeige_alter_tage.von', 'Anzeige Alter von Tage', 'raw'],
  ['lead_regel.anzeige_alter_tage.bis', 'Anzeige Alter bis Tage', 'raw'],
  ['lead_regel.anrufbar_tage_nach_abruf', 'Anrufbar Tage nach Abruf', 'raw'],
  ['lead_regel.firmengroesse.von', 'Firmengröße von', 'raw'],
  ['lead_regel.firmengroesse.bis', 'Firmengröße bis', 'raw'],
  ['lead_regel.max_anzeigen_je_firma', 'Max Anzeigen je Firma', 'raw'],
  ['lead_regel.zusaetzliche_ausschluesse', 'Zusätzliche Ausschlüsse', 'lines'],
  ['lead_regel.scraping.limit_anzeigen_je_lauf', 'Limit Anzeigen je Lauf', 'raw'],
  ['lead_regel.scraping.kostendeckel_usd_je_lauf', 'Kostendeckel USD je Lauf', 'raw'],
  ['lead_regel.scraping.kostendeckel_usd_je_monat', 'Kostendeckel USD je Monat', 'raw'],
  ['lead_regel.scraping.zeitplan', 'Zeitplan', 'raw'],
];
// Paths below are relative to one entry of leitfaeden[] / aktionen[].
const KI_MAP_LEITFADEN = [
  ['name', 'Leitfaden', 'line'],
  ['ziel', 'Ziel', 'text'],
  ['einstieg', 'Einstieg', 'text'],
  ['fragen', 'Fragen', 'lines'],
  ['positionierung', 'Positionierung', 'text'],
  ['verboten', 'Verboten', 'lines'],
  ['rabatt_modus', 'Rabatt-Modus', 'raw'],
];
const KI_MAP_AKTION = [
  ['name', 'Aktion', 'line'],
  ['info_fuer_agentin', 'Info für die Agentin', 'text'],
  ['prozent', 'Prozent', 'raw'],
  ['art', 'Art', 'raw'],
  ['gueltig_von', 'Gültig von', 'raw'],
  ['gueltig_bis', 'Gültig bis', 'raw'],
  ['gilt_fuer.ebene', 'Gilt für', 'raw'],
];
// Handled by code instead of the tables above (leitfaeden[].portal -> Einsatz, einwaende -> Einwände,
// aktionen[].gilt_fuer.wert -> Portal / Kanal-Art).
const KI_MAP_SPECIAL = ['leitfaeden[].portal', 'leitfaeden[].einwaende[].einwand', 'leitfaeden[].einwaende[].antwort',
  'aktionen[].gilt_fuer.wert'];
// The schema fixes these to one value; the import sets the matching Airtable value itself or needs none.
const KI_FIXED = ['format_version', 'kampagne.status', 'kampagne.sprache', 'lead_regel.scraping.aktiv'];
// Intake fields that have no place in Airtable today. They stay in the attached file only and are
// reported, never dropped silently.
// kein_feld: no field in airtable/schema.md. feld_nicht_angelegt: field proposed, not created (#231).
// setzt_der_owner: the field exists, but the value is an owner decision (Kampagnen.Rechtsgrundlage).
const KI_NOT_STORED = [
  ['auftritt.anrufer_name', 'kein_feld'],
  ['auftritt.vertragspartner', 'kein_feld'],
  ['auftritt.rechnungssteller', 'kein_feld'],
  ['auftritt.persona_name', 'kein_feld'],
  ['auftritt.anzeigenummer', 'kein_feld'],
  ['auftritt.absender_adresse', 'kein_feld'],
  ['auftritt.reply_to', 'kein_feld'],
  ['produkt.quelle', 'kein_feld'],
  ['produkt.positionen', 'kein_feld'],
  ['produkt.nicht_versprechen', 'kein_feld'],
  ['produkt.abschlussweg', 'kein_feld'],
  ['produkt.nach_dem_kauf', 'kein_feld'],
  ['lead_regel.rechtsgrundlage', 'setzt_der_owner'],
  ['anrufregeln.abweichende_anrufzeiten', 'kein_feld'],
  ['mails.eigene_vorlagen', 'kein_feld'],
  ['mails.follow_up_abstand_tage', 'feld_nicht_angelegt'],
  ['tests.szenario_outbound', 'kein_feld'],
  ['tests.szenario_inbound', 'kein_feld'],
  ['tests.freigabe_durch', 'kein_feld'],
  ['erfolg.kennzahlen', 'kein_feld'],
  ['erfolg.ziel', 'kein_feld'],
  ['erfolg.budget_eur_je_monat', 'kein_feld'],
  ['offene_punkte', 'kein_feld'],
];
// Number fields that Airtable shows without decimals (airtable/schema.md, "Offen und Annahmen"). A value
// with decimals would be shown rounded and read exactly; the import refuses it instead.
const KI_WHOLE_NUMBERS = ['anrufregeln.anteil_leitungen_prozent', 'anrufregeln.tageslimit_anrufe',
  'lead_regel.scraping.limit_anzeigen_je_lauf'];

function kiHas(o, k) {
  return Object.prototype.hasOwnProperty.call(o, k);
}

function kiIsObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function kiStr(v) {
  return typeof v === 'string' ? v.trim() : '';
}

function kiArr(v) {
  return [].concat(v == null ? [] : v);
}

// One line: every run of whitespace, including line breaks, becomes one space.
function kiLine(v) {
  return String(v == null ? '' : v).replace(/\\s+/g, ' ').trim();
}

function kiText(v) {
  return String(v == null ? '' : v).replace(/\\r\\n?/g, '\\n').trim();
}

function kiLines(list) {
  return kiArr(list).map(kiLine).filter(Boolean).join('\\n');
}

function kiNameKey(v) {
  return kiLine(v).toLowerCase();
}

function kiGet(o, path) {
  let cur = o;
  for (const key of path.split('.')) {
    if (!kiIsObject(cur) || !kiHas(cur, key)) return undefined;
    cur = cur[key];
  }
  return cur;
}

// A key of the file is only repeated in a message when it looks like a field name. Anything else
// (digits, spaces, long text) could be content and is shown as "?".
function kiKey(k) {
  return /^[a-z_]{1,40}$/.test(String(k)) ? String(k) : '?';
}

function kiIsType(value, name) {
  if (name === 'object') return kiIsObject(value);
  if (name === 'array') return Array.isArray(value);
  if (name === 'string') return typeof value === 'string';
  if (name === 'number') return typeof value === 'number' && Number.isFinite(value);
  if (name === 'integer') return typeof value === 'number' && Number.isInteger(value);
  if (name === 'boolean') return typeof value === 'boolean';
  if (name === 'null') return value === null;
  throw new Error('schema_typ_unbekannt: ' + name);
}

// Checks value against the subset of JSON Schema that kampagne.schema.json uses.
// Returns [{ pfad, art, ... }] without any value of the file. root is the whole schema ($defs).
function kiSchemaErrors(value, schema, root, path) {
  const top = root || schema;
  const at = path || '$';
  if (!kiIsObject(schema)) throw new Error('schema_ungueltig: ' + at);
  for (const key of Object.keys(schema)) {
    if (!KI_KEYWORDS.includes(key)) throw new Error('schema_keyword_unbekannt: ' + key);
  }
  for (const early of ['$ref', 'anyOf']) {
    if (!kiHas(schema, early)) continue;
    // Next to $ref and anyOf nothing else is evaluated, so nothing else may stand there.
    const extra = Object.keys(schema).filter((k) => ![early, 'title', 'description'].includes(k));
    if (extra.length) throw new Error('schema_keyword_neben_' + early.replace('$', '') + ': ' + extra.join(','));
  }
  if (kiHas(schema, '$ref')) {
    const name = String(schema.$ref).split('/').pop();
    const defs = top.$defs || {};
    if (String(schema.$ref).indexOf('#/$defs/') !== 0 || !kiHas(defs, name)) throw new Error('schema_ref_unbekannt: ' + schema.$ref);
    return kiSchemaErrors(value, defs[name], top, at);
  }
  if (kiHas(schema, 'anyOf')) {
    const fits = schema.anyOf.some((option) => kiSchemaErrors(value, option, top, at).length === 0);
    return fits ? [] : [{ pfad: at, art: 'keine_variante' }];
  }
  const out = [];
  if (kiHas(schema, 'const') && value !== schema.const) out.push({ pfad: at, art: 'wert_nicht_erlaubt', erlaubt: [schema.const] });
  if (kiHas(schema, 'enum') && !schema.enum.some((allowed) => value === allowed)) out.push({ pfad: at, art: 'wert_nicht_erlaubt', erlaubt: schema.enum.slice() });
  if (kiHas(schema, 'type')) {
    const names = kiArr(schema.type);
    if (!names.some((n) => kiIsType(value, n))) {
      out.push({ pfad: at, art: 'typ', erwartet: names.slice() });
      return out;
    }
  }
  if (typeof value === 'string') {
    // Length in characters (code points), as JSON Schema and the Python reference count.
    const len = Array.from(value).length;
    if ((kiHas(schema, 'minLength') && len < schema.minLength) || (kiHas(schema, 'maxLength') && len > schema.maxLength)) out.push({ pfad: at, art: 'laenge' });
    if (kiHas(schema, 'pattern') && !new RegExp(schema.pattern).test(value)) out.push({ pfad: at, art: 'muster' });
  }
  if (typeof value === 'number') {
    if ((kiHas(schema, 'minimum') && value < schema.minimum) || (kiHas(schema, 'maximum') && value > schema.maximum)) out.push({ pfad: at, art: 'grenze' });
  }
  if (Array.isArray(value)) {
    if ((kiHas(schema, 'minItems') && value.length < schema.minItems) || (kiHas(schema, 'maxItems') && value.length > schema.maxItems)) out.push({ pfad: at, art: 'anzahl' });
    const items = kiHas(schema, 'items') ? schema.items : {};
    value.forEach((item, i) => { kiSchemaErrors(item, items, top, at + '[' + i + ']').forEach((e) => out.push(e)); });
  }
  if (kiIsObject(value)) {
    const props = schema.properties || {};
    kiArr(schema.required).forEach((k) => { if (!kiHas(value, k)) out.push({ pfad: at + '.' + k, art: 'fehlt' }); });
    if (schema.additionalProperties === false) {
      Object.keys(value).forEach((k) => { if (!kiHas(props, k)) out.push({ pfad: at + '.' + kiKey(k), art: 'unbekanntes_feld' }); });
    }
    Object.keys(props).forEach((k) => {
      if (kiHas(value, k)) kiSchemaErrors(value[k], props[k], top, at + '.' + k).forEach((e) => out.push(e));
    });
  }
  return out;
}

// True for a day that exists: 2027-02-30 has the right form and is no date.
function kiRealDate(v) {
  const m = /^(\\d{4})-(\\d{2})-(\\d{2})$/.exec(String(v));
  if (!m) return false;
  const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  return d.getUTCFullYear() === Number(m[1]) && d.getUTCMonth() === Number(m[2]) - 1 && d.getUTCDate() === Number(m[3]);
}

// Leitfäden.Einsatz from leitfaeden[].portal: empty = "standard", otherwise the text must be one of
// the select values (upper and lower case do not matter). Returns '' when it is none of them.
function kiEinsatz(portal, choices) {
  const p = kiLine(portal).toLowerCase();
  if (!p) return 'standard';
  return kiArr(choices.einsatz).includes(p) ? p : '';
}

// The attachment: exactly the text the node "Datei-Fingerabdruck" hashes, so the SHA-256 in the log
// matches the attached file.
function kiFileText(file) {
  return JSON.stringify(file, null, 2);
}

// Checks beyond the schema. They only cover what Airtable would refuse in the middle of the write
// (a date that does not exist, a select value Airtable does not have) or what the row format
// cannot carry (two entries with the same name, "=>" inside an objection, a whole-number field with decimals),
// or what does not fit into an attachment, or a line that dispatcher and agent would reject later.
// file has passed kiSchemaErrors. choices: { quellen, einsatz, kanal_art } from airtable/schema.json.
function kiExtraErrors(file, choices) {
  const out = [];
  const add = (pfad, art, erlaubt) => out.push(erlaubt ? { pfad, art, erlaubt: erlaubt.slice() } : { pfad, art });
  const date = (pfad, v) => { if (v != null && !kiRealDate(v)) add(pfad, 'kein_datum'); };
  if (Buffer.byteLength(kiFileText(file), 'utf8') > KI_DATEI_MAX_BYTES) add('$', 'datei_zu_gross');
  if (!kiLine(file.kampagne.name)) add('$.kampagne.name', 'leer');
  date('$.kampagne.start', file.kampagne.start);
  date('$.kampagne.ende', file.kampagne.ende);
  KI_WHOLE_NUMBERS.forEach((p) => {
    const v = kiGet(file, p);
    if (typeof v === 'number' && !Number.isInteger(v)) add('$.' + p, 'keine_ganze_zahl');
  });
  file.lead_regel.quellen.forEach((q, i) => {
    if (!kiArr(choices.quellen).includes(q)) add('$.lead_regel.quellen[' + i + ']', 'auswahlwert_unbekannt', kiArr(choices.quellen));
  });
  const twice = (list, base) => {
    const seen = new Set();
    list.forEach((entry, i) => {
      const key = kiNameKey(entry.name);
      if (!key) add(base + '[' + i + '].name', 'leer');
      else if (seen.has(key)) add(base + '[' + i + '].name', 'name_doppelt');
      seen.add(key);
    });
  };
  twice(file.leitfaeden, '$.leitfaeden');
  twice(file.aktionen, '$.aktionen');
  file.leitfaeden.forEach((lf, i) => {
    const at = '$.leitfaeden[' + i + ']';
    if (!kiEinsatz(lf.portal, choices)) add(at + '.portal', 'auswahlwert_unbekannt', kiArr(choices.einsatz));
    lf.einwaende.forEach((e, j) => {
      const base = at + '.einwaende[' + j + ']';
      if (!kiLine(e.einwand)) add(base + '.einwand', 'leer');
      else if (kiLine(e.einwand).indexOf('=>') >= 0) add(base + '.einwand', 'trennzeichen_im_text');
      if (!kiLine(e.antwort)) add(base + '.antwort', 'leer');
      if (kiObjectionLine(e).length > KI_ZEILE_MAX) add(base, 'zeile_zu_lang');
    });
  });
  file.aktionen.forEach((a, i) => {
    const at = '$.aktionen[' + i + ']';
    date(at + '.gueltig_von', a.gueltig_von);
    date(at + '.gueltig_bis', a.gueltig_bis);
    if (typeof a.prozent === 'number' && !Number.isInteger(a.prozent)) add(at + '.prozent', 'keine_ganze_zahl');
    const wert = kiLine(a.gilt_fuer.wert);
    if (a.gilt_fuer.ebene === 'portal' && !wert) add(at + '.gilt_fuer.wert', 'fehlt');
    if (a.gilt_fuer.ebene === 'kanal_art') {
      if (!wert) add(at + '.gilt_fuer.wert', 'fehlt');
      else if (!kiArr(choices.kanal_art).includes(wert)) add(at + '.gilt_fuer.wert', 'auswahlwert_unbekannt', kiArr(choices.kanal_art));
    }
  });
  return out;
}

function kiObjectionLine(e) {
  return kiLine(e.einwand) + ' => ' + kiLine(e.antwort);
}

function kiConvert(kind, v) {
  if (v === null || v === undefined) return undefined;
  if (kind === 'line') return kiLine(v) || undefined;
  if (kind === 'text') return kiText(v) || undefined;
  if (kind === 'lines') return kiLines(v) || undefined;
  if (kind === 'set') { const list = [...new Set(kiArr(v))]; return list.length ? list : undefined; }
  return v;
}

function kiRow(source, map) {
  const row = {};
  map.forEach((m) => {
    const v = kiConvert(m[2], kiGet(source, m[0]));
    if (v !== undefined) row[m[1]] = v;
  });
  return row;
}

function kiHasValue(v) {
  if (v === null || v === undefined || v === false) return false;
  if (typeof v === 'string') return v.trim() !== '';
  if (Array.isArray(v)) return v.length > 0;
  return true;
}

// Rows as they would be written. file has passed kiSchemaErrors and kiExtraErrors.
// opts: { testdaten: boolean }. Children carry no link yet: kiChildRows adds Kampagne.
function kiPlan(file, choices, opts) {
  const o = opts || {};
  const id = file.kampagne.id;
  const kampagne = kiRow(file, KI_MAP_KAMPAGNE);
  kampagne['Status'] = 'Entwurf';
  kampagne['Testdaten'] = o.testdaten === true;
  const leitfaeden = file.leitfaeden.map((lf) => {
    const row = kiRow(lf, KI_MAP_LEITFADEN);
    row['Einsatz'] = kiEinsatz(lf.portal, choices);
    const objections = lf.einwaende.map(kiObjectionLine).join('\\n');
    if (objections) row['Einwände'] = objections;
    // Never usable by a call as imported: no Version, Status Entwurf, no release.
    row['Status'] = 'Entwurf';
    return row;
  });
  const lead_regel = kiRow(file, KI_MAP_REGEL);
  lead_regel['Regel'] = id + ' – Lead-Regel';
  lead_regel['Aktiv'] = false;
  lead_regel['Scraping aktiv'] = false;
  const nicht = [];
  const aktionen = file.aktionen.map((a, i) => {
    const row = kiRow(a, KI_MAP_AKTION);
    row['Aktiv'] = false;
    const level = a.gilt_fuer.ebene;
    const wert = kiLine(a.gilt_fuer.wert);
    if (level === 'portal') row['Portal'] = wert;
    else if (level === 'kanal_art') row['Kanal-Art'] = wert;
    // kanal / angebot need a link to Kanäle / Pakete; the file only has a text. Without the link the
    // Aktion fits no offer (agent-tools, pickAktion), so it stays without effect until someone links it.
    else if (wert) nicht.push({ pfad: 'aktionen[' + i + '].gilt_fuer.wert', grund: level === 'kampagne' ? 'kein_feld' : 'verknuepfung_von_hand' });
    return row;
  });
  KI_NOT_STORED.forEach((n) => { if (kiHasValue(kiGet(file, n[0]))) nicht.push({ pfad: n[0], grund: n[1] }); });
  return { kampagnen_id: id, format_version: file.format_version, kampagne, leitfaeden, lead_regel, aktionen, nicht_uebernommen: nicht };
}

// Turns the webhook body into a checked request. now_stamp: "yyyyLLdd-HHmmss" for the run id.
// Returns { valid: false, response } or { valid: true, ... , plan }.
function kiRequest(body, schema, choices, nowStamp) {
  const bad = (fehler) => ({
    valid: false,
    response: { ok: false, error: {
      code: 'bad_request',
      message: 'Anfrage oder Datei ungültig. Es wurde nichts geschrieben.',
      fehler: fehler.slice(0, KI_MAX_ERRORS),
      weitere: Math.max(0, fehler.length - KI_MAX_ERRORS),
    } },
  });
  if (!kiIsObject(body)) return bad([{ pfad: 'anfrage', art: 'typ', erwartet: ['object'] }]);
  const errs = [];
  Object.keys(body).forEach((k) => { if (!KI_REQUEST_FIELDS.includes(k)) errs.push({ pfad: 'anfrage.' + kiKey(k), art: 'unbekanntes_feld' }); });
  if (!kiHas(body, 'datei')) errs.push({ pfad: 'anfrage.datei', art: 'fehlt' });
  // Fail closed: only an explicit boolean false writes. A missing switch means "nur prüfen".
  let nurPruefen = true;
  if (kiHas(body, 'nur_pruefen')) {
    if (typeof body.nur_pruefen !== 'boolean') errs.push({ pfad: 'anfrage.nur_pruefen', art: 'typ', erwartet: ['boolean'] });
    else nurPruefen = body.nur_pruefen;
  }
  let wahl = 'nichts';
  if (kiHas(body, 'bei_vorhandener_kampagne')) {
    if (!KI_WAHL.includes(body.bei_vorhandener_kampagne)) errs.push({ pfad: 'anfrage.bei_vorhandener_kampagne', art: 'wert_nicht_erlaubt', erlaubt: KI_WAHL.slice() });
    else wahl = body.bei_vorhandener_kampagne;
  }
  let testdaten = false;
  if (kiHas(body, 'testdaten')) {
    if (typeof body.testdaten !== 'boolean') errs.push({ pfad: 'anfrage.testdaten', art: 'typ', erwartet: ['boolean'] });
    else testdaten = body.testdaten;
  }
  let dateiName = '';
  // An empty name means "no name", like a missing one.
  if (kiHas(body, 'datei_name') && body.datei_name !== null && body.datei_name !== '') {
    if (typeof body.datei_name !== 'string' || !/^[A-Za-z0-9._ -]{1,120}$/.test(body.datei_name)) errs.push({ pfad: 'anfrage.datei_name', art: 'muster' });
    else dateiName = body.datei_name.trim();
  }
  let wer = '';
  if (kiHas(body, 'ausgeloest_von') && body.ausgeloest_von !== null) {
    if (!KI_AUSLOESER.includes(body.ausgeloest_von)) errs.push({ pfad: 'anfrage.ausgeloest_von', art: 'wert_nicht_erlaubt', erlaubt: KI_AUSLOESER.slice() });
    else wer = body.ausgeloest_von;
  }
  if (!nurPruefen && !wer && !errs.some((e) => e.pfad === 'anfrage.ausgeloest_von')) errs.push({ pfad: 'anfrage.ausgeloest_von', art: 'fehlt' });
  if (errs.length) return bad(errs);
  const file = body.datei;
  const schemaErrors = kiSchemaErrors(file, schema);
  if (schemaErrors.length) return bad(schemaErrors);
  const extra = kiExtraErrors(file, choices);
  if (extra.length) return bad(extra);
  const plan = kiPlan(file, choices, { testdaten });
  return {
    valid: true,
    nur_pruefen: nurPruefen,
    wahl,
    wer,
    datei_name: dateiName,
    testdaten,
    kampagnen_id: plan.kampagnen_id,
    lauf: 'ki-' + String(nowStamp || ''),
    plan,
  };
}

function kiSameValue(a, b) {
  if (typeof a === 'string' || typeof b === 'string') return kiText(a) === kiText(b);
  return a === b;
}

function kiEmpty(v) {
  return v === undefined || v === null || v === '' || (Array.isArray(v) && v.length === 0);
}

function kiDateiLabel(datei) {
  return (datei.name ? datei.name + ', ' : '') + 'SHA-256 ' + String(datei.sha256).slice(0, 16);
}

// Decides what this run does. req: result of kiRequest. existing: flat Airtable rows with id
// { kampagnen, leitfaeden, lead_regeln, aktionen }. meta: { sha256, now_iso, datei_feld }; datei_feld is
// the id of Kampagnen.Aufnahme-Datei, empty while Airtable does not have the field.
// Returns one item for the node "Entscheiden": schreiben says whether the write chain runs.
function kiDecide(req, existing, meta) {
  const plan = req.plan;
  const ex = existing || {};
  const m = meta || {};
  const datei = { name: req.datei_name || '', sha256: kiStr(m.sha256), format_version: plan.format_version };
  const base = {
    schreiben: false,
    status: 200,
    fall: '',
    wahl: req.wahl,
    nur_pruefen: req.nur_pruefen !== false,
    kampagnen_id: plan.kampagnen_id,
    lauf: req.lauf,
    wer: req.wer || '',
    datei,
    testdaten: req.testdaten === true,
    gestartet: kiStr(m.now_iso),
    kampagne_record: '',
    datei_feld: KI_FIELD_ID.test(kiStr(m.datei_feld)) ? kiStr(m.datei_feld) : '',
    notiz_eigen: false,
    anlegen: { kampagne: null, fuellen: null, datei: null, leitfaeden: [], lead_regel: null, aktionen: [] },
    nicht_uebernommen: plan.nicht_uebernommen,
  };
  const refuse = (status, code, message, data) => Object.assign(base, {
    status,
    response: Object.assign({ ok: false, error: { code, message } }, data ? { data } : {}),
  });
  // Without the fingerprint the log could not say which file was imported: no decision at all.
  if (!KI_SHA256.test(datei.sha256)) return refuse(500, 'fingerabdruck_fehlt', 'Der Fingerabdruck der Datei fehlt. Es wurde nichts geschrieben.');
  const wanted = plan.kampagnen_id;
  // The fingerprint in the name tells whether this very file is already attached.
  const anhang = wanted + '-' + datei.sha256.slice(0, 16) + '.json';
  const matches = kiArr(ex.kampagnen).filter((c) => c && c.id && kiStr(c['Kampagnen-ID']).toUpperCase() === wanted);
  if (matches.length > 1) {
    return refuse(200, 'kampagnen_id_nicht_eindeutig', 'Die Kampagnen-ID steht in Airtable mehr als einmal. Es wurde nichts geschrieben.', { treffer: matches.length });
  }
  const note = (prefix, tail) => prefix + ' Lauf ' + req.lauf + ', Datei ' + kiDateiLabel(datei) + ', ausgelöst von ' + (req.wer || 'unbekannt') + '. ' + tail;
  const openNote = note(KI_NOTE_OPEN, 'Steht dieser Text noch hier, ist der Import nicht fertig geworden (Fehler-Log und n8n-Ausführung ansehen).');
  const notStored = plan.nicht_uebernommen.map((n) => n.pfad);
  base.notiz_fertig = note(KI_NOTE_DONE, notStored.length ? 'Nur in der angehängten Aufnahme-Datei, nicht in Feldern: ' + notStored.join(', ') + '.' : 'Alle Angaben der Datei stehen in Feldern.');
  let vergleich = null;
  if (!matches.length) {
    base.fall = 'neu';
    base.notiz_eigen = true;
    base.anlegen = {
      kampagne: Object.assign({}, plan.kampagne, { 'Notiz': openNote }),
      fuellen: null,
      datei: anhang,
      leitfaeden: plan.leitfaeden,
      lead_regel: plan.lead_regel,
      aktionen: plan.aktionen,
    };
  } else {
    const c = matches[0];
    base.kampagne_record = c.id;
    const status = kiStr(c['Status']);
    // Hard rule: a campaign that left "Entwurf" is never touched, whatever the request says.
    if (status !== 'Entwurf') {
      return refuse(200, 'kampagne_nicht_entwurf', 'Die Kampagne gibt es schon und sie steht nicht mehr auf „Entwurf“. Der Import ändert sie nicht.', { status_in_airtable: status || 'leer' });
    }
    const mine = (rows) => kiArr(rows).filter((r) => r && r.id && kiArr(r['Kampagne']).includes(c.id));
    const split = (rows, field, planned) => {
      const have = new Set(mine(rows).map((r) => kiNameKey(r[field])).filter(Boolean));
      const wantedKeys = new Set(planned.map((r) => kiNameKey(r[field])));
      return {
        fehlen: planned.filter((r) => !have.has(kiNameKey(r[field]))),
        vorhanden: planned.filter((r) => have.has(kiNameKey(r[field]))).length,
        nur_in_airtable: [...have].filter((k) => !wantedKeys.has(k)).length,
      };
    };
    const lf = split(ex.leitfaeden, 'Leitfaden', plan.leitfaeden);
    const lr = split(ex.lead_regeln, 'Regel', [plan.lead_regel]);
    const ak = split(ex.aktionen, 'Aktion', plan.aktionen);
    const dateiFehlt = !kiArr(c[KI_DATEI_FELD]).some((f) => f && f.filename === anhang);
    const fill = {};
    const gleich = [];
    const abweichend = [];
    Object.keys(plan.kampagne).forEach((field) => {
      // Never changed on an existing campaign: its name, its key, its status, the test flag.
      if (['Kampagne', 'Kampagnen-ID', 'Status', 'Testdaten'].includes(field)) return;
      if (kiEmpty(c[field])) fill[field] = plan.kampagne[field];
      else if (kiSameValue(c[field], plan.kampagne[field])) gleich.push(field);
      else abweichend.push(field);
    });
    // The note is only ours when it is empty or still holds the marker of an unfinished import.
    const markerOpen = kiStr(c['Notiz']).indexOf(KI_NOTE_OPEN) === 0;
    const noteOurs = kiEmpty(c['Notiz']) || markerOpen;
    const count = (s) => ({ fehlen: s.fehlen.length, vorhanden: s.vorhanden, nur_in_airtable: s.nur_in_airtable });
    vergleich = {
      kampagne: { leer_in_airtable: Object.keys(fill), gleich, abweichend },
      leitfaeden: count(lf),
      lead_regeln: count(lr),
      aktionen: count(ak),
      aufnahme_datei: { fehlt: dateiFehlt },
    };
    if (req.wahl !== 'fehlendes_ergaenzen') {
      return refuse(200, 'kampagne_vorhanden', 'Die Kampagne gibt es schon. Ohne ausdrückliche Wahl (bei_vorhandener_kampagne) schreibt der Import nichts.', { vergleich, wahl_moeglich: KI_WAHL.filter((w) => w !== 'nichts') });
    }
    base.fall = 'ergaenzen';
    // An open marker is work too: every record may be there while the final note is still missing.
    const todo = lf.fehlen.length + lr.fehlen.length + ak.fehlen.length + Object.keys(fill).length + (dateiFehlt ? 1 : 0) + (markerOpen ? 1 : 0);
    base.notiz_eigen = noteOurs && todo > 0;
    const first = Object.assign({}, fill);
    if (base.notiz_eigen) first['Notiz'] = openNote;
    base.anlegen = {
      kampagne: null,
      fuellen: Object.keys(first).length ? first : null,
      datei: dateiFehlt ? anhang : null,
      leitfaeden: lf.fehlen,
      lead_regel: lr.fehlen.length ? plan.lead_regel : null,
      aktionen: ak.fehlen,
    };
    if (!todo) {
      return Object.assign(base, { response: { ok: true, data: { modus: base.nur_pruefen ? 'nur_pruefen' : 'schreiben', fall: 'ergaenzen', kampagnen_id: wanted, nichts_zu_tun: true, vergleich, nicht_uebernommen: plan.nicht_uebernommen, datei } } });
    }
  }
  const a = base.anlegen;
  if (base.nur_pruefen) {
    const wuerde = { 'Leitfäden': a.leitfaeden, 'Lead-Regeln': a.lead_regel ? [a.lead_regel] : [], 'Aktionen': a.aktionen };
    if (a.kampagne) wuerde['Kampagnen'] = [a.kampagne];
    const data = { modus: 'nur_pruefen', fall: base.fall, kampagnen_id: wanted, wuerde_anlegen: wuerde, nicht_uebernommen: plan.nicht_uebernommen, datei };
    if (a.datei) data.wuerde_anhaengen = { name: a.datei, feld_angelegt: !!base.datei_feld };
    if (a.fuellen) data.wuerde_ergaenzen = { 'Kampagnen': a.fuellen };
    if (vergleich) data.vergleich = vergleich;
    return Object.assign(base, { response: { ok: true, data } });
  }
  // Before the first write: without the field the file has no place, and a campaign without its file
  // would be half an import.
  if (a.datei && !base.datei_feld) {
    return refuse(200, 'feld_nicht_angelegt', 'Das Anhangfeld „Kampagnen.' + KI_DATEI_FELD + '“ ist in Airtable nicht angelegt oder im Workflow nicht eingetragen. Ohne das Feld kann die Datei nicht an der Kampagne liegen. Es wurde nichts geschrieben.', { feld: 'Kampagnen.' + KI_DATEI_FELD });
  }
  return Object.assign(base, { schreiben: true, vergleich });
}

// Reads what the write nodes returned. $ is the n8n node accessor of a Code node.
// A node that did not run gives [].
function kiOutputs($) {
  const out = {};
  Object.keys(KI_NODES).forEach((key) => {
    let items = [];
    try {
      const n = $(KI_NODES[key]);
      if (n.isExecuted !== false) items = n.all().map((i) => (i && i.json) || {});
    } catch (e) {
      items = [];
    }
    out[key] = items;
  });
  return out;
}

// The file comes right after the campaign: a failed upload leaves one draft and nothing else.
const KI_STEPS = ['kampagne', 'datei', 'leitfaeden', 'lead_regel', 'aktionen', 'abschluss'];

// What has been written so far. upTo: evaluate only the steps before this one (a preparing node asks
// about its predecessors); without upTo all steps. A step counts as done only when every planned
// record came back with a record id; anything else (error item, missing item) is a failure, and no
// later step runs after a failure.
function kiProgress(decision, outputs, upTo) {
  const a = decision.anlegen;
  const o = outputs || {};
  const planned = {
    kampagne: a.kampagne || a.fuellen ? 1 : 0,
    datei: a.datei ? 1 : 0,
    leitfaeden: a.leitfaeden.length,
    lead_regel: a.lead_regel ? 1 : 0,
    aktionen: a.aktionen.length,
    abschluss: decision.notiz_eigen ? 1 : 0,
  };
  const items = {
    kampagne: a.kampagne ? o.kampagne_neu : o.kampagne_fuellen,
    datei: o.datei,
    leitfaeden: o.leitfaeden,
    lead_regel: o.lead_regel,
    aktionen: o.aktionen,
    abschluss: o.abschluss,
  };
  const ids = (list) => kiArr(list).map((i) => (i && typeof i.id === 'string' ? i.id : '')).filter((id) => KI_RECORD_ID.test(id));
  const state = { kampagne_record: decision.kampagne_record || '', schritte: [], fehlgeschlagen: null };
  const until = upTo ? KI_STEPS.indexOf(upTo) : KI_STEPS.length;
  if (until < 0) throw new Error('schritt_unbekannt: ' + upTo);
  for (let i = 0; i < until; i += 1) {
    const step = KI_STEPS[i];
    const got = planned[step] ? ids(items[step]) : [];
    const ok = got.length === planned[step];
    state.schritte.push({ schritt: step, geplant: planned[step], geschrieben: got, ok });
    if (step === 'kampagne' && a.kampagne && got.length === 1) state.kampagne_record = got[0];
    if (!ok) { state.fehlgeschlagen = step; break; }
  }
  // Without the record of the campaign nothing can be linked: counts as a failure of that step.
  if (!state.fehlgeschlagen && until > 0 && !KI_RECORD_ID.test(state.kampagne_record)) state.fehlgeschlagen = 'kampagne';
  return state;
}

// First write: the new campaign, or the empty fields of the existing draft. _op routes the item
// and is not sent to Airtable (ignoreFields).
function kiCampaignRow(decision) {
  const a = decision.anlegen;
  if (a.kampagne) return [Object.assign({ _op: 'create' }, a.kampagne)];
  if (a.fuellen) return [Object.assign({ _op: 'update', id: decision.kampagne_record }, a.fuellen)];
  return [{ _op: 'none' }];
}

// Body data for "Upload attachment". The call adds a file; that it keeps the ones
// already there is not spelled out in the Airtable docs (check in the first test run). Returns [] when the
// file is already attached or the campaign was not written.
function kiFileRow(decision, outputs, file) {
  const state = kiProgress(decision, outputs, 'datei');
  if (state.fehlgeschlagen || !decision.anlegen.datei) return [];
  return [{
    record_id: state.kampagne_record,
    field_id: decision.datei_feld,
    filename: decision.anlegen.datei,
    file: Buffer.from(kiFileText(file), 'utf8').toString('base64'),
  }];
}

// Rows of one child table, each linked to the campaign. kind: leitfaeden | lead_regel | aktionen.
// Returns [] after a failure of an earlier step.
function kiChildRows(decision, outputs, kind) {
  const state = kiProgress(decision, outputs, kind);
  if (state.fehlgeschlagen) return [];
  const a = decision.anlegen;
  const rows = kind === 'lead_regel' ? (a.lead_regel ? [a.lead_regel] : []) : a[kind];
  return rows.map((r) => Object.assign({}, r, { 'Kampagne': [state.kampagne_record] }));
}

// Last write: replaces the marker "Import unvollständig" with the final note. Only when every
// record was written and the note is ours.
function kiFinishRow(decision, outputs) {
  const state = kiProgress(decision, outputs, 'abschluss');
  if (state.fehlgeschlagen || !decision.notiz_eigen) return [];
  return [{ id: state.kampagne_record, 'Notiz': decision.notiz_fertig }];
}

function kiWritten(state) {
  const by = {};
  state.schritte.forEach((s) => { by[s.schritt] = s.geschrieben; });
  return by;
}

// Fields of an existing campaign this run filled; the note is bookkeeping, not a filled field.
function kiFilled(decision) {
  return decision.anlegen.fuellen ? Object.keys(decision.anlegen.fuellen).filter((f) => f !== 'Notiz') : [];
}

const KI_CLEANUP = 'Der Import ist nicht fertig geworden. Was schon in Airtable steht, nennt „geschrieben“; alles davon ist ohne Wirkung '
  + '(Kampagne und Leitfaden „Entwurf“, Aktion und Lead-Regel nicht aktiv). Zwei Wege: denselben Aufruf mit '
  + 'bei_vorhandener_kampagne = fehlendes_ergaenzen wiederholen (legt nur an, was fehlt), oder die genannten Datensätze '
  + 'in Airtable von Hand löschen. Der Import löscht nichts.';

// One row for Fehler-Log: who, when, which file, what was written. Never a value from the file.
// meta: { now_iso, execution_id }.
function kiLogRow(decision, outputs, meta) {
  const m = meta || {};
  const state = kiProgress(decision, outputs);
  const failed = state.fehlgeschlagen;
  const what = failed ? 'UNVOLLSTÄNDIG, Schritt ' + failed : (decision.fall === 'neu' ? 'angelegt (Entwurf)' : 'ergänzt');
  const message = {
    wer: decision.wer,
    wann: kiStr(m.now_iso),
    datei: decision.datei,
    kampagnen_id: decision.kampagnen_id,
    kampagne_record: state.kampagne_record,
    lauf: decision.lauf,
    fall: decision.fall,
    wahl: decision.wahl,
    geschrieben: kiWritten(state),
    ergaenzte_felder: kiFilled(decision),
    nicht_uebernommen: decision.nicht_uebernommen.map((n) => n.pfad),
    fehlgeschlagen: failed,
    version: KAMPAGNEN_IMPORT_VERSION,
  };
  if (failed) message.aufraeumen = KI_CLEANUP;
  const row = {
    'Kurztext': ('Kampagnen-Import: ' + decision.kampagnen_id + ' ' + what).slice(0, 250),
    'Zeit': kiStr(m.now_iso),
    // error opens an alert (workflow "Alert"); a finished import is information and already done.
    'Stufe': failed ? 'error' : 'info',
    'Quelle': 'n8n',
    'Workflow': KI_WORKFLOW,
    'Meldung': JSON.stringify(message).slice(0, 90000),
    'Erledigt': !failed,
    'Testdaten': decision.testdaten === true,
  };
  if (!failed) row['Erledigt von'] = 'Kampagnen-Import';
  if (kiStr(m.execution_id)) row['Ausführungs-ID'] = kiStr(m.execution_id);
  return row;
}

// Answer of a write run. 200 when every record is written, 500 when the run stopped in the middle.
function kiResult(decision, outputs) {
  const state = kiProgress(decision, outputs);
  const logged = kiArr(outputs.protokoll).some((i) => i && typeof i.id === 'string' && KI_RECORD_ID.test(i.id));
  const data = {
    modus: 'schreiben',
    fall: decision.fall,
    kampagnen_id: decision.kampagnen_id,
    kampagne_record: state.kampagne_record,
    lauf: decision.lauf,
    geschrieben: kiWritten(state),
    ergaenzte_felder: kiFilled(decision),
    nicht_uebernommen: decision.nicht_uebernommen,
    datei: decision.datei,
    protokoll: logged,
  };
  if (decision.vergleich) data.vergleich = decision.vergleich;
  if (!logged) data.hinweis = 'Der Eintrag im Fehler-Log wurde nicht geschrieben. Wer, wann und welche Datei stehen in der n8n-Ausführung' + (decision.notiz_eigen ? ' und in der Notiz der Kampagne.' : '.');
  if (state.fehlgeschlagen) {
    data.fehlgeschlagen = state.fehlgeschlagen;
    data.aufraeumen = KI_CLEANUP;
    return { status: 500, response: { ok: false, error: { code: 'import_unvollstaendig', message: 'Der Import ist beim Schritt „' + state.fehlgeschlagen + '“ stehen geblieben.' }, data } };
  }
  return { status: 200, response: { ok: true, data } };
}
`;

const importCall = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Import-Aufruf',
    parameters: {
      httpMethod: 'POST',
      path: 'stepsales-kampagnen-import',
      authentication: 'headerAuth',
      responseMode: 'responseNode',
      options: {}
    },
    credentials: { httpHeaderAuth: newCredential('StepSales Kampagnen-Import Secret') }
  },
  output: [{ json: { headers: {}, body: { nur_pruefen: true, datei_name: 'TEST-kampagne.json', datei: { format_version: '0.1' } } } }]
});

const validate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anfrage prüfen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Schema of the intake file, embedded from docs/kampagnen/kampagne.schema.json by the generator.
const SCHEMA = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "https://github.com/dsactivi-2/StepSales_v2/docs/kampagnen/kampagne.schema.json", "title": "StepSales Kampagnen-Aufnahme", "description": "Entwurf 0.1 (Issue #244). Felder folgen ADR-0028; endgültig mit den Tabellen aus #209.", "type": "object", "additionalProperties": false, "required": ["format_version", "kampagne", "auftritt", "produkt", "lead_regel", "leitfaeden", "inbound", "aktionen", "anrufregeln", "mails", "tests", "erfolg", "offene_punkte"], "$defs": {"datum": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}, "datum_oder_leer": {"anyOf": [{"$ref": "#/$defs/datum"}, {"type": "null"}]}, "text_oder_leer": {"type": ["string", "null"], "maxLength": 2000}, "zahl_oder_leer": {"type": ["number", "null"], "minimum": 0}, "prozent_oder_leer": {"type": ["number", "null"], "minimum": 0, "maximum": 100}, "textliste": {"type": "array", "items": {"type": "string", "maxLength": 600}, "maxItems": 30}, "agententext_oder_leer": {"type": ["string", "null"], "maxLength": 600}, "agentenliste": {"type": "array", "items": {"type": "string", "maxLength": 300}, "maxItems": 8}, "spanne": {"type": "object", "additionalProperties": false, "required": ["von", "bis"], "properties": {"von": {"type": "integer", "minimum": 0}, "bis": {"type": "integer", "minimum": 0}}}}, "properties": {"format_version": {"const": "0.1"}, "kampagne": {"type": "object", "additionalProperties": false, "required": ["id", "name", "ziel", "verantwortlich", "status", "start", "ende", "prioritaet", "sprache"], "properties": {"id": {"type": "string", "pattern": "^[A-Z0-9_]{3,40}$"}, "name": {"type": "string", "minLength": 3, "maxLength": 120}, "ziel": {"type": "string", "minLength": 3, "maxLength": 400}, "verantwortlich": {"type": "string", "minLength": 2, "maxLength": 120}, "status": {"const": "Entwurf"}, "start": {"$ref": "#/$defs/datum"}, "ende": {"$ref": "#/$defs/datum_oder_leer"}, "prioritaet": {"type": "integer", "minimum": 1, "maximum": 99}, "sprache": {"enum": ["de"]}}}, "auftritt": {"type": "object", "additionalProperties": false, "required": ["anrufer_name", "vertragspartner", "rechnungssteller", "persona_name", "anzeigenummer", "absender_adresse", "reply_to"], "properties": {"anrufer_name": {"type": "string", "minLength": 3, "maxLength": 160}, "vertragspartner": {"type": "string", "minLength": 3, "maxLength": 160}, "rechnungssteller": {"type": "string", "minLength": 3, "maxLength": 160}, "persona_name": {"$ref": "#/$defs/text_oder_leer"}, "anzeigenummer": {"type": ["string", "null"], "pattern": "^\\\\+[1-9][0-9]{6,14}$"}, "absender_adresse": {"$ref": "#/$defs/text_oder_leer"}, "reply_to": {"$ref": "#/$defs/text_oder_leer"}}}, "produkt": {"type": "object", "additionalProperties": false, "required": ["beschreibung", "quelle", "positionen", "nicht_versprechen", "abschlussweg", "nach_dem_kauf"], "properties": {"beschreibung": {"type": "string", "minLength": 3, "maxLength": 600}, "quelle": {"enum": ["kanal_katalog", "eigene_liste"]}, "positionen": {"type": "array", "maxItems": 50, "items": {"type": "object", "additionalProperties": false, "required": ["name", "beschreibung", "laufzeit_tage", "preis_netto"], "properties": {"name": {"type": "string", "minLength": 2, "maxLength": 120}, "beschreibung": {"type": "string", "maxLength": 600}, "laufzeit_tage": {"$ref": "#/$defs/zahl_oder_leer"}, "preis_netto": {"$ref": "#/$defs/zahl_oder_leer"}}}}, "nicht_versprechen": {"$ref": "#/$defs/textliste"}, "abschlussweg": {"type": "array", "minItems": 1, "items": {"enum": ["angebot_per_mail", "rechnung_per_stripe", "zweittermin"]}}, "nach_dem_kauf": {"$ref": "#/$defs/text_oder_leer"}}}, "lead_regel": {"type": "object", "additionalProperties": false, "required": ["quellen", "suchbegriffe", "region", "anzeige_alter_tage", "anrufbar_tage_nach_abruf", "firmengroesse", "max_anzeigen_je_firma", "zusaetzliche_ausschluesse", "rechtsgrundlage", "scraping"], "properties": {"quellen": {"type": "array", "minItems": 1, "items": {"type": "string", "maxLength": 60}}, "suchbegriffe": {"$ref": "#/$defs/textliste"}, "region": {"type": "string", "maxLength": 120}, "anzeige_alter_tage": {"$ref": "#/$defs/spanne"}, "anrufbar_tage_nach_abruf": {"type": ["integer", "null"], "minimum": 1, "maximum": 90}, "firmengroesse": {"$ref": "#/$defs/spanne"}, "max_anzeigen_je_firma": {"type": "integer", "minimum": 1}, "zusaetzliche_ausschluesse": {"$ref": "#/$defs/textliste"}, "rechtsgrundlage": {"$ref": "#/$defs/text_oder_leer"}, "scraping": {"type": "object", "additionalProperties": false, "required": ["aktiv", "limit_anzeigen_je_lauf", "kostendeckel_usd_je_lauf", "kostendeckel_usd_je_monat", "zeitplan"], "properties": {"aktiv": {"const": false}, "limit_anzeigen_je_lauf": {"$ref": "#/$defs/zahl_oder_leer"}, "kostendeckel_usd_je_lauf": {"$ref": "#/$defs/zahl_oder_leer"}, "kostendeckel_usd_je_monat": {"$ref": "#/$defs/zahl_oder_leer"}, "zeitplan": {"enum": ["manuell", "taeglich", "woechentlich"]}}}}}, "leitfaeden": {"type": "array", "minItems": 1, "maxItems": 20, "items": {"type": "object", "additionalProperties": false, "required": ["name", "portal", "ziel", "einstieg", "fragen", "positionierung", "einwaende", "verboten", "rabatt_modus"], "properties": {"name": {"type": "string", "minLength": 2, "maxLength": 120}, "portal": {"$ref": "#/$defs/text_oder_leer"}, "ziel": {"type": "string", "minLength": 3, "maxLength": 400}, "einstieg": {"type": "string", "minLength": 3, "maxLength": 600}, "fragen": {"$ref": "#/$defs/agentenliste"}, "positionierung": {"type": "string", "minLength": 3, "maxLength": 600}, "einwaende": {"description": "Einwand und Antwort stehen in Airtable in einer Zeile „Einwand => Antwort“. Die ganze Zeile hat höchstens 300 Zeichen; das prüft der Import.", "type": "array", "maxItems": 8, "items": {"type": "object", "additionalProperties": false, "required": ["einwand", "antwort"], "properties": {"einwand": {"type": "string", "maxLength": 295}, "antwort": {"type": "string", "maxLength": 295}}}}, "verboten": {"$ref": "#/$defs/agentenliste"}, "rabatt_modus": {"enum": ["nie_als_einstieg", "aktion_darf_genannt_werden"]}}}}, "inbound": {"type": "object", "additionalProperties": false, "required": ["bezug", "hinweise"], "properties": {"bezug": {"$ref": "#/$defs/agententext_oder_leer"}, "hinweise": {"$ref": "#/$defs/agentenliste"}}}, "aktionen": {"type": "array", "maxItems": 30, "items": {"type": "object", "additionalProperties": false, "required": ["name", "info_fuer_agentin", "prozent", "art", "gueltig_von", "gueltig_bis", "gilt_fuer"], "properties": {"name": {"type": "string", "minLength": 2, "maxLength": 120}, "info_fuer_agentin": {"type": "string", "maxLength": 600}, "prozent": {"$ref": "#/$defs/prozent_oder_leer"}, "art": {"enum": ["verhandlungsrabatt_bis", "fester_aktionsrabatt"]}, "gueltig_von": {"$ref": "#/$defs/datum"}, "gueltig_bis": {"$ref": "#/$defs/datum"}, "gilt_fuer": {"type": "object", "additionalProperties": false, "required": ["ebene", "wert"], "properties": {"ebene": {"enum": ["kampagne", "portal", "kanal_art", "kanal", "angebot"]}, "wert": {"$ref": "#/$defs/text_oder_leer"}}}}}}, "anrufregeln": {"type": "object", "additionalProperties": false, "required": ["anteil_leitungen_prozent", "tageslimit_anrufe", "abweichende_anrufzeiten"], "properties": {"anteil_leitungen_prozent": {"$ref": "#/$defs/prozent_oder_leer"}, "tageslimit_anrufe": {"$ref": "#/$defs/zahl_oder_leer"}, "abweichende_anrufzeiten": {"$ref": "#/$defs/text_oder_leer"}}}, "mails": {"type": "object", "additionalProperties": false, "required": ["eigene_vorlagen", "follow_up_abstand_tage"], "properties": {"eigene_vorlagen": {"type": "boolean"}, "follow_up_abstand_tage": {"$ref": "#/$defs/text_oder_leer"}}}, "tests": {"type": "object", "additionalProperties": false, "required": ["szenario_outbound", "szenario_inbound", "freigabe_durch"], "properties": {"szenario_outbound": {"type": "string", "minLength": 3, "maxLength": 800}, "szenario_inbound": {"type": "string", "minLength": 3, "maxLength": 800}, "freigabe_durch": {"type": "string", "minLength": 2, "maxLength": 120}}}, "erfolg": {"type": "object", "additionalProperties": false, "required": ["kennzahlen", "ziel", "budget_eur_je_monat"], "properties": {"kennzahlen": {"$ref": "#/$defs/textliste"}, "ziel": {"$ref": "#/$defs/text_oder_leer"}, "budget_eur_je_monat": {"$ref": "#/$defs/zahl_oder_leer"}}}, "offene_punkte": {"$ref": "#/$defs/textliste"}}};
// Select values Airtable knows, embedded from airtable/schema.json by the generator.
const CHOICES = {"quellen": ["stellenanzeigen", "stepstone", "indeed"], "einsatz": ["standard", "indeed", "stepstone", "jobboerse", "regional", "karriereseite", "mehrere_quellen"], "kanal_art": ["Basis", "Jobbörse", "Social Media", "Programmatic", "Regional", "Fachportal", "Bundle"]};
const j = $input.first().json || {};
const stamp = DateTime.now().setZone('Europe/Berlin').toFormat('yyyyLLdd-HHmmss');
return [{ json: kiRequest(j.body, SCHEMA, CHOICES, stamp) }];`
    }
  },
  output: [{ json: { valid: true, nur_pruefen: true, wahl: 'nichts', wer: '', datei_name: 'TEST-kampagne.json', testdaten: false, kampagnen_id: 'TEST_IMPORT_1', lauf: 'ki-20261210-140000', plan: { kampagnen_id: 'TEST_IMPORT_1', format_version: '0.1', kampagne: {}, leitfaeden: [], lead_regel: {}, aktionen: [], nicht_uebernommen: [] } } }]
});

const isValid = ifElse({
  version: 2.2,
  config: {
    name: 'Anfrage gültig?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const respondBad = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort 400',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 400 } }
  }
});

const fingerprint = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: {
    name: 'Datei-Fingerabdruck',
    parameters: { action: 'hash', type: 'SHA256', value: expr("{{ JSON.stringify($('Import-Aufruf').first().json.body.datei, null, 2) }}"), dataPropertyName: 'datei_sha256', encoding: 'hex' }
  },
  output: [{ json: { datei_sha256: '0000000000000000000000000000000000000000000000000000000000000000' } }]
});

const findCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne suchen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: false, limit: 10, filterByFormula: expr("UPPER(TRIM({Kampagnen-ID}))='{{ String($('Anfrage prüfen').first().json.kampagnen_id || '').replace(/[^A-Z0-9_]/g, '') || '-' }}'"), options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } }]
});

const findGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Leitfäden lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, returnAll: true, options: { fields: ['Leitfaden', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITTEST00001', Leitfaden: 'TEST Leitfaden', Kampagne: ['recKAMPTEST00001'] } }]
});

const findRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regeln lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, options: { fields: ['Regel', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', Regel: 'TEST_IMPORT_1 – Lead-Regel', Kampagne: ['recKAMPTEST00001'] } }]
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Aktionen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, options: { fields: ['Aktion', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', Aktion: 'TEST Aktion', Kampagne: ['recKAMPTEST00001'] } }]
});

const decide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Entscheiden',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Id of Kampagnen.Aufnahme-Datei from airtable/schema.json, embedded by the generator. Empty = not created yet.
const DATEI_FELD = 'fldzLziJ9Z83W5ZcT';
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json || {})).filter((r) => r.id);
const req = $('Anfrage prüfen').first().json;
const existing = {
  kampagnen: rows('Kampagne suchen'),
  leitfaeden: rows('Leitfäden lesen'),
  lead_regeln: rows('Lead-Regeln lesen'),
  aktionen: rows('Aktionen lesen'),
};
const sha = ($('Datei-Fingerabdruck').first().json || {}).datei_sha256;
return [{ json: kiDecide(req, existing, { sha256: sha, now_iso: DateTime.now().toUTC().toISO(), datei_feld: DATEI_FELD }) }];`
    }
  },
  output: [{ json: { schreiben: false, status: 200, fall: 'neu', kampagnen_id: 'TEST_IMPORT_1', response: { ok: true, data: { modus: 'nur_pruefen', fall: 'neu' } } } }]
});

const shouldWrite = ifElse({
  version: 2.2,
  config: {
    name: 'Schreiben?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.schreiben === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const respond = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: expr('{{ $json.status }}') } }
  }
});

const campaignRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Kampagne vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiCampaignRow($('Entscheiden').first().json).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { _op: 'create', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } }]
});

const isNew = ifElse({
  version: 2.2,
  config: {
    name: 'Neue Kampagne?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._op }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' }
    }
  }
});

const isFill = ifElse({
  version: 2.2,
  config: {
    name: 'Leere Felder füllen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._op }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'update' }], combinator: 'and' }
    }
  }
});

const createCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: AUTO, options: { ignoreFields: '_op' } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } } }]
});

const fillCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne ergänzen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: ID_MATCH, options: { ignoreFields: '_op' } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } } }]
});

const fileRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Datei vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiFileRow($('Entscheiden').first().json, kiOutputs($), $('Import-Aufruf').first().json.body.datei).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { record_id: 'recKAMPTEST00001', field_id: 'fldDATEITEST00001', filename: 'TEST_IMPORT_1-0000000000000000.json', file: 'e30=' } }]
});

const needFile = ifElse({
  version: 2.2,
  config: {
    name: 'Datei anzuhängen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.record_id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const uploadFile = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Aufnahme-Datei anhängen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: expr('https://content.airtable.com/v0/appLXW1HK6fe213yO/{{ $json.record_id }}/{{ $json.field_id }}/uploadAttachment'), authentication: 'predefinedCredentialType', nodeCredentialType: 'airtableTokenApi',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr("{{ JSON.stringify({ contentType: 'application/json', filename: $json.filename, file: $json.file }) }}"),
      options: { timeout: 60000 }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: {} } }]
});

const guideRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Leitfäden vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'leitfaeden').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Leitfaden: 'TEST Leitfaden', Einsatz: 'standard', Status: 'Entwurf', Kampagne: ['recKAMPTEST00001'] } }]
});

const needGuides = ifElse({
  version: 2.2,
  config: {
    name: 'Leitfäden anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Leitfaden'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Leitfäden anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITTEST00001', fields: { Leitfaden: 'TEST Leitfaden', Status: 'Entwurf' } } }]
});

const ruleRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Lead-Regel vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'lead_regel').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Regel: 'TEST_IMPORT_1 – Lead-Regel', Aktiv: false, 'Scraping aktiv': false, Kampagne: ['recKAMPTEST00001'] } }]
});

const needRule = ifElse({
  version: 2.2,
  config: {
    name: 'Lead-Regel anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Regel'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createRule = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regel anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', fields: { Regel: 'TEST_IMPORT_1 – Lead-Regel' } } }]
});

const actionRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Aktionen vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'aktionen').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Aktion: 'TEST Aktion', Aktiv: false, Kampagne: ['recKAMPTEST00001'] } }]
});

const needActions = ifElse({
  version: 2.2,
  config: {
    name: 'Aktionen anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Aktion'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Aktionen anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', fields: { Aktion: 'TEST Aktion', Aktiv: false } } }]
});

const finishRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Abschluss vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiFinishRow($('Entscheiden').first().json, kiOutputs($)).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { id: 'recKAMPTEST00001', Notiz: 'Import abgeschlossen: Lauf ki-20261210-140000' } }]
});

const needFinish = ifElse({
  version: 2.2,
  config: {
    name: 'Abschluss zu schreiben?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const finishCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne abschließen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: ID_MATCH, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { Notiz: 'Import abgeschlossen: Lauf ki-20261210-140000' } } }]
});

const logRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Protokoll vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const executionId = typeof $execution !== 'undefined' && $execution ? String($execution.id || '') : '';
return [{ json: kiLogRow($('Entscheiden').first().json, kiOutputs($), { now_iso: DateTime.now().toUTC().toISO(), execution_id: executionId }) }];`
    }
  },
  output: [{ json: { Kurztext: 'Kampagnen-Import: TEST_IMPORT_1 angelegt (Entwurf)', Stufe: 'info', Quelle: 'n8n', Workflow: 'StepSales – Kampagnen-Import', Meldung: '{}', Erledigt: true, Testdaten: true } }]
});

const writeLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Import protokollieren',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000001' } }]
});

const result = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Ergebnis',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return [{ json: kiResult($('Entscheiden').first().json, kiOutputs($)) }];`
    }
  },
  output: [{ json: { status: 200, response: { ok: true, data: { modus: 'schreiben', fall: 'neu', kampagnen_id: 'TEST_IMPORT_1' } } } }]
});

const note = sticky('## StepSales – Kampagnen-Import\nVertrag: docs/contracts/kampagnen-import.md (#245, ADR-0028).\n- Auth: Header-Auth mit eigenem Secret (Credential „StepSales Kampagnen-Import Secret“), nicht das Secret der Agents.\n- Vorgabe „nur prüfen“: Ohne nur_pruefen = false wird nichts geschrieben; die Antwort zeigt, was angelegt würde.\n- Geschrieben wird immer unwirksam: Kampagne und Leitfaden „Entwurf“, Aktion und Lead-Regel nicht aktiv, Scraping aus. Rechtsgrundlage und Leitfaden-Version setzt der Import nie.\n- Schreiben dürfen Denis und Adel (ausgeloest_von). Die Datei hängt danach an der Kampagne (Aufnahme-Datei); fehlt das Feld in Airtable, wird nichts geschrieben.\n- Gibt es die Kampagnen-ID schon: ohne bei_vorhandener_kampagne = fehlendes_ergaenzen wird nichts geschrieben. Eine Kampagne, die nicht mehr „Entwurf“ ist, wird nie geändert.\n- Der Import überschreibt nichts und löscht nichts. Bricht ein Schritt ab, bleibt an der Kampagne die Notiz „Import unvollständig“ und im Fehler-Log steht ein Eintrag der Stufe error.\n- Kein Error-Workflow „Fehler-Stopp“ anhängen: er würde das Wählen abschalten.', { color: 4 });

export default workflow('stepsales-kampagnen-import', 'StepSales – Kampagnen-Import')
  .add(importCall)
  .to(validate)
  .to(isValid
    .onTrue(fingerprint.to(findCampaign.to(findGuides.to(findRules.to(findActions.to(decide.to(shouldWrite
      .onTrue(campaignRow.to(isNew
        .onTrue(createCampaign)
        .onFalse(isFill
          .onTrue(fillCampaign)
          .onFalse(fileRow))))
      .onFalse(respond))))))))
    .onFalse(respondBad))
  .add(createCampaign)
  .to(fileRow)
  .add(fillCampaign)
  .to(fileRow)
  .add(fileRow)
  .to(needFile.onTrue(uploadFile).onFalse(guideRows))
  .add(uploadFile)
  .to(guideRows)
  .add(guideRows)
  .to(needGuides.onTrue(createGuides).onFalse(ruleRows))
  .add(createGuides)
  .to(ruleRows)
  .add(ruleRows)
  .to(needRule.onTrue(createRule).onFalse(actionRows))
  .add(createRule)
  .to(actionRows)
  .add(actionRows)
  .to(needActions.onTrue(createActions).onFalse(finishRow))
  .add(createActions)
  .to(finishRow)
  .add(finishRow)
  .to(needFinish.onTrue(finishCampaign).onFalse(logRow))
  .add(finishCampaign)
  .to(logRow)
  .add(logRow)
  .to(writeLog)
  .to(result)
  .to(respond)
  .add(note)
  .group('Prüfen und entscheiden', [fingerprint, findCampaign, findGuides, findRules, findActions, decide, shouldWrite], { description: 'Fingerabdruck der Datei, Bestand in Airtable lesen, entscheiden: nur zeigen, ablehnen oder schreiben.' })
  .group('Protokoll und Antwort', [logRow, writeLog, result], { description: 'Eine Zeile im Fehler-Log (wer, wann, welche Datei, was geschrieben wurde), dann die Antwort.' });
