# Runbook: Inbound-Agent `stepsales-inbound` (#69, ADR-0021)

Eigener produktiver LiveKit-Agent für eingehende Anrufe. Gleicher Code wie Outbound (`agent/`), Rolle über `STEPSALES_ROLE=inbound`. Modell GPT-Live.

**Stand 2026-12-02:** Deployt im Web-Test-Modus als `CA_ML4PuQ6Ybaw6` (Config `agent/livekit.inbound.toml`, Version `bz9dEz884PzL`), Secrets `STEPSALES_VARIANT=gptlive`, `STEPSALES_ROLE=inbound`, `STEPSALES_WEB_TEST=true`, `STEPSALES_TEST_CALLS_ONLY=true`; Modell über LiveKit Inference, bis der eigene OpenAI-Key eingetragen ist. Echte Anrufe erst nach SIP-Inbound-Trunk und Nummer (#18, #9).

**Stand 2026-12-04:** n8n „StepSales – Inbound“ (`jkSywgFAkTd5nmuJ`): alle 11 Airtable-Nodes auf „StepSales Airtable“ umgestellt. Manuell geprüft (Exec 125074–125080, Nummer +4930000000001, Test-Lead `reckwCjQBEcINeCM3` mit `Testdaten` = an, danach `DNC` = an): unbekannte Nummer → kein Treffer; `create_inbound_lead` → neuer Lead (nicht wählbar, Quelle `inbound`); gleiche Nummer in anderer Schreibweise (`030 000000001`) → erkannt, mit Anrufhistorie; Lead auf DNC → Hinweis „nicht verkaufen“. Am 2026-12-04 von Adel freigegeben und aktiviert (Version `b9cbceb0`); ohne Secret antwortet der Webhook mit 403.

Agent Console: `https://cloud.livekit.io/projects/d_stepsalesv2-walghbs5/agents/console?agentName=stepsales-inbound&autoStart=false`

## Ablauf eines Anrufs

1. SIP-Dispatch-Regel legt einen Raum an und schickt `stepsales-inbound` hinein.
2. Agent liest die Anrufernummer (`sip.phoneNumber`) und die angerufene Nummer (`sip.trunkPhoneNumber`, bestimmt die Kampagne, #243). Bis zum Pilot: nur Nummern aus `STEPSALES_INBOUND_TEST_NUMBERS`, sonst sofort auflegen.
3. Code fragt n8n `lookup_caller` (Webhook `/webhook/stepsales-inbound`).
4. Agent meldet sich sofort: Marke, Name, KI-Hinweis, „Was kann ich für Sie tun?“.
5. Erkannt → Bezug auf den letzten Kontakt. Unklar → Firma/Name erfragen, `link_inbound_call`. Unbekannt → `create_inbound_lead`.
6. Strategie nach Lead-Status (`agent/src/stepsales_agent/inbound.py`): Rückruf, offenes Angebot, Kunde, neuer Anrufer; DNC → nichts verkaufen.
7. Danach dieselben Verkaufs-Tools wie Outbound (über `/webhook/stepsales-tools`, mit der zugeordneten `lead_id`). Ohne Zuordnung sind sie gesperrt.

## Voraussetzungen

| Was | Wo | Wer |
| --- | --- | --- |
| n8n „StepSales – Inbound“ aktiv, Credentials auf „StepSales Airtable“ umgestellt | n8n | Claude auf „bestätige“ |
| Inbound-Trunk + Dispatch-Regel auf `stepsales-inbound` | LiveKit Cloud / FusionPBX / sipgate (#18) | Adel |
| Berliner Rufnummer | sipgate (#9) | Denis |
| Produktiver Platz frei (Ship: 2) | alten Agent `stepsales-gemini` löschen | Adel/Denis (`lk agent delete` ist für Claude gesperrt) |

## Secrets / Umgebung (`lk agent create`)

| Variable | Wert |
| --- | --- |
| `STEPSALES_VARIANT` | `gptlive` |
| `STEPSALES_ROLE` | `inbound` |
| `N8N_TOOLS_WEBHOOK_URL` / `_SECRET` | wie Outbound |
| `N8N_INBOUND_WEBHOOK_URL` | optional; Standard: Tools-URL mit `stepsales-inbound` statt `stepsales-tools` |
| `STEPSALES_TEST_CALLS_ONLY` | `true` bis zum Pilot |
| `STEPSALES_INBOUND_TEST_NUMBERS` | interne Testnummern, E.164, kommagetrennt |
| `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` | **nicht setzen** (Inbound wählt nie) |

## Deploy (nur nach „bestätige“)

```powershell
cd C:\StepSale\StepSales_v2\agent
lk agent create -y --config livekit.inbound.toml --region eu-central --secrets-file <datei außerhalb des Repos> .
```

Danach `lk agent list`: `stepsales-inbound` / production. Weitere Versionen: `lk agent deploy -y --config livekit.inbound.toml .` – ohne `--config` trifft der Befehl den Outbound-Agent.

## Gemini als Non-Production-Deployment

Gemini läuft als Deployment `gemini` des Agents `stepsales-gptlive` (gleiches Image, gleiche Secrets; Code schaltet bei `LIVEKIT_AGENT_DEPLOYMENT=gemini` auf Gemini):

```powershell
lk agent deploy --deployment gemini
```

Eigenes Modell/Stimme nur über `STEPSALES_GEMINI_MODEL` / `STEPSALES_GEMINI_VOICE`. Cold Start, keine Metriken, kein Rollback, Redeploy trennt laufende Gespräche – nur für Tests.

## Test

1. **Browser-Test** (ohne SIP): Agent mit `STEPSALES_WEB_TEST=true` und `STEPSALES_ROLE=inbound` lokal starten, in der Agent Console verbinden. Nummer ist leer → „unbekannt“; „Firma Test“ sagen → Treffer → Zuordnung; sonst neuer Lead (alles simuliert, nichts in Airtable).
2. **Testanruf** (nach #18): von einer Testnummer anrufen; prüfen: Begrüßung mit KI-Hinweis, Zuordnung, `Anrufe` Typ `inbound` mit Lead, Ergebnis gespeichert.
3. Von einer fremden Nummer anrufen → Agent legt sofort auf (solange `STEPSALES_TEST_CALLS_ONLY=true`).

## Rollback

`lk agent rollback --config livekit.inbound.toml --version <Version>` (nur production; Freigabe nötig; Ablauf: [rollback.md](rollback.md)). Notfall: Dispatch-Regel deaktivieren → Anrufe erreichen den Agent nicht mehr.

## Offen

- Inbound-Strategietexte sind Entwürfe (Freigabe Owner wie D6).
- Weiterleitung an einen Menschen („Ich möchte mit jemandem sprechen“) gibt es noch nicht.
