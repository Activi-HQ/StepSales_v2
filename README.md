# StepSales v2

Deutschsprachige KI-Telesales-Agents für **StepSales** (eine Marke der Step2Job GmbH) auf **LiveKit Cloud**, gesteuert über **n8n** mit **Airtable** als Datenspeicher. Was die Agents verkaufen, steht als Kampagne in Airtable: eigene Lead-Regeln, eigener Leitfaden, eigene Aktionen. Im Code steht nur der Basis-Prompt ([ADR-0028](docs/adr/0028-kampagnen-modell.md)).

- Outbound: Agent `stepsales-gptlive`, Modell OpenAI `gpt-live-1.2` (seit #580, direkt über OpenAI über den globalen Endpunkt; Backend-Modell `gpt-6-luna`, #578; [ADR-0039](docs/adr/0039-gpt-live-1-2-und-gpt-6-luna.md))
- Inbound: Agent `stepsales-inbound`, Modell GPT-Live ([ADR-0021](docs/adr/0021-inbound-rolle-und-deployments.md))
- Google `gemini-3.8-live` ist nur noch als Test-Deployment vorgesehen; der A/B-Vergleich ist pausiert (ADR-0021)

## Inhalt

| Pfad | Inhalt |
| --- | --- |
| `AGENTS.md` | Regeln für Coding-Agents und Mitarbeit |
| `docs/PLAN.md` | Bauplan, Entscheidungen, Stufen; ältere Stände und Tickettabellen in [`docs/PLAN-ARCHIV.md`](docs/PLAN-ARCHIV.md) |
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
| `n8n/workflows/` | n8n-Workflows als Quelltext; [README](n8n/workflows/README.md) mit IDs und Stand in n8n, [Chronik](n8n/workflows/CHRONIK.md) mit älteren Ständen, Regeln einzelner Workflows und Protokollen |
| `airtable/` | Schema der Airtable-Base „StepSales“ |
| `dashboard/` | Dashboard „Kommandozentrale“ (Voice Control), Cloudflare Worker auf `vc.activi.io` |
| `SECURITY.md` | Secrets, Schutz von `main`, Sicherheitsprüfung |
| `CHANGELOG.md` | Änderungen je Ticket |
| `.env.example` | Benötigte Umgebungsvariablen (ohne Werte) |

## Status (Stand 2026-12-24)

Die Spalte „Quelle“ sagt, woher die Zeile stammt. „Gelesen“ heißt: an dem genannten Tag im System selbst nachgesehen, nur lesend. Alles andere gibt wieder, was die genannte Datei sagt.

| Teil | Stand | Quelle |
| --- | --- | --- |
| Quelltext | Der Kampagnen-Aufbau liegt auf `main`: Agent, Dispatcher, Zuordnung der Leads, Aktionen, Inbound, Lead-Regeln. Dazu das Hormon-Modul (#360), standardmäßig aus | [`docs/PLAN.md`](docs/PLAN.md) |
| LiveKit Cloud | Zwei Agents im Web-Test-Modus, die Tools sind dort simuliert. Zuletzt deployt am 2026-12-24 von `main` `5287389`, mit dem Kampagnen-Teil | [`docs/runbooks/deploy.md`](docs/runbooks/deploy.md) |
| n8n | 21 Workflows „StepSales – …“, elf davon aktiv: „Agent-Tools“, „Alert“, „Dispatcher“, „Fehler-Stopp“, „Inbound“, „Kampagnen-Import“, „Löschfrist Leads“, „Mail senden“, „Tagesbericht“, „TheirStack-Eingang“ und „Zahlung“ (gelesen am 2026-12-24, „Kampagnen-Import“ am 2026-12-25). Gewählt und abgerechnet wird nicht: `Config.dial_enabled` und `payment_enabled` sind `false`, `test_mode` ist `true` (gelesen am 2026-12-24). Der Kampagnen-Aufbau ist übernommen; der Kampagnen-Import (#245) ist aktiv seit 2026-12-25, bisher nur mit Testdaten gelaufen | [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Airtable | Tabellen für Kampagnen angelegt. Kampagne 1 im Status „Test“ mit drei Leitfäden, Kampagne 2 „Entwurf“; `Aktionen` ist leer (gelesen am 2026-12-24). Grundbestand über TheirStack am 2026-12-10 geladen (260 Anzeigen, 117 neue Leads, keiner wählbar) | [`airtable/schema.md`](airtable/schema.md), [`n8n/workflows/README.md`](n8n/workflows/README.md) |
| Dashboard | Läuft seit 2026-12-01 auf `vc.activi.io`. Zuletzt deployt am 2026-12-25, 13:14 Uhr, von `main` `140282b` (Version `b6733d6d`), mit Live-Status im Issue [#806](https://github.com/dsactivi-2/StepSales_v2/issues/806) (#794) und Karte „Kampagne aus Datei anlegen“ (#245; eingerichtet und mit Testdaten geprüft): Übersicht, die Seiten je Bereich (#222, #284), die Seite „Gespräche“ (#483) und fünf Schalter (#360), mit #401 (Rückmeldung der Schalter, #221) und #402 (Link zum Airtable-Interface, #288). `AIRTABLE_WRITE_TOKEN` ist seit dem 2026-12-14, 21:05 Uhr gesetzt; ob ein Schalten klappt, ist laut Runbook nicht geprüft | [`docs/runbooks/dashboard.md`](docs/runbooks/dashboard.md) |
| Telefonie | Es wird nicht gewählt: `Config.dial_enabled` ist `false`, und die Agents laufen im Web-Test. Das Ticket zum SIP-Trunk (#18) ist geschlossen; was vor dem Pilot fehlt, steht in #180 | [`docs/PLAN.md`](docs/PLAN.md) |

Secrets gehören nie ins Repo. Wo sie liegen, steht in [`SECURITY.md`](SECURITY.md).
