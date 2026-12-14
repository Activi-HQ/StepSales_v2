// Voice Control (#221). Alle Daten fiktiv.
import assert from 'node:assert/strict';
import { before, beforeEach, test } from 'node:test';

import { TABLES } from '../src/airtable.ts';
import { LEAD_RULES_TABLE, parseControl } from '../src/control.ts';
import { handle, resetStateForTests } from '../src/index.ts';
import { makeEnv, makeKeys, type Keys } from './helpers.ts';

const NOW = new Date('2026-12-10T10:00:00.000Z');
const ORIGIN = 'https://dashboard.example.com';
const CAMPAIGN = 'recTESTKAMPAGNE01';
const RULE = 'recTESTREGEL00001';

let keys: Keys;
let token: string;
before(async () => {
  keys = await makeKeys();
  token = await keys.sign();
});
beforeEach(() => resetStateForTests());

type Call = { method: string; path: string; body: any; auth: string | null };

function world(over: { config?: [string, string][]; campaign?: Record<string, unknown>; rule?: Record<string, unknown>; failPatch?: number; failLog?: boolean } = {}) {
  const calls: Call[] = [];
  const config = (over.config ?? [['dial_enabled', 'false'], ['max_parallel_calls', '1'], ['max_parallel_hard_limit', '3']])
    .map(([k, v], i) => ({ id: `recCFG${i}`, fields: { Schlüssel: k, Wert: v } }));
  const records: Record<string, any> = {
    [`${TABLES.campaigns}/${CAMPAIGN}`]: { id: CAMPAIGN, fields: { 'Kampagnen-ID': 'TEST-K1', Status: 'Aktiv', ...over.campaign } },
    [`${LEAD_RULES_TABLE}/${RULE}`]: { id: RULE, fields: { Regel: 'TEST Regel', Aktiv: true, ...over.rule } },
  };
  const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input));
    const path = url.pathname.split('/').slice(3).join('/');
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(String(init.body)) : null;
    calls.push({ method, path, body, auth: new Headers(init?.headers).get('authorization') });
    if (path === `${TABLES.config}/listRecords`) return new Response(JSON.stringify({ records: config }));
    if (method === 'GET') {
      const rec = records[path];
      return rec ? new Response(JSON.stringify(rec)) : new Response('{}', { status: 404 });
    }
    if (method === 'PATCH') {
      if (over.failPatch) return new Response('{}', { status: over.failPatch });
      // Gespeicherten Stand nachführen, damit erneutes Lesen den neuen Wert sieht.
      for (const r of body.records) {
        const row = config.find((c) => c.id === r.id);
        if (row) Object.assign(row.fields, r.fields);
        const rec = records[`${path}/${r.id}`];
        if (rec) Object.assign(rec.fields, r.fields);
      }
      return new Response(JSON.stringify({ records: body.records }));
    }
    if (method === 'POST' && path === TABLES.errors) {
      if (over.failLog) return new Response('{}', { status: 422 });
      return new Response(JSON.stringify({ records: [{ id: 'recLOG' }] }));
    }
    return new Response('{}', { status: 400 });
  }) as typeof fetch;
  const { env } = makeEnv({ AIRTABLE_WRITE_TOKEN: 'write-token-kein-echter' });
  const deps = { now: () => NOW, fetchImpl, keyResolver: keys.resolver };
  const post = (body: unknown, headers: Record<string, string> = {}, envOver: Record<string, unknown> = {}) =>
    handle(
      new Request(`${ORIGIN}/api/control`, {
        method: 'POST',
        headers: { 'Cf-Access-Jwt-Assertion': token, Origin: ORIGIN, 'Content-Type': 'application/json', ...headers },
        body: JSON.stringify(body),
      }),
      { ...env, ...envOver },
      deps,
    );
  return { calls, post, writes: () => calls.filter((c) => c.method === 'PATCH'), logs: () => calls.filter((c) => c.method === 'POST' && c.path === TABLES.errors) };
}

test('parseControl: ohne Bestätigung, falsche Werte und fremde IDs werden abgelehnt', () => {
  assert.equal(parseControl({ action: 'dial_enabled', value: true }), 'confirm_missing');
  assert.equal(parseControl({ action: 'dial_enabled', value: 'true', confirm: true }), 'bad_value');
  assert.equal(parseControl({ action: 'dial_enabled', value: true, confirm: true }), 'dial_on_not_allowed');
  assert.equal(parseControl({ action: 'max_parallel_calls', value: 21, confirm: true }), 'bad_value');
  assert.equal(parseControl({ action: 'max_parallel_calls', value: 1.5, confirm: true }), 'bad_value');
  assert.equal(parseControl({ action: 'campaign_status', id: 'x', value: 'Aktiv', confirm: true }), 'bad_id');
  assert.equal(parseControl({ action: 'campaign_status', id: CAMPAIGN, value: 'Beendet', confirm: true }), 'bad_value');
  assert.equal(parseControl({ action: 'delete_all', confirm: true }), 'bad_action');
});

