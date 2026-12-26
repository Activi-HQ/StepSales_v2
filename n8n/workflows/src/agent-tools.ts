import { workflow, node, trigger, switchCase, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_KANAELE = { __rl: true, mode: 'id', value: 'tblRCiOn7gjjChedo', cachedResultName: 'Kanäle' };
const T_AUSSAGEN = { __rl: true, mode: 'id', value: 'tbldRL9ECYi3fxhWK', cachedResultName: 'Marketing-Aussagen' };
// ADR-0038, Schritt C: Die Tabelle „Empfehlungsregeln“ gibt es in Airtable noch nicht, also auch keine ID. Sie steht nach dem
// Anlegen in Config.empfehlungsregeln_tabelle; bis dahin läuft „Channels: find rules“ gar nicht („Channels: options“).
const T_REGELN = { __rl: true, mode: 'id', value: expr("{{ $('Channels: options').first().json.regeln_tabelle }}"), cachedResultName: 'Empfehlungsregeln' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_TERMINE = { __rl: true, mode: 'id', value: 'tbl4lisj3qqeg8fwV', cachedResultName: 'Termine' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const MAIL_WF = { __rl: true, mode: 'id', value: '9uPWJkD0fqWwTC2R', cachedResultName: 'StepSales – Mail senden' };
const ZAHLUNG_WF = { __rl: true, mode: 'id', value: 'w3giwJuK4l2xNV4D', cachedResultName: 'StepSales – Zahlung' };
const DISPATCH_WF = { __rl: true, mode: 'id', value: '24V2NkLhWgBrSgWW', cachedResultName: 'StepSales – Dispatcher' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const PRE = `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
const req = $('Validate request').first().json;
const a = req.args || {};
const cfg = {};
$('Load config').all().forEach((i) => { const r = flat(i.json); if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const RANK = ['new', 'reached', 'qualified', 'proposal_pending', 'second_call_scheduled', 'negotiating', 'verbally_closed', 'payment_pending', 'paid', 'onboarding_pending', 'fulfilled'];
const LOCKED = ['paid', 'onboarding_pending', 'fulfilled'];
const TERMINAL = ['closed_lost', 'no_fit', 'dnc'];
const raise = (cur, target) => {
  if (!target || LOCKED.includes(cur)) return null;
  if (TERMINAL.includes(target)) return cur === target ? null : target;
  if (TERMINAL.includes(cur)) return null;
  return RANK.indexOf(target) > RANK.indexOf(cur || 'new') ? target : null;
};
const ok = (data) => ({ ok: true, data: data });
const fail = (code, message) => ({ ok: false, error: { code: code, message: message } });
const tz = cfg.timezone || 'Europe/Berlin';
// ---- Rabatt Anfang (#460): wörtlich gleich in agent-tools.ts, dispatcher.ts und inbound.ts (test_n8n_rabatt) ----
// #522 (M14): Rabattgrenze als Zahl zwischen 0 und 100. Werte außerhalb werden als 0 behandelt (fail-closed).
const capPct = (v) => {
  const n = typeof v === 'number' ? v : Number(String(v == null ? '' : v).replace(',', '.').replace('%', '').trim());
  return Number.isFinite(n) && n >= 0 && n <= 100 ? n : 0;
};
// #460 (Entscheidung Denis, 2026-12-16): Der Preis eines Kanals steht fest in Airtable, n8n rechnet nichts.
// Verkauft wird zu Kanäle.Verkaufspreis netto; darunter nur mit dem Rabatt für diesen Lead (leadRabatt).
// Anbietbar nur mit Einkauf > 0, Marktpreis (Listenpreis SC) > 0 und Verkaufspreis >= Einkauf; sonst null (fail-closed).
// Der Einkauf verlässt n8n nie, der Marktpreis nur mit Config.kanal_listenpreis_nennen (ADR-0038, „Channels result“).
// Liegt der Verkaufspreis über dem Marktpreis, bleibt der Kanal anbietbar (Entscheidung Denis, 2026-12-22, #435).
const kanalPreis = (r) => {
  const ek = Number(r['Einkauf netto']);
  const mp = Number(r['Listenpreis SC']);
  const vk = Number(r['Verkaufspreis netto']);
  if (!Number.isFinite(ek) || ek <= 0 || !Number.isFinite(mp) || mp <= 0 || !Number.isFinite(vk) || vk <= 0 || vk < ek) return null;
  return Math.round(vk * 100) / 100;
};
// #460 (Entscheidung Denis, 2026-12-22): Höchstrabatt je Kanal aus Kanäle.Max Rabatt % (Zahl, 10 = 10 %). Leer, nicht lesbar
// oder außerhalb 0–100 = kein Rabatt (fail-closed). Nie unter Einkauf: Reicht der Abstand für den eingetragenen
// Wert nicht, gibt es keinen Rabatt. Nie einen Wert aus dem Einkauf ableiten, sonst ließe er sich ausrechnen.
const kanalMaxRabatt = (r) => {
  const vk = kanalPreis(r);
  if (vk === null) return 0;
  const cap = Math.floor(Math.round(capPct(r['Max Rabatt %']) * 1000) / 100) / 10;
  const ek = Number(r['Einkauf netto']);
  return vk * (100 - cap) / 100 >= ek ? cap : 0;
};
// Aktionen, die heute für diesen Lead gelten, die speziellste zuerst: kanal, kanal_art, portal, kampagne; dann Priorität
// (1 = zuerst). Die Ebene „angebot“ zählt nie.
const EBENEN = ['kanal', 'kanal_art', 'portal', 'kampagne'];
const aktionenFuer = (aktionen, lead, heute, kanal) => {
  const kampagne = [].concat(lead['Kampagne'] || [])[0];
  const portale = String(lead['Quelle Portal'] || '').toLowerCase().split(/[,;/]/).map((x) => x.trim()).filter(Boolean);
  const ebene = (x) => x['Gilt für'] || 'kampagne';
  const passt = {
    kampagne: () => true,
    portal: (x) => portale.includes(String(x['Portal'] || '').trim().toLowerCase()),
    kanal_art: (x) => !!kanal['Art'] && x['Kanal-Art'] === kanal['Art'],
    kanal: (x) => [].concat(x['Kanäle'] || []).includes(kanal.id),
  };
  return aktionen.filter((x) => x['Aktiv'] === true && !!kampagne && [].concat(x['Kampagne'] || []).includes(kampagne)
    && (!x['Gültig von'] || String(x['Gültig von']).slice(0, 10) <= heute) && (!x['Gültig bis'] || String(x['Gültig bis']).slice(0, 10) >= heute)
    && EBENEN.includes(ebene(x)) && passt[ebene(x)](x))
    .sort((x, y) => EBENEN.indexOf(ebene(x)) - EBENEN.indexOf(ebene(y)) || (Number(x['Priorität']) || 999) - (Number(y['Priorität']) || 999));
};
// Variante C (Denis, 2026-12-24): der kleinere Wert aus Aktionen.Prozent (Kampagne des Leads) und Kanäle.Max Rabatt %.
// Fehlt einer, gibt es keinen Rabatt. Es zählt nur die speziellste Aktion, auch wenn ihr Prozent leer ist.
const leadRabatt = (aktionen, lead, heute, kanal) =>
  Math.min(capPct((aktionenFuer(aktionen, lead, heute, kanal)[0] || {})['Prozent']), kanalMaxRabatt(kanal));
// ---- Rabatt Ende ----
// Kanäle.Leistungen: eine Tatsache je Zeile, höchstens 5; Aufzählungszeichen am Zeilenanfang fallen weg.
const lines = (v) => String(v || '').split(/\\r?\\n/).map((z) => z.replace(/^[\\s\\-–•*]+/, '').trim()).filter(Boolean);
const leistungenOf = (v) => lines(v).slice(0, 5).map((z) => z.slice(0, 200));
// Hält dieser Anruf den Lead noch? „Reserviert bis“ löscht erst das Lead-Update nach dem Ergebnis. Eingehend setzt n8n
// keine „Reservierung“; dort zählt, dass die Agentin den Lead seit Beginn des Anrufs nicht neu gewählt hat.
const holdsLead = (lead, call) => !!call && !!lead['Reserviert bis'] && (lead['Reservierung'] === req.call_id
  || (call['Typ'] === 'inbound' && !(DateTime.fromISO(lead['Letzter Versuch'] || '') > DateTime.fromISO(call['Start'] || ''))));
`;

const webhookTrigger = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Tool call',
    parameters: {
      httpMethod: 'POST',
      path: 'stepsales-tools',
      authentication: 'headerAuth',
      responseMode: 'responseNode',
      options: {}
    },
    credentials: { httpHeaderAuth: newCredential('StepSales Tools Secret') }
  },
  output: [{ json: { headers: { 'idempotency-key': 'call-TEST-0001:kanaele_empfehlen:1' }, body: { tool: 'kanaele_empfehlen', call_id: 'call-TEST-0001', lead_id: 'recTESTLEAD000001', agent: 'stepsales-gemini', seq: 1, args: {} } } }]
});

const validate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Validate request',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const j = $input.first().json;
const b = j.body || {};
const h = j.headers || {};
const TOOLS = ['qualify_lead', 'create_offer', 'send_followup', 'schedule_second_call', 'send_payment_link', 'log_call_outcome', 'kanaele_empfehlen', 'save_billing_address', 'kanal_suchen', 'report_error', 'report_call_quality'];
const bad = (m) => [{ json: { valid: false, response: { ok: false, error: { code: 'bad_request', message: m } } } }];
if (!TOOLS.includes(b.tool)) return bad('unbekanntes tool');
// report_error (#697) und report_call_quality (#313) gehen auch ohne zugeordneten Lead (unbekannter Anrufer).
if (!/^rec[A-Za-z0-9]{14}$/.test(String(b.lead_id || '')) && !(['report_error', 'report_call_quality'].includes(b.tool) && b.lead_id === '')) return bad('lead_id ungültig');
if (!/^[A-Za-z0-9_-]{1,100}$/.test(String(b.call_id || ''))) return bad('call_id ungültig');
if (!['stepsales-gptlive', 'stepsales-gemini', 'stepsales-inbound'].includes(b.agent)) return bad('agent ungültig');
if (!Number.isInteger(b.seq) || b.seq < 1) return bad('seq ungültig');
const key = String(h['idempotency-key'] || '');
if (key !== b.call_id + ':' + b.tool + ':' + b.seq) return bad('Idempotency-Key passt nicht');
if (!b.args || typeof b.args !== 'object' || Array.isArray(b.args)) return bad('args muss ein Objekt sein');
return [{ json: { valid: true, tool: b.tool, call_id: b.call_id, lead_id: b.lead_id, agent: b.agent, seq: b.seq, key: key, args: b.args } }];`
    }
  },
  output: [{ json: { valid: true, tool: 'kanaele_empfehlen', call_id: 'call-TEST-0001', lead_id: 'recTESTLEAD000001', agent: 'stepsales-gemini', seq: 1, key: 'call-TEST-0001:kanaele_empfehlen:1', args: {} } }]
});

const isValid = ifElse({
  version: 2.2,
  config: {
    name: 'Request valid?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const respondBad = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond 400',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 400 } }
  }
});

// #697: Technische Fehler der Agentin. Eigener Zweig vor „Load config“: braucht weder Lead noch Anruf.
const isErrorReport = ifElse({
  version: 2.2,
  config: {
    name: 'Error report?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.tool }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'report_error' }], combinator: 'and' } }
  }
});

const errorEntry = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Error report: entry',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const req = $('Validate request').first().json;
const errors = (Array.isArray(req.args.errors) ? req.args.errors : []).slice(0, 10).map((e) => '- ' + String(e).slice(0, 250));
return [{ json: {
  'Kurztext': 'Fehler der Agentin · ' + req.call_id + ' · ' + req.seq,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'error',
  'Quelle': 'agent',
  'Workflow': 'Agent ' + req.agent,
  'Meldung': (errors.join('\\n') || '- ohne Angabe') + '\\nEinzelheiten: LiveKit-Logs zu dieser Call-ID.',
  'Lead-ID': req.lead_id,
  'Call-ID': req.call_id,
  'Testdaten': req.args.test === true,
} }];`
    }
  },
  output: [{ json: { Kurztext: 'Fehler der Agentin · call-TEST-0001 · 1', Stufe: 'error' } }]
});

const errorStore = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Error report: store',
    notes: 'Ein Eintrag je Meldung (Call-ID und seq im Kurztext, Wiederholungen schreiben nichts doppelt). Scheitert das Schreiben, bricht der Lauf nicht ab: Eine verlorene Fehlermeldung soll nicht über den Fehler-Stopp das Wählen stoppen.',
    onError: 'continueRegularOutput',
    retryOnFail: true,
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG,
      columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] },
      options: { typecast: true }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const respondError = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond error report',
    parameters: { respondWith: 'json', responseBody: expr('{{ { ok: true, data: { stored: !$json.error } } }}'), options: { responseCode: 200 } }
  }
});

// #313: Kennzahlen zur Gesprächsqualität am Gesprächsende. Kein Modell-Tool; der Agent-Code schickt nur
// Zahlen und die LiveKit-Session-ID. Eigener Zweig vor „Load config“, weil er auch ohne Lead (unbekannter
// Anrufer) und ohne Config laufen muss; gesucht und aktualisiert wird der Anruf über die Call-ID.
const isQualityReport = ifElse({
  version: 2.2,
  config: {
    name: 'Quality report?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.tool }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'report_call_quality' }], combinator: 'and' } }
  }
});

const qualityPrepare = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Quality: prepare',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const req = $('Validate request').first().json;
const a = req.args || {};
const bad = (m) => [{ json: { _valid: false, _response: { ok: false, error: { code: 'bad_request', message: m } } } }];
const isCount = (v) => typeof v === 'number' && Number.isInteger(v) && v >= 0;
for (const k of ['response_ms_count', 'assistant_messages', 'overlaps', 'tool_errors', 'tool_failures']) {
  if (!isCount(a[k])) return bad(k + ' muss eine ganze Zahl >= 0 sein');
}
const hasMs = (v) => v === undefined || v === null || isCount(v);
if (!hasMs(a.response_ms_median)) return bad('response_ms_median muss eine ganze Zahl >= 0 sein');
if (!hasMs(a.response_ms_max)) return bad('response_ms_max muss eine ganze Zahl >= 0 sein');
const measured = a.response_ms_count > 0;
if (measured && (a.response_ms_median == null || a.response_ms_max == null)) return bad('Antwortzeit fehlt bei Messwerten');
if (!measured && (a.response_ms_median != null || a.response_ms_max != null)) return bad('Antwortzeit ohne Messwert');
const sid = a.livekit_session_id;
if (sid != null && !/^RM_[A-Za-z0-9_-]{1,64}$/.test(String(sid))) return bad('livekit_session_id ungültig');
const fields = {
  'Antwortzeit Median ms': measured ? a.response_ms_median : null,
  'Antwortzeit Max ms': measured ? a.response_ms_max : null,
  'Antwortzeit Messwerte': a.response_ms_count,
  'Antworten Agentin': a.assistant_messages,
  'Überlappungen': a.overlaps,
  'Tool-Fehler': a.tool_errors,
  'Tool-Ausfälle': a.tool_failures,
};
// Fehlt die Session-ID, bleibt ein schon gesetzter Wert stehen; ein vorhandener wird nur im RM_-Format übernommen.
if (sid != null) fields['LiveKit Session-ID'] = String(sid);
return [{ json: { _valid: true, call_id: req.call_id, fields: fields } }];`
    }
  },
  output: [{ json: { _valid: true, call_id: 'call-TEST-0001', fields: { 'Antwortzeit Messwerte': 2 } } }]
});

const qualityValid = ifElse({
  version: 2.2,
  config: {
    name: 'Quality valid?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const respondQualityBad = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond quality bad',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json._response }}'), options: { responseCode: 400 } }
  }
});

const qualityFindCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quality: find call',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Anruf über die Call-ID suchen. Ein Fehler hier bricht den Lauf nicht ab (sonst würde der Fehler-Stopp das Wählen stoppen); die Antwort meldet dann stored: false.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: false, limit: 1, filterByFormula: expr("{Call-ID}='{{ $('Validate request').first().json.call_id }}'") },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Call-ID': 'call-TEST-0001' } }]
});

const qualityPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Quality: payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const rows = $('Quality: find call').all().map((i) => Object.assign({ id: i.json.id }, i.json.fields || i.json)).filter((r) => r.id);
const call = rows[0];
if (!call) return [{ json: { _skip: true } }];
// #523: Die Anruf↔Lead-Prüfung läuft zentral in „Check call lead“ (auch für report_call_quality).
const fields = $('Quality: prepare').first().json.fields || {};
return [{ json: Object.assign({ id: call.id }, fields) }];`
    }
  },
  output: [{ json: { id: 'recCALL0000000001', 'Antwortzeit Messwerte': 2 } }]
});

