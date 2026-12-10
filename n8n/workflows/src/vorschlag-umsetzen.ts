import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// „StepSales – Vorschlag umsetzen“ (#205, ADR-0031): schreibt angenommene Vorschläge aus
// `Suchbegriff-Vorschläge` in `Lead-Regeln.Suchbegriffe` und lässt unbeantwortete verfallen.
// An einer Regel ändert der Lauf nur das Feld `Suchbegriffe`. Er nimmt nichts von selbst an.
// Sicher im Standard: `suchbegriffe_automatik_aktiv` leer/false → nur zählen (Fehler-Log), nichts ändern.
// In n8n: jfw9JJvg2hwUOhOq, angelegt 2026-12-10, inaktiv. Veröffentlichen nur nach „bestätige“.
// Quelltext weiter als n8n: Der Vermerk vor dem Schreiben der Regel („Split pre-marks“, „Mark proposals
// before write“, „Rule updates after mark“) steht dort noch nicht. Übernahme nur nach „bestätige“.
// Schreibweise in den Code-Nodes: Der Code steht in einem Template-Literal. `\\n`, `\\s` und `\\d` im
// Quelltext kommen in n8n als `\n`, `\s` und `\d` an (wie in den anderen Workflows). Dass der getestete
// Code Zeichen für Zeichen der von JavaScript ausgewertete ist, prüft `test_n8n_compare_export.py`.

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_VORSCHLAEGE = { __rl: true, mode: 'id', value: 'tblNHhlFqTheKuzhK', cachedResultName: 'Suchbegriff-Vorschläge' };
const T_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };

const hourly = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Hourly Mon-Fri', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '20 8-18 * * 1-5' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
});

const manual = trigger({
  type: 'n8n-nodes-base.manualTrigger',
  version: 1,
  config: { name: 'Lauf starten', parameters: {} },
  output: [{ json: {} }]
});

const findOpen = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find open proposals',
    executeOnce: true,
    notes: 'Angenommen, noch offen oder abgelehnt ohne Zeitstempel. Kein Treffer: Der Lauf endet hier mit einem Airtable-Aufruf.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_VORSCHLAEGE, returnAll: true,
      filterByFormula: "OR({Status}='angenommen', {Status}='vorgeschlagen', AND({Status}='abgelehnt', {Entschieden am}=BLANK()))",
      options: { fields: ['Vorschlag', 'Begriff', 'Art', 'Lead-Regel', 'Status', 'Verfällt am', 'Entschieden am', 'Umgesetzt am', 'Notiz'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTVORSCHLAG1', Vorschlag: 'aufnehmen: TEST Beruf (TEST Regel)', Begriff: 'TEST Beruf', Art: 'aufnehmen', 'Lead-Regel': ['recTESTREGEL00001'], Status: 'angenommen', 'Verfällt am': '2026-12-24' } }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT },
  output: [{ json: { id: 'recCONFIG00000001', 'Schlüssel': 'suchbegriffe_automatik_aktiv', 'Wert': 'false' } }]
});

const findApplied = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find applied proposals',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Für die Grenze je Monat: umgesetzte Vorschläge mit Zeitpunkt. Den Monat (Europe/Berlin) bestimmt „Plan changes“.',
    parameters: {
      resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_VORSCHLAEGE, returnAll: true,
      filterByFormula: "AND({Status}='umgesetzt', {Umgesetzt am}!=BLANK())",
      options: { fields: ['Status', 'Umgesetzt am'] }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTVORSCHLAG2', Status: 'umgesetzt', 'Umgesetzt am': '2026-12-03T09:00:00.000Z' } }]
});

const findRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find rules',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, options: { fields: ['Regel', 'Suchbegriffe'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTREGEL00001', Regel: 'TEST Regel', Suchbegriffe: 'TEST Maurer\nTEST Zimmerer' } }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Plan changes',
    notes: 'Entscheidet je Vorschlag: umsetzen, ohne Änderung erledigen, nicht umsetzen, warten, verfallen. Ohne den Schalter in Config bleiben beide Änderungslisten leer.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json)).filter((r) => r.id);
