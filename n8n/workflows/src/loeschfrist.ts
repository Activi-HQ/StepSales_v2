import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Löschfrist Leads“ (#154, Entwurf für Denis): Personendaten von Leads, die nicht gekauft haben,
// nach einer Frist aus Config leeren. Alle Werte stellt der Owner in Airtable `Config` ein, ohne Code.
// Sicher im Standard: `loeschung_aktiv` leer/false → nur zählen und ins Fehler-Log schreiben, nichts ändern.
// Leert nur Personendaten am Lead; die Firma bleibt. DNC-Leads behalten die Telefonnummer, damit die Sperre
// das Löschen überlebt. Anzeigentext und Kontakt in `Stellenanzeigen` regelt #153.
// #257: Mit dem Lead werden an seiner verknüpften Anzeige `TheirStack Datensatz` (Anhang) und
// `Hiring-Team (TheirStack)` geleert, zuerst die Anzeige, dann der Lead. Hängt ein weiterer Lead an der
// Anzeige, der nicht geleert wird, bleibt sie. Anzeigen ohne Lead erfasst diese Regel nicht (#153); der Lauf zählt sie.
// #257, Nachzug (Entscheidung des Owners vom 2026-12-10, 16:24 Uhr): Der Lauf liest den Inhalt der zwei Felder nicht.
// „Find ads“ fragt Airtable nur, welche Anzeigen gefüllt sind, und holt `id` und `Leads`.
// #288: Geleert werden auch `Prüfung Notiz` (freier Text der Prüfung, kann Personendaten enthalten) und `Prüfung Voice
// Control` (Adresse der Person, die im Dashboard entschieden hat). Ein Lead, der nur noch eines davon trägt, zählt deshalb als fällig. Entscheidung, Zeitpunkt und Gründe der Prüfung bleiben stehen.
// #257, Rest: „Find leads“ liest alle Leads ohne Zahlung, auch schon geleerte. Sonst hielte ein Lead, der in einem
// früheren Lauf geleert wurde, seine Anzeige für immer fest (er stand nicht mehr im Lauf und sah aus wie ein Kunde).
// Ein geleerter Lead wird nicht noch einmal gezählt oder beschrieben; er gibt nur seine Anzeige frei.
// #629: Nach einem Neuanlauf (Wiederansprache, #501) zählt die Frist ab `Neuanlauf am`. Das Feld muss in Airtable
// angelegt sein, bevor dieser Stand nach n8n kommt: ein unbekannter Feldname lässt „Find leads“ scheitern.
// #640, Punkt 9 (Entscheidung Denis, 2026-12-22, 18:41 Uhr): Mit derselben Frist werden in `Anrufe` Anrufer-Nummer und
// Zusammenfassung und in `Follow-ups` der Empfänger geleert. Datum, Dauer und Ergebnis bleiben. n8n liest den Inhalt nicht.
// Entscheidung Denis, 2026-12-26: Auch ein eingehender Anruf verlängert die Frist, ein künftiger Termin schützt den Lead.
// In n8n: uacEgAhxJw4RBGwt (inaktiv, angelegt 2026-12-08).

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_TERMINE = { __rl: true, mode: 'id', value: 'tbl4lisj3qqeg8fwV', cachedResultName: 'Termine' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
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
    notes: 'Alle Leads ohne Zahlung, auch schon geleerte (#257): „Plan deletion“ muss einen geleerten Lead von einem Kunden unterscheiden können, sonst bleibt die Anzeige, an der beide hängen, für immer stehen.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true,
      filterByFormula: "COUNTA({Zahlungen})=0",
      options: { fields: ['Status', 'DNC', 'Erstellt am', 'Letzter Versuch', 'Neuanlauf am', 'Reserviert bis', 'Ansprechpartner', 'Rolle', 'E-Mail', 'Telefon', 'Notizen Team', 'Rechnungsempfänger', 'Rechnung Straße', 'Rechnung PLZ', 'Rechnung Ort', 'Prüfung Notiz', 'Prüfung Voice Control', 'Testdaten'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Status: 'closed_lost', 'Erstellt am': '2020-01-01T00:00:00.000Z' } }]
});

const findAds = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find ads',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Fragt Airtable, welche Anzeigen von TheirStack (Quell-ID beginnt mit ts-) Datensatz oder Hiring-Team gefüllt haben, und holt nur id und Leads. Der Inhalt der zwei Felder kommt nicht nach n8n (#257). Kann Airtable die Prüfung für eine Anzeige nicht auswerten, gilt sie als gefüllt.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true,
      filterByFormula: "AND(LEFT({Quell-ID}, 3) = 'ts-', IF(ISERROR(OR({TheirStack Datensatz}, {Hiring-Team (TheirStack)} != '', LEN({TheirStack Datensatz} & {Hiring-Team (TheirStack)}) > 0)), TRUE(), OR({TheirStack Datensatz}, {Hiring-Team (TheirStack)} != '', LEN({TheirStack Datensatz} & {Hiring-Team (TheirStack)}) > 0)))",
      options: { fields: ['Leads'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTAD00000001', Leads: ['recTESTLEAD000001'] } }]
});

const findCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find calls',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true,
      filterByFormula: "OR({Anrufer-Nummer} != '', {Zusammenfassung} != '')",
      options: { fields: ['Lead', 'Start'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTCALL000001', Lead: ['recTESTLEAD000001'], Start: '2020-01-01T09:00:00.000Z' } }]
});

const findFollowups = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find follow-ups',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FU, returnAll: true,
      filterByFormula: "{Empfänger} != ''",
      options: { fields: ['Lead', 'Gesendet am'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTFU00000001', Lead: ['recTESTLEAD000001'], 'Gesendet am': '2020-01-01T09:00:00.000Z' } }]
});

const findAppointments = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find appointments',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Künftige Termine: Ihr Lead wird nicht geleert, auch wenn seine Frist abgelaufen ist.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_TERMINE, returnAll: true,
      filterByFormula: "AND({Status}='scheduled', IS_AFTER({Start}, NOW()))",
      options: { fields: ['Lead'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTTERMIN0001', Lead: ['recTESTLEAD000002'] } }]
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
// #257: Anzeigen, die Daten von TheirStack tragen (Datensatz als Anhang, Hiring-Team), und die Leads daran.
// Welche das sind, entscheidet der Filter von „Find ads“ in Airtable. Hier kommen nur id und Leads an;
// der Inhalt der zwei Felder wird nicht gelesen. Ein leeres Item (nichts gefunden) hat keine id.
const arr = (v) => (Array.isArray(v) ? v : (v == null || v === '' ? [] : [v]));
const adsWithData = $('Find ads').all().map((i) => flat(i.json)).filter((a) => a.id);
const leadsWithAdData = new Set();
for (const a of adsWithData) for (const l of arr(a['Leads'])) leadsWithAdData.add(l);
const due = [];
// Schon geleerte Leads, deren Anzeige noch TheirStack-Daten trägt (#257): DNC-Leads, die nur noch die Nummer
// tragen, und Leads ganz ohne Personendaten (in einem früheren Lauf geleert).
const clearedWithAd = [];
// #640: Leads mit abgelaufener Frist, auch schon geleerte. Kunden und reservierte Leads stehen nie darin.
const expired = new Set();
let skipped = 0;
// Entscheidung Denis, 2026-12-26: Ein Anruf des Leads zählt als Kontakt, auch ein eingehender (der ändert „Letzter Versuch“
// nicht). Ein Lead mit künftigem Termin wird übersprungen.
const lastCall = {};
for (const c of $('Find calls').all().map((i) => flat(i.json))) {
  const at = iso(c['Start']);
  if (at) for (const l of arr(c['Lead'])) if (!lastCall[l] || at > lastCall[l]) lastCall[l] = at;
}
const booked = new Set($('Find appointments').all().flatMap((i) => arr(flat(i.json)['Lead'])));
for (const r of $('Find leads').all().map((i) => flat(i.json))) {
  if (!r.id || KEEP.includes(r['Status'])) { skipped++; continue; }
  const held = iso(r['Reserviert bis']);
  if ((held && held > now) || booked.has(r.id)) { skipped++; continue; }
  const created = iso(r['Erstellt am']);
  const last = iso(r['Letzter Versuch']);
  const base = from === 'import' ? created : [created, last, lastCall[r.id]].filter(Boolean).reduce((a, b) => (b > a ? b : a), null);
  // #629: eine neue Anzeige hat den Lead neu gestartet (Wiederansprache, #501), die Frist beginnt neu
  const restarted = iso(r['Neuanlauf am']);
  const start = restarted && (!base || restarted > base) ? restarted : base;
  if (!start || start > cutoff) continue;
  expired.add(r.id);
  const dnc = r['DNC'] === true || r['Status'] === 'dnc';
  const rest = ['Ansprechpartner', 'Rolle', 'E-Mail', 'Notizen Team', 'Rechnungsempfänger', 'Rechnung Straße', 'Rechnung PLZ', 'Rechnung Ort', 'Prüfung Notiz', 'Prüfung Voice Control'].some((k) => String(r[k] || '').trim() !== '');
  const fields = { id: r.id, 'Ansprechpartner': '', 'Rolle': '', 'E-Mail': '', 'Notizen Team': '', 'Rechnungsempfänger': '', 'Prüfung Notiz': '', 'Prüfung Voice Control': '', 'Rechnung Straße': '', 'Rechnung PLZ': '', 'Rechnung Ort': '', 'Wählbar': false };
  // DNC: Nummer bleibt, sonst würde die Firma beim nächsten Import wieder angerufen.
  if (!dnc) fields['Telefon'] = '';
  const entry = { fields: fields, test: r['Testdaten'] === true };
  // Schon geleert (bei DNC bleibt nur die Nummer, sonst gar nichts): nicht jede Nacht erneut zählen.
  // Ausnahme: Seine Anzeige trägt noch TheirStack-Daten und kann geleert werden (unten entschieden).
  const phone = String(r['Telefon'] || '').trim() !== '';
  if (!rest && (dnc || !phone)) { if (leadsWithAdData.has(r.id)) clearedWithAd.push(entry); continue; }
  due.push(entry);
}
// Eine Anzeige kann geleert werden, wenn jeder Lead daran in diesem Lauf geleert wird oder schon geleert
// ist und seine Frist abgelaufen ist. Ein schon geleerter Lead gibt seine Anzeige frei, steht aber
// nicht in der Zählung und wird nicht noch einmal beschrieben: An ihm ist nichts mehr zu leeren.
const sure = new Set(due.map((d) => d.fields.id));
const maybe = new Set(clearedWithAd.map((d) => d.fields.id));
const pulled = new Set();
for (const a of adsWithData) {
  const leads = arr(a['Leads']);
  if (leads.length && leads.every((l) => sure.has(l) || maybe.has(l))) leads.forEach((l) => { if (maybe.has(l)) pulled.add(l); });
}
const dueIds = new Set(due.map((d) => d.fields.id).concat([...pulled]));
const adUpdates = [];
let adsHeld = 0;
let adsWaiting = 0;
let adsNoLead = 0;
for (const a of adsWithData) {
  const leads = arr(a['Leads']);
  // Ohne Lead greift diese Regel nicht (Fristen je Anzeige: #153). Gezählt, damit es sichtbar bleibt.
  if (!leads.length) { adsNoLead++; continue; }
  if (leads.every((l) => dueIds.has(l))) { adUpdates.push({ id: a.id, 'TheirStack Datensatz': [], 'Hiring-Team (TheirStack)': '' }); continue; }
  // Ein Lead daran wird geleert, ein anderer nicht (Kunde, reserviert, Frist läuft noch): Anzeige bleibt.
  if (leads.some((l) => dueIds.has(l))) { adsHeld++; continue; }
  // Kein Lead daran ist fällig (Frist läuft noch, Kunde mit Zahlung): bleibt, wird gezählt.
  adsWaiting++;
}
// #640: Ein Anruf oder Follow-up wird geleert, wenn es selbst älter als die Frist ist und die Frist jedes Leads daran
// abgelaufen ist. Ein Anruf ohne Lead zählt ab dem Anruf (Entscheidung Denis); ein Follow-up ohne Lead bleibt stehen.
// Das eigene Alter zählt mit, weil die Frist ab Import neuere Anrufe nicht berücksichtigt.
const clearable = (name, dateField) => $(name).all().map((i) => Object.assign({ createdTime: i.json.createdTime }, flat(i.json))).filter((r) => {
  const at = iso(r[dateField]) || iso(r.createdTime);
  return r.id && at && at <= cutoff && arr(r['Lead']).every((l) => expired.has(l));
});
const callUpdates = clearable('Find calls', 'Start').map((r) => ({ id: r.id, 'Anrufer-Nummer': '', 'Zusammenfassung': '' }));
const followupUpdates = clearable('Find follow-ups', 'Gesendet am').filter((r) => arr(r['Lead']).length > 0).map((r) => ({ id: r.id, 'Empfänger': '' }));
const label = months + ' Monate ab ' + (from === 'import' ? 'Import' : 'letztem Kontakt');
return [{ json: {
  active: active,
  months: months,
  from: from,
  count: due.length,
  skipped: skipped,
  updates: due.map((d) => d.fields),
  ad_count: adUpdates.length,
  ads_held: adsHeld,
  ads_waiting: adsWaiting,
  ads_without_lead: adsNoLead,
  ad_updates: adUpdates,
  call_updates: callUpdates,
  followup_updates: followupUpdates,
  log: {
    'Kurztext': 'Löschfrist Leads · ' + now.setZone('Europe/Berlin').toISODate(),
    'Zeit': now.toUTC().toISO(),
    'Stufe': 'info',
    'Quelle': 'n8n',
    'Workflow': 'StepSales – Löschfrist Leads',
    'Meldung': (active ? 'Personendaten geleert: ' : 'Probelauf (loeschung_aktiv nicht true), fällig wären: ') + due.length + ' Leads (' + due.filter((d) => d.test).length + ' Test). Frist ' + label + '. Übersprungen (Kunde/reserviert/Termin): ' + skipped + '. Anzeigen mit TheirStack-Daten: ' + adUpdates.length + (active ? ' zu leeren' : ' fällig') + ', zurückgehalten (weiterer Lead): ' + adsHeld + ', wartend (kein Lead daran fällig): ' + adsWaiting + ', ohne Lead: ' + adsNoLead + ' (nicht von dieser Regel erfasst, #153). Anrufe: ' + callUpdates.length + (active ? ' zu leeren' : ' fällig') + ', Follow-ups: ' + followupUpdates.length + (active ? ' zu leeren' : ' fällig') + '.',
    'Testdaten': false,
  },
} }];`
    }
  },
  output: [{ json: { active: false, months: 60, from: 'letzter_kontakt', count: 0, skipped: 0, updates: [], ad_count: 0, ads_held: 0, ads_waiting: 0, ads_without_lead: 0, ad_updates: [], call_updates: [], followup_updates: [], log: { Kurztext: 'Löschfrist Leads · 2026-12-08', Stufe: 'info' } } }]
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
  config: { name: 'Deletion active?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Plan deletion').first().json.active && ($('Plan deletion').first().json.count > 0 || $('Plan deletion').first().json.ad_count > 0 || $('Plan deletion').first().json.call_updates.length > 0 || $('Plan deletion').first().json.followup_updates.length > 0) }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const splitAds = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split ad updates',
    alwaysOutputData: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `return ($('Plan deletion').first().json.ad_updates || []).map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTAD00000001', 'TheirStack Datensatz': [], 'Hiring-Team (TheirStack)': '' } }]
});

