import { workflow, node, trigger, switchCase, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// Quelle von „StepSales – Inbound“ (n8n-ID jkSywgFAkTd5nmuJ). Stand in n8n: Export vom 2026-11-26 (#65).
// #152 (Text und Link der Anzeige: zwei Lese-Nodes, Felder in view): in n8n veröffentlicht am 2026-12-07 (Version eb0267cf-6a4d-4139-89c6-1abee1d7bfe2).
// Einzelheiten: n8n/workflows/README.md, „Stand in n8n: Anzeige an die Agentin“.
// Vertrag: docs/contracts/inbound-webhook.md

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_ANRUFE = { __rl: true, mode: 'id', value: 'tblOX9jhoT5mr49jh', cachedResultName: 'Anrufe' };
const T_ANZEIGEN = { __rl: true, mode: 'id', value: 'tblEVbozkKuuTfN13', cachedResultName: 'Stellenanzeigen' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEITFAEDEN = { __rl: true, mode: 'id', value: 'tbl7dLbcDiAVM7ync', cachedResultName: 'Leitfäden' };
const T_KANAELE = { __rl: true, mode: 'id', value: 'tblRCiOn7gjjChedo', cachedResultName: 'Kanäle' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const CALL_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['Call-ID'], schema: [{ id: 'Call-ID', displayName: 'Call-ID', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true, removed: false }] };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const PRE = `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => { try { return $(name).all().map((i) => flat(i.json)).filter((r) => r.id); } catch (e) { return []; } };
const req = $('Validate inbound').first().json;
const a = req.args || {};
const cfg = {};
$('Load config').all().forEach((i) => { const r = flat(i.json); if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const tz = cfg.timezone || 'Europe/Berlin';
const now = DateTime.now().setZone(tz);
// #214: Kampagne des Leads für den Inbound-Anruf. Der Block zwischen den Markierungen ist eine wörtliche Kopie
// aus dispatcher.ts (Test test_n8n_inbound_kampagne prüft das). Läuft die Kampagne nicht oder fehlt ein gültiger
// Leitfaden: null, die Agentin bleibt im neutralen Inbound-Ablauf.
const { campaignFor, calledCampaign } = (() => {
const local = now;
// ---- Kopie dispatcher.ts Anfang ----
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
// ---- Kopie dispatcher.ts Ende ----
// #243: Die angerufene Nummer bestimmt die Kampagne, wenn sie genau einer Kampagne gehört. Die gemeinsame Nummer
// (Config.anzeigenummer), eine unbekannte und eine doppelt eingetragene Nummer sagen nichts aus: dann zählt Leads.Kampagne.
// Schreibweise wie normPhone in „Validate inbound“ (030…, 0049… → +49…).
const digits = (v) => String(v || '').replace(/[^0-9+]/g, '').replace(/^00/, '+').replace(/^0/, '+49');
const owners = req.called_number && req.called_number !== digits(cfg.anzeigenummer)
  ? Object.values(campaigns).filter((c) => digits(c['Rufnummer']) === req.called_number) : [];
const calledCampaign = owners.length === 1 ? owners[0] : null;
const campaignFor = (lead) => {
  if (!lead) return null;
  const own = campaigns[link(lead['Kampagne'])];
  const c = calledCampaign || own;
  const test = lead['Testdaten'] === true;
  if (!running(c, test) || !campaignOk(c)) return null;
  const lf = pickGuide(c, lead, test);
  if (!lf) return null;
  // Andere Kampagne als am Lead: keine Aktion ankündigen, create_offer rechnet den Rabatt mit der Kampagne des Leads.
  const k = campaignBlock(c, lf, c === own ? pickHint(c, lead) : null, angebotFuer(lead));
  // nur Inbound: Grenzen prüft der Agent (campaign.py); zu lang = neutraler Ablauf
  k.inbound_bezug = str(c['Inbound-Bezug']) || null;
  k.inbound_hinweise = lines(c['Inbound-Hinweise']);
  k.textversion = [k.textversion, inboundTextId(c)].filter(Boolean).join('.');
  return k;
};
return { campaignFor, calledCampaign };
})();
// #224: Womit der Rückruf läuft (gleiches Format wie „Build dispatch“ im Dispatcher). Nichts, wenn der Agent die
// Inbound-Texte ablehnen würde (Grenzen aus campaign.py) oder der Lead auf DNC steht: Dann läuft der Anruf neutral. Anrufe.Kampagne bleibt leer,
// weil Tageslimit und Fehler-Stopp des Dispatchers darüber zählen.
const callLabels = (k, lead) => (k && lead['DNC'] !== true && (k.inbound_bezug || '').length <= 600 && k.inbound_hinweise.length <= 8 && k.inbound_hinweise.every((x) => x.length <= 300)
  ? { 'Strategie': k.id + '/' + k.leitfaden.einsatz, 'Prompt-Version': k.leitfaden.version + '+' + k.textversion } : {});
const ok = (data) => ({ ok: true, data: data });
const fail = (code, message) => ({ ok: false, error: { code: code, message: message } });
const lines = (s, n) => String(s || '').split('\\n').map((x) => x.trim()).filter(Boolean).slice(0, n);
const holdUntil = now.plus({ minutes: Math.max(5, Number(cfg.inbound_hold_minutes || 60)) }).toUTC().toISO();
// #152: Text und Link der Anzeige, mit der der Lead verknüpft ist (Leads.Anzeige). Der Agent bereinigt den Text selbst.
const AD_TEXT_MAX = 7000;
const ads = {};
['Lookup: find postings', 'Link: find posting'].forEach((n) => rows(n).forEach((r) => { ads[r.id] = r; }));
const adOf = (l) => ads[[].concat(l['Anzeige'] || [])[0]] || {};
const adUrl = (l) => { const u = String(adOf(l)['URL'] || '').trim(); return /^https?:[/][/]\\S+$/.test(u) ? u : null; };
// #499: TheirStack-Zahlen der verknüpften Anzeige; leer oder ungültig (z. B. Apify) = null.
const adCount = (l) => { const n = adOf(l)['Anzahl Anzeigen 30 Tage']; return Number.isInteger(n) && n >= 0 ? n : null; };
const adStand = (l) => { const s = String(adOf(l)['Anzahl Anzeigen Stand'] || '').trim(); return /^\\d{4}-\\d{2}-\\d{2}$/.test(s) ? s : null; };
const view = (l, match) => ({
  lead_id: l.id,
  match: match,
  firma: l['Firma'] || '',
  ansprechpartner: l['Ansprechpartner'] || null,
  rolle: l['Rolle'] || null,
  anzeigen_titel: l['Anzeigen-Titel'] || null,
  quelle_portal: l['Quelle Portal'] || null,
  anzeigen_datum: l['Anzeigen-Datum'] || null,
  anzeigen_text: String(adOf(l)['Anzeigentext'] || '').trim().slice(0, AD_TEXT_MAX) || null,
  anzeigen_url: adUrl(l),
  anzeigen_anzahl_30_tage: adCount(l),
  anzeigen_anzahl_stand: adStand(l),
  status: l['Status'] || 'new',
  naechster_schritt: l['Nächster Schritt'] || null,
  interesse: l['Interesse'] || null,
  einwand: l['Einwand-Typ'] || null,
  rueckruf_am: l['Rückruf am'] || null,
  dnc: l['DNC'] === true,
  zuletzt_angerufen: l['Letzter Versuch'] || null,
  anrufhistorie: lines(l['Anrufhistorie'], 5),
  // #521: Notizen Team sind intern und gehen nie an die Agentin
});
// #521 (M10): Kandidat ohne Erkennung über die Anrufer-Nummer: nur ID und Firma, keine Personen- oder Verlaufsdaten.
const candidate = (l) => ({ lead_id: l.id, match: 'kandidat', firma: l['Firma'] || null });
`;

// ---------- Gemeinsam ----------

const inboundCall = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Inbound tool call',
    parameters: { httpMethod: 'POST', path: 'stepsales-inbound', authentication: 'headerAuth', responseMode: 'responseNode', options: {} },
    credentials: { httpHeaderAuth: newCredential('StepSales Tools Secret') }
  },
  output: [{ json: { body: { tool: 'lookup_caller', call_id: 'call-TEST-0001', agent: 'stepsales-inbound', args: { caller_number: '+4930123456789' } } } }]
});

