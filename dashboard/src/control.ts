// Voice Control (#221): fünf Schalter mit Nachfrage und Protokoll (der fünfte, Hormon-Modul, seit #360).
//
// Schreibt mit einem eigenen Token (AIRTABLE_WRITE_TOKEN), getrennt vom Lese-Token.
// Nötige Rechte: data.records:read und data.records:write, nur für die Base StepSales.
// Jede Änderung wird im Fehler-Log protokolliert (Stufe info, Erledigt = an): wer, wann, was, alt, neu.
// Reihenfolge seit #364: zuerst der Eintrag, dann die Änderung. Ohne Eintrag wird nichts geschrieben,
// eine Rücknahme gibt es nicht mehr. Scheitert danach die Änderung, sagt ein zweiter Eintrag „nicht ausgeführt“.
// Ausnahme: Ausschalten des Wählbetriebs schreibt zuerst den Wert und dann den Eintrag (Kill-Switch wartet nicht).
//
// Fail-closed: Was nicht eindeutig geprüft werden kann, wird nicht geschrieben.
// Das Einschalten des Wählbetriebs setzt nur Config.dial_enabled; ob gewählt wird,
// entscheidet weiterhin der Dispatcher mit allen Prüfungen (Anrufzeiten, test_mode,
// Kampagnen, Reservierung, ADR-0020).

import { TABLES } from './airtable.ts';

export const LEAD_RULES_TABLE = 'tbl9o4exgU3Wq1DoX';
const RECORD_ID = /^rec[A-Za-z0-9]{14}$/;
const REQUEST_TIMEOUT_MS = 10_000;
/** Obergrenze im Code, wie im Dispatcher: nie mehr als 20 Leitungen. */
export const HARD_LIMIT_MAX = 20;
const HARD_LIMIT_DEFAULT = 3;

/** Wirksame Obergrenze: Config-Wert (auch 0), ohne gültigen Wert 3, nie über 20. Gleich für Anzeige und Schreiben. */
export function hardLimitOf(value: string | null | undefined): number {
  const v = (value ?? '').trim();
  return Math.min(/^\d+$/.test(v) ? Number(v) : HARD_LIMIT_DEFAULT, HARD_LIMIT_MAX);
}

export type ControlRequest =
  | { action: 'dial_enabled'; value: false }
  | { action: 'max_parallel_calls'; value: number }
  | { action: 'campaign_status'; id: string; value: 'Aktiv' | 'Pausiert' }
  | { action: 'scraping'; id: string; value: boolean }
  | { action: 'hormones_enabled'; value: boolean };

export type ControlResult =
  | { ok: true; changed: boolean; action: string; old: unknown; new: unknown; logged: boolean }
  | { ok: false; status: number; code: string };

export interface ControlEnv {
  AIRTABLE_WRITE_TOKEN?: string;
  AIRTABLE_BASE_ID?: string;
  AIRTABLE_API_URL?: string;
}

const fail = (status: number, code: string): ControlResult => ({ ok: false, status, code });

/** Prüft den Rumpf. Ohne confirm = true wird nichts geschrieben: die Oberfläche fragt vorher nach. */
export function parseControl(body: unknown): ControlRequest | string {
  if (!body || typeof body !== 'object') return 'bad_body';
  const b = body as Record<string, unknown>;
  if (b.confirm !== true) return 'confirm_missing';
  switch (b.action) {
    case 'dial_enabled':
      // Nur ausschalten (Entscheidung Adel, 2026-12-10): Einschalten bleibt in Airtable, damit das Dashboard
      // ein gleichzeitiges Ausschalten nie aufheben kann (Airtable kennt kein bedingtes Schreiben).
      if (b.value === true) return 'dial_on_not_allowed';
      return b.value === false ? { action: 'dial_enabled', value: false } : 'bad_value';
    case 'max_parallel_calls':
      return Number.isInteger(b.value) && (b.value as number) >= 0 && (b.value as number) <= HARD_LIMIT_MAX
        ? { action: 'max_parallel_calls', value: b.value as number }
        : 'bad_value';
    case 'campaign_status':
      if (typeof b.id !== 'string' || !RECORD_ID.test(b.id)) return 'bad_id';
      return b.value === 'Aktiv' || b.value === 'Pausiert' ? { action: 'campaign_status', id: b.id, value: b.value } : 'bad_value';
    case 'scraping':
      if (typeof b.id !== 'string' || !RECORD_ID.test(b.id)) return 'bad_id';
      return typeof b.value === 'boolean' ? { action: 'scraping', id: b.id, value: b.value } : 'bad_value';
    case 'hormones_enabled':
      // #360: Hormon-Modul der Agentin an oder aus; wirkt ab dem nächsten Anruf
      return typeof b.value === 'boolean' ? { action: 'hormones_enabled', value: b.value } : 'bad_value';
    default:
      return 'bad_action';
  }
}

