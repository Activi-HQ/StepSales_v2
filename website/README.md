# Website stepsales.net (#761)

Kurze Visitenkarte für StepSales, eine Marke der Step2Job GmbH. Nur statische Dateien in `public/`: kein Build, keine Cookies, nichts von fremden Servern. Skripte gibt es nur auf der Startseite, für die Bewegung.

**Stand 2026-12-25: veröffentlicht** unter `https://stepsales.net` und `https://www.stepsales.net`. Die Rechtstexte sind Entwürfe von Claude, keine Rechtsberatung; die Freigabe durch Denis und die fachliche Prüfung stehen aus. Jeder weitere Deploy braucht ein „bestätige“.

## Deploy-Verlauf

| Wann (Europe/Sarajevo) | Von | Version | Wer |
| --- | --- | --- | --- |
| 2026-12-25, etwa 17:00 Uhr | `main` `ae04491` | `bfb236a2-624e-4fbf-b18b-75a821d67ed3` | `wrangler deploy` 4.173.1 von Claude in der Sitzung von Adel; „bestätige“ Adel im Chat. Erster Deploy, keine Rücknahme-Version; Rückweg ist `wrangler delete` |

Nach dem Deploy geprüft (2026-12-25): alle vier Seiten, Logo und Skripte liefern 200, eine unbekannte Adresse 404; CSP-Kopfzeile gesetzt; kein `Set-Cookie`, im Browser weder Cookies noch `localStorage`; MX (`smtp.google.com`) und SPF unverändert. Nicht geprüft: Testmail an `info@stepsales.net`, Safari und Firefox.

**Cloudflare „Web Analytics“ (RUM) ist für die Zone aus** (2026-12-25, von Claude im Dashboard in der Sitzung von Adel, Auftrag Adel im Chat: Speed → Real user monitoring → „Disable completely“; Anzeige danach: „RUM is currently disabled for this zone“). Vorher fügte die Zone im Browser `static.cloudflareinsights.com/beacon.min.js` ein; die CSP hat es blockiert, gemessen wurde nichts. Nach dem Abschalten geprüft: Startseite und die drei Rechtstexte enthalten kein fremdes Skript mehr, die Konsole ist leer. Rückweg: dort „Exclude EU“ oder „Enable Globally“; dann stimmt „keine Reichweitenmessung“ in der Datenschutzerklärung nur noch wegen der CSP.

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
- Farben: Blau `#0082ff` und dunkles Blau wie auf step2job.com. Eigenes Zeichen `public/logo.svg` (Stufen mit Punkt), daneben „StepSales“ als Schriftzug; dient auch als Favicon. Der Schriftzug steht in Großbuchstaben (Wunsch Adel). Bewegung auf der Startseite mit GSAP 3.15.1 und ScrollTrigger (`public/vendor/`, aus dem npm-Paket `gsap`, unverändert; Lizenz: GSAP Standard License, kostenlos, https://gsap.com/standard-license) und `public/app.js`: Einstieg, Einblenden beim Scrollen, stehender Abschnitt „Ablauf“, Lichtfleck und Neigung zur Maus. Die Dateien liegen im Repo und kommen vom eigenen Server. Ohne Skript und bei „weniger Bewegung“ ist die Seite vollständig lesbar und steht still. Neue GSAP-Version: beide Dateien aus `npm pack gsap` ersetzen und die Version hier nachtragen. Schriften: Plus Jakarta Sans (Überschriften) und Inter (Text) aus `public/fonts/`, je eine variable Datei mit lateinischem Zeichensatz aus den npm-Paketen `@fontsource-variable/plus-jakarta-sans` und `@fontsource-variable/inter` 6.0.0, unverändert; Lizenz SIL OFL 1.1, Text liegt daneben. Die CSP erlaubt dafür `font-src 'self'`.
- Aufbau und Texte der Startseite seit 2026-12-25 nach der Vorlage von Adel (Gamma-Export, Ordner `stepsalesweb` auf seinem Rechner): Einstieg, „Weitere Kandidaten erreichen“, Leistungen, Ablauf, Über uns, Information zum Anruf, häufige Fragen, Kontakt. Das Bild im Einstieg (`public/hero.webp`) stammt aus der Vorlage, verkleinert auf 1100 px. Die Stellen „BITTE ERGÄNZEN“ der Vorlage (Problem der Kunden in eigenen Worten, Kanäle und Laufzeiten, Preisrahmen, Gründungsjahr/Team/Ansprechpartner) sind nicht übernommen und fehlen noch; der Test lässt sie nicht durch. Nur helles Farbschema, wie die Vorlage.

## Regeln

- Außenauftritt: „StepSales, eine Marke der Step2Job GmbH“ (ADR-0017). TheirStack steht nur auf `/datenschutz-kontakte` im Abschnitt „Woher wir Ihre Daten haben“ (Vorgabe Adel, 2026-12-25). Das weicht von ADR-0030 und vom Akzeptanzkriterium in #761 ab und braucht vor dem Veröffentlichen die Bestätigung von Denis.
- Keine Preise, Zahlen, Kunden oder Bewertungen.
- Die Frist „6 Monate“ auf `/datenschutz-kontakte` muss zu `Config.loeschfrist_nicht_kunde_monate` passen. Wer den Wert ändert, ändert am selben Tag die Seite und den Entwurf in `docs/compliance/`.
- Jede Textänderung läuft über einen PR und braucht die Freigabe von Denis.

## Prüfen und ansehen

```
node --test website/test/site.test.mjs
npx wrangler dev --config website/wrangler.jsonc
```

Der Test prüft: keine Platzhalter, TheirStack nur einmal und nur auf der Art.-14-Seite, alle internen Links haben ein Ziel, nichts von fremden Servern, Skripte nur als eigene Dateien und nur auf der Startseite, Frist gleich wie im Entwurf.

## Veröffentlichen (nur nach „bestätige“)

1. Die DNS-Zone von `stepsales.net` liegt in Cloudflare (geprüft 2026-12-25); nur deshalb geht `custom_domain` in `wrangler.jsonc`.
2. MX-, SPF- und DKIM-Einträge notieren. Der Deploy legt nur Einträge für `stepsales.net` und `www` an; die Mail-Einträge bleiben.
3. `npx wrangler deploy --config website/wrangler.jsonc`
4. Danach prüfen: alle vier Seiten ohne Anmeldung erreichbar, Testmail an `info@stepsales.net` kommt an.
5. Rückweg: `npx wrangler delete --config website/wrangler.jsonc` entfernt die Seite und die beiden Einträge.

## Offen vor dem Veröffentlichen

- Denis gibt die Texte frei. Auf `/datenschutz-kontakte` sind diese Stellen ein Entwurf ohne fachliche Prüfung: Rechtsgrundlage, Wortlaut zur Aufzeichnung, Empfänger und Übermittlung in Drittländer, Fristen (offene Fragen im Entwurf in `docs/compliance/`).
- Telefonnummer und E-Mail-Adresse für den Datenschutz bestätigen (übernommen von step2job.com und aus der Mail-Signatur).
- Impressum ohne USt-IdNr.: Die Step2Job GmbH hat eine Steuernummer geliefert, keine USt-IdNr. (Entscheidung 31 in `docs/PLAN.md`). Gibt es doch eine, muss sie ins Impressum (§ 5 DDG).
