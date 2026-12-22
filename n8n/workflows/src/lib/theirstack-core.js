// StepSales TheirStack core (#254, ADR-0030). Pure functions, no I/O.
// Needs lib/lead-core.js pasted before it (cleanText, arr, SOURCES, SIZE_MAX, PHONE_IN_TEXT,
// TRAINING_AD_HEADS, TRAINING_STAFF_AFTER, GENDER_ENDING).
// Unit-tested from agent/tests/test_theirstack_core.py. Plain JS, same reason as lead-core.

const THEIRSTACK_CORE_VERSION = '2026-12-22.2';

// Hard limits. A rule in Airtable can neither raise nor remove them; changing one is a PR
// (owner decision 2026-12-10, 13:00: rules in Airtable, limits in the repo).
// 268 = the credits the owner released for the base stock (ADR-0030, decision 9).
// theirStackBudget never plans more reads than this; the workflow passes a budget that is already
// reduced by what the counts of the run cost.
const THEIRSTACK_MAX_CREDITS_PER_RUN = 268;
// Free plan: at most 25 results per page and pages 0 to 4 per search (API reference
// "Search Jobs", read 2026-12-10). A paid plan allows more; raise only after reading it again.
const THEIRSTACK_PAGE_SIZE = 25;
const THEIRSTACK_MAX_PAGES = 5;
// LinkedIn ads stay out (ADR-0015). Sent with every request, whatever the rule says.
const THEIRSTACK_BLOCKED_DOMAINS = ['linkedin.com'];
// Where an ad may have been found. Keys must equal SOURCES; an unknown Fundort is off.
const THEIRSTACK_FUNDORT_DOMAINS = {
  indeed: ['indeed.com'],
  stepstone: ['stepstone.de'],
  stellenanzeigen: ['stellenanzeigen.de'],
};
const THEIRSTACK_REGIONS_DE = ['', 'bundesweit', 'deutschland', 'de'];
// #498: industries that never become leads (ADR-0014 exclusions, decision Denis 2026-12-17, 17:05:
// Accounting fully out). Sent as industry_id_not_or_null, so companies without a known industry
// stay in. Ids are LinkedIn Industry Codes V2 from the TheirStack catalog (GET /v0/catalog/industries,
// read 2026-12-17). The API does not add sub-industries (guide "How to find companies by industry",
// read 2026-12-17), so every child id is listed. The name rules in lead-core stay as second net.
const THEIRSTACK_EXCLUDED_INDUSTRIES = {
  // Kanzleien, Notare: Legal Services and its children
  rechtsnah: [10, 9, 120],
  // Steuerberater, Wirtschaftsprüfer and Buchhaltungsbüros (decision Denis 2026-12-17, 17:05)
  steuer_buchhaltung: [47],
  // Banken: Credit Intermediation, Banking, Savings Institutions, Investment Banking. Not: Loan
  // Brokers (1696), International Trade and Development (141), rest of Capital Markets.
  banken: [1673, 41, 1678, 45],
  // Versicherer: Insurance and Insurance Carriers. Not: agencies and brokers (1737), claims and
  // actuarial services (1738); lead-core also only blocks insurance companies.
  versicherer: [42, 1725],
  // Öffentlicher Dienst: Government Administration and the children that are clearly public.
  // Left in, because private companies of target groups may carry them: Health and Human Services
  // with Education Administration, Public Health, Public Assistance (2353, 69, 2358, 2360: Pflege,
  // Soziales, Kita), Public Safety (78: private Rettungsdienste), Fire Protection (3070: Brandschutz),
  // Space Research (3089), Environmental Quality Programs (388, 2368, 2366: Entsorgung). The name
  // rule `oeffentlich` in lead-core stays for them.
  oeffentlich: [75, 79, 76, 72, 73, 77, 3065, 3068, 2391, 74, 71, 2369, 2374, 3081, 2375, 3085, 3086],
  // Personaldienstleister: Staffing and Recruiting and its children
  personaldienstleister: [104, 1923, 1925],
};

function theirStackExcludedIndustryIds() {
  const out = [];
  Object.keys(THEIRSTACK_EXCLUDED_INDUSTRIES).forEach((k) => {
    THEIRSTACK_EXCLUDED_INDUSTRIES[k].forEach((id) => { if (!out.includes(id)) out.push(id); });
  });
  return out;
}

