import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_KANAELE = { __rl: true, mode: 'id', value: 'tblRCiOn7gjjChedo', cachedResultName: 'Kanäle' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_TERMINE = { __rl: true, mode: 'id', value: 'tbl4lisj3qqeg8fwV', cachedResultName: 'Termine' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEITFAEDEN = { __rl: true, mode: 'id', value: 'tbl7dLbcDiAVM7ync', cachedResultName: 'Leitfäden' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const T_FIRMEN = { __rl: true, mode: 'id', value: 'tbl2TL3aK8ttn5hGe', cachedResultName: 'Firmen' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const every2min = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Every 2 min (Mo-Fr 8-18)', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '*/2 8-17 * * 1-5' }] }, misfirePolicy: 'skip' } },
  output: [{ json: { timestamp: '2026-11-26T10:00:00.000+01:00' } }]
});

const onCallEnded = trigger({
  type: 'n8n-nodes-base.executeWorkflowTrigger',
  version: 1.3,
  config: {
    name: 'On call ended',
    notes: 'Sofort-Lauf: "StepSales – Agent-Tools" ruft den Dispatcher nach einem gespeicherten Anrufergebnis auf, damit eine frei gewordene Leitung nicht bis zum nächsten Takt leer bleibt (ADR-0020). Die übergebenen Daten werden nicht verwendet; der Lauf liest alles neu.',
    parameters: { inputSource: 'passthrough' }
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Load config',
    executeOnce: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recaVJAccCixYgmwv', 'Schlüssel': 'dial_enabled', 'Wert': 'true' } }]
});

// #536: Lebenszeichen. Jeder Lauf (Takt und Sofort-Lauf) schreibt seinen Beginn nach Config.dispatcher_last_run,
// vor dem Gate: auch bei Kill-Switch aus oder außerhalb der Anrufzeit. „Alert“ meldet, wenn das Lebenszeichen
// in der Anrufzeit bei dial_enabled = true zu alt ist. Eigener Zweig neben der Freigabe: er hält das Wählen nicht auf.
const heartbeatPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Heartbeat payload',
    notes: 'Lebenszeichen (#536): Beginn dieses Laufs für Config.dispatcher_last_run. Fehlt der Schlüssel in Config, schreibt der Lauf nichts; ein Workflow legt keinen Config-Schlüssel an.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// Steht der Schlüssel versehentlich doppelt in Config, bekommt jede Zeile den Zeitpunkt: „Alert“ liest die letzte.
const at = DateTime.now().toUTC().toISO();
return $('Load config').all().map((i) => flat(i.json)).filter((r) => r.id && r['Schlüssel'] === 'dispatcher_last_run')
  .map((r) => ({ json: { id: r.id, 'Wert': at } }));`
    }
  },
  output: [{ json: { id: 'recCONFIGHEARTBEAT', Wert: '2026-11-26T09:00:00.000Z' } }]
});

const writeHeartbeat = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Write heartbeat',
    // Ein Fehler beim Schreiben stoppt das Wählen nicht (kein Fehler-Stopp); das Lebenszeichen wird dann alt, und „Alert“ meldet es.
    onError: 'continueRegularOutput',
    notes: 'Schreibt nur Wert am vorhandenen Eintrag dispatcher_last_run (Abgleich über id). Ein Fehler hier bricht den Lauf nicht ab.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recCONFIGHEARTBEAT' } }]
});

// #219: Testbetrieb, solange kein Kanal anbietbar ist (anbietbar = Aktiv, Einkauf netto > 0 und Listenpreis SC > 0,
// Entscheidung #435; seit #460 zusätzlich Verkaufspreis netto >= Einkauf netto, dieselbe Regel wie kanalPreis in Agent-Tools). Ersetzt die frühere Abfrage nach aktiven Platzhalter-Paketen. Gelesen wird höchstens ein Datensatz,
// nur das Feld Kanal; Einkauf und Listenpreis stehen nur in der Formel und verlassen Airtable nicht.
const findOfferable = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find offerable channels',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: false, limit: 1, filterByFormula: 'AND({Aktiv}, {Einkauf netto} > 0, {Listenpreis SC} > 0, {Verkaufspreis netto} >= {Einkauf netto})', options: { fields: ['Kanal'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'stepstone.de Pro' } }]
});

const gate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Gate',
    notes: 'Kill-Switch, Anrufzeiten, Sperrtage, Testbetrieb. Gibt nichts aus, wenn nicht gewählt werden darf.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const cfg = {};
$('Load config').all().forEach((i) => { const r = flat(i.json); if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
if (cfg.dial_enabled !== 'true') return [];
const tz = cfg.timezone || 'Europe/Berlin';
const now = DateTime.now().setZone(tz);
// #508: Ein ungültiger Sperrtag (nicht JJJJ-MM-TT oder kein echtes Datum) stoppt das Wählen, statt still übergangen zu werden.
// Trennzeichen: Komma, Semikolon, Leerzeichen oder Zeilenumbruch.
const blocked = String(cfg.sperrtage || '').split(/[\\s,;]+/).map((x) => x.trim()).filter(Boolean);
const badBlocked = blocked.filter((d) => !/^\\d{4}-\\d{2}-\\d{2}$/.test(d) || !DateTime.fromISO(d).isValid);
if (badBlocked.length) throw new Error('Config sperrtage enthält ungültige Einträge (' + badBlocked.slice(0, 3).join(', ') + ') – Dispatcher wählt nicht');
// #529: Ein Eintrag in call_days, der keine Zahl von 1 bis 7 ist, stoppt das Wählen mit Fehler, statt still verworfen zu werden.
// Leer oder nur Leerzeichen = Standard Mo–Fr; ein leerer Teil ("1,,2", "1,2,") ist ungültig.
const dayEntries = (String(cfg.call_days || '').trim() || '1,2,3,4,5').split(',').map((x) => x.trim());
const badDays = dayEntries.filter((x) => !/^[1-7]$/.test(x));
if (badDays.length) throw new Error('Config call_days enthält ungültige Einträge (' + badDays.slice(0, 3).join(', ') + ') – erlaubt sind 1 bis 7, kommagetrennt; Dispatcher wählt nicht');
// #508: Samstag und Sonntag sind fest gesperrt, auch wenn call_days 6 oder 7 enthält.
const days = dayEntries.map(Number).filter((x) => x >= 1 && x <= 5);
if (!days.includes(now.weekday)) return [];
if (blocked.includes(now.toISODate())) return [];
const hm = (s, d) => { const p = String(s || d).split(':'); return now.set({ hour: Number(p[0]), minute: Number(p[1] || 0), second: 0, millisecond: 0 }); };
const windowStart = hm(cfg.call_window_start, '09:00');
const lastStart = hm(cfg.call_window_end, '17:00').minus({ minutes: 15 });
if (now < windowStart || now > lastStart) return [];
if (!/^[A-Za-z0-9]{8,64}$/.test(cfg.livekit_api_key || '')) throw new Error('Config livekit_api_key fehlt oder ungültig – Dispatcher wählt nicht');
// #232 (N3): An diese Adresse gehen das LiveKit-Token und die Lead-Daten des Anrufs. Deshalb nur eine
// LiveKit-Cloud-Adresse (https://<projekt>.livekit.cloud, ohne Pfad, Port oder Zugangsdaten), sonst Abbruch.
const livekitHttpUrl = (cfg.livekit_http_url || 'https://stepsalesv2-walghbs5.livekit.cloud').replace(/\\/$/, '');
if (!/^https:\\/\\/[a-z0-9-]+\\.livekit\\.cloud$/i.test(livekitHttpUrl)) throw new Error('Config livekit_http_url ist keine LiveKit-Cloud-Adresse – Dispatcher wählt nicht');
// #219: Ohne anbietbaren Kanal (Abfrage „Find offerable channels“) bleibt der Dispatcher im Testbetrieb.
const offerable = $('Find offerable channels').all().map((i) => flat(i.json)).filter((r) => r.id).length > 0;
const testOnly = cfg.test_mode !== 'false' || !offerable || !cfg.anzeigenummer;
// Leitungen: Wunsch aus max_parallel_calls, gedeckelt durch max_parallel_hard_limit (Standard 3: im Test 1 bis 3).
// Über 20 geht es auch per Config nicht. Die 20 sind ein Vorschlag (ADR-0020), mehr erst nach Messung und Code-Änderung.
const num = (v, d) => { const n = Number(v === undefined || v === '' ? d : v); return Number.isFinite(n) ? Math.floor(n) : d; };
const hardLimit = Math.min(20, Math.max(0, num(cfg.max_parallel_hard_limit, 3)));
const wanted = Math.max(0, num(cfg.max_parallel_calls, 1));
const maxParallel = Math.min(wanted, hardLimit);
return [{ json: {
  // Beginn dieses Laufs und Wartezeit vor dem Lesen der Reservierungen (ADR-0020). Die Wartezeit hängt
  // nur von der Leitungszahl ab, damit gleichzeitig laufende Dispatcher dieselbe verwenden: 8 s bei einer
  // Leitung, 10 s bei drei. Je Leitung kommen zwei Airtable-Aufrufe dazu (lesen, schreiben); gerechnet ist
  // mit knapp einer Sekunde je Aufruf. Das ist eine Annahme, keine Messung.
  started_at: DateTime.now().toUTC().toISO(),
  settle_seconds: Math.max(8, 4 + 2 * maxParallel),
  test_only: testOnly,
  max_attempts: Math.max(1, Number(cfg.max_attempts || 12)),
  max_parallel: maxParallel,
  max_parallel_wanted: wanted,
  max_parallel_hard_limit: hardLimit,
  ab_split: Math.min(100, Math.max(0, Number(cfg.ab_split_gptlive_percent || 50))),
  // #640: gilt für Reservierung und Gespräch; 60 bis 1800, sonst Standard 600 (gleich in inbound.ts, ergebnisabgleich.ts)
  max_call_seconds: Math.min(1800, Math.max(60, Number(cfg.max_call_seconds) || 600)),
  retry_hours: Math.max(1, Number(cfg.retry_hours || 24)),
  retry_slots: cfg.retry_slots || '09:00-11:30,13:00-15:00,15:00-16:45',
  timezone: tz,
  livekit_api_key: cfg.livekit_api_key,
  livekit_http_url: livekitHttpUrl,
  // #360: Hormon-Modul der Agentin, nur bei genau 'true' (fehlt der Schlüssel: aus)
  hormones_enabled: cfg.hormones_enabled === 'true',
} }];`
    }
  },
  output: [{ json: { started_at: '2026-11-26T09:00:00.000Z', settle_seconds: 8, test_only: true, max_attempts: 3, max_parallel: 1, max_parallel_wanted: 1, max_parallel_hard_limit: 3, ab_split: 50, max_call_seconds: 600, retry_hours: 24, livekit_api_key: 'APIxxxxxxxxxxxx', livekit_http_url: 'https://stepsalesv2-walghbs5.livekit.cloud', hormones_enabled: false } }]
});

