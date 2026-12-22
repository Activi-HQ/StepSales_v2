# Entwurf: feste Seite „Datenschutzhinweis für Ansprechpartner“ auf stepsales.net

> **UNGEPRÜFTER ENTWURF. Keine Rechtsberatung. Nicht veröffentlicht.** Keine Fachperson hat diesen Text gelesen. Alle Stellen in `<…>` sind offen.

- **Stand:** 2026-12-22, #155, [ADR-0027](../adr/0027-information-nach-art-14.md)
- **Entschieden (Denis, 2026-12-22):** Der Hinweis steht als feste Seite auf stepsales.net (13:30 Uhr). Eine Fachperson prüft die Rechtsfragen nach dem Pilot (13:31 Uhr).
- **Veröffentlichen:** erst nach „bestätige“.
- **Risiko:** Bis zur Prüfung liegt das Risiko bei echten Anrufen und bei einer ungeprüften Seite bei der Step2Job GmbH.

Adresse der Seite, Vorschlag: `https://stepsales.net/datenschutz-kontakte`.

---

## Text der Seite (Entwurf)

**Datenschutzhinweis für Ansprechpartner aus Stellenanzeigen**

Sie haben einen Anruf oder eine E-Mail von StepSales bekommen, oder wir haben Ihre Kontaktdaten gespeichert. Hier steht, woher wir Ihre Daten haben und was wir damit tun.

**Wer verantwortlich ist**
Step2Job GmbH, <Straße und Hausnummer>, <PLZ> Berlin, vertreten durch <Geschäftsführung>. StepSales ist eine Marke der Step2Job GmbH. Kontakt zum Datenschutz: <E-Mail-Adresse>. <Datenschutzbeauftragte Person, falls benannt.>

**Woher wir Ihre Daten haben**
Aus einer öffentlich zugänglichen Stellenanzeige Ihres Unternehmens. <Portale nennen. Weitere Quellen nennen, siehe offene Frage 3.>

**Welche Daten wir verarbeiten**
Name, Funktion, Telefonnummer und E-Mail-Adresse, soweit sie in der Anzeige stehen. Dazu Firmenname und Anschrift, Angaben zur Stelle sowie Inhalte und Ergebnisse unserer Gespräche mit Ihnen.

**Wofür**
Wir bieten Unternehmen an, ihre Stellenanzeigen auf weiteren Kanälen zu veröffentlichen. Dazu rufen wir an oder schreiben E-Mails.

**Rechtsgrundlage**
<Offen. Bisheriger Entwurf: berechtigtes Interesse, Art. 6 Abs. 1 lit. f DSGVO, mit Nennung des Interesses.>

**KI und Aufzeichnung**
Unsere Anrufe führt eine KI-Assistentin. <Wortlaut zu Tonaufzeichnung und Mitschrift offen, siehe offene Frage 5.>

**Wer die Daten bekommt**
Dienstleister, die uns technisch unterstützen: <Empfänger oder Kategorien, jeweils mit Ort der Verarbeitung und Garantien bei Übermittlung in Drittländer, siehe offene Frage 4>.

**Wie lange wir speichern**
Kommt kein Auftrag zustande, löschen wir Ihre Kontaktdaten bei uns **6 Monate** nach dem letzten Kontakt. Möchten Sie nicht mehr angerufen werden, behalten wir Ihre Telefonnummer auf einer Sperrliste, damit wir Sie nicht erneut anrufen. <Fristen für Aufzeichnung, Mitschrift und Anzeigentext, siehe offene Frage 6.>

**Ihre Rechte**
Sie können Auskunft, Berichtigung, Löschung oder Einschränkung der Verarbeitung verlangen und Datenübertragbarkeit, soweit die Voraussetzungen vorliegen. Sie können sich bei einer Datenschutz-Aufsichtsbehörde beschweren, <zuständige Behörde>.

**Widerspruch**
Sie können der Verarbeitung zu Werbezwecken jederzeit widersprechen: am Telefon, als Antwort auf unsere E-Mail oder an <E-Mail-Adresse>. Wir sprechen Sie dann nicht mehr an.

