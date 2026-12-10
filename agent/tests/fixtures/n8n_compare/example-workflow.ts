import { workflow, node, trigger, ifElse, switchCase, newCredential, expr, sticky } from '@n8n/workflow-sdk';

// FIKTIVES BEISPIEL für agent/tests/test_n8n_compare_export.py (#283). Kein echter Workflow:
// Base, Tabelle, Credential-Namen und IDs sind erfunden.

const BASE = { __rl: true, mode: 'id', value: 'appFIKTIV00000001', cachedResultName: 'Beispiel' };
const T_ROWS = { __rl: true, mode: 'id', value: 'tblFIKTIV00000001', cachedResultName: 'Zeilen' };
const AT = { airtableTokenApi: newCredential('Beispiel Airtable') };
const PRE = `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
`;

const start = trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.4,
  config: { name: 'Every hour', parameters: { rule: { interval: [{ field: 'cronExpression', expression: '0 * * * *' }] } } },
  output: [{ json: {} }]
});

const readRows = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Read rows',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', base: BASE, table: T_ROWS, returnAll: true, filterByFormula: expr("{{ '{Status}=\\'' + $json.status + '\\'' }}"), options: { fields: ['Name', 'Status'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recFIKTIV00000001', Name: 'TEST Beispiel' } }]
});

const plan = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Plan',
    notes: 'Fiktiver Code-Node mit Umlauten, Emoji und Backslash.',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const rows = $('Read rows').all().map((i) => flat(i.json));
// Größe prüfen – 🔴 zählt als ein Zeichen
const clean = (s) => String(s || '').replace(/\\s+/g, ' ').trim();
const sep = ' · ';
return rows.map((r) => ({ json: { id: r.id, name: clean(r['Name']), mark: sep, kind: r['Status'] === 'neu' ? 'a' : 'b' } }));`
    }
  },
  output: [{ json: { id: 'recFIKTIV00000001', name: 'TEST Beispiel', kind: 'a' } }]
});

const hasRows = ifElse({
  version: 2.2,
  config: { name: 'Any rows?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.id }}'), operator: { type: 'string', operation: 'notEmpty', singleValue: true } }], combinator: 'and' } } }
});

const route = switchCase({
  version: 3.2,
  config: { name: 'Route kind', parameters: { mode: 'rules', rules: { values: [
    { outputKey: 'a', conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.kind }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'a' }], combinator: 'and' } },
    { outputKey: 'b', conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.kind }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'b' }], combinator: 'and' } }
  ] } } }
});

const send = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.2,
  config: { name: 'Send', onError: 'continueErrorOutput', parameters: { method: 'POST', url: 'https://example.invalid/hook', sendBody: true, specifyBody: 'json', jsonBody: expr('{{ JSON.stringify($json) }}'), options: {} } }
});

const join = node({
  type: 'n8n-nodes-base.merge',
  version: 3.2,
  config: { name: 'Join', parameters: { mode: 'append' } }
});

const done = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: { name: 'Done', parameters: { mode: 'runOnceForAllItems', jsCode: `return [{ json: { ok: true, count: $input.all().length } }];` } }
});

const failed = node({ type: 'n8n-nodes-base.noOp', version: 1, config: { name: 'Failed' } });
const empty = node({ type: 'n8n-nodes-base.noOp', version: 1, config: { name: 'Nothing to do' } });

const tail = join.to(done);

const note = sticky('## Beispiel (fiktiv)\nNur für Tests.', [start, readRows], { color: 4 });

export default workflow('example-workflow', 'Beispiel – Vergleich (fiktiv)')
  .add(start)
  .to(readRows)
  .to(plan.to(hasRows
    .onTrue(route
      .onCase(0, send.to(join.input(0)))
      .onCase(1, join.input(1)))
    .onFalse(empty)))
  .add(send.onError(failed))
  .add(tail)
  .add(note)
  .group('Lesen', [readRows, plan], { description: 'Zeilen lesen und planen.' });
