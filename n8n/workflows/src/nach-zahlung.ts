import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Nach Zahlung“ (#62, ADR-0018).
// Teil 1 (alle 10 Min.): bezahlte Zahlungen → Einreichung anlegen, Formular-Link mailen, nach
// Config.onboarding_reminder_days erinnern, nach Config.onboarding_warn_days ins Fehler-Log;
// Einreichung „veröffentlicht“ (Team, von Hand) → Lead fulfilled + Bestätigungsmail.
// Teil 2 (Formular): Kunde öffnet Link mit ?token=…, Fragen kommen aus der Abfrageliste,
// Antworten landen in der Einreichung, Telegram-Aufgabe an das Team.
// #523 (M18): Was vorher still blieb, steht jetzt im Fehler-Log: Einladung/Erinnerung/Bestätigung blockiert oder
// ohne Lead, „eingereicht“ nach Config.onboarding_publish_warn_days noch nicht veröffentlicht, Telegram-Aufgabe gescheitert.
// In n8n: WTifjEUpn48261mn (inaktiv, Zeitzone Europe/Berlin). Code-Nodes: kein require() – n8n verbietet Module.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_ZAHLUNGEN = { __rl: true, mode: 'id', value: 'tbltUaSlEoArrQpgW', cachedResultName: 'Zahlungen' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
const T_EINR = { __rl: true, mode: 'id', value: 'tblSsyBF6mAQkjGiY', cachedResultName: 'Einreichungen' };
const T_FRAGEN = { __rl: true, mode: 'id', value: 'tblqlb06TtNLtURqr', cachedResultName: 'Abfrageliste' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const MAIL_WF = { __rl: true, mode: 'id', value: '9uPWJkD0fqWwTC2R', cachedResultName: 'StepSales – Mail senden' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const TG = { telegramApi: newCredential('StepSales Alerts (Telegram)') };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const BY_ID = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const BY_KURZ = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const NOT_SKIP = { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json._skip === true }}'), operator: { type: 'boolean', operation: 'false', singleValue: true } }], combinator: 'and' } };

// ---------- Teil 1: Planer ----------

const every10min = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Every 10 min', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '*/10 * * * *' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'onboarding_reminder_days', 'Wert': '3' } }]
});

const findPaid = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find paid payments', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: "{Status}='paid'", options: { fields: ['Zahlungs-Ref', 'Lead', 'Testdaten', 'Bezahlt am'] } }, credentials: AT },
  output: [{ json: {} }]
});

const findSubs = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find submissions', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_EINR, returnAll: true, options: { fields: ['Token', 'Status', 'Lead', 'Zahlung', 'Eingeladen am', 'Erinnert am', 'Eingereicht am', 'Bestätigt am', 'Testdaten'] } }, credentials: AT },
  output: [{ json: {} }]
});

const findLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find paid leads', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: "OR({Status}='paid', {Status}='onboarding_pending')", options: { fields: ['Firma', 'Ansprechpartner', 'E-Mail', 'Status', 'DNC', 'Testdaten'] } }, credentials: AT },
  output: [{ json: {} }]
});

const findPayMails = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find payment mails', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FU, returnAll: true, filterByFormula: "AND({Stufe}='payment_link', {Status}='sent')", options: { fields: ['Empfänger', 'Lead', 'Gesendet am'] } }, credentials: AT },
  output: [{ json: {} }]
});

