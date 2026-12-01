// Export (read-only) of n8n workflow "StepSales – Lead-Stichprobe (Apify)" (hDAtJV0zSiA3ru1p),
// version 001c4ae3, 2026-11-30. Inactive, manual only. Content = live state in n8n, unchanged.
// Known drift (see n8n/workflows/README.md): still meinestadt.de + kimeta.de and the Apify
// community node, while ADR-0014/0015 approve stellenanzeigen.de, StepStone, Indeed via HTTP Request.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const APIFY = { apifyApi: newCredential('StepSales Apify') };
const SAMPLE_TABLE = { __rl: true, mode: 'id', value: 'wRIkZrZTEPOyx6gx', cachedResultName: 'StepSales Lead-Stichprobe' };

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Stichprobe starten', parameters: {} },
  output: [{ json: {} }]
});

const params = node({
  type: 'n8n-nodes-base.set',
  version: 3.4,
  config: {
    name: 'Stichproben-Parameter',
    parameters: {
      mode: 'manual',
      includeOtherFields: false,
      assignments: { assignments: [
        { id: 'p1', name: 'suchbegriffe', type: 'array', value: '={{ ["Buchhalter", "Sachbearbeiter", "Kaufmännischer Angestellter", "Personalsachbearbeiter", "Vertriebsinnendienst"] }}' },
        { id: 'p2', name: 'max_pro_begriff', type: 'number', value: 20 },
        { id: 'p3', name: 'max_usd_pro_quelle', type: 'number', value: 1 }
      ] }
    }
  },
  output: [{ json: { suchbegriffe: ['Buchhalter'], max_pro_begriff: 20, max_usd_pro_quelle: 1 } }]
});

const meinestadt = node({
  type: '@apify/n8n-nodes-apify.apify',
  version: 2,
  config: {
    name: 'meinestadt.de abrufen',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'Actors', operation: 'Run actor and get dataset', actorSource: 'store',
      actorId: { __rl: true, mode: 'id', value: 'DPfX4LQ8Q7wylXFMw', cachedResultName: 'santamaria-automations/meinestadt-de-scraper' },
      actorInputMode: 'json',
      customBody: expr('{{ JSON.stringify({ searchQueries: $json.suchbegriffe, city: "", maxResultsPerQuery: $json.max_pro_begriff, maxResults: $json.max_pro_begriff * $json.suchbegriffe.length, includeDetails: true, sortBy: "newest", postedWithinDays: 30 }) }}'),
      maxTotalChargeUsd: expr('{{ $json.max_usd_pro_quelle }}'),
      timeout: 1800, memory: 1024, authentication: 'apifyApi'
    },
    credentials: APIFY
  },
  output: [{ json: { id: 'TEST-1', title: 'Buchhalter (m/w/d)', company: 'TEST Muster GmbH' } }]
});

const kimeta = node({
  type: '@apify/n8n-nodes-apify.apify',
  version: 2,
  config: {
    name: 'kimeta.de abrufen',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'Actors', operation: 'Run actor and get dataset', actorSource: 'store',
      actorId: { __rl: true, mode: 'id', value: 'aFj6kpHmb2sSUb7AF', cachedResultName: 'oodoow/kimeta-de' },
      actorInputMode: 'json',
      customBody: expr('{{ JSON.stringify({ startUrls: $json.suchbegriffe.map(q => ({ url: "https://www.kimeta.de/search?q=" + encodeURIComponent(q) })) }) }}'),
      maxTotalChargeUsd: expr('{{ $json.max_usd_pro_quelle }}'),
      timeout: 1800, memory: 1024, authentication: 'apifyApi'
    },
    credentials: APIFY
  },
  output: [{ json: { id: 'TEST-2', title: 'Sachbearbeiter (m/w/d)', company: 'TEST Beispiel KG' } }]
});

const joinSources = node({
  type: 'n8n-nodes-base.merge',
  version: 3.2,
  config: { name: 'Quellen zusammenführen', parameters: { mode: 'append' } },
  output: [{ json: {} }]
});

