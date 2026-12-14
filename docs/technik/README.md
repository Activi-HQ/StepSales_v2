# Technische Dokumentation StepSales v2

- **Stand:** 2026-12-10, Nachzug am 2026-12-14
- **Quelle:** Quelltext und Doku dieses Repos auf `main`. Geschrieben auf dem Commit `cb51c8f`; die Stellen, die sich seitdem geändert haben, sind am 2026-12-14 gegen `450a081` nachgezogen (Liste unten, „Seit Commit `cb51c8f` auf `main` dazugekommen“). Jede Seite nennt oben ihre Dateien.
- **Nicht geprüft:** Was in n8n, Airtable und LiveKit tatsächlich läuft. Diese Doku beschreibt den Quelltext. Den Stand der Übernahme führen [`n8n/workflows/README.md`](../../n8n/workflows/README.md) (Abschnitte „Stand in n8n“ und „Quelltext weiter als n8n“) und die Tickets #281 (Kampagnen-Stand live nehmen) und #283 (n8n gegen Quelltext abgleichen).

Für wen: Entwicklerinnen und Entwickler, die neu dazukommen. Nach diesen Seiten soll klar sein, welche Teile es gibt, wer wen aufruft, wo die Daten liegen und wo die verbindlichen Regeln stehen.

## Inhalt