const cfg = {};
for (const r of rows('Load config')) cfg[String(r['Schlüssel'] || '')] = String(r['Wert'] == null ? '' : r['Wert']).trim();
// Fehlt ein Wert oder ist er ungültig, gelten die Werte aus ADR-0031 (8 je Monat, 50 je Regel).
const intIn = (raw, def, min, max) => { const n = Number(raw); return Number.isInteger(n) && n >= min && n <= max ? n : def; };
const active = cfg['suchbegriffe_automatik_aktiv'] === 'true';
const maxMonth = intIn(cfg['suchbegriffe_max_aenderungen_monat'], 8, 1, 50);
const maxPerRule = intIn(cfg['suchbegriffe_max_je_regel'], 50, 1, 200);
const MAX_LEN = 80;
const ZONE = 'Europe/Berlin';
const now = DateTime.now();
const nowIso = now.toUTC().toISO();
const today = now.setZone(ZONE).toISODate();
const month = now.setZone(ZONE).toFormat('yyyy-MM');
const clean = (v) => String(v == null ? '' : v).replace(/\\s+/g, ' ').trim();
const key = (v) => clean(v).toLowerCase();
const arr = (v) => (Array.isArray(v) ? v : (v == null || v === '' ? [] : [v]));

// Regeln: Zeilen bleiben, wie sie sind (nur Rand-Leerzeichen und leere Zeilen fallen weg).
const rules = {};
for (const r of rows('Find rules')) {
  const lines = String(r['Suchbegriffe'] || '').split('\\n').map((l) => l.trim()).filter(Boolean);
  rules[r.id] = { id: r.id, name: clean(r['Regel']) || r.id, lines: lines, before: lines.join('\\n'), changed: false };
}
const has = (rule, term) => rule.lines.some((l) => key(l) === key(term));
const distinct = (rule) => new Set(rule.lines.map(key)).size;

const appliedBefore = rows('Find applied proposals').filter((p) => {
  if (p['Status'] !== 'umgesetzt' || !p['Umgesetzt am']) return false;
  const d = DateTime.fromISO(String(p['Umgesetzt am']));
  return d.isValid && d.setZone(ZONE).toFormat('yyyy-MM') === month;
}).length;

const TEXT = {
  art_unbekannt: 'Art ist weder aufnehmen noch streichen',
  begriff_leer: 'Begriff ist leer',
  begriff_mit_komma: 'Begriff enthält ein Komma (ein Begriff je Vorschlag)',
  begriff_zu_lang: 'Begriff hat mehr als ' + MAX_LEN + ' Zeichen',
  regel_fehlt: 'keine Lead-Regel verknüpft',
  regel_nicht_eindeutig: 'mehr als eine Lead-Regel verknüpft',
  regel_unbekannt: 'verknüpfte Lead-Regel nicht gefunden',
  regel_ohne_eigene_liste: 'Regel hat keine eigenen Suchbegriffe (leer = Liste aus dem Repo); erst den Startbestand eintragen',
  letzter_begriff: 'wäre der letzte Begriff der Regel; ein leeres Feld schaltet die Liste aus dem Repo ein',
  regel_voll: 'Regel hat schon ' + maxPerRule + ' Begriffe (suchbegriffe_max_je_regel)',
  widerspruch: 'derselbe Begriff soll in einem Lauf aufgenommen und gestrichen werden',
  monatsgrenze: 'Grenze von ' + maxMonth + ' Änderungen je Monat erreicht (suchbegriffe_max_aenderungen_monat); wird im nächsten Monat umgesetzt',
  frist_fehlt: 'Verfällt am fehlt oder ist kein Datum',
};