function wholeNumber(v) {
  return typeof v === 'number' && Number.isInteger(v) ? v : null;
}

// ---------- Ausbildung, Praktikum und ähnliche schon in der Suche ausschließen (#325) ----------

// Words that may follow the training word in a title ("Ausbildung zum …", "Praktikum im …").
// Not part of the word list: they only say where the search may be sure. Any other next word
// leaves the ad in the search, and lead-core sorts it out after reading (trainingAdKind).
const THEIRSTACK_TITLE_NEXT_WORDS = ['zum', 'zur', 'als', 'im', 'in', 'fuer', 'bei', 'ab', 'und'];

// Regex patterns for the search filter job_title_pattern_not (API reference "Search Jobs", read
// 2026-12-14: "Regex patterns to match job titles. Case-insensitive."; a job whose title matches
// one of them is not returned, so it is not charged).
// Single source is TRAINING_AD_HEADS in lead-core (#320, #323): every head is translated, none is
// written a second time. lead-core tests a lower-cased title with folded umlauts, cut into parts;
// TheirStack tests the raw title. So the translation
// - writes each folded umlaut both ways (ae or ä),
// - looks only at the START of the title (lead-core also accepts a later part),
// - uses no lookahead or lookbehind (the regex dialect of TheirStack is not documented; a head
//   that needs one is not sent and comes back under "skipped"),
// - replaces "no letter follows, and no word for staff" by a list of safe continuations: end of
//   title, a separator, a digit or one of THEIRSTACK_TITLE_NEXT_WORDS.
// The search therefore excludes less than lead-core, with one known exception where it excludes
// more: a title that starts with the word and names it as a requirement later in the same part
// ("Ausbildung zum Kaufmann erforderlich") is excluded here and kept by lead-core (left as it is,
// decision in the chat on 2026-12-14; pinned by a test).
// Returns { patterns, kinds: kinds with at least one pattern, skipped: [{ index, kind }] }.
function theirStackTitleExclusions() {
  const letters = 'a-zäöüÄÖÜß';
  const wordEnd = '(?![a-z])';
  const dashes = String.fromCharCode(8211) + String.fromCharCode(8212);
  const raw = (s) => s
    .replace(/(?<!\\)ae/g, '(?:ae|ä|Ä)').replace(/(?<!\\)oe/g, '(?:oe|ö|Ö)').replace(/(?<!\\)ue/g, '(?:ue|ü|Ü)')
    .replace(/(?<!\\)ss/g, '(?:ss|ß)').replace(/a-z/g, letters);
  // "Werkstudent/in", "Praktikant*in": the ending lead-core cuts off before it splits the title.
  const gender = '(?:' + GENDER_ENDING.source.split(wordEnd).join('') + ')?';
  const brackets = '(?:\\s*\\([^)]*\\))*';
  const next = THEIRSTACK_TITLE_NEXT_WORDS.map(raw).join('|');
  const tail = gender + brackets + '(?:\\s*$|\\s*[|,;' + dashes + '0-9]|\\s*[/:]\\s|\\s+-\\s|[-\\s]+(?:' + next + ')(?:[^' + letters + ']|$))';
  const out = { patterns: [], kinds: [], skipped: [] };
  TRAINING_AD_HEADS.forEach(([kind, re], index) => {
    // Plain string tests on purpose: no regex with a backslash, which reads differently once this
    // file is embedded in a workflow (template literal).
    const source = re.source.startsWith('^') ? re.source.slice(1) : re.source;
    let head = source.split(TRAINING_STAFF_AFTER).join('');
    const ends = head.endsWith(wordEnd);
    if (ends) head = head.slice(0, -wordEnd.length);
    const lookaround = ['(?=', '(?!', '(?<'].some((mark) => head.includes(mark));
    if (!ends || lookaround) { out.skipped.push({ index, kind }); return; }
    out.patterns.push('^\\s*(?:\\([^)]*\\)\\s*)*' + raw(head) + tail);
    if (!out.kinds.includes(kind)) out.kinds.push(kind);
  });
  return out;
}