const normalize = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Normalisieren & markieren',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode: `const pick = (o, keys) => { for (const k of keys) { const v = o[k]; if (v !== undefined && v !== null && String(v).trim() !== '') return String(v).trim(); } return ''; };
const PHONE = /(?:\\+49|0049|\\b0)[\\s\\-\\/()]*[1-9](?:[\\s\\-\\/()]*\\d){5,13}/g;
const CONTACT = /(?:Ansprechpartner(?:in)?|Kontaktperson|Ihr(?:e)?\\s+Kontakt)\\s*[:\\-]?\\s*((?:Frau|Herr)\\s+(?:Dr\\.\\s*)?[A-ZÄÖÜ][a-zäöüß\\-]+(?:\\s+[A-ZÄÖÜ][a-zäöüß\\-]+){0,2})/;
const EXCL = /(rechtsanw|anwaltskanzlei|notar)/i;
const normPhone = (p) => { let d = String(p).replace(/[^\\d+]/g, ''); if (d.startsWith('0049')) d = '+49' + d.slice(4); else if (d.startsWith('00')) d = '+' + d.slice(2); else if (d.startsWith('0')) d = '+49' + d.slice(1); return /^\\+49[1-9]\\d{5,13}$/.test(d) ? d : ''; };
const textOf = (o) => Object.keys(o).filter((k) => /desc|requirement|contact_raw|kontakt|text|benefit/i.test(k)).map((k) => typeof o[k] === 'string' ? o[k] : JSON.stringify(o[k] || '')).join('\\n');
const now = DateTime.now().setZone('Europe/Berlin').toISO();
const rows = [];
const seen = new Set();
const take = (nodeName, quelle) => {
  let items = [];
  try { items = $(nodeName).all(); } catch (e) { items = []; }
  items.forEach((it) => {
    const o = it.json || {};
    if (o.error || Object.keys(o).length === 0) return;
    const id = pick(o, ['id', 'Id', 'ID']);
    const url = pick(o, ['source_url', 'url', 'Url', 'URL', 'FriendlyUrl']);
    const key = quelle + ':' + (id || url);
    if (!(id || url) || seen.has(key)) return;
    seen.add(key);
    const titel = pick(o, ['title', 'Title', 'jobTitle']);
    const firma = pick(o, ['company', 'Company', 'Employer', 'employer', 'CompanyName', 'companyName']);
    const direct = normPhone(pick(o, ['contact_phone', 'phone', 'Phone', 'telefon']));
    const txt = textOf(o);
    const found = (txt.match(PHONE) || []).map(normPhone).filter(Boolean);
    const phones = [...new Set([direct].concat(found).filter(Boolean))];
    const cname = [pick(o, ['contact_salutation']), pick(o, ['contact_firstname']), pick(o, ['contact_lastname'])].filter(Boolean).join(' ');
    const cm = txt.match(CONTACT);
    const ansprech = pick(o, ['contact_lastname']) ? cname : (cm ? cm[1].trim() : '');
    const excl = EXCL.test(firma + ' ' + titel) ? 'Rechtsanwalt/Notar' : '';
    rows.push({ json: {
      anzeigen_key: key,
      quelle: quelle,
      suchbegriff: pick(o, ['search_query', 'searchQuery', 'Subject']),
      titel: titel,
      firma: firma,
      ort: pick(o, ['location', 'Location']),
      plz: pick(o, ['ZipCode', 'zip', 'postalCode']),
      anzeigen_datum: pick(o, ['posted_at', 'Postdate', 'datePosted', 'date']),
      url: url,
      firmen_website: pick(o, ['company_url', 'companyUrl']),
      bewerbungs_email: pick(o, ['contact_email', 'apply_email', 'Et_apply_email', 'applyEmail']),
      telefon_gefunden: phones.join(', '),
      ansprechpartner_gefunden: ansprech + (pick(o, ['contact_position']) ? ' (' + pick(o, ['contact_position']) + ')' : ''),
      hat_telefon: phones.length > 0,
      ausschluss_grund: excl,
      importiert_am: now,
    } });
  });
};
take('meinestadt.de abrufen', 'meinestadt');
take('kimeta.de abrufen', 'kimeta');
return rows;`
    }
  },
  output: [{ json: { anzeigen_key: 'meinestadt:TEST-1', hat_telefon: true } }]
});

const save = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'In Stichprobe speichern',
    parameters: {
      resource: 'row', operation: 'upsert', dataTableId: SAMPLE_TABLE, matchType: 'allConditions',
      filters: { conditions: [{ keyName: 'anzeigen_key', condition: 'eq', keyValue: expr('{{ $json.anzeigen_key }}') }] },
      columns: { mappingMode: 'autoMapInputData', value: {} }
    }
  },
  output: [{ json: {} }]
});

const note = sticky('## StepSales – Lead-Stichprobe (Apify)\nNur manuell. Schreibt NICHT in Airtable Leads, sondern in die Data Table "StepSales Lead-Stichprobe".\nSuchbegriffe und Kostenlimit in "Stichproben-Parameter" anpassen (max_usd_pro_quelle = Apify-Kostendeckel pro Actor-Lauf).\nkimeta hat kein Mengenlimit, nur den Kostendeckel.\nTelefon/Ansprechpartner werden per Regex aus dem Anzeigentext gesucht (nur meinestadt liefert Volltext).\nRechtsanwalt/Notar wird markiert (ausschluss_grund), nicht gelöscht.', [start, params], { color: 4 });

export default workflow('stepsales-lead-stichprobe', 'StepSales – Lead-Stichprobe (Apify)')
  .add(start)
  .to(params)
  .to(meinestadt.to(joinSources.input(0)))
  .add(params)
  .to(kimeta.to(joinSources.input(1)))
  .add(joinSources)
  .to(normalize)
  .to(save)
  .add(note);