const findQuestions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find questions', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FRAGEN, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Frage', 'Platzhalter'] } }, credentials: AT },
  output: [{ json: {} }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Plan',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const now = DateTime.now().toUTC();
const cfg = {};
rows('Load config').forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const num = (k, d) => { const n = Number(cfg[k]); return Number.isFinite(n) && n > 0 ? n : d; };
const remindDays = num('onboarding_reminder_days', 3);
const warnDays = num('onboarding_warn_days', 7);
const publishWarnDays = num('onboarding_publish_warn_days', 2);
const WF = 'StepSales – Nach Zahlung';
const formUrl = cfg.angaben_form_url || 'https://n8n.activi.io/form/stepsales-angaben';
const placeholder = rows('Find questions').some((q) => q['Platzhalter'] === true);
const leads = {};
rows('Find paid leads').forEach((l) => { leads[l.id] = l; });
const payMail = {};
rows('Find payment mails').sort((a, b) => String(a['Gesendet am'] || '').localeCompare(String(b['Gesendet am'] || ''))).forEach((f) => { (f['Lead'] || []).forEach((l) => { if (f['Empfänger']) payMail[l] = f['Empfänger']; }); });
const subs = rows('Find submissions');
const subByPay = {};
subs.forEach((s) => { (s['Zahlung'] || []).forEach((p) => { subByPay[p] = s; }); });
const creates = [];
const mails = [];
const logs = [];
const leadSet = {};
rows('Find paid payments').forEach((p) => {
  if (subByPay[p.id]) return;
  const leadId = (p['Lead'] || [])[0];
  if (!leadId) return;
  creates.push({ 'Status': 'offen', 'Lead': [leadId], 'Zahlung': [p.id], 'Testdaten': p['Testdaten'] === true });
  leadSet[leadId] = 'onboarding_pending';
});
const ageDays = (iso) => iso ? now.diff(DateTime.fromISO(iso), 'days').days : 0;
subs.forEach((s) => {
  if (!/^[a-f0-9]{16,64}$/.test(String(s['Token'] || ''))) return; // von Hand angelegt ohne Token: nicht anfassen
  const leadId = (s['Lead'] || [])[0];
  const lead = leads[leadId];
  const test = s['Testdaten'] === true;
  const to = (lead && (payMail[leadId] || lead['E-Mail'])) || '';
  const label = (lead && lead['Firma']) || leadId || s.id;
  const base = { sub_id: s.id, lead_id: leadId || '', empfaenger: to, angebot_id: '', _test: test };
  if (s['Status'] === 'offen') {
    if (!s['Eingeladen am']) {
      if (placeholder && !test) {
        logs.push({ 'Kurztext': 'Formular nicht freigegeben · ' + s.id, 'Stufe': 'warn', 'Workflow': 'StepSales – Nach Zahlung', 'Meldung': 'Abfrageliste enthält noch Platzhalter-Fragen; Einladung an ' + label + ' zurückgehalten (#72).', 'Lead-ID': leadId || '', 'Testdaten': false });
        return;
      }
      if (!lead) {
        // #523 (M18): bezahlt, aber der Lead steht nicht (mehr) auf paid/onboarding_pending: Einladung geht nie raus.
        logs.push({ 'Kurztext': 'Einladung nicht möglich · ' + s.id, 'Stufe': 'warn', 'Workflow': WF, 'Meldung': 'Bezahlt, aber der Lead zur Einreichung fehlt oder steht nicht auf paid/onboarding_pending. Der Formular-Link wurde nicht verschickt. Bitte Lead prüfen.', 'Lead-ID': leadId || '', 'Testdaten': test });
        return;
      }
      mails.push(Object.assign({}, base, { zweck: 'post_sale_request', fu_id: 'post_sale:' + s['Token'], vars: { link: formUrl + '?token=' + s['Token'] }, _set: { 'Eingeladen am': now.toISO() } }));
      if (lead['Status'] === 'paid') leadSet[leadId] = 'onboarding_pending';
      return;
    }
    const age = ageDays(s['Eingeladen am']);
    if (age >= remindDays && !s['Erinnert am'] && lead) {
      mails.push(Object.assign({}, base, { zweck: 'post_sale_request', fu_id: 'post_sale:' + s['Token'] + ':reminder', vars: { link: formUrl + '?token=' + s['Token'] }, _set: { 'Erinnert am': now.toISO() } }));
    }
    if (age >= warnDays) {
      logs.push({ 'Kurztext': 'Angaben fehlen · ' + s.id, 'Stufe': 'warn', 'Workflow': 'StepSales – Nach Zahlung', 'Meldung': label + ' hat das Formular seit ' + Math.floor(age) + ' Tagen nicht ausgefüllt. Bitte anrufen.', 'Lead-ID': leadId || '', 'Testdaten': test });
    }
    return;
  }
  if (s['Status'] === 'eingereicht') {
    // #523 (M18): Angaben liegen vor, aber niemand setzt „veröffentlicht“. Ohne Datum zählt die Einladung.
    const waited = ageDays(s['Eingereicht am'] || s['Eingeladen am']);
    if (waited >= publishWarnDays) {
      logs.push({ 'Kurztext': 'Veröffentlichung offen · ' + s.id, 'Stufe': 'warn', 'Workflow': WF, 'Meldung': label + ' hat die Angaben vor ' + Math.floor(waited) + ' Tagen eingereicht; der Status steht noch auf „eingereicht“. Anzeige veröffentlichen und Status auf „veröffentlicht“ setzen.', 'Lead-ID': leadId || '', 'Testdaten': test });
    }
    return;
  }
  if (s['Status'] === 'veröffentlicht' && !s['Bestätigt am']) {
    if (!lead) {
      logs.push({ 'Kurztext': 'Bestätigung nicht möglich · ' + s.id, 'Stufe': 'warn', 'Workflow': WF, 'Meldung': 'Einreichung ist „veröffentlicht“, aber der Lead fehlt oder steht nicht auf paid/onboarding_pending. Bestätigungsmail und Status fulfilled wurden nicht gesetzt. Bitte Lead prüfen.', 'Lead-ID': leadId || '', 'Testdaten': test });
      return;
    }
    mails.push(Object.assign({}, base, { zweck: 'published_confirmation', fu_id: 'published:' + s['Token'], vars: {}, _set: { 'Bestätigt am': now.toISO() }, _lead_status: 'fulfilled' }));
  }
});
return [{ json: { creates: creates, mails: mails, logs: logs.map((l) => Object.assign({ 'Zeit': now.toISO(), 'Quelle': 'n8n' }, l)), lead_updates: Object.keys(leadSet).map((id) => ({ id: id, 'Status': leadSet[id] })) } }];`
    }
  },
  output: [{ json: { creates: [], mails: [], logs: [], lead_updates: [] } }]
});

const createPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Create payload', parameters: { mode: 'runOnceForAllItems', jsCode: `const c = $('Plan').first().json.creates || [];
return c.length ? c.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasCreates = ifElse({ version: 2.2, config: { name: 'New submissions?', parameters: NOT_SKIP } });

// Das Token der Einreichung ist der Schlüssel zum Formular. Es kommt aus dem Crypto-Node (Zufallsbytes des
// Servers, 32 Hex-Zeichen), nicht aus dem Code-Node: Dort gibt es in n8n kein globalThis.crypto; der Planer
// brach deshalb am 2026-12-17 bei der ersten Zahlung ohne Einreichung ab (Ausführung 186995, #62).
const genToken = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: { name: 'Generate token', parameters: { action: 'generate', encodingType: 'hex', stringLength: 32, dataPropertyName: 'Token' } },
  output: [{ json: { Token: 'a'.repeat(32), Status: 'offen' } }]
});

