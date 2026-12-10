#!/usr/bin/env node
// Vergleicht eine aus n8n exportierte Workflow-Definition mit dem Quelltext in src/ (#283).
//
//   node n8n/workflows/scripts/compare_export.mjs --export <datei.json> --source n8n/workflows/src/<name>.ts
//   node n8n/workflows/scripts/compare_export.mjs --source-only --source n8n/workflows/src/<name>.ts
//
// Ohne Netz, ohne Zugangsdaten. Liest zwei Dateien und schreibt nichts.
// Ausgabe je Code-Node: Länge (Zeichen) und SHA-256 für Quelltext und n8n; dazu Unterschiede bei
// Nodes (Typ, Version, Parameter, Credential-Name, Eigenschaften wie onError oder notes),
// Verbindungen, Notizen und Gruppen.
// Ende mit 0 = gleich, 1 = Abweichung, 2 = Fehler (Datei unlesbar, Quelltext nicht auswertbar, eine
// Seite ohne Nodes). Wurde nichts verglichen, endet der Vergleich nie mit 0. Nur --help und
// --source-only vergleichen nichts und enden mit 0, wenn sie ihre Ausgabe schreiben konnten.
// Schalter: --json (Ergebnis als JSON), --values (abweichende Werte zeigen), --source-only (nur die
// Code-Nodes des Quelltexts mit Länge und SHA-256, ohne Export).
//
// Die Export-Datei wird nur als JSON gelesen, nie ausgeführt. Der Quelltext wird ausgeführt, und
// zwar mit einem kleinen Nachbau des Workflow-SDK (node, trigger, ifElse, switchCase, sticky, expr,
// newCredential, workflow().add/.to/.group): als --source deshalb nur Dateien aus dem eigenen Repo
// übergeben. Der Nachbau deckt nur ab, was die Quelltexte in src/ benutzen; bei allem anderen
// bricht er ab, statt zu raten. Er ersetzt nicht `validate_workflow` von n8n.
// Schritte und Grenzen: docs/runbooks/n8n-abgleich.md.
//
// Nur als Kommandozeile gedacht: Die Datei startet den Vergleich bei jedem Aufruf, gleich unter
// welchem Pfad oder Link sie liegt. Nicht aus anderem Code importieren.
//
// Exportierte Definitionen gehören nicht ins Repo (Credential-IDs, Namen, Daten).

import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';

const SDK_NAMES = [
  'workflow', 'node', 'trigger', 'sticky', 'placeholder', 'newCredential', 'ifElse', 'switchCase', 'merge',
  'splitInBatches', 'nextBatch', 'languageModel', 'memory', 'tool', 'outputParser', 'embedding', 'embeddings',
  'vectorStore', 'retriever', 'documentLoader', 'textSplitter', 'reranker', 'fromAi', 'expr',
];
// Felder eines Nodes, die n8n selbst vergibt und die im Quelltext nicht stehen.
const NODE_IGNORED = new Set(['id', 'position', 'webhookId', 'name', 'type', 'typeVersion', 'parameters', 'credentials']);
// Felder in config, die keine Eigenschaft des gespeicherten Nodes sind.
const CONFIG_IGNORED = new Set(['name', 'parameters', 'credentials', 'position', 'pinData', 'subnodes']);
const CODE_KEYS = ['jsCode', 'pythonCode'];
const STICKY = 'n8n-nodes-base.stickyNote';

class Unsupported extends Error {}

// ---------------------------------------------------------------------------------------------
// Nachbau des SDK: baut aus dem Quelltext Nodes, Verbindungen und Gruppen.
// ---------------------------------------------------------------------------------------------

function edgeKey(e) {
  return JSON.stringify([e.from, e.type, e.output, e.to, e.type, e.input]);
}