// rules, campaigns: flat Airtable rows with id (Lead-Regeln, Kampagnen).
// opts: { terms: [search terms from the repo], search: config/theirstack.json "suche" }
// Returns { pots: [one per rule and Fundort], errors: [{ rule_id, rule, error }] }.
// Fail-closed: a rule that cannot be read exactly gives no pot.
function theirStackPots(rules, campaigns, opts) {
  const o = opts || {};
  const search = o.search || {};
  const out = { pots: [], errors: [] };
  const byId = {};
  (campaigns || []).forEach((c) => { if (c && c.id) byId[c.id] = c; });
  const seen = new Set();
  const titleNot = search.ohne_ausbildung_praktikum === true ? theirStackTitleExclusions().patterns : [];
  const tidy = (list) => [...new Set((list || []).map((t) => cleanText(String(t == null ? '' : t).replace(/,/g, ' '))).filter(Boolean))];
  for (const r of rules || []) {
    if (!r || r['Aktiv'] !== true || r['Scraping aktiv'] !== true) continue;
    if (cleanText(r['Lieferant']).toLowerCase() !== 'theirstack') continue;
    const name = cleanText(r['Regel']);
    const fail = (error) => out.errors.push({ rule_id: r.id || '', rule: name, error });
    // The record id keeps the rules apart in theirStackBudget; without it two rules would be one.
    if (!r.id) { fail('regel_ohne_id'); continue; }
    const links = arr(r['Kampagne']);
    if (!links.length) { fail('kampagne_fehlt'); continue; }
    if (links.length > 1) { fail('kampagne_nicht_eindeutig'); continue; }
    const camp = byId[links[0]];
    const campKey = camp ? cleanText(camp['Kampagnen-ID']) : '';
    if (!campKey) { fail('kampagne_unbekannt'); continue; }
    const to = wholeNumber(r['Anzeige Alter bis Tage']);
    if (to === null || to < 0) { fail('alter_bis_fehlt'); continue; }
    const fromRaw = r['Anzeige Alter von Tage'];
    const from = fromRaw == null || fromRaw === '' ? 0 : wholeNumber(fromRaw);
    if (from === null || from < 0 || from > to) { fail('alter_von_nach_bis'); continue; }
    const limit = wholeNumber(r['Limit Anzeigen je Lauf']);
    if (limit === null || limit <= 0) { fail('limit_fehlt'); continue; }
    if (!THEIRSTACK_REGIONS_DE.includes(cleanText(r['Region']).toLowerCase())) { fail('region_nicht_unterstuetzt'); continue; }
    const own = tidy(String(r['Suchbegriffe'] || '').split('\n'));
    const terms = own.length ? own : tidy(o.terms);
    if (!terms.length) { fail('suchbegriffe_fehlen'); continue; }
    const wanted = arr(r['Quellen']).map((x) => cleanText(x).toLowerCase()).filter(Boolean);
    if (!wanted.length) { fail('fundorte_fehlen'); continue; }
    const fundorte = [];
    wanted.forEach((f) => {
      if (SOURCES.includes(f) && THEIRSTACK_FUNDORT_DOMAINS[f]) { if (!fundorte.includes(f)) fundorte.push(f); }
      else fail('fundort_nicht_erlaubt:' + f);
    });
    const sizeMax = wholeNumber(r['Firmengröße bis']);
    const base = { job_country_code_or: [cleanText(search.land) || 'DE'], posted_at_max_age_days: to };
    if (from > 0) base.posted_at_min_age_days = from;
    if (search.nur_offene === true) base.is_closed = false;
    base.job_title_or = terms;
    if (search.nur_direkte_arbeitgeber === true) base.company_type = 'direct_employer';
    // #498: excluded industries are not read at all, so they cost no credit.
    if (search.ohne_ausgeschlossene_branchen === true) base.industry_id_not_or_null = theirStackExcludedIndustryIds();
    // No lower bound: TheirStack often reports too few employees (owner decision 2026-12-10).
    base.max_employee_count_or_null = sizeMax !== null && sizeMax > 0 ? sizeMax : SIZE_MAX;
    // #641: TheirStack runs RE2 and rejects lookaheads (422). Without them the search matches the same
    // ads or more; phonesInText still picks the number with the full pattern.
    if (search.telefon_im_text === true) base.job_description_pattern_or = [PHONE_IN_TEXT.source.replace(/\(\?!(?:[^()]|\([^()]*\))*\)/g, '')];
    // #325: such ads are not read at all, so they cost no credit.
    if (search.ohne_ausbildung_praktikum === true && titleNot.length) base.job_title_pattern_not = titleNot.slice();
    const window = from > 0 ? from + ' bis ' + to + ' Tage' : 'letzte ' + to + ' Tage';
    fundorte.forEach((f) => {
      const key = campKey + '|' + from + '-' + to + '|' + f;
      // One rule per campaign, age window and Fundort. Two searches over the same window and
      // Fundort can deliver the same ad, and every delivery is charged; several search terms
      // belong into one rule. The second rule is reported, never read.
      if (seen.has(key)) { fail('topf_doppelt:' + key); return; }
      seen.add(key);
      out.pots.push({
        key, label: campKey + ' · ' + window + ' · ' + f,
        rule_id: r.id || '', rule: name, campaign_id: camp.id, campaign_key: campKey,
        fundort: f, age_from: from, age_to: to, rule_limit: limit,
        filters: Object.assign({}, base, {
          url_domain_or: THEIRSTACK_FUNDORT_DOMAINS[f].slice(),
          url_domain_not: THEIRSTACK_BLOCKED_DOMAINS.slice(),
        }),
      });
    });
  }
  return out;
}

