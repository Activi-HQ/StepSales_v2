# AGENTS.md – StepSales v2

Verbindlicher Vertrag für alle Coding-Agents (Claude Code, Codex, Cursor …) und Menschen, die in diesem Repo arbeiten. Tiefere Ordner können eigene `AGENTS.md` haben; die nächstgelegene gilt zusätzlich.

## 1. Projekt in einem Satz

Zwei deutschsprachige Outbound-Telesales-Voice-Agents für **StepSales** verkaufen Multiposting-Pakete an Firmen mit frischen Stellenanzeigen. Laufzeit: LiveKit Cloud; Steuerung: n8n (`n8n.activi.io`); Datenspeicher: Airtable.

| Agent | Modell | LiveKit-Agent-Name |
| --- | --- | --- |
| A | OpenAI `gpt-live-1` | `stepsales-gptlive` |
| B | Google `gemini-3.8-live` | `stepsales-gemini` |

Gleiche Aufgabe, gleiche Tools, gleicher Prompt, gleicher Lead-Pool. Unterschied nur im Modell (A/B-Vergleich, [ADR-0003](docs/adr/0003-zwei-agents-eine-codebasis.md)).

Seit [ADR-0021](docs/adr/0021-inbound-rolle-und-deployments.md): produktiv sind `stepsales-gptlive` (Outbound) und `stepsales-inbound` (eingehende Anrufe, Rolle `STEPSALES_ROLE=inbound`, Modell GPT-Live, [Runbook](docs/runbooks/inbound.md)). Gemini läuft nur noch als Non-Production-Deployment `gemini` von `stepsales-gptlive`; der A/B-Vergleich ist pausiert.

## 2. Wahrheitsquellen (in dieser Reihenfolge)

1. Entscheidungen des Owners (Denis) in Issues/PRs und `docs/adr/`
2. `docs/PLAN.md` – Bauplan, Stufen, offene Punkte
3. `docs/agent-pack/00–07` – fachliche Aufgabe (Verkaufsprozess, Regeln, Tools, CRM-Status, Persona)
4. Offizielle Doku (LiveKit, OpenAI, Google, n8n, Stripe, Airtable) – **immer live nachschlagen**, nie aus dem Gedächtnis

`docs/agent-pack/08–11` beschreiben das alte Dograh-Ziel und sind nur Hintergrund.

## 3. Struktur

```
AGENTS.md            dieser Vertrag (CLAUDE.md verweist hierher)
README.md            Kurzüberblick
docs/PLAN.md         Bauplan + Stufen + offene Punkte
docs/analysis.md     Verifizierung, Lücken, Risiken
docs/adr/            Architecture Decision Records (NNNN-titel.md)
docs/agent-pack/     Fachliche Aufgabe
docs/runbooks/       Betrieb: Kill-Switch, Deploy, Rollback, Incidents
docs/testing/        Tester und Coach: Szenarien, Coach-Runbook, Änderungsregeln, Testläufe (ADR-0022)
.github/             Issue-/PR-Templates, CODEOWNERS
agent/               Python-Code LiveKit Agents (beide Varianten, Tests)
docs/contracts/      Schnittstellen n8n ↔ Agent (Dispatch-Metadaten, Tools-Webhook)
n8n/workflows/       n8n-Workflows als SDK-Quelltext (src/), ohne Credentials; README mit IDs + Aktivierung
airtable/            Schema der Base „StepSales“ (schema.md + schema.json mit Feld-IDs)
dashboard/           Dashboard „Kommandozentrale“ als Cloudflare Worker, liest nur Airtable (ADR-0019)
```

Neue Top-Level-Ordner nur mit ADR oder Freigabe im Issue.

## 4. Arbeitsweise (Pflicht)

### Phasen und Freigaben

