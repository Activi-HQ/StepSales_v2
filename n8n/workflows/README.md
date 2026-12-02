# n8n-Workflows (n8n.activi.io)

Stand: 2026-11-26 · Stufe 3 · **alle inaktiv** · Entscheidungen: [ADR-0011](../../docs/adr/0011-anrufablauf-und-dispatch-vertrag.md), [ADR-0012](../../docs/adr/0012-n8n-workflows-idempotenz-und-fail-closed.md)

Die Quelltexte in `src/` sind n8n-Workflow-SDK-Code und die versionierte Fassung der Workflows. Sie enthalten keine Credentials. Neu anlegen: Inhalt per n8n-MCP `validate_workflow` → `create_workflow_from_code`, danach die Einstellungen unten setzen und die Credentials zuweisen.

## Übersicht

| Workflow | ID | Auslöser | Aufgabe | Einstellungen |
| --- | --- | --- | --- | --- |
| StepSales – Agent-Tools | `RxfOpzUAF6C7yyoa` | Webhook `POST /webhook/stepsales-tools` (Header-Auth) | Alle Agent-Tools ([Vertrag](../../docs/contracts/tools-webhook.md)) | Europe/Berlin, Timeout 30 s, Error-Workflow: Fehler-Stopp* |
| StepSales – Mail senden | `9uPWJkD0fqWwTC2R` | Sub-Workflow | Einziger Mail-Baustein: Vorlage, Platzhalter, Gmail, Follow-up-Datensatz | nur aufrufbar von Agent-Tools und FU-Sequenz |
| StepSales – Dispatcher | `24V2NkLhWgBrSgWW` | Cron `*/2 8-17 * * 1-5`; im Quelltext zusätzlich Sub-Workflow-Aufruf aus Agent-Tools nach jedem Anrufende (#59) | Leads auswählen, reservieren, A/B, LiveKit `CreateDispatch` | Europe/Berlin, Timeout 90 s, Error-Workflow: Fehler-Stopp* |
| StepSales – Ergebnisabgleich | `1uidBkcPnCccRKnb` | Cron `*/10 8-19 * * 1-5` | Anrufe ohne Ergebnis → `failed`, Lead zur Prüfung sperren; verpasste Zweittermine → `rescheduled` + Lead sperren (mit Gespräch → `done`) | Europe/Berlin, Error-Workflow: Fehler-Stopp* |
| StepSales – Follow-up-Sequenz | `SfS9EqXM6nBJsj1v` | Cron `0 10 * * 1-5` | FU1–FU3 nach versendetem Angebot | Europe/Berlin, Timeout 600 s |
| StepSales – Fehler-Stopp | `uXKc4PcGND3EImxI` | Error Trigger | `Config.dial_enabled = false`, Ursache in `Config.Beschreibung`, Alarm-Mail | – |
| StepSales – Lead-Quellen (Apify) | `XTKudoj6KRgFuq69` | Manuell | Apify → Quell-Läufe, Firmen, Stellenanzeigen (keine Leads), Quelle `src/lead-quellen.ts` (generiert) | Testmodus < 0,50 $ |
| StepSales – Lead-Stichprobe (Apify) | `hDAtJV0zSiA3ru1p` | Manuell | Apify-Stichprobe → Data Table „StepSales Lead-Stichprobe“ (nicht Leads), Quelle `src/lead-stichprobe.ts` | Kostendeckel je Actor |
| StepSales – Import Stichprobe → Leads | `zq90oBsDDCghpxYQ` | Manuell | Stichprobe mit Telefon, ohne Ausschluss → Leads (Wählbar = aus), Dubletten über Telefon/Firmen-Schlüssel, Quelle `src/import-stichprobe.ts` | max. 200 je Lauf |
| StepSales – Alert | `0ClyhKXnoYzqQi3D` (angelegt 2026-12-02, **inaktiv**) | Cron `*/10 * * * *` | Fehler sammeln (Fehler-Log error/critical, Kill-Switch-AUTO-STOP, Gmail-Fehler, Anrufe ohne Ergebnis), fehlende Einträge ins Fehler-Log, eine Nachricht per E-Mail und Telegram (HTML-sicher), danach „Alert gesendet“; Quelle `src/alert.ts` (#64) | Credentials „StepSales Airtable“, „StepSales Alerts (Telegram)“ (Bot @Verena_StepSales_bot, Gruppe „StepSales Telegram“, `Config.telegram_chat_id`); **Gmail-Credential fehlt** → Mail-Zweig scheitert, Telegram läuft. Getestet 2026-12-02 (Ausführungen 116652, 116657) |
| StepSales – Zahlung | – (nicht angelegt) | Sub-Workflow „Create invoice“; Webhook `POST /webhook/stepsales-stripe` (Stripe-Signatur); Cron `30 8 * * 1-5` | Stripe-Rechnung mit Zahlungsziel und Bezahlseite, einziger Weg zu `paid`, täglicher Abgleich ([Vertrag](../../docs/contracts/zahlung.md)), Quelle `src/zahlung.ts` | Credential „StepSales Stripe“ fehlt; Server-Env `NODE_FUNCTION_ALLOW_BUILTIN=crypto`, `STRIPE_WEBHOOK_SECRET`; Test: [Runbook](../../docs/runbooks/stripe-test.md) |
| StepSales – Inbound | `jkSywgFAkTd5nmuJ` | Webhook `POST /webhook/stepsales-inbound` (Header-Auth, gleiches Secret wie Agent-Tools) | Anrufer zuordnen: `lookup_caller`, `link_inbound_call`, `create_inbound_lead` ([Vertrag](../../docs/contracts/inbound-webhook.md)), Quelle `src/inbound.ts` | Export 2026-11-26, Credential in n8n noch „Airtable – Lina Outbound“ (im Quelltext `StepSales Airtable`); kein Error-Workflow, kein Timeout gesetzt |

\* n8n akzeptiert einen Error-Workflow erst, wenn er veröffentlicht ist. Das Verknüpfen ist deshalb Teil der Aktivierung (Schritt 4 unten).

Die Cron-Zeiten begrenzen die Airtable-Aufrufe (Monatskontingent je Plan); die tatsächlichen Anrufzeiten steuert `Config.call_window_*` im Gate.

## Konfiguration

- `config/berufsfilter.json`: Suchbegriffe für den Lead-Pilot, vom Owner freigegeben (2026-11-27) ([ADR-0014](../../docs/adr/0014-lead-pilot-quellen-und-berufsfilter.md)).

## Lead-Workflows: Abweichungen (Stand Export 2026-11-30)

Die Quellen sind ein unveränderter Export des Live-Stands. Vor jeder Nutzung zu klären (Folgearbeit T5, [ADR-0015](../../docs/adr/0015-lead-intelligence-architektur.md)):

- **Lead-Stichprobe** nutzt noch meinestadt.de und kimeta.de und andere Suchbegriffe als `config/berufsfilter.json`. Freigegeben sind stellenanzeigen.de, StepStone und Indeed.
- **Lead-Stichprobe** nutzt die Apify-Community-Node `@apify/n8n-nodes-apify`; ADR-0014 sieht HTTP Request vor. Credential in n8n: „Apify account“ (im Export `StepSales Apify`).
- **Import** schreibt die Leads-Felder `Firmen-Schlüssel` und `Notizen Team`. Sie existieren live in Airtable, fehlten aber in `airtable/schema.json` (nachgetragen im Branch `feat/36-airtable-lead-tables`).
- **Import** nutzt in n8n noch die Credential „Airtable – Lina Outbound“ (im Export `StepSales Airtable`).
- Kein Sprachfilter (nur deutsche Anzeigen, Owner-Entscheidung D6) – folgt in T5.

## Lead-Quellen (T5)

`src/lead-quellen.ts` – „StepSales – Lead-Quellen (Apify)“, **generiert**: Vorlage `templates/lead-quellen.template.ts`, Generator `python n8n/workflows/scripts/gen_lead_quellen.py` (bettet `src/lib/lead-core.js`, `config/sources.json` und die Suchbegriffe aus `config/berufsfilter.json` ein). Ein Test prüft, dass die generierte Datei aktuell ist.

- Manuell. Je aktiver Quelle ein Apify-Lauf über den Apify-Node „Run actor and get dataset“ (Kostendeckel je Aufruf); StepStone/Indeed je Suchbegriff. Abweichung von ADR-0014 („HTTP Request“): der HTTP-Node mit der Credential „Apify account“ lieferte im Testlauf 2026-11-30 nur 403; der Apify-Node nutzt dieselbe Credential erfolgreich (wie Lead-Stichprobe).
- Schreibt **Quell-Läufe**, **Firmen** (bekannt → Update, neu → Anlegen), **Stellenanzeigen** (Upsert per `Anzeigen-Key`, mit Links). Legt **keine Leads** an, wählt nicht, setzt keine Eligibility.
- Quellen (`config/sources.json`): stellenanzeigen.de an (liefert Telefon/Kontakt), StepStone an (Telefon/Name nur aus dem Anzeigentext, Größe aus `company.employees`), **Indeed aus** (DE-Unterstützung des Actors `misceres/indeed-scraper` nicht belegt).
- Grenzen: Apify-Lauf-ID und Kosten werden nicht zurückgegeben → `Provider Run-ID` = eigene Lauf-ID, `Kosten USD` bleibt leer (Kostendeckel ist gesetzt). Bei bekannten **und** neuen Firmen im selben Lauf laufen „Firmen neu lesen“ und die Anzeigen zweimal (Upsert, daher ohne Dubletten).
- **Sperrliste:** `config/sperrliste.json` (Personaldienstleister, Konzerne; Entwurf, Owner ergänzt) wird beim Generieren eingebettet. Nach Änderung: Generator ausführen und Node „Aufbereiten“ in n8n aktualisieren.
- **Testmodus (Standard):** `config/sources.json` → `test_modus.aktiv = true`: nur die ersten 3 Suchbegriffe, stellenanzeigen.de max. 10 Anzeigen / 0,30 $, StepStone 3 je Begriff / 0,10 $ gesamt – zusammen unter 0,50 $. Lauf-IDs enthalten `test-`. Für den Normalbetrieb nach geprüftem Testlauf `aktiv` auf `false` setzen, `python n8n/workflows/scripts/gen_lead_quellen.py` ausführen und den Workflow in n8n aktualisieren.
- **In n8n angelegt 2026-11-30:** „StepSales – Lead-Quellen (Apify)“ `XTKudoj6KRgFuq69` (Projekt von Denis, inaktiv, nur manueller Trigger, nie ausgeführt). Credentials seit 2026-11-30: alle Airtable-Nodes „StepSales Airtable“ (`4mKooIbYfKHIPPlE`, PAT nur für StepSales), Apify-Node die vorhandene Credential „Apify account“ (Typ `apifyApi`).

## Bibliothek `src/lib/`

- `lead-core.js` (T4, [ADR-0015](../../docs/adr/0015-lead-intelligence-architektur.md)): reine Funktionen für Lead-Adapter – `normalizePosting` (Datenvertrag v1, nur freigegebene Quellen, nur deutsche Anzeigen), `companyKey`, `normPhone`, `normDomain`, `detectLanguage`, `groupCompanies` (Abgleich Domain → Name+PLZ → Telefon; gleicher Name ohne passende PLZ → `needs_review`, kein automatisches Zusammenführen). Wird an den Anfang der jeweiligen Code-Nodes kopiert; Tests: `agent/tests/test_lead_core.py`. T7: `extractSignals` (Signale mit Belegen, `possible_reach_gap` nur als Vermutung, ohne `now` Abbruch) und `scoreLead` (Gewichte laut Datenvertrag §5, Owner D4; nur Priorisierung). T8: `evaluateEligibility` (Pflicht-Gate, Datenvertrag §4: Telefon aus Anzeige, DNC Lead/Firma, früherer Einwand, Ausschlüsse inkl. Textsignale `detectExclusions`, >9 Anzeigen, Größe 10–249 bzw. unbekannt, nur freigegebene Quellen, nur Deutsch, Daten ≤30 Tage, aktiv rekrutierend; Fehler → `blocked`; Firmen-Abgleich `needs_review` → `needs_review`). T10: `routeStrategy` (deterministisch, erste Regel gewinnt: mehrere Portale → `multi_source_v1`, nur Karriereseite → `career_page_v1`, StepStone, Indeed, regional, stellenanzeigen, sonst `default_v1`; IDs = `agent/src/stepsales_agent/strategies.py`, per Test abgeglichen). T5: `mapApifyItem` (Feldzuordnung je Actor, Telefon/Ansprechpartner aus Anzeigentext). Verwendet in `src/lead-quellen.ts`; der Dispatcher prüft `Eligibility Status` noch nicht (Änderung braucht Freigabe).

## Eligibility-Gate im Dispatcher (2026-11-30, Owner-Freigabe)

„Find eligible leads“ und „Verify and reserve“ wählen echte Leads nur noch mit `Leads.Eligibility Status = eligible` ([ADR-0015](../../docs/adr/0015-lead-intelligence-architektur.md)). Leads mit `Testdaten` = an sind ausgenommen (nur interne Nummern). Leer, `blocked` oder `needs_review` = kein Anruf (fail-closed). In n8n als Version „Eligibility gate (ADR-0015)“ gespeichert, Workflow weiter inaktiv.

`src/dispatcher.ts` entspricht seit #57 dem Live-Stand (inkl. `Slot`/`retry_slots`, „Find active calls“ mit `Letzter Versuch`).

## Agent-Tools: Abgleich mit n8n (2026-12-01, #58)

`src/agent-tools.ts` war hinter der in n8n gespeicherten Version (Stand 2026-11-26) zurück. Nachgezogen, ohne n8n zu ändern:

- **„Validate request“:** akzeptiert zusätzlich den Agent-Namen `stepsales-inbound`.
- **„Outcome: decide“:** Wiederwahl nach `no_answer`/`voicemail` über `planRetry` statt fester `retry_hours`. Nächster Versuch am nächsten Anruftag im nächsten Zeitfenster (`Config.retry_slots`, `Leads.Slot`); nach `retry_wave_size` Versuchen (Standard 3) `retry_wave_pause_days` Pause (Standard 7) auf einem noch nicht genutzten Wochentag, danach alle `retry_wave2_gap_days` Anruftage (Standard 2); `Config.sperrtage` und `call_days` werden beachtet. Nach `max_attempts` (Standard jetzt 5 statt 3) wird der Lead mit Fehlernotiz gesperrt. Die Antwort enthält `next_attempt`.

Verglichen wurde über markante Textstellen je Code-Node, nicht Zeichen für Zeichen: außer diesen zwei Nodes wurde keine Abweichung gefunden. Ein vollständiger Export aus n8n steht aus. Diese Regel war der Ausgangspunkt für die neue Regel aus [ADR-0016](../../docs/adr/0016-wiederwahl-bei-nichterreichen.md).

## Wiederwahl bei Nichterreichen (ADR-0016, 2026-12-01, #58)

**Achtung, Abweichung:** Quelltext und n8n unterscheiden sich ab hier absichtlich. `src/agent-tools.ts` und `src/dispatcher.ts` enthalten die neue Regel; in n8n läuft bis zur Freigabe des Owners die alte Wellen-Regel.

„Outcome: decide“ plant nach `no_answer`/`voicemail` über `Leads.Versuche` (Versuche inklusive des laufenden Anrufs):

| Versuche | Nächster Versuch |
| --- | --- |
| 1, 5, 9 | am selben Tag im zweiten Fenster des Zyklus, frühestens `retry_min_gap_minutes` (90) nach dem ersten; passt das nicht mehr ins Fenster, am nächsten Anruftag |
| 2, 6, 10 | am übernächsten Anruftag (`retry_day_gap_workdays`), erstes Fenster des Zyklus |
| 4, 8 | neuer Zyklus: `retry_cycle_days` (7) Tage nach Tag 1, erstes Fenster des neuen Zyklus |
| 3, 7, 11 | wie 1, 5, 9 |
| 12 | kein weiterer Versuch: `Wählbar` aus, `Slot` leer, Fehlernotiz; `Status` = `inactive`, wenn der Lead noch `new` oder `reached` ist |

Fenster je Zyklus: `retry_cycle_windows`, Standard `0+1,1+2,0+2` (Indizes in `retry_slots`). `call_days` und `sperrtage` werden beachtet. Wirksame Obergrenze: das Minimum aus `Config.max_attempts` und `retry_cycles` × 4. Im Dispatcher ändert sich nur der Standard von `max_attempts` (12 statt 5).

Übernahme nach n8n (eigene Freigabe): beide Workflows aus dem Quelltext aktualisieren und im selben Schritt `Config.max_attempts` in Airtable von 5 auf 12 setzen.

## Rückruf absichern (#60, 2026-12-02)

Nur Quelltext, n8n unverändert und inaktiv.

- **Agent-Tools, „Outcome: decide“:** `callback_agreed` sperrt den Lead nicht mehr. `callback_iso` darf Zeitpunkt, Tag oder Woche sein; fehlt die Uhrzeit, gilt `Config.callback_default_time` (10:00), fehlt die Angabe, `callback_default_days` (7). Danach wird die Zeit in die Anrufzeiten gelegt. Regeln: [Vertrag](../../docs/contracts/tools-webhook.md#rückruf-log_call_outcome-mit-callback_agreed-60).
- **Ergebnisabgleich, Gruppe „Überfällige Rückrufe“:** Leads mit `Nächster Schritt = callback_agreed`, deren `Rückruf am` mehr als `callback_overdue_minutes` (30) zurückliegt (max. 7 Tage) und die seitdem nicht gewählt wurden → Eintrag im Fehler-Log (`Stufe = error`, Upsert über `Kurztext`, daher einmal je Lead und Rückrufzeit). Den Alert per Mail/Telegram sendet erst der Baustein aus #64.
- Standardwerte 10:00 und 7 Tage sind ein Vorschlag; Bestätigung durch Denis offen (#60).

## Sofort nachfüllen und Obergrenze der Leitungen (ADR-0020, 2026-12-01, #59)

**Achtung, Abweichung:** `src/dispatcher.ts` und `src/agent-tools.ts` enthalten den neuen Stand; in n8n läuft bis zur Freigabe des Owners der alte. Entscheidung und Begründung: [ADR-0020](../../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md).

| Workflow | Änderung im Quelltext |
| --- | --- |
| Dispatcher | zweiter Auslöser „On call ended“ (Execute Workflow Trigger); der Cron bleibt |
| Dispatcher | „Gate“: Leitungen = `min(max_parallel_calls, max_parallel_hard_limit)`, Standard-Deckel 3, nie über 20; gibt `started_at` und `settle_seconds` aus |
| Dispatcher | „Verify and reserve“ schreibt die Kennung `Leads.Reservierung` und reserviert nichts, wenn der Lauf schon zu lange braucht |
| Dispatcher | neu „Settle“ (Wait), „Re-check kill switch“ (liest `dial_enabled` nach dem Warten erneut) und „Read reservations“ (alle laufenden Reservierungen); „Confirm reservation“ (Code) ersetzt „Read reservation back“ und die Abzweigung „Reservation confirmed?“ |
| Agent-Tools | neu „Outcome: refill lines“ nach „Outcome: update lead“: startet den Dispatcher, wartet nicht, Fehler ohne Wirkung auf die Antwort |

Geprüft: Tests in `agent/tests/test_n8n_workflows.py` (Deckel, zwei Läufe auf demselben Lead in beiden Schreibreihenfolgen, zwei Läufe auf verschiedenen Leads bei einer Leitung, langsamer Lauf, Stopp während der Wartezeit, Verdrahtung). `validate_workflow` (n8n-MCP, 2026-12-01): Dispatcher-Quelltext gültig, 25 Nodes. Für Agent-Tools wurde nur der neue Node mit seiner Verdrahtung als Ausschnitt validiert, nicht die ganze Datei; die vollständige Validierung gehört zur Übernahme.

Übernahme nach n8n (eigene Freigabe), in dieser Reihenfolge:

1. Airtable: Feld `Leads.Reservierung` (einzeiliger Text) anlegen; `airtable/schema.json` nachziehen. Optional `Config.max_parallel_hard_limit` anlegen (ohne den Schlüssel gilt 3).
2. Dispatcher aus dem Quelltext aktualisieren. Einstellung „This workflow can be called by“ so setzen, dass Agent-Tools ihn aufrufen darf.
3. Agent-Tools aus dem Quelltext aktualisieren (vorher die ganze Datei mit `validate_workflow` prüfen).
4. Die vier Prüfungen aus ADR-0020 („Vor der Aktivierung zu prüfen“) mit Testdaten ausführen und die Laufzeiten der Airtable-Nodes notieren.
5. Dashboard deployen (eigene Freigabe), damit es dieselbe Leitungszahl zeigt wie der Dispatcher.

Diese Übernahme lässt sich mit der aus dem Abschnitt „Wiederwahl bei Nichterreichen“ zusammenlegen: beide ändern dieselben zwei Workflows.

## Credentials (vom Owner in n8n anzulegen)

| Name in n8n | Typ | Wofür | Hinweis |
| --- | --- | --- | --- |
| StepSales Airtable | Airtable Personal Access Token | alle Airtable-Nodes | Token **nur** für Base `appLXW1HK6fe213yO`, Scopes `data.records:read`, `data.records:write` |
| StepSales Airtable | Airtable Personal Access Token | Lead-Quellen (angelegt 2026-11-30, `4mKooIbYfKHIPPlE`) | übrige Workflows noch auf Lina umstellen |
| StepSales Tools Secret | Header Auth | Webhook „Tool call“ | Name `X-StepSales-Secret`, Wert = `N8N_TOOLS_WEBHOOK_SECRET` des Agents |
| StepSales Gmail | Gmail OAuth2 | Mail senden, Fehler-Stopp-Alarm | Konto laut `Config.absender_adresse` |
| StepSales Google Calendar | Google Calendar OAuth2 | `schedule_second_call` | Kalender laut `Config.kalender_id` |
| StepSales LiveKit (Dispatcher) | JWT (Passphrase, HS256) | Token für `CreateDispatch` | Secret = API-Secret des LiveKit-Projekts StepSales |

**Achtung:** Beim Anlegen hat n8n den Airtable-Nodes automatisch die Credential „Airtable – Lina Outbound“ und dem Token-Node „LiveKit lina-oai“ zugewiesen. Beide gehören zu anderen Projekten. Ein Testlauf hat gezeigt, dass der Lina-Token keinen Zugriff auf die StepSales-Base hat (403). Vor jeder Aktivierung müssen alle Nodes auf die StepSales-Credentials umgestellt werden (Schritt 2).

## Neue Config-Schlüssel (in Airtable `Config` anzulegen)

| Schlüssel | Pflicht | Bedeutung |
| --- | --- | --- |
| `livekit_api_key` | ja, für den Dispatcher | API-Key-ID des LiveKit-Projekts (kein Secret). Fehlt sie, bricht der Dispatcher mit Fehler ab. |
| `livekit_http_url` | nein | Standard `https://stepsalesv2-walghbs5.livekit.cloud` |
| `sperrtage` | nein | Tage ohne Anrufe, `YYYY-MM-DD,YYYY-MM-DD` (z. B. Feiertage) |
| `max_parallel_hard_limit` | nein | Obergrenze für `max_parallel_calls`, Standard 3, im Code nie über 20 (#59, ADR-0020) |
| `alarm_email` | nein | Empfänger der Fehler-Stopp-Mail; sonst `absender_adresse` |

## Aktivierung (erst nach „bestätige“, Stufe 4)

1. Credentials oben anlegen; Config-Schlüssel `livekit_api_key` eintragen; `mail_signatur` füllen (sonst blockiert jede Mail).
2. In allen sechs Workflows die Credentials auf die StepSales-Credentials umstellen und prüfen, dass keine Lina-Credential mehr zugewiesen ist.
3. Fehler-Stopp veröffentlichen.
4. Fehler-Stopp als Error-Workflow bei Agent-Tools, Dispatcher und Ergebnisabgleich setzen.
5. Mail senden und Agent-Tools veröffentlichen. Webhook-URL `https://n8n.activi.io/webhook/stepsales-tools` als `N8N_TOOLS_WEBHOOK_URL` beim Agent setzen.
6. Tools mit echtem Aufruf prüfen (Testdaten-Lead, siehe unten).
7. Ergebnisabgleich und Follow-up-Sequenz veröffentlichen.
8. Dispatcher veröffentlichen – `dial_enabled` bleibt `false`, bis der erste Testanruf freigegeben ist ([Kill-Switch-Runbook](../../docs/runbooks/kill-switch.md)).

## Geprüft (Stufe 3, mit Pin-Daten, ohne Airtable-Zugriff)

| Workflow | Fall | Ergebnis |
| --- | --- | --- |
| Agent-Tools | `create_offer` 15 % bei Max 10 % | `discount_too_high`, nichts geschrieben |
| Agent-Tools | `create_offer` 5 % mit Begründung | Endpreis 1415,50 €, Angebot-ID = Idempotency-Key, Lead → `proposal_pending` |
| Agent-Tools | `log_call_outcome` `dnc_requested` | Anruf gespeichert, Lead `dnc`, DNC an, Wählbar aus |
| Agent-Tools | falscher Idempotency-Key | 400 `bad_request` |
| Agent-Tools | `get_packages` | aktive Pakete, Rabattgrenze 10 % als Fallback |
| Agent-Tools | `qualify_lead` | Score 95 nach v1-Regeln, Status `qualified`, `current_channels` als ignoriert gemeldet |
| Agent-Tools | `schedule_second_call` | Termin in Anrufzeiten, Lead `second_call_scheduled`, Nächster Versuch = Termin |
| Agent-Tools | `send_followup` offer | Variablen korrekt (Preis „1.415,50 €“), Angebot → `sent` |
| Mail senden | Signatur leer | blockiert `placeholder_missing: signatur` |
| Mail senden | Signatur gesetzt | Betreff/Text vollständig gerendert |
| Dispatcher | `dial_enabled = false` | Lauf endet im Gate, keine weiteren Zugriffe |
| Dispatcher | Zweittermin + Neu-Lead + ungültige Nummer | Zweittermin zuerst (mit Gesprächsstand), ungültige Nummer übersprungen, A/B gesetzt |
| Follow-up-Sequenz | drei Angebote | FU2 fällig, zu frisch → nichts, abgelaufen → FU2 übersprungen, FU3 |
| Ergebnisabgleich | zwei hängende Anrufe, ein Lead | beide `failed`, Lead einmal gesperrt |
| Agent-Tools | `schedule_second_call` ohne `topic` | `topic_missing` |
| Mail senden | Wiederholung, FU-ID `planned` < 5 Min. | `status: sending`, kein zweiter Versand |
| Ergebnisabgleich | Zweittermin ohne / mit Gespräch | `rescheduled` + Lead gesperrt / `done` |

Noch nicht geprüft: echte Airtable-, Gmail-, Kalender- und LiveKit-Aufrufe (fehlende Credentials, Stufe 4).
