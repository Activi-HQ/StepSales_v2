import { workflow, node, trigger, switchCase, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_TPL = { __rl: true, mode: 'id', value: 'tblLxwddcbRNedW31', cachedResultName: 'Mail-Vorlagen' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };

const startTrigger = trigger({
  type: 'n8n-nodes-base.executeWorkflowTrigger',
  version: 1.3,
  config: {
    name: 'Start',
    parameters: { inputSource: 'passthrough' }
  },
  output: [{ json: { zweck: 'offer', lead_id: 'recTESTLEAD000001', empfaenger: 'test@example.com', fu_id: 'call-TEST-0001:send_followup:3', angebot_id: '', vars: { paket: 'Paket M' } } }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Load config',
    executeOnce: true,
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi',
      base: BASE, table: T_CONFIG, returnAll: true,
      options: { fields: ['Schlüssel', 'Wert'] }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'mail_dienst', 'Wert': 'gmail' } }]
});

const findTemplate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find template',
    executeOnce: true,
    alwaysOutputData: true,
    notes: '#231: alle aktiven Vorlagen des Zwecks. Die Auswahl (Kampagne des Leads, sonst allgemein) trifft „Render mail“. Die Formel nennt das Feld „Kampagne“ nicht, damit sie auch ohne das Feld läuft.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi',
      base: BASE, table: T_TPL, returnAll: true,
      filterByFormula: expr("AND({Zweck}='{{ String($('Start').first().json.zweck || '').replace(/[^a-z0-9_]/g, '') }}', {Aktiv})")
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recTPL00000000001', 'Vorlagen-ID': 'offer_v1', Betreff: 'Ihr Angebot: {{paket}}', Text: 'Guten Tag {{ansprechpartner}}\n\n{{signatur}}' } }]
});

const findExisting = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find existing follow-up',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi',
      base: BASE, table: T_FU, returnAll: false, limit: 1,
      filterByFormula: expr("{FU-ID}='{{ String($('Start').first().json.fu_id || '').replace(/[^A-Za-z0-9_:.-]/g, '') }}'"),
      options: { fields: ['FU-ID', 'Status', 'Geplant für'] }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: {} }]
});

const getLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Get lead',
    executeOnce: true,
    parameters: {
      resource: 'record', operation: 'get', authentication: 'airtableTokenApi',
      base: BASE, table: T_LEADS,
      id: expr("{{ $('Start').first().json.lead_id }}")
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recTESTLEAD000001', Firma: 'TEST Musterbau GmbH', Ansprechpartner: 'Anna Test', Telefon: '+4930123456789', Testdaten: true } }]
});

const findOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find offer',
    executeOnce: true,
    alwaysOutputData: true,
    notes: '#231: Angebot der Mail (nur mit angebot_id), für die Platzhalter der Aktion.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi',
      base: BASE, table: T_ANGEBOTE, returnAll: false, limit: 1,
      filterByFormula: expr("RECORD_ID()='{{ String($('Start').first().json.angebot_id || '').replace(/[^A-Za-z0-9]/g, '') || 'none' }}'"),
      options: { fields: ['Angebot-ID', 'Lead', 'Rabatt', 'Aktion'] }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: {} }]
});

const findAction = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find action',
    executeOnce: true,
    alwaysOutputData: true,
    notes: '#231: Aktion des Angebots (Angebote.Aktion, gesetzt von create_offer, #213). „Aktiv“ und „Gültig bis“ für die Prüfung, ob die Aktion noch läuft.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi',
      base: BASE, table: T_AKTIONEN, returnAll: false, limit: 1,
      filterByFormula: expr("RECORD_ID()='{{ String([].concat(($('Find offer').first().json.fields || $('Find offer').first().json)['Aktion'] || [])[0] || '').replace(/[^A-Za-z0-9]/g, '') || 'none' }}'"),
      options: { fields: ['Aktion', 'Aktiv', 'Gültig bis'] }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: {} }]
});

