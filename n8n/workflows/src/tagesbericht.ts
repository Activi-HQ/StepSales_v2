import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Tagesbericht“ (#64, ADR-0019): Kennzahlen des Vortags aus Airtable per Telegram und E-Mail.
// Ergänzt die tägliche Prüfung (geplante Claude-Aufgabe, liest GitHub) um Zahlen, die nur in Airtable stehen.
// #224: Hinweis „Aktiv ohne Testlauf“ (aktiver Leitfaden ohne Testanruf mit Gespräch).
// #223: Kennzahlen und Hinweise je Kampagne (endet bald, Aktion läuft aus, ohne wählbare Leads, Leitfaden fehlt,
// Kampagne ungültig).
// #233: Kosten der Anrufe im Zeitraum (gerechnet aus Config-Preisen) und Monatsbudget je Anbieter mit Warnstufen
// (Config.budget_*, budget_warnstufen_prozent); ohne Preis oder Budget in Config keine Zeile.
// Schreibt nur neue Hinweise je Kampagne ins Fehler-Log (Upsert über „Kurztext“); alles andere wird nur gelesen.
// In n8n: V3McugqZJLzPvk3I (Einstellung Zeitzone Europe/Berlin). Stand der Übernahme: n8n/workflows/README.md.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_ZAHLUNGEN = { __rl: true, mode: 'id', value: 'tbltUaSlEoArrQpgW', cachedResultName: 'Zahlungen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const T_KANAELE = { __rl: true, mode: 'id', value: 'tblRCiOn7gjjChedo', cachedResultName: 'Kanäle' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEITFAEDEN = { __rl: true, mode: 'id', value: 'tbl7dLbcDiAVM7ync', cachedResultName: 'Leitfäden' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const T_RUNS = { __rl: true, mode: 'id', value: 'tbl0K4k27sAczQhtM', cachedResultName: 'Quell-Läufe' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
// Wie in alert.ts: ein Eintrag je „Kurztext“, ein zweiter Lauf legt keinen zweiten an.
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const daily = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Weekdays 07:30', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '30 7 * * 1-5' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const reportWindow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Report window',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Vortag; montags Freitag bis Sonntag (Europe/Berlin). Grenzen als UTC für die Airtable-Formeln.
const tz = 'Europe/Berlin';
const today = DateTime.now().setZone(tz).startOf('day');
const days = today.weekday === 1 ? 3 : 1;
const from = today.minus({ days: days });
const label = days === 1 ? from.toFormat('dd.MM.yyyy') : from.toFormat('dd.MM.') + '–' + today.minus({ days: 1 }).toFormat('dd.MM.yyyy');
return [{ json: { from: from.toUTC().toISO(), to: today.toUTC().toISO(), label: label } }];`
    }
  },
  output: [{ json: { from: '2026-12-01T23:00:00.000Z', to: '2026-12-02T23:00:00.000Z', label: '02.12.2026' } }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'telegram_chat_id', 'Wert': '-100' } }]
});

const findCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find calls', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Start}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Typ', 'Ergebnis', 'Dauer Sek', 'Agent', 'Testdaten', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

// #611: eigene Abfrage, damit ein fehlendes Feld in Airtable nur diesen Abschnitt kostet, nicht den Bericht.
const findOpenQuestions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find open questions', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Start}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Testdaten', 'Offene Fragen'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findOffers = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find offers', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Gesendet am}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Gesendet am}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Endpreis', 'Testdaten', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findPayments = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find payments', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: expr("AND({Status}='paid', IS_AFTER({Bezahlt am}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Bezahlt am}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Betrag erhalten', 'Testdaten', 'Angebot'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findErrors = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find errors', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, returnAll: true, filterByFormula: expr("OR(AND(IS_AFTER({Zeit}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Zeit}, DATETIME_PARSE('{{ $('Report window').first().json.to }}'))), AND(NOT({Erledigt}), OR({Stufe}='error', {Stufe}='critical')), {Workflow}='StepSales – Tagesbericht')"), options: { fields: ['Zeit', 'Stufe', 'Erledigt', 'Testdaten', 'Kurztext'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const paidOfferFilter = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Paid offer filter',
    notes: '#223: Zahlungen haben kein Feld für die Kampagne. Die Kampagne kommt vom Angebot der Zahlung (wie im Dashboard). Hier entsteht die Formel für genau diese Angebote; ohne Zahlung sucht sie nach „none“.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
let ids = [];
try {
  ids = $('Find payments').all().map((i) => flat(i.json)).filter((r) => r.id)
    .map((p) => String([].concat(p['Angebot'] || [])[0] || ''))
    .filter((id) => /^rec[A-Za-z0-9]{14}$/.test(id));
} catch (e) { ids = []; }
// Höchstens 100 Angebote je Abfrage (Länge der Formel). Zahlungen zu weiteren Angeboten zählen in der Summe
// oben; „Build report“ nennt ihre Zahl, statt sie bei den Kampagnen still wegzulassen.
const uniq = Array.from(new Set(ids)).slice(0, 100);
const formula = uniq.length ? 'OR(' + uniq.map((id) => "RECORD_ID()='" + id + "'").join(', ') + ')' : "RECORD_ID()='none'";
return [{ json: { formula: formula, offers: uniq.length } }];`
    }
  },
  output: [{ json: { formula: "RECORD_ID()='none'", offers: 0 } }]
});

// #313: eigene Abfrage, damit fehlende Felder in Airtable nur die Qualitätszeilen kosten, nicht den Bericht.
const findQuality = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find call quality', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Start}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Typ', 'Agent', 'Testdaten', 'Kampagne', 'Antwortzeit Median ms', 'Antwortzeit Max ms', 'Antwortzeit Messwerte', 'Antworten Agentin', 'Überlappungen', 'Tool-Fehler', 'Tool-Ausfälle'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findPaidOffers = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find paid offers', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#223: nur die Angebote der Zahlungen im Zeitraum, nur das Feld Kampagne.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: true, filterByFormula: expr("{{ $('Paid offer filter').first().json.formula }}"), options: { fields: ['Kampagne'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findCampaigns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find campaigns', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#223: alle Kampagnen, feste Feldliste (Ziel und Produkt nur für die Gültigkeitsprüfung des Dispatchers, dazu mit den zwei Inbound-Feldern für die Textversion, #224). Ob eine Kampagne heute läuft, rechnet „Build report“ wie der Dispatcher in Config.timezone. Ein Lesefehler bricht den Bericht nicht ab.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: true, options: { fields: ['Kampagne', 'Kampagnen-ID', 'Status', 'Ziel', 'Produkt', 'Start', 'Ende', 'Priorität', 'Rechtsgrundlage', 'Testdaten', 'Inbound-Bezug', 'Inbound-Hinweise', 'Rufnummer', 'SIP-Trunk'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_KAMPAGNE_1', Status: 'Aktiv', Produkt: 'TEST Produkt', Start: '2026-12-01', Ende: '2026-12-31', Rechtsgrundlage: 'uwg7_b2b_presumed_consent_job_ad' } }]
});

const findGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find guides', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#223: Leitfäden wie im Dispatcher (Status Aktiv oder Test, gleiche Felder), damit „Leitfaden fehlt“ dieselbe Prüfung nutzt.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')", options: { fields: ['Leitfaden', 'Kampagne', 'Einsatz', 'Ziel', 'Einstieg', 'Fragen', 'Positionierung', 'Einwände', 'Verboten', 'Rabatt-Modus', 'Version', 'Status'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITTEST00001', Leitfaden: 'TEST Leitfaden', Kampagne: ['recKAMPTEST00001'], Einsatz: 'standard', Version: '2026-12-10.1', Status: 'Aktiv' } }]
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find actions', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#223: nur aktive Aktionen, für den Hinweis „Aktion läuft aus“. #224: Hinweistext, Ebene, Portal und Priorität für die Textversion; der Text steht nie im Bericht.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Aktion', 'Kampagne', 'Aktiv', 'Gültig von', 'Gültig bis', 'Info für die Agentin', 'Gilt für', 'Portal', 'Priorität'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', Aktion: 'TEST Aktion', Kampagne: ['recKAMPTEST00001'], Aktiv: true, 'Gültig bis': '2026-12-31' } }]
});

const findDialableLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find dialable leads', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#223: Leads, die der Dispatcher grundsätzlich wählen dürfte: seine Formel aus „Find eligible leads“ ohne die Teile, die vom Zeitpunkt abhängen (Versuche, Nächster Versuch, Reserviert bis). Geladen werden nur Kampagne, Testdaten, Versuche und Strategie, keine Personendaten. Den Testbetrieb (nur Test-Leads) kennt die Formel nicht; „Build report“ nennt ihn aus Config.test_mode, Config.anzeigenummer und „Find offerable channels“.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: "AND({Wählbar}, NOT({DNC}), {Telefon}!='', {Kampagne}!='', OR({Testdaten}, {Eligibility Status}='eligible'), NOT(OR({Status}='paid', {Status}='onboarding_pending', {Status}='fulfilled', {Status}='closed_lost', {Status}='no_fit', {Status}='dnc')))", options: { fields: ['Kampagne', 'Testdaten', 'Versuche', 'Strategie'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Kampagne: ['recKAMPTEST00001'], Testdaten: true, Versuche: 0 } }]
});

const findOfferable = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find offerable channels', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: 'Dritter Grund für den Testbetrieb, dieselbe Abfrage wie im Dispatcher („Gate“, #219): Testbetrieb, solange kein Kanal anbietbar ist (Aktiv, Einkauf netto > 0, Listenpreis SC > 0, Verkaufspreis netto >= Einkauf netto; #460). Höchstens ein Datensatz, nur das Feld Kanal; sein Inhalt steht nie im Bericht. Bei einem Lesefehler sagt der Bericht, dass die Kanäle nicht lesbar waren.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: false, limit: 1, filterByFormula: 'AND({Aktiv}, {Einkauf netto} > 0, {Listenpreis SC} > 0, {Verkaufspreis netto} >= {Einkauf netto})', options: { fields: ['Kanal'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findTestCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find test calls', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#224: Testanrufe mit Version, für die Hinweise „… ohne Testlauf“. Eingehende haben keine Kampagne am Anruf, nur Strategie. Nur Typ, Kampagne, Strategie, Prompt-Version und Ergebnis, keine Personendaten und kein Gesprächsinhalt. Ein Lesefehler bricht den Bericht nicht ab und erzeugt keinen Hinweis.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: "AND({Testdaten}, {Prompt-Version}!='')", options: { fields: ['Typ', 'Kampagne', 'Strategie', 'Prompt-Version', 'Ergebnis', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000002', Kampagne: ['recKAMPTEST00001'], Strategie: 'TEST_KAMPAGNE_1/standard', 'Prompt-Version': '2026-12-10.1+k1a2b3c4d', Typ: 'erstgespraech', Ergebnis: 'callback_agreed', Testdaten: true } }]
});

