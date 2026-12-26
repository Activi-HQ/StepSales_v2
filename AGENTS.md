# AGENTS.md – StepSales v2

Verbindlicher Vertrag für alle Coding-Agents (Claude Code, Codex, Cursor …) und Menschen, die in diesem Repo arbeiten. Tiefere Ordner können eigene `AGENTS.md` haben; die nächstgelegene gilt zusätzlich.

## 1. Projekt in einem Satz

Deutschsprachige Telesales-Voice-Agents für **StepSales** rufen Firmen wegen ihrer Stellenanzeigen an und nehmen deren Rückrufe an. Was sie verkaufen, steht als **Kampagne** in Airtable, nicht im Code. Laufzeit: LiveKit Cloud; Steuerung: n8n (`n8n.activi.io`); Datenspeicher: Airtable.

Kampagnen (Entscheidungen von Denis vom 2026-12-09, Epic #207, [ADR-0028](docs/adr/0028-kampagnen-modell.md)):

- Im Code steht nur der Basis-Prompt: wer die Agentin ist und wie sie verkauft (Telesales für StepSales, eine Marke der Step2Job GmbH). Keine Pakete, Preise oder Aktionen.
- Eine Kampagne ist eine komplette Arbeitsweise: eigene Lead-Regeln, eigener Leitfaden, eigene Angebote, eigene Workflows. Rabatte sind benannte Aktionen mit Name, Info, Prozent und Zeitraum. Die Daten liegen in den Airtable-Tabellen `Kampagnen`, `Leitfäden`, `Lead-Regeln` und `Aktionen` ([`airtable/schema.md`](airtable/schema.md)).
- Es bleiben dieselben Agents; kein neuer Agent je Kampagne. Ein Lead gehört zu genau einer Kampagne; die von Denis gesetzte Priorität entscheidet, in welche.
- Den Leitfaden bekommt die Agentin vor dem Anruf ([Dispatch-Vertrag](docs/contracts/dispatch-metadata.md)). Bei einem eingehenden Anruf lädt sie den Fall, nachdem sie den Anrufer erkannt hat.
- Verwaltung ([ADR-0029](docs/adr/0029-verwaltung-airtable-interface-und-voice-control.md)): Inhalte im Airtable-Interface, Steuerung der Systeme in „Voice Control“. Das ist das Dashboard `vc.activi.io`, keine Sprachsteuerung.
- Stellenanzeigen ([ADR-0030](docs/adr/0030-theirstack-als-lieferant.md)): TheirStack ist Lieferant neben Apify. Die Quelle einer Anzeige bleibt das Portal, auf dem sie steht.

Der Kampagnen-Aufbau liegt als Quelltext auf `main`. Den kurzen Stand der Systeme mit Datum führt [`README.md`](README.md), Abschnitt „Status“; Einzelheiten stehen in den dort genannten Quellen. Vor einer Aussage zum Live-Stand im System selbst nachsehen.

| Agent | Rolle | Modell | LiveKit-Agent-Name |
| --- | --- | --- | --- |
| Outbound | ruft Firmen an | OpenAI `gpt-live-1.2`, direkt über OpenAI über den **globalen Endpunkt**; Backend-Modell `gpt-6-luna` (#578, #580, [ADR-0039](docs/adr/0039-gpt-live-1-2-und-gpt-6-luna.md)) | `stepsales-gptlive` |
| Inbound | nimmt Rückrufe an (`STEPSALES_ROLE=inbound`) | GPT-Live 1.2 wie Outbound ([ADR-0039](docs/adr/0039-gpt-live-1-2-und-gpt-6-luna.md)) | `stepsales-inbound` |
| Gemini | nur Tests und Vergleiche | Google `gemini-3.8-live` | Non-Production-Deployment `gemini` von `stepsales-gptlive` |

Eine Codebasis für alle Rollen und Modelle: Verkaufsgespräch, Tools, Regeln und Tests sind gemeinsam; Inbound hat zusätzlich den eigenen Gesprächsbeginn und die Zuordnung des Anrufers ([ADR-0003](docs/adr/0003-zwei-agents-eine-codebasis.md), geändert durch [ADR-0021](docs/adr/0021-inbound-rolle-und-deployments.md)). Der ursprüngliche A/B-Vergleich zweier Outbound-Agents (`stepsales-gptlive` und `stepsales-gemini`, gleicher Lead-Pool) ist seit ADR-0021 pausiert; echte Anrufe gehen nur an GPT-Live.

Seit [ADR-0021](docs/adr/0021-inbound-rolle-und-deployments.md): produktiv sind `stepsales-gptlive` (Outbound) und `stepsales-inbound` (eingehende Anrufe, Rolle `STEPSALES_ROLE=inbound`, Modell GPT-Live, [Runbook](docs/runbooks/inbound.md)). Gemini ist nur noch als Non-Production-Deployment `gemini` von `stepsales-gptlive` vorgesehen; der A/B-Vergleich ist pausiert. Stand laut [`docs/runbooks/deploy.md`](docs/runbooks/deploy.md): Beide Agents laufen im Web-Test-Modus, der frühere Agent `stepsales-gemini` im Projekt `stepsalesv2` ist gelöscht, und das Gemini-Deployment dort ist nicht angelegt. Für Gemini-Tests gibt es seit dem 2026-12-11 ein eigenes LiveKit-Projekt `stepsales-gemini-test` mit dem Agent `stepsales-gemini` (in LiveKit gelesen am 2026-12-17). Gemini ist ein Feature für später ([Discussion #459](https://github.com/dsactivi-2/StepSales_v2/discussions/459), Entscheidung Denis 2026-12-15); das Projekt bleibt bestehen.

## 2. Wahrheitsquellen (in dieser Reihenfolge)

1. Entscheidungen des Owners (Denis) in Issues/PRs und `docs/adr/`
2. `docs/PLAN.md` – Bauplan, Entscheidungen, Stufen
3. `docs/agent-pack/00–07` – fachliche Aufgabe (Verkaufsprozess, Regeln, Tools, CRM-Status, Persona)
4. Offizielle Doku (LiveKit, OpenAI, Google, n8n, Stripe, Airtable) – **immer live nachschlagen**, nie aus dem Gedächtnis

`docs/agent-pack/08–11` beschreiben das alte Dograh-Ziel und sind nur Hintergrund.

## 3. Struktur

```
AGENTS.md            dieser Vertrag (CLAUDE.md verweist hierher)
README.md            Kurzüberblick
SECURITY.md          Secrets, Schutz von main, Sicherheits- und Zugriffsprüfung (#232)
CHANGELOG.md         Änderungen je Ticket
docs/PLAN.md         Bauplan + Entscheidungen + Stufen
docs/PLAN-ARCHIV.md  ältere Stände und Tickettabellen des Bauplans
docs/analysis.md     Verifizierung, Lücken, Risiken
docs/adr/            Architecture Decision Records (NNNN-titel.md)
docs/agent-pack/     Fachliche Aufgabe
docs/technik/        Technische Doku für Neue: Überblick, Datenmodell, Workflows, Verträge, Agent, Kampagnen, Betrieb; beschreibt den Quelltext (#236)
docs/handbuch/       Handbuch für Nutzer: Kampagnen, Voice Control, Alerts und Tagesbericht, Leads und DNC, Fehlerfälle; Bildschirmfotos mit fiktiven Daten (#237)
docs/kampagnen/      Aufnahme einer neuen Kampagne (Checkliste, Vorlage, Schema; #244), Regeln je Status und Weg zu „Aktiv“ (#224) und Plan für die Pakete für AI-Agents (#239)
docs/lead-intelligence/  Lead-Beschaffung: Entwurf, Datenvertrag, Backlog, TheirStack-Skills (ADR-0015, ADR-0030)
docs/wissensdatenbank/  Wissensdatenbank Kanäle: Recherche „welcher Kanal für welchen Kunden“ mit Quellen, Hugging Face (ADR-0038, #435)
docs/runbooks/       Betrieb: Kill-Switch, Deploy, Rollback, Incidents, Inbound, Dashboard, Stripe-Test, Kampagnen-Verwaltung, Kampagnen-Betrieb, Backup und Wiederherstellung, n8n-Abgleich, Airtable-API-Verbrauch, Kosten und Budget (Liste: docs/runbooks/README.md)
docs/abnahme/        Abnahmeliste vor dem Live-Gang, Abzeichnung durch Denis im Issue (#238)
docs/testing/        Tester und Coach: Szenarien, Coach-Runbook, Änderungsregeln, Testläufe (ADR-0022)
.github/             Issue-/PR-Templates, CODEOWNERS, CI-Workflows
.claude/             settings.json (Freigaben, §4), skills/ (fünf Skills), plugin-src/ (Bauskript für das Claude-Plugin, #240)
.claude-plugin/      marketplace.json: dieses Repo als Plugin-Marketplace (ADR-0034, #413)
plugins/stepsales/   Plugin-Ordner für den Marketplace, erzeugt aus .claude/skills mit build_plugin.py --repo; nicht von Hand ändern
agent/               Python-Code LiveKit Agents (Outbound und Inbound, beide Modell-Varianten); Tests, auch für n8n-Quelltext, Schema und Doku
docs/contracts/      Schnittstellen: Dispatch-Metadaten, Tools-Webhook, Inbound-Webhook, Zahlung
n8n/workflows/       n8n-Workflows als SDK-Quelltext (src/, Bibliotheken in src/lib/), ohne Credentials; templates/ und scripts/ (Generator, Vergleich mit n8n), config/; README mit IDs, Stand in n8n und Aktivierung, CHRONIK mit Regeln einzelner Workflows und Protokollen der Übernahmen
airtable/            Schema der Base „StepSales“ (schema.md + schema.json mit Feld-IDs), Mail-Vorlagen (mail-vorlagen.md)
dashboard/           Dashboard „Kommandozentrale“ (Voice Control, vc.activi.io) als Cloudflare Worker: liest Airtable und den Live-Zustand der Systeme; fünf Schalter und die Freigabe von Leads in Prüfung mit eigenem Schreib-Token (ADR-0019, ADR-0029, #221, #288, #360)
website/             Website stepsales.net als statische Seite auf Cloudflare: Startseite, Impressum, Datenschutz, Information nach Art. 14; Test mit `node --test website/test/site.test.mjs`; Deploy nur nach Freigabe (#761, website/README.md)
```

Neue Top-Level-Ordner nur mit ADR oder Freigabe im Issue.

## 4. Arbeitsweise (Pflicht)

### Einstieg in eine Session

1. `git fetch origin` und `git status`. Neue Arbeit von `origin/main` abzweigen; einen fremden oder belegten Branch nicht wechseln.
2. Lesen: diese Datei und [`README.md`](README.md), Abschnitt „Status“. Bei Go-Live-Aufgaben zusätzlich [`docs/abnahme/go-live.md`](docs/abnahme/go-live.md).
3. Das Issue der Aufgabe mit allen Kommentaren lesen: Offene Punkte stehen heute teils nur dort. Neue offene Punkte gehören in den Issue-Text, nicht nur in einen Kommentar.
4. Live nur prüfen, was die Aufgabe braucht.
5. Große Dateien (`n8n/workflows/CHRONIK.md`, `CHANGELOG.md`, `airtable/schema.md`, `docs/PLAN-ARCHIV.md`) nicht ganz lesen: zuerst die Überschriften (`grep -n '^#'`), dann den passenden Abschnitt.

### Phasen und Freigaben

- Gearbeitet wird in den Stufen aus `docs/PLAN.md`. Eine Stufe beginnt erst nach explizitem **„bestätige“** des Owners.
- **Ohne Freigabe nie:** Deploy auf LiveKit Cloud, Deploy des Dashboards auf Cloudflare, Aktivieren eines n8n-Workflows, echte Anrufe an externe Nummern, Stripe-Live-Modus, Schreiben in Produktions-Airtable, Löschen von Daten, Force-Push.
- **Freigaben von Adel:** Ein „bestätige“ von Adel gilt wie das des Owners, für Stufen und für alle Schritte der Liste „Ohne Freigabe nie“ (Entscheidung Denis, Chat, 2026-12-10, 21:29 Uhr). Das betrifft Freigaben; Entscheidungen über Geschäftsregeln, Preise, Rechtsgrundlagen und Prompting bleiben beim Owner.
- Technisch durchgesetzt für Claude Code über [`.claude/settings.json`](.claude/settings.json) (#525): `deny` sperrt `.env`-Lesen, Force-Push in allen gängigen Schreibweisen, dazu `git push --mirror` und das Löschen von `main` auf dem Server, und `lk agent delete`. `ask` erzwingt eine Rückfrage vor `git push`, `gh pr merge` und schreibendem `gh api`, vor `lk agent create/deploy/update/update-secrets/rollback/restart/promote/simulate`, allem unter `lk sip`, `lk dispatch`, `lk number` und `lk room`, vor `wrangler deploy/versions/rollback/secret/delete`, der Stripe-CLI, vor `curl`, `wget`, `Invoke-WebRequest` und `Invoke-RestMethod` mit schreibender Methode oder an n8n, Airtable, Stripe, LiveKit, TheirStack und Cloudflare, vor den schreibenden MCP-Werkzeugen von n8n und Airtable (unter jedem Servernamen) und vor jedem Werkzeug der MCP-Server von Stripe, TheirStack und LiveKit Cloud. `allow` gibt nur Lesebefehle frei (`git status`, `gh pr view`, `lk agent status`, Doku- und Schema-Werkzeuge; keine Datensätze). Jede Bash-Regel steht auch für das PowerShell-Werkzeug. Eine Rückfrage lässt sich nicht durch eine engere Freigabe aufheben; Lesebefehle in einer gesperrten Familie (`lk sip inbound list`, `wrangler secret list`) fragen deshalb auch nach. Test: `agent/tests/test_claude_settings.py` prüft jede Familie der Liste „Ohne Freigabe nie“; wer die Liste ändert, ergänzt Test und Regeln im selben PR. Die Regeln greifen nur bei den üblichen Schreibweisen: ein Skript, `bash -c "…"` oder ein Aufruf aus Python heraus umgeht sie, dort gilt dieser Text. Gilt nicht in Cloud-Threads innerhalb eines claude.ai-Projekts – dort gilt nur dieser Text.
- **Offene Fragen zuerst klären:** Sind Anforderung, Umfang, Ownership, Erfolgskriterien, Zuständigkeit oder der nächste Schritt offen oder unklar, diese Fragen ausdrücklich im Issue/PR stellen und die Antwort abwarten. Solange eine Frage offen oder ungeklärt ist: nichts umsetzen, nichts committen, nichts pushen, nichts mergen und keine Annahme als geklärt darstellen. Erst nach der Klärung den vereinbarten Stand festhalten und weiterarbeiten.
- Unklare Anforderung, Ownership oder Erfolgskriterien → **fragen und warten**. Keine Geschäftsregeln, Preise, Paketinhalte, Rufnummern, Rechtsgrundlagen oder Umgebungswerte erfinden.
- **Owner-Entscheidung nötig** (z. B. Prompt-Wortlaut, Preise, Geschäftsregeln, Rechtliches): Nicht nur beschreiben, was geändert würde, sondern im Issue oder PR sofort den konkreten empfohlenen Wortlaut als kompletten Text zum Kopieren mitschreiben und kurz begründen, warum genau dieser Wortlaut empfohlen wird. Ohne ausdrückliche Freigabe keine Änderung an der betroffenen Stelle.

### Verifikation vor Aktion

- Modell-IDs, SDK-APIs, Plugin-Parameter, n8n-Nodes und Preise aus der aktuellen offiziellen Quelle bestätigen (LiveKit: Docs-MCP `https://docs.livekit.io/mcp`, projektweit in [`.mcp.json`](.mcp.json) eingetragen – in einer neuen lokalen Session einmal freigeben –, oder `lk docs`; n8n: MCP `get_workflow_sdk_reference`/`search_nodes`).
- Nie aus Metadaten, Dateinamen oder Erinnerung schließen. Was nicht verifiziert ist, im PR als Annahme markieren.
- **Graphify (Code-Graph, nur wenn in der Session verbunden):** brauchbar für Python unter `agent/` (Definitionen, Aufrufer, direkt verknüpfte Tests). Für `n8n/workflows/src/*.ts`, Airtable-Tabellen und den Tools-Webhook liefert es keine Abhängigkeiten. Verbindungen über Workflow-IDs, Feldnamen und Webhook-Pfade von Hand prüfen: Quelltext, `agent/tests/test_n8n_*.py`, Live-Stand in n8n und Airtable. Tests, die ein Skript über `importlib` laden, verknüpft Graphify nicht mit dem Skript (z. B. `agent/tests/test_plugin_paket.py` für `.claude/plugin-src/build_plugin.py`, #463); solche Tests mit `grep` suchen. Ein leeres Graphify-Ergebnis belegt nicht, dass nichts abhängt.
- **GitHub-Zugriff:** Gearbeitet wird über den direkten Repo-Zugang (`gh api`, Klon). Meldet ein anderes GitHub-Werkzeug „404“ für dieses Repo, ist das kein Beleg, dass etwas fehlt: über den direkten Zugang gegenprüfen.

### Issues, Branches, Commits, PRs

- Jede Arbeit hat ein GitHub-Issue (Templates unter `.github/ISSUE_TEMPLATE/`). Labels: `stage:*`, `area:*`, `type:*`, `prio:*` und genau ein `owner:*` (`owner:claude`, `owner:adel`, `owner:denis`): wer das Ticket umsetzt, liefert oder entscheidet. Die Issues sind der Aufgabentracker; offene Arbeit steht nur dort, nicht in `docs/PLAN.md`.
- **Backlog-Stufen** (Auftrag Denis, Chat, 2026-12-22, #711): `Jetzt dran` = kann sofort angegangen werden; `Backlog 1`, `Backlog 2` … kommen danach der Reihe nach. Ist das letzte Issue mit `Jetzt dran` geschlossen (über einen gemergten PR oder von Hand), gibt `backlog-stufen.yml` die nächste Stufe von selbst frei: Das Backlog-Label fällt weg, `Jetzt dran` kommt dazu und OpenCode startet für jedes Issue der Stufe. `@claude` wird nicht mehr benutzt und startet nichts; Issues und PRs setzt `/oc` um (nächster Punkt). `claude-mentions.yml` bleibt abgeschaltet als Reserve im Repo; Wiedereinschalten steht oben in der Datei.
- **OpenCode bei neuen Issues und `/oc`** (Auftrag Denis, Chat, 2026-12-23, #711): Der Workflow `opencode.yml` checkt diese `AGENTS.md` mit aus und weist OpenCode ausdrücklich an, sich daran zu halten. Ein neues Issue von `dsactivi-2` **ohne** Label `Backlog N` ist der Startauftrag und beginnt sofort. **Mit** `Backlog N` wartet es und startet, sobald das Label wegfällt, durch die nächste Stufe oder von Hand durch `dsactivi-2` (Entscheidung Denis, Sprachchat, 2026-12-24, 01:42 Uhr); das Label deshalb schon beim Anlegen setzen. `Jetzt dran` ist nur Anzeige und startet nichts. Ein früherer oder noch laufender Lauf oder PR hindert den Start vorerst nicht (Entscheidung Denis, Sprachchat, 2026-12-24, 02:26 Uhr). Von selbst starten nur Issues, die `dsactivi-2` angelegt hat; bei anderen `/oc` nutzen. OpenCode setzt nur den Umfang des Issues um, darf nur die Test-/Lint-Befehle aus §8 ausführen und öffnet automatisch einen PR mit `Closes #N`. `/oc` (Antwort auf Deutsch), `/ocb` (Antwort auf Bosnisch, latinica) und `/oce` (Antwort auf Englisch) starten unter einem Issue manuell und öffnen automatisch einen PR mit `Closes #N`; `/oc opus`, `/ocb opus` und `/oce opus` wählen Opus 5.6. Dieselben Befehle unter einem **eigenen Pull Request** von `dsactivi-2` aus demselben Repo arbeiten auf dem PR-Branch: Der Workflow führt `main` ohne Commit zusammen, wenn es Konflikte gibt; OpenCode löst die Konfliktmarker auf und setzt den Auftrag um. Der Workflow committet und pusht auf den bestehenden PR-Branch, öffnet keinen neuen PR und schließt kein Issue. Im normalen Modus setzt OpenCode im Repo um, was technisch nötig ist, und listet am Ende unter „Was du noch tun musst“ auf, was der Owner selbst aktivieren, freigeben oder deployen muss; die Antwortsprache richtet sich nach dem Befehl (`/oc` Deutsch, `/ocb` Bosnisch, `/oce` Englisch). `/oc ask` (Deutsch), `/ocb ask` (Bosnisch), `/oce ask` (Englisch) und `/oc pitaj` (Bosnisch) sind reine Frage-Modi unter Issues und eigenen PRs: Der Bot ändert nichts, öffnet keinen PR und pusht nicht; er erklärt das Problem in einfachen Worten, nennt Möglichkeiten, empfiehlt den nächsten Schritt mit Begründung und markiert, was der Owner selbst aktivieren muss. Eine Empfehlung aus `/oc ask` (oder `/ocb ask`, `/oce ask`, `/oc pitaj`) bestätigt der Owner mit `/oc bestätige` (Deutsch), `/ocb potvrdi` (Bosnisch), `/oce confirm` (Englisch) oder dem Kommentar `bestätige Empfehlung`. Der Workflow gibt dann die letzten Bot-Antworten mit; OpenCode setzt die zuletzt empfohlene Lösung im Repo um und listet Owner-Schritte auf; ohne eindeutige Empfehlung ändert er nichts und fragt nach. PRs, die OpenCode selbst geöffnet hat (`github-actions`, Branch `opencode/…`), gelten dabei wie eigene. Fork-PRs und fremde PRs sind ausgeschlossen; die OpenCode-Konfiguration kommt aus `main`. Wird ein PR gemergt, schließt `pr-close-issue.yml` die im PR-Text mit `Closes`, `Fixes` oder `Resolves` verknüpften Issues; nach einem verworfenen PR bleiben sie offen (Entscheidung Denis, Sprachchat, 2026-12-24, 01:43 Uhr). Standard ist DeepSeek V4.1 Flash 1214 mit Reasoning `high`, `/oc opus`, `/ocb opus` und `/oce opus` nehmen Opus 5.6. Kein Auto-Merge eines PR, kein Deploy; Änderungen an `.github/**` und `.claude/**` werden nicht übernommen. Secret: `OPEN_ROUTER_API_KEY` (OpenCode liest `OPENROUTER_API_KEY`), siehe `SECURITY.md`. `opencode-autofix.yml` prüft alle 10 Minuten offene eigene PRs und die von OpenCode geöffneten und startet `opencode.yml` per `workflow_dispatch` bei Merge-Konflikt mit `main` oder fehlgeschlagenem relevantem CI-Check (Tests und ruff, Dashboard, Code-Prüfung); Graphify, Secret-Scan und Abhängigkeits-Audit sind ausgenommen. Der Scanner ruft kein Modell auf und hat `contents/pull-requests/checks: read` sowie `actions: write`. Je PR-Commit höchstens 2 automatische Versuche, insgesamt höchstens 6 je PR, 30 Minuten Cooldown; im Autofix-Modus darf OpenCode ohne `/oc`-Kommentar auf denselben PR-Branch committen und pushen (weiterhin kein Auto-Merge, kein Deploy). Optionales GitHub-Actions-Secret `OPENCODE_PUSH_TOKEN` (fine-grained PAT mit `contents: write`, `pull_requests: write`, `issues: write`): Dann lösen Pushes von OpenCode native `pull_request`-Events und alle Checks starten neu. Ohne diesen Secret nutzt der Veröffentlichungs-Job `GITHUB_TOKEN` und startet `ci.yml`, `security.yml` und `dashboard.yml` nach jedem Push per `workflow_dispatch` neu; Graphify braucht dann ggf. einen erneuten `@graphify review`-Kommentar.
- **Pre-Pilot-Backlog in Ebenen** (Auftrag Denis, Sprachchat, 2026-12-17, 18:09 Uhr): Jedes `pre-pilot`-Issue trägt genau ein Label `ebene:1` bis `ebene:4`. `ebene:1` hat keine offene Abhängigkeit; ein Issue in Ebene N wartet nur auf Issues aus kleineren Ebenen. **Innerhalb einer Ebene sind alle Issues voneinander unabhängig**; hängt eins an einem anderen derselben Ebene, rückt es eine Ebene nach hinten. Die Abhängigkeit steht als Zeile `Wartet auf: #…` im Issue (Text oder Kommentar). Label `bereit`: alle Issues aus `Wartet auf` sind geschlossen, das Issue kann jetzt angegangen werden. Wer ein Issue schließt, prüft die Issues, die darauf warten: Ebene neu setzen und `bereit` vergeben, sobald nichts mehr offen ist. **Was als Nächstes** kommt, sagen seit dem 2026-12-22 die Backlog-Stufen (oben): zuerst `Jetzt dran`, sonst die niedrigste offene Stufe `Backlog N`, darin nach `prio:*` und dem eigenen `owner:*`. Übersicht: Projekt-Dokument „Pre-Pilot-Backlog in Ebenen“.
- Branch: `<type>/<issue-nr>-<kurz>` (z. B. `feat/12-airtable-schema`).
- Commits: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- `main` nur per PR. Seit 2026-12-02 setzt GitHub das durch, ohne Ausnahme: gemergt wird erst, wenn die vier Pflichtprüfungen grün sind ([`SECURITY.md`](SECURITY.md), Abschnitt „Schutz von `main`“). PR-Template ausfüllen: Was, Warum, Wie getestet, Risiken, Rollback, Doku aktualisiert.
- **Graphify muss grün sein:** Ein PR wird nur gemergt, wenn der Check-Run „Graphify“ auf dem **letzten** Commit grün ist (`completed` und `conclusion == success`). `completed` mit `failure`, `cancelled`, `timed_out`, `action_required`, `neutral` oder `skipped` zählt als nicht grün; bei `queued` oder `in_progress` wird gewartet. Der Check-Run „Graphify Formal Verification“ ist eine eigene Prüfung und ersetzt ihn nicht.
- Jeder neue Commit startet eine neue Prüfung, auch ein Fix-Commit für Graphify-Hinweise und ein Merge von `main` in den Branch. Ein Ergebnis auf einem früheren Commit reicht nicht.
- Graphify beginnt erst, wenn 30 Minuten lang kein neuer Commit kam (laut Ausgabe des Check-Runs, Stand 2026-12-15). Der Kommentar `@graphify review` im PR startet die Prüfung sofort.
- Entwurfs-PRs (Draft) prüft Graphify nicht, auch nicht auf `@graphify review` (Antwort von Graphify in PR #471, 2026-12-15). Vor dem Merge den PR auf „Ready for review“ setzen und die Prüfung abwarten.
- **Ausnahme nur durch Owner oder Adel** (Entscheidung Denis, Chat, 2026-12-23; ersetzt die engere Doku-Ausnahme aus #475): Ohne grüne Graphify-Prüfung darf nur gemergt werden, wenn **Denis (`dsactivi-2`) oder Adel (`adelddev`)** im PR ausdrücklich eine Ausnahme freigibt und Datum, Umfang und Begründung dort stehen. Ohne diese Freigabe gibt es keine Ausnahme, auch nicht bei grünem CI, Doku-only oder Eile.
- **GitHub setzt Graphify derzeit nicht technisch durch:** Der Regelsatz „main schutz“ enthält Graphify nicht als Pflicht-Check; die Regel gilt als verbindliche Arbeitsregel für alle, die in diesem Repo arbeiten. Der Owner kann den Regelsatz ändern.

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
- **KI-Offenlegung:** Eröffnung nennt „StepSales“, Anrufgrund und dass ein KI-Assistent spricht (EU AI Act Art. 50). Zu Gesprächsbeginn bietet die Agentin früh an, das Gespräch mit der KI fortzusetzen, einen persönlichen Rückruf durch einen Mitarbeiter zu vereinbaren oder das Gespräch zu beenden (#737, Punkt 5); nimmt die Person einen Rückruf an, gilt die bestehende Regel zu „mit einem Menschen sprechen“ (#637). Die Step2Job GmbH nennt die Agentin erst auf Nachfrage (#695); Mails, Angebot und Rechnung nennen sie weiter ([ADR-0017](docs/adr/0017-marke-stepsales-vertragspartner-step2job.md), Ergänzung).
- **Portal im Einstieg:** nur ein bekanntes Portal aus `Quelle Portal` (Liste `PORTAL_NAMES` in `agent/src/stepsales_agent/prompts.py`); unbekannt oder leer → neutraler Einstieg ohne Portalnamen. Die Quelle einer Anzeige ist das Portal, auf dem sie steht; TheirStack steht nur intern als Lieferant und wird dem Kunden nie genannt ([ADR-0030](docs/adr/0030-theirstack-als-lieferant.md), Entscheidung 2).
- **Gesprächsstil:** eine Frage pro Turn, kurze Sätze, nie Rabatt als Einstieg, immer genau ein nächster Schritt (`agent-pack/01`, `02`, `07`). Fragen nur, wenn sie dem Gespräch dienen, nie mehr als eine pro Antwort. Zuerst die konkrete Frage des Kunden beantworten; das Angebot mit Kanälen, Laufzeit und Preis nur auf Nachfrage oder für eine sinnvolle Zusammenfassung wiederholen (#737, Punkte 1 und 2). Ausnahme je Kampagne (Entscheidung Denis, 2026-12-22, #229): Steht im Leitfaden `Rabatt-Modus` = `aktion_darf_genannt_werden` und gilt gerade eine Aktion, darf die Agentin diese Aktion schon beim Einstieg nennen. Standard bleibt `nie_als_einstieg`; wie viel Rabatt möglich ist, steht unten bei „Kanal-Preis“ (#460).
- **Keine erfundenen Fakten:** Kanäle, Portale, Preise und Laufzeiten nur aus Tool-Ergebnissen: `kanaele_empfehlen` und `kanal_suchen` (Airtable `Kanäle`; Entscheidung vom 2026-12-04, #136: Angebot aus dem Kanal-Katalog statt fester Pakete); Pakete bietet die Agentin nicht mehr an, `get_packages` ist auch aus n8n entfernt (#440, 2026-12-23). Was eine Kampagne anbietet und welcher Leitfaden gilt, kommt aus der Kampagne in Airtable ([ADR-0028](docs/adr/0028-kampagnen-modell.md)). Herstellerangaben und Marketing-Aussagen zu einem Kanal nur, wenn sie in der Airtable-Tabelle `Marketing-Aussagen` stehen, mit Quelle (Entscheidung Denis, 2026-12-15, [ADR-0038](docs/adr/0038-wissensdatenbank-kanaele.md)); `kanaele_empfehlen` liefert sie als `aussagen`, ohne Eintrag gibt es keine (#438).
- **Keine leeren Zusagen (#597, Entscheidung Denis 2026-12-22):** Weiß die Agentin etwas nicht, sagt sie es sofort und ruhig. Sie sagt keine Klärung, Rückmeldung oder Nachlieferung zu, die sie nicht selbst auslösen kann.
- **Datenlücke (#598, Entscheidung Denis 2026-12-22):** Fehlt der Agentin eine Angabe, nennt sie die Lücke und bietet genau einen möglichen nächsten Schritt an, zum Beispiel Unterlagen per Mail oder einen Rückruftermin. Sie bietet nicht von sich aus an, das Gespräch zu beenden.
- **Kampagne statt Produkt im Code:** Im Code steht nur, wer die Agentin ist und wie sie verkauft; keine Pakete, Preise oder Aktionen. Leitfaden und Aktionen liegen in der Kampagne, nicht im Prompt. Kein neuer Agent je Kampagne. Ein Lead gehört zu genau einer Kampagne; die Priorität setzt Denis ([ADR-0028](docs/adr/0028-kampagnen-modell.md), Entscheidungen 1, 2, 3, 6 und 7).
- **Kanal-Preis (#460, Entscheidung Denis 2026-12-16):** Der Preis eines Kanals steht fest in Airtable (`Kanäle.Verkaufspreis netto`), n8n rechnet ihn nicht. Die Agentin verkauft zum Verkaufspreis. **Rabatt je Kanal (Entscheidung Denis, 2026-12-22, ersetzt „nie darunter“):** höchstens `Kanäle.Max Rabatt %`, leer = kein Rabatt, bei mehreren Kanälen der kleinste Wert, **nie unter `Einkauf netto`**; n8n prüft das. Eine feste Obergrenze in Prozent gibt es nicht (Entscheidung Denis, 2026-12-22, 18:58 Uhr). **Rabatt je Kampagne (Entscheidung Denis, 2026-12-24, Variante C):** Es gilt der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`; fehlt einer, gibt es keinen Rabatt. Er kommt im JSON vor dem Anruf mit (`campaign.angebot`), nie im Prompt. Daneben stehen der Marktpreis (`Listenpreis SC`) und, nur zur Anzeige, `Rabatt zum Marktpreis %`. Anbietbar ist ein Kanal nur mit Einkauf > 0, Marktpreis > 0 und Verkaufspreis ≥ Einkauf. Preis ändern = Zahl in Airtable ändern. `Config.aufschlag_prozent` und `Config.kanal_max_rabatt_prozent` liest kein Workflow mehr.
- **Preis und Rabatt bei Kanälen** berechnet ausschließlich n8n. Der Preis eines Kanals steht fest in Airtable (`Kanäle.Verkaufspreis netto`). Rabatt geht höchstens bis zum Wert aus dem JSON: der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`, bei mehreren Kanälen der kleinste, nie unter `Einkauf netto`; fehlt einer, gibt es keinen (#460, Entscheidung Denis 2026-12-24). Der Agent und n8n prüfen beide. Der Paket-Pfad in n8n ist seit #440 entfernt: `create_offer` nimmt nur `kanal_ids`, die Tabelle `Pakete` ist nur noch Altbestand bis zur Löschung nach ausdrücklicher Freigabe. Stand im Quelltext: [`docs/contracts/tools-webhook.md`](docs/contracts/tools-webhook.md).
- **„Bezahlt“** setzt nur der Stripe-Webhook; `mark_payment_received` ist **kein** Agent-Tool ([ADR-0006](docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).
- **E-Mail** vor jedem Versand im Gespräch bestätigen lassen.
- **Rechnungsanschrift** (Firmenname, Straße mit Hausnummer, PLZ, Ort) vor der Rechnung im Gespräch zurücklesen und bestätigen lassen ([ADR-0025](docs/adr/0025-rechnungsanschrift-im-gespraech.md)).
- **„Nicht mehr anrufen“** (ausdrücklicher Sperrwunsch, z. B. „streichen Sie uns“) → höflich beenden, Ergebnis `dnc_requested`, Lead auf `dnc`, nie erneut wählen.
- **„Kein Interesse“** → höflich beenden, Ergebnis `no_interest`, Lead auf `closed_lost` und nicht wählbar, aber **kein** DNC: Bei einer neuen Anzeige darf die Firma wieder angesprochen werden (Wiederansprache #501). Entscheidung Denis, 2026-12-17, E1 (#503).
- **Wählen** nur über den Dispatcher mit Kill-Switch `Config.dial_enabled`, Anrufzeiten Mo–Fr (Europe/Berlin), Max-Versuche, fail-closed bei Fehlern.

## 6. Dokumentation mitliefern

| Geändert | Auch aktualisieren |
| --- | --- |
| Architektur, Stack, Datenfluss, Anbieter | neues ADR in `docs/adr/` (+ `docs/PLAN.md` falls Plan betroffen) |
| Agent-Prompt, Persona, Gesprächsregeln | `agent/` Prompt-Datei + §5 falls Regel neu + Eintrag in `docs/testing/CHANGELOG.md` (Regeln: `docs/testing/CHANGE-RULES.md`) |
| Stimme, Modell, Unterbrechungs- und Pauseneinstellungen | Eintrag in `docs/testing/CHANGELOG.md` (Regeln: `docs/testing/CHANGE-RULES.md`) |
| Leitfaden einer Kampagne (Airtable `Leitfäden`, neu oder geändert) | gilt als Prompt-Änderung: Eintrag in `docs/testing/CHANGELOG.md` (Regeln: `docs/testing/CHANGE-RULES.md`); Ablauf in `docs/runbooks/kampagnen-betrieb.md` |
| Agent-Tool (Name, Ein-/Ausgabe) | Tool-Tabelle in `docs/PLAN.md` + n8n-Webhook + Tests |
| Airtable-Schema | `airtable/schema.md` |
| `Config`-Schlüssel, den ein Workflow liest | `airtable/schema.md`, Abschnitt „Config-Schlüssel“ (Test `agent/tests/test_config_keys.py`) |
| n8n-Workflow: ID, Auslöser, Zeitplan, Credential, Einstellung oder Aufgabe | Quelltext in `n8n/workflows/src/` + `n8n/workflows/README.md` + Beschreibung im Workflow |
| n8n-Workflow: nur Code | Quelltext in `n8n/workflows/src/` + `CHANGELOG.md` + passende Fachdoku (`docs/contracts/`, `docs/technik/`, `docs/runbooks/`); `n8n/workflows/README.md` nur, wenn dort sonst etwas Falsches steht |
| Airtable-Node oder Zeitplan (Cron) in `n8n/workflows/src/` dazu, weg oder geändert | `PATHS` in `agent/tests/airtable_calls.py` und Zeitplan in der Übersicht von `n8n/workflows/README.md`; danach in `agent/` `uv run python tests/airtable_calls.py --write` (erzeugt die Tabellen in `docs/runbooks/airtable-api-verbrauch.md` neu; `test_airtable_calls.py` schlägt sonst fehl) |
| Neuer Eingang von außen in `n8n/workflows/src/` (Webhook, Formular, anderer Trigger mit öffentlicher Adresse) | `PUBLIC_ENTRIES` in `agent/tests/test_n8n_webhook_auth.py` mit einem Test für die Prüfung des Eingangs + `SECURITY.md`, Abschnitt „Webhooks und Formular“ |
| Stand eines Workflows in n8n (Übernahme, Veröffentlichen, Archivieren) | `n8n/workflows/README.md`, Tabelle „Stand in n8n“ (Version in n8n, Commit, Datum) + Protokoll mit Freigabe und Rückweg oben in `n8n/workflows/CHRONIK.md`; Vergleich nur lesend nach `docs/runbooks/n8n-abgleich.md` |
| Skill unter `.claude/skills/` (neu, geändert, gelöscht) | Version in `.claude/plugin-src/plugin.json` erhöhen, dann `python .claude/plugin-src/build_plugin.py --repo` (erzeugt `plugins/stepsales/` und `.claude/plugin-src/stand.json`); Test `agent/tests/test_plugin_paket.py`, ADR-0034 |
| Frage oder Feld der Kampagnen-Aufnahme | `docs/kampagnen/AUFNAHME.md` + Vorlage + Schema + Abschnitt „Aufbau der Datei“ im Skill `stepsales-neue-kampagne` (Test `agent/tests/test_kampagne_vorlage.py`) |
| Betrieb (Deploy, Kill-Switch, Rollback, Kampagnen-Betrieb, Backup) | `docs/runbooks/` (neues Runbook auch in `docs/runbooks/README.md`) |
| Wählregeln im Dispatcher (wählbar, Anrufzeit, Testbetrieb) | `dashboard/src/summary.ts` + Tests |
| Airtable-Feld, das das Dashboard liest | `dashboard/src/airtable.ts` + `airtable/schema.md` (Regel 18) |
| Release | `CHANGELOG.md` |

Die festen Werte prüfen die Tests unter `agent/tests/`; die Regeln mit Dateibezug vergleicht
`agent/tests/doku_regeln.py` im PR-Diff. Regeltabelle, Ausnahme im PR-Text
(`Doku-Ausnahme: <regel-id> – <Begründung>`) und Generatoren: [`docs/runbooks/doku-pruefung.md`](docs/runbooks/doku-pruefung.md).

Code ohne Doku ist nicht fertig.

## 7. Secrets und Daten

- Secrets nur in `.env` (git-ignoriert), GitHub-Actions-Secrets des Repos (Namen und Verwendung in `SECURITY.md`), LiveKit-Cloud-Secrets, n8n-Credentials oder, für das Dashboard, Cloudflare-Worker-Secrets. `.env.example` enthält nur Namen.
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
