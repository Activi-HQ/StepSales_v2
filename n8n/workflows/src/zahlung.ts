import { workflow, node, trigger, ifElse, switchCase, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Zahlung“ (#20, ADR-0006, ADR-0018; Versand durch Stripe und Rechnungsanschrift: ADR-0024, ADR-0025, #144). Webhook-Echtheit in zwei Schritten (#232, M1): Signatur über den Rohtext, danach Abfrage des Events bei Stripe. Keine Server-Variablen.
// Vertrag: docs/contracts/zahlung.md

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_ZAHLUNGEN = { __rl: true, mode: 'id', value: 'tbltUaSlEoArrQpgW', cachedResultName: 'Zahlungen' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const STRIPE = { stripeApi: newCredential('StepSales Stripe Test') };
// Signing Secret des Webhook-Endpunkts (whsec_…), Typ „Crypto“, Feld „Hmac Secret“. Gehört zum selben Stripe-Modus wie STRIPE.
const STRIPE_SIGNATURE = { crypto: newCredential('StepSales Stripe Webhook Test') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const FU_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['FU-ID'], schema: [{ id: 'FU-ID', displayName: 'FU-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const REF_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Zahlungs-Ref'], schema: [{ id: 'Zahlungs-Ref', displayName: 'Zahlungs-Ref', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

// =====================================================================
// A) Rechnung aus Angebot (Sub-Workflow; Eingabe angebot_id, email, optional lead_id)
// =====================================================================

const createInvoice = trigger({
  type: 'n8n-nodes-base.executeWorkflowTrigger',
  version: 1.1,
  config: { name: 'Create invoice', parameters: { inputSource: 'jsonExample', jsonExample: '{"angebot_id": "call-TEST-0001:create_offer:2", "email": "kunde@example.com", "lead_id": "recTESTLEAD000001"}' } },
  output: [{ json: { angebot_id: 'call-TEST-0001:create_offer:2', email: 'kunde@example.com', lead_id: 'recTESTLEAD000001' } }]
});

const invLoadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: load config', executeOnce: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'zahlungsziel_tage', 'Wert': '14' } }]
});

const invFindOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: find offer', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: false, limit: 1, filterByFormula: expr("{Angebot-ID}='{{ String($('Create invoice').first().json.angebot_id || '').replace(/'/g, '') }}'") },
    credentials: AT
  },
  output: [{ json: { id: 'recOFFER000000001', 'Angebot-ID': 'call-TEST-0001:create_offer:2', Endpreis: 1490, Status: 'sent', Lead: ['recTESTLEAD000001'], Testdaten: true } }]
});

const invFindPayment = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: find payment', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: expr("FIND(',{{ String($('Create invoice').first().json.angebot_id || '').replace(/[',]/g, '') }},', ',' & ARRAYJOIN({Angebot}, ',') & ',')") },
    credentials: AT
  },
  output: [{ json: {} }]
});

// Für Wiederholungen: Wurde die offene Rechnung schon verschickt? (Follow-ups payment_link/sent zu diesem Angebot)
const invFindFollowup = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: find follow-up', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FU, returnAll: true, filterByFormula: expr("AND({Stufe}='payment_link', FIND(',{{ String($('Create invoice').first().json.angebot_id || '').replace(/[',]/g, '') }},', ',' & ARRAYJOIN({Angebot}, ',') & ','))"), options: { fields: ['FU-ID', 'Status', 'Empfänger'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const invFindLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: get lead', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'get', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, id: expr("{{ (($('Invoice: find offer').first().json.fields || $('Invoice: find offer').first().json)['Lead'] || [''])[0] }}") },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Firma: 'TEST Musterbau GmbH', Status: 'proposal_pending', Testdaten: true } }]
});

// Nur das neueste Angebot zählt: Angebote desselben Leads über ihre Datensatz-IDs (der Lead-Name wäre nicht eindeutig)
const invFindLeadOffers = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: find lead offers', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: true, filterByFormula: expr("OR(FALSE(){{ [].concat(($('Invoice: get lead').first().json.fields || $('Invoice: get lead').first().json)['Angebote'] || []).map((id) => \", RECORD_ID()='\" + id + \"'\").join('') }})"), options: { fields: ['Angebot-ID', 'Status', 'Gesendet am'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recOFFER000000001', 'Angebot-ID': 'call-TEST-0001:create_offer:2', Status: 'sent', 'Gesendet am': '2026-11-20T10:00:00.000Z' } }]
});

const invPrepare = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Invoice: prepare',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const input = $('Create invoice').first().json;
const cfg = {};
rows('Invoice: load config').forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const fail = (code, message) => [{ json: { _action: 'reply', response: { ok: false, error: { code: code, message: message } } } }];
const one = (v, n) => String(v == null ? '' : v).replace(/\\s+/g, ' ').trim().slice(0, n);
if (cfg.payment_enabled !== 'true') return fail('payment_not_enabled', 'Zahlung ist nicht freigeschaltet (Config.payment_enabled)');
const offer = rows('Invoice: find offer')[0];
if (!offer) return fail('offer_not_found', 'Angebot nicht gefunden');
const lead = rows('Invoice: get lead')[0];
const leadId = (offer['Lead'] || [])[0] || '';
if (!lead || lead.id !== leadId) return fail('lead_not_found', 'Lead zum Angebot fehlt');
if (input.lead_id && String(input.lead_id) !== lead.id) return fail('offer_lead_mismatch', 'Angebot gehört zu einem anderen Lead');
const isTest = lead['Testdaten'] === true || offer['Testdaten'] === true;
// Sperren vor jedem Stripe-Aufruf (ADR-0024 Punkt 3, wie in „Mail senden“): keine Rechnung, die nicht verschickt werden darf.
const block = (code, message) => [{ json: { _action: 'reply', response: { ok: false, error: { code: code, message: message } }, _log: { 'Kurztext': 'Rechnung gesperrt (' + code + ') · ' + offer['Angebot-ID'], 'Zeit': DateTime.now().toUTC().toISO(), 'Stufe': 'warn', 'Quelle': 'n8n', 'Workflow': 'StepSales – Zahlung', 'Meldung': message + '. Es wurde keine Rechnung angelegt und nichts verschickt.', 'Lead-ID': lead.id, 'Testdaten': isTest } } }];
if (lead['DNC'] === true || lead['Status'] === 'dnc') return block('lead_dnc', 'Lead steht auf DNC');
if (cfg.test_mode !== 'false' && !isTest) return block('test_mode', 'Testbetrieb: Rechnungen nur für Testdaten-Leads');
const email = String(input.email || '').trim();
if (!/^[^@\\s]+@[^@\\s]+[.][^@\\s]+$/.test(email)) return fail('invalid_email', 'E-Mail ungültig');
// #640: Der Webhook schreibt das Angebot vor der Zahlung. Dazwischen steht die Zahlung noch auf „pending“, bezahlt ist trotzdem.
if (offer['Status'] === 'paid') return fail('already_paid', 'Angebot ist bereits bezahlt');
// Nur das neueste verschickte Angebot zählt (Entscheidung Denis, 2026-12-26). Ein Entwurf oder ein abgelehntes überholt keines.
const newer = rows('Invoice: find lead offers').find((o) => ['sent', 'accepted', 'payment_pending', 'paid'].includes(o['Status']) && Date.parse(o['Gesendet am']) > Date.parse(offer['Gesendet am']));
if (newer) return fail('offer_superseded', 'Für diesen Lead gibt es ein neueres Angebot (' + newer['Angebot-ID'] + '). Rechnungen gibt es nur zum neuesten Angebot.');
// #522 (M15): nur Zahlungen genau dieses Angebots (Verknüpfung), nicht „…:2“ in „…:20“
const payments = rows('Invoice: find payment').filter((p) => [].concat(p['Angebot'] || []).includes(offer.id));
const open = payments.find((p) => p['Status'] === 'pending' && p['Zahlungslink']);
// Kein zweiter Versand (ADR-0024). „sent“ sagt ehrlich, ob Stripe diese Rechnung verschickt hat; ohne Nachweis gilt sie als nicht verschickt.
const wasSent = !!open && rows('Invoice: find follow-up').some((f) => f['Status'] === 'sent' && f['FU-ID'] === open['Zahlungs-Ref'] + ':payment_link');
if (open) return [{ json: { _action: 'reply', response: { ok: true, data: { payment_ref: open['Zahlungs-Ref'], link: open['Zahlungslink'], amount: open['Betrag erwartet'], existing: true, sent: wasSent } } } }];
if (payments.some((p) => p['Status'] === 'paid')) return fail('already_paid', 'Angebot ist bereits bezahlt');
if (offer['Status'] === 'draft') return fail('offer_not_open', 'Angebot ist noch ein Entwurf und wurde nicht per E-Mail verschickt. Erst mit send_followup (followup_type offer) senden, dann send_payment_link erneut aufrufen.');
if (!['sent', 'accepted', 'payment_pending'].includes(offer['Status'])) return fail('offer_not_open', 'Angebot ist nicht offen (Status: ' + (offer['Status'] || 'leer') + ')');
const today = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin').toISODate();
if (offer['Gültig bis'] && String(offer['Gültig bis']) < today) return fail('offer_expired', 'Angebot ist abgelaufen');
const net = Math.round(Number(offer['Endpreis']) * 100);
if (!(net > 0)) return fail('price_missing', 'Endpreis fehlt');
const taxRate = String(cfg.stripe_tax_rate_id || '');
if (!/^txr_[A-Za-z0-9]+$/.test(taxRate)) return fail('tax_rate_missing', 'Config.stripe_tax_rate_id fehlt');
const street = one(lead['Rechnung Straße'], 200);
const plz = one(lead['Rechnung PLZ'], 10);
const city = one(lead['Rechnung Ort'], 120);
if (street.length < 3 || !/^\\d{5}$/.test(plz) || city.length < 2) return fail('billing_address_missing', 'Rechnungsanschrift fehlt oder ist unvollständig (Straße, PLZ, Ort)');
const recipient = one(lead['Rechnungsempfänger'], 200) || one(lead['Firma'], 200);
const daysRaw = Number(cfg.zahlungsziel_tage || 14);
const days = Math.max(1, Math.min(60, Number.isFinite(daysRaw) ? Math.round(daysRaw) : 14));
// Rechnungspositionen (#136 Schritt 5): Angebot aus Kanälen → eine Position je Kanal, Rabatt als eigene Minus-Position; sonst eine Position wie bisher.
let pos = [];
try { pos = JSON.parse(offer['Positionen'] || '[]'); } catch (e) { pos = []; }
if (!Array.isArray(pos)) pos = [];
const lines = [];
if (pos.length) {
  pos.forEach((p) => lines.push({ amount: Math.round(Number(p.preis_netto) * 100), description: one(p.name, 200) + (p.laufzeit_tage && !/Tage/i.test(String(p.name)) ? ', ' + Number(p.laufzeit_tage) + ' Tage' : '') + ' (' + offer['Angebot-ID'] + ')' }));
  if (lines.some((l) => !(l.amount > 0))) return fail('price_missing', 'Position ohne Preis');
  const diff = net - lines.reduce((s, l) => s + l.amount, 0);
  if (diff > 0) return fail('price_mismatch', 'Endpreis über der Summe der Positionen');
  if (diff < 0) lines.push({ amount: diff, description: 'Rabatt ' + String(Math.round(Number(offer['Rabatt'] || 0) * 1000) / 10).replace('.', ',') + ' %' + (offer['Rabattgrund'] ? ': ' + one(offer['Rabattgrund'], 120) : '') });
} else {
  lines.push({ amount: net, description: String(cfg.rechnung_position || 'Multiposting-Paket laut Angebot') + ' (' + offer['Angebot-ID'] + ')' });
}
const ref = 'SS-' + offer.id + '-' + offer['Angebot-ID'].replace(/[^A-Za-z0-9]/g, '').slice(0, 150);
const leistung = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin').toFormat('dd.MM.yyyy');
const brand = cfg.rechnung_fusszeile || 'StepSales, eine Marke der Step2Job GmbH';
const enc = (pairs) => pairs.map((p) => encodeURIComponent(p[0]) + '=' + encodeURIComponent(String(p[1]))).join('&');
const meta = [['metadata[stepsales]', '1'], ['metadata[angebot_id]', offer['Angebot-ID']], ['metadata[lead_id]', lead.id], ['metadata[zahlungs_ref]', ref]];
return [{ json: {
  _action: 'create',
  ref: ref,
  idem: ref,
  test: isTest,
  email: email,
  offer_id: offer.id,
  lead_id: lead.id,
  customer_form: enc([['email', email], ['name', recipient], ['address[line1]', street], ['address[postal_code]', plz], ['address[city]', city], ['address[country]', 'DE'], ['preferred_locales[]', 'de']].concat(meta)),
  invoice_form: enc([['collection_method', 'send_invoice'], ['days_until_due', days], ['currency', 'eur'], ['auto_advance', 'false'], ['pending_invoice_items_behavior', 'exclude'], ['default_tax_rates[]', taxRate], ['footer', brand], ['description', 'StepSales, eine Marke der Step2Job GmbH · Angebot ' + offer['Angebot-ID']], ['custom_fields[0][name]', 'Leistungsdatum'], ['custom_fields[0][value]', leistung], ['rendering[pdf][page_size]', 'a4']].concat(meta)),
  // erste Position behält den Schlüssel „-item“ (Wiederholungen alter Läufe bleiben idempotent)
  items: lines.map((l, i) => ({ key: ref + '-item' + (i ? '-' + i : ''), form: enc([['amount', l.amount], ['currency', 'eur'], ['description', l.description]]) })),
} }];`
    }
  },
  output: [{ json: { _action: 'create', ref: 'SS-callTEST0001createoffer2', idem: 'SS-callTEST0001createoffer2', test: true, email: 'kunde@example.com', offer_id: 'recOFFER000000001', lead_id: 'recTESTLEAD000001', customer_form: 'email=x', invoice_form: 'currency=eur', items: [{ key: 'SS-callTEST0001createoffer2-item', form: 'amount=149000' }] } }]
});

const invCanCreate = ifElse({
  version: 2.2,
  config: { name: 'Invoice: create?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' } } }
});

const invCustomer = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: create customer',
    parameters: {
      method: 'POST', url: 'https://api.stripe.com/v1/customers', authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-cus") }] },
      sendBody: true, contentType: 'raw', rawContentType: 'application/x-www-form-urlencoded', body: expr("{{ $('Invoice: prepare').first().json.customer_form }}"),
      options: {}
    },
    credentials: STRIPE
  },
  output: [{ json: { id: 'cus_TEST000000001', livemode: false } }]
});

// #522 (M16): Stripe-Modus vor dem Anlegen der Rechnung prüfen. Der Kunde ist dann schon angelegt (harmlos,
// idempotent); eine Rechnung im falschen Modus entsteht nicht mehr.
const invCheckMode = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Stripe: check mode',
    notes: 'Bricht ab, wenn der Stripe-Schlüssel nicht zu Testdaten passt (Testdaten = Testmodus, echte Leads = Live). Vorher wurde das erst nach dem Finalisieren geprüft.',
    parameters: { mode: 'runOnceForAllItems', jsCode: `const p = $('Invoice: prepare').first().json;
const cus = $input.first().json;
if (typeof cus.livemode !== 'boolean') throw new Error('Stripe-Antwort ohne livemode: ' + cus.id);
if (cus.livemode === p.test) throw new Error('Stripe-Modus passt nicht zu Testdaten (livemode=' + cus.livemode + ', Testdaten=' + p.test + ') – keine Rechnung angelegt');
return [{ json: cus }];` }
  },
  output: [{ json: { id: 'cus_TEST000000001', livemode: false } }]
});

const invInvoice = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: create invoice',
    parameters: {
      method: 'POST', url: 'https://api.stripe.com/v1/invoices', authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-inv") }] },
      sendBody: true, contentType: 'raw', rawContentType: 'application/x-www-form-urlencoded', body: expr("customer={{ $json.id }}&{{ $('Invoice: prepare').first().json.invoice_form }}"),
      options: {}
    },
    credentials: STRIPE
  },
  output: [{ json: { id: 'in_TEST000000001', customer: 'cus_TEST000000001' } }]
});

const invItems = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Invoice: items',
    parameters: { mode: 'runOnceForAllItems', jsCode: `const inv = $('Stripe: create invoice').first().json;
return $('Invoice: prepare').first().json.items.map((it) => ({ json: { key: it.key, body: 'customer=' + encodeURIComponent(inv.customer) + '&invoice=' + encodeURIComponent(inv.id) + '&' + it.form } }));` }
  },
  output: [{ json: { key: 'SS-callTEST0001createoffer2-item', body: 'customer=cus_TEST000000001&invoice=in_TEST000000001&amount=149000' } }]
});

const invItem = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: add item',
    parameters: {
      method: 'POST', url: 'https://api.stripe.com/v1/invoiceitems', authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr('{{ $json.key }}') }] },
      sendBody: true, contentType: 'raw', rawContentType: 'application/x-www-form-urlencoded', body: expr('{{ $json.body }}'),
      options: {}
    },
    credentials: STRIPE
  },
  output: [{ json: { id: 'ii_TEST000000001', invoice: 'in_TEST000000001' } }]
});

const invFinalize = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: finalize invoice', executeOnce: true,
    parameters: {
      method: 'POST', url: expr("https://api.stripe.com/v1/invoices/{{ $('Stripe: create invoice').first().json.id }}/finalize"), authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-fin") }] },
      options: {}
    },
    credentials: STRIPE
  },
  output: [{ json: { id: 'in_TEST000000001', status: 'open', total: 177310, currency: 'eur', livemode: false, due_date: 1765000000, hosted_invoice_url: 'https://invoice.stripe.com/i/test', number: 'TEST-0001' } }]
});

// Graphify, PR #539: Ein zweiter, verspäteter Lauf für dieselbe Rechnung darf eine schon gebuchte Zahlung nicht
// auf „pending“ zurücksetzen. Deshalb direkt vor dem Schreiben den Stand der Zahlung lesen.
const invRecheck = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Invoice: recheck payment', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: false, limit: 5, filterByFormula: expr("{Zahlungs-Ref}='{{ String($('Stripe: finalize invoice').first().json.id || '').replace(/[^A-Za-z0-9_]/g, '') }}'"), options: { fields: ['Zahlungs-Ref', 'Status'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const invRecord = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Invoice: build records',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Invoice: prepare').first().json;
const inv = $('Stripe: finalize invoice').first().json;
if (inv.status !== 'open' || !inv.hosted_invoice_url || !(inv.total > 0)) throw new Error('Stripe-Rechnung nicht offen oder ohne Link: ' + inv.id);
if (inv.livemode === p.test) throw new Error('Stripe-Modus passt nicht zu Testdaten (livemode=' + inv.livemode + ', Testdaten=' + p.test + ')');
const amount = inv.total / 100;
// #543: Status von Zahlung, Angebot und Lead schreibt der Rechnungslauf nur, wenn es zu dieser Stripe-Rechnung noch
// keine Zeile gibt. Dann hat der Kunde den Link noch nicht (Stripe verschickt erst nach diesem Schritt), ein Webhook kann
// also nicht dazwischen buchen. Gibt es die Zeile schon (zweiter Lauf), bleiben alle drei Status unberührt: Nur der
// Webhook ändert sie danach (ADR-0006). So überschreibt ein später Lauf weder paid noch amount_mismatch.
const prior = $('Invoice: recheck payment').all().map((i) => Object.assign({ id: i.json.id }, i.json.fields || i.json)).filter((r) => r.id && r['Zahlungs-Ref'] === inv.id);
const isNew = prior.length === 0;
const payment = { 'Zahlungs-Ref': inv.id, 'Betrag erwartet': amount, 'Zahlungslink': inv.hosted_invoice_url, 'Testdaten': p.test, 'Lead': [p.lead_id], 'Angebot': [p.offer_id] };
if (isNew) payment['Status'] = 'pending';
return [{ json: {
  payment: payment,
  offer_update: isNew,
  offer: { id: p.offer_id, 'Status': 'payment_pending' },
  lead: { id: p.lead_id, 'Status': 'payment_pending' },
  lead_update: isNew && !['paid', 'onboarding_pending', 'fulfilled', 'dnc', 'closed_lost', 'no_fit'].includes(String(($('Invoice: get lead').first().json.fields || $('Invoice: get lead').first().json)['Status'] || '')),
  response: { ok: true, data: { payment_ref: inv.id, invoice_number: inv.number || null, link: inv.hosted_invoice_url, amount: amount, due_date: inv.due_date ? DateTime.fromSeconds(inv.due_date).toISODate() : null, existing: false } },
} }];`
    }
  },
  output: [{ json: { payment: {}, offer: { id: 'recOFFER000000001' }, lead: { id: 'recTESTLEAD000001' }, response: { ok: true } } }]
});

const invPaymentPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: payment payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: build records').first().json.payment }];` } }
});

const invStorePayment = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  // #522 (M15): Upsert über Zahlungs-Ref (= Stripe-Rechnungs-ID). Zwei Läufe für dasselbe Angebot bekommen von Stripe dieselbe
  // Rechnung (Idempotency-Key) und schreiben dieselbe Zeile, statt zwei Zeilen mit gleicher Ref anzulegen.
  config: { name: 'Invoice: store payment', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, columns: REF_MATCH, options: { typecast: true } }, credentials: AT }
});

const invOfferPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: offer payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: build records').first().json.offer }];` } }
});

const invUpdateOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: update offer', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const invLeadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: lead payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: build records').first().json.lead }];` } }
});

const invOfferNeeded = ifElse({
  version: 2.2,
  config: { name: 'Invoice: update offer?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Invoice: build records').first().json.offer_update }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const invLeadNeeded = ifElse({
  version: 2.2,
  config: { name: 'Invoice: update lead?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Invoice: build records').first().json.lead_update }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const invUpdateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: update lead', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const invResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: after send').first().json.response }];` } }
});

const invReply = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: reply', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: prepare').first().json.response }];` } }
});

// Versand durch Stripe (ADR-0024). Steht hinter dem Speichern in Airtable: Der Webhook findet die Zahlung auch dann, wenn der Versand scheitert.
const invSend = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: send invoice',
    notes: 'Stripe verschickt die Rechnung mit PDF und Bezahllink an die E-Mail des Stripe-Kunden. Fehler brechen nicht ab: „Invoice: after send“ wertet die Antwort aus.',
    parameters: {
      method: 'POST', url: expr("https://api.stripe.com/v1/invoices/{{ $('Stripe: finalize invoice').first().json.id }}/send"), authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-send") }] },
      options: { response: { response: { fullResponse: true, neverError: true } } }
    },
    credentials: STRIPE
  },
  output: [{ json: { statusCode: 200, body: { id: 'in_TEST000000001', status: 'open' } } }]
});

const invAfterSend = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Invoice: after send',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const p = $('Invoice: prepare').first().json;
const rec = $('Invoice: build records').first().json;
const res = $('Stripe: send invoice').first().json || {};
const ref = rec.response.data.payment_ref;
const sent = res.statusCode === 200 && !!res.body && res.body.id === ref;
const now = DateTime.now().toUTC().toISO();
// FU-ID aus der Stripe-Rechnungs-ID: Eine spätere zweite Rechnung zum selben Angebot überschreibt den Nachweis der ersten nicht.
const followup = { 'FU-ID': ref + ':payment_link', 'Stufe': 'payment_link', 'Empfänger': p.email, 'Status': sent ? 'sent' : 'failed', 'Testdaten': p.test === true, 'Lead': [p.lead_id], 'Angebot': [p.offer_id] };
if (sent) {
  followup['Gesendet am'] = now;
  return [{ json: { sent: true, followup: followup, response: { ok: true, data: Object.assign({}, rec.response.data, { sent: true, sent_to: p.email }) } } }];
}
const why = String((res.body && res.body.error && res.body.error.message) || ('HTTP ' + (res.statusCode || 'ohne Antwort'))).slice(0, 300);
followup['Fehler'] = 'Stripe-Versand fehlgeschlagen: ' + why;
return [{ json: {
  sent: false,
  followup: followup,
  log: { 'Kurztext': 'Rechnungsversand fehlgeschlagen · ' + ref, 'Zeit': now, 'Stufe': 'error', 'Quelle': 'stripe', 'Workflow': 'StepSales – Zahlung', 'Meldung': 'Rechnung ' + ref + ' ist angelegt und offen, Stripe hat sie nicht verschickt (' + why + '). Von Hand in Stripe senden; kein zweiter Aufruf legt eine neue Rechnung an.', 'Lead-ID': p.lead_id, 'Testdaten': p.test === true },
  response: { ok: false, error: { code: 'invoice_send_failed', message: 'Rechnung ist angelegt, der Versand durch Stripe ist fehlgeschlagen. Das Team verschickt sie.' } },
} }];`
    }
  },
  output: [{ json: { sent: true, followup: { 'FU-ID': 'in_TEST000000001:payment_link', Stufe: 'payment_link', Status: 'sent' }, response: { ok: true } } }]
});

const invFuPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: follow-up payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: after send').first().json.followup }];` } }
});

const invStoreFu = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: store follow-up', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FU, columns: FU_MATCH, options: { typecast: true } }, credentials: AT }
});

const invSendOk = ifElse({
  version: 2.2,
  config: { name: 'Invoice: sent?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Invoice: after send').first().json.sent }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const invSendLogPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: send log payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: after send').first().json.log }];` } }
});

const invSendLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: write send log', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } }, credentials: AT }
});

const invBlocked = ifElse({
  version: 2.2,
  config: { name: 'Invoice: blocked?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Invoice: prepare').first().json._log ? 'log' : '' }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'log' }], combinator: 'and' } } }
});

const invBlockLogPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: block log payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: prepare').first().json._log }];` } }
});

const invBlockLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Invoice: write block log', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } }, credentials: AT }
});

// =====================================================================
// B) Stripe-Webhook: Signatur, Abfrage bei Stripe, Betrag, Idempotenz – einziger Weg zu „paid“
// Signatur nach Stripe-Doku „Verify webhook signatures manually“ (gelesen 2026-12-22): Header Stripe-Signature mit t und
// einem oder mehreren v1; HMAC-SHA256(Secret, t + "." + Rohtext) als Hex; ein passendes v1 genügt (Secret-Wechsel);
// Vergleich in fester Laufzeit; höchstens 5 Minuten Abstand zur Uhr. Andere Einträge (v0, secret, payload …) zählen nicht.
// Das Secret liest nur der Crypto-Node aus der Credential; ein Code-Node kann das nicht.
// =====================================================================

