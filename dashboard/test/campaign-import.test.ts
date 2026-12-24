// Kampagnen-Import aus Voice Control (#245). Alle Daten fiktiv; n8n ist nachgestellt.
import assert from 'node:assert/strict';
import { before, beforeEach, test } from 'node:test';

import { IMPORT_MAX_BYTES, parseImport, personOf } from '../src/campaign-import.ts';
import { handle, resetStateForTests } from '../src/index.ts';
import { makeEnv, makeKeys, type Keys } from './helpers.ts';

const ORIGIN = 'https://dashboard.example.com';
const SECRET = 'test-secret-kein-echtes';
const FILE = { format_version: '0.1', kampagne: { id: 'TEST_K9', name: 'TEST Geheimer Inhalt' } };
const CONFIGURED = { N8N_API_URL: 'https://n8n.test/', KAMPAGNEN_IMPORT_SECRET: SECRET, KAMPAGNEN_IMPORT_PERSONEN: 'denis@example.com=Denis, Adel@example.com=Adel' };

let keys: Keys;
let token: string;
before(async () => {
  keys = await makeKeys();
  token = await keys.sign();
});
beforeEach(() => resetStateForTests());

const reply = (status: number, body: unknown) => async () => new Response(typeof body === 'string' ? body : JSON.stringify(body), { status });

function world(answer: () => Promise<Response>, envOver: Record<string, unknown> = CONFIGURED) {
  const sent: { url: string; init: RequestInit; body: any }[] = [];
  const { env } = makeEnv(envOver);
  const fetchImpl = (async (url: string, init: RequestInit) => {
    sent.push({ url: String(url), init, body: JSON.parse(String(init.body)) });
    return answer();
  }) as unknown as typeof fetch;
  const post = async (body: unknown, headers: Record<string, string> = {}, method = 'POST') => {
    const response = await handle(new Request(`${ORIGIN}/api/campaign-import`, {
      method,
      headers: { 'Cf-Access-Jwt-Assertion': token, Origin: ORIGIN, 'Content-Type': 'application/json', ...headers },
      ...(method === 'POST' ? { body: typeof body === 'string' ? body : JSON.stringify(body) } : {}),
    }), env, { fetchImpl, keyResolver: keys.resolver });
    const text = await response.text();
    let json: any = null;
    try { json = JSON.parse(text); } catch { /* 405 ist Text */ }
    return { status: response.status, json, text };
  };
  return { sent, post };
}
const CHECKED = { ok: true, data: { modus: 'nur_pruefen', fall: 'neu' } };
const WRITTEN = { ok: true, data: { modus: 'schreiben', fall: 'neu' } };

test('Prüfen: n8n bekommt nur_pruefen = true, das Secret bleibt aus der Antwort', async () => {
  const w = world(reply(200, CHECKED));
  const r = await w.post({ datei: FILE, datei_name: 'TEST Käse (1).json', testdaten: true });
  assert.equal(r.status, 200);
  assert.deepEqual(r.json, CHECKED);
  assert.equal(w.sent.length, 1);
  assert.equal(w.sent[0].url, 'https://n8n.test/webhook/stepsales-kampagnen-import');
  assert.equal(new Headers(w.sent[0].init.headers).get('x-stepsales-secret'), SECRET);
  assert.equal(w.sent[0].init.redirect, 'manual');
  assert.deepEqual(w.sent[0].body, { datei: FILE, nur_pruefen: true, bei_vorhandener_kampagne: 'fehlendes_ergaenzen', ausgeloest_von: 'Denis', datei_name: 'TEST K_se _1_.json', testdaten: true });
  assert.ok(!r.text.includes(SECRET));
});

test('Schreiben: anlegen rührt eine vorhandene Kampagne nicht an, ergaenzen nur Fehlendes; der Name kommt aus der Anmeldung', async () => {
  for (const [schreiben, wahl] of [['anlegen', 'nichts'], ['ergaenzen', 'fehlendes_ergaenzen']]) {
    const w = world(reply(200, WRITTEN));
    const r = await w.post({ datei: FILE, testdaten: false, schreiben, ausgeloest_von: 'Adel' });
    assert.equal(r.status, 200);
    assert.equal(w.sent[0].body.nur_pruefen, false);
    assert.equal(w.sent[0].body.bei_vorhandener_kampagne, wahl);
    assert.equal(w.sent[0].body.ausgeloest_von, 'Denis');
  }
});