// total split evenly over items; what does not divide goes one by one to the largest weight
// (ties: first in order).
function splitEven(total, items, weight) {
  const out = items.map(() => 0);
  if (!items.length || total <= 0) return out;
  const each = Math.floor(total / items.length);
  const rest = total - each * items.length;
  const order = items.map((_, i) => i).sort((a, b) => weight(items[b]) - weight(items[a]) || a - b);
  for (let i = 0; i < items.length; i++) out[i] = each;
  for (let k = 0; k < rest; k++) out[order[k]] += 1;
  return out;
}

// pots: from theirStackPots. counts: { pot key: ads available } from the count endpoint.
// opts: { budget: credits this run may read, receivers: [Kampagnen-ID] }.
// Owner decision 2026-12-10, 00:16 to 00:55: each rule splits its limit evenly over its Fundorte;
// credits a pot cannot use go only to the rules of the receiver campaigns, in equal parts, never
// to another campaign. What no receiver can take stays unused.
// Returns { budget, total_read, unused, pots: [{ key, planned, available, read, moved }], errors }.
function theirStackBudget(pots, counts, opts) {
  const o = opts || {};
  const asked = wholeNumber(o.budget);
  const budget = Math.min(THEIRSTACK_MAX_CREDITS_PER_RUN, asked !== null && asked > 0 ? asked : 0);
  const perSearch = THEIRSTACK_PAGE_SIZE * THEIRSTACK_MAX_PAGES;
  const receivers = arr(o.receivers).map(cleanText).filter(Boolean);
  const errors = [];
  const rows = (pots || []).map((p) => {
    const c = counts ? counts[p.key] : undefined;
    const available = wholeNumber(c) !== null && c >= 0 ? c : null;
    if (available === null) errors.push({ key: p.key, error: 'zaehlung_fehlt' });
    return {
      key: p.key, label: p.label, rule_id: p.rule_id, campaign_id: p.campaign_id, campaign_key: p.campaign_key,
      fundort: p.fundort, available, room: Math.min(available || 0, perSearch), planned: 0, read: 0, moved: 0,
    };
  });
  const ruleIds = [];
  const limitOf = {};
  // Hard cap of a rule from its cost caps (theirStackCaps): moving free credits never goes above it.
  const hardOf = {};
  (pots || []).forEach((p) => {
    if (p.rule_id in limitOf) return;
    ruleIds.push(p.rule_id);
    limitOf[p.rule_id] = p.rule_limit;
    hardOf[p.rule_id] = wholeNumber(p.rule_hard_cap) !== null && p.rule_hard_cap >= 0 ? p.rule_hard_cap : null;
  });
  const potsOf = (id) => rows.filter((r) => r.rule_id === id);
  const supply = (id) => potsOf(id).reduce((s, r) => s + (r.available || 0), 0);
  // 1. Limits of the rules; a smaller budget keeps their shares.
  const sum = ruleIds.reduce((s, id) => s + limitOf[id], 0);
  const scaled = {};
  if (sum <= budget) ruleIds.forEach((id) => { scaled[id] = limitOf[id]; });
  else {
    let used = 0;
    const parts = ruleIds.map((id, i) => {
      const exact = limitOf[id] * budget / sum;
      scaled[id] = Math.floor(exact);
      used += scaled[id];
      return { id, i, frac: exact - scaled[id] };
    });
    parts.sort((a, b) => b.frac - a.frac || a.i - b.i);
    for (let k = 0; k < budget - used; k++) scaled[parts[k].id] += 1;
  }
  // 2. Each rule evenly over its Fundorte.
  ruleIds.forEach((id) => {
    const mine = potsOf(id);
    const parts = splitEven(scaled[id], mine, (r) => r.available || 0);
    mine.forEach((r, i) => { r.planned = parts[i]; r.read = Math.min(parts[i], r.room); });
  });
  // 3. What a pot cannot use goes to the receiver rules, in equal parts.
  let pool = rows.reduce((s, r) => s + (r.planned - r.read), 0);
  const headroom = (r) => r.room - r.read;
  const ruleRoom = (id) => {
    const room = potsOf(id).reduce((s, r) => s + headroom(r), 0);
    if (hardOf[id] === null) return room;
    return Math.max(0, Math.min(room, hardOf[id] - potsOf(id).reduce((s, r) => s + r.read, 0)));
  };
  const recvRules = ruleIds.filter((id) => potsOf(id).some((r) => receivers.includes(r.campaign_key)));
  while (pool > 0) {
    const open = recvRules.filter((id) => ruleRoom(id) > 0);
    if (!open.length) break;
    const shares = splitEven(pool, open, supply);
    open.forEach((id, i) => {
      let give = Math.min(shares[i], ruleRoom(id));
      pool -= give;
      while (give > 0) {
        const potsOpen = potsOf(id).filter((r) => headroom(r) > 0);
        if (!potsOpen.length) break;
        const parts = splitEven(give, potsOpen, (r) => r.available || 0);
        potsOpen.forEach((r, j) => { const g = Math.min(parts[j], headroom(r)); r.read += g; give -= g; });
      }
    });
  }
  let total = 0;
  rows.forEach((r) => { r.moved = r.read - r.planned; total += r.read; delete r.room; });
  return { budget, total_read: total, unused: budget - total, pots: rows, errors };
}