const stripeWebhook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Stripe event',
    notes: 'Rohtext als Binary „data“ (rawBody): Stripe signiert die unveränderten Bytes, nicht das gelesene JSON.',
    parameters: { httpMethod: 'POST', path: 'stepsales-stripe', authentication: 'none', responseMode: 'responseNode', options: { rawBody: true } }
  },
  output: [{ json: { headers: { 'stripe-signature': 't=1798000000,v1=abc' }, body: {} } }]
});

const readSignature = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Read signature',
    notes: 'Zerlegt den Header Stripe-Signature und baut den signierten Text t.Rohtext. Entscheidet nichts: abgelehnt wird in „Check signature“.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const bad = [{ json: { ok: false, timestamp: '', signatures: [], signed_payload: '' } }];
const headers = ($input.first().json || {}).headers || {};
const times = [];
const signatures = [];
String(headers['stripe-signature'] || '').split(',').forEach((part) => {
  const i = part.indexOf('=');
  const key = part.slice(0, i).trim();
  const value = part.slice(i + 1).trim();
  if (key === 't') times.push(value);
  if (key === 'v1' && /^[0-9a-f]{64}$/.test(value)) signatures.push(value);
});
if (times.length !== 1 || !/^[0-9]{1,12}$/.test(times[0]) || !signatures.length) return bad;
let text = '';
try { text = (await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'); } catch (e) { text = ''; }
if (!text) return bad;
return [{ json: { ok: true, timestamp: times[0], signatures: signatures, signed_payload: times[0] + '.' + text } }];`
    }
  },
  output: [{ json: { ok: true, timestamp: '1798000000', signatures: ['abc'], signed_payload: '1798000000.{"id":"evt_TEST000000001"}' } }]
});

const signPayload = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: {
    name: 'Sign payload',
    // Fehlt das Secret, läuft es ohne „expected“ weiter und „Check signature“ lehnt ab. Ein Abbruch hier könnte den
    // Fehler-Stopp auslösen, also von außen das Wählen abschalten.
    onError: 'continueRegularOutput',
    notes: 'HMAC-SHA256 mit dem Signing Secret aus der Credential, Ergebnis als Hex.',
    parameters: { action: 'hmac', type: 'SHA256', binaryData: false, value: expr('{{ $json.signed_payload }}'), dataPropertyName: 'expected', encoding: 'hex' },
    credentials: STRIPE_SIGNATURE
  },
  output: [{ json: { ok: true, expected: 'abc' } }]
});

const checkSignature = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Check signature',
    notes: 'Gültig nur, wenn ein v1 zur berechneten Signatur passt und der Zeitstempel höchstens 5 Minuten abweicht. Sonst 400: keine Anfrage an Stripe, keine Buchung.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const TOLERANCE_SECONDS = 300;
const bad = (m) => [{ json: { valid: false, reason: m } }];
const sig = $('Read signature').first().json || {};
if (sig.ok !== true) return bad('signature_missing');
const want = String(($input.first().json || {}).expected || '');
if (!/^[0-9a-f]{64}$/.test(want)) return bad('signature_unavailable');
// Vergleich in fester Laufzeit, immer über alle v1: Die Antwortzeit verrät nichts über die Signatur.
const same = (a, b) => {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
};
let hits = 0;
sig.signatures.forEach((s) => { hits += same(s, want) ? 1 : 0; });
if (!hits) return bad('signature_invalid');
if (Math.abs(Math.floor(DateTime.now().toSeconds()) - Number(sig.timestamp)) > TOLERANCE_SECONDS) return bad('signature_expired');
return [{ json: { valid: true } }];`
    }
  },
  output: [{ json: { valid: true } }]
});

