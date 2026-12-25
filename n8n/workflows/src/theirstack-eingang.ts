import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – TheirStack-Eingang“ (#258, ADR-0030). In n8n angelegt und veröffentlicht (ID MrQSS8p4vNWGsFVT, Stand 2026-12-25).
// Nimmt Zustellungen des TheirStack-Webhooks an (job.new, job.closed), prüft die Signatur über den
// Rohtext, legt das Ereignis im Puffer ab und antwortet sofort. Ausgewertet wird gesammelt in
// „StepSales – TheirStack-Import“; hier gibt es keinen Airtable-Zugriff außer der Zeile bei falscher Signatur.
// Echtheit: X-TheirStack-Signature-256 = "sha256=" + HMAC-SHA256(Secret, Rohtext) als Hex.
// TheirStack-Doku gelesen am 2026-12-11: „Verify webhook signatures“ (Header, Format, Rohtext, 403,
// Vergleich in fester Laufzeit) und „Receive TheirStack events“ (Umschlag { id, type, version, payload },
// 5 Sekunden, Wiederholung stündlich 2 Tage, mindestens einmal, Reihenfolge nicht garantiert).
// Vorbild für die Prüfung über den Rohtext: livekit-ereignisse.ts.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
// n8n-Data-Table „StepSales TheirStack-Puffer“ (angelegt am 2026-12-22, ID V8JJ4efvcfKlTKga; im Quelltext weiter über den Namen).
const BUFFER = { __rl: true, mode: 'name', value: 'StepSales TheirStack-Puffer' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
// Eigene Credential (Typ „Crypto“, Feld für das HMAC-Secret): dasselbe Secret wie im TheirStack-Webhook.
const SECRET = { crypto: newCredential('StepSales TheirStack Webhook Secret') };
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };

const hook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'TheirStack webhook',
    notes: 'Ohne Header-Auth: TheirStack kann keinen eigenen Header senden. Die Echtheit prüft die Signatur über den Rohtext (rawBody). Pfad mit nicht erratbarem Teil.',
    parameters: { httpMethod: 'POST', path: 'stepsales-theirstack-2fbee4dad6b4', authentication: 'none', responseMode: 'responseNode', options: { rawBody: true } }
  },
  output: [{ json: { headers: { 'x-theirstack-signature-256': 'sha256=abc' }, body: {} } }]
});

const readBody = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Read body',
    notes: 'Liest den Rohtext, solange das Binary noch da ist. Entscheidet nichts: abgelehnt wird in „Check signature“.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Läuft direkt nach dem Webhook: Der Crypto-Node gibt das Binary nicht weiter (#532).
