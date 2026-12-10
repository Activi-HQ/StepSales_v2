import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – LiveKit-Ereignisse“ (#201). Rückfall für Anrufe, die ohne Ergebnis enden (Absturz, Verbindungsabbruch):
// Auf `room_finished` gibt er die Leitung sofort frei, statt sie bis zum Ablauf der Reservierung (bis 20 Minuten) zu blockieren,
// und startet den Dispatcher. Der Normalfall (Ergebnis gespeichert) läuft weiter über „Outcome: refill lines“ (ADR-0020).
// Echtheit: LiveKit signiert jeden Webhook als JWT (HS256, API-Secret) mit dem SHA-256 des Rohtexts im Claim `sha256`.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const DISPATCH_WF = { __rl: true, mode: 'id', value: '24V2NkLhWgBrSgWW', cachedResultName: 'StepSales – Dispatcher' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const hook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'LiveKit webhook',
    notes: 'Antwortet sofort mit 200, auch bei ungültiger Signatur: LiveKit soll nicht wiederholen, und ein Angreifer erfährt nichts. Rohtext als Binary für die Prüfsumme.',
    parameters: { httpMethod: 'POST', path: 'stepsales-livekit', responseMode: 'onReceived', options: { rawBody: true } }
  },
  output: [{ json: { headers: { authorization: 'eyJ.x.y' }, body: {} } }]
});

const verifyJwt = node({
  type: 'n8n-nodes-base.jwt',
  version: 1,
  config: {
    name: 'Verify signature',
    onError: 'continueErrorOutput',
    notes: 'Gleiche Credential wie der Dispatcher (LiveKit API-Secret). Ungültig oder abgelaufen: Fehlerausgang, nichts passiert.',
    parameters: {
      operation: 'verify',
      token: expr("{{ $json.token }}"),
      options: { algorithm: 'HS256', clockTolerance: 60 }
    },
    credentials: { jwtAuth: newCredential('StepSales LiveKit (Dispatcher)') }
  },
  output: [{ json: { iss: 'APIxxxxxxxxxxxx', sha256: 'abc=' } }]
});

const hashBody = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: {
    name: 'Hash body',
    // Ohne Body fehlt das Binary. Ein Fehler vor der Signaturprüfung darf den Fehler-Stopp nicht auslösen,
    // sonst könnte jeder mit einem leeren POST das Wählen abschalten.
    onError: 'continueErrorOutput',
    parameters: { action: 'hash', type: 'SHA256', binaryData: true, binaryPropertyName: 'data', dataPropertyName: 'body_sha256', encoding: 'base64' }
  },
  output: [{ json: { body_sha256: 'abc=' } }]
});

const checkEvent = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check event',
    notes: 'Nur echte room_finished-Ereignisse zu Anrufräumen des Dispatchers (call-…). Simulationen und andere Räume werden ignoriert.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Läuft vor der Signaturprüfung, weil nur hier das Binary noch da ist (der JWT-Node gibt nur die Claims aus).
// Geprüft wird danach in „Check signature“; ohne gültige Signatur passiert nichts.
const hook = $('LiveKit webhook').first().json || {};
const token = String((hook.headers && hook.headers.authorization) || '').replace(/^Bearer\\s+/i, '');
const got = String($input.first().json.body_sha256 || '');
if (!token || !got) return [];
let body = null;
try { body = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8')); } catch (e) { return []; }
if (!body || body.event !== 'room_finished') return [];
const room = String((body.room && body.room.name) || '');
// Raumname = Call-ID aus dem Dispatcher: call-<Lead-ID ohne rec>-<Zeit+Zufall>
if (!/^call-[A-Za-z0-9]{14}-[a-z0-9]{4,20}$/.test(room)) return [];
return [{ json: { room: room, token: token, body_sha256: got } }];`
    }
  },
  output: [{ json: { room: 'call-TESTLEAD000001-abc123', token: 'eyJ.x.y', body_sha256: 'abc=' } }]
});

const checkSig = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check signature',
    notes: 'Der Claim sha256 aus dem geprüften JWT muss zur Prüfsumme des Rohtexts passen.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const sha = String(($input.first().json || {}).sha256 || '');
const ev = $('Check event').first().json;
if (!sha || sha !== String(ev.body_sha256 || '')) return [];
return [{ json: { room: ev.room } }];`
    }
  },
  output: [{ json: { room: 'call-TESTLEAD000001-abc123' } }]
});

