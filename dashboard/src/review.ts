// Leads in Prüfung freigeben oder ablehnen (#288, Schritt 2; ADR-0029, Entscheidungen 4 bis 6).
//
// Schreibt dieselben Felder wie der Weg über das Airtable-Interface samt Automationen (airtable/schema.md,
// „Leads in der Prüfung“): Freigeben = `Prüfung Entscheidung` „freigegeben“, `Eligibility Status` „eligible“ und
// `Wählbar` an; Ablehnen = `Prüfung Entscheidung` „abgelehnt“ und `Wählbar` aus. `blocked` setzt danach lead-core.
// `Prüfung am` und `Prüfung von` füllt Airtable selbst; `Prüfung von` nennt dabei das Konto des Schreib-Tokens.
// Die Person aus Cloudflare Access steht deshalb als Zeile in `Prüfung Notiz` und im Fehler-Log.
//
// Reihenfolge (ADR-0029, Entscheidung 8): lesen und prüfen, protokollieren, noch einmal lesen und prüfen, schreiben.
// Airtable kennt kein bedingtes Schreiben. Eine Freigabe kann einen Anruf auslösen; deshalb prüft der Worker
// zusätzlich den Datensatz aus der Antwort auf das Schreiben und nimmt die Freigabe zurück, wenn sich in der
// Zwischenzeit etwas geändert hat. Fail-closed: Was nicht eindeutig geprüft werden kann, wird nicht freigegeben.

import { isRecordId, TABLES, takeTurn } from './airtable.ts';
import { errorCode, fail, WriteError, writer, type ControlEnv, type ControlResult, type Rec, type ReviewRequest } from './control.ts';
import { SETTLED_STATUS } from './summary.ts';

export const COMPANIES_TABLE = 'tbl2TL3aK8ttn5hGe';
/** Abstand der Anfragen, wie beim Lesen: Eine Freigabe braucht bis zu sieben, erlaubt sind fünf je Sekunde und Base. */
const SPACING_MS = 350;

const str = (f: Rec['fields'], name: string): string => (typeof f[name] === 'string' ? (f[name] as string).trim() : '');
/** Prüfgründe so zerlegt, wie die Übersicht sie zeigt (toLead in airtable.ts). */
const reasonsOf = (f: Rec['fields']): string[] => str(f, 'Eligibility Gründe').split('\n').map((r) => r.trim()).filter(Boolean);
/** Zeitpunkt als Zahl; leer oder unlesbar ergibt null. */
const timeOf = (value: unknown): number | null => {
  const ms = typeof value === 'string' ? Date.parse(value) : NaN;
  return Number.isFinite(ms) ? ms : null;
};

/** Zeigt der Lead noch das, worüber die Person entschieden hat? Sonst deckte die Freigabe einen Grund, den niemand sah. */
const sameAsSeen = (f: Rec['fields'], seen: ReviewRequest['seen']): boolean =>
  JSON.stringify(reasonsOf(f)) === JSON.stringify(seen.reasons) && timeOf(f['Geprüft am']) === timeOf(seen.checkedAt);

/** Sperren, die eine Freigabe nie aufhebt. null = keine. */
function hardStop(f: Rec['fields']): string | null {
  if (f['DNC'] === true || str(f, 'Status') === 'dnc') return 'review_dnc';
  if (str(f, 'Eligibility Status') === 'blocked') return 'review_blocked';
  if (SETTLED_STATUS.has(str(f, 'Status'))) return 'review_settled';
  return null;
}

/** Darf diese Entscheidung jetzt geschrieben werden? 'done' = steht schon genau so da, sonst null oder ein Code. */
function check(f: Rec['fields'], req: ReviewRequest): string | null {
  const decision = str(f, 'Prüfung Entscheidung');
  const open = str(f, 'Eligibility Status') === 'needs_review';
  if (req.value === 'abgelehnt') {
    if (decision === 'abgelehnt' && f['Wählbar'] !== true) return 'done';
    return open ? null : 'review_not_open';
  }
  const stop = hardStop(f);
  if (stop) return stop;
  // Zweiter Klick nach einer gelungenen Freigabe
  if (decision === 'freigegeben' && str(f, 'Eligibility Status') === 'eligible' && f['Wählbar'] === true) return 'done';
  if (!open) return 'review_not_open';
  // Jemand hat inzwischen abgelehnt; blocked setzt lead-core erst beim nächsten Lauf.
  if (decision === 'abgelehnt') return 'review_decided';
  return sameAsSeen(f, req.seen) ? null : 'review_changed';
}

