// GENERATED FROM n8n/workflows/templates/lead-quellen-theirstack.template.ts – do not edit
// src/lead-quellen-theirstack.ts by hand. Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py
// (embeds lib/lead-core.js, lib/theirstack-core.js, config/theirstack.json, search terms, blocklist).
// Test agent/tests/test_lead_quellen_theirstack.py checks it is up to date.
//
// "StepSales – Lead-Quellen (TheirStack)" (#254, #217, ADR-0030). Three starts: manual, webhook
// (header secret) and an hourly schedule that runs only in the hour from Config.
// Manual: NUR_ZAEHLEN = true counts and plans, reads no ad, writes nothing.
// Webhook and schedule: only with Config scraping_enabled = true; they write only with
// scraping_schreiben = true. Cost caps of the rules are checked before anything is counted.
// Rules come from Airtable (Lead-Regeln with Lieferant = theirstack); hard limits live in theirstack-core.js.
// Writes Quell-Läufe, Firmen, Stellenanzeigen and one info line in Fehler-Log. Creates no Leads, does not dial.
import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_RUNS = { __rl: true, mode: 'id', value: 'tbl0K4k27sAczQhtM', cachedResultName: 'Quell-Läufe' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const TS = { httpHeaderAuth: newCredential('Theirstack') };
const RUN_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Lauf-ID'], schema: [{ id: 'Lauf-ID', displayName: 'Lauf-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AD_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Anzeigen-Key'], schema: [{ id: 'Anzeigen-Key', displayName: 'Anzeigen-Key', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const PRE = `__LIB__
__TSLIB__
`;

const start = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Lauf starten', parameters: {} },
  output: [{ json: {} }]
});

const hook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Start per Webhook',
    parameters: { httpMethod: 'POST', path: 'stepsales-scraping-start', authentication: 'headerAuth', responseMode: 'responseNode', options: {} },
    credentials: { httpHeaderAuth: newCredential('StepSales Scraping Secret') }
  },
  output: [{ json: { headers: {}, body: { regel_ids: ['recREGELTEST00001'] } } }]
});

const tick = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Zeitplan', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '5 * * * *' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const checkRequest = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anfrage prüfen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Body: {} or { regel_ids: ['rec…'] } with 1 to 20 ids. Anything else gets 400 and starts nothing.
const res = theirStackStartRequest(($input.first().json || {}).body);
return [{ json: res }];`
    }
  },
  output: [{ json: { ok: true, regel_ids: ['recREGELTEST00001'] } }]
});

const isValidRequest = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Anfrage gültig?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.ok === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { ok: true, regel_ids: [] } }]
});

const respondAccepted = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort 202',
    parameters: { respondWith: 'json', responseBody: expr('{{ { angenommen: true, regel_ids: $json.regel_ids } }}'), options: { responseCode: 202 } }
  }
});

const respond400 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort 400',
    parameters: { respondWith: 'json', responseBody: expr('{{ { angenommen: false, fehler: $json.error } }}'), options: { responseCode: 400 } }
  }
});

