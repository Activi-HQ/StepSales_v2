// Vergleichstest (#524, M21): „jetzt wählbar“ und „Wählbereit“ des Dashboards gegen den Code des Dispatchers.
//
// Der Test liest n8n/workflows/src/dispatcher.ts, nimmt den JavaScript-Code der Nodes „Gate“ und „Select calls“
// heraus und führt ihn aus, mit luxon wie in n8n und mit nachgestellten Abfragen. Dasselbe Szenario geht als
// Airtable-Datensätze durch toLead, toCampaign und toCall in buildSummary. Verglichen wird die Zahl der Leads, die
// der Dispatcher in diesem Lauf wählen würde, mit queue.dialableNow (0, wenn der Wählbetrieb nicht „ready“ ist).
//
// Zwei Dinge stehen im Dispatcher nicht als Code, der sich ausführen ließe; sie sind hier nachgestellt und mit
// einer Prüfung am Quelltext festgehalten, damit eine Änderung dort diesen Test bricht:
// - der Takt (Cron des Triggers): `cronRuns`
// - die Airtable-Formel von „Find eligible leads“: `matchesFormula`
//
// Alle Daten sind fiktiv (TEST-Firmen, erfundene Nummern). Leitungen sind reichlich (20), keine Kampagne hat einen
// Anteil Leitungen über 0: die Aufteilung der Leitungen spiegelt das Dashboard nicht (Kopf von src/summary.ts).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { DateTime, Settings } from 'luxon';

import { phoneGroups, toCall, toCampaign, toLead } from '../src/airtable.ts';
import { buildSummary, DISPATCHER_SCHEDULE, RECENT_PHONE_HOURS } from '../src/summary.ts';
import type { Raw } from '../src/types.ts';

const SOURCE = readFileSync(new URL('../../n8n/workflows/src/dispatcher.ts', import.meta.url), 'utf8').replace(/\r\n/g, '\n');

/** JavaScript eines Code-Nodes, so wie n8n es bekommt (Template-Literal ausgewertet). */
function nodeCode(name: string): string {
  const at = SOURCE.indexOf(`name: '${name}'`);
  assert.ok(at >= 0, `Node ${name} fehlt im Dispatcher`);
  const start = SOURCE.indexOf('jsCode: `', at);
  assert.ok(start >= 0, `Node ${name} hat keinen Code`);
  let end = start + 9;
  while (SOURCE[end] !== '`') end += SOURCE[end] === '\\' ? 2 : 1;
  const body = SOURCE.slice(start + 9, end);
  assert.ok(!body.includes('${'), `Node ${name}: Platzhalter im Code kann der Test nicht auswerten`);
  return new Function(`return \`${body}\`;`)() as string;
}

type Row = { id: string; [field: string]: unknown };
type Items = Record<string, Row[]>;

/** Führt den Code eines Nodes aus. `$('Name')` liefert die Datensätze der nachgestellten Abfrage. */
function runNode(code: string, items: Items): Row[] {
  const $ = (name: string) => {
    assert.ok(name in items, `Abfrage „${name}“ ist im Test nicht nachgestellt`);
    const all = items[name].map((json) => ({ json }));
    return { all: () => all, first: () => all[0] };
  };
  const out = new Function('$', 'DateTime', code)($, DateTime) as { json: Row }[];
  return out.map((item) => item.json);
}

const GATE = nodeCode('Gate');
const LEAD_FILTER = nodeCode('Lead filter');
const SELECT = nodeCode('Select calls');

// ---- Am Quelltext festgehalten: Takt und Formel ----

/** Läuft der Trigger zu dieser Zeit? Gelesen aus dem Cron im Quelltext (Minuten: jede zweite, hier ohne Belang). */
function cronRuns(now: Date): boolean {
  const cron = SOURCE.match(/field: 'cronExpression', expression: '([^']+)'/)?.[1] ?? '';
  const m = cron.match(/^\*\/2 (\d+)-(\d+) \* \* (\d)-(\d)$/);
  assert.ok(m, `Cron des Dispatchers hat eine neue Form: ${cron}. cronRuns und DISPATCHER_SCHEDULE anpassen.`);
  // n8n rechnet den Cron in der Zeitzone der Instanz; der Hinweis im Workflow nennt Europe/Berlin.
  const local = DateTime.fromJSDate(now).setZone('Europe/Berlin');
  return local.hour >= Number(m[1]) && local.hour <= Number(m[2]) && local.weekday >= Number(m[3]) && local.weekday <= Number(m[4]);
}