class Chain {
  constructor({ head, tail, members, edges, origin }) {
    this.head = head; // { node, input } oder null
    this.tail = tail; // { node, output } oder null (nach einer Verzweigung nicht eindeutig)
    this.members = members; // Map name -> Node
    this.edges = edges; // Map key -> Kante
    this.origin = origin; // Node, auf dem onTrue/onFalse/onCase/onError weiterbauen
  }

  static of(def) {
    return new Chain({
      head: { node: def, input: 0 },
      tail: { node: def, output: 0 },
      members: new Map([[def.key, def]]),
      edges: new Map(),
      origin: def,
    });
  }

  merged(other, extraEdges, patch) {
    const members = new Map(this.members);
    const edges = new Map(this.edges);
    if (other) {
      for (const [k, v] of other.members) {
        if (members.has(k) && members.get(k) !== v) throw new Unsupported(`Node-Name doppelt vergeben: ${v.name}`);
        members.set(k, v);
      }
      for (const [k, v] of other.edges) edges.set(k, v);
    }
    for (const e of extraEdges) edges.set(edgeKey(e), e);
    return new Chain({ head: this.head, tail: this.tail, members, edges, origin: this.origin, ...patch });
  }

  to(target) {
    if (Array.isArray(target)) throw new Unsupported('.to([…]) mit Liste wird vom Nachbau nicht unterstützt');
    const t = asChain(target);
    if (!this.tail) throw new Unsupported('.to() nach einer Verzweigung: Ausgang nicht eindeutig');
    if (!t.head) throw new Unsupported('.to() auf ein Ziel ohne Eingang');
    const edge = { from: this.tail.node.key, type: 'main', output: this.tail.output, to: t.head.node.key, input: t.head.input };
    return this.merged(t, [edge], { tail: t.tail, origin: null });
  }

  branch(output, target, what) {
    if (!this.origin) throw new Unsupported(`${what} auf einer Kette statt auf einem Node`);
    const t = asChain(target);
    const edge = { from: this.origin.key, type: 'main', output, to: t.head.node.key, input: t.head.input };
    return this.merged(t, [edge], { tail: null });
  }

  onTrue(target) { return this.branch(0, target, '.onTrue()'); }
  onFalse(target) { return this.branch(1, target, '.onFalse()'); }
  onCase(index, target) {
    if (!Number.isInteger(index) || index < 0) throw new Unsupported('.onCase() braucht eine Zahl ab 0');
    return this.branch(index, target, '.onCase()');
  }
  onError(target) {
    // Fehlerausgang = der Ausgang nach den regulären. Belegt nur für Nodes mit einem regulären Ausgang.
    if (!this.origin || this.origin.outputs !== 1) throw new Unsupported('.onError() nur für Nodes mit einem Ausgang nachgebaut');
    return this.branch(1, target, '.onError()');
  }
  input(index) {
    if (this.members.size !== 1) throw new Unsupported('.input() auf einer Kette statt auf einem Node');
    return new Chain({ ...this, head: { node: this.head.node, input: index } });
  }
  output(index) {
    if (this.members.size !== 1) throw new Unsupported('.output() auf einer Kette statt auf einem Node');
    return new Chain({ ...this, tail: { node: this.tail.node, output: index } });
  }
}

function asChain(value) {
  if (value instanceof Chain) return value;
  throw new Unsupported('Ziel ist kein Node aus dem SDK');
}

