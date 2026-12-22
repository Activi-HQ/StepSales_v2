# Entwurf: Datenschutzhinweis für Kontakte aus Stellenanzeigen (Art. 14 DSGVO)

> **Entwurf, keine Rechtsberatung.** Gliederung nach den Pflichtangaben aus Art. 13/14 DSGVO. Alle Werte in `<…>` und die rechtliche Bewertung liefert der Owner bzw. eine Fachperson für Datenschutz (#155, ADR-0027).

## 1. Website-Hinweis (vollständig)

Der Text steht seit dem 2026-12-22 als ungeprüfter Entwurf in [`art14-seite-stepsales-net.md`](art14-seite-stepsales-net.md), zusammen mit den offenen Rechtsfragen.

## 2. Kurzhinweis in der Mail-Signatur (`Config.mail_signatur`)

Ergänzung unter die Signatur aus `airtable/mail-vorlagen.md`:

```text
Ihre Kontaktdaten stammen aus Ihrer öffentlichen Stellenanzeige. Wenn Sie keine Nachrichten mehr von uns wünschen, antworten Sie kurz auf diese E-Mail. Datenschutz: <https://stepsales.net/datenschutz-kontakte, erst wenn die Seite online ist>
```

## 3. Satz im Gespräch (nur Entwurf, Prompt gehört Denis)

Auf die Frage „Woher haben Sie meine Nummer?“:

> „Die Nummer stand in Ihrer Stellenanzeige auf <Portal>. Wenn Sie möchten, schicke ich Ihnen unseren Datenschutzhinweis per Mail, und wenn Sie keine Anrufe mehr wollen, trage ich das sofort ein.“

Bei Widerspruch weiter wie heute: `log_call_outcome` mit `dnc_requested`.