const createSubs = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Create submissions', parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_EINR, columns: AUTO, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recEINR0000000001' } }]
});

const mailPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Mail payload', parameters: { mode: 'runOnceForAllItems', jsCode: `const m = $('Plan').first().json.mails || [];
return m.length ? m.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasMails = ifElse({ version: 2.2, config: { name: 'Mails to send?', parameters: NOT_SKIP } });

const sendMail = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: { name: 'Send mail', onError: 'continueRegularOutput', parameters: { source: 'database', workflowId: MAIL_WF, mode: 'each', options: { waitForSubWorkflow: true } } },
  output: [{ json: { ok: true, data: { fu_id: 'post_sale:abc', status: 'sent' } } }]
});

const markPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Mark payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const reqs = $('Plan').first().json.mails || [];
const res = $input.all().map((i) => i.json || {});
const subs = [];
const leads = [];
const logs = [];
const now = DateTime.now().toUTC().toISO();
const NAMES = { post_sale_request: 'Einladung', published_confirmation: 'Bestätigung' };
reqs.forEach((r, i) => {
  const out = res[i] || {};
  if (out.ok !== true) {
    // #523 (M18): Mail blockiert oder gescheitert (z. B. invalid_email, lead_dnc, test_mode, template_missing).
    // Vorher blieb das still, und der Planer versuchte es alle 10 Minuten erneut. Nur Code und IDs (Regel 17).
    const code = String((out.error && out.error.code) || (out.error ? 'mail_failed' : 'keine_antwort')).replace(/[^A-Za-z0-9_]/g, '').slice(0, 60) || 'unbekannt';
    const what = (NAMES[r.zweck] || 'Mail') + (String(r.fu_id || '').endsWith(':reminder') ? ' (Erinnerung)' : '');
    logs.push({ 'Kurztext': what + ' blockiert · ' + r.sub_id, 'Zeit': now, 'Quelle': 'n8n', 'Stufe': 'warn', 'Workflow': 'StepSales – Nach Zahlung', 'Meldung': what + ' nach Zahlung nicht verschickt (' + code + '). Der Planer versucht es weiter; bitte Ursache beheben.', 'Lead-ID': r.lead_id || '', 'Testdaten': r._test === true });
    return;
  }
  subs.push(Object.assign({ id: r.sub_id }, r._set));
  if (r._lead_status && r.lead_id) leads.push({ id: r.lead_id, 'Status': r._lead_status });
});
const lu = ($('Plan').first().json.lead_updates || []).concat(leads);
return [{ json: { subs: subs, leads: lu, logs: logs } }];`
    }
  },
  output: [{ json: { subs: [], leads: [], logs: [] } }]
});

const subUpdPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Submission updates', parameters: { mode: 'runOnceForAllItems', jsCode: `let s = [];
try { s = $('Mark payload').first().json.subs || []; } catch (e) { s = []; }
return s.length ? s.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasSubUpd = ifElse({ version: 2.2, config: { name: 'Submissions to update?', parameters: NOT_SKIP } });