test('ohne Anmeldung, fremden Ursprung oder ohne JSON wird nichts geschrieben', async () => {
  const w = world();
  const body = { action: 'max_parallel_calls', value: 2, confirm: true };
  const anon = await handle(new Request(`${ORIGIN}/api/control`, { method: 'POST', body: JSON.stringify(body) }), makeEnv().env, { keyResolver: keys.resolver });
  assert.equal(anon.status, 403);
  assert.equal((await w.post(body, { Origin: 'https://evil.example' })).status, 403);
  assert.equal((await w.post(body, { Origin: '' })).status, 403);
  assert.equal((await w.post(body, { 'Content-Type': 'text/plain' })).status, 415);
  assert.equal(w.calls.length, 0);
});

test('GET auf /api/control ist nicht erlaubt; andere Pfade bleiben nur lesend', async () => {
  const w = world();
  const get = await handle(new Request(`${ORIGIN}/api/control`, { headers: { 'Cf-Access-Jwt-Assertion': token } }), makeEnv().env, { keyResolver: keys.resolver });
  assert.equal(get.status, 405);
  const post = await handle(
    new Request(`${ORIGIN}/api/summary`, { method: 'POST', headers: { 'Cf-Access-Jwt-Assertion': token } }),
    makeEnv().env,
    { keyResolver: keys.resolver },
  );
  assert.equal(post.status, 405);
  assert.equal(w.calls.length, 0);
});

test('ohne Schreib-Token: 503, kein Zugriff mit dem Lese-Token', async () => {
  const w = world();
  const response = await w.post({ action: 'max_parallel_calls', value: 2, confirm: true }, {}, { AIRTABLE_WRITE_TOKEN: '' });
  assert.equal(response.status, 503);
  assert.equal(w.calls.length, 0);
});

test('Wählbetrieb ausschalten: schreibt nur Config.dial_enabled mit dem Schreib-Token und protokolliert', async () => {
  const w = world({ config: [['dial_enabled', 'true']] });
  const response = await w.post({ action: 'dial_enabled', value: false, confirm: true });
  assert.equal(response.status, 200);
  const result = await response.json();
  assert.deepEqual([result.changed, result.old, result.new, result.logged], [true, true, false, true]);
  assert.deepEqual(w.writes()[0].body, { records: [{ id: 'recCFG0', fields: { Wert: 'false' } }] });
  assert.ok(w.calls.every((c) => c.auth === 'Bearer write-token-kein-echter'));
  const log = w.logs()[0].body.records[0].fields;
  assert.equal(log.Stufe, 'info');
  assert.equal(log.Erledigt, true);
  assert.deepEqual(JSON.parse(log.Meldung), { wer: 'denis@example.com', wann: NOW.toISOString(), was: 'Config.dial_enabled', alt: true, neu: false });
});

test('gleicher Wert: nichts schreiben, nichts protokollieren', async () => {
  const w = world();
  const result = await (await w.post({ action: 'max_parallel_calls', value: 1, confirm: true })).json();
  assert.equal(result.changed, false);
  assert.equal(w.writes().length, 0);
  assert.equal(w.logs().length, 0);
});

test('doppelter oder fehlender Config-Schlüssel: nicht schreiben', async () => {
  const dup = world({ config: [['dial_enabled', 'false'], ['dial_enabled', 'true']] });
  assert.equal((await dup.post({ action: 'dial_enabled', value: false, confirm: true })).status, 409);
  const missing = world({ config: [] });
  assert.equal((await missing.post({ action: 'max_parallel_calls', value: 2, confirm: true })).status, 409);
  assert.equal(dup.writes().length + missing.writes().length, 0);
});

