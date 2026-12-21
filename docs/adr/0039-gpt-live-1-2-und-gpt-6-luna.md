# ADR-0039: GPT-Live 1.2 und gpt-6-luna über den globalen OpenAI-Endpunkt

- **Status:** Akzeptiert (Owner, Chat 2026-12-21)
- **Datum:** 2026-12-21
- **Bezug:** #578, #580, #577, #579, Discussion #558, ADR-0013, ADR-0036
- **Ersetzt:** in [ADR-0036](0036-gpt-live-1-1-direkt-ueber-openai.md) die Modellangabe (1.1 → 1.2) und den Plan, vor dem Pilot auf einen EU-Weg zu wechseln. Der Rest von ADR-0036 gilt weiter: der Weg direkt über OpenAI, `OPENAI_API_KEY` auch am Inbound-Agent und der Rückfall über LiveKit Inference.

## Kontext

Geprüft am 2026-12-21 gegen die OpenAI-Dokumentation und das SDK:

- **`gpt-live-1.2` ist verfügbar.** OpenAI führt es als aktuelles Modell (Live-Endpoint `v1/live/sessions`, $0,05/min Audio, $0,07/min mit Video). Die Delegations-Doku und der WebRTC-Quickstart verwenden es in allen Beispielen.
- **`gpt-live-1.2` ist nicht EU-datenresidenzfähig.** In der Tabelle „Which models and features are eligible for data residency?“ stehen für `/v1/live/sessions` als *Supported models and snapshots* nur `gpt-live-1` und `gpt-live-1.1`. `gpt-live-1.2` fehlt.
- **Das Backend-Modell ist davon unberührt.** `gpt-6-luna` ist für `/v1/responses` **inklusive** Europa gelistet. OpenAI empfiehlt in der Delegations-Doku wörtlich: „Start with `gpt-6-luna`, or try `gpt-6-sol` for more complex backend tasks.“
- **LiveKit Agents kennt 1.2 nicht.** Eine Code-Suche im Repo `livekit/agents` nach `gpt-live-1.2` liefert keine Treffer; die LiveKit-Doku führt nur `openai/gpt-live-1` und `openai/gpt-live-1.1` und sagt weiterhin „Audio only. The plugin doesn't support video or image input“. Der Plugin-Pfad ist WebSocket (`aiohttp ws_connect` auf `<base_url>/live/sessions`) und setzt `audio.format` — Video ist darüber nicht übertragbar.
- **Der Agent fährt den globalen Endpunkt.** `OPENAI_BASE_URL` bleibt leer; `load_settings()` entfernt leere Werte aus der Umgebung, damit der SDK-Standard `https://api.openai.com/v1` greift (#586 — vorher brach ein leerer Wert die Verbindung erst beim ersten Anruf). Der EU-Weg ist seit #556 nicht mehr blockierend und liegt als Discussion #558 auf `feature:später`.
- **`gpt-live-1` ist abgekündigt** (OpenAI: Deprecated, Shutdown 1. Juni 2027, Ersatz `gpt-live-1.1`).

## Entscheidung

1. **Sprachmodell: `openai/gpt-live-1.2`** für Outbound und Inbound, direkt über OpenAI mit eigenem Key.
2. **Backend-Modell: `gpt-6-luna`** als Voreinstellung im Code (`DEFAULT_BACKEND_MODEL`), überschreibbar über `STEPSALES_GPTLIVE_BACKEND_MODEL`. Vorher galt der SDK-Default (`gpt-5.6-luna`) — fremder Code, der sich mit einem SDK-Update ändern kann (ADR-0013).
3. **Weg: globaler Endpunkt**, `OPENAI_BASE_URL` bleibt leer.
4. **Die EU-Datenresidenz des Sprachmodells wird bewusst nicht genutzt.** Das ist der Preis für Punkt 1 und ausdrücklich Teil der Entscheidung.
5. **`Anrufe.Modell` trägt den Anbieter**, nicht die Modellversion (`OpenAI`, `Google`). Damit ändert sich der Wert nicht mehr bei jedem Modell-Update. Die genaue Version steht im Tracing (`stepsales.model`, `stepsales.backend_model`).

## Konsequenzen

- **Gesprächsaudio geht an OpenAI in die USA.** Bisher galt das als Zustand der Testphase (ADR-0036: „Gesprächsaudio geht in Tests an OpenAI in den USA. Nur Testgespräche mit fiktiven Daten.“). Mit dieser Entscheidung ist es der **dauerhafte** Zustand. Die AVV-/DSGVO-Frage vor echten Leads (#550, Discussion #558) ist damit eine Frage zur **US-Verarbeitung**, nicht zur EU-Verarbeitung.
- **Der EU-Weg verlangt einen Rückschritt.** Wird Discussion #558 später gebraucht, muss `STEPSALES_MODEL` zurück auf `openai/gpt-live-1.1` — oder es wird bewusst ohne EU-Garantie gefahren.
- **Der LiveKit-Inference-Rückfall kann 1.2 nicht fahren.** LiveKit Inference führt nur `gpt-live-1` und `openai/gpt-live-1.1`. Ein Rückfall wäre also immer ein anderes Modell als das produktive. Zusätzlich ist der heutige Rückfallwert `openai/gpt-live-1` abgekündigt.
- **Video bleibt ungenutzt.** Es ist die Neuerung von 1.2, aber der Plugin-Pfad ist audio-only. Der Mehrwert ist die neuere Modellgeneration.
- **Das Backend-Modell rechnet OpenAI pro Token ab**, das Sprachmodell pro Minute. Die Kostenstruktur ändert sich gegenüber dem SDK-Default.
- **Kein Kopplungstest nötig.** Weil `Anrufe.Modell` nur den Anbieter trägt, gibt es keine zwei Stellen mehr, die auseinanderlaufen können. Der Dispatcher kennt den Anbieter aus dem Agentennamen.

## Verworfene Alternativen

- **Bei `gpt-live-1.1` bleiben.** Wäre EU-datenresidenzfähig und von LiveKit dokumentiert. Verworfen: der Owner will die neuere Modellgeneration.
- **`gpt-live-1.2` nur im Test-Deployment, produktiv 1.1.** Liefert Vergleichsdaten ohne Produktivrisiko, kostet aber ein zweites Deployment und eine dauerhafte Pflege zweier Stände. Verworfen.
- **Über LiveKit Inference gehen.** Führt 1.2 gar nicht; außerdem ist die EU-Region-Restriction des Projekts an (ADR-0036).
- **Die Modellversion in `Anrufe.Modell` schreiben.** Jede Modellversion hätte einen Eingriff in `dispatcher.ts` und eine Übernahme nach n8n gekostet — für ein Feld, das keine Auswertung liest.
- **Das Feld umbenennen oder löschen.** Umbenennen ist eine Schemaänderung mit Risiko; Löschen wirft die einzige Aufzeichnung weg, welcher Anbieter einen Anruf geführt hat.
