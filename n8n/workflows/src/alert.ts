import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Alert“ (#64, ADR-0019). Nur Quelltext, in n8n noch nicht angelegt.
// Sammelt alle 10 Min. Fehler aus Fehler-Log, Follow-ups, Anrufe und Config, schreibt fehlende
// Einträge ins Fehler-Log und meldet neue error/critical per E-Mail und Telegram (eine Nachricht je Lauf).
// #536: prüft dabei das Lebenszeichen des Dispatchers (Config.dispatcher_last_run).
// #223: macht aus einem erreichten Kostendeckel des Lead-Abrufs eine eigene Meldung je Lead-Regel und Monat.
// „Alert gesendet“ wird über die Datensatz-ID gesetzt, nicht über Kurztext: „Planung melden“ legt je Lauf eine neue Zeile mit
// gleichem Kurztext an. Über Kurztext träfe n8n nur die erste (die neue käme alle 10 Min.) oder auch nie gemeldete Zeilen.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const every10min = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Every 10 min', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '*/10 * * * *' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert', 'Beschreibung'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'dial_enabled', 'Wert': 'true' } }]
});

const findLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find recent log', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, returnAll: true, filterByFormula: "OR(AND(NOT({Alert gesendet}), NOT({Erledigt}), OR({Stufe}='error', {Stufe}='critical')), IS_AFTER(LAST_MODIFIED_TIME(), DATEADD(NOW(), -3, 'days')), AND(FIND('Kostendeckel ', {Kurztext}) = 1, IS_AFTER({Zeit}, DATEADD(NOW(), -32, 'days'))))", options: { fields: ['Kurztext', 'Zeit', 'Stufe', 'Quelle', 'Workflow', 'Meldung', 'Lead-ID', 'Call-ID', 'Alert gesendet', 'Erledigt', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findFailedMails = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find failed mails', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FU, returnAll: true, filterByFormula: "AND({Status}='failed', FIND('mail_failed', {Fehler}), IS_AFTER(LAST_MODIFIED_TIME(), DATEADD(NOW(), -1, 'days')))", options: { fields: ['FU-ID', 'Fehler', 'Lead', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findStaleCalls = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find calls without result', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: "AND(OR(AND({Ergebnis}='failed', OR(FIND('vom Ergebnisabgleich gesetzt', {Zusammenfassung}), FIND('von LiveKit-Ereignisse gesetzt', {Zusammenfassung}))), AND({Ergebnis}='no_answer', FIND('Agentin blieb stumm', {Zusammenfassung}) = 1)), IS_AFTER(LAST_MODIFIED_TIME(), DATEADD(NOW(), -1, 'days')))", options: { fields: ['Call-ID', 'Start', 'Lead', 'Ergebnis', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const collect = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Collect alerts',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const now = DateTime.now().toUTC().toISO();
const cfg = {};
rows('Load config').forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = r; });
const log = rows('Find recent log');
const known = new Set(log.map((r) => r['Kurztext']));
const derived = [];
const val = (k) => String((cfg[k] && cfg[k]['Wert']) || '').trim();
const add = (e) => { if (!known.has(e['Kurztext'])) { known.add(e['Kurztext']); derived.push(Object.assign({ 'Zeit': now, 'Quelle': 'n8n', 'Testdaten': false }, e)); } };
// Kill-Switch vom Fehler-Stopp ausgelöst
const sw = cfg.dial_enabled;
if (sw && String(sw['Wert'] || '').trim() === 'false') {
  const desc = String(sw['Beschreibung'] || '');
  const m = desc.match(/AUTO-STOP ([0-9.]+ [0-9]{1,2}:[0-9]{2})/);
  if (m) add({ 'Kurztext': 'Kill-Switch ausgelöst · ' + m[1], 'Stufe': 'critical', 'Workflow': 'StepSales – Fehler-Stopp', 'Meldung': desc.slice(desc.indexOf('AUTO-STOP'), desc.indexOf('AUTO-STOP') + 450) });
}
// #536: Lebenszeichen des Dispatchers (Config.dispatcher_last_run, geschrieben bei jedem Lauf vor dem Gate).
// Geprüft wird nur, wenn gewählt werden soll: dial_enabled = true, Anruftag (Mo–Fr laut call_days, kein Sperrtag)
// und Anrufzeit, soweit der Takt des Dispatchers sie abdeckt (Cron */2 8-17 * * 1-5 = 08:00 bis 18:00 Uhr;
// test_n8n_alert.py hält beide Dateien zusammen). Die ersten HEARTBEAT_MAX_MINUTES nach Beginn zählen nicht.
// Älter als HEARTBEAT_MAX_MINUTES, leer oder nicht lesbar → error, ein Eintrag je Tag.
// Fehlt der Schlüssel ganz, kann der Dispatcher nichts schreiben: Hinweis (warn) im Fehler-Log, keine Nachricht.
const HEARTBEAT_MAX_MINUTES = 10;
const DISPATCHER_SCHEDULE = ['08:00', '18:00'];
if (sw && String(sw['Wert'] || '').trim() === 'true') {
  const zoned = DateTime.now().setZone(val('timezone') || 'Europe/Berlin');
  const local = zoned.isValid ? zoned : DateTime.now().setZone('Europe/Berlin');
  // Eine Uhrzeit, die keine ist (z. B. „abc“), darf diesen Lauf nicht abbrechen: sonst käme gar kein Alert mehr.
  // Dann gilt der Standard des Dispatchers; dessen Gate bricht bei so einem Wert selbst ab (Fehler-Stopp).
  const at = (s, d) => { const m = /^([01]?\\d|2[0-3]):([0-5]\\d)$/.exec(String(s).trim()) || /^(\\d\\d):(\\d\\d)$/.exec(d); return local.set({ hour: Number(m[1]), minute: Number(m[2]), second: 0, millisecond: 0 }); };
  const callDays = (val('call_days') || '1,2,3,4,5').split(',').map((x) => Number(x.trim())).filter((x) => x >= 1 && x <= 5);
  const blocked = val('sperrtage').split(/[\\s,;]+/).filter(Boolean);
  const from = DateTime.max(at(val('call_window_start'), '09:00'), at(DISPATCHER_SCHEDULE[0], '08:00')).plus({ minutes: HEARTBEAT_MAX_MINUTES });
  const to = DateTime.min(at(val('call_window_end'), '17:00'), at(DISPATCHER_SCHEDULE[1], '18:00'));
  if (callDays.includes(local.weekday) && !blocked.includes(local.toISODate()) && local >= from && local <= to) {
    const hb = cfg.dispatcher_last_run;
    const last = DateTime.fromISO(String((hb && hb['Wert']) || '').trim());
    const age = last.isValid ? Math.floor(local.diff(last).as('minutes')) : null;
    const todo = ' In n8n prüfen: Ist „StepSales – Dispatcher“ aktiv, was zeigen die letzten Ausführungen? Runbook kill-switch.md, Abschnitt „Dispatcher läuft nicht“.';
    if (!hb) add({ 'Kurztext': 'Dispatcher-Lebenszeichen nicht eingerichtet', 'Stufe': 'warn', 'Workflow': 'StepSales – Dispatcher', 'Meldung': 'Config.dispatcher_last_run fehlt. Ohne den Schlüssel schreibt der Dispatcher kein Lebenszeichen, und ein Dispatcher, der nicht läuft, fällt nicht auf. Schlüssel in Config anlegen (Wert leer).' });
    else if (age === null) add({ 'Kurztext': 'Dispatcher läuft nicht · ' + local.toISODate(), 'Stufe': 'error', 'Workflow': 'StepSales – Dispatcher', 'Meldung': 'Kein lesbares Lebenszeichen in Config.dispatcher_last_run, obwohl gewählt werden soll (dial_enabled = true, Anrufzeit).' + todo });
    else if (age > HEARTBEAT_MAX_MINUTES) add({ 'Kurztext': 'Dispatcher läuft nicht · ' + local.toISODate(), 'Stufe': 'error', 'Workflow': 'StepSales – Dispatcher', 'Meldung': 'Letztes Lebenszeichen ' + last.setZone(local.zoneName).toFormat('dd.MM.yyyy HH:mm') + ' Uhr, vor ' + age + ' Min. (erwartet alle 2 Min., gemeldet ab ' + HEARTBEAT_MAX_MINUTES + ' Min.), obwohl gewählt werden soll.' + todo });
  }
}
// Mail-Fehler (Gmail) aus „Mail senden“
rows('Find failed mails').forEach((f) => add({ 'Kurztext': 'Mail fehlgeschlagen · ' + f['FU-ID'], 'Stufe': 'error', 'Workflow': 'StepSales – Mail senden', 'Meldung': String(f['Fehler'] || '').slice(0, 450), 'Lead-ID': (f['Lead'] || [])[0] || '', 'Testdaten': f['Testdaten'] === true }));
// #669: no_answer aus dieser Abfrage = der Agent meldet selbst, dass die Agentin einem Anrufer nichts gesagt hat. Der Lead bleibt unberührt.
rows('Find calls without result').filter((c) => c['Ergebnis'] === 'no_answer').forEach((c) => add({ 'Kurztext': 'Agentin stumm · ' + c['Call-ID'], 'Stufe': 'error', 'Workflow': 'Agent stepsales-inbound', 'Meldung': 'Eingehender Anruf: Die Agentin hat nichts gesagt, der Anrufer hat aufgelegt. Lead unverändert. Agent-Logs prüfen.', 'Lead-ID': (c['Lead'] || [])[0] || '', 'Call-ID': c['Call-ID'] || '', 'Testdaten': c['Testdaten'] === true }));
// Anruf ohne Ergebnis (vom Ergebnisabgleich auf failed gesetzt)
rows('Find calls without result').filter((c) => c['Ergebnis'] !== 'no_answer').forEach((c) => add({ 'Kurztext': 'Anruf ohne Ergebnis · ' + c['Call-ID'], 'Stufe': 'error', 'Workflow': 'StepSales – Ergebnisabgleich / LiveKit-Ereignisse', 'Meldung': 'Agent hat kein Ergebnis gemeldet; Lead zur Prüfung gesperrt.', 'Lead-ID': (c['Lead'] || [])[0] || '', 'Call-ID': c['Call-ID'] || '', 'Testdaten': c['Testdaten'] === true }));
// #223: Kostendeckel des Lead-Abrufs. „Lead-Quellen (TheirStack)“ schreibt jede gestoppte Regel als Zeile
// „- <Regel>: <Kennung>“ ins Fehler-Log (error; in der Übersicht eines Laufs warn). Beides liest „Find recent log“ schon.
// Daraus wird ein eigener Eintrag je Lead-Regel und Monat (Europe/Berlin, wie der Monatsdeckel). Eine Zeile, die nur
// Kostendeckel nennt, wird nicht zusätzlich gemeldet, sondern abgehakt; andere Gründe darin bleiben in der alten Meldung.
const CAP_WORKFLOW = 'StepSales – Lead-Quellen (TheirStack)';
const CAPS = {
  monatsdeckel_erreicht: ['Kostendeckel erreicht', 'Der Kostendeckel je Monat ist erreicht. Diese Lead-Regel holt bis zum Monatsende keine neuen Anzeigen, außer der Deckel wird erhöht (Airtable, Lead-Regeln).'],
  laufdeckel_zu_klein: ['Kostendeckel zu niedrig', 'Der Kostendeckel je Lauf reicht nicht für eine einzige Anzeige. Diese Lead-Regel holt nichts, bis der Deckel erhöht wird (Airtable, Lead-Regeln).'],
};
const capOnly = new Set();
log.filter((r) => r['Workflow'] === CAP_WORKFLOW && r['Erledigt'] !== true).forEach((r) => {
  // Monat des Starts aus der Lauf-Kennung (ts-JJJJMMTT-…, Berliner Zeit): Die Übersicht entsteht erst am Ende des Laufs,
  // über Mitternacht am Monatsende also im Folgemonat. Ohne Kennung gilt die Zeit der Zeile.
  const run = /Lauf ts-([0-9]{4})([0-9]{2})[0-9]{2}-/.exec(String(r['Meldung'] || ''));
  const at = DateTime.fromISO(String(r['Zeit'] || ''));
  const month = run ? run[1] + '-' + run[2] : (at.isValid ? at : DateTime.now()).setZone('Europe/Berlin').toFormat('yyyy-MM');
  const all = String(r['Meldung'] || '').split('\\n');
  const rest = all.filter((line) => {
    const m = /^- (.+): ([a-z_]+)$/.exec(line.trim());
    const cap = m && Object.prototype.hasOwnProperty.call(CAPS, m[2]) ? CAPS[m[2]] : null;
    if (!cap) return true;
    add({ 'Kurztext': cap[0] + ' · ' + m[1] + ' · ' + month, 'Stufe': 'error', 'Workflow': CAP_WORKFLOW, 'Meldung': cap[1], 'Testdaten': r['Testdaten'] === true });
    return false;
  });
  if (rest.length === all.length) return;
  r['Meldung'] = rest.join('\\n');
  if (!rest.some((line) => line.trim().indexOf('- ') === 0)) capOnly.add(r.id);
});
const open = log.filter((r) => ['error', 'critical'].includes(r['Stufe']) && r['Alert gesendet'] !== true && r['Erledigt'] !== true);
const pending = open.filter((r) => !capOnly.has(r.id));
const seen = open.filter((r) => capOnly.has(r.id)).map((r) => r.id);
const alerts = pending.map((r) => ({ 'Kurztext': r['Kurztext'], 'Stufe': r['Stufe'], 'Workflow': r['Workflow'] || '', 'Meldung': r['Meldung'] || '', 'Testdaten': r['Testdaten'] === true }))
  .concat(derived.filter((d) => ['error', 'critical'].includes(d['Stufe'])));