const qualityLeadOk = ifElse({
  version: 2.2,
  config: {
    name: 'Quality: lead matches?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._match === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const qualityFound = ifElse({
  version: 2.2,
  config: {
    name: 'Quality: call found?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._skip === true }}'), operator: { type: 'boolean', operation: 'false', singleValue: true } }], combinator: 'and' } }
  }
});

const qualityUpdate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quality: update call',
    onError: 'continueRegularOutput',
    notes: '#313: schreibt die acht Qualitätsfelder an den Anruf (ID-Abgleich). Scheitert es, etwa weil ein Feld in Airtable fehlt, antwortet der Zweig stored: false und der Lauf bricht nicht ab.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, columns: ID_MATCH, options: { typecast: true, ignoreFields: '_match' } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

const respondQuality = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond quality',
    parameters: { respondWith: 'json', responseBody: expr('{{ { ok: true, data: { stored: !$json.error && !!$json.id } } }}'), options: { responseCode: 200 } }
  }
});

const respondQualityMissing = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond quality missing',
    parameters: { respondWith: 'json', responseBody: expr('{{ { ok: true, data: { stored: false } } }}'), options: { responseCode: 200 } }
  }
});

const respondQualityMismatch = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond quality mismatch',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json._response }}'), options: { responseCode: 200 } }
  }
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Load config',
    executeOnce: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'default_max_rabatt_prozent', 'Wert': '10' } }]
});

const getLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Get lead',
    executeOnce: true,
    parameters: { resource: 'record', operation: 'get', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, id: expr("{{ $('Validate request').first().json.lead_id }}") },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Firma: 'TEST Musterbau GmbH', Ansprechpartner: 'Anna Test', Status: 'new', 'E-Mail': 'anna@example.com', Telefon: '+4930123456789', Testdaten: true, Versuche: 1 } }]
});

const findCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find call',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: false, limit: 1, filterByFormula: expr("{Call-ID}='{{ $('Validate request').first().json.call_id }}'") },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Call-ID': 'call-TEST-0001', Lead: ['recTESTLEAD000001'], Start: '2026-11-25T09:00:00.000Z' } }]
});

// #523 (M17): Anruf↔Lead einmal zentral, direkt nach „Find call“, für alle schreibenden Tools. Vorher prüften das nur
// create_offer und log_call_outcome. Gehört der Anruf (Anrufe.Lead) zu einem anderen Lead als lead_id, kommt
// call_lead_mismatch, bevor ein Tool etwas liest oder schreibt. Lesende Tools (kanaele_empfehlen, kanal_suchen) laufen weiter.
// Ohne Anruf-Datensatz oder ohne Lead am Anruf gibt es nichts zu vergleichen (Web-Test, Anruf noch nicht gespeichert).
const checkCallLead = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check call lead',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const req = $('Validate request').first().json;
const WRITING = ['qualify_lead', 'create_offer', 'send_followup', 'schedule_second_call', 'send_payment_link', 'log_call_outcome', 'save_billing_address', 'report_call_quality'];
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// report_call_quality läuft vor „Load config“ und hat deshalb „Quality: find call“ statt „Find call“.
const callSource = req.tool === 'report_call_quality' ? 'Quality: find call' : 'Find call';
const call = $(callSource).all().map((i) => flat(i.json)).filter((r) => r.id)[0];
const owner = call && Array.isArray(call['Lead']) && call['Lead'].length ? String(call['Lead'][0]) : '';
const leadId = String(req.lead_id || '');
// Unbekannter Anrufer (leere lead_id) darf die Kennzahlen am gefundenen Anruf speichern; eine mitgeschickte
// fremde lead_id wird dagegen wie bei allen schreibenden Tools abgelehnt.
const emptyLeadAllowed = req.tool === 'report_call_quality' && !leadId;
if (WRITING.includes(req.tool) && owner && owner !== leadId && !emptyLeadAllowed) {
  return [{ json: { _match: false, _response: { ok: false, error: { code: 'call_lead_mismatch', message: 'Anruf gehört zu einem anderen Lead' } } } }];
}
return [{ json: { _match: true } }];`
    }
  },
  output: [{ json: { _match: true } }]
});

// Gleiche zentrale Prüfung wie „Check call lead“, eigener Node für den Zweig vor „Load config“.
const qualityCheckCallLead = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check quality call lead',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const req = $('Validate request').first().json;
const WRITING = ['qualify_lead', 'create_offer', 'send_followup', 'schedule_second_call', 'send_payment_link', 'log_call_outcome', 'save_billing_address', 'report_call_quality'];
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// report_call_quality läuft vor „Load config“ und hat deshalb „Quality: find call“ statt „Find call“.
const callSource = req.tool === 'report_call_quality' ? 'Quality: find call' : 'Find call';
const call = $(callSource).all().map((i) => flat(i.json)).filter((r) => r.id)[0];
const owner = call && Array.isArray(call['Lead']) && call['Lead'].length ? String(call['Lead'][0]) : '';
const leadId = String(req.lead_id || '');
// Unbekannter Anrufer (leere lead_id) darf die Kennzahlen am gefundenen Anruf speichern; eine mitgeschickte
// fremde lead_id wird dagegen wie bei allen schreibenden Tools abgelehnt.
const emptyLeadAllowed = req.tool === 'report_call_quality' && !leadId;
if (WRITING.includes(req.tool) && owner && owner !== leadId && !emptyLeadAllowed) {
  return [{ json: { _match: false, _response: { ok: false, error: { code: 'call_lead_mismatch', message: 'Anruf gehört zu einem anderen Lead' } } } }];
}
return [{ json: { _match: true } }];`
    }
  },
  output: [{ json: { _match: true } }]
});

const callMatchesLead = ifElse({
  version: 2.2,
  config: {
    name: 'Call matches lead?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._match }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const respondMismatch = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond mismatch',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json._response }}'), options: { responseCode: 200 } }
  }
});

const routeTool = switchCase({
  version: 3.5,
  config: {
    name: 'Route by tool',
    parameters: {
      mode: 'rules',
      rules: {
        values: [
          { renameOutput: true, outputKey: 'qualify_lead', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'qualify_lead' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'create_offer', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'create_offer' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'send_followup', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'send_followup' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'schedule_second_call', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'schedule_second_call' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'send_payment_link', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'send_payment_link' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'log_call_outcome', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'log_call_outcome' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'kanaele_empfehlen', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'kanaele_empfehlen' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'save_billing_address', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'save_billing_address' }], combinator: 'and' } },
          { renameOutput: true, outputKey: 'kanal_suchen', conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate request').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'kanal_suchen' }], combinator: 'and' } }
        ]
      }
    }
  }
});

const respond = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Respond',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json }}'), options: { responseCode: 200 } }
  }
});

const qualifyPrepare = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Qualify: compute',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const u = { id: lead.id };
const has = (k) => a[k] !== undefined && a[k] !== null && a[k] !== '';
const LV = ['high', 'medium', 'low'];
if (has('active_hiring')) u['Aktiv am Rekrutieren'] = a.active_hiring === true;
if (Array.isArray(a.roles_hiring_for) && a.roles_hiring_for.length) u['Offene Rollen'] = a.roles_hiring_for.map(String).join('\\n');
if (Number.isInteger(a.number_of_roles) && a.number_of_roles >= 0) u['Anzahl Rollen'] = a.number_of_roles;
if (LV.includes(a.urgency)) u['Dringlichkeit'] = a.urgency;
if (has('timeline')) u['Zeitrahmen'] = String(a.timeline).slice(0, 200);
if (['open', 'approved', 'unclear', 'no_budget'].includes(a.budget_signal)) u['Budget-Signal'] = a.budget_signal;
if (LV.includes(a.interest_level)) u['Interesse'] = a.interest_level;
if (['decision_maker', 'influencer', 'unknown'].includes(a.decision_role)) u['Entscheider'] = a.decision_role;
if (has('contact_name')) u['Ansprechpartner'] = String(a.contact_name).slice(0, 120);
if (has('contact_role')) u['Rolle'] = String(a.contact_role).slice(0, 120);
const m = Object.assign({}, lead, u);
let score = 0;
if (m['Aktiv am Rekrutieren'] === true) score += 20;
score += ({ high: 25, medium: 15, low: 5 })[m['Dringlichkeit']] || 0;
score += ({ high: 25, medium: 15, low: 5 })[m['Interesse']] || 0;
if (m['E-Mail']) score += 10;
if (m['Telefon']) score += 5;
const roleCount = Math.max(String(m['Offene Rollen'] || '').split('\\n').filter((x) => x.trim()).length, Number(m['Anzahl Rollen']) || 0);
score += Math.min(15, 5 * roleCount);
if (['open', 'approved'].includes(m['Budget-Signal'])) score += 10;
const tl = String(m['Zeitrahmen'] || '').toLowerCase();
if (['sofort', 'immediate', '1 week', '2 week', 'woche', 'asap'].some((t) => tl.includes(t))) score += 10;
else if (['month', 'monat', '30'].some((t) => tl.includes(t))) score += 5;
score = Math.max(0, Math.min(100, score));
u['Score'] = score;
const fromScore = score >= 70 ? 'qualified' : 'reached';
const next = raise(lead['Status'], fromScore);
if (next) u['Status'] = next;
const ignored = has('current_channels') ? ['current_channels'] : [];
return [{ json: Object.assign(u, { _response: ok({ lead_id: lead.id, score: score, status: next || lead['Status'] || 'new', ignored: ignored }) }) }];`
    }
  },
  output: [{ json: { id: 'recTESTLEAD000001', Score: 55, Status: 'reached', _response: { ok: true, data: { lead_id: 'recTESTLEAD000001', score: 55, status: 'reached' } } } }]
});

const qualifyUpdate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Qualify: update lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true, ignoreFields: '_response' } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const qualifyResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Qualify result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Qualify: compute').first().json._response }];` } },
  output: [{ json: { ok: true, data: { lead_id: 'recTESTLEAD000001', score: 55, status: 'reached' } } }]
});

const offerFindExisting = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Offer: find existing',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: false, limit: 1, filterByFormula: expr("{Angebot-ID}='{{ $('Validate request').first().json.key }}'") },
    credentials: AT
  },
  output: [{ json: {} }]
});

// #136 Schritt 5: Kanäle für ein Angebot aus Kanal-Positionen (create_offer mit kanal_ids). Nur aktive; Einkauf bleibt in n8n.
// #460: Preis je Kanal = Verkaufspreis netto aus Airtable (kanalPreis), Rabatt = leadRabatt.
// Ohne Feldliste: Airtable lehnt eine Abfrage mit einem Feld ab, das es noch nicht gibt (Max Rabatt %).
const offerFindChannels = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Offer: find channels',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'StepStone (30 Tage)', 'Laufzeit Tage': 30, 'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990, 'Max Rabatt %': 5 } }]
});

// #460: Rabatt der Kampagne. Ohne lesbare Aktion gibt es keinen Rabatt.
const offerFindActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Offer: find actions',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: {} }]
});

const offerDecide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Offer: calculate',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const call = rows('Find call')[0];
const existing = rows('Offer: find existing')[0];
const reject = (c, m) => [{ json: { _action: 'reject', _response: fail(c, m) } }];
const parsePos = (t) => { try { const v = JSON.parse(t || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
if (existing) {
  const d = Math.round((existing['Rabatt'] || 0) * 1000) / 10;
  const pos = parsePos(existing['Positionen']);
  const name = pos.map((p) => p.name).join(' + ');
  return [{ json: { _action: 'done', _response: ok({ offer_id: existing['Angebot-ID'], package_name: name, positionen: pos.length ? pos : undefined, list_price: existing['Listenpreis'], discount_percent: d, final_price: existing['Endpreis'], valid_until: existing['Gültig bis'], duplicate: true }) } }];
}
if (call && Array.isArray(call['Lead']) && call['Lead'].length && call['Lead'][0] !== lead.id) return reject('call_lead_mismatch', 'Anruf gehört zu einem anderen Lead');
if (lead['DNC'] === true) return reject('lead_dnc', 'Lead steht auf DNC');
// #440: Angebote nur noch aus Kanal-Positionen (kanal_ids aus kanaele_empfehlen); der Paket-Pfad ist entfernt.
if (a.package_id != null && String(a.package_id).trim() !== '') return reject('package_not_supported', 'Pakete werden nicht mehr angeboten; Angebote nur über kanal_ids aus kanaele_empfehlen');
if (a.kanal_ids != null && !Array.isArray(a.kanal_ids)) return reject('kanal_ids_invalid', 'kanal_ids muss eine Liste sein');
const ids = Array.isArray(a.kanal_ids) ? a.kanal_ids.map((x) => String(x || '').trim()).filter(Boolean) : [];
if (!ids.length || ids.length > 3 || new Set(ids).size !== ids.length) return reject('kanal_ids_invalid', 'Ein bis drei verschiedene kanal_ids aus kanaele_empfehlen');
const active = rows('Offer: find channels');
const positionen = [];
const aktionen = rows('Offer: find actions');
const heute = DateTime.now().setZone(tz).toISODate();
const caps = [];
const aktionEnden = [];
for (const id of ids) {
  const r = active.find((c) => c.id === id);
  const preis = r ? kanalPreis(r) : null;
  if (!r || preis === null) return reject('kanal_not_found', 'Kanal nicht gefunden, nicht aktiv oder ohne gültigen Verkaufspreis: ' + id.slice(0, 40));
  // gleicher Preis wie kanaele_empfehlen: Verkaufspreis netto aus Airtable (#460)
  caps.push(leadRabatt(aktionen, lead, heute, r));
  aktionEnden.push(String((aktionenFuer(aktionen, lead, heute, r)[0] || {})['Gültig bis'] || '').slice(0, 10));
  positionen.push({ kanal_id: r.id, name: String(r['Kanal'] || '').trim(), laufzeit_tage: r['Laufzeit Tage'] == null ? null : Number(r['Laufzeit Tage']), preis_netto: preis });
}
const list = Math.round(positionen.reduce((s, p) => s + p.preis_netto * 100, 0)) / 100;
// Bei mehreren Kanälen gilt der kleinste Höchstrabatt: So bleibt jeder Kanal in seiner Grenze und über Einkauf.
const max = Math.min(...caps);
const name = positionen.map((p) => p.name).join(' + ');
let d = a.discount_percent == null ? 0 : Number(a.discount_percent);
if (!Number.isFinite(d) || d < 0) return reject('discount_invalid', 'Rabatt ungültig');
if (d > 0 && max === 0) return reject('discount_not_allowed', 'Auf diese Auswahl gibt es keinen Rabatt');
if (!(d <= Math.min(max, 100))) return reject('discount_too_high', 'Rabatt über ' + max + ' % ist nicht freigegeben');
const reason = String(a.discount_reason || '').trim();
if (d > 0 && !reason) return reject('discount_reason_missing', 'Begründung für Rabatt fehlt');
const final = Math.round(list * (100 - d)) / 100;
if (!(final > 0)) return reject('price_invalid', 'Endpreis muss über 0 liegen');
const days = Number(cfg.angebot_gueltig_tage || 7);
// Mit Rabatt gilt das Angebot höchstens bis zum letzten Tag der Aktion.
const validUntil = [DateTime.now().setZone(tz).plus({ days: days }).toISODate()].concat(d > 0 ? aktionEnden.filter(Boolean) : []).sort()[0];
const campaign = [].concat(lead['Kampagne'] || [])[0] || '';
const rec = {
  'Angebot-ID': req.key,
  'Listenpreis': list,
  'Rabatt': d / 100,
  'Rabattgrund': d > 0 ? reason.slice(0, 200) : '',
  'Endpreis': final,
  'Gültig bis': validUntil,
  'Status': 'draft',
  'Testdaten': lead['Testdaten'] === true,
  'Lead': [lead.id],
  'Kanäle': positionen.map((p) => p.kanal_id),
  'Positionen': JSON.stringify(positionen),
};
if (call) rec['Anruf'] = [call.id];
if (campaign) rec['Kampagne'] = [campaign];
const leadUpdate = { id: lead.id };
const next = raise(lead['Status'], 'proposal_pending');
if (next) leadUpdate['Status'] = next;
return [{ json: Object.assign(rec, { _action: 'create', _lead: leadUpdate, _response: ok({ offer_id: req.key, package_name: name, positionen: positionen, list_price: list, discount_percent: d, final_price: final, valid_until: validUntil }) }) }];`
    }
  },
  output: [{ json: { 'Angebot-ID': 'call-TEST-0001:create_offer:2', Endpreis: 1490, _action: 'create', _lead: { id: 'recTESTLEAD000001', Status: 'proposal_pending' }, _response: { ok: true, data: { offer_id: 'call-TEST-0001:create_offer:2' } } } }]
});

const offerRoute = switchCase({
  version: 3.5,
  config: {
    name: 'Offer: create?',
    parameters: {
      mode: 'rules',
      rules: {
        values: [
          { renameOutput: true, outputKey: 'create', conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' } }
        ]
      },
      options: { fallbackOutput: 'extra', renameFallbackOutput: 'reply' }
    }
  }
});

const offerCreate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Offer: create record',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, columns: AUTO, options: { typecast: true, ignoreFields: '_action,_lead,_response' } },
    credentials: AT
  },
  output: [{ json: { id: 'recOFFER000000001' } }]
});

const offerLeadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Offer: lead payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Offer: calculate').first().json._lead }];` } },
  output: [{ json: { id: 'recTESTLEAD000001', Status: 'proposal_pending' } }]
});

const offerUpdateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Offer: update lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const offerResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Offer result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Offer: calculate').first().json._response }];` } },
  output: [{ json: { ok: true, data: { offer_id: 'call-TEST-0001:create_offer:2' } } }]
});

const fuFindOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Follow-up: find offer',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: false, limit: 1, filterByFormula: expr("{Angebot-ID}='{{ String($('Validate request').first().json.args.offer_id || '-').replace(/[^A-Za-z0-9_:-]/g, '') }}'") },
    credentials: AT
  },
  output: [{ json: {} }]
});

// #627: Kanäle für die Mail „Unterlagen“. Preise bleiben in n8n; sie prüfen nur, ob der Kanal anbietbar ist.
const fuChannels = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Follow-up: list channels',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Nur für material. Nicht lesbar: Angebot und Zusammenfassung gehen trotzdem raus, material antwortet channels_unavailable (#627).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'StepStone (30 Tage)', 'Laufzeit Tage': 30, Leistungen: 'Text', 'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990 } }]
});

const fuPrepare = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Follow-up: prepare',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const offer = rows('Follow-up: find offer')[0];
const eur = (n) => Number(n).toLocaleString('de-DE', { style: 'currency', currency: 'EUR' });
const reject = (c, m) => [{ json: { _action: 'reject', _response: fail(c, m) } }];
const type = a.followup_type;
if (!['offer', 'recap', 'material'].includes(type)) return reject('followup_type_invalid', 'followup_type ungültig');
// #523 (M17): Versand nur an eine bestätigte Adresse. Das Kennzeichen setzt der Agent-Code aus seinem Zustand
// (confirm_email), nicht das Modell; ohne Kennzeichen geht nichts raus (fail-closed).
if (a.email_confirmed !== true) return reject('email_not_confirmed', 'E-Mail-Adresse ist nicht bestätigt. Erst zurücklesen, bestätigen lassen und mit confirm_email festhalten.');
const mitLaufzeit = (name, tage) => name + (tage && !/Tage/i.test(name) ? ', ' + tage + ' Tage' : '');
const vars = {};
let angebotId = '';
if (type === 'offer') {
  if (!offer) return reject('offer_not_found', 'Angebot nicht gefunden');
  if (!Array.isArray(offer['Lead']) || offer['Lead'][0] !== lead.id) return reject('offer_lead_mismatch', 'Angebot gehört zu einem anderen Lead');
  if (!['draft', 'sent'].includes(offer['Status'])) return reject('offer_not_open', 'Angebot ist nicht mehr offen');
  let pos = [];
  try { pos = JSON.parse(offer['Positionen'] || '[]'); } catch (e) { pos = []; }
  if (!Array.isArray(pos)) pos = [];
  angebotId = offer.id;
  if (!pos.length) return reject('offer_positions_missing', 'Angebot hat keine Kanal-Positionen (Altangebot); bitte neu über create_offer mit kanal_ids anlegen');
  // Angebot aus Kanal-Positionen (#136 Schritt 5): Name je Kanal, Laufzeit und Verkaufspreis netto
  vars.paket = pos.map((p) => p.name).join(' + ');
  vars.leistungen = '\\n' + pos.map((p) => '- ' + mitLaufzeit(p.name, p.laufzeit_tage) + ': ' + eur(p.preis_netto) + ' netto').join('\\n');
  vars.endpreis = eur(offer['Endpreis']);
  // #213: Rabatt mit Name der Aktion (Rabattgrund beginnt dann mit „Aktion“); für eine Zeile in offer_v1
  const rp = Math.round(Number(offer['Rabatt'] || 0) * 1000) / 10;
  vars.rabatt = rp > 0 ? String(rp).replace('.', ',') + ' %' + (offer['Rabattgrund'] ? ' (' + String(offer['Rabattgrund']).slice(0, 120) + ')' : '') : 'kein Rabatt';
  vars.gueltig_bis = DateTime.fromISO(offer['Gültig bis']).toFormat('dd.MM.yyyy');
}
if (type === 'recap') {
  vars.zusammenfassung = String(a.summary || '').trim();
  vars.naechster_schritt = String(a.agreed_next_contact || '').trim();
}
if (type === 'material') {
  // #627 (Entscheidung Denis, 2026-12-22): die empfohlenen Kanäle mit Leistung und Laufzeit, ohne Preis. Der Agent
  // schickt nur kanal_ids; alle Texte kommen aus Airtable. Ohne gültige Kanäle geht keine Mail raus.
  const ids = (Array.isArray(a.kanal_ids) ? a.kanal_ids : []).map((x) => String(x || '').trim()).filter(Boolean);
  if (!ids.length) return reject('kanal_ids_missing', 'Für die Unterlagen fehlen die Kanäle: ein bis drei kanal_ids aus kanaele_empfehlen angeben; ist noch nichts empfohlen, zuerst kanaele_empfehlen aufrufen');
  if (ids.length > 3 || new Set(ids).size !== ids.length) return reject('kanal_ids_invalid', 'Ein bis drei verschiedene kanal_ids aus kanaele_empfehlen');
  // Nach einem Lesefehler liefert der Node ein Fehler-Item oder seine Eingabe; beides hat kein Feld „Kanal“.
  const active = rows('Follow-up: list channels').filter((r) => r['Kanal']);
  if (!active.length) return reject('channels_unavailable', 'Die Kanäle sind gerade nicht lesbar oder keiner ist aktiv; die Unterlagen wurden nicht gesendet');
  const zeilen = [];
  for (const id of ids) {
    const r = active.find((c) => c.id === id);
    if (!r || kanalPreis(r) === null) return reject('kanal_not_found', 'Kanal nicht gefunden, nicht aktiv oder nicht anbietbar: ' + id.slice(0, 40));
    const leistungen = leistungenOf(r['Leistungen']);
    zeilen.push('- ' + mitLaufzeit(String(r['Kanal'] || '').trim(), r['Laufzeit Tage']) + (leistungen.length ? ': ' + leistungen.join('; ') : ''));
  }
  vars.kanaluebersicht = zeilen.join('\\n');
  vars.rueckruf = String(a.agreed_next_contact || '').trim();
}
return [{ json: { _action: 'send', zweck: type, lead_id: lead.id, empfaenger: String(a.email || '').trim(), fu_id: req.key, angebot_id: angebotId, vars: vars } }];`
    }
  },
  output: [{ json: { _action: 'send', zweck: 'offer', lead_id: 'recTESTLEAD000001', empfaenger: 'anna@example.com', fu_id: 'call-TEST-0001:send_followup:3', angebot_id: 'recOFFER000000001', vars: { paket: 'Paket M' } } }]
});

const fuCanSend = ifElse({
  version: 2.2,
  config: {
    name: 'Follow-up: send?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'send' }], combinator: 'and' } }
  }
});

const fuSendMail = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Follow-up: send mail',
    parameters: { source: 'database', workflowId: MAIL_WF, mode: 'once', options: { waitForSubWorkflow: true } }
  },
  output: [{ json: { ok: true, data: { fu_id: 'call-TEST-0001:send_followup:3', status: 'sent' } } }]
});

const fuOfferSent = ifElse({
  version: 2.2,
  config: {
    name: 'Follow-up: offer sent?',
    parameters: {
      conditions: {
        options: COND,
        conditions: [
          { leftValue: expr('{{ $json.ok }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } },
          { leftValue: expr("{{ $('Follow-up: prepare').first().json.angebot_id }}"), operator: { type: 'string', operation: 'notEmpty', singleValue: true } }
        ],
        combinator: 'and'
      }
    }
  }
});

const fuOfferPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Follow-up: offer payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: { id: $('Follow-up: prepare').first().json.angebot_id, 'Status': 'sent', 'Gesendet am': new Date().toISOString() } }];` } },
  output: [{ json: { id: 'recOFFER000000001', Status: 'sent' } }]
});

const fuUpdateOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Follow-up: mark offer sent',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recOFFER000000001' } }]
});

const fuResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Follow-up result',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Follow-up: prepare').first().json;
if (p._action !== 'send') return [{ json: p._response }];
const m = $('Follow-up: send mail').first().json;
return [{ json: m && typeof m.ok === 'boolean' ? m : { ok: false, error: { code: 'mail_failed', message: 'Mail-Baustein ohne Antwort' } } }];`
    }
  },
  output: [{ json: { ok: true, data: { fu_id: 'call-TEST-0001:send_followup:3', status: 'sent' } } }]
});

const terminFindExisting = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Appointment: find existing',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_TERMINE, returnAll: false, limit: 1, filterByFormula: expr("{Termin-ID}='{{ $('Validate request').first().json.key }}'") },
    credentials: AT
  },
  output: [{ json: {} }]
});

const terminPrepare = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Appointment: check slot',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const call = rows('Find call')[0];
const existing = rows('Appointment: find existing')[0];
const done = existing ? [{ json: { _action: 'done', _response: ok({ termin_id: existing['Termin-ID'], start: existing['Start'], duplicate: true }) } }] : null;
// Termin steht, dieser Anruf hält den Lead aber noch: Lead-Update und Mail können fehlen. Der Ablauf läuft dann noch einmal;
// Termin (Termin-ID) und Mail (FU-ID) entstehen dabei nicht doppelt, der Kalendereintrag bleibt.
if (done && !(existing['Status'] === 'scheduled' && holdsLead(lead, call))) return done;
const reject = (c, m) => done || [{ json: { _action: 'reject', _response: fail(c, m) } }];
if (lead['DNC'] === true) return reject('lead_dnc', 'Lead steht auf DNC');
// Bei einer Wiederholung gilt die eingetragene Zeit: Der Kalendereintrag bleibt stehen, Airtable und Mail müssen dazu passen.
const start = DateTime.fromISO(String((existing ? existing['Start'] : a.start_iso) || ''), { setZone: true }).setZone(tz);
if (!start.isValid) return reject('start_invalid', 'Startzeit ungültig (ISO 8601 erwartet)');
const now = DateTime.now().setZone(tz);
if (start < now.plus({ minutes: 30 })) return reject('start_too_soon', 'Termin muss mindestens 30 Minuten in der Zukunft liegen');
if (start > now.plus({ days: 60 })) return reject('start_too_far', 'Termin höchstens 60 Tage im Voraus');
const topic = String(a.topic || '').trim();
if (!topic) return reject('topic_missing', 'Thema des Zweittermins fehlt (topic): Anliegen und Stand des Gesprächs angeben');
const dur = Number(cfg.termin_dauer_min || 20);
const end = start.plus({ minutes: dur });
// #508: Wochenende fest gesperrt, auch wenn call_days 6 oder 7 enthält.
const days = String(cfg.call_days || '1,2,3,4,5').split(',').map((x) => Number(x.trim())).filter((x) => x >= 1 && x <= 5);
// #639: Sperrtage wie beim Rückruf (isCallDay); an dem Tag wählt der Dispatcher nicht.
const blocked = String(cfg.sperrtage || '').split(/[\\s,;]+/).map((x) => x.trim()).filter(Boolean);
const isCallDay = (d) => days.includes(d.weekday) && !blocked.includes(d.toISODate());
const hm = (s, d) => { const p = String(s || d).split(':'); return start.set({ hour: Number(p[0]), minute: Number(p[1] || 0), second: 0, millisecond: 0 }); };
if (!isCallDay(start) || start < hm(cfg.call_window_start, '09:00') || end > hm(cfg.call_window_end, '17:00') || start > hm(cfg.call_window_end, '17:00').minus({ minutes: 15 })) {
  return reject('outside_call_hours', 'Termin liegt außerhalb der Anrufzeiten (' + (cfg.call_window_start || '09:00') + '–' + (cfg.call_window_end || '17:00') + ', Tage ' + (days.join(',') || 'keine: Config call_days enthält keinen Werktag') + (blocked.includes(start.toISODate()) ? '; ' + start.toFormat('dd.MM.yyyy') + ' ist gesperrt' : '') + ')');
}
const cal = cfg.kalender_dienst || '';
if (!['google_calendar', 'none', ''].includes(cal)) return reject('calendar_unsupported', 'kalender_dienst "' + cal + '" ist nicht angebunden');
const durch = cfg.zweittermin_durch === 'mensch' ? 'mensch' : 'agent';
const email = String(a.email || '').trim();
// #523 (M17): Bestätigungsmail nur an eine bestätigte Adresse; sonst wird auch der Termin nicht eingetragen.
if (email && a.email_confirmed !== true) return reject('email_not_confirmed', 'E-Mail-Adresse ist nicht bestätigt. Erst bestätigen lassen und mit confirm_email festhalten, oder den Termin ohne email eintragen.');
return [{ json: {
  _action: 'create',
  calendar: cal === 'google_calendar' && !existing,
  event_id: (existing && existing['Kalender-Event-ID']) || '',
  calendar_id: cfg.kalender_id || '',
  start: start.toISO(),
  end: end.toISO(),
  dauer: dur,
  durch: durch,
  email: email,
  title: 'StepSales Zweittermin: ' + (lead['Firma'] || ''),
  description: 'Thema: ' + topic + '\\nAnsprechpartner: ' + (lead['Ansprechpartner'] || '-') + '\\nTelefon: ' + (lead['Telefon'] || '-') + '\\nDurchführung: ' + durch + '\\nTermin-ID: ' + req.key,
  topic: topic.slice(0, 500),
  lead_id: lead.id,
  lead_status: lead['Status'] || 'new',
  testdaten: lead['Testdaten'] === true,
  call_rec: call ? call.id : '',
  termin_label: start.setLocale('de').toFormat("cccc, dd.MM.yyyy 'um' HH:mm 'Uhr'"),
} }];`
    }
  },
  output: [{ json: { _action: 'create', calendar: true, calendar_id: 'kalender@example.com', start: '2026-12-01T10:30:00.000+01:00', end: '2026-12-01T10:50:00.000+01:00', durch: 'agent', email: 'anna@example.com', title: 'StepSales Zweittermin', description: 'Thema', lead_id: 'recTESTLEAD000001', lead_status: 'reached', testdaten: true, call_rec: 'recCALL0000000001', termin_label: 'Dienstag, 01.12.2026 um 10:30 Uhr' } }]
});

const terminCanCreate = ifElse({
  version: 2.2,
  config: {
    name: 'Appointment: create?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' } }
  }
});