const validate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Validate inbound',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const j = $input.first().json;
const b = j.body || {};
const TOOLS = ['lookup_caller', 'link_inbound_call', 'create_inbound_lead'];
const bad = (m) => [{ json: { valid: false, response: { ok: false, error: { code: 'bad_request', message: m } } } }];
if (!TOOLS.includes(b.tool)) return bad('unbekanntes tool');
if (b.agent !== 'stepsales-inbound') return bad('agent ungültig');
if (!/^[A-Za-z0-9_-]{1,100}$/.test(String(b.call_id || ''))) return bad('call_id ungültig');
const a = b.args;
if (!a || typeof a !== 'object' || Array.isArray(a)) return bad('args muss ein Objekt sein');
const clean = (s, n) => String(s || '').replace(/['"\\\\{}]/g, '').replace(/\\s+/g, ' ').trim().slice(0, n);
const normPhone = (p) => { let d = String(p || '').replace(/[^0-9+]/g, ''); if (d.startsWith('00')) d = '+' + d.slice(2); else if (d.startsWith('0')) d = '+49' + d.slice(1); return /^[+][1-9][0-9]{6,14}$/.test(d) ? d : ''; };
const phones = [...new Set([a.caller_number, a.spoken_number, a.telefon].map(normPhone).filter(Boolean))];
// #521 (M10): Erkannt wird ein Anrufer nur über die Anruferkennung (SIP). Genannte Nummern, Firma und Name
// liefern nur Kandidaten, die die Agentin bestätigen lassen muss.
const callerPhone = normPhone(a.caller_number);
const firma = clean(a.firma, 80);
// Rechtsform allein („GmbH“) findet hunderte Firmen: ohne Rechtsform müssen 3 Zeichen übrig bleiben.
const LEGAL = /\\b(gmbh|mbh|ag|kg|ug|ohg|gbr|e\\.?\\s?k\\.?|e\\.?\\s?v\\.?|co\\.?|haftungsbeschränkt|&)(?=\\s|$|[.,)])/gi;
const firmaCore = firma.replace(LEGAL, ' ').replace(/[().,&+-]/g, ' ').replace(/\\s+/g, ' ').trim();
const name = clean(a.name || a.ansprechpartner, 80);
const leadId = /^rec[A-Za-z0-9]{14}$/.test(String(a.lead_id || '')) ? String(a.lead_id) : '';
if (b.tool === 'link_inbound_call' && !leadId) return bad('lead_id ungültig');
if (b.tool === 'create_inbound_lead' && firma.length < 2 && name.length < 2) return bad('firma oder name fehlt');
const phoneParts = phones.map((p) => "{Telefon normalisiert}='" + p + "'");
const formulaPhone = phoneParts.length ? 'OR(' + phoneParts.join(', ') + ')' : 'FALSE()';
const formulaCaller = callerPhone ? "{Telefon normalisiert}='" + callerPhone + "'" : 'FALSE()';
const parts = phoneParts.slice();
const firmaPart = firmaCore.length >= 3 ? "FIND(LOWER('" + firmaCore + "'), LOWER({Firma}))" : '';
if (firmaPart) parts.push(firmaPart);
if (name.length >= 3) parts.push("FIND(LOWER('" + name + "'), LOWER({Ansprechpartner}))");
return [{ json: {
  valid: true,
  tool: b.tool,
  call_id: b.call_id,
  agent: b.agent,
  args: a,
  phones: phones,
  caller_number: callerPhone || normPhone(a.spoken_number),
  caller_phone: callerPhone,
  called_number: normPhone(a.called_number),
  firma: firma,
  name: name,
  lead_id: leadId,
  formula: parts.length ? 'OR(' + parts.join(', ') + ')' : 'FALSE()',
  formula_phone: formulaPhone,
  formula_caller: formulaCaller,
  // #645: Dublette vor dem Anlegen: Anruferkennung, oder genannte Nummer und Firma zusammen. Die Nummer allein ordnet nie zu (#521).
  formula_create: firmaPart ? 'OR(' + formulaCaller + ', AND(' + formulaPhone + ', ' + firmaPart + '))' : formulaCaller,
} }];`
    }
  },
  output: [{ json: { valid: true, tool: 'lookup_caller', call_id: 'call-TEST-0001', agent: 'stepsales-inbound', args: {}, phones: ['+4930123456789'], caller_number: '+4930123456789', firma: '', name: '', lead_id: '', formula: 'FALSE()', formula_phone: 'FALSE()', caller_phone: '+4930123456789', formula_caller: "{Telefon normalisiert}='+4930123456789'", formula_create: "{Telefon normalisiert}='+4930123456789'" } }]
});

const isValid = ifElse({
  version: 2.2,
  config: {
    name: 'Request valid?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const respond400 = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond 400', parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 400 } } }
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Load config', executeOnce: true, parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert'] } }, credentials: AT }
});

const findCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find call', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_ANRUFE, returnAll: false, limit: 1,
  filterByFormula: expr("{Call-ID}='{{ $('Validate inbound').first().json.call_id }}'") }, credentials: AT }
});

const findCampaigns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find campaigns', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', notes: 'Kampagnen (#214). Ein Fehler hier verhindert die Zuordnung nicht; dann neutraler Inbound-Ablauf.', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_KAMPAGNEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')" }, credentials: AT }
});

const findGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find guides', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_LEITFAEDEN, returnAll: true, filterByFormula: "OR({Status}='Aktiv', {Status}='Test')" }, credentials: AT }
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find actions', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_AKTIONEN, returnAll: true, filterByFormula: '{Aktiv}' }, credentials: AT }
});

// #460: Kanäle für das Angebot im JSON. Ein Fehler hier heißt: kein Angebot im JSON, also kein Rabatt.
const findChannels = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Find channels', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_KANAELE, returnAll: true, filterByFormula: '{Aktiv}' }, credentials: AT }
});

const routeTool = switchCase({
  version: 3.2,
  config: {
    name: 'Route by tool',
    parameters: { rules: { values: [{ outputKey: 'lookup_caller', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate inbound').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'lookup_caller' }], combinator: 'and' } }, { outputKey: 'link_inbound_call', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate inbound').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'link_inbound_call' }], combinator: 'and' } }, { outputKey: 'create_inbound_lead', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr("{{ $('Validate inbound').first().json.tool }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'create_inbound_lead' }], combinator: 'and' } }] } }
  }
});

const respond = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond', parameters: { respondWith: 'json', responseBody: expr('{{ $json }}'), options: { responseCode: 200 } } }
});

// ---------- lookup_caller ----------

// Graphify, PR #538: Die allgemeine Suche ist auf 5 Treffer begrenzt; viele Firmen-Treffer könnten den Lead mit
// der Anrufernummer verdrängen. Deshalb eine eigene Suche nur über die Anruferkennung.
const lookupFindCaller = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Lookup: find caller', executeOnce: true, alwaysOutputData: true, notes: 'Leads mit genau der Anrufernummer (SIP), höchstens 2: nur bei genau einem gilt der Anrufer als erkannt (#521).', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_LEADS, returnAll: false, limit: 2,
  filterByFormula: expr("{{ $('Validate inbound').first().json.formula_caller }}") }, credentials: AT }
});

const lookupFind = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Lookup: find leads', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_LEADS, returnAll: false, limit: 5,
  filterByFormula: expr("{{ $('Validate inbound').first().json.formula }}") }, credentials: AT }
});

const lookupFindPostings = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Lookup: find postings', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', notes: 'Text, Link und TheirStack-Zahlen der verknüpften Stellenanzeige (#152, #499). Zusatz: Ein Fehler hier verhindert die Zuordnung des Anrufers nicht.', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_ANZEIGEN, returnAll: true,
  filterByFormula: expr("OR(RECORD_ID()='none'{{ $('Lookup: find caller').all().concat($('Lookup: find leads').all()).map(i => String([].concat((i.json.fields || i.json)['Anzeige'] || [])[0] || '').replace(/[^A-Za-z0-9]/g, '')).filter(Boolean).map(id => \", RECORD_ID()='\" + id + \"'\").join('') }})"), options: { fields: ['Anzeigentext', 'URL', 'Anzahl Anzeigen 30 Tage', 'Anzahl Anzeigen Stand'] } }, credentials: AT }
});

const lookupBuild = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lookup: build', parameters: { mode: 'runOnceForAllItems', jsCode: PRE + `const leads = rows('Lookup: find leads');
const call = rows('Find call')[0];
// #521 (M10): nur die Anruferkennung erkennt; eine genannte Nummer ist ein Kandidat wie Firma oder Name
const callerSeen = new Set();
const byCaller = req.caller_phone ? rows('Lookup: find caller').concat(leads)
  .filter((l) => String(l['Telefon normalisiert'] || '') === req.caller_phone && !callerSeen.has(l.id) && callerSeen.add(l.id)) : [];
// Graphify, PR #538: Ein schon zugeordneter Anruf wird nie still einem anderen Lead zugeordnet (wie in link_inbound_call).
const linked = call && Array.isArray(call['Lead']) && call['Lead'].length ? call['Lead'][0] : null;
const auto = byCaller.length === 1 && (!linked || linked === byCaller[0].id) ? byCaller[0] : null;
const callRec = { 'Call-ID': req.call_id, 'Typ': 'inbound', 'Agent': 'stepsales-inbound', 'Modell': 'OpenAI' };
if (req.caller_number) callRec['Anrufer-Nummer'] = req.caller_number;
if (!call || !call['Start']) callRec['Start'] = now.toUTC().toISO();
if (auto) { callRec['Lead'] = [auto.id]; callRec['Testdaten'] = auto['Testdaten'] === true; }
else if (!call) callRec['Testdaten'] = cfg.test_mode !== 'false';
const hold = auto ? { id: auto.id, 'Reserviert bis': holdUntil } : null;
const kampagne = auto ? campaignFor(auto) : null;
Object.assign(callRec, callLabels(kampagne, auto));
let hint;
if (auto && auto['DNC'] === true) hint = 'Kunde erkannt, steht aber auf DNC: freundlich Anliegen aufnehmen, nicht verkaufen.';
else if (auto) hint = 'Kunde per Telefonnummer erkannt. Begrüßen, Firma oder Namen kurz bestätigen lassen, auf den letzten Kontakt Bezug nehmen.';
else if (leads.length) hint = 'Mögliche Treffer, nicht über die Anrufernummer erkannt. Den Anrufer Firma und Namen selbst nennen lassen und nichts aus den Treffern vorlesen. Nur wenn die genannte Firma zu einem Treffer passt: link_inbound_call mit dessen lead_id.';
else hint = 'Kein Treffer. Nach Firma, Namen und Rückrufnummer fragen und lookup_caller erneut aufrufen. Bleibt es ohne Treffer: create_inbound_lead.';
const matches = auto ? [view(auto, 'telefon')] : leads.slice(0, 3).map(candidate);
return [{ json: { callRec: callRec, hold: hold, response: ok({
  identified: !!auto,
  lead_id: auto ? auto.id : null,
  confirm_needed: !auto,
  persona: cfg.agent_persona || '',
  firma_name: cfg.firma_name || '',
  matches: matches,
  hint: hint,
  kampagne: kampagne,
  // #360: Hormon-Modul der Agentin; der Agent liest es nur aus der ersten Suche
  hormones_enabled: cfg.hormones_enabled === 'true',
  // #640: Gesprächsgrenze, gleiche Regel wie im Dispatcher („Gate“); der Agent liest sie nur aus der ersten Suche
  max_call_seconds: Math.min(1800, Math.max(60, Number(cfg.max_call_seconds) || 600)),
}) } }];` } }
});

const lookupCallPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lookup: call payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Lookup: build').first().json.callRec }];` } }
});
const lookupStoreCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Lookup: store call', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'upsert', table: T_ANRUFE, columns: CALL_MATCH, options: { typecast: true } }, credentials: AT }
});