test('ohne passende Anfrage geht nichts an n8n', async () => {
  const w = world(reply(200, WRITTEN));
  const ok = { datei: FILE, testdaten: false, schreiben: 'anlegen' };
  const cases: [unknown, Record<string, string>, number, string][] = [
    [ok, { Origin: 'https://fremd.example.com' }, 403, 'bad_origin'],
    [ok, { 'Content-Type': 'text/plain' }, 415, 'bad_content_type'],
    ['{kaputt', {}, 400, 'bad_body'],
    ['null', {}, 400, 'bad_request'],
    [{ ...ok, datei: [] }, {}, 400, 'bad_request'],
    [{ ...ok, schreiben: true }, {}, 400, 'bad_request'],
    [{ ...ok, testdaten: 'nein' }, {}, 400, 'bad_request'],
    [{ ...ok, datei: { x: 'x'.repeat(IMPORT_MAX_BYTES) } }, {}, 413, 'too_large'],
  ];
  for (const [body, headers, status, code] of cases) {
    const r = await w.post(body, headers);
    assert.deepEqual([r.status, r.json.code], [status, code]);
  }
  assert.equal((await w.post(null, {}, 'GET')).status, 405);
  assert.equal((await w.post(ok, { 'Cf-Access-Jwt-Assertion': '' })).status, 403);
  assert.equal(w.sent.length, 0);
});

test('fehlende Einrichtung: ohne Secret geht nichts, ohne Namen nur das Prüfen', async () => {
  const none = world(reply(200, CHECKED), { N8N_API_URL: 'https://n8n.test' });
  const r = await none.post({ datei: FILE, testdaten: false });
  assert.deepEqual([r.status, r.json.code, none.sent.length], [503, 'not_configured', 0]);

  const noName = world(reply(200, CHECKED), { ...CONFIGURED, KAMPAGNEN_IMPORT_PERSONEN: 'denis@example.com=Fremd' });
  assert.equal((await noName.post({ datei: FILE, testdaten: false })).status, 200);
  assert.ok(!('ausgeloest_von' in noName.sent[0].body));
  const write = await noName.post({ datei: FILE, testdaten: false, schreiben: 'anlegen' });
  assert.deepEqual([write.status, write.json.code, noName.sent.length], [403, 'import_person_unknown', 1]);
});

test('Antworten von n8n: Ablehnungen kommen durch, ein unbekannter Ausgang heißt beim Schreiben „unklar“', async () => {
  const refused = { ok: false, error: { code: 'kampagne_vorhanden' } };
  const broken = { ok: false, error: { code: 'import_unvollstaendig' }, data: { geschrieben: {} } };
  const down = async () => { throw new Error('Zeitüberschreitung'); };
  const cases: [() => Promise<Response>, number, string, string][] = [
    [reply(200, refused), 200, 'kampagne_vorhanden', 'kampagne_vorhanden'],
    [reply(400, { ok: false, error: { code: 'bad_request', fehler: [] } }), 400, 'bad_request', 'bad_request'],
    [reply(500, broken), 500, 'import_unvollstaendig', 'import_unvollstaendig'],
    [reply(403, 'Authorization data is wrong!'), 502, 'import_auth', 'import_auth'],
    [reply(404, { code: 404 }), 502, 'import_inactive', 'import_inactive'],
    [reply(500, { message: 'Error in workflow' }), 502, 'import_unreachable', 'import_unclear'],
    [reply(200, ''), 502, 'import_unreachable', 'import_unclear'],
    [reply(200, { ok: true }), 502, 'import_unreachable', 'import_unclear'],
    [down, 502, 'import_unreachable', 'import_unclear'],
  ];
  for (const [answer, status, check, write] of cases) {
    for (const [schreiben, code] of [[undefined, check], ['anlegen', write]]) {
      const r = await world(answer).post({ datei: FILE, testdaten: false, schreiben });
      assert.equal(r.json.ok, false);
      assert.deepEqual([r.status, r.json.code ?? r.json.error.code], [status, code]);
    }
  }
  // Ein ok zur falschen Betriebsart ist kein Erfolg.
  assert.equal((await world(reply(200, CHECKED)).post({ datei: FILE, testdaten: false, schreiben: 'anlegen' })).json.code, 'import_unclear');
});

test('das Log nennt Person und Ausgang, aber weder Inhalt der Datei noch Secret', async (t) => {
  const lines: string[] = [];
  t.mock.method(console, 'log', (line: string) => { lines.push(line); });
  await world(reply(200, WRITTEN)).post({ datei: FILE, testdaten: false, schreiben: 'anlegen' });
  const line = lines.find((l) => l.includes('campaign_import')) ?? '';
  assert.ok(line.includes('denis@example.com') && line.includes('anlegen'));
  assert.ok(!line.includes('Geheimer Inhalt') && !line.includes(SECRET));
});

test('Hilfen: Name zur Adresse, leerer Dateiname', () => {
  assert.equal(personOf('a@example.com=Adel', 'A@Example.com'), 'Adel');
  assert.equal(personOf('a@example.com=adel', 'a@example.com'), null);
  assert.equal(personOf(undefined, ''), null);
  assert.ok(!('datei_name' in (parseImport({ datei: {}, datei_name: '', testdaten: false }) ?? {})));
});