const findActive = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find active calls',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, filterByFormula: "OR(IS_AFTER({Reserviert bis}, NOW()), IS_AFTER({Letzter Versuch}, DATEADD(NOW(), -20, 'hours')))", options: { fields: ['Telefon normalisiert', 'Reserviert bis', 'Letzter Versuch', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const leadFilter = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Lead filter',
    notes: 'Bedingung für „Find eligible leads“ und „Find priority leads“: nur Leads aus Kampagnen im Status Aktiv oder Test (#519, M6). Ob eine Kampagne heute wirklich läuft, prüft weiter „Select calls“.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// Airtable-Text in doppelten Anführungszeichen; Backslash und Anführungszeichen werden maskiert.
const q = (v) => '"' + String(v).replace(/\\\\/g, '\\\\\\\\').replace(/"/g, '\\\\"') + '"';
const names = [...new Set($('Find campaigns').all().map((i) => flat(i.json))
  .filter((c) => c.id && (c['Status'] === 'Aktiv' || c['Status'] === 'Test') && typeof c['Kampagne'] === 'string' && c['Kampagne'].trim())
  .map((c) => c['Kampagne']))];
// Ohne passende Kampagne findet die Suche nichts (fail-closed).
const campaign = names.length ? 'OR(' + names.map((n) => 'ARRAYJOIN({Kampagne})=' + q(n)).join(', ') + ')' : 'FALSE()';
return [{ json: { campaign, campaigns: names.length } }];`
    }
  },
  output: [{ json: { campaign: 'OR(ARRAYJOIN({Kampagne})="TEST Kampagne")', campaigns: 1 } }]
});

const findEligible = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find eligible leads',
    executeOnce: true,
    notes: 'Bis zu 50 wählbare Leads aus laufenden Kampagnen, neueste Anzeige zuerst (#519, M6). Ohne Treffer endet der Lauf hier.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: false, limit: 50,
      filterByFormula: expr("AND({Wählbar}, NOT({DNC}), {Telefon}!='', {Kampagne}!='', {{ $('Lead filter').first().json.campaign }}, OR({Testdaten}, {Eligibility Status}='eligible'), NOT(OR({Status}='paid', {Status}='onboarding_pending', {Status}='fulfilled', {Status}='closed_lost', {Status}='no_fit', {Status}='dnc')), OR({Versuche}=BLANK(), {Versuche}<{{ $('Gate').first().json.max_attempts }}), OR({Nächster Versuch}=BLANK(), IS_BEFORE({Nächster Versuch}, NOW())), OR({Reserviert bis}=BLANK(), IS_BEFORE({Reserviert bis}, NOW())){{ $('Gate').first().json.test_only ? ', {Testdaten}' : '' }})"),
      sort: { property: [{ field: 'Anzeigen-Datum', direction: 'desc' }, { field: 'Nächster Versuch', direction: 'asc' }] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Firma: 'TEST Musterbau GmbH', Telefon: '+4930123456789', Status: 'new', Wählbar: true, Testdaten: true, Versuche: 0 } }]
});

const refillFilter = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Refill filter',
    notes: 'Darf eine Kampagne heute nicht mehr wählen (Tageslimit erreicht, Anteil 0 %, nicht begonnen, beendet), können ihre Leads alle 50 Plätze aus „Find eligible leads“ füllen. Dann liest „Find more leads“ die anderen Kampagnen nach. Kostet nur in diesem Fall eine Airtable-Anfrage.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const rows = (n) => $(n).all().map((i) => Object.assign({ id: i.json.id }, i.json.fields || i.json)).filter((r) => r.id);
const q = (v) => '"' + String(v).replace(/\\\\/g, '\\\\\\\\').replace(/"/g, '\\\\"') + '"';
const link = (v) => [].concat(v || [])[0] || '';
const tz = $('Gate').first().json.timezone || 'Europe/Berlin';
const today = DateTime.now().setZone(tz).toISODate();
const day = (v) => String(v || '').slice(0, 10);
const calls = rows('Find calls today').filter((a) => a['Start'] && DateTime.fromISO(a['Start']).setZone(tz).toISODate() === today);
// Gleiche Regeln für Start, Ende, Anteil und Tageslimit wie in „Select calls“, das weiter allein entscheidet.
const canDial = (c) => {
  const share = c['Anteil Leitungen %'];
  const limit = c['Tageslimit Anrufe'];
  return !!day(c['Start']) && day(c['Start']) <= today && (!day(c['Ende']) || day(c['Ende']) >= today)
    && !(typeof share === 'number' && share <= 0)
    && !(typeof limit === 'number' && calls.filter((a) => link(a['Kampagne']) === c.id).length >= Math.floor(limit));
};
const campaigns = rows('Find campaigns').filter((c) => typeof c['Kampagne'] === 'string' && c['Kampagne'].trim());
const closed = new Set(campaigns.filter((c) => !canDial(c)).map((c) => c.id));
const names = [...new Set(campaigns.filter((c) => !closed.has(c.id)).map((c) => c['Kampagne']))];
const leads = rows('Find eligible leads');
const refill = leads.length >= 50 && names.length > 0 && leads.some((l) => closed.has(link(l['Kampagne'])));
const byName = names.length ? 'OR(' + names.map((n) => 'ARRAYJOIN({Kampagne})=' + q(n)).join(', ') + ')' : 'FALSE()';
// Airtable kennt in Formeln nur den Namen der Kampagne. Heißt eine gesperrte wie eine freie, kämen dieselben 50 Leads noch einmal.
const unread = 'NOT(OR(' + leads.map((l) => "RECORD_ID()='" + l.id + "'").join(', ') + '))';
return [{ json: { refill, campaign: refill ? 'AND(' + byName + ', ' + unread + ')' : byName } }];`
    }
  },
  output: [{ json: { refill: false, campaign: 'OR(ARRAYJOIN({Kampagne})="TEST Kampagne")' } }]
});