const renderMail = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Render mail',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const req = $('Start').first().json;
const cfg = {};
$('Load config').all().forEach((i) => {
  const r = flat(i.json);
  if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim();
});
const rows = (n) => $(n).all().map((i) => flat(i.json)).filter((r) => r.id);
const links = (v) => [].concat(v || []).filter(Boolean);
const existing = rows('Find existing follow-up')[0];
const lead = flat($('Get lead').first().json);
// #231: Vorlage der Kampagne des Leads, sonst die allgemeine (Feld „Kampagne“ leer). Eine Vorlage einer
// anderen Kampagne wird nie genommen. Ohne das Feld in Airtable sind alle Vorlagen allgemein (wie bisher).
const campaign = links(lead['Kampagne'])[0] || '';
const tpls = rows('Find template');
const tpl = (campaign ? tpls.find((r) => links(r['Kampagne']).includes(campaign)) : null)
  || tpls.find((r) => links(r['Kampagne']).length === 0);
const email = String(req.empfaenger || '').trim();
const record = {
  'FU-ID': String(req.fu_id || ''),
  'Stufe': req.zweck,
  'Empfänger': email,
  'Lead': [lead.id],
  'Testdaten': lead['Testdaten'] === true,
};
if (req.angebot_id) record['Angebot'] = [req.angebot_id];
if (tpl) record['Vorlage'] = [tpl.id];
const out = (action, extra) => [{ json: Object.assign({}, record, extra, { _action: action }) }];
const block = (code, message) => out('block', {
  'Status': 'failed',
  'Fehler': code + ': ' + message,
  _response: { ok: false, error: { code: code, message: message } },
});

if (!record['FU-ID']) return block('fu_id_missing', 'FU-ID fehlt');
if (existing && existing['Status'] === 'sent') {
  return out('done', { _response: { ok: true, data: { fu_id: record['FU-ID'], status: 'sent', duplicate: true } } });
}
if (existing && existing['Status'] === 'planned' && existing['Geplant für'] && DateTime.fromISO(existing['Geplant für']) > DateTime.now().minus({ minutes: 5 })) {
  return out('done', { _response: { ok: true, data: { fu_id: record['FU-ID'], status: 'sending', duplicate: true } } });
}
if (!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(email)) return block('invalid_email', 'E-Mail-Adresse ungültig');
if (lead['DNC'] === true || lead['Status'] === 'dnc') return block('lead_dnc', 'Lead steht auf DNC');
if (cfg.test_mode !== 'false' && lead['Testdaten'] !== true) return block('test_mode', 'Testbetrieb: Mails nur an Testdaten-Leads');
if (!tpl) return block('template_missing', 'Keine aktive Vorlage für ' + req.zweck);
if ((cfg.mail_dienst || '') !== 'gmail') return block('mail_service_unsupported', 'mail_dienst "' + (cfg.mail_dienst || '') + '" ist nicht angebunden');

