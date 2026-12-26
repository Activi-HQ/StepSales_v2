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

const PRE = `// StepSales lead core (T4, ADR-0015, docs/lead-intelligence/LEAD_DATA_CONTRACT.md).
// Pure functions, no I/O, no dependencies (DateTime optional). Pasted at the top of n8n Code
// nodes (adapters / dedupe) and unit-tested from agent/tests/test_lead_core.py.
// Plain JS on purpose: n8n Code nodes run JavaScript, and the test runner executes it as is.

const LEAD_CORE_VERSION = '2026-12-22.12';
const SOURCES = ['stellenanzeigen', 'stepstone', 'indeed'];

const UMLAUT = { 'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss' };
// Legal forms and filler words removed from the company key (order matters: long forms first).
const LEGAL_FORM_PATTERNS = [
  /gmbh\\s*&\\s*co\\.?\\s*kgaa/g, /gmbh\\s*&\\s*co\\.?\\s*kg/g, /ug\\s*\\(haftungsbeschr(?:ae|ä)nkt\\)\\s*&\\s*co\\.?\\s*kg/g,
  /ug\\s*\\(haftungsbeschr(?:ae|ä)nkt\\)/g, /\\be\\.\\s?k\\.(?=\\s|$)/g, /\\be\\.\\s?v\\.(?=\\s|$)/g, /\\bpartg\\s?mbb\\b/g,
];
const LEGAL_WORDS = /\\b(gmbh|mbh|ag|kg|kgaa|ohg|ug|gbr|se|ek|ev|partg|co|und|gruppe|group|holding|deutschland|germany)\\b/g;
const LEGAL_FORM_DETECT = [
  ['GmbH & Co. KG', /gmbh\\s*&\\s*co\\.?\\s*kg/i], ['KGaA', /\\bkgaa\\b/i], ['UG', /\\bug\\b/i], ['GmbH', /\\bgmbh\\b/i],
  ['AG', /\\bag\\b/i], ['SE', /\\bse\\b/i], ['OHG', /\\bohg\\b/i], ['KG', /\\bkg\\b/i], ['e.K.', /\\be\\.\\s?k\\./i], ['e.V.', /\\be\\.\\s?v\\./i], ['GbR', /\\bgbr\\b/i],
];
// D6: only German-language postings. Cheap stop-word heuristic on title + text.
const DE_WORDS = ['und', 'der', 'die', 'das', 'mit', 'für', 'wir', 'sie', 'ihre', 'ihr', 'eine', 'einen', 'zur', 'bei', 'im', 'von', 'auf', 'stellenangebot', 'mitarbeiter', 'kaufmann', 'kauffrau', 'sachbearbeiter', 'buchhalter'];
const EN_WORDS = ['and', 'the', 'with', 'for', 'we', 'you', 'your', 'our', 'are', 'of', 'to', 'in', 'job', 'team', 'experience', 'skills', 'manager'];

// Control, zero-width and line/paragraph-separator characters become a space. Uses char codes
// instead of unicode escapes on purpose: escapes got turned into raw characters via the n8n API.
function cleanText(v) {
  let s = '';
  for (const ch of String(v == null ? '' : v)) {
    const c = ch.charCodeAt(0);
    s += (c < 32 || c === 127 || (c >= 0x200b && c <= 0x200f) || c === 0x2028 || c === 0x2029) ? ' ' : ch;
  }
  return s.replace(/\\s+/g, ' ').trim();
}

function foldUmlauts(s) {
  return String(s).toLowerCase().replace(/[äöüß]/g, (c) => UMLAUT[c]);
}

function companyKey(name) {
  let s = foldUmlauts(cleanText(name)).replace(/\\(.*?\\)/g, ' ');
  for (const re of LEGAL_FORM_PATTERNS) s = s.replace(re, ' ');
  s = s.replace(/&/g, ' ').replace(/[^a-z0-9]+/g, ' ').replace(LEGAL_WORDS, ' ').replace(/[^a-z0-9]+/g, '');
  return s.length >= 3 ? s : '';
}

function legalForm(name) {
  const n = cleanText(name);
  for (const [form, re] of LEGAL_FORM_DETECT) if (re.test(n)) return form;
  return '';
}

function normPhone(p) {
  let d = String(p == null ? '' : p).replace(/\\(0\\)/g, '').replace(/[^\\d+]/g, '');
  if (d.startsWith('0049')) d = '+49' + d.slice(4);
  // #533: "+49 030 …": trunk 0 after the country code is dropped.
  if (d.startsWith('+490')) d = '+49' + d.slice(4);
  else if (d.startsWith('00')) d = '+' + d.slice(2);
  else if (d.startsWith('0')) d = '+49' + d.slice(1);
  return /^\\+[1-9]\\d{6,14}$/.test(d) ? d : '';
}

// #515: numbers the dialer may call. Only German numbers (+49) and never special services:
// premium rate, shared cost, toll-free hotlines, directory enquiries, emergency and test ranges.
// The same list is in dispatcher.ts (Select calls) and agent/src/stepsales_agent/call_context.py;
// agent/tests/test_phone_rules.py keeps the three in step.
const BLOCKED_PHONE_PREFIXES = ['+490', '+49110', '+49112', '+49115', '+49116', '+49118', '+4912', '+49137', '+49138', '+49180', '+49181', '+4919', '+49310', '+49311', '+49700', '+49800', '+49900'];

function dialablePhone(p) {
  const e = normPhone(p);
  if (!e.startsWith('+49')) return '';
  return BLOCKED_PHONE_PREFIXES.some((x) => e.startsWith(x)) ? '' : e;
}

// ---- #518 (finding M12): domains that many companies share are never a company domain ----
// A company that only has a page on such a site would otherwise be merged with every other company
// there. Job boards and aggregators by name (any country ending); applicant systems, social media,
// link and site builders by their exact domain (subdomains included: firma.jobs.personio.de).
// Mailbox providers: FREEMAIL_DOMAINS below.
const SHARED_DOMAIN_NAMES = /(^|\\.)(stepstone|indeed|stellenanzeigen|meinestadt|kimeta|arbeitsagentur|linkedin|xing|monster|jobware|kununu|glassdoor|yourfirm|jobvector|joblift|jooble|adzuna|careerjet|kleinanzeigen|hokify|azubiyo)\\.[a-z]{2,}(\\.[a-z]{2})?$/;
const SHARED_DOMAINS = [
  // Bewerbersysteme
  'join.com', 'personio.de', 'personio.com', 'softgarden.io', 'softgarden.de', 'recruitee.com', 'greenhouse.io',
  'lever.co', 'workable.com', 'smartrecruiters.com', 'bamboohr.com', 'teamtailor.com', 'onlyfy.jobs', 'onlyfy.io',
  'prescreenapp.io', 'rexx-systems.com', 'concludis.de', 'dvinci-hr.com', 'coveto.de', 'umantis.com',
  'successfactors.com', 'successfactors.eu', 'myworkdayjobs.com', 'icims.com', 'taleo.net', 'jobvite.com',
  'ashbyhq.com', 'breezy.hr', 'heyrecruit.de', 'talention.com', 'jobbase.io', 'hr4you.org', 'b-ite.com',
  // Social Media, Kurzlinks
  'facebook.com', 'fb.com', 'fb.me', 'instagram.com', 'twitter.com', 'x.com', 'youtube.com', 'youtu.be',
  'tiktok.com', 'whatsapp.com', 'wa.me', 't.me', 'pinterest.com', 'pinterest.de', 'threads.net', 'linktr.ee',
  'bit.ly', 'google.com', 'google.de', 'g.page',
  // Baukästen mit Unterseiten je Kunde
  'business.site', 'wixsite.com', 'jimdofree.com', 'jimdosite.com', 'wordpress.com', 'blogspot.com',
  'weebly.com', 'webflow.io', 'github.io', 'notion.site', 'carrd.co', 'godaddysites.com',
];

function isSharedDomain(host) {
  const h = String(host || '').toLowerCase();
  if (!h) return false;
  if (SHARED_DOMAIN_NAMES.test(h)) return true;
  return SHARED_DOMAINS.concat(FREEMAIL_DOMAINS).some((d) => h === d || h.endsWith('.' + d));
}

function normDomain(url) {
  const s = cleanText(url).toLowerCase();
  if (!s) return '';
  const m = s.match(/^(?:[a-z]+:\\/\\/)?(?:www\\.)?([a-z0-9.-]+\\.[a-z]{2,})(?:[:/?#]|$)/);
  if (!m) return '';
  const host = m[1];
  // Job boards, applicant systems, social media and mailbox providers are not company domains (#518).
  return isSharedDomain(host) ? '' : host;
}

function normPostalCode(v) {
  const m = cleanText(v).match(/\\b(\\d{5})\\b/);
  return m ? m[1] : '';
}

// ---- #149: ad text, address text, domain from the ad's e-mail address ----

// Airtable long text holds 100,000 characters; keep headroom.
const POSTING_TEXT_MAX = 95000;
const ADDRESS_TEXT_MAX = 250;
// Mailbox providers: an address there says nothing about the company's own domain.
const FREEMAIL_DOMAINS = ['gmail.com', 'googlemail.com', 'gmx.de', 'gmx.net', 'gmx.at', 'gmx.ch', 'web.de', 't-online.de', 'outlook.com', 'outlook.de', 'hotmail.com', 'hotmail.de', 'live.com', 'live.de', 'msn.com', 'yahoo.com', 'yahoo.de', 'icloud.com', 'me.com', 'aol.com', 'freenet.de', 'arcor.de', 'online.de', 'mail.de', 'email.de', 'posteo.de', 'mailbox.org', 'proton.me', 'protonmail.com', 'bluewin.ch'];

// Like cleanText, but keeps line breaks (for the stored ad text). Runs of empty lines collapse to one.
function cleanMultiline(v) {
  const out = [];
  for (const line of String(v == null ? '' : v).replace(/\\r\\n?/g, '\\n').split('\\n').map(cleanText)) {
    if (line || (out.length && out[out.length - 1])) out.push(line);
  }
  while (out.length && !out[out.length - 1]) out.pop();
  return out.join('\\n');
}

// Domain of the ad's e-mail address, as a fallback for a missing company website (owner decision
// 2026-12-06). Empty for mailbox providers and job boards. Never a company match key: one
// recruiter address can stand for several companies.
function emailDomain(email) {
  const m = cleanText(email).toLowerCase().match(/^[^@\\s]+@([a-z0-9.-]+\\.[a-z]{2,})$/);
  if (!m) return '';
  const host = normDomain(m[1]);
  return host && !FREEMAIL_DOMAINS.includes(host) ? host : '';
}

// Splits a source address text. A street is only returned when a 5-digit postal code follows it
// in the same text, so street, postal code and city always come from one string.
function parseAddress(text) {
  const out = { street: '', postal_code: '', city: '' };
  const t = cleanText(text).replace(/[,\\s]+(deutschland|germany)\\s*$/i, '');
  if (!t) return out;
  const m = t.match(/^(.*?)[,\\s]*\\b(\\d{5})\\s+([^,]+)/);
  if (m) {
    let street = m[1].replace(/[,\\s]+$/, '').trim();
    // Some items repeat the street without a separator ("Xstr. 1Xstr. 1").
    const half = street.length / 2;
    if (street && street.length % 2 === 0 && street.slice(0, half) === street.slice(half)) street = street.slice(0, half);
    out.street = street;
    out.postal_code = m[2];
    out.city = m[3].trim();
    return out;
  }
  if (!/\\d/.test(t)) out.city = t.split(',')[0].trim();
  return out;
}

function toIsoDate(v) {
  const t = cleanText(v);
  if (!t) return '';
  const de = t.match(/^(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4})/);
  if (de) return de[3] + '-' + de[2].padStart(2, '0') + '-' + de[1].padStart(2, '0');
  const iso = t.match(/^(\\d{4})-(\\d{2})-(\\d{2})/);
  return iso ? iso[1] + '-' + iso[2] + '-' + iso[3] : '';
}

function detectLanguage(text) {
  const de = DE_WORDS.map(foldUmlauts);
  let deHits = 0;
  let enHits = 0;
  for (const w of foldUmlauts(cleanText(text)).split(/[^a-z]+/).filter(Boolean)) {
    if (de.includes(w)) deHits += 1;
    if (EN_WORDS.includes(w)) enHits += 1;
  }
  // #299 (Entscheidung Adel, A): ein Umlaut zählt nur einfach; ein deutscher Ortsname macht eine englische Anzeige nicht deutsch.
  if (/\\(m\\/w\\/d\\)|\\(w\\/m\\/d\\)|\\(m\\/w\\/x\\)/i.test(String(text))) deHits += 2;
  // Ein Umlaut verstärkt nur ein vorhandenes deutsches Signal (Wörter, (m/w/d)); allein entscheidet er nichts,
  // weil ein deutscher Ortsname auch in englischen Anzeigen steht (#299, Graphify #318).
  if (deHits > 0 && /[äöüß]/i.test(String(text))) deHits += 1;
  if (deHits === 0 && enHits === 0) return '';
  return deHits >= enHits ? 'de' : 'en';
}

// Maps one adapter item to a RawPosting (contract §1). Returns { posting, errors }.
function normalizePosting(item, ctx) {
  const o = item || {};
  const pick = (keys) => { for (const k of keys) { const v = o[k]; if (v !== undefined && v !== null && cleanText(v) !== '') return cleanText(v); } return ''; };
  const errors = [];
  const source = cleanText(ctx && ctx.source);
  if (!SOURCES.includes(source)) errors.push('source_not_permitted');
  const url = pick(['source_url', 'url', 'jobUrl', 'link']);
  const id = pick(['id', 'jobId', 'job_id', 'jobkey']);
  const title = pick(['title', 'jobTitle', 'position']);
  const company = pick(['company', 'companyName', 'company_name', 'employer']);
  const text = pick(['description', 'descriptionText', 'text']);
  if (!url) errors.push('source_url_missing');
  if (!title) errors.push('title_missing');
  if (!company) errors.push('company_missing');
  const language = detectLanguage(title + ' ' + text);
  const postalCode = normPostalCode(pick(['postalCode', 'postal_code', 'zip', 'zipCode', 'location']));
  const addressText = pick(['location']).slice(0, ADDRESS_TEXT_MAX);
  const address = parseAddress(addressText);
  const email = pick(['contact_email', 'email', 'contactEmail']).toLowerCase();
  const websiteDomain = normDomain(pick(['company_url', 'companyUrl', 'companyWebsite', 'website']));
  const posting = {
    source,
    source_posting_id: id || url,
    source_url: url,
    fetched_at: cleanText(ctx && ctx.fetched_at),
    provider_run_id: cleanText(ctx && ctx.provider_run_id),
    language,
    title: title.slice(0, 250),
    company_name: company.slice(0, 200),
    company_key: companyKey(company),
    legal_form: legalForm(company),
    location_city: pick(['city', 'location', 'locality']),
    postal_code: postalCode,
    address_text: addressText,
    address_street: address.postal_code && address.postal_code === postalCode ? address.street : '',
    company_address_text: pick(['company_address', 'companyAddress']).slice(0, ADDRESS_TEXT_MAX),
    published_at: toIsoDate(pick(['published_at', 'postedAt', 'posted_at', 'datePosted', 'date'])),
    contact_name: pick(['contact_name', 'contactName']),
    contact_role: pick(['contact_role', 'contactPosition', 'contact_position']),
    contact_phone: dialablePhone(pick(['contact_phone', 'phone', 'contactPhone'])),
    contact_email: email,
    company_website_domain: websiteDomain,
    // Origin of the website domain: 'website' (from the ad or the job board) or 'theirstack'
    // (provider database, ADR-0030). Both are company match keys; the origin is kept for audits.
    company_website_domain_source: websiteDomain ? (pick(['company_url_source']) === 'theirstack' ? 'theirstack' : 'website') : '',
    company_email_domain: emailDomain(email),
    posting_text: cleanMultiline(o.description != null ? o.description : (o.descriptionText != null ? o.descriptionText : o.text)).slice(0, POSTING_TEXT_MAX),
    company_size_hint: pick(['company_size', 'companySize', 'employees']),
  };
  if (!posting.fetched_at) errors.push('fetched_at_missing');
  if (!posting.provider_run_id) errors.push('provider_run_id_missing');
  if (language !== 'de') errors.push('language_not_de');
  return { posting, errors };
}

// Company-level dedupe (ARCHITECTURE §4). Match order: domain → name key + postal code → phone.
// #518: the phone number alone does not make two companies one. It only joins a posting to a company
// with the same name key; with another name the posting gets its own company, flagged needs_review
// against the company that has the number (a contradiction goes to a human). A shared domain is
// never a key (normDomain). The status says only what this run found: a company that is already
// stored keeps its Abgleich in Airtable, the workflows do not write it again.
// Same name key with different/unknown postal code is NOT auto-merged: the new company is
// flagged needs_review and linked to the candidate.
function groupCompanies(postings, existing) {
  const companies = [];
  const byDomain = Object.create(null);
  const byKeyPlz = Object.create(null);
  const byPhone = Object.create(null);
  const byKey = Object.create(null);
  const index = (c) => {
    if (c.website_domain && c.website_domain_source !== 'email') byDomain[c.website_domain] = c;
    if (c.company_key && c.postal_code) byKeyPlz[c.company_key + '|' + c.postal_code] = c;
    for (const p of c.phones) byPhone[p] = c;
    // once per company: index() runs again for every posting it gets (Graphify on PR #570)
    if (c.company_key) { const list = (byKey[c.company_key] = byKey[c.company_key] || []); if (!list.includes(c)) list.push(c); }
  };
  for (const e of existing || []) {
    const c = { id: e.id || '', existing: true, company_key: e.company_key || companyKey(e.name), name: e.name || '', postal_code: normPostalCode(e.postal_code), website_domain: normDomain(e.website_domain), phones: (e.phones || []).map(normPhone).filter(Boolean), postings: [], sources: [], match: '', needs_review_with: '' };
    c.website_domain_source = c.website_domain ? (['email', 'theirstack'].includes(e.website_domain_source) ? e.website_domain_source : 'website') : '';
    c.street = cleanText(e.street);
    c.company_address_text = cleanText(e.company_address_text);
    index(c);
  }
  for (const p of postings || []) {
    const phone = p.contact_phone || '';
    const domainHit = p.company_website_domain ? byDomain[p.company_website_domain] : null;
    const keyHit = p.company_key && p.postal_code ? byKeyPlz[p.company_key + '|' + p.postal_code] : null;
    const phoneOwner = phone ? byPhone[phone] : null;
    const samePhoneSameName = !!phoneOwner && !!p.company_key && phoneOwner.company_key === p.company_key;
    const hit = domainHit || keyHit || (samePhoneSameName ? phoneOwner : null);
    const via = hit ? (domainHit ? 'domain' : keyHit ? 'name_plz' : 'phone') : '';
    // the number belongs to a company with another name: not merged, a human compares the two
    const phoneClash = !hit && phoneOwner && !samePhoneSameName ? phoneOwner : null;
    let c = hit;
    let viaNoPlz = '';
    if (!c && p.company_key && !p.postal_code) {
      // Same name and neither side has a postal code: no evidence they differ -> same company.
      // (A differing postal code still goes to needs_review below.)
      const same = (byKey[p.company_key] || []).filter((x) => !x.postal_code);
      if (same.length === 1) {
        c = same[0];
        viaNoPlz = 'name_no_plz';
        if (!c.match) { c.match = viaNoPlz; companies.push(c); }
      }
    }
    if (!c) {
      const candidates = (p.company_key && byKey[p.company_key]) || [];
      c = { id: '', existing: false, company_key: p.company_key, name: p.company_name, postal_code: p.postal_code, website_domain: p.company_website_domain, website_domain_source: p.company_website_domain ? (p.company_website_domain_source || 'website') : '', street: '', company_address_text: '', phones: [], postings: [], sources: [], match: 'new', needs_review_with: candidates.length ? (candidates[0].id || candidates[0].name) : (phoneClash ? (phoneClash.id || phoneClash.name) : '') };
      companies.push(c);
    } else if (!c.match) {
      c.match = via;
      companies.push(c);
    }
    if (!c.postal_code && p.postal_code) c.postal_code = p.postal_code;
    // A real website replaces an e-mail-derived domain; the e-mail domain only fills an empty field.
    if (p.company_website_domain && (!c.website_domain || c.website_domain_source === 'email')) { c.website_domain = p.company_website_domain; c.website_domain_source = p.company_website_domain_source || 'website'; }
    else if (!c.website_domain && p.company_email_domain) { c.website_domain = p.company_email_domain; c.website_domain_source = 'email'; }
    // Street only together with the postal code it was printed with.
    if (!c.street && p.address_street && c.postal_code && c.postal_code === p.postal_code) c.street = p.address_street;
    if (!c.company_address_text && p.company_address_text) c.company_address_text = p.company_address_text;
    if (phone && !c.phones.includes(phone)) c.phones.push(phone);
    const pkey = p.source + ':' + p.source_posting_id;
    if (!c.postings.includes(pkey)) c.postings.push(pkey);
    if (!c.sources.includes(p.source)) c.sources.push(p.source);
    index(c);
  }
  return companies.map((c) => ({
    id: c.id, existing: c.existing, match: c.match, company_key: c.company_key, name: c.name,
    postal_code: c.postal_code, website_domain: c.website_domain, website_domain_source: c.website_domain_source || '',
    street: c.street || '', company_address_text: c.company_address_text || '', phones: c.phones,
    postings: c.postings, sources: c.sources,
    status: c.needs_review_with ? 'needs_review' : 'ok', needs_review_with: c.needs_review_with,
  }));
}

// ---- T7: recruitment signals and score (contract §3, §5; owner D4 = proposed values) ----

const SIGNAL_RULES_VERSION = '2026-12-11.1';
const SIGNAL_DAYS = { active: 14, longRunning: 30, recurringGap: 30 };
const SCORE_WEIGHTS = { active_recruiting: 30, multiple_openings: 15, multi_platform: 15, long_running: 15, shortage_occupation: 15, contact_name: 10 };

function daysBetween(a, b) {
  const da = Date.parse(a);
  const db = Date.parse(b);
  if (Number.isNaN(da) || Number.isNaN(db)) return null;
  return Math.floor((db - da) / 86400000);
}

function titleKey(title) {
  return foldUmlauts(cleanText(title)).replace(/\\((?:m|w|d|x|f|gn|all)(?:\\s*\\/\\s*(?:m|w|d|x|f))*\\)/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim();
}

function matchesShortage(title, terms) {
  const t = ' ' + titleKey(title) + ' ';
  return (terms || []).some((term) => { const k = titleKey(term); return k && t.includes(k); });
}

// postings: [{source, title, published_at, first_seen_at, last_seen_at, online, source_url, fetched_at, contact_name}]
// opts: { now: ISO string (required), shortageTerms: [], activeDays: number (optional) }
// activeDays (#215): how many days after it was last seen a posting still counts as live. Comes from the
// Lead-Regel ("Anrufbar Tage nach Abruf"); missing or invalid = SIGNAL_DAYS.active.
// Returns [{id, kind: 'fact'|'inference', evidence: [{source_url, fetched_at}]}] – never invents data.
function extractSignals(postings, opts) {
  const now = opts && opts.now;
  if (!now) throw new Error('extractSignals: now fehlt');
  const ps = (postings || []).filter((p) => p && p.source_url);
  const ev = (list) => list.map((p) => ({ source_url: p.source_url, fetched_at: p.fetched_at || '' }));
  const seenAt = (p) => p.last_seen_at || p.fetched_at || '';
  const startAt = (p) => p.published_at || p.first_seen_at || '';
  const activeDays = opts && typeof opts.activeDays === 'number' && Number.isFinite(opts.activeDays) && opts.activeDays > 0 ? opts.activeDays : SIGNAL_DAYS.active;
  const live = ps.filter((p) => p.online !== false && daysBetween(seenAt(p), now) !== null && daysBetween(seenAt(p), now) <= activeDays);
  const out = [];
  const add = (id, kind, list) => { if (list.length) out.push({ id, kind, evidence: ev(list) }); };

  add('active_recruiting', 'fact', live);
  const byTitle = Object.create(null);
  for (const p of live) { const k = titleKey(p.title); if (k) (byTitle[k] = byTitle[k] || []).push(p); }
  if (Object.keys(byTitle).length >= 2) add('multiple_openings', 'fact', Object.values(byTitle).map((l) => l[0]));
  const bySource = Object.create(null);
  for (const p of ps) (bySource[p.source] = bySource[p.source] || []).push(p);
  if (Object.keys(bySource).length >= 2) add('multi_platform', 'fact', Object.values(bySource).map((l) => l[0]));

  const allByTitle = Object.create(null);
  for (const p of ps) { const k = titleKey(p.title); if (k) (allByTitle[k] = allByTitle[k] || []).push(p); }
  const recurring = [];
  for (const list of Object.values(allByTitle)) {
    const starts = list.map(startAt).filter(Boolean).sort();
    for (let i = 1; i < starts.length; i += 1) {
      const gap = daysBetween(starts[i - 1], starts[i]);
      if (gap !== null && gap >= SIGNAL_DAYS.recurringGap) { recurring.push(...list); break; }
    }
  }
  add('recurring', 'fact', recurring);

  const longRunning = live.filter((p) => { const d = daysBetween(startAt(p), now); return d !== null && d >= SIGNAL_DAYS.longRunning; });
  add('long_running', 'fact', longRunning);
  add('shortage_occupation', 'fact', ps.filter((p) => matchesShortage(p.title, opts.shortageTerms)));
  add('regional_board', 'fact', ps.filter((p) => p.source === 'meinestadt'));
  add('career_page_direct', 'fact', ps.filter((p) => p.source === 'careerpage'));
  // Inference only: phrase as a question in calls, never as a claim (SALES_STRATEGY_DESIGN §4).
  if (longRunning.length && Object.keys(bySource).length === 1) add('possible_reach_gap', 'inference', longRunning);
  return out;
}

// Score is prioritization only and never overrides eligibility (contract §4/§5).
function scoreLead(signals, postings) {
  const ids = new Set((signals || []).map((s) => s.id));
  let score = 0;
  const parts = [];
  for (const [id, w] of Object.entries(SCORE_WEIGHTS)) {
    const hit = id === 'contact_name' ? (postings || []).some((p) => cleanText(p.contact_name)) : ids.has(id);
    if (hit) { score += w; parts.push(id); }
  }
  return { score: Math.min(score, 100), parts, version: SIGNAL_RULES_VERSION };
}

// ---- T8: exclusions and eligibility gate (contract §4, ADR-0014) ----

const ELIGIBILITY_RULES_VERSION = '2026-12-22.1';
const LEGAL_BASIS = 'uwg7_b2b_presumed_consent_job_ad';
const MAX_DATA_AGE_DAYS = 30;
const MAX_POSTINGS_PER_COMPANY = 9;
const SIZE_MIN = 10;
const SIZE_MAX = 249;
// #215: upper bound for "Anrufbar Tage nach Abruf" of a Lead-Regel. A larger or invalid value is ignored
// (the rule then behaves as if the field were empty), so a typo cannot keep leads callable for years.
const MAX_CALLABLE_DAYS = 90;

// #216: per-campaign parameters from a Lead-Regel. Missing values = today's defaults above.
// Not adjustable per campaign (global, legal or owner rules): DNC, objections, EXCLUSION_PATTERNS
// (rechtsnah, öffentlich, …), the blocklist, permitted SOURCES, German language.
// A rule can only ADD exclusions ("Zusätzliche Ausschlüsse", one term per line, matched like the blocklist).
// #215 (owner decision 2026-12-11): "Anrufbar Tage nach Abruf" separates two questions that the age field
// answered together. With the field set (whole number 1..MAX_CALLABLE_DAYS):
//   - "Anzeige Alter von Tage" is the age of the ad on the day it was last seen, not on the day of the
//     evaluation (an ad does not count as old enough just because time passes);
//   - the lead stays callable for that many days after the ad was last seen (data_too_old and the
//     "active recruiting" window use this value instead of "Anzeige Alter bis Tage" and 14 days).
// "Anzeige Alter bis Tage" always counts on the day of the evaluation (owner decision 2026-12-22, replaces
// the rule of 2026-12-11): a lead drops out when its ad has become too old, also while it is still online.
function ruleParams(rule) {
  const r = rule || {};
  const num = (k, d) => (typeof r[k] === 'number' && Number.isFinite(r[k]) && r[k] >= 0 ? r[k] : d);
  const cd = r['Anrufbar Tage nach Abruf'];
  return {
    callableDays: typeof cd === 'number' && Number.isInteger(cd) && cd >= 1 && cd <= MAX_CALLABLE_DAYS ? cd : null,
    maxAgeDays: num('Anzeige Alter bis Tage', MAX_DATA_AGE_DAYS),
    minAgeDays: num('Anzeige Alter von Tage', null),
    sizeMin: num('Firmengröße von', SIZE_MIN),
    sizeMax: num('Firmengröße bis', SIZE_MAX),
    maxPostings: num('Max Anzeigen je Firma', MAX_POSTINGS_PER_COMPANY),
    extraExclusions: String(r['Zusätzliche Ausschlüsse'] || '').split('\\n').map(cleanText).filter(Boolean),
  };
}
// Text signals on the company name (ADR-0014 employer filter). Conservative on purpose:
// a match blocks; no match does not prove the company is fine.
// Tested against the lower-cased name with folded umlauts (detectExclusions), so a pattern is
// written once ("anwaelt", "universitaet"). Several lines may carry the same id.
// #517 (decision Denis 2026-12-18, E5 option A; finding M13):
// - "notar", "stadt" and "kreis" count as whole words only: "Notarzt", "Stadtbäckerei",
//   "Stadtapotheke", "Hotel Stadt Hamburg" and "Autohaus Kreis" are ordinary companies. "Stadt" and
//   "Kreis" name a public body at the start of the name ("Stadt Köln", "Kreis Soest"), after "der"
//   ("Magistrat der Stadt …") or in a fixed compound (Landeshauptstadt, Stadtverwaltung, Rhein-Kreis).
// - new under 'rechtsnah': every "…anwalt/…anwälte" (Patentanwälte, Fachanwälte, Anwaltsbüro),
//   Sozietät, Steuerkanzlei and the other "…kanzlei" compounds.
// - new under 'oeffentlich' (no new id: Firmen.Ausschlüsse is a fixed select list): Landratsamt,
//   Finanzamt, Jobcenter, Hochschule, chambers, statutory health insurers, church parishes.
const EXCLUSION_PATTERNS = [
  ['rechtsnah', /(rechtsanw|anw(?:a|ae)lt|(?<![a-z])kanzlei(?![a-z])|(?:steuer|anwalts|rechts|notar|patent|wirtschafts)kanzlei|(?<![a-z])notar(?:e|in|innen|iat|iate|iats)?(?![a-z])|steuerberat|wirtschaftspruef|sozietaet|\\bpartg(?:mbb)?\\b|\\bpartnerschaftsgesellschaft\\b)/],
  ['konzern_verbund', /(sparkasse|volksbank|raiffeisen|\\bbank\\b|\\bbank ag\\b|versicherungs?(?:gesellschaft|ag\\b)|\\bversicherung ag\\b|\\bkgaa\\b)/],
  ['oeffentlich', /(^|\\s)(landkreis|gemeinde|bezirksamt|landesamt|bundesamt|ministerium|universitaet|uniklinik|koerperschaft|anstalt des oeffentlichen)|(^|[\\s-])(samtgemeinde|zweckverband)/],
  // Stadt, Kreis: whole word in a position that names the public body, or a fixed compound.
  // "…-Kreis" (Rhein-Sieg-Kreis) only without a private legal form: "Bio-Kreis GmbH" is a company.
  ['oeffentlich', /^stadt\\s|^(?:kreisfreie|freie)\\sstadt\\s|(?:^|\\s)(?:magistrat|verwaltung|rat|buergermeister(?:in)?|oberbuergermeister(?:in)?|eigenbetriebe?|klinikum|kliniken|krankenhaus|kindertagesstaetten|kitas?|schulen|feuerwehr|bauhof|jobcenter)\\s(?:der\\s)?stadt\\s|(?<![a-z])(?:landeshaupt|hanse|kreis|universitaets|bundes)stadt(?![a-z])|(?:^|\\s)stadt(?:verwaltung|werke|reinigung|entwaesserung|kasse|bibliothek|archiv|betriebe?)(?![a-z])/],
  ['oeffentlich', /^kreis\\s|[a-z]-kreis(?![a-z])(?!.*(?<![a-z])(?:gmbh|mbh|ug|ag|kg|ohg|gbr|eg|e\\.\\s?k\\.|e\\.\\s?v\\.)(?![a-z]))|(?:^|\\s)kreis(?:verwaltung|ausschuss|klinik|kliniken|klinikum|krankenhaus|volkshochschule)(?![a-z])/],
  ['oeffentlich', /(?<![a-z])(?:landratsamt|finanzamt|jobcenter)(?![a-z])|hochschule(?![a-z])|(?<![a-z])agentur fuer arbeit/],
  // Kammern
  ['oeffentlich', /(?<![a-z])(?:ihk|hwk)(?![a-z])|handelskammer|handwerkskammer|(?:aerzte|apotheker|psychotherapeuten|rechtsanwalts|notar|steuerberater|wirtschaftspruefer|architekten|ingenieur|landwirtschafts|pflege|arbeitnehmer)kammer/],
  // Krankenkassen
  ['oeffentlich', /krankenkasse|ersatzkasse|(?<![a-z])(?:aok|bkk|ikk)(?![a-z])|(?<![a-z])dak-gesundheit/],
  // Kirchengemeinden
  ['oeffentlich', /kirchengemeinde|kirchgemeinde|pfarrgemeinde|(?<![a-z])pfarr(?:ei|amt)/],
  ['personaldienstleister', /(personaldienst|personalvermittlung|personalservice|zeitarbeit|arbeitnehmerueberlassung|personal ?leasing|\\bstaffing\\b|recruiting gmbh)/],
];

// Job titles that only legal/tax-advisory employers post (OPEN_ITEMS F1).
const LEGAL_TITLE_HINT = /(steuerfachangestellte|steuerfachwirt|steuerberater|rechtsanwaltsfachangestellte|notarfachangestellte|wirtschaftsprüfungsassistent)/i;

function blocklistHit(name, list) {
  const n = ' ' + foldUmlauts(cleanText(name)).replace(/[^a-z0-9]+/g, ' ') + ' ';
  return (list || []).some((term) => {
    const t = foldUmlauts(cleanText(term)).replace(/[^a-z0-9]+/g, ' ').trim();
    return t.length >= 3 && n.includes(' ' + t + ' ');
  });
}

// ---- #320: ads for trainees of any kind do not lead to a lead (owner decisions 2026-12-10) ----
// Groups: Ausbildung, Praktikum (20:17), Duales Studium, Werkstudent, Trainee, Abschlussarbeit (20:46).
// Not covered by decision: Lehrstelle, Lehrling, Umschulung, FSJ, BFD, Volontariat.
// Recognised by the job title only: the one field every source delivers and Airtable stores
// (Stellenanzeigen.Titel). The rule: the word must carry the title. The title is cut into parts at
// ":", "/", "|", ",", ";" and at a dash with spaces; a part counts when it STARTS with one of the
// words below (after "Duale", "Freie", a year) and does not read as a requirement ("erwünscht",
// "von Vorteil", "abgeschlossen", …). "mit Praktikum", "eine Ausbildung zum …" do not start with the
// word, so they do not count. Conservative on purpose: in doubt the ad stays a regular job.
const TRAINING_AD_LEAD_IN = '(?:(?:duale|betriebliche|freie[rn]?|20\\\\d\\\\d)\\\\s+)*';
// Any adjectives ("Praxisintegrierte vergütete …") may stand before "Ausbildung zum/zur/als". Words that
// end like an adjective but turn the part into a requirement or a staff title are left out.
const TRAINING_AD_ADJECTIVES = '(?:(?!(?:k?eine[rnms]?|ohne|oder|gerne|idealerweise|(?:leiter|ausbilder|trainer|betreuer|manager)(?:in)?)\\\\s)[a-z]+(?:e|er|es|en)\\\\s+)*';
const TRAINING_AD_TO = '(?:berufs)?ausbildung\\\\s+(?:zum|zur|als)(?![a-z])';
// A role that looks after trainees ("Azubi-Betreuer", "Trainee Manager"): only checked right after a
// word for a person. A field of work ("Werkstudent Recruiting", "Trainee Management") is not a role.
// An offer like "Ausbildung zum …" is never undone by words later in the title.
const TRAINING_STAFF_AFTER = '(?![-\\\\s]*(?:betreuer|coach|recruiter|koordinator|mentor|beauftragte|verantwortliche|ausbilder|leiter|manager)(?:[rn]|in|innen|en)?(?![a-z]))';
// "Studentische …", "Bachelor- oder …", "Bachelor- und Master- …" before the word for the thesis (#517)
const TRAINING_AD_THESIS_LEAD_IN = '(?:studentische\\\\s+)?(?:(?:bachelor|master|diplom)-?\\\\s+(?:oder|und)\\\\s+)*';
const TRAINING_AD_HEADS = [
  // "IHK-Berufsausbildung": a prefix with a hyphen belongs to the word
  ['ausbildung', TRAINING_AD_LEAD_IN + '(?:[a-z0-9]+-)?(?:berufs)?ausbildung(?![a-z])' + TRAINING_STAFF_AFTER],
  ['ausbildung', TRAINING_AD_ADJECTIVES + TRAINING_AD_TO],
  ['ausbildung', TRAINING_AD_LEAD_IN + 'ausbildungs(?:platz|plaetze|stellen?)(?![a-z])'],
  ['ausbildung', TRAINING_AD_LEAD_IN + '(?:azubis?|auszubildende[rn]?)(?![a-z])' + TRAINING_STAFF_AFTER],
  // also as the end of a compound: Pflichtpraktikum, Schülerpraktikum; not Praktikumsbetreuer, not "Praktikum Betreuer"
  // #517: also with a prefix and a hyphen ("IT-Praktikum")
  ['praktikum', TRAINING_AD_LEAD_IN + '(?:[a-z0-9]+-)?[a-z]*praktik(?:um|a)(?![a-z])' + TRAINING_STAFF_AFTER],
  ['praktikum', TRAINING_AD_LEAD_IN + '(?:praktikums(?:platz|plaetze|stellen?)|praktikanten(?:stellen?|job|platz))(?![a-z])' + TRAINING_STAFF_AFTER],
  ['praktikum', TRAINING_AD_LEAD_IN + '[a-z]*praktikant(?:en|in|innen)?(?![a-z])' + TRAINING_STAFF_AFTER],
  // "Duales Studium", "Duales Bachelorstudium", "Dualstudium", "Dualer Student", "Dual Studierende"
  ['duales_studium', TRAINING_AD_LEAD_IN + '(?:duales\\\\s+[a-z]*studium|dualstudium)(?![a-z])'],
  ['duales_studium', TRAINING_AD_LEAD_IN + 'duale?[rn]?\\\\s+(?:student(?:en|in|innen)?|studierende[rn]?)(?![a-z])' + TRAINING_STAFF_AFTER],
  ['werkstudent', TRAINING_AD_LEAD_IN + 'werkstudenten(?:stellen?|job|taetigkeit)(?![a-z])'],
  ['werkstudent', TRAINING_AD_LEAD_IN + '(?:werkstudent(?:en|in|innen)?|werkstudierende[rn]?|working\\\\s+students?)(?![a-z])' + TRAINING_STAFF_AFTER],
  // "Trainee", "Traineeprogramm", "Trainee-Programm", "Traineeship"; not "Trainer"
  ['trainee', TRAINING_AD_LEAD_IN + 'trainee(?:-?programm|stelle|ship)?(?![a-z])' + TRAINING_STAFF_AFTER],
  // #517: "Studentische Abschlussarbeit", "Bachelor- oder Masterarbeit"
  ['abschlussarbeit', TRAINING_AD_LEAD_IN + TRAINING_AD_THESIS_LEAD_IN + '(?:abschluss|diplom)arbeit(?:en)?(?![a-z])'],
  ['abschlussarbeit', TRAINING_AD_LEAD_IN + TRAINING_AD_THESIS_LEAD_IN + '(?:bachelor|master)(?:arbeit(?:en)?|and(?:en|in|innen)?|[-\\\\s]?thesis)(?![a-z])'],
  ['abschlussarbeit', TRAINING_AD_LEAD_IN + 'thesis(?![a-z])'],
  // "Student zur Erstellung einer Abschlussarbeit"
  // #517 (decision Denis 2026-12-18, E5): "Intern", "Internship"; not "Interne Revision", "Internal"
  ['praktikum', TRAINING_AD_LEAD_IN + 'intern(?:s|ships?)?(?![a-z])' + TRAINING_STAFF_AFTER],
  ['abschlussarbeit', 'student(?:en|in|innen)?\\\\s+(?:zur|fuer\\\\s+die)\\\\s+(?:erstellung|anfertigung)\\\\s+(?:einer|ihrer|seiner|der)\\\\s+(?:(?:abschluss|diplom|bachelor|master)arbeit|thesis)(?![a-z])'],
  // advertising lead-in: "Starte deine Ausbildung als …", "Jumpstart in Deine Ausbildung zum …"
  ['ausbildung', '.*(?<![a-z])(?:deine|ihre|eure|unsere)\\\\s+' + TRAINING_AD_ADJECTIVES + TRAINING_AD_TO],
  // "Teilnehmer für berufsbegleitende Ausbildung zum …": needs an adjective and no teaching staff before "für"
  ['ausbildung', '(?!.*(?:ausbild|lehr|dozent|praxisanleit|trainer|referent|leit|koordinat|betreu|paedagog|coach|mentor)[a-z]*\\\\s.*fuer\\\\s).*(?<![a-z])fuer\\\\s+(?!(?:k?eine[rnms]?|die|den|der)\\\\s)[a-z]+(?:e|er|es|en)\\\\s+' + TRAINING_AD_ADJECTIVES + TRAINING_AD_TO],
].map(([kind, head]) => [kind, new RegExp('^' + head)]);
// The title part names the word as a requirement or an extra, not as the offer.
const TRAINING_AD_REQUIREMENT = /erwuenscht|wuenschenswert|von vorteil|vorteilhaft|vorausgesetzt|voraussetzung|erforderlich|notwendig|bevorzugt|abgeschlossen/;
// "Werkstudent möglich", "Praktikum auch möglich": right after the word it is an extra to a regular job
// (owner decision 2026-12-10, 20:56). Later in the part ("Praktikum im Marketing mit Übernahme
// möglich") it describes the offer and changes nothing.
const TRAINING_AD_OPTIONAL = /^\\s*(?:(?:ist|sind|auch|ebenfalls|gerne)\\s+)*moeglich(?![a-z])/;
// Gender endings ("Werkstudent/in", "Auszubildende/r", "Praktikant*in") are cut before the title is split at "/".
const GENDER_ENDING = /[\\/*:_](?:innen|in|r|n|e)(?![a-z])/g;
const TRAINING_AD_SPLIT = new RegExp('[:/|,;' + String.fromCharCode(8211) + String.fromCharCode(8212) + ']|\\\\s-\\\\s');

// ---- #517: the word at the end of a title part or alone in brackets (finding M13) ----
// "Mechatroniker Ausbildung 2027", "Sales Trainee", "Kaufmann für Büromanagement (Ausbildung)".
// The words of TRAINING_AD_HEADS once more, without what may follow them.
const TRAINING_AD_WORDS = [
  ['ausbildung', '(?:[a-z0-9]+-)?(?:berufs)?ausbildung'],
  ['ausbildung', 'ausbildungs(?:platz|plaetze|stellen?)'],
  ['ausbildung', 'azubis?|auszubildende[rn]?'],
  ['praktikum', '(?:[a-z0-9]+-)?[a-z]*praktik(?:um|a)'],
  ['praktikum', '[a-z]*praktikant(?:en|in|innen)?'],
  ['praktikum', 'internships?'],
  ['duales_studium', 'duales\\\\s+[a-z]*studium|dualstudium'],
  ['duales_studium', 'duale?[rn]?\\\\s+(?:student(?:en|in|innen)?|studierende[rn]?)'],
  ['werkstudent', 'werkstudent(?:en|in|innen)?|werkstudierende[rn]?|working\\\\s+students?'],
  ['trainee', 'trainee(?:-?programm|stelle|ship)?'],
  ['abschlussarbeit', '(?:abschluss|diplom|bachelor|master)arbeit(?:en)?'],
  ['abschlussarbeit', '(?:(?:bachelor|master)[-\\\\s]?)?thesis'],
];
// A year may follow: "Ausbildung 2027", "Ausbildung ab 2027".
const TRAINING_AD_YEAR = '(?:\\\\s+(?:ab\\\\s+)?20\\\\d\\\\d)?';
// End of a title part. "Intern" counts here too ("Marketing Intern"), but not alone in brackets,
// where it reads as "internal posting" ("Sachbearbeiter (intern)").
const TRAINING_AD_ENDS = TRAINING_AD_WORDS.concat([['praktikum', 'interns?']])
  .map(([kind, word]) => [kind, new RegExp('^(.*\\\\s)(?:' + word + ')' + TRAINING_AD_YEAR + '$')]);
const TRAINING_AD_BRACKETS = TRAINING_AD_WORDS
  .map(([kind, word]) => [kind, new RegExp('^' + TRAINING_AD_LEAD_IN + '(?:' + word + ')' + TRAINING_AD_YEAR + '$')]);
// Words before the training word that make the title a job for staff who look after trainees
// ("Referent Ausbildung", "Betreuer Werkstudenten", "Leiter (Ausbildung)"). Conservative: in doubt
// the ad stays a regular job.
const TRAINING_STAFF_BEFORE = /ausbilder|ausbildungs|lehr|dozent|praxisanleit|trainer|referent|leiter|leitung|koordinator|betreuer|betreuung|paedagog|coach|mentor|(?<![a-z])manager|recruiter|beauftragte|verantwortliche|sachbearbeit|spezialist|expert|partner/;
// The word right before the training word names it as a condition or an extra ("mit Ausbildung",
// "ohne Ausbildung", "nach der Ausbildung", "Studium oder Ausbildung"). A condition word anywhere before
// it counts too ("mit kaufmännischer Ausbildung", Graphify on PR #567); "mit Schwerpunkt …" names the field.
const TRAINING_WORD_NOT_OFFERED = /(?:^|\\s)(?:mit(?!\\s+schwerpunkt(?![a-z]))|ohne|nach|statt|trotz|oder|inkl|inklusive|plus)\\s|(?:^|\\s)(?:mit|ohne|nach|vor|statt|waehrend|trotz|oder|und|inkl|inklusive|plus|durch|fuer|der|die|den|dem|k?eine[rnm]?|zur|zum|auch|(?:unser|ihr|dein|eur)e[rnm]?)\\s$/;

function trainingWordAtEnd(part) {
  for (const [kind, re] of TRAINING_AD_ENDS) {
    const m = re.exec(part);
    if (m && !TRAINING_STAFF_BEFORE.test(m[1]) && !TRAINING_WORD_NOT_OFFERED.test(m[1])) return kind;
  }
  return '';
}

// 'ausbildung', 'praktikum', 'duales_studium', 'werkstudent', 'trainee' or 'abschlussarbeit' when the
// job title offers such a position, else ''. The first title part that counts decides: it starts
// with the word (TRAINING_AD_HEADS) or ends with it (#517). After that a bracket that holds nothing
// but the word counts ("(Ausbildung)", "(Praktikum 2027)"), unless the title names staff.
function trainingAdKind(title) {
  const folded = foldUmlauts(cleanText(title)).replace(GENDER_ENDING, '');
  const t = folded.replace(/\\([^)]*\\)/g, ' ');
  for (const raw of t.split(TRAINING_AD_SPLIT)) {
    const part = raw.replace(/\\s+/g, ' ').trim();
    if (!part || TRAINING_AD_REQUIREMENT.test(part)) continue;
    for (const [kind, re] of TRAINING_AD_HEADS) {
      const m = re.exec(part);
      if (m && !TRAINING_AD_OPTIONAL.test(part.slice(m[0].length))) return kind;
    }
    const atEnd = trainingWordAtEnd(part);
    if (atEnd) return atEnd;
  }
  if (TRAINING_STAFF_BEFORE.test(t)) return '';
  for (const b of folded.match(/\\([^)]*\\)/g) || []) {
    const inner = b.slice(1, -1).replace(/\\s+/g, ' ').trim();
    for (const [kind, re] of TRAINING_AD_BRACKETS) if (re.test(inner)) return kind;
  }
  return '';
}

// Newest posting by publication date (else the day it was last seen): { d, seen, dated }.
// dated = false: that posting has no publication date. null = no date at all.
function adAgeTop(postings) {
  const seenOf = (p) => p.last_seen_at || p.fetched_at || '';
  const rows = (postings || []).map((p) => ({ d: toIsoDate(p.published_at) || toIsoDate(seenOf(p)), seen: seenOf(p), dated: !!toIsoDate(p.published_at) }))
    .filter((x) => x.d).sort((a, b) => a.d.localeCompare(b.d) || String(a.seen).localeCompare(String(b.seen)));
  return rows.pop() || null;
}

// Age in days of the newest posting (publication date, else the day it was last seen). atSeen = true
// measures on the day that posting was last seen (#215), false on the day of \`now\`. null = no date.
// With atSeen: a posting without its own last-seen date uses the newest sighting of all postings, never
// \`now\` (its age must not grow with the calendar), and null when nothing was ever seen. An ad without a
// publication date counts as 0 days old on the day it was seen. Never negative: a publication date
// later than the sighting (time zones, date-only values) counts as 0.
function adAge(postings, now, atSeen) {
  const top = adAgeTop(postings);
  if (!top) return null;
  let ref = now;
  if (atSeen) {
    ref = top.seen || (postings || []).map((p) => p.last_seen_at || p.fetched_at || '').filter(Boolean).sort().pop() || '';
    if (!ref) return null;
  }
  // calendar days: both sides as dates, so a time zone offset in the timestamp cannot cost a day (Graphify, PR #356)
  const age = daysBetween(top.d, toIsoDate(ref) || ref);
  return age === null ? null : Math.max(0, age);
}

// #215 (owner decision 2026-12-11): a rule that counts the age at the sighting and asks for a minimum
// age cannot judge an ad without a publication date. Such a lead is not dropped: it gets the campaign
// and goes to a human (needs_review, reason ad_age_unknown), who looks up how old the ad is.
function adAgeNeedsHuman(rp, postings) {
  if (rp.callableDays === null || rp.minAgeDays === null || rp.minAgeDays <= 0) return false;
  const top = adAgeTop(postings);
  return !!top && !top.dated;
}

// #215: is the newest ad older than "Anzeige Alter bis Tage" (empty = 30, as for the fit)? Counted today; for a
// lead in progress on the day the ad was last seen, and only with "Anrufbar Tage nach Abruf" (as before
// 2026-12-22). An ad without a publication date is at least as old as its last sighting.
function tooOld(rp, postings, now, inProgress) {
  if (adAgeNeedsHuman(rp, postings) || (inProgress && rp.callableDays === null)) return false;
  const age = adAge(postings, now, inProgress);
  return age !== null && age > rp.maxAgeDays;
}

// companyName: as printed; titles: job titles of the company's postings (optional);
// blocklist: { personaldienstleister: [], konzern_verbund: [] } from config/sperrliste.json (optional, F3).
function detectExclusions(companyName, titles, blocklist) {
  const n = cleanText(companyName);
  const folded = foldUmlauts(n);
  const out = EXCLUSION_PATTERNS.filter(([, re]) => re.test(folded)).map(([id]) => id);
  if ((titles || []).some((t) => LEGAL_TITLE_HINT.test(cleanText(t)))) out.push('rechtsnah');
  const bl = blocklist || {};
  for (const id of ['personaldienstleister', 'konzern_verbund']) if (blocklistHit(n, bl[id])) out.push(id);
  return [...new Set(out)];
}

// Parses size hints like "50-249 Mitarbeiter", "10 bis 49", "über 1.000", "250+" → {min, max} or null.
function parseSize(hint) {
  const t = cleanText(hint).toLowerCase().replace(/\\./g, '');
  if (!t) return null;
  const nums = (t.match(/\\d+/g) || []).map(Number);
  if (!nums.length) return null;
  if (/(über|ueber|mehr als|>|\\+)/.test(t) && nums.length === 1) return { min: nums[0], max: Infinity };
  if (/(unter|weniger als|<)/.test(t) && nums.length === 1) return { min: 0, max: nums[0] };
  return { min: Math.min(...nums), max: Math.max(...nums) };
}

// Mandatory gate, independent of score. Every failed rule is listed; any error → blocked (fail-closed).
// lead:    { phone_from_ad, status, next_step, dnc }
// company: { name, size_hint, size_in_text, exclusions[], match_status ('ok'|'needs_review'), dnc, dnc_same_name, posting_count }
// postings: RawPostings of this company; signals: from extractSignals; opts: { now, rule } (rule: Lead-Regel, #216)
// opts.inProgress = true (#215): something is agreed with the company (leadInProgress); the upper age of
// the ad then counts on the day it was last seen, as before 2026-12-22.
// #320: ads for trainees (trainingAdKind: Ausbildung, Praktikum, Duales Studium, Werkstudent, Trainee,
// Abschlussarbeit) do not count. A company with only such ads is blocked with 'only_training_ads' plus
// one 'training_ad_<kind>' per group found. opts.keepTrainingAds = true judges as before #320 (used
// for leads that already exist: nothing is changed in retrospect).
function evaluateEligibility(lead, company, postings, signals, opts) {
  const reasons = [];
  const reviewReasons = [];
  let review = false;
  try {
    const now = opts && opts.now;
    if (!now) throw new Error('now_missing');
    const l = lead || {};
    const c = company || {};
    const all = postings || [];
    const ps = opts.keepTrainingAds === true ? all : all.filter((p) => !trainingAdKind(p && p.title));
    const rp = ruleParams(opts.rule);
    if (!dialablePhone(l.phone_from_ad)) reasons.push('no_phone_from_ad');
    if (l.dnc || c.dnc) reasons.push('dnc');
    if (['dnc', 'no_fit', 'closed_lost'].includes(l.status) || l.next_step === 'no_interest') reasons.push('previously_objected');
    // The saved TheirStack flag 'zu_viele_anzeigen' (30-day count > 9) stays even for a wider rule:
    // the 30-day count itself is not stored, so it cannot be compared with the rule (fail-closed, Graphify #275).
    const excl = [...new Set([...(c.exclusions || []), ...detectExclusions(c.name)])];
    for (const e of excl) reasons.push('excluded_' + e);
    if (blocklistHit(c.name, rp.extraExclusions)) reasons.push('excluded_kampagne');
    // all ads count here, also the training ads: the number describes the company
    const count = c.posting_count != null ? c.posting_count : all.length;
    if (count > rp.maxPostings) reasons.push('excluded_zu_viele_anzeigen');
    const size = parseSize(c.size_hint);
    if (size && (size.max < rp.sizeMin || size.min > rp.sizeMax)) reasons.push('size_out_of_range');
    // ADR-0014: AG/SE/KGaA is a warning signal for large groups; without size a human decides (F2).
    if (!size && /^(AG|SE|KGaA)$/.test(cleanText(c.legal_form || legalForm(c.name)))) { review = true; reviewReasons.push('large_legal_form_unknown_size'); }
    // #279: the ad text itself states more employees than allowed. The number comes from a text pattern
    // and may describe the group, so a human decides (never a block). Skipped when the size already blocks.
    if (typeof c.size_in_text === 'number' && c.size_in_text > rp.sizeMax && !reasons.includes('size_out_of_range')) { review = true; reviewReasons.push('size_in_ad_text_above_max'); }
    if (!ps.length && all.length) {
      reasons.push('only_training_ads');
      for (const k of [...new Set(all.map((p) => trainingAdKind(p && p.title)))].sort()) reasons.push('training_ad_' + k);
    } else if (!ps.length) reasons.push('no_posting');
    if (ps.some((p) => !SOURCES.includes(p.source))) reasons.push('source_not_permitted');
    if (ps.some((p) => p.language !== 'de')) reasons.push('language_not_de');
    const newest = ps.map((p) => p.last_seen_at || p.fetched_at || '').filter(Boolean).sort().pop();
    const age = newest ? daysBetween(newest, now) : null;
    // #215: with "Anrufbar Tage nach Abruf" the rule's own value decides how long the data counts
    if (age === null || age > (rp.callableDays !== null ? rp.callableDays : rp.maxAgeDays)) reasons.push('data_too_old');
    // #216: minimum ad age of the rule (same measure as ruleFits: newest publication date, else last seen)
    if (adAgeNeedsHuman(rp, ps)) {
      review = true; reviewReasons.push('ad_age_unknown');
    } else if (rp.minAgeDays !== null) {
      const pubAge = adAge(ps, now, rp.callableDays !== null);
      // no date at all is already data_too_old; do not call it "too new" (Graphify #275)
      if (pubAge !== null && pubAge < rp.minAgeDays) reasons.push('anzeige_zu_neu');
    }
    // #215 (owner decision 2026-12-22): the lead drops out when its ad is older than the rule allows today.
    // Without a rule there is no upper age.
    if (opts.rule && tooOld(rp, ps, now, opts.inProgress === true)) reasons.push('anzeige_zu_alt');
    if (!(signals || []).some((s) => s.id === 'active_recruiting')) reasons.push('not_active_recruiting');
    if (c.match_status === 'needs_review') { review = true; reviewReasons.push('company_match_needs_review'); }
    // #518: a company with the same name key as a DNC entry, but in another postal code: maybe a namesake
    if (c.dnc_same_name === true && !c.dnc && !l.dnc) { review = true; reviewReasons.push('dnc_same_name_other_plz'); }
  } catch (e) {
    reasons.push('error_' + String(e && e.message ? e.message : e).replace(/[^a-z0-9_]+/gi, '_').slice(0, 40));
  }
  const status = reasons.length ? 'blocked' : (review ? 'needs_review' : 'eligible');
  return {
    status,
    reasons: status === 'needs_review' ? reviewReasons : reasons,
    legal_basis: status === 'eligible' ? LEGAL_BASIS : '',
    version: ELIGIBILITY_RULES_VERSION,
  };
}

// ---- #288: a human's decision on a lead in review (ADR-0029, points 4 to 7) ----
// existing: the Leads row with 'Prüfung Entscheidung' (freigegeben | abgelehnt), 'Prüfung am' (set by
// Airtable when the decision changes), 'Prüfung Gründe' (written here), 'Eligibility Gründe', 'Geprüft am'.
// Returns { status, reasons, legal_basis, fields }; fields are extra columns for the update.
// - abgelehnt: blocked for as long as the decision stands.
// - freigegeben: lifts needs_review for the reasons the human saw, never a block. A decision made after
//   the last run covers the reasons shown then ('Eligibility Gründe'); they are recorded in 'Prüfung Gründe'
//   and shrink to what still applies. A reason that is not covered sends the lead back to review and
//   clears the decision, so the next click counts as a new one.
//   Known limit: a click made while a run is in flight can be overwritten by that run's update.
// Wählbar is never touched here.
function applyReviewDecision(elig, existing) {
  const ex = existing || {};
  const out = { status: elig.status, reasons: elig.reasons, legal_basis: elig.legal_basis, fields: {} };
  const decision = cleanText(ex['Prüfung Entscheidung']);
  if (decision === 'abgelehnt') {
    out.status = 'blocked';
    // The review reasons stay listed: a later approval covers what is shown at the click (Graphify, PR #293).
    // The marker stands only when the rejection alone blocks; the Airtable automation
    // "Prüfung: Freigabe nach Ablehnung" relies on that and must never lift a hard block.
    if (elig.status === 'needs_review') out.reasons = ['review_rejected'].concat(elig.reasons);
    else if (elig.status === 'eligible') out.reasons = ['review_rejected'];
    out.legal_basis = '';
    return out;
  }
  if (decision !== 'freigegeben') return out;
  const lines = (v) => String(v == null ? '' : v).split('\\n').map(cleanText).filter(Boolean);
  const recorded = lines(ex['Prüfung Gründe']);
  // Not in review now (no review reason left, or a hard block that hides them): the snapshot is
  // dropped, so a reason that shows up later needs a new click (Graphify, PR #293). The decision
  // itself stays as the record of who approved.
  if (elig.status !== 'needs_review') {
    if (recorded.length) out.fields['Prüfung Gründe'] = '';
    return out;
  }
  // 'review_approved: a, b' (written below) lists the reasons of an earlier approval; other review_ lines are markers.
  const shown = [];
  for (const line of lines(ex['Eligibility Gründe'])) {
    if (line.startsWith('review_approved:')) shown.push(...line.slice('review_approved:'.length).split(',').map(cleanText).filter(Boolean));
    else if (!line.startsWith('review_')) shown.push(line);
  }
  const decidedAt = Date.parse(ex['Prüfung am'] || '');
  const checkedAt = Date.parse(ex['Geprüft am'] || '');
  const fresh = Number.isFinite(decidedAt) && (!Number.isFinite(checkedAt) || decidedAt > checkedAt);
  // A click since the last run covers what was shown then. An older click covers only what was recorded
  // for it; with nothing recorded it covers nothing (fail-closed: the reasons shown now may be newer
  // than the click, Graphify P1 on PR #293).
  const covered = fresh ? shown : recorded;
  if (!elig.reasons.every((r) => covered.includes(r))) {
    out.fields['Prüfung Entscheidung'] = null;
    return out;
  }
  out.status = 'eligible';
  out.legal_basis = LEGAL_BASIS;
  out.reasons = ['review_approved: ' + elig.reasons.join(', ')];
  // keep only what still applies: a reason that went away is no longer covered when it returns
  const kept = covered.filter((r) => elig.reasons.includes(r));
  if (kept.join('\\n') !== recorded.join('\\n')) out.fields['Prüfung Gründe'] = kept.join('\\n');
  return out;
}

// ---- T10: deterministic strategy routing (SALES_STRATEGY_DESIGN §2) ----
// First match wins. Unknown/empty input → default_v1. IDs must match agent strategies.py.

const STRATEGY_ROUTING_VERSION = '2026-11-30.1';
const STRATEGY_IDS = ['default_v1', 'indeed_v1', 'stepstone_v1', 'jobboard_generic_v1', 'regional_v1', 'career_page_v1', 'multi_source_v1'];

// sources: sources of the company's live postings; signals: [{id}] or ['id']
function routeStrategy(sources, signals) {
  const src = [...new Set((sources || []).map((s) => cleanText(s)).filter(Boolean))];
  const sig = new Set((signals || []).map((s) => (typeof s === 'string' ? s : s && s.id)).filter(Boolean));
  const boards = src.filter((s) => s !== 'careerpage');
  let id = 'default_v1';
  let rule = 'fallback';
  if (sig.has('multi_platform') || boards.length >= 2) { id = 'multi_source_v1'; rule = 'multi_platform'; }
  else if ((sig.has('career_page_direct') || src.includes('careerpage')) && !boards.length) { id = 'career_page_v1'; rule = 'career_page_only'; }
  else if (src.includes('stepstone')) { id = 'stepstone_v1'; rule = 'source_stepstone'; }
  else if (src.includes('indeed')) { id = 'indeed_v1'; rule = 'source_indeed'; }
  else if (src.includes('meinestadt') || sig.has('regional_board')) { id = 'regional_v1'; rule = 'regional'; }
  else if (src.includes('stellenanzeigen')) { id = 'jobboard_generic_v1'; rule = 'source_stellenanzeigen'; }
  return { strategy_id: id, rule, version: STRATEGY_ROUTING_VERSION };
}

// ---- T5: Apify actor mapping per source (fields verified on Apify Store pages 2026-11-30) ----
// stellenanzeigen: santamaria-automations/stellenanzeigen-de-scraper – contact_* fields exist.
// stepstone: valig/stepstone-jobs-scraper – no contact fields; phone/name only from textSections.
// indeed: misceres/indeed-scraper – DE support NOT confirmed; disabled in config/sources.json.

// #515: a phone number in the ad text. Stays on one line (no line breaks inside), takes a country code
// with an optional "(0)" or an area code in brackets, and stops at the first other bracket, so
// "030 1234567 (8-16 Uhr)" ends before the opening hours and "+41 (0)44 …" keeps its country code.
const PHONE_SEP = '[ \\\\t\\\\-\\\\/]*';
const PHONE_IN_TEXT = new RegExp('(?:(?:\\\\+|\\\\b00)[1-9]\\\\d{0,2}' + PHONE_SEP + '(?:\\\\(0\\\\)' + PHONE_SEP + ')?|\\\\(?\\\\b0)\\\\(?[1-9](?:\\\\)?(?![ \\\\t]+[\\\\/-][ \\\\t]+(?:0|\\\\+))' + PHONE_SEP + '\\\\d){5,13}', 'g');
// Words right before a number. A number after one of PHONE_LABEL_BAD is never a phone to call
// (fax, tax and register numbers, bank data, reference and job ids); a number after one of
// PHONE_LABEL_GOOD is preferred; WhatsApp/SMS numbers come last. The label nearest to the number wins.
const PHONE_LABEL_WINDOW = 32;
const PHONE_LABEL_BAD = /(?:\\btele?fax|\\bfax(?:nummer|nr\\.?|-?nr\\.?)?\\b|\\bsteuer[\\s-]?(?:nummer|nr\\.?\\B|nr\\b|id\\w*|identifikation\\w*)|\\bst\\.?-?nr\\b|\\bust\\.?-?(?:id|idnr|nr)\\b|\\bust\\b|\\bumsatzsteuer|\\bfinanzamt\\b|\\breferenz|\\bref\\.|\\bkennziffer\\b|\\bkennz\\.|\\biban\\b|\\bbic\\b|\\bkonto|\\bblz\\b|\\bbankleitzahl\\b|\\bhrb\\b|\\bhra\\b|\\bhandelsregister|\\bregisternummer\\b|\\bamtsgericht\\b|\\baktenzeichen\\b|\\bstellen-?id\\b|\\bjob-?id\\b|\\bstellennummer\\b|\\bpersonalnummer\\b|\\bkundennummer\\b|\\bprojektnummer\\b|\\bgehalt\\b|\\bbrutto\\b|€|\\beur\\b)/g;
// "unter" alone is weak: it counts as a phone label only when no bad label stands before the number.
const PHONE_LABEL_GOOD = /(?:\\btelefon|\\btel\\b|\\btel\\.|\\bfon\\b|\\bphone\\b|\\brufnummer\\b|\\bdurchwahl\\b|\\bmobil(?:e|nummer|nr\\.?|funk\\w*|telefon\\w*)?\\b|\\bhandy(?:nummer|nr\\.?)?\\b|\\banrufen\\b|\\banruf\\b|\\berreichen\\b|\\berreichbar\\b|\\bzentrale\\b)/g;
const PHONE_LABEL_WEAK = /\\bunter\\b/g;
const PHONE_LABEL_MESSAGE = /(?:\\bwhats\\s?app\\b|\\bsms\\b|\\bsignal\\b|\\btelegram\\b)/g;
// ---- #279: contact person and stated company size from the ad text ----
// Only what the ad itself prints (ADR-0014 F1). Patterns are built from strings so the parts stay
// readable; measured on the 50 TheirStack ads of 2026-12-09: 0 names before, see PR for after.
const PHONE_ONE = '(?:\\\\+49|0049|\\\\b0)[\\\\s\\\\-\\\\/()]*[1-9](?:[\\\\s\\\\-\\\\/()]*\\\\d){5,13}';
const NAME_TOKEN = '[A-ZÄÖÜ][a-zäöüßéèáàóúíñç]+(?:-[A-ZÄÖÜ][a-zäöüßéèáàóúíñç]+)?';
// "zu", "zur", "vom" are left out on purpose: "Herr Muster zur Verfügung" is not a name.
const NAME_PARTICLE = '(?:von(?:\\\\s+de[rmn])?|van(?:\\\\s+de[rn])?|de|di|da)';
const PARTICLE_WORD = /^(von|van|de|der|den|dem|di|da)$/;
const PERSON_TITLE = '(?:PD|Prof\\\\.|Dr\\\\.|Dipl\\\\.-[A-Za-zÄÖÜäöü]+\\\\.?|med\\\\.|rer\\\\.|nat\\\\.|jur\\\\.|phil\\\\.|h\\\\.\\\\s?c\\\\.)';
const NAME_REST = '(?:(?:' + NAME_TOKEN + '|[A-ZÄÖÜ]\\\\.)\\\\s+){0,2}(?:' + NAME_PARTICLE + '\\\\s+){0,2}' + NAME_TOKEN;
// "Frau Anna Muster", "Herrn Dr. Max Muster", "Frau A. Muster"
const SALUTED_NAME = '(?:Frau|Herrn?)\\\\s+(?:' + PERSON_TITLE + '\\\\s*)*' + NAME_REST;
// "Dr. Max Muster": a title replaces the salutation
const TITLED_NAME = '(?:' + PERSON_TITLE + '\\\\s*)+' + NAME_REST;
// "Anna Muster", "Anna von Muster": first and last name without salutation
const BARE_NAME = '(?:' + PERSON_TITLE + '\\\\s*)*' + NAME_TOKEN + '(?:\\\\s+(?:' + NAME_PARTICLE + '\\\\s+)?' + NAME_TOKEN + '){1,2}';
// Strong labels name the contact person; the weak ones ("Kontakt", "Fragen", ...) also occur in running text.
// Gendered and plural forms since #494: "Ansprechpartner/-in", "Ansprechpartner:innen", "Ansprechpartner(in)".
// "Ansprechpartner*in" and "Ansprechpartner_in" need no form of their own: contactLines removes
// "*" and "_" before any pattern runs, which leaves "Ansprechpartnerin" (Graphify, PR #497).
const STRONG_LABEL = '(?:Ansprechpartner(?:innen|in|:innen|:in|\\\\/-?innen|\\\\/-?in|\\\\(in\\\\))?|Ansprechperson|Kontaktperson)';
const STRONG_LABEL_ONLY = new RegExp('^' + STRONG_LABEL + '$');
const CONTACT_LABEL = '(?:' + STRONG_LABEL + '|Kontakt)';
const QUESTION_LABEL = '(?:' + CONTACT_LABEL + '|R(?:ü|ue)ckfragen|Fragen|Ausk(?:u|ü|ue)nfte?)';
// 1) label, then a saluted or titled name on the same or one of the next two lines.
//    Groups: label, text between, name. After a weak label the name counts only in the same
//    sentence, under a "Kontakt" heading, or with a phone number or e-mail address nearby
//    (Graphify, PR #280).
const CONTACT_AFTER_LABEL = new RegExp('(?<![A-Za-zÄÖÜäöüß])(' + QUESTION_LABEL + ')([^\\\\n]{0,90}?(?:\\\\n[^\\\\n]{0,90}?){0,2}?)(' + SALUTED_NAME + '|' + TITLED_NAME + ')', 'g');
// 2) saluted name, then a phone number on the same line
const CONTACT_BEFORE_PHONE = new RegExp('(' + SALUTED_NAME + ')[^\\\\n]{0,140}?' + PHONE_ONE, 'g');
// 3) "wenden Sie sich an Anna Muster unter 030 …", "bei Anna Muster anrufen: 030 …",
//    "Ihrer Ansprechpartnerin, Anna Muster, unter 030 …"
const CONTACT_TURN_TO = new RegExp('(?:[Ww]enden?|[Mm]elden?|[Rr]ichten?)\\\\s+(?:Sie\\\\s+sich|dich|euch|sich)\\\\s+(?:[a-zäöüß]+\\\\s+){0,3}(?:an|bei)\\\\s+(' + BARE_NAME + ')\\\\b[^\\\\n]{0,60}?' + PHONE_ONE);
const CONTACT_CALL_AT = new RegExp('\\\\bbei\\\\s+(' + BARE_NAME + ')\\\\s+(?:direkt\\\\s+|gerne\\\\s+)?anrufen[^\\\\n]{0,20}?' + PHONE_ONE);
const CONTACT_LABEL_THEN_PHONE = new RegExp(CONTACT_LABEL + '\\\\s*[,:]?\\\\s*(' + BARE_NAME + ')\\\\s*,?\\\\s*(?:telefonisch\\\\s+)?(?:unter|Tel\\\\.?|Telefon)[^\\\\n]{0,20}?' + PHONE_ONE);
// 4) a line that is only a label ("Kontakt", "Dein Ansprechpartner:", "Dein Kontakt im Recruiting Team"),
//    the next line only a name; or label and name on one line. Counts only with a phone number or
//    e-mail address within the following lines.
const CONTACT_LABEL_LINE = new RegExp('^(?:(?:Ihre?|Deine?|Unsere?)\\\\s+)?' + CONTACT_LABEL + '(?:\\\\s+[^:\\\\d]{0,45})?\\\\s*:?$', 'i');
const NAME_LINE_END = '\\\\s*(?:$|[,|(\\\\/–-]|\\\\s(?:Tel\\\\b|Telefon|Fon\\\\b|Mobil|E-Mail|Mail\\\\b|\\\\+|\\\\(?0\\\\d))';
const BARE_NAME_LINE = new RegExp('^(' + BARE_NAME + ')' + NAME_LINE_END);
const CONTACT_INLINE_BARE = new RegExp('^(?:(?:Ihre?|Deine?|Unsere?)\\\\s+)?' + CONTACT_LABEL + '\\\\s*:\\\\s*(' + BARE_NAME + ')' + NAME_LINE_END);
// 5) address block for the application, #480: a line ending in "an:" that asks to send the
//    application ("Dann senden Sie Ihre Bewerbung bitte an:", "Bewerbungen bitte an", "Ihre
//    Unterlagen richten Sie an:"; the colon is required), within the next two lines a name. Counts only with a phone number
//    or e-mail address within the following lines; a company line before the name is skipped.
//    Since #494 also a line that asks to turn to someone ("… wenden Sie sich bitte an:"), not
//    "Anmelden Sie sich an:" (Graphify, PR #497).
const APPLY_TO_LINE = /(?:Bewerbung|Unterlagen|Lebenslauf|senden|schicken|richten|\\bwenden|\\bmelden)[^\\n]{0,80}\\s(?:an|z\\.\\s?Hd\\.?)\\s*:$/i;
// 6) #494, forms without salutation found in stored TheirStack ads. Each one counts only when the
//    name looks like a person (common first name plus last name, see looksLikePersonName):
//    "an Anna Muster unter 030 …" (the verb may stand at the end of the sentence),
//    "steht Ihnen gerne Anna Muster unter Tel. 030 … zur Verfügung", also without a number
//    ("steht dir Anna Muster gerne zur Verfügung"),
//    "Dein Ansprechpartner ist unser Geschäftsführer, Max Muster.", "Ihre Ansprechpartnerinnen sind …"
const PHONE_INTRO = '(?:(?:der|dieser)\\\\s+(?:Telefonnummer|Rufnummer|Nummer|Durchwahl)\\\\s+|Tel\\\\.?:?\\\\s*|Telefon:?\\\\s*)?';
//    The sentence and the name stay on one line: "\\s" would also match the line break between
//    two lines of the ad, also inside the phone number (Graphify, PR #497). The lines hold
//    single blanks only (contactLines).
const ONE_LINE = (src) => src.split('\\\\s').join(' ');
const CONTACT_PERSON_UNDER = new RegExp(ONE_LINE('\\\\b(?:an|bei)\\\\s+(' + BARE_NAME + ')\\\\s+unter\\\\s+' + PHONE_INTRO + PHONE_ONE), 'g');
const CONTACT_AVAILABLE = new RegExp(ONE_LINE('\\\\bsteh(?:t|en)\\\\s+(?:[Ii]hnen|[Dd]ir|[Ee]uch)\\\\s+(?:[a-zäöüß]+\\\\s+){0,3}(' + BARE_NAME + ')\\\\b(?:[^\\\\n]{0,60}?' + PHONE_ONE + '|\\\\s+(?:[a-zäöüß]+\\\\s+){0,3}zur\\\\s+Verfügung)'), 'g');
const CONTACT_IS = new RegExp(STRONG_LABEL + '\\\\s+(?:ist|sind)\\\\s+[^\\\\n.:]{0,50}?(' + ONE_LINE(BARE_NAME) + ')(?=\\\\s*(?:[.,;(]|$|\\\\n)|\\\\s+(?:und|oder|unter|Tel\\\\b|Telefon))', 'g');
// A word before the name that names the person's role ("Personalleiterin Anna Muster").
const ROLE_BEFORE_NAME = /(leiter|leiterin|leitung|führer|führerin|inhaber|inhaberin|chef|chefin|kollege|kollegin|referent|referentin|manager|managerin|meister|meisterin|direktor|direktorin|recruiter|recruiterin|assistent|assistentin|bearbeiter|bearbeiterin|vorstand|prokurist|prokuristin)$/i;
// A "surname" that is a trade or company word: "Hans Bau", "Peter Elektrotechnik" (assumption,
// not from a source). The endings count only in a compound with at least three letters before
// them ("Holzbau", "Gebäudereinigung"), so that a short surname is not caught; "Handel", "Haus",
// "Hof", "Markt", "Dach" and "Garten" are left out because they are surnames as well (Graphify, PR #497).
const TRADE_WORD = /^(bau|elektro|pflege|logistik|transporte?|immobilien|sanitär|heizung|reisen|touristik|catering|gastro|hotel|apotheke|praxis|klinik|werkstatt|autohaus|consulting|solutions|systems?|technik|services?|reinigung|montage|sanierung)$|[a-zäöüß]{3}(bau|technik|services?|reinigung|montage|sanierung|logistik)$/i;
// 7) #494: a line ending in "Ihre Ansprechpartnerin" and, further down in the same block, a line
//    that is only a person's name with a phone number or e-mail address right below it (the
//    company's own address block often stands in between).
const STRONG_LABEL_END = new RegExp('(?:^|\\\\s)(?:Ihre?|Deine?|Unsere?)\\\\s+' + STRONG_LABEL + '\\\\s*:?$', 'i');
const ONLY_NAME_LINE = new RegExp('^(' + BARE_NAME + ')$');
const CONTACT_FAR_LINES = 12;
const CONTACT_DATA_BELOW_LINES = 4;
const SALUTED_NAME_LINE = new RegExp('^(' + SALUTED_NAME + ')' + NAME_LINE_END);
const PHONE_OR_MAIL = new RegExp(PHONE_ONE + '|[\\\\w.+-]+@[\\\\w-]+\\\\.[\\\\w.-]+');
const CONTACT_LOOKAHEAD_LINES = 7;
// Capitalised words that follow or replace a name in ads but are not part of one.
const NOT_A_NAME = /^(unsere?|ihre?|ihnen|sie|deine?|wir|du|team|personal|personalabteilung|personalwesen|personalmanagement|personalreferat|bewerbung|bewerbungen|bewerbermanagement|telefon|telefonisch|tel|fon|fax|email|mail|kontakt|fragen|rückfragen|interesse|recruiting|recruiter|human|resources|karriere|abteilung|standort|adresse|anschrift|deutschland|informationen|weitere|bitte|jetzt|herrn?|frau|zentrale|sekretariat|verwaltung|geschäftsführung|geschäftsleitung|leitung|bereich|online|direkt|hier|gerne|allgemeine?|datenschutz|impressum|homepage|website|web|internet|mobil|whatsapp|jobs?|stellenangebot|stelle|ort|einsatzort|startdatum|kategorie|gmbh|montag|dienstag|mittwoch|donnerstag|freitag|uhr|über|name|vorname|nachname|funktion|filiale|geschäftsführer|geschäftsführerin|inhaber|inhaberin)$/i;
// Place words that end a word: "Familienzentrum", "Musterschule" are no persons (#494, sample 2026-12-18).
const PLACE_WORD_END = /(schule|zentrum)$/i;
const ROLE_WORD = /(leitung|abteilung|management|direktor(in)?|referent(in)?|leiter(in)?|wesen|team|büro|service|partner(in)?)$/i;

// Largest head count the ad itself states ("über 1.100 Mitarbeitern", "rund 480 Mitarbeitende").
// char codes 160 and 8239 are no-break spaces used as thousands separator (no unicode escapes, see cleanText).
const THOUSANDS_SEP = '[. ' + String.fromCharCode(160) + String.fromCharCode(8239) + ']';
const SIZE_WORD = '(?:Mitarbeiter(?:\\\\\\\\?\\\\*innen|:innen|_innen|innen|n)?|Mitarbeitende[nr]?|Besch(?:ä|ae)ftigte[nr]?|Angestellte[nr]?|Kolleg(?:en|innen|:innen|\\\\\\\\?\\\\*innen))(?![a-zäöüß])';
const SIZE_IN_TEXT = new RegExp('(?:^|[^\\\\d.,])(\\\\d{1,3}(?:' + THOUSANDS_SEP + '\\\\d{3})+|\\\\d{2,6})\\\\s*(?:\\\\+\\\\s*)?(?:(?:[a-zäöüß]+e[nrm]?|weltweit|rund|ca\\\\.?)\\\\s+){0,2}' + SIZE_WORD, 'g');
// Numbers about other parties ("Kunden mit über 500 Mitarbeitern") or years ("seit 1990 Mitarbeiter …") do not count.
const SIZE_OF_OTHERS = /(kunden|kundinnen|mandanten|klienten|auftraggeber|patienten|bewohner)[^.\\n]{0,40}$/i;
const SIZE_IS_YEAR = /(seit|jahr|jahre|gegr(?:ü|ue)ndet)\\s*$/i;

// Removes what a reader of the ad never sees: HTML comments and <script>/<style> blocks with their
// content. Only visible text may yield a phone number, a contact or an e-mail address (Graphify,
// PR #344). As in a browser, a block ends only at its own closing tag ("</scriptx>" does not end it),
// "<script>" inside a comment opens no block, and a comment or block that is never closed hides the
// rest of the text: rather too little text than a hidden address as contact.
// Positions are taken from the text itself, never from a lower-cased copy ("İ" changes its length
// there). One pass, no nested quantifiers.
function dropHiddenBlocks(html) {
  const s = String(html == null ? '' : html);
  const open = /<!--|<(script|style)(?![a-z0-9-])/gi;
  const closers = { script: /<\\/script(?![a-z0-9-])/gi, style: /<\\/style(?![a-z0-9-])/gi };
  let out = '';
  let from = 0;
  let m;
  while ((m = open.exec(s))) {
    out += s.slice(from, m.index);
    let end;
    if (!m[1]) {
      const close = s.indexOf('-->', open.lastIndex);
      end = close < 0 ? -1 : close + 2;
    } else {
      const closer = closers[m[1].toLowerCase()];
      closer.lastIndex = open.lastIndex;
      end = closer.exec(s) ? s.indexOf('>', closer.lastIndex) : -1;
    }
    if (end < 0) return out;
    from = end + 1;
    open.lastIndex = from;
  }
  return out + s.slice(from);
}

// Character references the reader sees as plain characters: &nbsp;, &amp; and numeric ones such as
// "&#64;" for "@" (Graphify, PR #344). One pass, after the tags are gone: a decoded "<" stays text,
// and "&amp;#64;" stays "&#64;". Invalid numbers are left as they are.
function decodeCharRefs(text) {
  return text.replace(/&(?:(nbsp|amp)|#(x[0-9a-f]{1,6}|[0-9]{1,7}));/gi, (m, named, num) => {
    if (named) return named === 'nbsp' ? ' ' : (named === 'amp' ? '&' : m);
    const n = /^x/i.test(num) ? parseInt(num.slice(1), 16) : parseInt(num, 10);
    return n > 0 && n <= 0x10ffff && !(n >= 0xd800 && n <= 0xdfff) ? String.fromCodePoint(n) : m;
  });
}

function stripHtml(html) {
  return decodeCharRefs(dropHiddenBlocks(html).replace(/<br\\s*\\/?>/gi, '\\n').replace(/<\\/(p|li|div|h\\d)>/gi, '\\n').replace(/<[^>]+>/g, ' '));
}

function lastLabelAt(re, s) {
  let at = -1;
  for (const m of s.matchAll(re)) at = m.index + m[0].length;
  return at;
}

// #515: dialable phone numbers in the ad text, best first: numbers labelled as phone, then unlabelled
// ones, then WhatsApp/SMS; numbers after a fax, tax, register or reference label are left out.
// The label context ends at the previous number, so a label belongs only to the number right after it.
// A line holding only the number takes its label from the end of the line above ("Telefon:\\n030 …").
// A number ends before " / " or " - " followed by 0 or + (the next number starts there).
function phonesInText(text) {
  const s = String(text || '').replace(/[\\u00a0\\u202f\\u2007]/g, ' ');
  const found = [];
  let prevEnd = 0;
  let prevBad = false;
  for (const m of s.matchAll(PHONE_IN_TEXT)) {
    // #533: "Fax 030 …, 030 …": a number listed right after a skipped one on the same line keeps its label.
    const listed = prevBad && /^[ \\t,;\\/-]*(?:und|oder|bzw\\.?)?[ \\t,;\\/-]*$/i.test(s.slice(prevEnd, m.index));
    const lineStart = s.lastIndexOf('\\n', m.index - 1) + 1;
    let before = s.slice(Math.max(lineStart, prevEnd, m.index - PHONE_LABEL_WINDOW), m.index).toLowerCase();
    if (!/[a-zäöü€]/.test(before) && lineStart > 0 && lineStart > prevEnd) {
      const prevLineStart = s.lastIndexOf('\\n', lineStart - 2) + 1;
      before = s.slice(Math.max(prevLineStart, prevEnd, lineStart - 1 - PHONE_LABEL_WINDOW), lineStart - 1).toLowerCase() + ' ' + before;
    }
    prevEnd = m.index + m[0].length;
    const bad = lastLabelAt(PHONE_LABEL_BAD, before);
    const good = lastLabelAt(PHONE_LABEL_GOOD, before);
    const weak = lastLabelAt(PHONE_LABEL_WEAK, before);
    const msg = lastLabelAt(PHONE_LABEL_MESSAGE, before);
    prevBad = listed || (bad > -1 && bad > good && bad > msg);
    if (prevBad) continue;
    const rank = good > msg || (weak > msg && bad < 0) ? 0 : msg > -1 ? 2 : 1;
    const phone = dialablePhone(m[0]);
    if (phone) found.push({ phone, rank, at: m.index });
  }
  found.sort((a, b) => a.rank - b.rank || a.at - b.at);
  return [...new Set(found.map((f) => f.phone))];
}

// #306: e-mail addresses printed in the ad text, lower case, in order of appearance, each once.
// File names like "logo@2x.png" are not addresses.
// The part before the @ may carry letters of any script ("müller@…") and has at most 64 characters;
// it must not continue to the left, so an address is never stored shortened there. On the right the
// address ends with the last letter of its ending (an ending has letters only, or the punycode
// form "xn--…"): "max@firma.de-Team" gives "max@firma.de". A boundary on the right would drop such
// addresses altogether. The length
// limits and the look-behind also keep the search linear on long text without spaces (Graphify, PR #344).
const EMAIL_IN_TEXT = /(?<![\\p{L}\\p{N}._%+-])[\\p{L}\\p{N}][\\p{L}\\p{N}._%+-]{0,63}@(?:[\\p{L}\\p{N}-]{1,63}\\.)+(?:xn--[a-z0-9]{2,59}|[a-z]{2,24})/giu;
const EMAIL_FILE_ENDING = /\\.(png|jpe?g|gif|svg|webp|bmp|ico|pdf)$/;
// Addresses that take no offer: automatic senders and the data protection contact.
const EMAIL_NO_CONTACT = /^(no-?reply|do-?not-?reply|datenschutz[a-z0-9._-]*|dsb|privacy)@/;

// Text that follows the address without a space must not end up in it (Graphify, PR #344):
// - "…@firma.deWir freuen uns": an ending is written in one case, so it stops where lower case
//   turns into upper case.
// - "…@firma.de.Wir freuen uns": a capitalised word after one of the common endings written in
//   lower case is cut off. A capitalised ending after a company name ("info@jobs.firma.De") stays.
// Lower-case text glued on ("…firma.dewir", "…firma.de.wir") cannot be told apart from an ending
// without a list of all valid endings and stays part of the address.
const EMAIL_COMMON_ENDINGS = ['de', 'com', 'net', 'org', 'eu', 'at', 'ch', 'info', 'biz'];
function dropGluedWord(email) {
  const last = email.lastIndexOf('.');
  const camel = email.slice(last + 1).match(/^\\p{Ll}{2,}(?=\\p{Lu})/u);
  if (camel) return email.slice(0, last + 1 + camel[0].length);
  const prev = email.lastIndexOf('.', last - 1);
  if (prev < email.indexOf('@')) return email;
  if (!/^\\p{Lu}\\p{Ll}+$/u.test(email.slice(last + 1))) return email;
  return EMAIL_COMMON_ENDINGS.includes(email.slice(prev + 1, last)) ? email.slice(0, last) : email;
}

function emailsInText(text) {
  const found = String(text || '').match(EMAIL_IN_TEXT) || [];
  const all = found.map((e) => dropGluedWord(e).toLowerCase());
  return [...new Set(all.filter((e) => !EMAIL_FILE_ENDING.test(e)))];
}

// The address an offer can go to: the first one in the text that is not an automatic sender or the
// data protection contact; '' when there is none. Like the phone, never from outside the ad (ADR-0014 F1).
function contactEmailInText(text) {
  return emailsInText(text).find((e) => !EMAIL_NO_CONTACT.test(e)) || '';
}

// Drops street-like or numeric tokens that actors/regex sometimes append to names (F4).
// STREET_TOKEN: a street without doubt. STREET_OR_SURNAME (#494, Graphify, PR #497): endings that
// streets share with surnames ("Mühlenweg", "Hansaring", "Ring" - "Döring", "Hellweg", "Ring"). Such a
// word stays when it can be the surname: every name word before it is a common first name, or
// there is none ("Max Döring", "Herr Döring"); after another surname it is a street
// ("Anna Muster Mühlenweg") and so it is before a house number ("Anna Hansaring 12").
const STREET_TOKEN = /(str\\.?|straße|strasse|platz|allee|gasse|chaussee)$/i;
const STREET_OR_SURNAME = /(weg|ring|damm|ufer)$/i;
function cleanContactName(name) {
  const isLead = (t) => /^(Frau|Herrn?)$/.test(t) || new RegExp('^' + PERSON_TITLE + '$').test(t);
  const kept = [];
  const before = [];
  const all = cleanText(name).split(' ');
  // Words between the name and "Str." or "Straße" are part of the street ("Hans-Sachs Str. 7"; #494, sample 2026-12-18).
  // A street may have more words ("Hans Sachs Straße"): the name keeps its leading common first
  // names and one surname, the rest goes with the street ("Anna Maria Muster Hans-Sachs Str." keeps
  // "Anna Maria Muster"). A comma ends the name: "Anna Muster, Straße 5" keeps "Muster" (Graphify, PR #548).
  const streetAt = all.findIndex((t) => /^(str\\.?|straße|strasse),?$/i.test(t));
  const toStreet = new Set();
  if (streetAt > 0) {
    const core = [];
    for (let i = 0; i < streetAt; i += 1) {
      if (all[i] && !/\\d/.test(all[i]) && !isLead(all[i]) && !PARTICLE_WORD.test(all[i])) core.push(i);
    }
    const comma = core.findIndex((i) => /,$/.test(all[i]));
    let firsts = 0;
    while (firsts < core.length && FIRST_NAMES.has(all[core[firsts]].replace(/,$/, '').toLowerCase().split('-')[0])) firsts += 1;
    // Words beyond the name go with the street; a name with no word left over keeps all its words.
    const keep = comma >= 0 ? comma + 1 : Math.max(1, firsts > 0 ? firsts + 1 : 1);
    core.slice(keep).forEach((i) => toStreet.add(i));
  }
  for (let i = 0; i < all.length; i += 1) {
    const t = all[i];
    if (!t || /\\d/.test(t) || STREET_TOKEN.test(t.replace(/,$/, '')) || toStreet.has(i)) continue;
    const lead = isLead(t);
    // A house number right after the word makes it a street ("Anna Hansaring 12").
    const numbered = /^\\d/.test(all[i + 1] || '');
    if (!lead && STREET_OR_SURNAME.test(t) && (numbered || !before.every((b) => FIRST_NAMES.has(b.toLowerCase().split('-')[0])))) continue;
    // A comma ends the name and is not part of it ("Anna Muster, Straße 5"; Graphify, PR #548).
    kept.push(t.replace(/,$/, ''));
    if (!lead && !PARTICLE_WORD.test(t)) before.push(t.replace(/,$/, ''));
  }
  return /^(Frau|Herr)?$/.test(kept.join(' ')) ? '' : kept.join(' ');
}

// Markdown markers out, one trimmed entry per non-empty line.
function contactLines(text) {
  const marks = new RegExp('[*_#' + String.fromCharCode(96) + ']+', 'g');
  return String(text == null ? '' : text).replace(/\\\\([*_])/g, '$1').replace(marks, '').split('\\n')
    .map((l) => l.replace(/\\s+/g, ' ').trim().replace(/^[-•·–]\\s+/, '')).filter(Boolean);
}

// Cuts words after the name ("Frau Muster Telefon", "Anna Muster Personalabteilung") and rejects
// candidates without a name left. needTwo: a name without salutation needs first and last name.
function trimContactName(raw, needTwo) {
  const tokens = cleanText(raw).replace(/^Herrn\\b/, 'Herr').split(' ');
  const lead = [];
  while (tokens.length && (/^(Frau|Herr)$/.test(tokens[0]) || new RegExp('^' + PERSON_TITLE + '$').test(tokens[0]))) lead.push(tokens.shift());
  // #645: "Freitag" is also a surname. It is one where the surname is still missing ("Frau Freitag",
  // "Peter Freitag"); after a surname it is the weekday ("Frau Muster Freitag 9 bis 12 Uhr").
  // shortcut: a first name missing in FIRST_NAMES counts as a surname, extend the list when one turns up.
  const isFreitag = (t, i) => /^Freitag[.,]?$/.test(t) && lead.length + i > 0
    && tokens.slice(0, i).every((b) => PARTICLE_WORD.test(b) || FIRST_NAMES.has(b.toLowerCase().split('-')[0]));
  const isWord = (t, i) => !isFreitag(t, i) && (NOT_A_NAME.test(t.replace(/[.,]$/, '')) || ROLE_WORD.test(t));
  // Only a compound counts ("Musterschule"); the bare word "Schule" can be a surname (Graphify, PR #548).
  const isPlace = (t) => { const w = t.replace(/[.,]$/, ''); return PLACE_WORD_END.test(w) && !/^(schule|zentrum)$/i.test(w); };
  // Trailing words, place words and particles go: "Erika Muster Über", "Erika Muster von der" (#494, sample 2026-12-18).
  while (tokens.length > 1 && (isWord(tokens[tokens.length - 1], tokens.length - 1) || isPlace(tokens[tokens.length - 1]) || PARTICLE_WORD.test(tokens[tokens.length - 1]))) tokens.pop();
  // A place word in the middle of a name stays (a surname may end like that); a "name" of place words only is none.
  if (!tokens.length || tokens.some(isWord) || tokens.every(isPlace)) return '';
  if (needTwo && tokens.filter((t) => !PARTICLE_WORD.test(t)).length < 2) return '';
  const cleaned = cleanContactName(lead.concat(tokens).join(' '));
  // cleanContactName can drop a street word; a name without salutation still needs two words (Graphify, PR #548).
  const words = cleaned.split(' ').filter((t) => t && !/^(Frau|Herr)$/.test(t) && !new RegExp('^' + PERSON_TITLE + '$').test(t) && !PARTICLE_WORD.test(t));
  if (needTwo && words.length < 2) return '';
  return cleaned;
}

// A "name" made only of words from the company name is the company line, not a person. Exception
// since #480 (decision Denis, 2026-12-16, way 1): a salutation, or a first word that is a common
// first name, makes it a person - the owner of "KFZ Reparaturen Michael Krüschet" is "Michael
// Krüschet", while "Testbau Muster" stays the company line of "Testbau Muster Bau GmbH".
// The list is common first names in Germany (assumption, not from a source); a rare first name
// is missing, then the line stays out (no name rather than a wrong one). Extended in #494 after
// four of five names in a second sample of stored ads were missing. Left out on purpose because
// they are also ordinary words, places or company words: August, Rosa, Otto, Wolf, Falk, Meta, Hagen.
const FIRST_NAMES = new Set((
  'aaron achim adam adrian ahmet albert alex alexa alexander alexandra alfred ali alina alois ' +
  'amelie amir ana anastasia andre andrea andreas andrej andré andy anett angela angelika anja ' +
  'anke ann anna anne annett annette annika antje anton antonia ariane armin arne arnold arthur ' +
  'artur astrid axel barbara bastian beate beatrice beatrix benedict benedikt benjamin benno benny ' +
  'bernd bernhard berta bettina bianca birgit bjoern björn bodo boris brigitte britta bruno burak ' +
  'bärbel can carina carl carla carmen carola carolin caroline carsten cathrin catrin celine cem ' +
  'charlotte chiara christa christel christian christiane christin christina christine christof ' +
  'christoph christopher cindy claire clara claudia claus clemens conny conrad constanze corinna ' +
  'cornelia cornelius dagmar damian dana daniel daniela danijel dario darko david denis denise ' +
  'deniz dennis detlef diana dieter dietmar dirk dominik doreen doris dorothea dustin dörte ' +
  'eckhard edda edgar edin edith eduard edwin egon elena elfriede elias elif elisa elisabeth elke ' +
  'ella ellen elmar elvira emil emilia emily emine emir emma enrico erhard eric erich erik erika ' +
  'ernst erwin esra esther eugen eva eveline evelyn ewald fabian falko fatih fatma felix ferdinand ' +
  'finn fiona florian frank franz franziska frauke fred frederic frederik frederike frieda ' +
  'friederike friedhelm friedrich fritz gabi gabriel gabriele georg gerald gerd gerda gerhard ' +
  'gerlinde gernot gero gerrit gertrud gesa gina gisela goran gottfried gregor greta grit gudrun ' +
  'guido gunnar günter günther hakan hanna hannah hannelore hannes hans harald hartmut hasan ' +
  'hedwig heidi heidrun heike heiko heiner heinrich heinz helena helene helga helge helmut hendrik ' +
  'henning henri henriette henrik henrike henry herbert hermann hilde hilmar holger horst hubert ' +
  'hugo hüseyin ibrahim ida igor ilka ilona ilse imke ina ines inga inge ingo ingolf ingrid insa ' +
  'irene irina iris irmgard isabel isabell isabella isabelle ivan ivana ivo jacqueline jakob jan ' +
  'jana janina janine janis jannik jannis jaqueline jasmin jasmina jeanette jeannette jennifer ' +
  'jenny jens jeremy jessica jo joachim jochen joerg johann johanna johannes jonas jonathan josef ' +
  'josefine josephine joshua judith jule julia julian juliana juliane justin jutta jörg jörn ' +
  'jürgen kai kaja karen karin karl karla karola karolina karsten katarina katharina kathi ' +
  'kathleen kathrin kati katja katrin kemal kerstin kevin kilian kim kira kirsten klara klaus knut ' +
  'konrad kornelia kristin kristina kurt lara larissa lars laura lea lena leni lennart leo leon ' +
  'leonard leonhard leonie leonore levin liane lilli lilly lina linda linus lisa lore lorenz ' +
  'lothar lotte louis luca lucas lucia lucie ludwig luis luisa luise lukas lutz lydia madeleine ' +
  'madita madlen magdalena maik maike maja malte mandy manfred manja manuel manuela mara marc ' +
  'marcel marcell marco marcus mareike marek maren margarete margit margot maria marianne marie ' +
  'marina mario marion marit marita marius mark marko markus marleen marlen marlene marlies marta ' +
  'martha martin martina marvin mathias mathilde mats matteo matthias maurice max maximilian ' +
  'mechthild mehmet meike melanie melina melissa merle merve mia michael michaela michelle milena ' +
  'mirco miriam mirjam mirko mohamed mona monika monique moritz murat mustafa nadin nadine nadja ' +
  'nancy natalia natalie natascha nathalie nele nelly nick nico nicola nicolas nicole niklas niko ' +
  'nikola nikolai nikolaus nils nina noah noemi nora norbert olaf olga oliver oskar ozan pamela ' +
  'pascal patricia patrick paul paula pauline peggy peter petra philip philipp phillip pia piotr ' +
  'rafael raimund rainer ralf ralph ramona raphael rebecca rebekka regina reiner reinhard reinhold ' +
  'renata renate rene rené ricarda richard rico rike rita robby robert robin roland rolf roman ' +
  'romy ronald ronja ronny rosemarie roswitha ruben rudolf ruth rüdiger sabine sabrina samuel ' +
  'sandra sandy sara sarah sascha saskia sebastian selin selina serkan sibel sibylle siegfried ' +
  'sigrid silja silke silvana silvia silvio simon simone sina sofia solveig sonja sophia sophie ' +
  'stefan stefani stefanie stefano steffan steffen steffi stephan stephanie steven susann susanna ' +
  'susanne svea sven svenja svetlana swantje swen sybille sylvia sönke tabea tamara tanja tatjana ' +
  'teresa thea theo theresa therese thilo thomas thore thorsten til till tilo tim timo tina tobias ' +
  'tom tomislav toni tony torben torsten udo ulf uli ulla ulrich ulrike ursula uta ute uwe ' +
  'valentin valentina valerie vanessa veit vera verena veronika viktor viktoria vincent vivian ' +
  'vivien volker walter waltraud werner wiebke wilhelm willi wilma winfried wolfgang wolfram xaver ' +
  'yannick yannik yasemin yusuf yvonne zeynep zoe '
).trim().split(' '));
function isCompanyLine(name, company) {
  const comp = cleanText(company).toLowerCase();
  const tokens = cleanText(name).toLowerCase().split(' ').filter((t) => t.length > 2);
  if (!comp || !tokens.length || !tokens.every((t) => comp.includes(t))) return false;
  if (/^(Frau|Herrn?)\\s/.test(cleanText(name))) return false;
  // The line is the whole company name without the legal form ("Peter Lustig" for "Peter Lustig
  // GmbH"): owner or company line cannot be told apart, so no name (Graphify, PR #481).
  const LEGAL = new RegExp('^(?:' + LEGAL_WORDS.source.replace(/^\\\\b\\(|\\)\\\\b$/g, '') + ')$');
  const compWords = comp.split(/[^a-zäöüß0-9]+/).filter((t) => t && !LEGAL.test(t));
  const nameWords = cleanText(name).toLowerCase().split(/[^a-zäöüß0-9]+/).filter(Boolean);
  if (nameWords.every((t) => compWords.includes(t)) && compWords.every((t) => nameWords.includes(t))) return true;
  return !looksLikePersonName(name);
}

// First and last name, first one a common first name: "Michael Krüschet", "Anna von Test".
// Not "Thomas Schmidt Elektro" (a third word) and not "Testbau Muster" (Graphify, PR #481).
function looksLikePersonName(name) {
  const words = cleanText(name).split(' ').filter((t) => !new RegExp('^' + PERSON_TITLE + '$').test(t));
  const core = words.filter((t) => !PARTICLE_WORD.test(t));
  // A double first name counts by its first part ("Hans-Peter").
  return core.length === 2 && FIRST_NAMES.has(core[0].toLowerCase().split('-')[0]);
}

// True when a phone number or e-mail address stands in the line at index at or in the lines after it.
function contactDataNear(plain, at) {
  const start = plain.lastIndexOf('\\n', at) + 1;
  return PHONE_OR_MAIL.test(plain.slice(start).split('\\n').slice(0, CONTACT_LOOKAHEAD_LINES).join('\\n'));
}

// Contact person printed in the ad text, '' when none is recognised. company (optional) keeps the
// company line of an address block from being read as a person.
// A last word that the text continues with "-Str." or " Straße" belongs to the address, not the
// name: "Petra Muster Hans-Sachs-Str. 7" gives "Petra Muster" (#494, sample 2026-12-18).
function contactInText(text, company) {
  const name = contactInTextRaw(text, company);
  const parts = name.split(' ');
  if (parts.length < 3) return name;
  // Only the name itself followed by the street counts, not the same word elsewhere in the ad (Graphify, PR #548).
  // The last word goes only when every place with the full name is followed by the street: a street
  // named like the contact elsewhere in the ad keeps the name (Graphify, PR #548, second round).
  const escaped = parts.map((p) => p.replace(/[.*+?^\${}()|[\\]\\\\]/g, '\\\\$&')).join('\\\\s+');
  const plain = contactLines(text).join('\\n');
  const at = new RegExp('(?<![A-Za-zÄÖÜäöüß])' + escaped + '(?![A-Za-zÄÖÜäöüß])', 'g');
  const street = /^(?:-|[ \\t])(?:Str\\.|Straße|Strasse)(?![A-Za-zÄÖÜäöüß])/;
  const places = [...plain.matchAll(at)];
  const allStreet = places.length > 0 && places.every((m) => street.test(plain.slice(m.index + m[0].length)));
  // Same rule as cleanContactName: leading common first names and one surname stay ("Herr Anna Muster Str. 5"
  // keeps "Muster"); only a word after them goes with the street (Graphify, PR #548, fifth round).
  const core = parts.filter((t) => !/^(Frau|Herr)$/.test(t) && !new RegExp('^' + PERSON_TITLE + '$').test(t) && !PARTICLE_WORD.test(t));
  let firsts = 0;
  while (firsts < core.length && FIRST_NAMES.has(core[firsts].toLowerCase().split('-')[0])) firsts += 1;
  const beyondName = core.length > Math.max(1, firsts + 1);
  return allStreet && beyondName ? parts.slice(0, -1).join(' ') : name;
}

function contactInTextRaw(text, company) {
  const lines = contactLines(text);
  const plain = lines.join('\\n');
  // Every candidate is checked; a rejected one does not hide a later one (Graphify, PR #280).
  for (const c of plain.matchAll(CONTACT_AFTER_LABEL)) {
    const name = trimContactName(c[3], false);
    if (!name) continue;
    const sameSentence = /^[\\s:–-]*$/.test(c[2]) || !/\\n|[.?!](?:\\s|$)/.test(c[2]);
    const before = plain.slice(plain.lastIndexOf('\\n', c.index) + 1, c.index);
    const heading = c[1] === 'Kontakt' && /^(?:(?:Ihre?|Deine?|Unsere?)\\s+)?$/i.test(before) && /^\\s*:?\\s*\\n/.test(c[2]);
    const sure = STRONG_LABEL_ONLY.test(c[1]) || sameSentence || heading;
    if (sure || contactDataNear(plain, c.index + c[1].length + c[2].length)) return name;
  }
  for (const c of plain.matchAll(CONTACT_BEFORE_PHONE)) {
    const name = trimContactName(c[1], false);
    if (name) return name;
  }
  for (const re of [CONTACT_TURN_TO, CONTACT_CALL_AT, CONTACT_LABEL_THEN_PHONE]) {
    const m = plain.match(re);
    const name = m ? trimContactName(m[1], true) : '';
    if (name && !isCompanyLine(name, company)) return name;
  }
  for (let i = 0; i < lines.length; i += 1) {
    const inline = lines[i].match(CONTACT_INLINE_BARE);
    const below = !inline && CONTACT_LABEL_LINE.test(lines[i]) && lines[i + 1] ? lines[i + 1].match(BARE_NAME_LINE) : null;
    const hit = inline || below;
    const name = hit ? trimContactName(hit[1], true) : '';
    if (!name || isCompanyLine(name, company)) continue;
    if (PHONE_OR_MAIL.test(lines.slice(i, i + CONTACT_LOOKAHEAD_LINES).join('\\n'))) return name;
  }
  for (let i = 0; i < lines.length; i += 1) {
    if (!APPLY_TO_LINE.test(lines[i])) continue;
    if (!PHONE_OR_MAIL.test(lines.slice(i + 1, i + 1 + CONTACT_LOOKAHEAD_LINES).join('\\n'))) continue;
    for (const line of lines.slice(i + 1, i + 3)) {
      const saluted = line.match(SALUTED_NAME_LINE);
      const bare = saluted ? null : line.match(BARE_NAME_LINE);
      // Without a salutation the name must look like a person: the address block often holds the
      // company line, also when the company name is not known (Graphify, PR #481).
      const bareName = bare ? trimContactName(bare[1], true) : '';
      const name = saluted ? trimContactName(saluted[1], false) : looksLikePersonName(bareName) ? bareName : '';
      if (name && !isCompanyLine(name, company)) return name;
    }
  }
  for (const re of [CONTACT_IS, CONTACT_AVAILABLE, CONTACT_PERSON_UNDER]) {
    for (const m of plain.matchAll(re)) {
      const name = personIn(m[1]);
      if (name && !isCompanyLine(name, company)) return name;
    }
  }
  for (let i = 0; i < lines.length; i += 1) {
    if (!STRONG_LABEL_END.test(lines[i])) continue;
    for (let j = i + 1; j < lines.length && j <= i + CONTACT_FAR_LINES; j += 1) {
      const only = lines[j].match(ONLY_NAME_LINE);
      const name = only ? personIn(only[1]) : '';
      if (!name || isCompanyLine(name, company)) continue;
      if (PHONE_OR_MAIL.test(lines.slice(j + 1, j + 1 + CONTACT_DATA_BELOW_LINES).join('\\n'))) return name;
    }
  }
  return '';
}

// The person in a candidate of the forms 6) and 7): first and last name, the first one a common
// first name. Only words that name a role may stand before the name and are skipped
// ("Personalleiterin Anna Muster"); any other word before it makes the candidate a company or a
// place ("Edeka Michael Muster", "Haus Anna Katharina"). No person: a candidate with a street word
// or a digit ("Konrad Adenauer Platz" - cleanContactName would leave the name of the street) and
// a "surname" that is a trade word ("Hans Bau") (Graphify, PR #497).
function personIn(raw) {
  const tokens = cleanText(raw).split(' ');
  if (cleanContactName(raw).split(' ').length !== tokens.length) return '';
  let i = 0;
  while (i < tokens.length - 2 && ROLE_BEFORE_NAME.test(tokens[i])) i += 1;
  const name = trimContactName(tokens.slice(i).join(' '), true);
  if (!name || !looksLikePersonName(name)) return '';
  return TRADE_WORD.test(name.split(' ').pop()) ? '' : name;
}

// Largest number of employees the ad text states, or null. A hint for a human, never a fact:
// the number can describe the group the company belongs to (which ADR-0014 excludes as well).
function sizeInText(text) {
  const t = String(text == null ? '' : text);
  let max = null;
  let m;
  SIZE_IN_TEXT.lastIndex = 0;
  while ((m = SIZE_IN_TEXT.exec(t))) {
    const before = t.slice(Math.max(0, m.index - 60), m.index + 1);
    if (SIZE_OF_OTHERS.test(before) || SIZE_IS_YEAR.test(before)) continue;
    const n = Number(m[1].replace(/\\D/g, ''));
    if (Number.isFinite(n) && (max === null || n > max)) max = n;
  }
  return max;
}

// Returns an object in the shape normalizePosting() reads.
function mapApifyItem(source, o) {
  const it = o || {};
  if (source === 'stellenanzeigen') {
    const text = stripHtml(it.description_full || it.description_md || it.description_html || '');
    const name = [it.contact_salutation, it.contact_firstname, it.contact_lastname].map(cleanText).filter(Boolean).join(' ');
    return {
      id: it.id, url: it.source_url || it.job_url, title: it.title, company: it.company || it.company_name,
      description: text, location: it.work_address || it.location, city: it.location,
      datePosted: it.posted_at || it.posted_at_datetime,
      contact_name: cleanContactName(name) || contactInText(text, it.company || it.company_name), contact_role: it.contact_position,
      contact_phone: it.contact_phone || phonesInText(it.contact_raw || text)[0] || '',
      contact_email: it.contact_email, companyUrl: it.company_url,
    };
  }
  if (source === 'stepstone') {
    const c = it.company || {};
    const loc = it.location || {};
    const text = stripHtml((it.textSections || []).map((s) => (s && s.content) || '').join('\\n'));
    return {
      id: it.id != null ? String(it.id) : '', url: it.url, title: it.title, company: c.name,
      description: text, city: loc.location, postalCode: loc.postCode, location: loc.addressText,
      datePosted: it.datePosted, company_size: c.employees,
      contact_name: contactInText(text, c.name), contact_phone: phonesInText(text)[0] || '',
      companyUrl: c.website, company_address: c.address,
    };
  }
  if (source === 'indeed') {
    const text = stripHtml(it.descriptionHTML || it.description || '');
    return {
      id: it.id, url: it.url, title: it.positionName, company: it.company,
      description: text, location: it.location,
      // postedAt is relative text ("vor 3 Tagen") → not mapped; published_at stays empty.
      contact_name: contactInText(text, it.company), contact_phone: phonesInText(text)[0] || '',
    };
  }
  return {};
}

// ---- #253: TheirStack as provider (ADR-0030) ----
// The source of a posting is the portal the ad was found on, never "theirstack": the agent names
// the portal, the provider stays internal (owner decision 2026-12-09). Field meanings as documented
// by TheirStack (webhook job.new, read 2026-12-10): source_url = the URL TheirStack read the ad
// from, url = URL of the job post, final_url = the ad on the company's career page.
// #306 (owner decision 2026-12-10): when TheirStack read the ad on a site that is no permitted portal
// (an aggregator, or any other site) but the job post itself stands on a permitted portal, the ad
// counts for that portal and its URL there is stored: what decides is where the ad stands, not
// what kind of site it was found on. A permitted portal in source_url always wins.

// TheirStack often reports too few employees; a number below this counts as unknown (owner
// decision 2026-12-10). Only "above SIZE_MAX" excludes. Size hints from other sources keep 10–249.
const THEIRSTACK_SIZE_TRUSTED_FROM = 10;
const HIRING_TEAM_TEXT_MAX = 5000;
const FUNDORT_PORTALS = [
  ['indeed', /(^|\\.)indeed\\.[a-z]{2,3}(\\.[a-z]{2})?$/],
  ['stepstone', /(^|\\.)stepstone\\.[a-z]{2,3}$/],
  ['stellenanzeigen', /(^|\\.)stellenanzeigen\\.de$/],
  ['linkedin', /(^|\\.)linkedin\\.com$/],
];

function urlHost(url) {
  const m = cleanText(url).toLowerCase().match(/^(?:[a-z]+:\\/\\/)?(?:www\\.)?([a-z0-9.-]+\\.[a-z]{2,})(?:[:/?#]|$)/);
  return m ? m[1] : '';
}

// { host, portal }: portal is an id from FUNDORT_PORTALS or '' when the host is not a known portal.
function portalOfUrl(url) {
  const host = urlHost(url);
  const hit = host ? FUNDORT_PORTALS.find(([, re]) => re.test(host)) : null;
  return { host, portal: hit ? hit[0] : '' };
}

// One line per person: name – role – LinkedIn URL. Stored for comparison only (owner decision
// 2026-12-10); never a contact for the call (ADR-0014 F1).
function hiringTeamText(team) {
  return (Array.isArray(team) ? team : []).map((m) => {
    const x = m || {};
    return [x.full_name || x.first_name, x.role, x.linkedin_url].map(cleanText).filter(Boolean).join(' – ');
  }).filter(Boolean).join('\\n').slice(0, HIRING_TEAM_TEXT_MAX);
}

// #306 (owner decision 2026-12-22): the ad's own address at the company (career page or application system),
// kept next to the portal URL. final_url first (the company's page), else url. Empty when there is none:
// no http(s) address, the stored portal URL itself, another job portal, or a page of the provider.
const ORIGINAL_URL_MAX = 2000;
function originalUrl(item, storedUrl) {
  const fits = (u) => /^https?:\\/\\//i.test(u) && u.length <= ORIGINAL_URL_MAX && u !== cleanText(storedUrl)
    && !!urlHost(u) && !SHARED_DOMAIN_NAMES.test(urlHost(u)) && !/(^|\\.)theirstack\\.com$/.test(urlHost(u));
  return [item.final_url, item.url].map(cleanText).find(fits) || '';
}

// o: one TheirStack job record. opts: { allowedSources } = the campaign's permitted portals (optional).
// Returns { source, item, errors, extra }: item has the shape normalizePosting() reads, source goes
// into its ctx. An unknown portal leaves source empty, so normalizePosting reports source_not_permitted.
function mapTheirStackItem(o, opts) {
  const it = o || {};
  const co = it.company_object || {};
  const found = portalOfUrl(it.source_url || it.url);
  const post = portalOfUrl(it.url);
  // The job post's own portal counts only when the place it was found is not a permitted portal.
  const viaPost = !SOURCES.includes(found.portal) && SOURCES.includes(post.portal);
  const portal = viaPost ? post.portal : found.portal;
  const adUrl = viaPost ? it.url : (it.source_url || it.url);
  const errors = [];
  // LinkedIn ads stay out (ADR-0015), whichever of the two URLs points there.
  const linkedin = [it.source_url, it.url].some((u) => portalOfUrl(u).portal === 'linkedin');
  if (linkedin) errors.push('linkedin_excluded');
  const source = !linkedin && SOURCES.includes(portal) ? portal : '';
  const allowed = opts && opts.allowedSources;
  if (source && Array.isArray(allowed) && !allowed.includes(source)) errors.push('fundort_not_allowed');
  const text = stripHtml(it.description || '');
  const employees = typeof co.employee_count === 'number' ? co.employee_count : null;
  const sizeHint = employees !== null && employees >= THEIRSTACK_SIZE_TRUSTED_FROM ? String(employees) : '';
  const count30 = typeof co.num_jobs_last_30_days === 'number' ? co.num_jobs_last_30_days : null;
  const exclusions = [];
  if (co.is_recruiting_agency === true) exclusions.push('personaldienstleister');
  if (count30 !== null && count30 > MAX_POSTINGS_PER_COMPANY) exclusions.push('zu_viele_anzeigen');
  const domain = it.company_domain || co.domain || '';
  return {
    source,
    item: {
      // "ts-" keeps the key apart from ids the portal's own scraper would deliver.
      id: it.id != null ? 'ts-' + it.id : '', url: adUrl, title: it.job_title,
      company: co.name || it.company, description: text,
      city: it.location, postalCode: it.postal_code, location: it.long_location || it.location,
      datePosted: it.date_posted,
      // Phone, e-mail and contact person only from the ad text (ADR-0014 F1); hiring_team is never used here.
      contact_name: contactInText(text, co.name || it.company), contact_phone: phonesInText(text)[0] || '',
      contact_email: contactEmailInText(text),
      companyUrl: domain, company_url_source: domain ? 'theirstack' : '',
      company_size: sizeHint,
    },
    errors,
    extra: {
      provider: 'theirstack', theirstack_id: it.id != null ? it.id : null, fundort_host: found.host,
      url: cleanText(it.url), final_url: cleanText(it.final_url), original_url: originalUrl(it, adUrl),
      online: !it.closed_at, closed_at: it.closed_at || '',
      employee_count: employees, size_source: sizeHint ? 'theirstack' : '',
      posting_count_30d: count30, exclusions,
      hiring_team_text: hiringTeamText(it.hiring_team),
    },
  };
}

// ---- Lead creation from Firmen + Stellenanzeigen (OPEN_ITEMS backlog, ADR-0015) ----
// Input rows are flat Airtable records (field names as in airtable/schema.json).
// Never sets Wählbar on: a lead becomes dialable only when a human ticks it (and it is eligible).
// Existing leads: only lead-intelligence fields and the campaign (#215) are updated; Status, Wählbar, DNC, call data stay untouched.
// Exception (#639): an excluded company that asked for a call gets Wählbar off and a note for a human.
// Exception since #501: a new ad restarts a finished lead (see "Wiederansprache" below).
// New leads: created only for eligible / needs_review companies (blocked companies create no lead).

const LEAD_BUILD_VERSION = '2026-12-10.1';

// ---- #215: each lead belongs to exactly one campaign (ADR-0028, decision 6) ----
// A campaign can take new leads when it is Aktiv (Test only for test data), has started and has not
// ended, and has at least one active Lead-Regel that fits the company's postings. Fit today means:
// Quellen (empty = all) contains a source of an online posting, and the newest posting's age is inside
// "Anzeige Alter von/bis Tage". Since #216 the rule's size range, max postings per company and extra
// exclusions decide the fit too (ruleParams); since #215 also "Anrufbar Tage nach Abruf".
// The lowest Priorität wins (1 = first; empty = last), then the Kampagnen-ID. A lead that already has
// a campaign moves whenever another one wins by priority (owner decision 2026-12-22, see campaignMove).
const CAMPAIGN_ASSIGN_VERSION = '2026-12-22.1';

function campaignOpen(c, test, today) {
  const day = (v) => String(v || '').slice(0, 10);
  return !!c && (c['Status'] === 'Aktiv' || (test && c['Status'] === 'Test'))
    && !!day(c['Start']) && day(c['Start']) <= today && (!day(c['Ende']) || day(c['Ende']) >= today);
}

// inProgress: see evaluateEligibility; only for the rule of the campaign a lead already has.
function ruleFits(rule, postings, now, company, inProgress) {
  if (!rule || rule['Aktiv'] !== true) return false;
  const rp = ruleParams(rule);
  const c = company || {};
  // extra exclusions decide the fit too, so the next campaign can take the company (Graphify, #275)
  if (blocklistHit(c.name, rp.extraExclusions)) return false;
  if ((c.posting_count != null ? c.posting_count : postings.length) > rp.maxPostings) return false;
  const size = parseSize(c.size_hint);
  if (size && (size.max < rp.sizeMin || size.min > rp.sizeMax)) return false;
  const live = postings.filter((p) => p.online);
  const sources = arr(rule['Quellen']).map((x) => cleanText(x).toLowerCase()).filter(Boolean);
  if (sources.length && !live.some((p) => sources.includes(p.source))) return false;
  // #215: a rule with "Anrufbar Tage nach Abruf" takes no company whose ads were last seen longer ago,
  // and measures the ad's age on the day it was last seen instead of today
  if (rp.callableDays !== null) {
    const seen = postings.map((p) => p.last_seen_at || p.fetched_at || '').filter(Boolean).sort().pop();
    const since = seen ? daysBetween(seen, now) : null;
    if (since === null || since > rp.callableDays) return false;
  }
  // same values as the eligibility gate (ruleParams): empty "bis" = 30 days (Graphify, #275)
  const from = rp.minAgeDays;
  // #215: age unknown under a minimum age: the rule takes the company, the gate sends it to a human
  if (adAgeNeedsHuman(rp, postings)) return true;
  const age = adAge(postings, now, rp.callableDays !== null);
  if (age === null) return false;
  return (from === null || age >= from) && !tooOld(rp, postings, now, inProgress === true);
}

// Active rules of one campaign, stable order (rule name, then id).
function rulesOf(rules, campaignId) {
  return (rules || []).filter((r) => r && r['Aktiv'] === true && arr(r['Kampagne']).includes(campaignId))
    .sort((a, b) => cleanText(a['Regel']).localeCompare(cleanText(b['Regel'])) || String(a.id).localeCompare(String(b.id)));
}

// campaigns, rules: flat Airtable rows (Kampagnen, Lead-Regeln). company: { size_hint, posting_count }.
// Returns { id, rule } of the winning campaign and its first fitting rule, or { id: '', rule: null }.
function pickCampaign(campaigns, rules, postings, test, now, company) {
  const today = String(now).slice(0, 10);
  const hits = [];
  for (const c of campaigns || []) {
    if (!campaignOpen(c, test, today)) continue;
    const rule = rulesOf(rules, c.id).find((r) => ruleFits(r, postings, now, company));
    if (rule) hits.push({ c: c, rule: rule });
  }
  const prio = (c) => (typeof c['Priorität'] === 'number' ? c['Priorität'] : Infinity);
  hits.sort((a, b) => prio(a.c) - prio(b.c) || cleanText(a.c['Kampagnen-ID']).localeCompare(cleanText(b.c['Kampagnen-ID'])));
  return hits.length ? { id: hits[0].c.id, rule: hits[0].rule } : { id: '', rule: null };
}

// Rule for a lead that already has a campaign: first fitting active rule, else the first active one.
function ruleForCampaign(rules, campaignId, postings, now, company, inProgress) {
  const own = rulesOf(rules, campaignId);
  return own.find((r) => ruleFits(r, postings, now, company, inProgress)) || own[0] || null;
}

// ---- #215: moving to another campaign, dropping out (owner decisions 2026-12-22, 13:28) ----
// "Jederzeit nach Priorität": also with an open offer or an agreed callback; dates, offers and status stay.
// Not decided, so the careful choice (assumptions, see README):
// - PURCHASE_STATUS: a lead whose purchase is being handled keeps its campaign.
// - leadInProgress: an agreed callback, second call or open offer is not dropped because the ad grew older.
const PURCHASE_STATUS = ['payment_pending', 'paid', 'onboarding_pending'];
const PROGRESS_STATUS = ['second_call_scheduled', 'proposal_pending', 'negotiating', 'verbally_closed'].concat(PURCHASE_STATUS);
const ELIGIBILITY_RANK = { blocked: 0, needs_review: 1, eligible: 2 };

// A call is running or about to start: the dispatcher or an inbound call holds the lead.
function leadReserved(lead, now) {
  const until = ms((lead || {})['Reserviert bis']);
  return until !== null && until > ms(now);
}

function leadInProgress(lead, now) {
  const l = lead || {};
  return PROGRESS_STATUS.includes(cleanText(l['Status'])) || leadReserved(l, now)
    || (cleanText(l['Nächster Schritt']) === 'callback_agreed' && ms(l['Rückruf am']) !== null);
}

// The campaign that wins by priority over the one the lead has, as { id, rule }, or null. Equal priority is no
// reason to leave a campaign that still runs and fits; for a lead in progress it also fits with an ad grown older.
function campaignMove(campaigns, rules, currentId, postings, test, now, company, inProgress) {
  const best = pickCampaign(campaigns, rules, postings, test, now, company);
  if (!best.id || best.id === currentId) return null;
  const current = (campaigns || []).find((c) => c.id === currentId);
  const target = campaigns.find((c) => c.id === best.id);
  const prio = (c) => (typeof c['Priorität'] === 'number' ? c['Priorität'] : Infinity);
  const stays = campaignOpen(current, test, String(now).slice(0, 10)) && prio(current) <= prio(target)
    && rulesOf(rules, currentId).some((r) => ruleFits(r, postings, now, company, inProgress));
  return stays ? null : best;
}

// #639: the caller asked for this call (set by Agent-Tools). Holds until the agreed call has had an outcome of its own.
const INBOUND_REQUESTED = 'inbound_requested';
// Reasons that say "we do not sell to this company", not "this ad does not fit"
const COMPANY_EXCLUDED = /^(excluded_|size_out_of_range$)/;
function inboundRequested(lead) {
  return String(lead['Eligibility Gründe'] || '').split('\\n').map(cleanText).includes(INBOUND_REQUESTED)
    && (cleanText(lead['Nächster Schritt']) === 'second_appointment_booked' || (cleanText(lead['Nächster Schritt']) === 'callback_agreed' && ms(lead['Rückruf am']) !== null));
}

function arr(v) { return Array.isArray(v) ? v : (v == null || v === '' ? [] : [v]); }

// ---- #501: Wiederansprache (decision Denis 2026-12-17, #500 option B; E1 in #503) ----
// A new ad of a known company restarts its lead, unless the company or the lead is DNC.
// - New ad: a regular ad (no training ad, #320) that is online and whose record in Airtable was
//   created (createdTime) after all of: opts.reapproachFrom, the lead's last dial attempt, the day the
//   lead was created, and every ad already linked to the lead. Without opts.reapproachFrom, or without
//   a creation time on the ad, nothing counts as new (fail-closed). That is what keeps the first run
//   after this change from restarting leads for ads that were imported long ago.
// - Finished lead: closed_lost, no_fit ("kein Interesse" does not block, only DNC does), fulfilled
//   (a customer whose order is done) or inactive (attempts used up, ADR-0016); also new/reached with
//   all dial attempts used up (opts.maxAttempts) and no callback ahead. Every other lead is running: nothing is reset, the new
//   ads are only linked to it, so they never count as new again.
//   Exception (#629): a lead emptied by the deletion period (leadEmptied) counts as finished.
// - Restart: the campaign is picked again by priority from the new ads alone (age and source of the
//   new ad decide, ADR-0028 decision 6); without a fitting campaign, or when the company is blocked
//   as a new lead would be, nothing happens and the ads stay new for a later run. Several new ads in
//   one run are one restart. Eligibility and signals of the restart come from the new ads alone;
//   older ads of the company do not block it. Also one restart when two Firma records match the same lead (their ads count
//   together, and DNC at one of them blocks). The lead is judged like a new one and goes back to a human: Status new,
//   Wählbar off, attempts 0, the old review decision cleared. Calls stay as history (table Anrufe,
//   Letzter Versuch), and so do the ads linked before (behind the new ones).
//   'Neuanlauf am' records the time: the deletion period (loeschfrist.ts) starts anew from there (#629).
// inactive: Agent-Tools sets it when the attempts are used up (ADR-0016)
const REAPPROACH_FINISHED = ['closed_lost', 'no_fit', 'fulfilled', 'inactive'];
const REAPPROACH_EXHAUSTED = ['new', 'reached'];

function ms(v) {
  const t = Date.parse(v || '');
  return Number.isFinite(t) ? t : null;
}

// postings: postingFromRow rows of the company. Returns the new ads, latest created first.
function reapproachAds(lead, postings, from) {
  // a date or a time stamp, nothing else (Config value typed by a human)
  const cut = /^\\d{4}-\\d{2}-\\d{2}(T|$)/.test(cleanText(from)) ? ms(cleanText(from)) : null;
  if (cut === null) return [];
  const l = lead || {};
  const linked = arr(l['Anzeige']);
  const seen = (postings || []).filter((p) => linked.includes(p.id)).map((p) => ms(p.created_at));
  const ref = Math.max(cut, ...[ms(l['Letzter Versuch']), ms(l['Erstellt am'])].concat(seen).filter((t) => t !== null));
  return (postings || [])
    .filter((p) => p.online && !linked.includes(p.id) && !trainingAdKind(p.title) && ms(p.created_at) !== null && ms(p.created_at) > ref)
    .sort((a, b) => ms(b.created_at) - ms(a.created_at) || String(a.id).localeCompare(String(b.id)));
}

// #629: the deletion period (#154, loeschfrist.ts) empties the contact data and leaves the status. Such a lead can
// never be called again, so it does not count as running. Not for the statuses the deletion never touches (KEEP there).
const REAPPROACH_EMPTIED = ['new', 'reached', 'qualified', 'proposal_pending', 'second_call_scheduled', 'negotiating'];
const DELETION_MONTHS_DEFAULT = 60;
const LONGEST_APPOINTMENT_DAYS = 60; // schedule_second_call in agent-tools.ts: at most 60 days ahead

// Empty contact data alone proves nothing (a lead can start without any): the deletion period must have ended too,
// counted from the last contact, the import or the last restart, whichever is latest. months: Config
// loeschfrist_nicht_kunde_monate, same fallback as loeschfrist.ts.
function leadEmptied(lead, now, months) {
  if (!REAPPROACH_EMPTIED.includes(cleanText(lead['Status'])) || leadReserved(lead, now)) return false;
  if (['Telefon', 'Ansprechpartner', 'Rolle', 'E-Mail'].some((k) => cleanText(lead[k]))) return false;
  const times = [ms(lead['Letzter Versuch']), ms(lead['Erstellt am']), ms(lead['Neuanlauf am'])].filter((t) => t !== null);
  if (!times.length || ms(now) === null) return false;
  const start = Math.max(...times);
  // now minus the months, a missing day becomes the last one of the month, like minus({ months }) in loeschfrist.ts
  const cutoff = new Date(ms(now));
  const day = cutoff.getUTCDate();
  cutoff.setUTCDate(1);
  cutoff.setUTCMonth(cutoff.getUTCMonth() - (Number.isInteger(months) && months >= 1 && months <= 120 ? months : DELETION_MONTHS_DEFAULT));
  cutoff.setUTCDate(Math.min(day, new Date(Date.UTC(cutoff.getUTCFullYear(), cutoff.getUTCMonth() + 1, 0)).getUTCDate()));
  return start <= cutoff.getTime() && start <= ms(now) - LONGEST_APPOINTMENT_DAYS * 86400000;
}

function leadFinished(lead, maxAttempts, now, deletionMonths) {
  const l = lead || {};
  const status = cleanText(l['Status']);
  if (REAPPROACH_FINISHED.includes(status)) return true;
  const used = l['Versuche'];
  const usedUp = REAPPROACH_EXHAUSTED.includes(status)
    && typeof maxAttempts === 'number' && maxAttempts >= 1 && typeof used === 'number' && used >= maxAttempts;
  if (!usedUp && !leadEmptied(l, now, deletionMonths)) return false;
  const callback = ms(l['Rückruf am']);
  return !(callback !== null && ms(now) !== null && callback > ms(now));
}

// #630: portals for 'Quelle Portal'. The agent opens with "the ad <Anzeigen-Titel> you saw on <Quelle Portal>",
// so only portals count where that very job is online, the ad's own first. Is it online nowhere,
// the ad's own portal is named: that is where it was seen.
function adPortals(ad, postings) {
  if (!ad) return '';
  const same = (postings || []).filter((p) => p !== ad && !!ad.title && p.title === ad.title);
  const live = [ad].concat(same).filter((p) => p.online);
  return [...new Set((live.length ? live : [ad]).map((p) => p.source).filter(Boolean))].join(', ');
}

function postingFromRow(r) {
  return {
    id: r.id, source: cleanText(r['Quelle']), title: cleanText(r['Titel']), source_url: cleanText(r['URL']),
    published_at: r['Veröffentlicht am'] || '', fetched_at: r['Abgerufen am'] || '', last_seen_at: r['Zuletzt gesehen'] || '',
    online: r['Online'] === true, language: cleanText(r['Sprache']), contact_name: cleanText(r['Kontakt Name']),
    contact_role: cleanText(r['Kontakt Rolle']), contact_phone: cleanText(r['Kontakt Telefon']), contact_email: cleanText(r['Kontakt E-Mail']),
    firm_ids: arr(r['Firma']), test: r['Testdaten'] === true,
    // #501: when Airtable created the record = when the ad was imported for the first time.
    // 'Abgerufen am' is no substitute: every later sighting overwrites it.
    created_at: r.createdTime || '',
    // #279: head count the ad text states (null when none); needs the field Anzeigentext in the read
    size_in_text: sizeInText(r['Anzeigentext']),
  };
}

// firmen, anzeigen, leads: flat Airtable rows with id.
// opts: { now (ISO), shortageTerms, blocklist, campaigns, leadRules } (campaigns/leadRules: #215; missing = no campaign)
//       deletionMonths: Config loeschfrist_nicht_kunde_monate (#629)
//       reapproachFrom (ISO), maxAttempts: #501, see "Wiederansprache"; without reapproachFrom no lead is restarted
// Returns { create: [fields], update: [{id, ...fields}], skipped: [{firma_id, name, reasons}] }
function buildLeadRows(firmen, anzeigen, leads, opts) {
  const now = opts && opts.now;
  if (!now) throw new Error('buildLeadRows: now fehlt');
  const postings = (anzeigen || []).map(postingFromRow);
  const ls = leads || [];
  const finished = (l) => leadFinished(l, opts && opts.maxAttempts, now, opts && opts.deletionMonths);
  const out = { create: [], update: [], skipped: [] };
  // #501: two Firma records can match the same lead (same name key). What this run already decided
  // for a lead counts for the next company: the restart row, the ad links, the numbers given out.
  const restarted = new Map();
  const pendingAds = new Map();
  const restartPhones = new Map();
  const createdPhones = new Set();
  // One update row per lead: a later company's fields go into the row the lead already has
  // (same result as writing both rows one after the other).
  const updates = new Map();
  const pushUpdate = (row) => {
    const prior = updates.get(row.id);
    if (prior) return Object.assign(prior, row);
    updates.set(row.id, row);
    out.update.push(row);
    return row;
  };
  // ---- #518: DNC holds for the company, not only for the one lead ----
  // A DNC entry is a lead with DNC (or status dnc) or a Firma with DNC. It blocks every company that
  // is linked to it or shares its real website domain or one of its phone numbers. The same name key
  // blocks too, unless both postal codes are known and differ (possible namesake -> a human decides).
  const firmList = firmen || [];
  const firmById = Object.create(null);
  firmList.forEach((x) => { if (x && x.id) firmById[x.id] = x; });
  const firmDomain = (x) => (cleanText(x['Website-Domain Quelle']) === 'email' ? '' : normDomain(x['Website-Domain']));
  const firmPhones = (x) => String(x['Telefone'] || '').split('\\n').map(normPhone).filter(Boolean);
  const dnc = { firmIds: new Set(), phones: new Set(), domains: new Set(), keyPlz: Object.create(null) };
  const dncKey = (k, plz) => { if (k) (dnc.keyPlz[k] = dnc.keyPlz[k] || []).push(plz || ''); };
  const dncFirm = (x) => {
    dnc.firmIds.add(x.id);
    firmPhones(x).forEach((n) => dnc.phones.add(n));
    if (firmDomain(x)) dnc.domains.add(firmDomain(x));
    dncKey(cleanText(x['Firmen-Schlüssel']), normPostalCode(x['PLZ']));
  };
  firmList.filter((x) => x && x['DNC'] === true).forEach(dncFirm);
  ls.filter((l) => l['DNC'] === true || cleanText(l['Status']) === 'dnc').forEach((l) => {
    const n = normPhone(l['Telefon']);
    if (n) dnc.phones.add(n);
    const linked = arr(l['Firma (Datensatz)']).map((id) => firmById[id]).filter(Boolean);
    linked.forEach(dncFirm);
    // the lead's own key: the postal code is only known through its company
    const lk = cleanText(l['Firmen-Schlüssel']);
    if (lk && !linked.some((x) => cleanText(x['Firmen-Schlüssel']) === lk)) dncKey(lk, '');
  });
  // Which lead a Firma record belongs to, and what is known about the company. Done for all records
  // first: two Firma records can match the same lead (same name key), and what is decided for that
  // lead must not depend on which of them comes first (#501).
  const matchFirm = (f) => {
    const allPs = postings.filter((p) => p.firm_ids.includes(f.id));
    const byLink = ls.find((l) => arr(l['Firma (Datensatz)']).includes(f.id));
    const key = cleanText(f['Firmen-Schlüssel']);
    const byKey = !byLink && key ? ls.filter((l) => cleanText(l['Firmen-Schlüssel']) === key) : [];
    const byNewest = (list) => list.slice().sort((a, b) => String(b.last_seen_at || b.fetched_at).localeCompare(String(a.last_seen_at || a.fetched_at)));
    // #515: only dialable numbers count for the lead's phone and for matching by phone.
    const phoneOf = (list) => { const w = list.find((p) => dialablePhone(p.contact_phone)); return w ? dialablePhone(w.contact_phone) : ''; };
    const firmPhone = String(f['Telefone'] || '').split('\\n').map(dialablePhone).find(Boolean) || '';
    // The match with existing leads uses all ads, as before #320: a lead found so far stays found.
    const matchPhone = phoneOf(byNewest(allPs)) || firmPhone;
    const samePhone = !byLink && !byKey.length && matchPhone ? ls.filter((l) => normPhone(l['Telefon']) === matchPhone) : [];
    // #518: a lead of another company (other Firma record or other name key) is not taken over just
    // because the number is the same; the lead stays where it is and this company goes to review.
    const ofOther = (l) => {
      const linked = arr(l['Firma (Datensatz)']);
      const lk = cleanText(l['Firmen-Schlüssel']);
      return (linked.length > 0 && !linked.includes(f.id)) || (!!lk && !!key && lk !== key);
    };
    const byPhone = samePhone.filter((l) => !ofOther(l));
    const phoneOfOther = samePhone.some(ofOther);
    const existing = byLink || (byKey.length === 1 ? byKey[0] : null) || (byPhone.length === 1 ? byPhone[0] : null);
    const ex = existing || {};
    const company = {
      name: cleanText(f['Name']), size_hint: cleanText(f['Größe']), legal_form: cleanText(f['Rechtsform']),
      exclusions: [...arr(f['Ausschlüsse']), ...detectExclusions(f['Name'], allPs.map((p) => p.title), opts && opts.blocklist)],
      match_status: cleanText(f['Abgleich']) || 'ok', posting_count: allPs.length,
      // all postings, also closed ones and training ads: the head count describes the company, like the exclusions above
      size_in_text: allPs.reduce((mx, p) => (typeof p.size_in_text === 'number' && p.size_in_text > mx ? p.size_in_text : mx), 0) || null,
    };
    // #518: DNC through the company, its domain, one of its numbers (also the numbers in its ads) or its name key
    const ownPhones = firmPhones(f).concat(allPs.map((p) => normPhone(p.contact_phone)).filter(Boolean));
    const plz = normPostalCode(f['PLZ']);
    const keyPlz = key ? dnc.keyPlz[key] : null;
    const namesake = !!keyPlz && !!plz && keyPlz.every((z) => z && z !== plz);
    company.dnc = f['DNC'] === true || dnc.firmIds.has(f.id) || (!!firmDomain(f) && dnc.domains.has(firmDomain(f)))
      || ownPhones.some((n) => dnc.phones.has(n)) || (!!keyPlz && !namesake);
    company.dnc_same_name = namesake;
    // Testdaten an Firma, Anzeige oder am Lead, der fest mit dieser Firma verknüpft ist (Graphify, PR #270).
    // Nicht bei Treffer nur über Telefon/Firmen-Schlüssel: sonst käme eine echte Firma in eine Test-Kampagne (PR #276).
    const test = f['Testdaten'] === true || allPs.some((p) => p.test) || (!!byLink && byLink['Testdaten'] === true);
    const regular = allPs.filter((p) => !trainingAdKind(p.title));
    return { firmId: f.id, test, regular, allPs, byLink, key, byKey, byNewest, phoneOf, firmPhone, matchPhone, ofOther, byPhone, phoneOfOther, existing, ex, company };
  };
  const matched = firmList.map(matchFirm);
  // Per lead: all ads of the Firma records that match it, and whether one of them is DNC.
  const groups = new Map();
  matched.forEach((m) => {
    if (!m.existing) return;
    const g = groups.get(m.existing.id) || { dnc: false, ps: [], firmIds: [], records: [] };
    g.dnc = g.dnc || m.company.dnc;
    g.firmIds.push(m.firmId);
    g.records.push(m);
    m.allPs.forEach((p) => { if (!g.ps.includes(p)) g.ps.push(p); });
    groups.set(m.existing.id, g);
  });
  const rules = opts && opts.leadRules;
  // asNew: judged like a new lead (#320: from the regular ads only). pick: campaign and rule.
  // ads (#501, restart): the new ads the restart is for. Signals and eligibility come from them alone:
  // an old ad (other language, source no longer permitted, long offline) says nothing about the new case.
  // What describes the company (exclusions, number of ads, size) still counts through \`company\`.
  const judge = (m, asNew, pick, ads) => {
    const { allPs, regular, byNewest, phoneOf, firmPhone, matchPhone, existing, ex, company } = m;
    const jps = asNew ? regular : allPs;
    const from = ads || jps;
    const jphone = asNew ? ((ads ? phoneOf(byNewest(ads)) : '') || phoneOf(byNewest(jps)) || firmPhone) : matchPhone;
    const jlead = existing && !asNew
      ? { phone_from_ad: jphone, status: cleanText(ex['Status']), next_step: cleanText(ex['Nächster Schritt']), dnc: ex['DNC'] === true }
      // restart: the number the lead already has counts too (it is kept, see below)
      : { phone_from_ad: jphone || (ads ? dialablePhone(ex['Telefon']) : ''), status: '', next_step: '', dnc: false };
    // #215: the rule decides how long after the last sighting an ad still counts as live
    const jsignals = extractSignals(from, { now, shortageTerms: (opts && opts.shortageTerms) || [], activeDays: ruleParams(pick.rule).callableDays });
    return { ps: jps, phone: jphone, signals: jsignals, elig: evaluateEligibility(jlead, company, ads || allPs, jsignals, { now, rule: pick.rule, keepTrainingAds: !asNew, inProgress: !!existing && !asNew && leadInProgress(ex, now) }) };
  };
  // #215: the campaign a lead moves to, or null. Every Firma record of the lead must lead to the same
  // campaign, so the result does not depend on their order.
  const moveOf = (m) => {
    const { ex, allPs, regular, test, company } = m;
    const current = arr(ex['Kampagne'])[0];
    const busy = leadInProgress(ex, now);
    const winner = (ps) => campaignMove(opts && opts.campaigns, rules, current, ps, test, now, company, busy);
    const to = winner(allPs);
    // An existing lead is judged from all its ads (#320), but a training ad alone never moves it.
    const viaRegular = to ? winner(regular) : null;
    if (!viaRegular || viaRegular.id !== to.id) return null;
    // Never into a campaign where the lead is blocked, nor from callable into review.
    const rank = (rule) => ELIGIBILITY_RANK[applyReviewDecision(judge(m, false, { rule: rule }).elig, ex).status];
    const there = rank(to.rule);
    return there > 0 && there >= rank(ruleForCampaign(rules, current, allPs, now, company, busy)) ? to : null;
  };
  const moves = new Map();
  groups.forEach((g, id) => {
    const lead = g.records[0].existing;
    // DNC blocks in every campaign; a finished lead only comes back through the Wiederansprache (#501).
    if (!arr(lead['Kampagne'])[0] || g.dnc || lead['DNC'] === true || cleanText(lead['Status']) === 'dnc') return;
    if (finished(lead) || leadReserved(lead, now) || PURCHASE_STATUS.includes(cleanText(lead['Status']))) return;
    const to = g.records.map(moveOf);
    if (to.every((x) => x && x.id === to[0].id)) moves.set(id, to[0].id);
  });
  for (let fi = 0; fi < firmList.length; fi++) {
    const f = firmList[fi];
    const { test, regular, allPs, key, byKey, byNewest, ofOther, byPhone, phoneOfOther, existing, ex, company } = matched[fi];
    const group = existing ? groups.get(existing.id) : null;
    // #501: new ads of a known company. DNC at the company or the lead: nothing at all.
    // Also when another Firma record that matches the same lead is DNC.
    const leadDnc = ex['DNC'] === true || cleanText(ex['Status']) === 'dnc' || (!!group && group.dnc);
    // The new ads of all Firma records of this lead count together: one restart, no ad left out.
    const newAds = existing && !company.dnc && !leadDnc ? reapproachAds(existing, group.ps, opts && opts.reapproachFrom) : [];
    // The lead was restarted for another company in this run: one restart; these ads join it.
    const before = existing ? restarted.get(existing.id) : null;
    if (before) {
      // behind the new ads of the restart, before the ads the lead had already
      const had = arr(before['Anzeige']);
      const old = pendingAds.get(existing.id) || arr(existing['Anzeige']);
      const add = newAds.map((p) => p.id).filter((id) => !had.includes(id));
      before['Anzeige'] = had.filter((id) => !old.includes(id)).concat(add, had.filter((id) => old.includes(id)));
      // the ad the lead was created for (same title), as below: only where the lead had no link at all
      const t = cleanText(existing['Anzeigen-Titel']);
      const first = !old.length && t ? byNewest(allPs).find((p) => p.title === t && !newAds.includes(p)) : null;
      if (first && !before['Anzeige'].includes(first.id)) { before['Anzeige'].push(first.id); pendingAds.set(existing.id, [first.id]); }
      continue;
    }
    const linkedAds = existing ? (pendingAds.get(existing.id) || arr(existing['Anzeige'])) : [];
    let restart = null;
    // One record starts the restart and is judged from its own ads: the one the newest new ad belongs
    // to (the smallest id if it belongs to several). Which record comes first in the list does not matter.
    const starter = newAds.length ? group.firmIds.filter((id) => newAds[0].firm_ids.includes(id)).sort()[0] : null;
    if (starter === f.id && finished(existing)) {
      const pick = pickCampaign(opts && opts.campaigns, rules, newAds, test, now, company);
      const j = pick.id ? judge(matched[fi], true, pick, newAds) : null;
      if (j && j.elig.status !== 'blocked') restart = { pick: pick, j: j };
    }
    // #215: an existing campaign stays unless another one wins by priority (moves); a lead without one gets one.
    // #216: the campaign's Lead-Regel sets the eligibility parameters; no rule = defaults.
    // #501: a restarted lead gets its campaign anew.
    const move = existing && !restart ? moves.get(existing.id) : '';
    const kept = restart ? '' : (move || arr(ex['Kampagne'])[0] || '');
    // #320: a new lead is built from the regular ads only (title, contact, phone, signals, campaign).
    // A lead that already exists is judged from all ads as before: nothing is changed in retrospect.
    const picked = restart ? restart.pick
      : kept ? { id: kept, rule: ruleForCampaign(rules, kept, allPs, now, company, !move && leadInProgress(ex, now)) }
        : pickCampaign(opts && opts.campaigns, rules, existing ? allPs : regular, test, now, company);
    const campaign = picked.id;
    const rule = picked.rule;
    const judged = restart ? restart.j : judge(matched[fi], !existing, picked);
    const ps = judged.ps;
    const newest = byNewest(ps);
    const phone = judged.phone;
    const signals = judged.signals;
    const elig = judged.elig;
    // #357: a blocked company stays blocked with its reasons, also with an ambiguous match (no new lead).
    // That covers DNC, an earlier objection, exclusions and, since #320, only training ads.
    // Reasons that already send the company to review stay next to the new one (Graphify, PR #378).
    if (!existing && (byKey.length > 1 || byPhone.length > 1) && elig.status !== 'blocked') { elig.status = 'needs_review'; elig.reasons = ['multiple_existing_leads', ...elig.reasons.filter((x) => x !== 'multiple_existing_leads')]; elig.legal_basis = ''; }
    // #518: the number already belongs to a lead of another company
    if (!existing && phoneOfOther && elig.status !== 'blocked') { elig.reasons = ['phone_of_other_company', ...(elig.status === 'needs_review' ? elig.reasons : [])]; elig.status = 'needs_review'; elig.legal_basis = ''; }
    // #639: the caller asked for this call, so it is released without review (decision Denis, 2026-12-22, 16:31).
    // On purpose this also lifts the age of the ad and an earlier "no". DNC, a rejection by a human and an excluded
    // company stand; for the latter a human makes the promised call (decision Denis, 2026-12-22, 18:38: option B).
    const asked = existing && !restart && !company.dnc && !leadDnc && inboundRequested(existing);
    const toHuman = asked && elig.reasons.some((x) => COMPANY_EXCLUDED.test(x));
    const requested = asked && !toHuman;
    if (requested) { elig.status = 'eligible'; elig.reasons = [INBOUND_REQUESTED]; }
    // #288: the decision of a human on a lead in review
    // #501: a restarted lead is a new case for the human; the old decision does not carry over
    const decided = existing && !restart ? applyReviewDecision(elig, existing) : { fields: {} };
    if (existing && !restart) { elig.status = decided.status; elig.reasons = decided.reasons; elig.legal_basis = decided.legal_basis; }
    const score = scoreLead(signals, ps);
    const strat = routeStrategy(ps.filter((p) => p.online).map((p) => p.source), signals);
    const common = {
      'Firma (Datensatz)': [f.id], 'Firmen-Schlüssel': key, 'Strategie': strat.strategy_id,
      'Eligibility Status': elig.status, 'Eligibility Gründe': elig.reasons.join('\\n'),
      'Rechtsgrundlage': elig.legal_basis || null, 'Geprüft am': now,
      'Regel-Version': 'eligibility ' + elig.version + ' / lead-core ' + LEAD_CORE_VERSION
        + (rule ? ' / regel ' + (cleanText(rule['Regel']).slice(0, 60) || rule.id) : ''),
      'Score': score.score,
    };
    if (requested) delete common['Rechtsgrundlage']; // the ad is not the basis for this call: leave what is stored
    if (toHuman) Object.assign(common, { 'Wählbar': false, 'Fehlernotiz': [cleanText(existing['Fehlernotiz']), toIsoDate(now).split('-').reverse().join('.') + ' Anrufer wünscht einen Anruf, wird nicht automatisch gewählt (ausgeschlossene Firma) – bitte selbst klären'].filter(Boolean).join('\\n') });
    if ((!kept || move) && campaign) common['Kampagne'] = [campaign];
    const liveTitles = [...new Set(newest.filter((p) => p.online).map((p) => p.title).filter(Boolean))];
    if (restart) {
      // #501: the call is about the newest new ad; it comes first in 'Anzeige' (dispatcher and inbound read the first link).
      // The ads the lead was linked to before stay behind it, as history.
      const ad = newAds[0];
      // #518: a number that already belongs to a lead of another company is not written to this lead; a human compares the two.
      const fillPhone = !cleanText(existing['Telefon']) && !!phone;
      const phoneTaken = fillPhone && (ls.some((l) => l !== existing && normPhone(l['Telefon']) === phone && ofOther(l)) || restartPhones.has(phone) || createdPhones.has(phone));
      if (phoneTaken) { elig.reasons = ['phone_of_other_company', ...(elig.status === 'needs_review' ? elig.reasons : [])]; elig.status = 'needs_review'; elig.legal_basis = ''; }
      Object.assign(common, { 'Eligibility Status': elig.status, 'Eligibility Gründe': elig.reasons.join('\\n'), 'Rechtsgrundlage': elig.legal_basis || null });
      const row = Object.assign({ id: existing.id }, common, {
        'Status': 'new', 'Wählbar': false, 'Versuche': 0, 'Nächster Versuch': null, 'Nächster Schritt': null, 'Rückruf am': null,
        'Neuanlauf am': now, 'Prüfung Entscheidung': null, 'Prüfung Gründe': '',
        'Anzeige': newAds.map((p) => p.id).concat(linkedAds.filter((id) => !newAds.some((p) => p.id === id))), 'Anzeigen-Titel': ad.title || '', 'Anzeigen-Datum': toIsoDate(ad.published_at) || null,
        'Quelle Portal': adPortals(ad, ps),
        'Aktiv am Rekrutieren': signals.some((s) => s.id === 'active_recruiting'),
        'Offene Rollen': liveTitles.join('\\n'), 'Anzahl Rollen': liveTitles.length,
      });
      // Contact data only where the lead has none (emptied by the deletion period, #154): from the ads, as for a new lead.
      // The person named in the new ads comes first.
      const from = newAds.concat(newest);
      const person = from.find((p) => p.contact_name) || {};
      const fill = { 'Telefon': phoneTaken ? '' : phone, 'Ansprechpartner': person.contact_name, 'Rolle': person.contact_role, 'E-Mail': (from.find((p) => p.contact_email) || {}).contact_email };
      for (const k of Object.keys(fill)) if (fill[k] && !cleanText(existing[k])) row[k] = fill[k];
      if (row['Telefon']) restartPhones.set(row['Telefon'], existing.id);
      restarted.set(existing.id, pushUpdate(row));
      continue;
    }
    if (existing) {
      // Link the posting the lead was created for (same title), only where no link exists yet.
      const exTitle = cleanText(existing['Anzeigen-Titel']);
      // "no link yet" also counts what another company's record linked in this run (#501)
      // A new ad is never linked this way: after a restart that did not happen it has to stay new.
      const linked = !linkedAds.length && exTitle ? newest.find((p) => p.title === exTitle && !newAds.includes(p)) : null;
      // #501: new ads of a running lead are only linked (after the ad the lead is called for), so they are known from now on
      const attach = newAds.length && !finished(existing)
        ? { 'Anzeige': linkedAds.concat(linked && linked.id && !linkedAds.includes(linked.id) ? [linked.id] : [], newAds.map((p) => p.id).filter((id) => !(linked && linked.id === id) && !linkedAds.includes(id))) } : {};
      if (attach['Anzeige']) pendingAds.set(existing.id, attach['Anzeige']);
      else if (linked && linked.id) pendingAds.set(existing.id, [linked.id]);
      pushUpdate(Object.assign({ id: existing.id }, common, decided.fields, linked && linked.id && !attach['Anzeige'] ? { 'Anzeige': [linked.id] } : {}, attach));
      continue;
    }
    if (elig.status === 'blocked') { out.skipped.push({ firma_id: f.id, name: company.name, reasons: elig.reasons }); continue; }
    // #501/#518: the number was given to a restarted lead of another company in this run
    if (phone && restartPhones.has(phone)) {
      elig.reasons = ['phone_of_other_company', ...(elig.status === 'needs_review' ? elig.reasons.filter((x) => x !== 'phone_of_other_company') : [])];
      elig.status = 'needs_review'; elig.legal_basis = '';
      Object.assign(common, { 'Eligibility Status': elig.status, 'Eligibility Gründe': elig.reasons.join('\\n'), 'Rechtsgrundlage': null });
    }
    if (phone) createdPhones.add(phone);
    const contact = newest.find((p) => p.contact_name) || {};
    const titles = liveTitles;
    // #645: the call is about the newest ad that is online
    const top = newest.find((p) => p.online) || {};
    out.create.push(Object.assign({
      'Firma': company.name, 'Ansprechpartner': contact.contact_name || '', 'Rolle': contact.contact_role || '',
      'Telefon': phone, 'E-Mail': (newest.find((p) => p.contact_email) || {}).contact_email || null,
      'Status': 'new', 'Quelle Portal': adPortals(top, ps),
      'Anzeigen-Titel': top.title || '', 'Anzeigen-Datum': toIsoDate(top.published_at) || null,
      'Anzeige': top.id ? [top.id] : [],
      'Aktiv am Rekrutieren': signals.some((s) => s.id === 'active_recruiting'),
      'Offene Rollen': titles.join('\\n'), 'Anzahl Rollen': titles.length,
      'Wählbar': false, 'Testdaten': test,
    }, common));
  }
  return out;
}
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
  // rule \`oeffentlich\` in lead-core stays for them.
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
    .replace(/(?<!\\\\)ae/g, '(?:ae|ä|Ä)').replace(/(?<!\\\\)oe/g, '(?:oe|ö|Ö)').replace(/(?<!\\\\)ue/g, '(?:ue|ü|Ü)')
    .replace(/(?<!\\\\)ss/g, '(?:ss|ß)').replace(/a-z/g, letters);
  // "Werkstudent/in", "Praktikant*in": the ending lead-core cuts off before it splits the title.
  const gender = '(?:' + GENDER_ENDING.source.split(wordEnd).join('') + ')?';
  const brackets = '(?:\\\\s*\\\\([^)]*\\\\))*';
  const next = THEIRSTACK_TITLE_NEXT_WORDS.map(raw).join('|');
  const tail = gender + brackets + '(?:\\\\s*$|\\\\s*[|,;' + dashes + '0-9]|\\\\s*[/:]\\\\s|\\\\s+-\\\\s|[-\\\\s]+(?:' + next + ')(?:[^' + letters + ']|$))';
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
    out.patterns.push('^\\\\s*(?:\\\\([^)]*\\\\)\\\\s*)*' + raw(head) + tail);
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
    const own = tidy(String(r['Suchbegriffe'] || '').split('\\n'));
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
    if (search.telefon_im_text === true) base.job_description_pattern_or = [PHONE_IN_TEXT.source.replace(/\\(\\?!(?:[^()]|\\([^()]*\\))*\\)/g, '')];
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
    const m = cleanText(q).match(/^ts-(\\d+)$/);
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
    const m = cleanText(q).match(/^ts-0*(\\d+)$/);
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
  if (!/^\\d+(\\.\\d+)?$/.test(s)) return null;
  const n = Number(s);
  return n > 0 ? n : null;
}

function theirStackIntIn(v, lo, hi) {
  const s = cleanText(v);
  if (!/^\\d{1,2}$/.test(s)) return null;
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
  const m = cleanText(laufId).match(/^([a-z0-9]+):ts-\\d{8}-\\d{6}-(.+?)-(\\d+)-(\\d+)(?:-(rec[A-Za-z0-9]{14}))?$/);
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
      jsCode: PRE + `const TERMS = ["Pflegefachkraft", "Altenpfleger", "Heilerziehungspfleger", "Erzieher", "Elektriker", "Elektroniker Energie- und Gebäudetechnik", "Kfz-Mechatroniker", "Elektroniker Betriebstechnik", "Bauleiter", "Bauingenieur", "Anlagenmechaniker SHK", "Maurer", "Zimmerer", "Dachdecker", "Straßenbauer", "Tiefbaufacharbeiter", "Baugeräteführer", "Polier", "Zahnmedizinische Fachangestellte", "Zahnmedizinische Prophylaxeassistentin", "Zahntechniker", "Servicetechniker", "Mechatroniker", "Industriemechaniker", "Mechatroniker für Kältetechnik", "Landschaftsgärtner", "Gärtner", "Zerspanungsmechaniker", "CNC-Fräser", "Maschinen- und Anlagenführer", "Schweißer", "Elektroingenieur", "SPS-Programmierer", "Konstrukteur", "Disponent", "Speditionskaufmann", "Koch", "Servicekraft", "Hotelfachkraft", "Kundenberater", "Callcenter-Agent", "Verkäufer", "Kassierer", "Softwareentwickler", "Systemadministrator", "Datenanalyst"];
