# Website stepsales.net (#761)

Kurze Visitenkarte für StepSales, eine Marke der Step2Job GmbH. Nur statische Dateien in `public/`: kein Build, keine Skripte, keine Cookies, nichts von fremden Servern.

**Stand 2026-12-25: nicht veröffentlicht.** Die Rechtstexte sind Entwürfe von Claude, keine Rechtsberatung. Freigabe der Texte, Deploy und DNS-Änderung brauchen je ein „bestätige“.

## Seiten

| Adresse | Datei | Inhalt |
| --- | --- | --- |
| `/` | `index.html` | Startseite mit Ablauf, Hinweis für Angerufene, Kontakt |
| `/impressum` | `impressum.html` | Angaben nach § 5 DDG |
| `/datenschutz` | `datenschutz.html` | Datenschutzerklärung für Besucher der Website |
| `/datenschutz-kontakte` | `datenschutz-kontakte.html` | Information nach Art. 14 DSGVO (ADR-0027); Text aus [`docs/compliance/art14-seite-stepsales-net.md`](../docs/compliance/art14-seite-stepsales-net.md) |

Entscheidungen Denis (Seite „StepSales odluke“, 2026-12-25): Visitenkarte mit diesen Seiten, Code in `website/`, Hosting bei Cloudflare, Datenschutzhinweis vor dem ersten echten Anruf online, Firmenangaben von step2job.com.

## Woher die Angaben stammen

- Anschrift, Telefon, Geschäftsführerin, Register, Aufsichtsbehörde, „kein Datenschutzbeauftragter“: Impressum und Datenschutzerklärung auf step2job.com, gelesen am 2026-12-25.
- E-Mail `info@stepsales.net`: `Config.mail_signatur`.
- Farben: Blau `#0082ff` und dunkles Blau wie auf step2job.com. Kein Logo übernommen; „StepSales“ steht als Schriftzug. Schriften: die des Geräts.

## Regeln

- Außenauftritt: „StepSales, eine Marke der Step2Job GmbH“ (ADR-0017). Lieferanten von Anzeigendaten werden nicht genannt (ADR-0030).
- Keine Preise, Zahlen, Kunden oder Bewertungen.
- Die Frist „6 Monate“ auf `/datenschutz-kontakte` muss zu `Config.loeschfrist_nicht_kunde_monate` passen. Wer den Wert ändert, ändert am selben Tag die Seite und den Entwurf in `docs/compliance/`.
- Jede Textänderung läuft über einen PR und braucht die Freigabe von Denis.

## Prüfen und ansehen

```
node --test website/test/site.test.mjs
npx wrangler dev --config website/wrangler.jsonc
```

Der Test prüft: keine Platzhalter, kein Lieferantenname, alle internen Links haben ein Ziel, nichts von fremden Servern, Frist gleich wie im Entwurf.

## Veröffentlichen (nur nach „bestätige“)

1. Vorher prüfen, wo die DNS-Zone von `stepsales.net` liegt. `custom_domain` in `wrangler.jsonc` geht nur, wenn die Zone in Cloudflare liegt.
2. MX-, SPF- und DKIM-Einträge notieren. Der Deploy legt nur Einträge für `stepsales.net` und `www` an; die Mail-Einträge bleiben.
3. `npx wrangler deploy --config website/wrangler.jsonc`
4. Danach prüfen: alle vier Seiten ohne Anmeldung erreichbar, Testmail an `info@stepsales.net` kommt an.
5. Rückweg: `npx wrangler delete --config website/wrangler.jsonc` entfernt die Seite und die beiden Einträge.

## Offen vor dem Veröffentlichen

- Denis gibt die Texte frei. Auf `/datenschutz-kontakte` sind diese Stellen ein Entwurf ohne fachliche Prüfung: Rechtsgrundlage, Wortlaut zur Aufzeichnung, Empfänger und Übermittlung in Drittländer, Fristen (offene Fragen im Entwurf in `docs/compliance/`).
- Telefonnummer und E-Mail-Adresse für den Datenschutz bestätigen (übernommen von step2job.com und aus der Mail-Signatur).
- USt-IdNr. fehlt im Impressum; auf step2job.com steht auch keine.