const terminNeedsCalendar = ifElse({
  version: 2.2,
  config: {
    name: 'Appointment: calendar?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.calendar }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const terminCalendar = node({
  type: 'n8n-nodes-base.googleCalendar',
  version: 1.3,
  config: {
    name: 'Appointment: calendar event',
    parameters: {
      resource: 'event',
      operation: 'create',
      calendar: { __rl: true, mode: 'id', value: expr('{{ $json.calendar_id }}') },
      start: expr('{{ $json.start }}'),
      end: expr('{{ $json.end }}'),
      additionalFields: { summary: expr('{{ $json.title }}'), description: expr('{{ $json.description }}'), sendUpdates: 'none', visibility: 'private' }
    },
    credentials: { googleCalendarOAuth2Api: newCredential('StepSales Google Calendar') }
  },
  output: [{ json: { id: 'evt0000000001', htmlLink: 'https://calendar.google.com/event?eid=x' } }]
});

const terminBuild = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Appointment: build records',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Appointment: check slot').first().json;
const calRan = $('Appointment: calendar event').isExecuted;
const eventId = calRan ? String($('Appointment: calendar event').first().json.id || '') : (p.event_id || '');
const rec = {
  'Termin-ID': $('Validate request').first().json.key,
  'Start': p.start,
  'Dauer Min': p.dauer,
  'Durchführung': p.durch,
  'Status': 'scheduled',
  'Kalender-Event-ID': eventId,
  'Kontext für Agent': p.topic,
  'Testdaten': p.testdaten,
  'Lead': [p.lead_id],
};
if (p.call_rec) rec['Erstgespräch'] = [p.call_rec];
return [{ json: rec }];`
    }
  },
  output: [{ json: { 'Termin-ID': 'call-TEST-0001:schedule_second_call:4', Start: '2026-12-01T10:30:00.000+01:00', Status: 'scheduled', Lead: ['recTESTLEAD000001'] } }]
});

const terminCreate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Appointment: create record',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_TERMINE,
      columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Termin-ID'], schema: [{ id: 'Termin-ID', displayName: 'Termin-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true }] },
      options: { typecast: true }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTERMIN00000001' } }]
});

const terminLeadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Appointment: lead payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Appointment: check slot').first().json;
const RANK = ['new', 'reached', 'qualified', 'proposal_pending', 'second_call_scheduled', 'negotiating', 'verbally_closed', 'payment_pending', 'paid', 'onboarding_pending', 'fulfilled'];
const u = { id: p.lead_id, 'Nächster Schritt': 'second_appointment_booked' };
const cur = p.lead_status;
if (RANK.includes(cur) && RANK.indexOf(cur) < RANK.indexOf('second_call_scheduled')) u['Status'] = 'second_call_scheduled';
if (p.durch === 'agent') {
  u['Nächster Versuch'] = p.start;
  u['Wählbar'] = true;
  u['Versuche'] = 0;
} else {
  u['Wählbar'] = false;
}
return [{ json: u }];`
    }
  },
  output: [{ json: { id: 'recTESTLEAD000001', Status: 'second_call_scheduled' } }]
});

const terminUpdateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Appointment: update lead',
    retryOnFail: true,
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const terminHasEmail = ifElse({
  version: 2.2,
  config: {
    name: 'Appointment: confirm by mail?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Appointment: check slot').first().json.email }}"), operator: { type: 'string', operation: 'notEmpty', singleValue: true } }], combinator: 'and' } }
  }
});

const terminMailInput = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Appointment: mail input',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Appointment: check slot').first().json;
return [{ json: { zweck: 'appointment_confirmation', lead_id: p.lead_id, empfaenger: p.email, fu_id: $('Validate request').first().json.key + ':mail', angebot_id: '', vars: { termin: p.termin_label } } }];`
    }
  },
  output: [{ json: { zweck: 'appointment_confirmation', lead_id: 'recTESTLEAD000001', empfaenger: 'anna@example.com', fu_id: 'call-TEST-0001:schedule_second_call:4:mail', vars: { termin: 'Dienstag' } } }]
});

const terminSendMail = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Appointment: send confirmation',
    parameters: { source: 'database', workflowId: MAIL_WF, mode: 'once', options: { waitForSubWorkflow: true } }
  },
  output: [{ json: { ok: true, data: { fu_id: 'call-TEST-0001:schedule_second_call:4:mail', status: 'sent' } } }]
});

const terminResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Appointment result',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Appointment: check slot').first().json;
if (p._action !== 'create') return [{ json: p._response }];
const mailRan = $('Appointment: send confirmation').isExecuted;
const mail = mailRan ? $('Appointment: send confirmation').first().json : null;
return [{ json: { ok: true, data: {
  termin_id: $('Validate request').first().json.key,
  start: p.start,
  durchfuehrung: p.durch,
  confirmation_mail: mail ? (mail.ok ? 'sent' : 'failed: ' + ((mail.error && mail.error.code) || 'unknown')) : 'not_requested',
} } }];`
    }
  },
  output: [{ json: { ok: true, data: { termin_id: 'call-TEST-0001:schedule_second_call:4', start: '2026-12-01T10:30:00.000+01:00' } } }]
});

// send_payment_link (#144, ADR-0024): prüft hier, was ohne Stripe prüfbar ist, und ruft dann „StepSales – Zahlung“ (Create invoice) auf.
// Solange Config.payment_enabled nicht 'true' ist, wird der Sub-Workflow gar nicht aufgerufen.
const paymentCheck = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Payment link: check',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const reject = (c, m) => [{ json: { _action: 'reply', _response: fail(c, m) } }];
if (cfg.payment_enabled !== 'true') return reject('payment_not_enabled', 'Rechnungen sind noch nicht freigeschaltet. Angebot per Mail senden; das Team schickt die Rechnung.');
const offerId = String(a.offer_id || '').trim();
if (!offerId) return reject('offer_not_found', 'offer_id fehlt');
const email = String(a.email || '').trim();
if (!/^[^@\\s]+@[^@\\s]+[.][^@\\s]+$/.test(email)) return reject('invalid_email', 'E-Mail ungültig');
// #523 (M17): Kaufzusage und bestätigte Adresse als Kennzeichen aus dem Zustand des Agent-Codes; ohne sie keine Rechnung.
if (a.purchase_confirmed !== true) return reject('purchase_not_confirmed', 'Keine ausdrückliche Kaufzusage. Erst fragen, ob die Person verbindlich bestellen will.');
if (a.email_confirmed !== true) return reject('email_not_confirmed', 'E-Mail-Adresse ist nicht bestätigt. Erst zurücklesen, bestätigen lassen und mit confirm_email festhalten.');
if (lead['DNC'] === true || lead['Status'] === 'dnc') return reject('lead_dnc', 'Lead steht auf DNC');
const one = (v) => String(v == null ? '' : v).replace(/\\s+/g, ' ').trim();
// #523: Die Anschrift zählt nur, wenn save_billing_address sie als bestätigt gespeichert hat („Rechnungsanschrift bestätigt am“).
if (one(lead['Rechnung Straße']).length < 3 || !/^\\d{5}$/.test(one(lead['Rechnung PLZ'])) || one(lead['Rechnung Ort']).length < 2 || !one(lead['Rechnungsanschrift bestätigt am'])) return reject('billing_address_missing', 'Rechnungsanschrift fehlt. Erst Firmenname, Straße mit Hausnummer, PLZ und Ort bestätigen lassen und mit save_billing_address speichern.');
return [{ json: { _action: 'invoice', angebot_id: offerId, email: email, lead_id: lead.id } }];`
    }
  },
  output: [{ json: { _action: 'invoice', angebot_id: 'call-TEST-0001:create_offer:2', email: 'anna@example.com', lead_id: 'recTESTLEAD000001' } }]
});

const paymentCanInvoice = ifElse({
  version: 2.2,
  config: {
    name: 'Payment link: create?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'invoice' }], combinator: 'and' } }
  }
});

const paymentInvoice = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Payment link: create invoice',
    parameters: { source: 'database', workflowId: ZAHLUNG_WF, mode: 'once', options: { waitForSubWorkflow: true } }
  },
  output: [{ json: { ok: true, data: { payment_ref: 'in_TEST000000001', invoice_number: 'SA-0001', amount: 1773.1, due_date: '2026-12-10', existing: false, sent: true } } }]
});

const paymentResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Payment link result',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const c = $('Payment link: check').first().json;
if (c._action !== 'invoice') return [{ json: c._response }];
const r = $('Payment link: create invoice').first().json;
if (!r || typeof r.ok !== 'boolean') return [{ json: { ok: false, error: { code: 'payment_failed', message: 'Zahlungs-Baustein ohne Antwort' } } }];
if (!r.ok) return [{ json: r }];
const d = r.data || {};
// Versand nicht belegt (sent fehlt oder ist nicht true): nie als verschickt melden. Gilt für die offene Rechnung aus einem
// früheren Aufruf und, als zweite Linie, für eine neue (#523, Graphify PR #569): „Zahlung“ antwortet dort heute schon mit
// ok:false, aber ein „sent“ hier darf nicht davon abhängen.
if (d.sent !== true) return [{ json: { ok: false, error: { code: 'invoice_send_failed', message: 'Die Rechnung ist angelegt, wurde aber nicht verschickt. Das Team verschickt sie.' } } }];
// Der Link zur Bezahlseite geht nicht an das Modell: Er steht in der Mail von Stripe, am Telefon ist er nutzlos.
return [{ json: { ok: true, data: { payment_ref: d.payment_ref, status: d.existing === true ? 'already_sent' : 'sent', invoice_number: d.invoice_number || null, amount: d.amount, due_date: d.due_date || null } } }];`
    }
  },
  output: [{ json: { ok: true, data: { payment_ref: 'in_TEST000000001', status: 'sent' } } }]
});

// save_billing_address (#143, ADR-0025): im Gespräch bestätigte Rechnungsanschrift am Lead speichern.
const billingCompute = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Billing address: compute',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const reject = (c, m) => [{ json: { _action: 'reply', _response: fail(c, m) } }];
const one = (v, n) => String(v == null ? '' : v).replace(/\\s+/g, ' ').trim().slice(0, n);
if (a.confirmed !== true) return reject('address_not_confirmed', 'Anschrift erst vorlesen und von der Person bestätigen lassen (confirmed=true)');
const company = one(a.company_name, 200);
const street = one(a.street, 200);
const plz = one(a.postal_code, 10);
const city = one(a.city, 120);
const missing = [];
if (company.length < 2) missing.push('company_name');
if (street.length < 3) missing.push('street');
if (!/^\\d{5}$/.test(plz)) missing.push('postal_code');
if (city.length < 2) missing.push('city');
if (missing.length) return reject('address_incomplete', 'Fehlt oder ungültig: ' + missing.join(', '));
return [{ json: { _action: 'save', id: lead.id, 'Rechnungsempfänger': company, 'Rechnung Straße': street, 'Rechnung PLZ': plz, 'Rechnung Ort': city, 'Rechnungsanschrift bestätigt am': DateTime.now().toUTC().toISO(), _response: ok({ lead_id: lead.id, company_name: company, street: street, postal_code: plz, city: city }) } }];`
    }
  },
  output: [{ json: { _action: 'save', id: 'recTESTLEAD000001', 'Rechnungsempfänger': 'TEST Musterbau GmbH', 'Rechnung Straße': 'Teststraße 1', 'Rechnung PLZ': '10115', 'Rechnung Ort': 'Berlin', _response: { ok: true, data: { lead_id: 'recTESTLEAD000001' } } } }]
});

const billingCanSave = ifElse({
  version: 2.2,
  config: {
    name: 'Billing address: save?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'save' }], combinator: 'and' } }
  }
});

const billingUpdate = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Billing address: update lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true, ignoreFields: '_response,_action' } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const billingResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Billing address result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Billing address: compute').first().json._response }];` } },
  output: [{ json: { ok: true, data: { lead_id: 'recTESTLEAD000001' } } }]
});

const outcomeNeedsCampaign = ifElse({
  version: 2.2,
  config: {
    name: 'Outcome: inbound with campaign?',
    parameters: { conditions: { options: COND, conditions: [
      { leftValue: expr("{{ $('Find call').first().json.Typ }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'inbound' },
      { leftValue: expr("{{ String([].concat($('Get lead').first().json.Kampagne || [])[0] || '') }}"), operator: { type: 'string', operation: 'notEmpty', singleValue: true }, rightValue: '' }
    ], combinator: 'and' } }
  }
});

const outcomeCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Outcome: find campaign',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Kampagne des Anrufers: Ist sie beendet, läuft sein gewünschter Rückruf in Config.inbound_kampagne (#639). Ein Lesefehler hält das Ergebnis nicht auf; dann bleibt die Kampagne.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: false, limit: 1, filterByFormula: expr("RECORD_ID()='{{ [].concat($('Get lead').first().json.Kampagne || [])[0] }}'"), options: { fields: ['Status', 'Ende'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTKAMPAGNE01', Status: 'Aktiv' } }]
});