const max = Math.max(1, Math.min(50, Number((cfg.alert_max_items && cfg.alert_max_items['Wert']) || 20)));
if (!alerts.length && !derived.length && !seen.length) return [];
const critical = alerts.filter((a) => a['Stufe'] === 'critical').length;
const lines = alerts.slice(0, max).map((a) => (a['Stufe'] === 'critical' ? '🔴 ' : '🟠 ') + (a['Testdaten'] ? '[TEST] ' : '') + a['Kurztext'] + (a['Meldung'] ? ' – ' + String(a['Meldung']).replace(/\\s+/g, ' ').slice(0, 200) : ''));
if (alerts.length > max) lines.push('… und ' + (alerts.length - max) + ' weitere im Fehler-Log.');
const subject = 'StepSales: ' + alerts.length + ' Fehler' + (critical ? ' (' + critical + ' kritisch)' : '');
const text = subject + '\\n\\n' + lines.join('\\n') + '\\n\\nDashboard: ' + (val('dashboard_url') || 'https://vc.activi.io');
// Telegram parst den Text als HTML: <, > und & aus Fehlermeldungen würden die Nachricht sonst zum Scheitern bringen
const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
return [{ json: {
  send: alerts.length > 0,
  mail_to: val('alarm_email') || val('absender_adresse'),
  telegram_chat: val('telegram_chat_id'),
  subject: subject,
  text: text,
  telegram_text: esc(text.slice(0, 3900)),
  derived: derived,
  alerted: alerts.map((a) => a['Kurztext']),
  mark_ids: pending.map((r) => r.id),
  seen_ids: seen,
} }];`
    }
  },
  output: [{ json: { send: true, mail_to: 'owner@example.com', telegram_chat: '', subject: 'StepSales: 1 Fehler', text: 'Text', derived: [], alerted: ['x'], mark_ids: ['recLOG00000000001'], seen_ids: [] } }]
});

const writeDerivedPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Derived log payload', parameters: { mode: 'runOnceForAllItems', jsCode: `const d = $('Collect alerts').first().json.derived || [];
return d.length ? d.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasDerived = ifElse({
  version: 2.2,
  config: { name: 'New log entries?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._skip === true }}'), operator: { type: 'boolean', operation: 'false', singleValue: true } }], combinator: 'and' } } }
});

