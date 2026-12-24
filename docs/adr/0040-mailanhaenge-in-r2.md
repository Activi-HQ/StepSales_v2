# ADR-0040: Mailanhänge in Cloudflare R2 archivieren

- **Status:** Vorgeschlagen; nur Konzept, in #727 nicht umgesetzt.
- **Datum:** 2026-12-24
- **Entschieden vom Owner (Chat, 2026-12-24):** Ein- und ausgehende Mails; alle Mails (nicht nur Testdaten); Ablage im vorhandenen R2-Bucket `stepsales-transkripte`.
- **Offen:** Erfassungsweg, Aufbewahrungsfrist, Löschung, Zugriff und Rechtsgrundlage.

## Kontext

Heute werden Mails über den Sub-Workflow „Mail senden“ als reiner `text/plain`-MIME versendet; Anhänge unterstützt er nicht. Einen Workflow für eingehende Mails gibt es im Repo nicht. Anhänge wie Screenshots oder PDFs werden daher derzeit nirgends als Backup archiviert.

Vorhanden ist der private R2-Bucket `stepsales-transkripte` (EU-Jurisdiktion) aus [ADR-0035](0035-transkript-ablage-in-r2.md) mit der S3-Credential „StepSales R2 Transkripte“. Die Transkript-Ablage ist auf Testgespräche beschränkt, solange Frist, Leserkreis und Hinweis im Gespräch offen sind. Für Mailanhänge hat der Owner dagegen entschieden, dass alle Mails einbezogen werden.

## Entscheidung (Rahmen)

1. **Beide Richtungen:** Anhänge eingehender und ausgehender Mails werden archiviert.
2. **Alle Mails:** Es wird nicht auf Testdaten beschränkt.
3. **Ablageort:** Vorhandener privater R2-Bucket `stepsales-transkripte`, getrennt von den Transkripten unter einem eigenen Präfix, z. B. `mail-anhaenge/v1/`.
4. **Keine Veröffentlichung in #727:** Dieses ADR beschreibt das Konzept; Workflow, Credential-Erweiterung, Tests und Aktivierung folgen in einem eigenen Auftrag. In #727 werden weder Mails versendet noch Anhänge gespeichert noch Airtable-Felder angelegt.

## Vorgeschlagenes Verfahren

- **Eigener Workflow**, nicht Teil von „Agent-Tools“ und nicht Teil des Sendepfads. Ein Fehler beim Archivieren darf den Mailversand oder den Eingang nicht blockieren und wird im Fehler-Log gemeldet.
- **Erfassung:** Zunächst ein regelmäßiger Gmail-Abruf für Posteingang und „Gesendet“ über die bestehende Gmail-Credential, weil ausgehende Mails heute keine Anhänge haben und auch Anhänge aus anderen Mail-Clients erfasst werden sollen. Alternativ kann „Mail senden“ später Anhänge selbst an den Archiv-Workflow übergeben; dann bleibt für eingehende Mails ein eigener Abruf nötig.
- **Idempotenz:** Schlüssel je Mail-ID und Anhang-ID, damit ein erneuter Lauf keine Duplikate erzeugt; vorhandene Objekte werden überschrieben oder übersprungen.
- **Abgelegte Daten:** Die Anhangsbytes unverändert plus eine kleine Manifest-Datei je Mail mit Mail-ID, Richtung, Datum, Absender/Empfänger, Betreff, Dateiname, Größe, Content-Type und SHA-256. Keine öffentlichen URLs.
- **Grenzen:** Maximale Dateigröße und erlaubte Typen festlegen, bevor der Workflow gebaut wird; Gmail-API-Grenzen und R2-Größenlimits beachten. Dateinamen vor dem Schlüssel bereinigen (keine `..`-Pfade).
- **Lesen und Löschen:** Zugriff nur über das bestehende Dashboard bzw. einen internen Weg mit Zugriffskontrolle. Die bestehende Löschfrist muss auch das Präfix `mail-anhaenge/v1/` erfassen; die Lifecycle-Regel des Buckets ist entsprechend zu erweitern.

## Offene Punkte vor der Umsetzung

- **Erfassungsweg:** Gmail-Abruf oder Erweiterung von „Mail senden“ (oder beides).
- **Aufbewahrungsfrist** für Mailanhänge und Manifeste.
- **Löschkonzept:** Zuordnung zu Mail-ID/Lead, Löschung bei DNC/Löschanspruch, Lifecycle-Regel.
- **Zugriff:** Wer darf Anhänge sehen, und sollen sie im Dashboard sichtbar sein?
- **Rechtsgrundlage und Hinweis:** Da alle Mails und damit echte personenbezogene Daten einbezogen werden, muss das vor Aktivierung geklärt und dokumentiert werden.
- **Gmail-Credential:** Prüfen, ob die vorhandenen Scopes das Lesen von Posteingang und „Gesendet“ samt Anhängen erlauben.

## Konsequenzen

- Eine weitere Ablage mit echten Mailinhalten und Anhängen; Datenschutz, Löschung und Backup müssen sie erfassen.
- Der bestehende Bucket und die vorhandene Credential können wiederverwendet werden, benötigen aber getrennte Präfixe und eine erweiterte Lifecycle-Regel.
- Bis zur Entscheidung der offenen Punkte bleibt es bei diesem Konzept; es gibt keine Änderung an n8n, Gmail oder R2.

## Verworfene Alternativen

- **Anhänge in Airtable ablegen:** Größen- und API-Grenzen, Vermischung mit Arbeitsdaten; R2 ist für Dateien vorgesehen.
- **Nur ausgehende Mails aus „Mail senden“ archivieren:** lässt eingehende Anhänge und Anhänge aus anderen Mail-Clients außen vor.
- **Eigener Bucket:** nicht nötig, solange das Präfix getrennt und die Lifecycle-Regel angepasst wird; der Owner hat sich für den vorhandenen Bucket entschieden.
