// #515: Telefonregel des Dashboards wie im Dispatcher. Alle Nummern fiktiv.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { BLOCKED_PHONE_PREFIXES, isDialablePhone } from '../src/airtable.ts';

test('nur deutsche Nummern ohne Sondernummern gelten als wählbar', () => {
  assert.equal(isDialablePhone('+49300000001'), true);
  assert.equal(isDialablePhone('030 0000001'.replace(/^0/, '+49')), true);
  assert.equal(isDialablePhone('+41440000001'), false);
  assert.equal(isDialablePhone('+499000000001'), false);
  assert.equal(isDialablePhone('+491805000001'), false);
  // #533: trunk 0 after +49 ("+49 (0)180 …") is never dialable.
  assert.equal(isDialablePhone('+49 (0)180 5000001'), false);
  assert.equal(isDialablePhone('+49 (0)30 0000001'), true);
  assert.equal(isDialablePhone('+49 030 0000001'), true);
  assert.equal(isDialablePhone(''), false);
});

test('Liste der Sondernummern gleich wie im Dispatcher', () => {
  const src = readFileSync(new URL('../../n8n/workflows/src/dispatcher.ts', import.meta.url), 'utf8');
  const m = src.match(/BLOCKED_PHONE_PREFIXES = \[([^\]]*)\]/);
  assert.ok(m, 'Liste im Dispatcher fehlt');
  const list = [...m[1].matchAll(/'([^']+)'/g)].map((x) => x[1]);
  assert.deepEqual(list, BLOCKED_PHONE_PREFIXES);
});