const updSubs = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Update submissions', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_EINR, columns: BY_ID, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recEINR0000000001' } }]
});

const leadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lead updates', parameters: { mode: 'runOnceForAllItems', jsCode: `let l = $('Plan').first().json.lead_updates || [];
try { l = $('Mark payload').first().json.leads || l; } catch (e) { /* keine Mails in diesem Lauf */ }
const seen = {};
l.forEach((u) => { if (!seen[u.id] || u['Status'] === 'fulfilled') seen[u.id] = u; });
const out = Object.keys(seen).map((k) => seen[k]);
return out.length ? out.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasLeadUpd = ifElse({ version: 2.2, config: { name: 'Leads to update?', parameters: NOT_SKIP } });

const updLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Update leads', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: BY_ID, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const logPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Log payload', parameters: { mode: 'runOnceForAllItems', jsCode: `let l = $('Plan').first().json.logs || [];
try { l = l.concat($('Mark payload').first().json.logs || []); } catch (e) { /* keine Mails in diesem Lauf */ }
return l.length ? l.map((e) => ({ json: e })) : [{ json: { _skip: true } }];` } },
  output: [{ json: { _skip: true } }]
});

const hasLogs = ifElse({ version: 2.2, config: { name: 'Warnings?', parameters: NOT_SKIP } });

const writeLogs = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Write warnings', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: BY_KURZ, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

// ---------- Teil 2: Formular ----------

const formStart = trigger({
  type: 'n8n-nodes-base.formTrigger',
  version: 2.6,
  config: {
    name: 'Form start',
    parameters: {
      formTitle: 'Angaben für Ihre Stellenanzeige',
      formDescription: 'Vielen Dank für Ihre Bestellung bei StepSales. Auf der nächsten Seite fragen wir die Angaben ab, die wir für die Veröffentlichung brauchen (ca. 5 Minuten).',
      formFields: { values: [{ fieldType: 'hiddenField', fieldName: 'token' }] },
      options: { path: 'stepsales-angaben', buttonLabel: 'Weiter', appendAttribution: false, ignoreBots: true }
    }
  },
  output: [{ json: { token: 'abc123', submittedAt: '2026-12-03T10:00:00+01:00', formMode: 'production' } }]
});

const formConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Form: load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'telegram_chat_id', 'Wert': '-100123' } }]
});

const formSub = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Form: find submission', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_EINR, returnAll: true, filterByFormula: expr("{Token}='{{ String($('Form start').first().json.token || '').replace(/[^a-f0-9]/g, '').slice(0, 64) || 'none' }}'"), options: { fields: ['Token', 'Status', 'Lead', 'Testdaten'] } }, credentials: AT },
  output: [{ json: { id: 'recEINR0000000001', Token: 'abc123', Status: 'offen', Lead: ['recTESTLEAD000001'], Testdaten: true } }]
});

const formQuestions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Form: find questions', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FRAGEN, returnAll: true, filterByFormula: '{Aktiv}', sort: { property: [{ field: 'Reihenfolge', direction: 'asc' }] }, options: { fields: ['Frage', 'Reihenfolge', 'Typ', 'Pflicht', 'Hilfetext', 'Auswahloptionen', 'Platzhalter'] } }, credentials: AT },
  output: [{ json: { id: 'recQ00000000001', Frage: 'Stellentitel', Reihenfolge: 10, Typ: 'text_kurz', Pflicht: true } }]
});

const buildForm = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build form',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const token = String($('Form start').first().json.token || '').replace(/[^a-f0-9]/g, '');
const sub = rows('Form: find submission').find((s) => s['Token'] === token);
const fail = (msg) => [{ json: { ok: false, message: msg } }];
// #232 (N6): dieselbe Mindestlänge wie im Planer. Ein kurzes, von Hand angelegtes Token öffnet nichts.
if (!/^[a-f0-9]{16,64}$/.test(token) || !sub) return fail('Dieser Link ist ungültig. Bitte nutzen Sie den Link aus unserer E-Mail oder antworten Sie direkt auf die Mail.');
if (sub['Status'] !== 'offen') return fail('Ihre Angaben liegen uns bereits vor. Vielen Dank! Für Änderungen antworten Sie bitte auf unsere E-Mail.');
const qs = rows('Form: find questions').sort((a, b) => (Number(a['Reihenfolge']) || 0) - (Number(b['Reihenfolge']) || 0));
if (!qs.length) return fail('Das Formular ist gerade nicht verfügbar. Bitte antworten Sie auf unsere E-Mail.');
if (sub['Testdaten'] !== true && qs.some((q) => q['Platzhalter'] === true)) return fail('Das Formular ist gerade nicht verfügbar. Bitte antworten Sie auf unsere E-Mail.');
const types = { text_kurz: 'text', text_lang: 'textarea', datei: 'file', auswahl: 'dropdown', ja_nein: 'radio', bestaetigung: 'checkbox', datum: 'date', url: 'text', email: 'email', telefon: 'text' };
const fields = qs.map((q, i) => {
  const t = types[q['Typ']] || 'text';
  const label = String(q['Frage'] || '').replace(/^PLATZHALTER:\\s*/, '') + (q['Hilfetext'] ? ' (' + String(q['Hilfetext']).trim() + ')' : '');
  const f = { fieldLabel: label, fieldName: 'q' + (i + 1), fieldType: t, requiredField: q['Pflicht'] === true };
  // #72: ein Häkchen, ohne das das Formular nicht abgeht, auch wenn „Pflicht“ in Airtable fehlt
  if (t === 'checkbox') { f.requiredField = true; f.fieldOptions = { values: [{ option: 'Ja, ich bestätige das.' }] }; }
  if (q['Typ'] === 'url') f.placeholder = 'https://';
  if (q['Typ'] === 'telefon') f.placeholder = '+49 …';
  if (t === 'file') f.multipleFiles = true;
  if (t === 'dropdown') f.fieldOptions = { values: String(q['Auswahloptionen'] || '').split('\\n').map((o) => o.trim()).filter(Boolean).map((o) => ({ option: o })) };
  if (t === 'radio') f.fieldOptions = { values: [{ option: 'Ja' }, { option: 'Nein' }] };
  return f;
});
return [{ json: { ok: true, sub_id: sub.id, lead_id: (sub['Lead'] || [])[0] || '', test: sub['Testdaten'] === true, token: token, fields: fields, questions: qs.map((q, i) => ({ name: 'q' + (i + 1), frage: fields[i].fieldLabel, typ: q['Typ'] })) } }];`
    }
  },
  output: [{ json: { ok: true, sub_id: 'recEINR0000000001', lead_id: 'recTESTLEAD000001', test: true, token: 'abc123', fields: [], questions: [] } }]
});

const isValid = ifElse({
  version: 2.2,
  config: { name: 'Link valid?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.ok }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const formPage = node({
  type: 'n8n-nodes-base.form',
  version: 2.5,
  config: {
    name: 'Form: questions',
    parameters: { operation: 'page', defineForm: 'json', jsonOutput: expr("{{ JSON.stringify($('Build form').first().json.fields) }}"), options: { formTitle: 'Angaben für Ihre Stellenanzeige', buttonLabel: 'Absenden', appendAttribution: false } }
  },
  output: [{ json: { q1: 'Pflegefachkraft (m/w/d)' } }]
});

const collect = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Collect answers',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Build form').first().json;
const item = $input.first();
const ans = item.json || {};
const bin = item.binary || {};
const lines = [];
const files = [];
const uploads = [];
// #639: Gründe je fehlender Datei fürs Fehler-Log, nie mit Dateinamen (können Personendaten enthalten)
const lost = [];
b.questions.forEach((q) => {
  let v = ans[q.name];
  if (v === undefined) v = ans[q.frage];
  if (q.typ === 'datei') {
    const keys = Object.keys(bin).filter((k) => k === q.name || k.indexOf(q.name + '_') === 0);
    keys.forEach((k) => files.push(k));
    v = keys.map((k) => bin[k].fileName || k).join(', ');
  }
  if (Array.isArray(v)) v = v.join(', ');
  lines.push(q.frage + ':\\n' + (v === undefined || v === null || String(v).trim() === '' ? '–' : String(v).trim()));
});
// #639: hier lesen, weil nur hier der Input das Formular ist: Ein Name gilt in getBinaryDataBuffer nur für den Input,
// ein Dateiobjekt nimmt n8n erst ab 1.114.0.
for (const k of files) {
  try {
    const buf = await this.helpers.getBinaryDataBuffer(0, k);
    if (buf.length > 5 * 1024 * 1024) { lost.push('größer als 5 MB'); continue; }
    uploads.push({ contentType: bin[k].mimeType || 'application/octet-stream', filename: bin[k].fileName || k, file: buf.toString('base64') });
  } catch (e) {
    lost.push('nicht lesbar: ' + String((e && e.message) || e).split(bin[k].fileName || k).join('…').slice(0, 200));
  }
}
const text = lines.join('\\n\\n');
return [{ json: { sub: { id: b.sub_id, 'Antworten': text.slice(0, 95000), 'Status': 'eingereicht', 'Eingereicht am': DateTime.now().toUTC().toISO() }, files: files, uploads: uploads, lost: lost, text: text } }];`
    }
  },
  output: [{ json: { sub: { id: 'recEINR0000000001', Antworten: 'Stellentitel:\nX', Status: 'eingereicht' }, files: [], text: 'Stellentitel:\nX' } }]
});

