# StepSales v2 – Bauplan

Stand: **2026-12-24** · Status: **Stufen 0 bis 3 gebaut. Stufe 4: beide Agents (`stepsales-gptlive`, `stepsales-inbound`) von `main` `5287389` deployt und im Web-Test (Versionen `Erf9eVPDT2p9` / `zHiCSemizAcS`), ohne Telefonie. Stufe 5: Zahlung im Stripe-Testmodus geprüft. Der Kampagnen-Aufbau liegt auf `main` und ist in n8n übernommen; der Dispatcher ist veröffentlicht, wählt aber nicht (`Config.dial_enabled` = `false`). Voice Control zuletzt am 2026-12-24 deployt (Version `e56d1e79`). `Config.hormones_enabled` = `true`; der Schalter (#360) steht im Dispatcher in n8n. Offen vor dem Pilot: Nachtrag unten und #180.**

**Nachtrag 2026-12-24** (n8n und Airtable `Config` an diesem Tag gelesen; Einzelheiten in [`n8n/workflows/README.md`](../n8n/workflows/README.md) und [`runbooks/deploy.md`](runbooks/deploy.md)).

- **LiveKit:** beide Agents auf `main` `5287389` (gptlive `Erf9eVPDT2p9`, inbound `zHiCSemizAcS`), **Web-Test** mit simulierten Tools. Enthalten u. a. #460 (Rabatt je Kampagne), #499, #313, #611, #697 (`report_error`), #14 (Inbound-Tracing), #695 (Begrüßung nur „StepSales“), #495, #597, #598, #639, #675, #682.
- **n8n aktiv (10):** „Agent-Tools“, „Alert“, „Dispatcher“, „Fehler-Stopp“, „Inbound“, „Löschfrist Leads“, „Mail senden“, „Tagesbericht“, „TheirStack-Eingang“ und „Zahlung“. **Inaktiv (11):** „Lead-Quellen (TheirStack)“, „Lead-Quellen (Apify)“, „TheirStack-Import“, „Follow-up-Sequenz“, „Leads aus Firmen“, „Nach Zahlung“, „Ergebnisabgleich“, „LiveKit-Ereignisse“, „Transkript ablegen“, „Vorschlag umsetzen“ und „Kampagnen-Import“ (#245, bisher nur mit Testdaten gelaufen). Der Dispatcher läuft nach Zeitplan (alle 2 Min, Mo–Fr 8–18 Uhr) und endet vor dem Wählen, solange `dial_enabled` = `false` ist: Diesen Schalter einzuschalten wäre der Pilot-Start. Dispatcher, Agent-Tools, Zahlung und Mail senden bleiben bis dahin aktiv (Entscheidung Adel, Chat, 2026-12-24, #281).
- **Airtable `Config`:** `dial_enabled`, `payment_enabled`, `scraping_enabled`, `scraping_schreiben` = false, `test_mode` = true, `theirstack_usd_je_credit` = 0,0127, `stripe_tax_rate_id` = Test; **`leads_nur_testdaten` fehlt** (#180, Abschnitt 7).
- **Test:** Sprach-Simulation `SR_K96SLLah2FvM` (14 Szenarien × 3 = 42): 28 bestanden, 14 gefallen, pass@3 13/14, pass^3 5/14; **B04 und B06 je 3/3**, `v08-preis-einwand` 0/3 (#732). Laufdatei `docs/testing/runs/2026-12-23-0330-basis-simulation-s3.md`.
- **Geschlossen seit dem 14.12.:** #14, #695, #499.
- **Backlog-Reihenfolge (24.12.2026, GitHub-Labels):** Maßgeblich sind die Labels, diese Liste ist eine Momentaufnahme. 22 offene Issues sind fachlich auf `Backlog 1`–`Backlog 6` verteilt; `Jetzt dran` ist nicht vergeben. **Backlog 1 (zuerst, Go-Live-Kern):** #180, #532, #122, #155, #651, #434, #238, #217. **Backlog 2:** #413, #310, #284, #258, #761, #638. **Backlog 3:** #204, #243. **Backlog 4:** #233, #205. **Backlog 5:** #153. **Backlog 6:** #207, #601, #21. **Backlog 7** (seit 25.12.2026): #792, #793, #794.

Ältere Stände, Tickettabellen und erledigte Punkte stehen seit dem 2026-12-25 in [`PLAN-ARCHIV.md`](PLAN-ARCHIV.md) (#792). Diese Datei trennt drei Zustände: Quelltext auf `main`, in n8n oder Airtable übernommen, auf LiveKit deployt ([`docs/technik/README.md`](technik/README.md), „Drei Zustände“). Offene Arbeit steht in den GitHub-Issues, die Reihenfolge sagen die Labels `Backlog N`.

## Ziel

Deutschsprachige Telesales-Voice-Agents auf LiveKit Cloud rufen Firmen wegen ihrer Stellenanzeigen an und nehmen Rückrufe an (Aufgabe: `docs/agent-pack/00–07`). Was sie verkaufen, steht seit den Entscheidungen vom 2026-12-09 als Kampagne in Airtable, nicht im Code ([ADR-0028](adr/0028-kampagnen-modell.md), Abschnitt „Kampagnen-System“ unten).

| Agent | Rolle | Modell | Stand laut [`runbooks/deploy.md`](runbooks/deploy.md) |
| --- | --- | --- | --- |
| `stepsales-gptlive` | Outbound | OpenAI `gpt-live-1.2` (Vollduplex, direkt über OpenAI über den globalen Endpunkt, #580, [ADR-0039](adr/0039-gpt-live-1-2-und-gpt-6-luna.md)); Backend-Modell `gpt-6-luna` (#578) | deployt, Web-Test |
| `stepsales-inbound` | Inbound, eingehende Anrufe ([ADR-0021](adr/0021-inbound-rolle-und-deployments.md)) | GPT-Live | deployt, Web-Test |
| Deployment `gemini` von `stepsales-gptlive` | nur Tests und Vergleiche | Google `gemini-3.8-live` | nicht angelegt |

Ursprünglicher Plan vom 2026-11-25: zwei Outbound-Agents (`stepsales-gptlive`, `stepsales-gemini`) mit derselben Aufgabe und demselben Lead-Pool im A/B-Vergleich. Seit ADR-0021 (2026-12-02) ist der A/B-Vergleich pausiert; der Agent `stepsales-gemini` ist gelöscht. Seit dem 2026-12-11 läuft ein Agent gleichen Namens nur für Tests im eigenen LiveKit-Projekt `stepsales-gemini-test` ([`runbooks/deploy.md`](runbooks/deploy.md)); Gemini ist ein Feature für später ([Discussion #459](https://github.com/dsactivi-2/StepSales_v2/discussions/459)).

## Entscheidungen (von Denis, 2026-11-25)

| # | Thema | Entscheidung |
| --- | --- | --- |
| 1 | Gemini-Modell | `gemini-3.8-live` |
| 2 | Datenspeicher | Airtable + n8n (`n8n.activi.io`) |
| 3 | Leads | Firmen werden später generiert; Schema jetzt, Import später |
| 4 | Telefonie | LiveKit SIP → FreeSWITCH/FusionPBX `fusion.activi.io` → sipgate |
| 5 | Pakete | Leicht änderbar, ohne Code-Deploy |
| 6 | Absender | Firma „StepSales“; Agent-Name von Claude; Berliner Festnetznummer folgt |
| 7 | Zahlung | Stripe |
| 8 | LiveKit | Neues Cloud-Projekt nur für StepSales |
| 9 | Tracing | Langfuse, inkl. Transkripte |
| 10 | Lead-Verteilung | Beide Agents aus demselben Pool (Zufallsaufteilung) |
| 11 | Mail | Absender, Dienst und Texte leicht änder- und anpassbar ([ADR-0010](adr/0010-mail-und-kalender-konfigurierbar.md)) |
| 12 | Zweittermin | Kalender und Durchführung (Mensch/Agent) konfigurierbar ([ADR-0010](adr/0010-mail-und-kalender-konfigurierbar.md)) |
| 13 | Rechtsgrundlage Kaltanrufe (UWG §7) | Vom Owner geklärt (2026-11-25) |
| 14 | Langfuse | Cloud EU (`cloud.langfuse.com`, AWS eu-west-1), Projekt „stepsales“ |
| 15 | Modellzugang | LiveKit Inference |
| 16 | Persona | „Lena Berger, StepSales“ für beide Agents |
| 17 | LiveKit | Projekt `p_5dj6vv0ce47`, `wss://stepsalesv2-walghbs5.livekit.cloud` |

## Architektur

```
Airtable (Base "StepSales")  <──>  n8n.activi.io
   Leads, Pakete, Config,             1 Dispatcher ──► LiveKit Dispatch + SIP ──► FusionPBX ──► sipgate ──► Kunde
   Anrufe, Angebote,                  2 Agent-Tools-Webhook  ◄── Tool-Calls der Agents
   Zahlungen, Follow-ups              3 Stripe-Webhook (paid → Post-Sale)
                                      4 Follow-up-Sequenz (FU 1–3)
                                      5 Ergebnisabgleich
                                      6 Fehler-Stopp (Kill-Switch fail-closed)

LiveKit Cloud (Projekt "StepSales")
   ein Python-Codebase, zwei Agent-Namen → Modellwahl per Agent-Name
   Langfuse-Tracing (OpenTelemetry)
```

Die Skizze zeigt den Kern vom 2026-11-25. Seitdem dazugekommen: der Inbound-Agent mit eigenem Webhook, die Workflows für Zahlung, Nach Zahlung, Alert, Tagesbericht, Löschfrist, LiveKit-Ereignisse und die Lead-Beschaffung (Apify, TheirStack), die Tabellen für Kampagnen und das Dashboard. Das ganze Bild steht in [`docs/technik/01-ueberblick.md`](technik/01-ueberblick.md), alle Workflows in [`n8n/workflows/README.md`](../n8n/workflows/README.md).

### Pakete leicht änderbar (Entscheidung 5)

- Tabelle `Pakete` in Airtable: `paket_id`, `name`, `leistungen` (Kurztext für den Agenten), `portale`, `laufzeit_tage`, `listenpreis_eur_netto`, `max_rabatt_prozent`, `empfehlen_wenn`, `aktiv`.
- Bis 2026-12-22 lud der Agent aktive Pakete über das Tool `get_packages`. Seitdem bietet er nur Kanäle an (Entscheidung Denis, #440).
- Endpreis und Rabattgrenze rechnet **n8n**, nie der Agent. Änderung in Airtable wirkt beim nächsten Anruf, ohne Deploy.

Stand 2026-12-23: Seit der Entscheidung vom 2026-12-04 (Entscheidung 35) gibt es keine festen Pakete S/M/L mehr; das Angebot kommt aus dem Kanal-Katalog (Tabelle `Kanäle`, Tool `kanaele_empfehlen`, #136). Mit #440 sind `get_packages` und der Paket-Pfad auch aus dem n8n-Quelltext entfernt (Agent und Prompt bereits seit 2026-12-22); die Tabelle `Pakete` ist Altbestand und wird nur nach Freigabe gelöscht. Was eine Kampagne anbietet, steht in der Kampagne (Entscheidungen 36 bis 38).

### Agent-Tools (über einen n8n-Webhook, Auth per Secret-Header)

Verbindlicher Vertrag mit allen Argumenten: [docs/contracts/tools-webhook.md](contracts/tools-webhook.md). n8n-Umsetzung: [n8n/workflows/README.md](../n8n/workflows/README.md).
Anrufstart durch n8n: [docs/contracts/dispatch-metadata.md](contracts/dispatch-metadata.md).

| Tool | Zweck | Schreibt in |
| --- | --- | --- |
| `qualify_lead` | Qualifizierung + Score | Leads |
| `create_offer` | Angebot für ein bis drei Kanäle (`kanal_ids`); Preis serverseitig; Rabatt höchstens der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`, nie unter Einkauf (#460); `package_id` wird mit `package_not_supported` abgelehnt (#440) | Angebote |
| `confirm_email` | Hält die im Gespräch bestätigte E-Mail-Adresse als Zustand fest (#523); läuft im Agent, kein Webhook. Ohne sie geht keine Mail und keine Rechnung raus | – |
| `confirm_callback` | Hält den im Gespräch vereinbarten Rückruf als Zustand fest (#592), nur in ISO 8601 (#645); läuft im Agent, kein Webhook. Ohne sie speichert `log_call_outcome` kein `callback_agreed` | – |
| `send_followup` | Angebot/Recap/Material per Mail (Material: empfohlene Kanäle über `kanal_ids`, ohne Preis, #627), nur an die mit `confirm_email` bestätigte Adresse; höchstens 5 Mails je Gespräch über alle Tools (#523) | Follow-ups |
| `schedule_second_call` | Zweittermin; Bestätigungsmail nur an die bestätigte Adresse | Termine |
| `save_billing_address` | Im Gespräch bestätigte Rechnungsanschrift speichern (ADR-0025) | Leads |
| `send_payment_link` | Stripe-Rechnung erzeugen, Stripe verschickt sie (ADR-0024); nur mit Kaufzusage (`purchase_confirmed`), bestätigter E-Mail und in diesem Gespräch gespeicherter Rechnungsanschrift (#523); solange `Config.payment_enabled` aus ist: `payment_not_enabled` | Zahlungen, Follow-ups |
| `kanaele_empfehlen` | Bis zu 3 Kanäle aus dem Katalog, Preis = `Kanäle.Verkaufspreis netto`, Rabatt = der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %` (#136, #460). Je Kanal `leistungen` (`Kanäle.Leistungen`) und höchstens 2 `aussagen` aus der Tabelle `Marketing-Aussagen`, nur mit Freigabe und Quelle (#438, ADR-0038). Mit `berufsfeld` und Empfehlungsregeln, sobald sie in Airtable stehen; Listenpreis des Anbieters und Ersparnis nur mit `Config.kanal_listenpreis_nennen` (nur Quelltext) | – |
| `kanal_suchen` | Sucht ein bestimmtes Portal oder Produkt im ganzen Katalog (Name, Aliasse, Tippfehler): im Angebot → Kanal mit Preis und Inhalten, sonst klares Nein ohne Preis, mit Bundle oder Alternative (#435, #438, ADR-0038 Schritt B; nur Quelltext) | – |
| `log_call_outcome` | Pflicht am Gesprächsende (sonst technischer Fallback durch Code); `human_requested` = Person will einen Menschen sprechen (#637); `open_questions` = unbeantwortete Fragen ohne Namen, Nummern oder Links (#611), E-Mail-Adressen im Klartext, höchstens 5 Fragen mit insgesamt höchstens 10.000 Zeichen | Anrufe (`Offene Fragen` nach Anlage), bei `human_requested` auch Fehler-Log |
| `report_error` | Kein Modell-Tool: Der Code meldet am Gesprächsende technische Fehler (#697) | Fehler-Log |
| `report_call_quality` | Kein Modell-Tool: Der Code schickt am Gesprächsende Kennzahlen zur Gesprächsqualität, nur Zahlen und die LiveKit-Session-ID (#313) | Anrufe |
| `end_call` | Auflegen (LiveKit EndCallTool, kein Webhook) | – |
| `update_hormones` | Nur mit eingeschaltetem Hormon-Modul (`Config.hormones_enabled`, #360, [ADR-0033](adr/0033-hormon-modul.md)): Backend-Modell meldet die Gesprächslage; läuft im Agent, kein Webhook | – |
| `lookup_caller`, `link_inbound_call`, `create_inbound_lead` | Nur Inbound: Anrufer zuordnen, über den eigenen [Inbound-Webhook](contracts/inbound-webhook.md); nach der Zuordnung kommt der Leitfaden der Kampagne mit (#214) | Leads, Anrufe |

**Bewusst kein Agent-Tool:** `mark_payment_received`. Den Status „bezahlt“ setzt nur der Stripe-Webhook.

### Gesprächs- und Sicherheitsregeln

- Eröffnung nennt StepSales, den Grund des Anrufs und dass ein KI-Assistent spricht (EU AI Act Art. 50).
- Eine Frage pro Turn, kurze Sätze, nie Rabatt als Einstieg, immer ein konkreter nächster Schritt (`docs/agent-pack/01, 07`).
- Bei „nicht mehr anrufen“: höflich beenden, Lead auf DNC. Bei „kein Interesse“: höflich beenden, Lead auf `closed_lost`, kein DNC (#503).
- Harte Grenzen: max. Gesprächsdauer, Anrufzeiten Mo–Fr in Berliner Zeit, max. Versuche je Lead, Kill-Switch `dial_enabled` in Config.

### Airtable-Base „StepSales“ (Entwurf)

`Leads` · `Anrufe` · `Angebote` · `Zahlungen` · `Follow-ups` · `Termine` · `Config` (Tabelle `Pakete` nur noch Altbestand).
Das war der Entwurf vom 2026-11-25. Stand 2026-12-10 laut [`airtable/schema.md`](../airtable/schema.md): 23 Tabellen, darunter `Kanäle`, `Kampagnen`, `Leitfäden`, `Lead-Regeln`, `Aktionen`, `Firmen`, `Stellenanzeigen`, `Quell-Läufe`, `Einreichungen` und `Fehler-Log`.
Lead-Status aus `docs/agent-pack/05`: new → reached → qualified → proposal_pending → second_call_scheduled → negotiating → verbally_closed → payment_pending → paid → onboarding_pending → fulfilled · closed_lost · no_fit · dnc.

## Stufen (jede nur nach „bestätige“)

| Stufe | Inhalt | Freigabe-Kriterium |
| --- | --- | --- |
| 0 | Init-Commit (Docs, Plan) | Push-Zugriff steht |
| 1 | Airtable-Base + Pakete-Platzhalter | Schema abgenommen |
| 2 | Agent-Code (beide Modelle), lokale Tests + Text-Simulationen | Tests grün |
| 3 | n8n-Workflows inaktiv anlegen, Tool-Webhook gegen Testdaten | Tool-Antworten korrekt |
| 4 | Deploy LiveKit Cloud, SIP-Trunk, nur interne Testnummern | Testanrufe ok, Langfuse-Traces da |
| 5 | Stripe Testmodus → Live | Zahlung end-to-end im Testmodus |
| 6 | Pilot mit wenigen echten Leads | Ergebnisse geprüft |

Stand der Stufen am 2026-12-25 (Tickets bei GitHub gelesen; Agents, n8n und Zahlung laut den genannten Dateien):

| Stufe | Stand | Beleg |
| --- | --- | --- |
| 0 bis 3 | erledigt | Issues #10 bis #17 geschlossen |
| 4 | Agents deployt, beide im Web-Test (kein SIP, simulierte Tools). SIP-Trunks angelegt, interner Testanruf erledigt (#18, geschlossen am 2026-12-17). Offen: beide Agents auf Telefonie umstellen (#180) | [`runbooks/deploy.md`](runbooks/deploy.md); #19 geschlossen am 2026-12-07 |
| 5 | Zahlung im Stripe-Testmodus eingerichtet und geprüft; „Zahlung“ in n8n aktiv, gesperrt durch `payment_enabled` = `false` (beides gelesen am 2026-12-24). Offen: Live-Modus (#122) | [`runbooks/stripe-test.md`](runbooks/stripe-test.md), [`n8n/workflows/README.md`](../n8n/workflows/README.md); #145 geschlossen am 2026-12-07 |
| 6 | nicht begonnen. Alles, was nur in der Produktion geht, sammelt #180; Pilot: #21 | – |

## Lead-Intelligence (ADR-0015)

Entwurf und Datenvertrag: [`docs/lead-intelligence/`](lead-intelligence/). Lieferanten sind Apify und TheirStack ([ADR-0030](adr/0030-theirstack-als-lieferant.md)); die Quelle einer Anzeige bleibt das Portal, TheirStack steht nur intern.

## Soll-Plan 2026-12-01

Abgleich Soll gegen Ist am 2026-12-01. Es gelten die Entscheidungen; Tickets und Befunde von damals stehen in [`PLAN-ARCHIV.md`](PLAN-ARCHIV.md).

### Entscheidungen (von Denis, 2026-12-01)

| # | Thema | Entscheidung |
| --- | --- | --- |
| 18 | Aufgabentracker | GitHub-Issues dieses Repos; jedes Ticket trägt genau ein Label `owner:claude`, `owner:adel` oder `owner:denis` |
| 19 | Warteliste | Freigegebene Leads werden als Warteliste nacheinander abtelefoniert; freie Leitungen werden sofort neu belegt (#59, [ADR-0020](adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)) |
| 20 | Parallele Leitungen | Im Test 1 bis 3, später höher; gut überwachbar und einstellbar (#59, [ADR-0019](adr/0019-monitoring-dashboard-und-alerts.md), Obergrenze in [ADR-0020](adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)) |
| 21 | Nichterreichen | 2 Versuche pro Tag, 2 Tage pro Woche, 3 Wochen, danach inaktiv ([ADR-0016](adr/0016-wiederwahl-bei-nichterreichen.md)) |
| 22 | Rückruf | Nach Woche, Tag oder Tag mit Uhrzeit; Auslösung abgesichert, kein Rückruf geht verloren (#60) |
| 23 | Marke und Vertragspartner | „StepSales, eine Marke der Step2Job GmbH“; Rechnungssteller Step2Job GmbH, Berlin ([ADR-0017](adr/0017-marke-stepsales-vertragspartner-step2job.md)) |
| 24 | Zahlung und Onboarding | Rechnung mit Zahlungsziel und Sofortzahlung; Zahlungsprüfung; danach Abfrageliste aus Airtable; Veröffentlichung vorerst manuell durch den Owner ([ADR-0018](adr/0018-rechnung-zahlung-und-onboarding.md)) |
| 25 | Monitoring | Dashboard für Denis und Adel, Alerts per E-Mail und Telegram, tägliche Prüfung ([ADR-0019](adr/0019-monitoring-dashboard-und-alerts.md)). Dashboard in zwei Stufen: erst nur aus Airtable (#63), dann Live-Daten aus LiveKit, n8n und Stripe (#67); bestätigt 2026-12-01, 21:59 CET |
| 26 | Schutz für `main` (2026-12-02) | Nur per PR, vier Pflichtprüfungen, kein Force-Push, kein Löschen; gilt ohne Ausnahme auch für den Owner (#100, [`SECURITY.md`](../SECURITY.md)) |
| 27 | Zweitfreigabe (2026-12-02) | Keine; jeder mergt seinen PR selbst. Copilot prüft je PR einmal automatisch, ohne zu blockieren (#100) |
| 28 | Sichtbarkeit des Repos (2026-12-02) | Bleibt öffentlich (#100). Am selben Tag ersetzt durch Entscheidung 30 |
| 29 | Tester und Coach (2026-12-02) | Tester ist ein Projekt in Codex bzw. ChatGPT, Coach ist Claude anhand des LiveKit-Transkripts, Prompting bei Denis, Technik kann an Adel gehen; zwei Phasen (Basis, dann Verkauf); Änderungen nach festen Regeln (#104, [ADR-0022](adr/0022-tester-coach-und-aenderungsregeln.md), [`docs/testing/`](testing/README.md)) |
| 30 | Sichtbarkeit des Repos (2026-12-02, nachmittags) | Privat; das Konto läuft laut Owner auf GitHub Pro, damit der Schutz von `main` weiter gilt (#108, [`SECURITY.md`](../SECURITY.md)) |
| 31 | Rechnungsangaben (2026-12-04) | Steuernummer statt USt-IdNr., in der Fußzeile der Rechnung; eigener Nummernkreis „SA“ in Stripe (`SA-0001`); keine Bankverbindung der GmbH auf der Rechnung; Stripe-Layout mit Logo der Step2Job GmbH, PDF in A4 (#134, #70, [ADR-0018](adr/0018-rechnung-zahlung-und-onboarding.md), Ergänzung) |
| 32 | Zahlungsarten und Kundenmails (2026-12-05) | Karte und Banküberweisung, SEPA-Lastschrift bleibt aus; Mail `payment_link_v1` benennt die Rechnung („Ihre Rechnung für …“); Zahlungsbeleg von Stripe an; Auszahlung vorerst manuell; Icon übersprungen (#138, #122, [ADR-0018](adr/0018-rechnung-zahlung-und-onboarding.md), Ergänzung 2026-12-05) |
| 33 | Rechnungsversand (2026-12-05, Denis) | Stripe verschickt die Rechnung (Versand-Aufruf nach dem Finalisieren), keine eigene Gmail-Mail mit Link; Sperren DNC und Testmodus vor der Rechnung; Eintrag in Follow-ups nach dem Versand; Absender vorerst Standard von Stripe; Erinnerung später über Stripe (#141, #142, [ADR-0024](adr/0024-rechnungsversand-durch-stripe.md)) |
| 34 | Rechnungsanschrift (2026-12-05, Denis; Tool-Weg 2026-12-07) | Die Anschrift wird im Gespräch bestätigt oder abgefragt und zurückgelesen; eigenes Tool `save_billing_address`, Felder am Lead; keine Rechnung ohne Anschrift; keine Wählsperre (#143, #144, [ADR-0025](adr/0025-rechnungsanschrift-im-gespraech.md)) |

Entscheidung 23 präzisiert Entscheidung 6. Entscheidung 30 ersetzt Entscheidung 28.

## Kampagnen-System (2026-12-09 und 2026-12-10)

Einstieg: Epic #207. Modell: [ADR-0028](adr/0028-kampagnen-modell.md). Verwaltung: [ADR-0029](adr/0029-verwaltung-airtable-interface-und-voice-control.md). TheirStack: [ADR-0030](adr/0030-theirstack-als-lieferant.md), Epic #250. Suchbegriffe: [ADR-0031](adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md). Beschreibung des Quelltexts: [`docs/technik/06-kampagnen.md`](technik/06-kampagnen.md). Betrieb: [`runbooks/kampagnen-betrieb.md`](runbooks/kampagnen-betrieb.md) und [`runbooks/kampagnen-verwaltung.md`](runbooks/kampagnen-verwaltung.md). Neue Kampagne aufnehmen: [`docs/kampagnen/`](kampagnen/README.md).

### Entscheidungen (von Denis im Chat; Uhrzeiten Europe/Sarajevo)

| # | Thema | Entscheidung |
| --- | --- | --- |
| 35 | Katalog statt Pakete (2026-12-04, Denis und Adel) | Keine festen Pakete S/M/L mehr. Das Angebot wird aus dem Kanal-Katalog zusammengestellt (Tabelle `Kanäle`, #136). Ersetzt die Paketfrage aus #8 |
| 36 | Basis-Prompt (2026-12-09, 16:42) | Im Code steht nur die Person und ihr Wissen (Telesales für StepSales, Marke der Step2Job GmbH). Keine Pakete, Preise oder Aktionen (#207, ADR-0028) |
| 37 | Kampagne (16:51) | Eine Kampagne ist eine komplette Arbeitsweise: eigene Lead-Regeln, eigener Leitfaden, eigene Angebote, eigene Workflows. Dieselben Agents, kein neuer Agent je Kampagne |
| 38 | Leitfaden (17:23) | Je Kampagne; er liegt in der Kampagne, nicht im Prompt. Die Agentin bekommt ihn vor dem Anruf |
| 39 | Inbound (17:29) | Die Agentin lädt den Fall, nachdem sie den Anrufer erkannt hat. Ein paar Sekunden Wartezeit sind in Ordnung |
| 40 | Speicher (17:04 und 17:23) | Airtable bleibt für den Pilot. Aufwand für den Pilot begrenzen, kein Technologiewechsel |
| 41 | Zuordnung (17:23) | Ein Lead ist in genau einer Kampagne. Die von Denis gesetzte Priorität entscheidet, in welche |
| 42 | Rabatte (17:23) | Benannte Aktionen (zum Beispiel Weihnachtsrabatt) mit Name, Info, Prozent und Zeitraum, jederzeit anpassbar |
| 43 | Verwaltung (17:23 und 17:58) | Inhalte im Airtable-Interface. Steuerung der Systeme in „Voice Control“; das ist das Dashboard `vc.activi.io`, keine Sprachsteuerung (ADR-0029) |
| 44 | Später (17:23) | Rechtsgrundlage für Kampagne 2 ([Discussion #432](https://github.com/dsactivi-2/StepSales_v2/discussions/432)); Kampagne 2 (#638). Rabatt als Aufhänger und Auftritt je Kampagne sind seit dem 2026-12-22 entschieden (#229) |
| 45 | Zuständigkeit (17:58) | Technik und Code bei Claude; Prompts, Recht und Verwaltung bei Denis. Bei Adel bleiben #18 und #122 (#207, Nachtrag) |
| 46 | Doku und Pakete für AI-Agents (17:58) | Technische Dokumentation, Handbuch für Nutzer, Abnahme; Pakete für Claude, ChatGPT und Hermes (Epic #235) |
| 47 | Rufnummern (17:58) | Getrennt je Projekt (#243). Offen ist, ob „Projekt“ eine Kampagne oder ein eigenes Projekt neben StepSales meint |
| 48 | TheirStack (2026-12-09, 22:02, bis 2026-12-10, 13:00) | Lieferant neben Apify. Die Quelle bleibt das Portal; TheirStack wird dem Kunden nie genannt. Firmendaten werden voll genutzt (über 249 sortiert aus, unter 10 gilt als unbekannt). Telefon und Ansprechpartner kommen nur aus dem Anzeigentext. Der ganze Datensatz wird abgelegt, `hiring_team` gespeichert und nie für den Anruf benutzt. Fundorte je Kampagne, Start: Indeed, StepStone, stellenanzeigen.de. Grundbestand statt Leads je Tag. Töpfe in Airtable, Grenzen im Repo (ADR-0030, Punkte 1 bis 11) |
| 49 | Suchbegriffe (2026-12-09 und 2026-12-10) | Suchbegriffe als Daten in Airtable. Jeder Vorschlag ist eine Zeile und wird erst nach der Freigabe in Airtable aktiv. Abschnitt im Dashboard nur als Anzeige. Fünf Leitplanken (ADR-0031, #205, #284) |
| 50 | Reihenfolge der Live-Nahme (2026-12-10, 14:03) | Erst der Ausgangswert B01 bis B06 (#112), dann die Agents deployen, dann n8n übernehmen, „Inbound“ zuletzt. Das legt die Reihenfolge fest und gibt keinen Schritt frei (#281, [`runbooks/deploy.md`](runbooks/deploy.md)) |
| 51 | Leads in Prüfung (2026-12-10, 14:31 bis 14:37) | Freigabe zuerst im Airtable-Interface, später auch im Dashboard. Freigeben dürfen Denis und Adel. Eine Freigabe gibt den Lead auch zum Anruf frei. Adel bekommt in Airtable dieselbe Rolle wie Denis (ADR-0029, Ergänzung; #289, #288) |
| 52 | Löschfrist und TheirStack-Felder (2026-12-10, 16:24) | Der Lauf liest den Inhalt von `TheirStack Datensatz` und `Hiring-Team (TheirStack)` nicht nach n8n ([ADR-0026](adr/0026-loeschfrist-leads-ueber-config.md), Nachtrag; #257) |
| 53 | Rabatt-Regel (2026-12-10, 18:04; ergänzt 2026-12-15 und 2026-12-22) | Rabatte kommen als Aktionen aus Airtable und werden dort angepasst. Wie viel Rabatt erlaubt ist, steht nur in Airtable (#229, #460). Der Satz „Rabatt ≤ `max_rabatt_prozent` des Pakets (Default 10 %), Begründung Pflicht“ in `AGENTS.md` §5 war ein Platzhalter (Chat; `AGENTS.md` §5, PR #317). Ergänzt Entscheidung 42 |
| 54 | Freigaben von Adel (2026-12-10, 20:11 und 21:29) | Ein „bestätige“ von Adel gilt wie das von Denis, für Stufen und für alle Live-Schritte, auch für echte Anrufe und Stripe live. Entscheidungen über Geschäftsregeln, Preise, Rechtsgrundlagen und Prompting sind davon nicht berührt ([`AGENTS.md`](../AGENTS.md) §4; #228) |

Entscheidung 35 ersetzt die Paketfrage hinter Entscheidung 5; „leicht änderbar, ohne Code-Deploy“ gilt weiter. ADR-0021 hat Entscheidung 10 (Zufallsaufteilung auf zwei Agents) pausiert.

Nicht von Denis, im Repo oder in Tickets als Entscheidung von Adel eingetragen:

- Apify wird nicht mehr genutzt und bleibt nur Reserve; alle Lead-Quellen laufen über TheirStack (Kommentar in #217, 2026-12-10). In keinem ADR nachgezogen: ADR-0030 sagt „Lieferant neben Apify“.
- Voice Control schaltet den Wählbetrieb nur aus; eingeschaltet wird in Airtable ([`runbooks/dashboard.md`](runbooks/dashboard.md), „Stufe 3“, 2026-12-10).
- Pakete sind mit #440 aus Code und Prompt entfernt; die Tabelle `Pakete` bleibt nur als Altbestand bis zur Freigabe der Löschung. Seit #460 (Entscheidung Denis, 2026-12-16): Kanal-Preis fest in `Kanäle.Verkaufspreis netto`; seit 2026-12-22 Rabatt je Kanal bis `Max Rabatt %`, nie unter Einkauf, seit 2026-12-24 zusätzlich höchstens `Aktionen.Prozent` der Kampagne; `aufschlag_prozent` und `kanal_max_rabatt_prozent` liest kein Workflow mehr. Im Piloten stehen bei allen 11 aktiven Kanälen Testpreise (Marktpreis 3.500 €, Verkaufspreis 3.000 €; Entscheidung Denis 2026-12-16). Offen: echte Verkaufs- und Marktpreise der aktiven Kanäle vor dem Echtbetrieb eintragen (Denis).

## Offene Punkte

Hier wird keine eigene Liste mehr geführt. Offen ist, was als GitHub-Issue offen ist:

- **Reihenfolge:** Labels `Backlog N`, die niedrigste Stufe zuerst (`AGENTS.md` §4).
- **Vor dem Go-Live:** #180 und [`docs/abnahme/go-live.md`](abnahme/go-live.md).
- **Bei Denis:** Label `owner:denis`.
