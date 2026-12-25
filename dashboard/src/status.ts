// Live-Status für das feste GitHub-Issue (#794). Nur lesend: n8n-Workflows mit Version und
// ausgewählte Config-Schalter. main-Commit und offene Issues ergänzt die GitHub Action (scripts/live-status.sh).
// Jede Quelle scheitert für sich und erscheint dann als „nicht gelesen“, nie als alter Wert.
// Es werden nur diese festen Werte ausgegeben: keine Secrets, Firmen, Umsätze, Nummern oder Gesprächsdaten.

import { createClient, TABLES } from './airtable.ts';
import { loadN8nWorkflowList, type LiveEnv, type N8nWorkflowVersion } from './live.ts';

/** Derselbe Mindestabstand wie bei allen anderen Airtable-Anfragen (index.ts, page-routes.ts). */
const SPACING_MS = 350;
export const STATUS_CONFIG_KEYS = [
  'dial_enabled',
  'payment_enabled',
  'test_mode',
  'scraping_enabled',
  'scraping_schreiben',
  'hormones_enabled',
  'leads_nur_testdaten',
] as const;

export interface StatusEnv extends LiveEnv {
  AIRTABLE_TOKEN?: string;
  AIRTABLE_BASE_ID?: string;
  AIRTABLE_API_URL?: string;
}

export type Loaded<T> = { ok: true; data: T } | { ok: false; code: string };
export interface StatusParts {
  n8n: Loaded<N8nWorkflowVersion[]>;
  config: Loaded<Record<string, string>>;
}

function errorCode(error: unknown): string {
  const status = typeof (error as { status?: unknown })?.status === 'number' ? (error as { status: number }).status : undefined;
  if (status === 401 || status === 403) return 'auth';
  if (status === 429) return 'rate_limit';
  if (status === 0 || status === undefined) return 'unreachable';
  return 'error';
}

async function loadConfigSwitches(env: StatusEnv, fetchImpl: typeof fetch, sleep?: (ms: number) => Promise<void>): Promise<Loaded<Record<string, string>>> {
  if (!env.AIRTABLE_TOKEN || !env.AIRTABLE_BASE_ID) return { ok: false, code: 'not_configured' };
  try {
    const client = createClient({
      token: env.AIRTABLE_TOKEN,
      baseId: env.AIRTABLE_BASE_ID,
      apiUrl: env.AIRTABLE_API_URL ?? 'https://api.airtable.com',
      spacingMs: SPACING_MS,
      fetchImpl,
      sleep,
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
  const lines: string[] = ['# Live-Status', '', `Stand: ${now.toISOString()}`, ''];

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

  return `${lines.join('\n')}\n`;
}

export async function buildStatus(env: StatusEnv, fetchImpl: typeof fetch, now: Date, sleep?: (ms: number) => Promise<void>): Promise<string> {
  const [n8n, config] = await Promise.all([loadN8n(env, fetchImpl), loadConfigSwitches(env, fetchImpl, sleep)]);
  return renderStatus(now, { n8n, config });
}
