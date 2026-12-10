// Testhilfen. Alle Daten sind fiktiv: TEST-Firmen, example.com, erfundene Nummern.
import { createLocalJWKSet, exportJWK, generateKeyPair, SignJWT } from 'jose';

import { TABLES } from '../src/airtable.ts';

export const TEAM_DOMAIN = 'https://stepsales-test.cloudflareaccess.com';
export const POLICY_AUD = 'aud-test-0000000000000000';
export const ALLOWED = 'denis@example.com, Adel@Example.com';

export interface Keys {
  resolver: ReturnType<typeof createLocalJWKSet>;
  sign: (claims?: Record<string, unknown>, options?: { issuer?: string; audience?: string; expiresIn?: string }) => Promise<string>;
}

export async function makeKeys(kid = 'test-key-1'): Promise<Keys> {
  const { publicKey, privateKey } = await generateKeyPair('RS256');
  const jwk = { ...(await exportJWK(publicKey)), kid, alg: 'RS256', use: 'sig' };
  return {
    resolver: createLocalJWKSet({ keys: [jwk] }),
    sign: (claims = { email: 'denis@example.com' }, options = {}) =>
      new SignJWT(claims)
        .setProtectedHeader({ alg: 'RS256', kid })
        .setIssuer(options.issuer ?? TEAM_DOMAIN)
        .setAudience(options.audience ?? POLICY_AUD)
        .setIssuedAt()
        .setExpirationTime(options.expiresIn ?? '5m')
        .sign(privateKey),
  };
}

export const SECRET_MARKERS = ['+4930123456789', 'kontakt@example.com', 'APITESTKEY0001', 'absender@example.com'];

/** Antworten des nachgestellten Airtable, je Tabelle eine Liste von Seiten. */
export function fixtures(now: Date): Record<string, { id: string; fields: Record<string, unknown> }[][]> {
  const at = (minutes: number) => new Date(now.getTime() + minutes * 60_000).toISOString();
  return {
    [TABLES.config]: [[
      ['dial_enabled', 'false'], ['test_mode', 'true'], ['timezone', 'Europe/Berlin'], ['max_parallel_calls', '2'],
      ['livekit_api_key', 'APITESTKEY0001'], ['absender_adresse', 'absender@example.com'],
    ].map(([k, v], i) => ({ id: `recCFG${i}`, fields: { Schlüssel: k, Wert: v } }))],
    [TABLES.packages]: [[{ id: 'recPKG1', fields: { Platzhalter: true } }]],
    [TABLES.leads]: [
      [
        { id: 'recTESTLEAD000001', fields: { Firma: 'TEST Musterbau GmbH', Status: 'new', Wählbar: true, Telefon: '+4930123456789', 'E-Mail': 'kontakt@example.com', Testdaten: true, Kampagne: ['recTESTKAMPAGNE1'] } },
        { id: 'recTESTLEAD000002', fields: { Firma: 'TEST Beispiel AG', Status: 'reached', Testdaten: true, 'Reserviert bis': at(8), Telefon: '+4930123456789' } },
      ],
      [
        { id: 'recTESTLEAD000003', fields: { Firma: 'TEST Gesperrt KG', Status: 'qualified', Fehlernotiz: 'Dispatch fehlgeschlagen', Testdaten: true, 'Letzter Versuch': at(-20) } },
      ],
    ],
    [TABLES.calls]: [[
      { id: 'recTESTCALL1', fields: { Start: at(-30), Ergebnis: 'offer_promised', Agent: 'stepsales-gemini', Testdaten: true } },
      { id: 'recTESTCALL2', fields: { Start: at(-20), Ergebnis: 'no_answer', Agent: 'stepsales-gptlive', Testdaten: true } },
    ]],
    [TABLES.offers]: [[{ id: 'recTESTOFFER1', fields: { Status: 'sent', Endpreis: 790, 'Gültig bis': '2026-12-10', Testdaten: true } }]],
    [TABLES.payments]: [[{ id: 'recTESTPAY1', fields: { Status: 'pending', 'Betrag erwartet': 790, Testdaten: true } }]],
    [TABLES.campaigns]: [[{ id: 'recTESTKAMPAGNE1', fields: { Status: 'Aktiv', Start: '2026-11-01', Rechtsgrundlage: 'uwg7_b2b_presumed_consent_job_ad' } }]],
    [TABLES.errors]: [[{ id: 'recTESTERR1', fields: { Kurztext: 'TEST Dispatch-Fehler', Zeit: at(-5), Stufe: 'error', Quelle: 'n8n', Workflow: 'StepSales – Dispatcher', Meldung: 'TEST', Testdaten: true } }]],
  };
}

export interface MockAirtable {
  fetchImpl: typeof fetch;
  calls: { table: string; body: Record<string, unknown>; authorization: string | null; method: string }[];
  /** Wenn gesetzt, antwortet jede Anfrage mit diesem Status. */
  failWith: number | null;
}

export function mockAirtable(now: Date): MockAirtable {
  const data = fixtures(now);
  const mock: MockAirtable = {
    calls: [],
    failWith: null,
    fetchImpl: (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = new URL(String(input));
      const table = url.pathname.split('/')[3];
      const body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      mock.calls.push({ table, body, authorization: new Headers(init?.headers).get('authorization'), method: init?.method ?? 'GET' });
      if (mock.failWith) {
        return new Response(JSON.stringify({ error: { type: 'MODEL_ERROR' } }), { status: mock.failWith });
      }
      const pages = data[table] ?? [[]];
      const index = body.offset ? Number(body.offset) : 0;
      const next = index + 1 < pages.length ? String(index + 1) : undefined;
      return new Response(JSON.stringify({ records: pages[index] ?? [], ...(next ? { offset: next } : {}) }), { status: 200 });
    }) as typeof fetch,
  };
  return mock;
}

export function makeEnv(over: Record<string, unknown> = {}): { env: any; assetRequests: string[] } {
  const assetRequests: string[] = [];
  const env = {
    ASSETS: {
      fetch: async (request: Request) => {
        assetRequests.push(new URL(request.url).pathname);
        return new Response('<!doctype html><title>TEST</title>', { status: 200, headers: { 'Content-Type': 'text/html' } });
      },
    },
    AIRTABLE_BASE_ID: 'appTESTBASE0000000',
    AIRTABLE_API_URL: 'https://airtable.test',
    CACHE_TTL_SECONDS: '60',
    DEV_NO_AUTH: 'false',
    AIRTABLE_TOKEN: 'test-token-kein-echter',
    TEAM_DOMAIN,
    POLICY_AUD,
    ALLOWED_EMAILS: ALLOWED,
    ...over,
  };
  return { env, assetRequests };
}
