# Vertrag: Aufrufer → n8n-Webhook „Kampagnen-Import“

Workflow „StepSales – Kampagnen-Import“, Quelle [`n8n/workflows/src/kampagnen-import.ts`](../../n8n/workflows/src/kampagnen-import.ts) (generiert aus `templates/kampagnen-import.template.ts`), Regeln in [`n8n/workflows/src/lib/kampagnen-import-core.js`](../../n8n/workflows/src/lib/kampagnen-import-core.js).

- **Stand:** 2026-12-24, Issue #245 (sieben Regeln laut Entscheidung Denis vom 2026-12-22, 13:29 Uhr: Abschnitt „Entschiedene Regeln“). In n8n angelegt am 2026-12-24 (`K94ERJMdFPOHAITS`), **inaktiv, bisher nur mit Testdaten gelaufen**. Jeder Schreiblauf braucht ein eigenes „bestätige“ (`AGENTS.md` §4).
- **Zweck:** Eine ausgefüllte Aufnahme-Datei ([`docs/kampagnen/`](../kampagnen/README.md)) wird geprüft und als Entwurf in Airtable angelegt: Kampagne, Leitfäden, eine Lead-Regel, Aktionen, Verknüpfungen. Die Datei selbst hängt danach an der Kampagne.
- **Kein Agent ruft diesen Webhook auf.** Aufrufer sind Menschen über ein Werkzeug (Voice Control, Seite „Kampagnen“, `dashboard/src/campaign-import.ts`; deployt am 2026-12-25; Secrets fehlen, Workflow in n8n inaktiv).

## Entschiedene Regeln

| # | Regel (Denis, 2026-12-22) | Im Quelltext |
| --- | --- | --- |
| 1 | Die Datei liegt als Anhang an der Kampagne | Schritt `datei`, Feld `Kampagnen.Aufnahme-Datei` (in Airtable angelegt am 2026-12-22); ohne das Feld schreibt der Import nichts (`feld_nicht_angelegt`) |
| 2 | Auslösen dürfen Denis und Adel | `ausgeloest_von` nur `Denis` oder `Adel`; Grenze: siehe „Grenzen“ |
| 3 | Ein zweiter Lauf ergänzt nur Fehlendes | `fehlendes_ergaenzen`; Überschreiben gibt es nicht |
| 4 | Die Lead-Regel bleibt aus | `Aktiv` und `Scraping aktiv` = aus |
| 5 | Angaben ohne Feld stehen nur in der Datei | `nicht_uebernommen` nennt sie; der Inhalt steht im Anhang |
| 6 | Die Rechtsgrundlage setzt ein Mensch | `Kampagnen.Rechtsgrundlage` wird nie geschrieben |
| 7 | Rabatt nur in ganzen Prozent; die Vorschau zeigt Inhalte | `keine_ganze_zahl`; `wuerde_anlegen` enthält die Zeilen |

## Request

`POST https://n8n.activi.io/webhook/stepsales-kampagnen-import`

| Header | Wert |
| --- | --- |
| `X-StepSales-Secret` (Credential „StepSales Kampagnen-Import Secret“, Header Auth) | eigenes Secret, **nicht** das der Agents („StepSales Tools Secret“) |

```json
{
  "datei": { "format_version": "0.1", "kampagne": { "…": "…" } },
  "nur_pruefen": true,
  "bei_vorhandener_kampagne": "nichts",
  "ausgeloest_von": "Denis",
  "datei_name": "TEST-kampagne.json",
  "testdaten": false
}
```

| Feld | Pflicht | Regel |
| --- | --- | --- |
| `datei` | ja | Die Aufnahme-Datei als JSON-Objekt, geprüft gegen [`kampagne.schema.json`](../kampagnen/kampagne.schema.json) |
| `nur_pruefen` | nein | `true` oder `false`. Fehlt das Feld, gilt `true`. Geschrieben wird nur bei ausdrücklichem `false` |
| `bei_vorhandener_kampagne` | nein | `nichts` (Vorgabe) oder `fehlendes_ergaenzen`. Gilt nur, wenn es die Kampagnen-ID schon gibt |
| `ausgeloest_von` | bei `nur_pruefen` = `false` | Wer den Lauf auslöst: genau `Denis` oder `Adel`, sonst 400 (`wert_nicht_erlaubt`). Steht im Protokoll. Der Aufrufer nennt den Wert; das Secret unterscheidet keine Personen |
| `datei_name` | nein | Name der Datei für das Protokoll: Buchstaben, Ziffern, Punkt, Unterstrich, Bindestrich, Leerzeichen, höchstens 120 Zeichen. Leer oder `null` zählt wie nicht angegeben |
| `testdaten` | nein | `true` setzt `Kampagnen.Testdaten` und `Fehler-Log.Testdaten`. Vorgabe `false` |

