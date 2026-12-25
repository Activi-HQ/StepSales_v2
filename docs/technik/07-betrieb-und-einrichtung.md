# 07 Betrieb und Einrichtung

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** [`docs/runbooks/`](../runbooks/README.md), [`n8n/workflows/README.md`](../../n8n/workflows/README.md) (Abschnitte „Credentials“, „Neue Config-Schlüssel“, „Aktivierung“), [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md) („Prüfungen vor der Aktivierung“), [`dashboard/README.md`](../../dashboard/README.md), [`SECURITY.md`](../../SECURITY.md), [`.env.example`](../../.env.example), [`AGENTS.md`](../../AGENTS.md) auf `main`, Commit `cb51c8f`.
- **Nicht geprüft:** Der Zustand der Live-Systeme. Diese Seite sagt, **was** einzurichten ist und in welcher Reihenfolge, nicht, was schon eingerichtet ist. Den Stand führen [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Stand in n8n“), [`docs/runbooks/deploy.md`](../runbooks/deploy.md) und die Tickets #281 und #283. Die Einrichtung von Grund auf wurde nicht als Ganzes ausgeführt; sie ist aus den genannten Dateien zusammengetragen.

[Zurück zum Inhalt](README.md)

## Teil A: Betrieb

### Welches Runbook wann