const settings = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Einstellungen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Schalter: true = nur zählen und rechnen. Liest keine Anzeige, schreibt nichts.
// Für den Schreiblauf in n8n auf false stellen (eigene Freigabe des Owners). Im Repo bleibt der Wert true.
// Gilt nur für den Hand-Start. Webhook und Zeitplan schreiben nur mit Config scraping_schreiben = true.
const NUR_ZAEHLEN = true;
const trigger = $('Start per Webhook').isExecuted ? 'webhook' : ($('Zeitplan').isExecuted ? 'zeitplan' : 'manuell');
const regelIds = trigger === 'webhook' ? ($('Anfrage prüfen').first().json.regel_ids || []) : [];
const now = DateTime.now();
const berlin = now.setZone('Europe/Berlin');
const exec = typeof $execution !== 'undefined' && $execution && $execution.id ? String($execution.id) : 'ohne-id';
return [{ json: { nur_zaehlen: NUR_ZAEHLEN, trigger: trigger, regel_ids: regelIds, started_at: now.toISO(), stamp: berlin.toFormat('yyyyLLdd-HHmmss'), monat: berlin.toFormat('yyyy-LL'), clock: { hour: berlin.hour, weekday: berlin.weekday }, ausfuehrung: exec } }];`
    }
  },
  output: [{ json: { nur_zaehlen: true, trigger: 'manuell', regel_ids: [], started_at: '2026-12-10T14:00:00.000+01:00', stamp: '20261210-140000', monat: '2026-12', clock: { hour: 14, weekday: 4 }, ausfuehrung: '1001' } }]
});

const readConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Config lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, filterByFormula: "OR({Schlüssel} = 'scraping_enabled', {Schlüssel} = 'scraping_schreiben', {Schlüssel} = 'theirstack_usd_je_credit', {Schlüssel} = 'scraping_zeitplan_stunde', {Schlüssel} = 'scraping_zeitplan_wochentag', {Schlüssel} = 'theirstack_original_url')", options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCFGTEST000001', 'Schlüssel': 'scraping_enabled', Wert: 'false' } }]
});

const startCheck = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Start prüfen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const einst = $('Einstellungen').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const items = $('Config lesen').all().map((i) => i.json || {});
// Fail closed: an unreadable Config is "off" for webhook and schedule.
const broken = items.some((j) => j.error);
const cfg = theirStackConfig(broken ? [] : items.map(flat));
const start = theirStackStart(cfg, einst.trigger, einst.clock, einst.nur_zaehlen);
if (start.go) return [{ json: Object.assign({ _op: 'go', regel_ids: einst.regel_ids, clock: einst.clock, monat: einst.monat, original_url: cfg.theirstack_original_url === 'true' }, start) }];
if (!start.log) return [];
return [{ json: {
  'Kurztext': 'Lead-Quellen (TheirStack) · Start abgelehnt · ' + start.reason,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'warn',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – Lead-Quellen (TheirStack)',
  'Meldung': 'Start über ' + (einst.trigger || '?') + ' abgelehnt: ' + start.reason + (broken ? ' (Config nicht lesbar)' : ''),
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { _op: 'go', go: true, trigger: 'manuell', nur_zaehlen: true, usd_per_credit: null, weekday: null, regel_ids: [], clock: { hour: 14, weekday: 4 }, monat: '2026-12' } }]
});

const isGo = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Start frei?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr("{{ $json._op === 'go' }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { _op: 'go' } }]
});

const lockRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Sperre vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Sperre gegen parallele Läufe: eine Zeile je Start, der früheste Start der letzten
// THEIRSTACK_LOCK_MINUTES läuft, jeder andere bricht ab.
const einst = $('Einstellungen').first().json;
return [{ json: {
  'Kurztext': THEIRSTACK_LOCK_PREFIX + 'ts-' + einst.stamp + ' · ' + einst.ausfuehrung,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'info',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – Lead-Quellen (TheirStack)',
  'Meldung': 'Start über ' + einst.trigger + '. Sperre für andere Starts: ' + THEIRSTACK_LOCK_MINUTES + ' Minuten.',
  'Ausführungs-ID': einst.ausfuehrung,
  'Erledigt': true,
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { Kurztext: 'Lead-Quellen (TheirStack) · Start · ts-20261210-140000 · 1001', Stufe: 'info' } }]
});

const lockWrite = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Sperre setzen',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOCKTEST00001' } }]
});

const lockWait = node({
  type: 'n8n-nodes-base.wait',
  version: 1.1,
  config: { name: 'Warten', parameters: { resume: 'timeInterval', amount: 10, unit: 'seconds' } },
  output: [{ json: { id: 'recLOCKTEST00001' } }]
});

const lockRead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Sperren lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, returnAll: true, filterByFormula: "AND({Workflow} = 'StepSales – Lead-Quellen (TheirStack)', FIND('Lead-Quellen (TheirStack) · Start · ', {Kurztext}) = 1, IS_AFTER({Zeit}, DATEADD(NOW(), -30, 'minutes')))", options: { fields: ['Kurztext', 'Zeit'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOCKTEST00001', Kurztext: 'Lead-Quellen (TheirStack) · Start · ts-20261210-140000 · 1001', Zeit: '2026-12-10T13:00:00.000Z' } }]
});

const lockCheck = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Sperre prüfen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const mine = $('Sperre vorbereiten').first().json['Kurztext'];
const flat = (j) => Object.assign({ id: j.id, createdTime: j.createdTime }, j.fields || j);
const items = $('Sperren lesen').all().map((i) => i.json || {});
// Fail closed: unreadable locks or a failed write stop this run.
const wrote = $('Sperre setzen').all().some((i) => i.json && i.json.id && !i.json.error);
const res = items.some((j) => j.error) || !wrote
  ? { go: false, reason: 'sperre_nicht_lesbar', winner: null }
  : theirStackLockWinner(items.map(flat), mine, DateTime.now().toISO());
if (res.go) return [{ json: { _op: 'go' } }];
const einst = $('Einstellungen').first().json;
return [{ json: {
  'Kurztext': 'Lead-Quellen (TheirStack) · Start abgelehnt · ' + res.reason,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': 'warn',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – Lead-Quellen (TheirStack)',
  'Meldung': 'Start über ' + einst.trigger + ' abgebrochen: ' + res.reason + (res.winner ? ' (läuft: ' + res.winner + ')' : ''),
  'Ausführungs-ID': einst.ausfuehrung,
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { _op: 'go' } }]
});

const isLockFree = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Sperre frei?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr("{{ $json._op === 'go' }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { _op: 'go' } }]
});

// Own node, not "Abbruch protokollieren": after a refused lock the run must free its own line.
const logLockRefused = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Sperre-Abbruch protokollieren',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000004' } }]
});

const logRefused = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Abbruch protokollieren',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000002' } }]
});

const balanceBefore = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Guthaben vorher',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: { method: 'GET', url: 'https://api.theirstack.com/v1/billing/credit-balance', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', options: {} },
    credentials: TS
  },
  output: [{ json: { credits: 350, used_credits: 82, credits_left: 268 } }]
});

const readCampaigns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagnen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: true, options: { fields: ['Kampagne', 'Kampagnen-ID', 'Status'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', 'Kampagnen-ID': 'K1_TEST', Status: 'Entwurf' } }]
});

const readRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regeln lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', Regel: 'TEST K1', Kampagne: ['recKAMPTEST00001'], Aktiv: true, 'Scraping aktiv': true, Lieferant: 'theirstack', Quellen: ['indeed'], 'Anzeige Alter bis Tage': 7, 'Limit Anzeigen je Lauf': 10 } }]
});

const readKnown = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true, filterByFormula: "LEFT({Quell-ID}, 3) = 'ts-'", options: { fields: ['Anzeigen-Key', 'Quell-ID', 'TheirStack Datensatz'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', 'Anzeigen-Key': 'indeed:ts-1', 'Quell-ID': 'ts-1' } }]
});

const readMonthRuns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quell-Läufe des Monats lesen',
    executeOnce: true,
    alwaysOutputData: true,
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, returnAll: true, filterByFormula: expr("AND({Provider} = 'theirstack', DATETIME_FORMAT(SET_TIMEZONE({Gestartet}, 'Europe/Berlin'), 'YYYY-MM') = '{{ $('Einstellungen').first().json.monat }}')"), options: { fields: ['Lauf-ID', 'Credits verbraucht', 'Gestartet'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUNTEST000002', 'Lauf-ID': 'indeed:ts-20261201-060500-K1_TEST-0-7', 'Credits verbraucht': 12 } }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Töpfe planen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const TERMS = __TERMS__;
const CFG = __TS_CONFIG__;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
const start = $('Start prüfen').first().json;
const auto = start.trigger !== 'manuell';
const rules = rows('Lead-Regeln lesen');
const campaigns = rows('Kampagnen lesen');
const res = theirStackPots(rules, campaigns, { terms: TERMS, search: CFG.suche });
// Fail closed: without the runs of this month no cap can be checked.
const runItems = $('Quell-Läufe des Monats lesen').all().map((i) => i.json || {});
const runsBroken = runItems.some((j) => j.error);
const capped = runsBroken
  ? { pots: [], skipped: [], errors: [{ rule: 'alle Regeln', error: 'quell_laeufe_nicht_lesbar' }] }
  : theirStackCaps(res.pots, rules, campaigns, runItems.map(flat).filter((r) => r.id), start);
const planErrors = res.errors.concat(capped.errors).map((e) => e.rule + ': ' + e.error);
const out = [];
if (capped.pots.length) {
  const known = rows('Stellenanzeigen lesen').map((r) => r['Quell-ID']).filter(Boolean);
  const ids = theirStackJobIds(known);
  capped.pots.forEach((p) => {
    // Already stored ads are not counted: the count is what a read could still deliver.
    const body = Object.assign({}, p.filters);
    if (ids.length) body.job_id_not = ids;
    out.push({ json: { pot: p, count_body: body, plan_errors: planErrors } });
  });
} else if (!auto) {
  // Fail closed and visible: without a pot a manual run stops here. The lock runs out after
  // THEIRSTACK_LOCK_MINUTES.
  throw new Error('Kein Topf für TheirStack. ' + (planErrors.join('; ') || capped.skipped.map((x) => x.rule + ': ' + x.reason).join('; ') || 'Keine aktive Regel mit Lieferant theirstack und Scraping aktiv.'));
}
// Webhook and schedule: a rule stopped by a cap or a missing value goes to the Fehler-Log as
// error, so "Alert" reports it. The line comes last: the pots keep their item index for "Zählen".
if (auto && planErrors.length) {
  out.push({ json: {
    'Kurztext': 'Lead-Quellen (TheirStack) · Regel gestoppt · ' + planErrors.length,
    'Zeit': DateTime.now().toUTC().toISO(),
    'Stufe': 'error',
    'Quelle': 'n8n',
    'Workflow': 'StepSales – Lead-Quellen (TheirStack)',
    'Meldung': ('Start über ' + start.trigger + ', Lauf ts-' + $('Einstellungen').first().json.stamp + '\\n' + planErrors.map((e) => '- ' + e).join('\\n')).slice(0, 90000),
    'Testdaten': false,
  } });
}
// Nothing to count and nothing to report: one item so that the lock is released.
if (!out.length) out.push({ json: { _op: 'frei' } });
return out;`
    }
  },
  output: [{ json: { pot: { key: 'K1_TEST|0-7|indeed', label: 'K1_TEST · letzte 7 Tage · indeed', fundort: 'indeed', rule_limit: 10 }, count_body: { job_country_code_or: ['DE'], posted_at_max_age_days: 7 }, plan_errors: [] } }]
});