// Quell-IDs as stored in Airtable ('ts-<id>') -> TheirStack job ids. An id above 2^53 cannot be
// held exactly as a number; sending it rounded would exclude a different ad, so it is left out.
function theirStackJobIds(quellIds) {
  const out = [];
  arr(quellIds).forEach((q) => {
    const m = cleanText(q).match(/^ts-(\d+)$/);
    if (!m) return;
    const n = Number(m[1]);
    if (Number.isSafeInteger(n) && !out.includes(n)) out.push(n);
  });
  return out;
}

// Request bodies for one pot that reads exactly n ads, without gap or overlap.
// Offset-based (API reference "Pagination"). On the free plan the offset must stay below
// 5 x limit, so the part that does not fill a page is read first (offset 0), full pages after it.
// Returns { requests: [body], unsafe_ids: stored ids that could not be excluded, error? }.
function theirStackRequests(pot, n, knownQuellIds) {
  const want = wholeNumber(n) || 0;
  const ids = theirStackJobIds(knownQuellIds);
  const unsafe = new Set();
  arr(knownQuellIds).forEach((q) => {
    const m = cleanText(q).match(/^ts-0*(\d+)$/);
    if (m && !Number.isSafeInteger(Number(m[1]))) unsafe.add(m[1]);
  });
  const out = { requests: [], unsafe_ids: unsafe.size };
  if (want > THEIRSTACK_PAGE_SIZE * THEIRSTACK_MAX_PAGES) return Object.assign(out, { error: 'mehr_als_eine_suche_liefert' });
  if (want <= 0) return out;
  // Every body is its own copy: changing one request never changes another or the pot.
  const body = (offset, limit) => {
    const b = Object.assign(JSON.parse(JSON.stringify(pot.filters)), { offset, limit });
    if (ids.length) b.job_id_not = ids.slice();
    return b;
  };
  const first = want % THEIRSTACK_PAGE_SIZE;
  if (first) out.requests.push(body(0, first));
  for (let offset = first; offset < want; offset += THEIRSTACK_PAGE_SIZE) out.requests.push(body(offset, THEIRSTACK_PAGE_SIZE));
  return out;
}

// ---------- Start, Zeitplan und Kostendeckel (#217) ----------

// Config keys read by the workflow (airtable/schema.md, "Config-Schlüssel"). Values are open:
// without a value an automatic start does nothing (fail-closed).
const THEIRSTACK_CONFIG_KEYS = [
  'scraping_enabled', 'scraping_schreiben', 'theirstack_usd_je_credit',
  'scraping_zeitplan_stunde', 'scraping_zeitplan_wochentag',
  'theirstack_original_url',
];
const THEIRSTACK_TRIGGERS = ['manuell', 'webhook', 'zeitplan'];
const THEIRSTACK_CAMPAIGN_STOPPED = ['Pausiert', 'Beendet'];
const THEIRSTACK_MAX_RULE_IDS = 20;

