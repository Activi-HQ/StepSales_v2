// Antworten für die Seiten Kampagnen, Leads, Scraping, Fehler und Alerts (#222, ADR-0029).
// Nur lesend. Der Grundstand (Raw) und die Pause nach einem Fehler kommen aus index.ts (wie die Übersicht);
// hier liegen nur die Tabellen, die eine Seite zusätzlich braucht. Sie werden erst gelesen, wenn die Seite offen ist.

import {
  AirtableError, createClient, isRecordId, loadAlertsExtra, loadCampaignExtra, loadScrapingExtra, TABLES, type Client,
} from './airtable.ts';
import { buildAlerts, buildCampaigns, buildLeadDetail, buildLeads, buildScraping, parseLeadsQuery } from './pages.ts';
import type { AlertsExtra, CampaignExtra, PageName, Raw, Scope, ScrapingExtra } from './types.ts';

/** Fehler als Code, gleich aufgebaut wie in index.ts; die Oberfläche übersetzt ihn (Schlüssel source.*). */
interface SourceError {
  code: string;
  status: number;
}
const NO_ERROR: SourceError = { code: '', status: 0 };

/** Was index.ts an Einstellungen und Hilfen weitergibt. */
export interface PageEnv {
  AIRTABLE_TOKEN: string;
  AIRTABLE_BASE_ID: string;
  AIRTABLE_API_URL: string;
  CACHE_TTL_SECONDS: string;
}
export interface PageDeps {
  now?: () => Date;
  fetchImpl?: typeof fetch;
  sleep?: (ms: number) => Promise<void>;
}
/** Was index.ts bereitstellt: derselbe Grundstand und dieselbe Pause nach einem Fehler wie die Übersicht. */
export interface PageSource {
  raw: (now: Date) => Promise<{ raw: Raw | null; error: SourceError }>;
  /** Läuft gerade eine Pause, der Fehler, der sie ausgelöst hat; sonst null. */
  pausedBy: (nowMs: number) => SourceError | null;
  /** Nach einem Fehler hier: bis zu diesem Zeitpunkt fragt auch die Übersicht Airtable nicht. */
  pause: (untilMs: number, error: SourceError) => void;
}

const PAGES: Record<string, PageName> = { '/api/campaigns': 'campaigns', '/api/leads': 'leads', '/api/scraping': 'scraping', '/api/alerts': 'alerts' };
const LEAD_PATH = '/api/lead';

/** Wie in index.ts: höchstens 3 Anfragen pro Sekunde; nach einem 429 sperrt Airtable die Base 30 Sekunden. */
const SPACING_MS = 350;
const BACKOFF_429_MS = 35_000;
const BACKOFF_ERROR_MS = 15_000;

interface Held<T> {
  data: T;
  at: number;
}
// Zwischenspeicher je Worker-Instanz, wie der Grundstand: bereits reduzierte Daten, für alle Angemeldeten gleich.
const held: { campaigns: Held<CampaignExtra> | null; scraping: Held<ScrapingExtra> | null; alerts: Held<AlertsExtra> | null } = {
  campaigns: null, scraping: null, alerts: null,
};

export function resetPagesForTests(): void {
  held.campaigns = null;
  held.scraping = null;
  held.alerts = null;
}

const log = (level: 'log' | 'error', data: Record<string, unknown>): void => console[level](JSON.stringify(data));

/**
 * Liefert die Zusatzdaten einer Seite aus dem Zwischenspeicher oder liest neu. Nach einem Fehler gibt es
 * keinen Wiederholversuch, sondern eine Pause; ein älterer Stand bleibt und wird als veraltet gemeldet.
 */
async function refresh<T extends { truncated: string[] }>(
  part: string, current: Held<T> | null, store: (next: Held<T>) => void, env: PageEnv, now: Date, client: Client, source: PageSource,
  load: () => Promise<T>,
): Promise<{ data: T | null; error: SourceError }> {
  const ttlMs = Math.max(15, Number(env.CACHE_TTL_SECONDS) || 60) * 1000;
  const nowMs = now.getTime();
  if (current && nowMs - current.at < ttlMs) return { data: current.data, error: NO_ERROR };
  const paused = source.pausedBy(nowMs);
  if (paused) return { data: current?.data ?? null, error: paused };
  try {
    const data = await load();
    store({ data, at: nowMs });
    log('log', { message: 'airtable_refresh', part, ok: true, requests: client.requests, truncated: data.truncated });
    return { data, error: NO_ERROR };
  } catch (error) {
    const status = error instanceof AirtableError ? error.status : -1;
    const failure: SourceError = {
      code: status === 429 ? 'rate_limit' : status === 401 || status === 403 ? 'auth' : status === 0 ? 'unreachable' : 'error',
      status: Math.max(0, status),
    };
    source.pause(nowMs + (status === 429 ? BACKOFF_429_MS : BACKOFF_ERROR_MS), failure);
    log('error', {
      message: 'airtable_refresh', part, ok: false, status, requests: client.requests,
      error: error instanceof Error ? error.message : String(error),
    });
    return { data: current?.data ?? null, error: failure };
  }
}

