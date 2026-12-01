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
    "anzeigen_datum": "2026-11-20"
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
| lead.* übrige | nein | leer lassen statt raten |
| previous_summary | bei `zweittermin` Pflicht (sonst Abbruch) | aus `Termine.Kontext für Agent` |
| test | ja, JSON-Boolean (kein String) | `true` für fiktive Leads/interne Nummern |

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
- Dispatch: `POST <livekit_http_url>/twirp/livekit.AgentDispatchService/CreateDispatch` mit `agent_name` = `Leads.Agent`, Token HS256, 5 Min. gültig, Grant `roomCreate` + `roomAdmin` für genau diesen Raum.
