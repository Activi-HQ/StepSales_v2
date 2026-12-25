// Tests für den Live-Status (#794). Alle Antworten sind nachgestellt und fiktiv.
import assert from 'node:assert/strict';
import { test } from 'node:test';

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

interface World {
  github?: number | 'throw';
  n8n?: number | 'throw';
  airtable?: number | 'throw';
}

function mockFetch(world: World = {}) {
  const calls: string[] = [];
  const fetchImpl = (async (raw: string) => {
    calls.push(raw);
    const url = new URL(raw);
    if (url.host === 'api.github.com') {
      if (world.github === 'throw') throw new Error('offline');
      if (typeof world.github === 'number') return new Response('nein', { status: world.github });
      if (url.pathname.endsWith('/commits/main')) return Response.json({ sha: 'abcdef1234567890abcdef1234567890abcdef12' });
      return Response.json([
        { number: 1, labels: [{ name: 'Backlog 1' }, { name: 'prio:p0' }] },
        { number: 2, labels: [{ name: 'Backlog 1' }] },
        { number: 3, labels: [{ name: 'Backlog 2' }] },
        { number: 4, labels: [{ name: 'Backlog 1' }], pull_request: {} },
        { number: 5, labels: [] },
      ]);
    }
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
  assert.match(text, /main: `abcdef12`/);
  assert.match(text, /## n8n\nAktiv \(2\):\n- Dispatcher — 1de0ab9f\n- Inbound — 3f8b489a\n\nInaktiv \(1\):\n- Zahlung — 16cfde6f/);
  for (const key of STATUS_CONFIG_KEYS) assert.ok(text.includes(`- ${key}:`), key);
  assert.match(text, /- dial_enabled: false/);
  assert.match(text, /- leads_nur_testdaten: \(fehlt\)/);
  assert.match(text, /## Offene Issues\n- Backlog 1: 2\n- Backlog 2: 1\n- ohne Backlog: 1/);
  assert.ok(text.split('\n').length <= 60, 'etwa 40 Zeilen');
  for (const secret of ['airtable-test-token', 'n8n-test-key', 'geheim@example.com', 'absender_adresse', 'max_parallel_calls', 'abcdef1234567890abcdef']) {
    assert.ok(!text.includes(secret), secret);
  }
});

test('Ausfall eines Systems ergibt „nicht gelesen“, nie einen alten Wert', async () => {
  const { fetchImpl } = mockFetch();
  const first = await buildStatus(ENV, fetchImpl, NOW);
  assert.match(first, /- Dispatcher — 1de0ab9f/);

  const broken = mockFetch({ github: 500, n8n: 'throw', airtable: 403 });
  const text = await buildStatus(ENV, broken.fetchImpl, new Date(NOW.getTime() + 60_000));
  assert.match(text, /main: nicht gelesen/);
  assert.match(text, /## n8n\nnicht gelesen \(unreachable\)/);
  assert.match(text, /## Config\nnicht gelesen \(auth\)/);
  assert.match(text, /## Offene Issues\nnicht gelesen \(error\)/);
  assert.ok(!text.includes('# Dispatcher'));
  assert.ok(!text.includes('1de0ab9f'));
  assert.ok(!text.includes('Backlog 1:'));
});

test('nur eine Quelle fällt aus: die übrigen bleiben lesbar', async () => {
  const { fetchImpl } = mockFetch({ airtable: 429 });
  const text = await buildStatus(ENV, fetchImpl, NOW);
  assert.match(text, /## n8n\nAktiv \(2\):/);
  assert.match(text, /## Config\nnicht gelesen \(rate_limit\)/);
  assert.match(text, /## Offene Issues\n- Backlog 1: 2/);
});

test('nicht eingerichtete Quellen stehen als nicht gelesen im Text', async () => {
  const { fetchImpl } = mockFetch();
  const text = await buildStatus({ AIRTABLE_API_URL: 'https://airtable.test' }, fetchImpl, NOW);
  assert.match(text, /## n8n\nnicht gelesen \(not_configured\)/);
  assert.match(text, /## Config\nnicht gelesen \(not_configured\)/);
});
