// Oberfläche der StepSales Kommandozentrale. Liest nur /api/summary.
// Alle Werte aus der Antwort gehen über textContent in die Seite, nie als HTML.
'use strict';

const REFRESH_MS = 60_000;

const LABELS = {
  outcome: {
    closed: 'Abschluss', second_appointment_booked: 'Zweittermin gebucht', offer_promised: 'Angebot zugesagt',
    material_promised: 'Unterlagen zugesagt', callback_agreed: 'Rückruf vereinbart', no_fit: 'Passt nicht',
    no_interest: 'Kein Interesse', dnc_requested: 'Sperrwunsch', wrong_person: 'Falsche Person',
    voicemail: 'Mailbox', no_answer: 'Nicht abgehoben', failed: 'Fehlgeschlagen',
  },
  lead: {
    new: 'Neu', reached: 'Erreicht', qualified: 'Qualifiziert', proposal_pending: 'Angebot offen',
    second_call_scheduled: 'Zweittermin geplant', negotiating: 'In Verhandlung', verbally_closed: 'Mündlich zugesagt',
    payment_pending: 'Zahlung offen', paid: 'Bezahlt', onboarding_pending: 'Abfrage offen', fulfilled: 'Erfüllt',
    closed_lost: 'Verloren', no_fit: 'Passt nicht', dnc: 'Gesperrt (DNC)', inactive: 'Inaktiv',
  },
  offer: {
    draft: 'Entwurf', sent: 'Gesendet', accepted: 'Angenommen', payment_pending: 'Zahlung offen',
    paid: 'Bezahlt', rejected: 'Abgelehnt', expired: 'Abgelaufen',
  },
  payment: {
    pending: 'Offen', paid: 'Bezahlt', failed: 'Fehlgeschlagen', expired: 'Abgelaufen',
    refunded: 'Erstattet', amount_mismatch: 'Betrag weicht ab',
  },
  level: { critical: 'Kritisch', error: 'Fehler', warn: 'Warnung', info: 'Info' },
};
const label = (group, key) => LABELS[group][key] || key || '(leer)';

const MODE = {
  ready: ['good', '✓', 'Wählbereit'],
  stopped: ['critical', '■', 'Gestoppt'],
  config_error: ['critical', '✕', 'Config-Fehler'],
  outside_window: ['neutral', '⏸', 'Pause'],
  unknown: ['serious', '?', 'Unbekannt'],
};
const LEVEL_BADGE = { critical: ['critical', '✕'], error: ['critical', '!'], warn: ['warning', '!'], info: ['neutral', 'i'] };

const int = new Intl.NumberFormat('de-DE');
const eur = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const pct = new Intl.NumberFormat('de-DE', { style: 'percent', maximumFractionDigits: 0 });

const $ = (id) => document.getElementById(id);
function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === 'class') node.className = value;
    else if (key === 'text') node.textContent = value;
    else if (key === 'data') Object.assign(node.dataset, value);
    else node.setAttribute(key, value);
  }
  for (const child of [].concat(children)) if (child) node.append(child);
  return node;
}
const setText = (id, value) => { $(id).textContent = value; };
const fill = (id, nodes) => $(id).replaceChildren(...nodes);
const badge = (kind, icon, text) => el('span', { class: `badge badge-${kind}`, data: { icon }, text });

const state = { scope: 'all', data: null, dataAt: null, loaded: false, timer: null, timezone: 'Europe/Berlin' };

function timeFormat(options) {
  try {
    return new Intl.DateTimeFormat('de-DE', { ...options, timeZone: state.timezone });
  } catch {
    return new Intl.DateTimeFormat('de-DE', options);
  }
}
const clock = (iso) => (iso ? timeFormat({ hour: '2-digit', minute: '2-digit', second: '2-digit' }).format(new Date(iso)) : '–');
const dateTime = (iso) => (iso ? timeFormat({ day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }).format(new Date(iso)) : '–');
const dayLabel = (date) => new Intl.DateTimeFormat('de-DE', { weekday: 'short', day: '2-digit', month: '2-digit', timeZone: 'UTC' }).format(new Date(`${date}T12:00:00Z`));

