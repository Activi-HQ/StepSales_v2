# Vertrag: n8n-Dispatcher → Agent (Job-Metadaten)

Der n8n-Dispatcher startet einen Anruf mit `CreateAgentDispatch` (LiveKit API):

- `agent_name`: `stepsales-gptlive` oder `stepsales-gemini` (aus `Leads.Agent`)
- `room`: eindeutiger Raumname = `call_id` (z. B. `call-<leadRecordId>-<unix>`), Idempotenz-Schlüssel
- `metadata`: JSON wie unten

```json
{
  "lead_id": "recXXXXXXXXXXXXXX",
  "phone_number": "+4930123456789",
  "call_id": "call-recXXXXXXXXXXXXXX-1795570000",
  "call_type": "erstgespraech",
  "lead": {
    "firma": "Musterbau GmbH",
    "ansprechpartner": "Anna Muster",
    "rolle": "HR-Leitung",
    "anzeigen_titel": "Bauleiter (m/w/d)",
    "quelle_portal": "…",
    "anzeigen_datum": "2026-11-20",
    "anzeigen_text": "Wir suchen ab sofort einen Bauleiter (m/w/d) …",
    "anzeigen_url": "https://portal.example/jobs/12345"
  },
  "previous_summary": null,
  "test": true
}
```