const needsRefill = ifElse({
  version: 2.2,
  config: {
    name: 'Refill?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.refill }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const findMore = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find more leads',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Läuft nur, wenn „Refill filter“ es verlangt: gleiche Abfrage wie „Find eligible leads“, nur aus Kampagnen, die heute noch wählen dürfen.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: false, limit: 50,
      filterByFormula: expr("AND({Wählbar}, NOT({DNC}), {Telefon}!='', {Kampagne}!='', {{ $('Refill filter').first().json.campaign }}, OR({Testdaten}, {Eligibility Status}='eligible'), NOT(OR({Status}='paid', {Status}='onboarding_pending', {Status}='fulfilled', {Status}='closed_lost', {Status}='no_fit', {Status}='dnc')), OR({Versuche}=BLANK(), {Versuche}<{{ $('Gate').first().json.max_attempts }}), OR({Nächster Versuch}=BLANK(), IS_BEFORE({Nächster Versuch}, NOW())), OR({Reserviert bis}=BLANK(), IS_BEFORE({Reserviert bis}, NOW())){{ $('Gate').first().json.test_only ? ', {Testdaten}' : '' }})"),
      sort: { property: [{ field: 'Anzeigen-Datum', direction: 'desc' }, { field: 'Nächster Versuch', direction: 'asc' }] }
    },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findPriority = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find priority leads',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Fällige Rückrufe und Zweittermine (#519, M6), damit sie nicht hinter 50 anderen Leads aus „Find eligible leads“ verschwinden. Gleiche Bedingungen wie dort, dazu Rückruf vereinbart oder Zweittermin.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: false, limit: 50,
      filterByFormula: expr("AND({Wählbar}, NOT({DNC}), {Telefon}!='', {Kampagne}!='', {{ $('Lead filter').first().json.campaign }}, OR({Testdaten}, {Eligibility Status}='eligible'), NOT(OR({Status}='paid', {Status}='onboarding_pending', {Status}='fulfilled', {Status}='closed_lost', {Status}='no_fit', {Status}='dnc')), OR({Versuche}=BLANK(), {Versuche}<{{ $('Gate').first().json.max_attempts }}), OR({Nächster Versuch}=BLANK(), IS_BEFORE({Nächster Versuch}, NOW())), OR({Reserviert bis}=BLANK(), IS_BEFORE({Reserviert bis}, NOW())){{ $('Gate').first().json.test_only ? ', {Testdaten}' : '' }}, OR(AND({Nächster Schritt}='callback_agreed', {Rückruf am}!=''), {Status}='second_call_scheduled'))"),
      sort: { property: [{ field: 'Rückruf am', direction: 'asc' }] }
    },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findAppointments = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find due appointments',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_TERMINE, returnAll: true, filterByFormula: "AND({Status}='scheduled', {Durchführung}='agent', IS_AFTER({Start}, DATEADD(NOW(), -30, 'minutes')), IS_BEFORE({Start}, DATEADD(NOW(), 5, 'minutes')))" },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findCampaigns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find campaigns',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Kampagnen, die laufen könnten (#212). Ob eine Kampagne heute läuft, rechnet „Select calls“ in Config.timezone; die Formel „Läuft gerade“ in Airtable ist nur Anzeige.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')", options: { fields: ['Kampagne', 'Kampagnen-ID', 'Status', 'Ziel', 'Produkt', 'Start', 'Ende', 'Anteil Leitungen %', 'Tageslimit Anrufe', 'Rechtsgrundlage', 'Rufnummer', 'SIP-Trunk'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPAGNE00001', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_KAMPAGNE_1', Status: 'Aktiv', Produkt: 'TEST Produkt', Start: '2026-12-01', Rechtsgrundlage: 'uwg7_b2b_presumed_consent_job_ad' } }]
});

const findGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find guides',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Leitfäden im Status Aktiv oder Test (#212). Test gilt nur für Leads mit Testdaten.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')", options: { fields: ['Leitfaden', 'Kampagne', 'Einsatz', 'Ziel', 'Einstieg', 'Fragen', 'Positionierung', 'Einwände', 'Verboten', 'Rabatt-Modus', 'Version', 'Status'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITFADEN0001', Leitfaden: 'TEST Leitfaden', Kampagne: ['recKAMPAGNE00001'], Einsatz: 'standard', Version: '2026-12-10.1', Status: 'Aktiv' } }]
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find actions',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Aktive Aktionen (#212). Gültig von/bis prüft „Select calls“ in Config.timezone. Für den Hinweis an die Agentin zählen nur die Ebenen kampagne und portal; für den Rabatt je Kanal auch kanal und kanal_art (#460).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Aktion', 'Kampagne', 'Aktiv', 'Info für die Agentin', 'Prozent', 'Gültig von', 'Gültig bis', 'Gilt für', 'Portal', 'Kanal-Art', 'Kanäle', 'Priorität'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findChannels = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find channels',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Aktive Kanäle für das Angebot im JSON (#460). Der Einkauf dient nur der Prüfung in „Select calls“ und geht nicht an den Agent.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KANAELE, returnAll: true, filterByFormula: '{Aktiv}', options: { fields: ['Kanal', 'Art', 'Laufzeit Tage', 'Einkauf netto', 'Listenpreis SC', 'Verkaufspreis netto', 'Max Rabatt %'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recKANAL000000001', Kanal: 'TEST Kanal', Art: 'Jobbörse', 'Laufzeit Tage': 30, 'Einkauf netto': 700, 'Listenpreis SC': 1200, 'Verkaufspreis netto': 990, 'Max Rabatt %': 5 } }]
});

