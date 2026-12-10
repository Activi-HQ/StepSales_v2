// Seiten Kampagnen, Leads, Scraping, Fehler und Alerts über den Worker (#222). Alle Daten sind fiktiv.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { before, beforeEach, test } from 'node:test';

import { TABLES } from '../src/airtable.ts';
import { handle, resetStateForTests } from '../src/index.ts';
import { CONTENT_MARKERS, makeEnv, makeKeys, mockAirtable, SECRET_MARKERS, type Keys } from './helpers.ts';

const START = new Date('2026-12-01T09:00:00.000Z');
const PAGE_PATHS = ['/api/campaigns', '/api/leads', '/api/scraping', '/api/alerts'];
const LEAD_PATH = '/api/lead?id=recTESTLEAD000001';
// Config, Pakete, Leads (2 Seiten), Anrufe, Angebote, Zahlungen, Fehler-Log, Kampagnen: der Grundstand der Übersicht.
const BASE = [TABLES.config, TABLES.packages, TABLES.leads, TABLES.leads, TABLES.calls, TABLES.offers, TABLES.payments, TABLES.errors, TABLES.campaigns];

let keys: Keys;
let token: string;
before(async () => {
  keys = await makeKeys();
  token = await keys.sign();
});
beforeEach(() => resetStateForTests());

function setup(envOver: Record<string, unknown> = {}) {
  const airtable = mockAirtable(START);
  const { env } = makeEnv(envOver);
  const sleeps: number[] = [];
  let now = START;
  const deps = { now: () => now, fetchImpl: airtable.fetchImpl, sleep: async (ms: number) => { sleeps.push(ms); }, keyResolver: keys.resolver };
  const get = (path: string, init: RequestInit = {}, withToken = true) =>
    handle(new Request(`https://dashboard.example.com${path}`, { ...init, headers: withToken ? { 'Cf-Access-Jwt-Assertion': token } : {} }), env, deps);
  const body = async (path: string) => (await (await get(path)).json()) as any;
  return { airtable, sleeps, get, body, tables: () => airtable.calls.map((c) => c.table), advance: (seconds: number) => { now = new Date(now.getTime() + seconds * 1000); } };
}

test('ohne Anmeldung gibt es keine Seite, und Airtable wird nicht gefragt', async () => {
  const t = setup();
  for (const path of [...PAGE_PATHS, LEAD_PATH]) {
    const response = await t.get(path, {}, false);
    assert.equal(response.status, 403, path);
    assert.equal(response.headers.get('cache-control'), 'no-store');
  }
  assert.equal(t.airtable.calls.length, 0);
});

test('nur lesend: andere Methoden werden auf jeder Seite abgelehnt', async () => {
  const t = setup();
  for (const path of [...PAGE_PATHS, LEAD_PATH]) {
    for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) assert.equal((await t.get(path, { method })).status, 405, `${method} ${path}`);
  }
  assert.equal(t.airtable.calls.length, 0);
});

test('Kampagnen: Grundstand, dann alle Anrufe und Aktionen, nacheinander und mit Abstand', async () => {
  const t = setup();
  const response = await t.get('/api/campaigns');
  assert.equal(response.status, 200);
  assert.match(response.headers.get('content-security-policy') ?? '', /default-src 'none'/);
  const body = (await response.json()) as any;

  assert.deepEqual(t.tables(), [...BASE, TABLES.calls, TABLES.actions]);
  assert.ok(t.airtable.calls.every((c) => c.method === 'POST' && c.authorization === 'Bearer test-token-kein-echter'));
  // Vor jeder Anfrage außer der allerersten liegt die Pause, auch zwischen Grundstand und Zusatztabellen.
  assert.deepEqual(t.sleeps, Array(t.airtable.calls.length - 1).fill(350));
  // Alle Anrufe, nicht nur die letzten Tage: kein Filter, neueste zuerst.
  const allCalls = t.airtable.calls[BASE.length].body;
  assert.equal(allCalls.filterByFormula, undefined);
  assert.deepEqual(allCalls.sort, [{ field: 'Start', direction: 'desc' }]);

  assert.equal(body.page, 'campaigns');
  assert.equal(body.viewer, 'denis@example.com');
  assert.deepEqual(body.source, { ok: true, stale: false, code: '', status: 0 });
  assert.deepEqual(body.campaigns.map((c: any) => [c.key, c.status, c.phase]), [['TEST_K1', 'Aktiv', 'running'], ['TEST_K2', 'Entwurf', 'draft']]);
  const k1 = body.campaigns[0];
  assert.deepEqual([k1.leads, k1.calls.total, k1.calls.answered, k1.offers.total, k1.payments.total, k1.dailyLimit], [1, 1, 1, 1, 1, 20]);
  assert.deepEqual(k1.actions.map((a: any) => [a.name, a.validToday]), [['TEST Aktion', true]]);
  assert.deepEqual([body.unassigned.leads, body.unassigned.calls.total], [2, 1]);
  assert.equal(body.airtable.tables.campaigns, TABLES.campaigns);
});

