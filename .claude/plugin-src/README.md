# Plugin „stepsales“

Version 0.1.1, Stand 2026-12-14. Bündelt die Arbeitsanleitungen (Skills) des Projekts StepSales, damit ein Kollege sie in Claude installieren kann. Quelle ist das Repo `dsactivi-2/StepSales_v2`, Ordner `.claude/skills/`; das Paket wird daraus gebaut und enthält die Skills unverändert.

## Was drin ist

| Skill | Wofür |
| --- | --- |
| `stepsales-voice-kb` | Regeln für den Voice-Agenten: Prompt, Tools, Angebotslogik, Pflichtregeln im Gespräch |
| `stepsales-neue-kampagne` | Fragt ab, was eine neue Kampagne braucht, und erzeugt die Aufnahme-Datei (JSON) |
| `stepsales-theirstack-suche` | Lead-Regel einer Kampagne in eine TheirStack-Suche übersetzen, zählen, Kosten rechnen |
| `stepsales-theirstack-n8n` | TheirStack an n8n anbinden: Abruf, Webhook, Abbildung auf Airtable |
| `stepsales-theirstack-betrieb` | Laufende TheirStack-Anbindung prüfen und entstören |

Das Paket enthält nur Skills. Es bringt keine Verbindungen, keine Zugangsdaten und keine automatischen Abläufe mit.

## Was du zusätzlich brauchst

- Zugriff auf das Repo `dsactivi-2/StepSales_v2`. Die Skills verweisen auf Dateien dort (`AGENTS.md`, `docs/adr/`, `n8n/workflows/`, `airtable/`).
- Für die Arbeit an Live-Systemen eigene Verbindungen in Claude zu Airtable, n8n und TheirStack. Zugangsdaten gibt jeder selbst ein; im Paket steht keiner.

## Regeln, die immer gelten

- `AGENTS.md` im Repo geht jedem Skill vor.
- Ein Skill ist eine Anleitung, keine Freigabe. Jeder Schritt an einem Live-System (Airtable schreiben, Workflow in n8n anlegen oder aktivieren, Deploy, Anrufe, kostenpflichtige Abrufe bei TheirStack) braucht ein eigenes „bestätige“ des Owners.
- Entscheidungen des Owners stehen im Repo unter `docs/adr/`. Einzelne Skills nennen zusätzlich ein Projekt-Dokument „Entscheidungen von Denis“; wer es nicht sieht, nimmt das ADR (für TheirStack: ADR-0030).

## Installieren

- **Claude-App:** die Datei `stepsales.plugin` als Plugin hinzufügen.
- **Claude Code außerhalb des Repos:** die Datei entpacken (sie ist ein ZIP) und Claude Code mit `--plugin-dir <Ordner>` starten.
- **Claude Code im Repo:** nichts zu tun. Die Skills liegen unter `.claude/skills/` und sind in jeder Session dort verfügbar.

## Paket neu bauen

```
python .claude/plugin-src/build_plugin.py
```

Schreibt `dist-plugin/stepsales.plugin`. Bei einer Änderung an einem Skill die Version in `.claude/plugin-src/plugin.json` erhöhen.

## Was fehlt und was nicht geprüft ist

- Skills für „neues Projekt aufbauen“, „Leitfaden schreiben“, „Prüfungen vor dem Start“ und „Betrieb“ gibt es nicht; laut Entscheidung von Denis vom 2026-12-14 vorerst nicht vorgesehen (Plan in `docs/kampagnen/PAKETE-PLAN.md`).
- Probelauf vom 2026-12-14 (#240): Paket gebaut, `claude plugin validate` bestanden; mit dem Skill `stepsales-neue-kampagne` aus dem Paket, ohne Repo, eine Test-Kampagne (nur Testdaten) als Aufnahme-Datei erzeugt und gegen `kampagne.schema.json` geprüft: 0 Fehler, nachdem der Skill die Pflichtformate nennt (vorher fiel die Kampagnen-ID durch). Nicht geprüft: das Hinzufügen der Datei in der Claude-App selbst; das macht Denis auf seinem Rechner.
- Umfang laut Entscheidung von Denis vom 2026-12-14 (#239): vorerst nur dieses Claude-Plugin; ChatGPT (#241) und Hermes (#242) sind zurückgestellt.
- Für die drei TheirStack-Skills gab es keine Testläufe.
