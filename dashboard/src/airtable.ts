// Lesender Zugriff auf die Airtable-Base "StepSales".
//
// Airtable erlaubt 5 Anfragen pro Sekunde je Base, über alle Tokens zusammen.
// Wer das überschreitet, sperrt die Base 30 Sekunden lang, auch für den
// Dispatcher und die Agent-Tools (https://airtable.com/developers/web/api/rate-limits).
// Deshalb: alle Anfragen nacheinander, mit Mindestabstand, und nie ein
// automatischer Wiederholversuch.

import type { Call, Campaign, ErrorRow, Lead, Offer, Payment, Raw } from './types.ts';

/** Tabellen-IDs aus airtable/schema.md. Feldnamen sind Schnittstelle (ADR-0012). */
export const TABLES = {
  config: 'tblF7wK3OESuyDoFJ',
  packages: 'tblKplkdKcvxC3Lvy',
  leads: 'tblaT64e3mBSfULhx',
  calls: 'tblOX9jhoT5mr49jh',
  offers: 'tblysTSwcnTCjcd9p',
  payments: 'tbltUaSlEoArrQpgW',
  errors: 'tbl4Bi56YZstrhe6i',
  campaigns: 'tbl0U04ayfsMry4mc',
} as const;

/** Nur diese Config-Schlüssel verlassen die Abfrage; der Rest (Absender, Kalender …) wird verworfen. */
const CONFIG_KEYS = new Set([
  'dial_enabled', 'test_mode', 'timezone', 'call_days', 'call_window_start', 'call_window_end', 'sperrtage',
  'max_parallel_calls', 'max_parallel_hard_limit', 'max_attempts', 'max_call_seconds', 'retry_slots', 'anzeigenummer', 'livekit_api_key',
]);

const E164 = /^[+][1-9][0-9]{6,14}$/;
const PAGE_SIZE = 100;
const REQUEST_TIMEOUT_MS = 10_000;

/** Seitengrenzen je Tabelle (je 100 Datensätze). Wird eine erreicht, meldet das Dashboard "gekürzt". */
export const MAX_PAGES = { config: 2, leads: 20, calls: 20, offers: 10, payments: 10, errors: 1, campaigns: 1 } as const;

export class AirtableError extends Error {
  readonly status: number;
  readonly table: string;

  constructor(status: number, table: string, detail: string) {
    super(`Airtable ${status} (${table}): ${detail}`);
    this.name = 'AirtableError';
    this.status = status;
    this.table = table;
  }
}

type Fields = Record<string, unknown>;
interface AirtableRecord {
  id: string;
  fields: Fields;
}

export interface ClientOptions {
  token: string;
  baseId: string;
  apiUrl: string;
  /** Mindestabstand zwischen zwei Anfragen in Millisekunden. */
  spacingMs: number;
  fetchImpl?: typeof fetch;
  sleep?: (ms: number) => Promise<void>;
}

interface ListOptions {
  fields: string[];
  filterByFormula?: string;
  sort?: { field: string; direction: 'asc' | 'desc' }[];
  maxRecords?: number;
  maxPages: number;
}

export interface Client {
  list(table: string, label: string, options: ListOptions): Promise<{ records: AirtableRecord[]; truncated: boolean }>;
  readonly requests: number;
}