function banner(kind, title, text) {
  return el('div', { class: `banner banner-${kind}`, role: kind === 'critical' ? 'alert' : 'status' }, [
    el('div', {}, [el('strong', { text: `${title} ` }), document.createTextNode(text)]),
  ]);
}

function renderBanners(data, fetchError) {
  const list = [];
  if (fetchError) list.push(banner('critical', 'Keine Verbindung zum Dashboard.', fetchError));
  if (data && data.source && !data.source.ok) {
    const stale = data.source.stale ? ` Die Zahlen unten sind von ${clock(data.dataAt)} und können veraltet sein.` : ' Es liegen keine Daten vor.';
    list.push(banner('critical', 'Airtable-Abfrage fehlgeschlagen.', `${data.source.error}.${stale}`));
  }
  if (data && data.truncated && data.truncated.length) {
    list.push(banner('warning', 'Abfragegrenze erreicht.', `Tabelle ${data.truncated.join(', ')} ist größer als die Abfragegrenze. Die Zahlen dazu sind Untergrenzen.`));
  }
  if (data && data.mode && data.mode.testOnly) {
    list.push(banner('info', 'Testbetrieb.', `Der Dispatcher wählt nur Testdaten-Leads: ${data.mode.testOnlyReasons.join('; ')}.`));
  }
  fill('banners', list);
}

function renderTiles(d) {
  const [kind, icon, text] = MODE[d.mode.state] || MODE.unknown;
  $('mode-badge').replaceWith(Object.assign(badge(kind, icon, text), { id: 'mode-badge' }));
  setText('mode-reason', `${d.mode.reason}. Anrufzeit ${d.mode.windowStart}–${d.mode.windowEnd} (${d.mode.timezone}).`);

  const { configured, busy, free } = d.lines;
  setText('lines-busy', int.format(busy));
  setText('lines-configured', int.format(configured));
  const share = configured > 0 ? Math.min(1, busy / configured) : 0;
  $('lines-fill').style.width = `${Math.round(share * 100)}%`;
  $('lines-fill').classList.toggle('full', configured > 0 && busy >= configured);
  $('lines-meter').setAttribute('aria-label', `${busy} von ${configured} Leitungen belegt`);
  setText('lines-note', busy > configured ? `${busy - configured} mehr als eingestellt` : `${int.format(free)} frei`);

  const t = d.calls.today;
  setText('calls-today', int.format(t.total));
  const parts = [`${int.format(t.answered)} abgehoben`, `${int.format(t.notReached)} nicht erreicht`];
  if (t.running) parts.push(`${int.format(t.running)} laufen`);
  if (t.stuck) parts.push(`${int.format(t.stuck)} ohne Ergebnis`);
  setText('calls-today-note', parts.join(' · '));

  const finished = t.total - t.running - t.stuck;
  setText('answer-rate', t.answerRate === null ? '–' : pct.format(t.answerRate));
  setText('answer-rate-note', t.answerRate === null ? 'Noch kein Anruf mit Ergebnis' : `${int.format(t.answered)} von ${int.format(finished)} mit Ergebnis`);
  setText('fail-rate', t.failRate === null ? '–' : pct.format(t.failRate));
  setText('fail-rate-note', t.failRate === null ? 'Noch kein Anruf mit Ergebnis' : `${int.format(t.failed)} von ${int.format(finished)} mit Ergebnis`);

  const o = d.errors.open;
  const serious = o.critical + o.error;
  setText('errors-open', int.format(serious));
  setText('errors-open-note', `${int.format(o.critical)} kritisch · ${int.format(o.error)} Fehler · ${int.format(o.warn)} Warnungen`);
}