| Lage | Runbook |
| --- | --- |
| Wählen sofort stoppen oder wieder freigeben; Alarm „Wählen gestoppt“ | [`kill-switch.md`](../runbooks/kill-switch.md) |
| Neue Agent-Version, Secret ändern, Web-Test, Sprach-Simulation | [`deploy.md`](../runbooks/deploy.md) |
| Agent-Version zurücknehmen | [`rollback.md`](../runbooks/rollback.md) |
| Inbound-Agent einrichten, testen, zurückrollen; Gemini-Deployment | [`inbound.md`](../runbooks/inbound.md) |
| Fehlanruf, falsche Zahlung, Datenpanne | [`incident.md`](../runbooks/incident.md), dazu [`SECURITY.md`](../../SECURITY.md) |
| Dashboard deployen, Zugang ändern, Störung, Live-Karten | [`dashboard.md`](../runbooks/dashboard.md) |
| Stripe im Testmodus einrichten und prüfen | [`stripe-test.md`](../runbooks/stripe-test.md) |
| Kampagnen im Airtable-Interface pflegen | [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) (seit PR #291, nach Commit `cb51c8f` auf `main`) |
| Workflow nach n8n übernehmen, aktivieren, zurücknehmen | [`n8n/workflows/README.md`](../../n8n/workflows/README.md); ein eigenes Runbook für die Übernahme gibt es nicht |
| Stand in n8n nur lesend mit dem Quelltext vergleichen (vor und nach einer Übernahme, vor dem Veröffentlichen oder Archivieren) | [`n8n-abgleich.md`](../runbooks/n8n-abgleich.md) (seit PR #301, #283) |
| Airtable-API-Verbrauch je Workflow, Hochrechnung, Monatsstand ablesen | [`airtable-api-verbrauch.md`](../runbooks/airtable-api-verbrauch.md) (seit PR #303, #226) |
| Vorschläge zu Suchbegriffen annehmen, Meldungen von „Vorschlag umsetzen“ lesen, anhalten, zurücknehmen | [`suchbegriffe-vorschlaege.md`](../runbooks/suchbegriffe-vorschlaege.md) (seit #205) |
| Kosten je Anruf und je Lead, Monatsbudget je Anbieter; Quelle jeder Zahl | [`kosten-und-budget.md`](../runbooks/kosten-und-budget.md) (seit #233; Preise und Budgets offen) |
| Zugänge tauschen: Reihenfolge, Stelle zum Eintragen, Kontrolle | [`rotation.md`](../runbooks/rotation.md) (seit #232; laut Liste der Runbooks nicht ausgeführt) |
| Hormon-Modul lokal im Web-Test mit und ohne Modul vergleichen | [`hormon-lokal-testen.md`](../runbooks/hormon-lokal-testen.md) (seit #360) |
| Prompt oder Agent-Einstellungen ändern und testen | [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md), [`docs/testing/COACH.md`](../testing/COACH.md) |

Kampagnen-Betrieb und Notfall: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md). Backup und Wiederherstellung: [`backup-wiederherstellung.md`](../runbooks/backup-wiederherstellung.md). Beide kamen mit #227 nach Commit `cb51c8f` dazu; die Probe der Wiederherstellung ist dort noch offen.

### Die drei Notschalter

| Schalter | Wo | Wirkung |
| --- | --- | --- |
| `Config.dial_enabled` = `false` | Airtable, Tabelle `Config` | Der nächste Dispatcher-Lauf startet keinen Anruf mehr. Laufende Gespräche bleiben |
| `Config.payment_enabled` = `false` | Airtable, Tabelle `Config` | Keine neuen Rechnungen |
| Dispatch-Regel des Inbound-Trunks deaktivieren | LiveKit | Kein eingehender Anruf erreicht den Agent |

Härter, falls Airtable nicht erreichbar ist: den Dispatcher in n8n deaktivieren ([`kill-switch.md`](../runbooks/kill-switch.md)).

### Was von selbst stoppt

- Jeder Fehler in einem Workflow, der den Fehler-Stopp als Error-Workflow hat, setzt `dial_enabled` auf `false` und schickt eine Alarm-Mail.
- Ein fehlgeschlagener Dispatch sperrt den Lead und löst den Fehler-Stopp aus.
- Außerhalb der Anrufzeiten und an Sperrtagen wählt der Dispatcher nicht. Das ist eine Pause, kein Stopp.
- Im Testbetrieb kommen nur Leads mit `Testdaten` in Frage.

Die vollständige Liste: [`kill-switch.md`](../runbooks/kill-switch.md), „Was automatisch stoppt“.

### Überwachung

| Mittel | Was es zeigt | Quelle |
| --- | --- | --- |
| Dashboard `vc.activi.io` | Wählbetrieb laut Config, Leitungen, Anrufe, Warteliste, Prüfliste, Angebote, Zahlungen, Fehler-Log; dazu Live-Karten für LiveKit, n8n, Apify und Stripe | [`dashboard/README.md`](../../dashboard/README.md), [`dashboard.md`](../runbooks/dashboard.md) |
| Workflow „Alert“ | neue Fehler per E-Mail und Telegram | [03 Workflows](03-workflows.md#alert) |
| Workflow „Tagesbericht“ | Kennzahlen des Vortags | [03 Workflows](03-workflows.md#tagesbericht) |
| Tabelle `Fehler-Log` | alle Fehler und Warnungen, nur mit IDs | [02 Datenmodell](02-datenmodell.md) |
| `Leads.Fehlernotiz` | warum ein Lead gesperrt wurde | [`kill-switch.md`](../runbooks/kill-switch.md) |
| Langfuse | Trace und Transkript je Gespräch (falls eingerichtet) | [ADR-0008](../adr/0008-langfuse-tracing-mit-transkripten.md) |
| `lk agent status`, `lk agent logs` | Zustand und Logs der Agents | [`deploy.md`](../runbooks/deploy.md) |

### Freigaben

Ohne „bestätige“ des Owners oder von Adel nie: Deploy auf LiveKit Cloud, Deploy des Dashboards, Aktivieren eines n8n-Workflows, echte Anrufe an externe Nummern, Stripe-Live-Modus, Schreiben in die Produktions-Base, Löschen von Daten, Force-Push ([`AGENTS.md`](../../AGENTS.md) §4).

Jede Übernahme nach n8n wird in [`n8n/workflows/README.md`](../../n8n/workflows/README.md) protokolliert: was, wann, mit welcher Freigabe, wie geprüft, was nicht geprüft, Rückweg. Laut dieser README bewahrt n8n alte Versionen nicht dauerhaft auf; der sichere Rückweg ist der Quelltext im Repo.

---

## Teil B: Einrichtung von Grund auf

Dieser Teil nennt Konten, Credentials und Reihenfolge. Er nennt **keine Werte**. Werte gehören nur in `.env` (nicht im Repo), in LiveKit-Secrets, in n8n-Credentials und in Cloudflare-Secrets ([`AGENTS.md`](../../AGENTS.md) §7).

### 1. Konten und Zugänge

| Konto | Wofür | Hinweis |
| --- | --- | --- |
| GitHub-Repo | Quelltext, Issues, CI | `main` nur per PR mit vier Pflichtprüfungen ([`SECURITY.md`](../../SECURITY.md), „Schutz von `main`“) |
| Airtable | Base „StepSales“ | Tarif-Grenzen im Kopf von [`schema.md`](../../airtable/schema.md) |
| n8n-Instanz | alle Workflows | Adresse in [`AGENTS.md`](../../AGENTS.md) §1 |
| LiveKit Cloud | Projekt nur für StepSales, zwei produktiv vorgesehene Agents (laut `deploy.md` bisher im Web-Test-Modus) | Plan-Grenze und Agent-IDs in [`deploy.md`](../runbooks/deploy.md) |
| Telefonie: FusionPBX und sipgate, Rufnummer | SIP-Trunk für aus- und eingehende Anrufe | [ADR-0007](../adr/0007-telefonie-ueber-fusionpbx-und-sipgate.md); Einrichtung in den Issues #18 und #9 |
| Stripe | Rechnungen | Einstellungen im Konto: [`stripe-test.md`](../runbooks/stripe-test.md), Abschnitt 1 |
| Google-Konto | Gmail (Versand) und Google Calendar (Zweittermine) | Konto und Kalender laut `Config.absender_adresse` und `Config.kalender_id` |
| Telegram | Bot und Gruppe für Alerts | Gruppe in `Config.telegram_chat_id` |
| Cloudflare | Worker für das Dashboard, Cloudflare Access | [`dashboard.md`](../runbooks/dashboard.md) |
| TheirStack | Lieferant der Stellenanzeigen | [ADR-0030](../adr/0030-theirstack-als-lieferant.md) |
| Apify | zweiter Lieferant laut [ADR-0030](../adr/0030-theirstack-als-lieferant.md); laut Kommentar in Issue #217 vom 2026-12-10 nur noch Reserve (ADR noch nicht nachgezogen) | [ADR-0015](../adr/0015-lead-intelligence-architektur.md) |
| Langfuse (optional) | Tracing | [ADR-0008](../adr/0008-langfuse-tracing-mit-transkripten.md) |
| OpenAI (optional) | GPT-Live mit eigenem Schlüssel | [ADR-0013](../adr/0013-gptlive-direkt-ueber-openai.md) |

### 2. Credentials und Secrets, nur Namen

**In n8n** (Namen wie im Quelltext; in n8n kann ein Credential anders heißen, siehe README „Credentials“):

| Name | Typ | Benutzt von |
| --- | --- | --- |
| „StepSales Airtable“ | Airtable Personal Access Token, nur für die Base StepSales, lesen und schreiben | alle Workflows mit Airtable-Nodes |
| „StepSales Tools Secret“ | Header-Auth, Header `X-StepSales-Secret` | Agent-Tools, Inbound |
| „StepSales Gmail“ | Gmail OAuth2 | Mail senden, Fehler-Stopp, Alert, Tagesbericht |
| „StepSales Google Calendar“ | Google Calendar OAuth2 | Agent-Tools (Zweittermin) |
| „StepSales LiveKit“ | JWT (HS256) mit dem API-Secret des LiveKit-Projekts | Dispatcher (Token), LiveKit-Ereignisse (Signatur prüfen) |
| „StepSales Stripe Test“ | Stripe API | Zahlung |
| „StepSales Stripe Webhook Test“ (#232) | Crypto, Feld „Hmac Secret“ | Zahlung: Signatur des Stripe-Webhooks |
| „StepSales Alerts (Telegram)“ | Telegram-Bot | Alert, Tagesbericht, Nach Zahlung |
| „Theirstack“ | Header-Auth | Lead-Quellen (TheirStack) |
| „Apify account“ | Apify | Lead-Quellen (Apify) |

Das Secret des Tools-Webhooks muss an zwei Stellen gleich sein: im Credential „StepSales Tools Secret“ und beim Agent als `N8N_TOOLS_WEBHOOK_SECRET`.

**Beim Agent** (LiveKit-Secrets bzw. lokal `.env`): die Variablen aus [05 Agent](05-agent.md#umgebungsvariablen). Welche je Modus nötig sind: [`deploy.md`](../runbooks/deploy.md), „Secrets je Modus“.

**Beim Dashboard** (Cloudflare-Secrets): `AIRTABLE_TOKEN` (eigener Token, nur lesen), `AIRTABLE_WRITE_TOKEN` (eigener Schreib-Token nur für die Schalter; fehlt er, antwortet `/api/control` mit 503), `TEAM_DOMAIN`, `POLICY_AUD`, `ALLOWED_EMAILS`; optional für die Live-Karten `N8N_API_KEY`, `APIFY_TOKEN`, `STRIPE_API_KEY`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` ([`dashboard.md`](../runbooks/dashboard.md)).

**In Airtable `Config`** (keine Geheimnisse, aber ohne sie läuft nichts): unter anderem `livekit_api_key` (Kennung des Schlüssels, nicht das Secret), `anzeigenummer`, `absender_adresse`, `mail_signatur`, `kalender_id`, `telegram_chat_id`, `stripe_tax_rate_id`. Alle Schlüssel: [`schema.md`](../../airtable/schema.md), „Config-Schlüssel“.

### 3. Reihenfolge

Die Reihenfolge folgt den Stufen aus [`docs/PLAN.md`](../PLAN.md) und den Regeln, die n8n erzwingt. Jeder Live-Schritt braucht ein eigenes „bestätige“.

| Schritt | Was | Warum an dieser Stelle | Quelle |
| --- | --- | --- | --- |
| 1 | Repo klonen. `agent/`: `uv sync`, `uv run pytest`. `n8n/workflows/`: `npm ci --ignore-scripts`. `dashboard/`: `npm ci --ignore-scripts`, `npm run check` | Ohne grüne Tests kein weiterer Schritt | [`AGENTS.md`](../../AGENTS.md) §8 |
| 2 | Airtable-Base nach `schema.md` und `schema.json` anlegen. `Config` mit den Startwerten füllen. `dial_enabled` = `false`, `test_mode` = `true` | Feldnamen sind Schnittstelle; alle Workflows hängen daran | [`schema.md`](../../airtable/schema.md) |
| 3 | Drei Airtable-Tokens anlegen: einer für n8n (lesen und schreiben), einer für das Dashboard (nur lesen) und ein Schreib-Token für die Schalter des Dashboards. Alle nur für diese Base | Getrennte Rechte | README „Credentials“, [`dashboard.md`](../runbooks/dashboard.md) |
| 4 | In n8n die Credentials aus Abschnitt 2 anlegen | n8n veröffentlicht einen Workflow nur, wenn jeder Node sein Pflicht-Credential hat | Chronik (`n8n/workflows/CHRONIK.md`) „Prüfungen vor der Aktivierung, Teil 1“ |
| 5 | Workflows aus `src/` in n8n anlegen (inaktiv). Danach bei **jedem** Node das Credential prüfen und die Einstellungen setzen (Zeitzone, Timeout, Aufrufer) | n8n weist beim Anlegen von selbst ein Credential zu, das zu einem anderen Projekt gehören kann | README, Kopf und „Credentials“ |
| 6 | Fehler-Stopp veröffentlichen, dann als Error-Workflow bei Dispatcher, Ergebnisabgleich und Agent-Tools eintragen | n8n nimmt nur einen veröffentlichten Workflow als Error-Workflow an | README „Aktivierung“; Chronik (`n8n/workflows/CHRONIK.md`) „Prüfungen vor der Aktivierung, Teil 1“ |
| 7 | Sub-Workflows vor ihren Aufrufern veröffentlichen: „Mail senden“, „Zahlung“ und „Dispatcher“ vor „Agent-Tools“; „Dispatcher“ vor „LiveKit-Ereignisse“. `dial_enabled` bleibt `false` | n8n veröffentlicht keinen Workflow, der einen unveröffentlichten Sub-Workflow aufruft | Chronik (`n8n/workflows/CHRONIK.md`) „Prüfungen vor der Aktivierung, Teil 2“, „Stripe-Versand und Rechnungsanschrift“, „Rückfall bei Anrufen ohne Ergebnis“ |
| 8 | Tools mit einem Testdaten-Lead prüfen. Danach die zeitgesteuerten Workflows veröffentlichen: laut README zuerst „Ergebnisabgleich“ und „Follow-up-Sequenz“; die übrigen („Alert“, „Tagesbericht“, „Nach Zahlung“, „Löschfrist“) je nach Bedarf und Freigabe. „Inbound“ ist ein Webhook und kein zeitgesteuerter Workflow; veröffentlicht wird er ebenfalls nur nach Freigabe | Erst prüfen, dann die Workflows, die von selbst laufen | README „Aktivierung“; die Reihenfolge der übrigen ist dort nicht festgelegt |
| 9 | LiveKit: Projekt, Agents anlegen und deployen, zuerst im Web-Test (ohne SIP, simulierte Tools). `STEPSALES_TEST_CALLS_ONLY` bleibt `true` | Web-Test und SIP-Trunk schließen sich aus; ein Web-Test-Deployment kann nie wählen | [`deploy.md`](../runbooks/deploy.md), [`inbound.md`](../runbooks/inbound.md) |
| 10 | Telefonie: Outbound-Trunk, Inbound-Trunk mit Dispatch-Regel auf `stepsales-inbound`, Rufnummer. Agent-Secrets auf Telefonie umstellen (`LIVEKIT_SIP_OUTBOUND_TRUNK_ID`, Webhook-Adresse und Secret) | Ohne Trunk wählt der Agent nicht | [ADR-0007](../adr/0007-telefonie-ueber-fusionpbx-und-sipgate.md), [`deploy.md`](../runbooks/deploy.md), „Secrets je Modus“ |
| 11 | In LiveKit Cloud die Webhook-Adresse für „LiveKit-Ereignisse“ eintragen | Erst nach dem Veröffentlichen des Workflows; vorher antwortet die Adresse nicht | Chronik (`n8n/workflows/CHRONIK.md`) „Rückfall bei Anrufen ohne Ergebnis“ |
| 12 | Kampagne: eine Kampagne und ein Leitfaden im Status `Test`, Testdaten-Leads mit dieser Kampagne | Ohne das wählt der Dispatcher niemanden, auch keine Testdaten-Leads | [`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“; [06 Kampagnen](06-kampagnen.md) |
| 13 | Erster Testanruf an eine interne Nummer: `dial_enabled` = `true`, danach Kontrolle und wieder `false` | Der Kill-Switch bleibt aus, bis ein Testanruf freigegeben ist | [`kill-switch.md`](../runbooks/kill-switch.md), „Wieder freigeben“ |
| 14 | Stripe im Testmodus: Konto einstellen, Steuersatz, Credential, Webhook-Endpunkt für `invoice.paid`, `Config` setzen, Testfälle durchgehen. Danach `payment_enabled` wieder `false` | Zahlung zuerst vollständig im Testmodus | [`stripe-test.md`](../runbooks/stripe-test.md) |
| 15 | Dashboard: erst den Lese-Token als Secret hinterlegen, dann deployen, dann Cloudflare Access und die übrigen Secrets | `wrangler deploy` bricht ab, solange ein Pflicht-Secret fehlt; ohne Access-Einrichtung antwortet der Worker mit 503 | [`dashboard.md`](../runbooks/dashboard.md), „Erster Deploy“ |
| 16 | Lead-Beschaffung: Lead-Regeln je Kampagne, Abruf zuerst im Modus „nur zählen“, dann „Leads aus Firmen“. Neue Leads bleiben `Wählbar` = aus, bis ein Mensch freigibt | Jede gelesene Anzeige bei TheirStack kostet | [ADR-0030](../adr/0030-theirstack-als-lieferant.md), Chronik (`n8n/workflows/CHRONIK.md`) „Lead-Quellen (TheirStack)“ |
| 17 | Pilot mit echten Leads: mindestens ein anbietbarer Kanal in `Kanäle` (#219), Platzhalter in `Abfrageliste` ersetzen, `test_mode` = `false`, `STEPSALES_TEST_CALLS_ONLY` = `false`, Stripe live mit eigenem Credential | Jede dieser Sperren hält den Echtbetrieb einzeln zurück | [`schema.md`](../../airtable/schema.md) Regeln 3 und 15, [`stripe-test.md`](../runbooks/stripe-test.md), „Live-Modus“; alles, was nur in der Produktion geht: Epic #180 |

Hinweis zu Schritt 7: Die Liste „Aktivierung“ in der README nennt „Agent-Tools“ vor dem „Dispatcher“. Sie ist älter als der Sofort-Lauf, durch den Agent-Tools den Dispatcher aufruft. Maßgeblich ist die Regel von n8n aus „Prüfungen vor der Aktivierung, Teil 2“: erst der aufgerufene Workflow.

### 4. Was nach der Einrichtung gelten muss

- Kein Node in n8n nutzt ein Credential eines anderen Projekts.
- `dial_enabled` steht auf `false`, solange kein Anruf freigegeben ist.
- Das Dashboard zeigt denselben Wählbetrieb und dieselbe Leitungszahl wie der Dispatcher.
- Im Repo stehen keine Secrets und keine echten Personendaten. Der Secret-Scan läuft in CI.

---

## Teil C: Prüfen im Repo

| Bereich | Befehle | Wann |
| --- | --- | --- |
| Agent und n8n-Code-Nodes | in `agent/`: `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` | vor jedem PR; in CI bei jedem PR und Push auf `main` |
| Voraussetzung für die n8n-Tests | in `n8n/workflows/`: `npm ci --ignore-scripts` | einmalig; ohne das werden diese Tests übersprungen |
| Dashboard | in `dashboard/`: `npm ci --ignore-scripts`, `npm run check` | bei Änderungen am Dashboard oder an den Wählregeln |
| Verhaltenstests mit echtem Modell | in `agent/`: `uv run --env-file ../.env pytest -m live` | nur bewusst; kostet |

Die vier Pflichtprüfungen vor einem Merge in `main` heißen in GitHub: „Secret-Scan (gitleaks)“, „Abhängigkeiten (pip-audit, npm audit)“, „Code-Prüfung (ruff, Regelgruppe S)“ und „Tests und ruff (agent, n8n-Code-Nodes)“ ([`SECURITY.md`](../../SECURITY.md)). Die Workflows dazu liegen in [`.github/workflows/`](../../.github/workflows/).

Was die Tests **nicht** prüfen: n8n, Airtable und LiveKit selbst. Sie prüfen den Quelltext mit fiktiven Daten. Ob ein Workflow in n8n dem Quelltext entspricht, zeigt nur ein Vergleich mit dem Stand in n8n: [`n8n-abgleich.md`](../runbooks/n8n-abgleich.md) (#283; Ergebnis vom 2026-12-10 in [`n8n/workflows/README.md`](../../n8n/workflows/README.md)).