test('Leitungen: bis max_parallel_hard_limit, darüber abgelehnt; ohne Grenze gilt 3', async () => {
  const w = world();
  assert.equal((await w.post({ action: 'max_parallel_calls', value: 3, confirm: true })).status, 200);
  assert.equal((await w.post({ action: 'max_parallel_calls', value: 4, confirm: true })).status, 422);
  const noLimit = world({ config: [['max_parallel_calls', '1']] });
  assert.equal((await noLimit.post({ action: 'max_parallel_calls', value: 2, confirm: true })).status, 409);
  const dupLimit = world({ config: [['max_parallel_calls', '1'], ['max_parallel_hard_limit', '3'], ['max_parallel_hard_limit', '9']] });
  assert.equal((await dupLimit.post({ action: 'max_parallel_calls', value: 2, confirm: true })).status, 409);
  assert.equal(noLimit.writes().length + dupLimit.writes().length, 0);
  const high = world({ config: [['max_parallel_calls', '1'], ['max_parallel_hard_limit', '50']] });
  assert.equal((await high.post({ action: 'max_parallel_calls', value: 20, confirm: true })).status, 200);
  assert.equal(w.writes().length, 1);
});

test('Kampagne: nur Aktiv ↔ Pausiert', async () => {
  const w = world();
  const paused = await (await w.post({ action: 'campaign_status', id: CAMPAIGN, value: 'Pausiert', confirm: true })).json();
  assert.equal(paused.old, 'Aktiv');
  assert.deepEqual(w.writes()[0].body.records[0].fields, { Status: 'Pausiert' });
  const draft = world({ campaign: { Status: 'Entwurf' } });
  assert.equal((await draft.post({ action: 'campaign_status', id: CAMPAIGN, value: 'Aktiv', confirm: true })).status, 409);
  assert.equal(draft.writes().length, 0);
  const unknown = world();
  assert.equal((await unknown.post({ action: 'campaign_status', id: 'recUNBEKANNT00001', value: 'Aktiv', confirm: true })).status, 404);
});

test('Scraping: nur bei aktiver Regel einschalten; ausschalten geht immer', async () => {
  const off = world({ rule: { Aktiv: false } });
  assert.equal((await off.post({ action: 'scraping', id: RULE, value: true, confirm: true })).status, 409);
  const on = world({ rule: { 'Scraping aktiv': true, Aktiv: false } });
  assert.equal((await on.post({ action: 'scraping', id: RULE, value: false, confirm: true })).status, 200);
  assert.deepEqual(on.writes()[0].body.records[0].fields, { 'Scraping aktiv': false });
});

test('Schreibfehler: Fehlercode, kein Protokoll; Protokollfehler wird gemeldet', async () => {
  const w = world({ failPatch: 403 });
  const response = await w.post({ action: 'max_parallel_calls', value: 2, confirm: true });
  assert.equal(response.status, 502);
  assert.equal((await response.json()).code, 'auth');
  assert.equal(w.logs().length, 0);
  // Protokoll fehlt: Änderung wird zurückgenommen, Ausschalten bleibt.
  const noLog = world({ failLog: true });
  const on = await noLog.post({ action: 'max_parallel_calls', value: 2, confirm: true });
  assert.equal(on.status, 502);
  assert.equal((await on.json()).code, 'log_failed_reverted');
  assert.deepEqual(noLog.writes().map((c) => c.body.records[0].fields.Wert), ['2', '1']);
  const offNoLog = world({ failLog: true, config: [['dial_enabled', 'true']] });
  const off = await (await offNoLog.post({ action: 'dial_enabled', value: false, confirm: true })).json();
  assert.deepEqual([off.changed, off.logged], [true, false]);
  assert.equal(offNoLog.writes().length, 1);
});

test('Auswahl: Kampagnen und Regeln mit dem Lese-Token, ohne Schreib-Token writable = false', async () => {
  const seen: string[] = [];
  const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const table = new URL(String(input)).pathname.split('/')[3];
    seen.push(`${table} ${new Headers(init?.headers).get('authorization')}`);
    const records = table === TABLES.config
      ? [{ id: 'recCFG0', fields: { Schlüssel: 'dial_enabled', Wert: 'true' } }, { id: 'recCFG1', fields: { Schlüssel: 'max_parallel_calls', Wert: '2' } }]
      : table === TABLES.campaigns
      ? [{ id: CAMPAIGN, fields: { Kampagne: 'TEST Kampagne', Status: 'Pausiert' } }]
      : [{ id: RULE, fields: { Regel: 'TEST Regel', Aktiv: true } }];
    return new Response(JSON.stringify({ records }));
  }) as typeof fetch;
  const response = await handle(
    new Request(`${ORIGIN}/api/control/options`, { headers: { 'Cf-Access-Jwt-Assertion': token } }),
    makeEnv().env,
    { fetchImpl, keyResolver: keys.resolver, sleep: async () => {} },
  );
  const body = await response.json();
  assert.equal(body.writable, false);
  assert.deepEqual([body.dialEnabled, body.lines, body.hardLimit], [true, 2, 3]);
  assert.deepEqual(body.campaigns, [{ id: CAMPAIGN, name: 'TEST Kampagne', status: 'Pausiert' }]);
  assert.deepEqual(body.rules, [{ id: RULE, name: 'TEST Regel', active: true, scraping: false }]);
  assert.ok(seen.every((s) => s.endsWith('Bearer test-token-kein-echter')));
});