const hasPot = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Topf?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.pot }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { pot: { key: 'K1_TEST|0-7|indeed' } } }]
});

const hasNotice = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Meldung?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.Kurztext }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { Kurztext: 'Lead-Quellen (TheirStack) · Regel gestoppt · 1' } }]
});

const logPlan = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Planung melden',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000003' } }]
});

const count = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Zählen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: 'https://api.theirstack.com/v1/jobs/search/count', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr('{{ JSON.stringify($json.count_body) }}'),
      options: { batching: { batch: { batchSize: 1, batchInterval: 1500 } }, timeout: 120000 }
    },
    credentials: TS
  },
  output: [{ json: { total_jobs: 12, total_companies: 9 } }]
});

const allocate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Budget verteilen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const CFG = __TS_CONFIG__;
const einst = $('Einstellungen').first().json;
const start = $('Start prüfen').first().json;
// Pots come first in "Töpfe planen"; a Fehler-Log line, if any, is last and has no pot.
const planned = $('Töpfe planen').all().map((i) => i.json).filter((j) => j.pot);
const idxOf = (pi) => (Array.isArray(pi) ? (pi[0] && pi[0].item) : (pi && pi.item)) || 0;
const errText = (o) => String((o.error && (o.error.message || o.error.description)) || o.error || 'keine Zahl').slice(0, 200);
const counts = Object.create(null);
const errors = (planned[0] && planned[0].plan_errors || []).slice();
let countCost = 0;
$('Zählen').all().forEach((item) => {
  const p = planned[idxOf(item.pairedItem)];
  if (!p) return;
  const o = item.json || {};
  if (o.error || typeof o.total_jobs !== 'number') { errors.push('Zählung ' + p.pot.key + ': ' + errText(o)); return; }
  counts[p.pot.key] = o.total_jobs;
  // A count costs one credit when at least one ad matches (API reference "Counting results").
  if (o.total_jobs > 0) countCost += 1;
});
const bal = $('Guthaben vorher').first().json || {};
const before = typeof bal.credits_left === 'number' ? bal.credits_left : null;
if (before === null) errors.push('Guthaben vorher nicht lesbar: ' + errText(bal));
// Fail closed: without a balance nothing is read. Counts are paid from the same balance and cap.
const budget = before === null ? 0 : Math.max(0, Math.min(before, THEIRSTACK_MAX_CREDITS_PER_RUN) - countCost);
const pots = planned.map((p) => p.pot);
const alloc = theirStackBudget(pots, counts, { budget: budget, receivers: CFG.umlegen_an_kampagnen });
alloc.errors.forEach((e) => { if (!(e.key in counts) && !errors.some((x) => x.indexOf('Zählung ' + e.key + ':') === 0)) errors.push(e.key + ': ' + e.error); });
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const known = $('Stellenanzeigen lesen').all().map((i) => flat(i.json)).filter((r) => r.id).map((r) => r['Quell-ID']).filter(Boolean);
const byKey = Object.create(null);
pots.forEach((p) => { byKey[p.key] = p; });
const requests = [];
let unsafe = 0;
alloc.pots.forEach((a) => {
  const r = theirStackRequests(byKey[a.key], a.read, known);
  unsafe = r.unsafe_ids;
  if (r.error) errors.push(a.key + ': ' + r.error);
  r.requests.forEach((body, i) => requests.push({ json: { _op: 'read', pot_key: a.key, request: i + 1, body: body } }));
});
// The rule id at the end keeps the monthly spend with the rule (theirStackRunRule, #217).
const runId = (p) => p.fundort + ':ts-' + einst.stamp + '-' + p.campaign_key + '-' + p.age_from + '-' + p.age_to + '-' + p.rule_id;
const summary = {
  _op: 'summary',
  nur_zaehlen: start.nur_zaehlen !== false,
  trigger: start.trigger,
  run: 'ts-' + einst.stamp,
  started_at: einst.started_at,
  guthaben_vorher: before,
  kosten_zaehlen: countCost,
  budget_lesen: alloc.budget,
  zu_lesen: alloc.total_read,
  ungenutzt: alloc.unused,
  abrufe: requests.length,
  bekannte_anzeigen: known.length,
  nicht_ausschliessbar: unsafe,
  toepfe: alloc.pots.map((a) => ({ key: a.key, run_id: runId(byKey[a.key]), topf: a.label, vorhanden: a.available, geplant: a.planned, umgelegt: a.moved, zu_lesen: a.read })),
  fehler: errors,
  versionen: { lead_core: LEAD_CORE_VERSION, theirstack_core: THEIRSTACK_CORE_VERSION },
};
const out = [{ json: summary }];
// Fail closed: only an explicit false reads and writes.
if (start.nur_zaehlen !== false) return out;
return out.concat(requests);`
    }
  },
  output: [{ json: { _op: 'summary', nur_zaehlen: true, run: 'ts-20261210-140000', guthaben_vorher: 268, kosten_zaehlen: 1, budget_lesen: 267, zu_lesen: 10, ungenutzt: 257, toepfe: [], fehler: [] } }]
});

const isRead = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Lesen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr("{{ $json._op === 'read' }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { _op: 'read', pot_key: 'K1_TEST|0-7|indeed', request: 1, body: { limit: 10, offset: 0 } } }]
});

// The reads are paid when TheirStack delivers, but "Quell-Läufe speichern" comes only after
// "Aufbereiten". So the most this run can cost is written first (#217): a run that breaks off in
// between still counts for the monthly cap. "Quell-Läufe speichern" replaces the line by Lauf-ID.
const reserveRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Verbrauch vormerken',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const sum = $('Budget verteilen').first().json;
const start = $('Start prüfen').first().json;
const usd = typeof start.usd_per_credit === 'number' && start.usd_per_credit > 0 ? start.usd_per_credit : null;
const planned = Object.create(null);
$('Töpfe planen').all().forEach((i) => { if (i.json.pot) planned[i.json.pot.key] = i.json.pot; });
return sum.toepfe.map((t) => {
  const credits = t.zu_lesen + (typeof t.vorhanden === 'number' && t.vorhanden > 0 ? 1 : 0);
  const row = {
    'Lauf-ID': t.run_id,
    'Quelle': planned[t.key].fundort,
    'Provider': 'theirstack',
    'Provider Run-ID': t.run_id,
    'Status': 'running',
    'Gestartet': sum.started_at,
    'Fehler': 'Vorgemerkt vor dem Lesen. Bleibt das stehen, ist der Lauf abgebrochen; Credits verbraucht ist dann der Höchstwert.',
    'Testdaten': false,
    'Topf': t.topf,
    'Credits geplant': t.geplant,
    'Credits umgelegt': t.umgelegt,
    'Credits verbraucht': credits,
    'Kampagne': [planned[t.key].campaign_id],
  };
  if (usd !== null) row['Kosten USD'] = Math.round(credits * usd * 10000) / 10000;
  return { json: row };
});`
    }
  },
  output: [{ json: { 'Lauf-ID': 'indeed:ts-20261210-140000-K1_TEST-0-7', Status: 'running', 'Credits verbraucht': 11 } }]
});