Unbekannte Felder in der Anfrage werden abgelehnt.

## Response

| Fall | Status | Body |
| --- | --- | --- |
| Geprüft, nichts geschrieben („nur prüfen“) | 200 | `{"ok": true, "data": {"modus": "nur_pruefen", "wuerde_anlegen": {…}, …}}` |
| Geschrieben | 200 | `{"ok": true, "data": {"modus": "schreiben", "geschrieben": {…}, "protokoll": true, …}}` |
| Fachliche Ablehnung | 200 | `{"ok": false, "error": {"code": "…", "message": "…"}, "data": {…}}` |
| Anfrage oder Datei ungültig | 400 | `{"ok": false, "error": {"code": "bad_request", "message": "…", "fehler": [{"pfad": "…", "art": "…"}], "weitere": 0}}` |
| Import mittendrin stehen geblieben | 500 | `{"ok": false, "error": {"code": "import_unvollstaendig", …}, "data": {"geschrieben": {…}, "fehlgeschlagen": "…", "aufraeumen": "…"}}` |
| Fingerabdruck der Datei fehlt | 500 | `{"ok": false, "error": {"code": "fingerabdruck_fehlt", …}}` |

Bei 400 wird nichts gelesen und nichts geschrieben: Die Prüfung läuft vor dem ersten Airtable-Node.

### Fehler in der Datei oder der Anfrage (`fehler[]`)

Jeder Eintrag nennt den Feldpfad und die Art des Fehlers, **nie einen Wert aus der Datei**. `erlaubt` und `erwartet` kommen aus dem Schema oder aus den Auswahlwerten in Airtable. Höchstens 100 Einträge; `weitere` zählt den Rest. Ein unbekanntes Feld wird nur beim Namen genannt, wenn der Name nur aus Kleinbuchstaben und Unterstrich besteht (höchstens 40 Zeichen); sonst steht `?`.

| `art` | Bedeutung |
| --- | --- |
| `fehlt` | Pflichtfeld fehlt |
| `unbekanntes_feld` | Feld, das das Schema nicht kennt |
| `typ` | falscher Typ; `erwartet` nennt die erlaubten |
| `wert_nicht_erlaubt` | fester Wert oder Auswahl verletzt; `erlaubt` nennt die Werte. Dazu gehören `kampagne.status` ≠ `Entwurf` und `lead_regel.scraping.aktiv` ≠ `false` |
| `laenge`, `anzahl`, `grenze`, `muster`, `keine_variante` | Länge eines Textes, Zahl der Einträge, Zahl außerhalb der Grenzen, Form passt nicht, weder Wert noch leer |
| `kein_datum` | Form `JJJJ-MM-TT` stimmt, den Tag gibt es nicht |
| `auswahlwert_unbekannt` | Wert steht nicht in der Auswahl des Airtable-Felds (`Lead-Regeln.Quellen`, `Leitfäden.Einsatz`, `Aktionen.Kanal-Art`) |
| `name_doppelt`, `leer` | zwei Leitfäden oder zwei Aktionen mit demselben Namen; Name oder Einwand/Antwort ohne Text |
| `datei_zu_gross` | die Datei ist als Text größer als 5.000.000 Bytes; mehr nimmt der Anhang nicht (`pfad` = `$`) |
| `trennzeichen_im_text` | ein Einwand enthält `=>`; das Zeichen trennt in Airtable Einwand und Antwort |
| `zeile_zu_lang` | Einwand und Antwort ergeben zusammen eine Zeile `Einwand => Antwort` über 300 Zeichen; einen solchen Leitfaden würden „Dispatcher“ und Agent ablehnen |
| `keine_ganze_zahl` | Zahl mit Nachkommastellen in einem Feld, das Airtable ohne Nachkommastellen führt |