const hasAds = ifElse({
  version: 2.2,
  config: { name: 'Ad data to clear?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const updateAds = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Clear ad data',
    notes: 'Leert an der Anzeige nur TheirStack Datensatz und Hiring-Team (#257). Ein Fehler hier stoppt den Lauf vor den Leads; sie bleiben fällig.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTAD00000001' } }]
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

const splitCalls = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split call updates',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return $('Plan deletion').first().json.call_updates.map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTCALL000001', 'Anrufer-Nummer': '', Zusammenfassung: '' } }]
});

const updateCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Clear call data',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTCALL000001' } }]
});

const splitFollowups = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split follow-up updates',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return $('Plan deletion').first().json.followup_updates.map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTFU00000001', 'Empfänger': '' } }]
});

const updateFollowups = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Clear follow-up recipient',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FU, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTFU00000001' } }]
});

const note = sticky('## Löschfrist Leads (#154)\nNachts: Leads ohne Zahlung und ohne Abschluss, deren Frist abgelaufen ist → Personendaten leeren (nach einem Neuanlauf zählt die Frist ab Neuanlauf am, #629; auch ein eingehender Anruf verlängert sie; ein künftiger Termin schützt den Lead) (Firma bleibt, DNC behält Telefon). Vorher an der verknüpften Anzeige TheirStack-Datensatz und Hiring-Team leeren (#257); Anzeigen ohne Lead bleiben (#153) und werden gezählt. Mit derselben Frist: Anrufer-Nummer und Zusammenfassung in Anrufe, Empfänger in Follow-ups (#640).\nConfig: loeschfrist_nicht_kunde_monate (Standard 60), loeschfrist_nicht_kunde_ab (letzter_kontakt | import), loeschung_aktiv (nur „true“ ändert Daten).\nJeder Lauf schreibt eine Zeile ins Fehler-Log (Stufe info).', [nightly, loadConfig, findLeads, findAds, findCalls, findFollowups, findAppointments, plan], { color: 4 });

export default workflow('stepsales-loeschfrist', 'StepSales – Löschfrist Leads')
  .add(nightly)
  .to(loadConfig)
  .to(findLeads)
  .to(findAds)
  .to(findCalls)
  .to(findFollowups)
  .to(findAppointments)
  .to(plan)
  .to(logRun)
  .to(isActive.onTrue(splitAds))
  .add(splitAds)
  .to(hasAds.onTrue(updateAds).onFalse(split))
  .add(updateAds)
  .to(split)
  .add(split)
  .to(updateLeads)
  .add(splitAds)
  .to(splitCalls)
  .to(updateCalls)
  .add(splitAds)
  .to(splitFollowups)
  .to(updateFollowups)
  .add(note)
  .group('Löschfrist', [loadConfig, findLeads, findAds, findCalls, findFollowups, findAppointments, plan, logRun, isActive, splitAds, hasAds, updateAds, split, updateLeads, splitCalls, updateCalls, splitFollowups, updateFollowups], { description: 'Fällige Leads, Anzeigen, Anrufe und Follow-ups planen, loggen; nur bei loeschung_aktiv=true leeren, erst Anzeige, dann Lead.' });
