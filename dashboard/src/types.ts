// Datentypen des Dashboards. Die Datensätze sind bereits auf das reduziert,
// was die Auswertung braucht: keine Telefonnummern, keine E-Mail-Adressen.

export type Scope = 'all' | 'real' | 'test';
export type Lang = 'de' | 'en' | 'bs';

/** Gründe als Codes; die Oberfläche übersetzt sie (public/i18n.js, Schlüssel reason.* und testonly.*). */
export type ReasonCode = 'dial_enabled_missing' | 'kill_switch' | 'livekit_key' | 'no_call_day' | 'blocked_day' | 'outside_hours' | 'ready';
export type TestOnlyReason = 'test_mode' | 'placeholder_package' | 'no_caller_id';

export interface Lead {
  id: string;
  firma: string;
  status: string;
  nextStep: string;
  callbackAt: string | null;
  dialable: boolean;
  dnc: boolean;
  hasPhone: boolean;
  eligibility: string;
  attempts: number;
  lastAttempt: string | null;
  nextAttempt: string | null;
  reservedUntil: string | null;
  /** Index in Config.retry_slots; null = an kein Zeitfenster gebunden. */
  slot: number | null;
  note: string;
  test: boolean;
  /** Record-ID aus Leads.Kampagne; null = keine Kampagne, wird nicht gewählt (#212). */
  campaign: string | null;
  /** Codes aus Leads.Eligibility Gründe, einer je Zeile (#288). */
  eligibilityReasons: string[];
  /** Leads.Geprüft am: letzter Lauf von „Leads aus Firmen“ für diesen Lead. */
  checkedAt: string | null;
  /** Leads.Prüfung Entscheidung: '' | freigegeben | abgelehnt (#288). */
  reviewDecision: string;
}

/** Kampagne, soweit der Dispatcher sie zum Wählen prüft (#212). */
export interface Campaign {
  id: string;
  status: string;
  start: string | null;
  end: string | null;
  legalBasis: string;
}

export interface Call {
  id: string;
  start: string | null;
  outcome: string;
  agent: string;
  test: boolean;
}

export interface Offer {
  id: string;
  status: string;
  finalPrice: number;
  validUntil: string | null;
  test: boolean;
}

export interface Payment {
  id: string;
  status: string;
  expected: number;
  received: number;
  test: boolean;
}

export interface ErrorRow {
  id: string;
  time: string | null;
  level: string;
  source: string;
  workflow: string;
  short: string;
  message: string;
  leadId: string;
  callId: string;
  alertSent: boolean;
  test: boolean;
}

export interface Raw {
  fetchedAt: string;
  config: Record<string, string>;
  leads: Lead[];
  calls: Call[];
  offers: Offer[];
  payments: Payment[];
  errors: ErrorRow[];
  /** Kampagnen im Status Aktiv oder Test. */
  campaigns: Campaign[];
  /** Es gibt ein aktives Paket mit Platzhalter = an (sperrt den Echtbetrieb, Schema-Regel 3). */
  placeholderPackage: boolean;
  /** Tabellen, bei denen die Seitengrenze erreicht wurde: Zahlen sind dann Untergrenzen. */
  truncated: string[];
}

export interface CallStats {
  total: number;
  answered: number;
  notReached: number;
  failed: number;
  running: number;
  stuck: number;
  /** Anteil an den Anrufen mit Ergebnis; null, wenn es noch keinen gibt. */
  answerRate: number | null;
  failRate: number | null;
}

export interface Summary {
  scope: Scope;
  generatedAt: string;
  dataAt: string;
  mode: {
    state: 'stopped' | 'config_error' | 'outside_window' | 'ready' | 'unknown';
    reasonCode: ReasonCode;
    dialEnabled: boolean | null;
    /** Der Dispatcher wählt nur Testdaten-Leads; Gründe in testOnlyReasons. */
    testOnly: boolean;
    testOnlyReasons: TestOnlyReason[];
    timezone: string;
    callDays: number[];
    windowStart: string;
    windowEnd: string;
  };
  /** configured = wirksame Leitungszahl (Wunsch `requested`, gedeckelt durch `hardLimit`). */
  lines: { configured: number; requested: number; hardLimit: number; busy: number; free: number };
  calls: {
    today: CallStats;
    last7: CallStats;
    perDay: { date: string; total: number; answered: number; failed: number }[];
    outcomes: { key: string; count: number }[];
  };
  queue: {
    dialableNow: number;
    waiting: number;
    callbacksDue: number;
    callbacksOverdue: number;
    callbacksScheduled: number;
    callbacksBlocked: number;
    secondCalls: number;
    maxAttempts: number;
  };
  review: {
    count: number;
    items: { id: string; firma: string; status: string; note: string; lastAttempt: string | null; attempts: number; test: boolean }[];
  };
  /** Leads mit Eligibility Status = needs_review: ein Mensch gibt frei oder lehnt ab (#288, ADR-0029). */
  inReview: {
    count: number;
    items: { id: string; firma: string; reasons: string[]; checkedAt: string | null; test: boolean }[];
  };
  pipeline: { status: string; count: number }[];
  offers: {
    byStatus: { status: string; count: number }[];
    openCount: number;
    openValue: number;
    expiringSoon: number;
    overdueOpen: number;
  };
  payments: {
    byStatus: { status: string; count: number }[];
    pendingAmount: number;
    paidAmount: number;
    mismatch: number;
    failed: number;
  };
  onboarding: { paid: number; pending: number; fulfilled: number };
  errors: {
    open: { critical: number; error: number; warn: number; info: number };
    items: Omit<ErrorRow, 'test'>[];
  };
  truncated: string[];
}