// Config rows [{ Schlüssel, Wert }] -> { key: value } for the keys above. A key that is missing,
// empty or present twice is null: an unclear value never counts as "on".
function theirStackConfig(rows) {
  const seen = {};
  arr(rows).forEach((r) => {
    const k = cleanText(r && r['Schlüssel']);
    if (!THEIRSTACK_CONFIG_KEYS.includes(k)) return;
    const v = cleanText(r['Wert']);
    seen[k] = k in seen ? null : (v === '' ? null : v);
  });
  const out = {};
  THEIRSTACK_CONFIG_KEYS.forEach((k) => { out[k] = k in seen ? seen[k] : null; });
  return out;
}

function theirStackDecimal(v) {
  const s = cleanText(v).replace(',', '.');
  if (!/^\d+(\.\d+)?$/.test(s)) return null;
  const n = Number(s);
  return n > 0 ? n : null;
}

function theirStackIntIn(v, lo, hi) {
  const s = cleanText(v);
  if (!/^\d{1,2}$/.test(s)) return null;
  const n = Number(s);
  return n >= lo && n <= hi ? n : null;
}

// Body of the start webhook: {} (all rules) or { regel_ids: ['rec…'] } with 1 to 20 ids.
// Anything else is refused; an empty list is refused too, so it never means "all rules".
// Returns { ok, regel_ids, error }.
function theirStackStartRequest(body) {
  const b = body == null ? {} : body;
  if (typeof b !== 'object' || Array.isArray(b)) return { ok: false, regel_ids: [], error: 'body_kein_objekt' };
  const extra = Object.keys(b).filter((k) => k !== 'regel_ids');
  if (extra.length) return { ok: false, regel_ids: [], error: 'unbekanntes_feld:' + extra.sort().join(',') };
  if (!('regel_ids' in b)) return { ok: true, regel_ids: [] };
  const ids = b.regel_ids;
  if (!Array.isArray(ids) || !ids.length || ids.length > THEIRSTACK_MAX_RULE_IDS) return { ok: false, regel_ids: [], error: 'regel_ids_ungueltig' };
  if (!ids.every((x) => typeof x === 'string' && /^rec[A-Za-z0-9]{14}$/.test(x))) return { ok: false, regel_ids: [], error: 'regel_ids_ungueltig' };
  return { ok: true, regel_ids: [...new Set(ids)] };
}

// Decides whether a run starts. trigger: 'manuell' | 'webhook' | 'zeitplan'.
// clock: { hour 0–23, weekday 1–7 (1 = Monday), both Europe/Berlin }.
// Manual: always starts; the switch NUR_ZAEHLEN in the workflow decides about writing.
// Webhook and Zeitplan: only with scraping_enabled = true; they write only with
// scraping_schreiben = true, otherwise they only count. Zeitplan: only in the hour
// scraping_zeitplan_stunde. Returns { go, reason, log, nur_zaehlen, usd_per_credit, weekday }.
function theirStackStart(cfg, trigger, clock, manualCountOnly) {
  const c = cfg || {};
  const t = THEIRSTACK_TRIGGERS.includes(trigger) ? trigger : null;
  const usd = theirStackDecimal(c.theirstack_usd_je_credit);
  const weekday = theirStackIntIn(c.scraping_zeitplan_wochentag, 1, 7);
  const out = { go: false, reason: '', log: false, trigger: t, nur_zaehlen: true, usd_per_credit: usd, weekday };
  if (!t) return Object.assign(out, { reason: 'trigger_unbekannt', log: true });
  if (t === 'manuell') return Object.assign(out, { go: true, nur_zaehlen: manualCountOnly !== false });
  const on = (v) => cleanText(v).toLowerCase() === 'true';
  // A webhook call that is refused is written to the Fehler-Log; an hourly schedule tick is not.
  if (!on(c.scraping_enabled)) return Object.assign(out, { reason: 'scraping_enabled_aus', log: t === 'webhook' });
  if (t === 'zeitplan') {
    const hour = theirStackIntIn(c.scraping_zeitplan_stunde, 0, 23);
    if (hour === null) return Object.assign(out, { reason: 'zeitplan_stunde_fehlt' });
    if (!clock || clock.hour !== hour) return Object.assign(out, { reason: 'nicht_faellig' });
  }
  return Object.assign(out, { go: true, nur_zaehlen: !on(c.scraping_schreiben) });
}

