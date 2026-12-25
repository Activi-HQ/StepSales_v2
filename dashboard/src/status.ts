// Live-Status für das feste GitHub-Issue (#794). Nur lesend: n8n-Workflows mit Version,
// ausgewählte Config-Schalter, offene Issues je Backlog-Stufe und der main-Commit.
// Jede Quelle scheitert für sich und erscheint dann als „nicht gelesen“, nie als alter Wert.
// Es werden nur diese festen Werte ausgegeben: keine Secrets, Firmen, Umsätze, Nummern oder Gesprächsdaten.

import { createClient, TABLES } from './airtable.ts';
import { loadN8nWorkflowList, type LiveEnv, type N8nWorkflowVersion } from './live.ts';

export const GITHUB_REPO = 'dsactivi-2/StepSales_v2';
export const STATUS_CONFIG_KEYS = [
  'dial_enabled',
  'payment_enabled',
  'test_mode',
  'scraping_enabled',
  'scraping_schreiben',
  'hormones_enabled',
  'leads_nur_testdaten',
] as const;
const BACKLOG_LABEL = /^Backlog \d+$/;

export interface StatusEnv extends LiveEnv {
  AIRTABLE_TOKEN?: string;
  AIRTABLE_BASE_ID?: string;
  AIRTABLE_API_URL?: string;
  STATUS_GITHUB_REPO?: string;
}

export type Loaded<T> = { ok: true; data: T } | { ok: false; code: string };
export interface IssueSummary {
  counts: [string, number][];
  without: number;
  truncated: boolean;
}
export interface StatusParts {
  main: Loaded<string>;
  issues: Loaded<IssueSummary>;
  n8n: Loaded<N8nWorkflowVersion[]>;
  config: Loaded<Record<string, string>>;
}