Die Zusatzprüfungen ab `kein_datum` stehen nicht im Schema. Sie decken nur ab, was Airtable mitten im Schreiben ablehnen würde oder was das Zeilenformat nicht tragen kann.

### Fachliche Ablehnungen (`error.code`)

| Code | Wann | Folge |
| --- | --- | --- |
| `kampagne_vorhanden` | Die Kampagnen-ID gibt es schon, `bei_vorhandener_kampagne` ist `nichts` | nichts geschrieben; `data.vergleich` zählt, was fehlt, gleich ist oder abweicht (Feldnamen und Zahlen, keine Inhalte) |
| `kampagne_nicht_entwurf` | Die Kampagne gibt es schon und ihr Status ist nicht `Entwurf` | nichts geschrieben, gleich welche Wahl; `data.status_in_airtable` |
| `kampagnen_id_nicht_eindeutig` | Die Kampagnen-ID steht mehr als einmal in Airtable | nichts geschrieben |
| `feld_nicht_angelegt` | Schreiblauf, aber das Anhangfeld `Kampagnen.Aufnahme-Datei` steht nicht in `airtable/schema.json` | nichts geschrieben. „Nur prüfen“ geht weiter und zeigt `data.wuerde_anhaengen` mit `feld_angelegt: false` |

## Was geschrieben wird

Zuordnung der Felder: [`docs/kampagnen/README.md`](../kampagnen/README.md), Abschnitt „Was der Import schreibt“. Fest und nicht über die Anfrage änderbar:

| Tabelle | Fest gesetzt | Nie gesetzt |
| --- | --- | --- |
| `Kampagnen` | `Status` = `Entwurf` | `Rechtsgrundlage` |
| `Leitfäden` | `Status` = `Entwurf` | `Version`, `Freigegeben am`, `Freigegeben von` |
| `Lead-Regeln` | `Aktiv` = aus, `Scraping aktiv` = aus | `Lieferant` |
| `Aktionen` | `Aktiv` = aus | `Priorität`, `Kanäle`, `Pakete` |

`data.nicht_uebernommen` nennt die Angaben der Datei, die danach nicht in Airtable stehen, mit Grund: `kein_feld`, `feld_nicht_angelegt`, `setzt_der_owner`, `verknuepfung_von_hand`.

### Die Datei als Anhang

