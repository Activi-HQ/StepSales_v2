# Runbook: Kampagnen-Verwaltung (Airtable-Interface)

Stand: 2026-12-24 (#220). Interface „Kampagnen-Verwaltung“ in der Base StepSales (`pbd4EpFiFrBgjr867`), angelegt und veröffentlicht von Claude nach „bestätige“ von Adel (Chat, 2026-12-10). Ergänzt und neu veröffentlicht am 2026-12-24, „bestätige“ von Adel: `Prüfhinweis`, fehlende Felder, Pflege der Leitfäden und Lead-Regeln.

Zugang: Denis und Adel mit derselben Rolle (#288, Entscheidung D). Beide nutzen in Airtable dasselbe Konto (Angabe Adel, 2026-12-24); eine eigene Rolle ist nicht nötig. `Prüfung von` zeigt deshalb nicht, wer von beiden entschieden hat.

Wer einen Schritt auslösen darf, was er laut Quelltext bewirkt und was im Notfall zu tun ist: [`kampagnen-betrieb.md`](kampagnen-betrieb.md) (#227).

## Seiten

| Seite | Tabelle | Ansicht | Wofür |
|---|---|---|---|
| Kampagnen | Kampagnen | Karten nach Status | anlegen, Status ändern, Start/Ende, Priorität, Anteil Leitungen, Tageslimit |
| Leitfäden | Leitfäden | Liste mit Detail, nach Kampagne | Text, Version, Status, Freigabe |
| Lead-Regeln | Lead-Regeln | Liste mit Detail, nach Kampagne | Lieferant, Quellen, Suchbegriffe, Alter, Firmengröße, Ausschlüsse, Scraping |
| Aktionen | Aktionen | Kalender von „Gültig von“ bis „Gültig bis“ | Rabatt-Aktionen je Zeitraum |
| Leads | Leads | Liste mit Detail, nach Kampagne | ansehen; nur `Notizen Team` ist änderbar |
| Leads in Prüfung | Leads | Tabelle, nur `Eligibility Status` = `needs_review` | freigeben oder ablehnen über das Feld `Prüfung Entscheidung` (#288), siehe unten |

## Abläufe

**Kampagne anlegen:** Seite „Kampagnen“, „+“ in der Spalte „Entwurf“. Pflicht: Kampagnen-ID, Kampagne, Produkt, Start, Rechtsgrundlage. Dann Leitfaden (Seite „Leitfäden“) und Lead-Regel (Seite „Lead-Regeln“) mit der Kampagne verknüpfen.

**Starten, pausieren, beenden:** Karte in die Spalte „Test“, „Aktiv“, „Pausiert“ oder „Beendet“ ziehen. Der Dispatcher wählt nur bei „Aktiv“ (bei „Test“ nur Testdaten), innerhalb Start und Ende, mit Rechtsgrundlage und gültigem Leitfaden (#212).

**Leitfaden oder Lead-Regel ändern:** Datensatz links wählen, Feld rechts ändern; das speichert sofort. Neu anlegen: „+“ über der Liste, das Formular zeigt nur einen Teil der Felder, den Rest danach auf der Seite ausfüllen. **Achtung:** Eine Änderung an einem Leitfaden mit Status „Aktiv“ gilt ab dem nächsten Anruf.

**Aktion anlegen:** Seite „Aktionen“, Tag im Kalender anklicken oder „+“. Aktion (Name), Prozent, Art, Gilt für, Gültig von/bis, Kampagne, Aktiv setzen.

**Lead in der Prüfung freigeben oder ablehnen (#288):** Seite „Leads in Prüfung“ (`pagVSPieuLlSWZBdF`, angelegt und veröffentlicht am 2026-12-10 gegen 16:52 Uhr nach der Entscheidung von Denis im Chat, 16:52 Uhr). Am Lead das Feld `Prüfung Entscheidung` auf „freigegeben“ oder „abgelehnt“ setzen, optional `Prüfung Notiz`. Bei „freigegeben“ setzt eine Automation den Lead auf passend und **wählbar**; läuft die Kampagne, kann er sofort angerufen werden. Es gibt keine Nachfrage. Bei „abgelehnt“ wird er nicht mehr gewählt. Wer entschieden hat und wann, steht in `Prüfung von` und `Prüfung am`. Voraussetzungen: Die drei Automationen „StepSales – Prüfung: …“ sind in Airtable eingeschaltet (Stand 2026-12-10: angelegt, aus). Ob die Zellen auf der Seite für Denis und Adel bearbeitbar sind, ist nicht geprüft; sonst im Interface-Editor einschalten. Voice Control verlinkt in der Karte „Leads in Prüfung“ auf diese Seite (deployt seit dem 2026-12-14). Seit dem 2026-12-22 lässt sich ein Lead auch direkt in dieser Karte freigeben oder ablehnen, mit Nachfrage und Prüfung auf Sperren ([`dashboard.md`](dashboard.md), „Leads in Prüfung freigeben und ablehnen“); die Seiten-ID steht fest in `dashboard/src/airtable.ts` (`INTERFACE_PAGES.review`). Wer die Seite neu anlegt, trägt dort die neue ID ein. Die Seite „Leads“ selbst zeigt die Felder der Prüfung nicht: Das MCP-Werkzeug kann den Seitentyp „Liste mit Detail“ nicht ändern. Regeln dazu: `airtable/schema.md`, Abschnitt „Leads in der Prüfung“.

## Prüfungen

Airtable sperrt eine falsche Eingabe auf diesen Seiten nicht. Das Feld `Prüfhinweis` (Kampagnen, Aktionen, Lead-Regeln) zeigt, was fehlt oder nicht stimmt; leer = in Ordnung. Die Bedingungen stehen in [`airtable/schema.md`](../../airtable/schema.md). Auf der Seite „Lead-Regeln“ steht es ganz unten.

Von Hand beachten:

- Prozent einer Aktion größer als 0 und höchstens der Deckel des Pakets. Höhere Werte überspringt `create_offer`.

Das MCP-Werkzeug kann Seiten vom Typ „Liste mit Detail“ (Leads, Leitfäden, Lead-Regeln) nicht ändern: im Interface-Editor das Detail anklicken, „Fields“ und „Edit fields“ einstellen, dann „Publish“. Zurück: „Edit fields“ auf „Off“ und „Add records through a form“ aus, neu veröffentlichen.
