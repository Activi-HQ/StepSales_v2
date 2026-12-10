# StepSales v2 – Bauplan

Stand: 2026-11-26 · Status: **Stufe 1–2 fertig, Stufe 3 im Review (n8n-Workflows, inaktiv)**

## Ziel

Zwei deutschsprachige Outbound-Telesales-Voice-Agents auf LiveKit Cloud, die Multiposting-Pakete an Firmen mit frischen Stellenanzeigen verkaufen (Aufgabe: `docs/agent-pack/00–07`). Beide Agents haben dieselbe Aufgabe, dieselben Tools und denselben Lead-Pool; nur das Sprachmodell unterscheidet sich (A/B-Vergleich).

| Agent | Modell | LiveKit-Agent-Name |
| --- | --- | --- |
| A | OpenAI `gpt-live-1` (Vollduplex) | `stepsales-gptlive` |
| B | Google `gemini-3.8-live` | `stepsales-gemini` |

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

### Pakete leicht änderbar (Entscheidung 5)

- Tabelle `Pakete` in Airtable: `paket_id`, `name`, `leistungen` (Kurztext für den Agenten), `portale`, `laufzeit_tage`, `listenpreis_eur_netto`, `max_rabatt_prozent`, `empfehlen_wenn`, `aktiv`.
- Der Agent lädt beim Gesprächsstart nur aktive Pakete über das Tool `get_packages` und nennt nichts, was dort nicht steht.
- Endpreis und Rabattgrenze rechnet **n8n**, nie der Agent. Änderung in Airtable wirkt beim nächsten Anruf, ohne Deploy.

### Agent-Tools (über einen n8n-Webhook, Auth per Secret-Header)

Verbindlicher Vertrag mit allen Argumenten: [docs/contracts/tools-webhook.md](contracts/tools-webhook.md). n8n-Umsetzung: [n8n/workflows/README.md](../n8n/workflows/README.md).
Anrufstart durch n8n: [docs/contracts/dispatch-metadata.md](contracts/dispatch-metadata.md).