- **Feld:** `Kampagnen.Aufnahme-Datei` (Anhang). Die Feld-ID bettet der Generator aus `airtable/schema.json` ein. Nach dem Anlegen des Felds: ID in `schema.json` eintragen, Generator laufen lassen, Workflow in n8n nachziehen.
- **Weg:** `POST https://content.airtable.com/v0/{baseId}/{recordId}/{Feld-ID}/uploadAttachment` mit `contentType`, `filename` und `file` (Base64), [Doku von Airtable](https://airtable.com/developers/web/api/upload-attachment) (gelesen 2026-12-22): höchstens 5 MB, Scope `data.records:write`. Gleicher Weg wie beim TheirStack-Datensatz; mit diesem Workflow am 2026-12-24 geprüft.
- **Inhalt:** die Datei wie empfangen, als eingerücktes JSON; derselbe Text, über den der SHA-256 gerechnet ist.
- **Name:** `<Kampagnen-ID>-<erste 16 Zeichen des SHA-256>.json`. Daran erkennt ein zweiter Lauf, ob genau diese Datei schon hängt. Eine andere Datei kommt dazu; vorhandene Anhänge ändert oder löscht der Import nicht. Dass der Aufruf anhängt statt ersetzt, sagt die Doku nicht ausdrücklich; im Testlauf am 2026-12-24 blieb der erste Anhang stehen.

## Vorhandene Kampagne (`bei_vorhandener_kampagne`)

| Wahl | Was der Import tut |
| --- | --- |
| `nichts` | schreibt nichts und antwortet `kampagne_vorhanden` |
| `fehlendes_ergaenzen` | legt Leitfäden, Lead-Regel und Aktionen an, die es **unter diesem Namen** an der Kampagne noch nicht gibt, füllt Felder der Kampagne, die in Airtable **leer** sind, und hängt die Datei an, wenn genau diese noch fehlt. Kein vorhandener Wert und kein vorhandener Datensatz wird geändert oder gelöscht. Nur bei Status `Entwurf` |

Überschreiben oder Ersetzen gibt es nicht (Entscheidung Denis, 2026-12-22).

## Protokoll

- **Fehler-Log:** eine Zeile je Schreiblauf. `Kurztext` = `Kampagnen-Import: <Kampagnen-ID> angelegt (Entwurf)`, `… ergänzt` oder `… UNVOLLSTÄNDIG, Schritt <schritt>`. `Meldung` ist JSON mit `wer`, `wann`, `datei` (Name, SHA-256, `format_version`), `kampagnen_id`, `lauf`, den Datensatz-IDs unter `geschrieben` und den Pfaden unter `nicht_uebernommen`. Kein Inhalt der Datei. Fertig: Stufe `info`, `Erledigt` = an. Abgebrochen: Stufe `error`, `Erledigt` = aus; der Workflow „Alert“ meldet solche Einträge.
- **Notiz der Kampagne:** Beim Anlegen steht dort `Import unvollständig: Lauf …`. Der letzte Schritt ersetzt den Text durch `Import abgeschlossen: Lauf …, Datei …, ausgelöst von …` und die Liste der Angaben, die nur in der angehängten Datei stehen. Eine Notiz, die ein Mensch geschrieben hat, wird nie ersetzt.
- **SHA-256:** über `JSON.stringify(datei, null, 2)`, also über den Text des Anhangs (Reihenfolge der Felder wie gesendet). Zwei Dateien mit gleichem Inhalt und anderer Feldfolge haben verschiedene Werte.
- **„nur prüfen“ und Ablehnungen** schreiben nichts, auch kein Protokoll. Sie stehen nur in der n8n-Ausführung.

## Abbruch mittendrin

Reihenfolge der Schritte: `kampagne`, `datei`, `leitfaeden`, `lead_regel`, `aktionen`, `abschluss`. Ein Schritt gilt nur als erledigt, wenn jeder geplante Datensatz mit Datensatz-ID zurückkam. Nach dem ersten Fehler läuft kein weiterer Schreibschritt. Scheitert das Anhängen der Datei, steht deshalb nur der Entwurf der Kampagne in Airtable, ohne Leitfäden, Lead-Regel und Aktionen.

Was dann steht: Antwort 500 mit `geschrieben` (Datensatz-IDs) und `fehlgeschlagen`; im Fehler-Log ein offener Eintrag der Stufe `error`; an der Kampagne die Notiz `Import unvollständig`. Alles Angelegte ist ohne Wirkung (Entwurf, nicht aktiv).

Aufräumen, zwei Wege:

1. Denselben Aufruf mit `bei_vorhandener_kampagne` = `fehlendes_ergaenzen` wiederholen. Er legt an, was fehlt, und schließt die Notiz.
2. Die genannten Datensätze in Airtable von Hand löschen. **Der Import löscht nichts.**

## Grenzen

- `ausgeloest_von` ist eine Angabe des Aufrufers, kein Nachweis: Wer das Secret hat, kann auch einen der zwei Namen senden. Das Secret bekommen deshalb nur Denis und Adel. „Nur prüfen“ geht ohne Namen.
- Die Datei steht in den Ausführungsdaten von n8n (Eingang des Webhooks, Zwischenschritte, Antwort bei „nur prüfen“). Sie kann Geschäftsdaten enthalten (Preise, Rabatte).
- Zwei gleichzeitige Aufrufe mit derselben neuen Kampagnen-ID können beide anlegen: Airtable kennt kein eindeutiges Feld. Der nächste Aufruf meldet dann `kampagnen_id_nicht_eindeutig`. Dasselbe gilt für zwei gleichzeitige Läufe mit `fehlendes_ergaenzen` (doppelte Leitfäden, Lead-Regeln oder Aktionen). Deshalb darf der Workflow nur einen Lauf zugleich ausführen; n8n bietet dafür keine Einstellung je Workflow, deshalb gilt es als Regel für die Bedienung (Chronik (`n8n/workflows/CHRONIK.md`), „Kampagnen-Import“).
- Der Aufbau des Workflows ist mit dem Nachbau des SDK im Repo gelesen (`scripts/compare_export.mjs`), nicht mit `validate_workflow` von n8n.