function buildSdk() {
  let stickyCount = 0;
  const warnings = [];

  const makeNode = (kind, arg, forcedType, outputs) => {
    if (!arg || typeof arg !== 'object') throw new Unsupported(`${kind}() ohne Objekt`);
    const config = arg.config || {};
    const type = forcedType || arg.type;
    if (!type) throw new Unsupported(`${kind}() ohne type`);
    if (!config.name) throw new Unsupported(`${kind}() ohne config.name (${type}): automatische Namen sind nicht nachgebaut`);
    for (const k of Object.keys(arg)) {
      if (!['type', 'version', 'config', 'output'].includes(k)) warnings.push(`${config.name}: unbekanntes Feld „${k}“ im Quelltext, nicht verglichen`);
    }
    const props = {};
    for (const [k, v] of Object.entries(config)) if (!CONFIG_IGNORED.has(k)) props[k] = v;
    const credentials = {};
    for (const [k, v] of Object.entries(config.credentials || {})) credentials[k] = v && v.__credential ? v.name : String(v);
    return Chain.of({
      key: config.name,
      name: config.name,
      type,
      typeVersion: arg.version,
      parameters: config.parameters || {},
      credentials,
      props,
      outputs,
    });
  };

  const unsupported = (name) => () => { throw new Unsupported(`${name}() ist im Nachbau des SDK nicht enthalten`); };
  const sdk = Object.fromEntries(SDK_NAMES.map((n) => [n, unsupported(n)]));

  sdk.node = (arg) => makeNode('node', arg, null, 1);
  sdk.trigger = (arg) => makeNode('trigger', arg, null, 1);
  sdk.ifElse = (arg) => makeNode('ifElse', arg, 'n8n-nodes-base.if', 2);
  sdk.switchCase = (arg) => makeNode('switchCase', arg, 'n8n-nodes-base.switch', null);
  sdk.newCredential = (name) => ({ __credential: true, name: String(name) });
  sdk.expr = (text) => (String(text).startsWith('=') ? String(text) : '=' + String(text));
  sdk.sticky = (content, _nodes, options) => {
    stickyCount += 1;
    const parameters = { content: String(content) };
    if (options && options.color !== undefined) parameters.color = options.color;
    return Chain.of({ key: `\u0000sticky ${stickyCount}`, name: null, type: STICKY, typeVersion: 1, parameters, credentials: {}, props: {}, outputs: 0 });
  };
  sdk.workflow = (id, name) => {
    const wf = { id, name, members: new Map(), edges: new Map(), groups: [], current: null };
    const absorb = (chain) => {
      for (const [k, v] of chain.members) {
        if (wf.members.has(k) && wf.members.get(k) !== v) throw new Unsupported(`Node-Name doppelt vergeben: ${v.name}`);
        wf.members.set(k, v);
      }
      for (const [k, v] of chain.edges) wf.edges.set(k, v);
    };
    const builder = {
      __workflow: wf,
      add(target) {
        const chain = asChain(target);
        absorb(chain);
        wf.current = chain;
        return builder;
      },
      to(target) {
        if (!wf.current) throw new Unsupported('workflow().to() vor .add()');
        wf.current = wf.current.to(target);
        absorb(wf.current);
        return builder;
      },
      group(groupName, members, options) {
        if (!Array.isArray(members)) throw new Unsupported('.group() ohne Liste');
        const nodeNames = [];
        for (const member of members) {
          const chain = asChain(member);
          // Ein Mitglied kann eine Kette sein (a.to(b)): dann gehören alle ihre Nodes zur Gruppe.
          if (chain.members.size > 1) {
            warnings.push(`Gruppe „${groupName}“: ein Mitglied ist eine Kette, alle ${chain.members.size} Nodes der Kette aufgenommen (für das SDK nicht an n8n belegt)`);
          }
          for (const def of chain.members.values()) {
            if (def.type === STICKY) throw new Unsupported(`Gruppe „${groupName}“: Notiz als Mitglied ist nicht nachgebaut`);
            if (!nodeNames.includes(def.name)) nodeNames.push(def.name);
          }
        }
        wf.groups.push({
          name: String(groupName),
          nodeNames,
          description: options && options.description !== undefined ? String(options.description) : '',
        });
        return builder;
      },
    };
    return builder;
  };
  return { sdk, warnings };
}

