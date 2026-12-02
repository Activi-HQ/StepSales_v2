# ADR-0021: Inbound als eigene Rolle, GPT-Live produktiv, Gemini als Non-Production-Deployment

- **Status:** Akzeptiert (Adel nach Absprache mit Denis im Chat, 2026-12-02)
- **Datum:** 2026-12-02
- **Issue:** #69 (Inbound-Agent), #18 (SIP-Trunk), #19 (Deploy + Runbooks)
- **Ändert:** [ADR-0003](0003-zwei-agents-eine-codebasis.md) (zwei produktive Agents im A/B-Vergleich)

## Kontext

Rückrufe von Leads sollen sofort angenommen, dem Lead zugeordnet und genauso verkauft werden wie im Outbound (#69). Der n8n-Workflow „StepSales – Inbound“ und sein [Vertrag](../contracts/inbound-webhook.md) existieren; einen Inbound-Agenten gibt es weder im Code noch auf LiveKit Cloud.

LiveKit Cloud erlaubt je Plan nur wenige produktive Agents (Ship: 2, Scale: 4; LiveKit-Preise, gelesen 2026-12-02). Beide Plätze belegen heute `stepsales-gptlive` und `stepsales-gemini`.

Non-Production-Deployments (Ship: 2 je Agent) sind laut [LiveKit-Doku](https://docs.livekit.io/deploy/agents/deployments/) **keine eigenen Agents**, sondern Kopien eines bestehenden Agents: gleicher Agent-Name, gleiche Secrets, eigenes Image je Deployment. Sie starten immer kalt, schlafen bei Leerlauf, liefern keine Metriken, haben keinen Rollback, und ein Redeploy trennt laufende Gespräche. Der Worker erfährt sein Deployment über `LIVEKIT_AGENT_DEPLOYMENT` (leer = production).

## Entscheidung

1. **Eine Codebasis, drei Rollen-Varianten** (Variante B aus dem Chat): Verkaufsgespräch, Tools, Regeln, Strategien und Tests bleiben gemeinsam. Neu ist die Rolle `inbound` mit eigenem Gesprächsbeginn, Anrufer-Zuordnung über den Inbound-Webhook (`lookup_caller`, `link_inbound_call`, `create_inbound_lead`) und Strategien nach Lead-Status.
2. **Produktiv auf LiveKit Cloud:**
   - `stepsales-gptlive` (production) – Outbound, Modell GPT-Live
   - `stepsales-inbound` (production) – Inbound, Modell GPT-Live, eigener Deploy, eigenes Runbook `docs/runbooks/inbound.md`
3. **Gemini** läuft nur noch als Non-Production-Deployment `gemini` des Agents `stepsales-gptlive`. Der Code wählt Gemini, wenn `LIVEKIT_AGENT_DEPLOYMENT=gemini`. Nur für Tests und Vergleiche, nicht für echte Kundenanrufe.
4. **A/B-Vergleich pausiert:** echte Anrufe gehen nur an GPT-Live (`Config.ab_split_gptlive_percent = 100`). Leads, die schon `Agent = stepsales-gemini` haben, wählt der Dispatcher künftig mit `stepsales-gptlive`.
5. Der bisherige produktive Agent `stepsales-gemini` wird gelöscht, **sobald** `stepsales-inbound` deployt werden soll. `lk agent delete` macht ein Mensch (für Claude gesperrt, `.claude/settings.json`).

## Umsetzung (2026-12-02, #19)

- `stepsales-gptlive` (`CA_hsZnEzmbGUk9`) neu von `main` deployt; `stepsales-gemini` (`CA_gXnn4uWwoxzz`) von Adel gelöscht; `stepsales-inbound` (`CA_ML4PuQ6Ybaw6`, `agent/livekit.inbound.toml`) neu angelegt. Beide im Web-Test-Modus.
- **Gemini-Deployment vorerst nicht angelegt** (Entscheidung Adel, Option C im Chat): A/B ist pausiert und Gemini hängt am LiveKit-Inference-Guthaben. Anlegen bei Bedarf mit `lk agent deploy --deployment gemini` im Ordner `agent/`; der Code ist vorbereitet.

## Konsequenzen

- Jede Korrektur am Verkaufsgespräch gilt automatisch für Outbound und Inbound.
- Inbound hat eigenen Deploy, Rollback und eigene Kennzahlen, ohne zusätzliche LiveKit-Kosten.
- Gemini-Tests: Cold Start, keine Metriken im Dashboard, kein Rollback. Wer Gemini wieder produktiv will, braucht einen freien produktiven Platz (Scale-Plan oder Ende eines anderen Agents).
- Secrets sind für alle Deployments eines Agents gleich; der Gemini-Zweig braucht keinen eigenen Schlüssel (LiveKit Inference).
- Echte Inbound-Anrufe gehen erst mit SIP-Inbound-Trunk und Dispatch-Regel (#18, Nummer #9). Bis dahin: Tests und Browser-Testmodus.
- Strategietexte für Inbound sind Entwürfe von Claude und brauchen die Freigabe des Owners wie die Outbound-Strategien (D6).

## Verworfene Alternativen

- **Eigene Codebasis für Inbound:** Verkaufslogik doppelt, Korrekturen laufen auseinander.
- **Ein Deployment für Outbound und Inbound:** gemeinsamer Deploy und Rollback, Kennzahlen vermischt.
- **Scale-Plan für einen dritten produktiven Agent:** ab 500 $/Monat, für den Pilot nicht gerechtfertigt.
