// Wächter (#696): läuft alle 5 Minuten als Zeitplan, auch ohne offenes Dashboard. Meldet Ausfälle direkt an Telegram,
// weil „StepSales – Alert“ selbst in n8n läuft und aus Airtable liest. Abgestürzte Workflows kommen ins Fehler-Log;
// die meldet „Alert“. Airtable wird im Normalfall nicht gefragt (Monatslimit): Fällt es aus, fehlt „Alert“ der Erfolg.

import { writer, type ControlEnv } from './control.ts';
import { lastSuccessAt, loadLive, type LiveEnv } from './live.ts';

export interface WatchEnv extends LiveEnv, ControlEnv {
  WATCH_STATE: { get(key: string): Promise<string | null>; put(key: string, value: string): Promise<void> };
  TELEGRAM_BOT_TOKEN?: string;
  TELEGRAM_CHAT_ID?: string;
}

interface State {
  /** Laufende Störungen; sent: gemeldet. Gemeldet wird erst, was zwei Läufe hintereinander gestört ist. */
  down: Record<string, { since: string; sent: boolean }>;
  /** Schon ins Fehler-Log geschriebene Abstürze (Kurztext). */
  crashes: string[];
}

const ALERT_WORKFLOW = 'StepSales – Alert';
/** „Alert“ läuft alle 10 Minuten: zwei ausgefallene Läufe plus Reserve. */
const ALERT_MAX_MINUTES = 25;
const LABELS = { n8n: 'n8n', livekit: 'LiveKit', stripe: 'Stripe', apify: 'Apify' } as const;
const REASONS: Record<string, string> = { auth: 'Zugriff abgelehnt', unreachable: 'nicht erreichbar', error: 'antwortet mit Fehler' };

const berlin = (iso: string, options: Intl.DateTimeFormatOptions): string => new Date(iso).toLocaleString('de-DE', { timeZone: 'Europe/Berlin', ...options });
const day = (iso: string): string => berlin(iso, { day: '2-digit', month: '2-digit', year: 'numeric' });
const clock = (iso: string): string => berlin(iso, { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

async function sendTelegram(env: WatchEnv, text: string, doFetch: typeof fetch): Promise<boolean> {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) {
    console.error(JSON.stringify({ message: 'watch_telegram', error: 'not_configured' }));
    return false;
  }
  let status = 0;
  try {
    const response = await doFetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text }),
      signal: AbortSignal.timeout(8000),
    });
    status = response.status;
  } catch {
    // Nur der Status geht ins Log: Die Adresse enthält das Token.
  }
  if (status !== 200) console.error(JSON.stringify({ message: 'watch_telegram', status }));
  return status === 200;
}

export async function runWatch(env: WatchEnv, doFetch: typeof fetch, now: Date): Promise<void> {
  const at = now.toISOString();
  const before = await env.WATCH_STATE.get('state');
  const state: State = before ? JSON.parse(before) : { down: {}, crashes: [] };
  const live = await loadLive(env, doFetch, now, 0);
  const airtable = writer(env, doFetch);

  // Text = gestört, null = in Ordnung. Was fehlt, ließ sich nicht prüfen und bleibt, wie es war.
  const checks: Record<string, string | null> = {};
  for (const [key, label] of Object.entries(LABELS) as [keyof typeof LABELS, string][]) {
    const { code, status } = live[key];
    if (code !== 'not_configured') checks[label] = code === 'ok' ? null : `${REASONS[code]}${status ? ` (${status})` : ''}`;
  }

  if (live.n8n.data) {
    const alert = live.n8n.data.workflows.find((w) => w.name === ALERT_WORKFLOW);
    try {
      const last = alert?.active ? await lastSuccessAt(env, doFetch, alert.id) : null;
      if (!alert?.active) checks['Alarm-Workflow'] = 'ist in n8n nicht aktiv';
      else if (last && now.getTime() - Date.parse(last) <= ALERT_MAX_MINUTES * 60_000) checks['Alarm-Workflow'] = null;
      else {
        const reachable = await airtable.configRows(['dial_enabled']).then(() => true, () => false);
        checks['Alarm-Workflow'] = `letzter Erfolg ${last ? clock(last) : 'unbekannt'}; Airtable ${reachable ? 'antwortet' : 'antwortet nicht'}`;
      }
    } catch {
      // n8n fiel zwischen zwei Abfragen aus: Der nächste Lauf sieht es.
    }

    const seen: string[] = [];
    for (const w of live.n8n.data.workflows) {
      if (!w.lastFailed) continue;
      // shortcut: ein Eintrag je Workflow und Tag; weitere Abstürze am selben Tag zeigt nur „Systeme live“.
      const title = `Workflow abgestürzt · ${w.name} · ${day(w.lastFailed.at)}`;
      if (!state.crashes.includes(title)) {
        try {
          // Ohne Fehlertext: Der kann Daten aus dem Lauf enthalten. Die Ursache steht hinter dem Link.
          await airtable.log({
            Kurztext: title, Zeit: w.lastFailed.at, Stufe: 'error', Quelle: 'n8n', Workflow: w.name, 'Ausführungs-ID': w.lastFailed.id,
            Meldung: `Ursache in n8n ansehen: ${(env.N8N_API_URL ?? '').replace(/\/+$/, '')}/workflow/${w.id}/executions/${w.lastFailed.id}`,
          });
        } catch {
          console.error(JSON.stringify({ message: 'watch_log', workflow: w.name }));
          continue; // nicht gemerkt: nächster Lauf versucht es erneut
        }
      }
      seen.push(title);
    }
    state.crashes = seen;
  }

  const down = { ...state.down };
  const news: string[] = [];
  for (const [name, problem] of Object.entries(checks)) {
    const known = state.down[name];
    if (problem === null) {
      if (known?.sent) news.push(`✅ ${name}: wieder in Ordnung (gestört seit ${clock(known.since)})`);
      delete down[name];
    } else if (!known) down[name] = { since: at, sent: false };
    else if (!known.sent) {
      news.push(`🔴 ${name}: ${problem} (seit ${clock(known.since)})`);
      down[name] = { ...known, sent: true };
    }
  }
  const delivered = !news.length || (await sendTelegram(env, `StepSales Wächter\n\n${news.join('\n')}\n\nDashboard: https://vc.activi.io`, doFetch));
  // Nicht zugestellt: Bekanntes bleibt, wie es war, und wird erneut gemeldet; neu Entdecktes geht nicht verloren.
  state.down = delivered ? down : { ...down, ...state.down };
  const after = JSON.stringify(state);
  if (after !== before) await env.WATCH_STATE.put('state', after);
  console.log(JSON.stringify({ message: 'watch', down: Object.keys(state.down), crashes: state.crashes.length }));
}
