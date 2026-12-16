import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Transkript ablegen“ (#483, ADR-0035). Nur Quelltext, in n8n noch nicht angelegt.
// Der Agent schickt am Gesprächsende die Wortmeldungen; dieser Workflow prüft sie, sieht in Airtable nach,
// ob der Anruf ein Testgespräch ist, und schreibt eine JSON-Datei in den R2-Bucket (S3-Schnittstelle).
// Vertrag der Datei: docs/contracts/transkript-ablage.md. Gelesen wird sie nur vom Dashboard.
// Eigener Workflow statt eines Tools in „Agent-Tools“: Dort hängt jeder Aufruf an einem Lead, und ein Fehler
// hier soll nie ein Verkaufs-Tool berühren.
// In n8n nach dem Anlegen von Hand einstellen (das SDK kennt keine Workflow-Einstellungen):
// „Erfolgreiche Ausführungen speichern“ = nein und „Fehlgeschlagene Ausführungen speichern“ = nein,
// sonst steht der Wortlaut jedes Gesprächs zusätzlich in den Ausführungsdaten von n8n.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
// Eigene Credential (Typ „S3“): R2-Token nur mit „Object Read & Write“ auf diesen einen Bucket.
// Endpoint https://<Konto-ID>.eu.r2.cloudflarestorage.com, Region auto, „Force Path Style“ an.
const R2 = { s3: newCredential('StepSales R2 Transkripte') };
const BUCKET = 'stepsales-transkripte';
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'loose' };

const hook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Transcript call',
    notes: 'Gleiches Secret wie der Tools-Webhook (Header X-StepSales-Secret).',
    parameters: { httpMethod: 'POST', path: 'stepsales-transkript', authentication: 'headerAuth', responseMode: 'responseNode', options: {} },
    credentials: { httpHeaderAuth: newCredential('StepSales Tools Secret') }
  },
  output: [{ json: { body: { tool: 'store_transcript', call_id: 'call-TEST-0001', agent: 'stepsales-gptlive', args: { version: 1, items: [] } } } }]
});

const validate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Validate transcript',
    notes: 'Prüft den Umschlag und baut die Einträge neu auf: nur role, text, at. Alles andere fällt weg.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = ($input.first().json || {}).body || {};
const bad = (m) => [{ json: { valid: false, response: { ok: false, error: { code: 'bad_request', message: m } } } }];
if (b.tool !== 'store_transcript') return bad('unbekanntes Tool');
const callId = typeof b.call_id === 'string' ? b.call_id : '';
// Gleiche Regel wie im Dashboard (dashboard/src/transcripts.ts): daraus entsteht der Schlüssel der Datei.
if (!/^[A-Za-z0-9][A-Za-z0-9_-]{2,119}$/.test(callId)) return bad('call_id fehlt oder hat eine ungültige Form');
const a = b.args && typeof b.args === 'object' && !Array.isArray(b.args) ? b.args : {};
if (a.version !== 1) return bad('version muss 1 sein');
if (!Array.isArray(a.items) || !a.items.length) return bad('items fehlt oder ist leer');
if (a.items.length > 1000) return bad('zu viele Einträge (höchstens 1000)');
const ROLES = ['agent', 'user', 'tool'];
// Ohne Rückstrich geschrieben: Der Text steht in einem Template-Literal, und so gibt es nichts zu entwerten.
const ISO = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?Z$/;
const iso = (v) => (typeof v === 'string' && ISO.test(v) && !Number.isNaN(Date.parse(v)) ? v : null);
const items = [];
for (const it of a.items) {
  if (!it || typeof it !== 'object' || !ROLES.includes(it.role) || typeof it.text !== 'string') return bad('Eintrag ohne gültige role oder text');
  const text = it.text.trim();
  if (!text) continue;
  // Zeichen zählen wie Python (Codepunkte), nicht UTF-16-Einheiten: Der Agent kürzt auf 4000 Zeichen.
  if (Array.from(text).length > 4000) return bad('Text eines Eintrags zu lang (höchstens 4000 Zeichen)');
  // Werkzeug: nur der Name. Argumente und Ergebnisse (Telefonnummer, E-Mail, Preise) gehören nicht in die Ablage.
  if (it.role === 'tool' && !/^[A-Za-z0-9_.-]{1,120}$/.test(text)) return bad('tool-Eintrag darf nur den Namen des Werkzeugs tragen');
  items.push({ role: it.role, text, at: iso(it.at) });
}
if (!items.length) return bad('items enthält keinen Text');
const agent = typeof b.agent === 'string' && /^[A-Za-z0-9_-]{1,60}$/.test(b.agent) ? b.agent : '';
return [{ json: { valid: true, call_id: callId, agent, started_at: iso(a.started_at), ended_at: iso(a.ended_at), items } }];`
    }
  },
  output: [{ json: { valid: true, call_id: 'call-TEST-0001', agent: 'stepsales-gptlive', started_at: null, ended_at: null, items: [{ role: 'agent', text: 'TEST', at: null }] } }]
});

const isValid = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Anfrage gültig?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }, options: {} }
  },
  output: [{ json: { valid: true } }]
});

const findCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find call',
    executeOnce: true,
    alwaysOutputData: true,
    // Airtable nicht erreichbar: 500, der Agent meldet es im Log; das Anrufergebnis bleibt, wie es ist.
    onError: 'continueErrorOutput',
    notes: 'Nur Call-ID und Testdaten. Die Call-ID ist oben auf Buchstaben, Ziffern, - und _ geprüft. Bis zu 10 Treffer: Gibt es die Call-ID mehrfach, müssen alle Zeilen Testdaten sein.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: false, limit: 10, filterByFormula: expr("{Call-ID}='{{ $('Validate transcript').first().json.call_id }}'"), options: { fields: ['Call-ID', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001', 'Call-ID': 'call-TEST-0001', Testdaten: true } }]
});

const buildFile = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build file',
    notes: 'Entscheidet, ob abgelegt wird, und baut die Datei nach dem Vertrag (Version 1).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const v = $('Validate transcript').first().json;
const flat = (row) => (row && row.fields && typeof row.fields === 'object' ? { id: row.id, ...row.fields } : (row || {}));
// Alle Zeilen mit dieser Call-ID (höchstens 10). Eine Call-ID sollte es einmal geben; gibt es sie
// mehrfach, entscheidet nicht die zufällig erste Zeile.
const rows = $input.all().map((i) => flat(i.json)).filter((r) => r.id && r['Call-ID'] === v.call_id);
const no = (code, message) => [{ json: { store: false, response: { ok: false, error: { code, message } } } }];
// Der Anruf muss in Airtable stehen: Das Dashboard findet ein Transkript nur über Anrufe.Call-ID.
if (!rows.length) return no('call_unknown', 'Zu dieser Call-ID gibt es keinen Anruf');
// Die Suche liefert höchstens 10 Zeilen. Sind es 10, kann es weitere geben, die hier niemand sieht:
// dann wird nicht abgelegt (Graphify, PR #485).
if ($input.all().length >= 10) return no('call_ambiguous', 'Zu dieser Call-ID gibt es zu viele Anrufe');
// Bis Frist, Leserkreis und Hinweis im Gespräch entschieden sind (#4, ADR-0035): nur Testgespräche.
// Maßgeblich ist Anrufe.Testdaten, nicht die Angabe des Agents.
const ONLY_TEST = true;
const test = rows.every((r) => r['Testdaten'] === true);
if (ONLY_TEST && !test) return no('not_test', 'Abgelegt werden nur Testgespräche');
const file = { version: 1, call_id: v.call_id, agent: v.agent, started_at: v.started_at, ended_at: v.ended_at, test, items: v.items };
const content = JSON.stringify(file);
// Das Dashboard liest höchstens 1.000.000 Bytes.
if (Buffer.byteLength(content, 'utf8') > 1000000) return no('too_large', 'Transkript ist größer als 1 MB');
return [{ json: { store: true, file_name: 'transkripte/v1/' + v.call_id + '.json', content, response: { ok: true, data: { stored: true, items: v.items.length } } } }];`
    }
  },
  output: [{ json: { store: true, file_name: 'transkripte/v1/call-TEST-0001.json', content: '{}', response: { ok: true, data: { stored: true, items: 1 } } } }]
});