const outcomeDecide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Outcome: decide',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const lead = flat($('Get lead').first().json);
const call = rows('Find call')[0];
const reject = (c, m) => [{ json: { _action: 'reject', _response: fail(c, m) } }];
const AGENT = ['closed', 'second_appointment_booked', 'offer_promised', 'material_promised', 'callback_agreed', 'no_fit', 'no_interest', 'dnc_requested', 'wrong_person'];
const TECH = ['no_answer', 'voicemail', 'failed'];
const technical = a.technical === true;
let outcome = a.outcome;
if (!(technical ? TECH.concat(AGENT) : AGENT).includes(outcome)) return reject('outcome_invalid', 'outcome ungültig');
if (call && Array.isArray(call['Lead']) && call['Lead'].length && call['Lead'][0] !== lead.id) return reject('call_lead_mismatch', 'Anruf gehört zu einem anderen Lead');
const now = DateTime.now().setZone(tz);
// #637: Die Person will einen Menschen sprechen. Ein Kollege ruft zurück (Entscheidung Denis, 2026-12-22), intern bis
// Ende des nächsten Werktags. Die Agentin ruft nicht an, bis ein Mensch Wählbar wieder einschaltet. Merkmal ist die
// Fehlernotiz, solange Wählbar aus ist. Gemeldet wird über das Fehler-Log: „Alert“ schickt error per Telegram und Mail
// und versucht es bei jedem Lauf erneut, bis eine Nachricht rausging. Ein Sperrwunsch geht vor.
const HUMAN = 'Person möchte einen Menschen sprechen';
const humanWish = a.human_requested === true && outcome !== 'dnc_requested';
const humanOpen = lead['Wählbar'] !== true && String(lead['Fehlernotiz'] || '').includes(HUMAN);
const humanDue = () => {
  const off = String(cfg.sperrtage || '').split(/[\\s,;]+/);
  let d = now.plus({ days: 1 });
  for (let g = 0; g < 90 && (d.weekday > 5 || off.includes(d.toISODate())); g += 1) d = d.plus({ days: 1 });
  return d.setLocale('de').toFormat('ccc, dd.MM.yyyy');
};
// Schon zugesagte Zeiten braucht der Kollege: Die Agentin ruft dann nicht an, und „Rückruf am“ wird geleert.
const humanAgreed = (result) => {
  const raw = String(a.callback_iso || lead['Rückruf am'] || '').trim();
  const d = DateTime.fromISO(raw, { zone: tz });
  const day = d.setLocale('de').toFormat('ccc, dd.MM.yyyy');
  const unit = raw.includes('W') ? 'week' : raw.includes('T') ? 'minute' : 'day';
  // Vergangen heißt erledigt, z. B. der Rückruf, der gerade geführt wird
  const when = !d.isValid || d < now.startOf(unit) ? '' : unit === 'week' ? 'Woche ab ' + day : unit === 'day' ? day : day + d.toFormat(', HH:mm') + ' Uhr';
  return (when ? ' Vereinbart: ' + when + '.' : '') + (result === 'second_appointment_booked' ? ' Zweittermin in Termine.' : '');
};
// Ein Eintrag je Lead; Alert gesendet = aus, damit auch ein neuer Wunsch oder der Sperrwunsch gemeldet wird. Nur IDs (Regel 17).
const teamLog = (kind, text) => ({
  'Kurztext': kind + ' · ' + lead.id, 'Zeit': now.toUTC().toISO(), 'Quelle': 'n8n', 'Stufe': 'error', 'Workflow': 'StepSales – Agent-Tools',
  'Meldung': text + ' Lead: https://airtable.com/appLXW1HK6fe213yO/tblaT64e3mBSfULhx/' + lead.id,
  'Lead-ID': lead.id, 'Call-ID': req.call_id, 'Alert gesendet': false, 'Erledigt': false, 'Testdaten': lead['Testdaten'] === true,
});
const humanLog = (text) => teamLog(HUMAN, text);
const holdForHuman = (u, result) => {
  const due = humanDue();
  const agreed = humanAgreed(result);
  // Notizen zur Planung der Agentin („Standard-Rückruf gesetzt“) gelten nicht mehr, andere bleiben stehen
  const old = result !== 'callback_agreed' && u['Fehlernotiz'] ? ' · ' + u['Fehlernotiz'] : '';
  Object.assign(u, { 'Wählbar': false, 'Slot': null, 'Nächster Versuch': null, 'Rückruf am': null });
  u['Fehlernotiz'] = now.toFormat('dd.MM.yyyy HH:mm') + ' ' + HUMAN + ' – Kollege ruft zurück bis Ende ' + due + '.' + agreed + old;
  return humanLog(lead['DNC'] === true ? 'Achtung, am Lead steht ein Sperrwunsch: vor einem Anruf klären.' : 'Rückruf durch den Callcenter-Vertrieb bis Ende ' + due + '.' + agreed);
};
const noHumanCall = () => humanLog('Nicht mehr anrufen: Sperrwunsch nach dem Wunsch, einen Menschen zu sprechen.');
// #611: offene Fragen der Person, bereinigt und begrenzt. Namen kann der Code nicht erkennen; die
// Agentin wird im Tool-Text angewiesen, keine zu nennen. E-Mail-Adressen bleiben im Klartext
// (Entscheidung Owner, 2026-12-24); Links und Telefonnummern entfernt der Code.
const cleanQuestions = (v) => {
  if (!Array.isArray(v)) return [];
  const out = [];
  let used = 0;
  const fit = (text, limit) => {
    if (limit <= 0) return '';
    if (text.length <= limit) return text;
    if (limit === 1) return '…';
    let cut = text.slice(0, limit - 1).trimEnd();
    const space = cut.lastIndexOf(' ');
    if (space > 0) cut = cut.slice(0, space).trimEnd();
    return cut + '…';
  };
  for (const item of v) {
    if (typeof item !== 'string') continue;
    let t = item
      // Links mit Protokoll, www. oder reiner Domain; keine Domain innerhalb einer E-Mail-Adresse.
      .replace(/(?<![@\\w.-])(?:https?:\\/\\/|www\\.|(?:[a-z0-9-]+\\.)+[a-z]{2,})\\S*/gi, '[Link entfernt]')
      // Datum (2026-12-23, 23.12.2026) bleibt. Gruppierte Beträge wie 1.000.000 bleiben mit Währung/Einheit
      // oder nach einem Betrags-/Mengenwort erhalten; 612.345.678 ohne Kontext bleibt Telefonnummer.
      .replace(/(?<!\\w)(?:(20\\d{2}-\\d{2}-\\d{2}|\\d{1,2}\\.\\d{1,2}\\.20\\d{2})(?![.-]?\\d)|\\+?\\d[\\d\\s/().,\\u2010-\\u2015\\u2212-]{5,}\\d)/g, (m, date, offset, whole) => {
        if (date || (m.match(/\\d/g) || []).length < 7) return m;
        if (/^[1-9]\\d{0,2}(?:\\.\\d{3}){2,}(?:,\\d{1,2})?$/.test(m)) {
          const before = whole.slice(Math.max(0, offset - 40), offset);
          const after = whole.slice(offset + m.length, offset + m.length + 20);
          if (/^\\s?(?:€|Euro\\b|EUR\\b|Stück\\b)/.test(after)) return m;
          if (/(?:Rabatt|Preis|Budget|Betrag|kostet|Menge|Anzahl|Summe)(?:\\s+(?:ab|von|bis|über|unter|für|fuer|ca\\.?|etwa|rund|circa))?\\s*$/i.test(before)) return m;
        }
        return '[Nummer entfernt]';
      })
      .replace(/\\s+/g, ' ')
      .trim()
      .replace(/^[-*•]\\s*/, '');
    if (!t) continue;
    const remaining = 10000 - used - (out.length ? 1 : 0);
    if (remaining <= 0) break;
    if (t.length > remaining) {
      if (remaining < 2) break;
      t = fit(t, remaining);
    }
    if (out.some((x) => x.toLowerCase() === t.toLowerCase())) continue;
    used += (out.length ? 1 : 0) + t.length;
    out.push(t);
    if (out.length >= 5) break;
  }
  return out;
};
const openQuestions = cleanQuestions(a.open_questions);
let repairLead = false;
if (call && call['Ergebnis']) {
  const prev = call['Ergebnis'];
  // #516: Ein Sperrwunsch geht nie verloren. Er stuft ein schon gespeichertes Ergebnis hoch (z. B. erst
  // Rückruf, dann „rufen Sie nicht mehr an“), und ein Lead ohne DNC nach gespeichertem dnc_requested
  // (Lead-Update war gescheitert) bekommt die Sperre bei der Wiederholung nachgetragen.
  // Hochstufen und Nachtragen nur kurz nach dem Anruf (Gesprächsende bzw. Wiederholung durch den
  // Agenten), damit eine späte Wiederholung keine von Hand aufgehobene Sperre zurücksetzt (PR #531).
  const recent = !call['Ende'] || now.diff(DateTime.fromISO(call['Ende'])).as('hours') < 24;
  const upgrade = outcome === 'dnc_requested' && prev !== 'dnc_requested' && recent;
  // Bis 24 h nach Anrufende trägt jede Wiederholung eine fehlende Sperre nach; dnc_requested bleibt (#533).
  // Fehlt Ende, gilt der Anruf als frisch: lieber eine Sperre zu viel als eine verlorene (Entscheidung Denis E6).
  const repair = prev === 'dnc_requested' && lead['DNC'] !== true && recent;
  if (upgrade || repair) {
    const ud = { id: lead.id, 'Reserviert bis': null, 'DNC': true, 'Wählbar': false, 'Slot': null, 'Nächster Versuch': null, 'Rückruf am': null };
    const nd = raise(lead['Status'], 'dnc');
    if (nd) ud['Status'] = nd;
    const rec = { 'Call-ID': req.call_id, 'Ergebnis': 'dnc_requested' };
    if (prev !== 'dnc_requested') {
      // Der Hinweis auf den Sperrwunsch bleibt immer erhalten; gekürzt wird die alte Zusammenfassung.
      const note = ('Sperrwunsch nach Ergebnis ' + prev + (a.summary ? ': ' + String(a.summary).trim() : '')).slice(0, 1000);
      const old = String(call['Zusammenfassung'] || '').trim().slice(0, 2000 - note.length - 1);
      rec['Zusammenfassung'] = [old, note].filter(Boolean).join('\\n');
    }
    if (openQuestions.length) rec._questions = openQuestions.join('\\n');
    const info = upgrade ? { upgraded_from: prev } : { repaired: true };
    if (humanOpen) ud['Fehlernotiz'] = null;
    return [{ json: Object.assign(rec, { _action: 'store', _lead: ud, _log: humanOpen ? noHumanCall() : null, _response: ok(Object.assign({ stored: true, outcome: 'dnc_requested' }, info)) }) }];
  }
  // #637: Wunsch nach dem gespeicherten Ergebnis oder Wiederholung nach gescheitertem Lead-Update: nachtragen
  if (humanWish && prev !== 'dnc_requested' && recent) {
    const uh = { id: lead.id, 'Reserviert bis': null };
    const lh = holdForHuman(uh, prev);
    const retry = { 'Call-ID': req.call_id, 'Ergebnis': prev, _action: 'store', _lead: uh, _log: lh, _response: ok({ stored: true, outcome: prev, human_requested: true }) };
    if (openQuestions.length) retry._questions = openQuestions.join('\\n');
    return [{ json: retry }];
  }
  // Ergebnis steht am Anruf, das Lead-Update dazu ist gescheitert: unten mit dem gespeicherten Ergebnis nachholen.
  repairLead = recent && holdsLead(lead, call);
  if (repairLead) outcome = prev;
  // #611: Auch wenn das Anrufergebnis schon gespeichert ist, können offene Fragen beim ersten Schreiben
  // gescheitert sein. Die Wiederholung gibt sie deshalb an den toleranten Fragen-Schritt weiter.
  else if (openQuestions.length) return [{ json: { _action: 'done', _call_id: call.id, _questions: openQuestions.join('\\n'), _response: ok({ stored: false, already_logged: true, outcome: prev }) } }];
  else return [{ json: { _action: 'done', _response: ok({ stored: false, already_logged: true, outcome: prev }) } }];
}
const LV = ['high', 'medium', 'low'];
const OBJ = ['price', 'timing', 'trust', 'authority', 'existing_provider', 'no_need', 'other'];
const summary = [String(a.summary || '').trim(), a.next_step ? 'Nächster Schritt: ' + String(a.next_step).trim() : ''].filter(Boolean).join('\\n').slice(0, 2000);
const callRec = {
  'Call-ID': req.call_id,
  'Agent': req.agent,
  'Ergebnis': outcome,
  'Zusammenfassung': summary,
  'Konfidenz': LV.includes(a.confidence) ? a.confidence : 'medium',
  'Ende': now.toUTC().toISO(),
  'Testdaten': lead['Testdaten'] === true,
  'Lead': [lead.id],
};
if (openQuestions.length) callRec._questions = openQuestions.join('\\n');
if (OBJ.includes(a.objection_type)) callRec['Einwand-Typ'] = a.objection_type;
if (call && call['Start']) callRec['Dauer Sek'] = Math.max(0, Math.round(now.diff(DateTime.fromISO(call['Start'])).as('seconds')));
const STATUS = { closed: 'verbally_closed', second_appointment_booked: 'second_call_scheduled', offer_promised: 'proposal_pending', material_promised: 'reached', callback_agreed: 'reached', no_fit: 'no_fit', no_interest: 'closed_lost', dnc_requested: 'dnc' };
const u = { id: lead.id, 'Reserviert bis': null };
const next = raise(lead['Status'], STATUS[outcome]);
if (next) u['Status'] = next;
const STEPS = ['closed', 'second_appointment_booked', 'offer_promised', 'material_promised', 'callback_agreed', 'no_fit', 'no_interest'];
if (STEPS.includes(outcome)) u['Nächster Schritt'] = outcome;
if (LV.includes(a.interest_level)) u['Interesse'] = a.interest_level;
if (OBJ.includes(a.objection_type)) u['Einwand-Typ'] = a.objection_type;
const note = (t) => { u['Fehlernotiz'] = now.toFormat('dd.MM.yyyy HH:mm') + ' ' + t; };
// Wiederwahl bei Nichterreichen (ADR-0016): je Zyklus 2 Anruftage mit je 2 Versuchen in verschiedenen Zeitfenstern
const SLOTS = String(cfg.retry_slots || '09:00-11:30,13:00-15:00,15:00-16:45').split(',').map((s) => s.trim()).filter(Boolean).map((s) => { const p = s.split('-'); return { a: p[0].trim(), b: (p[1] || p[0]).trim() }; });
// #508: Wochenende fest gesperrt, auch wenn call_days 6 oder 7 enthält. Bleibt kein Werktag übrig
// (z. B. call_days = 6,7), plant die Wiederwahl mit Mo–Fr; der Dispatcher wählt dann ohnehin nicht.
const callDaysRaw = String(cfg.call_days || '1,2,3,4,5').split(',').map((x) => Number(x.trim())).filter((x) => x >= 1 && x <= 5);
const callDays = callDaysRaw.length ? callDaysRaw : [1, 2, 3, 4, 5];
const blocked = String(cfg.sperrtage || '').split(/[\\s,;]+/).map((x) => x.trim()).filter(Boolean);
const isCallDay = (d) => callDays.includes(d.weekday) && !blocked.includes(d.toISODate());
const at = (d, hm) => { const p = String(hm).split(':'); return d.set({ hour: Number(p[0]), minute: Number(p[1] || 0), second: 0, millisecond: 0 }); };
const stepDays = (d, n, dir) => { let x = d; let c = 0; let g = 0; while (c < n && g < 90) { x = x.plus({ days: dir }); if (isCallDay(x)) c += 1; g += 1; } return x; };
const cycles = Math.max(1, Number(cfg.retry_cycles || 3));
const cycleDays = Math.max(1, Number(cfg.retry_cycle_days || 7));
const dayGap = Math.max(1, Number(cfg.retry_day_gap_workdays || 2));
const minGap = Math.max(0, Number(cfg.retry_min_gap_minutes || 90));
const maxAttempts = Math.max(1, Math.min(Number(cfg.max_attempts || 12), cycles * 4));
const PAIRS = String(cfg.retry_cycle_windows || '0+1,1+2,0+2').split(',').map((s) => s.split('+').map((x) => Number(x.trim()))).filter((p) => p.length === 2 && p.every((x) => Number.isInteger(x) && x >= 0 && x < SLOTS.length));
const pairFor = (c) => (PAIRS.length ? PAIRS[c % PAIRS.length] : [0, SLOTS.length - 1]);
const planRetry = () => {
  // attempts = Versuche inkl. dieses Anrufs. Position im Zyklus: 1 und 3 = zweiter Versuch des Tages, 2 = zweiter Anruftag, 0 = neuer Zyklus
  const attempts = Math.max(1, Number(lead['Versuche']) || 0);
  if (attempts >= maxAttempts) return null;
  const last = (call && call['Start'] ? DateTime.fromISO(call['Start']) : now).setZone(tz);
  const today = last.startOf('day');
  const pair = pairFor(Math.floor(attempts / 4));
  const pos = attempts % 4;
  const second = pos === 1 || pos === 3;
  const slot = second ? pair[1] : pair[0];
  let day;
  if (second) day = today;
  else if (pos === 2) day = stepDays(today, dayGap, 1);
  else { day = stepDays(today, dayGap, -1).plus({ days: cycleDays }); let guard = 0; while (!isCallDay(day) && guard < 366) { day = day.plus({ days: 1 }); guard += 1; } }
  const s = SLOTS[slot];
  const pick = (d) => { const start = at(d, s.a); const len = Math.max(1, Math.round(at(d, s.b).diff(start).as('minutes'))); return start.plus({ minutes: Math.floor(Math.random() * Math.max(1, Math.floor(len * 0.6))) }); };
  let when = pick(day);
  if (second) {
    const earliest = last.plus({ minutes: minGap });
    if (when < earliest) when = earliest;
    if (when > at(day, s.b)) when = pick(stepDays(today, 1, 1));
  }
  return { when: when, slot: slot, attempts: attempts };
};
// Rückruf (#60): genaue Zeit, Tag (YYYY-MM-DD) oder Woche (YYYY-Www); ohne Uhrzeit callback_default_time, ohne Angabe callback_default_days; immer ins Anruffenster
const winA = cfg.call_window_start || '09:00';
const winB = cfg.call_window_end || '17:00';
const cbTime = /^[0-9]{1,2}:[0-9]{2}$/.test(cfg.callback_default_time || '') ? cfg.callback_default_time : '10:00';
const cbDays = Math.max(1, Number(cfg.callback_default_days || 7));
const intoWindow = (t) => {
  let x = t.setZone(tz);
  for (let g = 0; g < 90; g += 1) {
    if (!isCallDay(x)) { x = x.plus({ days: 1 }); continue; }
    if (x < at(x, winA)) return at(x, winA);
    if (x > at(x, winB).minus({ minutes: 15 })) { x = at(x.plus({ days: 1 }), winA); continue; }
    return x;
  }
  return x;
};
const planCallback = (raw) => {
  const fallback = (why) => ({ when: intoWindow(at(now.plus({ days: cbDays }), cbTime)), note: why + ' – Standard-Rückruf gesetzt, bitte prüfen' });
  let want;
  if (/^[0-9]{4}-W[0-9]{2}$/.test(raw) || /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(raw)) {
    const d = DateTime.fromISO(raw, { zone: tz });
    if (!d.isValid) return fallback('Rückruf mit ungültiger Angabe');
    want = at(d, cbTime);
    if (want <= now) want = d.hasSame(now, raw.includes('W') ? 'week' : 'day') ? now.plus({ hours: 1 }) : null;
    if (!want) return fallback('Rückrufdatum liegt in der Vergangenheit');
  } else if (raw) {
    const d = DateTime.fromISO(raw, { setZone: true });
    if (!d.isValid) return fallback('Rückruf mit ungültiger Angabe');
    if (d <= now) return fallback('Rückrufzeit liegt in der Vergangenheit');
    want = d.setZone(tz);
  } else {
    return fallback('Rückruf ohne Zeitangabe');
  }
  const when = intoWindow(want);
  return { when: when, note: +when !== +want ? 'Rückruf außerhalb der Anrufzeiten – auf ' + when.toFormat('dd.MM.yyyy HH:mm') + ' verschoben' : '' };
};
// #639 (Entscheidung Denis, 2026-12-22): Wer selbst anruft und einen Anruf vereinbart, wird ohne Prüfung automatisch
// angerufen. Der Lead bekommt dafür die feste Kampagne (Config.inbound_kampagne, Record-ID), falls er keine hat, und die
// Freigabe. Der Grund inbound_requested sagt lead-core, dass die Freigabe bis zu diesem Anruf bleibt.
// Sperrwunsch, Ablehnung durch einen Menschen, Bestandskunden und ausgeschlossene Firmen (Entscheidung Denis, 2026-12-22,
// 18:38 Uhr: B) bleiben außen vor: dann entscheidet ein Mensch. Ausgeschlossen laut gespeichertem Grund oder laut Name:
// Gesperrte Firmen haben meist noch keinen Lead, ein neuer hat keine Gründe. Größe und Zahl der Anzeigen prüft erst lead-core.
// BEGIN generiert aus lib/lead-core.js und config/sperrliste.json (scripts/gen_lead_quellen.py), nicht von Hand ändern
const UMLAUT = { 'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss' };
function cleanText(v) {
  let s = '';
  for (const ch of String(v == null ? '' : v)) {
    const c = ch.charCodeAt(0);
    s += (c < 32 || c === 127 || (c >= 0x200b && c <= 0x200f) || c === 0x2028 || c === 0x2029) ? ' ' : ch;
  }
  return s.replace(/\\s+/g, ' ').trim();
}
function foldUmlauts(s) {
  return String(s).toLowerCase().replace(/[äöüß]/g, (c) => UMLAUT[c]);
}
const EXCLUSION_PATTERNS = [
  ['rechtsnah', /(rechtsanw|anw(?:a|ae)lt|(?<![a-z])kanzlei(?![a-z])|(?:steuer|anwalts|rechts|notar|patent|wirtschafts)kanzlei|(?<![a-z])notar(?:e|in|innen|iat|iate|iats)?(?![a-z])|steuerberat|wirtschaftspruef|sozietaet|\\bpartg(?:mbb)?\\b|\\bpartnerschaftsgesellschaft\\b)/],
  ['konzern_verbund', /(sparkasse|volksbank|raiffeisen|\\bbank\\b|\\bbank ag\\b|versicherungs?(?:gesellschaft|ag\\b)|\\bversicherung ag\\b|\\bkgaa\\b)/],
  ['oeffentlich', /(^|\\s)(landkreis|gemeinde|bezirksamt|landesamt|bundesamt|ministerium|universitaet|uniklinik|koerperschaft|anstalt des oeffentlichen)|(^|[\\s-])(samtgemeinde|zweckverband)/],
  // Stadt, Kreis: whole word in a position that names the public body, or a fixed compound.
  // "…-Kreis" (Rhein-Sieg-Kreis) only without a private legal form: "Bio-Kreis GmbH" is a company.
  ['oeffentlich', /^stadt\\s|^(?:kreisfreie|freie)\\sstadt\\s|(?:^|\\s)(?:magistrat|verwaltung|rat|buergermeister(?:in)?|oberbuergermeister(?:in)?|eigenbetriebe?|klinikum|kliniken|krankenhaus|kindertagesstaetten|kitas?|schulen|feuerwehr|bauhof|jobcenter)\\s(?:der\\s)?stadt\\s|(?<![a-z])(?:landeshaupt|hanse|kreis|universitaets|bundes)stadt(?![a-z])|(?:^|\\s)stadt(?:verwaltung|werke|reinigung|entwaesserung|kasse|bibliothek|archiv|betriebe?)(?![a-z])/],
  ['oeffentlich', /^kreis\\s|[a-z]-kreis(?![a-z])(?!.*(?<![a-z])(?:gmbh|mbh|ug|ag|kg|ohg|gbr|eg|e\\.\\s?k\\.|e\\.\\s?v\\.)(?![a-z]))|(?:^|\\s)kreis(?:verwaltung|ausschuss|klinik|kliniken|klinikum|krankenhaus|volkshochschule)(?![a-z])/],
  ['oeffentlich', /(?<![a-z])(?:landratsamt|finanzamt|jobcenter)(?![a-z])|hochschule(?![a-z])|(?<![a-z])agentur fuer arbeit/],
  // Kammern
  ['oeffentlich', /(?<![a-z])(?:ihk|hwk)(?![a-z])|handelskammer|handwerkskammer|(?:aerzte|apotheker|psychotherapeuten|rechtsanwalts|notar|steuerberater|wirtschaftspruefer|architekten|ingenieur|landwirtschafts|pflege|arbeitnehmer)kammer/],
  // Krankenkassen
  ['oeffentlich', /krankenkasse|ersatzkasse|(?<![a-z])(?:aok|bkk|ikk)(?![a-z])|(?<![a-z])dak-gesundheit/],
  // Kirchengemeinden
  ['oeffentlich', /kirchengemeinde|kirchgemeinde|pfarrgemeinde|(?<![a-z])pfarr(?:ei|amt)/],
  ['personaldienstleister', /(personaldienst|personalvermittlung|personalservice|zeitarbeit|arbeitnehmerueberlassung|personal ?leasing|\\bstaffing\\b|recruiting gmbh)/],
];
const LEGAL_TITLE_HINT = /(steuerfachangestellte|steuerfachwirt|steuerberater|rechtsanwaltsfachangestellte|notarfachangestellte|wirtschaftsprüfungsassistent)/i;
function blocklistHit(name, list) {
  const n = ' ' + foldUmlauts(cleanText(name)).replace(/[^a-z0-9]+/g, ' ') + ' ';
  return (list || []).some((term) => {
    const t = foldUmlauts(cleanText(term)).replace(/[^a-z0-9]+/g, ' ').trim();
    return t.length >= 3 && n.includes(' ' + t + ' ');
  });
}
function detectExclusions(companyName, titles, blocklist) {
  const n = cleanText(companyName);
  const folded = foldUmlauts(n);
  const out = EXCLUSION_PATTERNS.filter(([, re]) => re.test(folded)).map(([id]) => id);
  if ((titles || []).some((t) => LEGAL_TITLE_HINT.test(cleanText(t)))) out.push('rechtsnah');
  const bl = blocklist || {};
  for (const id of ['personaldienstleister', 'konzern_verbund']) if (blocklistHit(n, bl[id])) out.push(id);
  return [...new Set(out)];
}
const EXCLUSION_BLOCKLIST = {"personaldienstleister": ["DIS AG", "Randstad", "Adecco", "Hays", "Manpower", "Orizon", "Tempton", "Timepartner", "Amadeus Fire", "Gi Group", "Persona Service", "Piening", "Robert Half", "Michael Page", "Page Personnel", "Avanti", "I.K. Hofmann", "Brunel", "Ferchau", "Expertum", "Jobactive"], "konzern_verbund": ["Deutsche Bahn", "EDEKA", "REWE", "Lidl", "Kaufland", "Aldi", "Siemens", "Bosch", "Deutsche Telekom", "Deutsche Post", "DHL", "Salzgitter", "Thyssenkrupp", "ODDO BHF", "Volkswagen", "BMW", "Mercedes-Benz", "BASF", "Bayer", "Allianz", "Commerzbank", "Deutsche Bank"]};
// END generiert
const excluded = /^(excluded_|size_out_of_range$)/m.test(lead['Eligibility Gründe'] || '') || detectExclusions(lead['Firma'], String(lead['Offene Rollen'] || lead['Anzeigen-Titel'] || '').split('\\n'), EXCLUSION_BLOCKLIST).length > 0;
const releaseInbound = (status) => {
  // Eine beendete Kampagne wählt der Dispatcher nie mehr; eine pausierte bleibt, die Pause ist gewollt.
  const camp = $('Outcome: find campaign').isExecuted ? rows('Outcome: find campaign')[0] : null;
  // Sie muss am Tag des vereinbarten Anrufs noch laufen, nicht nur heute.
  const next = DateTime.fromISO(u['Nächster Versuch'] || lead['Nächster Versuch'] || '').setZone(tz);
  const callDay = (next > now ? next : now).toISODate();
  const ended = !!camp && (camp['Status'] === 'Beendet' || (!!camp['Ende'] && (DateTime.fromISO(String(camp['Ende'])).toISODate() || DateTime.fromFormat(String(camp['Ende']), 'dd.MM.yyyy').toISODate()) < callDay));
  const kampagne = (!ended && [].concat(lead['Kampagne'] || [])[0]) || (/^rec[A-Za-z0-9]{14}$/.test(cfg.inbound_kampagne || '') ? cfg.inbound_kampagne : '');
  const held = lead['DNC'] === true || lead['Status'] === 'dnc' || String(lead['Eligibility Gründe'] || '').split('\\n').some((x) => x.trim() === 'dnc') ? 'Sperrwunsch'
    : lead['Prüfung Entscheidung'] === 'abgelehnt' ? 'in der Prüfung abgelehnt'
    : LOCKED.includes(lead['Status']) ? 'Bestandskunde'
    : excluded ? 'ausgeschlossene Firma'
    : !lead['Telefon'] ? 'keine Telefonnummer'
    : !kampagne ? 'keine Kampagne, Config.inbound_kampagne prüfen' : '';
  if (held) { u['Wählbar'] = false; note('Anrufer wünscht einen Anruf, wird nicht automatisch gewählt (' + held + ') – bitte selbst klären'); return; }
  // second_call_scheduled überspringt der Dispatcher ohne fälligen Termin: Für einen Rückruf zurück auf reached
  if (TERMINAL.concat('second_call_scheduled').includes(lead['Status'])) u['Status'] = status;
  if (kampagne !== [].concat(lead['Kampagne'] || [])[0]) u['Kampagne'] = [kampagne];
  Object.assign(u, { 'Eligibility Status': 'eligible', 'Eligibility Gründe': 'inbound_requested', 'Geprüft am': now.toUTC().toISO() });
};
const inbound = !!call && call['Typ'] === 'inbound';
if (outcome !== 'no_answer' && outcome !== 'voicemail') u['Slot'] = null;
if (outcome === 'dnc_requested') { u['DNC'] = true; u['Wählbar'] = false; }
else if (outcome === 'no_fit' || outcome === 'no_interest') { u['Wählbar'] = false; }
else if (outcome === 'callback_agreed') {
  const cb = planCallback(String(a.callback_iso || '').trim());
  u['Rückruf am'] = cb.when.toUTC().toISO(); u['Nächster Versuch'] = cb.when.toUTC().toISO(); u['Wählbar'] = true; u['Versuche'] = 0;
  if (cb.note) note(cb.note);
  if (inbound) releaseInbound('reached');
}
else if (outcome === 'second_appointment_booked') { if (inbound && lead['Wählbar'] === true) releaseInbound('second_call_scheduled'); }
else if (outcome === 'wrong_person') { u['Wählbar'] = false; note('Falsche Person erreicht – Ansprechpartner prüfen'); }
// #640: Kauf zugesagt oder Rechnung gestellt, Bestätigung kam beim Agent nicht an: kein neuer Kaltanruf. Vereinbarte Anrufe laufen weiter
else if (['no_answer', 'voicemail'].includes(outcome) && ['verbally_closed', 'payment_pending'].includes(lead['Status']) && !['callback_agreed', 'second_appointment_booked'].includes(lead['Nächster Schritt'])) {
  u['Wählbar'] = false; note('Aufgelegt nach Kaufzusage oder Rechnung – bitte prüfen, ob die Rechnung angekommen ist');
}
else if (inbound && outcome === 'no_answer') { } // #639: Anrufer hat aufgelegt, ein schon geplanter Anruf bleibt
// #640: In diesem Anruf gebucht (Buchung setzt Versuche auf 0, der Dispatcher zählt vor jedem Anruf hoch): Termin bleibt
else if (['no_answer', 'voicemail'].includes(outcome) && lead['Nächster Schritt'] === 'second_appointment_booked' && Number(lead['Versuche']) === 0) { }
else if (outcome === 'no_answer' || outcome === 'voicemail') {
  const plan = planRetry();
  if (!plan) { u['Wählbar'] = false; u['Slot'] = null; if (['', 'new', 'reached'].includes(lead['Status'] || '')) u['Status'] = 'inactive'; note('Nach ' + maxAttempts + ' Versuchen nicht erreicht – inaktiv'); }
  else { u['Nächster Versuch'] = plan.when.toUTC().toISO(); u['Slot'] = plan.slot; }
}
else if (outcome === 'failed') { u['Wählbar'] = false; note('Technischer Abbruch: ' + summary.slice(0, 300)); }
else { u['Wählbar'] = false; }
// #637: zuletzt, damit kein Ergebnis oben den Lead wieder freigibt
let log = null;
let team = null;
if (humanWish) log = holdForHuman(u, outcome);
else if (humanOpen && outcome === 'dnc_requested') { u['Fehlernotiz'] = null; log = noHumanCall(); }
else if (humanOpen) {
  Object.assign(u, { 'Wählbar': false, 'Nächster Versuch': null });
  if (u['Fehlernotiz']) u['Fehlernotiz'] = lead['Fehlernotiz'] + ' · ' + u['Fehlernotiz']; // Merkmal bleibt erhalten
}
// #597: Inbound-Zusage an das Team: zahlender Kunde oder gesperrter Kontakt mit ausdrücklichem Angebot. Der Alert meldet es.
// Unabhängig von den Human-Zweigen oben, damit der Team-Alert neben einem Rückruf-Wunsch oder einer offenen Notiz nicht verloren geht.
if (inbound && ['material_promised', 'offer_promised'].includes(outcome)) {
  const dnc = lead['DNC'] === true || lead['Status'] === 'dnc' || String(lead['Eligibility Gründe'] || '').split('\\n').some((x) => x.trim() === 'dnc');
  if (dnc) {
    u['DNC'] = true;
    delete u['Status'];
    Object.assign(u, { 'Wählbar': false, 'Nächster Versuch': null, 'Rückruf am': null });
    team = teamLog('Kontakt auf der Sperrliste will ausdrücklich ein Angebot', 'Kontakt auf der Sperrliste will ausdrücklich ein Angebot. Team meldet sich per Mail; Sperre bleibt, kein Anruf geplant.');
  }
  else if (LOCKED.includes(lead['Status'])) team = teamLog('Zahlender Kunde ruft an', 'Zahlender Kunde ruft an. Team meldet sich.');
}
if (!log) log = team;
const extraLog = team && log !== team ? team : null;
// Beim Nachholen bleibt der Anruf, wie ihn die erste Meldung gespeichert hat.
const rec = repairLead ? Object.assign({ 'Call-ID': req.call_id, 'Ergebnis': outcome }, callRec._questions ? { _questions: callRec._questions } : {}) : callRec;
return [{ json: Object.assign(rec, { _action: 'store', _lead: u, _log: log, _teamLog: extraLog, _response: ok(Object.assign({ stored: true, outcome: outcome, next_attempt: u['Nächster Versuch'] || null }, humanWish ? { human_requested: true } : {}, repairLead ? { repaired: true } : {})) }) }];`
    }
  },
  output: [{ json: { 'Call-ID': 'call-TEST-0001', Ergebnis: 'offer_promised', _action: 'store', _lead: { id: 'recTESTLEAD000001' }, _response: { ok: true, data: { stored: true } } } }]
});

const outcomeStore = ifElse({
  version: 2.2,
  config: {
    name: 'Outcome: store?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'store' }], combinator: 'and' } }
  }
});

const outcomeUpsertCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Outcome: store call',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE,
      columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Call-ID'], schema: [{ id: 'Call-ID', displayName: 'Call-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] },
      options: { typecast: true, ignoreFields: '_action,_lead,_log,_teamLog,_response,_questions' }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

const outcomeLeadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Outcome: lead payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Outcome: decide').first().json._lead }];` } },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const outcomeUpdateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Outcome: update lead',
    retryOnFail: true,
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const outcomeResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Outcome result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Outcome: decide').first().json._response }];` } },
  output: [{ json: { ok: true, data: { stored: true } } }]
});

