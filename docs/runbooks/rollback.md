# Runbook: Agent-Version zurückrollen (#19)

Gilt für die produktiven LiveKit-Agents `stepsales-gptlive` (`CA_hsZnEzmbGUk9`, Config `agent/livekit.toml`) und `stepsales-inbound` (`CA_ML4PuQ6Ybaw6`, Config `agent/livekit.inbound.toml`). Rollback braucht „bestätige“ (AGENTS.md §4) und ist für Claude nur mit Rückfrage erlaubt (`.claude/settings.json`).

## Auslöser

- Nach einem Deploy: falsche Ansage, Agent tritt nicht bei, Startfehler im Log, Tools schlagen fehl.
- Fehler, der mit der letzten Version kam und nicht schnell per neuem PR behebbar ist.

## Zuerst eindämmen

1. **Outbound:** Wählen stoppen – [Kill-Switch](kill-switch.md) (`Config.dial_enabled = false`).
2. **Inbound:** in LiveKit die Dispatch-Regel des Inbound-Trunks deaktivieren (sobald es sie gibt, #18). Ohne Regel erreicht kein Anruf den Agent.

## Zurückrollen

Im Ordner `agent/`. Für Inbound bei jedem Befehl `--config livekit.inbound.toml` anhängen.

```powershell
lk agent versions
lk agent rollback --version <Version>
```

Beispiel Inbound: `lk agent rollback --config livekit.inbound.toml --version bz9dEz884PzL`. `--version` ist Pflicht (`lk agent rollback --help`). `versions` zeigt Version, Zeit und Git-Commit; die gewünschte Version aus der Spalte „Version“ übernehmen. Rollback läuft wie ein Deploy: laufende Gespräche dürfen bis zu 1 Stunde zu Ende laufen (LiveKit-Doku „Deployment management“). Instant-Rollback gibt es nur auf bezahlten Plänen (Ship: ja).

Non-Production-Deployments (z. B. ein künftiges `gemini`) haben **keinen** Rollback; dort neu deployen oder löschen (`lk agent delete --deployment <name>`, macht ein Mensch).

## Kontrolle danach

- `lk agent status` → `Running`, Version = gewählte Version.
- `lk agent logs` → `registered worker` mit richtigem `agent_name`, keine Fehler.
- Agent Console: kurzer Testanruf im Web-Test.
- Kill-Switch erst nach erfolgreichem Test wieder auf `true`.

## Danach

- Ursache im Issue festhalten, Fix per PR, normaler Deploy nach [deploy.md](deploy.md).
- Kein Rollback des Codes in `main` nötig, solange der Fix folgt; sonst den PR reverten.

Dieses Runbook nimmt nur die Agent-Version zurück. Einen Workflow in n8n auf einen früheren Stand bringen und Daten in Airtable wiederherstellen: [`backup-wiederherstellung.md`](backup-wiederherstellung.md). Falscher Leitfaden oder Rabatt aus Airtable: [`kampagnen-betrieb.md`](kampagnen-betrieb.md), Abschnitt 4.
