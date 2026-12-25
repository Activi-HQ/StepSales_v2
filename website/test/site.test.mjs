// Prüft die Regeln aus #761 an den fertigen Dateien: node --test website/test/
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const pub = join(dirname(fileURLToPath(import.meta.url)), "..", "public");
const pages = readdirSync(pub).filter((f) => f.endsWith(".html"));
const read = (f) => readFileSync(join(pub, f), "utf8");

test("alle vier Seiten und die Fehlerseite sind da", () => {
  for (const f of ["index.html", "impressum.html", "datenschutz.html", "datenschutz-kontakte.html", "404.html"]) {
    assert.ok(pages.includes(f), f);
  }
});

for (const f of pages) {
  const html = read(f);

  test(`${f}: keine offenen Platzhalter, kein Lieferantenname (ADR-0030)`, () => {
    assert.doesNotMatch(html, /<…|&lt;|TODO|Lorem/);
    assert.doesNotMatch(html, /theirstack|apify/i);
  });

  test(`${f}: Außenauftritt nach ADR-0017, Impressum und Datenschutz verlinkt`, () => {
    assert.match(html, /eine Marke der Step2Job GmbH/);
    assert.match(html, /href="\/impressum"/);
    assert.match(html, /href="\/datenschutz"/);
  });

  test(`${f}: nichts von fremden Servern, keine Skripte, keine Inline-Styles (CSP in _headers)`, () => {
    assert.doesNotMatch(html, /<script|<iframe|<form|\sstyle="|<style/i);
    for (const [, url] of html.matchAll(/(?:href|src)="([^"]+)"/g)) {
      if (/^(mailto:|tel:|#)/.test(url) || url.startsWith("https://stepsales.net/")) continue;
      assert.ok(url.startsWith("/"), `externe Adresse: ${url}`);
      const path = url.split("#")[0];
      const file = path === "/" ? "index.html" : path.includes(".") ? path : `${path}.html`;
      assert.ok(existsSync(join(pub, file)), `Ziel fehlt: ${url}`);
    }
  });
}

test("Löschfrist auf der Art.-14-Seite stimmt mit dem Entwurf überein (Config.loeschfrist_nicht_kunde_monate = 6)", () => {
  assert.match(read("datenschutz-kontakte.html"), /6 Monate nach dem letzten Kontakt/);
  const entwurf = readFileSync(join(pub, "..", "..", "docs", "compliance", "art14-seite-stepsales-net.md"), "utf8");
  assert.match(entwurf, /\*\*6 Monate\*\* nach dem letzten Kontakt/);
});