// No onError: if the line cannot be written, nothing is read and nothing is paid.
const saveReserve = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quell-Läufe vormerken',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, columns: RUN_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUNTEST000001', fields: { 'Lauf-ID': 'indeed:ts-20261210-140000-K1_TEST-0-7' } } }]
});

const requests = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Abrufe',
    parameters: {
      mode: 'runOnceForAllItems',
      // Same items in the same order as in "Aufbereiten", which finds the request by its index.
      jsCode: `return $('Budget verteilen').all().filter((i) => i.json._op === 'read').map((i) => ({ json: i.json }));`
    }
  },
  output: [{ json: { _op: 'read', pot_key: 'K1_TEST|0-7|indeed', request: 1, body: { limit: 10, offset: 0 } } }]
});

const readAds = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Anzeigen lesen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: 'https://api.theirstack.com/v1/jobs/search', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr('{{ JSON.stringify($json.body) }}'),
      options: { batching: { batch: { batchSize: 1, batchInterval: 1500 } }, timeout: 120000 }
    },
    credentials: TS
  },
  output: [{ json: { data: [{ id: 1, job_title: 'TEST Buchhalter (m/w/d)', source_url: 'https://de.indeed.com/viewjob?jk=TEST', company_object: { name: 'TEST Muster GmbH' } }], metadata: {} } }]
});

const readFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: { fields: ['Name', 'Firmen-Schlüssel', 'PLZ', 'Website-Domain', 'Website-Domain Quelle', 'Straße', 'Firmenadresse (Quelle)', 'Telefone', 'Ausschlüsse'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001', Name: 'TEST Alt GmbH', 'Firmen-Schlüssel': 'testalt' } }]
});