const isSigned = ifElse({
  version: 2.2,
  config: { name: 'Signature valid?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const parseEvent = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Parse event',
    notes: 'Nimmt nur die Event-ID, und zwar aus dem signierten Rohtext. Den Inhalt holt „Stripe: fetch event“ direkt bei Stripe ab.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const signed = String($('Read signature').first().json.signed_payload || '');
let body = null;
try { body = JSON.parse(signed.slice(signed.indexOf('.') + 1)); } catch (e) { body = null; }
body = body || {};
const id = typeof body.id === 'string' ? body.id : '';
if (!/^evt_[A-Za-z0-9]{8,64}$/.test(id)) return [{ json: { ok: false, reason: 'event_id_invalid' } }];
return [{ json: { ok: true, event_id: id } }];`
    }
  },
  output: [{ json: { ok: true, event_id: 'evt_TEST000000001' } }]
});

const isParsed = ifElse({
  version: 2.2,
  config: { name: 'Event id ok?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.ok }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const fetchEvent = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: fetch event',
    notes: 'Zweite Prüfung nach der Signatur: das Event wird mit dem eigenen API-Schlüssel bei Stripe abgefragt. Gefälschte IDs gibt es dort nicht (404).',
    parameters: {
      method: 'GET', url: expr("https://api.stripe.com/v1/events/{{ $json.event_id }}"), authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      options: { response: { response: { fullResponse: true, neverError: true } } }
    },
    credentials: STRIPE
  },
  output: [{ json: { statusCode: 200, body: { id: 'evt_TEST000000001', type: 'invoice.paid', livemode: false, data: { object: { id: 'in_TEST000000001', amount_paid: 177310, currency: 'eur' } } } } }]
});

const verify = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Verify event',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const bad = (m) => [{ json: { valid: false, reason: m } }];
const want = $('Parse event').first().json.event_id;
const res = $input.first().json || {};
if (res.statusCode !== 200) return bad('event_not_found');
const event = res.body || {};
if (event.id !== want || !event.data || !event.data.object) return bad('event_invalid');
return [{ json: { valid: true, event_id: event.id, type: event.type, livemode: event.livemode === true, object: event.data.object } }];`
    }
  },
  output: [{ json: { valid: true, event_id: 'evt_TEST000000001', type: 'invoice.paid', livemode: false, object: { id: 'in_TEST000000001', amount_paid: 177310, currency: 'eur' } } }]
});