function evaluateSource(text, label = 'Quelltext') {
  let body = text.replace(/^\s*import\s*\{[^}]*\}\s*from\s*['"]@n8n\/workflow-sdk['"];?\s*$/m, '');
  if (/^\s*import\s/m.test(body)) throw new Unsupported(`${label}: weiterer import, nicht nachgebaut`);
  if (!/^export default /m.test(body)) throw new Unsupported(`${label}: „export default workflow(…)“ fehlt`);
  body = body.replace(/^export default /m, 'return ');
  const { sdk, warnings } = buildSdk();
  let result;
  try {
    result = new Function(...SDK_NAMES, `"use strict";\n${body}`)(...SDK_NAMES.map((n) => sdk[n]));
  } catch (err) {
    if (err instanceof Unsupported) throw new Unsupported(`${label}: ${err.message}`);
    throw new Unsupported(`${label}: nicht auswertbar (${err && err.name}: ${err && err.message})`);
  }
  if (!result || !result.__workflow) throw new Unsupported(`${label}: export default liefert keinen Workflow`);
  const wf = result.__workflow;
  const nodes = [];
  const stickies = [];
  for (const def of wf.members.values()) (def.type === STICKY ? stickies : nodes).push(def);
  if (!nodes.length) throw new Unsupported(`${label}: der Workflow enthält keine Nodes, nichts zu vergleichen`);
  return { name: wf.name, nodes, stickies, edges: [...wf.edges.values()], groups: wf.groups, warnings };
}

// ---------------------------------------------------------------------------------------------
// Export aus n8n lesen.
// ---------------------------------------------------------------------------------------------

function findWorkflow(value, depth = 0) {
  if (depth > 6 || value === null || typeof value !== 'object') return null;
  if (Array.isArray(value)) {
    for (const item of value) {
      const hit = findWorkflow(item, depth + 1);
      if (hit) return hit;
    }
    return null;
  }
  if (Array.isArray(value.nodes) && value.connections && typeof value.connections === 'object') return value;
  // Ausgabe eines MCP-Werkzeugs: [{ type: 'text', text: '<JSON>' }]
  if (typeof value.text === 'string' && value.text.trimStart().startsWith('{')) {
    try {
      const hit = findWorkflow(JSON.parse(value.text), depth + 1);
      if (hit) return hit;
    } catch { /* kein JSON: weiter suchen */ }
  }
  for (const key of Object.keys(value)) {
    const hit = findWorkflow(value[key], depth + 1);
    if (hit) return hit;
  }
  return null;
}

function readExport(text, label = 'Export') {
  let data;
  try {
    data = JSON.parse(text);
  } catch (err) {
    throw new Unsupported(`${label}: kein gültiges JSON (${err.message})`);
  }
  const wf = findWorkflow(data);
  if (!wf) throw new Unsupported(`${label}: keine Workflow-Definition gefunden (nodes und connections fehlen)`);
  const nodes = [];
  const stickies = [];
  for (const raw of wf.nodes) {
    const credentials = {};
    for (const [k, v] of Object.entries(raw.credentials || {})) credentials[k] = v && typeof v === 'object' ? String(v.name ?? '') : String(v);
    const props = {};
    for (const [k, v] of Object.entries(raw)) if (!NODE_IGNORED.has(k)) props[k] = v;
    const def = { key: raw.name, name: raw.name, type: raw.type, typeVersion: raw.typeVersion, parameters: raw.parameters || {}, credentials, props };
    if (raw.type === STICKY) {
      const parameters = { content: String((raw.parameters || {}).content ?? '') };
      if ((raw.parameters || {}).color !== undefined) parameters.color = raw.parameters.color;
      stickies.push({ ...def, parameters });
    } else {
      nodes.push(def);
    }
  }
  if (!nodes.length) throw new Unsupported(`${label}: die Definition enthält keine Nodes, nichts zu vergleichen`);
  if (nodes.some((n) => typeof n.name !== 'string' || !n.name)) throw new Unsupported(`${label}: Node ohne Namen`);
  const edges = [];
  for (const [from, byType] of Object.entries(wf.connections)) {
    for (const [type, outputs] of Object.entries(byType || {})) {
      (outputs || []).forEach((targets, output) => {
        for (const t of targets || []) edges.push({ from, type, output, to: t.node, toType: t.type, input: t.index });
      });
    }
  }
  const groups = (wf.nodeGroups || []).map((g) => ({ name: String(g.name), nodeNames: [...(g.nodeNames || [])], description: String(g.description ?? '') }));
  const meta = {};
  for (const k of ['id', 'name', 'active', 'isArchived', 'versionId', 'activeVersionId', 'updatedAt']) if (wf[k] !== undefined) meta[k] = wf[k];
  if (wf.settings !== undefined) meta.settings = wf.settings;
  return { name: wf.name, nodes, stickies, edges, groups, meta, hasGroups: Array.isArray(wf.nodeGroups) };
}

// ---------------------------------------------------------------------------------------------
// Vergleichen.
// ---------------------------------------------------------------------------------------------

function fingerprint(text) {
  return { length: [...text].length, sha256: createHash('sha256').update(text, 'utf8').digest('hex') };
}

function firstDifference(a, b) {
  const x = [...a];
  const y = [...b];
  let i = 0;
  while (i < x.length && i < y.length && x[i] === y[i]) i += 1;
  const before = x.slice(0, i);
  const line = before.filter((c) => c === '\n').length + 1;
  const column = i - (before.lastIndexOf('\n') + 1) + 1;
  return { index: i, line, column };
}

function isPlain(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function short(v) {
  const s = v === undefined ? '(fehlt)' : JSON.stringify(v);
  return s.length > 160 ? s.slice(0, 157) + '…' : s;
}

// Liefert die Pfade, an denen zwei Werte abweichen. Reihenfolge von Schlüsseln zählt nicht, die von Listen schon.
function diffPaths(a, b, path, out, skip) {
  if (skip && skip(path)) return;
  if (isPlain(a) && isPlain(b)) {
    for (const k of [...new Set([...Object.keys(a), ...Object.keys(b)])].sort()) diffPaths(a[k], b[k], path ? `${path}.${k}` : k, out, skip);
    return;
  }
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) {
      out.push({ path, source: `Liste mit ${a.length}`, n8n: `Liste mit ${b.length}`, values: [a, b] });
      return;
    }
    a.forEach((item, i) => diffPaths(item, b[i], `${path}[${i}]`, out, skip));
    return;
  }
  if (a === b) return;
  if (typeof a === 'number' && typeof b === 'number' && Number.isNaN(a) && Number.isNaN(b)) return;
  out.push({ path, source: a === undefined ? '(fehlt)' : typeof a, n8n: b === undefined ? '(fehlt)' : typeof b, values: [a, b] });
}