const open = rows('Find open proposals');
const results = [];
const propUpdates = [];
const summary = { applied: 0, noop: 0, resumed: 0, blocked: 0, expired: 0, stamped: 0 };
// Vermerk vor dem Schreiben der Regel: Bricht der Lauf danach ab, erkennt der nächste Lauf daran,
// dass er die Regel selbst geändert hat, und zählt die Änderung für den Monat des Vermerks.
const premarks = [];
let newNotes = 0;
const base = (p) => ({ id: p.id, vorschlag: clean(p['Vorschlag']), begriff: clean(p['Begriff']), art: clean(p['Art']), regel: '' });
// Die Notiz gehört dem Team: Der Lauf hängt nur Zeilen mit „[Automatik]“ an.
const withNote = (p, line) => { const old = String(p['Notiz'] || '').trim(); return old ? old + '\\n' + line : line; };
const push = (upd) => { if (Object.keys(upd).length > 1) propUpdates.push(upd); };
// Hinweis nur einmal je Grund: Steht die Marke schon in der Notiz, wird nichts geschrieben und nichts gemeldet.
const hold = (p, res, upd, marker, reason) => {
  summary.blocked++;
  if (!String(p['Notiz'] || '').includes(marker)) { upd['Notiz'] = withNote(p, marker + ': ' + TEXT[reason] + ' · ' + today); newNotes++; res.neu = true; }
  results.push(res);
  push(upd);
};