const lookupKnown = ifElse({
  version: 2.2,
  config: {
    name: 'Lookup: lead known?',
    parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr("{{ !!$('Lookup: build').first().json.hold }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' } }
  }
});

const lookupHoldPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lookup: hold payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Lookup: build').first().json.hold }];` } }
});
const lookupBlock = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Lookup: block dispatcher', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'update', table: T_LEADS, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});
const lookupResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Lookup result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Lookup: build').first().json.response }];` } }
});

// ---------- link_inbound_call ----------

const linkGetLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Link: get lead', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'get', table: T_LEADS, id: expr("{{ $('Validate inbound').first().json.lead_id }}") }, credentials: AT }
});

const linkFindPosting = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Link: find posting', executeOnce: true, alwaysOutputData: true, onError: 'continueRegularOutput', notes: 'Text, Link und TheirStack-Zahlen der verknüpften Stellenanzeige (#152, #499). Zusatz: Ein Fehler hier verhindert die Zuordnung des Anrufers nicht.', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_ANZEIGEN, returnAll: true,
  filterByFormula: expr("OR(RECORD_ID()='none'{{ $('Link: get lead').all().map(i => String([].concat((i.json.fields || i.json)['Anzeige'] || [])[0] || '').replace(/[^A-Za-z0-9]/g, '')).filter(Boolean).map(id => \", RECORD_ID()='\" + id + \"'\").join('') }})"), options: { fields: ['Anzeigentext', 'URL', 'Anzahl Anzeigen 30 Tage', 'Anzahl Anzeigen Stand'] } }, credentials: AT }
});