const CFG = {"suche": {"land": "DE", "nur_offene": true, "nur_direkte_arbeitgeber": true, "telefon_im_text": true, "ohne_ausbildung_praktikum": true, "ohne_ausgeschlossene_branchen": true}, "umlegen_an_kampagnen": ["K2_REPOSTING"]};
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
      jsCode: PRE + `const CFG = {"suche": {"land": "DE", "nur_offene": true, "nur_direkte_arbeitgeber": true, "telefon_im_text": true, "ohne_ausbildung_praktikum": true, "ohne_ausgeschlossene_branchen": true}, "umlegen_an_kampagnen": ["K2_REPOSTING"]};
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
      jsCode: PRE + `const TERMS = ["Pflegefachkraft", "Altenpfleger", "Heilerziehungspfleger", "Erzieher", "Elektriker", "Elektroniker Energie- und Gebäudetechnik", "Kfz-Mechatroniker", "Elektroniker Betriebstechnik", "Bauleiter", "Bauingenieur", "Anlagenmechaniker SHK", "Maurer", "Zimmerer", "Dachdecker", "Straßenbauer", "Tiefbaufacharbeiter", "Baugeräteführer", "Polier", "Zahnmedizinische Fachangestellte", "Zahnmedizinische Prophylaxeassistentin", "Zahntechniker", "Servicetechniker", "Mechatroniker", "Industriemechaniker", "Mechatroniker für Kältetechnik", "Landschaftsgärtner", "Gärtner", "Zerspanungsmechaniker", "CNC-Fräser", "Maschinen- und Anlagenführer", "Schweißer", "Elektroingenieur", "SPS-Programmierer", "Konstrukteur", "Disponent", "Speditionskaufmann", "Koch", "Servicekraft", "Hotelfachkraft", "Kundenberater", "Callcenter-Agent", "Verkäufer", "Kassierer", "Softwareentwickler", "Systemadministrator", "Datenanalyst"];
const BLOCKLIST = {"personaldienstleister": ["DIS AG", "Randstad", "Adecco", "Hays", "Manpower", "Orizon", "Tempton", "Timepartner", "Amadeus Fire", "Gi Group", "Persona Service", "Piening", "Robert Half", "Michael Page", "Page Personnel", "Avanti", "I.K. Hofmann", "Brunel", "Ferchau", "Expertum", "Jobactive"], "konzern_verbund": ["Deutsche Bahn", "EDEKA", "REWE", "Lidl", "Kaufland", "Aldi", "Siemens", "Bosch", "Deutsche Telekom", "Deutsche Post", "DHL", "Salzgitter", "Thyssenkrupp", "ODDO BHF", "Volkswagen", "BMW", "Mercedes-Benz", "BASF", "Bayer", "Allianz", "Commerzbank", "Deutsche Bank"]};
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
      jsCode: `const LEAD_CORE_VERSION = '2026-12-22.12';
const THEIRSTACK_CORE_VERSION = '2026-12-22.2';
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