export function createClient(options: ClientOptions): Client {
  const doFetch = options.fetchImpl ?? fetch;
  const sleep = options.sleep ?? ((ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms)));
  let requests = 0;

  return {
    get requests() {
      return requests;
    },
    async list(table, label, { maxPages, ...query }) {
      const records: AirtableRecord[] = [];
      let offset: string | undefined;
      for (let page = 0; page < maxPages; page += 1) {
        if (requests > 0) await sleep(options.spacingMs);
        requests += 1;
        let response: Response;
        try {
          // POST …/listRecords ist der dokumentierte Weg für lange Formeln und Feldlisten.
          response = await doFetch(`${options.apiUrl}/v0/${options.baseId}/${table}/listRecords`, {
            method: 'POST',
            headers: { Authorization: `Bearer ${options.token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...query, pageSize: PAGE_SIZE, ...(offset ? { offset } : {}) }),
            signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
          });
        } catch (error) {
          throw new AirtableError(0, label, error instanceof Error ? error.name : 'Netzwerkfehler');
        }
        if (!response.ok) {
          // Der Antworttext kann Feldnamen oder Formeln enthalten, aber kein Token; trotzdem nur den Fehlertyp weitergeben.
          let type = '';
          try {
            const body = (await response.json()) as { error?: { type?: string } | string };
            type = typeof body.error === 'string' ? body.error : body.error?.type ?? '';
          } catch {
            // Antwort war kein JSON: der Status reicht.
          }
          throw new AirtableError(response.status, label, type || response.statusText);
        }
        const body = (await response.json()) as { records?: AirtableRecord[]; offset?: string };
        records.push(...(body.records ?? []));
        offset = body.offset;
        if (!offset) return { records, truncated: false };
      }
      return { records, truncated: true };
    },
  };
}

// Airtable lässt leere Felder weg: ein fehlendes Feld ist "", 0 oder false.
const text = (f: Fields, name: string): string => (typeof f[name] === 'string' ? (f[name] as string) : '');
const num = (f: Fields, name: string): number => (typeof f[name] === 'number' && Number.isFinite(f[name]) ? (f[name] as number) : 0);
const flag = (f: Fields, name: string): boolean => f[name] === true;
const date = (f: Fields, name: string): string | null => (typeof f[name] === 'string' && f[name] ? (f[name] as string) : null);

export function toLead({ id, fields: f }: AirtableRecord): Lead {
  return {
    id,
    firma: text(f, 'Firma'),
    status: text(f, 'Status'),
    nextStep: text(f, 'Nächster Schritt'),
    callbackAt: date(f, 'Rückruf am'),
    dialable: flag(f, 'Wählbar'),
    dnc: flag(f, 'DNC'),
    // Die Nummer selbst wird nicht behalten, nur ob sie wählbar ist (wie im Dispatcher).
    hasPhone: E164.test(text(f, 'Telefon').replace(/[^0-9+]/g, '')),
    eligibility: text(f, 'Eligibility Status'),
    attempts: num(f, 'Versuche'),
    lastAttempt: date(f, 'Letzter Versuch'),
    nextAttempt: date(f, 'Nächster Versuch'),
    reservedUntil: date(f, 'Reserviert bis'),
    slot: Number.isInteger(f.Slot) ? (f.Slot as number) : null,
    note: text(f, 'Fehlernotiz'),
    test: flag(f, 'Testdaten'),
    campaign: Array.isArray(f.Kampagne) && typeof f.Kampagne[0] === 'string' ? (f.Kampagne[0] as string) : null,
    eligibilityReasons: text(f, 'Eligibility Gründe').split('\n').map((r) => r.trim()).filter(Boolean),
    checkedAt: date(f, 'Geprüft am'),
    reviewDecision: text(f, 'Prüfung Entscheidung'),
  };
}

export const toCampaign = ({ id, fields: f }: AirtableRecord): Campaign => ({
  id, status: text(f, 'Status'), start: date(f, 'Start'), end: date(f, 'Ende'), legalBasis: text(f, 'Rechtsgrundlage'),
});

export const toCall = ({ id, fields: f }: AirtableRecord): Call => ({
  id, start: date(f, 'Start'), outcome: text(f, 'Ergebnis'), agent: text(f, 'Agent'), test: flag(f, 'Testdaten'),
});

export const toOffer = ({ id, fields: f }: AirtableRecord): Offer => ({
  id, status: text(f, 'Status'), finalPrice: num(f, 'Endpreis'), validUntil: date(f, 'Gültig bis'), test: flag(f, 'Testdaten'),
});

export const toPayment = ({ id, fields: f }: AirtableRecord): Payment => ({
  id, status: text(f, 'Status'), expected: num(f, 'Betrag erwartet'), received: num(f, 'Betrag erhalten'), test: flag(f, 'Testdaten'),
});

export const toErrorRow = ({ id, fields: f }: AirtableRecord): ErrorRow => ({
  id,
  time: date(f, 'Zeit'),
  level: text(f, 'Stufe'),
  source: text(f, 'Quelle'),
  workflow: text(f, 'Workflow'),
  short: text(f, 'Kurztext'),
  message: text(f, 'Meldung').slice(0, 500),
  leadId: text(f, 'Lead-ID'),
  callId: text(f, 'Call-ID'),
  alertSent: flag(f, 'Alert gesendet'),
  test: flag(f, 'Testdaten'),
});

/** Liest alles, was das Dashboard braucht: im Normalfall acht Anfragen. */
export async function loadRaw(client: Client, now: Date): Promise<Raw> {
  const truncated: string[] = [];
  const all = async (table: string, label: string, options: ListOptions): Promise<AirtableRecord[]> => {
    const result = await client.list(table, label, options);
    if (result.truncated) truncated.push(label);
    return result.records;
  };

  const config: Record<string, string> = {};
  for (const { fields } of await all(TABLES.config, 'Config', { fields: ['Schlüssel', 'Wert'], maxPages: MAX_PAGES.config })) {
    const key = text(fields, 'Schlüssel');
    if (CONFIG_KEYS.has(key)) config[key] = text(fields, 'Wert').trim();
  }

  const placeholders = await client.list(TABLES.packages, 'Pakete', {
    fields: ['Platzhalter'], filterByFormula: 'AND({Aktiv}, {Platzhalter})', maxRecords: 1, maxPages: 1,
  });

  const leads = await all(TABLES.leads, 'Leads', {
    fields: [
      'Firma', 'Status', 'Nächster Schritt', 'Rückruf am', 'Wählbar', 'DNC', 'Telefon', 'Eligibility Status', 'Versuche',
      'Letzter Versuch', 'Nächster Versuch', 'Reserviert bis', 'Slot', 'Fehlernotiz', 'Testdaten', 'Kampagne',
      'Eligibility Gründe', 'Geprüft am', 'Prüfung Entscheidung',
    ],
    maxPages: MAX_PAGES.leads,
  });
  const calls = await all(TABLES.calls, 'Anrufe', {
    fields: ['Start', 'Ergebnis', 'Agent', 'Testdaten'],
    // Ein Tag Puffer, die genaue Tagesgrenze zieht die Auswertung in der Zeitzone aus Config.
    filterByFormula: "IS_AFTER({Start}, DATEADD(NOW(), -8, 'days'))",
    maxPages: MAX_PAGES.calls,
  });
  const offers = await all(TABLES.offers, 'Angebote', { fields: ['Status', 'Endpreis', 'Gültig bis', 'Testdaten'], maxPages: MAX_PAGES.offers });
  const payments = await all(TABLES.payments, 'Zahlungen', {
    fields: ['Status', 'Betrag erwartet', 'Betrag erhalten', 'Testdaten'], maxPages: MAX_PAGES.payments,
  });
  const errors = await all(TABLES.errors, 'Fehler-Log', {
    fields: ['Kurztext', 'Zeit', 'Stufe', 'Quelle', 'Workflow', 'Meldung', 'Lead-ID', 'Call-ID', 'Alert gesendet', 'Testdaten'],
    filterByFormula: 'NOT({Erledigt})',
    sort: [{ field: 'Zeit', direction: 'desc' }],
    maxPages: MAX_PAGES.errors,
  });

  const campaigns = await all(TABLES.campaigns, 'Kampagnen', {
    fields: ['Status', 'Start', 'Ende', 'Rechtsgrundlage'],
    filterByFormula: "OR({Status}='Aktiv', {Status}='Test')",
    maxPages: MAX_PAGES.campaigns,
  });

  return {
    fetchedAt: now.toISOString(),
    config,
    leads: leads.map(toLead),
    calls: calls.map(toCall),
    offers: offers.map(toOffer),
    payments: payments.map(toPayment),
    errors: errors.map(toErrorRow),
    campaigns: campaigns.map(toCampaign),
    placeholderPackage: placeholders.records.length > 0,
    truncated,
  };
}
