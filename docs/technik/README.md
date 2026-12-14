# Technische Dokumentation StepSales v2

- **Stand:** 2026-12-10
- **Quelle:** Quelltext und Doku dieses Repos auf `main`, Commit `cb51c8f`. Jede Seite nennt oben ihre Dateien.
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

Der Quelltext ist an mehreren Stellen weiter als n8n und LiveKit. Das gilt besonders für den Kampagnen-Teil ([06 Kampagnen](06-kampagnen.md)). Die Reihenfolge der Übernahme steht in [`docs/runbooks/deploy.md`](../runbooks/deploy.md), Abschnitt „Deploy mit Kampagnen“, und im Ticket #281.

## Ältere Dateien

[`README.md`](../../README.md) im Wurzelordner und [`docs/PLAN.md`](../PLAN.md) sind mit Ticket #228 auf den Stand vom 2026-12-10 gebracht. In `docs/PLAN.md` stehen ältere Abschnitte weiter im Wortlaut ihres Datums, mit einem Hinweis auf den heutigen Stand. Bei Widerspruch gilt der Quelltext und die Reihenfolge der Wahrheitsquellen aus [`AGENTS.md`](../../AGENTS.md) §2.

## Nach Commit `cb51c8f` auf `main` dazugekommen

Diese Seiten wurden auf dem Stand `cb51c8f` geschrieben. Am 2026-12-10 um 15:16 Uhr (Europe/Sarajevo) war `main` laut GitHub zehn Commits weiter (`04634f0`). Gelesen über die GitHub-API, nicht ausgecheckt:

| Änderung | PR | Wo in dieser Doku berücksichtigt |
| --- | --- | --- |
| Workflow „Lead-Quellen (TheirStack)“ als Quelltext (`n8n/workflows/src/lead-quellen-theirstack.ts`) | #287 | [03 Workflows](03-workflows.md), eigener Abschnitt mit Hinweis auf den Stand |
| Runbook „Kampagnen-Verwaltung“ (`docs/runbooks/kampagnen-verwaltung.md`) | #291 | [07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md), als Hinweis |
| Zwei Tabellen in Airtable angelegt: `Suchbegriff-Vorschläge`, `Berufsgruppen-Berichte` (23 Tabellen) | #292 | [02 Datenmodell](02-datenmodell.md), als Hinweis |
| Voice Control: vier Schalter im Dashboard (`dashboard/src/control.ts`) | #294 | [06 Kampagnen](06-kampagnen.md), Abschnitt „Verwaltung“ |
| Runbooks „n8n gegen Quelltext abgleichen“ und „Airtable-API-Verbrauch“ | #301, #303 | [07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md), „Welches Runbook wann“ |
| Runbooks „Kampagnen-Betrieb“ und „Backup und Wiederherstellung“ | #308 | [07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md), als Hinweis |
| „Löschfrist Leads“ leert auch die TheirStack-Felder der verknüpften Anzeige, ohne ihren Inhalt zu lesen | #297, #305 | seit dem 2026-12-14 (#257): [03 Workflows](03-workflows.md), „Löschfrist Leads“, und [02 Datenmodell](02-datenmodell.md), „Personendaten aus dem TheirStack-Import“ |
| Sicherheits- und Zugriffsprüfung, Tests für jeden Eingang von außen | #295 | noch nicht; steht in [`SECURITY.md`](../../SECURITY.md) |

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