// 1) Angenommen: prüfen, dann in fester Reihenfolge umsetzen.
const accepted = open.filter((p) => p['Status'] === 'angenommen').sort((a, b) => {
  const ka = [String(a['Verfällt am'] || ''), clean(a['Vorschlag']), a.id];
  const kb = [String(b['Verfällt am'] || ''), clean(b['Vorschlag']), b.id];
  for (let i = 0; i < 3; i++) { if (ka[i] < kb[i]) return -1; if (ka[i] > kb[i]) return 1; }
  return 0;
});
const check = (p) => {
  const art = clean(p['Art']);
  if (!['aufnehmen', 'streichen'].includes(art)) return { reason: 'art_unbekannt' };
  const term = clean(p['Begriff']);
  if (!term) return { reason: 'begriff_leer' };
  if (term.includes(',')) return { reason: 'begriff_mit_komma' };
  if (term.length > MAX_LEN) return { reason: 'begriff_zu_lang' };
  const links = arr(p['Lead-Regel']);
  if (!links.length) return { reason: 'regel_fehlt' };
  if (links.length > 1) return { reason: 'regel_nicht_eindeutig' };
  const rule = rules[links[0]];
  if (!rule) return { reason: 'regel_unbekannt' };
  if (!rule.lines.length) return { reason: 'regel_ohne_eigene_liste', rule: rule };
  return { art: art, term: term, rule: rule };
};
const checked = accepted.map((p) => ({ p: p, c: check(p) }));
const arts = {};
for (const x of checked) {
  if (x.c.reason) continue;
  const k = x.c.rule.id + '|' + key(x.c.term);
  (arts[k] = arts[k] || new Set()).add(x.c.art);
}
let changes = appliedBefore;
// Nachholen zuerst zählen: Vermerk gesetzt und die Regel ist schon so, wie der Vorschlag sie will.
const monthOf = (v) => { const d = DateTime.fromISO(String(v || '')); return d.isValid ? d.setZone(ZONE).toFormat('yyyy-MM') : ''; };
for (const x of checked) {
  const c = x.c;
  if (c.reason || !x.p['Umgesetzt am'] || arts[c.rule.id + '|' + key(c.term)].size > 1) continue;
  if ((c.art === 'aufnehmen') !== has(c.rule, c.term)) continue;
  x.resumed = true;
  if (monthOf(x.p['Umgesetzt am']) === month) changes++;
}
for (const x of checked) {
  const p = x.p;
  let c = x.c;
  const res = base(p);
  const upd = { id: p.id };
  if (!p['Entschieden am']) upd['Entschieden am'] = nowIso;
  if (c.rule) res.regel = c.rule.name;
  if (!c.reason && arts[c.rule.id + '|' + key(c.term)].size > 1) c = { reason: 'widerspruch', rule: c.rule };
  if (x.resumed) {
    summary.resumed++;
    upd['Status'] = 'umgesetzt';
    upd['Notiz'] = withNote(p, '[Automatik] Abschluss nachgeholt: Regel war schon geändert, Vermerk vom ' + String(p['Umgesetzt am']).slice(0, 10) + ' · ' + today);
    results.push(Object.assign(res, { outcome: 'nachgeholt', reason: '' }));
    push(upd);
    continue;
  }
  if (!c.reason) {
    const present = has(c.rule, c.term);
    const rest = c.rule.lines.filter((l) => key(l) !== key(c.term));
    if ((c.art === 'aufnehmen') === present) {
      // Schon so, wie es sein soll: erledigt, ohne die Regel anzufassen und ohne die Monatsgrenze zu belasten.
      summary.noop++;
      upd['Status'] = 'umgesetzt';
      upd['Notiz'] = withNote(p, '[Automatik] ohne Änderung erledigt: Begriff stand ' + (present ? 'schon' : 'nicht') + ' in der Regel · ' + today);
      results.push(Object.assign(res, { outcome: 'ohne_aenderung', reason: '' }));
      push(upd);
      continue;
    }
    if (c.art === 'aufnehmen' && distinct(c.rule) >= maxPerRule) c = { reason: 'regel_voll', rule: c.rule };
    else if (c.art === 'streichen' && !rest.length) c = { reason: 'letzter_begriff', rule: c.rule };
    else if (changes >= maxMonth) {
      hold(p, Object.assign(res, { outcome: 'wartet', reason: 'monatsgrenze' }), upd, '[Automatik] wartet (monatsgrenze ' + month + ')', 'monatsgrenze');
      continue;
    } else {
      c.rule.lines = c.art === 'aufnehmen' ? c.rule.lines.concat([c.term]) : rest;
      c.rule.changed = true;
      changes++;
      summary.applied++;
      upd['Status'] = 'umgesetzt';
      upd['Umgesetzt am'] = nowIso;
      premarks.push({ id: p.id, 'Umgesetzt am': nowIso });
      results.push(Object.assign(res, { outcome: 'umgesetzt', reason: '' }));
      push(upd);
      continue;
    }
  }
  hold(p, Object.assign(res, { outcome: 'nicht_umgesetzt', reason: c.reason }), upd, '[Automatik] nicht umgesetzt (' + c.reason + ')', c.reason);
}

// 2) Offen: nach dem Tag in „Verfällt am“ verfallen lassen. Angenommen wird hier nie etwas.
for (const p of open.filter((q) => q['Status'] === 'vorgeschlagen')) {
  const due = String(p['Verfällt am'] || '');
  if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(due)) {
    hold(p, Object.assign(base(p), { outcome: 'offen', reason: 'frist_fehlt' }), { id: p.id }, '[Automatik] verfällt nicht (frist_fehlt)', 'frist_fehlt');
    continue;
  }
  if (due >= today) continue;
  summary.expired++;
  results.push(Object.assign(base(p), { outcome: 'verfallen', reason: '' }));
  propUpdates.push({ id: p.id, 'Status': 'verfallen' });
}

// 3) Abgelehnt: nur den Zeitpunkt vermerken, an dem der Lauf die Entscheidung gelesen hat.
for (const p of open.filter((q) => q['Status'] === 'abgelehnt' && !q['Entschieden am'])) {
  summary.stamped++;
  propUpdates.push({ id: p.id, 'Entschieden am': nowIso });
}

const ruleUpdates = Object.values(rules).filter((r) => r.changed).map((r) => ({ id: r.id, 'Suchbegriffe': r.lines.join('\\n') }));
// Stand beim Planen: „Verify rules unchanged“ vergleicht ihn direkt vor dem Schreiben mit Airtable.
const ruleBefore = {};
Object.values(rules).filter((r) => r.changed).forEach((r) => { ruleBefore[r.id] = r.before; });