function showTooltip(target, lines) {
  const tip = $('tooltip');
  tip.replaceChildren(el('strong', { text: lines[0] }), ...lines.slice(1).map((text) => el('span', { text })));
  tip.hidden = false;
  const box = target.getBoundingClientRect();
  const width = tip.offsetWidth;
  tip.style.left = `${Math.max(8, Math.min(window.innerWidth - width - 8, box.left + box.width / 2 - width / 2))}px`;
  tip.style.top = `${Math.max(8, box.top - tip.offsetHeight - 6)}px`;
}
const hideTooltip = () => { $('tooltip').hidden = true; };

function renderDays(d) {
  const days = d.calls.perDay;
  const max = Math.max(...days.map((x) => x.total));
  fill('table-days', days.map((x) => el('tr', {}, [
    el('td', { text: dayLabel(x.date) }),
    el('td', { class: 'num', text: int.format(x.total) }),
    el('td', { class: 'num', text: int.format(x.answered) }),
    el('td', { class: 'num', text: int.format(x.failed) }),
  ])));
  if (max === 0) {
    fill('chart-days', [el('p', { class: 'empty', text: 'In den letzten 7 Tagen gab es keine Anrufe.' })]);
    return;
  }
  // Achse auf eine runde Zahl; Beschriftung nur am Höchstwert und heute, der Rest steht in Tooltip und Tabelle.
  const magnitude = 10 ** Math.floor(Math.log10(max));
  const step = [1, 2, 5, 10].map((m) => m * magnitude).find((s) => max / s <= 5);
  const top = Math.ceil(max / step) * step;
  const plot = el('div', { class: 'plot' });
  for (const tick of [top, top / 2]) {
    if (!Number.isInteger(tick)) continue;
    const line = el('div', { class: 'gridline' }, el('span', { text: int.format(tick) }));
    line.style.bottom = `${(tick / top) * 100}%`;
    plot.append(line);
  }
  const todayIndex = days.length - 1;
  const maxIndex = days.findIndex((x) => x.total === max);
  days.forEach((x, i) => {
    const column = el('i');
    column.style.height = `${(x.total / top) * 100}%`;
    const text = [`${int.format(x.total)} Anrufe`, dayLabel(x.date), `${int.format(x.answered)} abgehoben`, `${int.format(x.failed)} fehlgeschlagen`];
    const bar = el('button', { class: 'bar', type: 'button', 'aria-label': text.join(', ') }, [
      (i === todayIndex || i === maxIndex) && x.total > 0 ? el('b', { text: int.format(x.total) }) : null,
      column,
    ]);
    bar.addEventListener('pointerenter', () => showTooltip(column, text));
    bar.addEventListener('focus', () => showTooltip(column, text));
    bar.addEventListener('pointerleave', hideTooltip);
    bar.addEventListener('blur', hideTooltip);
    plot.append(bar);
  });
  const axis = el('div', { class: 'axis', 'aria-hidden': 'true' }, days.map((x, i) => el('span', { class: i === todayIndex ? 'today' : '', text: i === todayIndex ? 'Heute' : dayLabel(x.date).slice(0, 2) })));
  fill('chart-days', [plot, axis]);
}

function hbars(id, rows, emptyText) {
  if (!rows.length) {
    fill(id, [el('p', { class: 'empty', text: emptyText })]);
    $(id).style.display = 'block';
    return;
  }
  $(id).style.display = '';
  const max = Math.max(...rows.map((r) => r.count));
  fill(id, rows.flatMap((r) => {
    const bar = el('div', { class: 'fill' });
    bar.style.width = `${(r.count / max) * 100}%`;
    return [el('span', { class: 'label', text: r.label }), el('div', { class: 'track' }, bar), el('span', { class: 'n', text: int.format(r.count) })];
  }));
}

function statTile(title, value, note) {
  return el('article', { class: 'tile' }, [el('h2', { text: title }), el('p', { class: 'value', text: int.format(value) }), el('p', { class: 'note', text: note })]);
}