// Lauf-ID of a TheirStack run: '<fundort>:ts-YYYYMMDD-HHmmss-<Kampagnen-ID>-<von>-<bis>-<rule id>'
// since #217, without '-<rule id>' before. -> { key: '<Kampagnen-ID>|<von>-<bis>|<fundort>' (the
// pot), rule_id: 'rec…' or null }. The rule id keeps the monthly spend with the rule when its
// window or Fundorte change; older runs fall back to the pot key. Other ids -> null.
function theirStackRunRule(laufId) {
  const m = cleanText(laufId).match(/^([a-z0-9]+):ts-\d{8}-\d{6}-(.+?)-(\d+)-(\d+)(?:-(rec[A-Za-z0-9]{14}))?$/);
  return m ? { key: m[2] + '|' + m[3] + '-' + m[4] + '|' + m[1], rule_id: m[5] || null } : null;
}

function theirStackUsd(v) {
  return typeof v === 'number' && isFinite(v) && v > 0 ? v : null;
}

// Filters and limits the pots of theirStackPots before anything is counted.
// pots: from theirStackPots; rules, campaigns: flat Airtable rows; monthRuns: Quell-Läufe of the
// current calendar month (Europe/Berlin) with Provider = theirstack; start: from theirStackStart,
// plus regel_ids from the webhook and clock.weekday.
// - Campaign Pausiert or Beendet: no pot.
// - Webhook with regel_ids: only those rules. Zeitplan: rules with Zeitplan taeglich, and
//   woechentlich on the weekday scraping_zeitplan_wochentag. Manual: all rules.
// - Cost caps (Kostendeckel USD je Lauf / je Monat), converted with theirstack_usd_je_credit.
//   A cap that cannot be converted stops the rule. An automatic start needs a monthly cap.
//   Each pot reserves one credit for its count. The rule limit becomes the smallest of
//   Limit Anzeigen je Lauf, the run cap and what is left of the month.
// Returns { pots, errors: [{ rule_id, rule, error }], skipped: [{ rule_id, rule, reason }] }.
// errors stop a rule that should have run; skipped rules were simply not due.
function theirStackCaps(pots, rules, campaigns, monthRuns, start) {
  const s = start || {};
  const auto = s.trigger === 'webhook' || s.trigger === 'zeitplan';
  const out = { pots: [], errors: [], skipped: [] };
  const ruleById = {};
  arr(rules).forEach((r) => { if (r && r.id) ruleById[r.id] = r; });
  const campById = {};
  arr(campaigns).forEach((c) => { if (c && c.id) campById[c.id] = c; });
  const wanted = arr(s.regel_ids);
  const spentByRule = {};
  const spentByKey = {};
  arr(monthRuns).forEach((r) => {
    const run = theirStackRunRule(r && r['Lauf-ID']);
    const n = r ? r['Credits verbraucht'] : null;
    if (!run || typeof n !== 'number' || n <= 0) return;
    if (run.rule_id) spentByRule[run.rule_id] = (spentByRule[run.rule_id] || 0) + n;
    else spentByKey[run.key] = (spentByKey[run.key] || 0) + n;
  });
  const byRule = {};
  const order = [];
  arr(pots).forEach((p) => { if (!(p.rule_id in byRule)) { byRule[p.rule_id] = []; order.push(p.rule_id); } byRule[p.rule_id].push(p); });
  if (s.trigger === 'webhook') {
    wanted.filter((id) => !(id in byRule)).forEach((id) => out.errors.push({ rule_id: id, rule: id, error: 'regel_nicht_planbar' }));
  }
  order.forEach((id) => {
    const mine = byRule[id];
    const r = ruleById[id] || {};
    const name = mine[0].rule;
    const fail = (error) => out.errors.push({ rule_id: id, rule: name, error });
    const skip = (reason) => out.skipped.push({ rule_id: id, rule: name, reason });
    const status = cleanText((campById[mine[0].campaign_id] || {})['Status']);
    if (THEIRSTACK_CAMPAIGN_STOPPED.includes(status)) return skip('kampagne_' + status.toLowerCase());
    if (s.trigger === 'webhook' && wanted.length && !wanted.includes(id)) return skip('nicht_angefragt');
    if (s.trigger === 'zeitplan') {
      const plan = cleanText(r['Zeitplan']).toLowerCase();
      if (plan === 'woechentlich') {
        if (s.weekday == null) return fail('zeitplan_wochentag_fehlt');
        if (!s.clock || s.clock.weekday !== s.weekday) return skip('nicht_faellig');
      } else if (plan !== 'taeglich') return skip('nicht_im_zeitplan');
    }
    const runCap = theirStackUsd(r['Kostendeckel USD je Lauf']);
    const monthCap = theirStackUsd(r['Kostendeckel USD je Monat']);
    if (auto && monthCap === null) return fail('monatsdeckel_fehlt');
    const usd = s.usd_per_credit;
    if ((runCap !== null || monthCap !== null) && !(typeof usd === 'number' && usd > 0)) return fail('usd_je_credit_fehlt');
    const reserve = mine.length;
    const credits = (cap) => Math.floor(cap / usd + 1e-9);
    // hard: what the caps allow in this run for the whole rule (all its Fundorte together).
    let hard = null;
    let left = null;
    if (runCap !== null) hard = credits(runCap) - reserve;
    if (monthCap !== null) {
      // Runs of this rule by its id (since #217), older runs by the keys of its current pots.
      const used = (spentByRule[id] || 0) + mine.reduce((s, p) => s + (spentByKey[p.key] || 0), 0);
      left = credits(monthCap) - used;
      if (left - reserve <= 0) return fail('monatsdeckel_erreicht');
      hard = hard === null ? left - reserve : Math.min(hard, left - reserve);
    }
    if (hard !== null && hard <= 0) return fail('laufdeckel_zu_klein');
    const limit = hard === null ? mine[0].rule_limit : Math.min(mine[0].rule_limit, hard);
    mine.forEach((p) => out.pots.push(Object.assign({}, p, {
      rule_limit: limit,
      rule_hard_cap: hard,
      cap_run_usd: runCap,
      cap_month_usd: monthCap,
      month_left_credits: left,
    })));
  });
  return out;
}

