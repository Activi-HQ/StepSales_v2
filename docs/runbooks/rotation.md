# Runbook: Zugänge tauschen (Rotation)

Stand 2026-12-14, #232 (Befund M3). **Noch nicht ausgeführt.** Geschrieben aus dem Quelltext, aus `SECURITY.md` (Tabelle „Tokens und Secrets: Name und Ort“) und aus den anderen Runbooks. Klickwege bei den Anbietern sind nur dort genannt, wo sie am 2026-12-14 in der Doku des Anbieters nachgelesen wurden (Link in der Zeile); sonst steht „nicht nachgelesen“, dann vor dem Schritt in der Doku des Anbieters nachsehen.

Jeder Tausch ändert einen Zugang und braucht ein eigenes „bestätige“ von Denis oder Adel (`AGENTS.md` §4). Claude tauscht nichts.

## Auslöser

- **Einmal vor dem ersten echten Anruf:** alle Werte aus dem Aufbau. Sie wurden von Hand gesetzt und weitergegeben.
- **Leck oder Verdacht** (Wert in Repo, Log, Chat, Bildschirmfoto; Gerät verloren): sofort, nur der betroffene Wert. Dazu [`incident.md`](incident.md) und ein Issue mit Label `security`, ohne den Wert.
- **Jemand verlässt das Projekt:** alle Werte, die diese Person kannte, und ihre Konten bei den Anbietern.
- **Ablaufdatum:** Tokens mit Frist (Apify legt neue Tokens laut Doku mit 90 Tagen an) vor dem Ablauf.

## Regeln

1. **Reihenfolge je Wert: neu erzeugen → überall eintragen → prüfen → alten Wert sperren.** Nie zuerst sperren. Ausnahme bei einem Leck: Geht der Schaden vor, zuerst sperren und den Ausfall hinnehmen.
2. **Ein Wert nach dem anderen.** Erst wenn die Kontrolle grün ist, der nächste.
3. **Werte nie** in Chat, Issue, PR, Commit, Shell-Historie oder Bildschirmfoto. `wrangler secret put` und die Eingabefelder in n8n fragen den Wert ab; für `lk agent update-secrets` eine Datei außerhalb des Repos verwenden und danach löschen.
4. **Nicht während eines Gesprächs.** „Inbound“ ist aktiv: Der Tausch des Tools-Secrets und jeder Neustart eines Agents trifft laufende Anrufe. Vorher im Dashboard nachsehen, dass kein Gespräch läuft. Für Werte, an denen das Wählen hängt (Zeilen 1 bis 3), vorher den Kill-Switch setzen ([`kill-switch.md`](kill-switch.md)) und erst nach der Kontrolle wieder freigeben.
5. **Protokoll:** je Wert Datum, wer, Kontrolle bestanden, alter Wert gesperrt. Als Kommentar im Ticket, ohne Werte.

## Reihenfolge und Schritte

Die Reihenfolge geht von „am meisten hängt daran“ zu „steht für sich“. Namen der Credentials wie in n8n.

