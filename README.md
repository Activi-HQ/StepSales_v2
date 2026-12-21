# StepSales v2

Deutschsprachige KI-Telesales-Agents für **StepSales** (eine Marke der Step2Job GmbH) auf **LiveKit Cloud**, gesteuert über **n8n** mit **Airtable** als Datenspeicher. Was die Agents verkaufen, steht als Kampagne in Airtable: eigene Lead-Regeln, eigener Leitfaden, eigene Aktionen. Im Code steht nur der Basis-Prompt ([ADR-0028](docs/adr/0028-kampagnen-modell.md)).

- Outbound: Agent `stepsales-gptlive`, Modell OpenAI `gpt-live-1.2` (seit #580, direkt über OpenAI über den globalen Endpunkt; Backend-Modell `gpt-6-luna`, #578; [ADR-0039](docs/adr/0039-gpt-live-1-2-und-gpt-6-luna.md))
- Inbound: Agent `stepsales-inbound`, Modell GPT-Live ([ADR-0021](docs/adr/0021-inbound-rolle-und-deployments.md))
- Google `gemini-3.8-live` ist nur noch als Test-Deployment vorgesehen; der A/B-Vergleich ist pausiert (ADR-0021)

## Inhalt

| Pfad | Inhalt |
| --- | --- |
| `AGENTS.md` | Regeln für Coding-Agents und Mitarbeit |
| `docs/PLAN.md` | Bauplan, Entscheidungen, Stufen, Tickets, offene Punkte |
| `docs/technik/` | Technische Dokumentation für Neue ([Einstieg](docs/technik/README.md)) |
| `docs/adr/` | Architekturentscheidungen |
| `docs/kampagnen/` | Aufnahme einer neuen Kampagne: Checkliste, Vorlage, Schema ([Überblick](docs/kampagnen/README.md)) |
| `docs/runbooks/` | Betrieb: Kill-Switch, Deploy, Kampagnen, Backup, Dashboard ([Liste](docs/runbooks/README.md)) |
| `docs/contracts/` | Schnittstellen zwischen n8n, Agent und Stripe |
| `docs/testing/` | Tester und Coach: Szenarien, Coach-Runbook, Regeln für Änderungen am Prompt ([Überblick](docs/testing/README.md)) |
| `docs/lead-intelligence/` | Lead-Beschaffung: Entwurf und Datenvertrag |
| `docs/agent-pack/` | Fachliche Aufgabe (Stepsales Agent Pack 00–11) |
| `docs/analysis.md` | Modell-Verifizierung, Lücken, Risiken |
| `agent/` | LiveKit-Agent-Code (Outbound und Inbound), Tests |
| `n8n/workflows/` | n8n-Workflows als Quelltext; [README](n8n/workflows/README.md) mit IDs und Stand in n8n |
| `airtable/` | Schema der Airtable-Base „StepSales“ |
| `dashboard/` | Dashboard „Kommandozentrale“ (Voice Control), Cloudflare Worker auf `vc.activi.io` |
| `SECURITY.md` | Secrets, Schutz von `main`, Sicherheitsprüfung |
| `CHANGELOG.md` | Änderungen je Ticket |
| `.env.example` | Benötigte Umgebungsvariablen (ohne Werte) |

## Status (Stand 2026-12-14)

Die Spalte „Quelle“ sagt, woher die Zeile stammt. „Gelesen“ heißt: am 2026-12-14 zwischen 14:40 und 14:50 Uhr (Europe/Sarajevo) im System selbst nachgesehen, nur lesend. Alles andere gibt wieder, was die genannte Datei sagt.

| Teil | Stand | Quelle |
| --- | --- | --- |
| Quelltext | Der Kampagnen-Aufbau liegt auf `main`: Agent, Dispatcher, Zuordnung der Leads, Aktionen, Inbound, Lead-Regeln. Dazu das Hormon-Modul (#360), standardmäßig aus | [`docs/PLAN.md`](docs/PLAN.md) |
| LiveKit Cloud | Zwei Agents im Web-Test-Modus, ohne Telefonie. Zuletzt eingetragener Deploy: 2026-12-07, ohne den Kampagnen-Teil. In LiveKit nicht gelesen | [`docs/runbooks/deploy.md`](docs/runbooks/deploy.md) |
| n8n | 17 Workflows „StepSales – …“, davon aktiv: „Alert“, „Tagesbericht“, „Inbound“ und „Fehler-Stopp“; alle anderen inaktiv, auch der Dispatcher (gelesen: Liste der Workflows). Vom Kampagnen-Aufbau übernommen: „Leads aus Firmen“ und der Dispatcher (#212, beide inaktiv) und der „Tagesbericht“ je Kampagne (veröffentlicht am 2026-12-14). Nicht übernommen: Aktionen in „Agent-Tools“ (#213), Kampagne im „Inbound“ (#214), Vorlagen und Follow-ups je Kampagne (#231). Das Veröffentlichen des Dispatchers gehört zu #281 | [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Airtable | Tabellen für Kampagnen angelegt. Zwei Kampagnen, beide im Status „Entwurf“; `Leitfäden` und `Aktionen` sind leer (gelesen). Grundbestand über TheirStack am 2026-12-10 geladen (260 Anzeigen, 117 neue Leads, keiner wählbar) | [`airtable/schema.md`](airtable/schema.md), [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Dashboard | Läuft seit 2026-12-01 auf `vc.activi.io`. Zuletzt deployt am 2026-12-16, 14:10 Uhr, von `main` `40d0dea` (Version `32bc8980`, in Cloudflare gelesen am 2026-12-17): Übersicht, die Seiten je Bereich (#222, #284), die Seite „Gespräche“ (#483) und fünf Schalter (#360), mit #401 (Rückmeldung der Schalter, #221) und #402 (Link zum Airtable-Interface, #288). `AIRTABLE_WRITE_TOKEN` ist seit dem 2026-12-14, 21:05 Uhr gesetzt; ob ein Schalten klappt, ist laut Runbook nicht geprüft | [`docs/runbooks/dashboard.md`](docs/runbooks/dashboard.md) |
| Telefonie | Kein echter Anruf möglich: Der SIP-Trunk fehlt (#18) | [`docs/PLAN.md`](docs/PLAN.md) |

Secrets gehören nie ins Repo. Wo sie liegen, steht in [`SECURITY.md`](SECURITY.md).
