# Entwurf: Datenschutzhinweis für Kontakte aus Stellenanzeigen (Art. 14 DSGVO)

> **Entwurf, keine Rechtsberatung.** Gliederung nach den Pflichtangaben aus Art. 13/14 DSGVO. Alle Werte in `<…>` und die rechtliche Bewertung liefert der Owner bzw. eine Fachperson für Datenschutz (#155, ADR-0027).

## 1. Website-Hinweis (vollständig)

**Datenschutzhinweis für Ansprechpartner aus Stellenanzeigen**

**Verantwortlicher:** Step2Job GmbH, <Straße Hausnr.>, <PLZ> Berlin, vertreten durch die Geschäftsführung <Name>. StepSales ist eine Marke der Step2Job GmbH. Kontakt: <datenschutz@…>. <Datenschutzbeauftragter, falls benannt: Name, Kontakt>.

**Woher wir Ihre Daten haben:** aus einer öffentlich zugänglichen Stellenanzeige Ihres Unternehmens auf <Portalen, z. B. stellenanzeigen.de, StepStone>.

**Welche Daten:** Name, Funktion, geschäftliche Telefonnummer und E-Mail-Adresse, wie sie in der Anzeige stehen; Firmenname und Anschrift; Angaben zur ausgeschriebenen Stelle; Notizen aus Gesprächen mit uns.

**Zweck:** Wir bieten Unternehmen an, ihre Stellenanzeigen auf weiteren Portalen zu veröffentlichen, und sprechen Sie dazu telefonisch oder per E-Mail an.

**Rechtsgrundlage:** <Art. 6 Abs. 1 lit. f DSGVO – berechtigtes Interesse an der Ansprache von Unternehmen zu ihrer laufenden Personalsuche. Abwägung durch Fachperson zu prüfen.>

**KI und Protokoll:** Unsere Anrufe führt eine KI-Assistentin. Das Gespräch wird schriftlich mitprotokolliert, um es auszuwerten und zu verbessern. <Speicherdauer der Protokolle laut #4.>

**Empfänger / Auftragsverarbeiter:** <Airtable (Datenbank), n8n (Automatisierung), LiveKit (Telefonie/KI), OpenAI (Sprachmodell), Google (E-Mail), Apify und TheirStack (Abruf der Anzeigen; TheirStack seit ADR-0030, Einordnung als Quelle oder Empfänger offen, #155), Cloudflare (Dashboard), Stripe (nur bei Kauf); jeweils mit Ort der Verarbeitung und Garantien bei Drittlandübermittlung.>

**Speicherdauer:** Kommt kein Auftrag zustande, löschen wir Ihre personenbezogenen Daten <N> Monate nach dem letzten Kontakt (Wert aus `Config.loeschfrist_nicht_kunde_monate`, #154). Haben Sie widersprochen, behalten wir nur Ihre Telefonnummer auf einer Sperrliste, damit wir Sie nicht erneut anrufen.

**Ihre Rechte:** Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit, Beschwerde bei einer Aufsichtsbehörde <z. B. Berliner Beauftragte für Datenschutz und Informationsfreiheit>.

**Widerspruch (Art. 21 DSGVO):** Sie können der Verarbeitung zu Werbezwecken jederzeit widersprechen, am Telefon, per Antwort auf unsere E-Mail oder an <datenschutz@…>. Wir sprechen Sie dann nicht mehr an.

## 2. Kurzhinweis in der Mail-Signatur (`Config.mail_signatur`)

Ergänzung unter die Signatur aus `airtable/mail-vorlagen.md`:

```text
Ihre Kontaktdaten stammen aus Ihrer öffentlichen Stellenanzeige. Wenn Sie keine Nachrichten mehr von uns wünschen, antworten Sie kurz auf diese E-Mail. Datenschutz: <https://…/datenschutz-kontakte>
```

## 3. Satz im Gespräch (nur Entwurf, Prompt gehört Denis)

Auf die Frage „Woher haben Sie meine Nummer?“:

> „Die Nummer stand in Ihrer Stellenanzeige auf <Portal>. Wenn Sie möchten, schicke ich Ihnen unseren Datenschutzhinweis per Mail, und wenn Sie keine Anrufe mehr wollen, trage ich das sofort ein.“

Bei Widerspruch weiter wie heute: `log_call_outcome` mit `dnc_requested`.
