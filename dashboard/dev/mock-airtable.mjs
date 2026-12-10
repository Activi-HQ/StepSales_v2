// Lokaler Airtable-Ersatz für die Entwicklung: npm run mock
//
// Liefert ausschließlich FIKTIVE Daten (TEST-Firmen, erfundene Nummern aus dem
// Bereich +49 30 0000…). Kennt nur POST /v0/<base>/<tabelle>/listRecords und
// ignoriert Formeln; die Daten sind so gebaut, dass das Ergebnis trotzdem passt.
// Mit MOCK_FAIL=429 antwortet jede Anfrage mit diesem Status.

import { createServer } from 'node:http';

const PORT = Number(process.env.MOCK_PORT || 8799);
const FAIL = Number(process.env.MOCK_FAIL || 0);
const T = {
  config: 'tblF7wK3OESuyDoFJ', packages: 'tblKplkdKcvxC3Lvy', leads: 'tblaT64e3mBSfULhx', calls: 'tblOX9jhoT5mr49jh',
  offers: 'tblysTSwcnTCjcd9p', payments: 'tbltUaSlEoArrQpgW', errors: 'tbl4Bi56YZstrhe6i', campaigns: 'tbl0U04ayfsMry4mc',
};

// Fester Startwert: jede Ausführung zeigt dieselben Zahlen.
let seed = 20261201;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296);
const pick = (list) => list[Math.floor(rnd() * list.length)];
const at = (minutes) => new Date(Date.now() + minutes * 60_000).toISOString();
const id = (prefix, n) => `rec${prefix}${String(n).padStart(8, '0')}`;

const BRANCHES = ['Musterbau', 'Beispiel Logistik', 'Demo Pflege', 'Probe Elektro', 'Vorlage Metall', 'Muster Gastro', 'Test Handel', 'Entwurf IT'];
const FORMS = ['GmbH', 'AG', 'KG', 'GmbH & Co. KG'];
const firma = (n) => `TEST ${pick(BRANCHES)} ${n} ${pick(FORMS)}`;

