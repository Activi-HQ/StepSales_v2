// Kampagnen-Import aus Voice Control (#245): reicht eine Aufnahme-Datei an den n8n-Webhook „Kampagnen-Import“ weiter.
// Vertrag: docs/contracts/kampagnen-import.md. Prüfen und Schreiben macht n8n; hier stehen nur das Secret, wer
// auslöst (aus der Anmeldung, nie aus der Anfrage) und die Frage, ob ein Ausgang bekannt ist.

export interface ImportEnv {
  N8N_API_URL?: string;
  /** Secret: Wert der Credential „StepSales Kampagnen-Import Secret“ in n8n. */
  KAMPAGNEN_IMPORT_SECRET?: string;
  /** Secret, weil Adressen darin stehen: "a@example.com=Adel,b@example.com=Denis". */
  KAMPAGNEN_IMPORT_PERSONEN?: string;
}

/** `schreiben` fehlt = nur prüfen. `anlegen` schreibt nur eine neue Kampagne, `ergaenzen` nur Fehlendes an einer vorhandenen. */
export interface ImportRequest {
  datei: Record<string, unknown>;
  datei_name?: string;
  testdaten: boolean;
  schreiben?: 'anlegen' | 'ergaenzen';
}

export type ImportResult = { status: number; body: Record<string, unknown> & { ok: boolean } };

/** Die Datei darf 5 MB haben (Vertrag); etwas Platz für den Rest der Anfrage. */
export const IMPORT_MAX_BYTES = 5_500_000;
const TIMEOUT_MS = 90_000;
const PERSONS = ['Denis', 'Adel'];

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value);
const fail = (status: number, code: string): ImportResult => ({ status, body: { ok: false, code } });

export function parseImport(body: unknown): ImportRequest | null {
  if (!isObject(body) || !isObject(body.datei) || typeof body.testdaten !== 'boolean') return null;
  if (body.datei_name !== undefined && typeof body.datei_name !== 'string') return null;
  if (body.schreiben !== undefined && body.schreiben !== 'anlegen' && body.schreiben !== 'ergaenzen') return null;
  // Der Name dient nur dem Protokoll. Was der Vertrag nicht erlaubt (zum Beispiel Umlaute oder Klammern), wird ersetzt.
  const name = body.datei_name?.replace(/[^A-Za-z0-9._ -]/g, '_').slice(-120);
  return { datei: body.datei, ...(name ? { datei_name: name } : {}), testdaten: body.testdaten, ...(body.schreiben ? { schreiben: body.schreiben } : {}) };
}

/** Name für das Protokoll zur angemeldeten Adresse, sonst null. */
export function personOf(value: string | undefined, email: string): string | null {
  for (const entry of (value ?? '').split(',')) {
    const [address, name] = entry.split('=').map((part) => part.trim());
    if (address.toLowerCase() === email.toLowerCase() && PERSONS.includes(name)) return name;
  }
  return null;
}

export async function runImport(req: ImportRequest, env: ImportEnv, viewer: string, doFetch: typeof fetch): Promise<ImportResult> {
  if (!env.KAMPAGNEN_IMPORT_SECRET || !env.N8N_API_URL) return fail(503, 'not_configured');
  const person = personOf(env.KAMPAGNEN_IMPORT_PERSONEN, viewer);
  if (req.schreiben && !person) return fail(403, 'import_person_unknown');
  // Nach dem Absenden eines Schreiblaufs heißt „keine lesbare Antwort“: Ausgang unbekannt, nicht „nichts geschrieben“.
  const noAnswer = req.schreiben ? 'import_unclear' : 'import_unreachable';
  let response: Response;
  let answer: unknown;
  try {
    response = await doFetch(`${env.N8N_API_URL.replace(/\/+$/, '')}/webhook/stepsales-kampagnen-import`, {
      method: 'POST',
      redirect: 'manual', // das Secret nie an eine andere Adresse weitergeben
      signal: AbortSignal.timeout(TIMEOUT_MS),
      headers: { 'Content-Type': 'application/json', 'X-StepSales-Secret': env.KAMPAGNEN_IMPORT_SECRET },
      body: JSON.stringify({
        datei: req.datei,
        nur_pruefen: !req.schreiben,
        // Beim Prüfen immer „ergänzen“: Die Antwort zeigt dann auch für eine vorhandene Kampagne, was fehlt.
        bei_vorhandener_kampagne: req.schreiben === 'anlegen' ? 'nichts' : 'fehlendes_ergaenzen',
        ...(person ? { ausgeloest_von: person } : {}),
        ...(req.datei_name ? { datei_name: req.datei_name } : {}),
        testdaten: req.testdaten,
      }),
    });
    answer = await response.json().catch(() => null);
  } catch {
    return fail(502, noAnswer);
  }
  // Diese beiden kommen von n8n selbst, bevor der Workflow startet: Es ist sicher nichts geschrieben.
  if (response.status === 401 || response.status === 403) return fail(502, 'import_auth');
  if (response.status === 404) return fail(502, 'import_inactive');
  if (!isObject(answer) || typeof answer.ok !== 'boolean') return fail(502, noAnswer);
  // Ein ok, das nicht zum Auftrag passt, ist kein Erfolg.
  const mode = isObject(answer.data) ? answer.data.modus : undefined;
  if (answer.ok && mode !== (req.schreiben ? 'schreiben' : 'nur_pruefen')) return fail(502, noAnswer);
  return { status: response.status, body: { ...answer, ok: answer.ok } };
}
