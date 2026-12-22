// Tests für den Wächter (#696). Alle Antworten sind nachgestellt und fiktiv.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';

import { TABLES } from '../src/airtable.ts';
import { resetLiveForTests } from '../src/live.ts';
import { runWatch, type WatchEnv } from '../src/watch.ts';

const START = Date.parse('2026-12-04T10:00:00.000Z');
const TOKEN = ['nur', 'fuer', 'tests'].join('-');

/** Nachgestellte Umgebung: n8n, Airtable und Telegram, je Test verstellbar. */
function setup() {
  const world = {
    n8n: 200, airtable: 200, telegram: 200, alertActive: true, alertAgeMin: 3,
    failed: [] as { id: string; workflowId: string; status: string; mode: string; startedAt: string }[],
    messages: [] as string[], logged: [] as Record<string, unknown>[], airtableCalls: 0, puts: 0,
  };
  let now = START;
  let stored: string | null = null;
  const env: WatchEnv = {
    N8N_API_URL: 'https://n8n.test', N8N_API_KEY: 'x', N8N_NAME_PREFIX: 'StepSales',
    AIRTABLE_API_URL: 'https://airtable.test', AIRTABLE_BASE_ID: 'appTEST', AIRTABLE_WRITE_TOKEN: 'x',
    TELEGRAM_BOT_TOKEN: TOKEN, TELEGRAM_CHAT_ID: '-1',
    WATCH_STATE: { get: async () => stored, put: async (_key, value) => { stored = value; world.puts += 1; } },
  };
  const fetchImpl = (async (raw: string, init: RequestInit = {}) => {
    const url = new URL(raw);
    if (url.host === 'api.telegram.org') {
      if (world.telegram === 200) world.messages.push(JSON.parse(String(init.body)).text);
      return new Response('{}', { status: world.telegram });
    }
    if (url.host === 'airtable.test') {
      world.airtableCalls += 1;
      if (world.airtable !== 200) return new Response('nein', { status: world.airtable });
      if (url.pathname.endsWith(TABLES.errors)) world.logged.push(JSON.parse(String(init.body)).records[0].fields);
      return Response.json({ records: [] });
    }
    if (world.n8n !== 200) return new Response('nein', { status: world.n8n });
    if (url.pathname.endsWith('/workflows')) {
      return Response.json({ data: [{ id: 'wA', name: 'StepSales – Alert', active: world.alertActive }, { id: 'wI', name: 'StepSales – Inbound', active: true }] });
    }
    if (url.searchParams.get('workflowId') === 'wA') return Response.json({ data: [{ startedAt: new Date(now - world.alertAgeMin * 60_000).toISOString() }] });
    return Response.json({ data: world.failed.filter((e) => e.status === url.searchParams.get('status')) });
  }) as unknown as typeof fetch;
  const run = async () => { await runWatch(env, fetchImpl, new Date(now)); now += 5 * 60_000; };
  return { world, env, run };
}

beforeEach(() => resetLiveForTests());

test('alles in Ordnung: keine Nachricht, keine Anfrage an Airtable, Speicher nur beim ersten Lauf', async () => {
  const { world, run } = setup();
  for (let i = 0; i < 3; i += 1) await run();
  assert.deepEqual([world.messages, world.airtableCalls, world.puts], [[], 0, 1]);
});

test('n8n fällt aus: Meldung im zweiten Lauf, nur einmal, danach Entwarnung', async () => {
  const { world, run } = setup();
  world.n8n = 502;
  await run();
  assert.equal(world.messages.length, 0);
  await run();
  await run();
  assert.equal(world.messages.length, 1);
  assert.match(world.messages[0], /🔴 n8n: antwortet mit Fehler \(502\) \(seit 04\.12\., 11:00\)/);
  world.n8n = 200;
  await run();
  await run();
  assert.equal(world.messages.length, 2);
  assert.match(world.messages[1], /✅ n8n: wieder in Ordnung/);
});

test('kurzer Aussetzer in nur einem Lauf bleibt still', async () => {
  const { world, run } = setup();
  world.n8n = 502;
  await run();
  world.n8n = 200;
  await run();
  await run();
  assert.deepEqual(world.messages, []);
});