// „Sign body“ braucht es noch, darum geht es hier mit hinaus.
let text = '';
try { text = (await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'); } catch (e) { text = ''; }
return [{ json: { text: text }, binary: $input.first().binary }];`
    }
  },
  output: [{ json: { text: '{}' } }]
});

const signBody = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: {
    name: 'Sign body',
    // Ohne Body fehlt das Binary: Fehlerausgang → 403. Ein Fehler vor der Prüfung darf nie das Wählen stoppen.
    onError: 'continueErrorOutput',
    notes: 'HMAC-SHA256 über den Rohtext (Binary „data“) mit dem Secret aus der Credential, Ergebnis als Hex.',
    parameters: { action: 'hmac', type: 'SHA256', binaryData: true, binaryPropertyName: 'data', dataPropertyName: 'body_hmac', encoding: 'hex' },
    credentials: SECRET
  },
  output: [{ json: { body_hmac: 'abc' } }]
});

const checkSig = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check signature',
    notes: 'Vergleicht den Header mit "sha256=" + HMAC in fester Laufzeit. Nur bei gültiger Signatur wird der Rohtext aus „Read body“ ausgewertet.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const hook = $('TheirStack webhook').first().json || {};
const headers = hook.headers || {};
const got = String(headers['x-theirstack-signature-256'] || '').trim().toLowerCase();
const hex = String(($input.first().json || {}).body_hmac || '').trim().toLowerCase();
const want = /^[0-9a-f]{64}$/.test(hex) ? 'sha256=' + hex : '';
// Vergleich in fester Laufzeit: Ein Angreifer soll aus der Antwortzeit nichts über die Signatur lernen.
const same = (a, b) => {
  if (!a || !b || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
};
const now = DateTime.now().toUTC().toISO();
if (!same(got, want)) return [{ json: { valid: false, has_header: !!got, received_at: now } }];
const text = String(($('Read body').first().json || {}).text || '');
// Rohtext nicht lesbar oder leer: nichts speichern und ablehnen, damit TheirStack später wiederholt
// (Graphify, PR #349). Eine echte Zustellung hat immer einen JSON-Body.
if (!text) return [{ json: { valid: false, has_header: true, body_unreadable: true, received_at: now } }];
let ev = null;
try { ev = JSON.parse(text); } catch (e) { ev = null; }
const obj = ev && typeof ev === 'object' && !Array.isArray(ev) ? ev : {};
const rawId = obj.id;
const id = (typeof rawId === 'number' && Number.isSafeInteger(rawId) && rawId >= 0) || (typeof rawId === 'string' && /^[A-Za-z0-9_-]{1,64}$/.test(rawId)) ? String(rawId) : '';
const type = typeof obj.type === 'string' && /^[a-z_]{1,40}\\.[a-z_]{1,40}$/.test(obj.type) ? obj.type : '';
const p = obj.payload && typeof obj.payload === 'object' ? obj.payload : {};
const jobId = (typeof p.id === 'number' && Number.isSafeInteger(p.id) && p.id >= 0) || (typeof p.id === 'string' && /^[0-9]{1,20}$/.test(p.id)) ? String(p.id) : '';
// Signiert, aber ohne lesbare id oder Art: kommt von TheirStack, also speichern (Schlüssel aus der Prüfsumme)
// und mit 200 antworten, sonst wiederholt TheirStack zwei Tage lang. Der Import meldet es im Fehler-Log.
return [{ json: {
  valid: true,
  event_id: id || 'hmac-' + hex.slice(0, 32),
  event_type: type || 'unlesbar',
  job_id: jobId,
  body: text,
  received_at: now,
} }];`
    }
  },
  output: [{ json: { valid: true, event_id: '1', event_type: 'job.new', job_id: '1', body: '{}', received_at: '2026-12-11T10:00:00.000Z' } }]
});

const isValid = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Signatur gültig?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.valid === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { valid: true } }]
});

const findEvent = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Puffer prüfen',
    alwaysOutputData: true,
    // Puffer nicht lesbar (z. B. Data Table fehlt): 500, TheirStack wiederholt stündlich (Graphify, PR #349).
    onError: 'continueErrorOutput',
    notes: 'TheirStack stellt mindestens einmal zu; eine Wiederholung trägt dieselbe Ereignis-id.',
    parameters: {
      resource: 'row', operation: 'get', dataTableId: BUFFER, matchType: 'allConditions', returnAll: false, limit: 1,
      filters: { conditions: [{ keyName: 'event_id', condition: 'eq', keyValue: expr("{{ $('Check signature').first().json.event_id }}") }] }
    }
  },
  output: [{ json: {} }]
});

const isNew = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Neu?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: {} }]
});

const saveEvent = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Ereignis speichern',
    // Scheitert das Speichern, antwortet der Eingang 500: TheirStack wiederholt dann (stündlich, 2 Tage).
    onError: 'continueErrorOutput',
    parameters: {
      resource: 'row', operation: 'insert', dataTableId: BUFFER,
      columns: {
        mappingMode: 'defineBelow',
        value: {
          event_id: expr("{{ $('Check signature').first().json.event_id }}"),
          event_type: expr("{{ $('Check signature').first().json.event_type }}"),
          job_id: expr("{{ $('Check signature').first().json.job_id }}"),
          body: expr("{{ $('Check signature').first().json.body }}"),
          received_at: expr("{{ $('Check signature').first().json.received_at }}"),
          processed: false,
          processed_at: '',
          result: '',
        },
        schema: [
          { id: 'event_id', displayName: 'event_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'event_type', displayName: 'event_type', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'job_id', displayName: 'job_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'body', displayName: 'body', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'received_at', displayName: 'received_at', required: false, defaultMatch: false, display: true, type: 'dateTime', canBeUsedToMatch: true },
          { id: 'processed', displayName: 'processed', required: false, defaultMatch: false, display: true, type: 'boolean', canBeUsedToMatch: true },
          { id: 'processed_at', displayName: 'processed_at', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'result', displayName: 'result', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true }
        ]
      }
    }
  },
  output: [{ json: { id: 1 } }]
});

