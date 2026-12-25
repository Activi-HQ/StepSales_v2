# StepSales v2 – Bauplan

Stand: **2026-12-24** · Status: **Stufen 0 bis 3 gebaut. Stufe 4: beide Agents (`stepsales-gptlive`, `stepsales-inbound`) von `main` `5287389` deployt und im Web-Test (Versionen `Erf9eVPDT2p9` / `zHiCSemizAcS`), ohne Telefonie. Stufe 5: Zahlung im Stripe-Testmodus geprüft. Der Kampagnen-Aufbau liegt auf `main` und ist in n8n übernommen; der Dispatcher ist veröffentlicht, wählt aber nicht (`Config.dial_enabled` = `false`). Voice Control zuletzt am 2026-12-24 deployt (Version `e56d1e79`). `Config.hormones_enabled` = `true`; der Schalter (#360) steht im Dispatcher in n8n. Offen vor dem Pilot: Nachtrag unten und #180.**

**Nachtrag 2026-12-24** (n8n und Airtable `Config` an diesem Tag gelesen; Einzelheiten in [`n8n/workflows/README.md`](../n8n/workflows/README.md) und [`runbooks/deploy.md`](runbooks/deploy.md)). **Die Tabellen weiter unten sind der Stand 2026-12-14; dieser Nachtrag gilt.**

- **LiveKit:** beide Agents auf `main` `5287389` (gptlive `Erf9eVPDT2p9`, inbound `zHiCSemizAcS`), **Web-Test** mit simulierten Tools. Enthalten u. a. #460 (Rabatt je Kampagne), #499, #313, #611, #697 (`report_error`), #14 (Inbound-Tracing), #695 (Begrüßung nur „StepSales“), #495, #597, #598, #639, #675, #682.
- **n8n aktiv (10):** „Agent-Tools“, „Alert“, „Dispatcher“, „Fehler-Stopp“, „Inbound“, „Löschfrist Leads“, „Mail senden“, „Tagesbericht“, „TheirStack-Eingang“ und „Zahlung“. **Inaktiv (11):** „Lead-Quellen (TheirStack)“, „Lead-Quellen (Apify)“, „TheirStack-Import“, „Follow-up-Sequenz“, „Leads aus Firmen“, „Nach Zahlung“, „Ergebnisabgleich“, „LiveKit-Ereignisse“, „Transkript ablegen“, „Vorschlag umsetzen“ und „Kampagnen-Import“ (#245, bisher nur mit Testdaten gelaufen). Der Dispatcher läuft nach Zeitplan (alle 2 Min, Mo–Fr 8–18 Uhr) und endet vor dem Wählen, solange `dial_enabled` = `false` ist: Diesen Schalter einzuschalten wäre der Pilot-Start. Dispatcher, Agent-Tools, Zahlung und Mail senden bleiben bis dahin aktiv (Entscheidung Adel, Chat, 2026-12-24, #281).
- **Airtable `Config`:** `dial_enabled`, `payment_enabled`, `scraping_enabled`, `scraping_schreiben` = false, `test_mode` = true, `theirstack_usd_je_credit` = 0,0127, `stripe_tax_rate_id` = Test; **`leads_nur_testdaten` fehlt** (#651).
- **Test:** Sprach-Simulation `SR_K96SLLah2FvM` (14 Szenarien × 3 = 42): 28 bestanden, 14 gefallen, pass@3 13/14, pass^3 5/14; **B04 und B06 je 3/3**, `v08-preis-einwand` 0/3 (#732). Laufdatei `docs/testing/runs/2026-12-23-0330-basis-simulation-s3.md`.
- **Geschlossen seit dem 14.12.:** #14, #695, #499.
- **Backlog-Reihenfolge (24.12.2026, GitHub-Labels):** Maßgeblich sind die Labels, diese Liste ist eine Momentaufnahme. 22 offene Issues sind fachlich auf `Backlog 1`–`Backlog 6` verteilt; `Jetzt dran` ist nicht vergeben. **Backlog 1 (zuerst, Go-Live-Kern):** #180, #532, #122, #155, #651, #434, #238, #217. **Backlog 2:** #413, #310, #284, #258, #761, #638. **Backlog 3:** #204, #243. **Backlog 4:** #233, #205. **Backlog 5:** #153. **Backlog 6:** #207, #601, #21. **Backlog 7** (seit 25.12.2026): #792, #793, #794.

Abschnitte der n8n-README, die diese Datei nennt und die es dort nicht mehr gibt, stehen seit dem 2026-12-25 in [`n8n/workflows/CHRONIK.md`](../n8n/workflows/CHRONIK.md) (#792). Diese Datei trennt drei Zustände: Quelltext auf `main`, in n8n oder Airtable übernommen, auf LiveKit deployt ([`docs/technik/README.md`](technik/README.md), „Drei Zustände“). Aussagen zu n8n, Airtable, LiveKit und Cloudflare stammen aus [`n8n/workflows/README.md`](../n8n/workflows/README.md), [`airtable/schema.md`](../airtable/schema.md) und den [Runbooks](runbooks/README.md). Für die Fassung vom 2026-12-10 wurde in den Systemen nichts gelesen. Für den Nachtrag vom 2026-12-14 sind die Liste der Workflows in n8n und die Tabellen `Kampagnen`, `Leitfäden` und `Aktionen` in Airtable gelesen (nur lesend, 14:40 bis 14:50 Uhr); LiveKit und Cloudflare nicht. Der Stand der Tickets und der PRs ist am 2026-12-14 um 14:44 Uhr (Europe/Sarajevo) bei GitHub gelesen.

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

Stand der Stufen am 2026-12-10:

| Stufe | Stand | Beleg |
| --- | --- | --- |
| 0 bis 3 | erledigt | Issues #10 bis #17 geschlossen |
| 4 | Agents deployt, beide im Web-Test (kein SIP, simulierte Tools). Offen: SIP-Trunk (#18), danach Testanrufe auf interne Nummern | [`runbooks/deploy.md`](runbooks/deploy.md); #19 geschlossen am 2026-12-07 |
| 5 | Zahlung im Stripe-Testmodus eingerichtet und geprüft; „Zahlung“ in n8n aktiv, gesperrt durch `payment_enabled` = `false` (beides gelesen am 2026-12-24). Offen: Live-Modus (#122) | [`runbooks/stripe-test.md`](runbooks/stripe-test.md), [`n8n/workflows/README.md`](../n8n/workflows/README.md); #145 geschlossen am 2026-12-07 |
| 6 | nicht begonnen. Alles, was nur in der Produktion geht, sammelt #180; Pilot: #21 | – |

## Lead-Intelligence (ADR-0015)

Stand 2026-11-30: Design in `docs/lead-intelligence/`. Airtable-Tabellen Firmen, Stellenanzeigen, Quell-Läufe und neue Leads-/Anrufe-Felder sind angelegt (leer, von keinem Workflow genutzt). Backlog T1–T12 in `docs/lead-intelligence/IMPLEMENTATION_PLAN.md`.

Stand 2026-12-10: TheirStack kommt als zweiter Lieferant neben Apify dazu ([ADR-0030](adr/0030-theirstack-als-lieferant.md)). Die Quelle einer Anzeige bleibt das Portal; TheirStack steht nur intern als Lieferant. Tickets: Epic #250 mit #251 (ADR), #252 (Airtable), #253 (`lead-core`), #254 (Abruf-Workflow), #255 (Zugang in n8n, Denis), #256 (Grundbestand laden), #257 (Löschfrist und Art. 14), #258 (später: Webhook und Überwachung), #260 (Skills im Repo). Am Morgen des 2026-12-10 war in n8n und TheirStack noch nichts angelegt; in Airtable gab es vier leere Felder für den Datensatz-Anhang und `hiring_team`. Stand am Abend des 2026-12-10: Abschnitt „Kampagnen-System“, „TheirStack“.

## Soll-Plan 2026-12-01

Abgleich Soll gegen Ist am 2026-12-01 (GitHub, n8n und Airtable live gelesen). An diesem Tag waren alle elf StepSales-Workflows in n8n inaktiv.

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

### Tickets

Spalte „Ticket am 2026-12-10“: bei GitHub gelesen. Die Tickets des Kampagnen-Systems stehen im Abschnitt „Kampagnen-System“.

| Kürzel | Issue | Owner | Inhalt | Ticket am 2026-12-10 |
| --- | --- | --- | --- | --- |
| C1 | #58 | Claude | No-Answer-Regel. Seit 2026-12-02 in n8n übernommen, inaktiv (#106) | geschlossen 2026-12-01 |
| C2 | #59 | Claude | Dispatcher: sofort nachfüllen, Leitungszahl mit Obergrenze. Quelltext und Tests im Repo (2026-12-01); seit 2026-12-02 in n8n übernommen, Feld `Leads.Reservierung` angelegt, alles inaktiv (#106). Prüfungen aus ADR-0020 vor der Aktivierung: #110 und #173, beide geschlossen am 2026-12-07; Ergebnisse und was nicht abgedeckt ist in [`n8n/workflows/README.md`](../n8n/workflows/README.md), „Prüfungen vor der Aktivierung“, Teil 1 bis 3 | geschlossen 2026-12-01 |
| C3 | #60 | Claude | Rückruf absichern. Seit 2026-12-02 in n8n übernommen, inaktiv (#106) | geschlossen 2026-12-02 |
| C4 | #61 | Claude | Airtable: Abfrageliste, Fehler-Log, Status „inaktiv“ | geschlossen 2026-12-01 |
| C5 | #20 | Claude | Stripe: Rechnung, Sofortzahlung, Webhook, Abgleich | geschlossen 2026-12-03 |
| C6 | #62 | Claude | Ablauf nach Zahlung | wieder offen seit 2026-12-15 (#464); Testlauf `paid` → `fulfilled` und Test „Abfrageliste geändert“ am 2026-12-17 bestanden, Workflow inaktiv |
| C7 | #63 | Claude | Dashboard Stufe 1 (`dashboard/`, läuft seit 2026-12-01 auf `vc.activi.io`) | geschlossen 2026-12-01 |
| C8 | #64 | Claude | Alerts und Fehler-Log | geschlossen 2026-12-03 |
| C9 | #65 | Claude | Inbound-Workflow als Quelldatei ins Repo | geschlossen 2026-12-02 |
| C10 | #66 | Claude | Mail-Vorlagen und Rechnungstext | geschlossen 2026-12-08 |
| C11 | #67 | Claude | Dashboard Stufe 2 | geschlossen 2026-12-07 |
| A1 | #68 | Adel | Agent-Prompt je Lead-Quelle, Markennennung | geschlossen 2026-12-02 |
| A2 | #69 | Adel | Inbound-Agent | geschlossen 2026-12-08 |
| A3 | #18 | Adel | SIP-Trunk | offen |
| A4 | #19 | Adel | Deploy beider Agents, Runbooks | geschlossen 2026-12-07 |
| A5 | #40, #41 | Adel | CI, LiveKit-Docs-MCP | beide geschlossen 2026-12-02 |
| D1 | #70 | Denis | USt-IdNr. und Rechnungsangaben. Geliefert 2026-12-04: Steuernummer statt USt-IdNr. (Entscheidung 31) | geschlossen 2026-12-05 |
| – | #134 | Claude | Rechnung: A4, Steuernummer in der Fußzeile, Nummernkreis SA | geschlossen 2026-12-07 |
| – | #138 | Claude | Mail `payment_link_v1` als Rechnung benennen; Zahlungsarten und Stripe-Entscheidungen vom 2026-12-05 | geschlossen 2026-12-05 |
| D2 | #20 | Denis | Stripe-Zugang bzw. Test-Schlüssel in n8n-Credentials | geschlossen 2026-12-03 |
| D3 | #71 | Denis | Telegram-Bot | geschlossen 2026-12-02 |
| D4 | #9 | Denis | Berliner Rufnummer, sipgate | geschlossen 2026-12-05 |
| D5 | #8 | Denis | Paketinhalte. Ersetzt durch den Kanal-Katalog (#136, Entscheidung 35) | geschlossen 2026-12-05 |
| D6 | #72 | Denis | Inhalte der Abfrageliste | geschlossen 2026-12-24; Freischalten für echte Kunden in #180 |
| D7 | #73 | Denis | Offene Vorschläge entscheiden | offen |
| D8 | #4 | Denis | Langfuse, DSGVO | offen |
| D9 | #21 | Denis | Freigaben und Pilot | offen |
| D10 | #112 | Denis | Testläufe Phase 1: Tester und Coach einrichten, Ausgangswert B01 bis B06 (Sammel-Issue, [`docs/testing/`](testing/README.md)) | offen |
| – | #136 | Denis | Katalog statt Pakete: Tabelle `Kanäle`, Tool `kanaele_empfehlen`, Angebot und Rechnung aus Kanal-Positionen. Kein Aufschlag mehr: Preis = `Kanäle.Verkaufspreis netto` (#460). Inhalte je Kanal: #434. Prompt und Szenarien nicht im Basis-Prompt: Entwurfs-PRs #190 und #191 am 2026-12-15 ungemergt geschlossen (Entscheidung Denis); die Verkaufsregeln kommen als Leitfaden von Kampagne 1 (#211), Preise bleiben in `Kanäle`, Rabatte als `Aktionen` der Kampagne | geschlossen 2026-12-22 |
| – | #122 | Adel | Stripe Live-Modus und erste echte Zahlung | offen |
| – | #146 | Denis | Agent-Prompt: Rechnung per Mail ankündigen (PR #172 und #183 gemergt am 2026-12-14, Inbound-Satz am 2026-12-22). Offen: Deploy und Pflichttests | offen |
| – | #153, #154, #155 | Denis | Löschfristen und Information nach Art. 14 DSGVO | offen |
| – | #180 | – | Epic Go-Live: alles, was nur in der Produktion geht | offen |

Reihenfolge: #58, #59, #60, #61, #65, #66, #68 und #40 brauchen keine Zulieferung. #63 und #64 folgen auf #61. #20 und #62 warten auf #70 und den Stripe-Zugang. Echte Anrufe sind erst nach #9, #18 und #19 möglich.

### Befunde aus dem Abgleich

Befunde vom 2026-12-01. Die ersten drei sind erledigt:

- `n8n/workflows/src/agent-tools.ts` ist hinter der in n8n gespeicherten Version zurück (Wiederwahl-Logik fehlt im Repo, siehe [ADR-0016](adr/0016-wiederwahl-bei-nichterreichen.md) und #58). **Erledigt** mit #58 ([`n8n/workflows/README.md`](../n8n/workflows/README.md), „Agent-Tools: Abgleich mit n8n“).
- Für „StepSales – Inbound“ gibt es in `n8n/workflows/src/` keine Quelldatei (#65). **Erledigt** mit #65: `n8n/workflows/src/inbound.ts`.
- Die Lead-Quelle wird als `quelle_portal` an den Agenten übergeben; ob der Prompt sie nutzt, ist nicht verifiziert (#68). **Erledigt** mit #68: Der Prompt nennt ein Portal nur aus der Liste `PORTAL_NAMES` (`AGENTS.md` §5).
- Nicht geprüft am 2026-12-01: Deploy-Stand in LiveKit Cloud, Inhalt der Tabelle `Config`, n8n-Ausführungen.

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

### Stand am 2026-12-10

Mittlere Spalte: am Repo geprüft (`main` `4ea28dd`). Rechte Spalte: was README, Schema und Runbooks auf `main` sagen, oder die genannte Quelle.

| Baustein | Quelltext auf `main` | In n8n, Airtable, LiveKit, Cloudflare |
| --- | --- | --- |
| Tabellen `Kampagnen`, `Leitfäden`, `Lead-Regeln`, `Aktionen` (#209) | Schema mit Feld-IDs in `airtable/` | In Airtable angelegt am 2026-12-10. Zwei Kampagnen im Status „Entwurf“ (Multiposting, Reposting) und drei Lead-Regeln; `Leitfäden` und `Aktionen` sind leer ([`airtable/schema.md`](../airtable/schema.md)) |
| Basis-Prompt ohne Produkt, Kampagnen-Block aus dem Pflichtfeld `campaign` (#210) | PR #268, #276. Der Inbound-Prompt nennt bis zur Zuordnung kein Kampagnen-Produkt, sondern einen neutralen Satz (`INBOUND_PRODUCT` in `prompts.py`, #640); `strategies.py` hält die sieben Strategien als Entwurf für Kampagne 1 | Nicht deployt. Letzter eingetragener Deploy: 2026-12-07 von `ba80a98` ([`runbooks/deploy.md`](runbooks/deploy.md)) |
| Dispatcher: nur laufende Kampagnen mit gültigem Leitfaden, Anteil Leitungen und Tageslimit je Kampagne (#212) | PR #269 | In n8n übernommen am 2026-12-11, 10:42 Uhr, inaktiv; ohne den Hormon-Schalter aus #362 ([`n8n/workflows/README.md`](../n8n/workflows/README.md), „Quelltext weiter als n8n: Kampagnen im Dispatcher“) |
| Zuordnung: Lead in genau eine Kampagne (#215); Lead-Regeln als Parameter (#216) | PR #270, #275, #356, #359, #378 | „Leads aus Firmen“ läuft seit dem 2026-12-10, 15:37 Uhr, in n8n mit dem Stand von `main`, inaktiv. Der erste Lauf danach hat keinem Lead eine Kampagne gegeben: Beide Kampagnen stehen auf „Entwurf“. Seit dem 2026-12-14, 12:35 Uhr, steht dort `main` `9962d09` (`lead-core` `2026-12-14.2`, mit der Frist nach dem Abruf je Lead-Regel); seitdem kein Lauf (README, „Stand in n8n: Leads aus Firmen auf `main` `9962d09`“). Das Feld `Lead-Regeln.Anrufbar Tage nach Abruf` ist seit dem 2026-12-11 angelegt. „Lead-Quellen (Apify)“ läuft mit dem älteren Stand (README, „Grundbestand geladen“ und Nachträge) |
| Aktionen im Angebot (#213) | PR #271 | Nicht übernommen; in Airtable gibt es keine Aktion (README, „Aktionen im Angebot“) |
| Inbound: Kampagne und Leitfaden nach der Zuordnung (#214) | PR #273 | Nicht übernommen. „Inbound“ ist in n8n aktiv, mit dem Stand davor (README) |
| Mail-Vorlage und Follow-up-Abstände je Kampagne, Platzhalter der Aktion (#231) | PR #296 (`mail-senden.ts`, `follow-up-sequenz.ts`) | Nicht übernommen. Die Felder `Mail-Vorlagen.Kampagne` und `Kampagnen.Follow-up Abstände Tage` sind nur vorgeschlagen und in Airtable nicht angelegt (README, „Mail-Vorlagen und Follow-ups je Kampagne“; [`airtable/schema.md`](../airtable/schema.md)) |
| Airtable-Interface „Kampagnen-Verwaltung“ (#220) | Runbook (PR #291) | Laut [`runbooks/kampagnen-verwaltung.md`](runbooks/kampagnen-verwaltung.md) am 2026-12-10 angelegt und veröffentlicht; am 2026-12-24 um `Prüfhinweis` und die Pflege von Leitfäden und Lead-Regeln ergänzt |
| Voice Control: vier Schalter mit Nachfrage und Protokoll (#221) | PR #294 (`dashboard/src/control.ts`) | Deployt (zuletzt 2026-12-16, `main` `40d0dea`, Version `32bc8980`, Runbook „Deploy-Verlauf“; in Cloudflare gelesen am 2026-12-17). Das Secret `AIRTABLE_WRITE_TOKEN` ist seit dem 2026-12-14, 21:05 Uhr gesetzt, die Karte ist nicht mehr auf Anzeige beschränkt; ob ein Schalten klappt, ist laut Runbook nicht geprüft ([`runbooks/dashboard.md`](runbooks/dashboard.md), „Stufe 3“). PR #401 (Rückmeldung) deployt seit 2026-12-14, 23:40 Uhr |
| Voice Control: Seiten Kampagnen, Leads, Scraping, Fehler und Alerts (#222) | PR #300 (`dashboard/src/pages.ts`, `page-routes.ts`); alle Seiten lesen nur | Deployt am 2026-12-14 ([`runbooks/dashboard.md`](runbooks/dashboard.md), „Deploy-Verlauf“) |
| Leads in Prüfung (#288) | PR #293 ist offen | – |
| Aufnahme neuer Kampagnen (#244) | `docs/kampagnen/`, Skill `stepsales-neue-kampagne` (PR #246) | Import nach Airtable: Quelltext auf `main` (#245, PR #322), in n8n nicht angelegt |
| TheirStack: Adapter, Töpfe, Workflow „Lead-Quellen (TheirStack)“ (#253, #254) | PR #259, #278, #287 | Workflow am 2026-12-10 um 15:20 Uhr in n8n angelegt, inaktiv; Zähllauf um 15:21 Uhr: 4 Credits, nichts geschrieben. Grundbestand (#256) am selben Tag geladen: Schreiblauf um 16:25 Uhr mit 260 Anzeigen, 186 neuen Firmen, Guthaben 264 → 0; „Leads aus Firmen“ um 16:37 Uhr mit 117 neuen Leads, alle `Wählbar` = aus und ohne Kampagne (README, „Grundbestand geladen“) |
| Löschfrist leert die TheirStack-Felder, ohne ihren Inhalt zu lesen (#257) | PR #297, #305 | In n8n seit dem 2026-12-10, 16:24 Uhr, der Stand von #297: inaktiv, kein Lauf seitdem. Der Nachzug #305 ist nicht übernommen (README, „Grundbestand geladen“) |
| Suchbegriffe: Vorschläge mit Freigabe (#205) | ADR-0031, Schema (PR #286, #292, #304, #341); Workflow „Vorschlag umsetzen“ (PR #309, #326) | Zwei Tabellen am 2026-12-10 angelegt, leer; die Suchbegriffe stehen in den drei Lead-Regeln: seit dem 2026-12-15 je 46 (fünf Gruppen gestrichen, sieben aufgenommen; Entscheidung Denis, #204, Tabelle in ADR-0014); `berufsfilter.json` hat dieselben 46, in n8n tragen die generierten Workflows noch die 38 vom 2026-12-09 ([`airtable/schema.md`](../airtable/schema.md)). „Vorschlag umsetzen“ ist seit dem 2026-12-10 in n8n angelegt, inaktiv, mit dem Stand vor #326; drei `Config`-Schlüssel angelegt, Schalter `false` (README, „Vorschlag umsetzen: Quelltext und Stand in n8n“). Der Monatslauf (Bericht und Vorschläge) ist nicht gebaut |

Live genommen mit #281 (abgeschlossen am 2026-12-24). Der Dispatcher ist mit den Kampagnen-Regeln in n8n veröffentlicht (gelesen am 2026-12-24). Es wählt niemand, solange `Config.dial_enabled` = `false` ist; danach wirkt `Kampagnen.Status` auf das Wählen ([`runbooks/kampagnen-betrieb.md`](runbooks/kampagnen-betrieb.md)).

### Nachtrag am 2026-12-14

Was sich seit der Tabelle oben geändert hat. „Gelesen“ heißt: am 2026-12-14 zwischen 14:40 und 14:50 Uhr (Europe/Sarajevo) im System nachgesehen, nur lesend. Sonst gilt die genannte Datei.

| Baustein | Quelltext auf `main` | In n8n, Airtable, LiveKit, Cloudflare |
| --- | --- | --- |
| Workflows in n8n insgesamt | – | Gelesen: 17 Workflows „StepSales – …“ (ohne archivierte). Aktiv sind „Alert“, „Tagesbericht“, „Inbound“ und „Fehler-Stopp“; die übrigen 13 sind inaktiv, auch der Dispatcher |
| Kampagnen, Leitfäden, Aktionen (#209, #211) | unverändert | Gelesen: zwei Kampagnen, beide „Entwurf“; `Leitfäden` und `Aktionen` ohne Datensatz. Ohne Leitfaden im Status „Test“ oder „Aktiv“ wählt der neue Dispatcher niemanden (#211) |
| Zuordnung und Frist nach dem Abruf (#215) | PR #356: Alter der Anzeige und Frist nach dem Abruf je Lead-Regel getrennt | Feld `Lead-Regeln.Anrufbar Tage nach Abruf` am 2026-12-11 angelegt (PR #359). „Leads aus Firmen“ in n8n seit dem 2026-12-14 auf `main` `9962d09`, inaktiv, nicht ausgeführt (README, „Stand in n8n: Leads aus Firmen“) |
| Dispatcher (#212), Sicherheitsbefund N3 (#232) | PR #381 | In n8n am 2026-12-14 nur die Prüfung der LiveKit-Adresse im „Gate“ nachgezogen; der Hormon-Schalter fehlt dort weiter (README, „Sicherheitskorrekturen aus PR #381“) |
| Aktionen im Angebot (#213), Kampagne im Inbound (#214), Mail und Follow-up je Kampagne (#231) | unverändert | Nicht übernommen. Gelesen: „Agent-Tools“, „Inbound“ und „Follow-up-Sequenz“ sind in n8n zuletzt am 2026-12-08 geändert, „Mail senden“ am 2026-12-03, also vor den PRs #271, #273 und #296 |
| Berichte, Hinweise, Kosten und Budget je Kampagne (#223, #224, #233) | PR #319, #329, #340, #382 | „Tagesbericht“ am 2026-12-14 übernommen und veröffentlicht; erster Lauf nach Zeitplan am 2026-12-15, 07:30 Uhr (README, „Übernahme Tagesbericht“). Kosten und Budget bleiben ohne Zeile, solange die `Config`-Schlüssel `kosten_*` und `budget_*` fehlen. Der Dashboard-Teil von #233 ist nicht deployt |
| Leads in Prüfung (#288) | PR #293 (gemergt 2026-12-10) | Fünf Felder in Airtable angelegt; drei Automationen als Entwurf, ausgeschaltet ([`airtable/schema.md`](../airtable/schema.md)). Dashboard-Karte deployt am 2026-12-14; „Freigeben“ und „Ablehnen“ im Dashboard (PR #608) deployt am 2026-12-22, Kontrolle mit Test-Lead offen |
| Löschfrist und TheirStack-Felder (#257) | PR #297, #305, #379 | In n8n am 2026-12-14 auf den Stand von PR #379 gebracht; aktiv seit 2026-12-17 (#466) (README, „Stand in n8n: Löschfrist aus PR #379“) |
| Suchbegriffe: Vorschlag umsetzen (#205) | PR #309, #326 | Workflow am 2026-12-10 in n8n angelegt, inaktiv; der Vermerk vor dem Schreiben (PR #326) ist seit dem 2026-12-15 auch in n8n (README, „Vorschlag umsetzen“) |
| TheirStack: Start per Webhook und Zeitplan, Kostendeckel (#217); Webhook-Eingang und Import (#258); Filter in der Suche (#325) | PR #350, #349, #380 | Nur Quelltext. „Lead-Quellen (TheirStack)“ steht in n8n auf dem Stand vom 2026-12-10 (gelesen: zuletzt geändert 2026-12-10); „TheirStack-Eingang“ und „TheirStack-Import“ sind in n8n nicht angelegt |
| `lead-core`: Sperre bei mehreren passenden Leads (#357), öffentliche Arbeitgeber (#387), Ausbildung und Praktikum (#320) | PR #323, #378, #388 | #357 mit „Leads aus Firmen“ übernommen (`lead-core` `2026-12-14.2`); #387 (`2026-12-14.3`) ist nicht übernommen (README, „Samtgemeinde und Zweckverband sind öffentlich“) |
| Kampagnen-Import (#245) | PR #322 | In n8n angelegt (2026-12-24), inaktiv, bisher nur mit Testdaten gelaufen; Aufrufer in Voice Control nur Quelltext, nicht deployt |
| Voice Control: Seite „Berufsgruppen“ (#284), fünfter Schalter „Hormon-Modul“ (#360) | PR #346, #363 | Deployt am 2026-12-14 ([`runbooks/dashboard.md`](runbooks/dashboard.md)) |
| Hormon-Modul (#360, [ADR-0033](adr/0033-hormon-modul.md)) | PR #361 (Agent), #362 (Dispatcher, Inbound), #363 (Dashboard) | Agent deployt (2026-12-24), in „Dispatcher“ und „Inbound“ in n8n übernommen; Dashboard-Schalter deployt am 2026-12-14. `Config.hormones_enabled` = `true` seit 2026-12-14 (in Airtable gelesen, zuletzt 2026-12-24), wirkt erst im Telefonie-Betrieb. Inbetriebnahme: #367 |
| Session Tags (#327), Rechnungsanschrift im Prompt (#146) | PR #330, #343; PR #172 (gemergt 2026-12-14) | Deployt mit beiden Agents am 2026-12-24 ([`runbooks/deploy.md`](runbooks/deploy.md)) |

### Tickets

„Ticket“: Stand bei GitHub am 2026-12-14, 14:44 Uhr (Europe/Sarajevo). „PRs“: gemergt, wenn nichts anderes dasteht. Ein gemergter PR heißt Quelltext oder Doku auf `main`, nicht live.

| Issue | Owner | Inhalt | Ticket | PRs und was offen ist |
| --- | --- | --- | --- | --- |
| #207 | – | Epic Kampagnen-System | offen | – |
| #208 | Claude | ADR-0028 und ADR-0029 | geschlossen 2026-12-09 | #234 |
| #209 | Claude | Airtable: Tabellen und Verknüpfungen | geschlossen 2026-12-10 | #249, #265, #267 |
| #218 | Claude | `Config` vervollständigen | geschlossen 2026-12-10 | #248, #265, #272 |
| #210 | Claude | Agent: Basis-Prompt, Kampagne im Dispatch-Vertrag | geschlossen | #268, #276. Deployt am 2026-12-24 (#281) |
| #212 | Claude | Dispatcher: nur laufende Kampagnen | geschlossen 2026-12-14 | #269. In n8n übernommen am 2026-12-11, veröffentlicht seit 2026-12-23 |
| #215 | Claude | Zuordnung: ein Lead, eine Kampagne | offen | #270, #356, #359, #378, #384. „Leads aus Firmen“ in n8n seit 2026-12-14 auf `main` `9962d09` (inaktiv). Wechsel nach Priorität und Höchstalter der Anzeige (Entscheidungen Denis, 2026-12-22): Quelltext, noch nicht in n8n. Offen: Übernahme, Zuordnung des Bestands (Lauf erst, wenn Kampagne 1 „Aktiv“ ist), Annahmen in der README |
| #213 | Claude | Aktionen in Angebot, Mail und Rechnung | geschlossen 2026-12-10 | #271. In n8n übernommen (#281); Zeile in der Vorlage `offer_v1` |
| #214 | Claude | Inbound: Leitfaden über `lookup_caller` | offen | #273. Offen: Übernahme. Inbound-Szenarien KA06 und KA07 stehen seit #224 in `docs/testing/SCENARIOS.md`; gelaufen ist keines |
| #211 | Denis | Kampagne 1 befüllen: Leitfäden | geschlossen 2026-12-22 | drei Leitfäden (`standard`, `indeed`, `stepstone`) im Status „Test“ |
| #224 | Claude | Änderungsregeln und Szenarien für Kampagnen | offen | #382: Regeln je Status (`docs/kampagnen/STATUS-REGELN.md`), Szenarien KA01 bis KA08, Hinweis „Aktiv ohne Testlauf“ im Tagesbericht (in n8n seit 2026-12-14, `n8n/workflows/README.md`, „Übernahme Tagesbericht“). #619: Textversion, im Tagesbericht in n8n seit 2026-12-22. Offen: Textversion in Dispatcher und Inbound, Testläufe |
| #225 | Denis | Testläufe Kampagne 1 | offen, blockiert | – |
| #216 | Claude | Lead-Regeln als Parameter | geschlossen 2026-12-14 | #275, #405. Frische der Daten: entschieden am 2026-12-11, eigenes Feld „Anrufbar Tage nach Abruf“ (#356, #359) |
| #217 | Claude | Scraping-Steuerung | offen | #350 (TheirStack: Start per Webhook und Zeitplan, Kostendeckel je Regel; seit 2026-12-15 in n8n übernommen, inaktiv). Der Teil für Apify wird laut Kommentar vom 2026-12-10 nicht gebaut. Credential „StepSales Scraping Secret“ seit 2026-12-17 am Webhook-Node (#465). Offen: Werte der fünf `Config`-Schlüssel (seit 2026-12-15 als Entwurf angelegt, Preis je Credit leer; entscheidet Denis), Kostendeckel je Regel. Gruppen seit 2026-12-15 in n8n (#450) |
| #220 | Claude | Airtable-Interface „Kampagnen-Verwaltung“ | offen | #291 |
| #221 | Claude | Voice Control: vier Schalter | offen | #294. Schreib-Token gesetzt seit 2026-12-14, 21:05 Uhr. Fünfter Schalter (Hormon-Modul): #363, deployt 2026-12-14. #401 deployt seit 2026-12-14, 23:40 Uhr; #452, #455 und #458 deployt am 2026-12-15 |
| #222 | Claude | Voice Control: Seiten je Bereich | offen | #300, #321, deployt 2026-12-14; #455 deployt 2026-12-15 ([`runbooks/dashboard.md`](runbooks/dashboard.md), „Deploy-Verlauf“). Offen: Stichprobe der Zahlen am laufenden Dashboard, Zuordnung der Zahlungen (Denis) |
| #223 | Claude | Berichte und Alerts je Kampagne | geschlossen 2026-12-22 | #319, #329, #613. „Tagesbericht“ in n8n seit 2026-12-14 (#389), Kostendeckel-Meldung im „Alert“ seit 2026-12-22 |
| #226 | Claude | Airtable-API-Verbrauch | geschlossen 2026-12-22 | #303 (Zählung am Quelltext, Hochrechnung), Monatswert abgelesen. Keine automatische Warnung, stattdessen zweimal im Monat ablesen (Denis, 2026-12-22) |
| #227 | Claude | Runbook Kampagnen-Betrieb, Backup | offen | #308. Offen: Probe der Wiederherstellung mit Testdaten |
| #219 | Claude | Altbestand aufräumen: Pakete, `get_packages`, alte Workflows | geschlossen 2026-12-15 | Laut Kommentar vom 2026-12-10 drei Workflows in n8n archiviert. Rest (Pakete und `get_packages` entfernen): #440 |
| #228 | Claude | Doku nachziehen | geschlossen 2026-12-14 | #285, #317, #342, #375; dazu der PR mit dieser Fassung |
| #229 | Denis | Entscheidungen „später“ (Entscheidung 44) | geschlossen 2026-12-22 | #622 |
| #230 | Claude | Kampagne 2 (Reposting) | offen, blockiert | – |
| #231 | Claude | Mail-Vorlagen und Follow-up je Kampagne | offen | #296. Offen: Übernahme nach n8n, zwei Felder in Airtable, sieben Entscheidungen von Denis (Kommentar vom 2026-12-10) |
| #232 | Claude | Sicherheits- und Zugriffsprüfung | offen | #295, #354, #381 (N1, N3, N5, N6 im Repo), #383 (Runbook Rotation). N3 und N6 in n8n seit 2026-12-14 (#386). Stand der Befunde: [`SECURITY.md`](../SECURITY.md) |
| #233 | Claude | Kosten je Anruf und Budget-Alerts | offen | #340. Teil im „Tagesbericht“ in n8n seit 2026-12-14; Dashboard deployt seit 2026-12-14; Preise und Budgets in `Config` ohne Wert (Denis) |
| #243 | Claude | Rufnummern getrennt je Projekt | offen | – |
| #244 | Claude | Kampagnen-Aufnahme und Skill | geschlossen 2026-12-10 | #246 |
| #245 | Claude | Import aus der Aufnahme-Datei | offen | #322 (nur Quelltext, gemergt 2026-12-10). Workflow in n8n angelegt am 2026-12-24, inaktiv; Aufrufer in Voice Control nur Quelltext. Offen: deployen, aktivieren, TEST-Lauf. Feld `Kampagnen.Aufnahme-Datei` angelegt am 2026-12-22. Ablageort und Auslöser entschieden am 2026-12-22 |
| #281 | Claude | Kampagnen-Stand live nehmen | geschlossen 2026-12-24 | #285, #764 bis #769. Eval-Frage 4: #328; Testlauf mit Test-Lead: #495 |
| #283 | Claude | n8n gegen Quelltext abgleichen | geschlossen 2026-12-10 | #301, #333 |
| #284 | Claude | Voice Control: Abschnitt „Berufsgruppen“ | offen | #346, #403, deployt 2026-12-14 ([`runbooks/dashboard.md`](runbooks/dashboard.md), „Deploy-Verlauf“). Offen: Stichprobe gegen Airtable |
| #288 | Claude | Leads in Prüfung | offen | #293. `lead-core`-Teil in n8n seit 2026-12-14 („Leads aus Firmen“). #608 deployt am 2026-12-22. Offen: Kontrolle mit Test-Lead, Automationen in Airtable (laut `airtable/schema.md` ausgeschaltet) |
| #289 | Denis | ADR-0029 ergänzen | geschlossen 2026-12-10 | #290 |
| #204 | Claude | Berufsgruppen: erste Welle | offen | #206, #247. Offen: Stichprobe der neuen Begriffe |
| #205 | Claude | Suchbegriffe: Report, Vorschläge, Automatik | offen | #286, #292, #304, #309, #324, #326, #341. Offen: #326 nach n8n übernehmen, Schreibtest, Monatslauf (Schritt 5) |
| #250 | – | Epic TheirStack | offen | – |
| #251 | Claude | ADR-0030 | geschlossen 2026-12-10 | #262 |
| #252 | Claude | Airtable: Felder und Auswahlwerte für TheirStack | geschlossen 2026-12-15 | #264, #351 |
| #253 | Claude | `lead-core`: Adapter für TheirStack | geschlossen 2026-12-10 | #259 |
| #254 | Claude | Workflow „Lead-Quellen (TheirStack)“ | geschlossen 2026-12-22 | #277, #278, #287; zweiter Schreiblauf ohne Dublette am 2026-12-18 |
| #255 | Denis | TheirStack-Zugangsdaten in n8n | geschlossen 2026-12-10 | – |
| #256 | Claude | Grundbestand laden | geschlossen 2026-12-10 | #307 |
| #257 | Claude | Löschfrist und Art. 14 für die neuen Felder | geschlossen 2026-12-15 | #297, #305, #379; in n8n seit 2026-12-14 (#390), inaktiv. Test und Probelauf belegt (Ausführung `175534` vom 2026-12-15, PR #437) |
| #258 | Claude | Später: Webhook und Überwachung | offen | #349 (nur Quelltext). Offen: Anlegen in n8n, Credential, vier `Config`-Schlüssel |
| #260 | Claude | TheirStack-Skills ins Repo | geschlossen 2026-12-10 | #261 |
| #279 | Claude | Ansprechpartner und Größe aus dem Anzeigentext | geschlossen 2026-12-10 | #280 |
| #299 | Claude | Fehler in `lead-core` (Firmen-Schlüssel, Spracherkennung) | geschlossen 2026-12-10 | #318, #339 |
| #306 | Denis | TheirStack-Import: E-Mail aus dem Text, Sammelportale | offen | #344. Punkte 1 und 2 entschieden (2026-12-10, 21:47 Uhr) und als Quelltext gebaut; in „Leads aus Firmen“ seit dem 2026-12-14 in n8n. Punkt 3 (Original-Adresse, Entscheidung 2026-12-22): Quelltext mit Schalter, Feld in Airtable noch nicht angelegt; Punkt 4: kein Feld (2026-12-15). Offen: Übernahme in „Lead-Quellen (TheirStack)“ und „TheirStack-Import“, Feld und Schalter |
| #235 | – | Epic Dokumentation, Abnahme, Pakete für AI-Agents | offen | – |
| #236 | Claude | Technische Dokumentation | offen | #298. Nachzug auf den Stand vom 2026-12-14 in eigenem PR |
| #237 | Claude | Handbuch für Nutzer | offen | #338. Offen: Probe durch eine Person, die das System nicht kennt; Sprachen und Freigabe der Texte (Denis) |
| #238 | Denis | Abnahme und Abzeichnung | offen | – |
| #239 | Claude | Plan für die Pakete | geschlossen 2026-12-14 | #302. Entscheidung Denis, 2026-12-14: vorerst nur das Claude-Plugin (#240); #241 und #242 zurückgestellt |
| #240 | Claude | Claude-Plugin | geschlossen 2026-12-14 | #263, #266 (Version 0.1.0), #400 (Version 0.1.1) |
| #241, #242 | Claude | ChatGPT-Paket, Hermes-Paket | offen, blockiert | – |
| #315 | Claude | Doku nachziehen: `dashboard/README.md`, `docs/testing/README.md`, `deploy.md` | offen | #332. Offen: Stand in LiveKit und Cloudflare lesen |
| #201 | Adel | Dispatcher: nächsten Anruf sofort nach Gesprächsende starten | geschlossen 2026-12-09 | #202, #203 |
| #282 | Adel | Fehler: Rückfall in „LiveKit-Ereignisse“ kann ein Ergebnis überschreiben | geschlossen 2026-12-10 | #316. Am selben Tag nach n8n übernommen, Workflow inaktiv (README, zweiter Abgleich) |
| #310 | Claude | Cognee Cloud als Wissensindex testen | offen | #353 (ADR-0032, Prüfablauf). Offen: Abnahme in Cognee und Ergebnis |
| #311 | – | Epic Gesprächsqualität messbar machen (#312 Denis, geschlossen 2026-12-14; #313, #314) | offen | #314: PR #331 ist offen (Entwurf) |
| #327 | Claude | Session Tags im Agent | offen (wieder geöffnet 2026-12-15) | #330, #343. Deployt am 2026-12-21; Tags im Session-Bericht und in Evals geprüft am 2026-12-22, nicht in der Session-Liste ([05 Agent](technik/05-agent.md#session-tags)). Offen: B01 als Rauchtest |
| #328 | Claude | Eval „Pflichtregeln v1“ in LiveKit | offen | #347 (`docs/testing/EVALS.md`) |
| #320 | Claude | TheirStack-Adapter: Stichprobe zum Portal | geschlossen 2026-12-14 | #323, #385 |
| #325 | Claude | TheirStack-Suche: Ausbildung, Praktikum und ähnliche ausschließen | offen | #380 (seit 2026-12-15 in n8n übernommen, inaktiv). Offen: Zählung bei TheirStack |
| #334, #335 | Claude, Denis | Gruppen aus n8n im Quelltext; Credential-Namen angleichen | geschlossen 2026-12-14 (#334) und 2026-12-15 (#335) | #345, #352 |
| #336, #337 | Claude, Denis | Hinweistext im Ergebnisabgleich; archivierte Stichproben-Workflows | geschlossen 2026-12-11 | #348, #355 |
| #357, #358 | Claude | `lead-core`: Sperre bleibt bei mehreren passenden Leads | geschlossen 2026-12-14 | #378, #384 (in n8n seit 2026-12-14) |
| #387 | Claude | `lead-core`: Samtgemeinde und Zweckverband als öffentliche Arbeitgeber | geschlossen 2026-12-14 | #388. In n8n nicht übernommen |
| #360 | Claude | Hormon-Modul für die Agentin (ADR-0033) | geschlossen 2026-12-14 | #361, #362, #363, #365, #366, #376. `Config.hormones_enabled` = `true` seit 2026-12-14; Agent nicht deployt, nicht in n8n; Dashboard-Schalter deployt. Inbetriebnahme: #367 |
| #367 | Denis | Hormon-Modul in Betrieb nehmen | geschlossen 2026-12-24 | #368. H01 bis H06 entfallen vor dem Pilot (Denis, 2026-12-24); Wortlaut der Lage-Hinweise offen in #180 |
| #364 | Claude | Voice Control: Rücknahme nach Protokollfehler | offen | PR #377 ist offen (Entwurf, Entscheidung Denis) |
| #369 | Claude | Epic Gemini 3.8 Live (#370 und #373 Denis; #371, #372, #374) | geschlossen 2026-12-15 (nicht geplant) | Feature für später, verschoben nach [Discussion #459](https://github.com/dsactivi-2/StepSales_v2/discussions/459) |
| #551, #589 | Claude | SDK-Updates: `livekit-agents` 1.8.13 → 1.9.6 und `openai` 3.59.0 → 3.74.1 | geschlossen 2026-12-21 (**nach dem Deploy**) | Entscheidung Denis, 2026-12-21: die SDKs werden aktualisiert, aber **erst nach dem Deploy**. Beide Issues geschlossen, der Inhalt steht in [Discussion #590](https://github.com/dsactivi-2/StepSales_v2/discussions/590) (Labels `nach Deploy` + `Futures`); **#552 wartet darauf**. Aufwand geschätzt: LiveKit **≈ 12–16 h Agent + 4–5 h Mensch** (1.9.0 erzwingt den AMD-Umbau), OpenAI **≈ 1,5 h** und unabhängig davon. **Bis dahin läuft der gepinnte Stand 1.8.13 / 3.59.0** — deployt am 2026-12-21. |

### Offen bei Denis

- #211: Wortlaut der Leitfäden für Kampagne 1. Ohne Leitfaden im Status „Test“ oder „Aktiv“ wählt der neue Dispatcher niemanden.
- #112 und #281: Ausgangswert B01 bis B06 vor dem Deploy; danach je Schritt ein eigenes „bestätige“.
- #227: Probe der Wiederherstellung (Weg C1 oder C2) und die Fragen in den zwei Runbooks. #232: Befunde der Sicherheitsprüfung.
- #367: Hormon-Modul (#360) in Betrieb nehmen. Sechs Schritte, jeder mit eigenem „bestätige“ von Denis oder Adel; der Agent-Deploy ist erfolgt (#281). Geschlossen am 2026-12-24: H01 bis H06 sind vor dem Pilot keine Pflicht (Denis). Offen in #180: Denis gibt den Wortlaut der Lage-Hinweise frei (ADR-0033).
- #231: sieben Entscheidungen zu Follow-ups und Aktionen, darunter: Follow-up nach dem Ende der Aktion, abgeschaltete Aktion, Wert von `{{aktion_prozent}}`. #222: Zählt eine Zahlung über ihr Angebot zur Kampagne?

Die Liste „Offene Punkte“ unten ist älter als dieser Abschnitt. Was davon am 2026-12-10 überholt ist, steht an ihrem Ende.

## Offene Punkte

00. **Lead-Pilot (#36, [ADR-0014](adr/0014-lead-pilot-quellen-und-berufsfilter.md)):** Quellen stellenanzeigen.de (Haupt) + StepStone (Ergänzung) über Apify (HTTP Request), bundesweit, Lead = KMU 10–249 + Telefon (Name optional), Berufsfilter aus Indeed Hiring Lab. Suchbegriffe freigegeben (2026-11-27); erste Welle der Erweiterung freigegeben (2026-12-09, #204: Bau gewerblich, Zahnmedizin, Instandhaltung und Service, Garten- und Landschaftsbau; Firmengröße 10–249 bleibt auch für Praxen); Berufsliste am 2026-12-15 geändert (#204: fünf Gruppen gestrichen, sieben aufgenommen, 46 Begriffe; nur Quelltext und Airtable, nicht n8n). Monatliche Neubewertung mit Freigabe und automatischer Anpassung: #205, [ADR-0031](adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md) (Vorschläge als Zeilen in Airtable, Freigabe in Airtable, Angenommenes geht in `Lead-Regeln.Suchbegriffe`; Abschnitt im Dashboard nur als Anzeige, #284; Entscheidungen Owner 2026-12-09 und 2026-12-10). Der Workflow „Vorschlag umsetzen“ liegt seit 2026-12-10 als Quelltext vor und ist seit demselben Tag in n8n angelegt (`jfw9JJvg2hwUOhOq`, inaktiv, nicht veröffentlicht, Standard Probelauf; drei `Config`-Schlüssel in Airtable). Offen: Übernahme der 38 Begriffe nach n8n, Stichprobe der neuen Begriffe, Kostendeckel in `config/sources.json`, Apify-Plan (Owner erhöht kurz vor Start), n8n-Credential, danach Pakete und Portale (#8).
000. **Neu aus #26/#28 (Deploy Web-Test):** Der LiveKit-Plan erlaubt nur 1 Agent (`1/1`). Das Deployment läuft jetzt als GPT-Live. Für A/B parallel muss der Plan erhöht werden ([Runbook](runbooks/deploy.md)). **Das Inference-Guthaben ist aufgebraucht** (429): ohne Plan-Upgrade oder neuen Abrechnungszyklus gibt es keine Gespräche. Gelöst in #28: E-Mail wird zurückgelesen, Abschluss mit nächstem Schritt, DNC-Sicherung im Code, automatisches Auflegen, KI-Offenlegung beim Anstoß durch den Code. Offen: Soll eine zugesagte Rückmeldung nach einem Angebot als Zweittermin (`schedule_second_call`) eingetragen werden oder reicht die Follow-up-Sequenz in n8n?

00. **Neu aus Stufe 3:** n8n-Credentials anlegen (StepSales Airtable/Gmail/Google Calendar/Tools Secret/LiveKit) – n8n hat beim Anlegen Lina-Credentials zugewiesen, die vor der Aktivierung ersetzt werden müssen. `Config.livekit_api_key` und `mail_signatur` eintragen. Airtable-Plan prüfen (Monatskontingent API-Aufrufe). Feiertage als `Config.sperrtage`? Feld für `current_channels`?

0. **Neu aus Stufe 2:** Mailbox – Nachricht hinterlassen oder auflegen (aktuell: auflegen, ADR-0011)? LiveKit-Projekt mit EU-Datenregion angelegt (nicht nachträglich änderbar)? Deploy-Region `eu-central`?

1. Mail: Standard-Dienst und Absender-Adresse für den Start (austauschbar, ADR-0010) – Issue #1
2. Kalender: Standard (z. B. Google Calendar) und Default Mensch/Agent – Issue #2
3. Langfuse: Löschfrist und Zugriffsrechte für Transkripte – Issue #4
4. Paketinhalte – Issue #8 (bis dahin Platzhalter, keine echten Anrufe)
5. Berliner Rufnummer / sipgate-CLI – Issue #9

**Stand 2026-12-10 zu dieser Liste:** Die Punkte oben stammen aus den Stufen 2 bis 4 und sind zum Teil überholt. Offene Entscheidungen zum Kampagnen-System stehen im Abschnitt „Kampagnen-System“. Belege:

- Punkt 000: Laut [`runbooks/deploy.md`](runbooks/deploy.md) erlaubt der Ship-Plan zwei produktive Agents; beide Plätze sind belegt (Outbound und Inbound). Zum Inference-Guthaben nennt das Runbook nur den Stand vom 2026-11-26.
- Punkt 00 aus Stufe 3: Laut [`n8n/workflows/README.md`](../n8n/workflows/README.md) nutzen seit dem 2026-12-08 alle StepSales-Workflows „StepSales Airtable“; `Config.livekit_api_key` ist seit dem 2026-12-07 gesetzt, `mail_signatur` seit #66. Die Base liegt seit dem 2026-12-06 im Team-Tarif; den Verbrauch rechnet [`runbooks/airtable-api-verbrauch.md`](runbooks/airtable-api-verbrauch.md) hoch (#226).
- Punkte 1 und 2: #1 und #2 sind seit dem 2026-11-25 geschlossen. Punkt 3: #4 ist offen. Punkt 4: #8 ist geschlossen und durch #136 ersetzt. Punkt 5: #9 ist seit dem 2026-12-05 geschlossen.