- Gearbeitet wird in den Stufen aus `docs/PLAN.md`. Eine Stufe beginnt erst nach explizitem **„bestätige“** des Owners.
- **Ohne Freigabe nie:** Deploy auf LiveKit Cloud, Deploy des Dashboards auf Cloudflare, Aktivieren eines n8n-Workflows, echte Anrufe an externe Nummern, Stripe-Live-Modus, Schreiben in Produktions-Airtable, Löschen von Daten, Force-Push.
- Technisch durchgesetzt für Claude Code über [`.claude/settings.json`](.claude/settings.json): `deny` sperrt `.env`-Lesen, Force-Push und `lk agent delete`; `ask` erzwingt eine Rückfrage vor `git push`, `lk agent create/deploy/update-secrets/rollback/simulate`, `lk dispatch` und schreibenden n8n-/Airtable-MCP-Tools. Gilt nicht in Cloud-Threads innerhalb eines claude.ai-Projekts – dort gilt nur dieser Text.
- Unklare Anforderung, Ownership oder Erfolgskriterien → **fragen und warten**. Keine Geschäftsregeln, Preise, Paketinhalte, Rufnummern, Rechtsgrundlagen oder Umgebungswerte erfinden.

### Verifikation vor Aktion

- Modell-IDs, SDK-APIs, Plugin-Parameter, n8n-Nodes und Preise aus der aktuellen offiziellen Quelle bestätigen (LiveKit: Docs-MCP `https://docs.livekit.io/mcp`, projektweit in [`.mcp.json`](.mcp.json) eingetragen – in einer neuen lokalen Session einmal freigeben –, oder `lk docs`; n8n: MCP `get_workflow_sdk_reference`/`search_nodes`).
- Nie aus Metadaten, Dateinamen oder Erinnerung schließen. Was nicht verifiziert ist, im PR als Annahme markieren.
- **Graphify (Code-Graph, nur wenn in der Session verbunden):** brauchbar für Python unter `agent/` (Definitionen, Aufrufer, direkt verknüpfte Tests). Für `n8n/workflows/src/*.ts`, Airtable-Tabellen und den Tools-Webhook liefert es keine Abhängigkeiten. Verbindungen über Workflow-IDs, Feldnamen und Webhook-Pfade von Hand prüfen: Quelltext, `agent/tests/test_n8n_*.py`, Live-Stand in n8n und Airtable. Ein leeres Graphify-Ergebnis belegt nicht, dass nichts abhängt.
- **GitHub-Zugriff:** Gearbeitet wird über den direkten Repo-Zugang (`gh api`, Klon). Meldet ein anderes GitHub-Werkzeug „404“ für dieses Repo, ist das kein Beleg, dass etwas fehlt: über den direkten Zugang gegenprüfen.

### Issues, Branches, Commits, PRs

- Jede Arbeit hat ein GitHub-Issue (Templates unter `.github/ISSUE_TEMPLATE/`). Labels: `stage:*`, `area:*`, `type:*`, `prio:*` und genau ein `owner:*` (`owner:claude`, `owner:adel`, `owner:denis`): wer das Ticket umsetzt, liefert oder entscheidet. Die Issues sind der Aufgabentracker; Zuordnung der Tickets in `docs/PLAN.md`.
- Branch: `<type>/<issue-nr>-<kurz>` (z. B. `feat/12-airtable-schema`).
- Commits: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- `main` nur per PR. Seit 2026-12-02 setzt GitHub das durch, ohne Ausnahme: gemergt wird erst, wenn die vier Pflichtprüfungen grün sind ([`SECURITY.md`](SECURITY.md), Abschnitt „Schutz von `main`“). PR-Template ausfüllen: Was, Warum, Wie getestet, Risiken, Rollback, Doku aktualisiert.
- Läuft für das Repo eine automatische Graphify-Prüfung, bleibt der PR offen, bis sie abgeschlossen ist; das Ergebnis steht im PR. Eine abgebrochene Prüfung zählt als nicht geprüft.

### Tester, Coach und Änderungen am Prompt

Entscheidungen des Owners vom 2026-12-02 ([ADR-0022](docs/adr/0022-tester-coach-und-aenderungsregeln.md)), Einzelheiten in [`docs/testing/`](docs/testing/README.md):

