# ADR-0023: Anzeigentext speichern, Anschrift aus der Anzeige, Domain aus der E-Mail-Adresse

- **Status:** Akzeptiert für die Owner-Entscheidungen (Denis im Chat, 2026-12-05 und 2026-12-06, eingetragen in #149, #143, #153). Feldnamen, Grenzwerte und die Technik unten sind Vorschlag von Claude und gelten mit dem Merge von #149.
- **Datum:** 2026-12-06
- **Issue:** #149 (Folge: #152, #153, #154, #155)
- **Geltung:** Quelltext im Repo. In n8n läuft bis zu einer eigenen Freigabe („bestätige“) der alte Stand; „Lead-Quellen“ und „Leads aus Firmen“ sind inaktiv. Die neuen Airtable-Felder sind seit 2026-12-06, 01:53 Uhr angelegt und leer (Freigabe des Owners im Chat, 01:50 Uhr); Feld-IDs in `airtable/schema.md` und `schema.json`.

## Kontext

- ADR-0015 und `airtable/schema.md` (Regel 13) hielten fest: kein Anzeigen-Volltext in Airtable. Die Agentin kannte von der Anzeige nur Titel, Portal und Datum.
- Für die Rechnung braucht es eine Anschrift (#143). Gespeichert wurde aus dem Adresstext der Quelle nur die PLZ.
- `Website-Domain` war bei 0 von 55 echten Leads gefüllt. Geprüft an den gespeicherten Apify-Läufen vom 2026-12-04 (nur lesend): stellenanzeigen lieferte in 0 von 109 Einträgen eine Firmen-Website, stepstone in 0 von 11 gelesenen. Die Zuordnung im Code griff also nicht falsch; die Quellen liefern das Feld nicht.
- Dieselben Läufe: stellenanzeigen `work_address` in 106 von 109 Einträgen gefüllt, davon 14 mit Straße; stepstone `company.address` in 11 von 11 mit Straße und Ort ohne PLZ, `location.addressText` in 5 von 11 mit PLZ. Der Anzeigentext war in beiden Quellen vorhanden (je 1 Eintrag gelesen).

## Entscheidung

### Vom Owner entschieden

1. **Der Text der Anzeige wird gespeichert** (2026-12-05, 23:54 Uhr). Die Agentin muss wissen, für welche Anzeige sie anruft. Das hebt „kein Volltext“ aus Regel 13 auf.
2. **Alle verfügbaren Angaben werden übernommen**, wenn die Quelle sie liefert: Anschrift, Rechtsform, E-Mail, Website (2026-12-05, 23:40 Uhr). Fehlende Angaben sperren keinen Anruf; eine fehlende Anschrift fragt die Agentin im Gespräch ab (#143).
3. **Quelle bleibt die Anzeige** (2026-12-05, 23:49 Uhr). Firmen-Website und Impressum werden nicht gelesen; ADR-0014 F1 gilt unverändert.
4. **Die Website-Domain wird aus der E-Mail-Adresse der Anzeige abgeleitet**, ohne Freemail-Anbieter (2026-12-06, 01:09 Uhr).
5. **Der Lead zeigt direkt auf die Anzeige, für die angerufen wird**; es gilt die neueste, wie bisher bei `Anzeigen-Titel` (2026-12-06, 00:57 Uhr). *Ergänzung 2026-12-22 (#645, Auftrag Denis, Chat, 16:27 Uhr): die neueste, die online ist.*
6. **Löschfristen werden später entschieden** (#153, #154); bis dahin wird nichts gelöscht (2026-12-06, 01:17 Uhr).

### Technik (Vorschlag von Claude)

| Tabelle | Feld | Typ | Inhalt |
| --- | --- | --- | --- |
| Stellenanzeigen | `Anzeigentext` | langer Text | Text der Anzeige mit Zeilenumbrüchen, ohne HTML, höchstens 95.000 Zeichen |
| Stellenanzeigen | `Adresse (Quelle)` | einzeiliger Text | Adresstext, wie ihn die Quelle liefert (Arbeitsort der Stelle) |
| Stellenanzeigen | `Straße` | einzeiliger Text | Straße und Hausnummer, nur wenn sie im selben Text vor der PLZ steht |
| Firmen | `Straße` | einzeiliger Text | Straße aus einer Anzeige, deren PLZ der PLZ der Firma entspricht |
| Firmen | `Firmenadresse (Quelle)` | einzeiliger Text | Adresse aus dem Firmenprofil des Portals, unverändert (heute nur stepstone) |
| Firmen | `Website-Domain Quelle` | Auswahl `website`, `email` | Woher `Website-Domain` stammt |
| Leads | `Anzeige` | Link auf Stellenanzeigen | Die Anzeige, für die angerufen wird |

- **Straße, PLZ und Ort stammen immer aus demselben Text.** Eine Straße wird nur übernommen, wenn eine fünfstellige PLZ im selben Adresstext folgt. So entsteht keine zusammengesetzte Anschrift aus zwei Orten.
- **Die abgeleitete Domain ist kein Firmen-Schlüssel.** Der Firmen-Abgleich nutzt `Website-Domain` nur, wenn die Quelle `website` ist. Eine Vermittler-Adresse kann für mehrere Firmen stehen; ohne diese Trennung würden sie zu einer Firma zusammengelegt. Eine echte Website ersetzt eine abgeleitete Domain.
- **Bestehende Leads** bekommen den Link `Anzeige` nur, wenn sie noch keinen haben und eine Anzeige der Firma denselben Titel trägt wie `Anzeigen-Titel`. Titel, Status, `Wählbar` und DNC bleiben unberührt.
- Fremder Text bleibt Daten: Der Anzeigentext geht nicht ungeprüft in den Prompt. Die Übergabe an die Agentin (gekürzt, als markierter Datenblock, mit Test) ist #152.

## Konsequenzen

- Mehr gespeicherte Personendaten: Im Anzeigentext können Namen und Kontaktdaten stehen. Löschfristen (#153, #154) und die Information nach Art. 14 DSGVO (#155) sind offen. Keine Rechtsprüfung.
- Der Arbeitsort ist nicht zwingend der Firmensitz. Die Anschrift ist ein Vorschlag, den die Agentin bestätigen lässt (#143).
- Von 55 echten Leads haben 26 eine E-Mail (Stand 2026-12-05); mehr als 26 Domains entstehen so nicht, und die Domain einer E-Mail ist nicht immer die Website der Firma.
- Ort und Bundesland stehen bei stellenanzeigen weiter im selben Feld; das klärt #144.
- Mit dem Link `Leads.Anzeige` legt Airtable das Gegenfeld `Stellenanzeigen.Leads` an; kein Workflow schreibt es.
- Folgearbeiten: Workflows nach n8n übernehmen; Anzeigentext der bestehenden Anzeigen aus den gespeicherten Apify-Ergebnissen nachtragen (Owner-Entscheidung 2026-12-06, 01:09 Uhr; Daten liegen rechnerisch bis etwa 2027-01-04); Textlängen nach dem ersten Lauf messen (#152); inaktive Löschregel mit einem `Config`-Wert je Situation (#153). Jeder Live-Schritt braucht ein eigenes „bestätige“.

## Verworfene Alternativen

- **Abgeleitete Domain wie eine echte Website behandeln:** würde Firmen mit derselben Vermittler-Adresse zusammenlegen.
- **Straße aus dem Firmenprofil mit PLZ und Ort der Stelle kombinieren:** ergibt bei mehreren Standorten falsche Anschriften.
- **Volltext nur beim Anruf frisch abrufen:** kostet je Anruf einen Apify-Lauf und Zeit; die Anzeige kann dann schon offline sein.
- **Vektorsuche oder Postgres für den Text:** für die Textmengen im Pilot nicht nötig (Einschätzung in #149).