test('Zwischenspeicher: Seiten und Historie fragen innerhalb von 60 Sekunden nicht erneut', async () => {
  const t = setup();
  await t.get('/api/campaigns');
  const first = t.airtable.calls.length;
  t.advance(30);
  await t.get('/api/campaigns?scope=test');
  await t.get('/api/leads?q=test');
  await t.get(LEAD_PATH); // die Historie nimmt die Anrufe der Seite „Kampagnen“
  await t.get('/api/summary');
  assert.equal(t.airtable.calls.length, first);
  t.advance(31);
  await t.get('/api/campaigns');
  assert.equal(t.airtable.calls.length, first * 2);
});

test('die Übersicht liest die Tabellen der Seiten nicht mit', async () => {
  const t = setup();
  await t.get('/api/summary');
  assert.deepEqual(t.tables(), BASE);
  const campaigns = t.airtable.calls[BASE.length - 1].body;
  assert.equal(campaigns.filterByFormula, undefined); // alle Kampagnen, auch Entwurf: die Seite „Kampagnen“ zeigt sie
});

test('Leads: Suche, Status und Kampagne aus dem Grundstand, ohne weitere Anfrage und ohne Formel aus der Eingabe', async () => {
  const t = setup();
  const all = await t.body('/api/leads');
  assert.deepEqual(t.tables(), BASE);
  assert.deepEqual([all.page, all.total, all.matches], ['leads', 3, 3]);
  assert.deepEqual(all.campaigns, [{ id: 'recTESTKAMPAGNE1', name: 'TEST Kampagne Eins' }, { id: 'recTESTKAMPAGNE2', name: 'TEST Kampagne Zwei' }]);

  const hit = await t.body("/api/leads?q=gesperrt%27)%2C%7BTelefon%7D");
  assert.equal(hit.matches, 0);
  assert.deepEqual((await t.body('/api/leads?q=GESPERRT')).items.map((l: any) => l.firma), ['TEST Gesperrt KG']);
  assert.deepEqual((await t.body('/api/leads?status=reached')).items.map((l: any) => l.firma), ['TEST Beispiel AG']);
  assert.deepEqual((await t.body('/api/leads?campaign=recTESTKAMPAGNE1')).items.map((l: any) => l.firma), ['TEST Musterbau GmbH']);
  assert.equal((await t.body('/api/leads?campaign=none')).matches, 2);
  assert.equal((await t.body('/api/leads?scope=real')).total, 0);
  assert.deepEqual(t.tables(), BASE); // alles aus dem Zwischenspeicher
  assert.ok(t.airtable.calls.every((c) => !JSON.stringify(c.body).includes('gesperrt')));
});

test('Historie eines Leads: Eckdaten der Anrufe, Angebote und Zahlungen', async () => {
  const t = setup();
  const response = await t.get(LEAD_PATH);
  assert.equal(response.status, 200);
  const body = (await response.json()) as any;
  assert.deepEqual(t.tables(), [...BASE, TABLES.calls, TABLES.actions]);
  assert.equal(body.page, 'lead');
  assert.equal(body.lead.firma, 'TEST Musterbau GmbH');
  assert.equal(body.campaignName, 'TEST Kampagne Eins');
  assert.deepEqual(body.calls.map((c: any) => [c.outcome, c.type, c.durationSec, c.agent]), [['offer_promised', 'erstgespraech', 184, 'stepsales-gemini']]);
  assert.deepEqual(body.offers.map((o: any) => [o.status, o.finalPrice]), [['sent', 790]]);
  assert.deepEqual(body.payments.map((p: any) => [p.status, p.expected]), [['pending', 790]]);
});