- **Tester** ist ein Projekt in Codex bzw. ChatGPT. Es spielt im Sprachmodus den Angerufenen und bewertet nicht.
- **Coach** ist Claude. Bewertet wird nur anhand des Transkripts aus LiveKit, nie aus Notizen oder Erinnerung.
- **Prompting** liegt beim Owner (Denis). Technische Aufgaben (Agent-Code, Einstellungen, Workflows, Deploy) können an Adel gehen.
- **Zwei Phasen:** zuerst Basis, dann Verkauf. Die Basis-Szenarien laufen nach jeder Änderung erneut.
- Jede Änderung an Prompt oder Agent-Einstellungen folgt [`docs/testing/CHANGE-RULES.md`](docs/testing/CHANGE-RULES.md).
- `docs/testing/TESTER-AGENTS.md` ist die Rollenspiel-Anweisung für das Tester-Projekt und **keine** Arbeitsregel für dieses Repo.

### Definition of Done

- [ ] Akzeptanzkriterien des Issues erfüllt und geprüft (Befehl/Ergebnis im PR)
- [ ] Tests grün (sobald Code existiert)
- [ ] Doku im selben PR aktualisiert (siehe §6)
- [ ] Keine Secrets, keine echten Personendaten im Diff
- [ ] Offene Risiken und nächster Schritt im PR benannt

## 5. Fachliche Leitplanken (nicht verhandelbar)