// #231: Platzhalter der Aktion kommen nur aus dem Angebot der Mail (Angebote.Aktion, #213), nie vom Aufrufer.
// Ohne Angebot, ohne Aktion oder ohne Wert bleibt der Platzhalter leer und blockiert den Versand (ADR-0010).
// Läuft die Aktion nicht mehr, bleiben alle drei leer: dieselbe Regel wie in „Plan due follow-ups“ der
// Follow-up-Sequenz (abgeschaltet, „Gültig bis“ vorbei oder nicht lesbar = vorbei; leer = ohne Ende; der
// letzte Tag zählt ganz, Config.timezone). So nennt auch eine von Hand ausgelöste Mail keine beendete Aktion.
// day(): '' = leer, null = nicht lesbar, sonst JJJJ-MM-TT.
const day = (v) => {
  if (v == null || v === '') return '';
  const raw = String(v).trim();
  const d = /^\\d{4}-\\d{2}-\\d{2}(T.*)?$/.test(raw) ? DateTime.fromISO(raw.slice(0, 10)) : null;
  return d && d.isValid ? d.toISODate() : null;
};
const todayIso = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin').toISODate();
let aktOver = false;
const offer = rows('Find offer')[0];
const action = rows('Find action')[0];
const akt = { aktion_name: '', aktion_prozent: '', aktion_gueltig_bis: '' };
// Kürzt nach Zeichen, nie mitten in einem Zeichen (Emoji, Buchstabe mit Zusatzzeichen); ohne Marker am Ende.
const clip = (text, max) => {
  const parts = typeof Intl !== 'undefined' && Intl.Segmenter
    ? Array.from(new Intl.Segmenter('de', { granularity: 'grapheme' }).segment(text), (x) => x.segment)
    : Array.from(text);
  return parts.length <= max ? text : parts.slice(0, max).join('').trim();
};
if (offer && action && offer.id === req.angebot_id && links(offer['Lead']).includes(lead.id) && links(offer['Aktion']).includes(action.id)) {
  // nur ein echtes Datum; „2025-02-30“ oder Text ist nicht lesbar (sonst stünde „Invalid DateTime“ in der Mail)
  const until = day(action['Gültig bis']);
  aktOver = action['Aktiv'] !== true || until === null || !todayIso || (!!until && until < todayIso);
  if (!aktOver) {
    akt.aktion_name = clip(String(action['Aktion'] == null ? '' : action['Aktion']).trim(), 80);
    // Rabatt dieses Angebots (wie {{rabatt}}); bei „verhandlungsrabatt_bis“ nicht die Obergrenze der Aktion
    const rp = Math.round(Number(offer['Rabatt'] || 0) * 1000) / 10;
    if (rp > 0) akt.aktion_prozent = String(rp).replace('.', ',') + ' %';
    if (until) akt.aktion_gueltig_bis = DateTime.fromISO(until).toFormat('dd.MM.yyyy');
  }
}
const vars = Object.assign({
  firma: lead['Firma'],
  ansprechpartner: lead['Ansprechpartner'],
  telefon: lead['Telefon'],
  absender_name: cfg.absender_name,
  signatur: cfg.mail_signatur,
}, req.vars || {}, akt);
const missing = [];
const render = (text) => String(text || '').replace(/\\{\\{\\s*([a-z0-9_]+)\\s*\\}\\}/g, (m, key) => {
  const v = vars[key];
  if (v === undefined || v === null || String(v).trim() === '') {
    if (!missing.includes(key)) missing.push(key);
    return m;
  }
  return String(v);
});
const subject = render(tpl['Betreff']);
// #627: Ist kein Rückruf vereinbart, entfällt die Zeile mit {{rueckruf}} samt Leerzeile davor, statt die Mail zu sperren.
const text = String(vars.rueckruf == null ? '' : vars.rueckruf).trim()
  ? tpl['Text']
  : String(tpl['Text'] || '').replace(/(\\r?\\n)*[^\\r\\n]*\\{\\{\\s*rueckruf\\s*\\}\\}[^\\r\\n]*/g, '');
const body = render(text);
if (missing.length) return block('placeholder_missing', 'Fehlende Werte: ' + missing.join(', ') + (aktOver && missing.some((k) => k.indexOf('aktion_') === 0) ? ' (Aktion des Angebots ist vorbei oder abgeschaltet)' : ''));
if (!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(cfg.absender_adresse || '')) return block('sender_missing', 'Config absender_adresse fehlt oder ungültig');

return out('send', {
  'Status': 'sent',
  'Gesendet am': new Date().toISOString(),
  _subject: subject,
  _body: body,
  _sender_name: cfg.absender_name || '',
  _bcc: cfg.mail_bcc_intern || '',
  _reply_to: cfg.reply_to || '',
  _from: cfg.absender_adresse || '',
  _response: { ok: true, data: { fu_id: record['FU-ID'], status: 'sent' } },
});`
    }
  },
  output: [{ json: { 'FU-ID': 'call-TEST-0001:send_followup:3', Stufe: 'offer', 'Empfänger': 'test@example.com', Lead: ['recTESTLEAD000001'], Testdaten: true, Status: 'sent', _action: 'send', _subject: 'Ihr Angebot', _body: 'Text', _sender_name: 'Lena Berger | StepSales', _bcc: '', _response: { ok: true, data: { fu_id: 'call-TEST-0001:send_followup:3', status: 'sent' } } } }]
});

const routeAction = switchCase({
  version: 3.5,
  config: {
    name: 'Route action',
    parameters: {
      mode: 'rules',
      rules: {
        values: [
          { renameOutput: true, outputKey: 'send', conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'send' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'block', conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'block' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'done', conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'done' }], combinator: 'and' } }
        ]
      }
    }
  }
});

const buildMime = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build MIME',
    notes: 'Baut die Mail selbst, damit From = Config.absender_adresse (Gmail „Senden als“) gilt. Der Gmail-Node kann kein From setzen.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const r = $('Render mail').first().json;
const clean = (s) => String(s == null ? '' : s).replace(/[\\r\\n]+/g, ' ').trim();
const b64 = (s) => Buffer.from(String(s), 'utf8').toString('base64');
const ascii = (s) => /^[\\x20-\\x7e]*$/.test(s);
const word = (s) => (ascii(s) ? s : '=?UTF-8?B?' + b64(s) + '?=');
const name = clean(r._sender_name);
const from = clean(r._from);
const display = !name ? '' : ascii(name) ? '"' + name.replace(/["\\\\]/g, '\\\\$&') + '" ' : word(name) + ' ';
const lines = ['From: ' + display + '<' + from + '>', 'To: ' + clean(r['Empfänger'])];
if (clean(r._bcc)) lines.push('Bcc: ' + clean(r._bcc));
if (clean(r._reply_to)) lines.push('Reply-To: ' + clean(r._reply_to));
lines.push('Subject: ' + word(clean(r._subject)));
lines.push('MIME-Version: 1.0');
lines.push('Content-Type: text/plain; charset=UTF-8');
lines.push('Content-Transfer-Encoding: base64');
const body = (b64(String(r._body || '')).match(/.{1,76}/g) || []).join('\\r\\n');
const mime = lines.join('\\r\\n') + '\\r\\n\\r\\n' + body;
const raw = Buffer.from(mime, 'utf8').toString('base64').replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '');
return [{ json: { raw: raw } }];`
    }
  },
  output: [{ json: { raw: 'RnJvbTo' } }]
});