function isCodePath(path) {
  return CODE_KEYS.includes(path);
}

function stickyKey(s) {
  return JSON.stringify([s.parameters.content, s.parameters.color ?? null]);
}

function compare(source, exported) {
  const findings = [];
  const add = (area, text, detail) => findings.push({ area, text, ...(detail ? { detail } : {}) });

  if (source.name !== exported.name && exported.name !== undefined) add('Workflow', `Name weicht ab: Quelltext „${source.name}“, n8n „${exported.name}“`);

  const src = new Map(source.nodes.map((n) => [n.name, n]));
  const live = new Map(exported.nodes.map((n) => [n.name, n]));
  if (live.size !== exported.nodes.length) add('Nodes', 'n8n-Export enthält einen Node-Namen mehrfach');
  for (const name of src.keys()) if (!live.has(name)) add('Nodes', `nur im Quelltext: ${name}`);
  for (const name of live.keys()) if (!src.has(name)) add('Nodes', `nur in n8n: ${name}`);

  const code = [];
  for (const [name, s] of src) {
    const l = live.get(name);
    if (!l) continue;
    if (s.type !== l.type) add('Nodes', `${name}: Typ ${s.type} im Quelltext, ${l.type} in n8n`);
    if (s.typeVersion !== l.typeVersion) add('Nodes', `${name}: Version ${s.typeVersion} im Quelltext, ${l.typeVersion} in n8n`);
    for (const key of CODE_KEYS) {
      const a = s.parameters[key];
      const b = l.parameters[key];
      if (typeof a !== 'string' && typeof b !== 'string') continue;
      const row = { node: name, field: key, source: typeof a === 'string' ? fingerprint(a) : null, n8n: typeof b === 'string' ? fingerprint(b) : null };
      row.equal = typeof a === 'string' && typeof b === 'string' && a === b;
      if (!row.equal && typeof a === 'string' && typeof b === 'string') row.firstDifference = firstDifference(a, b);
      code.push(row);
      if (!row.equal) {
        const where = row.firstDifference ? `, erste Abweichung Zeile ${row.firstDifference.line}, Spalte ${row.firstDifference.column}` : '';
        add('Code', `${name}: ${key} weicht ab${where}`);
      }
    }
    const paramDiffs = [];
    diffPaths(s.parameters, l.parameters, '', paramDiffs, isCodePath);
    for (const d of paramDiffs) add('Parameter', `${name}: parameters.${d.path} (Quelltext ${d.source}, n8n ${d.n8n})`, { source: short(d.values[0]), n8n: short(d.values[1]) });
    const credDiffs = [];
    diffPaths(s.credentials, l.credentials, '', credDiffs);
    for (const d of credDiffs) add('Credentials', `${name}: ${d.path} – Quelltext ${short(d.values[0])}, n8n ${short(d.values[1])}`);
    const propDiffs = [];
    diffPaths(s.props, l.props, '', propDiffs);
    for (const d of propDiffs) add('Eigenschaften', `${name}: ${d.path} (Quelltext ${d.source}, n8n ${d.n8n})`, { source: short(d.values[0]), n8n: short(d.values[1]) });
  }
  for (const [name, l] of live) {
    if (src.has(name)) continue;
    for (const key of CODE_KEYS) {
      if (typeof l.parameters[key] === 'string') code.push({ node: name, field: key, source: null, n8n: fingerprint(l.parameters[key]), equal: false });
    }
  }
  for (const [name, s] of src) {
    if (live.has(name)) continue;
    for (const key of CODE_KEYS) {
      if (typeof s.parameters[key] === 'string') code.push({ node: name, field: key, source: fingerprint(s.parameters[key]), n8n: null, equal: false });
    }
  }

  const srcEdges = new Set(source.edges.map((e) => `${e.from} [${e.type} ${e.output}] → ${e.to} [${e.type} ${e.input}]`));
  const liveEdges = new Set(exported.edges.map((e) => `${e.from} [${e.type} ${e.output}] → ${e.to} [${e.toType} ${e.input}]`));
  for (const e of [...srcEdges].sort()) if (!liveEdges.has(e)) add('Verbindungen', `nur im Quelltext: ${e}`);
  for (const e of [...liveEdges].sort()) if (!srcEdges.has(e)) add('Verbindungen', `nur in n8n: ${e}`);

  const count = (list) => {
    const m = new Map();
    for (const s of list) m.set(stickyKey(s), (m.get(stickyKey(s)) || 0) + 1);
    return m;
  };
  const srcNotes = count(source.stickies);
  const liveNotes = count(exported.stickies);
  for (const [k, n] of srcNotes) if ((liveNotes.get(k) || 0) < n) add('Notizen', 'Notiz nur im Quelltext oder mit anderem Text bzw. anderer Farbe');
  for (const [k, n] of liveNotes) if ((srcNotes.get(k) || 0) < n) add('Notizen', 'Notiz nur in n8n oder mit anderem Text bzw. anderer Farbe');

  if (exported.hasGroups || source.groups.length) {
    const sg = new Map(source.groups.map((g) => [g.name, g]));
    const lg = new Map(exported.groups.map((g) => [g.name, g]));
    for (const name of sg.keys()) if (!lg.has(name)) add('Gruppen', `nur im Quelltext: ${name}`);
    for (const name of lg.keys()) if (!sg.has(name)) add('Gruppen', `nur in n8n: ${name}`);
    for (const [name, g] of sg) {
      const l = lg.get(name);
      if (!l) continue;
      const a = [...g.nodeNames].sort();
      const b = [...l.nodeNames].sort();
      if (JSON.stringify(a) !== JSON.stringify(b)) add('Gruppen', `${name}: andere Nodes`, { source: short(a), n8n: short(b) });
      if (g.description !== l.description) add('Gruppen', `${name}: Beschreibung weicht ab`, { source: short(g.description), n8n: short(l.description) });
    }
  }

  return {
    equal: findings.length === 0,
    counts: {
      nodesSource: source.nodes.length,
      nodesN8n: exported.nodes.length,
      codeNodes: code.length,
      codeEqual: code.filter((c) => c.equal).length,
      edgesSource: srcEdges.size,
      edgesN8n: liveEdges.size,
      notesSource: source.stickies.length,
      notesN8n: exported.stickies.length,
      groupsSource: source.groups.length,
      groupsN8n: exported.groups.length,
    },
    code,
    findings,
    warnings: source.warnings,
    meta: exported.meta,
  };
}

