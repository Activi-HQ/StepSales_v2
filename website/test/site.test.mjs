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

  test(`${f}: keine offenen Platzhalter, Lieferant nur als Quelle auf der Art.-14-Seite`, () => {
    assert.doesNotMatch(html, /<…|&lt;|TODO|Lorem|BITTE ERGÄNZEN/);
    assert.doesNotMatch(html, /apify/i);
    // TheirStack steht nur im Abschnitt „Woher wir Ihre Daten haben“ (Vorgabe Adel, 2026-12-25; weicht von ADR-0030 ab)
    assert.equal((html.match(/theirstack/gi) ?? []).length, f === "datenschutz-kontakte.html" ? 1 : 0);
  });

  test(`${f}: Außenauftritt nach ADR-0017, Impressum und Datenschutz verlinkt`, () => {
    assert.match(html, /eine Marke der Step2Job GmbH/);
    assert.match(html, /href="\/impressum"/);
    assert.match(html, /href="\/datenschutz"/);
  });

  test(`${f}: nichts von fremden Servern, keine Skripte, keine Inline-Styles (CSP in _headers)`, () => {
    assert.doesNotMatch(html, /<iframe|<form|\sstyle="|<style/i);
    // Skripte nur aus eigenen Dateien, nie im HTML selbst; die Rechtstexte bleiben ganz ohne Skript
    const scripts = html.match(/<script[^>]*>/g) ?? [];
    for (const tag of scripts) assert.match(tag, /^<script src="\/[^"]+\.js"( defer)?>$/);
    assert.equal(scripts.length, f === "index.html" ? 4 : 0);
    assert.doesNotMatch(html, /<script[^>]*>[^<]/);
    assert.match(html, /<img src="\/logo\.svg" alt=""/);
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
  assert.match(read("datenschutz-kontakte.html"), /\b6 Monate nach dem letzten Kontakt/);
  const entwurf = readFileSync(join(pub, "..", "..", "docs", "compliance", "art14-seite-stepsales-net.md"), "utf8");
  assert.match(entwurf, /\*\*6 Monate\*\* nach dem letzten Kontakt/);
});

test("styles.css: Schriften und Bilder nur aus eigenen Dateien, die es gibt", () => {
  const urls = [...read("styles.css").matchAll(/url\("([^"]+)"\)/g)].map((m) => m[1]);
  assert.ok(urls.length >= 2);
  for (const url of urls) assert.ok(url.startsWith("/") && existsSync(join(pub, url)), url);
});