type Rec = { id: string; fields: Record<string, unknown> };

class WriteError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`Airtable ${status}`);
    this.status = status;
  }
}

function writer(env: ControlEnv, doFetch: typeof fetch) {
  const base = `${env.AIRTABLE_API_URL}/v0/${env.AIRTABLE_BASE_ID}`;
  const call = async (path: string, method: string, body?: unknown): Promise<any> => {
    let response: Response;
    try {
      response = await doFetch(`${base}/${path}`, {
        method,
        headers: { Authorization: `Bearer ${env.AIRTABLE_WRITE_TOKEN}`, 'Content-Type': 'application/json' },
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      });
    } catch {
      throw new WriteError(0);
    }
    if (!response.ok) throw new WriteError(response.status);
    try {
      return await response.json();
    } catch {
      throw new WriteError(0);
    }
  };
  return {
    async configRows(keys: string[]): Promise<Rec[]> {
      const formula = `OR(${keys.map((k) => `{Schlüssel}='${k}'`).join(',')})`;
      const body = await call(`${TABLES.config}/listRecords`, 'POST', { fields: ['Schlüssel', 'Wert'], filterByFormula: formula, pageSize: 100 });
      return body.records ?? [];
    },
    async get(table: string, id: string): Promise<Rec> {
      return call(`${table}/${id}`, 'GET');
    },
    async patch(table: string, id: string, fields: Record<string, unknown>): Promise<void> {
      await call(table, 'PATCH', { records: [{ id, fields }] });
    },
    async log(fields: Record<string, unknown>): Promise<void> {
      await call(TABLES.errors, 'POST', { records: [{ fields }] });
    },
  };
}

const configValue = (rows: Rec[], key: string): { id: string; value: string } | null => {
  const matches = rows.filter((r) => r.fields['Schlüssel'] === key);
  // Doppelte Schlüssel sind nicht eindeutig: nicht schreiben.
  if (matches.length !== 1) return null;
  const v = matches[0].fields['Wert'];
  return { id: matches[0].id, value: typeof v === 'string' ? v.trim() : '' };
};

const errorCode = (status: number): ControlResult => {
  if (status === 404) return fail(404, 'record_not_found');
  return fail(502, status === 401 || status === 403 ? 'auth' : status === 429 ? 'rate_limit' : 'airtable_error');
};

