// Oberfläche des Kampagnen-Imports (#245): Texte und Ablauf. import.js läuft in node:vm mit einem kleinen Ersatz
// für den Browser. Alle Daten sind fiktiv.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

await import('../public/i18n.js');
const I18N = (globalThis as any).STEPSALES_I18N as Record<string, Record<string, string>>;
const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');
const js = read('../public/import.js');
const core = read('../../n8n/workflows/src/lib/kampagnen-import-core.js');

test('jeder Text des Imports existiert, auch zu jedem Code von Worker und n8n', () => {
  const used = new Set<string>();
  for (const m of js.matchAll(/'(import\.[a-zA-Z_.]+|banner\.[a-zA-Z]+)'/g)) if (!['import.art', 'import.reason'].includes(m[1])) used.add(m[1]);
  assert.ok(used.size > 25, String(used.size));
  const worker = [...read('../src/campaign-import.ts').matchAll(/'(import_[a-z_]+|not_configured)'/g)].map((m) => m[1]);
  const refused = [...core.matchAll(/refuse\(200, '([a-z_]+)'/g)].map((m) => m[1]);
  assert.ok(worker.length >= 5 && refused.length >= 4);
  for (const code of [...worker, ...refused, 'import_unvollstaendig', 'too_large']) used.add(`import.fail.${code}`);
  const kinds = [...core.matchAll(/art: '([a-z_]+)'/g), ...core.matchAll(/\badd\([^\n]*?, '([a-z_]+)'/g)].map((m) => m[1]);
  assert.ok(new Set(kinds).size >= 17, String(new Set(kinds).size));
  for (const kind of kinds) used.add(`import.art.${kind}`);
  for (const key of used) assert.ok(key in I18N.de, key);
});

test('import.js wird vor app.js geladen, schreibt kein HTML und kennt nur eine Adresse', () => {
  const html = read('../public/index.html');
  assert.ok(html.indexOf('src="/import.js" defer') > 0 && html.indexOf('src="/import.js" defer') < html.indexOf('src="/app.js" defer'));
  assert.ok(!/innerHTML|outerHTML|insertAdjacentHTML|document\.write/.test(js));
  assert.deepEqual([...js.matchAll(/\bfetch\('([^']+)'/g)].map((m) => m[1]), ['/api/campaign-import']);
  assert.ok(read('../public/app.js').includes("if (typeof drawImport === 'function') drawImport();"));
});

const FILE = { format_version: '0.1', kampagne: { id: 'TEST_K9' } };
const checked = (fall: string, over = {}) => ({ ok: true, data: { modus: 'nur_pruefen', fall, kampagnen_id: 'TEST_K9', wuerde_anlegen: { Kampagnen: [{ Kampagne: 'TEST Neu', Notiz: 'Import unvollständig: TEST' }] }, ...over } });
const written = { ok: true, data: { modus: 'schreiben', kampagnen_id: 'TEST_K9', protokoll: true } };

function page(answers: (object | Error | string)[], text = JSON.stringify(FILE)) {
  const node = (tag = ''): any => ({ tag, className: '', textContent: '', children: [], listeners: {} as Record<string, () => unknown>, hidden: false, disabled: false,
    addEventListener(type: string, job: () => unknown) { this.listeners[type] = job; }, replaceChildren(...n: any[]) { this.children = n; } });
  const nodes: Record<string, any> = {};
  const byId = (id: string) => (nodes[id] ??= node());
  const textOf = (n: any): string => [n.textContent, ...n.children.map(textOf)].join(' ');
  const sent: any[] = [];
  const asked: string[] = [];
  const world = { confirm: true, loads: 0 };
  const context = vm.createContext({
    I18N, console, document: { getElementById: byId }, $: byId, int: { format: String },
    t: (key: string, params: Record<string, unknown> = {}) => I18N.de[key].replace(/\{(\w+)\}/g, (_m, name) => String(params[name])),
    label: (group: string, key: string) => I18N.de[`${group}.${key}`] ?? key,
    el: (tag: string, props: any = {}, children: any = []) => Object.assign(node(tag), { textContent: props.text ?? '', children: [].concat(children).filter(Boolean) }),
    setText: (id: string, value: string) => { byId(id).textContent = value; },
    fill: (id: string, list: any[]) => byId(id).replaceChildren(...list),
    load: () => { world.loads += 1; },
    window: { confirm: (question: string) => { asked.push(question); return world.confirm; } },
    fetch: async (_path: string, init: RequestInit) => {
      sent.push(JSON.parse(String(init.body)));
      const answer = answers.shift();
      if (answer instanceof Error) throw answer;
      if (answer === 'login') return { type: 'opaqueredirect', status: 0, json: async () => null };
      return { type: 'basic', status: 200, json: async () => answer };
    },
  });
  vm.runInContext(js, context, { filename: 'import.js' });
  byId('import-file').files = [{ name: 'TEST.json', size: text.length, text: async () => text }];
  byId('import-test').checked = true;
  return { nodes, sent, asked, world, status: () => byId('import-status').textContent as string, result: () => textOf(byId('import-result')),
    check: () => byId('import-check').listeners.click(), write: () => byId('import-write').listeners.click(), pick: () => byId('import-file').listeners.change() };
}

test('Ablauf: erst prüfen, dann nach Rückfrage genau das Geprüfte schreiben, danach ist eine neue Prüfung nötig', async () => {
  for (const [fall, schreiben] of [['neu', 'anlegen'], ['ergaenzen', 'ergaenzen']]) {
    const p = page([checked(fall), written]);
    await p.write(); // ohne Prüfung passiert nichts
    assert.equal(p.sent.length, 0);
    await p.check();
    assert.deepEqual(p.sent[0], { datei: FILE, datei_name: 'TEST.json', testdaten: true });
    assert.equal(p.nodes['import-write'].hidden, false);
    assert.ok(p.result().includes('TEST Neu') && !p.result().includes('Import unvollständig'));
    p.world.confirm = false;
    await p.write();
    assert.equal(p.sent.length, 1);
    p.world.confirm = true;
    await p.write();
    assert.deepEqual(p.sent[1], { ...p.sent[0], schreiben });
    assert.equal(p.status(), I18N.de['import.done'].replace('{id}', 'TEST_K9'));
    assert.equal(p.nodes['import-write'].hidden, true);
    assert.equal(p.world.loads, 1);
    await p.write();
    assert.equal(p.sent.length, 2);
  }
});

test('ein Doppelklick schreibt nur einmal, und die Bedienung ist so lange gesperrt', async () => {
  const p = page([checked('neu'), written, written]);
  await p.check();
  const first = p.write();
  assert.equal(p.nodes['import-write'].disabled, true);
  assert.equal(p.nodes['import-check'].disabled, true);
  await Promise.all([first, p.write()]);
  assert.equal(p.sent.length, 2);
  assert.equal(p.nodes['import-check'].disabled, false);
});

test('ohne Antwort auf das Schreiben heißt es „unbekannt“, und der Knopf ist weg', async () => {
  const p = page([checked('neu'), new Error('Netz')]);
  await p.check();
  await p.write();
  assert.equal(p.status(), I18N.de['import.fail.import_unclear']);
  assert.equal(p.nodes['import-write'].hidden, true);
});

test('eine andere Datei verwirft die Prüfung', async () => {
  const p = page([checked('neu')]);
  await p.check();
  p.pick();
  assert.equal(p.nodes['import-write'].hidden, true);
  assert.equal(p.result().trim(), '');
});

test('Fehler: Feldliste, kaputte Datei, nichts zu tun, abgelaufene Sitzung; schreiben geht dann nicht', async () => {
  const cases: [any[], string | undefined, string, string][] = [
    [[{ ok: false, error: { code: 'bad_request', fehler: [{ pfad: '$.kampagne.start', art: 'fehlt' }], weitere: 3 } }], undefined, I18N.de['import.invalid'], '$.kampagne.start'],
    [[], '{kaputt', I18N.de['import.notJson'], ''],
    [[], '[]', I18N.de['import.notJson'], ''],
    [[checked('ergaenzen', { nichts_zu_tun: true, wuerde_anlegen: undefined })], undefined, I18N.de['import.nothing'].replace('{id}', 'TEST_K9'), ''],
    [[{ ok: false, error: { code: 'kampagne_nicht_entwurf' }, data: { status_in_airtable: 'Aktiv' } }], undefined, I18N.de['import.fail.kampagne_nicht_entwurf'].replace('{status}', 'Aktiv'), ''],
    [['login'], undefined, I18N.de['banner.session'], ''],
  ];
  for (const [answers, text, status, result] of cases) {
    const p = page(answers, text);
    await p.check();
    assert.equal(p.status(), status);
    assert.ok(p.result().includes(result));
    assert.equal(p.nodes['import-write'].hidden, true);
  }
});