function renderQueue(d) {
  const q = d.queue;
  setText('queue-sub', `Leads, die der Dispatcher wählen darf. Obergrenze: ${int.format(q.maxAttempts)} Versuche je Lead.`);
  fill('queue', [
    statTile('Jetzt wählbar', q.dialableNow, 'fällig und im Zeitfenster'),
    statTile('Später geplant', q.waiting, 'nächster Versuch liegt in der Zukunft'),
    statTile('Rückrufe fällig', q.callbacksDue, q.callbacksOverdue ? `davon ${int.format(q.callbacksOverdue)} länger als 60 Minuten überfällig` : 'keiner überfällig'),
    statTile('Rückrufe geplant', q.callbacksScheduled, 'Zeitpunkt noch nicht erreicht'),
    statTile('Rückruf vereinbart, Lead gesperrt', q.callbacksBlocked, q.callbacksBlocked ? 'wird nicht angerufen, bitte prüfen' : 'keiner'),
    statTile('Zweittermine', q.secondCalls, 'werden zum Termin gewählt'),
  ]);
}

function leadLink(d, id, text) {
  const a = el('a', { href: `${d.airtable.base}/${d.airtable.tables.leads}/${encodeURIComponent(id)}`, target: '_blank', rel: 'noopener noreferrer', text: text || id });
  return a;
}

function renderReview(d) {
  setText('review-count', d.review.count ? `(${int.format(d.review.count)})` : '');
  if (!d.review.items.length) {
    fill('review', [el('tr', {}, el('td', { colspan: '5', class: 'empty', text: 'Keine gesperrten Leads mit Fehlernotiz.' }))]);
    return;
  }
  fill('review', d.review.items.map((r) => el('tr', {}, [
    el('td', {}, [leadLink(d, r.id, r.firma), r.test ? el('span', { class: 'tag', text: 'Test' }) : null]),
    el('td', { text: label('lead', r.status) }),
    el('td', { class: 'wide', text: r.note }),
    el('td', { class: 'nowrap', text: dateTime(r.lastAttempt) }),
    el('td', { class: 'num', text: int.format(r.attempts) }),
  ])));
}

const kv = (id, rows, emptyText) => fill(id, rows.length
  ? rows.map(([k, v]) => el('tr', {}, [el('td', { text: k }), el('td', { text: v })]))
  : [el('tr', {}, el('td', { class: 'empty', text: emptyText }))]);

function renderMoney(d) {
  const o = d.offers;
  const hints = [];
  if (o.expiringSoon) hints.push(`${int.format(o.expiringSoon)} laufen in 2 Tagen ab`);
  if (o.overdueOpen) hints.push(`${int.format(o.overdueOpen)} mit abgelaufener Frist noch offen`);
  setText('offers-sub', `${int.format(o.openCount)} offen, zusammen ${eur.format(o.openValue)}${hints.length ? ` · ${hints.join(' · ')}` : ''}`);
  kv('offers', o.byStatus.map((s) => [label('offer', s.status), int.format(s.count)]), 'Noch keine Angebote.');

  const p = d.payments;
  const problems = [];
  if (p.mismatch) problems.push(`${int.format(p.mismatch)} mit abweichendem Betrag`);
  if (p.failed) problems.push(`${int.format(p.failed)} fehlgeschlagen`);
  setText('payments-sub', `${eur.format(p.pendingAmount)} offen · ${eur.format(p.paidAmount)} bezahlt${problems.length ? ` · ${problems.join(' · ')}` : ''}`);
  kv('payments', p.byStatus.map((s) => [label('payment', s.status), int.format(s.count)]), 'Noch keine Zahlungen.');

  kv('onboarding', [
    ['Bezahlt, Abfrage noch nicht versendet', int.format(d.onboarding.paid)],
    ['Abfrage offen', int.format(d.onboarding.pending)],
    ['Erfüllt', int.format(d.onboarding.fulfilled)],
  ], '');
}

