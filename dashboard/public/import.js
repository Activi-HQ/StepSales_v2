// Kampagnen-Import auf der Seite „Kampagnen“ (#245): Datei wählen, prüfen, Vorschau, bestätigen, schreiben.
// Wird vor app.js geladen und benutzt dessen Helfer (t, el, fill, label …) erst beim Aufruf. Alle Werte gehen über
// textContent in die Seite, nie als HTML. Geschrieben wird genau das Objekt, das geprüft wurde.
'use strict';

const IMPORT_MAX_FILE_BYTES = 5_000_000;
/** Technische Notiz des Imports („Import unvollständig …“); in der Vorschau wäre sie irreführend. */
const IMPORT_HIDDEN_FIELD = 'Notiz';
const importState = { checked: null, preview: null, errors: null, message: null, busy: false };

const importInput = () => document.getElementById('import-file');

/** Neue Datei oder anderes Kennzeichen: Die alte Prüfung gilt nicht mehr. */
function resetImport() {
  Object.assign(importState, { checked: null, preview: null, errors: null, message: null });
  drawImport();
}

/** Schickt eine Anfrage und liefert die Antwort des Workers; Netz- und Sitzungsfehler als { code }. */
async function postImport(body) {
  try {
    const response = await fetch('/api/campaign-import', {
      method: 'POST', redirect: 'manual', cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (response.type === 'opaqueredirect') return { ok: false, code: 'session' };
    const answer = await response.json().catch(() => null);
    if (answer && typeof answer.ok === 'boolean') return answer;
    if (response.status === 401 || response.status === 403) return { ok: false, code: 'session' };
  } catch { /* unten: keine lesbare Antwort */ }
  return { ok: false, code: body.schreiben ? 'import_unclear' : 'import_unreachable' };
}

function importFailure(answer) {
  const code = answer.code || answer.error?.code || 'error';
  importState.errors = Array.isArray(answer.error?.fehler) ? { list: answer.error.fehler, more: answer.error.weitere || 0 } : null;
  if (importState.errors) return { kind: 'critical', key: 'import.invalid' };
  if (code === 'session') return { kind: 'critical', key: 'banner.session' };
  const params = { code, status: answer.data?.status_in_airtable ?? '', step: answer.data?.fehlgeschlagen ?? '' };
  return { kind: 'critical', key: Object.hasOwn(I18N.de, `import.fail.${code}`) ? `import.fail.${code}` : 'import.failed', params };
}

/** Führt einen Schritt aus und hält die Bedienung so lange gesperrt. */
async function importStep(progressKey, job) {
  if (importState.busy) return;
  Object.assign(importState, { busy: true, errors: null, message: { kind: 'info', key: progressKey } });
  drawImport();
  try {
    importState.message = await job();
  } finally {
    importState.busy = false;
    drawImport();
  }
}

function checkImport() {
  const file = importInput().files?.[0];
  Object.assign(importState, { checked: null, preview: null });
  return importStep('import.checking', async () => {
    if (!file) return { kind: 'warning', key: 'import.noFile' };
    if (file.size > IMPORT_MAX_FILE_BYTES) return { kind: 'critical', key: 'import.fail.too_large' };
    let datei;
    try {
      datei = JSON.parse(await file.text());
    } catch {
      return { kind: 'critical', key: 'import.notJson' };
    }
    if (typeof datei !== 'object' || datei === null || Array.isArray(datei)) return { kind: 'critical', key: 'import.notJson' };
    const request = { datei, datei_name: file.name, testdaten: $('import-test').checked };
    const answer = await postImport(request);
    if (!answer.ok) return importFailure(answer);
    importState.preview = answer.data;
    if (answer.data.nichts_zu_tun) return { kind: 'info', key: 'import.nothing', params: { id: answer.data.kampagnen_id } };
    importState.checked = { ...request, schreiben: answer.data.fall === 'neu' ? 'anlegen' : 'ergaenzen' };
    return { kind: 'info', key: answer.data.fall === 'neu' ? 'import.readyNew' : 'import.readyAdd', params: { id: answer.data.kampagnen_id } };
  });
}

async function writeImport() {
  const request = importState.checked;
  if (!request || importState.busy) return;
  const id = importState.preview.kampagnen_id;
  if (!window.confirm(t(request.schreiben === 'anlegen' ? 'import.askNew' : 'import.askAdd', { id }))) return;
  await importStep('import.writing', async () => {
    const answer = await postImport(request);
    // Nach jedem Versuch ist eine neue Prüfung nötig: Nichts wird ein zweites Mal geschickt, ohne den Stand zu kennen.
    Object.assign(importState, { checked: null, preview: null });
    if (!answer.ok) return importFailure(answer);
    return { kind: answer.data.protokoll === false ? 'warning' : 'info', key: answer.data.protokoll === false ? 'import.doneNoLog' : 'import.done', params: { id } };
  });
  load();
}

// --- Anzeige ---------------------------------------------------------------

const importValue = (value) => (Array.isArray(value) ? value.join(', ') : typeof value === 'boolean' ? t(value ? 'import.yes' : 'import.no') : String(value));

function importRecord(name, fields, open) {
  const rows = Object.entries(fields).filter(([key]) => key !== IMPORT_HIDDEN_FIELD);
  if (!rows.length) return null;
  return el('details', { class: 'table-view', ...(open ? { open: '' } : {}) }, [
    el('summary', { text: name }),
    el('table', {}, el('tbody', {}, rows.map(([key, value]) => el('tr', {}, [el('td', { text: key }), el('td', { class: 'wide import-text', text: importValue(value) })])))),
  ]);
}

function importPreview(data) {
  const nodes = [];
  const add = data.wuerde_ergaenzen?.Kampagnen;
  const addNode = add ? importRecord(data.kampagnen_id, add, true) : null;
  if (addNode) nodes.push(el('h3', { text: t('import.fill') }), addNode);
  for (const table of ['Kampagnen', 'Leitfäden', 'Lead-Regeln', 'Aktionen']) {
    const records = data.wuerde_anlegen?.[table] ?? [];
    if (!records.length) continue;
    nodes.push(el('h3', { text: `${table} (${int.format(records.length)})` }));
    for (const r of records) nodes.push(importRecord(r.Kampagne ?? r.Leitfaden ?? r.Regel ?? r.Aktion ?? table, r, table === 'Kampagnen'));
  }
  if (data.wuerde_anhaengen) nodes.push(el('p', { class: 'note', text: t('import.attach', { name: data.wuerde_anhaengen.name }) }));
  const different = data.vergleich?.kampagne?.abweichend ?? [];
  if (different.length) nodes.push(el('p', { class: 'note', text: t('import.different', { fields: different.join(', ') }) }));
  const skipped = data.nicht_uebernommen ?? [];
  if (skipped.length) {
    nodes.push(el('details', { class: 'table-view' }, [
      el('summary', { text: t('import.skipped', { n: int.format(skipped.length) }) }),
      el('table', {}, el('tbody', {}, skipped.map((s) => el('tr', {}, [el('td', { text: s.pfad }), el('td', { class: 'wide', text: label('import.reason', s.grund) })])))),
    ]));
  }
  return nodes;
}

function importErrors({ list, more }) {
  const rows = list.map((e) => el('tr', {}, [
    el('td', { text: e.pfad }),
    el('td', { class: 'wide', text: [label('import.art', e.art), e.erlaubt === undefined ? '' : t('import.allowed', { values: importValue(e.erlaubt) }), e.erwartet === undefined ? '' : t('import.expected', { values: importValue(e.erwartet) })].filter(Boolean).join(' · ') }),
  ]));
  return [
    el('div', { class: 'table-wrap' }, el('table', {}, [
      el('thead', {}, el('tr', {}, [el('th', { text: t('import.col.field') }), el('th', { text: t('import.col.problem') })])),
      el('tbody', {}, rows),
    ])),
    ...(more ? [el('p', { class: 'note', text: t('import.more', { n: int.format(more) }) })] : []),
  ];
}

/** Zeichnet alles unter der Dateiauswahl neu; setLang() in app.js ruft es nach einem Sprachwechsel auf. */
function drawImport() {
  if (!importInput()) return; // ältere index.html: Der Rest der Seite läuft weiter
  const { message, preview, errors, checked, busy } = importState;
  for (const id of ['import-file', 'import-test', 'import-check']) $(id).disabled = busy;
  setText('import-status', message ? t(message.key, message.params) : '');
  $('import-status').className = `import-status import-${message ? message.kind : 'info'}`;
  fill('import-result', errors ? importErrors(errors) : preview ? importPreview(preview) : []);
  const write = $('import-write');
  write.hidden = !checked;
  write.disabled = busy;
  if (checked) write.textContent = t(checked.schreiben === 'anlegen' ? 'import.create' : 'import.add');
}

importInput()?.addEventListener('change', resetImport);
// Leeren vor der Auswahl: Sonst meldet der Browser dieselbe, inzwischen geänderte Datei nicht als neu.
importInput()?.addEventListener('click', () => { importInput().value = ''; resetImport(); });
document.getElementById('import-test')?.addEventListener('change', resetImport);
document.getElementById('import-check')?.addEventListener('click', checkImport);
document.getElementById('import-write')?.addEventListener('click', writeImport);
