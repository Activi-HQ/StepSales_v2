# ADR-0036: GPT-Live 1.1 direkt über OpenAI

- **Status:** Akzeptiert (Owner, Chat 2026-12-18, 21:03, 21:30, 21:38 und 22:05 Uhr; geändert 23:14 Uhr, #556)
- **Datum:** 2026-12-18
- **Bezug:** #549, #550, #553, #556, ADR-0013
- **Ersetzt:** durch [ADR-0039](0039-gpt-live-1-2-und-gpt-6-luna.md) (2026-12-21) die Modellangabe (1.1 → 1.2) und den Plan, vor dem Pilot auf einen EU-Weg zu wechseln. Der Rest gilt weiter: der Weg direkt über OpenAI, `OPENAI_API_KEY` auch am Inbound-Agent und der Rückfall über LiveKit Inference.

## Kontext

Denis will GPT-Live 1.1 statt 1 für Outbound und Inbound. Geprüft am 2026-12-18:

- Das LiveKit-Projekt StepSalesV2 hat Datenregion `eu` und „Inference region restriction“ an; die Agents laufen in `eu-central`. In der EU-Modellliste von LiveKit Inference (`list_models`, Pin `eu`) steht `openai/gpt-live-1`, aber nicht `openai/gpt-live-1.1`. Über Inference wird 1.1 im Projekt also abgelehnt.
- Das SDK (`livekit-agents` 1.8.13 und 1.9.6) baut `GPTLiveModel(model="gpt-live-1.1")` ohne Einschränkung. Die Verbindung geht an `<base_url>/live/sessions`; das Hintergrundmodell ruft OpenAI selbst auf. `OPENAI_BASE_URL` steuert die Adresse.
- OpenAI („Data residency“) erlaubt `gpt-live-1` und `gpt-live-1.1` auf `eu.api.openai.com` für Projekte der Region Europa (+10 % Preis).

## Entscheidung

- Voreinstellung: Modell `openai/gpt-live-1.1`, Weg `STEPSALES_GPTLIVE_BACKEND=openai` (ADR-0013), für beide Agents.
- Bau und Tests mit dem bestehenden OpenAI-Key auf dem globalen Endpunkt (Entscheidung 22:05 Uhr).
- Echte Anrufe erst mit geklärtem AVV. Das ist eine organisatorische Regel: Die Startsperre ohne EU-Endpunkt aus #549 hat Denis am 2026-12-18 um 23:14 Uhr wieder ausbauen lassen (#556).
- Vor dem Pilot wird geprüft, ob LiveKit 1.1 in der EU anbietet. Dann Umstellung per Secret auf LiveKit Inference (Entscheidung 21:38 Uhr); sonst EU-Projekt bei OpenAI (#553).

## Konsequenzen

- Der Inbound-Agent braucht jetzt `OPENAI_API_KEY`; ohne startet er nicht (fail-fast).
- Rückfall ohne Code: `STEPSALES_GPTLIVE_BACKEND=inference` und `STEPSALES_MODEL=openai/gpt-live-1`.
- Gesprächsaudio geht in Tests an OpenAI in den USA. Nur Testgespräche mit fiktiven Daten.
- Kosten laufen über OpenAI, nicht über das LiveKit-Guthaben.