const FORMULA = "AND({Wählbar}, NOT({DNC}), {Telefon}!='', {Kampagne}!='', {{ $('Lead filter').first().json.campaign }}, OR({Testdaten}, {Eligibility Status}='eligible'), NOT(OR({Status}='paid', {Status}='onboarding_pending', {Status}='fulfilled', {Status}='closed_lost', {Status}='no_fit', {Status}='dnc')), OR({Versuche}=BLANK(), {Versuche}<{{ $('Gate').first().json.max_attempts }}), OR({Nächster Versuch}=BLANK(), IS_BEFORE({Nächster Versuch}, NOW())), OR({Reserviert bis}=BLANK(), IS_BEFORE({Reserviert bis}, NOW())){{ $('Gate').first().json.test_only ? ', {Testdaten}' : '' }}";
const NO_DIAL = ['paid', 'onboarding_pending', 'fulfilled', 'closed_lost', 'no_fit', 'dnc'];

/** Die Formel von „Find eligible leads“ in JavaScript. `names` = Kampagnen aus „Lead filter“. */
function matchesFormula(f: Record<string, any>, gate: Row, names: string[], campaignName: string, nowMs: number): boolean {
  const before = (v: unknown) => !v || Date.parse(String(v)) < nowMs;
  return f['Wählbar'] === true && f.DNC !== true && !!f.Telefon && !!campaignName && names.includes(campaignName)
    && (f.Testdaten === true || f['Eligibility Status'] === 'eligible') && !NO_DIAL.includes(f.Status)
    && (f.Versuche === undefined || f.Versuche < (gate.max_attempts as number))
    && before(f['Nächster Versuch']) && before(f['Reserviert bis']) && (!gate.test_only || f.Testdaten === true);
}

test('der Test kennt Takt, Formeln und Abfragen des Dispatchers (sonst hier und in summary.ts nachziehen)', () => {
  assert.ok(SOURCE.includes(`expression: '${DISPATCHER_SCHEDULE.cron}'`), 'Cron des Dispatchers weicht von DISPATCHER_SCHEDULE ab');
  assert.ok(SOURCE.includes('Alle 2 Min. (Europe/Berlin)'), 'Zeitzone des Takts steht nicht mehr im Hinweis des Workflows');
  assert.equal(DISPATCHER_SCHEDULE.timezone, 'Europe/Berlin');
  assert.ok(cronRuns(new Date('2026-12-01T09:00:00.000Z')));
  assert.ok(SOURCE.includes(`filterByFormula: expr("${FORMULA})"),\n      sort: { property: [{ field: 'Anzeigen-Datum'`), 'Formel von „Find eligible leads“ hat sich geändert');
  assert.ok(SOURCE.includes(`filterByFormula: expr("${FORMULA}, OR(AND({Nächster Schritt}='callback_agreed', {Rückruf am}!=''), {Status}='second_call_scheduled'))")`), 'Formel von „Find priority leads“ hat sich geändert');
  assert.ok(SOURCE.includes(`filterByFormula: "OR(IS_AFTER({Reserviert bis}, NOW()), IS_AFTER({Letzter Versuch}, DATEADD(NOW(), -${RECENT_PHONE_HOURS}, 'hours')))"`), 'Abfrage „Find active calls“ hat sich geändert');
  assert.ok(SOURCE.includes(`filterByFormula: "AND({Kampagne}!='', IS_AFTER({Start}, DATEADD(NOW(), -2, 'days')))"`), 'Abfrage „Find calls today“ hat sich geändert');
  assert.ok(SOURCE.includes(`filterByFormula: "OR({DNC}, {Status}='dnc')"`), 'Abfrage „Find blocked leads“ hat sich geändert');
  assert.ok(SOURCE.includes("table: T_FIRMEN, returnAll: true, filterByFormula: '{DNC}'"), 'Abfrage „Find blocked companies“ hat sich geändert');
});