test('Historie eines Leads: ungültige ID 400, unbekannter Lead 404 ohne Abfrage der Anrufe', async () => {
  const t = setup();
  for (const query of ['', '?id=', '?id=x', "?id=rec'%20OR%201=1", '?id=recTESTLEAD00000', '?id=recTESTLEAD0000011']) {
    assert.equal((await t.get(`/api/lead${query}`)).status, 400, query);
  }
  assert.equal(t.airtable.calls.length, 0);
  assert.equal((await t.get('/api/lead?id=recUNBEKANNT00001')).status, 404);
  assert.deepEqual(t.tables(), BASE);
});

test('Scraping: Quell-Läufe und Lead-Regeln', async () => {
  const t = setup();
  const body = await t.body('/api/scraping');
  assert.deepEqual(t.tables(), [...BASE, TABLES.runs, TABLES.rules]);
  assert.deepEqual(t.airtable.calls[BASE.length].body.sort, [{ field: 'Gestartet', direction: 'desc' }]);
  assert.equal(body.page, 'scraping');
  assert.equal(body.month, '2026-12');
  assert.deepEqual(body.totals.month, { runs: 2, failed: 1, read: 134, valid: 90, costUsd: null, creditsUsed: 134 });
  assert.deepEqual(body.runs.map((r: any) => [r.source, r.provider, r.status, r.campaignName, r.costUsd, r.capUsd]), [
    ['indeed', 'theirstack', 'succeeded', 'TEST Kampagne Eins', null, null],
    ['stepstone', 'apify', 'failed', '', null, 1],
  ]);
  assert.deepEqual(body.rules.map((r: any) => [r.name, r.campaignName, r.supplier, r.limitPerRun, r.scraping]), [['TEST Regel', 'TEST Kampagne Eins', 'theirstack', 134, true]]);
  assert.equal((await t.body('/api/scraping?scope=real')).runCount, 0);
});

test('Fehler und Alerts: offene Einträge aus dem Grundstand, erledigte der letzten 7 Tage eigens gelesen', async () => {
  const t = setup();
  const body = await t.body('/api/alerts');
  assert.deepEqual(t.tables(), [...BASE, TABLES.errors]);
  assert.equal(t.airtable.calls[BASE.length - 2].body.filterByFormula, 'NOT({Erledigt})');
  assert.equal(t.airtable.calls[BASE.length].body.filterByFormula, "AND({Erledigt}, IS_AFTER({Zeit}, DATEADD(NOW(), -7, 'days')))");
  assert.equal(body.page, 'alerts');
  assert.deepEqual(body.open, { critical: 0, error: 1, warn: 0, info: 0 });
  assert.deepEqual([body.alertPending, body.alertSent, body.openCount, body.resolvedCount], [1, 0, 1, 1]);
  assert.deepEqual(body.resolved.map((e: any) => [e.short, e.level, e.alertSent]), [['TEST erledigter Fehler', 'critical', true]]);
});

test('keine Seite gibt Telefonnummern, E-Mail-Adressen, Gesprächsinhalte oder Config-Geheimnisse heraus', async () => {
  const t = setup();
  for (const path of [...PAGE_PATHS, LEAD_PATH, '/api/lead?id=recTESTLEAD000002']) {
    const text = await (await t.get(path)).text();
    for (const marker of [...SECRET_MARKERS, ...CONTENT_MARKERS]) assert.ok(!text.includes(marker), `${path}: ${marker}`);
    assert.ok(!text.includes('test-token-kein-echter'), path);
  }
});

test('Airtable-Ausfall bei den Zusatztabellen: Fehler statt leerer Zahlen, danach Pause für alle Seiten', async () => {
  const t = setup();
  await t.get('/api/summary');
  t.airtable.failWith = 429;
  const response = await t.get('/api/campaigns');
  assert.equal(response.status, 502);
  const body = (await response.json()) as any;
  assert.deepEqual(body.source, { ok: false, stale: false, code: 'rate_limit', status: 429 });
  assert.equal(body.campaigns, undefined);
  const after = t.airtable.calls.length;
  assert.equal(after, BASE.length + 1); // nach dem ersten Fehler abgebrochen, kein Wiederholversuch

  t.advance(30);
  assert.equal((await t.get('/api/scraping')).status, 502);
  assert.equal((await t.get('/api/campaigns')).status, 502);
  assert.equal(t.airtable.calls.length, after); // Airtable sperrt 30 Sekunden: keine Seite fragt
  assert.equal((await t.get('/api/leads')).status, 200); // braucht nur den Grundstand
  t.airtable.failWith = null;
  t.advance(6);
  assert.equal((await t.get('/api/campaigns')).status, 200);
});

