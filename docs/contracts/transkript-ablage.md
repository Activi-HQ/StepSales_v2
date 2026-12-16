# Vertrag: Transkript-Ablage (R2)

Stand: 2026-12-16, Version 1. Bezug: #483, [ADR-0035](../adr/0035-transkript-ablage-in-r2.md).

**Wer schreibt:** n8n („Agent-Tools“), mit den Daten, die der Agent am Gesprächsende schickt. Noch nicht gebaut.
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

## Was das Dashboard daraus macht

- Zeigt höchstens 1.000 Einträge und je Eintrag höchstens 4.000 Zeichen; die Zahl aller Einträge steht dabei.
- Zustände der Antwort `/api/transcript`: `ok`, `missing` (keine Datei), `invalid` (kein JSON, falsche Version, fremde Call-ID, zu groß), `no_call_id` (Anruf ohne Call-ID), `not_configured` (keine Bindung), `error` (Ablage antwortet nicht).
- Der Text geht als Text in die Seite, nie als HTML.

## Änderungen am Format

Neue Felder dürfen dazukommen. Ändert sich die Bedeutung eines Felds, bekommt die Datei `version: 2` und einen neuen Ordner `transkripte/v2/`.