const findCallsToday = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find calls today',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Anrufe der letzten zwei Tage mit Kampagne, für das Tageslimit je Kampagne (Tagesgrenze in Config.timezone) und für den Stopp nach drei Fehlschlägen in Folge (#520).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: "AND({Kampagne}!='', IS_AFTER({Start}, DATEADD(NOW(), -2, 'days')))", options: { fields: ['Start', 'Ende', 'Kampagne', 'Ergebnis'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findBlockedLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find blocked leads',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Leads mit Sperrwunsch: Er gilt sofort für die ganze Firma (#687), nicht erst nach dem nächsten Lauf von „Leads aus Firmen“.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: "OR({DNC}, {Status}='dnc')", options: { fields: ['Telefon', 'Firma (Datensatz)', 'Firmen-Schlüssel'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findBlockedFirms = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find blocked companies',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Firmen, die von Hand auf DNC stehen (#687).',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FIRMEN, returnAll: true, filterByFormula: '{DNC}', options: { fields: ['Telefone', 'Firmen-Schlüssel'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const selectCalls = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Select calls',
    notes: 'Freie Leitungen, nur laufende Kampagnen mit gültigem Leitfaden, Anteil und Tageslimit je Kampagne (#212), Priorität (Zweittermin, Rückruf, frische Anzeige), A/B-Zuteilung, Raumname = Call-ID.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (n) => $(n).all().map((i) => flat(i.json)).filter((r) => r.id);
const g = $('Gate').first().json;
const E164 = /^[+][1-9][0-9]{6,14}$/;
// #515: only German numbers and no special services (same list as lead-core.js and call_context.py).
const BLOCKED_PHONE_PREFIXES = ['+490', '+49110', '+49112', '+49115', '+49116', '+49118', '+4912', '+49137', '+49138', '+49180', '+49181', '+4919', '+49310', '+49311', '+49700', '+49800', '+49900'];
const dialable = (p) => p.startsWith('+49') && !BLOCKED_PHONE_PREFIXES.some((x) => p.startsWith(x));
const norm = (p) => String(p || '').replace(/\\(0\\)/g, '').replace(/[^0-9+]/g, '').replace(/^[+]490/, '+49');
const now = DateTime.now();
const recentRows = rows('Find active calls');
const active = recentRows.filter((r) => r['Reserviert bis'] && DateTime.fromISO(r['Reserviert bis']) > now);
const free = g.max_parallel - active.length;
// #520 (M8): Drei abgeschlossene Anrufe in Folge mit Ergebnis failed in den letzten 30 Minuten → Fehler
// (Error-Workflow „Fehler-Stopp“ setzt dial_enabled=false). Typisch für eine Trunk-Störung, ein falsches Secret
// oder einen Agenten, der Aufträge ablehnt. Anrufe ohne Ergebnis (laufend) zählen nicht; jedes andere
// Ergebnis unterbricht die Folge. Reihenfolge nach Ende (sonst Start), damit ein später beendeter Erfolg die
// Folge auch bei parallelen Anrufen unterbricht (Graphify, PR #537). Ausgelöst wird nur, wenn der jüngste
// Fehlschlag höchstens 10 Minuten alt ist: Der Dispatcher läuft alle 2 Minuten und nach jedem Anrufende.
// Die Prüfung steht vor dem Abbruch bei belegten Leitungen, damit sie auch dann sofort greift.
const FAIL_STREAK = 3;
const endOf = (a) => DateTime.fromISO(a['Ende'] || a['Start']);
const failWindowStart = now.minus({ minutes: 30 });
const finished = rows('Find calls today')
  .filter((a) => a['Ergebnis'] && a['Start'] && endOf(a).isValid && endOf(a) >= failWindowStart)
  .sort((a, b) => endOf(b).toMillis() - endOf(a).toMillis())
  .slice(0, FAIL_STREAK);
if (finished.length === FAIL_STREAK && finished.every((a) => a['Ergebnis'] === 'failed') && endOf(finished[0]) >= now.minus({ minutes: 10 })) {
  throw new Error(FAIL_STREAK + ' Anrufe in Folge fehlgeschlagen (Ergebnis failed, letzte 30 Minuten) – Wählen wird gestoppt. Trunk, Secrets und Agent-Logs prüfen (Runbook kill-switch.md).');
}
if (free <= 0) return [];
const busy = new Set(active.map((r) => norm(r['Telefon normalisiert'])));
const recentByPhone = {};
recentRows.forEach((r) => { const p = norm(r['Telefon normalisiert']); if (!p) return; (recentByPhone[p] = recentByPhone[p] || []).push(r.id); });
const terminByLead = {};
rows('Find due appointments').forEach((t) => { const l = (t['Lead'] || [])[0]; if (l && !terminByLead[l]) terminByLead[l] = t; });
const local = now.setZone(g.timezone || 'Europe/Berlin');
const SLOTS = String(g.retry_slots || '').split(',').map((s) => s.trim()).filter(Boolean).map((s) => { const p = s.split('-'); return { a: p[0].trim(), b: (p[1] || p[0]).trim() }; });
const at = (hm) => { const p = String(hm).split(':'); return local.set({ hour: Number(p[0]), minute: Number(p[1] || 0), second: 0, millisecond: 0 }); };
const inSlot = (i) => { const s = SLOTS[i]; return !s || (local >= at(s.a) && local <= at(s.b)); };
const out = [];
// ---- Kampagnen (ADR-0028, #212). Ohne laufende Kampagne und gültigen Leitfaden wird nicht gewählt. ----
const today = local.toISODate();
const day = (v) => String(v || '').slice(0, 10);
const link = (v) => [].concat(v || [])[0] || '';
const str = (v) => (typeof v === 'string' ? v.trim() : '');
const campaigns = {};
rows('Find campaigns').forEach((c) => { campaigns[c.id] = c; });
// Läuft = Status Aktiv (Test nur für Testdaten-Leads), Start erreicht, Ende nicht vorbei, Rechtsgrundlage gesetzt.
const running = (c, test) => !!c && (c['Status'] === 'Aktiv' || (test && c['Status'] === 'Test'))
  && !!c['Rechtsgrundlage'] && !!day(c['Start']) && day(c['Start']) <= today && (!day(c['Ende']) || day(c['Ende']) >= today);
// Gleiche Grenzen wie agent/src/stepsales_agent/campaign.py: was der Agent ablehnen würde, wird hier nicht gewählt.
const CID = /^[A-Z0-9_]{3,40}$/;
const VERSION = /^[A-Za-z0-9._-]{1,40}$/;
const EINSATZ = { default_v1: 'standard', indeed_v1: 'indeed', stepstone_v1: 'stepstone', jobboard_generic_v1: 'jobboerse', regional_v1: 'regional', career_page_v1: 'karriereseite', multi_source_v1: 'mehrere_quellen' };
const lines = (v) => String(v || '').split('\\n').map((x) => x.trim()).filter(Boolean);
const okText = (v, max, req) => (str(v) ? str(v).length <= max : !req);
const okLines = (v) => { const l = lines(v); return l.length <= 8 && l.every((x) => x.length <= 300); };
const guideOk = (lf) => VERSION.test(str(lf['Version'])) && okText(lf['Leitfaden'], 120, true) && okText(lf['Ziel'], 600, true)
  && okText(lf['Einstieg'], 600, true) && okText(lf['Positionierung'], 600, true)
  && okLines(lf['Fragen']) && okLines(lf['Verboten']) && okLines(lf['Einwände'])
  && lines(lf['Einwände']).every((x) => { const i = x.indexOf('=>'); return i > 0 && x.slice(i + 2).trim() !== ''; })
  && (!lf['Rabatt-Modus'] || ['nie_als_einstieg', 'aktion_darf_genannt_werden'].includes(lf['Rabatt-Modus']));
// #243: Eigene Rufnummer nur zusammen mit ihrem Trunk. Beide leer = gemeinsame Nummer; nur eines gesetzt oder ungültig = Kampagne läuft nicht.
const lineOk = (c) => (!str(c['Rufnummer']) && !str(c['SIP-Trunk'])) || (/^[+]49[1-9][0-9]{4,12}$/.test(str(c['Rufnummer'])) && /^ST_[A-Za-z0-9]{6,40}$/.test(str(c['SIP-Trunk'])));
const campaignOk = (c) => CID.test(str(c['Kampagnen-ID'])) && okText(c['Kampagne'], 120, true) && okText(c['Produkt'], 600, true) && okText(c['Ziel'], 600, false) && lineOk(c);
// #224: Textversion. Kennung aus dem Wortlaut (FNV-1a, 8 Hex-Zeichen), nicht von Hand gepflegt: Wer einen Text ändert,
// bekommt ohne Zutun eine neue. k = Produkt und Ziel, a = Hinweis der Aktion, i = Inbound-Bezug und Inbound-Hinweise.
// Leerraum zählt nicht, weil die Agentin jeden Text auf eine Zeile bringt.
const fingerprint = (parts) => {
  const s = parts.map((x) => str(x).replace(/\\s+/g, ' ')).join('\\n');
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i += 1) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193);
  return (h >>> 0).toString(16).padStart(8, '0');
};
const campaignTextId = (c) => 'k' + fingerprint([c['Produkt'], c['Ziel']]);
const hintTextId = (hint) => (str(hint) ? 'a' + fingerprint([hint]) : '');
const inboundTextId = (c) => (str(c['Inbound-Bezug']) || lines(c['Inbound-Hinweise']).length ? 'i' + fingerprint([c['Inbound-Bezug']].concat(lines(c['Inbound-Hinweise']))) : '');
const guides = rows('Find guides');
// Leitfaden: passender Einsatz aus Leads.Strategie, sonst „standard“. Bei mehreren gewinnt die höchste Version.
const pickGuide = (c, lead, test) => {
  const usable = guides.filter((lf) => [].concat(lf['Kampagne'] || []).includes(c.id)
    && (lf['Status'] === 'Aktiv' || (test && lf['Status'] === 'Test')) && guideOk(lf));
  const best = (e) => usable.filter((lf) => (lf['Einsatz'] || 'standard') === e).sort((a, b) => str(b['Version']).localeCompare(str(a['Version']), 'en', { numeric: true }))[0];
  return best(EINSATZ[lead['Strategie']] || 'standard') || best('standard') || null;
};
// Aktionshinweis: aktive Aktion der Kampagne im Zeitraum; Portal vor Kampagne, dann Priorität (1 = zuerst).
const actions = rows('Find actions');
const pickHint = (c, lead) => {
  const portal = String(lead['Quelle Portal'] || '').toLowerCase();
  const level = (a) => (a['Gilt für'] === 'portal' ? 0 : 1);
  const hit = actions.filter((a) => a['Aktiv'] === true && [].concat(a['Kampagne'] || []).includes(c.id)
    && (!day(a['Gültig von']) || day(a['Gültig von']) <= today) && (!day(a['Gültig bis']) || day(a['Gültig bis']) >= today)
    && ((a['Gilt für'] || 'kampagne') === 'kampagne' || (a['Gilt für'] === 'portal' && str(a['Portal']) && portal.split(/[,;/]/).map((x) => x.trim()).includes(str(a['Portal']).toLowerCase())))
    && okText(a['Info für die Agentin'], 600, true))
    .sort((a, b) => level(a) - level(b) || (Number(a['Priorität']) || 999) - (Number(b['Priorität']) || 999));
  return hit.length ? str(hit[0]['Info für die Agentin']) : null;
};
const campaignBlock = (c, lf, hint, angebot) => ({
  id: str(c['Kampagnen-ID']),
  name: str(c['Kampagne']),
  produkt: str(c['Produkt']),
  ziel: str(c['Ziel']) || null,
  aktionshinweis: hint,
  textversion: [campaignTextId(c), hintTextId(hint)].filter(Boolean).join('.'),
  leitfaden: {
    name: str(lf['Leitfaden']), einsatz: lf['Einsatz'] || 'standard', version: str(lf['Version']),
    ziel: str(lf['Ziel']), einstieg: str(lf['Einstieg']), positionierung: str(lf['Positionierung']),
    fragen: lines(lf['Fragen']), einwaende: lines(lf['Einwände']), verboten: lines(lf['Verboten']),
    rabatt_modus: lf['Rabatt-Modus'] || 'nie_als_einstieg',
  },
  angebot: angebot,
});
// ---- Rabatt Anfang (#460): wörtlich gleich in agent-tools.ts, dispatcher.ts und inbound.ts (test_n8n_rabatt) ----
// #522 (M14): Rabattgrenze als Zahl zwischen 0 und 100. Werte außerhalb werden als 0 behandelt (fail-closed).
const capPct = (v) => {
  const n = typeof v === 'number' ? v : Number(String(v == null ? '' : v).replace(',', '.').replace('%', '').trim());
  return Number.isFinite(n) && n >= 0 && n <= 100 ? n : 0;
};
// #460 (Entscheidung Denis, 2026-12-16): Der Preis eines Kanals steht fest in Airtable, n8n rechnet nichts.
// Verkauft wird zu Kanäle.Verkaufspreis netto; darunter nur mit dem Rabatt für diesen Lead (leadRabatt).
// Anbietbar nur mit Einkauf > 0, Marktpreis (Listenpreis SC) > 0 und Verkaufspreis >= Einkauf; sonst null (fail-closed).
// Der Einkauf verlässt n8n nie, der Marktpreis nur mit Config.kanal_listenpreis_nennen (ADR-0038, „Channels result“).
// Liegt der Verkaufspreis über dem Marktpreis, bleibt der Kanal anbietbar (Entscheidung Denis, 2026-12-22, #435).
const kanalPreis = (r) => {
  const ek = Number(r['Einkauf netto']);
  const mp = Number(r['Listenpreis SC']);
  const vk = Number(r['Verkaufspreis netto']);
  if (!Number.isFinite(ek) || ek <= 0 || !Number.isFinite(mp) || mp <= 0 || !Number.isFinite(vk) || vk <= 0 || vk < ek) return null;
  return Math.round(vk * 100) / 100;
};
// #460 (Entscheidung Denis, 2026-12-22): Höchstrabatt je Kanal aus Kanäle.Max Rabatt % (Zahl, 10 = 10 %). Leer, nicht lesbar
// oder außerhalb 0–100 = kein Rabatt (fail-closed). Nie unter Einkauf: Reicht der Abstand für den eingetragenen
// Wert nicht, gibt es keinen Rabatt. Nie einen Wert aus dem Einkauf ableiten, sonst ließe er sich ausrechnen.
const kanalMaxRabatt = (r) => {
  const vk = kanalPreis(r);
  if (vk === null) return 0;
  const cap = Math.floor(Math.round(capPct(r['Max Rabatt %']) * 1000) / 100) / 10;
  const ek = Number(r['Einkauf netto']);
  return vk * (100 - cap) / 100 >= ek ? cap : 0;
};
// Aktionen, die heute für diesen Lead gelten, die speziellste zuerst: kanal, kanal_art, portal, kampagne; dann Priorität
// (1 = zuerst). Die Ebene „angebot“ zählt nie.
const EBENEN = ['kanal', 'kanal_art', 'portal', 'kampagne'];
const aktionenFuer = (aktionen, lead, heute, kanal) => {
  const kampagne = [].concat(lead['Kampagne'] || [])[0];
  const portale = String(lead['Quelle Portal'] || '').toLowerCase().split(/[,;/]/).map((x) => x.trim()).filter(Boolean);
  const ebene = (x) => x['Gilt für'] || 'kampagne';
  const passt = {
    kampagne: () => true,
    portal: (x) => portale.includes(String(x['Portal'] || '').trim().toLowerCase()),
    kanal_art: (x) => !!kanal['Art'] && x['Kanal-Art'] === kanal['Art'],
    kanal: (x) => [].concat(x['Kanäle'] || []).includes(kanal.id),
  };
  return aktionen.filter((x) => x['Aktiv'] === true && !!kampagne && [].concat(x['Kampagne'] || []).includes(kampagne)
    && (!x['Gültig von'] || String(x['Gültig von']).slice(0, 10) <= heute) && (!x['Gültig bis'] || String(x['Gültig bis']).slice(0, 10) >= heute)
    && EBENEN.includes(ebene(x)) && passt[ebene(x)](x))
    .sort((x, y) => EBENEN.indexOf(ebene(x)) - EBENEN.indexOf(ebene(y)) || (Number(x['Priorität']) || 999) - (Number(y['Priorität']) || 999));
};
// Variante C (Denis, 2026-12-24): der kleinere Wert aus Aktionen.Prozent (Kampagne des Leads) und Kanäle.Max Rabatt %.
// Fehlt einer, gibt es keinen Rabatt. Es zählt nur die speziellste Aktion, auch wenn ihr Prozent leer ist.
const leadRabatt = (aktionen, lead, heute, kanal) =>
  Math.min(capPct((aktionenFuer(aktionen, lead, heute, kanal)[0] || {})['Prozent']), kanalMaxRabatt(kanal));