const outcomeRefill = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Outcome: refill lines',
    notes: 'Läuft nur nach einem gespeicherten Anrufergebnis. Startet den Dispatcher sofort, damit die frei gewordene Leitung nicht bis zum nächsten Takt leer bleibt (ADR-0020). Wartet nicht auf ihn; ein Fehler hier ändert die Antwort an den Agent nicht. Ob gewählt wird, entscheidet allein der Dispatcher (Kill-Switch, Anrufzeiten, Leitungszahl).',
    onError: 'continueRegularOutput',
    parameters: { source: 'database', workflowId: DISPATCH_WF, mode: 'once', options: { waitForSubWorkflow: false } }
  },
  output: [{ json: { executionId: '1234' } }]
});

// #611: eigener, toleranter Schritt nach dem Speichern. Fehlt das Feld in Airtable, ginge sonst das ganze Anrufergebnis verloren.
const outcomeQuestions = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Outcome: open questions', parameters: { mode: 'runOnceForAllItems', jsCode: `const d = $('Outcome: decide').first().json;
const q = d._questions;
const id = d._call_id || ($('Outcome: store call').isExecuted ? $('Outcome: store call').first().json.id : null);
return q && id ? [{ json: { id: id, 'Offene Fragen': q } }] : [];` } },
  output: [{ json: { id: 'recCALL0000000001', 'Offene Fragen': 'Gibt es Mengenrabatt?' } }]
});

const outcomeStoreQuestions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Outcome: store open questions',
    retryOnFail: true,
    notes: '#611: Scheitert das Schreiben (z. B. Feld fehlt), bleiben Anrufergebnis und Lead gespeichert.',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

const outcomeHuman = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Outcome: human request', parameters: { mode: 'runOnceForAllItems', jsCode: `const d = $('Outcome: decide').first().json;
const out = [];
if (d._log) out.push({ json: d._log });
if (d._teamLog) out.push({ json: d._teamLog });
return out;` } },
  output: [{ json: { Kurztext: 'Person möchte einen Menschen sprechen · recTESTLEAD000001', Stufe: 'error' } }]
});

const outcomeHumanLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Outcome: log human request',
    notes: '#637: „Alert“ (alle 10 Min.) schickt den Eintrag per Telegram und Mail. Scheitert das Schreiben, steht der Wunsch noch als Fehlernotiz am Lead (Prüfliste).',
    onError: 'continueRegularOutput',
    retryOnFail: true,
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG,
      columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] },
      options: { typecast: true }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

// #136 Schritt 4: Kanal-Empfehlung aus dem Katalog. Preis = Kanäle.Verkaufspreis netto aus Airtable (#460, kanalPreis).
// Der Einkauf verlässt „Channels result“ nie, der Listenpreis nur mit Schalter. Kanal ohne gültigen Verkaufspreis: nicht angeboten.
// #438 (ADR-0038, Schritt A): je Kanal zusätzlich leistungen (Kanäle.Leistungen) und aussagen (Tabelle Marketing-Aussagen).
// ADR-0038, Schritte B bis D: kanal_suchen (ganzer Katalog), Empfehlungsregeln und Berufsfeld, Listenpreis des Anbieters.
// Beide Tools teilen sich „Channels: find statements“ bis „Channels result“, damit Auswahl und Preisregel nur einmal existieren.
const listChannels = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'List active channels',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Absichtlich ohne Feldliste: Airtable lehnt eine Abfrage mit einem unbekannten Feldnamen ab. So laufen die Tools auch, solange Berufsfelder, Region und Gebiet (ADR-0038) nicht angelegt sind. Was an die Agentin geht, bestimmt allein „Channels result“.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'StepStone (30 Tage)', Art: 'Jobbörse', 'Laufzeit Tage': 30, 'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990, 'Empfehlen wenn': 'Bürokräfte, kaufmännische Stellen', 'Pitch (1 Satz)': 'Die bekannteste Jobbörse für Bürokräfte.' } }]
});

// kanal_suchen liest den ganzen Katalog (198 Einträge, zwei Seiten): auch ein nicht anbietbarer Kanal muss gefunden werden.
const searchCatalog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Search: list catalog',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Ganzer Katalog, auch inaktive Kanäle (ADR-0038 2.3). Ohne Feldliste, damit fehlende Felder (Aliasse, Bestandteile, Alternative) kein Fehler sind.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: true },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'TEST-Jobbörse (30 Tage)', Art: 'Jobbörse', 'Laufzeit Tage': 30, 'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990, Aktiv: true } }]
});

const channelsFindStatements = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Channels: find statements',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Marketing-Aussagen (#438, ADR-0038). Nur Aktiv; Kanal, Art, Quelle und „Gültig bis“ prüft der Code-Node danach. Ist die Tabelle nicht lesbar, läuft der Zweig weiter und die Kanäle kommen ohne Aussagen.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AUSSAGEN, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Aussage', 'Kanäle', 'Art', 'Quelle Name', 'Quelle URL', 'Gültig bis', 'Aktiv', 'Priorität'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recAUSSAGE0000001', Aussage: 'TEST Aussage (fiktiv)', 'Kanäle': ['recKANAL000000001'], Art: 'eigene_aussage', Aktiv: true, 'Priorität': 1 } }]
});

const channelsFindActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Channels: find actions',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Aktionen für den Rabatt je Lead (#460). Nicht lesbar heißt: kein Rabatt.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: {} }]
});

const channelsOptions = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Channels: options',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Nur eine gültige Tabellen-ID in Config schaltet die Empfehlungsregeln ein; sonst wie bisher ohne Regeln.
const t = String(cfg.empfehlungsregeln_tabelle || '');
const ready = /^tbl[A-Za-z0-9]{14}$/.test(t);
return [{ json: { _regeln: ready, regeln_tabelle: ready ? t : '' } }];`
    }
  },
  output: [{ json: { _regeln: false, regeln_tabelle: '' } }]
});