/** Firmen-DNC (airtable/schema.md, Regel 11) sperrt alle Leads der Firma. Ohne lesbare Firma keine Freigabe. */
async function companyStop(w: ReturnType<typeof writer>, f: Rec['fields']): Promise<string | null> {
  const ids = f['Firma (Datensatz)'];
  if (!Array.isArray(ids) || !ids.length || !ids.every(isRecordId)) return 'review_company_unclear';
  for (const id of ids) {
    try {
      if ((await w.get(COMPANIES_TABLE, id)).fields['DNC'] === true) return 'review_dnc';
    } catch (error) {
      if (error instanceof WriteError && error.status === 404) return 'review_company_unclear';
      throw error;
    }
  }
  return null;
}

/** Codes, nach denen die Liste im Browser veraltet ist: Der Worker liest die Übersicht dann beim nächsten Abruf neu. */
export const isStaleReview = (code: string): boolean => code.startsWith('review_') || ['change_unclear', 'record_not_found', 'not_changed_log_stale'].includes(code);

export async function runReview(
  req: ReviewRequest, env: ControlEnv, viewer: string, now: Date, doFetch: typeof fetch,
  sleep: (ms: number) => Promise<void> = (ms) => new Promise((r) => setTimeout(r, ms)),
): Promise<ControlResult> {
  if (!env.AIRTABLE_WRITE_TOKEN || !env.AIRTABLE_BASE_ID || !env.AIRTABLE_API_URL) return fail(503, 'not_configured');
  const w = writer(env, doFetch, () => takeTurn(SPACING_MS, sleep));
  const approve = req.value === 'freigegeben';
  const conflict = (code: string): ControlResult => fail(409, code);

  let lead: Rec;
  try {
    lead = await w.get(TABLES.leads, req.id);
    const stop = check(lead.fields, req) ?? (approve ? await companyStop(w, lead.fields) : null);
    if (stop === 'done') return { ok: true, changed: false, action: 'review', old: req.value, new: req.value, logged: false };
    if (stop) return conflict(stop);
  } catch (error) {
    return errorCode(error instanceof WriteError ? error.status : -1);
  }

  const oldValue = str(lead.fields, 'Prüfung Entscheidung');
  const stamp = now.toISOString();
  // Nur die Record-ID, kein Firmenname und keine Kontaktdaten (airtable/schema.md, Regel 17).
  const change = `Leads.Prüfung Entscheidung (${req.id}) ${JSON.stringify(oldValue)} → ${JSON.stringify(req.value)}`;
  const log = (kurz: string, extra: Record<string, unknown> = {}): Promise<void> => w.log({
    Kurztext: `Voice Control: ${kurz}`.slice(0, 250),
    Zeit: stamp,
    Stufe: 'info',
    Workflow: 'Voice Control (Dashboard)',
    Meldung: JSON.stringify({ wer: viewer, wann: stamp, was: `Leads.Prüfung Entscheidung (${req.id})`, alt: oldValue, neu: req.value, gruende: reasonsOf(lead.fields), ...extra }),
    'Lead-ID': req.id,
    Erledigt: true,
    'Erledigt von': 'Voice Control',
    ...(lead.fields['Testdaten'] === true ? { Testdaten: true } : {}),
  });
  /** Zweiter Eintrag: Die protokollierte Entscheidung steht nicht (sicher) am Lead. */
  const notDone = async (result: ControlResult, unclear = false): Promise<ControlResult> => {
    try {
      await log(`${unclear ? 'Ausführung unklar' : 'nicht ausgeführt'}: ${change}`, { ausgefuehrt: unclear ? null : false, grund: result.ok ? '' : result.code });
    } catch {
      return unclear ? result : fail(502, 'not_changed_log_stale');
    }
    return result;
  };

  try {
    await log(change);
  } catch (error) {
    // Nach einer Zeitüberschreitung kann der Eintrag trotzdem angekommen sein: richtigstellen, wie bei den Schaltern.
    if (error instanceof WriteError && error.status === 0) await notDone(fail(502, 'log_failed_not_changed'));
    return fail(502, 'log_failed_not_changed');
  }

  // Direkt vor dem Schreiben noch einmal lesen: Zwischen Prüfung und Protokoll kann sich der Lead geändert haben.
  let fresh: Rec;
  try {
    fresh = await w.get(TABLES.leads, req.id);
  } catch (error) {
    return notDone(errorCode(error instanceof WriteError ? error.status : -1));
  }
  const stop = check(fresh.fields, req);
  if (stop === 'done') {
    // Dieselbe Entscheidung kam inzwischen auf einem anderen Weg an (Doppelklick, zweite Person, Interface).
    const same = await notDone(conflict('already_decided'));
    return !same.ok && same.code === 'already_decided' ? { ok: true, changed: false, action: 'review', old: req.value, new: req.value, logged: false } : same;
  }
  if (stop) return notDone(conflict(stop));

  const noteWith = (existing: string, line: string): string => (existing ? `${line}\n${existing}` : line);
  const line = (what: string): string => `Voice Control, ${stamp}: ${what} (${viewer})`;
  const note = noteWith(str(fresh.fields, 'Prüfung Notiz'), line(req.value));
  const fields: Record<string, unknown> = approve
    ? { 'Prüfung Entscheidung': 'freigegeben', 'Eligibility Status': 'eligible', Wählbar: true, 'Prüfung Notiz': note }
    : { 'Prüfung Entscheidung': 'abgelehnt', Wählbar: false, 'Prüfung Notiz': note };

  /** Freigabe zurücknehmen: zurück in die Prüfung, nicht wählbar. Der nächste Lauf von lead-core rechnet neu. */
  const takeBack = async (): Promise<boolean> => {
    try {
      await w.patch(TABLES.leads, req.id, {
        'Prüfung Entscheidung': null, 'Eligibility Status': 'needs_review', Wählbar: false,
        'Prüfung Notiz': noteWith(note, line('Freigabe zurückgenommen')),
      });
      return true;
    } catch {
      return false;
    }
  };

  let written: Rec | null = null;
  try {
    const decidedAt = timeOf(fresh.fields['Prüfung am']);
    const checkedAt = timeOf(fresh.fields['Geprüft am']);
    if (approve && str(fresh.fields, 'Prüfung Entscheidung') === 'freigegeben' && (decidedAt === null || (checkedAt !== null && decidedAt <= checkedAt))) {
      // Eine ältere Freigabe steht noch da. Derselbe Wert ändert `Prüfung am` nicht, und lead-core hielte den neuen
      // Klick für alt (applyReviewDecision). Deshalb zuerst leeren; der Lead bleibt dabei in der Prüfung.
      await w.patch(TABLES.leads, req.id, { 'Prüfung Entscheidung': null });
    }
    written = await w.patch(TABLES.leads, req.id, fields);
  } catch (error) {
    const failed = error instanceof WriteError ? error : new WriteError(-1);
    if (failed.status !== 0) return notDone(errorCode(failed.status));
    // Zeitüberschreitung: Die Änderung kann angekommen sein. Neu lesen und danach entscheiden.
    try {
      written = await w.get(TABLES.leads, req.id);
    } catch {
      // Stand unbekannt: eine Freigabe sicherheitshalber zurücknehmen; eine Ablehnung schadet nicht.
      if (approve) await takeBack();
      return notDone(fail(502, 'change_unclear'), true);
    }
    // Airtable lässt ein Häkchen-Feld ohne Haken in der Antwort weg.
    const arrived = Object.entries(fields).every(([name, want]) => (typeof want === 'boolean' ? (written?.fields[name] === true) === want : name === 'Prüfung Notiz' || written?.fields[name] === want));
    if (!arrived) return notDone(errorCode(0));
  }

  if (approve) {
    // Die Antwort zeigt den Datensatz, wie er mit der Freigabe gespeichert wurde. Kam in der Zwischenzeit eine
    // Sperre oder ein Lauf von lead-core dazwischen, hätte die Freigabe sie überschrieben.
    const f = written?.fields;
    const approved = !!f && f['Prüfung Entscheidung'] === 'freigegeben' && f['Eligibility Status'] === 'eligible' && f['Wählbar'] === true;
    if (!f || !approved || hardStop(f) || !sameAsSeen(f, req.seen)) {
      const reverted = await takeBack();
      try {
        await log(`${reverted ? 'Freigabe zurückgenommen' : 'Freigabe nicht zurückgenommen, bitte prüfen'}: Leads (${req.id})`, { grund: 'review_changed', zurueckgenommen: reverted });
      } catch {
        // nichts weiter: die Antwort nennt den Fehler schon
      }
      return reverted ? conflict('review_taken_back') : fail(502, 'review_revert_failed');
    }
  }
  return { ok: true, changed: true, action: 'review', old: oldValue, new: req.value, logged: true };
}