// ---- #233: Kosten und Monatsbudget. Monat des letzten Berichtstags (Europe/Berlin), bis zum Ende des Zeitraums. ----
// Untergrenze einschließlich (NOT(IS_BEFORE(...))): ein Datensatz genau um 00:00 Uhr am Monatsersten zählt mit.
const budgetWindow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Budget window',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const w = $('Report window').first().json;
const end = DateTime.fromISO(w.to).setZone('Europe/Berlin');
const start = end.minus({ days: 1 }).startOf('month');
return [{ json: { from: start.toUTC().toISO(), to: w.to, month: start.toFormat('yyyy-MM'), label: start.setLocale('de').toFormat('LLLL yyyy') } }];`
    }
  },
  output: [{ json: { from: '2026-11-30T23:00:00.000Z', to: '2026-12-02T23:00:00.000Z', month: '2026-12', label: 'Dezember 2026' } }]
});

const findMonthCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find month calls', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#233: alle Anrufe des Monats bis zum Ende des Zeitraums, nur Start und Dauer (auch Testdaten: Kosten entstehen auch im Test). Ein Lesefehler bricht den Bericht nicht ab.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("AND(NOT(IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Budget window').first().json.from }}'))), IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Budget window').first().json.to }}')))"), options: { fields: ['Start', 'Dauer Sek'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Start': '2026-12-01T09:00:00.000Z', 'Dauer Sek': 120 } }]
});

const findMonthRuns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find month runs', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#233: Quell-Läufe des Monats, nur Kostenfelder (Kosten USD = Apify, Credits verbraucht = TheirStack, gemessen).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, returnAll: true, filterByFormula: expr("AND(NOT(IS_BEFORE({Gestartet}, DATETIME_PARSE('{{ $('Budget window').first().json.from }}'))), IS_BEFORE({Gestartet}, DATETIME_PARSE('{{ $('Budget window').first().json.to }}')))"), options: { fields: ['Provider', 'Gestartet', 'Kosten USD', 'Credits verbraucht'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUN00000000001', 'Provider': 'theirstack', 'Credits verbraucht': 134 } }]
});

const findMonthPayments = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find month payments', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    notes: '#233: bezahlte Zahlungen des Monats für die Stripe-Gebühr (gerechnet aus Config.kosten_stripe_*).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: expr("AND({Status}='paid', NOT(IS_BEFORE({Bezahlt am}, DATETIME_PARSE('{{ $('Budget window').first().json.from }}'))), IS_BEFORE({Bezahlt am}, DATETIME_PARSE('{{ $('Budget window').first().json.to }}')))"), options: { fields: ['Betrag erhalten', 'Bezahlt am'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recPAY00000000001', 'Betrag erhalten': 990 } }]
});

const buildReport = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build report',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const w = $('Report window').first().json;
const cfg = {};
rows('Load config').forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const real = (r) => r['Testdaten'] !== true;
const test = (list) => list.length - list.filter(real).length;
const t = (n) => (n ? ' (+' + n + ' Test)' : '');
const eur = (v) => (Math.round(v * 100) / 100).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €';
// Anrufe
const calls = rows('Find calls');
const realCalls = calls.filter(real);
const reached = ['closed', 'second_appointment_booked', 'offer_promised', 'material_promised', 'callback_agreed', 'no_fit', 'no_interest', 'dnc_requested', 'wrong_person'];
const byOutcome = {};
realCalls.forEach((c) => { const k = c['Ergebnis'] || 'ohne Ergebnis'; byOutcome[k] = (byOutcome[k] || 0) + 1; });
const talked = realCalls.filter((c) => reached.includes(c['Ergebnis']));
const secs = talked.map((c) => Number(c['Dauer Sek']) || 0).filter((s) => s > 0);
const avg = secs.length ? Math.round(secs.reduce((a, b) => a + b, 0) / secs.length) : 0;
const inbound = realCalls.filter((c) => c['Typ'] === 'inbound').length;
const outcomeLine = Object.keys(byOutcome).sort((a, b) => byOutcome[b] - byOutcome[a]).map((k) => k + ' ' + byOutcome[k]).join(', ');
// Angebote und Zahlungen
const offers = rows('Find offers');
const offerSum = offers.filter(real).reduce((s, o) => s + (Number(o['Endpreis']) || 0), 0);
const pays = rows('Find payments');
const paySum = pays.filter(real).reduce((s, p) => s + (Number(p['Betrag erhalten']) || 0), 0);
// Fehler: im Zeitraum und insgesamt offen
const errs = rows('Find errors');
const inWindow = errs.filter((e) => e['Zeit'] && e['Zeit'] >= w.from && e['Zeit'] < w.to);
const level = (s) => inWindow.filter((e) => e['Stufe'] === s && real(e)).length;
const openErr = errs.filter((e) => e['Erledigt'] !== true && ['error', 'critical'].includes(e['Stufe']) && real(e)).length;
const lines = [
  'StepSales – Tagesbericht ' + w.label,
  '',
  'Anrufe: ' + realCalls.length + t(test(calls)) + (inbound ? ' · davon eingehend ' + inbound : ''),
  'Gespräche: ' + talked.length + (avg ? ' · Ø ' + Math.floor(avg / 60) + ':' + String(avg % 60).padStart(2, '0') + ' min' : ''),
  outcomeLine ? 'Ergebnisse: ' + outcomeLine : 'Ergebnisse: –',
  'Angebote: ' + offers.filter(real).length + t(test(offers)) + (offerSum ? ' · ' + eur(offerSum) + ' netto' : ''),
  'Zahlungen: ' + pays.filter(real).length + t(test(pays)) + (paySum ? ' · ' + eur(paySum) : ''),
  'Fehler: ' + level('critical') + ' kritisch, ' + level('error') + ' Fehler, ' + level('warn') + ' Warnungen · offen insgesamt: ' + openErr,
];
// ---- #313: Gesprächsqualität je Rolle und Kampagne (nur echte Anrufe mit Kennzahlen im Zeitraum). ----
const Q_FIELDS = ['Antwortzeit Median ms', 'Antwortzeit Max ms', 'Antwortzeit Messwerte', 'Antworten Agentin', 'Überlappungen', 'Tool-Fehler', 'Tool-Ausfälle'];
const hasQuality = (c) => Q_FIELDS.some((k) => typeof c[k] === 'number' && Number.isFinite(c[k]));
const qNum = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const qCampaigns = rows('Find campaigns');
const qCampaignName = (id) => {
  const c = id ? qCampaigns.find((x) => x.id === id) : null;
  return c ? (String(c['Kampagne'] || '').slice(0, 80) || String(c['Kampagnen-ID'] || id)) : (id || 'ohne Kampagne');
};
const qGroups = {};
rows('Find call quality').filter(real).filter(hasQuality).forEach((c) => {
  const role = c['Typ'] === 'inbound' || c['Agent'] === 'stepsales-inbound' ? 'inbound' : 'outbound';
  const cid = [].concat(c['Kampagne'] || [])[0] || '';
  const key = role + '|' + cid;
  const g = qGroups[key] = qGroups[key] || { role: role, cid: cid, calls: 0, medians: [], maxes: [], measurements: 0, answers: 0, overlaps: 0, toolErrors: 0, toolFailures: 0 };
  g.calls += 1;
  const med = qNum(c['Antwortzeit Median ms']); if (med !== null) g.medians.push(med);
  const max = qNum(c['Antwortzeit Max ms']); if (max !== null) g.maxes.push(max);
  g.measurements += qNum(c['Antwortzeit Messwerte']) || 0;
  g.answers += qNum(c['Antworten Agentin']) || 0;
  g.overlaps += qNum(c['Überlappungen']) || 0;
  g.toolErrors += qNum(c['Tool-Fehler']) || 0;
  g.toolFailures += qNum(c['Tool-Ausfälle']) || 0;
});
const qMedian = (list) => {
  if (!list.length) return null;
  const s = list.slice().sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : Math.round((s[m - 1] + s[m]) / 2);
};
const qKeys = Object.keys(qGroups).sort((a, b) => {
  const ga = qGroups[a], gb = qGroups[b];
  return (ga.role === gb.role ? 0 : ga.role === 'outbound' ? -1 : 1) || qCampaignName(ga.cid).localeCompare(qCampaignName(gb.cid), 'de');
});
if ($('Find call quality').all().some((i) => i.json.error)) lines.push('', 'Gesprächsqualität: Kennzahlen nicht lesbar.');
if (qKeys.length) {
  lines.push('');
  lines.push('Gesprächsqualität (Anrufe mit Kennzahlen, ' + w.label + '):');
  qKeys.forEach((k) => {
    const g = qGroups[k];
    const med = qMedian(g.medians), max = g.maxes.length ? Math.max.apply(null, g.maxes) : null;
    lines.push('• ' + (g.role === 'inbound' ? 'Eingehend' : 'Ausgehend') + ' · ' + qCampaignName(g.cid)
      + ': Antwortzeit Median ' + (med === null ? '–' : med + ' ms') + ' · Max ' + (max === null ? '–' : max + ' ms')
      + ' · ' + g.measurements + ' Messwerte · ' + g.answers + ' Antworten · ' + g.overlaps + ' Überlappungen'
      + ' · ' + g.toolErrors + ' Tool-Fehler · ' + g.toolFailures + ' Tool-Ausfälle (' + g.calls + ' Anrufe)');
  });
}
// ---- #611: offene Fragen aus dem Zeitraum, je Frage einmal, vollständig. ----
// Der Agent und „Agent-Tools“ entfernen Links und Nummern; E-Mail-Adressen bleiben im Klartext.
const questionLines = [];
const seenQuestions = new Set();
let moreQuestions = 0;
rows('Find open questions').filter(real).forEach((c) => {
  String(c['Offene Fragen'] || '').split(/\\r?\\n/).forEach((raw) => {
    const q = String(raw || '').replace(/^[-*•]\\s*/, '').trim();
    if (!q) return;
    const key = q.toLowerCase();
    if (seenQuestions.has(key)) return;
    seenQuestions.add(key);
    if (questionLines.length < 10) questionLines.push('• ' + q);
    else moreQuestions += 1;
  });
});
if ($('Find open questions').all().some((i) => i.json.error)) lines.push('', 'Offene Fragen: nicht lesbar.');
if (questionLines.length) {
  lines.push('', 'Offene Fragen (neu im Zeitraum):', ...questionLines);
  if (moreQuestions) lines.push('… und ' + moreQuestions + ' weitere offene Fragen.');
}
// ---- Kampagnen (#223): Kennzahlen und Hinweise je Kampagne. Ohne Kampagnen-Daten bleibt der Bericht wie bisher. ----
// Ein Lesefehler oder ein Wert, der nicht lesbar ist, bricht den Bericht nicht ab und erzeugt keinen Hinweis.
// Ein Datensatz hat immer eine id; ein leeres Ergebnis ist {} (alwaysOutputData). Alles andere ist ein Fehler-Eintrag.
const failed = (name) => { try { return $(name).all().some((i) => !!i.json && !i.json.id && Object.keys(i.json).length > 0); } catch (e) { return false; } };
const readable = (name) => { try { return $(name).isExecuted !== false && !failed(name); } catch (e) { return false; } };
// day(): '' = leer, null = nicht lesbar, sonst JJJJ-MM-TT. Wörtlich wie in follow-up-sequenz.ts („Plan due follow-ups“).
const day = (v) => {
  if (v == null || v === '') return '';
  const raw = String(v).trim();
  const d = /^\\d{4}-\\d{2}-\\d{2}(T.*)?$/.test(raw) ? DateTime.fromISO(raw.slice(0, 10)) : null;
  return d && d.isValid ? d.toISODate() : null;
};
const logEntries = [];
const campLines = [];
const campRows = rows('Find campaigns');
const local = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin');
if (failed('Find campaigns')) {
  campLines.push('Kampagnen: Daten nicht lesbar – Kennzahlen und Hinweise je Kampagne fehlen in diesem Bericht.');
} else if (campRows.length && !local.isValid) {
  campLines.push('Kampagnen: Config.timezone ist nicht lesbar – Kennzahlen und Hinweise je Kampagne fehlen in diesem Bericht.');
} else if (campRows.length) {
  // Regeln des Dispatchers („Select calls“): läuft eine Kampagne, gibt es einen gültigen Leitfaden.
  // Der Block zwischen den Markierungen ist eine wörtliche Kopie aus dispatcher.ts (test_n8n_tagesbericht prüft das).
  const d = (() => {
// ---- Kopie dispatcher.ts Anfang ----
const today = local.toISODate();
const day = (v) => String(v || '').slice(0, 10);
const link = (v) => [].concat(v || [])[0] || '';
const str = (v) => (typeof v === 'string' ? v.trim() : '');
const campaigns = {};
rows('Find campaigns').forEach((c) => { campaigns[c.id] = c; });
// Läuft = Status Aktiv (Test nur für Testdaten-Leads), Start erreicht, Ende nicht vorbei, Rechtsgrundlage gesetzt.
const running = (c, test) => !!c && (c['Status'] === 'Aktiv' || (test && c['Status'] === 'Test'))
  && !!c['Rechtsgrundlage'] && !!day(c['Start']) && day(c['Start']) <= today && (!day(c['Ende']) || day(c['Ende']) >= today);
// Gleiche Grenzen wie agent/src/stepsales_agent/campaign.py: was der Agent ablehnen würde, wird hier nicht gewählt.
const CID = /^[A-Z0-9_]{3,40}$/;
const VERSION = /^[A-Za-z0-9._-]{1,40}$/;
const EINSATZ = { default_v1: 'standard', indeed_v1: 'indeed', stepstone_v1: 'stepstone', jobboard_generic_v1: 'jobboerse', regional_v1: 'regional', career_page_v1: 'karriereseite', multi_source_v1: 'mehrere_quellen' };
const lines = (v) => String(v || '').split('\\n').map((x) => x.trim()).filter(Boolean);
const okText = (v, max, req) => (str(v) ? str(v).length <= max : !req);
const okLines = (v) => { const l = lines(v); return l.length <= 8 && l.every((x) => x.length <= 300); };
const guideOk = (lf) => VERSION.test(str(lf['Version'])) && okText(lf['Leitfaden'], 120, true) && okText(lf['Ziel'], 600, true)
  && okText(lf['Einstieg'], 600, true) && okText(lf['Positionierung'], 600, true)
  && okLines(lf['Fragen']) && okLines(lf['Verboten']) && okLines(lf['Einwände'])
  && lines(lf['Einwände']).every((x) => { const i = x.indexOf('=>'); return i > 0 && x.slice(i + 2).trim() !== ''; })
  && (!lf['Rabatt-Modus'] || ['nie_als_einstieg', 'aktion_darf_genannt_werden'].includes(lf['Rabatt-Modus']));
// #243: Eigene Rufnummer nur zusammen mit ihrem Trunk. Beide leer = gemeinsame Nummer; nur eines gesetzt oder ungültig = Kampagne läuft nicht.
const lineOk = (c) => (!str(c['Rufnummer']) && !str(c['SIP-Trunk'])) || (/^[+]49[1-9][0-9]{4,12}$/.test(str(c['Rufnummer'])) && /^ST_[A-Za-z0-9]{6,40}$/.test(str(c['SIP-Trunk'])));
const campaignOk = (c) => CID.test(str(c['Kampagnen-ID'])) && okText(c['Kampagne'], 120, true) && okText(c['Produkt'], 600, true) && okText(c['Ziel'], 600, false) && lineOk(c);
// #224: Textversion. Kennung aus dem Wortlaut (FNV-1a, 8 Hex-Zeichen), nicht von Hand gepflegt: Wer einen Text ändert,
// bekommt ohne Zutun eine neue. k = Produkt und Ziel, a = Hinweis der Aktion, i = Inbound-Bezug und Inbound-Hinweise.
// Leerraum zählt nicht, weil die Agentin jeden Text auf eine Zeile bringt.
const fingerprint = (parts) => {
  const s = parts.map((x) => str(x).replace(/\\s+/g, ' ')).join('\\n');
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i += 1) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193);
  return (h >>> 0).toString(16).padStart(8, '0');
};
const campaignTextId = (c) => 'k' + fingerprint([c['Produkt'], c['Ziel']]);
const hintTextId = (hint) => (str(hint) ? 'a' + fingerprint([hint]) : '');
const inboundTextId = (c) => (str(c['Inbound-Bezug']) || lines(c['Inbound-Hinweise']).length ? 'i' + fingerprint([c['Inbound-Bezug']].concat(lines(c['Inbound-Hinweise']))) : '');
const guides = rows('Find guides');
// Leitfaden: passender Einsatz aus Leads.Strategie, sonst „standard“. Bei mehreren gewinnt die höchste Version.
const pickGuide = (c, lead, test) => {
  const usable = guides.filter((lf) => [].concat(lf['Kampagne'] || []).includes(c.id)
    && (lf['Status'] === 'Aktiv' || (test && lf['Status'] === 'Test')) && guideOk(lf));
  const best = (e) => usable.filter((lf) => (lf['Einsatz'] || 'standard') === e).sort((a, b) => str(b['Version']).localeCompare(str(a['Version']), 'en', { numeric: true }))[0];
  return best(EINSATZ[lead['Strategie']] || 'standard') || best('standard') || null;
};
// Aktionshinweis: aktive Aktion der Kampagne im Zeitraum; Portal vor Kampagne, dann Priorität (1 = zuerst).
const actions = rows('Find actions');
const pickHint = (c, lead) => {
  const portal = String(lead['Quelle Portal'] || '').toLowerCase();
  const level = (a) => (a['Gilt für'] === 'portal' ? 0 : 1);
  const hit = actions.filter((a) => a['Aktiv'] === true && [].concat(a['Kampagne'] || []).includes(c.id)
    && (!day(a['Gültig von']) || day(a['Gültig von']) <= today) && (!day(a['Gültig bis']) || day(a['Gültig bis']) >= today)
    && ((a['Gilt für'] || 'kampagne') === 'kampagne' || (a['Gilt für'] === 'portal' && str(a['Portal']) && portal.split(/[,;/]/).map((x) => x.trim()).includes(str(a['Portal']).toLowerCase())))
    && okText(a['Info für die Agentin'], 600, true))
    .sort((a, b) => level(a) - level(b) || (Number(a['Priorität']) || 999) - (Number(b['Priorität']) || 999));
  return hit.length ? str(hit[0]['Info für die Agentin']) : null;
};
// ---- Kopie dispatcher.ts Ende ----
    return { today: today, dayOf: day, link: link, str: str, campaigns: campaigns, running: running, CID: CID, EINSATZ: EINSATZ, okText: okText, lineOk: lineOk, campaignOk: campaignOk, pickGuide: pickGuide, actions: actions, pickHint: pickHint, campaignTextId: campaignTextId, hintTextId: hintTextId, inboundTextId: inboundTextId };
  })();
  const utc = (iso) => DateTime.fromISO(iso, { zone: 'utc' });
  const daysUntil = (iso) => Math.round(utc(iso).diff(utc(d.today), 'days').days);
  const de = (iso) => utc(iso).toFormat('dd.MM.yyyy');
  const when = (n) => (n === 0 ? 'heute' : n === 1 ? 'morgen' : 'in ' + n + ' Tagen');
  // Schwellen aus Config; leer, keine Zahl oder negativ = Vorgabe. 0 heißt: Hinweis erst am letzten Tag.
  const warnDays = (v, def) => { const n = Number(v === undefined || v === '' ? def : v); return Number.isFinite(n) && n >= 0 ? Math.min(60, Math.floor(n)) : def; };
  const campEndDays = warnDays(cfg.kampagne_ende_warn_tage, 7);
  const actionEndDays = warnDays(cfg.aktion_ende_warn_tage, 7);
  const kid = (c) => (d.CID.test(d.str(c['Kampagnen-ID'])) ? d.str(c['Kampagnen-ID']) : c.id);
  const cname = (c) => d.str(c['Kampagne']).slice(0, 80) || kid(c);
  const stats = {};
  const stat = (id) => (stats[id] = stats[id] || { calls: 0, callsTest: 0, talked: 0, offers: 0, offersTest: 0, offerSum: 0, pays: 0, paysTest: 0, paySum: 0, dial: 0, dialTest: 0, noGuide: 0 });
  const known = (v) => { const id = d.link(v); return d.campaigns[id] ? id : ''; };
  // Kennzahlen des Zeitraums: Anrufe und Angebote über ihr Feld Kampagne, Zahlungen über die Kampagne ihres Angebots.
  calls.forEach((c) => { const id = known(c['Kampagne']); if (!id) return; const s = stat(id); if (!real(c)) { s.callsTest += 1; return; } s.calls += 1; if (reached.includes(c['Ergebnis'])) s.talked += 1; });
  offers.forEach((o) => { const id = known(o['Kampagne']); if (!id) return; const s = stat(id); if (!real(o)) { s.offersTest += 1; return; } s.offers += 1; s.offerSum += Number(o['Endpreis']) || 0; });
  const paidOffersOk = readable('Find paid offers');
  const offerCamp = {};
  offers.concat(rows('Find paid offers')).forEach((o) => { offerCamp[o.id] = known(o['Kampagne']); });
  pays.forEach((p) => { const id = offerCamp[d.link(p['Angebot'])] || ''; if (!id) return; const s = stat(id); if (!real(p)) { s.paysTest += 1; return; } s.pays += 1; s.paySum += Number(p['Betrag erhalten']) || 0; });
  // Zahlungen, deren Angebot nicht gelesen wurde (mehr als 100 Angebote im Zeitraum, Angebot gelöscht): Sie fehlen
  // in den Zahlen je Kampagne. Der Bericht sagt das, statt zu wenig zu zeigen.
  const unmapped = paidOffersOk ? pays.filter((p) => { const oid = d.link(p['Angebot']); return !!oid && !Object.prototype.hasOwnProperty.call(offerCamp, oid); }).length : 0;
  // Wählbare Leads je Kampagne: Formel des Dispatchers ohne Zeitpunkt, Versuche wie im „Gate“ (Config.max_attempts).
  const maxAttempts = Math.max(1, Number(cfg.max_attempts || 12));
  const leadsOk = readable('Find dialable leads') && Number.isFinite(maxAttempts);
  const guidesOk = readable('Find guides');
  if (leadsOk) rows('Find dialable leads').forEach((l) => {
    if (!(l['Versuche'] == null || Number(l['Versuche']) < maxAttempts)) return;
    const c = d.campaigns[d.link(l['Kampagne'])];
    if (!c) return;
    const s = stat(c.id);
    if (l['Testdaten'] === true) { s.dialTest += 1; return; }
    s.dial += 1;
    if (!d.pickGuide(c, l, false)) s.noGuide += 1;
  });
  // #224: Testanrufe mit Gespräch je Kampagne, Einsatz und Leitfaden-Version. Der Dispatcher schreibt am Anruf
  // Strategie = „<Kampagnen-ID>/<Einsatz>“ und Prompt-Version = „<Version des Leitfadens>+<Textversion>“ („Build dispatch“;
  // ältere Anrufe ohne „+“). Ein Rückruf (Typ inbound) zählt nur für die Inbound-Texte; seine Kampagne steht in Strategie.
  const testCallsOk = readable('Find test calls');
  const tested = {};
  const textTested = {};
  const byKid = {};
  campRows.forEach((c) => { byKid[kid(c)] = c.id; });
  if (testCallsOk) rows('Find test calls').forEach((a) => {
    const inboundCall = a['Typ'] === 'inbound';
    const id = inboundCall ? byKid[d.str(a['Strategie']).split('/')[0]] : known(a['Kampagne']);
    const [v, texts] = d.str(a['Prompt-Version']).split('+');
    if (!id || !v || a['Testdaten'] !== true || !reached.includes(a['Ergebnis'])) return;
    String(texts || '').split('.').filter((x) => (x[0] === 'i') === inboundCall).forEach((x) => { textTested[id + ' ' + x] = true; });
    if (!inboundCall) tested[id + ' ' + d.str(a['Strategie']).split('/').pop() + ' ' + v] = true;
  });
  // ---- Hinweise, nur für Kampagnen, die heute für echte Leads laufen ----
  // Schlüssel = Kurztext im Fehler-Log. Jeder Schlüssel wird einmal geschrieben; „Alert“ meldet error einmal.
  const logged = errs.map((e) => ({ k: String(e['Kurztext'] || ''), done: e['Erledigt'] === true }));
  const hasKey = (k) => logged.some((e) => e.k === k);
  const openWith = (base) => logged.some((e) => !e.done && e.k.indexOf(base + ' · ') === 0);
  const nowIso = DateTime.now().toUTC().toISO();
  const hints = [];
  // dated: Schlüssel trägt das Enddatum (einmal je Datum). Sonst trägt er den Tag, an dem der Hinweis zuerst
  // auftrat; solange ein Eintrag dazu offen ist (nicht „Erledigt“), entsteht kein zweiter.
  // Bericht: „Titel: Text“. Fehler-Log: Kurztext „Titel · ID · Datum“, Meldung = Text.
  const hint = (c, level, title, id, suffix, dated, msg) => {
    hints.push({ level: level, text: title + ': ' + msg, test: c['Testdaten'] === true });
    const base = title + ' · ' + id;
    const key = base + ' · ' + (dated ? suffix : d.today);
    if (hasKey(key) || (!dated && openWith(base))) return;
    logEntries.push({ 'Kurztext': key, 'Zeit': nowIso, 'Stufe': level, 'Quelle': 'n8n', 'Workflow': 'StepSales – Tagesbericht', 'Meldung': msg.slice(0, 450), 'Testdaten': c['Testdaten'] === true });
  };
  // Nur für den Wortlaut der Meldung, mit den Bausteinen aus dem Block oben. Passt die Liste einmal nicht zu
  // campaignOk (leer, obwohl ungültig), nennt die Meldung alle Angaben.
  const badFields = (c) => [
    ['Kampagnen-ID', d.CID.test(d.str(c['Kampagnen-ID']))], ['Name', d.okText(c['Kampagne'], 120, true)],
    ['Produkt', d.okText(c['Produkt'], 600, true)], ['Ziel', d.okText(c['Ziel'], 600, false)],
    ['Rufnummer und SIP-Trunk', d.lineOk(c)],
  ].filter((x) => !x[1]).map((x) => x[0]);
  // Testbetrieb wie im „Gate“ des Dispatchers und im Dashboard (summary.ts): dann wählt der Dispatcher nur
  // Test-Leads. Drei Gründe: test_mode, kein anbietbarer Kanal (Abfrage wie im Dispatcher, #219),
  // anzeigenummer. Sind die Kanäle nicht lesbar und kein anderer Grund bekannt, bleibt es offen: Der Bericht
  // sagt das, statt „kein Testbetrieb“ zu behaupten.
  const channelsReadable = readable('Find offerable channels');
  const offerable = rows('Find offerable channels').length > 0;
  const testReasons = [];
  if (cfg.test_mode !== 'false') testReasons.push('Config.test_mode ist nicht „false“');
  if (channelsReadable && !offerable) testReasons.push('kein Kanal ist anbietbar (aktiv, mit Einkauf und Listenpreis)');
  if (!cfg.anzeigenummer) testReasons.push('Config.anzeigenummer fehlt');
  const testOnly = testReasons.length > 0;
  const testUnknown = !testOnly && !channelsReadable;
  const order = (c) => (typeof c['Priorität'] === 'number' && Number.isFinite(c['Priorität']) ? c['Priorität'] : Number.MAX_SAFE_INTEGER);
  const sorted = campRows.slice().sort((a, b) => order(a) - order(b) || kid(a).localeCompare(kid(b)));
  const live = sorted.filter((c) => d.running(c, false));
  live.forEach((c) => {
    const s = stat(c.id);
    const end = day(c['Ende']);
    if (end) {
      const n = daysUntil(end);
      if (n >= 0 && n <= campEndDays) hint(c, 'warn', 'Kampagne endet bald', kid(c), end, true, cname(c) + ' endet am ' + de(end) + ' (' + when(n) + ').');
    }
    // Ungültige Angaben der Kampagne (campaignOk des Dispatchers): Ursache zuerst, keine Folgehinweise zu Leitfaden
    // und Leads. Die Meldung nennt nur, welche Angabe betroffen ist, nie ihren Inhalt.
    if (!d.campaignOk(c)) {
      hint(c, 'error', 'Kampagne ungültig', kid(c), '', false, cname(c) + ' hat den Status Aktiv, wird aber nicht gewählt, weil eine Pflichtangabe fehlt oder ungültig ist (' + (badFields(c).join(', ') || 'Kampagnen-ID, Name, Produkt, Ziel, Rufnummer und SIP-Trunk') + ').');
      return;
    }
    if (guidesOk) {
      const anyGuide = Object.keys(d.EINSATZ).some((k) => !!d.pickGuide(c, { 'Strategie': k }, false));
      if (!anyGuide) hint(c, 'error', 'Leitfaden fehlt', kid(c), '', false, cname(c) + ' läuft, hat aber keinen gültigen Leitfaden im Status Aktiv. Es wird nicht gewählt.');
      else if (s.noGuide > 0) hint(c, 'error', 'Leitfaden fehlt', kid(c), '', false, s.noGuide + ' von ' + s.dial + ' wählbaren Leads in ' + cname(c) + ' haben keinen gültigen Leitfaden und werden nicht gewählt.');
    }
    // #224: Aktiv ohne Testlauf. Geprüft werden die Leitfäden, die echte Leads heute bekämen (pickGuide je Einsatz).
    // Ob ein Testlauf bestanden ist, steht nicht in Airtable: Das bewertet der Coach am Transkript.
    if (guidesOk && testCallsOk) {
      const open = {};
      Object.keys(d.EINSATZ).forEach((k) => {
        const lf = d.pickGuide(c, { 'Strategie': k }, false);
        if (!lf) return;
        const e = lf['Einsatz'] || 'standard';
        if (!tested[c.id + ' ' + e + ' ' + d.str(lf['Version'])]) open[e + ' ' + d.str(lf['Version'])] = true;
      });
      // Ein Hinweis je Leitfaden: Der Schlüssel trägt Einsatz und Version ungekürzt (höchstens 56 Zeichen), damit
      // zwei verschiedene Leitfäden nie denselben Schlüssel bekommen.
      Object.keys(open).sort().forEach((g) => hint(c, 'warn', 'Aktiv ohne Testlauf', kid(c), g, true, cname(c) + ' läuft für echte Leads, aber zum Leitfaden ' + g + ' (Einsatz und Version) gibt es keinen Testanruf mit Gespräch.'));
    }
    // #224: Texte der Kampagne ohne Testlauf. Die Textversion ist aus dem Wortlaut gerechnet; im Bericht steht nur sie.
    if (testCallsOk) {
      const untested = (id) => !!id && !textTested[c.id + ' ' + id];
      const k = d.campaignTextId(c);
      if (untested(k)) hint(c, 'warn', 'Kampagnentext ohne Testlauf', kid(c), k, true, cname(c) + ' läuft für echte Leads, aber zu Produkt und Ziel in der Fassung ' + k + ' gibt es keinen Testanruf mit Gespräch.');
      // Die Hinweise, die echte Leads heute bekämen: einmal ohne passendes Portal, einmal je Portal einer Aktion.
      if (readable('Find actions')) {
        const portals = [''].concat(d.actions.map((a) => d.str(a['Portal'])));
        Array.from(new Set(portals.map((p) => d.hintTextId(d.pickHint(c, { 'Quelle Portal': p }))))).filter(untested).sort()
          .forEach((id) => hint(c, 'warn', 'Aktionstext ohne Testlauf', kid(c), id, true, cname(c) + ' läuft für echte Leads, aber zum Hinweis der Aktion in der Fassung ' + id + ' gibt es keinen Testanruf mit Gespräch.'));
      }
      const i = d.inboundTextId(c);
      if (untested(i)) hint(c, 'warn', 'Rückruf-Text ohne Testlauf', kid(c), i, true, cname(c) + ' läuft für echte Leads, aber zu den eigenen Rückruf-Texten in der Fassung ' + i + ' gibt es keinen Test-Rückruf mit Gespräch.');
    }
    if (leadsOk && s.dial === 0) hint(c, 'warn', 'Kampagne ohne wählbare Leads', kid(c), '', false, cname(c) + ' läuft, hat aber keinen wählbaren Lead' + (s.dialTest ? ' (' + s.dialTest + ' Test-Leads wählbar)' : '') + '.');
  });
  // Aktion läuft aus: aktive Aktion einer laufenden Kampagne, begonnen, Enddatum lesbar und nah.
  if (readable('Find actions')) rows('Find actions').forEach((a) => {
    const c = d.campaigns[d.link(a['Kampagne'])];
    if (a['Aktiv'] !== true || !d.running(c, false)) return;
    if (d.dayOf(a['Gültig von']) && d.dayOf(a['Gültig von']) > d.today) return;
    const until = day(a['Gültig bis']);
    if (!until) return;
    const n = daysUntil(until);
    if (n >= 0 && n <= actionEndDays) hint(c, 'warn', 'Aktion läuft aus', a.id, until, true, '„' + (d.str(a['Aktion']) || a.id) + '“ (' + cname(c) + ') gilt bis ' + de(until) + ' (' + when(n) + ').');
  });
  // ---- Zeilen für den Bericht: laufende Kampagnen und Kampagnen mit Zahlen im Zeitraum ----
  const state = (c) => {
    if (d.running(c, true) && !d.campaignOk(c)) return 'läuft nicht (Angaben der Kampagne ungültig)';
    if (d.running(c, false)) return 'läuft';
    if (d.running(c, true)) return 'läuft nur für Testdaten';
    if (c['Status'] !== 'Aktiv' && c['Status'] !== 'Test') return 'läuft nicht (Status ' + (c['Status'] || 'leer') + ')';
    if (!c['Rechtsgrundlage']) return 'läuft nicht (Rechtsgrundlage fehlt)';
    if (!d.dayOf(c['Start'])) return 'läuft nicht (Start fehlt)';
    if (d.dayOf(c['Start']) > d.today) return 'läuft noch nicht (Start ' + d.dayOf(c['Start']) + ')';
    return 'läuft nicht (Ende vorbei)';
  };
  const shown = sorted.filter((c) => { const s = stats[c.id]; return d.running(c, true) || (s && (s.calls + s.callsTest + s.offers + s.offersTest + s.pays + s.paysTest) > 0); });
  if (shown.length) {
    campLines.push('Kampagnen (Zahlen für ' + w.label + ', Zustand von heute):');
    if (testOnly) campLines.push('Testbetrieb: gewählt werden nur Test-Leads. Grund: ' + testReasons.join('; ') + '.');
    else if (testUnknown) campLines.push('Testbetrieb unklar: Die Kanäle waren nicht lesbar. Ist kein Kanal anbietbar, wählt der Dispatcher nur Test-Leads.');
    shown.slice(0, 10).forEach((c) => {
      const s = stat(c.id);
      const end = day(c['Ende']);
      campLines.push('• ' + (c['Testdaten'] === true ? '[TEST] ' : '') + cname(c) + ' (' + kid(c) + '): ' + state(c)
        + (d.running(c, true) && end ? ' · Ende ' + de(end) : '')
        // Kampagne mit ungültigen Angaben: keine Zahl wählbarer Leads, der Dispatcher wählt keinen davon.
        // Testbetrieb unklar (Kanäle nicht lesbar, #219): die echten Leads nicht ohne Vorbehalt als wählbar nennen.
        + (d.running(c, true) && d.campaignOk(c) && leadsOk ? (testOnly ? ' · wählbare Test-Leads ' + s.dialTest + ' · echte Leads ' + s.dial + ' (im Testbetrieb nicht gewählt)' : ' · wählbare Leads ' + s.dial + t(s.dialTest) + (testUnknown && s.dial ? ' (echte nur, wenn ein Kanal anbietbar ist)' : '')) : ''));
      campLines.push('  Anrufe ' + s.calls + t(s.callsTest) + ' · Gespräche ' + s.talked
        + ' · Angebote ' + s.offers + t(s.offersTest) + (s.offerSum ? ' · ' + eur(s.offerSum) + ' netto' : '')
        + ' · Zahlungen ' + (paidOffersOk ? s.pays + t(s.paysTest) + (s.paySum ? ' · ' + eur(s.paySum) : '') : 'nicht zuordenbar'));
    });
    if (shown.length > 10) campLines.push('… und ' + (shown.length - 10) + ' weitere Kampagnen im Dashboard.');
    if (unmapped) campLines.push('Zahlungen je Kampagne unvollständig: ' + unmapped + ' Zahlungen fehlen, weil ihr Angebot nicht gelesen wurde (höchstens 100 Angebote je Bericht).');
  }
  if (hints.length) {
    campLines.push('Hinweise:');
    hints.slice(0, 15).forEach((h) => campLines.push((h.level === 'error' ? '🟠 ' : '🟡 ') + (h.test ? '[TEST] ' : '') + h.text));
    if (hints.length > 15) campLines.push('… und ' + (hints.length - 15) + ' weitere Hinweise.');
  }
}
if (campLines.length) { lines.push(''); campLines.forEach((l) => lines.push(l)); }
// ---- #233: Kosten und Monatsbudget. Ohne Preis oder Budget in Config keine Zeile (Werte entscheidet Denis, #73 Punkt 8). ----
// Gleiche Regeln wie dashboard/src/costs.ts: Dauer sekundengenau × Preis je Minute; Budget über alle Daten, auch Testdaten.
// Ohne Tausenderpunkt: „1.500“ (mehrdeutig) und Werte mit Punkt und Komma gelten als ungültig, „0.015“ bleibt gültig.
const cnum = (v) => { const t0 = String(v == null ? '' : v).trim(); if (t0 === '' || /^[1-9][0-9]{0,2}([.][0-9]{3})+$/.test(t0) || (t0.includes('.') && t0.includes(','))) return null; const r = t0.replace(',', '.'); if (!/^[0-9]+([.][0-9]+)?$/.test(r)) return null; const n = Number(r); return Number.isFinite(n) ? n : null; };
const rate = { livekit: cnum(cfg.kosten_livekit_usd_je_min), telephony: cnum(cfg.kosten_telefonie_usd_je_min), openai: cnum(cfg.kosten_openai_usd_je_min) };
const usd = (v) => (Math.round(v * 100) / 100).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' USD';
const usd4 = (v) => (Math.round(v * 10000) / 10000).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 4 }) + ' USD';
const minutesOf = (list) => list.map((c) => Number(c['Dauer Sek']) || 0).filter((x) => x > 0);
const costOf = (mins) => { const parts = ['livekit', 'telephony', 'openai'].filter((k) => rate[k] !== null); return parts.length ? parts.reduce((s2, k) => s2 + mins * rate[k], 0) : null; };
const costLines = [];
const daySecs = minutesOf(calls);
const dayCost = costOf(daySecs.reduce((a, b) => a + b, 0) / 60);
if (dayCost !== null) costLines.push('Kosten Anrufe (gerechnet, alle Daten): ' + usd(dayCost) + (daySecs.length ? ' · je Anruf ' + usd4(dayCost / daySecs.length) : '') + (Object.keys(rate).some((k) => rate[k] === null) ? ' · nicht alle Preise in Config' : ''));
const bw = (() => { try { return $('Budget window').first().json; } catch (e) { return { label: '' }; } })();
const steps = (() => { const p = String(cfg.budget_warnstufen_prozent || '').split(/[,;]/).map((x) => x.trim()).filter(Boolean).map(Number); return p.length === 2 && p.every((x) => Number.isInteger(x) && x >= 1 && x <= 100) && p[0] < p[1] ? p : [60, 85]; })();
const monthSecs = minutesOf(rows('Find month calls')).reduce((a, b) => a + b, 0) / 60;
const runs = rows('Find month runs');
const ts = (r) => r['Provider'] === 'theirstack';
const has = (v) => v !== undefined && v !== null && v !== '' && Number.isFinite(Number(v));
const runSum = (list, field) => { if (!list.length) return 0; const k = list.map((r) => r[field]).filter(has).map(Number); return k.length ? k.reduce((a, b) => a + b, 0) : null; };
// Ein Datensatz ohne Wert macht die Summe zur Untergrenze.
const gaps = (list, field) => list.some((r) => !has(r[field]));
const stripePct = cnum(cfg.kosten_stripe_prozent);
const stripeFix = cnum(cfg.kosten_stripe_fix_eur);
const paidMonth = rows('Find month payments');
const budgets = [
  ['LiveKit', 'budget_livekit_usd_monat', 'USD', readable('Find month calls') ? (rate.livekit === null ? null : monthSecs * rate.livekit) : undefined, 'Config.kosten_livekit_usd_je_min fehlt', false],
  ['Telefonie', 'budget_telefonie_usd_monat', 'USD', readable('Find month calls') ? (rate.telephony === null ? null : monthSecs * rate.telephony) : undefined, 'Config.kosten_telefonie_usd_je_min fehlt', false],
  ['OpenAI', 'budget_openai_usd_monat', 'USD', readable('Find month calls') ? (rate.openai === null ? null : monthSecs * rate.openai) : undefined, 'Config.kosten_openai_usd_je_min fehlt', false],
  ['Apify', 'budget_apify_usd_monat', 'USD', readable('Find month runs') ? runSum(runs.filter((r) => !ts(r)), 'Kosten USD') : undefined, 'kein Lauf hat Kosten gespeichert', gaps(runs.filter((r) => !ts(r)), 'Kosten USD')],
  ['TheirStack', 'budget_theirstack_credits_monat', 'Credits', readable('Find month runs') ? runSum(runs.filter(ts), 'Credits verbraucht') : undefined, 'kein Lauf hat Credits gespeichert', gaps(runs.filter(ts), 'Credits verbraucht')],
  // Beide Stripe-Preise müssen eingetragen sein (auch 0 ist ein Wert).
  ['Stripe', 'budget_stripe_eur_monat', 'EUR', readable('Find month payments') ? (stripePct === null || stripeFix === null ? null : paidMonth.reduce((a, pm) => a + stripeFix + (Number(pm['Betrag erhalten']) || 0) * stripePct / 100, 0)) : undefined, 'Config.kosten_stripe_prozent oder kosten_stripe_fix_eur fehlt', stripePct !== null && stripePct > 0 && gaps(paidMonth, 'Betrag erhalten')],
];
const amt = (v, unit) => (unit === 'USD' ? usd(v) : unit === 'EUR' ? eur(v) : Math.round(v).toLocaleString('de-DE') + ' Credits');
const budgetLines = [];
budgets.forEach(([name, key, unit, used, missing, partial]) => {
  const limit = cnum(cfg[key]);
  if (limit === null || limit <= 0) return;
  if (used === undefined) { budgetLines.push('⚪ ' + name + ': Verbrauch nicht lesbar (Airtable)'); return; }
  if (used === null) { budgetLines.push('⚪ ' + name + ': kein Wert (' + missing + ') · Budget ' + amt(limit, unit)); return; }
  const pct = Math.floor((used / limit) * 100);
  const icon = pct >= 100 ? '🔴 ' : pct >= steps[1] ? '🟠 ' : pct >= steps[0] ? '🟡 ' : '';
  budgetLines.push(icon + name + ': ' + amt(used, unit) + ' von ' + amt(limit, unit) + ' (' + pct + ' %)' + (pct >= 100 ? ' – Budget überschritten' : '') + (partial ? ' · unvollständig (Datensatz ohne Wert), Untergrenze' : ''));
});
if (costLines.length || budgetLines.length) {
  lines.push('');
  costLines.forEach((l) => lines.push(l));
  if (budgetLines.length) {
    lines.push('Budget ' + bw.label + ' (bis Ende des Zeitraums, alle Daten; Stufen ' + steps[0] + ' % und ' + steps[1] + ' %):');
    budgetLines.forEach((l) => lines.push(l));
  }
}
lines.push('');
lines.push('Dashboard: ' + (cfg.dashboard_url || 'https://vc.activi.io'));
const text = lines.join('\\n');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
return [{ json: {
  subject: 'StepSales Tagesbericht ' + w.label,
  text: text,
  telegram_text: esc(text.slice(0, 3900)),
  mail_to: cfg.alarm_email || cfg.absender_adresse || '',
  telegram_chat: cfg.telegram_chat_id || '',
  // Neue Hinweise je Kampagne fürs Fehler-Log; höchstens 20 je Lauf, der Rest folgt am nächsten Werktag.
  log_entries: logEntries.slice(0, 20),
} }];`
    }
  },
  output: [{ json: { subject: 'StepSales Tagesbericht', text: 'Text', telegram_text: 'Text', mail_to: 'owner@example.com', telegram_chat: '-100', log_entries: [] } }]
});

const noticePayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Campaign notice payload', parameters: { mode: 'runOnceForAllItems', jsCode: `const d = $('Build report').first().json.log_entries || [];
return d.length ? d.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasNotices = ifElse({
  version: 2.2,
  config: { name: 'New campaign notices?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._skip === true }}'), operator: { type: 'boolean', operation: 'false', singleValue: true } }], combinator: 'and' } } }
});

const writeNotices = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Write campaign notices',
    onError: 'continueRegularOutput',
    notes: '#223: Upsert über „Kurztext“ wie in „Alert“. Schreibt weder „Alert gesendet“ noch „Erledigt“. Ein Fehler hier hält den Bericht nicht auf.',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const sendMail = node({
  type: 'n8n-nodes-base.gmail',
  version: 2.2,
  config: {
    name: 'Send report mail',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'message', operation: 'send', authentication: 'oAuth2',
      sendTo: expr("{{ $('Build report').first().json.mail_to }}"),
      subject: expr("{{ $('Build report').first().json.subject }}"),
      emailType: 'text',
      message: expr("{{ $('Build report').first().json.text }}"),
      options: { appendAttribution: false }
    },
    credentials: { gmailOAuth2: newCredential('StepSales Gmail') }
  },
  output: [{ json: { id: '18c0000000000000' } }]
});