// ---------------------------------------------------------------------------------------------
// Kommandozeile.
// ---------------------------------------------------------------------------------------------

function report(result, files, showValues) {
  const lines = [];
  lines.push(`Quelltext: ${files.source}`);
  lines.push(`Export:    ${files.export}`);
  const m = result.meta || {};
  const metaParts = [];
  for (const k of ['id', 'versionId', 'updatedAt', 'active', 'isArchived', 'activeVersionId']) if (m[k] !== undefined) metaParts.push(`${k}=${m[k]}`);
  if (metaParts.length) lines.push(`n8n:       ${metaParts.join(' · ')}`);
  if (m.settings !== undefined) lines.push(`Einstellungen in n8n (stehen nicht im Quelltext, von Hand gegen die Übersicht prüfen): ${JSON.stringify(m.settings)}`);
  lines.push('');
  lines.push(`Code-Nodes: ${result.counts.codeEqual} von ${result.counts.codeNodes} gleich`);
  for (const c of result.code) {
    const side = (f) => (f ? `${String(f.length).padStart(6)} Zeichen  ${f.sha256}` : '     –  (fehlt)');
    lines.push(`  ${c.equal ? 'gleich   ' : 'ABWEICHUNG'} ${c.node} (${c.field})`);
    lines.push(`      Quelltext ${side(c.source)}`);
    lines.push(`      n8n       ${side(c.n8n)}`);
  }
  lines.push('');
  const c = result.counts;
  lines.push(`Nodes: Quelltext ${c.nodesSource}, n8n ${c.nodesN8n} · Verbindungen: Quelltext ${c.edgesSource}, n8n ${c.edgesN8n} · Notizen: ${c.notesSource}/${c.notesN8n} · Gruppen: ${c.groupsSource}/${c.groupsN8n}`);
  if (result.warnings.length) {
    lines.push('');
    lines.push('Hinweise:');
    for (const w of result.warnings) lines.push(`  - ${w}`);
  }
  lines.push('');
  if (result.equal) {
    lines.push('Ergebnis: gleich');
  } else {
    lines.push(`Ergebnis: ${result.findings.length} Abweichung(en)`);
    for (const f of result.findings) {
      lines.push(`  - [${f.area}] ${f.text}`);
      if (showValues && f.detail) {
        lines.push(`      Quelltext: ${f.detail.source}`);
        lines.push(`      n8n:       ${f.detail.n8n}`);
      }
    }
    if (!showValues && result.findings.some((f) => f.detail)) lines.push('  (Werte mit --values anzeigen; nicht in Tickets oder PRs kopieren, wenn sie Daten enthalten)');
  }
  return lines.join('\n') + '\n';
}

