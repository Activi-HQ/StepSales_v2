import { workflow, node, trigger, ifElse, switchCase, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Zahlung“ (#20, ADR-0006, ADR-0018). Webhook-Echtheit per Abfrage des Events bei Stripe (kein Webhook-Secret, keine Server-Variablen).
// Vertrag: docs/contracts/zahlung.md

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_ZAHLUNGEN = { __rl: true, mode: 'id', value: 'tbltUaSlEoArrQpgW', cachedResultName: 'Zahlungen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const STRIPE = { stripeApi: newCredential('StepSales Stripe') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const LOG_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

// =====================================================================
// A) Rechnung aus Angebot (Sub-Workflow; Eingabe angebot_id, email)
// =====================================================================

const createInvoice = trigger({
  type: 'n8n-nodes-base.executeWorkflowTrigger',
  version: 1.1,
  config: { name: 'Create invoice', parameters: { inputSource: 'jsonExample', jsonExample: '{"angebot_id": "call-TEST-0001:create_offer:2", "email": "kunde@example.com"}' } },
  output: [{ json: { angebot_id: 'call-TEST-0001:create_offer:2', email: 'kunde@example.com' } }]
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
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: true, filterByFormula: expr("FIND('{{ String($('Create invoice').first().json.angebot_id || '').replace(/'/g, '') }}', ARRAYJOIN({Angebot}))") },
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
if (cfg.payment_enabled !== 'true') return fail('payment_not_enabled', 'Zahlung ist nicht freigeschaltet (Config.payment_enabled)');
const offer = rows('Invoice: find offer')[0];
if (!offer) return fail('offer_not_found', 'Angebot nicht gefunden');
const lead = rows('Invoice: get lead')[0];
const leadId = (offer['Lead'] || [])[0] || '';
if (!lead || lead.id !== leadId) return fail('lead_not_found', 'Lead zum Angebot fehlt');
const email = String(input.email || '').trim();
if (!/^[^@\\s]+@[^@\\s]+[.][^@\\s]+$/.test(email)) return fail('invalid_email', 'E-Mail ungültig');
const open = rows('Invoice: find payment').find((p) => p['Status'] === 'pending' && p['Zahlungslink']);
if (open) return [{ json: { _action: 'reply', response: { ok: true, data: { payment_ref: open['Zahlungs-Ref'], link: open['Zahlungslink'], amount: open['Betrag erwartet'], existing: true } } } }];
if (rows('Invoice: find payment').some((p) => p['Status'] === 'paid')) return fail('already_paid', 'Angebot ist bereits bezahlt');
if (!['sent', 'accepted', 'payment_pending'].includes(offer['Status'])) return fail('offer_not_open', 'Angebot ist nicht offen');
const today = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin').toISODate();
if (offer['Gültig bis'] && String(offer['Gültig bis']) < today) return fail('offer_expired', 'Angebot ist abgelaufen');
const net = Math.round(Number(offer['Endpreis']) * 100);
if (!(net > 0)) return fail('price_missing', 'Endpreis fehlt');
const taxRate = String(cfg.stripe_tax_rate_id || '');
if (!/^txr_[A-Za-z0-9]+$/.test(taxRate)) return fail('tax_rate_missing', 'Config.stripe_tax_rate_id fehlt');
const days = Math.max(1, Math.min(60, Number(cfg.zahlungsziel_tage || 14)));
const ref = 'SS-' + offer.id + '-' + offer['Angebot-ID'].replace(/[^A-Za-z0-9]/g, '').slice(0, 150);
const leistung = DateTime.now().setZone(cfg.timezone || 'Europe/Berlin').toFormat('dd.MM.yyyy');
const brand = cfg.rechnung_fusszeile || 'StepSales, eine Marke der Step2Job GmbH';
const enc = (pairs) => pairs.map((p) => encodeURIComponent(p[0]) + '=' + encodeURIComponent(String(p[1]))).join('&');
const meta = [['metadata[stepsales]', '1'], ['metadata[angebot_id]', offer['Angebot-ID']], ['metadata[lead_id]', lead.id], ['metadata[zahlungs_ref]', ref]];
return [{ json: {
  _action: 'create',
  ref: ref,
  idem: ref,
  test: lead['Testdaten'] === true || offer['Testdaten'] === true,
  offer_id: offer.id,
  lead_id: lead.id,
  customer_form: enc([['email', email], ['name', String(lead['Firma'] || '').slice(0, 200)], ['preferred_locales[]', 'de']].concat(meta)),
  invoice_form: enc([['collection_method', 'send_invoice'], ['days_until_due', days], ['currency', 'eur'], ['auto_advance', 'false'], ['pending_invoice_items_behavior', 'exclude'], ['default_tax_rates[]', taxRate], ['footer', brand], ['description', 'Angebot ' + offer['Angebot-ID']], ['custom_fields[0][name]', 'Leistungsdatum'], ['custom_fields[0][value]', leistung], ['rendering[pdf][page_size]', 'a4']].concat(meta)),
  item_form: enc([['amount', net], ['currency', 'eur'], ['description', String(cfg.rechnung_position || 'Multiposting-Paket laut Angebot') + ' (' + offer['Angebot-ID'] + ')']]),
} }];`
    }
  },
  output: [{ json: { _action: 'create', ref: 'SS-callTEST0001createoffer2', idem: 'SS-callTEST0001createoffer2', test: true, offer_id: 'recOFFER000000001', lead_id: 'recTESTLEAD000001', customer_form: 'email=x', invoice_form: 'currency=eur', item_form: 'amount=149000' } }]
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
  output: [{ json: { id: 'cus_TEST000000001' } }]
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

const invItem = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: {
    name: 'Stripe: add item',
    parameters: {
      method: 'POST', url: 'https://api.stripe.com/v1/invoiceitems', authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-item") }] },
      sendBody: true, contentType: 'raw', rawContentType: 'application/x-www-form-urlencoded', body: expr("customer={{ $json.customer }}&invoice={{ $json.id }}&{{ $('Invoice: prepare').first().json.item_form }}"),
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
    name: 'Stripe: finalize invoice',
    parameters: {
      method: 'POST', url: expr("https://api.stripe.com/v1/invoices/{{ $('Stripe: create invoice').first().json.id }}/finalize"), authentication: 'predefinedCredentialType', nodeCredentialType: 'stripeApi',
      sendHeaders: true, headerParameters: { parameters: [{ name: 'Idempotency-Key', value: expr("{{ $('Invoice: prepare').first().json.idem }}-fin") }] },
      options: {}
    },
    credentials: STRIPE
  },
  output: [{ json: { id: 'in_TEST000000001', status: 'open', total: 177310, currency: 'eur', livemode: false, due_date: 1765000000, hosted_invoice_url: 'https://invoice.stripe.com/i/test', number: 'TEST-0001' } }]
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
return [{ json: {
  payment: { 'Zahlungs-Ref': inv.id, 'Betrag erwartet': amount, 'Status': 'pending', 'Zahlungslink': inv.hosted_invoice_url, 'Testdaten': p.test, 'Lead': [p.lead_id], 'Angebot': [p.offer_id] },
  offer: { id: p.offer_id, 'Status': 'payment_pending' },
  lead: { id: p.lead_id, 'Status': 'payment_pending' },
  lead_update: !['paid', 'onboarding_pending', 'fulfilled', 'dnc', 'closed_lost', 'no_fit'].includes(String(($('Invoice: get lead').first().json.fields || $('Invoice: get lead').first().json)['Status'] || '')),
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
  config: { name: 'Invoice: store payment', parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, columns: AUTO, options: { typecast: true } }, credentials: AT }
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
  config: { name: 'Invoice: result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: build records').first().json.response }];` } }
});