| Tool | Zweck | Schreibt in |
| --- | --- | --- |
| `get_packages` | Aktive Pakete + Preise laden | – |
| `qualify_lead` | Qualifizierung + Score | Leads |
| `create_offer` | Angebot, Rabatt ≤ Paketgrenze, Preis serverseitig | Angebote |
| `send_followup` | Angebot/Recap/Material per Mail (E-Mail vorher bestätigt) | Follow-ups |
| `schedule_second_call` | Zweittermin | Termine |
| `save_billing_address` | Im Gespräch bestätigte Rechnungsanschrift speichern (ADR-0025) | Leads |
| `send_payment_link` | Stripe-Rechnung erzeugen, Stripe verschickt sie (ADR-0024); nur mit Rechnungsanschrift; solange `Config.payment_enabled` aus ist: `payment_not_enabled` | Zahlungen, Follow-ups |
| `kanaele_empfehlen` | Bis zu 3 Kanäle aus dem Katalog, Preis serverseitig (#136; aus, solange `Config.aufschlag_prozent` leer) | – |
| `log_call_outcome` | Pflicht am Gesprächsende (sonst technischer Fallback durch Code) | Anrufe |
| `end_call` | Auflegen (LiveKit EndCallTool, kein Webhook) | – |

**Bewusst kein Agent-Tool:** `mark_payment_received`. Den Status „bezahlt“ setzt nur der Stripe-Webhook.

### Gesprächs- und Sicherheitsregeln

- Eröffnung nennt StepSales, den Grund des Anrufs und dass ein KI-Assistent spricht (EU AI Act Art. 50).
- Eine Frage pro Turn, kurze Sätze, nie Rabatt als Einstieg, immer ein konkreter nächster Schritt (`docs/agent-pack/01, 07`).
- Bei „kein Interesse“ / „nicht mehr anrufen“: höflich beenden, Lead auf DNC.
- Harte Grenzen: max. Gesprächsdauer, Anrufzeiten Mo–Fr in Berliner Zeit, max. Versuche je Lead, Kill-Switch `dial_enabled` in Config.

### Airtable-Base „StepSales“ (Entwurf)

`Leads` · `Pakete` · `Anrufe` · `Angebote` · `Zahlungen` · `Follow-ups` · `Termine` · `Config`.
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

## Lead-Intelligence (ADR-0015)

Stand 2026-11-30: Design in `docs/lead-intelligence/`. Airtable-Tabellen Firmen, Stellenanzeigen, Quell-Läufe und neue Leads-/Anrufe-Felder sind angelegt (leer, von keinem Workflow genutzt). Backlog T1–T12 in `docs/lead-intelligence/IMPLEMENTATION_PLAN.md`.

Stand 2026-12-10: TheirStack kommt als zweiter Lieferant neben Apify dazu ([ADR-0030](adr/0030-theirstack-als-lieferant.md)). Die Quelle einer Anzeige bleibt das Portal; TheirStack steht nur intern als Lieferant. Tickets: Epic #250 mit #251 (ADR), #252 (Airtable), #253 (`lead-core`), #254 (Abruf-Workflow), #255 (Zugang in n8n, Denis), #256 (Grundbestand laden), #257 (Löschfrist und Art. 14), #258 (später: Webhook und Überwachung), #260 (Skills im Repo). In n8n und TheirStack ist noch nichts angelegt; in Airtable gibt es seit 2026-12-10 vier leere Felder für den Datensatz-Anhang und `hiring_team`.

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

| Kürzel | Issue | Owner | Inhalt |
| --- | --- | --- | --- |
| C1 | #58 | Claude | No-Answer-Regel. Seit 2026-12-02 in n8n übernommen, inaktiv (#106) |
| C2 | #59 | Claude | Dispatcher: sofort nachfüllen, Leitungszahl mit Obergrenze. Quelltext und Tests im Repo (2026-12-01); seit 2026-12-02 in n8n übernommen, Feld `Leads.Reservierung` angelegt, alles inaktiv (#106). Offen: die vier Prüfungen aus ADR-0020 vor der Aktivierung |
| C3 | #60 | Claude | Rückruf absichern. Seit 2026-12-02 in n8n übernommen, inaktiv (#106) |
| C4 | #61 | Claude | Airtable: Abfrageliste, Fehler-Log, Status „inaktiv“ |
| C5 | #20 | Claude | Stripe: Rechnung, Sofortzahlung, Webhook, Abgleich |
| C6 | #62 | Claude | Ablauf nach Zahlung |
| C7 | #63 | Claude | Dashboard Stufe 1 (`dashboard/`, läuft seit 2026-12-01 auf `vc.activi.io`) |
| C8 | #64 | Claude | Alerts und Fehler-Log |
| C9 | #65 | Claude | Inbound-Workflow als Quelldatei ins Repo |
| C10 | #66 | Claude | Mail-Vorlagen und Rechnungstext |
| C11 | #67 | Claude | Dashboard Stufe 2 |
| A1 | #68 | Adel | Agent-Prompt je Lead-Quelle, Markennennung |
| A2 | #69 | Adel | Inbound-Agent |
| A3 | #18 | Adel | SIP-Trunk |
| A4 | #19 | Adel | Deploy beider Agents, Runbooks |
| A5 | #40, #41 | Adel | CI, LiveKit-Docs-MCP |
| D1 | #70 | Denis | USt-IdNr. und Rechnungsangaben. Geliefert 2026-12-04: Steuernummer statt USt-IdNr. (Entscheidung 31). Geschlossen 2026-12-05 |
| – | #134 | Claude | Rechnung: A4, Steuernummer in der Fußzeile, Nummernkreis SA |
| – | #138 | Claude | Mail `payment_link_v1` als Rechnung benennen; Zahlungsarten und Stripe-Entscheidungen vom 2026-12-05 |
| D2 | #20 | Denis | Stripe-Zugang bzw. Test-Schlüssel in n8n-Credentials |
| D3 | #71 | Denis | Telegram-Bot |
| D4 | #9 | Denis | Berliner Rufnummer, sipgate |
| D5 | #8 | Denis | Paketinhalte |
| D6 | #72 | Denis | Inhalte der Abfrageliste |
| D7 | #73 | Denis | Offene Vorschläge entscheiden |
| D8 | #4 | Denis | Langfuse, DSGVO |
| D9 | #21 | Denis | Freigaben und Pilot |
| D10 | #112 | Denis | Testläufe Phase 1: Tester und Coach einrichten, Ausgangswert B01 bis B06 (Sammel-Issue, [`docs/testing/`](testing/README.md)) |

Reihenfolge: #58, #59, #60, #61, #65, #66, #68 und #40 brauchen keine Zulieferung. #63 und #64 folgen auf #61. #20 und #62 warten auf #70 und den Stripe-Zugang. Echte Anrufe sind erst nach #9, #18 und #19 möglich.

### Befunde aus dem Abgleich

- `n8n/workflows/src/agent-tools.ts` ist hinter der in n8n gespeicherten Version zurück (Wiederwahl-Logik fehlt im Repo, siehe [ADR-0016](adr/0016-wiederwahl-bei-nichterreichen.md) und #58).
- Für „StepSales – Inbound“ gibt es in `n8n/workflows/src/` keine Quelldatei (#65).
- Die Lead-Quelle wird als `quelle_portal` an den Agenten übergeben; ob der Prompt sie nutzt, ist nicht verifiziert (#68).
- Nicht geprüft am 2026-12-01: Deploy-Stand in LiveKit Cloud, Inhalt der Tabelle `Config`, n8n-Ausführungen.

## Offene Punkte

00. **Lead-Pilot (#36, [ADR-0014](adr/0014-lead-pilot-quellen-und-berufsfilter.md)):** Quellen stellenanzeigen.de (Haupt) + StepStone (Ergänzung) über Apify (HTTP Request), bundesweit, Lead = KMU 10–249 + Telefon (Name optional), Berufsfilter aus Indeed Hiring Lab. Suchbegriffe freigegeben (2026-11-27); erste Welle der Erweiterung freigegeben (2026-12-09, #204: Bau gewerblich, Zahnmedizin, Instandhaltung und Service, Garten- und Landschaftsbau; Firmengröße 10–249 bleibt auch für Praxen). Monatliche Neubewertung mit Freigabe und automatischer Anpassung: #205, [ADR-0031](adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md) (Vorschläge als Zeilen in Airtable, Freigabe in Airtable, Angenommenes geht in `Lead-Regeln.Suchbegriffe`; Abschnitt im Dashboard nur als Anzeige, #284; Entscheidungen Owner 2026-12-09 und 2026-12-10). Der Workflow „Vorschlag umsetzen“ liegt seit 2026-12-10 als Quelltext vor (inaktiv gedacht, nicht in n8n, Standard Probelauf). Offen: Übernahme der 38 Begriffe nach n8n, Stichprobe der neuen Begriffe, Kostendeckel in `config/sources.json`, Apify-Plan (Owner erhöht kurz vor Start), n8n-Credential, danach Pakete und Portale (#8).
000. **Neu aus #26/#28 (Deploy Web-Test):** Der LiveKit-Plan erlaubt nur 1 Agent (`1/1`). Das Deployment läuft jetzt als GPT-Live. Für A/B parallel muss der Plan erhöht werden ([Runbook](runbooks/deploy.md)). **Das Inference-Guthaben ist aufgebraucht** (429): ohne Plan-Upgrade oder neuen Abrechnungszyklus gibt es keine Gespräche. Gelöst in #28: E-Mail wird zurückgelesen, Abschluss mit nächstem Schritt, DNC-Sicherung im Code, automatisches Auflegen, KI-Offenlegung beim Anstoß durch den Code. Offen: Soll eine zugesagte Rückmeldung nach einem Angebot als Zweittermin (`schedule_second_call`) eingetragen werden oder reicht die Follow-up-Sequenz in n8n?

00. **Neu aus Stufe 3:** n8n-Credentials anlegen (StepSales Airtable/Gmail/Google Calendar/Tools Secret/LiveKit) – n8n hat beim Anlegen Lina-Credentials zugewiesen, die vor der Aktivierung ersetzt werden müssen. `Config.livekit_api_key` und `mail_signatur` eintragen. Airtable-Plan prüfen (Monatskontingent API-Aufrufe). Feiertage als `Config.sperrtage`? Feld für `current_channels`?

0. **Neu aus Stufe 2:** Mailbox – Nachricht hinterlassen oder auflegen (aktuell: auflegen, ADR-0011)? LiveKit-Projekt mit EU-Datenregion angelegt (nicht nachträglich änderbar)? Deploy-Region `eu-central`?

1. Mail: Standard-Dienst und Absender-Adresse für den Start (austauschbar, ADR-0010) – Issue #1
2. Kalender: Standard (z. B. Google Calendar) und Default Mensch/Agent – Issue #2
3. Langfuse: Löschfrist und Zugriffsrechte für Transkripte – Issue #4
4. Paketinhalte – Issue #8 (bis dahin Platzhalter, keine echten Anrufe)
5. Berliner Rufnummer / sipgate-CLI – Issue #9