function parseArgs(argv) {
  const args = { json: false, values: false, sourceOnly: false };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--export') args.export = argv[++i];
    else if (a === '--source') args.source = argv[++i];
    else if (a === '--json') args.json = true;
    else if (a === '--values') args.values = true;
    else if (a === '--source-only') args.sourceOnly = true;
    else if (a === '--help' || a === '-h') args.help = true;
    else throw new Unsupported(`unbekanntes Argument: ${a}`);
  }
  return args;
}

const USAGE = [
  'Aufruf: node compare_export.mjs --export <datei.json> --source <src/name.ts> [--json] [--values]',
  '        node compare_export.mjs --source-only --source <src/name.ts> [--json]',
  '',
].join('\n');

function sourceFingerprints(source) {
  const rows = [];
  for (const n of source.nodes) {
    for (const key of CODE_KEYS) {
      if (typeof n.parameters[key] === 'string') rows.push({ node: n.name, field: key, ...fingerprint(n.parameters[key]) });
    }
  }
  return rows;
}

function sourceReport(source, file) {
  const lines = [`Quelltext: ${file}`, `Workflow:  ${source.name}`, ''];
  const rows = sourceFingerprints(source);
  lines.push(`Code-Nodes: ${rows.length}`);
  for (const r of rows) lines.push(`  ${String(r.length).padStart(6)} Zeichen  ${r.sha256}  ${r.node} (${r.field})`);
  lines.push('');
  lines.push(`Nodes: ${source.nodes.length} · Verbindungen: ${source.edges.length} · Notizen: ${source.stickies.length} · Gruppen: ${source.groups.length}`);
  for (const w of source.warnings) lines.push(`Hinweis: ${w}`);
  return lines.join('\n') + '\n';
}