const isVerified = ifElse({
  version: 2.2,
  config: { name: 'Event valid?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const respond400 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond 400', parameters: { respondWith: 'json', responseBody: expr('{{ { ok: false, error: $json.reason } }}'), options: { responseCode: 400 } } }
});

const isInvoicePaid = ifElse({
  version: 2.2,
  config: { name: 'invoice.paid?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.type }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'invoice.paid' }], combinator: 'and' } } }
});

const respondIgnored = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond ignored', parameters: { respondWith: 'json', responseBody: expr('{{ { ok: true, ignored: $json.type } }}'), options: { responseCode: 200 } } }
});

const whFindPayment = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Webhook: find payment', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: false, limit: 5, filterByFormula: expr("{Zahlungs-Ref}='{{ String($('Verify event').first().json.object.id || '').replace(/[^A-Za-z0-9_]/g, '') }}'") },
    credentials: AT
  },
  output: [{ json: { id: 'recPAY0000000001', 'Zahlungs-Ref': 'in_TEST000000001', 'Betrag erwartet': 1773.1, Status: 'pending', Testdaten: true, Lead: ['recTESTLEAD000001'], Angebot: ['recOFFER000000001'] } }]
});

const whDecide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Webhook: decide',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const ev = $('Verify event').first().json;
const inv = ev.object;
const all = $('Webhook: find payment').all().map((i) => flat(i.json)).filter((r) => r.id && r['Zahlungs-Ref'] === inv.id);
// #522 (M15): Doppelte Zeilen derselben Rechnung (alter Stand vor dem Upsert) mit gleichem Betrag und Angebot
// gelten als eine Zahlung; gebucht wird die erste. Weichen sie ab, bleibt es bei „ohne Zuordnung“.
const same = (a, b) => Number(a['Betrag erwartet']) === Number(b['Betrag erwartet']) && String((a['Angebot'] || [])[0] || '') === String((b['Angebot'] || [])[0] || '');
const found = all.length > 1 && all.every((r) => same(r, all[0])) ? [all.slice().sort((a, b) => (a['Status'] === 'paid' ? -1 : 0) - (b['Status'] === 'paid' ? -1 : 0))[0]] : all;
const now = DateTime.now().toUTC().toISO();
const log = (stufe, text, msg, leadId) => ({ 'Kurztext': text, 'Zeit': now, 'Stufe': stufe, 'Quelle': 'stripe', 'Workflow': 'StepSales – Zahlung', 'Meldung': msg, 'Lead-ID': leadId || '', 'Testdaten': ev.livemode !== true });
const reply = (body, extra) => [{ json: Object.assign({ _action: extra && extra._log ? 'log' : 'reply', response: body }, extra || {}) }];
if (found.length !== 1) return reply({ ok: true, unknown_invoice: true }, { _log: log('error', 'Stripe-Zahlung ohne Zuordnung · ' + inv.id, 'invoice.paid für ' + inv.id + ' (' + ev.event_id + '): ' + found.length + ' passende Zahlungen in Airtable', '') });
const pay = found[0];
const leadId = (pay['Lead'] || [])[0] || '';
if (pay['Stripe Event-ID'] === ev.event_id || pay['Status'] === 'paid') return reply({ ok: true, duplicate: true });
if ((pay['Testdaten'] === true) === ev.livemode) return reply({ ok: true, mode_mismatch: true }, { _log: log('critical', 'Stripe-Modus passt nicht · ' + inv.id, 'livemode=' + ev.livemode + ', Testdaten=' + (pay['Testdaten'] === true) + ' – nicht gebucht', leadId) });
const got = Math.round(Number(inv.amount_paid || 0)) / 100;
const want = Math.round(Number(pay['Betrag erwartet'] || 0) * 100) / 100;
const exact = String(inv.currency || '').toLowerCase() === 'eur' && Math.round(got * 100) === Math.round(want * 100) && want > 0;
const outOfBand = inv.paid_out_of_band === true || (inv.attempted === false && Number(inv.attempt_count || 0) === 0);
const update = { id: pay.id, 'Stripe Event-ID': ev.event_id, 'Betrag erhalten': got, 'Status': exact ? 'paid' : 'amount_mismatch' };
if (exact) update['Bezahlt am'] = inv.status_transitions && inv.status_transitions.paid_at ? DateTime.fromSeconds(inv.status_transitions.paid_at).toUTC().toISO() : now;
if (outOfBand) update['Methode'] = 'bank_transfer';
const offerId = (pay['Angebot'] || [])[0] || '';
const out = { _action: 'paid', payment: update, response: { ok: true, status: update['Status'] } };
if (exact && offerId && leadId) {
  out.offer = { id: offerId, 'Status': 'paid' };
  out.lead = { id: leadId, 'Status': 'paid' };
} else {
  out._action = 'mismatch';
  out._log = exact
    ? log('error', 'Zahlung ohne Angebot/Lead · ' + inv.id, 'Zahlung ' + pay.id + ' ist bezahlt, aber nicht mit Angebot und Lead verknüpft – Status dort manuell setzen', leadId)
    : log('error', 'Zahlungsbetrag weicht ab · ' + inv.id, 'Erwartet ' + want.toFixed(2) + ' EUR, erhalten ' + got.toFixed(2) + ' ' + String(inv.currency || '').toUpperCase() + ' (' + ev.event_id + ')', leadId);
}
return [{ json: out }];`
    }
  },
  output: [{ json: { _action: 'store', payment: { id: 'recPAY0000000001', Status: 'paid' }, offer: { id: 'recOFFER000000001', Status: 'paid' }, lead: { id: 'recTESTLEAD000001', Status: 'paid' }, response: { ok: true, status: 'paid' } } }]
});

const whRoute = switchCase({
  version: 3.2,
  config: {
    name: 'Webhook: route',
    parameters: { rules: { values: [
      { outputKey: 'paid', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'paid' }], combinator: 'and' } },
      { outputKey: 'mismatch', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'mismatch' }], combinator: 'and' } },
      { outputKey: 'log', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'log' }], combinator: 'and' } },
      { outputKey: 'reply', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'reply' }], combinator: 'and' } }
    ] } }
  }
});

const whPaymentPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Webhook: payment payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Webhook: decide').first().json.payment }];` } }
});