const build = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Aufbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const TERMS = __TERMS__;
const BLOCKLIST = __BLOCKLIST__;
const sum = $('Budget verteilen').first().json;
const reqs = $('Budget verteilen').all().map((i) => i.json).filter((j) => j._op === 'read');
const withOriginalUrl = $('Start prüfen').first().json.original_url === true;
const planned = Object.create(null);
$('Töpfe planen').all().forEach((i) => { if (i.json.pot) planned[i.json.pot.key] = i.json.pot; });
const now = DateTime.now();
const nowIso = now.toISO();
// #499: Stand-Datum des Abrufs, einheitlich in Europe/Berlin (Stichtag der Agentin).
const today = now.setZone('Europe/Berlin').toISODate();
const idxOf = (pi) => (Array.isArray(pi) ? (pi[0] && pi[0].item) : (pi && pi.item)) || 0;
const pots = Object.create(null);
sum.toepfe.forEach((t) => { pots[t.key] = Object.assign({}, t, { fundort: planned[t.key].fundort, campaign_id: planned[t.key].campaign_id, gelesen: 0, gueltig: 0, errors: [] }); });
const postings = [];
const extras = Object.create(null);
const raw = Object.create(null);
const seen = new Set();
$('Anzeigen lesen').all().forEach((item) => {
  const rq = reqs[idxOf(item.pairedItem)];
  if (!rq) return;
  const pot = planned[rq.pot_key];
  const stat = pots[rq.pot_key];
  const o = item.json || {};
  if (o.error || !Array.isArray(o.data)) { stat.errors.push('Abruf ' + rq.request + ': ' + String((o.error && (o.error.message || o.error.description)) || o.error || 'keine Daten').slice(0, 200)); return; }
  o.data.forEach((job) => {
    // Every delivered ad is paid, so every one is counted and stored, with the reason if it does not fit.
    stat.gelesen += 1;
    const m = mapTheirStackItem(job, { allowedSources: [pot.fundort] });
    const res = normalizePosting(m.item, { source: m.source, fetched_at: nowIso, provider_run_id: stat.run_id });
    if (!res.posting.source_posting_id) { stat.errors.push('Anzeige ohne id'); return; }
    // The search asked for this Fundort; an ad the adapter cannot place is stored under it, with its error.
    const source = m.source || pot.fundort;
    const key = source + ':' + res.posting.source_posting_id;
    if (seen.has(key)) { stat.errors.push('doppelt geliefert: ' + key); return; }
    seen.add(key);
    const errors = res.errors.concat(m.errors);
    if (!res.posting.company_key) errors.push('company_key_missing');
    res.posting.source = source;
    res.posting.anzeigen_key = key;
    res.posting.errors = [...new Set(errors)];
    res.posting.online = m.extra.online !== false;
    res.posting.hiring_team_text = m.extra.hiring_team_text || '';
    res.posting.original_url = withOriginalUrl ? m.extra.original_url : '';
    res.posting.firm_ads_30_days = m.extra.posting_count_30d;
    res.posting.firm_ads_stand = today;
    if (!res.posting.errors.length) stat.gueltig += 1;
    postings.push(res.posting);
    extras[key] = m.extra;
    raw[key] = job;
  });
});
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const existing = $('Firmen lesen').all().map((i) => flat(i.json)).filter((r) => r.id).map((r) => ({ id: r.id, name: r['Name'] || '', company_key: r['Firmen-Schlüssel'] || '', postal_code: r['PLZ'] || '', website_domain: r['Website-Domain'] || '', website_domain_source: r['Website-Domain Quelle'] || '', street: r['Straße'] || '', company_address_text: r['Firmenadresse (Quelle)'] || '', phones: String(r['Telefone'] || '').split('\\n') }));
// What an earlier run excluded stays excluded: the update replaces the whole field, and an
// exclusion that only one supplier knows (TheirStack: recruiting agency) must survive the next run.
const knownEx = Object.create(null);
$('Firmen lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r.id) knownEx[r.id] = arr(r['Ausschlüsse']).map(cleanText).filter(Boolean); });
const valid = postings.filter((p) => !p.errors.length);
const byKey = Object.create(null);
valid.forEach((p) => { byKey[p.source + ':' + p.source_posting_id] = p; });
const companies = groupCompanies(valid, existing).map((c) => {
  const ps = c.postings.map((k) => byKey[k]).filter(Boolean).map((p) => Object.assign({}, p, { last_seen_at: p.fetched_at }));
  const signals = extractSignals(ps, { now: nowIso, shortageTerms: TERMS });
  const size = ps.map((p) => p.company_size_hint).find(Boolean) || '';
  const ex = detectExclusions(c.name, ps.map((p) => p.title), BLOCKLIST);
  // Company data from TheirStack: recruiting agency, more than 9 ads in 30 days (ADR-0030).
  ps.forEach((p) => { ((extras[p.anzeigen_key] || {}).exclusions || []).forEach((x) => ex.push(x)); });
  (c.id ? knownEx[c.id] || [] : []).forEach((x) => ex.push(x));
  if (c.postings.length > MAX_POSTINGS_PER_COMPANY) ex.push('zu_viele_anzeigen');
  const sz = parseSize(size);
  if (sz && sz.min > SIZE_MAX) ex.push('zu_gross');
  return Object.assign(c, {
    city: (ps.find((p) => p.location_city) || {}).location_city || '',
    legal_form: (ps.find((p) => p.legal_form) || {}).legal_form || '',
    size_hint: size,
    size_source: size ? 'theirstack' : '',
    exclusions: [...new Set(ex)],
    signals: signals,
  });
});
return [{ json: { now: nowIso, run: sum.run, started_at: sum.started_at, pots: Object.values(pots), postings: postings, companies: companies, raw: raw } }];`
    }
  },
  output: [{ json: { now: '2026-12-10T14:05:00+01:00', run: 'ts-20261210-140000', started_at: '2026-12-10T14:00:00+01:00', pots: [], postings: [], companies: [], raw: {} } }]
});

const runRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Läufe vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const LEAD_CORE_VERSION = '__LIB_VERSION__';
const THEIRSTACK_CORE_VERSION = '__TS_VERSION__';
const b = $('Aufbereiten').first().json;
const start = $('Start prüfen').first().json;
const usd = typeof start.usd_per_credit === 'number' && start.usd_per_credit > 0 ? start.usd_per_credit : null;
const capOf = Object.create(null);
$('Töpfe planen').all().forEach((i) => { if (i.json.pot) capOf[i.json.pot.key] = i.json.pot.cap_run_usd; });
// One run per pot, also for a pot that read nothing: the overview needs planned, available and moved.
return b.pots.map((r) => {
  // One credit per delivered ad and one for a count with hits (API reference "Credits and
  // metering"); computed, not read from the invoice. The monthly cap adds these up.
  const credits = r.gelesen + (typeof r.vorhanden === 'number' && r.vorhanden > 0 ? 1 : 0);
  const row = {
    'Lauf-ID': r.run_id,
    'Quelle': r.fundort,
    'Provider': 'theirstack',
    'Provider Run-ID': r.run_id,
    'Status': r.errors.length ? (r.gelesen ? 'partial' : 'failed') : 'succeeded',
    'Gestartet': b.started_at,
    'Beendet': b.now,
    'Anzeigen gelesen': r.gelesen,
    'Anzeigen gültig': r.gueltig,
    'Fehler': r.errors.slice(0, 20).join('\\n'),
    'Lib-Version': LEAD_CORE_VERSION + ' / theirstack-core ' + THEIRSTACK_CORE_VERSION,
    'Testdaten': false,
    'Topf': r.topf,
    'Credits geplant': r.geplant,
    'Credits umgelegt': r.umgelegt,
    'Credits verbraucht': credits,
    'Kampagne': [r.campaign_id],
  };
  if (typeof r.vorhanden === 'number') row['Anzeigen vorhanden'] = r.vorhanden;
  if (usd !== null) row['Kosten USD'] = Math.round(credits * usd * 10000) / 10000;
  if (typeof capOf[r.key] === 'number') row['Kostendeckel USD'] = capOf[r.key];
  return { json: row };
});`
    }
  },
  output: [{ json: { 'Lauf-ID': 'indeed:ts-20261210-140000-K1_TEST-0-7', Provider: 'theirstack' } }]
});

const saveRuns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Quell-Läufe speichern',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_RUNS, columns: RUN_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recRUNTEST000001', fields: { 'Lauf-ID': 'stepstone:n8n-TEST' } } }]
});

const companyRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Firmen vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
return b.companies.map((c) => {
  const row = {
    'Name': c.name,
    'Firmen-Schlüssel': c.company_key,
    'PLZ': c.postal_code,
    'Website-Domain': c.website_domain,
    'Telefone': c.phones.join('\\n'),
    'Signale': c.signals.map((s) => s.id),
    'Signal-Belege': JSON.stringify(c.signals).slice(0, 90000),
    'Zuletzt gesehen': b.now,
    'Testdaten': false,
  };
  if (c.website_domain_source) row['Website-Domain Quelle'] = c.website_domain_source;
  if (c.street) row['Straße'] = c.street;
  if (c.company_address_text) row['Firmenadresse (Quelle)'] = c.company_address_text;
  if (c.city) row['Ort'] = c.city;
  if (c.legal_form) row['Rechtsform'] = c.legal_form;
  if (c.size_hint) { row['Größe'] = c.size_hint; row['Größe Quelle'] = c.size_source; }
  if (c.exclusions.length) row['Ausschlüsse'] = c.exclusions;
  // #518: the review note of a known company is a human's to change; only a new company gets one
  if (c.id) row.id = c.id; else { row['Zuerst gesehen'] = b.now; row['Abgleich'] = c.status; row['Prüfen gegen'] = c.needs_review_with || ''; }
  return { json: row };
});`
    }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

// Erst alle bekannten, dann alle neuen Firmen: Liefen zwei Zweige zusammen, liefe alles danach zweimal.
const knownRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Bekannte Firmen',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `const out = $('Firmen vorbereiten').all().filter((i) => !!i.json.id).map((i) => ({ json: i.json }));
return out.length ? out : [{ json: { _skip: true } }];` }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const newRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Neue Firmen',
    executeOnce: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `const out = $('Firmen vorbereiten').all().filter((i) => !i.json.id).map((i) => ({ json: i.json }));