test('Grenze 0 gilt für Anzeige und Schreiben gleich', async () => {
  const { hardLimitOf } = await import('../src/control.ts');
  assert.deepEqual([hardLimitOf('0'), hardLimitOf(''), hardLimitOf('x'), hardLimitOf('50')], [0, 3, 3, 20]);
  const w = world({ config: [['max_parallel_calls', '0'], ['max_parallel_hard_limit', '0']] });
  assert.equal((await w.post({ action: 'max_parallel_calls', value: 1, confirm: true })).status, 422);
});

test('Ausschalten wird auch bei gleichem Wert geschrieben', async () => {
  const w = world();
  const result = await (await w.post({ action: 'dial_enabled', value: false, confirm: true })).json();
  assert.equal(result.changed, true);
  assert.deepEqual(w.writes()[0].body.records[0].fields, { Wert: 'false' });
});

test('Zeitüberschreitung beim Schreiben: neu lesen; angekommen = geändert und protokolliert, sonst Fehler', async () => {
  for (const arrived of [true, false]) {
    const calls: string[] = [];
    let campaignStatus = 'Aktiv';
    const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const path = new URL(String(input)).pathname.split('/').slice(3).join('/');
      const method = init?.method ?? 'GET';
      calls.push(`${method} ${path}`);
      if (method === 'GET') return new Response(JSON.stringify({ id: CAMPAIGN, fields: { Status: campaignStatus } }));
      if (method === 'PATCH') {
        if (arrived) campaignStatus = 'Pausiert';
        throw new DOMException('timeout', 'TimeoutError');
      }
      return new Response(JSON.stringify({ records: [{ id: 'recLOG' }] }));
    }) as typeof fetch;
    const { env } = makeEnv({ AIRTABLE_WRITE_TOKEN: 'write-token-kein-echter' });
    const response = await handle(
      new Request(`${ORIGIN}/api/control`, {
        method: 'POST',
        headers: { 'Cf-Access-Jwt-Assertion': token, Origin: ORIGIN, 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'campaign_status', id: CAMPAIGN, value: 'Pausiert', confirm: true }),
      }),
      env,
      { now: () => NOW, fetchImpl, keyResolver: keys.resolver },
    );
    if (arrived) {
      assert.equal(response.status, 200);
      assert.equal((await response.json()).logged, true);
      assert.ok(calls.includes(`POST ${TABLES.errors}`));
    } else {
      assert.equal(response.status, 502);
      assert.ok(!calls.includes(`POST ${TABLES.errors}`));
    }
  }
});

test('Auswahl: nach einem 429 wird Airtable 35 s nicht gefragt', async () => {
  let n = 0;
  const fetchImpl = (async () => { n += 1; return new Response('{}', { status: 429 }); }) as typeof fetch;
  const ask = () => handle(
    new Request(`${ORIGIN}/api/control/options`, { headers: { 'Cf-Access-Jwt-Assertion': token } }),
    makeEnv().env,
    { now: () => NOW, fetchImpl, keyResolver: keys.resolver, sleep: async () => {} },
  );
  assert.equal((await ask()).status, 502);
  assert.equal((await ask()).status, 503);
  assert.equal(n, 1);
});

test('Rücknahme nur, wenn noch der eigene Wert steht; Rohwert wird zurückgeschrieben', async () => {
  const w = world({ failLog: true, config: [['max_parallel_calls', ' 01 '], ['max_parallel_hard_limit', '3']] });
  const response = await w.post({ action: 'max_parallel_calls', value: 2, confirm: true });
  assert.equal((await response.json()).code, 'log_failed_reverted');
  assert.deepEqual(w.writes().map((c) => c.body.records[0].fields.Wert), ['2', ' 01 ']);
});