function renderErrors(d) {
  const items = d.errors.items;
  setText('errors-count', items.length ? `(${int.format(items.length)})` : '');
  if (!items.length) {
    fill('errors', [el('tr', {}, el('td', { colspan: '6', class: 'empty', text: 'Keine offenen Einträge.' }))]);
    return;
  }
  fill('errors', items.map((e) => {
    const [kind, icon] = LEVEL_BADGE[e.level] || LEVEL_BADGE.info;
    const detail = [e.short, e.message].filter(Boolean).join(' – ');
    const ids = [e.leadId && `Lead ${e.leadId}`, e.callId && `Anruf ${e.callId}`].filter(Boolean).join(' · ');
    return el('tr', {}, [
      el('td', { class: 'nowrap', text: dateTime(e.time) }),
      el('td', {}, badge(kind, icon, label('level', e.level))),
      el('td', { text: e.source }),
      el('td', { text: e.workflow }),
      el('td', { class: 'wide' }, [document.createTextNode(detail), ids ? el('div', { class: 'muted', text: ids }) : null]),
      el('td', { text: e.alertSent ? 'gesendet' : 'nicht gesendet' }),
    ]);
  }));
}

function render(d) {
  state.timezone = d.mode.timezone;
  renderTiles(d);
  renderDays(d);
  const finished = d.calls.outcomes.reduce((sum, o) => sum + o.count, 0);
  setText('outcomes-sub', `Letzte 7 Tage, ${int.format(finished)} Anrufe mit Ergebnis`);
  hbars('outcomes', d.calls.outcomes.map((o) => ({ label: label('outcome', o.key), count: o.count })), 'Noch keine Anrufe mit Ergebnis.');
  renderQueue(d);
  renderReview(d);
  renderMoney(d);
  const totalLeads = d.pipeline.reduce((sum, p) => sum + p.count, 0);
  setText('pipeline-sub', `${int.format(totalLeads)} Leads im gewählten Filter`);
  hbars('pipeline', d.pipeline.map((p) => ({ label: label('lead', p.status), count: p.count })), 'Keine Leads im gewählten Filter.');
  renderErrors(d);
  setText('viewer', d.viewer ? `Angemeldet: ${d.viewer}` : '');
  $('content').hidden = false;
}

function renderAge() {
  if (!state.dataAt) {
    if (state.loaded) setText('data-age', 'Kein Datenstand');
    return;
  }
  const seconds = Math.max(0, Math.round((Date.now() - Date.parse(state.dataAt)) / 1000));
  const ago = seconds < 90 ? `vor ${seconds} s` : `vor ${Math.round(seconds / 60)} min`;
  setText('data-age', `Datenstand ${clock(state.dataAt)} (${ago})`);
}

async function load() {
  $('content').classList.add('loading');
  $('refresh').disabled = true;
  let fetchError = '';
  try {
    // Ist die Access-Sitzung abgelaufen, antwortet Cloudflare mit einer Weiterleitung zur Anmeldung.
    const response = await fetch(`/api/summary?scope=${encodeURIComponent(state.scope)}`, { redirect: 'manual', cache: 'no-store' });
    if (response.type === 'opaqueredirect' || response.status === 401 || response.status === 403) {
      fetchError = 'Die Anmeldung ist abgelaufen. Bitte die Seite neu laden und erneut anmelden.';
    } else {
      const data = await response.json();
      if (data.lines) {
        state.data = data;
        state.dataAt = data.dataAt;
        render(data);
        renderBanners(data, '');
      } else {
        renderBanners(data, '');
        if (!state.data) $('content').hidden = true;
      }
    }
  } catch {
    fetchError = 'Der Server antwortet nicht oder die Verbindung ist unterbrochen. Nächster Versuch in einer Minute.';
  }
  if (fetchError) renderBanners(state.data, fetchError);
  state.loaded = true;
  renderAge();
  $('content').classList.remove('loading');
  $('refresh').disabled = false;
}

function schedule() {
  clearInterval(state.timer);
  state.timer = setInterval(() => { if (!document.hidden) load(); }, REFRESH_MS);
}

document.querySelectorAll('input[name="scope"]').forEach((input) => input.addEventListener('change', () => {
  state.scope = input.value;
  load();
}));
$('refresh').addEventListener('click', () => { load(); schedule(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) load(); });
window.addEventListener('scroll', hideTooltip, { passive: true });
setInterval(renderAge, 1000);
load();
schedule();