// ---- Szenario ----

interface Scenario {
  name: string;
  now?: string;
  config?: Record<string, string | undefined>;
  campaigns?: Record<string, unknown>[];
  leads: Record<string, unknown>[];
  calls?: Record<string, unknown>[];
  offerable?: boolean;
  /** Datensätze der Tabelle `Firmen` (nur für den Test der bekannten Abweichung). */
  companies?: Record<string, unknown>[];
  /** false = die Kampagnen haben keinen Leitfaden (nur für den Test der bekannten Abweichung). */
  guides?: boolean;
}

// Dienstag, 2026-12-01, 10:00 Uhr in Berlin.
const NOW = '2026-12-01T09:00:00.000Z';
const CONFIG: Record<string, string> = {
  dial_enabled: 'true', test_mode: 'false', timezone: 'Europe/Berlin', call_days: '1,2,3,4,5', call_window_start: '09:00', call_window_end: '17:00',
  max_parallel_calls: '20', max_parallel_hard_limit: '20', max_attempts: '12', max_call_seconds: '600',
  retry_slots: '09:00-11:30,13:00-15:00,15:00-16:45', anzeigenummer: '+4930000000000', livekit_api_key: 'APITESTKEY0001',
};
const K1 = 'recTESTKAMPAGNE01';
const K2 = 'recTESTKAMPAGNE02';
const F1 = 'recTESTFIRMA00001';
const F2 = 'recTESTFIRMA00002';
const campaign = (over: Record<string, unknown> = {}): Record<string, unknown> => ({
  id: K1, Kampagne: 'TEST Kampagne Eins', 'Kampagnen-ID': 'TEST_K1', Produkt: 'TEST Produkt', Status: 'Aktiv', Start: '2026-11-01',
  Rechtsgrundlage: 'uwg7_b2b_presumed_consent_job_ad', ...over,
});
let seq = 0;
/** Fiktive Nummer im Berliner Netz; jede anders, außer der Test setzt sie selbst. */
const phone = (n: number) => `+49301000${String(n).padStart(4, '0')}`;
const lead = (over: Record<string, unknown> = {}): Record<string, unknown> => {
  seq += 1;
  const number = over.Telefon === undefined ? phone(seq) : String(over.Telefon);
  return {
    id: `recTESTLEAD${String(seq).padStart(6, '0')}`, Firma: `TEST Firma ${seq}`, Status: 'new', 'Wählbar': true, Telefon: number,
    // In Airtable ein eigenes Feld mit der Nummer in E.164.
    'Telefon normalisiert': number.replace(/\(0\)/g, '').replace(/[^0-9+]/g, ''),
    'Eligibility Status': 'eligible', Kampagne: [K1], ...over,
  };
};
const at = (minutes: number, from = NOW) => new Date(Date.parse(from) + minutes * 60_000).toISOString();