const writeDerived = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Write new log entries', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const needSend = ifElse({
  version: 2.2,
  config: { name: 'Anything to send?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Collect alerts').first().json.send }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const sendMail = node({
  type: 'n8n-nodes-base.gmail',
  version: 2.2,
  config: {
    name: 'Send alert mail',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'message', operation: 'send', authentication: 'oAuth2',
      sendTo: expr("{{ $('Collect alerts').first().json.mail_to }}"),
      subject: expr("{{ $('Collect alerts').first().json.subject }}"),
      emailType: 'text',
      message: expr("{{ $('Collect alerts').first().json.text }}"),
      options: { appendAttribution: false }
    },
    credentials: { gmailOAuth2: newCredential('StepSales Gmail') }
  },
  output: [{ json: { id: '18c0000000000000' } }]
});

const hasTelegram = ifElse({
  version: 2.2,
  config: { name: 'Telegram configured?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Collect alerts').first().json.telegram_chat }}"), operator: { type: 'string', operation: 'notEmpty', singleValue: true } }], combinator: 'and' } } }
});

const sendTelegram = node({
  type: 'n8n-nodes-base.telegram',
  version: 1.2,
  config: {
    name: 'Send alert Telegram',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'message', operation: 'sendMessage',
      chatId: expr("{{ $('Collect alerts').first().json.telegram_chat }}"),
      text: expr("{{ $('Collect alerts').first().json.telegram_text }}"),
      additionalFields: { appendAttribution: false, parse_mode: 'HTML' }
    },
    credentials: { telegramApi: newCredential('StepSales Alerts (Telegram)') }
  },
  output: [{ json: { ok: true } }]
});

const markPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Mark sent payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const ok = (name) => { try { const j = $(name).first().json; return !!j && !j.error; } catch (e) { return false; } };
const c = $('Collect alerts').first().json;
const mark = (ids) => [...new Set(ids)].filter(Boolean).map((id) => ({ json: { id: id, 'Alert gesendet': true } }));
// Nichts zu senden: nur Kostendeckel-Zeilen abhaken, deren Fall diesen Monat schon gemeldet ist (#223).
if (!c.send) return mark(c.seen_ids);
const mailOk = ok('Send alert mail');
const tgOk = $('Send alert Telegram').isExecuted ? ok('Send alert Telegram') : false;
if (!mailOk && !tgOk) throw new Error('Alert weder per Mail noch per Telegram gesendet');
// Nur Zeilen, die in dieser Nachricht standen: gelesene über ihre ID, neue über die ID aus „Write new log entries“.
const sent = new Set(c.alerted);
const written = $('Write new log entries').isExecuted ? $('Write new log entries').all().map((i) => i.json).filter((j) => sent.has((j.fields || j)['Kurztext'])).map((j) => j.id) : [];
return mark(c.mark_ids.concat(written, c.seen_ids));`
    }
  },
  output: [{ json: { id: 'recLOG00000000001', 'Alert gesendet': true } }]
});

const markSent = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Mark alerts sent', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: ID_MATCH, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const note = sticky('## StepSales – Alert (#64)\nAlle 10 Min.: neue Fehler sammeln (Fehler-Log error/critical ohne „Alert gesendet“, Kill-Switch-AUTO-STOP, Lebenszeichen des Dispatchers älter als 10 Min. in der Anrufzeit bei dial_enabled = true (#536), erreichter Kostendeckel des Lead-Abrufs einmal je Lead-Regel und Monat (#223), Gmail-Fehler aus Follow-ups, Anrufe ohne Ergebnis, eingehende Anrufe mit stummer Agentin (#669)), fehlende Einträge ins Fehler-Log schreiben, eine Nachricht per E-Mail (Config.alarm_email) und Telegram (Config.telegram_chat_id, Credential „StepSales Alerts (Telegram)“).\nErst nach erfolgreichem Versand „Alert gesendet“ = an; sonst nächster Lauf erneut.', [every10min, collect], { color: 3 });

const sendBranch = needSend
  .onTrue(sendMail.to(hasTelegram
    .onTrue(sendTelegram.to(markPayload.to(markSent)))
    .onFalse(markPayload)))
  .onFalse(markPayload);

export default workflow('stepsales-alert', 'StepSales – Alert')
  .add(every10min)
  .to(loadConfig.to(findLog.to(findFailedMails.to(findStaleCalls.to(collect.to(writeDerivedPayload.to(hasDerived
    .onTrue(writeDerived.to(sendBranch))
    .onFalse(sendBranch))))))))
  .add(note);