export async function runControl(req: ControlRequest, env: ControlEnv, viewer: string, now: Date, doFetch: typeof fetch): Promise<ControlResult> {
  if (!env.AIRTABLE_WRITE_TOKEN || !env.AIRTABLE_BASE_ID || !env.AIRTABLE_API_URL) return fail(503, 'not_configured');
  const w = writer(env, doFetch);
  let table: string;
  let id: string;
  let fields: Record<string, unknown>;
  let oldValue: unknown;
  let label: string;
  try {
    if (req.action === 'dial_enabled' || req.action === 'max_parallel_calls') {
      const rows = await w.configRows(['dial_enabled', 'max_parallel_calls', 'max_parallel_hard_limit']);
      const row = configValue(rows, req.action);
      if (!row) return fail(409, 'config_key_missing');
      table = TABLES.config;
      id = row.id;
      label = `Config.${req.action}`;
      if (req.action === 'dial_enabled') {
        oldValue = row.value === 'true';
        fields = { Wert: String(req.value) };
        // Ausschalten wird immer geschrieben, auch wenn schon aus: der Kill-Switch soll sicher greifen.
      } else {
        // Die Grenze muss eindeutig sein: fehlt der Schlüssel, steht er doppelt oder ist er keine Zahl, wird nicht geschrieben.
        const hard = configValue(rows, 'max_parallel_hard_limit');
        if (!hard || !/^\d+$/.test(hard.value)) return fail(409, 'hard_limit_unclear');
        const limit = hardLimitOf(hard.value);
        if (req.value > limit) return fail(422, 'over_hard_limit');
        oldValue = /^\d+$/.test(row.value) ? Number(row.value) : row.value;
        fields = { Wert: String(req.value) };
        if (oldValue === req.value) return { ok: true, changed: false, action: req.action, old: oldValue, new: req.value, logged: false };
      }
    } else if (req.action === 'hormones_enabled') {
      // Fail-closed: Der Schlüssel muss in Airtable genau einmal stehen; anlegen bleibt Handarbeit in Airtable.
      const row = configValue(await w.configRows([req.action]), req.action);
      if (!row) return fail(409, 'config_key_missing');
      table = TABLES.config;
      id = row.id;
      label = `Config.${req.action}`;
      // Protokoll zeigt den echten alten Wert: 'true'/'false' als Boolean, sonst den Text (Graphify-Fund zu #363)
      oldValue = row.value === 'true' ? true : row.value === 'false' ? false : row.value;
      fields = { Wert: String(req.value) };
      // Unverändert nur bei genau demselben Text; '1', 'ja' oder leer wird auf 'true'/'false' gestellt (Graphify-Fund zu #363).
      if (row.value === String(req.value)) return { ok: true, changed: false, action: req.action, old: oldValue, new: req.value, logged: false };
    } else if (req.action === 'campaign_status') {
      table = TABLES.campaigns;
      id = req.id;
      const rec = await w.get(table, id);
      oldValue = rec.fields['Status'] ?? '';
      label = `Kampagnen.Status (${String(rec.fields['Kampagnen-ID'] ?? rec.fields['Kampagne'] ?? id)})`;
      if (oldValue === req.value) return { ok: true, changed: false, action: req.action, old: oldValue, new: req.value, logged: false };
      // Nur pausieren und fortsetzen; Entwurf, Test und Beendet bleiben in Airtable.
      const allowed = (oldValue === 'Aktiv' && req.value === 'Pausiert') || (oldValue === 'Pausiert' && req.value === 'Aktiv');
      if (!allowed) return fail(409, 'status_transition_not_allowed');
      fields = { Status: req.value };
    } else {
      table = LEAD_RULES_TABLE;
      id = req.id;
      const rec = await w.get(table, id);
      oldValue = rec.fields['Scraping aktiv'] === true;
      label = `Lead-Regeln.Scraping aktiv (${String(rec.fields['Regel'] ?? id)})`;
      if (oldValue === req.value) return { ok: true, changed: false, action: req.action, old: oldValue, new: req.value, logged: false };
      if (req.value && rec.fields['Aktiv'] !== true) return fail(409, 'rule_inactive');
      fields = { 'Scraping aktiv': req.value };
    }
  } catch (error) {
    return errorCode(error instanceof WriteError ? error.status : -1);
  }

  const newValue = req.value;
  const stamp = now.toISOString();
  const entry = (kurz: string, extra: Record<string, unknown> = {}) => ({
    Kurztext: kurz.slice(0, 250),
    Zeit: stamp,
    Stufe: 'info',
    Workflow: 'Voice Control (Dashboard)',
    Meldung: JSON.stringify({ wer: viewer, wann: stamp, was: label, alt: oldValue, neu: newValue, ...extra }),
    Erledigt: true,
    'Erledigt von': 'Voice Control',
  });
  const change = `${label} ${JSON.stringify(oldValue)} → ${JSON.stringify(newValue)}`;

  /** Schreibt den Wert. failed = Fehler; unclear = Zeitüberschreitung, und der Stand ließ sich nicht neu lesen. */
  const write = async (): Promise<{ failed: WriteError | null; unclear: boolean }> => {
    try {
      await w.patch(table, id, fields);
      return { failed: null, unclear: false };
    } catch (error) {
      const failed = error instanceof WriteError ? error : new WriteError(-1);
      if (failed.status !== 0) return { failed, unclear: false };
      // Zeitüberschreitung oder Netzfehler: die Änderung kann trotzdem angekommen sein. Neu lesen und danach entscheiden.
      try {
        const want = Object.values(fields)[0];
        const current = table === TABLES.config
          ? configValue(await w.configRows([req.action]), req.action)?.value
          : (await w.get(table, id)).fields[Object.keys(fields)[0]];
        // Airtable lässt ein Häkchen-Feld ohne Haken in der Antwort weg: fehlt es, gilt false.
        const arrived = typeof want === 'boolean' ? (current === true) === want : current === want;
        return { failed: arrived ? null : failed, unclear: false };
      } catch {
        return { failed, unclear: true };
      }
    }
  };
  const done = (logged: boolean): ControlResult => ({ ok: true, changed: true, action: req.action, old: oldValue, new: newValue, logged });

  /** Antwort nach einem gescheiterten Schreiben. */
  const failedResult = (failed: WriteError, unclear: boolean): ControlResult => (unclear ? fail(502, 'change_unclear') : errorCode(failed.status));
  /** Eintrag, der sagt, dass die Änderung nicht (sicher) steht. unclear = Zeitüberschreitung ohne lesbaren Stand. */
  const notDone = (unclear: boolean, grund: string) => entry(`Voice Control: ${unclear ? 'Ausführung unklar' : 'nicht ausgeführt'}: ${change}`, {
    ausgefuehrt: unclear ? null : false,
    grund,
  });
  const codeOf = (r: ControlResult): string => (r.ok ? '' : r.code);

  // Ausnahme Kill-Switch: Ausschalten des Wählbetriebs wird zuerst geschrieben und wartet nie auf das Fehler-Log.
  // Es gab dort nie eine Rücknahme; fehlt der Eintrag, bleibt der sichere Zustand stehen.
  if (req.action === 'dial_enabled') {
    const { failed, unclear } = await write();
    if (failed) {
      const result = failedResult(failed, unclear);
      // Der Kill-Switch hat nicht (sicher) gegriffen: das soll im Fehler-Log stehen. Scheitert der Eintrag, bleibt der Fehlercode.
      try {
        await w.log(notDone(unclear, codeOf(result)));
      } catch {
        // nichts weiter: die Antwort nennt den Fehler schon
      }
      return result;
    }
    try {
      await w.log(entry(`Voice Control: ${change}`));
    } catch {
      return done(false);
    }
    return done(true);
  }

  // #364: erst protokollieren, dann schreiben. Ohne Eintrag wird nichts geschrieben; so gibt es keine Rücknahme,
  // die den gleichen Wert einer anderen Person zurücksetzen könnte.
  try {
    await w.log(entry(`Voice Control: ${change}`));
  } catch (error) {
    // Zeitüberschreitung oder Netzfehler: Der Eintrag kann trotzdem angekommen sein. Dann stünde eine Änderung im
    // Fehler-Log, die es nicht gibt. Ein zweiter Eintrag stellt das richtig; mehr als ein Versuch ist nicht möglich.
    if (error instanceof WriteError && error.status === 0) {
      try {
        await w.log(notDone(false, 'log_failed_not_changed'));
      } catch {
        // nichts weiter: die Antwort nennt den Fehler schon
      }
    }
    return fail(502, 'log_failed_not_changed');
  }
  const { failed, unclear } = await write();
  if (!failed) return done(true);

  const result = failedResult(failed, unclear);
  try {
    // Der erste Eintrag nennt eine Änderung, die nicht (sicher) steht: ein zweiter Eintrag stellt das richtig.
    await w.log(notDone(unclear, codeOf(result)));
  } catch {
    // Auch der zweite Eintrag fehlt: Im Fehler-Log steht eine Änderung, die es (bei unklar: vielleicht) nicht gibt.
    return unclear ? result : fail(502, 'not_changed_log_stale');
  }
  return result;
}