const sendGmail = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Send via Gmail',
    onError: 'continueErrorOutput',
    parameters: {
      method: 'POST',
      url: 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
      authentication: 'predefinedCredentialType',
      nodeCredentialType: 'gmailOAuth2',
      sendBody: true,
      specifyBody: 'json',
      jsonBody: expr('{{ JSON.stringify({ raw: $json.raw }) }}'),
      options: {}
    },
    credentials: { gmailOAuth2: newCredential('StepSales Gmail') }
  },
  output: [{ json: { id: '18c0000000000000', threadId: '18c0000000000000', labelIds: ['SENT'] } }]
});

const fuColumns = {
  mappingMode: 'autoMapInputData',
  value: {},
  matchingColumns: ['FU-ID'],
  schema: [{ id: 'FU-ID', displayName: 'FU-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }]
};
const IGNORE = '_action,_response,_subject,_body,_sender_name,_bcc,_reply_to,_from';

const prepareClaim = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Prepare claim',
    notes: 'Vor dem Versand als planned speichern: eine Wiederholung mit derselben FU-ID innerhalb von 5 Min. sendet nicht erneut.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const r = $('Render mail').first().json;
const keep = ['FU-ID', 'Stufe', 'Empfänger', 'Lead', 'Angebot', 'Vorlage', 'Testdaten'];
const out = {};
keep.forEach((k) => { if (r[k] !== undefined) out[k] = r[k]; });
out['Status'] = 'planned';
out['Geplant für'] = new Date().toISOString();
return [{ json: out }];`
    }
  },
  output: [{ json: { 'FU-ID': 'call-TEST-0001:send_followup:3', Status: 'planned' } }]
});

const claimFollowup = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Claim follow-up',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi',
      base: BASE, table: T_FU, columns: fuColumns,
      options: { typecast: true }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recFU000000000001' } }]
});

const saveSent = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Prepare sent record',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const r = $('Render mail').first().json;
return [{ json: Object.assign({}, r) }];`
    }
  },
  output: [{ json: { 'FU-ID': 'call-TEST-0001:send_followup:3', Status: 'sent', _action: 'send' } }]
});

