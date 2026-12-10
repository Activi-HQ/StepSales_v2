import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const T_LEADS = { __rl: true, mode: 'id', value: 'tblaT64e3mBSfULhx', cachedResultName: 'Leads' };
const T_PAKETE = { __rl: true, mode: 'id', value: 'tblKplkdKcvxC3Lvy', cachedResultName: 'Pakete' };
const T_ANGEBOTE = { __rl: true, mode: 'id', value: 'tblysTSwcnTCjcd9p', cachedResultName: 'Angebote' };
const T_FU = { __rl: true, mode: 'id', value: 'tblTnWina3R6xUidx', cachedResultName: 'Follow-ups' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const MAIL_WF = { __rl: true, mode: 'id', value: '9uPWJkD0fqWwTC2R', cachedResultName: 'StepSales – Mail senden' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };

const weekdays10 = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Weekdays 10:00', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '0 10 * * 1-5' }] }, misfirePolicy: 'skip' } },
  output: [{ json: {} }]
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
  output: [{ json: { id: 'recli0zv1aj9tP1fK', 'Schlüssel': 'fu_abstand_tage', 'Wert': '2,4,7' } }]
});

const findOffers = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find sent offers',
    executeOnce: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_ANGEBOTE, returnAll: true, filterByFormula: "AND({Status}='sent', {Gesendet am}!=BLANK())", options: { fields: ['Angebot-ID', 'Gesendet am', 'Gültig bis', 'Lead', 'Paket', 'Positionen', 'Aktion'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recOFFER000000001', 'Angebot-ID': 'call-TEST-0001:create_offer:2', 'Gesendet am': '2026-11-20T10:00:00.000Z', 'Gültig bis': '2026-11-27', Lead: ['recTESTLEAD000001'], Paket: ['recPAKET000000002'] } }]
});

const findFollowups = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find follow-ups',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_FU, returnAll: true, filterByFormula: "OR({Stufe}='offer', {Stufe}='fu1', {Stufe}='fu2', {Stufe}='fu3')", options: { fields: ['FU-ID', 'Stufe', 'Status', 'Empfänger', 'Angebot', 'Gesendet am'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recFU000000000001', 'FU-ID': 'call-TEST-0001:send_followup:3', Stufe: 'offer', Status: 'sent', 'Empfänger': 'anna@example.com', Angebot: ['recOFFER000000001'] } }]
});

const findLeads = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find open leads',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEADS, returnAll: true, filterByFormula: "AND(NOT({DNC}), OR({Status}='proposal_pending', {Status}='negotiating', {Status}='verbally_closed'))", options: { fields: ['Status', 'DNC', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recTESTLEAD000001', Status: 'proposal_pending' } }]
});

const findCampaigns = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find campaigns',
    executeOnce: true,
    alwaysOutputData: true,
    notes: '#231: Abstände je Kampagne (Feld „Follow-up Abstände Tage“). Bewusst ohne Feldliste: Solange das Feld in Airtable fehlt, würde eine Feldliste mit seinem Namen den Lauf abbrechen; so gilt dann Config.fu_abstand_tage.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: true },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', Kampagne: 'TEST Kampagne', 'Follow-up Abstände Tage': '3,6,10' } }]
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Find actions',
    executeOnce: true,
    alwaysOutputData: true,
    notes: '#231: auch abgeschaltete Aktionen, damit das Ende einer Aktion erkannt wird.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, options: { fields: ['Aktion', 'Aktiv', 'Gültig bis'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', Aktion: 'TEST Aktion', Aktiv: true, 'Gültig bis': '2026-12-31' } }]
});