// Protokoll: nur wenn etwas geschehen ist. „Nicht umgesetzt“ ist Stufe error, damit der Alert es meldet.
const q = (s) => '„' + s + '“';
const list = (outcomes, fmt) => results.filter((r) => outcomes.includes(r.outcome)).slice(0, 20).map(fmt).join('; ');
let log = null;
if (summary.applied || summary.noop || summary.resumed || summary.expired || newNotes) {
  const parts = [];
  if (summary.applied) parts.push('Umgesetzt: ' + summary.applied + ' (' + list(['umgesetzt'], (r) => r.art + ' ' + q(r.begriff) + ' in ' + q(r.regel)) + ')');
  if (summary.resumed) parts.push('Abschluss nachgeholt: ' + summary.resumed + ' (' + list(['nachgeholt'], (r) => q(r.begriff)) + ')');
  if (summary.noop) parts.push('Ohne Änderung erledigt: ' + summary.noop + ' (' + list(['ohne_aenderung'], (r) => q(r.begriff)) + ')');
  if (summary.blocked) parts.push('Nicht umgesetzt oder wartend: ' + summary.blocked + ' (' + list(['nicht_umgesetzt', 'wartet', 'offen'], (r) => q(r.begriff) + ': ' + TEXT[r.reason]) + ')');
  if (summary.expired) parts.push('Verfallen: ' + summary.expired);
  parts.push('Änderungen in ' + month + ': ' + changes + ' von ' + maxMonth);
  const local = now.setZone(ZONE);
  log = {
    'Kurztext': active ? 'Vorschlag umsetzen · ' + local.toFormat('yyyy-MM-dd HH:mm') : 'Vorschlag umsetzen · Probelauf · ' + today,
    'Zeit': nowIso,
    'Stufe': active && newNotes ? 'error' : 'info',
    'Quelle': 'n8n',
    'Workflow': 'StepSales – Vorschlag umsetzen',
    'Meldung': (active ? '' : 'Probelauf (suchbegriffe_automatik_aktiv nicht true), nichts geändert. Es wäre: ') + parts.join('. ') + '.',
    'Testdaten': false,
  };
}

return [{ json: {
  active: active,
  max_month: maxMonth,
  max_per_rule: maxPerRule,
  applied_this_month: appliedBefore,
  summary: summary,
  results: results,
  rule_updates: active ? ruleUpdates : [],
  rule_before: ruleBefore,
  premarks: active ? premarks : [],
  proposal_updates: active ? propUpdates : [],
  planned: { rule_updates: ruleUpdates, premarks: premarks, proposal_updates: propUpdates },
  log: log,
} }];`
    }
  },
  output: [{ json: { active: false, max_month: 8, max_per_rule: 50, applied_this_month: 0, summary: { applied: 0, noop: 0, resumed: 0, blocked: 0, expired: 0, stamped: 0 }, results: [], rule_updates: [], premarks: [], proposal_updates: [], log: null } }]
});

const splitRules = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split rule updates',
    alwaysOutputData: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `return ($('Plan changes').first().json.rule_updates || []).map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTREGEL00001', Suchbegriffe: 'TEST Maurer\nTEST Zimmerer\nTEST Beruf' } }]
});