const whUpdatePayment = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Webhook: update payment', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const whOfferPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Webhook: offer payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Webhook: decide').first().json.offer }];` } }
});

const whUpdateOffer = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Webhook: update offer', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const whLeadPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Webhook: lead payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Webhook: decide').first().json.lead }];` } }
});

const whUpdateLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Webhook: update lead', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const whMismatchPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Webhook: mismatch payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Webhook: decide').first().json.payment }];` } }
});

const whUpdateMismatch = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Webhook: mark mismatch', parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});

const whLogPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Webhook: log payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Webhook: decide').first().json._log }];` } }
});

const whLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Webhook: write log', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } }, credentials: AT }
});

const whIsMismatch = ifElse({
  version: 2.2,
  config: { name: 'Webhook: mismatch?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Webhook: decide').first().json._action }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'mismatch' }], combinator: 'and' } } }
});

const whRespond = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond 200', parameters: { respondWith: 'json', responseBody: expr("{{ $('Webhook: decide').first().json.response }}"), options: { responseCode: 200 } } }
});

// =====================================================================
// C) Täglicher Abgleich: nur melden, nie buchen (ADR-0018 Punkt 3)
// =====================================================================

const daily = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Daily 08:30 (Mo-Fr)', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '30 8 * * 1-5' }] } } },
  output: [{ json: {} }]
});

const dailyOpen = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: open invoices',
    parameters: { method: 'GET', url: 'https://api.stripe.com/v1/invoices?status=open&limit=100', authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi', options: {} },
    credentials: STRIPE
  },
  output: [{ json: { data: [] } }]
});

const dailyPaid = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: paid invoices',
    parameters: { method: 'GET', url: expr("https://api.stripe.com/v1/invoices?status=paid&limit=100&created[gte]={{ Math.floor(DateTime.now().minus({ days: 45 }).toSeconds()) }}"), authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi', options: {} },
    credentials: STRIPE
  },
  output: [{ json: { data: [] } }]
});