const scopeOf = (url: URL): Scope => {
  const requested = url.searchParams.get('scope');
  return requested === 'real' || requested === 'test' ? requested : 'all';
};
const sourceOf = (error: SourceError, hasData: boolean) => ({ ok: !error.code, stale: !!error.code && hasData, code: error.code, status: error.status });

export interface PageResult {
  status: number;
  body: unknown;
}

/**
 * Beantwortet /api/campaigns, /api/leads, /api/lead, /api/scraping und /api/alerts; null bei jedem anderen Pfad.
 * Anmeldung und Methode (nur GET, HEAD) hat index.ts davor geprüft.
 */
export async function handlePage(pathname: string, request: Request, env: PageEnv, deps: PageDeps, viewer: string, source: PageSource): Promise<PageResult | null> {
  const name = PAGES[pathname];
  if (!name && pathname !== LEAD_PATH) return null;
  if (!env.AIRTABLE_TOKEN || !env.AIRTABLE_BASE_ID) {
    return { status: 503, body: { source: { ok: false, stale: false, code: 'not_configured', status: 0 }, viewer } };
  }
  const url = new URL(request.url);
  const leadId = url.searchParams.get('id');
  if (!name && !isRecordId(leadId)) return { status: 400, body: { error: 'bad_request' } };

  const now = (deps.now ?? (() => new Date()))();
  const base = await source.raw(now);
  const raw = base.raw;
  const failed = (error: SourceError): PageResult => ({ status: 502, body: { source: sourceOf(error, false), viewer } });
  if (!raw) return failed(base.error);

  const airtable = {
    base: `https://airtable.com/${env.AIRTABLE_BASE_ID}`,
    tables: { leads: TABLES.leads, errors: TABLES.errors, campaigns: TABLES.campaigns, runs: TABLES.runs, rules: TABLES.rules },
  };
  const done = (body: object, error: SourceError): PageResult =>
    ({ status: 200, body: { ...body, viewer, source: sourceOf(base.error.code ? base.error : error, true), airtable } });

  const scope = scopeOf(url);
  if (name === 'leads') return done(buildLeads(raw, now, scope, parseLeadsQuery(url.searchParams)), NO_ERROR);
  // Erst prüfen, dann lesen: für einen Lead, der nicht im Grundstand steht oder nicht zum gewählten Filter
  // (Echtdaten, Testdaten) gehört, wird Airtable nicht gefragt.
  if (!name && !raw.leads.some((l) => l.id === leadId && (scope === 'all' || l.test === (scope === 'test')))) {
    return { status: 404, body: { error: 'not_found' } };
  }

  // Eigener Client für die Zusatztabellen. Er wartet auch vor der ersten Anfrage: der Grundstand kann
  // in derselben Anfrage gerade erst gelesen worden sein.
  const client = createClient({
    token: env.AIRTABLE_TOKEN, baseId: env.AIRTABLE_BASE_ID, apiUrl: env.AIRTABLE_API_URL,
    spacingMs: SPACING_MS, spaceFirst: true, fetchImpl: deps.fetchImpl, sleep: deps.sleep,
  });
  // Meldet der Grundstand einen Fehler, läuft dort schon eine Pause: dann auch hier nichts Neues lesen.
  const extraOf = async <T extends { truncated: string[] }>(
    part: string, current: Held<T> | null, store: (next: Held<T>) => void, load: () => Promise<T>,
  ): Promise<{ data: T | null; error: SourceError }> =>
    (base.error.code ? { data: current?.data ?? null, error: base.error } : refresh(part, current, store, env, now, client, source, load));

  if (name === 'scraping') {
    const extra = await extraOf('scraping', held.scraping, (next) => { held.scraping = next; }, () => loadScrapingExtra(client, now));
    return extra.data ? done(buildScraping(raw, extra.data, now, scope), extra.error) : failed(extra.error);
  }
  if (name === 'alerts') {
    const extra = await extraOf('alerts', held.alerts, (next) => { held.alerts = next; }, () => loadAlertsExtra(client, now));
    return extra.data ? done(buildAlerts(raw, extra.data, now, scope), extra.error) : failed(extra.error);
  }
  // Seite „Kampagnen“ und Historie eines Leads teilen sich die Anrufe.
  const extra = await extraOf('campaigns', held.campaigns, (next) => { held.campaigns = next; }, () => loadCampaignExtra(client, now));
  if (!extra.data) return failed(extra.error);
  if (name === 'campaigns') return done(buildCampaigns(raw, extra.data, now, scope), extra.error);
  const detail = buildLeadDetail(raw, extra.data, leadId as string, now, scope);
  return detail ? done(detail, extra.error) : { status: 404, body: { error: 'not_found' } };
}
