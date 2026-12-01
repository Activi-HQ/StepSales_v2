// StepSales Kommandozentrale, Stufe 1 (ADR-0019, Issue #63).
// Der Worker läuft vor jeder Datei (run_worker_first): ohne gültiges
// Access-Token gibt es weder Daten noch die Oberfläche.

import { authenticate } from './access.ts';
import { AirtableError, createClient, loadRaw, TABLES } from './airtable.ts';
import { buildSummary } from './summary.ts';
import type { Raw, Scope } from './types.ts';

type KeyResolver = Parameters<typeof authenticate>[2];

export interface Deps {
  now?: () => Date;
  fetchImpl?: typeof fetch;
  sleep?: (ms: number) => Promise<void>;
  keyResolver?: KeyResolver;
}

const SECURITY_HEADERS: Record<string, string> = {
  'Content-Security-Policy':
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'no-referrer',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  // Betriebsdaten: nirgends zwischenspeichern, auch nicht im Browser.
  'Cache-Control': 'no-store',
};

/** Abstand zwischen Airtable-Anfragen: höchstens 3 pro Sekunde, damit dem Dispatcher Luft bleibt. */
const SPACING_MS = 350;
/** Nach einem 429 sperrt Airtable die Base 30 Sekunden; so lange fragt das Dashboard nicht erneut. */
const BACKOFF_429_MS = 35_000;
const BACKOFF_ERROR_MS = 15_000;

// Zwischenspeicher je Worker-Instanz. Enthält nur die bereits reduzierten Daten und ist für
// alle angemeldeten Personen gleich; ohne Anmeldung kommt niemand an diese Stelle.
let cache: { raw: Raw; at: number } | null = null;
let retryNotBefore = 0;
let lastError = '';

export function resetStateForTests(): void {
  cache = null;
  retryNotBefore = 0;
  lastError = '';
}

function respond(body: BodyInit | null, init: ResponseInit & { headers?: Record<string, string> } = {}): Response {
  return new Response(body, { ...init, headers: { ...SECURITY_HEADERS, ...init.headers } });
}

const json = (data: unknown, status = 200): Response =>
  respond(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json; charset=utf-8' } });

const log = (level: 'log' | 'error', data: Record<string, unknown>): void => console[level](JSON.stringify(data));

async function currentRaw(env: Env, deps: Deps, now: Date): Promise<{ raw: Raw | null; error: string }> {
  const ttlMs = Math.max(15, Number(env.CACHE_TTL_SECONDS) || 60) * 1000;
  const nowMs = now.getTime();
  if (cache && nowMs - cache.at < ttlMs) return { raw: cache.raw, error: '' };
  if (nowMs < retryNotBefore) return { raw: cache?.raw ?? null, error: lastError };

  const client = createClient({
    token: env.AIRTABLE_TOKEN,
    baseId: env.AIRTABLE_BASE_ID,
    apiUrl: env.AIRTABLE_API_URL,
    spacingMs: SPACING_MS,
    fetchImpl: deps.fetchImpl,
    sleep: deps.sleep,
  });
  try {
    const raw = await loadRaw(client, now);
    cache = { raw, at: nowMs };
    lastError = '';
    log('log', { message: 'airtable_refresh', ok: true, requests: client.requests, truncated: raw.truncated });
    return { raw, error: '' };
  } catch (error) {
    const status = error instanceof AirtableError ? error.status : -1;
    lastError =
      status === 429 ? 'Airtable-Ratenlimit erreicht (429)'
      : status === 401 || status === 403 ? `Airtable lehnt den Zugriff ab (${status}): Token oder Berechtigung prüfen`
      : status === 0 ? 'Airtable nicht erreichbar oder zu langsam'
      : `Airtable-Fehler${status > 0 ? ` (${status})` : ''}`;
    retryNotBefore = nowMs + (status === 429 ? BACKOFF_429_MS : BACKOFF_ERROR_MS);
    log('error', {
      message: 'airtable_refresh', ok: false, status, requests: client.requests,
      error: error instanceof Error ? error.message : String(error),
    });
    return { raw: cache?.raw ?? null, error: lastError };
  }
}

async function summary(request: Request, env: Env, deps: Deps, viewer: string): Promise<Response> {
  if (!env.AIRTABLE_TOKEN || !env.AIRTABLE_BASE_ID) {
    return json({ source: { ok: false, stale: false, error: 'Airtable-Zugang ist nicht eingerichtet (AIRTABLE_TOKEN fehlt)' } }, 503);
  }
  const requested = new URL(request.url).searchParams.get('scope');
  const scope: Scope = requested === 'real' || requested === 'test' ? requested : 'all';
  const now = (deps.now ?? (() => new Date()))();
  const { raw, error } = await currentRaw(env, deps, now);
  const source = { ok: !error, stale: !!error && !!raw, error };
  if (!raw) return json({ source, viewer }, 502);
  return json({
    ...buildSummary(raw, now, scope),
    viewer,
    source,
    airtable: { base: `https://airtable.com/${env.AIRTABLE_BASE_ID}`, tables: { leads: TABLES.leads, errors: TABLES.errors } },
  });
}

export async function handle(request: Request, env: Env, deps: Deps = {}): Promise<Response> {
  const auth = await authenticate(request, env, deps.keyResolver);
  if (!auth.ok) {
    log('error', { message: 'access_denied', reason: auth.reason, path: new URL(request.url).pathname });
    const text = auth.status === 503
      ? 'Zugangsprüfung ist nicht eingerichtet. Das Dashboard bleibt gesperrt.'
      : 'Kein Zugriff. Bitte über Cloudflare Access anmelden.';
    return respond(text, { status: auth.status, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return respond('Nur lesender Zugriff.', { status: 405, headers: { Allow: 'GET, HEAD', 'Content-Type': 'text/plain; charset=utf-8' } });
  }

  const { pathname } = new URL(request.url);
  if (pathname === '/api/summary') return summary(request, env, deps, auth.email);
  if (pathname.startsWith('/api/')) return json({ error: 'not_found' }, 404);

  const asset = await env.ASSETS.fetch(request);
  const headers = new Headers(asset.headers);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) headers.set(name, value);
  return new Response(asset.body, { status: asset.status, statusText: asset.statusText, headers });
}

export default {
  async fetch(request, env): Promise<Response> {
    try {
      return await handle(request, env);
    } catch (error) {
      log('error', { message: 'unhandled', error: error instanceof Error ? error.message : String(error) });
      return respond('Interner Fehler.', { status: 500, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
    }
  },
} satisfies ExportedHandler<Env>;