const invReply = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Invoice: reply', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Invoice: prepare').first().json.response }];` } }
});

// =====================================================================
// B) Stripe-Webhook: Echtheit per Abfrage bei Stripe, Betrag, Idempotenz – einziger Weg zu „paid“
// =====================================================================

const stripeWebhook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Stripe event',
    parameters: { httpMethod: 'POST', path: 'stepsales-stripe', authentication: 'none', responseMode: 'responseNode', options: {} }
  },
  output: [{ json: { headers: {}, body: { id: 'evt_TEST000000001' } } }]
});

const parseEvent = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Parse event',
    notes: 'Nimmt nur die Event-ID aus dem Aufruf. Inhalt wird nicht vertraut: "Verify event" holt das Event direkt bei Stripe ab.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const body = $input.first().json.body || {};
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
    notes: 'Echtheit statt Signatur: das Event wird mit dem eigenen API-Schlüssel bei Stripe abgefragt. Gefälschte IDs gibt es dort nicht (404).',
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
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ZAHLUNGEN, returnAll: false, limit: 2, filterByFormula: expr("{Zahlungs-Ref}='{{ String($('Verify event').first().json.object.id || '').replace(/[^A-Za-z0-9_]/g, '') }}'") },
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
const found = $('Webhook: find payment').all().map((i) => flat(i.json)).filter((r) => r.id);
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

const note = sticky('## StepSales – Zahlung (#20)\nA) Sub-Workflow „Create invoice“: Angebot → Stripe-Rechnung (send_invoice, Zahlungsziel Config.zahlungsziel_tage, Online-Bezahlseite) → Zahlungen pending, Angebot/Lead payment_pending. Nur mit Config.payment_enabled = true.\nB) Webhook /webhook/stepsales-stripe: Event wird bei Stripe abgefragt (kein Webhook-Secret nötig), nur invoice.paid, Betrag = erwartet, Idempotenz über Stripe Event-ID → paid. Einziger Weg zu paid (ADR-0006).\nC) Täglich: überfällige Rechnungen und bezahlte ohne Webhook → Fehler-Log. Bucht nie.', [createInvoice, stripeWebhook, daily], { color: 4 });

export default workflow('stepsales-zahlung', 'StepSales – Zahlung')
  .add(createInvoice)
  .to(invLoadConfig.to(invFindOffer.to(invFindPayment.to(invFindLead.to(invPrepare.to(invCanCreate
    .onTrue(invCustomer.to(invInvoice.to(invItem.to(invFinalize.to(invRecord.to(invPaymentPayload.to(invStorePayment.to(invOfferPayload.to(invUpdateOffer.to(invLeadNeeded
      .onTrue(invLeadPayload.to(invUpdateLead.to(invResult)))
      .onFalse(invResult)))))))))))
    .onFalse(invReply)))))))
  .add(stripeWebhook)
  .to(parseEvent.to(isParsed
    .onTrue(fetchEvent.to(verify.to(isVerified
    .onTrue(isInvoicePaid
      .onTrue(whFindPayment.to(whDecide.to(whRoute
        .onCase(0, whPaymentPayload.to(whUpdatePayment.to(whOfferPayload.to(whUpdateOffer.to(whLeadPayload.to(whUpdateLead.to(whRespond)))))))
        .onCase(1, whMismatchPayload.to(whUpdateMismatch.to(whLogPayload)))
        .onCase(2, whLogPayload.to(whLog.to(whRespond)))
        .onCase(3, whRespond))))
      .onFalse(respondIgnored))
    .onFalse(respond400))))
    .onFalse(respond400)))
  .add(daily)
  .to(dailyOpen.to(dailyPaid.to(dailyPending.to(dailyBuild.to(dailyLog)))))
  .add(note);