Stand: <Datum der Veröffentlichung>

---

## Offene Rechtsfragen für die Fachperson

Claude beantwortet diese Fragen nicht.

1. **KI-Anruf:** Zählt die Agentin als automatische Anrufmaschine (§ 7 Abs. 2 Nr. 2 UWG)? Dann wäre auch bei Firmen eine vorherige ausdrückliche Einwilligung nötig.
2. **Rechtsgrundlage** nach DSGVO und Interessenabwägung.
3. **Quelle:** Reicht „öffentliche Stellenanzeige“? Ein Lieferant kann Namen, Rollen und LinkedIn-Adressen mitliefern, die nicht in der Anzeige stehen (`Stellenanzeigen.Hiring-Team (TheirStack)`; laut ADR-0027 bisher leer). Wie sind diese Personen zu informieren?
4. **Empfänger:** Reichen Kategorien, oder müssen die Dienstleister namentlich genannt werden? Intern gilt, dass Kunden TheirStack nie genannt wird (ADR-0030). Verlangt die Fachperson die Nennung, muss Denis neu entscheiden.
5. **Aufzeichnung:** Laut [ADR-0037](../adr/0037-aufzeichnung-von-gespraechen.md) werden Ton und Transkript aufgezeichnet, der Hinweis soll als Ansage vor dem Gespräch kommen. Der frühere Entwurf und der Prompt sprechen nur von „schriftlich mitprotokolliert“. Welcher Wortlaut ist richtig, und genügt die Ansage?
6. **Speicherdauer:** Welche Fristen müssen auf der Seite stehen? Der Satz „6 Monate nach dem letzten Kontakt“ stimmt nicht mehr, sobald die Wiederansprache läuft: Mit einer neuen Anzeige beginnt die Frist neu (#629, ADR-0026 Punkt 7). Nach 6 Monaten werden nur Kontaktfelder am Lead geleert (ADR-0026). Aufzeichnungen bei LiveKit haben 30 Tage, Langfuse hat noch keine gesetzte Frist, für den Anzeigentext gilt #153.
7. **Nie erreichte Personen:** Wie werden Menschen informiert, die weder Anruf noch Mail bekommen (Discussion #430)?
8. **Zeitpunkt:** Genügt die Information auf der Website und in der Mail, ohne aktiven Hinweis im Gespräch (Entscheidung Denis, 2026-12-15)?
9. **Sperrliste:** Darf die Telefonnummer nach einem Widerspruch gespeichert bleiben, und wie lange?

## Interne Liste der Dienstleister (nicht Teil der Seite)

Aus der Doku des Repos zusammengestellt, Vollständigkeit und Verträge zur Auftragsverarbeitung **nicht geprüft**: Airtable, n8n, LiveKit, OpenAI, Langfuse, Google (E-Mail), sipgate (Telefonie), Telegram (interne Meldungen), Cloudflare, Apify, TheirStack, Stripe (bei Kauf).

## Frist aktuell halten

Die 6 Monate stehen auf der Seite von Hand. Der gültige Wert ist `Config.loeschfrist_nicht_kunde_monate` (in Airtable gelesen am 2026-12-22: 6, ab letztem Kontakt).

**Regel:** Wer den Wert in `Config` ändert, ändert am selben Tag die Seite und diese Datei.

## Vor dem Veröffentlichen

- [ ] Alle `<…>` ersetzt
- [ ] Frist mit `Config` verglichen
- [ ] Denis hat den Text freigegeben („bestätige“)
- [ ] Seite ohne Anmeldung erreichbar
- [ ] Erst danach: Link in die Mail-Signatur ([`art14-hinweis-entwurf.md`](art14-hinweis-entwurf.md), Abschnitt 2), mit eigenem „bestätige“

**Offen für Denis:** Soll die Seite vor dem ersten echten Anruf online sein, obwohl die Prüfung erst nach dem Pilot kommt? Wer pflegt sie?