test('Hormon-Modul (#360): ein- und ausschalten schreibt nur Config.hormones_enabled und protokolliert', async () => {
  const on = world({ config: [['hormones_enabled', 'false']] });
  const r1 = await (await on.post({ action: 'hormones_enabled', value: true, confirm: true })).json();
  assert.deepEqual([r1.changed, r1.old, r1.new, r1.logged], [true, false, true, true]);
  assert.equal(on.writes().length, 1);
  assert.equal(on.logs().length, 1);
  assert.deepEqual(on.writes()[0].body, { records: [{ id: 'recCFG0', fields: { Wert: 'true' } }] });
  assert.equal(JSON.parse(on.logs()[0].body.records[0].fields.Meldung).was, 'Config.hormones_enabled');

  const off = world({ config: [['hormones_enabled', 'true']] });
  const r2 = await (await off.post({ action: 'hormones_enabled', value: false, confirm: true })).json();
  assert.deepEqual([r2.changed, r2.old, r2.new], [true, true, false]);
  assert.equal(off.writes().length, 1);
  assert.equal(off.logs().length, 1);
  assert.deepEqual(off.writes()[0].body, { records: [{ id: 'recCFG0', fields: { Wert: 'false' } }] });
});

test('Hormon-Modul: gleicher Wert, fehlender oder doppelter Schlüssel, falscher Wert', async () => {
  // unklarer Wert wird beim Ausschalten auf genau 'false' gestellt
  const odd = world({ config: [['hormones_enabled', '1']] });
  const r = await (await odd.post({ action: 'hormones_enabled', value: false, confirm: true })).json();
  assert.equal(r.changed, true);
  assert.equal(r.old, '1');
  assert.deepEqual(JSON.parse(odd.logs()[0].body.records[0].fields.Meldung).alt, '1');
  assert.deepEqual(odd.writes()[0].body, { records: [{ id: 'recCFG0', fields: { Wert: 'false' } }] });
  const same = world({ config: [['hormones_enabled', 'true']] });
  assert.equal((await (await same.post({ action: 'hormones_enabled', value: true, confirm: true })).json()).changed, false);
  const missing = world({ config: [['dial_enabled', 'false']] });
  assert.equal((await missing.post({ action: 'hormones_enabled', value: true, confirm: true })).status, 409);
  const dup = world({ config: [['hormones_enabled', 'false'], ['hormones_enabled', 'true']] });
  assert.equal((await dup.post({ action: 'hormones_enabled', value: true, confirm: true })).status, 409);
  assert.equal(same.writes().length + missing.writes().length + dup.writes().length, 0);
  assert.equal(parseControl({ action: 'hormones_enabled', value: 'true', confirm: true }), 'bad_value');
  assert.equal(parseControl({ action: 'hormones_enabled', value: true }), 'confirm_missing');
});

test('Hormon-Modul: Protokollfehler nimmt die Änderung zurück', async () => {
  const w = world({ config: [['hormones_enabled', 'false']], failLog: true });
  const response = await w.post({ action: 'hormones_enabled', value: true, confirm: true });
  assert.equal(response.status, 502);
  assert.deepEqual(w.writes().map((c) => c.body.records[0].fields.Wert), ['true', 'false']);
  // Rücknahme schreibt den alten Text genau zurück, auch mit Leerzeichen (Graphify-Fund zu #363)
  const padded = world({ config: [['hormones_enabled', ' false ']], failLog: true });
  assert.equal((await padded.post({ action: 'hormones_enabled', value: true, confirm: true })).status, 502);
  assert.deepEqual(padded.writes().map((c) => c.body.records[0].fields.Wert), ['true', ' false ']);
});

test('Auswahl: Hormon-Modul nur bekannt, wenn der Schlüssel in Airtable steht', async () => {
  const options = async (config: { Schlüssel: string; Wert: string }[]) => {
    const fetchImpl = (async (input: RequestInfo | URL) => {
      const table = new URL(String(input)).pathname.split('/')[3];
      const records = table === TABLES.config ? config.map((fields, i) => ({ id: `recCFG${i}`, fields })) : [];
      return new Response(JSON.stringify({ records }));
    }) as typeof fetch;
    resetStateForTests();
    const response = await handle(
      new Request(`${ORIGIN}/api/control/options`, { headers: { 'Cf-Access-Jwt-Assertion': token } }),
      makeEnv().env,
      { fetchImpl, keyResolver: keys.resolver, sleep: async () => {} },
    );
    const body = await response.json();
    return [body.hormonesKnown, body.hormones];
  };
  assert.deepEqual(await options([]), [false, false]);
  assert.deepEqual(await options([{ Schlüssel: 'hormones_enabled', Wert: 'false' }]), [true, false]);
  assert.deepEqual(await options([{ Schlüssel: 'hormones_enabled', Wert: 'true' }]), [true, true]);
  // doppelt: nicht eindeutig, wie beim Schreiben; kein Knopf
  assert.equal((await options([
    { Schlüssel: 'hormones_enabled', Wert: 'false' }, { Schlüssel: 'hormones_enabled', Wert: 'true' },
  ]))[0], false);
});