const dailyPending = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Daily: pending payments', executeOnce: true, alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: "{Status}='pending'", options: { fields: ['Zahlungs-Ref', 'Betrag erwartet', 'Lead', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const dailyBuild = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Daily: build log',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const list = (name) => { const j = $(name).first().json; return Array.isArray(j.data) ? j.data : []; };
const mine = (inv) => inv && inv.metadata && inv.metadata.stepsales === '1';
const now = DateTime.now();
const pending = $('Daily: pending payments').all().map((i) => flat(i.json)).filter((r) => r.id);
const byRef = {};
pending.forEach((p) => { byRef[p['Zahlungs-Ref']] = p; });
const out = [];
list('Stripe: open invoices').filter(mine).forEach((inv) => {
  if (!inv.due_date || DateTime.fromSeconds(inv.due_date) >= now) return;
  const p = byRef[inv.id];
  const due = DateTime.fromSeconds(inv.due_date).setZone('Europe/Berlin').toFormat('dd.MM.yyyy');
  out.push({ json: { 'Kurztext': 'Rechnung überfällig · ' + inv.id, 'Zeit': DateTime.fromSeconds(inv.due_date).toUTC().toISO(), 'Stufe': 'warn', 'Quelle': 'stripe', 'Workflow': 'StepSales – Zahlung', 'Meldung': 'Rechnung ' + (inv.number || inv.id) + ' über ' + (inv.amount_remaining / 100).toFixed(2) + ' EUR war am ' + due + ' fällig und ist offen.', 'Lead-ID': p ? ((p['Lead'] || [])[0] || '') : String((inv.metadata && inv.metadata.lead_id) || ''), 'Testdaten': inv.livemode !== true } });
});
list('Stripe: paid invoices').filter(mine).forEach((inv) => {
  const p = byRef[inv.id];
  if (!p) return;
  out.push({ json: { 'Kurztext': 'Zahlung ohne Webhook · ' + inv.id, 'Zeit': now.toUTC().toISO(), 'Stufe': 'error', 'Quelle': 'stripe', 'Workflow': 'StepSales – Zahlung', 'Meldung': 'Stripe meldet ' + (inv.number || inv.id) + ' als bezahlt, Airtable steht noch auf pending. Webhook prüfen; nicht automatisch gebucht (ADR-0006).', 'Lead-ID': (p['Lead'] || [])[0] || '', 'Testdaten': inv.livemode !== true } });
});
return out;`
    }
  },
  output: [{ json: { Kurztext: 'Rechnung überfällig · in_TEST000000001', Stufe: 'warn', Quelle: 'stripe' } }]
});

const dailyLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Daily: write log', parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: LOG_MATCH, options: { typecast: true } }, credentials: AT }
});

const note = sticky('## StepSales – Zahlung (#20)\nA) Sub-Workflow „Create invoice“: Angebot → Stripe-Rechnung (send_invoice, Zahlungsziel Config.zahlungsziel_tage, Online-Bezahlseite) → Zahlungen pending, Angebot/Lead payment_pending → Stripe verschickt die Rechnung (/send) → Follow-ups payment_link sent/failed. Nur mit Config.payment_enabled = true. Sperren vor jedem Stripe-Aufruf: DNC, Testbetrieb (nur Testdaten), Rechnungsanschrift am Lead vollständig (ADR-0024, ADR-0025).\nB) Webhook /webhook/stepsales-stripe: erst Signatur (Stripe-Signature über den Rohtext, höchstens 5 Minuten alt, Credential „StepSales Stripe Webhook Test“), dann Abfrage des Events bei Stripe, nur invoice.paid, Betrag = erwartet, Idempotenz über Stripe Event-ID → paid (erst Angebot und Lead, die Zahlung zuletzt). Einziger Weg zu paid (ADR-0006).\nC) Täglich: überfällige Rechnungen und bezahlte ohne Webhook → Fehler-Log. Bucht nie.', [createInvoice, stripeWebhook, daily], { color: 4 });

export default workflow('stepsales-zahlung', 'StepSales – Zahlung')
  .add(createInvoice)
  .to(invLoadConfig.to(invFindOffer.to(invFindPayment.to(invFindFollowup.to(invFindLead.to(invFindLeadOffers.to(invPrepare.to(invCanCreate
    .onTrue(invCustomer.to(invCheckMode.to(invInvoice.to(invItems.to(invItem.to(invFinalize.to(invRecheck.to(invRecord.to(invPaymentPayload.to(invStorePayment.to(invOfferNeeded
      .onTrue(invOfferPayload.to(invUpdateOffer.to(invLeadNeeded
        .onTrue(invLeadPayload.to(invUpdateLead.to(invSend)))
        .onFalse(invSend))))
      .onFalse(invSend))))))))))))
    .onFalse(invBlocked
      .onTrue(invBlockLogPayload.to(invBlockLog.to(invReply)))
      .onFalse(invReply))))))))))
  .add(invSend)
  .to(invAfterSend.to(invFuPayload.to(invStoreFu.to(invSendOk
    .onTrue(invResult)
    .onFalse(invSendLogPayload.to(invSendLog.to(invResult)))))))
  .add(stripeWebhook)
  .to(readSignature.to(signPayload.to(checkSignature.to(isSigned
    .onTrue(parseEvent.to(isParsed
    .onTrue(fetchEvent.to(verify.to(isVerified
    .onTrue(isInvoicePaid
      .onTrue(whFindPayment.to(whDecide.to(whRoute
        // #640: Die Zahlung immer zuletzt. An ihr erkennt „Webhook: decide“ eine Wiederholung; scheitert ein Schritt davor,
        // holt die nächste Zustellung von Stripe alles nach.
        .onCase(0, whOfferPayload.to(whUpdateOffer.to(whLeadPayload.to(whUpdateLead.to(whPaymentPayload.to(whUpdatePayment.to(whRespond)))))))
        .onCase(1, whLogPayload.to(whLog.to(whIsMismatch
          .onTrue(whMismatchPayload.to(whUpdateMismatch.to(whRespond)))
          .onFalse(whRespond))))
        // „log“ nutzt dieselben Nodes ab „Webhook: log payload“; „Webhook: mismatch?“ führt dann direkt zur Antwort.
        .onCase(2, whLogPayload)
        .onCase(3, whRespond))))
      .onFalse(respondIgnored))
    .onFalse(respond400))))
    .onFalse(respond400)))
    .onFalse(respond400)))))
  .add(daily)
  .to(dailyOpen.to(dailyPaid.to(dailyPending.to(dailyBuild.to(dailyLog)))))
  .add(note);
