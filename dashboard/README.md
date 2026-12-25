# Dashboard „Kommandozentrale“ (Voice Control)

Gemeinsame Sicht für Denis und Adel auf den Betrieb, mit fünf Schaltern. „Voice Control“ ist der Name des Dashboards, keine Sprachsteuerung ([ADR-0029](../docs/adr/0029-verwaltung-airtable-interface-und-voice-control.md)). Gebaut in drei Stufen ([ADR-0019](../docs/adr/0019-monitoring-dashboard-und-alerts.md)):

| Stufe | Inhalt | Quelltext | Issue |
| --- | --- | --- | --- |
| 1 | Auswertung aus Airtable, nur lesend (Abschnitt „Was es zeigt“) | `src/summary.ts`, `src/airtable.ts` | #63 |
| 2 | Karte „Systeme live“: Live-Zustand aus LiveKit, n8n, Apify und Stripe, nur lesend | `src/live.ts`, Adresse `/api/live` | #67 |
| 3 | Karte „Steuerung“: fünf Schalter, die in Airtable schreiben, mit eigenem Schreib-Token | `src/control.ts`, Adressen `/api/control`, `/api/control/options` | #221 |

Dazu kommen die Seiten je Bereich (#222, Abschnitt „Seiten“). Betrieb, Secrets und Kontrolle aller Stufen stehen im Runbook [`docs/runbooks/dashboard.md`](../docs/runbooks/dashboard.md); dieses README beschreibt den Quelltext.

- **Neuester Deploy:** 2026-12-22, 16:21 Uhr, von `main` `1e114a0`, Version `182ccb7f-e3e3-42d2-aee4-f24e9ad6e164` (#524, #288; Runbook, „Deploy-Verlauf“).
- **Stand davor (2026-12-17, 09:43 Uhr, in Cloudflare gelesen mit `wrangler deployments status`):** Läuft auf `https://vc.activi.io` hinter Cloudflare Access (erster Deploy 2026-12-01, 22:51 CET, Runbook). Aktiv ist zu 100 % Version `32bc8980-c99e-4936-a455-a6eab71063ca`, deployt am 2026-12-16, 14:10 Uhr, von `main` `40d0dea`: Stufen 1 bis 3, die Seiten je Bereich (#222, #284) und die Seite „Gespräche“ (#483), fünf Schalter (#360), Rückmeldung und Sperre der Schalter (#401, #452, #458), Link der Karte „Leads in Prüfung“ zum Airtable-Interface (#402). `AIRTABLE_WRITE_TOKEN` ist seit dem 2026-12-14, 21:05 Uhr gesetzt (Name am 2026-12-17 mit `wrangler secret list` gelesen); die Karte „Steuerung“ ist damit nicht mehr auf Anzeige beschränkt. Laut Runbook nicht geprüft: die Rechte des Tokens und ob ein Schalten klappt. Verlauf und Rücknahme: [`docs/runbooks/dashboard.md`](../docs/runbooks/dashboard.md), „Deploy-Verlauf“.
- **Laufzeit:** Cloudflare Worker mit statischen Dateien. Der Worker läuft vor jeder Datei (`run_worker_first`).
- **Zugang:** Cloudflare Access (Einmal-Code per E-Mail) davor; der Worker prüft das Access-Token zusätzlich selbst und lässt nur Adressen aus `ALLOWED_EMAILS` durch.

## Was es zeigt

| Bereich | Inhalt | Quelle in Airtable |
| --- | --- | --- |
| Wählbetrieb laut Config | Kill-Switch, Anrufzeit, Sperrtag, Takt des Dispatchers (Mo–Fr 8–18 Uhr, Europe/Berlin; #524), Testbetrieb mit Gründen | `Config`, `Kanäle` (anbietbarer Kanal, #219) |
| Leitungen | wirksame Zahl, belegt, frei; Hinweis, wenn der Wunsch über der Obergrenze liegt | `Config.max_parallel_calls`, `Config.max_parallel_hard_limit`, `Leads.Reserviert bis` |
| Anrufe | heute und letzte 7 Tage, Ergebnisse, Quote „abgehoben“, Quote „fehlgeschlagen“, Anrufe ohne Ergebnis | `Anrufe` |
| Warteliste | jetzt wählbar, später geplant, Rückrufe fällig, überfällig, geplant, Rückruf bei gesperrtem Lead, Zweittermine. „Jetzt wählbar“ zählt seit #524 wie der Dispatcher auch Tageslimit, Pflichtangaben der Kampagne und doppelte Nummern, seit #787 auch die Firmensperre aus gesperrten Leads (siehe „Spiegel des Dispatchers“) | `Leads`, `Kampagnen`, `Anrufe` |
| Leads in Prüfung (#288) | Leads mit `Eligibility Status` = `needs_review`: Zahl, Firma, Grund in Klartext, `Geprüft am`, mit Link zum Datensatz. Knöpfe „Freigeben“ und „Ablehnen“ (Abschnitt „Leads in Prüfung entscheiden“); die Karte verlinkt außerdem auf das Airtable-Interface, Seite „Leads in Prüfung“ (`INTERFACE_PAGES.review` in `src/airtable.ts`) | `Leads` |
| Vorschläge zu den Suchbegriffen (#284) | Zahl der offenen Vorschläge (`Status` = `vorgeschlagen`) mit dem Stand der Zahl und einem Link zur Seite „Berufsgruppen“. Nur Anzeige, kein Knopf; die Karte bleibt aus, solange keine Zahl gelesen werden konnte. Eigene Adresse `/api/jobgroups/open` | `Suchbegriff-Vorschläge` |
| Prüfliste | gesperrte Leads mit Fehlernotiz, mit Link zum Datensatz | `Leads` |
| Angebote, Zahlungen, nach der Zahlung | Anzahl je Status, offene Summen, Fristen, Abweichungen | `Angebote`, `Zahlungen`, `Leads.Status` |
| Leads nach Status | Verteilung | `Leads` |
| Fehler-Log | offene Einträge | `Fehler-Log` |
| Gesprächsqualität (#313, deployt am 2026-12-24) | Kachel „Gesprächsqualität“: letzte 7 Tage, getrennt nach ausgehend (alles außer `stepsales-inbound`) und eingehend, je Rolle Anzahl Anrufe (mit Daten), Median der Anruf-Mediane und größtes Anruf-Maximum der Antwortzeit in ms, Summe der Messwerte, Antworten der Agentin, Überlappungen, Tool-Fehler, Tool-Ausfälle. Ohne Messwert steht „–“, nie 0. Die Session-ID wird gelesen, aber nie ausgeliefert. Quelle `/api/quality` (eigene Abfrage von `Anrufe` mit den acht Qualitätsfeldern, eine zusätzliche Airtable-Anfrage je 60-Sekunden-Stand, nur wenn die Übersicht offen ist); fehlen die Felder in Airtable oder scheitert die Abfrage ohne früheren Stand, bleibt die Kachel aus, die Übersicht bleibt unberührt; ein früherer Stand bleibt mit Veraltet-Hinweis und Zeitangabe sichtbar. Median aus Anruf-Medianen, Maximum aus Anruf-Maxima; die Messwerte werden summiert | `Anrufe`: `LiveKit Session-ID`, `Antwortzeit Median ms`, `Antwortzeit Max ms`, `Antwortzeit Messwerte`, `Antworten Agentin`, `Überlappungen`, `Tool-Fehler`, `Tool-Ausfälle` (Vorschlag, in Airtable noch nicht angelegt) |

Der Filter „Alle / Echtdaten / Testdaten“ gilt für alles außer den Leitungen; die sind eine gemeinsame Ressource.

## Seiten (Issue #222, ADR-0029)

Stand 2026-12-17: deployt mit Version `32bc8980` vom 2026-12-16, 14:10 Uhr, von `main` `40d0dea` (siehe Runbook, „Deploy-Verlauf“). Nach der Anmeldung geprüft ist laut Runbook die Seite „Gespräche“ (2026-12-16); für die übrigen Seiten ist dort keine Kontrolle nach der Anmeldung eingetragen.

Die Navigation oben wechselt zwischen sechs Seiten (`PAGES` in `public/pages.js`; die sechste, „Berufsgruppen“, kam mit #284 dazu). Die Adresse merkt sich die Seite (`#campaigns`, `#leads`, `#scraping`, `#alerts`, `#jobgroups`; ohne Angabe die Übersicht). Alle Seiten lesen nur; es gibt keine Schalter. Filter, Sprache und Design gelten auf jeder Seite.

| Seite | Inhalt | Quelle in Airtable | Adresse im Worker |
| --- | --- | --- | --- |
| Übersicht | wie bisher (Tabelle oben) | wie bisher | `/api/summary`, `/api/live` |
| Kampagnen | je Kampagne: Zustand, Zeitraum, Leads, Anrufe, Abgehoben, Angebote, Zahlungen; dazu Anrufe heute gegen das Tageslimit, Anteil Leitungen, offene Angebote und Zahlungen mit Summen, Aktionen. Eine Zeile „Ohne Kampagne“ zeigt den Rest | `Kampagnen`, `Leads`, `Anrufe`, `Angebote`, `Zahlungen`, `Aktionen` | `/api/campaigns` |
| Leads | Suche nach Firma, Auswahl nach Status und Kampagne, höchstens 100 Zeilen. Ein Klick auf die Firma öffnet die Historie: Anrufe (Zeit, Art, Ergebnis, Dauer, Agent, Kampagne), Angebote, Zahlungen | `Leads`, `Anrufe`, `Angebote`, `Zahlungen`, `Kampagnen` | `/api/leads`, `/api/lead?id=…` |
| Scraping | Läufe des Monats, Anzeigen gelesen und gültig, Kosten in US-Dollar bzw. Credits, je Quelle; Lead-Regeln mit Limit je Lauf und Kostendeckeln; die neuesten 50 Läufe | `Quell-Läufe`, `Lead-Regeln`, `Kampagnen` | `/api/scraping` |
| Fehler und Alerts | offene Einträge nach Stufe, Quelle und Workflow; „Alert steht aus“ und „Alert gesendet“; erledigte Einträge der letzten 7 Tage | `Fehler-Log` | `/api/alerts` |
| Berufsgruppen (#284, nur Anzeige) | letzter Monatsbericht (Datenstand, Kurzfassung, Hinweis bei veralteten Daten), offene Vorschläge zu den Suchbegriffen mit Regel, Kampagne, Kennzahlen, Begründung und Verfallsdatum, Verlauf (angenommen, abgelehnt, verfallen, umgesetzt), aktive Suchbegriffe je Lead-Regel. Der Begriff führt zur Zeile in Airtable; angenommen und abgelehnt wird dort | `Berufsgruppen-Berichte`, `Suchbegriff-Vorschläge`, `Lead-Regeln`, `Kampagnen` | `/api/jobgroups` |

Nicht auf diesen Seiten: die Liste „Leads in Prüfung“ mit Freigabe (#288), die Schalter (#221); beide stehen auf der Übersicht.

**Seite „Berufsgruppen“ (#284).** Drei Airtable-Anfragen, nur wenn die Seite offen ist, mit demselben Zwischenspeicher wie die anderen Seiten. Die drei Tabellen haben kein Feld `Testdaten`; der Filter Alle / Echtdaten / Testdaten ändert die Seite nicht. Lange Texte sind gekürzt (Kurzfassung 4.000 Zeichen, Begründung und Kennzahlen je 600, höchstens 200 Suchbegriffe je Regel). Die Seite schreibt nichts und hat keinen Knopf (ADR-0029: „Alles andere bleibt Anzeige“; Entscheidung von Denis vom 2026-12-10, 14:04 Uhr). Nicht gebaut: die Zahl der offenen Vorschläge auf der Übersicht. Sie bräuchte bei jedem Abruf der Übersicht eine weitere Airtable-Anfrage (#226); das entscheidet Denis in #284.

Ein Lead, dessen Kampagne es nicht mehr gibt, zählt auf der Seite „Kampagnen“ und in der Auswahl „Ohne Kampagne“ der Seite „Leads“ gleich: als ohne Kampagne.

**Zustand einer Kampagne.** „Läuft“ und „Läuft im Test“ sind genau die Fälle, in denen der Dispatcher Leads der Kampagne wählen darf (`campaignRunsOn` in `src/summary.ts`, gleich dem Node „Select calls“ in `n8n/workflows/src/dispatcher.ts`): Status `Aktiv` (bei `Test` nur Testdaten-Leads), Start erreicht, Ende nicht vorbei, Rechtsgrundlage gesetzt. Jeder andere Zustand nennt den Grund, warum nicht gewählt wird. Ob die Kampagne einen gültigen Leitfaden hat, prüft nur der Dispatcher.

**Was die Seiten nicht zeigen.** Telefonnummern, E-Mail-Adressen, Ansprechpartner, Gesprächsinhalte (`Anrufe.Zusammenfassung`, `Leads.Anrufhistorie`), Suchbegriffe der Lead-Regeln, „Info für die Agentin“ der Aktionen und `Fehler-Log.Erledigt von`. Diese Felder werden nicht gelesen.

**Übernommene Regeln** (nicht neu festgelegt): „Abgehoben“ und die Quote wie in der Übersicht; offene Angebote und offene bzw. bezahlte Beträge wie in der Übersicht; das Tageslimit zählt wie der Dispatcher alle Anrufe der Kampagne mit Start am heutigen Tag (`Config.timezone`), auch Testdaten; eine Aktion gilt heute, wenn sie aktiv ist und der Tag im Zeitraum liegt (wie `dispatcher.ts` und `agent-tools.ts`); ein Alert steht aus bei offenen Einträgen der Stufen `error` und `critical` ohne „Alert gesendet“ (wie `alert.ts`); Reihenfolge der Kampagnen nach Priorität, dann Kampagnen-ID (wie die Zuordnung in `lead-core`).

Annahmen von Claude zu den Seiten, nicht vom Owner entschieden:

| Annahme | Wo |
| --- | --- |
| Eine Zahlung zählt zur Kampagne ihres Angebots (`Zahlungen.Angebot` → `Angebote.Kampagne`); `Zahlungen` hat kein eigenes Feld dafür. Der Filter gilt dabei wie in der Übersicht je Datensatz nach seinem eigenen Kennzeichen: Eine Zahlung ohne `Testdaten` zu einem Angebot mit `Testdaten` steht bei „Echtdaten“ unter der Kampagne des Angebots, das Angebot selbst nicht. **Offene Frage an den Owner** | `src/pages.ts`, `buildCampaigns` |
| Fehlt ein Betrag in Airtable, zeigt die Historie einen Strich, nie „0 €“. In den Summen je Kampagne zählt ein fehlender Betrag wie in der Übersicht als 0; die Karte nennt dann unter „Ohne Betrag in Airtable“, wie viele Datensätze das betrifft (offene Angebote ohne `Endpreis`, bezahlte Zahlungen ohne `Betrag erhalten`, offene Zahlungen ohne `Betrag erwartet`) | `src/pages.ts`, `moneyStats`, `buildLeadDetail` |
| Anrufe, Angebote und Zahlungen je Kampagne zählen über die ganze Laufzeit, nicht nur über 7 Tage | `src/pages.ts`, `buildCampaigns` |
| Eine Verknüpfung auf eine Kampagne, die es nicht mehr gibt, zählt unter „Ohne Kampagne“ | `src/pages.ts`, `buildCampaigns` |
| Die Summen der Seite „Scraping“ gelten für den Kalendermonat in `Config.timezone`; ein leeres Feld (zum Beispiel `Kosten USD` bei den bisherigen Apify-Läufen) erscheint als Strich, nie als 0 | `src/pages.ts`, `buildScraping` |
| Welche Lead-Regel ihren Monatsdeckel wie weit ausgeschöpft hat, wird nicht gezeigt: `Quell-Läufe` ist mit der Kampagne verknüpft, nicht mit der Regel | – |
| Alle Kampagnen stehen in jedem Filter (Alle, Echtdaten, Testdaten); der Filter gilt für die gezählten Leads, Anrufe, Angebote und Zahlungen. Eine Kampagne mit `Testdaten` trägt das Kennzeichen „Test“ | `src/pages.ts`, `buildCampaigns` |
| Ein Eintrag im Fehler-Log mit leerer oder unbekannter Stufe zählt unter „Info oder andere Stufe“, steht in der Liste mit seinem Wert aus Airtable und löst keinen Alert aus (`alert.ts` kennt nur `error` und `critical`) | `src/pages.ts`, `buildAlerts` |
| Die Historie folgt dem Filter: Gehört der Lead nicht zum gewählten Filter, gibt es keine Historie (der Worker antwortet 404, die Seite sagt es); Anrufe, Angebote und Zahlungen folgen ihrem eigenen Kennzeichen `Testdaten` | `src/pages.ts`, `buildLeadDetail` |
| Die Historie zeigt nur Eckdaten der Anrufe. `Leads.Anrufhistorie` wird nicht benutzt, weil der Inhalt der Formel `Anrufe.Log-Zeile` nicht in `schema.json` steht | `src/pages.ts`, `buildLeadDetail` |

### Seite „Gespräche“ (Issue #483, ADR-0035)

Reiter mit den neuesten Anrufen (höchstens 200, neueste zuerst): Zeit, Firma, Art, Ergebnis, Dauer, Agent, Kampagne. Die Anrufe kommen aus demselben Abruf wie für die Seite „Kampagnen“ (`/api/calls`, keine zusätzliche Airtable-Anfrage); neu gelesen wird nur das Feld `Call-ID`.

Je Anruf mit Call-ID gibt es „Lesen“: `/api/transcript?id=<Record-ID des Anrufs>` holt die Datei `transkripte/v1/<Call-ID>.json` aus dem R2-Bucket `stepsales-transkripte` (Bindung `TRANSCRIPTS`, EU). Format: [`docs/contracts/transkript-ablage.md`](../docs/contracts/transkript-ablage.md).

- **Stand 2026-12-16:** nur die Leseseite ist gebaut und **nicht deployt**. Es legt noch niemand Transkripte ab (Agent und n8n folgen, #483); bis dahin heißt es bei jedem Anruf „kein Transkript in der Ablage“.
- Der Worker schreibt nie in den Bucket. Der Schlüssel entsteht aus `Anrufe.Call-ID`, nie aus der Anfrage; die Call-ID selbst geht nicht an die Oberfläche.
- Der Filter Alle, Echtdaten, Testdaten gilt auch hier: Ein Testgespräch ist unter „Echtdaten“ nicht lesbar.
- Jedes Öffnen steht im Log des Workers (`transcript_read`: E-Mail der Person, Record-ID des Anrufs, Zustand, Zahl der Einträge), ohne Inhalt.
- Fehlt die Bindung, bleibt die Liste und sagt „Transkript-Ablage ist nicht angeschlossen“.
- Offen (Denis, #4): Frist, wer lesen darf, Hinweis im Gespräch. Heute liest jede Person aus `ALLOWED_EMAILS`.

## Design und Sprache (Issue #86)

- **Hell/Dunkel:** Knopf oben rechts. Ohne eigene Wahl gilt die Einstellung des Geräts.
- **Sprache:** Deutsch, Englisch, Bosnisch, wählbar oben rechts. Alle Texte der Oberfläche stehen in `public/i18n.js`; ein Test prüft, dass kein Schlüssel fehlt und die Platzhalter übereinstimmen.
- **Voreinstellung je Person:** in `ALLOWED_EMAILS` hinter der Adresse, z. B. `a@example.com,b@example.com=bs`. Ohne Angabe Deutsch. Die eigene Wahl im Browser hat Vorrang und bleibt dort gespeichert (`localStorage`), ebenso das Design.
- **Nicht übersetzt:** Inhalte aus Airtable (Firmennamen, Fehlernotizen, Meldungen im Fehler-Log) und die Textantworten vor der Anmeldung (403/503).
- **Zahlen und Datum auf Bosnisch:** Chrome hat dafür keine eigenen Formatdaten und schreibt sonst englisch („Mon“, „€ 9,540“). Die Oberfläche prüft das Ergebnis und nimmt dann die kroatische Formatierung, die gleich aussieht („pon“, „9.540 €“).
- Der Server liefert Gründe und Fehler als Codes (`mode.reasonCode`, `mode.testOnlyReasons`, `source.code`); übersetzt wird in der Oberfläche. Ein neuer Code braucht einen Text in allen drei Sprachen.

## Systeme live (Stufe 2, #67)

Karte „Systeme live“, Quelle `/api/live` (`src/live.ts`), zwischengespeichert wie die Übersicht (`CACHE_TTL_SECONDS`, mindestens 15 Sekunden). Jede Quelle hat ihren eigenen Zustand: OK, „Nicht eingerichtet“ (Schlüssel fehlt), Zugriff abgelehnt, nicht erreichbar oder Fehler. Ein Ausfall wird nie als OK gezeigt.

| Quelle | Zeigt | Nötig |
| --- | --- | --- |
| LiveKit | aktive Räume, Teilnehmer, seit wann | `LIVEKIT_URL` (Variable), `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` |
| n8n | Workflows mit Namen ab `N8N_NAME_PREFIX`: aktiv oder inaktiv, letzter Lauf, Fehler in 24 Stunden (`status=error` und `crashed`, geblättert) | `N8N_API_URL` (Variable), `N8N_API_KEY` |
| Apify | Verbrauch des Monats gegen das Limit | `APIFY_TOKEN` |
| Stripe | offene, überfällige und diesen Monat (nach Zahlungsdatum) bezahlte Rechnungen; Testmodus erkennbar | `STRIPE_API_KEY` |

Geblättert wird höchstens über 10 Seiten je Liste (2.500 Ausführungen, 1.000 bezahlte Rechnungen). Gibt es mehr, steht „mindestens“ vor der Zahl (#640).

Fehlt ein Schlüssel, steht die Quelle auf „Nicht eingerichtet“. Woher die Schlüssel kommen und mit welchen Rechten: Runbook, „Stufe 2: Systeme live“.

## Live-Status (#794)

Aktiv seit 2026-12-25, Issue [#806](https://github.com/dsactivi-2/StepSales_v2/issues/806). Adresse `/api/status` (`src/status.ts`), nur `GET`/`HEAD`, Antwort `text/markdown; charset=utf-8` mit `Cache-Control: no-store`. Der Worker nimmt dort zusätzlich zu normalen angemeldeten Personen genau ein Cloudflare-Access-**Service-Token** ohne E-Mail an, das mit der Client-ID aus `STATUS_CLIENT_ID` (`authenticate(..., { allowService: true })` in `src/access.ts`; ohne diesen Wert keines); auf allen anderen Adressen bleibt es bei `email_missing`/403. Das Token wird nicht geloggt.

Inhalt (fest): Zeitstempel, n8n-Workflows aktiv/inaktiv mit Version und sieben feste `Config`-Schalter. `main`-Commit und offene GitHub-Issues je `Backlog N` (nur Zahlen) hängt die GitHub Action mit ihrem `GITHUB_TOKEN` an; der Worker fragt GitHub nicht. Es erscheinen keine Secrets, Firmen, Umsätze, Telefonnummern oder Gesprächsinhalte. Jede Quelle wird frisch gelesen; fällt eine aus, steht dort `nicht gelesen (Code)`, nie ein alter Wert.

GitHub Actions `live-status.yml` (Knopf, `gh workflow run live-status.yml`, täglich 06:00 UTC) ruft die Adresse mit dem Service-Token auf und schreibt den Text in das feste Issue „Live-Status“ (`dashboard/scripts/live-status.sh`). Beim ersten Lauf legt der Workflow es mit dem `GITHUB_TOKEN` an; dadurch startet kein OpenCode-Lauf, es hat kein `Backlog`-Label und hält keine Backlog-Stufe auf. Danach wird nur der Text desselben Issues überschrieben, nie ein Kommentar geschrieben. Einrichten und Rücknahme: [`docs/runbooks/dashboard.md`](../docs/runbooks/dashboard.md), „Live-Status“.

## Wächter (#696)

`src/watch.ts`, Zeitplan alle 5 Minuten (`triggers` in `wrangler.jsonc`), unabhängig davon, ob das Dashboard offen ist.

| Prüft | Meldet | Wohin |
| --- | --- | --- |
| n8n, LiveKit, Stripe, Apify (dieselben Abfragen wie „Systeme live“; ohne Schlüssel keine Prüfung) | gestört in zwei Läufen hintereinander, danach „wieder in Ordnung“ | direkt an Telegram |
| „StepSales – Alert“: aktiv und letzter Erfolg höchstens 25 Minuten alt | wie oben, mit der Angabe, ob Airtable antwortet | direkt an Telegram |
| abgestürzte Workflows (`error`, `crashed`), ohne Läufe von Hand im Editor | ein Eintrag je Workflow und Tag, mit Ausführungs-ID und Link, ohne Fehlertext | `Fehler-Log`; „Alert“ schickt ihn weiter |

- Airtable fragt der Wächter nur, wenn „Alert“ keinen Erfolg hatte oder etwas zu schreiben ist. Ein Ausfall von Airtable fällt deshalb erst nach rund 30 Minuten auf.
- Was gemeldet ist, steht im KV-Speicher `WATCH_STATE`. Scheitert Telegram oder Airtable, versucht es der nächste Lauf erneut.
- Nicht erkannt: ein Ausfall von Cloudflare oder Telegram, eine abgestürzte Agentin (LiveKit gibt den Zustand nicht per API-Schlüssel heraus).

## Spiegel des Dispatchers (#524, M21)

`src/summary.ts` rechnet „Wählbereit“ und „jetzt wählbar“ nach den Regeln des Dispatchers (`n8n/workflows/src/dispatcher.ts`, Trigger, „Gate“ und „Select calls“). Seit #524 gehören dazu:

- **Takt:** Der Dispatcher läuft Mo–Fr von 8:00 bis 17:58 Uhr (Europe/Berlin). Reicht die Anrufzeit in Config weiter, zeigt die Kachel außerhalb davon „Pause“ mit dem Grund `outside_schedule`.
- **Tageslimit je Kampagne** (`Tageslimit Anrufe`, Anrufe von heute in `Config.timezone`): Ist es erreicht, zählen die Leads als „später geplant“; sind noch n Anrufe frei, sind höchstens n Leads „jetzt wählbar“.
- **Pflichtangaben der Kampagne** (`Kampagnen-ID`, `Kampagne`, `Produkt`, `Ziel`, wie `campaignOk`) und `Anteil Leitungen %` = 0: Leads der Kampagne sind nicht wählbar.
- **Doppelte Nummern:** Eine Nummer, auf der ein Gespräch läuft oder die ein anderer Lead in den letzten 20 Stunden gewählt hat, zählt als „später geplant“; zwei fällige Leads mit derselben Nummer zählen einmal. Dafür vergibt der Abruf je normalisierter Nummer eine laufende Zahl (`phoneGroups` in `src/airtable.ts`); die Nummer selbst verlässt den Abruf weiter nicht.
- **Firmensperre (#687, seit #787):** Ein Lead mit demselben Firmen-Datensatz, derselben Nummer oder demselben `Firmen-Schlüssel` wie ein gesperrter Lead (`DNC` oder Status `dnc`) ist nicht wählbar. Der Schlüssel zählt nicht, wenn `Prüfung Entscheidung` = `freigegeben`. Ein vereinbarter Rückruf eines solchen Leads zählt als „Rückruf bei gesperrtem Lead“.

`test/dispatcher-compare.test.ts` führt den Code der Nodes „Gate“, „Lead filter“ und „Select calls“ aus dem Dispatcher-Quelltext mit luxon aus und vergleicht je Szenario die Zahl der gewählten Leads mit dem Dashboard. Der Cron des Triggers und die Airtable-Formeln der Lead-Abfragen lassen sich nicht ausführen; der Test stellt sie nach und prüft, dass sie im Quelltext unverändert stehen. Ändert jemand den Dispatcher, schlägt dieser Test fehl, bis `summary.ts` nachgezogen ist.

**Nicht gespiegelt:** eine Firma, die nur in der Tabelle `Firmen` auf DNC steht, ohne gesperrten Lead (ebenfalls eine Airtable-Anfrage mehr je Abruf, Entscheidung Adel, 2026-12-24, #787; der Test hält die Abweichung fest; die Zahl ist zu hoch, bis „Leads aus Firmen“ die Sperre auf die Leads überträgt), ob die Kampagne einen gültigen Leitfaden hat (eigene Tabelle `Leitfäden`, eine Airtable-Anfrage mehr je Abruf; der Test hält die Abweichung fest), die Aufteilung der Leitungen bei `Anteil Leitungen %` über 0, der Stopp nach drei Fehlschlägen in Folge und die Reservierung. Fehlt der Leitfaden, zeigt das Dashboard einen Lead als „jetzt wählbar“, den der Dispatcher nicht wählt.

## Steuerung (Stufe 3, #221)

Karte „Steuerung“ (`src/control.ts`). Fünf Schalter: Wählbetrieb (`Config.dial_enabled`, ein und aus seit #510; ein gleichzeitiges Ausschalten gewinnt), Leitungen (`Config.max_parallel_calls`, 0 bis zur wirksamen Obergrenze), Kampagne (`Kampagnen.Status`, nur `Aktiv` ↔ `Pausiert`), Scraping (`Lead-Regeln.Scraping aktiv`), Hormon-Modul (`Config.hormones_enabled`, an und aus, nur wenn der Schlüssel genau einmal in Airtable steht; sonst zeigt die Karte nur einen Hinweis; #360; im Quelltext, noch nicht deployt, Issue #367). Jede Änderung fragt im Browser nach und steht danach im Fehler-Log (Stufe `info`, schon als erledigt markiert). Was nicht eindeutig geprüft werden kann, wird nicht geschrieben.

**Kill-Switch immer erreichbar (#524, M20).** „Ausschalten“ steht in der Zeile „Wählbetrieb“ immer da: bei „an“, bei „aus“ (neben „Einschalten“) und auch, wenn die Auswahl der Karte (`/api/control/options`) nicht lesbar ist. Dann zeigt die Karte nur diese Zeile mit dem Stand „unbekannt“. Die Karte lädt beim Start, nach jedem Klick, über „Aktualisieren“ und wenn der Tab wieder sichtbar wird. Im 60-Sekunden-Takt lädt sie nur, wenn die Übersicht eine Änderung an Wählbetrieb oder Leitungen zeigt oder der letzte Abruf der Auswahl gescheitert ist (`watchControl` in `public/app.js`): Ein fremder Kill-Switch steht so nach spätestens einem Takt in der Karte, ohne dass jeder Takt drei weitere Airtable-Anfragen kostet. Eine fremde Änderung an Kampagne, Scraping oder Hormon-Modul erscheint erst bei Tab-Rückkehr oder „Aktualisieren“. Steht `dial_enabled` doppelt in Config, setzt „Ausschalten“ jede Zeile auf `false` (vorher 409, G14); „Einschalten“ bleibt dann gesperrt (`config_key_duplicate`). Bei doppeltem Schlüssel liest der Worker nach dem Schreiben neu und schreibt, was dann noch nicht aus ist, ein zweites Mal (auch eine Zeile, die inzwischen dazukam). Erfolg meldet er nur, wenn jede Zeile auf `false` steht; sonst steht im Fehler-Log „nur zum Teil ausgeführt“, „nicht ausgeführt“ oder, nach einer Zeitüberschreitung, „Ausführung unklar“. Beim Teilstand antwortet der Worker mit `change_partial`, und die Karte fordert auf, „Ausschalten“ noch einmal zu drücken und Config zu prüfen.

Geschrieben wird nur mit dem eigenen Secret `AIRTABLE_WRITE_TOKEN`, getrennt vom Lese-Token `AIRTABLE_TOKEN`. Ohne ihn zeigt die Karte nur an, und `/api/control` antwortet 503. Grenzen und Reihenfolge der Schalter (erst der Eintrag im Fehler-Log, dann die Änderung; #364) stehen im Runbook, „Stufe 3: Steuerung“. Außer `/api/control` und `/api/campaign-import` nimmt der Worker nur `GET` und `HEAD` an.

## Kampagne aus Datei anlegen (#245)

Karte deployt und eingerichtet am 2026-12-25 (Secrets gesetzt, Workflow in n8n aktiv). Karte auf der Seite „Kampagnen“ (`public/import.js`), Adresse `/api/campaign-import` (`src/campaign-import.ts`), mit demselben Schutz wie die Schalter. Ablauf: Datei wählen, „Prüfen“ (schreibt nichts), Vorschau, Rückfrage, dann „Entwurf anlegen“ oder, wenn es die Kampagne schon als Entwurf gibt, „Fehlendes ergänzen“. Überschreiben gibt es nicht.

Der Worker reicht die Datei an den n8n-Webhook „Kampagnen-Import“ weiter ([Vertrag](../docs/contracts/kampagnen-import.md)); geprüft und geschrieben wird dort. Wer auslöst, kommt aus der Anmeldung (`KAMPAGNEN_IMPORT_PERSONEN`), nie aus der Anfrage. Kommt auf einen Schreiblauf keine lesbare Antwort, heißt es „Ausgang unbekannt“, und vor dem nächsten Schreiben ist eine neue Prüfung nötig. Grenze: Der Knopf ist nur im eigenen Browser gesperrt; zwei Personen dürfen nicht gleichzeitig importieren. Einrichten: Runbook, „Kampagne aus Datei anlegen“.

## Leads in Prüfung entscheiden (#288, Schritt 2)

Deployt am 2026-12-22. `src/review.ts`, Adresse `/api/control` mit `action: 'review'`, also mit demselben Schutz und demselben `AIRTABLE_WRITE_TOKEN` wie die Schalter. Der Browser schickt mit, welche Gründe und welches `Geprüft am` er gezeigt hat (`seen`); passt das nicht mehr zum frisch gelesenen Lead, gibt der Worker nicht frei. Felder, Ablauf, Codes und Restlücken: Runbook, „Leads in Prüfung freigeben und ablehnen“, und ADR-0029.

Die Karte hat eine eigene Sperre (`state.reviewBusy`): Während eine Entscheidung läuft, bleibt „Ausschalten“ des Wählbetriebs bedienbar.

## Was es nicht zeigt

- Den Deploy-Zustand der Agents in LiveKit (Running, Down, Version). Den gibt LiveKit nicht per API-Schlüssel heraus; dafür bleiben `lk agent status` und die LiveKit-Konsole (Runbook, „Stufe 2“). Die Karte „Systeme live“ zeigt nur laufende Räume.
- Ob der Dispatcher gerade wählt. Die Kachel „Wählbetrieb laut Config“ zeigt, was `Config` und die Regeln des Dispatchers erlauben; ob der Workflow „Dispatcher“ aktiv ist, zeigt die n8n-Zeile der Karte „Systeme live“, sofern `N8N_API_KEY` gesetzt ist.
- Zahlungen aus Stripe in der Übersicht. Dort erscheinen sie so, wie sie in Airtable stehen; die Rechnungen aus Stripe zeigt nur die Karte „Systeme live“.
- Telefonnummern, E-Mail-Adressen, Gesprächsinhalte. Der Worker liest `Telefon` nur, um „Nummer vorhanden“ zu bestimmen, und verwirft den Wert.
- Zweittermine aus der Tabelle `Termine` (nur die Zahl der Leads im Status `second_call_scheduled`).

Angezeigt wird die wirksame Leitungszahl wie im Dispatcher-Quelltext: höchstens `max_parallel_hard_limit` (Standard 3, nie über 20, ADR-0020). Einstellen lässt sie sich in Airtable oder mit dem Schalter „Leitungen“ (Stufe 3). Solange n8n den Stand vor #59 fährt, deckelt der Dispatcher dort noch nicht; bei Werten bis 3 zeigen beide dasselbe.

## Regeln, die der Auswertung zugrunde liegen

„Jetzt wählbar“ und „Wählbetrieb“ spiegeln den Dispatcher (`n8n/workflows/src/dispatcher.ts`, Nodes „Gate“ und „Select calls“) und `airtable/schema.md`, Regeln 2, 3 und 10. **Ändert sich der Dispatcher, muss `src/summary.ts` mitgezogen werden**, sonst zeigt das Dashboard andere Zahlen, als gewählt wird.

Annahmen von Claude, nicht vom Owner entschieden:

| Annahme | Wert | Wo |
| --- | --- | --- |
| „Abgehoben“ = ein Mensch hat angenommen (alles außer `voicemail`, `no_answer`, `failed`) | – | `summary.ts`, `ANSWERED` |
| Quoten beziehen sich auf Anrufe mit Ergebnis | – | `callStats` |
| Rückruf gilt als überfällig nach | 60 Minuten | `CALLBACK_OVERDUE_MINUTES` |
| Angebot „läuft bald ab“ | Frist endet in höchstens 2 Tagen | `OFFER_EXPIRING_DAYS` |
| Anruf ohne Ergebnis gilt als hängen geblieben nach | `max_call_seconds` + 5 Minuten; Regel wie im Dispatcher: 60 bis 1800, leer, `0` oder keine Zahl → 600 (#640) | `stuckAfter` |

## Schutz der Airtable-Base

Airtable erlaubt [5 Anfragen pro Sekunde je Base](https://airtable.com/developers/web/api/rate-limits), über alle Tokens zusammen. Bei Überschreitung sperrt Airtable die Base 30 Sekunden, auch für den Dispatcher und die Agent-Tools während eines laufenden Gesprächs. Deshalb:

- alle Anfragen nacheinander, mindestens 350 ms Abstand (höchstens 3 pro Sekunde),
- Ergebnis 60 Sekunden zwischengespeichert, je Worker-Instanz,
- kein automatischer Wiederholversuch; nach einem 429 fragt das Dashboard 35 Sekunden nicht,
- Seitengrenzen je Tabelle (`MAX_PAGES` in `src/airtable.ts`, z. B. 2 000 Leads). Wird eine erreicht, zeigt das Dashboard „Abfragegrenze erreicht“ und die Zahlen sind Untergrenzen.

Im Testbetrieb sind das acht Anfragen je Abruf (seit #212 auch `Kampagnen`, um „jetzt wählbar“ wie der Dispatcher zu zählen; #524 liest dafür nur weitere Felder in denselben Anfragen). Mit vielen tausend Leads reicht dieser Ansatz nicht mehr; das ist vor dem Hochsetzen der Leitungen zu messen (Risiko in ADR-0019).

Die Seiten (#222) lesen ihre Tabellen nur, wenn die Seite offen ist, und halten sie ebenfalls 60 Sekunden. Die Übersicht bleibt bei acht Anfragen, solange es höchstens 100 Kampagnen gibt (heute 2).

Seit #222 liest der Grundstand **alle** Kampagnen, nicht nur `Aktiv` und `Test`, in fester Reihenfolge (nach `Kampagnen-ID`), je 100 eine Anfrage, höchstens 300. Bei 101 bis 200 Kampagnen sind es also neun Anfragen, bei 201 bis 300 zehn. Über 300 meldet das Dashboard „Abfragegrenze erreicht“ (Kampagnen) und liest die Kampagnen im Status `Aktiv` und `Test` zusätzlich eigens (eine bis drei Anfragen): Eine Kampagne, die gewählt werden kann, fehlt deshalb nie, und „jetzt wählbar“ bleibt richtig. Es fehlen dann nur Kampagnen in anderen Zuständen auf den Seiten. Erst über 300 Kampagnen im Status `Aktiv` oder `Test` könnte eine laufende fehlen; auch das steht dann unter „Abfragegrenze erreicht“.

Je Abruf einer Seite kommen dazu:

| Seite | zusätzliche Anfragen | Seitengrenze |
| --- | --- | --- |
| Kampagnen, Historie eines Leads | alle Anrufe (je 100 eine Anfrage) und `Aktionen` (1) | 2 000 Anrufe, neueste zuerst |
| Leads | keine | – |
| Scraping | `Quell-Läufe` (1 bis 2) und `Lead-Regeln` (1) | 200 Läufe, neueste zuerst |
| Fehler und Alerts | erledigte Einträge der letzten 7 Tage (1) | 100 Einträge |

**Kachel „Gesprächsqualität“ (#313, deployt am 2026-12-24).** Eigene Adresse `/api/quality?scope=…`, gebaut in `src/pages.ts` (`buildCallQuality`), gelesen in `src/airtable.ts` (`loadCallQualityExtra`). Sie fragt `Anrufe` der letzten 8 Tage mit den acht Qualitätsfeldern ab (eine Anfrage, je 100 Datensätze eine, höchstens 20 Seiten) und hält das Ergebnis wie die Seiten 60 Sekunden je Worker-Instanz. Die Übersicht (`/api/summary`) bleibt bei acht Anfragen; die Kachel wird beim Laden der Übersicht, beim Filterwechsel und mit „Aktualisieren“ geladen und kostet je 60 Sekunden eine zusätzliche Airtable-Anfrage. Die Felder sind in Airtable seit dem 2026-12-24 angelegt. Fehlt eines, lehnt Airtable die Abfrage mit 422 ab; `/api/quality` antwortet dann 200 mit `readable: false`, die Kachel bleibt verborgen, und die gemeinsame Pause der Base wird dabei nicht ausgelöst (kein Einfluss auf `/api/summary`). Die Antwort enthält nie die Session-ID, nur Zahlen und die Rollen `outbound`/`inbound`.

**Zahl der offenen Vorschläge auf der Übersicht (#284).** Eine Anfrage an `Suchbegriff-Vorschläge` (nur das Feld `Status`, Formel `{Status}='vorgeschlagen'`, höchstens 100 Zeilen; darüber steht „100+“), über die eigene Adresse `/api/jobgroups/open` und **höchstens alle 3 Stunden** je Worker-Instanz (`OPEN_PROPOSALS_TTL_MS` in `src/page-routes.ts`), auch nach einem Fehler (Entscheidung von Denis am 2026-12-14, 22:30 Uhr: alle 3 Stunden statt der vorgeschlagenen 15 Minuten). Die Vorschläge entstehen einmal im Monat; die Zahl kann deshalb bis zu 3 Stunden alt sein, auch nachdem in Airtable ein Vorschlag angenommen oder abgelehnt wurde. Die Karte nennt ihren Stand. Liest jemand die Seite „Berufsgruppen“, kommt die Zahl ohne weitere Anfrage von dort. Die Übersicht selbst (`/api/summary`) bleibt bei acht Anfragen. Bei einer Stunde Dashboard je Arbeitstag sind das rund 22 Anfragen im Monat (22 × 1), bei ganztägig offenem Dashboard (8 Stunden) rund 66 (22 × 3). Ein Fehler hier hält die Übersicht nicht auf; nur ein 429 löst die gemeinsame Pause aus. Die Oberfläche fragt ebenfalls höchstens alle 3 Stunden, außer über „Aktualisieren“.

**Ein Takt für alle Anfragen einer Worker-Instanz.** Der Abstand von 350 ms gilt seit #222 nicht mehr je Anfrage an den Worker, sondern für alle Airtable-Anfragen der Instanz zusammen: Grundstand, Seiten und jeder weitere Client aus `createClient` (`takeTurn` in `src/airtable.ts`). Zwei Personen oder zwei Seiten zur selben Zeit bleiben so zusammen bei höchstens drei Anfragen pro Sekunde; ihre Abrufe dauern dann entsprechend länger. Geteilt werden dabei nur Zeitpunkte, keine wartenden Aufgaben: Bricht eine Anfrage ab, hängt keine andere an ihr.

**Ein Abruf je Stand.** Liest eine Anfrage gerade den Grundstand oder die Zusatztabellen einer Seite, warten gleichzeitige Anfragen auf ihr Ergebnis, statt dieselben Tabellen noch einmal zu lesen (`src/inflight.ts`; benutzt von `currentRaw` in `src/index.ts` und `refresh` in `src/page-routes.ts`). Scheitert der Abruf, bekommen alle Wartenden denselben Fehler. Wird der laufende Abruf nicht fertig, zum Beispiel weil das Fenster geschlossen wurde, liest nach höchstens 20 Sekunden eine der wartenden Anfragen selbst.

Die Pause nach einem Fehler gilt gemeinsam: Scheitert eine Seite mit 429, fragt auch die Übersicht 35 Sekunden nicht; gemeldet wird der Fehler der längsten laufenden Pause. Die Oberfläche startet nie zwei Abrufe gleichzeitig; ein Seitenwechsel wartet auf den laufenden Abruf.

Was das **nicht** abdeckt:

- **Mehrere Worker-Instanzen.** Cloudflare kann denselben Worker in mehreren Instanzen und an mehreren Standorten starten. Sie teilen keinen Speicher: Takt, Zwischenspeicher, laufende Abrufe und Pause gelten je Instanz. Zwei Instanzen können zusammen über drei Anfragen pro Sekunde kommen.
- **Alles andere an derselben Base.** Die Grenze von Airtable (5 Anfragen pro Sekunde je Base, bei Überschreitung 30 Sekunden Sperre) teilt sich das Dashboard mit den n8n-Workflows, auch mit dem Dispatcher. Der Takt hält nur den Anteil des Dashboards klein.
- **Die Wartezeit bei einem langen Abruf.** Dauert ein Abruf länger als 20 Sekunden (sehr viele Leads oder Anrufe, langsames Airtable), liest eine wartende Anfrage zusätzlich selbst. Das kostet Anfragen, überschreitet durch den Takt aber nicht die Grenze je Sekunde.

Wer die Grenze sicher über alle Instanzen einhalten will, braucht einen gemeinsamen Zustand außerhalb des Workers (zum Beispiel ein Durable Object); das ist nicht gebaut und wäre eine Architekturentscheidung.

Zu beachten vor dem Echtbetrieb: Der Team-Tarif erlaubt 100.000 API-Aufrufe je Workspace und Monat (`airtable/schema.md`). Ein dauerhaft sichtbares Fenster auf der Übersicht verbraucht etwa 480 Anfragen je Stunde, auf der Seite „Kampagnen“ mit 2 000 Anrufen etwa 1 700. Das ist eine Rechnung, keine Messung. Wächst die Tabelle `Anrufe`, sollten Zählfelder an `Kampagnen` in Airtable die Abfrage aller Anrufe ersetzen; das wäre eine Schemaänderung und braucht ein „bestätige“.

Antwortet der Worker auf einer der Seiten mit einem Fehler ohne Airtable-Meldung, steht dort „Seite nicht geladen“ mit dem Status; scheitert das Zeichnen im Browser, steht dort „Seite nicht vollständig dargestellt“, und der Fehler geht in die Konsole. Fehlt `pages.js`, startet die Übersicht ohne Navigation (Runbook, „Störungen“).

Fällt Airtable aus, zeigt das Dashboard einen roten Hinweis. Gibt es ältere Daten, bleiben sie mit ihrem Zeitstempel stehen; gibt es keine, bleibt die Seite leer. Es erscheinen nie Nullen anstelle fehlender Daten.

## Aufbau

```
src/index.ts      Einstieg: Zugangsprüfung, /api/summary, /api/live, /api/me, /api/control, Sicherheits-Header, Zwischenspeicher
src/access.ts     Prüfung des Access-Tokens (jose), Adressliste, fail-closed; Schlüsselsatz von Access je Team-Domain auf Modulebene (#524)
src/airtable.ts   Lesender Airtable-Zugriff, Tabellen-IDs, Feldnamen, Seitengrenzen
src/summary.ts    Auswertung als reine Funktionen
src/live.ts       Karte „Systeme live“: LiveKit, n8n, Apify, Stripe, je Quelle mit eigenem Zustand (#67)
src/watch.ts      Wächter im Zeitplan: Ausfälle an Telegram, abgestürzte Workflows ins Fehler-Log (#696)
src/control.ts    Karte „Steuerung“: fünf Schalter, Prüfung, Schreiben mit AIRTABLE_WRITE_TOKEN, Protokoll im Fehler-Log (#221)
src/review.ts     Leads in Prüfung freigeben und ablehnen: Prüfung an frischen Daten, Protokoll, Schreiben, Rücknahme (#288)
src/campaign-import.ts  Kampagnen-Import: reicht die Aufnahme-Datei an den n8n-Webhook weiter (#245)
src/pages.ts      Auswertung der Seiten Kampagnen, Leads, Scraping, Fehler und Alerts als reine Funktionen (#222)
src/page-routes.ts  Antworten der Seiten: /api/campaigns, /api/leads, /api/lead, /api/scraping, /api/alerts; Zwischenspeicher der Zusatztabellen
src/inflight.ts   Laufende Abrufe teilen: gleichzeitige Anfragen lesen dieselben Tabellen nur einmal
public/           Oberfläche ohne Framework und ohne Build-Schritt (i18n.js: Texte, boot.js: Design und Sprache vor dem ersten Zeichnen,
                  app.js: Übersicht, pages.js: Navigation und die übrigen Seiten)
test/             Tests mit fiktiven Daten (node --test)
dev/              Lokaler Airtable-Ersatz mit fiktiven Daten
```

## Befehle (im Ordner `dashboard/`, Node ≥ 22.18, geprüft mit 22.23)

| Zweck | Befehl |
| --- | --- |
| Setup | `npm ci --ignore-scripts` |
| Tests | `npm test` |
| Typen erzeugen und prüfen | `npm run typecheck` |
| Beides | `npm run check` |
| Build ohne Deploy | `npx wrangler deploy --dry-run` |

Lokal ansehen, ohne echte Daten und ohne Anmeldung:

```
cp .dev.vars.example .dev.vars
npm run mock        # Terminal 1: Airtable-Ersatz mit fiktiven Daten
npm run dev         # Terminal 2: http://localhost:8787
```

`.dev.vars` ist git-ignoriert und wird nie deployt. `DEV_NO_AUTH=true` wirkt nur auf `localhost`. `npm run dev` startet deshalb mit `--local-upstream localhost`: Ohne das meldet Wrangler dem Worker die Adresse aus `routes`, und die lokale Ausnahme greift nicht.

Schalter und Knöpfe lokal ausprobieren: `npm run dev -- --var AIRTABLE_WRITE_TOKEN:lokal`. In `.dev.vars` wirkt der Name nicht, weil Wrangler von dort nur die Pflicht-Secrets aus `wrangler.jsonc` lädt. Der Ersatz ändert nur seinen Speicher und kennt die Knöpfe der Karte „Leads in Prüfung“, nicht alle Schalter.

## Einstellungen

| Name | Art | Bedeutung |
| --- | --- | --- |
| `AIRTABLE_TOKEN` | Secret | Personal Access Token, nur Scope `data.records:read`, nur Base „StepSales“ |
| `TEAM_DOMAIN` | Secret | `https://<team>.cloudflareaccess.com` |
| `POLICY_AUD` | Secret | AUD-Tag der Access-Anwendung |
| `STATUS_CLIENT_ID` | Secret, optional | Client-ID des Service-Tokens für `/api/status` (#794); fehlt sie, gilt dort kein Service-Token |
| `ALLOWED_EMAILS` | Secret | Kommagetrennte Adressen, die zugreifen dürfen; je Adresse optional die voreingestellte Sprache (`adresse=bs`, `=en`, `=de`) |
| `AIRTABLE_WRITE_TOKEN` | Secret, optional | Eigener Token mit `data.records:read` und `data.records:write`, nur Base „StepSales“; nur für die Schalter (Stufe 3) und die Knöpfe der Karte „Leads in Prüfung“. Fehlt er: nur Anzeige |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `N8N_API_KEY`, `APIFY_TOKEN`, `STRIPE_API_KEY` | Secret, optional | Karte „Systeme live“ (Stufe 2). Fehlt einer: diese Quelle „Nicht eingerichtet“ |
| `KAMPAGNEN_IMPORT_SECRET` | Secret, optional | Wert der n8n-Credential „StepSales Kampagnen-Import Secret“ (#245). Fehlt er: „noch nicht eingerichtet“ |
| `KAMPAGNEN_IMPORT_PERSONEN` | Secret, optional | Name für das Protokoll je Adresse, genau `Denis` oder `Adel`: `a@example.com=Adel,b@example.com=Denis` (#245). Fehlt die Adresse: nur prüfen |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Secret, optional | Wächter (#696). Ohne sie schreibt er abgestürzte Workflows weiter ins Fehler-Log, meldet Ausfälle aber nur im Worker-Log |
| `AIRTABLE_BASE_ID`, `AIRTABLE_API_URL`, `CACHE_TTL_SECONDS`, `N8N_API_URL`, `N8N_NAME_PREFIX`, `LIVEKIT_URL` | Variable in `wrangler.jsonc` | keine Geheimnisse |
| `DEV_NO_AUTH` | Variable, immer `false` | nur `.dev.vars` setzt sie lokal auf `true` |

Pflicht sind nur `AIRTABLE_TOKEN`, `TEAM_DOMAIN`, `POLICY_AUD` und `ALLOWED_EMAILS` (`secrets.required` in `wrangler.jsonc`). Fehlt `TEAM_DOMAIN`, `POLICY_AUD` oder `ALLOWED_EMAILS`, antwortet der Worker auf alles mit 503 und liefert auch keine Oberfläche aus.

## Bekannte Grenzen

- Der Zwischenspeicher gilt je Worker-Instanz. Bei mehreren Instanzen kann es mehr als einen Abruf pro Minute geben. Mit zwei Nutzern unkritisch.
- Die Tests laufen in Node, nicht in der Workers-Laufzeit. Zusätzlich wurde der Worker lokal mit `wrangler dev` und nach dem ersten Deploy auf `vc.activi.io` geprüft (Runbook).
- Die Oberfläche hat keinen automatischen Browser-Test; sie wurde von Hand angesehen.
- Seiten (#222): Mit dem lokalen Airtable-Ersatz wurden alle fünf Seiten am 2026-12-10 in Chrome geöffnet (hell und dunkel, Deutsch, Englisch, Bosnisch, Suche, Historie, Filter, Seitenwechsel), ohne Fehler in der Konsole. Gegen das echte Airtable liefen die neuen Abfragen noch nicht; das geht erst mit dem Lese-Token nach dem Deploy (Runbook, „Seiten je Bereich“).
- Die Historie eines Leads nimmt die Anrufe aus der Abfrage aller Anrufe (höchstens 2 000, neueste zuerst). Darüber fehlen ältere Anrufe; die Historie sagt das dann.
- Die Seite „Leads“ sucht im geladenen Grundstand (höchstens 2 000 Leads). Darüber meldet das Dashboard „Abfragegrenze erreicht“, und die Suche findet nicht jeden Lead.
- `test/pages-worker.test.ts` prüft, dass jedes gelesene Feld in `airtable/schema.json` steht. Ob das Feld in Airtable noch so heißt, zeigt erst der Abruf.
- `package.json` legt `ws` per `overrides` auf 8.23.0 fest: Wrangler bringt über miniflare 8.21.0 mit, dafür meldet `npm audit` eine Lücke (GHSA-37g9-w4hg-h9qr). Betrifft nur die lokale Entwicklung. Kann entfallen, sobald Wrangler eine behobene Version mitbringt.