const grace = node({
  type: 'n8n-nodes-base.wait',
  version: 1.1,
  config: {
    name: 'Grace',
    notes: 'Kurz warten, falls log_call_outcome gerade noch schreibt. Danach gilt: keine Reservierung mehr = Ergebnis kam an.',
    parameters: { resume: 'timeInterval', amount: 15, unit: 'seconds' }
  },
  output: [{ json: { room: 'call-TESTLEAD000001-abc123' } }]
});

const findLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find reserved lead',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: expr("AND({Reservierung}='{{ $('Check event').first().json.room }}', IS_AFTER({Reserviert bis}, NOW()))"), options: { fields: ['Reservierung', 'Reserviert bis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Reservierung: 'call-TESTLEAD000001-abc123', 'Reserviert bis': '2026-11-26T09:20:00.000Z' } }]
});

const findCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find call',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("{Call-ID}='{{ $('Check event').first().json.room }}'"), options: { fields: ['Call-ID', 'Ergebnis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Call-ID': 'call-TESTLEAD000001-abc123' } }]
});

const decide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Decide',
    notes: 'Freigeben nur, wenn der Lead noch genau diese Reservierung trägt und der Anruf kein Ergebnis hat. Wie im Ergebnisabgleich: Lead zur Prüfung sperren, Anruf auf failed.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const room = $('Check event').first().json.room;
const lead = $('Find reserved lead').all().map((i) => flat(i.json)).find((r) => r.id && r['Reservierung'] === room);
if (!lead) return [];
const call = $('Find call').all().map((i) => flat(i.json)).find((r) => r.id && r['Call-ID'] === room);
if (call && call['Ergebnis']) return [];
const when = DateTime.now().setZone('Europe/Berlin').toFormat('dd.MM.yyyy HH:mm');
return [{ json: {
  lead: { id: lead.id, 'Reserviert bis': null, 'Wählbar': false, 'Fehlernotiz': when + ' Anruf ' + room + ' ohne Ergebnis beendet (room_finished) – bitte prüfen' },
  call: call ? { id: call.id, 'Ergebnis': 'failed', 'Zusammenfassung': 'Raum ohne Ergebnis vom Agenten beendet – von LiveKit-Ereignisse gesetzt (' + when + ')', 'Konfidenz': 'low' } : null,
} }];`
    }
  },
  output: [{ json: { lead: { id: 'recTESTLEAD000001' }, call: { id: 'recCALL0000000001' } } }]
});

// Graphify-Befund PR #202: log_call_outcome kann zwischen „Find call“ und dem Schreiben noch ankommen.
// Deshalb direkt vor dem Schreiben noch einmal lesen. Airtable kennt kein bedingtes Schreiben; das Fenster
// schrumpft damit auf die Dauer eines Schreibzugriffs (unter einer Sekunde, nach 15 s Karenz).
const recheckCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-check call',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("{Call-ID}='{{ $('Check event').first().json.room }}'"), options: { fields: ['Call-ID', 'Ergebnis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Call-ID': 'call-TESTLEAD000001-abc123' } }]
});

const recheckLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-check lead',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: expr("AND({Reservierung}='{{ $('Check event').first().json.room }}', IS_AFTER({Reserviert bis}, NOW()))"), options: { fields: ['Reservierung', 'Reserviert bis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Reservierung: 'call-TESTLEAD000001-abc123' } }]
});

const confirmFresh = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Confirm still open',
    notes: 'Schreibt nur, wenn auch nach dem erneuten Lesen kein Ergebnis da ist und der Lead noch diese Reservierung trägt.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const room = $('Check event').first().json.room;
const d = $('Decide').first().json;
const lead = $('Re-check lead').all().map((i) => flat(i.json)).find((r) => r.id === d.lead.id && r['Reservierung'] === room);
if (!lead) return [];
const call = $('Re-check call').all().map((i) => flat(i.json)).find((r) => r.id && r['Call-ID'] === room);
if (call && call['Ergebnis']) return [];
return [{ json: d }];`
    }
  },
  output: [{ json: { lead: { id: 'recTESTLEAD000001' }, call: { id: 'recCALL0000000001' } } }]
});

const callPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Call payload', parameters: { mode: 'runOnceForAllItems', jsCode: `const c = $('Decide').first().json.call;\n// Ohne Anruf-Datensatz gibt es nichts zu überschreiben; der Lead wird trotzdem freigegeben.\nreturn [{ json: c || { no_call: true } }];` } },
  output: [{ json: { id: 'recCALL0000000001', Ergebnis: 'failed' } }]
});

const hasCall = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Has call?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

const updateCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Mark call failed',
    // Scheitert das Markieren, wird der Lead trotzdem freigegeben und gesperrt (sonst bliebe die Leitung bis zu 20 Min. belegt).
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

// #282 (Graphify PR #202): Zwischen „Confirm still open“ und dem Schreiben kann log_call_outcome noch ankommen.
// Airtable kennt kein bedingtes Schreiben. Deshalb zuerst den Anruf markieren, dann den Lead neu lesen:
// log_call_outcome löscht „Reserviert bis“. Ist die Reservierung jetzt weg, kam das Ergebnis im Fenster an;
// der Lead wird dann nicht gesperrt, und ein Eintrag im Fehler-Log bittet um Prüfung des Anrufs.
// Kommt das Ergebnis erst nach „Mark call failed“, überschreibt es „failed“ selbst (Upsert über Call-ID).
// Grenze: Schreibt log_call_outcome den Anruf genau vor „Mark call failed“, den Lead aber erst nach
// „Re-check lead after call“, bleibt das unbemerkt (Abstand unter einer Sekunde, kein bedingtes Schreiben in Airtable).
const recheckAfterCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-check lead after call',
    executeOnce: true,
    alwaysOutputData: true,
    // Ohne Zeitvergleich: eine gerade abgelaufene Reservierung zählt nicht als spätes Ergebnis; nur das Leeren durch log_call_outcome.
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: expr("AND({Reservierung}='{{ $('Check event').first().json.room }}', {Reserviert bis})"), options: { fields: ['Reservierung', 'Reserviert bis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Reservierung: 'call-TESTLEAD000001-abc123' } }]
});

const afterCall = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Still reserved?',
    notes: 'still_reserved = true: Lead sperren wie bisher. Sonst kam log_call_outcome dazwischen: nicht sperren, Fehler-Log (warn).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const room = $('Check event').first().json.room;
const d = $('Decide').first().json;
const lead = $('Re-check lead after call').all().map((i) => flat(i.json)).find((r) => r.id === d.lead.id && r['Reservierung'] === room);
if (lead) return [{ json: { still_reserved: true } }];
const when = DateTime.now().setZone('Europe/Berlin').toFormat('dd.MM.yyyy HH:mm');
return [{ json: { still_reserved: false, log: {
  'Kurztext': 'Ergebnis evtl. überschrieben · ' + room,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'warn',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – LiveKit-Ereignisse',
  'Meldung': when + ': Anruf ' + room + ' wurde als failed markiert, während log_call_outcome das Ergebnis speicherte. Lead nicht gesperrt. Bitte Ergebnis im Anruf prüfen (#282).',
  'Lead-ID': d.lead.id,
  'Call-ID': room,
} } }];`
    }
  },
  output: [{ json: { still_reserved: true } }]
});

const isReserved = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Lock lead?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.still_reserved === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { still_reserved: true } }]
});

const alertPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Late outcome log', parameters: { mode: 'runOnceForAllItems', jsCode: `const l = $('Still reserved?').first().json.log;\nreturn l ? [{ json: l }] : [];` } },
  output: [{ json: { Kurztext: 'Ergebnis evtl. überschrieben · call-TESTLEAD000001-abc123', Stufe: 'warn' } }]
});

const writeAlert = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Write late outcome log',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: [], schema: [] }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recERR000000000001' } }]
});

const leadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lead payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Decide').first().json.lead }];` } },
  output: [{ json: { id: 'recTESTLEAD000001', 'Reserviert bis': null } }]
});

const updateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Release lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const refill = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Refill lines',
    notes: 'Startet den Dispatcher wie „Outcome: refill lines“ in Agent-Tools. Ob gewählt wird, entscheidet allein der Dispatcher.',
    onError: 'continueRegularOutput',
    parameters: { source: 'database', workflowId: DISPATCH_WF, mode: 'once', options: { waitForSubWorkflow: false } }
  },
  output: [{ json: { executionId: '1234' } }]
});

const note = sticky('## StepSales – LiveKit-Ereignisse (#201)\nRückfall, wenn ein Anruf ohne Ergebnis endet: Auf room_finished (Signatur und SHA-256 geprüft) wird die Reservierung des Leads freigegeben, der Lead zur Prüfung gesperrt (Wählbar = false), der Anruf auf failed gesetzt und der Dispatcher gestartet.\nNormalfall mit Ergebnis: nichts zu tun (Reservierung ist schon weg).\nReihenfolge (#282): erst Anruf auf failed, dann Lead neu lesen. Ist die Reservierung dann weg, kam log_call_outcome dazwischen: Lead nicht sperren, Fehler-Log (warn) zur Prüfung des Anrufs.\nIn LiveKit Cloud: Webhook-URL https://n8n.activi.io/webhook/stepsales-livekit, signiert mit dem API-Key der Credential „StepSales LiveKit (Dispatcher)“.\nAbschalten = Workflow deaktivieren; dann gilt wieder der Ergebnisabgleich (bis 20 Min.).', [hook, hashBody, checkEvent, verifyJwt, checkSig], { color: 4 });

export default workflow('stepsales-livekit-ereignisse', 'StepSales – LiveKit-Ereignisse')
  .add(hook)
  .to(hashBody)
  .to(checkEvent)
  .to(verifyJwt)
  .to(checkSig)
  .to(grace)
  .to(findLead)
  .to(findCall)
  .to(decide)
  .to(recheckCall)
  .to(recheckLead)
  .to(confirmFresh)
  .to(callPayload)
  .to(hasCall.onTrue(updateCall).onFalse(recheckAfterCall))
  .add(updateCall)
  .to(recheckAfterCall)
  .add(recheckAfterCall)
  .to(afterCall)
  .to(isReserved.onTrue(leadPayload).onFalse(alertPayload))
  .add(leadPayload)
  .to(updateLead)
  .to(refill)
  .add(alertPayload)
  .to(writeAlert)
  .add(note)
  .group('Echtheit', [hashBody, checkEvent, verifyJwt, checkSig], { description: 'Prüfsumme, Ereignis- und Raumfilter, JWT, Claim sha256.' })
  .group('Prüfen', [grace, findLead, findCall, decide, recheckCall, recheckLead, confirmFresh], { description: 'Karenz, Reservierung und Ergebnis lesen, erneut lesen vor dem Schreiben.' })
  .group('Freigeben', [callPayload, hasCall, updateCall, recheckAfterCall, afterCall, isReserved, leadPayload, updateLead, refill, alertPayload, writeAlert], { description: 'Anruf failed, Lead neu lesen (#282), sperren und Dispatcher starten oder Fehler-Log.' });