const hasRules = ifElse({
  version: 2.2,
  config: { name: 'Rule to change?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const splitMarks = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split pre-marks',
    notes: 'Läuft nur, wenn eine Regel geändert werden soll, und erst nach der Prüfung. Gibt je Vorschlag, der die Regel ändert, den Vermerk weiter.',
    parameters: { mode: 'runOnceForAllItems', jsCode: `const plan = $('Plan changes').first().json;
const marks = plan.premarks || [];
// Jede Regeländerung gehört zu mindestens einem Vorschlag. Fehlt der Vermerk, wird nichts geschrieben.
if (!marks.length) throw new Error('Regeländerung ohne Vermerk am Vorschlag. Nichts geschrieben.');
return marks.map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTVORSCHLAG1', 'Umgesetzt am': '2026-12-10T13:20:00.000Z' } }]
});

const markProposals = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Mark proposals before write',
    notes: 'Setzt „Umgesetzt am“ am Vorschlag: nach der Prüfung, direkt bevor die Regel geschrieben wird. Der Status bleibt angenommen. Bricht der Lauf danach ab, holt der nächste Lauf den Abschluss nach und zählt die Änderung richtig.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_VORSCHLAEGE, columns: ID_MATCH, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTVORSCHLAG1' } }]
});

const rulesAfterMark = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Rule updates after mark',
    notes: 'Nach dem Vermerk kommen Vorschläge aus Airtable zurück. Dieser Node gibt wieder die geprüften Änderungen der Regeln weiter, damit „Update rule terms“ nur Regeln schreibt.',
    parameters: { mode: 'runOnceForAllItems', jsCode: `return ($('Plan changes').first().json.rule_updates || []).map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTREGEL00001', Suchbegriffe: 'TEST Maurer\nTEST Zimmerer\nTEST Beruf' } }]
});

const reReadRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Re-read rules',
    executeOnce: true,
    alwaysOutputData: true,
    notes: 'Liest die Regeln direkt vor dem Schreiben noch einmal. Läuft nur, wenn eine Regel geändert werden soll.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, options: { fields: ['Regel', 'Suchbegriffe'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTREGEL00001', Regel: 'TEST Regel', Suchbegriffe: 'TEST Maurer\nTEST Zimmerer' } }]
});