const channelsRulesReady = ifElse({
  version: 2.2,
  config: {
    name: 'Channels: rules table set?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._regeln }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const channelsFindRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Channels: find rules',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    notes: 'Empfehlungsregeln (ADR-0038 1.3). Läuft nur mit Config.empfehlungsregeln_tabelle. Ist die Tabelle nicht lesbar, gilt die Rangfolge ohne Regeln.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, filterByFormula: '{Aktiv}' },
    credentials: AT
  },
  output: [{ json: { id: 'recREGEL000000001', Regel: 'TEST Regel (fiktiv)', Berufsfeld: 'handwerk_bau', Region: 'egal', Dringlichkeit: 'egal', 'Kanal 1': ['recKANAL000000001'], 'Begründung': 'TEST Begründung.', Aktiv: true, 'Priorität': 1 } }]
});

const channelsResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Channels result',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const MAX = 3;
const searching = req.tool === 'kanal_suchen';
// Je nach Tool ist ein Lese-Node nicht gelaufen; $(…).all() wäre dort in n8n ein Fehler.
const rowsIf = (name) => ($(name).isExecuted ? rows(name) : []);
const DR = ['niedrig', 'mittel', 'hoch'];
const dring = DR.includes(String(a.dringlichkeit || '').toLowerCase()) ? String(a.dringlichkeit).toLowerCase() : 'mittel';
const budget = searching || a.budget == null || a.budget === '' ? null : Number(a.budget);
if (budget !== null && (!Number.isFinite(budget) || budget <= 0)) return [{ json: fail('invalid_budget', 'budget muss eine positive Zahl (EUR netto) sein') }];
const norm = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/ß/g, 'ss');
const STOP = ['und', 'oder', 'fuer', 'der', 'die', 'das', 'mit', 'bei', 'aus', 'von', 'im', 'in'];
const words = (s) => norm(s).split(/[^a-z0-9]+/).filter((w) => w.length >= 2 && !STOP.includes(w));
// Kurze Wörter (IT, Bau, Kfz) nur am Wortanfang, sonst träfe „it“ jedes „mit“.
const hit = (text, w) => w.length >= 4 ? text.includes(w) : text.split(/[^a-z0-9]+/).some((t) => t.startsWith(w));
const brancheW = words(a.branche);
const regionW = words(a.region);
// ADR-0038 1.4: feste Liste, gleich im Agent (Berufsfeld in sales_agent.py). Unbekannter Wert = nicht genannt.
const BERUFSFELDER = ['pflege_soziales', 'medizin_praxis', 'handwerk_bau', 'produktion_instandhaltung', 'technik_ingenieure', 'it', 'logistik_lager', 'gastro_hotel', 'handel_kundenservice', 'buero_kaufmaennisch', 'vertrieb', 'ausbildung', 'sonstiges'];
const feldArg = String(a.berufsfeld || '').trim().toLowerCase();
const feld = BERUFSFELDER.includes(feldArg) ? feldArg : null;
const campaign = [].concat($('Get lead').first().json.Kampagne || ($('Get lead').first().json.fields || {}).Kampagne || [])[0] || '';
const portal = $('Get lead').first().json['Quelle Portal'] || ($('Get lead').first().json.fields || {})['Quelle Portal'];
// #438 (ADR-0038 1.2): Aussagen nur aus der Tabelle Marketing-Aussagen, fail-closed. Geliefert wird eine Aussage nur mit
// Aktiv, Text, bekannter Art, mindestens einem Kanal und nicht abgelaufenem „Gültig bis“ (der letzte Tag zählt ganz,
// Config.timezone); herstellerangabe und slogan zusätzlich nur mit Quelle Name und Quelle URL. Je Kanal höchstens 2,
// nach Priorität, dann Text. An die Agentin gehen text, art und quelle (Name); URL und Datum bleiben in Airtable.
const txt = (v) => String(v == null ? '' : v).trim();
const links = (v) => [].concat(v || []);
const today = DateTime.now().setZone(tz).toISODate();
const lead = flat($('Get lead').first().json);
const aktionen = rowsIf('Channels: find actions');
const MAX_AUSSAGEN = 2;
const ARTEN = ['herstellerangabe', 'slogan', 'eigene_aussage'];
const isUrl = (v) => ['http://', 'https://'].some((p) => txt(v).toLowerCase().startsWith(p) && txt(v).length > p.length);
const prio = (x) => (typeof x['Priorität'] === 'number' ? x['Priorität'] : 999);
const stmts = rows('Channels: find statements').filter((x) => {
  if (x['Aktiv'] !== true || !txt(x['Aussage']) || !ARTEN.includes(x['Art'])) return false;
  if (!links(x['Kanäle']).length) return false;
  const bis = String(x['Gültig bis'] || '').slice(0, 10);
  if (bis && bis < today) return false;
  if (x['Art'] !== 'eigene_aussage' && (!txt(x['Quelle Name']) || !isUrl(x['Quelle URL']))) return false;
  return true;
}).sort((x, y) => prio(x) - prio(y) || txt(x['Aussage']).localeCompare(txt(y['Aussage'])));
const aussagenFor = (id) => stmts.filter((x) => links(x['Kanäle']).includes(id)).slice(0, MAX_AUSSAGEN)
  .map((x) => ({ text: txt(x['Aussage']).slice(0, 300), art: x['Art'], quelle: txt(x['Quelle Name']).slice(0, 80) || null }));
// Entscheidung Denis (2026-12-22, #435): Listenpreis des Anbieters und Ersparnis erst mit echten Preisen, darum nur mit
// Config.kanal_listenpreis_nennen = true (Standard aus). Ist der Verkaufspreis nicht niedriger, fehlen beide Zahlen; der
// Kanal bleibt anbietbar. Abgerundet auf ganze Prozent, unter 1 % keine Ersparnis.
const nennen = String(cfg.kanal_listenpreis_nennen || '').toLowerCase() === 'true';
const listenpreis = (r, preis) => {
  if (!nennen) return {};
  const lp = Math.round(Number(r['Listenpreis SC']) * 100);
  const pct = Math.floor((lp - Math.round(preis * 100)) * 100 / lp);
  return pct >= 1 ? { listenpreis_anbieter_netto: lp / 100, ersparnis_prozent: pct } : {};
};
// Einzige Stelle, die festlegt, was über einen Kanal nach außen geht. Der Einkauf gehört nie dazu.
const kanalOut = (c, grund) => Object.assign({
  kanal_id: c.r.id,
  name: txt(c.r['Kanal']),
  art: c.r['Art'] || null,
  laufzeit_tage: c.r['Laufzeit Tage'] == null ? null : Number(c.r['Laufzeit Tage']),
  preis_netto: c.preis,
  max_rabatt_prozent: leadRabatt(aktionen, lead, today, c.r),
  pitch: txt(c.r['Pitch (1 Satz)']) || null,
  leistungen: leistungenOf(c.r['Leistungen']),
  aussagen: aussagenFor(c.r.id),
  warum: txt(grund).slice(0, 200) || String(c.r['Empfehlen wenn'] || '').split(/(?<=[.!?])\\s/)[0].trim().slice(0, 200) || null,
  aktion: null,
}, listenpreis(c.r, c.preis));
// Empfehlungsregeln (ADR-0038 2.2, Schritt 2). Es gewinnt die Regel mit den meisten gesetzten Kriterien, dann eine mit
// Kampagne, dann kleinste Priorität, dann Name. Ohne Regel-Name oder mit unbekanntem Berufsfeld zählt eine Regel nicht
// (halb ausgefüllt würde sie sonst für alle Stellen gelten).
const regionArt = !regionW.length ? null : /bundesweit|deutschlandweit|ganz deutschland|^\\s*deutschland\\s*$/.test(norm(a.region)) ? 'bundesweit' : 'regional';
const offen = (v) => !txt(v) || txt(v) === 'egal';
const kriterien = (x) => {
  const feldOk = x['Berufsfeld'] === 'alle' || (feld !== null && x['Berufsfeld'] === feld);
  const grenze = Number(x['Budget bis'] || 0);
  const kamp = links(x['Kampagne']);
  if (x['Aktiv'] !== true || !txt(x['Regel']) || !feldOk) return -1;
  if (kamp.length && !kamp.includes(campaign)) return -1;
  if (!offen(x['Region']) && x['Region'] !== regionArt) return -1;
  // Bei kanal_suchen ist die Dringlichkeit nicht bekannt: Regeln, die eine verlangen, gelten dort nicht.
  if (!offen(x['Dringlichkeit']) && (searching || x['Dringlichkeit'] !== dring)) return -1;
  if (grenze > 0 && (budget === null || budget > grenze)) return -1;
  return (x['Berufsfeld'] === 'alle' ? 0 : 1) + (offen(x['Region']) ? 0 : 1) + (offen(x['Dringlichkeit']) ? 0 : 1) + (grenze > 0 ? 1 : 0);
};
const regel = rowsIf('Channels: find rules').map((x) => ({ x: x, n: kriterien(x) })).filter((x) => x.n >= 0)
  .sort((p, q) => q.n - p.n || (links(q.x['Kampagne']).length ? 1 : 0) - (links(p.x['Kampagne']).length ? 1 : 0) || prio(p.x) - prio(q.x) || txt(p.x['Regel']).localeCompare(txt(q.x['Regel'])))
  .map((x) => x.x)[0] || null;