const prepareFailed = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Prepare failed record',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const r = Object.assign({}, $('Render mail').first().json);
const err = $input.first().json.error;
const msg = Array.from(String((err && (err.message || err.description)) || err || 'Gmail-Fehler')).slice(0, 500).join('');
r['Status'] = 'failed';
delete r['Gesendet am'];
r['Fehler'] = 'mail_failed: ' + msg;
r._response = { ok: false, error: { code: 'mail_failed', message: 'Mail konnte nicht gesendet werden' } };
return [{ json: r }];`
    }
  },
  output: [{ json: { 'FU-ID': 'call-TEST-0001:send_followup:3', Status: 'failed', _action: 'send' } }]
});

const upsertSent = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Store sent follow-up',
    notes: 'Mail ist schon raus: Scheitert dieses Schreiben, bleibt der Eintrag „planned“ und der nächste Lauf sendet nach 5 Minuten erneut. Deshalb Wiederholung (Upsert über FU-ID).',
    retryOnFail: true,
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi',
      base: BASE, table: T_FU, columns: fuColumns,
      options: { typecast: true, ignoreFields: IGNORE }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recFU000000000001' } }]
});

const upsertFailed = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Store failed follow-up',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi',
      base: BASE, table: T_FU, columns: fuColumns,
      options: { typecast: true, ignoreFields: IGNORE }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recFU000000000001' } }]
});

const upsertBlocked = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Store blocked follow-up',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi',
      base: BASE, table: T_FU, columns: fuColumns,
      options: { typecast: true, ignoreFields: IGNORE }
    },
    credentials: { airtableTokenApi: newCredential('StepSales Airtable') }
  },
  output: [{ json: { id: 'recFU000000000001' } }]
});

const resultSent = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Result sent',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Render mail').first().json._response }];` }
  },
  output: [{ json: { ok: true, data: { fu_id: 'call-TEST-0001:send_followup:3', status: 'sent' } } }]
});

const resultFailed = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Result failed',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Prepare failed record').first().json._response }];` }
  },
  output: [{ json: { ok: false, error: { code: 'mail_failed', message: 'Mail konnte nicht gesendet werden' } } }]
});

const resultBlocked = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Result blocked',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Render mail').first().json._response }];` }
  },
  output: [{ json: { ok: false, error: { code: 'placeholder_missing', message: 'Fehlende Werte: signatur' } } }]
});

const resultDone = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Result already sent',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $json._response }];` }
  },
  output: [{ json: { ok: true, data: { fu_id: 'call-TEST-0001:send_followup:3', status: 'sent', duplicate: true } } }]
});

const note = sticky('## Mail senden\nEin Baustein für alle Mails (Tools, Follow-up-Sequenz, Zahlung).\nEingabe: zweck, lead_id, empfaenger, fu_id, angebot_id, vars.\nVorlage: die der Kampagne des Leads (Mail-Vorlagen.Kampagne), sonst die allgemeine (#231).\nPlatzhalter {{aktion_name}}, {{aktion_prozent}}, {{aktion_gueltig_bis}} kommen aus dem Angebot (Angebote.Aktion), nur solange die Aktion läuft.\nBlockiert fail-closed bei fehlendem Platzhalter (auch {{signatur}}), ungültiger Adresse, DNC, Testbetrieb ohne Testdaten-Lead, fehlender Vorlage oder nicht angebundenem mail_dienst.\nFU-ID ist der Idempotenz-Schlüssel: schon gesendet = nicht erneut senden.', [startTrigger, loadConfig, renderMail], { color: 4 });

export default workflow('stepsales-mail-senden', 'StepSales – Mail senden')
  .add(startTrigger)
  .to(loadConfig)
  .to(findTemplate)
  .to(findExisting)
  .to(getLead)
  .to(findOffer)
  .to(findAction)
  .to(renderMail)
  .to(routeAction
    .onCase(0, prepareClaim.to(claimFollowup.to(buildMime.to(sendGmail.to(saveSent.to(upsertSent.to(resultSent)))))))
    .onCase(1, upsertBlocked.to(resultBlocked))
    .onCase(2, resultDone))
  .add(sendGmail.onError(prepareFailed.to(upsertFailed.to(resultFailed))))
  .add(note)
  .group('Daten laden', [loadConfig, findTemplate, findExisting, getLead, findOffer, findAction], { description: 'Config, aktive Vorlagen des Zwecks, schon gesendete FU-ID, Lead, Angebot und dessen Aktion lesen.' })
  .group('Senden und speichern', [saveSent, upsertSent, resultSent], { description: 'Erfolgreich gesendete Mail als Follow-up "sent" speichern.' })
  .group('Bei Gmail-Fehler', [prepareFailed, upsertFailed, resultFailed], { description: 'Gmail-Fehler als Follow-up failed speichern, ok:false zurück.' })
  .group('Blockiert', [upsertBlocked, resultBlocked], { description: 'Versand blockiert (Platzhalter, Adresse, DNC, Testbetrieb): failed speichern.' });
