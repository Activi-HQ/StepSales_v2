# Runbook: Agent auf LiveKit Cloud deployen

**Auslöser:** neue Agent-Version, Secret-Änderung, Wechsel Web-Test → Telefonie.

## Stand (2026-12-07, Issues #19, #69, #152, ADR-0021)

| Agent | Agent-ID | Region | Rolle | Modus | Config-Datei |
| --- | --- | --- | --- | --- | --- |
| `stepsales-gptlive` | `CA_hsZnEzmbGUk9` | `eu-central` | Outbound, GPT-Live (`STEPSALES_GPTLIVE_BACKEND=openai`) | Web-Test (kein SIP, simulierte Tools) | `agent/livekit.toml` |
| `stepsales-inbound` | `CA_ML4PuQ6Ybaw6` | `eu-central` | Inbound, GPT-Live (`STEPSALES_ROLE=inbound`) | Web-Test | `agent/livekit.inbound.toml` |

- **Zuletzt deployt am 2026-12-07 von `main` (`ba80a98`, enthält #152):** gptlive Version `x6sWeA6PDii4`, inbound Version `5cacHdTrt2nc`; beide `Running`, Log `registered worker`. Vor dem Deploy 567 Unit-Tests und ruff grün. Quelle: Bericht der Deploy-Sitzung, vom Owner am 2026-12-07 um 01:52 Uhr im Chat weitergegeben. Die Sitzung, die das hier einträgt, hat keinen Zugang zu LiveKit und hat Versionen und Status nicht selbst gelesen.
- Davor: beide am 2026-12-02 von `main` deployt (gptlive: Version `FL5FLuwqMDKC`, inbound: `bz9dEz884PzL`), Log `registered worker` mit richtigem `agent_name`.
- Der frühere Agent `stepsales-gemini` (`CA_gXnn4uWwoxzz`) wurde am 2026-12-02 von Adel gelöscht (Platz für Inbound, ADR-0021). Ein Gemini-Deployment ist bewusst **noch nicht** angelegt.
- **Inbound** läuft vorerst über LiveKit Inference (kein `OPENAI_API_KEY`). Für den eigenen Key: Key im Dashboard beim Inbound-Agent eintragen, dann `lk agent update-secrets --config livekit.inbound.toml -y --secrets STEPSALES_GPTLIVE_BACKEND=openai`.
- Bei **jedem** Befehl für Inbound `--config livekit.inbound.toml` angeben; ohne landet er beim Outbound-Agent.

**GPT-Live über eigenen OpenAI-Key ([ADR-0013](../adr/0013-gptlive-direkt-ueber-openai.md)):** `OPENAI_API_KEY` im Dashboard als Secret eintragen, dann `lk agent update-secrets -y --secrets STEPSALES_GPTLIVE_BACKEND=openai`. Zurück: `…=inference`.

**Inference-Guthaben:** Am 2026-11-26 ist das Realtime-Kontingent des Projekts ausgelaufen (`Realtime (sts) credit quota exhausted`, 429). Ohne Guthaben bricht jede Session sofort ab, auch in der Agent Console. Lösung: Plan erhöhen oder auf den nächsten Abrechnungszyklus warten.

**Grenze des LiveKit-Plans:** Ship-Plan, 2 produktive Agents (beide belegt) und 2 Non-Production-Deployments je Agent ([ADR-0021](../adr/0021-inbound-rolle-und-deployments.md)).

## Voraussetzungen

- LiveKit CLI ≥ 2.20 (`lk --version`), Projekt verbunden: `lk cloud auth` (Browser) oder `lk project add <name> --url … --api-key … --api-secret … --default`.
- Befehle im Ordner `agent/`. `LIVEKIT_URL`, `LIVEKIT_API_KEY` und `LIVEKIT_API_SECRET` setzt LiveKit Cloud im Container selbst (docs.livekit.io/deploy/agents/builds/).
- Secrets nie ins Repo: Secrets-Datei außerhalb des Repos anlegen (`umask 077`) und nach dem Deploy löschen.

## Secrets je Modus

| Variable | Web-Test | Telefonie (Stufe 4) |
| --- | --- | --- |
| `STEPSALES_VARIANT` | `gemini` oder `gptlive` | `gemini` oder `gptlive` |
| `STEPSALES_WEB_TEST` | `true` | weglassen |
| `STEPSALES_TEST_CALLS_ONLY` | `true` | `true` bis zum Pilot |
| `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` | **nicht setzen** (sonst Startfehler) | Pflicht |
| `N8N_TOOLS_WEBHOOK_URL` / `_SECRET` | nicht nötig | Pflicht |
| `LANGFUSE_BASE_URL` / `_PUBLIC_KEY` / `_SECRET_KEY` | optional | empfohlen |
| `STEPSALES_GPTLIVE_BACKEND` | `inference` (Default) oder `openai` | wie Web-Test |
| `OPENAI_API_KEY` | Pflicht bei `openai`; nur im Dashboard eintragen (Agents → Agent → Secrets) | wie Web-Test |

Web-Test und SIP-Trunk schließen sich im Code aus (`load_settings` und `_run_call`). Ein Web-Test-Deployment kann daher nie wählen.

**Was deployt wird:** `lk agent deploy` lädt den Inhalt von `agent/` **aus dem lokalen Arbeitsverzeichnis** hoch, nicht aus GitHub. Deshalb immer von `main` deployen, nachdem der PR gemergt ist (`git checkout main && git pull`). Nur für Tests vor dem Merge darf vom Branch deployt werden; das gehört dann in den PR.

## Schritte

1. Unit-Tests: `uv run pytest`, Lint: `uv run ruff check src tests`.
2. Erstes Deployment: `lk agent create -y --region eu-central --config livekit.<variante>.toml --secrets-file <datei> .`
3. Neue Version: `lk agent deploy -y .`
4. Secrets ändern (startet neu): `lk agent update-secrets --secrets-file <datei>`
   - Variante umschalten (nur eine Variante setzen, bestehende Secrets bleiben): `lk agent update-secrets -y --secrets STEPSALES_VARIANT=gptlive`. Danach meldet sich der Agent als `stepsales-gptlive` an.

## Kontrolle danach

- `lk agent status` → `Running`, Name wie erwartet.
- `lk agent logs` → `registered worker`, kein `error initializing process`.
- Sprach-Simulation (läuft komplett in LiveKit Cloud, kostet Inference; `-k 3` = jedes Szenario dreimal):
  `lk agent simulate audio --agent-name stepsales-gptlive --scenarios simulations/webtest.yaml -k 3 --concurrency 2 -y`
  Mit mehr als 2 parallelen Läufen sind auf dieser Instanz Fehler aufgetreten (Agent tritt nicht bei, hört nicht).
- Selbst sprechen: LiveKit-Dashboard → Agents → Agent Console:
  `https://cloud.livekit.io/projects/d_stepsalesv2-walghbs5/agents/console?agentName=stepsales-gptlive&autoStart=false`
  Im Web-Test eröffnet der Agent, sobald du verbunden bist. Der Lead ist fiktiv („TEST Musterbau GmbH“), die Pakete heißen „TEST-Paket S/M“. Es geht keine Mail raus, nichts wird gespeichert.

## Rollback

- `lk agent versions` → Version wählen → `lk agent rollback --version <Version>` (Pflichtangabe). Ablauf und Eindämmung: [rollback.md](rollback.md).
- Notfall: `lk agent delete`. Danach ist die Agent-ID weg und es braucht ein neues `create`.

## Eskalation

Startfehler oder fehlerhafte Jobs: Logs sichern (`lk agent logs --log-type=build` für Builds) und im Issue vermerken. Während Stufe 4 bleibt zusätzlich `Config.dial_enabled = false` ([Kill-Switch](kill-switch.md)).
