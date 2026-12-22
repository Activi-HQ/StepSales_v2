# Abfrageliste: Entwurf der Fragen nach dem Kauf (#72, #487)

**Entwurf von Claude, 2026-12-22. Noch nicht freigegeben und nicht in Airtable eingetragen.** Auftrag: Denis, 2026-12-22, 13:31 Uhr („Claude macht einen Entwurf“, #72; „Pflicht-Häkchen in der Abfrageliste“, #487).

Nach der Zahlung bekommt der Kunde einen Link zu einem Formular. Die Fragen kommen aus der Airtable-Tabelle `Abfrageliste` ([ADR-0018](../adr/0018-rechnung-zahlung-und-onboarding.md)). Heute stehen dort sieben Platzhalter (gelesen am 2026-12-22). Solange ein aktiver Platzhalter darin steht, bekommt kein echter Kunde das Formular.

## Vorschlag

| Reihenfolge | Frage | Typ | Pflicht | Hilfetext | Gegenüber heute |
| --- | --- | --- | --- | --- | --- |
| 10 | Wie lautet der Titel der Stelle? | `text_kurz` | ja | – | unverändert |
| 20 | Bitte senden Sie uns den vollständigen Anzeigentext. | `text_lang` | ja | Aufgaben, Anforderungen, was Sie bieten. Steht die Anzeige schon online, genügt der Link. | Link ergänzt |
| 30 | Wo ist der Einsatzort? | `text_kurz` | ja | PLZ und Ort | Hilfetext neu |
| 40 | Welche Anstellungsart ist es? | `auswahl` | ja | – | neu |
| 50 | Ab wann soll die Stelle besetzt werden? | `datum` | nein | – | unverändert |
| 60 | Möchten Sie ein Gehalt oder eine Gehaltsspanne angeben? | `text_kurz` | nein | – | neu |
| 70 | Wohin sollen Bewerbungen gehen (E-Mail-Adresse oder Link)? | `text_kurz` | ja | – | unverändert |
| 80 | Wer ist Ansprechpartner für Rückfragen zur Anzeige? | `text_kurz` | ja | Name und Telefon oder E-Mail | neu |
| 90 | Bitte laden Sie Ihr Firmenlogo hoch. | `datei` | nein | Höchstens 5 MB je Datei | Hilfetext neu |
| 100 | Ich bestätige, dass unser Unternehmen die Rechte an Anzeigentext, Logo und Bildern hat und StepSales sie für die gebuchten Schaltungen verwenden darf. | siehe unten | ja | – | neu (#487) |

`Auswahloptionen` zu Frage 40, eine je Zeile: Vollzeit, Teilzeit, Minijob, Ausbildung, Werkstudent, Freie Mitarbeit.

**Entfällt:** „Wie lautet Ihre Rechnungsadresse?“ und eine Frage nach der Rechnungs-E-Mail. Die Rechnungsanschrift ist vor der Rechnung im Gespräch geklärt (#143, [ADR-0025](../adr/0025-rechnungsanschrift-im-gespraech.md)).

Warum so:

- Frage 20 verbindet Text und Link, weil das Formular keine Bedingung „Pflicht, wenn kein Link“ kennt.
- Die 5 MB in Frage 90 sind eine echte Grenze: Größere Dateien speichert der Workflow nicht; seit #639 (Quelltext) steht das im Fehler-Log (Node „Collect answers“ in [`nach-zahlung.ts`](../../n8n/workflows/src/nach-zahlung.ts)).

## Das Pflicht-Häkchen (#487)

**Entschieden:** Ohne Häkchen startet keine Schaltung. Der Wortlaut in Frage 100 ist der Vorschlag von der Entscheidungsseite. Rechtlich ist er **nicht geprüft**; eine Fachperson sollte ihn mitlesen.

Das Formular kennt heute kein Häkchen. Die Feldtypen im Workflow (Node „Build form“) reichen nicht ganz:

| Weg | Was der Kunde sieht | Was fehlt |
| --- | --- | --- |
| **A. Echtes Häkchen** (Empfehlung) | ein Kästchen, ohne das er nicht absenden kann | neuer Typ in Airtable, zum Beispiel `bestaetigung`, und eine kleine Änderung in `nach-zahlung.ts` mit Test. n8n kennt den Feldtyp `checkbox` ([Doku](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.form/), gelesen 2026-12-22) |
| B. Auswahl mit nur einer Antwort | Auswahlliste mit „Ja, ich bestätige das“ | geht mit Typ `auswahl` ohne Code; nicht getestet |
| C. Ja/Nein-Frage | „Ja“ oder „Nein“ | **ungeeignet:** „Nein“ lässt sich absenden, und das Team bekommt die Aufgabe trotzdem |

Den neuen Typ erst nach der Codeänderung in Airtable benutzen: Einen unbekannten Typ zeigt das Formular als einfaches Textfeld.

Bei jedem Weg prüft das Team vor der Schaltung in `Einreichungen.Antworten`, dass die Bestätigung dasteht. Der Workflow prüft das nicht.

## Eintragen (erst nach Freigabe und „bestätige“)

1. Denis gibt die Fragen frei: je Zeile passt, ändern oder streichen.
2. In `Abfrageliste` die sieben Zeilen anpassen und das Wort „PLATZHALTER:“ entfernen. Rechnungsadresse auf `Aktiv` = aus. Neue Fragen anlegen.
3. `Platzhalter` erst ausschalten, wenn alle Fragen einschließlich Frage 100 stehen. Ab dann ist das Formular für echte Kunden offen, sobald der Workflow aktiv ist.
4. Mit einer Test-Einreichung (`Testdaten` = an) prüfen: Reihenfolge, Pflichtfelder, Absenden ohne Bestätigung nicht möglich.

**Zurück:** `Platzhalter` bei einer aktiven Frage wieder einschalten. Dann ist das Formular für echte Kunden gesperrt.

## Offen für Denis

1. Passen die zehn Fragen, und soll das Logo Pflicht sein?
2. Häkchen: Weg A bauen (Empfehlung) oder vorerst Weg B?
