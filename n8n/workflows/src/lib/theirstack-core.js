// StepSales TheirStack core (#254, ADR-0030). Pure functions, no I/O.
// Needs lib/lead-core.js pasted before it (cleanText, arr, SOURCES, SIZE_MAX, PHONE_IN_TEXT).
// Unit-tested from agent/tests/test_theirstack_core.py. Plain JS, same reason as lead-core.

const THEIRSTACK_CORE_VERSION = '2026-12-10.3';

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

function wholeNumber(v) {
  return typeof v === 'number' && Number.isInteger(v) ? v : null;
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
    // No lower bound: TheirStack often reports too few employees (owner decision 2026-12-10).
    base.max_employee_count_or_null = sizeMax !== null && sizeMax > 0 ? sizeMax : SIZE_MAX;
    if (search.telefon_im_text === true) base.job_description_pattern_or = [PHONE_IN_TEXT.source];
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
  (pots || []).forEach((p) => { if (!(p.rule_id in limitOf)) { ruleIds.push(p.rule_id); limitOf[p.rule_id] = p.rule_limit; } });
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
  const ruleRoom = (id) => potsOf(id).reduce((s, r) => s + headroom(r), 0);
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
