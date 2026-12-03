import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Tagesbericht“ (#64, ADR-0019): Kennzahlen des Vortags aus Airtable per Telegram und E-Mail.
// Ergänzt die tägliche Prüfung (geplante Claude-Aufgabe, liest GitHub) um Zahlen, die nur in Airtable stehen.
// Liest nur, schreibt nichts. In n8n: V3McugqZJLzPvk3I (inaktiv, Einstellung Zeitzone Europe/Berlin).

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_ZAHLUNGEN = { __rl: true, mode: 'id', value: 'tbltUaSlEoArrQpgW', cachedResultName: 'Zahlungen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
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
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Start}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Start}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Typ', 'Ergebnis', 'Dauer Sek', 'Agent', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findOffers = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find offers', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: true, filterByFormula: expr("AND(IS_AFTER({Gesendet am}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Gesendet am}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Endpreis', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findPayments = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find payments', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: expr("AND({Status}='paid', IS_AFTER({Bezahlt am}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Bezahlt am}, DATETIME_PARSE('{{ $('Report window').first().json.to }}')))"), options: { fields: ['Betrag erhalten', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findErrors = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find errors', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, returnAll: true, filterByFormula: expr("OR(AND(IS_AFTER({Zeit}, DATETIME_PARSE('{{ $('Report window').first().json.from }}')), IS_BEFORE({Zeit}, DATETIME_PARSE('{{ $('Report window').first().json.to }}'))), AND(NOT({Erledigt}), OR({Stufe}='error', {Stufe}='critical')))"), options: { fields: ['Zeit', 'Stufe', 'Erledigt', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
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
  '',
  'Dashboard: ' + (cfg.dashboard_url || 'https://vc.activi.io'),
];
const text = lines.join('\\n');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
return [{ json: {
  subject: 'StepSales Tagesbericht ' + w.label,
  text: text,
  telegram_text: esc(text.slice(0, 3900)),
  mail_to: cfg.alarm_email || cfg.absender_adresse || '',
  telegram_chat: cfg.telegram_chat_id || '',
} }];`
    }
  },
  output: [{ json: { subject: 'StepSales Tagesbericht', text: 'Text', telegram_text: 'Text', mail_to: 'owner@example.com', telegram_chat: '-100' } }]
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

const note = sticky('## StepSales – Tagesbericht (#64)\nMo–Fr 07:30 (Europe/Berlin): Kennzahlen des Vortags (montags Fr–So) aus Airtable – Anrufe, Ergebnisse, Ø Gesprächsdauer, Angebote, Zahlungen, Fehler – per Telegram (Config.telegram_chat_id) und E-Mail (Config.alarm_email).\nTestdaten werden getrennt gezählt. Liest nur, schreibt nichts. Issue-Stand meldet die tägliche Prüfung (Claude).', [daily, buildReport], { color: 4 });

export default workflow('stepsales-tagesbericht', 'StepSales – Tagesbericht')
  .add(daily)
  .to(reportWindow.to(loadConfig.to(findCalls.to(findOffers.to(findPayments.to(findErrors.to(buildReport.to(sendMail.to(hasTelegram
    .onTrue(sendTelegram))))))))))
  .add(note);
