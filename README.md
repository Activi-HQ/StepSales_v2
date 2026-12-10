# StepSales v2

Deutschsprachige KI-Telesales-Agents für **StepSales** (eine Marke der Step2Job GmbH) auf **LiveKit Cloud**, gesteuert über **n8n** mit **Airtable** als Datenspeicher. Was die Agents verkaufen, steht als Kampagne in Airtable: eigene Lead-Regeln, eigener Leitfaden, eigene Aktionen. Im Code steht nur der Basis-Prompt ([ADR-0028](docs/adr/0028-kampagnen-modell.md)).

- Outbound: Agent `stepsales-gptlive`, Modell OpenAI `gpt-live-1`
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

## Status (Stand 2026-12-10)

Die Tabelle gibt wieder, was die genannten Dateien sagen. In den Systemen selbst wurde dafür nicht nachgesehen.

| Teil | Stand | Quelle |
| --- | --- | --- |
| Quelltext | Der Kampagnen-Aufbau liegt auf `main`: Agent, Dispatcher, Zuordnung der Leads, Aktionen, Inbound, Lead-Regeln | [`docs/PLAN.md`](docs/PLAN.md) |
| LiveKit Cloud | Zwei Agents im Web-Test-Modus, ohne Telefonie. Zuletzt eingetragener Deploy: 2026-12-07, ohne den Kampagnen-Teil | [`docs/runbooks/deploy.md`](docs/runbooks/deploy.md) |
| n8n | Aktiv sind „Alert“, „Tagesbericht“ und „Inbound“; „Fehler-Stopp“ ist veröffentlicht. Der Dispatcher ist nicht veröffentlicht. Vom Kampagnen-Aufbau ist nur „Leads aus Firmen“ übernommen (inaktiv); Dispatcher, Agent-Tools, Inbound und die Mail-Workflows stehen aus (#281) | [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Airtable | Tabellen für Kampagnen angelegt; zwei Kampagnen im Status „Entwurf“. Grundbestand über TheirStack geladen (260 Anzeigen, 117 neue Leads, keiner wählbar) | [`airtable/schema.md`](airtable/schema.md), [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Dashboard | Läuft seit 2026-12-01 auf `vc.activi.io`. Die Seiten Kampagnen, Leads, Scraping, Fehler und Alerts (#222) liegen im Quelltext und sind nicht deployt | [`docs/runbooks/dashboard.md`](docs/runbooks/dashboard.md) |
| Telefonie | Kein echter Anruf möglich: Der SIP-Trunk fehlt (#18) | [`docs/PLAN.md`](docs/PLAN.md) |

Secrets gehören nie ins Repo. Wo sie liegen, steht in [`SECURITY.md`](SECURITY.md).
