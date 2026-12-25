// Tests für die Status-Adresse in Voice Control (#794): Zugang und Antwort.
import assert from 'node:assert/strict';
import { before, beforeEach, test } from 'node:test';

import { handle, resetStateForTests } from '../src/index.ts';
import { makeEnv, makeKeys, mockAirtable, type Keys } from './helpers.ts';

const NOW = new Date('2026-12-25T06:00:00.000Z');
let keys: Keys;

before(async () => {
  keys = await makeKeys();
});
beforeEach(() => resetStateForTests());

function setup() {
  const airtable = mockAirtable(NOW);
  const { env, assetRequests } = makeEnv({
    N8N_API_URL: 'https://n8n.test',
    N8N_API_KEY: 'n8n-test-key',
    N8N_NAME_PREFIX: 'StepSales',
  });
  const calls: string[] = [];
  const fetchImpl = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input));
    calls.push(url.host + url.pathname);
    if (url.host === 'api.github.com') {
      if (url.pathname.endsWith('/commits/main')) return Response.json({ sha: 'fedcba9876543210fedcba9876543210fedcba98' });
      return Response.json([
        { number: 1, labels: [{ name: 'Backlog 1' }] },
        { number: 2, labels: [{ name: 'Backlog 1' }] },
        { number: 3, labels: [{ name: 'Backlog 7' }] },
      ]);
    }
    if (url.host === 'n8n.test') {
      return Response.json({ data: [
        { id: 'w1', name: 'StepSales – Dispatcher', active: true, versionId: '1de0ab9f-aaaa' },
        { id: 'w2', name: 'StepSales – Inbound', active: false, versionId: '3f8b489a-bbbb' },
      ] });
    }
    return airtable.fetchImpl(input, init);
  }) as unknown as typeof fetch;
  const request = (path: string, token?: string, init: RequestInit = {}) =>
    handle(
      new Request(`https://dashboard.example.com${path}`, { ...init, headers: token ? { 'Cf-Access-Jwt-Assertion': token } : {} }),
      env,
      { now: () => NOW, fetchImpl, keyResolver: keys.resolver },
    );
  return { request, calls, assetRequests, airtable };
}

test('Service-Token erreicht nur /api/status, nicht die übrigen Adressen', async () => {
  const t = setup();
  const service = await keys.sign({ type: 'app', common_name: 'abc123.access', sub: '' });

  const ok = await t.request('/api/status', service);
  assert.equal(ok.status, 200);
  assert.equal(ok.headers.get('content-type'), 'text/markdown; charset=utf-8');
  assert.equal(ok.headers.get('cache-control'), 'no-store');
  const text = await ok.text();
  assert.match(text, /^# Live-Status\n/);
  assert.match(text, /main: `fedcba98`/);
  assert.match(text, /- Dispatcher — 1de0ab9f/);
  assert.match(text, /- Inbound — 3f8b489a/);
  assert.match(text, /## Offene Issues\n- Backlog 1: 2\n- Backlog 7: 1/);
  assert.ok(!text.includes('n8n-test-key') && !text.includes('test-token-kein-echter'));

  const callsAfterStatus = t.calls.length;
  for (const path of ['/', '/api/summary', '/api/live', '/api/me', '/api/control/options']) {
    const denied = await t.request(path, service);
    assert.equal(denied.status, 403, path);
  }
  assert.equal(t.assetRequests.length, 0);
  assert.equal(t.calls.length, callsAfterStatus, 'gesperrte Adressen fragen nichts ab');
});

test('ohne Zugang ist /api/status gesperrt; nur GET und HEAD sind erlaubt', async () => {
  const t = setup();
  assert.equal((await t.request('/api/status')).status, 403);
  assert.equal(t.calls.length, 0);
  const service = await keys.sign({ type: 'app', common_name: 'abc123.access', sub: '' });
  assert.equal((await t.request('/api/status', service, { method: 'POST' })).status, 405);
  assert.equal((await t.request('/api/status', service, { method: 'HEAD' })).status, 200);
});

test('ausgefallene Konfiguration: /api/status bleibt gesperrt', async () => {
  const airtable = mockAirtable(NOW);
  const { env } = makeEnv({ POLICY_AUD: '' });
  const service = await keys.sign({ type: 'app', common_name: 'abc123.access', sub: '' });
  const response = await handle(
    new Request('https://dashboard.example.com/api/status', { headers: { 'Cf-Access-Jwt-Assertion': service } }),
    env,
    { now: () => NOW, fetchImpl: airtable.fetchImpl, keyResolver: keys.resolver },
  );
  assert.equal(response.status, 503);
  assert.equal(airtable.calls.length, 0);
});