class FetchError extends Error {
  readonly status: number;
  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

function errorCode(error: unknown): string {
  const status = typeof (error as { status?: unknown })?.status === 'number' ? (error as { status: number }).status : undefined;
  if (status === 401 || status === 403) return 'auth';
  if (status === 429) return 'rate_limit';
  if (status === 0 || status === undefined) return 'unreachable';
  return 'error';
}

async function fetchJson(fetchImpl: typeof fetch, url: string, headers: Record<string, string> = {}): Promise<any> {
  let response: Response;
  try {
    response = await fetchImpl(url, {
      headers: { Accept: 'application/json', 'User-Agent': 'stepsales-live-status', ...headers },
      signal: AbortSignal.timeout(8000),
    });
  } catch {
    throw new FetchError(0);
  }
  if (!response.ok) throw new FetchError(response.status);
  try {
    return await response.json();
  } catch {
    throw new FetchError(response.status);
  }
}

function repoOf(env: StatusEnv): string {
  return (env.STATUS_GITHUB_REPO ?? '').trim() || GITHUB_REPO;
}

async function loadMain(env: StatusEnv, fetchImpl: typeof fetch): Promise<Loaded<string>> {
  try {
    const body = await fetchJson(fetchImpl, `https://api.github.com/repos/${repoOf(env)}/commits/main`);
    if (typeof body?.sha !== 'string' || !body.sha) throw new FetchError(502);
    return { ok: true, data: body.sha.slice(0, 8) };
  } catch (error) {
    return { ok: false, code: errorCode(error) };
  }
}

async function loadIssues(env: StatusEnv, fetchImpl: typeof fetch): Promise<Loaded<IssueSummary>> {
  try {
    const counts = new Map<string, number>();
    let without = 0;
    let truncated = false;
    for (let page = 1; page <= 5; page += 1) {
      const rows = await fetchJson(fetchImpl, `https://api.github.com/repos/${repoOf(env)}/issues?state=open&per_page=100&page=${page}`);
      if (!Array.isArray(rows)) throw new FetchError(502);
      for (const issue of rows) {
        if (issue?.pull_request) continue;
        const labels: string[] = (Array.isArray(issue?.labels) ? issue.labels : [])
          .map((label: any) => (typeof label === 'string' ? label : label?.name))
          .filter((name: unknown): name is string => typeof name === 'string' && BACKLOG_LABEL.test(name));
        if (labels.length === 0) without += 1;
        for (const stage of new Set(labels)) counts.set(stage, (counts.get(stage) ?? 0) + 1);
      }
      if (rows.length < 100) break;
      if (page === 5) truncated = true;
    }
    const sorted = [...counts.entries()].sort(([a], [b]) => Number(a.slice('Backlog '.length)) - Number(b.slice('Backlog '.length)));
    return { ok: true, data: { counts: sorted, without, truncated } };
  } catch (error) {
    return { ok: false, code: errorCode(error) };
  }
}

async function loadConfigSwitches(env: StatusEnv, fetchImpl: typeof fetch): Promise<Loaded<Record<string, string>>> {
  if (!env.AIRTABLE_TOKEN || !env.AIRTABLE_BASE_ID) return { ok: false, code: 'not_configured' };
  try {
    const client = createClient({
      token: env.AIRTABLE_TOKEN,
      baseId: env.AIRTABLE_BASE_ID,
      apiUrl: env.AIRTABLE_API_URL ?? 'https://api.airtable.com',
      spacingMs: 0,
      fetchImpl,
    });
    const formula = `OR(${STATUS_CONFIG_KEYS.map((key) => `{Schlüssel}='${key}'`).join(',')})`;
    const { records } = await client.list(TABLES.config, 'Config', {
      fields: ['Schlüssel', 'Wert'],
      filterByFormula: formula,
      maxPages: 1,
    });
    const values = new Map<string, string[]>();
    for (const { fields } of records) {
      const key = typeof fields['Schlüssel'] === 'string' ? fields['Schlüssel'] : '';
      if (!(STATUS_CONFIG_KEYS as readonly string[]).includes(key)) continue;
      const raw = fields['Wert'];
      const value = typeof raw === 'string' ? raw.trim() : raw == null ? '' : String(raw).trim();
      values.set(key, [...(values.get(key) ?? []), value]);
    }
    const data: Record<string, string> = {};
    for (const key of STATUS_CONFIG_KEYS) {
      const list = values.get(key) ?? [];
      data[key] = list.length === 0 ? '(fehlt)' : list.length > 1 ? '(doppelt)' : list[0] === '' ? '(leer)' : list[0];
    }
    return { ok: true, data };
  } catch (error) {
    return { ok: false, code: errorCode(error) };
  }
}

async function loadN8n(env: StatusEnv, fetchImpl: typeof fetch): Promise<Loaded<N8nWorkflowVersion[]>> {
  if (!env.N8N_API_URL || !env.N8N_API_KEY) return { ok: false, code: 'not_configured' };
  try {
    return { ok: true, data: await loadN8nWorkflowList(env, fetchImpl) };
  } catch (error) {
    return { ok: false, code: errorCode(error) };
  }
}

const shortName = (name: string): string => name.replace(/^StepSales – /, '');

export function renderStatus(now: Date, parts: StatusParts): string {
  const lines: string[] = ['# Live-Status', '', `Stand: ${now.toISOString()}`, `main: ${parts.main.ok ? `\`${parts.main.data}\`` : 'nicht gelesen'}`, ''];

  lines.push('## n8n');
  if (!parts.n8n.ok) {
    lines.push(`nicht gelesen (${parts.n8n.code})`);
  } else {
    const active = parts.n8n.data.filter((w) => w.active);
    const inactive = parts.n8n.data.filter((w) => !w.active);
    const row = (w: N8nWorkflowVersion) => `- ${shortName(w.name)} — ${w.version ? w.version.slice(0, 8) : 'Version unbekannt'}`;
    lines.push(`Aktiv (${active.length}):`);
    lines.push(...(active.length ? active.map(row) : ['- keine']));
    lines.push('', `Inaktiv (${inactive.length}):`);
    lines.push(...(inactive.length ? inactive.map(row) : ['- keine']));
  }

  lines.push('', '## Config');
  if (!parts.config.ok) {
    lines.push(`nicht gelesen (${parts.config.code})`);
  } else {
    for (const key of STATUS_CONFIG_KEYS) lines.push(`- ${key}: ${parts.config.data[key]}`);
  }

  lines.push('', '## Offene Issues');
  if (!parts.issues.ok) {
    lines.push(`nicht gelesen (${parts.issues.code})`);
  } else {
    for (const [stage, count] of parts.issues.data.counts) lines.push(`- ${stage}: ${count}`);
    if (parts.issues.data.without > 0) lines.push(`- ohne Backlog: ${parts.issues.data.without}`);
    if (parts.issues.data.counts.length === 0 && parts.issues.data.without === 0) lines.push('- keine offenen Issues');
    if (parts.issues.data.truncated) lines.push('- (mindestens, erste 500 Issues gelesen)');
  }
  return `${lines.join('\n')}\n`;
}

export async function buildStatus(env: StatusEnv, fetchImpl: typeof fetch, now: Date): Promise<string> {
  const [main, issues, n8n, config] = await Promise.all([
    loadMain(env, fetchImpl),
    loadIssues(env, fetchImpl),
    loadN8n(env, fetchImpl),
    loadConfigSwitches(env, fetchImpl),
  ]);
  return renderStatus(now, { main, issues, n8n, config });
}