function main(argv) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (err) {
    process.stderr.write(`${err.message}\n${USAGE}`);
    return 2;
  }
  if (args.help) {
    process.stdout.write(USAGE);
    return 0;
  }
  if (!args.source || (!args.export && !args.sourceOnly) || (args.export && args.sourceOnly)) {
    process.stderr.write(USAGE);
    return 2;
  }
  if (args.sourceOnly) {
    try {
      const source = evaluateSource(readFileSync(args.source, 'utf8'), basename(args.source));
      if (args.json) {
        const summary = {
          name: source.name,
          code: sourceFingerprints(source),
          nodes: source.nodes.map((n) => n.name),
          edges: source.edges.length,
          notes: source.stickies.length,
          groups: source.groups.map((g) => g.name),
          warnings: source.warnings,
        };
        process.stdout.write(JSON.stringify(summary, null, 2) + '\n');
      } else {
        process.stdout.write(sourceReport(source, args.source));
      }
      return 0;
    } catch (err) {
      process.stderr.write(`Fehler: ${err.message}\n`);
      return 2;
    }
  }
  let result;
  try {
    const source = evaluateSource(readFileSync(args.source, 'utf8'), basename(args.source));
    const exported = readExport(readFileSync(args.export, 'utf8'), basename(args.export));
    result = compare(source, exported);
  } catch (err) {
    process.stderr.write(`Fehler: ${err.message}\n`);
    return 2;
  }
  if (args.json) {
    const findings = args.values ? result.findings : result.findings.map(({ detail, ...rest }) => rest);
    process.stdout.write(JSON.stringify({ ...result, findings }, null, 2) + '\n');
  } else {
    process.stdout.write(report(result, { source: args.source, export: args.export }, args.values));
  }
  return result.equal ? 0 : 1;
}

// Kein Vergleich von import.meta.url mit process.argv[1]: Der schlug bei Pfaden mit „#“ oder „%“ und
// bei einem Start über einen Link fehl, und das Skript endete dann mit 0, ohne etwas zu vergleichen.
try {
  process.exitCode = main(process.argv.slice(2));
} catch (err) {
  process.stderr.write(`Fehler: ${err && err.message}\n`);
  process.exitCode = 2;
}
