# Runbook: Kampagnen-Verwaltung (Airtable-Interface)

Stand: 2026-12-10 (#220). Interface „Kampagnen-Verwaltung“ in der Base StepSales (`pbd4EpFiFrBgjr867`), angelegt und veröffentlicht von Claude nach „bestätige“ von Adel (Chat, 2026-12-10).

Zugang: Denis und Adel mit derselben Rolle (#288, Entscheidung D). Die Rolle vergibt Denis in Airtable unter „Share interface“.

Wer einen Schritt auslösen darf, was er laut Quelltext bewirkt und was im Notfall zu tun ist: [`kampagnen-betrieb.md`](kampagnen-betrieb.md) (#227).

## Seiten

| Seite | Tabelle | Ansicht | Wofür |
|---|---|---|---|
| Kampagnen | Kampagnen | Karten nach Status | anlegen, Status ändern, Start/Ende, Priorität, Anteil Leitungen, Tageslimit |
| Leitfäden | Leitfäden | Liste mit Detail, nach Kampagne | Text, Version, Status, Freigabe |
| Lead-Regeln | Lead-Regeln | Liste mit Detail, nach Kampagne | Lieferant, Quellen, Suchbegriffe, Alter, Firmengröße, Ausschlüsse, Scraping |
| Aktionen | Aktionen | Kalender von „Gültig von“ bis „Gültig bis“ | Rabatt-Aktionen je Zeitraum |
| Leads | Leads | Liste mit Detail, nach Kampagne | ansehen; Freigeben und Ablehnen kommt mit #288 |

## Abläufe

**Kampagne anlegen:** Seite „Kampagnen“, „+“ in der Spalte „Entwurf“. Pflicht: Kampagnen-ID, Kampagne, Produkt, Start, Rechtsgrundlage. Dann Leitfaden (Seite „Leitfäden“) und Lead-Regel (Seite „Lead-Regeln“) mit der Kampagne verknüpfen.

**Starten, pausieren, beenden:** Karte in die Spalte „Test“, „Aktiv“, „Pausiert“ oder „Beendet“ ziehen. Der Dispatcher wählt nur bei „Aktiv“ (bei „Test“ nur Testdaten), innerhalb Start und Ende, mit Rechtsgrundlage und gültigem Leitfaden (#212).

**Aktion anlegen:** Seite „Aktionen“, Tag im Kalender anklicken oder „+“. Prozent, Art, Gilt für, Gültig von/bis, Kampagne, Aktiv setzen.

## Regeln, die das Interface noch nicht prüft

Airtable-Interfaces prüfen das nicht selbst; bitte von Hand beachten:

- Ende nicht vor Start (Kampagnen, Aktionen).
- Prozent einer Aktion zwischen 0 und 10, bis #229 entschieden ist. Höhere Werte überspringt `create_offer`.
- Lead-Regel: Wer „Anzeige Alter von Tage“ setzt, setzt auch „bis“ (#216).

Offen: Seite „Leads“ nur lesbar machen (Felder sperren) und Pflichtfelder im Formular setzen. Das geht über das MCP-Werkzeug nicht; in Airtable im Interface-Editor je Feld „Editable“ ausschalten.