return out.length ? out : [{ json: { _skip: true } }];` }
  },
  output: [{ json: { Name: 'TEST Muster GmbH', 'Firmen-Schlüssel': 'testmuster' } }]
});

const hasKnown = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Bekannte Firmen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json._skip }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: {} }]
});

const hasNew = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Neue Firmen?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !$json._skip }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: {} }]
});

const updateFirma = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firma aktualisieren',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00001' } }]
});

const createFirma = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firma anlegen',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00002' } }]
});

const rereadFirmen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Firmen neu lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, options: { fields: ['Firmen-Schlüssel', 'PLZ', 'Website-Domain', 'Website-Domain Quelle'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recCOMPTEST00002', 'Firmen-Schlüssel': 'testmuster', PLZ: '50667' } }]
});

const postingRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anzeigen vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const firmen = $('Firmen neu lesen').all().map((i) => flat(i.json)).filter((r) => r.id);
const runIds = Object.create(null);
$('Quell-Läufe speichern').all().map((i) => flat(i.json)).forEach((r) => { if (r.id && r['Lauf-ID']) runIds[r['Lauf-ID']] = r.id; });
const firmaFor = Object.create(null);
b.companies.forEach((c) => {
  let f = c.id ? firmen.find((x) => x.id === c.id) : null;
  // An e-mail-derived domain is not a company key: one recruiter address can stand for several companies.
  if (!f && c.website_domain && ['website', 'theirstack'].includes(c.website_domain_source)) f = firmen.find((x) => x['Website-Domain'] === c.website_domain && x['Website-Domain Quelle'] !== 'email');
  if (!f && c.postal_code) f = firmen.find((x) => x['Firmen-Schlüssel'] === c.company_key && x['PLZ'] === c.postal_code);
  if (!f) {
    const same = firmen.filter((x) => x['Firmen-Schlüssel'] === c.company_key);
    if (same.length === 1) f = same[0];
    // #162: a company without a postal code whose name occurs more than once belongs to the one
    // row without a postal code (same rule as groupCompanies). Several such rows: no guess.
    else if (!c.postal_code) { const noPlz = same.filter((x) => !x['PLZ']); if (noPlz.length === 1) f = noPlz[0]; }
  }
  c.postings.forEach((k) => { if (f) firmaFor[k] = f.id; });
});
return b.postings.map((p) => {
  const row = {
    'Anzeigen-Key': p.anzeigen_key,
    'Quelle': p.source,
    'Quell-ID': p.source_posting_id,
    'URL': p.source_url,
    'Titel': p.title,
    'Firma (wie gedruckt)': p.company_name,
    'Sprache': p.language || 'unbekannt',
    'Abgerufen am': p.fetched_at,
    'Zuletzt gesehen': p.fetched_at,
    'Online': p.online !== false,
    'Fehler': p.errors.join('\\n'),
    'Testdaten': false,
  };
  if (p.posting_text) row['Anzeigentext'] = p.posting_text;
  if (p.address_text) row['Adresse (Quelle)'] = p.address_text;
  if (p.address_street) row['Straße'] = p.address_street;
  if (p.location_city) row['Ort'] = p.location_city;
  if (p.postal_code) row['PLZ'] = p.postal_code;
  if (p.published_at) row['Veröffentlicht am'] = p.published_at;
  if (p.contact_name) row['Kontakt Name'] = p.contact_name;
  if (p.contact_role) row['Kontakt Rolle'] = p.contact_role;
  if (p.contact_phone) row['Kontakt Telefon'] = p.contact_phone;
  if (p.contact_email) row['Kontakt E-Mail'] = p.contact_email;
  // Stored for comparison only; never a contact for the call (ADR-0014 F1, ADR-0030).
  if (p.hiring_team_text) row['Hiring-Team (TheirStack)'] = p.hiring_team_text;
  // #306: only with Config theirstack_original_url = true; Airtable refuses a field that does not exist.
  if (p.original_url) row['Original-URL'] = p.original_url;
  // #499: Anzahl der Anzeigen der Firma bei TheirStack in den letzten 30 Tagen (company_object.num_jobs_last_30_days),
  // Momentaufnahme beim Abruf dieser Anzeige. Fehlt oder ungültig (z. B. Apify): Felder bleiben leer.
  if (Number.isInteger(p.firm_ads_30_days) && p.firm_ads_30_days >= 0 && p.firm_ads_stand) {
    row['Anzahl Anzeigen 30 Tage'] = p.firm_ads_30_days;
    row['Anzahl Anzeigen Stand'] = p.firm_ads_stand;
  }
  if (firmaFor[p.anzeigen_key]) row['Firma'] = [firmaFor[p.anzeigen_key]];
  if (runIds[p.provider_run_id]) row['Quell-Lauf'] = [runIds[p.provider_run_id]];
  return { json: row };
});`
    }
  },
  output: [{ json: { 'Anzeigen-Key': 'indeed:ts-1' } }]
});

const savePostings = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Stellenanzeigen speichern',
    parameters: { resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, columns: AD_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001' } }]
});

const attachRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anhänge vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// The upload adds a file; an ad that already has its dataset gets no second one.
const has = Object.create(null);
$('Stellenanzeigen lesen').all().map((i) => flat(i.json)).forEach((r) => { if (r['Anzeigen-Key'] && Array.isArray(r['TheirStack Datensatz']) && r['TheirStack Datensatz'].length) has[r['Anzeigen-Key']] = true; });
const out = [];
$('Stellenanzeigen speichern').all().map((i) => flat(i.json)).forEach((r) => {
  const key = r['Anzeigen-Key'];
  const data = key ? b.raw[key] : null;
  if (!r.id || !data || has[key]) return;
  out.push({ json: {
    record_id: r.id,
    anzeigen_key: key,
    filename: 'theirstack-' + key.replace(/[^A-Za-z0-9-]+/g, '-') + '.json',
    // Complete and unchanged, as TheirStack delivered it (owner decision 2026-12-09, 23:57).
    file: Buffer.from(JSON.stringify(data, null, 2), 'utf8').toString('base64'),
  } });
});
return out;`
    }
  },
  output: [{ json: { record_id: 'recADTEST0000001', anzeigen_key: 'indeed:ts-1', filename: 'theirstack-indeed-ts-1.json', file: 'e30=' } }]
});

const hasUpload = node({
  type: 'n8n-nodes-base.if',
  version: 2.2,
  config: {
    name: 'Anhang vorhanden?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ !!$json.record_id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  },
  output: [{ json: { record_id: 'recADTEST0000001', filename: 'theirstack-indeed-ts-1.json', file: 'e30=' } }]
});

const upload = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Datensatz hochladen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: expr('https://content.airtable.com/v0/appLXW1HK6fe213yO/{{ $json.record_id }}/fldb5eKbkZ2GkK87U/uploadAttachment'), authentication: 'predefinedCredentialType', nodeCredentialType: 'airtableTokenApi',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr("{{ JSON.stringify({ contentType: 'application/json', filename: $json.filename, file: $json.file }) }}"),
      options: { batching: { batch: { batchSize: 4, batchInterval: 1000 } }, timeout: 60000 }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recADTEST0000001', fields: {} } }]
});

const balanceAfter = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Guthaben nachher',
    executeOnce: true,
    onError: 'continueRegularOutput',
    parameters: { method: 'GET', url: 'https://api.theirstack.com/v1/billing/credit-balance', authentication: 'genericCredentialType', genericAuthType: 'httpHeaderAuth', options: {} },
    credentials: TS
  },
  output: [{ json: { credits: 350, used_credits: 92, credits_left: 258 } }]
});

const overview = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Übersicht',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const b = $('Aufbereiten').first().json;
const sum = $('Budget verteilen').first().json;
const bal = $('Guthaben nachher').first().json || {};
const after = typeof bal.credits_left === 'number' ? bal.credits_left : null;
let uploads = 0;
let uploadErrors = 0;
if ($('Datensatz hochladen').isExecuted) $('Datensatz hochladen').all().forEach((i) => { if (i.json && i.json.error) uploadErrors += 1; else uploads += 1; });
const read = b.pots.reduce((s, p) => s + p.gelesen, 0);
const valid = b.pots.reduce((s, p) => s + p.gueltig, 0);
const potErrors = b.pots.reduce((s, p) => s.concat(p.errors.map((e) => p.topf + ': ' + e)), []);
const problems = sum.fehler.concat(potErrors);
if (uploadErrors) problems.push('Anhänge nicht hochgeladen: ' + uploadErrors);
if (after === null) problems.push('Guthaben nachher nicht lesbar');
const spent = sum.guthaben_vorher !== null && after !== null ? sum.guthaben_vorher - after : null;
// The difference of the balances is the truth; "gelesen + Zählungen" is what this run expected to pay.
if (spent !== null && spent !== read + sum.kosten_zaehlen) problems.push('Guthaben-Differenz ' + spent + ' weicht ab von gelesen + Zählungen = ' + (read + sum.kosten_zaehlen));
const num = (v) => (v === null || v === undefined ? '?' : String(v));
const lines = [
  'Lauf ' + b.run,
  'Guthaben vorher ' + num(sum.guthaben_vorher) + ', nachher ' + num(after) + ', Differenz ' + num(spent),
  'Zählungen ' + sum.kosten_zaehlen + ' Credits, Budget zum Lesen ' + sum.budget_lesen + ', geplant ' + sum.zu_lesen + ', gelesen ' + read + ', ungenutzt ' + sum.ungenutzt,
  'Anzeigen gültig ' + valid + ' von ' + read + ', Firmen ' + b.companies.length + ', Anhänge ' + uploads,
  '',
  'Topf: vorhanden / geplant / umgelegt / gelesen / gültig',
].concat(b.pots.map((p) => p.topf + ': ' + num(p.vorhanden) + ' / ' + p.geplant + ' / ' + p.umgelegt + ' / ' + p.gelesen + ' / ' + p.gueltig));
if (problems.length) lines.push('', 'Auffälligkeiten:');
problems.slice(0, 50).forEach((p) => lines.push('- ' + p));
return [{ json: {
  'Kurztext': 'Lead-Quellen (TheirStack) · ' + b.run,
  'Zeit': DateTime.now().toUTC().toISO(),
  'Stufe': problems.length ? 'warn' : 'info',
  'Quelle': 'n8n',
  'Workflow': 'StepSales – Lead-Quellen (TheirStack)',
  'Meldung': lines.join('\\n').slice(0, 90000),
  'Testdaten': false,
} }];`
    }
  },
  output: [{ json: { Kurztext: 'Lead-Quellen (TheirStack) · ts-20261210-140000', Stufe: 'info', Quelle: 'n8n', Workflow: 'StepSales – Lead-Quellen (TheirStack)', Meldung: 'Lauf ts-20261210-140000' } }]
});

const releaseRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Freigabe vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Releases the lock of this run as soon as nothing more is read or written that the next
// start must see (#217). Reached from every regular end; a run that stops with an error keeps
// the lock until THEIRSTACK_LOCK_MINUTES have passed.
const ran = (name) => { try { return $(name).isExecuted; } catch (e) { return false; } };
let done = true;
if (ran('Budget verteilen') && !ran('Lauf protokollieren')) {
  const reads = $('Budget verteilen').all().some((i) => i.json && i.json._op === 'read');
  if (reads) {
    // A write run: free only when it ends early because no posting is valid; otherwise
    // "Lauf protokollieren" frees it at the end.
    const b = ran('Aufbereiten') ? $('Aufbereiten').first().json : null;
    done = !!b && ran('Quell-Läufe speichern') && !b.postings.some((x) => !x.errors.length);
  }
}
if (!done || !ran('Sperre setzen')) return [];
const lock = $('Sperre setzen').first().json;
const einst = $('Einstellungen').first().json;
if (!lock || !lock.id) return [];
return [{ json: {
  id: lock.id,
  'Kurztext': 'Lead-Quellen (TheirStack) · Ende · ts-' + einst.stamp + ' · ' + einst.ausfuehrung,
  'Meldung': 'Start über ' + einst.trigger + '. Sperre freigegeben ' + DateTime.now().toUTC().toISO() + '.',
} }];`
    }
  },
  output: [{ json: { id: 'recLOCKTEST00001', Kurztext: 'Lead-Quellen (TheirStack) · Ende · ts-20261210-140000 · 1001' } }]
});

const release = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Sperre lösen',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOCKTEST00001' } }]
});

const logRun = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lauf protokollieren',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000001' } }]
});

const note = sticky('## StepSales – Lead-Quellen (TheirStack)\nStart von Hand, per Webhook (Header-Secret „StepSales Scraping Secret“) oder stündlich nach Zeitplan (#254, #217, ADR-0030). Aktivieren nur mit eigenem „bestätige“.\nHand-Start: Schalter NUR_ZAEHLEN im Node „Einstellungen“, Standard true = zählen und rechnen, keine Anzeige lesen, nichts schreiben.\nWebhook und Zeitplan: nur mit Config scraping_enabled = true, schreiben nur mit scraping_schreiben = true. Zeitplan läuft in der Stunde scraping_zeitplan_stunde (Europe/Berlin); Regeln mit Zeitplan taeglich, woechentlich am Tag scraping_zeitplan_wochentag. Ohne Kostendeckel USD je Monat und theirstack_usd_je_credit liest ein automatischer Start nichts.\nRegeln: Airtable „Lead-Regeln“ mit Lieferant = theirstack. Feste Grenzen (Credits je Lauf, LinkedIn gesperrt, Fundorte): theirstack-core.js im Repo.\nSchreiblauf: Quell-Läufe (je Topf), Firmen, Stellenanzeigen mit Datensatz als Anhang, eine Zeile im Fehler-Log. Legt KEINE Leads an und wählt nicht.\nKein Error-Workflow „Fehler-Stopp“ anhängen: er würde das Wählen abschalten.', { color: 4 });

export default workflow('stepsales-lead-quellen-theirstack', 'StepSales – Lead-Quellen (TheirStack)')
  .add(start)
  .to(settings)
  .add(tick)
  .to(settings)
  .add(hook)
  .to(checkRequest)
  .to(isValidRequest.onTrue(respondAccepted).onFalse(respond400))
  .add(respondAccepted)
  .to(settings)
  .add(settings)
  .to(readConfig)
  .to(startCheck)
  .to(isGo.onTrue(lockRow).onFalse(logRefused))
  .add(lockRow)
  .to(lockWrite)
  .to(lockWait)
  .to(lockRead)
  .to(lockCheck)
  .to(isLockFree.onTrue(balanceBefore).onFalse(logLockRefused))
  .add(logLockRefused)
  .to(releaseRow)
  .add(balanceBefore)
  .to(readCampaigns)
  .to(readRules)
  .to(readKnown)
  .to(readMonthRuns)
  .to(plan)
  .to(hasPot.onTrue(count).onFalse(hasNotice.onTrue(logPlan).onFalse(releaseRow)))
  .add(logPlan)
  .to(releaseRow)
  .add(count)
  .to(allocate)
  .to(isRead.onTrue(reserveRows).onFalse(releaseRow))
  .add(reserveRows)
  .to(saveReserve)
  .to(requests)
  .to(readAds)
  .to(readFirmen)
  .to(build)
  .to(runRows)
  .to(saveRuns)
  .to(releaseRow)
  .add(saveRuns)
  .to(companyRows)
  .to(knownRows)
  .to(hasKnown.onTrue(updateFirma).onFalse(newRows))
  .add(updateFirma)
  .to(newRows)
  .to(hasNew.onTrue(createFirma).onFalse(rereadFirmen))
  .add(createFirma)
  .to(rereadFirmen)
  .add(rereadFirmen)
  .to(postingRows)
  .to(savePostings)
  .to(attachRows)
  .to(hasUpload.onTrue(upload).onFalse(balanceAfter))
  .add(upload)
  .to(balanceAfter)
  .add(balanceAfter)
  .to(overview)
  .to(logRun)
  .to(releaseRow)
  .add(releaseRow)
  .to(release)
  .add(note)
  // Gruppen: n8n nimmt eine Gruppe nur an, wenn sie zusammenhängt, genau einen Eingangs-Node und
  // einen Ausgangs-Node hat und die Beschreibung höchstens 145 Zeichen lang ist. In den
  // Eingangs-Node dürfen mehrere Verbindungen von außen führen (settings: 3, releaseRow: 6); so
  // von n8n am 2026-12-15 angenommen. Ohne Gruppe bleiben deshalb:
  // - die Verzweigungen isGo, isLockFree, hasPot, hasNotice und isRead (ein Zweig führt aus der
  //   Gruppe heraus) und saveRuns (führt zu „Speichern“ und zugleich zu „Freigabe“);
  // - der Webhook-Zweig vor „Start“ („Anfrage prüfen“, „Anfrage gültig?“, „Antwort 202“,
  //   „Antwort 400“): „Einstellungen“ bekommt auch den Hand-Start und den Zeitplan und muss
  //   deshalb selbst der Eingang von „Start“ sein. Die Beschreibung von „Start“ meint die Prüfung
  //   in „Start prüfen“. Hier stehen die Anzeigenamen, weil test_n8n_webhook_auth.py die
  //   Bezeichner der Nodes im Verbindungsteil zählt;
  // - die Meldungen hinter einer Verzweigung (logRefused, logLockRefused, logPlan): Sie schließen
  //   an keine Gruppe zusammenhängend an.
  .group('Start', [settings, readConfig, startCheck], { description: 'Einstellungen, Config lesen, Start prüfen: Webhook und Zeitplan nur mit scraping_enabled = true.' })
  .group('Sperre', [lockRow, lockWrite, lockWait, lockRead, lockCheck], { description: 'Sperre gegen parallele Läufe: läuft schon ein anderer Start (30 Minuten), bricht dieser ab.' })
  .group('Planen', [balanceBefore, readCampaigns, readRules, readKnown, readMonthRuns, plan], { description: 'Guthaben, Regeln aus Airtable, Kostendeckel je Lauf und Monat, Töpfe planen.' })
  .group('Zählen', [count, allocate], { description: 'Je Topf zählen, Budget aufteilen. Im Modus „nur zählen“ endet der Lauf danach.' })
  .group('Lesen und aufbereiten', [reserveRows, saveReserve, requests, readAds, readFirmen, build, runRows], { description: 'Verbrauch vormerken, Anzeigen lesen, über lead-core abbilden, Firmen abgleichen. Unpassende Anzeigen bleiben mit Grund erhalten.' })
  .group('Speichern', [companyRows, knownRows, hasKnown, updateFirma, newRows, hasNew, createFirma, rereadFirmen, postingRows, savePostings], { description: 'Firmen und Stellenanzeigen mit Links speichern.' })
  .group('Anhang und Übersicht', [attachRows, hasUpload, upload, balanceAfter, overview, logRun], { description: 'Datensatz als JSON-Datei an die Anzeige, Guthaben nachher, Übersicht ins Fehler-Log.' })
  .group('Freigabe', [releaseRow, release], { description: 'Sperre am Ende jedes Laufs und nach jedem Abbruch freigeben.' });