const linkBuild = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Link: build', parameters: { mode: 'runOnceForAllItems', jsCode: PRE + `const lead = rows('Link: get lead')[0];
const call = rows('Find call')[0];
if (!lead || lead.id !== req.lead_id) return [{ json: { _action: 'reject', response: fail('lead_not_found', 'Lead nicht gefunden') } }];
if (call && Array.isArray(call['Lead']) && call['Lead'].length && call['Lead'][0] !== lead.id) return [{ json: { _action: 'reject', response: fail('call_lead_mismatch', 'Anruf ist bereits einem anderen Lead zugeordnet') } }];
const callRec = { 'Call-ID': req.call_id, 'Typ': 'inbound', 'Agent': 'stepsales-inbound', 'Modell': 'OpenAI', 'Lead': [lead.id], 'Testdaten': lead['Testdaten'] === true };
if (!call || !call['Start']) callRec['Start'] = now.toUTC().toISO();
if (req.caller_number && !(call && call['Anrufer-Nummer'])) callRec['Anrufer-Nummer'] = req.caller_number;
const kampagne = campaignFor(lead);
Object.assign(callRec, callLabels(kampagne, lead));
return [{ json: { _action: 'link', callRec: callRec, hold: { id: lead.id, 'Reserviert bis': holdUntil }, response: ok({ linked: true, lead: view(lead, 'bestaetigt'), dnc: lead['DNC'] === true, kampagne: kampagne }) } }];` } }
});

const linkValid = ifElse({
  version: 2.2,
  config: {
    name: 'Link: valid?',
    parameters: { conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'link' }], combinator: 'and' } }
  }
});

const linkCallPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Link: call payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Link: build').first().json.callRec }];` } }
});
const linkStoreCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Link: store call', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'upsert', table: T_ANRUFE, columns: CALL_MATCH, options: { typecast: true } }, credentials: AT }
});
const linkHoldPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Link: hold payload', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Link: build').first().json.hold }];` } }
});
const linkBlock = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Link: block dispatcher', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'update', table: T_LEADS, columns: ID_MATCH, options: { typecast: true } }, credentials: AT }
});
const linkResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Link result', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: $('Link: build').first().json.response }];` } }
});