const subSave = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Save payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Collect answers').first().json.sub }];` } },
  output: [{ json: { id: 'recEINR0000000001', Status: 'eingereicht' } }]
});

const saveSub = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Save answers', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_EINR, columns: BY_ID, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recEINR0000000001' } }]
});

const filePayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'File payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const c = $('Collect answers').first().json;
const subId = $('Build form').first().json.sub_id;
const out = c.uploads.map((body) => ({ json: { url: 'https://content.airtable.com/v0/appLXW1HK6fe213yO/' + subId + '/fldFhNnIEyVc8B9Ad/uploadAttachment', body: body } }));
return out.length ? out : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { _skip: true } }]
});

const hasFiles = ifElse({ version: 2.2, config: { name: 'Files?', parameters: NOT_SKIP } });

const uploadFile = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Upload file',
    onError: 'continueRegularOutput',
    parameters: { method: 'POST', url: expr('{{ $json.url }}'), authentication: 'predefinedCredentialType', nodeCredentialType: 'airtableTokenApi', sendBody: true, specifyBody: 'json', jsonBody: expr('{{ JSON.stringify($json.body) }}'), options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recEINR0000000001' } }]
});

const tgText = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Task text',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const cfg = {};
$('Form: load config').all().map((i) => flat(i.json)).forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const b = $('Build form').first().json;
const c = $('Collect answers').first().json;
const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const link = 'https://airtable.com/appLXW1HK6fe213yO/tblSsyBF6mAQkjGiY/' + b.sub_id;
const lost = c.lost.slice();
if ($('Upload file').isExecuted) $('Upload file').all().forEach((i) => {
  if (i.json.id && i.json.error === undefined) return;
  const e = i.json.error;
  let why = String((e && e.message) || e || 'Antwort ohne Datensatz');
  c.uploads.forEach((u) => { why = why.split(u.filename).join('…'); });
  lost.push('Upload abgelehnt: ' + why.slice(0, 200));
});
const head = (b.test ? '[TEST] ' : '') + '📝 Neue Anzeige zur Veröffentlichung';
const body = head + '\\n\\n' + c.text.slice(0, 3400) + (c.files.length ? '\\n\\nDateien: ' + (c.files.length - lost.length) + ' (in Airtable)' + (lost.length ? ', ' + lost.length + ' nicht gespeichert (siehe Fehler-Log)' : '') : '') + '\\n\\nNach Veröffentlichung in Airtable Status auf „veröffentlicht“ setzen: ' + link;
return [{ json: { chat: cfg.telegram_chat_id || '', text: esc(body.slice(0, 3900)), lost: lost } }];`
    }
  },
  output: [{ json: { chat: '-100123', text: 'Neue Anzeige' } }]
});

const sendTask = node({
  type: 'n8n-nodes-base.telegram',
  version: 1.2,
  config: {
    name: 'Send task',
    onError: 'continueRegularOutput',
    parameters: { resource: 'message', operation: 'sendMessage', chatId: expr('{{ $json.chat }}'), text: expr('{{ $json.text }}'), additionalFields: { appendAttribution: false, parse_mode: 'HTML' } },
    credentials: TG
  },
  output: [{ json: { ok: true } }]
});

// #523 (M18): „Send task“ läuft mit continueRegularOutput weiter, damit der Kunde die Dankesseite sieht. Scheitert
// Telegram (Item mit „error“, ok=false oder keine Chat-ID), erfuhr das Team bisher nichts von der Einreichung.
const taskCheck = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Task sent?',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const r = ($input.first() || {}).json || {};
const t = $('Task text').first().json;
const b = $('Build form').first().json;
const failed = !t.chat || r.error !== undefined || r.ok === false || (r.ok !== true && r.result === undefined && r.message_id === undefined);
const log = (kurz, meldung) => ({ json: { 'Kurztext': kurz + ' · ' + b.sub_id, 'Zeit': DateTime.now().toUTC().toISO(), 'Quelle': 'n8n', 'Stufe': 'error', 'Workflow': 'StepSales – Nach Zahlung', 'Meldung': meldung, 'Lead-ID': b.lead_id || '', 'Testdaten': b.test === true } });
const logs = [];
const lost = t.lost || [];
if (lost.length) logs.push(log('Datei nicht gespeichert', lost.length + ' Datei(en) aus dem Formular fehlen in der Einreichung. Grund: ' + [...new Set(lost)].map((g) => lost.filter((x) => x === g).length + '× ' + g).join('; ') + '. Die Antworten sind gespeichert.'));
if (failed) logs.push(log('Telegram-Aufgabe gescheitert', 'Angaben sind eingereicht, aber die Aufgabe ging nicht per Telegram ans Team' + (t.chat ? '' : ' (Config.telegram_chat_id ist leer)') + '. Einreichung in Airtable öffnen, Anzeige veröffentlichen und Status auf „veröffentlicht“ setzen.'));
return logs.length ? logs : [{ json: { _skip: true } }];`
    }
  },
  output: [{ json: { _skip: true } }]
});