// ---- Rabatt Ende ----
// #460: Angebot für genau diesen Lead: alle anbietbaren Kanäle mit Preis und Rabatt. Der Einkauf bleibt in n8n.
const angebotFuer = (lead) => rows('Find channels').map((k) => ({
  kanal_id: k.id, name: str(k['Kanal']), laufzeit_tage: Number(k['Laufzeit Tage']) || null,
  preis_netto: kanalPreis(k), max_rabatt_prozent: leadRabatt(actions, lead, today, k),
})).filter((k) => k.preis_netto !== null);
// Leitungen je Kampagne (Anteil Leitungen %) und Tageslimit (Tageslimit Anrufe). Leer = keine eigene Grenze.
const busyByCampaign = {};
active.forEach((r) => { const k = link(r['Kampagne']); if (k) busyByCampaign[k] = (busyByCampaign[k] || 0) + 1; });
const callsToday = {};
rows('Find calls today').forEach((a) => {
  const k = link(a['Kampagne']);
  if (k && a['Start'] && DateTime.fromISO(a['Start']).setZone(g.timezone || 'Europe/Berlin').toISODate() === today) callsToday[k] = (callsToday[k] || 0) + 1;
});
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
// Abgerundet, aber mindestens eine Leitung, sobald der Anteil über 0 liegt: sonst wählt eine Kampagne mit
// 50 % bei einer Leitung (Testbetrieb) nie. 0 % heißt bewusst: keine Leitung.
const lineCap = (c) => {
  if (!isNum(c['Anteil Leitungen %'])) return Infinity;
  const pct = Math.min(100, Math.max(0, c['Anteil Leitungen %']));
  return pct > 0 ? Math.max(1, Math.floor((g.max_parallel * pct) / 100)) : 0;
};
const dayCap = (c) => (isNum(c['Tageslimit Anrufe']) ? Math.max(0, Math.floor(c['Tageslimit Anrufe'])) : Infinity);
// #687: Ein Sperrwunsch gilt für die ganze Firma: gleicher Datensatz, gleiche Nummer oder gleicher Firmen-Schlüssel.
// Der Schlüssel allein kann eine Firma gleichen Namens treffen; hat ein Mensch den Lead freigegeben, zählt er nicht.
// Gleiche Website-Domain und abweichende Postleitzahl prüft weiter nur lead-core („Leads aus Firmen“).
const blocked = { firms: new Set(), phones: new Set(), keys: new Set() };
const block = (firms, phones, key) => {
  firms.forEach((id) => blocked.firms.add(id));
  phones.map(norm).filter(Boolean).forEach((p) => blocked.phones.add(p));
  if (str(key)) blocked.keys.add(str(key));
};
rows('Find blocked leads').forEach((l) => block([].concat(l['Firma (Datensatz)'] || []), [l['Telefon']], l['Firmen-Schlüssel']));
rows('Find blocked companies').forEach((f) => block([f.id], String(f['Telefone'] || '').split('\\n'), f['Firmen-Schlüssel']));
const companyBlocked = (r, phone) => blocked.phones.has(phone)
  || [].concat(r['Firma (Datensatz)'] || []).some((id) => blocked.firms.has(id))
  || (r['Prüfung Entscheidung'] !== 'freigegeben' && blocked.keys.has(str(r['Firmen-Schlüssel'])));
