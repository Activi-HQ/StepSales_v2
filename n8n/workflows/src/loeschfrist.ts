import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Löschfrist Leads“ (#154, Entwurf für Denis): Personendaten von Leads, die nicht gekauft haben,
// nach einer Frist aus Config leeren. Alle Werte stellt der Owner in Airtable `Config` ein, ohne Code.
// Sicher im Standard: `loeschung_aktiv` leer/false → nur zählen und ins Fehler-Log schreiben, nichts ändern.
// Leert nur Personendaten am Lead; die Firma bleibt. DNC-Leads behalten die Telefonnummer, damit die Sperre
// das Löschen überlebt. Anzeigentext und Kontakt in `Stellenanzeigen` regelt #153.
// In n8n: uacEgAhxJw4RBGwt (inaktiv, angelegt 2026-12-08).

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const nightly = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Nightly 03:15', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '15 3 * * *' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'loeschfrist_nicht_kunde_monate', 'Wert': '60' } }]
});

const findLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find leads',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true,
      filterByFormula: "AND(COUNTA({Zahlungen})=0, OR({Ansprechpartner}!='', {Rolle}!='', {E-Mail}!='', {Telefon}!='', {Notizen Team}!='', {Rechnungsempfänger}!=''))",
      options: { fields: ['Status', 'DNC', 'Erstellt am', 'Letzter Versuch', 'Reserviert bis', 'Ansprechpartner', 'Rolle', 'E-Mail', 'Telefon', 'Notizen Team', 'Rechnungsempfänger', 'Testdaten'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Status: 'closed_lost', 'Erstellt am': '2020-01-01T00:00:00.000Z' } }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Plan deletion',
    notes: 'Frist, Startpunkt und Schalter aus Config. Fehlt ein Wert oder ist er ungültig, gilt der sichere Standard (5 Jahre, nur zählen).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const cfg = {};
for (const r of $('Load config').all().map((i) => flat(i.json))) cfg[String(r['Schlüssel'] || '')] = String(r['Wert'] == null ? '' : r['Wert']).trim();
// Platzhalter 60 Monate = 5 Jahre (wie #153): bis Denis entscheidet, wird praktisch nichts fällig.
const rawMonths = Number(cfg['loeschfrist_nicht_kunde_monate']);
const months = Number.isInteger(rawMonths) && rawMonths >= 1 && rawMonths <= 120 ? rawMonths : 60;
const from = cfg['loeschfrist_nicht_kunde_ab'] === 'import' ? 'import' : 'letzter_kontakt';
const active = cfg['loeschung_aktiv'] === 'true';
// Kunden und laufende Abschlüsse nie anfassen (Aufbewahrung nach HGB/AO gilt dort, nicht diese Frist).
const KEEP = ['verbally_closed', 'payment_pending', 'paid', 'onboarding_pending', 'fulfilled'];
const now = DateTime.now();
const cutoff = now.minus({ months: months });
const iso = (v) => { const d = v ? DateTime.fromISO(String(v)) : null; return d && d.isValid ? d : null; };
const due = [];
let skipped = 0;
for (const r of $('Find leads').all().map((i) => flat(i.json))) {
  if (!r.id || KEEP.includes(r['Status'])) { skipped++; continue; }
  const held = iso(r['Reserviert bis']);
  if (held && held > now) { skipped++; continue; }
  const created = iso(r['Erstellt am']);
  const last = iso(r['Letzter Versuch']);
  const start = from === 'import' ? created : (last && created ? (last > created ? last : created) : (last || created));
  if (!start || start > cutoff) continue;
  const dnc = r['DNC'] === true || r['Status'] === 'dnc';
  // DNC ohne weitere Personendaten ist schon geleert: nicht jede Nacht erneut zählen.
  const rest = ['Ansprechpartner', 'Rolle', 'E-Mail', 'Notizen Team', 'Rechnungsempfänger'].some((k) => String(r[k] || '').trim() !== '');
  if (dnc && !rest) continue;
  const fields = { id: r.id, 'Ansprechpartner': '', 'Rolle': '', 'E-Mail': '', 'Notizen Team': '', 'Rechnungsempfänger': '', 'Rechnung Straße': '', 'Rechnung PLZ': '', 'Rechnung Ort': '', 'Wählbar': false };
  // DNC: Nummer bleibt, sonst würde die Firma beim nächsten Import wieder angerufen.
  if (!dnc) fields['Telefon'] = '';
  due.push({ fields: fields, test: r['Testdaten'] === true });
}
const label = months + ' Monate ab ' + (from === 'import' ? 'Import' : 'letztem Kontakt');
return [{ json: {
  active: active,
  months: months,
  from: from,
  count: due.length,
  skipped: skipped,
  updates: due.map((d) => d.fields),
  log: {
    'Kurztext': 'Löschfrist Leads · ' + now.setZone('Europe/Berlin').toISODate(),
    'Zeit': now.toUTC().toISO(),
    'Stufe': 'info',
    'Quelle': 'n8n',
    'Workflow': 'StepSales – Löschfrist Leads',
    'Meldung': (active ? 'Personendaten geleert: ' : 'Probelauf (loeschung_aktiv nicht true), fällig wären: ') + due.length + ' Leads (' + due.filter((d) => d.test).length + ' Test). Frist ' + label + '. Übersprungen (Kunde/reserviert): ' + skipped + '.',
    'Testdaten': false,
  },
} }];`
    }
  },
  output: [{ json: { active: false, months: 60, from: 'letzter_kontakt', count: 0, skipped: 0, updates: [], log: { Kurztext: 'Löschfrist Leads · 2026-12-08', Stufe: 'info' } } }]
});

const logRun = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Log run',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG,
      columns: { mappingMode: 'defineBelow', value: {
        'Kurztext': expr("{{ $('Plan deletion').first().json.log.Kurztext }}"),
        'Zeit': expr("{{ $('Plan deletion').first().json.log.Zeit }}"),
        'Stufe': 'info',
        'Quelle': 'n8n',
        'Workflow': 'StepSales – Löschfrist Leads',
        'Meldung': expr("{{ $('Plan deletion').first().json.log.Meldung }}")
      }, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] },
      options: { typecast: true }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const isActive = ifElse({
  version: 2.2,
  config: { name: 'Deletion active?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Plan deletion').first().json.active && $('Plan deletion').first().json.count > 0 }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const split = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split updates',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return ($('Plan deletion').first().json.updates || []).map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTLEAD000001', Ansprechpartner: '' } }]
});

const updateLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Clear personal data',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const note = sticky('## Löschfrist Leads (#154)\nNachts: Leads ohne Zahlung und ohne Abschluss, deren Frist abgelaufen ist → Personendaten leeren (Firma bleibt, DNC behält Telefon).\nConfig: loeschfrist_nicht_kunde_monate (Standard 60), loeschfrist_nicht_kunde_ab (letzter_kontakt | import), loeschung_aktiv (nur „true“ ändert Daten).\nJeder Lauf schreibt eine Zeile ins Fehler-Log (Stufe info).', [nightly, loadConfig, findLeads, plan], { color: 4 });

export default workflow('stepsales-loeschfrist', 'StepSales – Löschfrist Leads')
  .add(nightly)
  .to(loadConfig.to(findLeads.to(plan.to(logRun.to(isActive.onTrue(split.to(updateLeads)))))))
  .add(note);