const taskFailed = ifElse({ version: 2.2, config: { name: 'Task failed?', parameters: NOT_SKIP } });

const writeTaskLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Form: write warning', onError: 'continueRegularOutput', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: BY_KURZ, options: { typecast: true } }, credentials: AT },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const thanks = node({
  type: 'n8n-nodes-base.form',
  version: 2.5,
  config: { name: 'Form: thanks', parameters: { operation: 'completion', respondWith: 'text', completionTitle: 'Vielen Dank!', completionMessage: 'Wir haben Ihre Angaben erhalten und melden uns, sobald Ihre Anzeige online ist.' } },
  output: [{ json: {} }]
});

const invalid = node({
  type: 'n8n-nodes-base.form',
  version: 2.5,
  config: { name: 'Form: invalid link', parameters: { operation: 'completion', respondWith: 'text', completionTitle: 'Hinweis', completionMessage: expr("{{ $('Build form').first().json.message }}") } },
  output: [{ json: {} }]
});

const note = sticky('## StepSales – Nach Zahlung (#62)\nAlle 10 Min.: Zahlung paid ohne Einreichung → Einreichung (Token) + Lead onboarding_pending; nächster Lauf mailt den Formular-Link (post_sale_request). Erinnerung nach Config.onboarding_reminder_days (3), Fehler-Log-Warnung nach onboarding_warn_days (7). Blockierte Mails, fehlender Lead und „eingereicht“ ohne Veröffentlichung nach onboarding_publish_warn_days (2) stehen ebenfalls im Fehler-Log (#523). Status „veröffentlicht“ (Team, von Hand) → Mail published_confirmation + Lead fulfilled.\nFormular /form/stepsales-angaben?token=…: Fragen aus der Abfrageliste (Aktiv, Reihenfolge); Platzhalter-Fragen nur für Testdaten. Antworten + Dateien in Einreichungen, Telegram-Aufgabe ans Team; scheitert Telegram (#523) oder fehlt eine Datei (#639), Eintrag im Fehler-Log.', [every10min, plan], { color: 4 });