// #519: Rückrufe/Zweittermine aus der eigenen Abfrage zuerst, doppelte Leads nur einmal.
const leadSeen = new Set();
rows('Find priority leads').concat(rows('Find eligible leads'), $('Find more leads').isExecuted ? rows('Find more leads') : []).filter((r) => !leadSeen.has(r.id) && leadSeen.add(r.id)).forEach((r) => {
  const phone = norm(r['Telefon']);
  if (!E164.test(phone) || !dialable(phone) || busy.has(phone)) return;
  if ((recentByPhone[phone] || []).some((id) => id !== r.id)) return;
  if (companyBlocked(r, phone)) return;
  const test = r['Testdaten'] === true;
  const c = campaigns[link(r['Kampagne'])];
  if (!running(c, test) || !campaignOk(c)) return;
  const lf = pickGuide(c, r, test);
  if (!lf) return;
  const t = terminByLead[r.id];
  let type = 'erstgespraech';
  let prio = 3;
  if (t) { type = 'zweittermin'; prio = 0; }
  else if (r['Status'] === 'second_call_scheduled') return;
  else if (r['Nächster Schritt'] === 'callback_agreed' && r['Rückruf am']) { type = 'rueckruf'; prio = 1; }
  else {
    if (Number.isInteger(r['Slot']) && !inSlot(r['Slot'])) return;
    if (!(Number(r['Versuche']) > 0)) prio = 2;
  }
  out.push({ r: r, t: t, type: type, prio: prio, phone: phone, c: c, campaign: campaignBlock(c, lf, pickHint(c, r), angebotFuer(r)) });
});
out.sort((a, b) => {
  if (a.prio !== b.prio) return a.prio - b.prio;
  const ad = String(a.r['Anzeigen-Datum'] || ''); const bd = String(b.r['Anzeigen-Datum'] || '');
  if (ad !== bd) return bd.localeCompare(ad);
  return String(a.r['Nächster Versuch'] || '').localeCompare(String(b.r['Nächster Versuch'] || ''));
});
const seen = new Set();
const picked = [];
const usedLines = {};
const usedToday = {};
out.forEach((c) => {
  if (picked.length >= free || seen.has(c.phone)) return;
  const k = c.c.id;
  if ((busyByCampaign[k] || 0) + (usedLines[k] || 0) >= lineCap(c.c)) return;
  if ((callsToday[k] || 0) + (usedToday[k] || 0) >= dayCap(c.c)) return;
  usedLines[k] = (usedLines[k] || 0) + 1;
  usedToday[k] = (usedToday[k] || 0) + 1;
  seen.add(c.phone);
  picked.push(c);
});
// #519 (M5): Das Zeitbudget für Reservieren und Bestätigen (ADR-0020) beginnt erst hier, nach allen Lese-Aufrufen.
const selectedAt = DateTime.now().toUTC().toISO();
return picked.map((c) => {
  // ADR-0021: Gemini ist nicht mehr produktiv. Bei 100 % GPT-Live gehen auch früher Gemini zugeteilte Leads an GPT-Live.
  const kept = c.r['Agent'] === 'stepsales-gemini' && g.ab_split >= 100 ? '' : c.r['Agent'];
  const agent = kept || (Math.random() * 100 < g.ab_split ? 'stepsales-gptlive' : 'stepsales-gemini');
  const room = 'call-' + c.r.id.slice(3) + '-' + now.toMillis().toString(36) + Math.random().toString(36).slice(2, 6);
  return { json: {
    lead_id: c.r.id,
    phone: c.phone,
    room: room,
    agent: agent,
    agent_was_set: !!kept,
    call_type: c.type,
    termin_kontext: c.t ? String(c.t['Kontext für Agent'] || '') : '',
    first_call_id: c.t && Array.isArray(c.t['Erstgespräch']) ? c.t['Erstgespräch'][0] : '',
    reserve_until: now.plus({ seconds: g.max_call_seconds + 600 }).toUTC().toISO(),
    attempts: (Number(c.r['Versuche']) || 0) + 1,
    campaign_record_id: c.c.id,
    // #243: eigene Nummer der Kampagne; null = Trunk und Nummer des Agents
    sip_number: str(c.c['Rufnummer']) || null,
    sip_trunk_id: str(c.c['SIP-Trunk']) || null,
    campaign: c.campaign,
    selected_at: selectedAt,
  } };
});`
    }
  },
  output: [{ json: { lead_id: 'recTESTLEAD000001', phone: '+4930123456789', room: 'call-TESTLEAD000001-abc123', agent: 'stepsales-gemini', agent_was_set: false, call_type: 'erstgespraech', termin_kontext: '', first_call_id: '', reserve_until: '2026-11-26T09:20:00.000Z', attempts: 1 } }]
});

const reread = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-read lead',
    parameters: { resource: 'record', operation: 'get', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, id: expr('{{ $json.lead_id }}') },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Telefon: '+4930123456789', Wählbar: true, Testdaten: true, Versuche: 0 } }]
});

const verify = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Verify and reserve',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const g = $('Gate').first().json;
const now = DateTime.now();
// Zeitbudget (ADR-0020): Hat der Lauf bis hierher schon mehr als die halbe Wartezeit gebraucht, reserviert er
// nichts. So bleibt nach einem langsamen Lauf keine Reservierung ohne Anruf stehen; der nächste Lauf versucht es neu.
const settle = Number(g.settle_seconds) || 8;
// #519 (M5): gemessen ab dem Ende der Auswahl („Select calls“), nicht ab dem Gate. Zwischen Gate und Auswahl
// liegen acht Lese-Aufrufe; die halbe Wartezeit gilt nur für frisch lesen und reservieren.
const selectedAt = String($('Select calls').first().json.selected_at || '');
const used = now.diff(DateTime.fromISO(selectedAt)).as('seconds');
if (!(used >= 0 && used <= settle / 2)) return [];
const out = [];
$input.all().forEach((item, i) => {
  const r = Object.assign({ id: item.json.id }, item.json.fields || item.json);
  const sel = $('Select calls').itemMatching(i).json;
  const reservedUntil = r['Reserviert bis'] ? DateTime.fromISO(r['Reserviert bis']) : null;
  const okTest = !g.test_only || r['Testdaten'] === true;
  // Eligibility gate (ADR-0015, Datenvertrag §4): echte Leads nur mit Eligibility Status = eligible
  const okEligible = r['Testdaten'] === true || r['Eligibility Status'] === 'eligible';
  const ok = r.id === sel.lead_id
    && r['Wählbar'] === true
    && r['DNC'] !== true
    && okTest
    && okEligible
    && String(r['Telefon'] || '').replace(/\\(0\\)/g, '').replace(/[^0-9+]/g, '').replace(/^[+]490/, '+49') === sel.phone
    && (!reservedUntil || reservedUntil < now)
    && (Number(r['Versuche']) || 0) + 1 === sel.attempts
    // #215: Der Lead kann seit der Auswahl die Kampagne gewechselt haben; dann gilt der Leitfaden nicht mehr.
    && [].concat(r['Kampagne'] || [])[0] === sel.campaign_record_id;
  if (!ok) return;
  const u = {
    id: r.id,
    'Reserviert bis': sel.reserve_until,
    // Eindeutige Kennung dieses Laufs (= Call-ID). Nur wer sie nach der Wartezeit noch vorfindet, wählt.
    'Reservierung': sel.room,
    'Letzter Versuch': now.toUTC().toISO(),
    'Versuche': sel.attempts,
    'Nächster Versuch': now.plus({ hours: g.retry_hours }).toUTC().toISO(),
  };
  if (!sel.agent_was_set) u['Agent'] = sel.agent;
  out.push({ json: u, pairedItem: { item: i } });
});
return out;`
    }
  },
  output: [{ json: { id: 'recTESTLEAD000001', 'Reserviert bis': '2026-11-26T09:20:00.000Z', Reservierung: 'call-TESTLEAD000001-abc123', Versuche: 1 } }]
});

const reserve = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Reserve lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const settle = node({
  type: 'n8n-nodes-base.wait',
  version: 1.1,
  config: {
    name: 'Settle',
    notes: 'Wartet, bis ein gleichzeitig laufender Dispatcher seine Reservierungen geschrieben hat. Erst danach wird zurückgelesen (ADR-0020).',
    parameters: { resume: 'timeInterval', amount: expr("{{ $('Gate').first().json.settle_seconds }}"), unit: 'seconds' }
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const recheckSwitch = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-check kill switch',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Liest dial_enabled nach der Wartezeit noch einmal: Wer inzwischen gestoppt hat, bekommt keinen Anruf mehr aus einem laufenden Lauf.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, filterByFormula: "{Schlüssel}='dial_enabled'", options: { fields: ['Schlüssel', 'Wert'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recaVJAccCixYgmwv', 'Schlüssel': 'dial_enabled', 'Wert': 'true' } }]
});

const readReservations = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Read reservations',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Alle Leads mit laufender Reservierung: die eigenen und die anderer Läufe und laufender Anrufe.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: 'IS_AFTER({Reserviert bis}, NOW())', options: { fields: ['Reserviert bis', 'Reservierung', 'Letzter Versuch', 'Versuche', 'Agent', 'Firma', 'Ansprechpartner', 'Rolle', 'Anzeigen-Titel', 'Quelle Portal', 'Anzeigen-Datum', 'Anzeige', 'Testdaten'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', 'Reserviert bis': '2026-11-26T09:20:00.000Z', Reservierung: 'call-TESTLEAD000001-abc123', 'Letzter Versuch': '2026-11-26T09:00:01.000Z', Versuche: 1, Agent: 'stepsales-gemini', Firma: 'TEST Musterbau GmbH', Testdaten: true } }]
});

const confirm = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Confirm reservation',
    notes: 'Gibt nur Leads weiter, die noch die Kennung dieses Laufs tragen und innerhalb der Leitungszahl liegen. Alles andere wird nicht gewählt (fail-closed).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `// Der Takt und der Sofort-Lauf nach einem Anrufende können gleichzeitig laufen. Airtable kennt kein