/** Zahl der Leads, die der Dispatcher in diesem Lauf wählt; 0, wenn der Lauf vorher endet. */
function dispatcherPicks(s: Scenario): number {
  const now = new Date(s.now ?? NOW);
  const nowMs = now.getTime();
  if (!cronRuns(now)) return 0;
  const config = Object.entries({ ...CONFIG, ...s.config }).filter(([, v]) => v !== undefined)
    .map(([k, v], i) => ({ id: `recCFG${i}`, 'Schlüssel': k, Wert: v }));
  const campaigns = (s.campaigns ?? [campaign()]) as Row[];
  const leads = s.leads as Row[];
  const channels: Row[] = s.offerable === false ? [] : [{
    id: 'recTESTKANAL00001', Kanal: 'TEST Kanal', Art: 'Jobbörse', 'Laufzeit Tage': 30,
    'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990, 'Max Rabatt %': 5,
  }];
  const items: Items = {
    'Load config': config,
    'Find offerable channels': channels,
    'Find campaigns': campaigns,
  };
  Settings.now = () => nowMs;
  try {
    let gate: Row[];
    try {
      gate = runNode(GATE, items);
    } catch {
      return 0; // Fehler im „Gate“: der Lauf endet, Fehler-Stopp schaltet das Wählen ab
    }
    if (gate.length === 0) return 0;
    items.Gate = gate;
    const filter = runNode(LEAD_FILTER, items)[0];
    const names = campaigns.filter((c) => c.Status === 'Aktiv' || c.Status === 'Test').map((c) => String(c.Kampagne ?? '')).filter((n) => n.trim());
    assert.equal(filter.campaigns, new Set(names).size, 'Kampagnen im „Lead filter“');
    const nameOf = (l: Row) => String(campaigns.find((c) => c.id === (l.Kampagne as string[] | undefined)?.[0])?.Kampagne ?? '');
    const eligible = leads.filter((l) => matchesFormula(l, gate[0], names, nameOf(l), nowMs));
    items['Find eligible leads'] = eligible;
    items['Find more leads'] = []; // läuft erst ab 50 Leads („Refill filter“)
    items['Find priority leads'] = eligible.filter((l) => (l['Nächster Schritt'] === 'callback_agreed' && !!l['Rückruf am']) || l.Status === 'second_call_scheduled');
    items['Find active calls'] = leads.filter((l) => Date.parse(String(l['Reserviert bis'] ?? '')) > nowMs
      || Date.parse(String(l['Letzter Versuch'] ?? '')) > nowMs - RECENT_PHONE_HOURS * 3_600_000);
    items['Find due appointments'] = [];
    // Sperrwunsch für die ganze Firma (#687). summary.ts spiegelt nur den Teil aus gesperrten Leads (#787).
    items['Find blocked leads'] = leads.filter((l) => l.DNC === true || l.Status === 'dnc');
    items['Find blocked companies'] = ((s.companies ?? []) as Row[]).filter((f) => f.DNC === true);
    items['Find actions'] = [];
    // Angebot im JSON (#460): geht nur an die Agentin mit, entscheidet nicht, welcher Lead gewählt wird.
    items['Find channels'] = channels;
    items['Find guides'] = s.guides === false ? [] : campaigns.map((c, i) => ({
      id: `recTESTLEITFADEN${i}`, Kampagne: [c.id], Status: c.Status === 'Test' ? 'Test' : 'Aktiv', Einsatz: 'standard', Version: '1.0',
      Leitfaden: 'TEST Leitfaden', Ziel: 'TEST Ziel', Einstieg: 'TEST Einstieg', Positionierung: 'TEST Positionierung',
    }));
    items['Find calls today'] = ((s.calls ?? []) as Row[]).filter((c) => Array.isArray(c.Kampagne) && Date.parse(String(c.Start)) > nowMs - 2 * 86_400_000);
    return runNode(SELECT, items).length;
  } finally {
    Settings.now = () => Date.now();
  }
}

/** Dasselbe Szenario durch den Abruf und die Auswertung des Dashboards. */
function dashboard(s: Scenario) {
  const now = new Date(s.now ?? NOW);
  const group = phoneGroups();
  const record = ({ id, ...fields }: Record<string, unknown>) => ({ id: String(id), fields });
  const config: Record<string, string> = {};
  for (const [k, v] of Object.entries({ ...CONFIG, ...s.config })) if (v !== undefined) config[k] = v;
  const raw: Raw = {
    fetchedAt: now.toISOString(), config,
    leads: s.leads.map((l) => toLead(record(l), group)),
    calls: (s.calls ?? []).map((c) => toCall(record(c))),
    offers: [], payments: [], errors: [],
    campaigns: (s.campaigns ?? [campaign()]).map((c) => toCampaign(record(c))),
    noOfferableChannel: s.offerable === false, truncated: [],
  };
  return buildSummary(raw, now, 'all');
}

const dashboardPicks = (s: Scenario): number => {
  const summary = dashboard(s);
  return summary.mode.state === 'ready' ? summary.queue.dialableNow : 0;
};

const call = (over: Record<string, unknown> = {}): Record<string, unknown> => ({ id: `recTESTCALL${String(++seq).padStart(6, '0')}`, Start: at(-30), Ergebnis: 'no_answer', Kampagne: [K1], ...over });

