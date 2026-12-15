# Plugin „stepsales“

Version 0.2.0, Stand 2026-12-14. Bündelt die Arbeitsanleitungen (Skills) des Projekts StepSales, damit ein Kollege sie in Claude installieren kann. Quelle ist das Repo `dsactivi-2/StepSales_v2`, Ordner `.claude/skills/`; das Paket wird daraus gebaut und enthält die Skills unverändert.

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

Empfohlen ist der Marketplace im Repo (#413, ADR-0034). Dann kommt jede neue Version von selbst, ohne neuen Upload.

- **Claude-App (claude.ai, Desktop, Cowork):** Customize → Plugins → Add → Add marketplace, `dsactivi-2/StepSales_v2` eingeben. Das Repo ist privat: GitHub verbinden und der Claude-GitHub-App Zugriff auf das Repo geben, wenn der Dialog danach fragt. Dann das Plugin `stepsales` hinzufügen und beim Marketplace „Sync automatically“ einschalten.
- **Claude Code außerhalb des Repos:**

```
/plugin install stepsales --marketplace dsactivi-2/stepsales_v2
```

  Für das private Repo braucht der Rechner Git-Zugang zu GitHub (z. B. `gh auth login`, dann `gh auth setup-git`). Automatische Updates unter `/plugin` → Marketplaces → `stepsales-v2` einschalten.
- **Claude Code im Repo:** nichts zu tun. Die Skills liegen unter `.claude/skills/` und sind in jeder Session dort verfügbar.
- **Ohne Marketplace:** `python .claude/plugin-src/build_plugin.py` baut `dist-plugin/stepsales.plugin` zum Hochladen. Ein neuer Upload ersetzt die alte Version nicht verlässlich; deshalb nur als Notweg.

Wer vorher die Datei hochgeladen oder einzelne StepSales-Skills von Hand angelegt hat, entfernt diese, damit die Skills nicht doppelt da sind.

## Nach einer Änderung an einem Skill

1. Version in `.claude/plugin-src/plugin.json` erhöhen. Ohne neue Version holt die App die Änderung nicht.
2. `python .claude/plugin-src/build_plugin.py --repo` ausführen. Das schreibt `plugins/stepsales/` neu und den Fingerabdruck in `.claude/plugin-src/stand.json`.
3. Beides im selben PR mitgeben. Die Tests in `agent/tests/test_plugin_paket.py` schlagen fehl, wenn der Ordner nicht zu `.claude/skills` passt oder der Inhalt sich ohne neue Version geändert hat.

## Was fehlt und was nicht geprüft ist

- Skills für „neues Projekt aufbauen“, „Leitfaden schreiben“, „Prüfungen vor dem Start“ und „Betrieb“ gibt es nicht; laut Entscheidung von Denis vom 2026-12-14 vorerst nicht vorgesehen (Plan in `docs/kampagnen/PAKETE-PLAN.md`).
- Probelauf vom 2026-12-14 (#240): Paket gebaut, `claude plugin validate` bestanden; mit dem Skill `stepsales-neue-kampagne` aus dem Paket, ohne Repo, eine Test-Kampagne (nur Testdaten) als Aufnahme-Datei erzeugt und gegen `kampagne.schema.json` geprüft: 0 Fehler, nachdem der Skill die Pflichtformate nennt (vorher fiel die Kampagnen-ID durch). Nicht geprüft: das Hinzufügen in der Claude-App selbst; das macht Denis auf seinem Rechner.
- Umfang laut Entscheidung von Denis vom 2026-12-14 (#239): vorerst nur dieses Claude-Plugin; ChatGPT (#241) und Hermes (#242) sind zurückgestellt.
- Für die drei TheirStack-Skills gab es keine Testläufe.
- Marketplace (#413): `claude plugin validate` für Marketplace und Plugin bestanden; mit Claude Code aus dem Marketplace installiert (Version 0.2.0, fünf Skills). Nicht geprüft: Hinzufügen des Marketplace in der Claude-App und ob ein Update dort ohne Upload ankommt.