// ---------- Sperre gegen parallele Läufe (#217) ----------

// Every start writes one line into Fehler-Log (Kurztext = THEIRSTACK_LOCK_PREFIX + run + execution),
// waits, then reads the lines of the last THEIRSTACK_LOCK_MINUTES. Only the run whose line was
// written first goes on. 30 minutes: assumption of Claude, longer than the longest run so far
// (8 minutes on 2026-12-10) and shorter than the hourly schedule. A run that takes longer than
// that is no longer protected.
const THEIRSTACK_LOCK_PREFIX = 'Lead-Quellen (TheirStack) · Start · ';
const THEIRSTACK_LOCK_MINUTES = 30;

// rows: flat Fehler-Log rows (id, Kurztext, Zeit, optional createdTime from Airtable).
// mine: the Kurztext this run wrote. nowIso: now. Returns { go, reason, winner }.
// Fail closed: without its own line a run does not go on.
function theirStackLockWinner(rows, mine, nowIso) {
  const now = Date.parse(nowIso);
  const since = now - THEIRSTACK_LOCK_MINUTES * 60000;
  const ms = (v) => { const t = Date.parse(v || ''); return isNaN(t) ? null : t; };
  // Window by Zeit, the same field the Airtable filter uses ("Sperren lesen"), so both agree on
  // which lines count. Order by Airtable's createdTime when present (one clock for all runs).
  const at = (r) => { const c = ms(r.createdTime); return c !== null ? c : ms(r['Zeit']); };
  const locks = arr(rows).filter((r) => r && r.id && String(r['Kurztext'] || '').indexOf(THEIRSTACK_LOCK_PREFIX) === 0)
    .filter((r) => { const z = ms(r['Zeit']); return z !== null && z >= since && at(r) !== null; });
  if (!locks.some((r) => r['Kurztext'] === mine)) return { go: false, reason: 'sperre_nicht_gelesen', winner: null };
  // Earliest line wins; the record id breaks a tie, so every run picks the same winner.
  locks.sort((a, b) => at(a) - at(b) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const winner = locks[0]['Kurztext'];
  return winner === mine ? { go: true, reason: '', winner } : { go: false, reason: 'anderer_lauf_aktiv', winner };
}