/** [Szenario, erwartete Zahl]. Die erwartete Zahl hält zusätzlich fest, dass der Test das Richtige stellt. */
const SCENARIOS: [Scenario, number][] = [
  [{ name: 'drei fällige Leads', leads: [lead(), lead(), lead()] }, 3],
  [{ name: 'Lead-Zustände, die nie gewählt werden', leads: [lead({ 'Wählbar': false }), lead({ DNC: true }), lead({ Status: 'closed_lost' }), lead({ Status: 'dnc' }), lead({ Versuche: 12 }), lead({ 'Eligibility Status': 'needs_review' }), lead({ Kampagne: undefined }), lead()] }, 1],
  [{ name: 'später geplant, reserviert, Zweittermin ohne Termin', leads: [lead({ 'Nächster Versuch': at(60) }), lead({ 'Reserviert bis': at(10) }), lead({ Status: 'second_call_scheduled' }), lead({ 'Nächster Versuch': at(-5), Versuche: 2 })] }, 1],
  [{ name: 'Nummern: Ausland, Sondernummer, leer, Schreibweise mit (0)', leads: [lead({ Telefon: '+41440000001' }), lead({ Telefon: '+4918050000001' }), lead({ Telefon: '' }), lead({ Telefon: '+49 (0)30 1000 9001' })] }, 1],
  [{ name: 'Zeitfenster (Slot) und Rückruf außerhalb des Zeitfensters', leads: [lead({ Slot: 0 }), lead({ Slot: 1 }), lead({ Slot: 1, 'Nächster Schritt': 'callback_agreed', 'Rückruf am': at(-5) })] }, 2],
  // Tageslimit (M21)
  [{ name: 'Tageslimit erreicht', campaigns: [campaign({ 'Tageslimit Anrufe': 2 })], leads: [lead(), lead()], calls: [call(), call({ Ergebnis: undefined, Start: at(-5) })] }, 0],
  [{ name: 'Tageslimit: noch zwei frei bei vier Leads', campaigns: [campaign({ 'Tageslimit Anrufe': 3 })], leads: [lead(), lead(), lead(), lead()], calls: [call()] }, 2],
  [{ name: 'Tageslimit: Anrufe von gestern und anderer Kampagnen zählen nicht', campaigns: [campaign({ 'Tageslimit Anrufe': 1 })], leads: [lead(), lead()], calls: [call({ Start: at(-24 * 60) }), call({ Kampagne: [K2] }), call({ Kampagne: undefined })] }, 1],
  [{ name: 'Tageslimit 0', campaigns: [campaign({ 'Tageslimit Anrufe': 0 })], leads: [lead()] }, 0],
  [{ name: 'Tageslimit je Kampagne getrennt', campaigns: [campaign({ 'Tageslimit Anrufe': 1 }), campaign({ id: K2, Kampagne: 'TEST Kampagne Zwei', 'Kampagnen-ID': 'TEST_K2' })], leads: [lead(), lead(), lead({ Kampagne: [K2] }), lead({ Kampagne: [K2] })] }, 3],
  [{ name: 'Tagesgrenze in Config.timezone: Anruf kurz nach Mitternacht Berliner Zeit zählt heute', campaigns: [campaign({ 'Tageslimit Anrufe': 1 })], leads: [lead()], calls: [call({ Start: '2026-11-30T23:30:00.000Z' })] }, 0],
  // Pflichtangaben (M21)
  [{ name: 'Produkt fehlt', campaigns: [campaign({ Produkt: undefined })], leads: [lead()] }, 0],
  [{ name: 'Kampagnen-ID im falschen Format', campaigns: [campaign({ 'Kampagnen-ID': 'test-k1' })], leads: [lead()] }, 0],
  [{ name: 'Ziel zu lang', campaigns: [campaign({ Ziel: 'x'.repeat(601) })], leads: [lead()] }, 0],
  [{ name: 'Name zu lang', campaigns: [campaign({ Kampagne: `TEST ${'x'.repeat(120)}` })], leads: [lead()] }, 0],
  // Eigene Rufnummer nur zusammen mit ihrem Trunk (#243)
  [{ name: 'eigene Rufnummer mit Trunk', campaigns: [campaign({ Rufnummer: '+4930000000001', 'SIP-Trunk': 'ST_TESTeins1' })], leads: [lead()] }, 1],
  [{ name: 'eigene Rufnummer ohne Trunk', campaigns: [campaign({ Rufnummer: '+4930000000001' })], leads: [lead()] }, 0],
  [{ name: 'Trunk ohne eigene Rufnummer', campaigns: [campaign({ 'SIP-Trunk': 'ST_TESTeins1' })], leads: [lead()] }, 0],
  [{ name: 'nur Leerzeichen in Rufnummer und Trunk zählen als leer', campaigns: [campaign({ Rufnummer: '  ', 'SIP-Trunk': ' ' })], leads: [lead()] }, 1],
  [{ name: 'eigene Rufnummer im falschen Format', campaigns: [campaign({ Rufnummer: '030 0000001', 'SIP-Trunk': 'ST_TESTeins1' })], leads: [lead()] }, 0],
  [{ name: 'Pflichtangaben mit Leerzeichen am Rand gelten', campaigns: [campaign({ Produkt: '  TEST Produkt  ', Ziel: 'TEST Ziel' })], leads: [lead()] }, 1],
  [{ name: 'Rechtsgrundlage oder Start fehlt, Ende vorbei, Start in der Zukunft', campaigns: [
    campaign({ Rechtsgrundlage: undefined }), campaign({ id: K2, Kampagne: 'TEST Kampagne Zwei', 'Kampagnen-ID': 'TEST_K2', Ende: '2026-11-30' }),
    campaign({ id: 'recTESTKAMPAGNE03', Kampagne: 'TEST Kampagne Drei', 'Kampagnen-ID': 'TEST_K3', Start: '2026-12-02' }),
  ], leads: [lead(), lead({ Kampagne: [K2] }), lead({ Kampagne: ['recTESTKAMPAGNE03'] })] }, 0],
  [{ name: 'Kampagne pausiert oder im Status Test: nur Testdaten-Leads der Test-Kampagne', campaigns: [campaign({ Status: 'Pausiert' }), campaign({ id: K2, Kampagne: 'TEST Kampagne Zwei', 'Kampagnen-ID': 'TEST_K2', Status: 'Test' })], leads: [lead(), lead({ Kampagne: [K2] }), lead({ Kampagne: [K2], Testdaten: true, 'Eligibility Status': undefined })] }, 1],
  [{ name: 'Anteil Leitungen 0 %', campaigns: [campaign({ 'Anteil Leitungen %': 0 })], leads: [lead(), lead()] }, 0],
  // Doppelte Nummern (M21)
  [{ name: 'zwei fällige Leads, eine Nummer', leads: [lead({ Telefon: phone(9100) }), lead({ Telefon: phone(9100) }), lead()] }, 2],
  [{ name: 'gleiche Nummer in anderer Schreibweise', leads: [lead({ Telefon: '+49 30 1000 9200' }), lead({ Telefon: '+49(0)3010009200' })] }, 1],
  [{ name: 'auf der Nummer läuft ein Gespräch eines anderen Leads', leads: [lead({ Telefon: phone(9300) }), lead({ Telefon: phone(9300), 'Reserviert bis': at(10), 'Letzter Versuch': at(-2) })] }, 0],
  [{ name: 'anderer Lead hat die Nummer vor 2 Stunden gewählt', leads: [lead({ Telefon: phone(9400) }), lead({ Telefon: phone(9400), 'Letzter Versuch': at(-120), 'Nächster Versuch': at(600), Versuche: 1 })] }, 0],
  [{ name: 'anderer Lead hat die Nummer vor 21 Stunden gewählt', leads: [lead({ Telefon: phone(9500) }), lead({ Telefon: phone(9500), 'Letzter Versuch': at(-21 * 60), 'Nächster Versuch': at(600), Versuche: 1 })] }, 1],
  [{ name: 'der eigene letzte Versuch sperrt nicht', leads: [lead({ 'Letzter Versuch': at(-120), 'Nächster Versuch': at(-1), Versuche: 1 })] }, 1],
  [{ name: 'gesperrter Lead (DNC) mit frischem Versuch belegt die Nummer trotzdem', leads: [lead({ Telefon: phone(9600) }), lead({ Telefon: phone(9600), DNC: true, 'Letzter Versuch': at(-60) })] }, 0],
  // Firmensperre aus gesperrten Leads (#687, #787)
  [{ name: 'Firmensperre: gleicher Firmen-Datensatz', leads: [lead({ 'Firma (Datensatz)': [F1] }), lead({ 'Firma (Datensatz)': [F1], DNC: true }), lead({ 'Firma (Datensatz)': [F2] })] }, 1],
  [{ name: 'Firmensperre: gleiche Nummer in anderer Schreibweise, Status dnc', leads: [lead({ Telefon: '+49 30 1000 9700' }), lead({ Telefon: '+49(0)3010009700', Status: 'dnc' }), lead()] }, 1],
  [{ name: 'Firmensperre: gleicher Firmen-Schlüssel, außer bei freigegebenem Lead', leads: [lead({ 'Firmen-Schlüssel': 'test firma' }), lead({ 'Firmen-Schlüssel': ' test firma ', 'Prüfung Entscheidung': 'freigegeben' }), lead({ 'Firmen-Schlüssel': 'test firma', DNC: true })] }, 1],
  [{ name: 'Firmensperre: die Freigabe hebt Datensatz und Nummer nicht auf', leads: [lead({ 'Firma (Datensatz)': [F1], 'Prüfung Entscheidung': 'freigegeben' }), lead({ Telefon: phone(9800), 'Prüfung Entscheidung': 'freigegeben' }), lead({ 'Firma (Datensatz)': [F1], Telefon: phone(9800), DNC: true })] }, 0],
  [{ name: 'Firmensperre: leere Angaben sperren niemanden', leads: [lead({ 'Firmen-Schlüssel': '' }), lead({ Telefon: '', 'Firmen-Schlüssel': '', DNC: true })] }, 1],
  // Takt Mo–Fr 8–18 Uhr (M21) und „Gate“
  [{ name: 'Anrufzeit 06–21 Uhr, Dienstag 07:30 Uhr: außerhalb des Takts', now: '2026-12-01T06:30:00.000Z', config: { call_window_start: '06:00', call_window_end: '21:00' }, leads: [lead()] }, 0],
  [{ name: 'Anrufzeit 06–21 Uhr, Dienstag 18:10 Uhr: außerhalb des Takts', now: '2026-12-01T17:10:00.000Z', config: { call_window_start: '06:00', call_window_end: '21:00' }, leads: [lead()] }, 0],
  [{ name: 'Anrufzeit 06–21 Uhr, Dienstag 08:02 Uhr: im Takt', now: '2026-12-01T07:02:00.000Z', config: { call_window_start: '06:00', call_window_end: '21:00', retry_slots: '06:00-21:00' }, leads: [lead()] }, 1],
  [{ name: 'Anrufzeit 06–21 Uhr, Dienstag 17:58 Uhr: im Takt', now: '2026-12-01T16:58:00.000Z', config: { call_window_start: '06:00', call_window_end: '21:00' }, leads: [lead()] }, 1],
  [{ name: 'Zeitzone London in Config, 17:30 Uhr dort ist 18:30 Uhr im Takt', now: '2026-12-01T17:30:00.000Z', config: { timezone: 'Europe/London', call_window_start: '06:00', call_window_end: '21:00' }, leads: [lead()] }, 0],
  [{ name: 'Standard-Anrufzeit, 08:30 Uhr: vor der Anrufzeit', now: '2026-12-01T07:30:00.000Z', leads: [lead()] }, 0],
  [{ name: 'Standard-Anrufzeit, 16:50 Uhr: nach dem letzten Start', now: '2026-12-01T15:50:00.000Z', leads: [lead()] }, 0],
  [{ name: 'Samstag', now: '2026-12-05T09:00:00.000Z', config: { call_days: '1,2,3,4,5,6,7' }, leads: [lead()] }, 0],
  [{ name: 'Sperrtag', config: { sperrtage: '2026-12-01' }, leads: [lead()] }, 0],
  [{ name: 'ungültiger Sperrtag', config: { sperrtage: '2026-13-40' }, leads: [lead()] }, 0],
  [{ name: 'ungültiger Eintrag in call_days', config: { call_days: '1,2,x' }, leads: [lead()] }, 0],
  [{ name: 'Kill-Switch', config: { dial_enabled: 'false' }, leads: [lead()] }, 0],
  [{ name: 'dial_enabled fehlt', config: { dial_enabled: undefined }, leads: [lead()] }, 0],
  [{ name: 'livekit_api_key ungültig', config: { livekit_api_key: 'x' }, leads: [lead()] }, 0],
  [{ name: 'livekit_http_url keine LiveKit-Cloud-Adresse', config: { livekit_http_url: 'https://example.com' }, leads: [lead()] }, 0],
  // Testbetrieb
  [{ name: 'test_mode: nur Testdaten', config: { test_mode: 'true' }, leads: [lead(), lead({ Testdaten: true, 'Eligibility Status': undefined })] }, 1],
  [{ name: 'kein anbietbarer Kanal: nur Testdaten', offerable: false, leads: [lead(), lead({ Testdaten: true })] }, 1],
  [{ name: 'anzeigenummer leer: nur Testdaten', config: { anzeigenummer: '' }, leads: [lead(), lead({ Testdaten: true })] }, 1],
  [{ name: 'max_attempts aus Config', config: { max_attempts: '3' }, leads: [lead({ Versuche: 3 }), lead({ Versuche: 2 })] }, 1],
];