- **Sprache:** Agents sprechen Deutsch (Sie-Form, B2B). Repo-Doku Deutsch; Code, Bezeichner und Commit-Typen Englisch.
- **KI-Offenlegung:** Eröffnung nennt „StepSales, eine Marke der Step2Job GmbH“ ([ADR-0017](docs/adr/0017-marke-stepsales-vertragspartner-step2job.md)), Anrufgrund und dass ein KI-Assistent spricht (EU AI Act Art. 50).
- **Portal im Einstieg:** nur ein bekanntes Portal aus `Quelle Portal` (Liste `PORTAL_NAMES` in `agent/src/stepsales_agent/prompts.py`); unbekannt oder leer → neutraler Einstieg ohne Portalnamen.
- **Gesprächsstil:** eine Frage pro Turn, kurze Sätze, nie Rabatt als Einstieg, immer genau ein nächster Schritt (`agent-pack/01`, `02`, `07`).
- **Keine erfundenen Fakten:** Pakete, Portale, Preise, Laufzeiten nur aus dem Tool `get_packages` (Airtable `Pakete`, [ADR-0009](docs/adr/0009-pakete-in-airtable.md)).
- **Preis und Rabatt** berechnet ausschließlich n8n; Rabatt ≤ `max_rabatt_prozent` des Pakets (Default 10 %), Begründung Pflicht.
- **„Bezahlt“** setzt nur der Stripe-Webhook; `mark_payment_received` ist **kein** Agent-Tool ([ADR-0006](docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).
- **E-Mail** vor jedem Versand im Gespräch bestätigen lassen.
- **Rechnungsanschrift** (Firmenname, Straße mit Hausnummer, PLZ, Ort) vor der Rechnung im Gespräch zurücklesen und bestätigen lassen ([ADR-0025](docs/adr/0025-rechnungsanschrift-im-gespraech.md)).
- **„Kein Interesse“ / „nicht mehr anrufen“** → höflich beenden, Lead auf `dnc`, nie erneut wählen.
- **Wählen** nur über den Dispatcher mit Kill-Switch `Config.dial_enabled`, Anrufzeiten Mo–Fr (Europe/Berlin), Max-Versuche, fail-closed bei Fehlern.

## 6. Dokumentation mitliefern

| Geändert | Auch aktualisieren |
| --- | --- |
| Architektur, Stack, Datenfluss, Anbieter | neues ADR in `docs/adr/` (+ `docs/PLAN.md` falls Plan betroffen) |
| Agent-Prompt, Persona, Gesprächsregeln | `agent/` Prompt-Datei + §5 falls Regel neu + Eintrag in `docs/testing/CHANGELOG.md` (Regeln: `docs/testing/CHANGE-RULES.md`) |
| Stimme, Modell, Unterbrechungs- und Pauseneinstellungen | Eintrag in `docs/testing/CHANGELOG.md` (Regeln: `docs/testing/CHANGE-RULES.md`) |
| Agent-Tool (Name, Ein-/Ausgabe) | Tool-Tabelle in `docs/PLAN.md` + n8n-Webhook + Tests |
| Airtable-Schema | `airtable/schema.md` |
| n8n-Workflow | Quelltext in `n8n/workflows/src/` + `n8n/workflows/README.md` + Beschreibung im Workflow |
| Betrieb (Deploy, Kill-Switch, Rollback) | `docs/runbooks/` |
| Wählregeln im Dispatcher (wählbar, Anrufzeit, Testbetrieb) | `dashboard/src/summary.ts` + Tests |
| Airtable-Feld, das das Dashboard liest | `dashboard/src/airtable.ts` + `airtable/schema.md` (Regel 18) |
| Release | `CHANGELOG.md` |

Code ohne Doku ist nicht fertig.

## 7. Secrets und Daten

- Secrets nur in `.env` (git-ignoriert), LiveKit-Cloud-Secrets, n8n-Credentials. `.env.example` enthält nur Namen.
- n8n-Exporte ohne Credential-Daten committen; Webhook-Secrets nie im Klartext.
- Keine echten Leads, Telefonnummern, E-Mails oder Transkripte im Repo; Testdaten klar als fiktiv kennzeichnen.
- Geleakte Secrets sofort rotieren und im Issue vermerken (siehe `SECURITY.md`).

## 8. Befehle

Alle Befehle im Ordner `agent/` (Python 3.12/3.13, [uv](https://docs.astral.sh/uv/)):

| Zweck | Befehl |
| --- | --- |
| Setup | `uv sync` |
| Unit-Tests (ohne Netz, jeder Commit; in CI per [`ci.yml`](.github/workflows/ci.yml) bei jedem PR und Push auf `main`, zusammen mit `ruff check` und `ruff format --check`) | `uv run pytest` |
| Einmalig für n8n-Code-Node-Tests (sonst übersprungen) | `cd ../n8n/workflows && npm ci --ignore-scripts` |
| Verhaltenstests mit echtem Modell (kostet Inference) | `uv run --env-file ../.env pytest -m live` (Secrets nur für diesen Prozess, nicht in der Shell) |
| Lint / Format | `uv run ruff check src tests` · `uv run ruff format src tests` |
| Agent-Worker lokal (registriert sich bei LiveKit Cloud) | `STEPSALES_VARIANT=gemini uv run python -m stepsales_agent.main dev` |
| Deploy / Sprach-Simulation (LiveKit Cloud) | siehe [`docs/runbooks/deploy.md`](docs/runbooks/deploy.md) |

- `console`-Modus geht nicht: der Agent braucht einen SIP-Teilnehmer (AMD). Ohne Telefon testen: `STEPSALES_WEB_TEST=true` (simulierte Tools, kein SIP) und Agent Console bzw. `lk agent simulate` ([Runbook](docs/runbooks/deploy.md)). Telefontests: Stufe 4, nur interne Nummern.
- Live-Tests: Gemini läuft als echtes Modell im Textmodus; GPT-Live ist audio-only, getestet wird dort sein Backend-Modell (siehe `agent/tests/test_behavior_live.py`).
- Deploy auf LiveKit Cloud: Stufe 4, erst nach „bestätige“.
- Dashboard (`dashboard/`, Node ≥ 22.18): `npm ci --ignore-scripts`, dann `npm run check` (Typen und Tests, ohne Netz). Lokal ansehen und Deploy: [`dashboard/README.md`](dashboard/README.md), [`docs/runbooks/dashboard.md`](docs/runbooks/dashboard.md). Deploy auf Cloudflare erst nach „bestätige“. Wer die Wählregeln im Dispatcher ändert, zieht `dashboard/src/summary.ts` im selben PR nach.

## 9. Übergabe am Ende jeder Session

Im PR oder Issue: Was gebaut · Doku aktualisiert · wie verifiziert · Restrisiken · nächster Schritt für den Owner.
