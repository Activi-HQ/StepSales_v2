# Vertrag: Transkript-Ablage (R2)

Stand: 2026-12-16, Version 1. Bezug: #483, [ADR-0035](../adr/0035-transkript-ablage-in-r2.md).

**Wer schreibt:** n8n, Workflow „StepSales – Transkript ablegen“ (`n8n/workflows/src/transkript-ablegen.ts`), mit den Daten, die der Agent am Gesprächsende schickt (`agent/src/stepsales_agent/transcript.py`). Quelltext vorhanden, in n8n nicht angelegt.
**Wer liest:** das Dashboard (`dashboard/src/transcripts.ts`), nur lesend. Gebaut.

## Ort

| | |
| --- | --- |
| Bucket | `stepsales-transkripte`, Cloudflare R2, Jurisdiktion EU, privat |
| Schlüssel | `transkripte/v1/<Call-ID>.json` |
| Call-ID | Wert aus `Anrufe.Call-ID` (= Raumname in LiveKit). Erlaubt: Buchstaben, Ziffern, `-`, `_`; 3 bis 120 Zeichen; erstes Zeichen Buchstabe oder Ziffer |
| Inhaltstyp | `application/json`, UTF-8 |
| Größe | höchstens 1.000.000 Bytes; größere Dateien liest das Dashboard nicht |

Eine Datei je Gespräch. Ein zweites Schreiben mit derselben Call-ID ersetzt die Datei.

## Datei

```json
{
  "version": 1,
  "call_id": "call-XXXXXXXXXXXXXX-abc123",
  "agent": "stepsales-gptlive",
  "started_at": "2026-12-01T08:30:00.000Z",
  "ended_at": "2026-12-01T08:33:04.000Z",
  "test": true,
  "items": [
    { "role": "agent", "text": "…", "at": "2026-12-01T08:30:02.000Z" },
    { "role": "user", "text": "…", "at": "2026-12-01T08:30:09.000Z" },
    { "role": "tool", "text": "save_call_result", "at": null }
  ]
}
```

| Feld | Pflicht | Regel |
| --- | --- | --- |
| `version` | ja | genau `1` |
| `call_id` | ja | gleich der Call-ID im Schlüssel; sonst gilt die Datei als nicht lesbar |
| `items` | ja | Liste in Gesprächsreihenfolge |
| `items[].role` | ja | `agent`, `user` oder `tool`. Einträge mit anderer Rolle zeigt das Dashboard nicht |
| `items[].text` | ja | Text. Bei `tool` nur der Name des Werkzeugs, **keine Argumente und keine Ergebnisse** (dort stehen Telefonnummer, E-Mail, Preise) |
| `items[].at` | nein | ISO-Zeit in UTC oder `null` |
| `agent`, `started_at`, `ended_at`, `test` | nein | für spätere Auswertung; das Dashboard nimmt diese Angaben aus Airtable |

**Nicht in die Datei:** Systemanweisungen (Prompt), Telefonnummern und E-Mail-Adressen als eigene Felder, Zugangsdaten.

## Sendung des Agents an n8n

`POST /webhook/stepsales-transkript`, Header `X-StepSales-Secret` (dasselbe Secret wie der Tools-Webhook). Einmal je Gespräch, nach dem Auflegen, ohne Wiederholung.

```json
{
  "tool": "store_transcript",
  "call_id": "call-XXXXXXXXXXXXXX-abc123",
  "agent": "stepsales-gptlive",
  "args": { "version": 1, "started_at": "…", "ended_at": "…", "test": true, "items": [ … ] }
}
```

| Antwort | Bedeutung |
| --- | --- |
| `200 {"ok": true, "data": {"stored": true, "items": 3}}` | abgelegt |
| `200 {"ok": false, "error": {"code": "not_test"}}` | kein Testgespräch laut `Anrufe.Testdaten`; nichts abgelegt |
| `200 {"ok": false, "error": {"code": "call_unknown"}}` | kein Anruf mit dieser Call-ID in Airtable |
| `200 {"ok": false, "error": {"code": "call_ambiguous"}}` | zehn oder mehr Anrufe mit dieser Call-ID; nichts abgelegt |
| `200 {"ok": false, "error": {"code": "too_large"}}` | Datei über 1.000.000 Bytes |
| `400 {"ok": false, "error": {"code": "bad_request"}}` | Umschlag, Call-ID oder Einträge ungültig |
| `500` ohne Inhalt | Airtable oder R2 nicht erreichbar |

n8n baut die Datei neu auf: Aus jedem Eintrag bleiben nur `role`, `text`, `at`. `test` in der Datei kommt aus `Anrufe.Testdaten`, nicht aus der Sendung. Ein Eintrag mit `role: "tool"`, dessen Text mehr als ein Name ist, macht die ganze Sendung ungültig.

Gibt es die Call-ID in `Anrufe` mehrfach, müssen alle Zeilen `Testdaten` tragen. Der Agent kürzt von vorn: höchstens 1000 Einträge und höchstens 900.000 Bytes; es bleiben die neuesten. Beim Inbound gilt als Testgespräch nur ein Anruf von einer Nummer aus `STEPSALES_INBOUND_TEST_NUMBERS`.

Der Agent schickt nichts, wenn `N8N_TRANSCRIPT_WEBHOOK_URL` leer ist, im Web-Test, bei einem Gespräch ohne Wortmeldung und, solange `STEPSALES_TRANSCRIPT_TEST_ONLY` gilt, bei jedem Gespräch, das kein Testgespräch ist. Ein Fehler beim Ablegen ändert das Ergebnis des Anrufs nicht.

## Was das Dashboard daraus macht

- Zeigt höchstens 1.000 Einträge und je Eintrag höchstens 4.000 Zeichen; die Zahl aller Einträge steht dabei.
- Zustände der Antwort `/api/transcript`: `ok`, `missing` (keine Datei), `invalid` (kein JSON, falsche Version, fremde Call-ID, zu groß), `no_call_id` (Anruf ohne Call-ID), `not_configured` (keine Bindung), `error` (Ablage antwortet nicht).
- Der Text geht als Text in die Seite, nie als HTML.

## Änderungen am Format

Neue Felder dürfen dazukommen. Ändert sich die Bedeutung eines Felds, bekommt die Datei `version: 2` und einen neuen Ordner `transkripte/v2/`.