test('Pause nach einem Fehler auf einer Seite gilt auch für die Übersicht', async () => {
  const t = setup();
  await t.get('/api/summary');
  t.advance(40);
  t.airtable.failWith = 429;
  assert.equal((await t.get('/api/campaigns')).status, 502);
  const after = t.airtable.calls.length;
  t.airtable.failWith = null;
  t.advance(25); // der Grundstand ist jetzt älter als 60 Sekunden, die Sperre von Airtable läuft noch
  const response = await t.get('/api/summary');
  assert.equal(response.status, 200);
  assert.deepEqual(((await response.json()) as any).source, { ok: false, stale: true, code: 'rate_limit', status: 429 });
  assert.equal(t.airtable.calls.length, after);
  t.advance(11);
  assert.deepEqual(((await (await t.get('/api/summary')).json()) as any).source, { ok: true, stale: false, code: '', status: 0 });
});

test('Airtable-Ausfall mit älteren Daten: alte Daten, klar als veraltet markiert', async () => {
  const t = setup();
  await t.get('/api/scraping');
  const first = t.airtable.calls.length;
  t.airtable.failWith = 500;
  t.advance(61);
  const response = await t.get('/api/scraping');
  assert.equal(response.status, 200);
  const body = (await response.json()) as any;
  assert.deepEqual(body.source, { ok: false, stale: true, code: 'error', status: 500 });
  assert.equal(body.dataAt, START.toISOString());
  assert.equal(body.runCount, 2);
  // Der Grundstand ist gescheitert: die Zusatztabellen werden dann gar nicht erst gefragt.
  assert.equal(t.airtable.calls.length, first + 1);
});

test('Airtable-Ausfall ohne Daten: Fehler, keine Seite', async () => {
  const t = setup();
  t.airtable.failWith = 403;
  for (const path of [...PAGE_PATHS, LEAD_PATH]) {
    const response = await t.get(path);
    assert.equal(response.status, 502, path);
    assert.equal(((await response.json()) as any).source.code, 'auth');
  }
  assert.equal(t.airtable.calls.length, 1);
});

test('fehlendes Airtable-Token: klare Meldung, keine Anfrage', async () => {
  const t = setup({ AIRTABLE_TOKEN: '' });
  for (const path of [...PAGE_PATHS, LEAD_PATH]) {
    const response = await t.get(path);
    assert.equal(response.status, 503, path);
    assert.equal(((await response.json()) as any).source.code, 'not_configured');
  }
  assert.equal(t.airtable.calls.length, 0);
});

test('jedes Feld, das das Dashboard liest oder in einer Formel nennt, steht in airtable/schema.json', async () => {
  const schema = JSON.parse(readFileSync(new URL('../../airtable/schema.json', import.meta.url), 'utf8')) as {
    tables: { id: string; name: string; fields: { name: string }[] }[];
  };
  const fieldsOf = new Map(schema.tables.map((table) => [table.id, new Set(table.fields.map((f) => f.name))]));
  const t = setup();
  for (const path of ['/api/summary', ...PAGE_PATHS, LEAD_PATH]) assert.equal((await t.get(path)).status, 200, path);
  assert.deepEqual([...new Set(t.tables())].sort(), Object.values(TABLES).sort()); // jede Tabelle aus TABLES wurde gelesen

  let checked = 0;
  for (const call of t.airtable.calls) {
    const known = fieldsOf.get(call.table);
    assert.ok(known, `Tabelle ${call.table} fehlt in schema.json`);
    const sort = (call.body.sort as { field: string }[] | undefined) ?? [];
    const inFormula = [...String(call.body.filterByFormula ?? '').matchAll(/\{([^}]+)\}/g)].map((m) => m[1]);
    for (const name of [...(call.body.fields as string[]), ...sort.map((s) => s.field), ...inFormula]) {
      assert.ok(known.has(name), `${call.table}: Feld „${name}“ steht nicht in schema.json`);
      checked += 1;
    }
  }
  assert.ok(checked > 100);
});