test('Alarm-Workflow ohne Erfolg: nennt, ob Airtable antwortet', async () => {
  const { world, run } = setup();
  world.alertAgeMin = 40;
  world.airtable = 503;
  await run();
  await run();
  assert.match(world.messages[0], /Alarm-Workflow: letzter Erfolg .*Airtable antwortet nicht/);
});

test('Alarm-Workflow ausgeschaltet; fällt danach n8n aus, kommt keine falsche Entwarnung', async () => {
  const { world, run } = setup();
  world.alertActive = false;
  await run();
  await run();
  assert.match(world.messages[0], /Alarm-Workflow: ist in n8n nicht aktiv/);
  world.n8n = 502;
  await run();
  await run();
  assert.equal(world.messages.length, 2);
  assert.ok(!world.messages[1].includes('Alarm-Workflow'));
});

test('Absturz: ein Eintrag je Workflow und Tag, Läufe von Hand zählen nicht, Airtable-Fehler wird nachgeholt', async () => {
  const { world, run } = setup();
  const crash = (id: string, workflowId: string, mode: string, startedAt: string) => ({ id, workflowId, status: 'error', mode, startedAt });
  world.failed = [crash('9', 'wA', 'manual', '2026-12-04T09:50:00.000Z'), crash('7', 'wI', 'webhook', '2026-12-04T09:00:00.000Z')];
  world.airtable = 429;
  await run();
  assert.equal(world.logged.length, 0);
  world.airtable = 200;
  await run();
  world.failed.unshift(crash('11', 'wI', 'webhook', '2026-12-04T10:06:00.000Z'));
  await run();
  assert.equal(world.logged.length, 1);
  assert.equal(world.logged[0].Kurztext, 'Workflow abgestürzt · StepSales – Inbound · 04.12.2026');
  assert.equal(world.logged[0]['Ausführungs-ID'], '7');
  assert.deepEqual(world.messages, []);
});

test('Telegram scheitert oder fehlt: nächster Lauf versucht es erneut, das Token steht nie im Log', async (t) => {
  const { world, env, run } = setup();
  const errors = t.mock.method(console, 'error', () => {});
  world.n8n = 502;
  world.telegram = 500;
  await run();
  await run();
  env.TELEGRAM_CHAT_ID = undefined;
  await run();
  assert.equal(world.messages.length, 0);
  world.telegram = 200;
  env.TELEGRAM_CHAT_ID = '-1';
  await run();
  assert.equal(world.messages.length, 1);
  assert.ok(errors.mock.calls.length > 0 && !JSON.stringify(errors.mock.calls.map((c) => c.arguments)).includes(TOKEN));
});

test('zweite Störung, während Telegram ausfällt: Beginn bleibt, beide werden danach gemeldet', async () => {
  const { world, run } = setup();
  world.alertActive = false;
  await run(); // 11:00 Alarm-Workflow entdeckt
  world.telegram = 500;
  world.n8n = 502;
  await run(); // 11:05 n8n entdeckt
  await run(); // 11:10 Meldung scheitert
  world.telegram = 200;
  await run();
  assert.match(world.messages.join(), /n8n: .*seit 04\.12\., 11:05/);
  world.n8n = 200;
  await run();
  assert.match(world.messages.join(), /Alarm-Workflow: .*seit 04\.12\., 11:00/);
});

test('neue Störung im selben Lauf wie eine gescheiterte Meldung geht nicht verloren', async () => {
  const { world, env, run } = setup();
  world.n8n = 502;
  await run(); // 11:00 n8n entdeckt
  world.telegram = 500;
  env.STRIPE_API_KEY = 'rk_test_x'; // die Nachstellung antwortet Stripe wie n8n: 502
  await run(); // 11:05 Meldung zu n8n scheitert, Stripe neu entdeckt
  world.telegram = 200;
  await run(); // 11:10
  assert.match(world.messages[0], /n8n: .*seit 04\.12\., 11:00/);
  assert.match(world.messages[0], /Stripe: .*seit 04\.12\., 11:05/);
});
