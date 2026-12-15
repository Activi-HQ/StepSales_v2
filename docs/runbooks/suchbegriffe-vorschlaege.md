# Runbook: Suchbegriffe – Vorschläge annehmen, umsetzen, zurücknehmen

Stand: 2026-12-10, 21:49 Uhr (Europe/Sarajevo) · Issue #205 · [ADR-0031](../adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md)

**Der Workflow „StepSales – Vorschlag umsetzen“ ist in n8n angelegt (`jfw9JJvg2hwUOhOq`, seit 2026-12-10), aber nicht veröffentlicht, und der Schalter `suchbegriffe_automatik_aktiv` steht auf `false`.** Dieses Runbook beschreibt den Betrieb ab dem Veröffentlichen. Bis dahin ändert sich an den Suchbegriffen nichts von selbst.

## Auslöser

- Im Airtable stehen Vorschläge in `Suchbegriff-Vorschläge` (aus dem Monatslauf).
- Eine Meldung „Vorschlag umsetzen“ kommt über den Alert (Telegram, E-Mail).
- Eine umgesetzte Änderung soll zurückgenommen werden.

## Annehmen und ablehnen (nur der Owner, in Airtable)

1. Tabelle `Suchbegriff-Vorschläge` öffnen, Zeilen mit `Status = vorgeschlagen` lesen: `Begriff`, `Art`, `Lead-Regel`, `Begründung`, `Kennzahlen`.
2. `Status` auf `angenommen` oder `abgelehnt` setzen. Wer will, trägt in `Entschieden von` sein Kürzel ein.
3. Nichts weiter. Der Workflow läuft Montag bis Freitag jede Stunde von 8:20 bis 18:20 Uhr (Europe/Berlin).

Ohne Antwort wird der Vorschlag am Tag nach `Verfällt am` zu `verfallen`.

## Kontrolle danach

- Der Vorschlag steht auf `umgesetzt`, `Umgesetzt am` ist gefüllt.
- In `Lead-Regeln` → `Suchbegriffe` der Regel steht der Begriff als letzte Zeile (aufnehmen) oder fehlt (streichen).
- Im `Fehler-Log` steht eine Zeile „Vorschlag umsetzen · Datum Uhrzeit“ mit der Zahl der Änderungen im Monat.
- Steht in `Notiz` die Zeile `[Automatik] Abschluss nachgeholt`, hat ein früherer Lauf die Regel geändert und ist danach abgebrochen; dieser Lauf hat nur den Status nachgetragen. Die Regel ist richtig, es ist nichts zu tun.

## Meldung „nicht umgesetzt“ oder „wartet“

Der Vorschlag bleibt `angenommen`; in `Notiz` steht eine Zeile, die mit `[Automatik]` beginnt.

| Zeile in `Notiz` | Bedeutung | Was tun |
| --- | --- | --- |
| `regel_ohne_eigene_liste` | In der Regel steht kein Suchbegriff; es gilt die Liste aus dem Repo | Startbestand in die Regel eintragen, dann läuft der Vorschlag von selbst durch |
| `letzter_begriff` | Nach dem Streichen wäre die Regel leer und die Liste aus dem Repo gälte wieder | Vorschlag auf `abgelehnt` setzen oder vorher einen anderen Begriff aufnehmen |
| `regel_voll` | Die Regel hat die Höchstzahl an Begriffen (`suchbegriffe_max_je_regel`) | Erst streichen oder die Grenze in `Config` ändern |
| `begriff_leer`, `begriff_mit_komma`, `begriff_zu_lang` | Der Begriff ist kein einzelner Suchbegriff | `Begriff` in der Zeile berichtigen |
| `art_unbekannt`, `regel_fehlt`, `regel_nicht_eindeutig`, `regel_unbekannt` | Die Zeile ist unvollständig | `Art` und genau eine `Lead-Regel` setzen |
| `widerspruch` | Derselbe Begriff soll zugleich aufgenommen und gestrichen werden | Einen der zwei Vorschläge auf `abgelehnt` setzen |
| `wartet (monatsgrenze …)` | Die Grenze je Monat ist erreicht (`suchbegriffe_max_aenderungen_monat`) | Nichts; wird im nächsten Monat umgesetzt. Oder die Grenze in `Config` ändern |
| `verfällt nicht (frist_fehlt)` | `Verfällt am` fehlt | Datum eintragen oder entscheiden |

Nach der Berichtigung setzt der nächste Lauf den Vorschlag um.

## Fehlgeschlagene Ausführung „während des Laufs geändert“

Die Suchbegriffe einer Regel wurden geändert, während der Workflow lief (von Hand oder durch einen zweiten Lauf). Der Lauf hat nichts geschrieben, auch keinen Vermerk. Nichts tun: Der nächste Lauf plant mit dem neuen Stand. Den Workflow nicht von Hand starten, während ein Lauf läuft.

## Vorschlag steht auf `angenommen` und hat schon `Umgesetzt am`

Ein Lauf hat die Änderung begonnen und ist nach der Prüfung abgebrochen, also beim Schreiben in Airtable (Ausführung in n8n ansehen). Das ist selten. Nichts von Hand ändern, auch den Begriff nicht selbst in die Regel eintragen: Der nächste Lauf schließt ab oder setzt neu um. Wer den Begriff in dieser Lage von Hand einträgt, lässt den Workflow die Änderung als seine eigene zählen.

Gilt für den Quelltext mit dem Vermerk vor dem Schreiben. In n8n steht bis zur Übernahme die Fassung ohne Vermerk; dort kommt dieser Zustand nicht vor.

## Sofort anhalten

`Config` → `suchbegriffe_automatik_aktiv` auf `false` setzen oder leeren. Ab dem nächsten Lauf wird nichts mehr geschrieben; der Lauf zählt nur noch.

## Zurücknehmen

- **Eine Änderung:** In `Lead-Regeln` → `Suchbegriffe` die Zeile von Hand entfernen oder wieder eintragen (ein Begriff je Zeile). Das Feld nie ganz leeren: Leer bedeutet „Liste aus dem Repo“.
- **Alles auf den Stand vom 2026-12-10:** Die 38 Begriffe von damals wieder in die Regel eintragen. Sie stehen nicht mehr in der aktuellen `n8n/workflows/config/berufsfilter.json` (seit dem 2026-12-15 46 Begriffe, #204), sondern in der Fassung von `main` `8b8d225`: `git show 8b8d225:n8n/workflows/config/berufsfilter.json`.
- **Auf den Stand der Liste im Repo:** Die Begriffe aus `sektoren` der aktuellen `berufsfilter.json` in die Regel eintragen, ein Begriff je Zeile.
- Der Status des Vorschlags (`umgesetzt`) bleibt als Protokoll stehen.

## Eskalation

Schreibt der Workflow etwas anderes als `Suchbegriffe` einer Regel, Felder eines Vorschlags oder das `Fehler-Log`: Schalter aus, Workflow in n8n deaktivieren, Issue mit der Ausführungs-ID anlegen.