| Seite | Antwortet auf |
| --- | --- |
| [01 Überblick](01-ueberblick.md) | Welche Systeme gibt es? Wer ruft wen auf? Wie läuft ein Anruf, eine Zahlung, die Lead-Beschaffung? |
| [02 Datenmodell](02-datenmodell.md) | Welche Tabellen gibt es in Airtable? Wie hängen sie zusammen? Wer schreibt, wer liest? |
| [03 Workflows](03-workflows.md) | Was tut jeder n8n-Workflow? Auslöser, Eingaben, Ausgaben, Fehlerfall, Einstellungen in `Config` |
| [04 Verträge](04-vertraege.md) | Welche Schnittstellen gibt es zwischen n8n, Agent und Stripe? Was ist Pflicht, was passiert bei Fehlern? |
| [05 Agent](05-agent.md) | Wie ist der Agent-Code aufgebaut? Welche Tools hat die Agentin? Welche Umgebungsvariablen gibt es? |
| [06 Kampagnen](06-kampagnen.md) | Wie kommt ein Lead in eine Kampagne? Wie kommt der Leitfaden zur Agentin? Wie wirken Aktionen? |
| [07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md) | Welches Runbook gilt wann? Wie richtet man alles von Grund auf ein? Welche Tests gibt es? |
| [08 Hormon-Modul](08-hormone.md) | Was steuert das optionale Hormon-Modul wann und wie? Welche Lage ergibt welche Werte und welches Verhalten? (#360) |

## So liest man diese Doku

1. Zuerst [`AGENTS.md`](../../AGENTS.md): der verbindliche Vertrag für die Arbeit im Repo (Freigaben, fachliche Leitplanken, Befehle).
2. Dann [01 Überblick](01-ueberblick.md) für das Bild im Kopf.
3. Danach die Seite zum eigenen Thema.

Diese Seiten geben den Überblick und verweisen auf die Stelle, an der etwas verbindlich steht. Sie führen keine zweite Liste von Feldern, Fehlercodes oder Workflow-IDs. Die verbindlichen Stellen sind:

| Thema | Verbindliche Stelle |
| --- | --- |
| Arbeitsregeln, Freigaben, fachliche Leitplanken | [`AGENTS.md`](../../AGENTS.md) |
| Entscheidungen mit Begründung | [`docs/adr/`](../adr/README.md) |
| Tabellen, Felder, Statuswerte, Regeln, Config-Schlüssel | [`airtable/schema.md`](../../airtable/schema.md), Feld-IDs in [`airtable/schema.json`](../../airtable/schema.json) |
| Workflows: IDs, Stand in n8n, Aktivierung | [`n8n/workflows/README.md`](../../n8n/workflows/README.md) |
| Workflows: Ablauf | Quelltext in [`n8n/workflows/src/`](../../n8n/workflows/src/) |
| Schnittstellen | [`docs/contracts/`](../contracts/) |
| Betrieb | [`docs/runbooks/`](../runbooks/README.md) |
| Agent | [`agent/src/stepsales_agent/`](../../agent/src/stepsales_agent/) |
| Dashboard | [`dashboard/README.md`](../../dashboard/README.md) |
| Tester, Coach, Änderungen am Prompt | [`docs/testing/`](../testing/README.md) |
| Neue Kampagne aufnehmen | [`docs/kampagnen/`](../kampagnen/README.md) |
| Lead-Beschaffung: Entwurf und Datenvertrag | [`docs/lead-intelligence/`](../lead-intelligence/ARCHITECTURE.md) |

## Drei Zustände, die man trennen muss

Dieselbe Sache kann in drei Zuständen vorliegen. Wer das verwechselt, zieht falsche Schlüsse.

| Zustand | Wo man ihn findet |
| --- | --- |
| **Quelltext auf `main`** | dieses Repo; das beschreiben diese Seiten |
| **In n8n übernommen** (Workflow gespeichert, aktiv oder inaktiv) | n8n selbst; Protokoll in [`n8n/workflows/README.md`](../../n8n/workflows/README.md) |
| **Deployt auf LiveKit Cloud** | LiveKit selbst; Protokoll in [`docs/runbooks/deploy.md`](../runbooks/deploy.md) |

Der Quelltext ist an mehreren Stellen weiter als n8n und LiveKit. Das gilt besonders für den Kampagnen-Teil ([06 Kampagnen](06-kampagnen.md)): Am 2026-12-14 sind davon in n8n der Dispatcher und „Leads aus Firmen“ gespeichert (beide inaktiv) und der „Tagesbericht“ je Kampagne veröffentlicht; Aktionen in „Agent-Tools“, Kampagne im „Inbound“ und die Mail-Workflows stehen aus, und auf LiveKit ist kein Deploy mit dem Kampagnen-Teil eingetragen (README der Workflows und `deploy.md`). Die Reihenfolge der Übernahme steht in [`docs/runbooks/deploy.md`](../runbooks/deploy.md), Abschnitt „Deploy mit Kampagnen“, und im Ticket #281.

## Ältere Dateien

[`README.md`](../../README.md) im Wurzelordner und [`docs/PLAN.md`](../PLAN.md) werden mit Ticket #228 nachgezogen (zuerst am 2026-12-10, danach am 2026-12-14). In `docs/PLAN.md` stehen ältere Abschnitte weiter im Wortlaut ihres Datums, mit einem Hinweis auf den heutigen Stand. Bei Widerspruch gilt der Quelltext und die Reihenfolge der Wahrheitsquellen aus [`AGENTS.md`](../../AGENTS.md) §2.

## Seit Commit `cb51c8f` auf `main` dazugekommen

Diese Seiten wurden am 2026-12-10 auf dem Stand `cb51c8f` geschrieben. Die Tabelle nennt, was seitdem auf `main` kam (Stand `450a081`, 2026-12-14, im Repo gelesen) und wo es hier steht. „Nur verlinkt“ heißt: Die Einzelheiten stehen in der genannten Datei, nicht auf diesen Seiten.

| Änderung | Ticket, PR | Wo in dieser Doku |
| --- | --- | --- |
| Workflow „Lead-Quellen (TheirStack)“; Start per Webhook und Zeitplan, Kostendeckel; Filter schon in der Suche | #254 (PR #287), #217 (PR #350), #325 (PR #380) | [03 Workflows](03-workflows.md), „Lead-Quellen (TheirStack)“ |
| Workflows „TheirStack-Eingang“ und „TheirStack-Import“ (Webhook, nur Quelltext) | #258 (PR #349) | [03 Workflows](03-workflows.md), eigene Abschnitte; [02 Datenmodell](02-datenmodell.md), „Personendaten aus dem TheirStack-Import“ |
| Workflow „Vorschlag umsetzen“; Tabellen `Suchbegriff-Vorschläge`, `Berufsgruppen-Berichte` | #205 (PR #292, #309, #326) | [03 Workflows](03-workflows.md), eigener Abschnitt; [02 Datenmodell](02-datenmodell.md), als Hinweis |
| Workflow „Kampagnen-Import“ (nur Quelltext) | #245 (PR #322) | [03 Workflows](03-workflows.md), [04 Verträge](04-vertraege.md) |
| „Tagesbericht“ mit Kennzahlen und Hinweisen je Kampagne, Hinweis „Aktiv ohne Testlauf“, Kosten und Budget | #223, #224, #233 (PR #319, #340, #382) | [03 Workflows](03-workflows.md), Tabelle der `Config`-Schlüssel; Einzelheiten nur verlinkt: README der Workflows, [`kosten-und-budget.md`](../runbooks/kosten-und-budget.md) |
| „Löschfrist Leads“ leert auch die TheirStack-Felder der verknüpften Anzeige, ohne ihren Inhalt zu lesen | #257 (PR #297, #305, #379) | [03 Workflows](03-workflows.md), „Löschfrist Leads“; [02 Datenmodell](02-datenmodell.md), „Personendaten aus dem TheirStack-Import“ |
| Mail-Vorlage und Follow-up-Abstände je Kampagne | #231 (PR #296) | [03 Workflows](03-workflows.md), Tabelle der `Config`-Schlüssel; sonst nur verlinkt: README der Workflows |
| Leads in Prüfung: Entscheidung in `lead-core`, fünf Felder am Lead | #288 (PR #293) | nur verlinkt: [`airtable/schema.md`](../../airtable/schema.md), README der Workflows |
| `lead-core`: E-Mail aus dem Anzeigentext, Sammelportale, Ausbildung und Praktikum, Frist nach dem Abruf, Sperre bei mehreren Leads, öffentliche Arbeitgeber | #306, #320, #215, #357, #387 | nur verlinkt: README der Workflows, Abschnitte „Quelltext weiter als n8n“ |
| Voice Control: Schalter (erst vier, seit #360 fünf), Seiten je Bereich, Seite „Berufsgruppen“ | #221 (PR #294), #222 (PR #300), #284 (PR #346), #360 (PR #363) | [06 Kampagnen](06-kampagnen.md), Abschnitt „Verwaltung“; sonst [`dashboard/README.md`](../../dashboard/README.md) |
| Session Tags im Agent | #327 (PR #330) | [05 Agent](05-agent.md), „Session Tags“ |
| Optionales Hormon-Modul (Agent, Dispatcher, Inbound, Schalter) | #360 (PR #361, #362, #363), [ADR-0033](../adr/0033-hormon-modul.md) | [08 Hormon-Modul](08-hormone.md), [05 Agent](05-agent.md) |
| Runbooks: Kampagnen-Verwaltung, n8n-Abgleich, Airtable-API-Verbrauch, Kampagnen-Betrieb, Backup, Suchbegriffe, Kosten und Budget, Rotation, Hormon-Modul lokal testen | PR #291, #301, #303, #308, #309, #340, #383, #365 | [07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md), „Welches Runbook wann“ |
| Sicherheits- und Zugriffsprüfung, Tests für jeden Eingang von außen | #232 (PR #295, #381) | nur verlinkt: [`SECURITY.md`](../../SECURITY.md) |
| Regeln je Status einer Kampagne, Szenarien KA01 bis KA08 | #224 (PR #382) | nur verlinkt: [`docs/kampagnen/STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md), [`docs/testing/SCENARIOS.md`](../testing/SCENARIOS.md) |

Nicht nachgezogen sind die Bilder in [01 Überblick](01-ueberblick.md) (der TheirStack-Webhook fehlt dort) und die Zeilennummern in älteren Verweisen.

## Begriffe

| Begriff | Bedeutung |
| --- | --- |
| Agentin | Der Sprach-Agent auf LiveKit, Persona laut `Config.agent_persona` |
| Outbound, Inbound | ausgehender Anruf (Agent `stepsales-gptlive`), eingehender Anruf (Agent `stepsales-inbound`) |
| Dispatch | n8n beauftragt LiveKit, einen Agent in einen Raum zu schicken. Der Auftrag trägt die Metadaten des Anrufs |
| Lead | Eine Firma mit Telefonnummer, die angerufen werden darf oder soll (Tabelle `Leads`) |
| Kampagne | Ein Verkaufsprojekt mit eigenen Lead-Regeln, eigenem Leitfaden und eigenen Aktionen ([ADR-0028](../adr/0028-kampagnen-modell.md)) |
| Leitfaden | Wie die Agentin in einer Kampagne vorgeht: Ziel, Einstieg, Fragen, Einwände, Verbote |
| Aktion | Ein benannter Rabatt mit Zeitraum |
| Lieferant, Quelle | Lieferant ist, wer die Anzeige liefert (TheirStack, Apify). Quelle ist das Portal, auf dem die Anzeige steht ([ADR-0030](../adr/0030-theirstack-als-lieferant.md)) |
| Kill-Switch | `Config.dial_enabled`. Nur bei genau `true` wählt der Dispatcher |
| fail-closed | Im Zweifel oder bei Fehler passiert nichts: kein Anruf, keine Mail, keine Rechnung |
| Testdaten | Kontrollfeld in fast allen Tabellen. Im Testbetrieb werden nur solche Datensätze verwendet |
| „bestätige“ | Das Freigabewort des Owners für jeden Live-Schritt; das von Adel gilt gleich ([`AGENTS.md`](../../AGENTS.md) §4) |
| Voice Control | Name für das Dashboard `vc.activi.io`, keine Sprachsteuerung ([ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md)) |
