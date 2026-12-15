// Laufende Abrufe teilen (inflight.ts, #222).
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';

import { resetInflightForTests, shareInflight } from '../src/inflight.ts';

beforeEach(() => resetInflightForTests());

test('nach einer Zeitüberschreitung beim Warten: liegt der Stand inzwischen vor, liest die wartende Anfrage nicht selbst', async () => {
  let stand: string | undefined;
  void shareInflight('k', 1000, () => new Promise<string>(() => {})); // hängt für immer
  let ownReads = 0;
  setTimeout(() => { stand = 'aus dem Zwischenspeicher'; }, 20); // trifft während des Wartens ein
  const result = await shareInflight('k', 60, async () => { ownReads += 1; return 'selbst gelesen'; }, () => stand);
  assert.equal(result, 'aus dem Zwischenspeicher');
  assert.equal(ownReads, 0);
});

test('nach einer Zeitüberschreitung ohne Stand liest die wartende Anfrage selbst', async () => {
  void shareInflight('k', 1000, () => new Promise<string>(() => {}));
  const result = await shareInflight('k', 40, async () => 'selbst gelesen', () => undefined);
  assert.equal(result, 'selbst gelesen');
});

test('lösen mehrere Anfragen nacheinander einen hängenden Abruf ab, wartet keine länger als zweimal die Wartezeit', async () => {
  const WAIT = 80;
  const hang = () => new Promise<string>(() => {});
  void shareInflight('k', WAIT, hang); // hängt für immer
  // Drei Anfragen, deren eigener Abruf ebenfalls hängt: Sie lösen einander im Abstand der Wartezeit ab.
  for (let i = 0; i < 3; i += 1) void shareInflight('k', WAIT, hang);
  const started = Date.now();
  const result = await shareInflight('k', WAIT, async () => 'selbst gelesen');
  const waited = Date.now() - started;
  assert.equal(result, 'selbst gelesen');
  // Ohne Gesamtgrenze wären es vier Wartezeiten (320 ms); mit ihr zwei (160 ms).
  assert.ok(waited < 3 * WAIT, `gewartet: ${waited} ms`);
  assert.ok(waited >= WAIT, `gewartet: ${waited} ms`);
});