const findPackages = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'List packages',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_PAKETE, returnAll: true, options: { fields: ['Name'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recPAKET000000002', Name: 'Paket M' } }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Plan due follow-ups',
    notes: 'Je Angebot höchstens ein FU pro Lauf; FUn erst nach FUn-1; FU2 nur solange das Angebot gültig ist. #231: Abstände je Kampagne des Leads, sonst Config; kein FU, wenn die Aktion des Angebots vorbei, abgeschaltet oder nicht lesbar ist.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (n) => $(n).all().map((i) => flat(i.json)).filter((r) => r.id);
const cfg = {};
rows('Load config').forEach((r) => { if (r['Schlüssel']) cfg[r['Schlüssel']] = String(r['Wert'] == null ? '' : r['Wert']).trim(); });
const tz = cfg.timezone || 'Europe/Berlin';
const gaps = String(cfg.fu_abstand_tage || '2,4,7').split(',').map((x) => Number(x.trim())).filter((n) => n > 0);
if (gaps.length < 3) throw new Error('Config fu_abstand_tage braucht drei Werte, z. B. 2,4,7');
const today = DateTime.now().setZone(tz).startOf('day');
const open = new Set(rows('Find open leads').map((r) => r.id));
const pkgName = {};
rows('List packages').forEach((p) => { pkgName[p.id] = p['Name']; });
const fus = rows('Find follow-ups');
// #231: Abstände je Kampagne des Leads (Kampagnen.„Follow-up Abstände Tage“, z. B. 3,6,10). Leer, ungültig oder
// Feld nicht vorhanden = Config.fu_abstand_tage.
const links = (v) => [].concat(v || []).filter(Boolean);
const campGaps = {};
rows('Find campaigns').forEach((c) => {
  const raw = String(c['Follow-up Abstände Tage'] == null ? '' : c['Follow-up Abstände Tage']).trim();
  if (!raw) return;
  const g = raw.split(',').map((x) => Number(x.trim()));
  // genau drei Werte, streng aufsteigend: „10,3,6“ ließe FU2 und FU3 an den Tagen direkt nach FU1 raus
  if (g.length === 3 && g.every((n, i) => Number.isFinite(n) && n > 0 && (i === 0 || n > g[i - 1]))) campGaps[c.id] = g;
});
const leadCamp = {};
rows('Find open leads').forEach((l) => { leadCamp[l.id] = links(l['Kampagne'])[0] || ''; });
// #231: Kein Follow-up mit dem alten Preis nach dem Ende der Aktion. „Gültig bis“ zählt bis zum Ende des Tages
// (wie #213). Abgeschaltet oder nicht lesbar zählt als vorbei (fail-closed), auch ein Enddatum, das kein Datum
// ist. Ein leeres Enddatum heißt: Aktion ohne Ende. Angebote ohne Aktion: wie bisher.
// day(): '' = leer, null = nicht lesbar, sonst JJJJ-MM-TT.
const day = (v) => {
  if (v == null || v === '') return '';
  const raw = String(v).trim();
  const d = /^\\d{4}-\\d{2}-\\d{2}(T.*)?$/.test(raw) ? DateTime.fromISO(raw.slice(0, 10)) : null;
  return d && d.isValid ? d.toISODate() : null;
};
const actions = {};
rows('Find actions').forEach((a) => { actions[a.id] = a; });
const todayIso = today.toISODate();
const actionOver = (o) => {
  const id = links(o['Aktion'])[0];
  if (!id) return false;
  const a = actions[id];
  if (!a || a['Aktiv'] !== true) return true;
  const until = day(a['Gültig bis']);
  if (until === null) return true;
  return !!until && until < todayIso;
};
// #136: Angebote aus Kanal-Positionen haben kein Paket. Name wie in agent-tools (Kanäle mit „ + “).
const offerName = (o) => {
  let pos = [];
  try { pos = JSON.parse(o['Positionen'] || '[]'); } catch (e) { pos = []; }
  const names = Array.isArray(pos) ? pos.map((p) => String((p && p.name) || '').trim()).filter(Boolean) : [];
  return names.length ? names.join(' + ') : (pkgName[(o['Paket'] || [])[0]] || '');
};
const out = [];
rows('Find sent offers').forEach((o) => {
  const lead = (o['Lead'] || [])[0];
  if (!lead || !open.has(lead)) return;
  const mine = fus.filter((f) => Array.isArray(f['Angebot']) && f['Angebot'].includes(o.id));
  const offerMail = mine.find((f) => f['Stufe'] === 'offer' && f['Status'] === 'sent' && f['Empfänger']);
  if (!offerMail) return;
  if (actionOver(o)) return;
  const gap = campGaps[leadCamp[lead]] || gaps;
  const sentAt = DateTime.fromISO(o['Gesendet am']).setZone(tz).startOf('day');
  const daysSince = Math.floor(today.diff(sentAt, 'days').days);
  // Versanddatum oder Zeitzone nicht lesbar: Tage unbekannt, also kein Follow-up (sonst gälte jeder Abstand als erreicht)
  if (!Number.isFinite(daysSince)) return;
  // „Gültig bis“ des Angebots, das kein Datum ist: FU2 entfällt wie bei einem abgelaufenen Angebot, und
  // {{gueltig_bis}} bleibt leer (blockiert eine Vorlage, die es nennt), statt „Invalid DateTime“ zu senden.
  const untilDay = day(o['Gültig bis']);
  const validUntil = untilDay ? DateTime.fromISO(untilDay, { zone: tz }).startOf('day') : null;
  const done = (s) => mine.some((f) => f['Stufe'] === s && f['Status'] === 'sent');
  let prevOk = true;
  for (let n = 1; n <= 3; n++) {
    const stage = 'fu' + n;
    if (done(stage)) { prevOk = true; continue; }
    if (!prevOk) break;
    if (daysSince < gap[n - 1]) break;
    if (n === 2 && (untilDay === null || (validUntil && validUntil < today))) { prevOk = true; continue; }
    out.push({ json: {
      zweck: stage,
      lead_id: lead,
      empfaenger: offerMail['Empfänger'],
      fu_id: 'fu:' + o['Angebot-ID'] + ':' + stage,
      angebot_id: o.id,
      vars: {
        paket: offerName(o),
        gueltig_bis: validUntil ? validUntil.toFormat('dd.MM.yyyy') : '',
      },
    } });
    break;
  }
});
return out;`
    }
  },
  output: [{ json: { zweck: 'fu1', lead_id: 'recTESTLEAD000001', empfaenger: 'anna@example.com', fu_id: 'fu:call-TEST-0001:create_offer:2:fu1', angebot_id: 'recOFFER000000001', vars: { paket: 'Paket M', gueltig_bis: '27.11.2026' } } }]
});

const sendMail = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.4,
  config: {
    name: 'Send follow-up',
    parameters: { source: 'database', workflowId: MAIL_WF, mode: 'each', options: { waitForSubWorkflow: true } }
  },
  output: [{ json: { ok: true, data: { fu_id: 'fu:call-TEST-0001:create_offer:2:fu1', status: 'sent' } } }]
});

const note = sticky('## Follow-up-Sequenz (FU1–FU3)\nMo–Fr 10:00 (Europe/Berlin). Für Angebote mit Status "sent" und offenem Lead (proposal_pending, negotiating, verbally_closed; kein DNC).\nAbstände aus Kampagnen.„Follow-up Abstände Tage“ der Kampagne des Leads, sonst Config.fu_abstand_tage (Tage nach Versand des Angebots).\nKein Follow-up, wenn die Aktion des Angebots vorbei oder abgeschaltet ist (#231). Versand über "StepSales – Mail senden"; FU-ID = fu:<Angebot-ID>:fuN (kein Doppelversand).\nAntworten der Kunden werden nicht automatisch ausgewertet – Lead-Status von Hand pflegen.', [weekdays10, loadConfig, plan], { color: 4 });

export default workflow('stepsales-follow-up-sequenz', 'StepSales – Follow-up-Sequenz')
  .add(weekdays10)
  .to(loadConfig)
  .to(findOffers)
  .to(findFollowups)
  .to(findLeads)
  .to(findPackages)
  .to(findCampaigns)
  .to(findActions)
  .to(plan)
  .to(sendMail)
  .add(note)
  .group('Daten laden', [loadConfig, findOffers, findFollowups, findLeads, findPackages, findCampaigns, findActions], { description: 'Config, versendete Angebote, bisherige Follow-ups, offene Leads, Paketnamen, Kampagnen, Aktionen.' });