const logStage = logPayload.to(hasLogs.onTrue(writeLogs).onFalse(node({ type: 'n8n-nodes-base.noOp', version: 1, config: { name: 'Done' }, output: [{ json: {} }] })));
const leadStage = leadPayload.to(hasLeadUpd.onTrue(updLeads.to(logStage)).onFalse(logStage));
const subStage = subUpdPayload.to(hasSubUpd.onTrue(updSubs.to(leadStage)).onFalse(leadStage));
const mailStage = mailPayload.to(hasMails.onTrue(sendMail.to(markPayload.to(subStage))).onFalse(subStage));

const afterSave = tgText.to(sendTask.to(taskCheck.to(taskFailed.onTrue(writeTaskLog.to(thanks)).onFalse(thanks))));

export default workflow('stepsales-nach-zahlung', 'StepSales – Nach Zahlung')
  .add(every10min)
  .to(loadConfig.to(findPaid.to(findSubs.to(findLeads.to(findPayMails.to(findQuestions.to(plan.to(createPayload.to(hasCreates
    .onTrue(genToken.to(createSubs.to(mailStage)))
    .onFalse(mailStage))))))))))
  .add(formStart)
  .to(formConfig.to(formSub.to(formQuestions.to(buildForm.to(isValid
    .onTrue(formPage.to(collect.to(subSave.to(saveSub.to(filePayload.to(hasFiles
      .onTrue(uploadFile.to(afterSave))
      .onFalse(afterSave)))))))
    .onFalse(invalid))))))
  .add(note);