for (const [scenario, expected] of SCENARIOS) {
  test(`Vergleich mit dem Dispatcher: ${scenario.name}`, () => {
    const dispatcher = dispatcherPicks(scenario);
    assert.equal(dispatcher, expected, 'Dispatcher (Code aus dispatcher.ts)');
    assert.equal(dashboardPicks(scenario), dispatcher, 'Dashboard (summary.ts) weicht vom Dispatcher ab');
  });
}

test('Vergleich mit dem Dispatcher: „Wählbereit“ nur, wenn Takt und „Gate“ einen Lauf durchlassen', () => {
  // Jede volle Stunde einer Woche, mit weiter Anrufzeit: der Zustand „ready“ deckt sich mit Trigger und „Gate“.
  const config = { call_window_start: '00:00', call_window_end: '23:59', call_days: '1,2,3,4,5,6,7' };
  for (let hour = 0; hour < 7 * 24; hour += 1) {
    const now = new Date(Date.parse('2026-11-30T00:10:00.000Z') + hour * 3_600_000).toISOString();
    const scenario: Scenario = { name: now, now, config: { ...config, retry_slots: '00:00-23:59' }, leads: [lead()] };
    assert.equal(dashboard(scenario).mode.state === 'ready', dispatcherPicks(scenario) === 1, now);
  }
});

test('bekannte Abweichung: einen fehlenden Leitfaden sieht nur der Dispatcher (Kopf von src/summary.ts)', () => {
  const scenario: Scenario = { name: 'ohne Leitfaden', guides: false, leads: [lead()] };
  assert.equal(dispatcherPicks(scenario), 0);
  // Wird der Leitfaden gespiegelt, hier auf 0 stellen und den Hinweis im Kopf von summary.ts streichen.
  assert.equal(dashboardPicks(scenario), 1);
});

test('bekannte Abweichung: eine nur in `Firmen` gesperrte Firma sieht nur der Dispatcher (Kopf von src/summary.ts)', () => {
  const scenario: Scenario = { name: 'Firmen.DNC von Hand', companies: [{ id: F1, DNC: true }], leads: [lead({ 'Firma (Datensatz)': [F1] })] };
  assert.equal(dispatcherPicks(scenario), 0);
  // Liest das Dashboard die Tabelle `Firmen`, hier auf 0 stellen und den Hinweis im Kopf von summary.ts streichen.
  assert.equal(dashboardPicks(scenario), 1);
});