const shouldStore = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Ablegen?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.store === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }, options: {} }
  },
  output: [{ json: { store: true } }]
});

const upload = node({
  type: 'n8n-nodes-base.s3',
  version: 1,
  config: {
    name: 'In R2 schreiben',
    onError: 'continueErrorOutput',
    notes: 'Eine Datei je Gespräch; dieselbe Call-ID ersetzt die Datei. Der Bucket ist privat; R2 kennt keine ACL je Objekt.',
    parameters: { resource: 'file', operation: 'upload', bucketName: BUCKET, binaryData: false, fileName: expr('{{ $json.file_name }}'), fileContent: expr('{{ $json.content }}'), additionalFields: {} },
    credentials: R2
  },
  output: [{ json: { success: true } }]
});

const respondOk = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort abgelegt', parameters: { respondWith: 'json', responseBody: expr("{{ $('Build file').first().json.response }}"), options: { responseCode: 200 } } }
});

const respondNo = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort nicht abgelegt', notes: 'Fachliche Ablehnung: 200 mit ok=false, wie beim Tools-Webhook.', parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 200 } } }
});

const respond400 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 400', parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 400 } } }
});

const respond500 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Antwort 500', notes: 'Ohne Inhalt: kein Fehlertext von Airtable oder R2 nach außen.', parameters: { respondWith: 'noData', options: { responseCode: 500 } } }
});

const note = sticky('## StepSales – Transkript ablegen (#483)\nAgent → dieser Webhook → R2-Bucket `stepsales-transkripte` (EU). Gelesen wird nur im Dashboard (Reiter „Gespräche“).\n\n**Nur Testgespräche** (Anrufe.Testdaten), bis Frist und Hinweis im Gespräch entschieden sind (#4).\n\n**Einstellung von Hand:** Ausführungen nicht speichern (weder erfolgreiche noch fehlgeschlagene), sonst steht der Wortlaut in n8n.', [validate, buildFile], { color: 4 });

export default workflow('stepsales-transkript-ablegen', 'StepSales – Transkript ablegen')
  .add(hook)
  .to(validate)
  .to(isValid.onTrue(findCall).onFalse(respond400))
  .add(findCall)
  .to(buildFile)
  .to(shouldStore.onTrue(upload).onFalse(respondNo))
  .add(upload)
  .to(respondOk)
  .add(findCall.onError(respond500))
  .add(upload.onError(respond500))
  .add(note)
  // Nur eine Gruppe: Die Fehlerausgänge von „Find call“ und „In R2 schreiben“ führen beide zu „Antwort 500“,
  // und eine Gruppe darf nur einen Eingang und einen Ausgang haben (n8n-Validator, 2026-12-16).
  .group('Prüfen', [validate, isValid], { description: 'Umschlag, Call-ID, Einträge. Ungültig: 400.' });