function build() {
  const config = Object.entries({
    dial_enabled: 'true', test_mode: 'true', timezone: 'Europe/Berlin', call_days: '1,2,3,4,5,6,7',
    call_window_start: '00:00', call_window_end: '23:59', max_parallel_calls: '3', max_parallel_hard_limit: '3', max_attempts: '12', max_call_seconds: '600',
    retry_slots: '00:00-23:59', anzeigenummer: '', livekit_api_key: 'APIMOCKKEY0001',
  }).map(([k, v], i) => ({ id: id('CFG', i), fields: { Schlüssel: k, Wert: v } }));

  const leads = [];
  const lead = (fields) => leads.push({ id: id('LEAD', leads.length + 1), fields: { Firma: firma(leads.length + 1), Telefon: '+4930000000' + String(leads.length).padStart(3, '0'), Testdaten: true, Kampagne: [id('KAMP', 1)], ...fields } });
  for (let i = 0; i < 14; i += 1) lead({ Status: 'new', Wählbar: true });
  for (let i = 0; i < 9; i += 1) lead({ Status: 'new', Wählbar: true, Versuche: 1 + (i % 4), 'Letzter Versuch': at(-200 - i * 60), 'Nächster Versuch': at(120 + i * 300) });
  lead({ Status: 'reached', Wählbar: true, Versuche: 1, 'Reserviert bis': at(7), 'Letzter Versuch': at(-3) });
  lead({ Status: 'new', Wählbar: true, Versuche: 2, 'Reserviert bis': at(9), 'Letzter Versuch': at(-1) });
  lead({ Status: 'reached', Wählbar: true, Versuche: 1, 'Nächster Schritt': 'callback_agreed', 'Rückruf am': at(-15), 'Nächster Versuch': at(-15) });
  lead({ Status: 'reached', Wählbar: true, Versuche: 2, 'Nächster Schritt': 'callback_agreed', 'Rückruf am': at(-140), 'Nächster Versuch': at(-140) });
  lead({ Status: 'qualified', Wählbar: true, Versuche: 1, 'Nächster Schritt': 'callback_agreed', 'Rückruf am': at(1500), 'Nächster Versuch': at(1500) });
  lead({ Status: 'reached', Versuche: 1, 'Nächster Schritt': 'callback_agreed', 'Rückruf am': at(-60), Fehlernotiz: 'Dispatch fehlgeschlagen: LiveKit 503', 'Letzter Versuch': at(-65) });
  lead({ Status: 'qualified', Versuche: 12, Fehlernotiz: 'Nach 12 Versuchen nicht erreicht – inaktiv', 'Letzter Versuch': at(-1500) });
  lead({ Status: 'new', Versuche: 1, Fehlernotiz: 'Anruf ohne Ergebnis beendet (SIP 408)', 'Letzter Versuch': at(-400) });
  lead({ Status: 'second_call_scheduled', Wählbar: true, Versuche: 1 });
  for (const status of ['qualified', 'qualified', 'proposal_pending', 'proposal_pending', 'proposal_pending', 'negotiating', 'verbally_closed', 'payment_pending', 'payment_pending', 'paid', 'onboarding_pending', 'fulfilled', 'fulfilled']) {
    lead({ Status: status, Wählbar: !['paid', 'onboarding_pending', 'fulfilled'].includes(status), Versuche: 1 + Math.floor(rnd() * 3), 'Nächster Versuch': at(2000 + rnd() * 4000) });
  }
  for (let i = 0; i < 6; i += 1) lead({ Status: pick(['closed_lost', 'no_fit', 'dnc', 'inactive']), DNC: i % 3 === 0, Versuche: 3 + i });

  const OUTCOMES = [
    ['no_answer', 34], ['voicemail', 18], ['no_interest', 12], ['callback_agreed', 9], ['offer_promised', 7], ['material_promised', 5],
    ['wrong_person', 4], ['no_fit', 4], ['second_appointment_booked', 3], ['failed', 3], ['dnc_requested', 2], ['closed', 2],
  ];
  const bag = OUTCOMES.flatMap(([name, weight]) => Array(weight).fill(name));
  const calls = [];
  const perDay = [9, 14, 0, 0, 17, 21, 12];
  perDay.forEach((count, dayIndex) => {
    for (let i = 0; i < count; i += 1) {
      const minutes = -(6 - dayIndex) * 1440 - Math.floor(rnd() * 420) - 20;
      calls.push({ id: id('CALL', calls.length + 1), fields: { Start: at(minutes), Ergebnis: pick(bag), Agent: pick(['stepsales-gptlive', 'stepsales-gemini']), Testdaten: true } });
    }
  });
  calls.push({ id: id('CALL', calls.length + 1), fields: { Start: at(-3), Agent: 'stepsales-gemini', Testdaten: true } });
  calls.push({ id: id('CALL', calls.length + 1), fields: { Start: at(-1), Agent: 'stepsales-gptlive', Testdaten: true } });
  calls.push({ id: id('CALL', calls.length + 1), fields: { Start: at(-95), Agent: 'stepsales-gemini', Testdaten: true } });

  const day = (offset) => new Date(Date.now() + offset * 86_400_000).toISOString().slice(0, 10);
  const offers = [
    ['draft', 790, 5], ['sent', 790, 6], ['sent', 1490, 1], ['sent', 2490, 4], ['accepted', 1490, 3], ['payment_pending', 790, -1],
    ['payment_pending', 2490, 5], ['paid', 1490, 2], ['paid', 790, 2], ['rejected', 1490, -3], ['expired', 790, -9],
  ].map(([Status, Endpreis, valid], i) => ({ id: id('OFFER', i + 1), fields: { Status, Endpreis, 'Gültig bis': day(valid), Testdaten: true } }));
  const payments = [
    ['pending', 790, 0], ['pending', 2490, 0], ['paid', 1490, 1490], ['paid', 790, 790], ['amount_mismatch', 1490, 1400], ['failed', 790, 0],
  ].map(([Status, expected, received], i) => ({ id: id('PAY', i + 1), fields: { Status, 'Betrag erwartet': expected, 'Betrag erhalten': received, Testdaten: true } }));

  const errors = [
    ['critical', 'n8n', 'StepSales – Fehler-Stopp', 'Kill-Switch ausgelöst', 'TEST: drei Dispatch-Fehler in Folge, dial_enabled auf false gesetzt', -12, true],
    ['error', 'n8n', 'StepSales – Dispatcher', 'Dispatch fehlgeschlagen', 'TEST: LiveKit antwortet mit 503', -14, true],
    ['error', 'agent', 'stepsales-gemini', 'Anruf ohne Ergebnis', 'TEST: Gespräch beendet, kein log_call_outcome', -96, false],
    ['warn', 'n8n', 'StepSales – Dispatcher', 'Rückruf überfällig', 'TEST: Rückruf seit über 60 Minuten fällig', -80, false],
    ['warn', 'stripe', 'StepSales – Stripe-Webhook', 'Betrag weicht ab', 'TEST: erwartet 1490, erhalten 1400', -300, true],
    ['info', 'n8n', 'StepSales – Dispatcher', 'Tagesstart', 'TEST: Wählbetrieb gestartet', -420, false],
  ].map(([Stufe, Quelle, Workflow, Kurztext, Meldung, minutes, alert], i) => ({
    id: id('ERR', i + 1),
    fields: { Stufe, Quelle, Workflow, Kurztext, Meldung, Zeit: at(minutes), 'Alert gesendet': alert, Testdaten: true, 'Lead-ID': i === 1 ? id('LEAD', 29) : '', 'Call-ID': i === 2 ? 'TEST-call-0001' : '' },
  }));

  return { [T.config]: config, [T.packages]: [{ id: id('PKG', 1), fields: { Platzhalter: true } }], [T.leads]: leads, [T.calls]: calls, [T.offers]: offers, [T.payments]: payments, [T.errors]: errors, [T.campaigns]: [{ id: id('KAMP', 1), fields: { Kampagne: 'TEST Kampagne', Status: 'Test', Start: day(-30), Rechtsgrundlage: 'uwg7_b2b_presumed_consent_job_ad', Testdaten: true } }] };
}

const data = build();

createServer((request, response) => {
  const send = (status, body) => {
    response.writeHead(status, { 'Content-Type': 'application/json' });
    response.end(JSON.stringify(body));
  };
  const match = /^\/v0\/[^/]+\/([^/]+)\/listRecords$/.exec(new URL(request.url, 'http://x').pathname);
  if (request.method !== 'POST' || !match) return send(404, { error: 'NOT_FOUND' });
  if (FAIL) return send(FAIL, { error: { type: 'MOCK_FAILURE' } });
  let raw = '';
  request.on('data', (chunk) => { raw += chunk; });
  request.on('end', () => {
    const body = raw ? JSON.parse(raw) : {};
    const all = data[match[1]] || [];
    const start = Number(body.offset || 0);
    const records = all.slice(start, start + 100);
    const next = start + 100 < all.length ? String(start + 100) : undefined;
    console.log(`${new Date().toISOString().slice(11, 19)} ${match[1]} offset=${start} → ${records.length}`);
    send(200, next ? { records, offset: next } : { records });
  });
}).listen(PORT, '127.0.0.1', () => console.log(`Mock-Airtable mit fiktiven Daten auf http://127.0.0.1:${PORT}`));