const mitPreis = (list) => list.map((r) => ({ r: r, preis: kanalPreis(r) })).filter((c) => c.preis !== null);
// Rangfolge: erst die Kanäle der Regel (1, 2, 3), dann auffüllen nach Stichwörtern und Berufsfeld.
const empfehlen = (angebot) => {
  const ids = regel ? ['Kanal 1', 'Kanal 2', 'Kanal 3'].map((k) => links(regel[k])[0]) : [];
  const ausRegel = ids.filter((id, i) => id && ids.indexOf(id) === i).map((id) => angebot.find((c) => c.r.id === id)).filter(Boolean);
  const rest = angebot.filter((c) => !ausRegel.includes(c)).map((c) => {
    const r = c.r;
    const wenn = norm(r['Empfehlen wenn']);
    const sonst = norm([r['Kanal'], r['Art'], r['Enthält']].join(' '));
    const regional = r['Art'] === 'Regional' || r['Region'] === 'regional';
    const ort = (w) => hit(wenn, w) || hit(sonst, w) || hit(norm(r['Gebiet']), w);
    // Regionalportal nur, wenn die Region passt; sonst gar nicht (auch nicht bei dünnem Katalog).
    if (regional && !regionW.some(ort)) return null;
    let score = 0;
    brancheW.forEach((w) => { if (hit(wenn, w)) score += 3; else if (hit(sonst, w)) score += 1; });
    regionW.forEach((w) => { if (ort(w)) score += regional ? 3 : 1; });
    if (feld) score += links(r['Berufsfelder']).includes(feld) ? 3 : links(r['Berufsfelder']).includes('alle') ? 1 : 0;
    if (dring === 'hoch' && ['Programmatic', 'Social Media', 'Bundle'].includes(r['Art'])) score += 1;
    return { c: c, score: score };
  }).filter(Boolean).sort((x, y) => (y.score - x.score) || (x.c.preis - y.c.preis)).map((x) => x.c);
  const imBudget = (c) => budget === null || c.preis <= budget;
  // Die Begründung der Regel gilt nur für Kanal 1 (ADR-0038 1.3).
  const out = (c) => kanalOut(c, regel && c.r.id === ids[0] ? regel['Begründung'] : '');
  return {
    // Günstigster zuerst; bei gleichem Preis die Reihenfolge des Katalogs.
    alle: angebot.filter((c) => ausRegel.includes(c) || rest.includes(c)).sort((x, y) => x.preis - y.preis).map(out),
    passend: ausRegel.concat(rest).filter(imBudget).slice(0, MAX).map(out),
    regel: ausRegel.some(imBudget) ? txt(regel['Regel']).slice(0, 80) : null,
  };
};

if (searching) {
  // ADR-0038 2.3. Schlüssel zum Vergleichen: Kleinbuchstaben, ohne Umlaute (auch ae/oe/ue), ohne „.de“, ohne Trennzeichen.
  const teile = (s) => norm(s).replace(/(\\.|\\s+punkt\\s+)(de|com|net|org|info|jobs|eu|at|ch)(?![a-z0-9])/g, ' ')
    .replace(/ae/g, 'a').replace(/oe/g, 'o').replace(/ue/g, 'u').split(/[^a-z0-9]+/).filter(Boolean);
  const roh = txt(a.suchbegriff);
  const q = teile(roh).join('');
  if (roh.length < 2 || roh.length > 80 || q.length < 2) return [{ json: fail('invalid_query', 'suchbegriff muss ein Name mit 2 bis 80 Zeichen sein') }];
  const katalog = rows('Search: list catalog').filter((r) => txt(r['Kanal']));
  const angebot = mitPreis(katalog.filter((r) => r['Aktiv'] === true));
  if (!angebot.length) return [{ json: fail('no_channels', 'Kein aktiver Kanal mit Verkaufspreis') }];
  const angebotVon = (id) => angebot.find((c) => c.r.id === id) || null;
  // Tippfehler: Abstand 1 ab 5 Zeichen, 2 ab 9 Zeichen; darunter nie, sonst träfe „IT“ oder „BA“ etwas Falsches.
  const toleranz = q.length >= 9 ? 2 : q.length >= 5 ? 1 : 0;
  const nah = (s) => {
    if (!toleranz || s.length < 5 || Math.abs(s.length - q.length) > toleranz) return false;
    let prev = Array.from({ length: q.length + 1 }, (_, i) => i);
    for (let i = 1; i <= s.length; i++) {
      const cur = [i];
      for (let k = 1; k <= q.length; k++) cur[k] = Math.min(prev[k] + 1, cur[k - 1] + 1, prev[k - 1] + (s[i - 1] === q[k - 1] ? 0 : 1));
      prev = cur;
    }
    return prev[q.length] <= toleranz;
  };
  // 0 = Name oder Alias gleich, 1 = beginnt so (ab 4 Zeichen) oder enthält ihn als ganzes Wort, 2 = nur ähnlich, 9 = nein.
  const rang = (name) => {
    const t = teile(name);
    const ganz = t.join('');
    if (!ganz) return 9;
    if (ganz === q) return 0;
    const folgen = t.flatMap((_, i) => t.slice(i).map((__, k) => t.slice(i, i + k + 1).join('')));
    if (folgen.includes(q) || (q.length >= 4 && ganz.startsWith(q))) return 1;
    return folgen.some(nah) ? 2 : 9;
  };
  let funde = katalog.map((r) => ({ r: r, c: angebotVon(r.id), rang: Math.min(...[r['Kanal']].concat(lines(r['Aliasse'])).map(rang)) })).filter((f) => f.rang < 9);
  // Ähnliche Namen nur, wenn kein Name wirklich passt.
  const unsicher = funde.length > 0 && funde.every((f) => f.rang === 2);
  if (!unsicher) funde = funde.filter((f) => f.rang < 2);
  funde.sort((x, y) => x.rang - y.rang || (y.c ? 1 : 0) - (x.c ? 1 : 0) || (x.c && y.c ? x.c.preis - y.c.preis : 0) || txt(x.r['Kanal']).localeCompare(txt(y.r['Kanal'])));
  funde = funde.slice(0, MAX);
  const treffer = funde.map((f) => {
    const enthalten = angebot.filter((c) => links(c.r['Bestandteile']).includes(f.r.id)).sort((x, y) => x.preis - y.preis).slice(0, MAX)
      .map((c) => ({ kanal_id: c.r.id, name: txt(c.r['Kanal']), preis_netto: c.preis }));
    if (!f.c) return { name: txt(f.r['Kanal']), anbietbar: false, enthalten_in: enthalten };
    const teileNamen = links(f.r['Bestandteile']).map((id) => katalog.find((r) => r.id === id)).filter(Boolean).map((r) => txt(r['Kanal']));
    return Object.assign({ anbietbar: true }, kanalOut(f.c, ''), teileNamen.length ? { bestandteile: teileNamen } : {}, { enthalten_in: enthalten });
  });
  const anbietbar = treffer.filter((t) => t.anbietbar).length;
  const imBundle = treffer.some((t) => t.enthalten_in.length);
  let alternative = null;
  if (!anbietbar && !imBundle) {
    const fest = funde.length ? angebotVon(links(funde[0].r['Alternative'])[0]) : null;
    alternative = fest ? kanalOut(fest, '') : empfehlen(angebot).passend[0] || null;
  }
  const hint = (unsicher ? 'Nur ein ähnlicher Name gefunden: erst nachfragen, ob dieses Portal gemeint ist. ' : '')
    + (anbietbar && treffer[0].anbietbar ? 'Im Angebot. Preise sind netto.'
      : anbietbar ? 'Der erste Treffer ist nicht im Angebot, ein anderer schon. Das klar sagen. Preise sind netto.'
        : imBundle ? 'Einzeln nicht im Angebot, aber in einem Bundle enthalten. Das klar sagen und das Bundle nennen. Preise sind netto.'
          : alternative ? 'Nicht im Angebot. Das klar sagen und die Alternative nennen. Preise sind netto.'
            : 'Nicht im Angebot. Das klar sagen.');
  return [{ json: ok({ gefunden: treffer.length > 0, treffer: treffer, alternative: alternative, hint: hint }) }];
}

const e = empfehlen(mitPreis(rows('List active channels')));
if (!e.alle.length) return [{ json: fail('no_channels', 'Kein passender aktiver Kanal mit Verkaufspreis') }];
if (!e.passend.length) {
  return [{ json: ok({ kanaele: [], guenstigster: e.alle[0], regel: null, hint: 'Nichts im Budget. Den günstigsten Kanal nennen und fragen, ob das Budget passt.' }) }];
}
return [{ json: ok({ kanaele: e.passend, regel: e.regel, hint: 'Erst den ersten Kanal mit einem Satz Begründung nennen, die anderen nur auf Nachfrage. Preise sind netto.' }) }];`
    }
  },
  output: [{ json: { ok: true, data: { kanaele: [] } } }]
});

const note = sticky('## StepSales – Agent-Tools\nVertrag: docs/contracts/tools-webhook.md\n- Auth: Header X-StepSales-Secret (Credential "StepSales Tools Secret")\n- Idempotency-Key = <call_id>:<tool>:<seq> wird zur Datensatz-ID (Angebot-ID, FU-ID, Termin-ID) – Wiederholungen schreiben nichts doppelt\n- Antwort immer {ok, data} oder {ok:false, error}; 400 bei ungültiger Anfrage; 500 bei Systemfehler\n- Preis/Rabatt nur hier, nie im Agenten\n- send_payment_link: nur mit Config.payment_enabled = true und Rechnungsanschrift am Lead; ruft „StepSales – Zahlung“ auf, Stripe verschickt die Rechnung (ADR-0024)\n- save_billing_address: bestätigte Rechnungsanschrift am Lead (ADR-0025)\n- #523: Anruf↔Lead zentral nach „Find call“ für alle schreibenden Tools (call_lead_mismatch); Mails und Rechnung nur mit email_confirmed bzw. purchase_confirmed aus dem Agent-Code\n- #637: human_requested sperrt den Lead für die Agentin, bis ein Mensch ihn freigibt, und schreibt ins Fehler-Log; „Alert“ meldet es\n- #611: open_questions (höchstens 5, bereinigt, gesamt höchstens 10.000 Zeichen; E-Mail-Adressen im Klartext) landen in Anrufe.Offene Fragen\n- #313: report_call_quality (nur Agent-Code, kein Modell-Tool) schreibt Kennzahlen zur Gesprächsqualität an Anrufe (Call-ID); Fehler brechen den Lauf nicht ab', [webhookTrigger, validate], { color: 4 });

export default workflow('stepsales-agent-tools', 'StepSales – Agent-Tools')
  .add(webhookTrigger)
  .to(validate)
  .to(isValid
    .onTrue(isErrorReport
      .onTrue(errorEntry.to(errorStore.to(respondError)))
      .onFalse(isQualityReport
        .onTrue(qualityPrepare.to(qualityValid
          .onTrue(qualityFindCall.to(qualityCheckCallLead.to(qualityLeadOk
            .onTrue(qualityPayload.to(qualityFound
              .onTrue(qualityUpdate.to(respondQuality))
              .onFalse(respondQualityMissing)))
            .onFalse(respondQualityMismatch))))
          .onFalse(respondQualityBad)))
        .onFalse(loadConfig.to(getLead.to(findCall.to(checkCallLead.to(callMatchesLead.onTrue(routeTool
      .onCase(0, qualifyPrepare.to(qualifyUpdate.to(qualifyResult.to(respond))))
      .onCase(1, offerFindExisting.to(offerFindChannels.to(offerFindActions.to(offerDecide.to(offerRoute
        .onCase(0, offerCreate.to(offerLeadPayload.to(offerUpdateLead.to(offerResult.to(respond)))))
        .onCase(1, offerResult))))))
      .onCase(2, fuFindOffer.to(fuChannels.to(fuPrepare.to(fuCanSend
        .onTrue(fuSendMail.to(fuOfferSent
          .onTrue(fuOfferPayload.to(fuUpdateOffer.to(fuResult.to(respond))))
          .onFalse(fuResult)))
        .onFalse(fuResult)))))
      .onCase(3, terminFindExisting.to(terminPrepare.to(terminCanCreate
        .onTrue(terminNeedsCalendar
          .onTrue(terminCalendar.to(terminBuild))
          .onFalse(terminBuild))
        .onFalse(terminResult.to(respond)))))
      .onCase(4, paymentCheck.to(paymentCanInvoice
        .onTrue(paymentInvoice.to(paymentResult.to(respond)))
        .onFalse(paymentResult)))
      .onCase(5, outcomeNeedsCampaign
        .onTrue(outcomeCampaign.to(outcomeDecide))
        .onFalse(outcomeDecide.to(outcomeStore
          .onTrue(outcomeUpsertCall.to(outcomeLeadPayload.to(outcomeUpdateLead.to(outcomeResult.to(respond)))))
          .onFalse(outcomeResult))))
      .onCase(6, listChannels.to(channelsFindStatements.to(channelsFindActions.to(channelsOptions.to(channelsRulesReady
        .onTrue(channelsFindRules.to(channelsResult.to(respond)))
        .onFalse(channelsResult))))))
      .onCase(7, billingCompute.to(billingCanSave
        .onTrue(billingUpdate.to(billingResult.to(respond)))
        .onFalse(billingResult)))
      .onCase(8, searchCatalog.to(channelsFindStatements)))
      .onFalse(respondMismatch))))))))
    .onFalse(respondBad))
  .add(outcomeUpdateLead)
  .to(outcomeRefill)
  .add(outcomeUpdateLead)
  .to(outcomeHuman.to(outcomeHumanLog))
  .add(outcomeResult)
  .to(outcomeQuestions.to(outcomeStoreQuestions))
  .add(terminBuild)
  .to(terminCreate.to(terminLeadPayload.to(terminUpdateLead.to(terminHasEmail
    .onTrue(terminMailInput.to(terminSendMail.to(terminResult)))
    .onFalse(terminResult)))))
  .add(note)
  .group('Gemeinsame Daten', [loadConfig, getLead, findCall], { description: 'Config, Lead und Anruf (Call-ID) einmal je Aufruf lesen.' })
  // Zwei Eingänge (kanaele_empfehlen über „List active channels“, kanal_suchen über „Search: list catalog“) treffen sich in „Channels: find statements“.
  .group('kanaele_empfehlen', [listChannels], { description: 'Aktive Kanäle lesen; Auswahl in der Gruppe „Kanäle auswerten“.' })
  .group('Kanäle auswerten', [channelsFindStatements, channelsFindActions, channelsOptions, channelsRulesReady, channelsFindRules, channelsResult], { description: 'Für kanaele_empfehlen und kanal_suchen: max. 3 Kanäle, Preis = Verkaufspreis netto, Einkauf nie nach außen (ADR-0038).' })
  .group('qualify_lead', [qualifyPrepare, qualifyUpdate, qualifyResult], { description: 'Nur genannte Felder ändern, Score wie v1, kein Status-Downgrade.' })
  .group('create_offer', [offerFindExisting, offerFindChannels, offerFindActions, offerDecide, offerRoute, offerCreate, offerLeadPayload, offerUpdateLead, offerResult], { description: 'Nur Kanal-Positionen (kanal_ids), Rabatt ≤ Max, Begründung Pflicht, Endpreis serverseitig, Angebot-ID = Idempotency-Key.' })
  .group('send_followup', [fuFindOffer, fuChannels, fuPrepare, fuCanSend, fuSendMail, fuOfferSent, fuOfferPayload, fuUpdateOffer, fuResult], { description: 'Angebot/Recap/Material über Mail senden, nur mit email_confirmed (#523); Angebot danach auf sent.' })
  .group('schedule_second_call', [terminFindExisting, terminPrepare, terminCanCreate, terminNeedsCalendar, terminCalendar, terminBuild, terminCreate, terminLeadPayload, terminUpdateLead, terminHasEmail, terminMailInput, terminSendMail, terminResult], { description: 'Slot in Anrufzeiten prüfen, Kalender, Termin, Lead, optional Bestätigungsmail.' })
  .group('send_payment_link', [paymentCheck, paymentCanInvoice, paymentInvoice, paymentResult], { description: 'Freischaltung, Kaufzusage, bestätigte E-Mail, DNC und bestätigte Rechnungsanschrift prüfen; Rechnung über „StepSales – Zahlung“ (Stripe).' })
  .group('save_billing_address', [billingCompute, billingCanSave, billingUpdate, billingResult], { description: 'Bestätigte Rechnungsanschrift am Lead speichern; unvollständig oder unbestätigt wird abgelehnt.' })
  .group('report_call_quality', [qualityPrepare, qualityValid, qualityFindCall, qualityCheckCallLead, qualityLeadOk, qualityPayload, qualityFound, qualityUpdate, respondQuality, respondQualityMissing, respondQualityMismatch, respondQualityBad], { description: '#313: Kennzahlen zur Gesprächsqualität aus dem Agent-Code an den Anruf schreiben (nur Zahlen und Session-ID).' })
  // „Outcome: refill lines“ steht außerhalb der Gruppe: n8n verlangt je Gruppe genau einen Eingang und einen Ausgang. Mit dem Node wäre „Outcome: update lead“ ein innerer Knoten mit Kante nach außen (zu „Outcome result“); n8n lehnt das ab (2026-12-02).
  .group('log_call_outcome', [outcomeUpsertCall, outcomeLeadPayload, outcomeUpdateLead], { description: 'Ein Ergebnis je Call-ID; Lead-Status, DNC und nächster Wählversuch.' });
