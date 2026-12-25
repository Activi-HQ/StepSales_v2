// Tests für den Live-Status (#794). Alle Antworten sind nachgestellt und fiktiv.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';

import { resetPacingForTests } from '../src/airtable.ts';
import { buildStatus, STATUS_CONFIG_KEYS } from '../src/status.ts';

const NOW = new Date('2026-12-25T06:00:00.000Z');
const ENV = {
  AIRTABLE_TOKEN: 'airtable-test-token',
  AIRTABLE_BASE_ID: 'appTEST',
  AIRTABLE_API_URL: 'https://airtable.test',
  N8N_API_URL: 'https://n8n.test',
  N8N_API_KEY: 'n8n-test-key',
  N8N_NAME_PREFIX: 'StepSales',
};

beforeEach(() => resetPacingForTests(() => Date.now()));

interface World {
  n8n?: number | 'throw';
  airtable?: number | 'throw';
}

function mockFetch(world: World = {}) {
  const calls: string[] = [];
  const fetchImpl = (async (raw: string) => {
    calls.push(raw);
    const url = new URL(raw);
    if (url.host === 'n8n.test') {
      if (world.n8n === 'throw') throw new Error('offline');
      if (typeof world.n8n === 'number') return new Response('nein', { status: world.n8n });
      return Response.json({ data: [
        { id: 'w1', name: 'StepSales – Zahlung', active: false, versionId: '16cfde6f-54a2-4b19-a54c-4119580a23f5' },
        { id: 'w2', name: 'StepSales – Inbound', active: true, versionId: '3f8b489a-2240-4db8-83a4-6c84fe626c4e' },
        { id: 'w3', name: 'StepSales – Dispatcher', active: true, versionId: '1de0ab9f-c4ad-43f4-8cb2-b6f424fa8fcc' },
        { id: 'w4', name: 'StepSales – Archiv', active: false, isArchived: true, versionId: 'alt' },
        { id: 'w5', name: 'Fremd – Projekt', active: true, versionId: 'fremd' },
      ] });
    }
    if (url.host === 'airtable.test') {
      if (world.airtable === 'throw') throw new Error('offline');
      if (typeof world.airtable === 'number') return new Response('nein', { status: world.airtable });
      return Response.json({ records: [
        ['dial_enabled', 'false'], ['payment_enabled', 'false'], ['test_mode', 'true'],
        ['scraping_enabled', 'false'], ['scraping_schreiben', 'false'], ['hormones_enabled', 'true'],
        ['absender_adresse', 'geheim@example.com'], ['max_parallel_calls', '1'],
      ].map(([key, value], i) => ({ id: `recCFG${i}`, fields: { Schlüssel: key, Wert: value } })) });
    }
    return new Response('nicht gefunden', { status: 404 });
  }) as unknown as typeof fetch;
  return { fetchImpl, calls };
}

test('Live-Status enthält die festen Werte, ohne verbotene Daten', async () => {
  const { fetchImpl } = mockFetch();
  const text = await buildStatus(ENV, fetchImpl, NOW);
  assert.match(text, /^# Live-Status\n/);
  assert.match(text, /Stand: 2026-12-25T06:00:00\.000Z/);
  assert.match(text, /## n8n\nAktiv \(2\):\n- Dispatcher — 1de0ab9f\n- Inbound — 3f8b489a\n\nInaktiv \(1\):\n- Zahlung — 16cfde6f/);
  for (const key of STATUS_CONFIG_KEYS) assert.ok(text.includes(`- ${key}:`), key);
  assert.match(text, /- dial_enabled: false/);
  assert.match(text, /- leads_nur_testdaten: \(fehlt\)/);
  assert.ok(text.split('\n').length <= 60, 'höchstens 60 Zeilen');
  for (const secret of ['airtable-test-token', 'n8n-test-key', 'geheim@example.com', 'absender_adresse', 'max_parallel_calls']) {
    assert.ok(!text.includes(secret), secret);
  }
});

test('Ausfall eines Systems ergibt „nicht gelesen“, nie einen alten Wert', async () => {
  const { fetchImpl } = mockFetch();
  const first = await buildStatus(ENV, fetchImpl, NOW);
  assert.match(first, /- Dispatcher — 1de0ab9f/);

  const broken = mockFetch({ n8n: 'throw', airtable: 403 });
  const text = await buildStatus(ENV, broken.fetchImpl, new Date(NOW.getTime() + 60_000));
  assert.match(text, /## n8n\nnicht gelesen \(unreachable\)/);
  assert.match(text, /## Config\nnicht gelesen \(auth\)/);
  assert.ok(!text.includes('- Dispatcher'));
  assert.ok(!text.includes('1de0ab9f'));
});

test('nur eine Quelle fällt aus: die übrigen bleiben lesbar', async () => {
  const { fetchImpl } = mockFetch({ airtable: 429 });
  const text = await buildStatus(ENV, fetchImpl, NOW);
  assert.match(text, /## n8n\nAktiv \(2\):/);
  assert.match(text, /## Config\nnicht gelesen \(rate_limit\)/);
});

test('nicht eingerichtete Quellen stehen als nicht gelesen im Text', async () => {
  const { fetchImpl } = mockFetch();
  const text = await buildStatus({ AIRTABLE_API_URL: 'https://airtable.test' }, fetchImpl, NOW);
  assert.match(text, /## n8n\nnicht gelesen \(not_configured\)/);
  assert.match(text, /## Config\nnicht gelesen \(not_configured\)/);
});

test('Airtable: der Live-Status hält den gemeinsamen Mindestabstand ein', async () => {
  resetPacingForTests();
  const { fetchImpl } = mockFetch();
  const waits: number[] = [];
  const sleep = async (ms: number) => { waits.push(ms); };
  await buildStatus(ENV, fetchImpl, NOW, sleep);
  await buildStatus(ENV, fetchImpl, NOW, sleep);
  assert.deepEqual(waits, [350]);
});

test('n8n: weitere Seiten werden gelesen; endet die Liste nicht, steht dort nicht gelesen', async () => {
  const page = (cursor: string | null, endless = false) => {
    const second = cursor !== null;
    return { data: [{ id: second ? 'w2' : 'w1', name: second ? 'StepSales – Zweite' : 'StepSales – Erste', active: true, versionId: 'aaaabbbb-1' }], nextCursor: endless || !second ? 'c/2' : null };
  };
  const only = { N8N_API_URL: ENV.N8N_API_URL, N8N_API_KEY: ENV.N8N_API_KEY, N8N_NAME_PREFIX: ENV.N8N_NAME_PREFIX };
  const serve = (endless: boolean) => (async (raw: string) => Response.json(page(new URL(raw).searchParams.get('cursor'), endless))) as unknown as typeof fetch;
  assert.match(await buildStatus(only, serve(false), NOW), /Aktiv \(2\):\n- Erste — aaaabbbb\n- Zweite — aaaabbbb/);
  assert.match(await buildStatus(only, serve(true), NOW), /## n8n\nnicht gelesen \(error\)/);
});