const respond200 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 200', notes: 'Direkt nach dem Speichern (TheirStack wartet 5 Sekunden). Auch für eine Wiederholung derselben id.', parameters: { respondWith: 'json', responseBody: '{"ok":true}', options: { responseCode: 200 } } }
});

const respond200dup = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 200 (Dublette)', notes: 'Ereignis-id schon im Puffer: nichts speichern, trotzdem 200, sonst wiederholt TheirStack.', parameters: { respondWith: 'json', responseBody: '{"ok":true,"duplicate":true}', options: { responseCode: 200 } } }
});

const respond500 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 500', parameters: { respondWith: 'noData', options: { responseCode: 500 } } }
});

const respond403 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 403', notes: 'Falsch oder nicht signiert: nichts speichern.', parameters: { respondWith: 'noData', options: { responseCode: 403 } } }
});

const sigLog = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Signatur-Fehler',
    notes: 'Höchstens eine Zeile je Stunde im Fehler-Log: Ein Angreifer soll mit falsch signierten Aufrufen keine Airtable-Anfragen verbrauchen.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const hour = DateTime.now().setZone('Europe/Berlin').toFormat('yyyy-LL-dd HH');
// Statische Daten gibt es nur im veröffentlichten Workflow; im Test fehlen sie, dann wird jedes Mal protokolliert.
const store = typeof $getWorkflowStaticData === 'function' ? $getWorkflowStaticData('global') : null;
if (store) {
  if (store.sig_error_hour === hour) return [];
  store.sig_error_hour = hour;
}
// Auch über den Fehlerausgang von „Sign body“ (ohne Body) erreichbar: dann lief „Check signature“ nicht.
const headers = ($('TheirStack webhook').first().json || {}).headers || {};
const c = { has_header: !!String(headers['x-theirstack-signature-256'] || '').trim() };
return [{ json: {
  'Kurztext': 'TheirStack-Eingang: falsche Signatur · ' + hour + ' Uhr',
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'warn',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – TheirStack-Eingang',
  'Meldung': 'Zustellung mit ' + (c.has_header ? 'falscher' : 'fehlender') + ' Signatur abgelehnt (403). Weitere in dieser Stunde werden nicht einzeln protokolliert. Häufen sich solche Zeilen: Secret in TheirStack und in der n8n-Credential vergleichen, ohne es auszugeben.',
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { Kurztext: 'TheirStack-Eingang: falsche Signatur · 2026-12-11 10 Uhr', Stufe: 'warn' } }]
});

const writeSigLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Signatur-Fehler protokollieren',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000001' } }]
});

const note = sticky('## StepSales – TheirStack-Eingang (#258)\nNimmt job.new und job.closed von TheirStack an. Signatur (HMAC-SHA256 über den Rohtext) → Puffer (Data Table „StepSales TheirStack-Puffer“, Schlüssel = Ereignis-id) → 200 sofort.\nFalsch signiert → 403 (höchstens eine Fehler-Log-Zeile je Stunde). Speichern scheitert → 500, TheirStack wiederholt.\nAusgewertet wird gesammelt in „StepSales – TheirStack-Import“.\nKein Error-Workflow „Fehler-Stopp“ anhängen: er würde das Wählen abschalten.', [hook, readBody, signBody, checkSig, isValid], { color: 4 });

export default workflow('stepsales-theirstack-eingang', 'StepSales – TheirStack-Eingang')
  .add(hook)
  .to(readBody)
  .to(signBody)
  .to(checkSig)
  .to(isValid.onTrue(findEvent).onFalse(respond403))
  .add(findEvent)
  .to(isNew.onTrue(saveEvent).onFalse(respond200dup))
  .add(saveEvent)
  .to(respond200)
  .add(signBody.onError(respond403))
  .add(findEvent.onError(respond500))
  .add(saveEvent.onError(respond500))
  .add(respond403)
  .to(sigLog)
  .to(writeSigLog)
  .add(note)
  // Gruppen: n8n nimmt eine Gruppe nur an, wenn sie zusammenhängt, genau einen Eingangs-Node und
  // einen Ausgangs-Node hat und die Beschreibung höchstens 145 Zeichen lang ist. Verzweigungen mit
  // einem Ausgang nach außen bleiben ohne Gruppe, ebenso die einzelnen Antwort-Nodes und die
  // Puffer-Nodes (Verzweigung mit Fehlerausgang).
  .group('Antworten', [respond403, sigLog, writeSigLog], { description: '403 bei falscher Signatur; höchstens eine Fehler-Log-Zeile je Stunde.' });