const hasTelegram = ifElse({
  version: 2.2,
  config: { name: 'Telegram configured?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Build report').first().json.telegram_chat }}"), operator: { type: 'string', operation: 'notEmpty', singleValue: true } }], combinator: 'and' } } }
});

const sendTelegram = node({
  type: 'n8n-nodes-base.telegram',
  version: 1.2,
  config: {
    name: 'Send report Telegram',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'message', operation: 'sendMessage',
      chatId: expr("{{ $('Build report').first().json.telegram_chat }}"),
      text: expr("{{ $('Build report').first().json.telegram_text }}"),
      additionalFields: { appendAttribution: false, parse_mode: 'HTML' }
    },
    credentials: { telegramApi: newCredential('StepSales Alerts (Telegram)') }
  },
  output: [{ json: { ok: true } }]
});

const note = sticky('## StepSales – Tagesbericht (#64, #223, #224)\nMo–Fr 07:30 (Europe/Berlin): Kennzahlen des Vortags (montags Fr–So) aus Airtable – Anrufe, Ergebnisse, Ø Gesprächsdauer, Angebote, Zahlungen, Fehler – per Telegram (Config.telegram_chat_id) und E-Mail (Config.alarm_email).\nTestdaten werden getrennt gezählt. Issue-Stand meldet die tägliche Prüfung (Claude).\n#223: je Kampagne Zustand, wählbare Leads und Zahlen des Zeitraums; Hinweise „Kampagne endet bald“ (Config.kampagne_ende_warn_tage), „Aktion läuft aus“ (Config.aktion_ende_warn_tage), „Kampagne ohne wählbare Leads“, „Leitfaden fehlt“, „Kampagne ungültig“. Neue Hinweise kommen einmal ins Fehler-Log (Upsert über Kurztext); „Leitfaden fehlt“ und „Kampagne ungültig“ sind error und gehen damit einmal über „Alert“. Sonst liest der Workflow nur.\n#224: Hinweis „Aktiv ohne Testlauf“ (warn): Eine Kampagne läuft für echte Leads, aber zu einem Leitfaden, den echte Leads bekämen, gibt es keinen Testanruf mit Gespräch (Anrufe mit Testdaten, gleiche Kampagne, gleicher Einsatz, gleiche Version). Ein Hinweis je Leitfaden, einmal je Kampagne, Einsatz und Version im Fehler-Log. Ebenso „Kampagnentext …“, „Aktionstext …“ und „Rückruf-Text ohne Testlauf“ je Textversion (aus dem Wortlaut gerechnet, steht nach „+“ in Anrufe.Prompt-Version).\nTestbetrieb: Der Bericht nennt ihn mit Grund, wie der Dispatcher: Config.test_mode, kein anbietbarer Kanal (#219), Config.anzeigenummer. Sind die Kanäle nicht lesbar, sagt er das.\n#233: Kosten der Anrufe im Zeitraum (Dauer × Config.kosten_*_usd_je_min) und Monatsbudget je Anbieter (Config.budget_*): 🟡 ab der ersten, 🟠 ab der zweiten Stufe (Config.budget_warnstufen_prozent, Vorgabe 60,85), 🔴 ab 100 %. Ohne Preis oder Budget in Config keine Zeile.\n#611: Offene Fragen aus Anrufe.Offene Fragen im Zeitraum, je Frage einmal, höchstens 10, vollständig; Links und Nummern entfernt der Agent/Agent-Tools, E-Mail-Adressen bleiben im Klartext.\n#313: Gesprächsqualität je Rolle und Kampagne (Median/Max der Antwortzeit in ms, Messwerte, Antworten, Überlappungen, Tool-Fehler, Tool-Ausfälle), nur für Anrufe mit Kennzahlen im Zeitraum.', [daily, buildReport], { color: 4 });

// Der Bericht geht in beiden Fällen raus; die Sende-Nodes lesen aus „Build report“, nicht aus dem Vorgänger.
const sendBranch = sendMail.to(hasTelegram.onTrue(sendTelegram));

export default workflow('stepsales-tagesbericht', 'StepSales – Tagesbericht')
  .add(daily)
  .to(reportWindow.to(loadConfig.to(findCalls.to(findOpenQuestions.to(findOffers.to(findPayments.to(paidOfferFilter.to(findPaidOffers.to(findErrors.to(findQuality.to(findCampaigns.to(findGuides.to(findActions.to(findDialableLeads.to(findOfferable.to(findTestCalls.to(budgetWindow.to(findMonthCalls.to(findMonthRuns.to(findMonthPayments.to(buildReport.to(noticePayload.to(hasNotices
    .onTrue(writeNotices.to(sendBranch))
    .onFalse(sendBranch))))))))))))))))))))))))
  .add(note);