const verifyRules = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Verify rules unchanged',
    notes: 'Stehen in einer Regel nicht mehr die Begriffe, mit denen geplant wurde (anderer Lauf, Änderung von Hand), bricht der Lauf hier ab, bevor etwas geschrieben ist: kein Vermerk, keine Regel, kein Status. Airtable kennt kein bedingtes Schreiben; die Prüfung verkleinert das Zeitfenster, sie schließt es nicht.',
    parameters: { mode: 'runOnceForAllItems', jsCode: `const plan = $('Plan changes').first().json;
const norm = (v) => String(v || '').split('\\n').map((l) => l.trim()).filter(Boolean).join('\\n');
const current = {};
for (const i of $('Re-read rules').all()) { const r = Object.assign({ id: i.json.id }, i.json.fields || i.json); if (r.id) current[r.id] = norm(r['Suchbegriffe']); }
const before = plan.rule_before || {};
const updates = plan.rule_updates || [];
const changed = updates.filter((u) => typeof before[u.id] !== 'string' || current[u.id] !== before[u.id]);
// Noch ist nichts geschrieben: Der Lauf endet als Fehler, alle Vorschläge bleiben, wie sie sind.
if (changed.length) throw new Error('Suchbegriffe von ' + changed.length + ' Regel(n) wurden während des Laufs geändert (' + changed.map((u) => u.id).join(', ') + '). Nichts geschrieben; der nächste Lauf plant neu.');
return updates.map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTREGEL00001', Suchbegriffe: 'TEST Maurer\nTEST Zimmerer\nTEST Beruf' } }]
});

const updateRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Update rule terms',
    notes: 'Schreibt an der Regel nur das Feld Suchbegriffe. Ein Fehler hier stoppt den Lauf, bevor ein Vorschlag als umgesetzt markiert wird.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, columns: ID_MATCH, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTREGEL00001' } }]
});

const splitProposals = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Split proposal updates',
    alwaysOutputData: true,
    parameters: { mode: 'runOnceForAllItems', jsCode: `return ($('Plan changes').first().json.proposal_updates || []).map((u) => ({ json: u }));` }
  },
  output: [{ json: { id: 'recTESTVORSCHLAG1', Status: 'umgesetzt', 'Umgesetzt am': '2026-12-10T13:20:00.000Z' } }]
});

const hasProposals = ifElse({
  version: 2.2,
  config: { name: 'Proposal to update?', parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } } }
});

const updateProposals = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Update proposals',
    notes: 'Status, Zeitpunkte und Notiz am Vorschlag. Ohne typecast: Ein unbekannter Status legt keinen neuen Auswahlwert an, sondern schlägt fehl.',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_VORSCHLAEGE, columns: ID_MATCH, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTVORSCHLAG1' } }]
});

const buildLog = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build log entry',
    notes: 'Gibt die Protokollzeile aus „Plan changes“ weiter. Gibt es nichts zu melden, kommt kein Item und der Lauf endet hier.',
    parameters: { mode: 'runOnceForAllItems', jsCode: `const log = $('Plan changes').first().json.log; return log ? [{ json: log }] : [];` }
  },
  output: [{ json: { Kurztext: 'Vorschlag umsetzen · 2026-12-10 14:20', Zeit: '2026-12-10T13:20:00.000Z', Stufe: 'info', Quelle: 'n8n', Workflow: 'StepSales – Vorschlag umsetzen', Meldung: 'Umgesetzt: 1.', Testdaten: false } }]
});

const logRun = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Log run',
    notes: 'Eine Zeile je Lauf mit Änderung; im Probelauf eine Zeile je Tag. Stufe error (nicht umgesetzt) meldet der Alert-Workflow.',
    parameters: {
      resource: 'record', operation: 'upsert', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG,
      columns: { mappingMode: 'defineBelow', value: {
        'Kurztext': expr('{{ $json.Kurztext }}'),
        'Zeit': expr('{{ $json.Zeit }}'),
        'Stufe': expr('{{ $json.Stufe }}'),
        'Quelle': 'n8n',
        'Workflow': 'StepSales – Vorschlag umsetzen',
        'Meldung': expr('{{ $json.Meldung }}')
      }, matchingColumns: ['Kurztext'], schema: [{ id: 'Kurztext', displayName: 'Kurztext', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] },
      options: { typecast: true }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recLOG00000000001' } }]
});

const note = sticky('## Vorschlag umsetzen (#205, ADR-0031)\nStündlich Mo–Fr und von Hand: angenommene Vorschläge → Begriff in `Lead-Regeln.Suchbegriffe` der einen verknüpften Regel aufnehmen oder streichen, dann Status `umgesetzt`. Offene Vorschläge nach `Verfällt am` → `verfallen`. Nichts wird von selbst angenommen; an der Regel ändert sich nur `Suchbegriffe`.\nNie geändert: Regel ohne eigene Begriffe (leer = Liste aus dem Repo), der letzte Begriff einer Regel.\nConfig: suchbegriffe_automatik_aktiv (nur „true“ ändert Daten), suchbegriffe_max_aenderungen_monat (Standard 8), suchbegriffe_max_je_regel (Standard 50).', [findOpen, loadConfig, findApplied, findRules, plan], { color: 4 });

export default workflow('stepsales-vorschlag-umsetzen', 'StepSales – Vorschlag umsetzen')
  .add(hourly)
  .to(findOpen)
  .to(loadConfig)
  .to(findApplied)
  .to(findRules)
  .to(plan)
  .to(splitRules)
  .to(hasRules.onTrue(reReadRules).onFalse(splitProposals))
  .add(manual)
  .to(findOpen)
  .add(reReadRules)
  .to(verifyRules)
  .to(splitMarks)
  .to(markProposals)
  .to(rulesAfterMark)
  .to(updateRules)
  .to(splitProposals)
  .add(splitProposals)
  .to(hasProposals.onTrue(updateProposals).onFalse(buildLog))
  .add(updateProposals)
  .to(buildLog)
  .add(buildLog)
  .to(logRun)
  .add(note);