// "schreibe nur, wenn unverändert". Deshalb (ADR-0020): Kennung schreiben, warten, alle Reservierungen lesen.
// 1. Derselbe Lead: Wer zuletzt schreibt, findet seine Kennung und wählt; der andere findet eine fremde und lässt los.
// 2. Verschiedene Leads: Alle Läufe sehen dieselbe Liste und ordnen sie gleich (älteste Reservierung zuerst).
//    Gewählt wird nur, was innerhalb der Leitungszahl liegt. So entstehen nie mehr Anrufe als Leitungen.
// Beides trägt nur, wenn jeder Lauf vom ersten Lesen bis zum letzten Schreiben kürzer war als die Wartezeit.
// Ein Lauf, der länger gebraucht hat, kann das nicht garantieren und wählt deshalb nicht.
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const g = $('Gate').first().json;
const sels = $('Select calls').all().map((i) => i.json);
const now = DateTime.now();
const settle = Number(g.settle_seconds) || 8;
const elapsed = now.diff(DateTime.fromISO(String((sels[0] || {}).selected_at || ''))).as('seconds');
if (!(elapsed >= settle && elapsed <= 2 * settle)) return [];
// Kill-Switch: Seit dem Gate ist die Wartezeit vergangen. Steht dial_enabled nicht mehr auf true, wird nicht gewählt.
const sw = $('Re-check kill switch').all().map((i) => flat(i.json)).find((r) => r['Schlüssel'] === 'dial_enabled');
if (!sw || String(sw['Wert'] == null ? '' : sw['Wert']).trim() !== 'true') return [];
const text = (v) => String(v || '');
const rows = $input.all().map((i) => flat(i.json))
  .filter((r) => r.id && r['Reserviert bis'] && DateTime.fromISO(r['Reserviert bis']) > now)
  .sort((a, b) => text(a['Letzter Versuch']).localeCompare(text(b['Letzter Versuch']))
    || text(a['Reservierung']).localeCompare(text(b['Reservierung']))
    || a.id.localeCompare(b.id));
const out = [];
rows.forEach((lead, rank) => {
  if (rank >= g.max_parallel) return;
  const sel = sels.find((x) => x.lead_id === lead.id);
  if (!sel) return;
  const ok = lead['Reservierung'] === sel.room
    && Number(lead['Versuche']) === sel.attempts
    && lead['Agent'] === sel.agent
    && Math.abs(DateTime.fromISO(lead['Reserviert bis']).toMillis() - DateTime.fromISO(sel.reserve_until).toMillis()) < 60000;
  if (ok) out.push({ json: lead });
});
return out;`
    }
  },
  output: [{ json: { id: 'recTESTLEAD000001', 'Reserviert bis': '2026-11-26T09:20:00.000Z', Reservierung: 'call-TESTLEAD000001-abc123', 'Letzter Versuch': '2026-11-26T09:00:01.000Z', Versuche: 1, Agent: 'stepsales-gemini', Firma: 'TEST Musterbau GmbH', Testdaten: true } }]
});

const findFirstCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find first calls',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, returnAll: true, filterByFormula: expr("OR(RECORD_ID()='none'{{ $('Select calls').all().map(i => String(i.json.first_call_id || '').replace(/[^A-Za-z0-9]/g, '')).filter(Boolean).map(id => \", RECORD_ID()='\" + id + \"'\").join('') }})"), options: { fields: ['Zusammenfassung'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const findPostings = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find postings',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Text, Link und TheirStack-Zahlen der Stellenanzeige, mit der ein bestätigter Lead verknüpft ist (Leads.Anzeige, #152, #499). Ohne Verknüpfung kommt nichts zurück; der Anruf läuft dann wie bisher ohne Anzeigentext und ohne Zahlen.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANZEIGEN, returnAll: true, filterByFormula: expr("OR(RECORD_ID()='none'{{ $('Confirm reservation').all().map(i => String([].concat((i.json.fields || i.json)['Anzeige'] || [])[0] || '').replace(/[^A-Za-z0-9]/g, '')).filter(Boolean).map(id => \", RECORD_ID()='\" + id + \"'\").join('') }})"), options: { fields: ['Anzeigentext', 'URL', 'Anzahl Anzeigen 30 Tage', 'Anzahl Anzeigen Stand'] } },
    credentials: AT
  },
  output: [{ json: {} }]
});

const buildDispatch = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build dispatch',
    notes: 'Metadaten nach docs/contracts/dispatch-metadata.md',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
// #580: Anrufe.Modell traegt den Anbieter, nicht die Modellversion. Der Anbieter aendert sich
// nur, wenn ein neuer Agent dazukommt; eine neue Modellversion (z. B. gpt-live-1.1 -> 1.2)
// laesst diese Zeile unberuehrt. Die genaue Version steht im Tracing (stepsales.model).
const PROVIDER = { 'stepsales-gptlive': 'OpenAI', 'stepsales-gemini': 'Google' };
const sels = $('Select calls').all().map((i) => i.json);
const firsts = {};
$('Find first calls').all().map((i) => flat(i.json)).filter((r) => r.id).forEach((r) => { firsts[r.id] = String(r['Zusammenfassung'] || ''); });
// #152: Text und Link der verknüpften Anzeige (Leads.Anzeige). Der Agent kürzt und bereinigt erneut.
const AD_TEXT_MAX = 7000;
// #360: Schalter aus dem Gate; fehlt er, bleibt das Hormon-Modul aus
const gateItems = $('Gate').all();
const hormonesOn = gateItems.length > 0 && gateItems[0].json.hormones_enabled === true;
const ads = {};
$('Find postings').all().map((i) => flat(i.json)).filter((r) => r.id).forEach((r) => { ads[r.id] = r; });
return $('Confirm reservation').all().map((item) => {
  const lead = flat(item.json);
  const sel = sels.find((x) => x.lead_id === lead.id);
  if (!sel) throw new Error('Auswahl zu Lead ' + lead.id + ' fehlt');
  let previous = null;
  if (sel.call_type === 'zweittermin') {
    const first = sel.first_call_id ? firsts[sel.first_call_id] : '';
    previous = [sel.termin_kontext ? 'Thema: ' + sel.termin_kontext : '', first ? 'Erstgespräch: ' + first : ''].filter(Boolean).join('\\n');
    if (!previous) throw new Error('Zweittermin für Lead ' + sel.lead_id + ' ohne Thema und ohne Erstgespräch – nicht gewählt (fail-closed)');
  }
  const ad = ads[[].concat(lead['Anzeige'] || [])[0]] || {};
  const adText = String(ad['Anzeigentext'] || '').trim().slice(0, AD_TEXT_MAX);
  const adUrl = String(ad['URL'] || '').trim();
  // #499: Momentaufnahme aus TheirStack (Anzahl Anzeigen der Firma in 30 Tagen, Stand-Datum).
  // Ungültig oder leer (z. B. Apify-Anzeige): null; der Agent verwirft es dann und bricht nicht ab.
  const ads30 = ad['Anzahl Anzeigen 30 Tage'];
  const ads30Count = Number.isInteger(ads30) && ads30 >= 0 ? ads30 : null;
  const ads30StandRaw = String(ad['Anzahl Anzeigen Stand'] || '').trim();
  const ads30Stand = /^\\d{4}-\\d{2}-\\d{2}$/.test(ads30StandRaw) ? ads30StandRaw : null;
  const meta = {
    lead_id: sel.lead_id,
    phone_number: sel.phone,
    call_id: sel.room,
    call_type: sel.call_type,
    lead: {
      firma: lead['Firma'] || '',
      ansprechpartner: lead['Ansprechpartner'] || null,
      rolle: lead['Rolle'] || null,
      anzeigen_titel: lead['Anzeigen-Titel'] || null,
      quelle_portal: lead['Quelle Portal'] || null,
      anzeigen_datum: lead['Anzeigen-Datum'] || null,
      anzeigen_text: adText || null,
      anzeigen_url: /^https?:[/][/]\\S+$/.test(adUrl) ? adUrl : null,
      anzeigen_anzahl_30_tage: ads30Count,
      anzeigen_anzahl_stand: ads30Stand,
    },
    previous_summary: previous,
    test: lead['Testdaten'] === true,
    // #210/#212: Pflicht bei ausgehenden Anrufen; ohne gültige Kampagne bricht der Agent ab.
    campaign: sel.campaign,
    // #243: beide oder keines; der Agent bricht sonst ab
    sip_number: sel.sip_number || null,
    sip_trunk_id: sel.sip_trunk_id || null,
    hormones_enabled: hormonesOn,
    // #640: Gesprächsgrenze; fehlt sie, gilt im Agent STEPSALES_MAX_CALL_SECONDS
    max_call_seconds: gateItems.length > 0 ? gateItems[0].json.max_call_seconds : undefined,
  };
  if (!sel.campaign || !sel.campaign.id || !sel.campaign_record_id) throw new Error('Kampagne zu Lead ' + sel.lead_id + ' fehlt – nicht gewählt (fail-closed)');
  return { json: {
    'Call-ID': sel.room,
    'Agent': sel.agent,
    'Modell': PROVIDER[sel.agent],
    'Typ': sel.call_type,
    'Start': DateTime.now().toUTC().toISO(),
    'Testdaten': lead['Testdaten'] === true,
    'Lead': [sel.lead_id],
    'Kampagne': [sel.campaign_record_id],
    // Gleiches Format wie campaign.call_labels im Agent.
    'Strategie': sel.campaign.id + '/' + sel.campaign.leitfaden.einsatz,
    // #224: Version des Leitfadens, nach „+“ die Textversion der Kampagne.
    'Prompt-Version': sel.campaign.leitfaden.version + (sel.campaign.textversion ? '+' + sel.campaign.textversion : ''),
    _metadata: JSON.stringify(meta),
  } };
});`
    }
  },
  output: [{ json: { 'Call-ID': 'call-TESTLEAD000001-abc123', Agent: 'stepsales-gemini', Modell: 'Google', Typ: 'erstgespraech', Testdaten: true, Lead: ['recTESTLEAD000001'], _metadata: '{}' } }]
});

const createCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Create call record',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_ANRUFE, columns: { mappingMode: 'autoMapInputData', value: {} }, options: { typecast: true, ignoreFields: '_metadata' } },
    credentials: AT
  },
  output: [{ json: { id: 'recCALL0000000001' } }]
});

const signToken = node({
  type: 'n8n-nodes-base.jwt',
  version: 1,
  config: {
    name: 'Create LiveKit token',
    notes: 'HS256, 5 Minuten. iss = Config.livekit_api_key (Key-ID, kein Geheimnis); das API-Secret liegt nur in der JWT-Credential.',
    parameters: {
      operation: 'sign',
      useJson: true,
      claimsJson: expr("{{ ({ iss: $('Gate').first().json.livekit_api_key, sub: 'stepsales-n8n-dispatcher', nbf: Math.floor(Date.now() / 1000) - 10, exp: Math.floor(Date.now() / 1000) + 300, video: { room: $('Build dispatch').item.json['Call-ID'], roomAdmin: true, roomCreate: true } }) }}"),
      options: { algorithm: 'HS256' }
    },
    credentials: { jwtAuth: newCredential('StepSales LiveKit') }
  },
  output: [{ json: { token: 'eyJ.x.y' } }]
});

const dispatch = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Dispatch agent',
    onError: 'continueErrorOutput',
    notes: 'AgentDispatchService/CreateDispatch legt den Raum an und schickt den Agenten hinein. Der Agent wählt selbst (CreateSIPParticipant, AMD).',
    parameters: {
      method: 'POST',
      url: expr("{{ $('Gate').first().json.livekit_http_url }}/twirp/livekit.AgentDispatchService/CreateDispatch"),
      sendHeaders: true,
      headerParameters: { parameters: [{ name: 'Authorization', value: expr('Bearer {{ $json.token }}') }] },
      sendBody: true,
      contentType: 'json',
      specifyBody: 'json',
      jsonBody: expr("{{ JSON.stringify({ agent_name: $('Build dispatch').item.json.Agent, room: $('Build dispatch').item.json['Call-ID'], metadata: $('Build dispatch').item.json._metadata }) }}"),
      options: { timeout: 15000 }
    }
  },
  output: [{ json: { id: 'AD_xxxx', agent_name: 'stepsales-gemini', room: 'call-TESTLEAD000001-abc123' } }]
});

const failurePayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Dispatch failed: lead payload',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `return $input.all().map((item, i) => {
  const b = $('Build dispatch').itemMatching(i).json;
  const err = item.json.error;
  const msg = String((err && (err.message || err.description)) || err || 'unbekannt').slice(0, 300);
  return { json: {
    id: b['Lead'][0],
    'Reserviert bis': null,
    'Wählbar': false,
    'Fehlernotiz': DateTime.now().setZone('Europe/Berlin').toFormat('dd.MM.yyyy HH:mm') + ' Dispatch fehlgeschlagen (' + b['Call-ID'] + '): ' + msg,
    _msg: msg,
  }, pairedItem: { item: i } };
});`
    }
  },
  output: [{ json: { id: 'recTESTLEAD000001', 'Reserviert bis': null, Wählbar: false, Fehlernotiz: 'Dispatch fehlgeschlagen', _msg: '401' } }]
});

const markFailed = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Dispatch failed: mark lead',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, columns: ID_MATCH, options: { typecast: true, ignoreFields: '_msg' } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001' } }]
});

const stopRun = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Dispatch failed: stop dialing',
    notes: 'Wirft absichtlich einen Fehler: der Error-Workflow "StepSales – Fehler-Stopp" setzt dial_enabled=false (fail-closed).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `throw new Error('Dispatch fehlgeschlagen: ' + $('Dispatch failed: lead payload').first().json._msg);`
    }
  }
});

const note = sticky('## StepSales – Dispatcher\nAlle 2 Min. (Europe/Berlin) und sofort nach jedem Anrufende (Aufruf aus Agent-Tools). Wählt nur bei Config.dial_enabled = true, in den Anrufzeiten, außerhalb Config.sperrtage.\nLeitungen: max_parallel_calls, gedeckelt durch max_parallel_hard_limit (Standard 3, nie über 20).\nTestbetrieb (test_mode, kein anbietbarer Kanal oder leere anzeigenummer): nur Leads mit Testdaten.\nReservierung fail-closed: frisch lesen, prüfen, mit Kennung reservieren, warten, Kill-Switch und alle Reservierungen neu lesen. Gewählt wird nur, was die eigene Kennung trägt und innerhalb der Leitungszahl liegt (ADR-0020).\nKampagnen (#212): nur Leads mit laufender Kampagne (Status Aktiv, Test nur für Testdaten; Start/Ende in Config.timezone; Rechtsgrundlage gesetzt) und gültigem Leitfaden. Anteil Leitungen und Tageslimit je Kampagne. Die Kampagne geht als campaign in die Metadaten.\nA/B: Leads.Agent wird beim ersten Wählen gesetzt und nie geändert.\nn8n dispatcht nur; der Agent wählt selbst. Jeder Dispatch-Fehler stoppt das Wählen (Fehler-Stopp).\nLebenszeichen (#536): Jeder Lauf schreibt seinen Beginn nach Config.dispatcher_last_run, auch wenn nicht gewählt wird; „Alert“ meldet, wenn es in der Anrufzeit ausbleibt.\nRunbook: docs/runbooks/kill-switch.md', [every2min, onCallEnded, loadConfig, gate], { color: 4 });

export default workflow('stepsales-dispatcher', 'StepSales – Dispatcher')
  .add(every2min)
  .to(loadConfig)
  .add(onCallEnded)
  .to(loadConfig)
  .add(loadConfig)
  .to(heartbeatPayload)
  .to(writeHeartbeat)
  .add(loadConfig)
  .to(findOfferable)
  .to(gate)
  .to(findActive)
  .to(findCampaigns)
  .to(leadFilter)
  .to(findEligible)
  .to(findCallsToday)
  .to(refillFilter)
  .to(needsRefill.onTrue(findMore.to(findPriority)).onFalse(findPriority))
  .add(findPriority)
  .to(findAppointments)
  .to(findGuides)
  .to(findActions)
  .to(findChannels)
  .to(findBlockedLeads)
  .to(findBlockedFirms)
  .to(selectCalls)
  .to(reread)
  .to(verify)
  .to(reserve)
  .to(settle)
  .to(recheckSwitch)
  .to(readReservations)
  .to(confirm)
  .to(findFirstCall)
  .to(findPostings)
  .to(buildDispatch)
  .to(createCall)
  .to(signToken)
  .to(dispatch)
  .add(dispatch.onError(failurePayload.to(markFailed.to(stopRun))))
  .add(note)
  .group('Freigabe', [loadConfig, heartbeatPayload, writeHeartbeat, findOfferable, gate], { description: 'Lebenszeichen schreiben (#536). Kill-Switch, Anrufzeiten, Sperrtage, Testbetrieb.' })
  .group('Auswahl', [findActive, findCampaigns, leadFilter, findEligible, findCallsToday, refillFilter, needsRefill, findMore, findPriority, findAppointments, findGuides, findActions, findChannels, findBlockedLeads, findBlockedFirms, selectCalls], { description: 'Freie Leitungen, wählbare Leads, fällige Zweittermine, laufende Kampagnen mit Leitfaden, Aktion, Anteil und Tageslimit, Priorität und A/B.' })
  .group('Reservierung', [reread, verify, reserve, settle, recheckSwitch, readReservations, confirm], { description: 'Frisch lesen, erneut prüfen, mit Kennung reservieren, warten, Kill-Switch und alle Reservierungen lesen, bestätigen (fail-closed).' })
  .group('Dispatch', [findFirstCall, findPostings, buildDispatch, createCall, signToken, dispatch], { description: 'Erstgespräch und Anzeige lesen, Metadaten bauen, Anruf anlegen, kurzlebiges Token, Agent in den Raum schicken.' })
  .group('Bei Fehler', [failurePayload, markFailed, stopRun], { description: 'Lead sperren und mit Fehler enden: Fehler-Stopp schaltet das Wählen ab.' });