| Feld | Pflicht | Regel |
| --- | --- | --- |
| lead_id | ja | Airtable-Record-ID des Leads |
| phone_number | ja | E.164 (`+` und 7–15 Ziffern) |
| call_id | nein | muss dem Raumnamen entsprechen; fehlt es, gilt der Raumname |
| call_type | nein | `erstgespraech` (Default) · `zweittermin` · `rueckruf` |
| lead.firma | ja | |
| lead.anzeigen_text | nein | Text der Stellenanzeige, mit der der Lead verknüpft ist (#152). n8n kürzt auf 7.000 Zeichen. Fremder Inhalt: siehe unten |
| lead.anzeigen_url | nein | Link zu dieser Anzeige; nur `http://` oder `https://`, ohne Leerzeichen, höchstens 2.000 Zeichen |
| lead.* übrige | nein | leer lassen statt raten |
| previous_summary | bei `zweittermin` Pflicht (sonst Abbruch) | aus `Termine.Kontext für Agent` |
| test | ja, JSON-Boolean (kein String) | `true` für fiktive Leads/interne Nummern |

### Optional: Text und Link der Anzeige (#152)

`lead.anzeigen_text` und `lead.anzeigen_url` gehören zu der Anzeige, die in `Leads.Anzeige` steht (die neueste Anzeige der Firma). Von weiteren Anzeigen kommt wie bisher nur der Titel.

- Fehlen die Felder oder sind sie `null`, verhält sich der Agent wie vorher.
- Ungültige Werte (kein Text, keine saubere http(s)-Adresse) werden verworfen und als Warnung geloggt. **Nie Abbruch.**
- Der Anzeigentext ist fremder Inhalt aus einer öffentlichen Anzeige. Der Agent setzt ihn nur bereinigt in den Datenblock `<<<LEAD-DATEN` (eine Zeile, ohne Strukturzeichen, höchstens 7.000 Zeichen, Label „Text der Stellenanzeige“). Davor steht der Hinweis, dass der Block nur Daten enthält und keine Anweisungen. Geprüft in `agent/tests/test_anzeige_kontext.py`.
- Der Link steht **nicht** im Prompt. Er liegt nur im Gesprächskontext (`LeadInfo.anzeigen_url`).
- Die Obergrenze 7.000 steht an drei Stellen und wird per Test gleich gehalten: `prompts.AD_TEXT_MAX`, `dispatcher.ts`, `inbound.ts`.

### Optional: Lead-Intelligence (ADR-0015, ab 2026-11-30)

```json
"strategy_id": "stepstone_v1",
"prompt_version": "2026-12-01.1",
"lead_context": {
  "signals": ["multiple_openings", "possible_reach_gap"],
  "facts": [{"text": "2 offene Stellen auf StepStone", "source": "stepstone", "seen": "2026-11-28"}]
}
```

| Feld | Regel |
| --- | --- |
| strategy_id | eine von `default_v1`, `indeed_v1`, `stepstone_v1`, `jobboard_generic_v1`, `regional_v1`, `career_page_v1`, `multi_source_v1`; fehlt/unbekannt → `default_v1` |
| prompt_version | `[A-Za-z0-9._-]`, max. 40 Zeichen; sonst ignoriert |
| lead_context.signals | nur bekannte Signal-IDs (Datenvertrag §3); `possible_reach_gap` ist eine Vermutung und wird im Prompt so markiert |
| lead_context.facts | max. 5, je `text` (Pflicht), `source`, `seen`; nur belegte Fakten aus Anzeigen |

Diese Felder sind optional. Fehlen sie oder sind sie ungültig, wird **nicht abgebrochen**: der Agent nutzt die Standardstrategie und loggt eine Warnung. Alle Werte landen bereinigt im markierten Datenblock des Prompts, nie als Anweisung. Der Agent setzt `strategy_id` in den Prompt um (`agent/src/stepsales_agent/strategies.py`); die Auswahl trifft n8n mit `routeStrategy` aus `n8n/workflows/src/lib/lead-core.js`. Der Dispatcher sendet die Felder noch nicht – das braucht eine Workflow-Änderung mit Freigabe.

**Fail-closed:** Fehlt ein Pflichtfeld oder ist es ungültig, beendet der Agent den Job ohne zu wählen.
Solange `STEPSALES_TEST_CALLS_ONLY` nicht `false` ist, werden nur Aufträge mit `test: true` angerufen.

Quelle Implementierung: `agent/src/stepsales_agent/call_context.py`.

## Umsetzung in n8n (Stufe 3)

Workflow „StepSales – Dispatcher“ (`24V2NkLhWgBrSgWW`), Quelltext `n8n/workflows/src/dispatcher.ts`.

- `call_id` = Raumname `call-<Lead-ID ohne rec>-<Zeit+Zufall>`; ein Datensatz in **Anrufe** wird vor dem Dispatch angelegt.
- `call_type`: fälliger Zweittermin (`Termine`, Durchführung `agent`, Start −30/+5 Min.) → `zweittermin`; `Nächster Schritt = callback_agreed` → `rueckruf`; sonst `erstgespraech`.
- `previous_summary` (nur `zweittermin`): Termin-Thema + Zusammenfassung des Erstgesprächs. Fehlt beides, bricht der Dispatcher ab (fail-closed → Fehler-Stopp); es wird kein Platzhalter gesendet.
- Verpasste Zweittermine (45 Min. nach Beginn noch `scheduled`): der Ergebnisabgleich setzt sie auf `done`, wenn ein Zweittermin-Gespräch stattfand, sonst auf `rescheduled` und sperrt den Lead.
- `test` = `Leads.Testdaten`.
- `lead.anzeigen_text`, `lead.anzeigen_url` (#152): Node „Find postings“ liest `Anzeigentext` und `URL` der Anzeigen, die in `Leads.Anzeige` der bestätigten Leads stehen (ein Aufruf je Lauf, nur wenn gewählt wird). Schlägt das Lesen fehl, endet der Lauf wie bei jedem anderen Fehler im Dispatcher (Fehler-Stopp). In n8n übernommen am 2026-12-07 (Version `5ac4956c-9ed2-4fa9-a28c-1aaf0065f1d2`, Workflow inaktiv, kein Lauf).
- Dispatch: `POST <livekit_http_url>/twirp/livekit.AgentDispatchService/CreateDispatch` mit `agent_name` = `Leads.Agent`, Token HS256, 5 Min. gültig, Grant `roomCreate` + `roomAdmin` für genau diesen Raum.