// ---------- create_inbound_lead ----------

const createFind = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Create: find by phone', executeOnce: true, alwaysOutputData: true, parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'search', table: T_LEADS, returnAll: false, limit: 100,
  filterByFormula: expr("OR({{ $('Validate inbound').first().json.formula_create }}, RECORD_ID()='{{ String([].concat(($('Find call').first().json.fields || $('Find call').first().json)['Lead'] || [])[0] || 'none').replace(/[^A-Za-z0-9]/g, '') }}')") }, credentials: AT }
});

const createDecide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Create: decide', parameters: { mode: 'runOnceForAllItems', jsCode: PRE + `const found = rows('Create: find by phone');
// #521 (M10), #645: Anruferkennung zuerst, sonst genannte Nummer und Firma zusammen (formula_create); Status und DNC gehen an den Agenten zurück
// Trägt der Anruf schon einen Lead (Wiederholung, auch bei unterdrückter Nummer), bleibt es dieser: kein zweiter Lead.
const linkedId = [].concat((rows('Find call')[0] || {})['Lead'] || [])[0] || '';
const existing = found.find((l) => l.id === linkedId) || found.find((l) => req.caller_phone && String(l['Telefon normalisiert'] || '') === req.caller_phone) || found[0];
if (existing) return [{ json: { _action: 'existing', lead_id: existing.id, existing: true, status: existing['Status'] || null, dnc: existing['DNC'] === true } }];
const email = String(a.email || '').trim();
const rec = {
  'Firma': req.firma || ('Inbound ' + (req.name || req.caller_number || '')).trim(),
  'Status': 'reached',
  'Quelle Portal': 'inbound',
  'Wählbar': false,
  'Testdaten': cfg.test_mode !== 'false',
  'Notizen Team': now.toFormat('dd.MM.yyyy HH:mm') + ' Inbound-Anruf (Agent): ' + String(a.anliegen || 'Anliegen nicht genannt').trim().slice(0, 500),
};
if (req.name) rec['Ansprechpartner'] = req.name;
if (a.rolle) rec['Rolle'] = String(a.rolle).trim().slice(0, 120);
if (req.phones[0]) rec['Telefon'] = req.phones[0];
// #243: Unbekannter Anrufer auf der eigenen Nummer einer laufenden Kampagne: der neue Lead gehört zu ihr.
if (calledCampaign && campaignFor(rec)) rec['Kampagne'] = [calledCampaign.id];
if (/^[^@\\s]+@[^@\\s]+[.][^@\\s]+$/.test(email)) rec['E-Mail'] = email;
return [{ json: Object.assign({ _action: 'create' }, rec) }];` } }
});

const createRoute = switchCase({
  version: 3.2,
  config: {
    name: 'Create: route',
    parameters: { rules: { values: [{ outputKey: 'create', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' } }, { outputKey: 'existing', renameOutput: true, conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._action }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'existing' }], combinator: 'and' } }] } }
  }
});

const createLead = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Create: lead record', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'create', table: T_LEADS, columns: AUTO, options: { typecast: true, ignoreFields: '_action' } }, credentials: AT }
});

const createCallPayload = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Create: call payload', parameters: { mode: 'runOnceForAllItems', jsCode: PRE + `const d = $('Create: decide').first().json;
const created = $('Create: lead record').isExecuted ? $('Create: lead record').first().json : null;
const leadId = d.existing ? d.lead_id : (created ? created.id : '');
if (!leadId) throw new Error('Inbound-Lead konnte nicht angelegt werden');
const call = rows('Find call')[0];
const rec = { 'Call-ID': req.call_id, 'Typ': 'inbound', 'Agent': 'stepsales-inbound', 'Modell': 'OpenAI', 'Lead': [leadId], '_lead_id': leadId, '_existing': !!d.existing, '_status': d.status || null, '_dnc': d.dnc === true };
if (!call || !call['Start']) rec['Start'] = now.toUTC().toISO();
if (req.caller_number) rec['Anrufer-Nummer'] = req.caller_number;
if (!d.existing) rec['Testdaten'] = cfg.test_mode !== 'false';
// #243: Kampagne nur, wenn die angerufene Nummer sie bestimmt; sonst neutraler Ablauf wie bisher.
const lead = d.existing ? rows('Create: find by phone').find((l) => l.id === leadId) : d;
const kampagne = calledCampaign ? campaignFor(lead) : null;
Object.assign(rec, callLabels(kampagne, lead), { '_kampagne': kampagne });
return [{ json: rec }];` } }
});

const createStoreCall = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: { name: 'Create: store call', parameters: { resource: 'record', authentication: 'airtableTokenApi', base: BASE, operation: 'upsert', table: T_ANRUFE, columns: CALL_MATCH, options: { typecast: true, ignoreFields: '_lead_id,_existing,_status,_dnc,_kampagne' } }, credentials: AT }
});

const createResult = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Create result', parameters: { mode: 'runOnceForAllItems', jsCode: `const p = $('Create: call payload').first().json;
return [{ json: { ok: true, data: { lead_id: p._lead_id, created: !p._existing, existing: p._existing, status: p._existing ? p._status : 'reached', dnc: p._existing && p._dnc === true, kampagne: p._kampagne || null, hint: p._existing && p._dnc === true ? 'Anrufernummer gehört zu einem bestehenden Lead, der nicht mehr angerufen werden möchte (DNC): Anliegen freundlich aufnehmen, nicht verkaufen.' : p._existing ? 'Nummer gehört zu einem bestehenden Lead – Anruf wurde diesem Lead zugeordnet.' : 'Neuer Lead angelegt (nicht wählbar, zur Prüfung). Jetzt normal weiterverkaufen und am Ende log_call_outcome mit dieser lead_id.' } } }];` } }
});

const note = sticky('## StepSales – Inbound\nEigener Webhook für den Inbound-Agenten (agent = stepsales-inbound), Header-Auth wie Agent-Tools.\n1. lookup_caller sofort zu Gesprächsbeginn mit caller_number (SIP Caller-ID). Bei Bedarf erneut mit genannter Nummer, Firma, Name.\n2. link_inbound_call, wenn der Kunde einen Treffer bestätigt hat.\n3. create_inbound_lead, wenn es keinen Treffer gibt.\nJeder Aufruf legt bzw. aktualisiert den Anruf in Airtable Anrufe (Typ inbound) und sperrt den Lead für den Dispatcher (Config.inbound_hold_minutes).\nVerkauf, Angebot, Termin und Ergebnis laufen danach über StepSales – Agent-Tools mit derselben call_id.', [inboundCall, validate], { color: 4 });

export default workflow('stepsales-inbound', 'StepSales – Inbound')
  .add(inboundCall)
  .to(validate)
  .to(isValid
    .onTrue(loadConfig.to(findCall.to(findCampaigns.to(findGuides.to(findActions.to(findChannels.to(routeTool
      .onCase(0, lookupFindCaller.to(lookupFind.to(lookupFindPostings.to(lookupBuild.to(lookupCallPayload.to(lookupStoreCall.to(lookupKnown
        .onTrue(lookupHoldPayload.to(lookupBlock.to(lookupResult.to(respond))))
        .onFalse(lookupResult))))))))
      .onCase(1, linkGetLead.to(linkFindPosting.to(linkBuild.to(linkValid
        .onTrue(linkCallPayload.to(linkStoreCall.to(linkHoldPayload.to(linkBlock.to(linkResult.to(respond))))))
        .onFalse(linkResult)))))
      .onCase(2, createFind.to(createDecide.to(createRoute
        .onCase(0, createLead.to(createCallPayload))
        .onCase(1, createCallPayload.to(createStoreCall.to(createResult.to(respond))))))))))))))
    .onFalse(respond400))
  .add(note);
