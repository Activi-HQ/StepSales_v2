// Tests für Stufe 2 (#67). Alle Antworten sind nachgestellt und fiktiv.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';

import { loadLive, resetLiveForTests } from '../src/live.ts';

const NOW = new Date('2026-12-04T10:00:00.000Z');
beforeEach(() => resetLiveForTests());

function mock(routes: Record<string, unknown | number | 'throw'>) {
  const seen: { url: string; headers: Headers }[] = [];
  const fetchImpl = (async (url: string, init: RequestInit = {}) => {
    seen.push({ url, headers: new Headers(init.headers) });
    const key = Object.keys(routes).find((k) => url.includes(k));
    const r = key ? routes[key] : 404;
    if (r === 'throw') throw new Error('offline');
    if (typeof r === 'number') return new Response('nein', { status: r });
    return new Response(JSON.stringify(r), { status: 200 });
  }) as unknown as typeof fetch;
  return { fetchImpl, seen };
}

// Erfundener Wert, zur Laufzeit gebaut: kein Schlüssel im Quelltext.
const FAKE_SECRET = ['nur', 'fuer', 'tests'].join('-').repeat(3);
const ENV = { LIVEKIT_URL: 'wss://lk.test', LIVEKIT_API_KEY: 'APITEST', LIVEKIT_API_SECRET: FAKE_SECRET, N8N_NAME_PREFIX: 'TEST', N8N_API_URL: 'https://n8n.test/', N8N_API_KEY: 'n8n-test', APIFY_TOKEN: 'apify-test', STRIPE_API_KEY: 'rk_test_x' };
const ROUTES = {
  'ListRooms': { rooms: [{ name: 'TEST-call-1', numParticipants: 2, creationTime: '1796378400' }] },
  '/api/v1/workflows': { data: [
    { id: 'w1', name: 'TEST Dispatcher', active: true },
    { id: 'w2', name: 'TEST Alt', active: false },
    { id: 'w3', name: 'TEST Archiv', active: false, isArchived: true },
    { id: 'w4', name: 'Fremd – Projekt', active: true },
  ] },
  '/api/v1/executions': { data: [
    { workflowId: 'w1', status: 'success', startedAt: '2026-12-04T09:50:00.000Z' },
    { workflowId: 'w1', status: 'error', startedAt: '2026-12-04T08:00:00.000Z' },
    { workflowId: 'w1', status: 'error', startedAt: '2026-12-02T08:00:00.000Z' },
  ] },
  'api.apify.com': { data: { current: { monthlyUsageUsd: 4.2 }, limits: { maxMonthlyUsageUsd: 29 }, monthlyUsageCycle: { endAt: '2026-12-20T00:00:00.000Z' } } },
  'status=open': { data: [
    { amount_remaining: 99000, currency: 'eur', due_date: Date.parse('2026-12-01T00:00:00Z') / 1000 },
    { amount_remaining: 49000, currency: 'eur', due_date: Date.parse('2026-12-10T00:00:00Z') / 1000 },
  ] },
  'status=paid': { data: [{ amount_paid: 179000, currency: 'eur' }] },
};

test('alle Quellen OK: Zahlen werden richtig verdichtet', async () => {
  const { fetchImpl, seen } = mock(ROUTES);
  const live = await loadLive(ENV, fetchImpl, NOW, 60_000);
  assert.equal(live.livekit.code, 'ok');
  assert.deepEqual([live.livekit.data!.activeRooms, live.livekit.data!.participants], [1, 2]);
  const lk = seen.find((s) => s.url.includes('ListRooms'))!;
  assert.ok(lk.url.startsWith('https://lk.test/twirp/'));
  assert.match(lk.headers.get('Authorization') ?? '', /^Bearer ey/);
  assert.ok(!JSON.stringify(live).includes(FAKE_SECRET));
  assert.equal(live.n8n.code, 'ok');
  assert.deepEqual([live.n8n.data!.active, live.n8n.data!.inactive, live.n8n.data!.errors24h], [1, 1, 1]);
  assert.equal(live.n8n.data!.workflows[0].lastStatus, 'success');
  assert.equal(live.apify.data!.usedUsd, 4.2);
  assert.equal(live.apify.data!.limitUsd, 29);
  assert.deepEqual(live.stripe.data!.open, { count: 2, amount: 1480 });
  assert.deepEqual(live.stripe.data!.overdue, { count: 1, amount: 990 });
  assert.deepEqual(live.stripe.data!.paidThisMonth, { count: 1, amount: 1790 });
  assert.equal(live.stripe.data!.testMode, true);
  assert.equal(seen.find((s) => s.url.includes('n8n.test'))!.headers.get('X-N8N-API-KEY'), 'n8n-test');
  assert.ok(!JSON.stringify(live).includes('apify-test') && !JSON.stringify(live).includes('rk_test_x'), 'keine Schlüssel in der Antwort');
});

test('fehlende Schlüssel: nicht eingerichtet, kein Aufruf', async () => {
  const { fetchImpl, seen } = mock(ROUTES);
  const live = await loadLive({}, fetchImpl, NOW, 60_000);
  assert.deepEqual([live.livekit.code, live.n8n.code, live.apify.code, live.stripe.code], ['not_configured', 'not_configured', 'not_configured', 'not_configured']);
  assert.equal(seen.length, 0);
});

test('Ausfall einer Quelle wird als Ausfall gezeigt, die anderen bleiben OK', async () => {
  const { fetchImpl } = mock({ ...ROUTES, 'api.apify.com': 'throw', 'status=open': 401 });
  const live = await loadLive(ENV, fetchImpl, NOW, 60_000);
  assert.equal(live.n8n.code, 'ok');
  assert.equal(live.apify.code, 'unreachable');
  assert.equal(live.apify.data, null);
  assert.equal(live.stripe.code, 'auth');
  assert.equal(live.stripe.status, 401);
});

test('Zwischenspeicher: innerhalb der TTL kein neuer Abruf', async () => {
  const { fetchImpl, seen } = mock(ROUTES);
  await loadLive(ENV, fetchImpl, NOW, 60_000);
  const n = seen.length;
  await loadLive(ENV, fetchImpl, new Date(NOW.getTime() + 30_000), 60_000);
  assert.equal(seen.length, n);
  await loadLive(ENV, fetchImpl, new Date(NOW.getTime() + 61_000), 60_000);
  assert.ok(seen.length > n);
});