| # | Zugang | Neu erzeugen | Eintragen | Kontrolle | Alten Wert sperren |
| --- | --- | --- | --- | --- | --- |
| 1 | **Tools-Secret** (ein Wert für „Agent-Tools“, „Inbound“ und alle Agents) | selbst erzeugen, mindestens 32 Zufallszeichen, zum Beispiel `openssl rand -hex 32` | an allen Stellen direkt nacheinander: n8n-Credential „StepSales Tools Secret“ (Feld Wert; Header-Name `X-StepSales-Secret` bleibt), dann je Agent `lk agent update-secrets --secrets-file <datei>` mit `N8N_TOOLS_WEBHOOK_SECRET` (für Inbound mit `--config livekit.inbound.toml`), siehe [`deploy.md`](deploy.md) | Aufruf von `POST /webhook/stepsales-inbound` ohne Secret und mit dem alten Wert → 403; ein Testanruf oder ein Lauf in der Agent Console, bei dem ein Tool antwortet ([`inbound.md`](inbound.md)) | entfällt: Der alte Wert gilt nicht mehr, sobald die Credential gespeichert ist |
| 2 | **LiveKit-Schlüssel in n8n** (Credential „StepSales LiveKit“: Token für den Dispatch und Prüfung der Webhook-Signatur) | LiveKit Cloud, Projekt `stepsalesv2`, neuer API-Schlüssel (Klickweg nicht nachgelesen). Eingeschränkte Schlüssel gibt es laut [Doku](https://docs.livekit.io/reference/api/projects/keys/) nicht | drei Stellen, sonst wählt niemand oder die Ereignisse werden verworfen: (a) n8n-Credential „StepSales LiveKit“ (Secret), (b) Airtable `Config.livekit_api_key` = Kennung des **neuen** Schlüssels, (c) LiveKit Cloud → Settings → Webhooks → beim Webhook unter „Signing API key“ den neuen Schlüssel wählen ([Doku](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events/)) | Dashboard zeigt den Wählbetrieb nicht als Konfigurationsfehler; ein Dispatch im Testbetrieb startet einen Raum; „Actions → Send a test event“ am Webhook, der Lauf von „LiveKit-Ereignisse“ geht durch die Signaturprüfung | alten Schlüssel in LiveKit löschen. Ist ein gelöschter Schlüssel noch als Signaturschlüssel eingetragen, signiert LiveKit laut Doku mit dem ältesten Schlüssel des Projekts: deshalb (c) vor dem Löschen |
| 3 | **LiveKit-Schlüssel der Agents** (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`) | setzt LiveKit Cloud selbst ([`deploy.md`](deploy.md)). Wie man sie tauscht, ist **nicht nachgelesen**: vor dem Schritt in der LiveKit-Doku klären | – | `lk agent status` → `Running`; `lk agent logs` → `registered worker` | – |
| 4 | **LiveKit-Schlüssel des Dashboards** (`stepsales-dashboard`) | LiveKit Cloud, neuer API-Schlüssel mit demselben Zweck | im Ordner `dashboard/`: `npx wrangler secret put LIVEKIT_API_KEY`, `npx wrangler secret put LIVEKIT_API_SECRET` ([`dashboard.md`](dashboard.md)) | Karte „Gespräche jetzt“ im Dashboard ohne Fehler | alten Schlüssel in LiveKit löschen |
| 5 | **Airtable, n8n** (Credential „StepSales Airtable“) | airtable.com/create/tokens → „Create token“ → Scopes `data.records:read`, `data.records:write` → nur Base „StepSales“ ([Doku](https://support.airtable.com/docs/creating-personal-access-tokens)). Der Wert wird nur einmal gezeigt | n8n-Credential „StepSales Airtable“ | ein Lauf von „Tagesbericht“ oder „Alert“ ohne 401/403; „Inbound“ beantwortet einen Testaufruf | alten Token auf derselben Seite löschen |
| 6 | **Airtable, Dashboard lesend** (`AIRTABLE_TOKEN`) | wie Zeile 5, nur `data.records:read`, eigener Token | `npx wrangler secret put AIRTABLE_TOKEN` | Dashboard lädt Leads und Config ohne „Airtable lehnt den Zugriff ab“ | alten Token löschen |
| 7 | **Airtable, Dashboard schreibend** (`AIRTABLE_WRITE_TOKEN`, nur falls gesetzt) | wie Zeile 5, lesen und schreiben, eigener Token | `npx wrangler secret put AIRTABLE_WRITE_TOKEN` | Karte „Voice Control“ zeigt die Schalter als bedienbar; ein Schalter auf denselben Wert gestellt antwortet ohne Fehler | alten Token löschen |
| 8 | **Stripe, n8n** (Credential „StepSales Stripe Test“; später „StepSales Stripe Live“) | dashboard.stripe.com/apikeys → „Create secret key“, eingeschränkt auf Customers: Write, Invoices: Write, Events: Read ([Doku](https://docs.stripe.com/keys/restricted-api-keys); Rechte `customer_write`, `invoice_write`, `event_read`) | n8n-Credential des jeweiligen Modus | Ablauf aus [`stripe-test.md`](stripe-test.md) im Testmodus; im Live-Modus nur der tägliche Abgleich (liest) | alten Schlüssel bei Stripe löschen (Klickweg nicht nachgelesen) |
| 9 | **Stripe, Dashboard** (`STRIPE_API_KEY`) | wie Zeile 8, nur Invoices: Read | `npx wrangler secret put STRIPE_API_KEY` | Stripe-Karte im Dashboard zeigt Zahlen | alten Schlüssel löschen |
| 10 | **Apify, n8n** (Credential „Apify account“) | Apify Console → Settings → API & Integrations → „Create a new token“, möglichst mit „Limit token permissions“ ([Doku](https://docs.apify.com/account/api-tokens/limited-permissions)) | n8n-Credential | ein Lauf von „Lead-Quellen (Apify)“ im Testumfang, nur mit Freigabe (kostet) | alten Token in der Apify Console löschen |
| 11 | **Apify, Dashboard** (`APIFY_TOKEN`) | wie Zeile 10, eigener Token. Ob ein eingeschränkter Token den Verbrauch lesen darf, sagt die Doku nicht: ausprobieren | `npx wrangler secret put APIFY_TOKEN` | Apify-Karte im Dashboard zeigt Verbrauch gegen Limit | alten Token löschen |
| 12 | **TheirStack-API** (Credential „Theirstack“, Header `Authorization`) | bei TheirStack neuen API-Schlüssel erzeugen (Klickweg nicht nachgelesen) | n8n-Credential | Guthaben-Abfrage im Workflow „Lead-Quellen (TheirStack)“ ohne 401 | alten Schlüssel bei TheirStack löschen |
| 13 | **TheirStack-Webhook** (Credential „StepSales TheirStack Webhook Secret“, sobald angelegt) | selbst erzeugen, mindestens 16 Zeichen | zwei Stellen direkt nacheinander: n8n-Credential und das Feld `secret` des Webhooks bei TheirStack | eine Zustellung von TheirStack wird angenommen (kein 403 im Lauf von „TheirStack-Eingang“) | entfällt |
| 14 | **Scraping-Start und Kampagnen-Import** (Credentials „StepSales Scraping Secret“, angelegt am 2026-12-17, und „StepSales Kampagnen-Import Secret“, sobald angelegt) | selbst erzeugen, je ein eigener Wert, nicht der aus Zeile 1 | n8n-Credential und beim jeweiligen Aufrufer | Aufruf ohne Secret → 403, mit Secret → angenommen | entfällt |
| 15 | **n8n-Schlüssel des Dashboards** (`N8N_API_KEY`) | n8n → Settings → n8n API → „Create an API key“, Scopes nur `workflow:list`, `execution:list`, falls angeboten ([Doku](https://docs.n8n.io/api/authentication/)) | `npx wrangler secret put N8N_API_KEY` | n8n-Karte im Dashboard zeigt Workflows und Läufe | alten Schlüssel in n8n löschen |
| 16 | **Telegram-Bot** (Credential „StepSales Alerts (Telegram)“) | neuen Bot-Token erzeugen (nicht nachgelesen) | n8n-Credential | nächster Lauf von „Alert“ oder eine Testnachricht kommt in der Gruppe an | der alte Token gilt nach dem Neuerzeugen nicht mehr (nicht nachgelesen: prüfen) |
| 17 | **Gmail und Google Kalender** (Credentials „StepSales Gmail“, „StepSales Google Calendar“; OAuth) | kein Wert zum Kopieren: im Google-Konto den Zugriff von n8n entziehen und in n8n neu verbinden (nicht nachgelesen). Zusätzlich Passwort und Zwei-Faktor des Kontos prüfen | n8n-Credential neu verbinden | Testmail über „Mail senden“ an eine eigene Adresse; Kalender: ein Testtermin | mit dem Entziehen erledigt |
| 18 | **OpenAI** (`OPENAI_API_KEY`, bei `STEPSALES_GPTLIVE_BACKEND=openai`, Standard seit #549) | bei OpenAI neuen Schlüssel im Projekt für StepSales (nicht nachgelesen) | LiveKit Cloud, Secret des Agents ([`deploy.md`](deploy.md)) | ein Lauf in der Agent Console mit Antwort der Agentin | alten Schlüssel bei OpenAI löschen |
| 19 | **Langfuse** (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`) | in Langfuse neues Schlüsselpaar im Projekt (nicht nachgelesen) | `lk agent update-secrets` für beide Agents | nach einem Testgespräch erscheint ein Trace | altes Paar in Langfuse löschen |
| 20 | **Cloudflare Access** (`TEAM_DOMAIN`, `POLICY_AUD`, `ALLOWED_EMAILS`) | keine Zugangsdaten, kein Tausch nötig. Ändern sich Personen: Access-Regel **und** `ALLOWED_EMAILS` ([`dashboard.md`](dashboard.md)) | – | Anmeldung mit einer erlaubten und einer nicht erlaubten Adresse | – |
| 21 | **Stripe-Webhook** (Credential „StepSales Stripe Webhook Test“, sobald angelegt; später „StepSales Stripe Webhook Live“) | Stripe → Workbench → Webhooks → Endpunkt → „Roll secret“, altes Secret bis zu 7 Tage weiter gelten lassen ([Doku](https://docs.stripe.com/webhooks#roll-endpoint-secrets), gelesen 2026-12-22) | n8n-Credential, Feld „Hmac Secret“ | in Stripe ein Ereignis „Resend“: Antwort 200, kein `signature_invalid` | läuft nach der gewählten Frist von selbst ab |

Nicht in der Tabelle, aber derselbe Anlass: Passwörter und Zwei-Faktor der Konten bei den Anbietern (Cloudflare: Befund H1 in #232), persönliche Tokens der Beteiligten für GitHub, Cloudflare (`wrangler`) und LiveKit (`lk`), und die Rechte der Claude-Verbindungen (Befund M5).

## Kontrolle danach

1. Dashboard `vc.activi.io`: alle Karten ohne Fehler, Wählbetrieb nicht „Konfigurationsfehler“.
2. n8n: die aktiven Workflows (Alert, Fehler-Stopp, Inbound, Tagesbericht) laufen beim nächsten Takt ohne Fehler; im Fehler-Log keine neuen Zeilen mit 401 oder 403.
3. `lk agent status` für beide Agents → `Running`.
4. Nur lesend prüfen, dass jeder Node an der richtigen Credential hängt ([`n8n-abgleich.md`](n8n-abgleich.md)); n8n hat beim Anlegen schon fremde Credentials zugewiesen (`n8n/workflows/README.md`).
5. Kill-Switch nur wieder freigeben, wenn er vor dem Tausch frei war und die Punkte 1 bis 4 stimmen.
6. Protokoll ins Ticket (Regel 5). `SECURITY.md` nachziehen, wenn sich Name oder Ort eines Zugangs geändert hat.

## Eskalation

- **Nach dem Tausch geht etwas nicht:** Kill-Switch gesetzt lassen. Der alte Wert ist nach Regel 1 noch nicht gesperrt: zurück eintragen, Ursache suchen, neu ansetzen.
- **Alter Wert schon gesperrt und der neue geht nicht:** noch einmal neu erzeugen; nicht versuchen, den alten wiederzubeleben.
- **„Inbound“ antwortet nach dem Tausch des Tools-Secrets mit 403:** Wert in n8n und in den Secrets der Agents stimmen nicht überein, oder das Secret steht beim Agent unter einem anderen Namen als `N8N_TOOLS_WEBHOOK_SECRET` (Beobachtung vom 2026-12-11 in `SECURITY.md`).
- **Wert versehentlich sichtbar geworden** (Chat, Log, Bildschirmfoto): gilt als Leck, den Wert sofort noch einmal tauschen.
- Offene Fragen an Denis; Vorfälle nach [`incident.md`](incident.md).

## Offen

- Eigenes Secret für „Inbound“ statt des gemeinsamen Tools-Secrets (Befund M3): nicht entschieden. Mit einem eigenen Wert ließen sich Zeile 1 und „Inbound“ getrennt tauschen; das braucht eine zweite Credential in n8n und eine zweite Variable im Agent.
- Eigener Schlüssel für die Webhook-Signatur von LiveKit (Befund N4): Dann zerfällt Zeile 2 in zwei unabhängige Schritte.
- Zeile 3 (Schlüssel, die LiveKit den Agents selbst setzt) und alle Stellen mit „nicht nachgelesen“.
