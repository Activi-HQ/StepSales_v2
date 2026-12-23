# Airtable-API-Verbrauch: Zählung am Quelltext, Hochrechnung, Überwachung

- **Stand:** 2026-12-10, Issue #226. Grundlage: `main` bei `c9449b9` mit dem Stand aus #231 (PR #296): „Mail senden“ liest seitdem zusätzlich das Angebot und dessen Aktion, die „Follow-up-Sequenz“ zusätzlich Kampagnen und Aktionen. Seit #223 liest der „Tagesbericht“ je Lauf 11 statt 5 Anfragen (Kampagnen, Leitfäden, Aktionen, wählbare Leads, Angebote der Zahlungen, mit dem Folge-PR dazu das Platzhalter-Paket); „Alert“ ist unverändert. Seit #224 (2026-12-14) liest der „Tagesbericht“ je Lauf zusätzlich die Testanrufe („Find test calls“, eine Anfrage); die erzeugten Tabellen sind nachgezogen, die Zahlen im Fließtext nicht. Erste Fassung: `main` bei `b6d3da2`.
- **Was das ist:** eine Zählung am Quelltext (`n8n/workflows/src/*.ts`, `dashboard/src/`) und eine Hochrechnung. **Keine Messung:** Für dieses Dokument wurde nichts in Airtable gelesen und nichts in n8n aufgerufen oder gezählt. Den tatsächlichen Monatswert kann nur Denis in Airtable ablesen (Abschnitt 8).
- **Was nicht geändert wurde:** kein Workflow, kein Zeitplan, kein Feld. Jeder Vorschlag aus Abschnitt 7 ist ein eigenes Ticket und braucht vor der Übernahme nach n8n ein „bestätige“.

Jede Zahl gehört zu einer von drei Arten:

| Art | Bedeutung |
| --- | --- |
| **gezählt** | steht im Quelltext: Nodes, Operation, `returnAll`, `executeOnce`, Cron-Ausdruck, Anrufzeiten |
| **belegt** | steht in der Doku von Airtable oder im Quelltext des n8n-Airtable-Nodes (Abschnitt 2 und 3) |
| **Annahme** | erst der Betrieb zeigt sie: Anrufe je Tag, Gespräche, Tool-Aufrufe (Abschnitt 6) |

## 1. Kurzfassung

1. **Die Grenze (belegt):** Team-Tarif, 100.000 API-Aufrufe je Workspace und Kalendermonat, geteilt mit den anderen Bases des Workspace. 5 Anfragen je Sekunde und Base, in jedem Tarif. Über der Monatsgrenze sperrt Airtable nicht, sondern drosselt auf 2 Anfragen je Sekunde bis zum Monatswechsel.
2. **Heute (gezählt und Annahme):** In n8n laufen laut `n8n/workflows/README.md` nur „Alert“, „Tagesbericht“ und „Inbound“. „Alert“ allein braucht 17.280 Aufrufe im Monat (144 Läufe je Tag × 4 Anfragen × 30 Tage). Dazu kommt das Dashboard: 480 Anfragen je Stunde, in der die Übersicht sichtbar offen ist.
3. **Alle Workflows aktiv, kein einziger Anruf (gezählt):** 66.542 Aufrufe im Monat bei ausgeschaltetem Kill-Switch, 76.794 bei eingeschaltetem Wählen ohne wählbaren Lead. Darin steht „Vorschlag umsetzen“ mit 1.008 (Annahme: an jedem Arbeitstag warten Vorschläge auf die Entscheidung, dazu 8 Änderungen im Monat); ohne offene Vorschläge sind es 242. Dazu kommt seit #217 der stündliche Takt von „Lead-Quellen (TheirStack)“ mit 720. Mit einer Stunde Dashboard je Arbeitstag (Annahme, 10.560) sind es 77.102 bzw. 87.354, also 77 % bzw. 87 % der Grenze, bevor ein Anruf läuft. Die größten festen Verbraucher: „Nach Zahlung“ (25.920), „Dispatcher“ im Takt (13.200 bis 23.452), „Alert“ (17.280).
4. **Mit Anrufen (Annahme zum Tempo):** Jeder Wählversuch kostet rund 23 Anfragen, die im Quelltext feststehen (Sofort-Lauf des Dispatchers 16, Anrufergebnis 5, LiveKit-Ereignis 2), und mit Gespräch, Mails, Nachschub und Dashboard rund 35. Bei mehr Anrufen wird jeder Versuch teurer, weil zwei Abfragen des Dispatchers mit der Menge wachsen: rund 40 bei 186 Versuchen je Tag. Eine Leitung im langsamen Tempo (93 Versuche je Tag) kommt auf rund 191.700 Aufrufe im Monat, drei Leitungen im mittleren Tempo auf rund 708.700, fünf auf rund 1.246.600 (Tabelle D).
5. **Vorschläge (Abschnitt 7):** Fünf Änderungen senken den Verbrauch bei einer Leitung im mittleren Tempo von rund 278.000 auf rund 163.000. In die Grenze passen danach rund 83 bis 91 Wählversuche je Arbeitstag, wenn die anderen neun Bases nichts verbrauchen (Tabelle G). Das ist knapp eine Leitung im langsamen Tempo (93 Versuche je Tag).
6. **Folge:** Der Pilot passt in den Team-Tarif nur mit wenigen Anrufen je Tag und nur nach den Vorschlägen. Drei oder fünf Leitungen passen nicht hinein, auch nicht nach den Vorschlägen. Die Entscheidungsvorlage dazu steht in Abschnitt 9.
7. **Offen:** der gemessene Monatswert (Abschnitt 8). Er zeigt auch, wie viel die anderen Bases verbrauchen.

## 2. Grenzen laut Airtable (belegt)

Alle Seiten gelesen am 2026-12-10.

| Aussage | Quelle |
| --- | --- |
| 5 Anfragen je Sekunde und Base. 50 Anfragen je Sekunde für alle Tokens eines Nutzers zusammen. Wer darüber liegt, bekommt Status 429 und muss 30 Sekunden warten | [Rate limits](https://airtable.com/developers/web/api/rate-limits) |
| Team-Tarif: 100.000 API-Aufrufe je Workspace und Monat. Business und Enterprise Scale: keine Monatsgrenze, die 5 Anfragen je Sekunde und Base gelten weiter | [Managing API call limits in Airtable](https://support.airtable.com/docs/managing-api-call-limits-in-airtable), [Airtable plans overview](https://support.airtable.com/articles/2277136852-airtable-plans-overview) |
| Über der Grenze im Team-Tarif: „any API calls will slow down to 2 requests per second until the month resets“ | Managing API call limits |
| Die Zählung beginnt am ersten Tag jedes Kalendermonats neu (UTC) | Managing API call limits |
| Es zählen alle Aufrufe der Web-API, auch Schema-Abfragen, und Aufrufe von Werkzeugen Dritter, die über das eigene Konto laufen | Managing API call limits |
| Lesen: höchstens 100 Datensätze je Anfrage (`pageSize`, Standard 100). Die nächste Seite braucht eine weitere Anfrage mit `offset` | [List records](https://airtable.com/developers/web/api/list-records) |
| Team-Tarif: 50.000 Datensätze je Base, über alle Tabellen zusammen. Business: 125.000 | [Airtable workspace settings overview](https://support.airtable.com/articles/9157745778-airtable-workspace-settings-overview) |
| Preise bei jährlicher Zahlung: Team 20 $, Business 45 $ je Nutzer und Monat | [Pricing](https://airtable.com/pricing) |

Die Zahlen aus dem Ticket (100.000 je Workspace und Monat, 5 je Sekunde und Base) stimmen mit diesen Seiten überein. Neu gegenüber dem Ticket ist die Drosselung auf 2 Anfragen je Sekunde.

**Was die Drosselung für StepSales heißt (Folgerung, nicht belegt):** Ein Lauf des Dispatchers schickt 20 und mehr Anfragen direkt nacheinander, parallel dazu laufen Agent-Tools und das Dashboard (bis 3 Anfragen je Sekunde). Bei 2 Anfragen je Sekunde ist mit Status 429 zu rechnen. Ein Fehler im Dispatcher löst den Fehler-Stopp aus, der `dial_enabled` auf `false` setzt. Über der Monatsgrenze würde das Wählen also voraussichtlich immer wieder von selbst anhalten. Wie Airtable die Drosselung technisch umsetzt, steht nicht in der Doku.

**Nicht in der Doku gefunden:** eine Schnittstelle oder ein Antwort-Header mit dem Monatsverbrauch (Abschnitt 8). Ob Aufrufe über den Airtable-Konnektor von Claude mitzählen, steht dort nicht ausdrücklich; nach dem Satz über Werkzeuge Dritter ist damit zu rechnen.

Die „rund 180.000 im Monat“ aus dem Ticket („laut Doku vom 2026-12-06“) habe ich im Repo nicht gefunden. Zum Vergleich: Diese Zählung ergibt für eine Leitung im langsamen Tempo rund 191.700.

## 3. Wie gezählt wurde

**Regeln je Node (belegt am Quelltext des n8n-Airtable-Nodes, [`packages/nodes-base/nodes/Airtable/v2`](https://github.com/n8n-io/n8n/tree/master/packages/nodes-base/nodes/Airtable/v2), Zweig `master`, gelesen 2026-12-10):**

| Operation im Workflow | Anfragen | Stelle im n8n-Quelltext |
| --- | --- | --- |
| `search` mit `returnAll` (auch ohne Angabe: Standard ist `true`) | eine je 100 Treffer, mindestens eine | `transport/index.ts`, `apiRequestAllItems`: `query.pageSize = 100`, Schleife über `offset` |
| `search` mit `limit` | eine | `search.operation.ts`: `maxRecords`, ein Aufruf |
| `get`, `create`, `deleteRecord` | eine je Eintrag | je Eintrag ein `apiRequest` |
| `update` mit Abgleich über `id` | eine je Eintrag | `update.operation.ts`: je Eintrag ein `batchUpdate` mit einem Datensatz |
| `update` ohne `id` | zusätzlich vorher die ganze Tabelle | kommt im Repo nicht vor; ein Test stellt das sicher |
| `upsert` | eine je Eintrag | `upsert.operation.ts`: je Eintrag ein `batchUpdate` |
| `executeOnce: true` | der Node läuft einmal, egal wie viele Einträge ankommen | Einstellung im Workflow (gezählt) |

Der Node bündelt beim Schreiben also nicht: 55 Leads zu aktualisieren sind 55 Anfragen, obwohl Airtable 10 Datensätze je Anfrage annähme.

**Annahme:** n8n.activi.io verhält sich wie dieser Quelltext. Die Version auf dem Server wurde nicht nachgesehen (kein Aufruf gegen n8n).

**Wege (von Hand gelesen, per Test abgesichert):** Welche Nodes auf welchem Weg laufen, steht in `PATHS` in `agent/tests/airtable_calls.py`, gelesen aus den Verbindungen am Ende jeder Workflow-Datei. Ein Zweig endet, wenn ein Node nichts ausgibt und `alwaysOutputData` nicht gesetzt ist. Deshalb kostet zum Beispiel ein Dispatcher-Lauf ohne wählbaren Lead 4 Anfragen und nicht 9.

**Stand im Quelltext, nicht in n8n:** Gezählt ist `main`. In n8n fehlen dem Dispatcher noch die vier Abfragen für Kampagnen (#212), dem Inbound drei (#214), „Mail senden“ zwei („Find offer“, „Find action“) und der Follow-up-Sequenz zwei („Find campaigns“, „Find actions“; beide #231), dem Tagesbericht sechs („Find paid offers“, „Find campaigns“, „Find guides“, „Find actions“, „Find dialable leads“, „Find placeholder packages“; #223); bis zur Übernahme kosten diese Läufe dort entsprechend weniger. Aktiv sind in n8n laut README nur „Alert“, „Tagesbericht“ und „Inbound“. „Vorschlag umsetzen“ ist in n8n angelegt und inaktiv, noch ohne den Vermerk vor dem Schreiben (#205); in den Summen steht er mit 1.008 Anfragen im Monat (Annahme, Abschnitt 6).

## 4. Tabellen (erzeugt)

Die Tabellen A bis G erzeugt `agent/tests/airtable_calls.py` aus dem Quelltext. Ein Test schlägt fehl, wenn sie nicht mehr zum Quelltext passen (Abschnitt 11).

<!-- airtable-calls:begin (erzeugt von agent/tests/airtable_calls.py, nicht von Hand) -->

### Tabelle A: Workflows, Auslöser und Anfragen je Lauf (gezählt)

| Workflow | Auslöser | Läufe je Arbeitstag / Wochenendtag | Airtable-Nodes (lesen / schreiben) | direkte HTTP-Aufrufe | ruft auf | üblicher Weg | längster Weg |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Agent-Tools | Webhook | nach Bedarf | 30 (18 / 12) | 0 | Dispatcher, Mail senden, Zahlung | 5 (log_call_outcome (der Sofort-Lauf des Dispatchers danach zählt eigens)) | 14 (send_payment_link, Versand durch Stripe scheitert) |
| Alert | Zeitplan `*/10 * * * *` | 144 / 144 | 6 (4 / 2) | 0 | – | 4 (nichts zu melden) | 6 (ein neuer Eintrag, eine Meldung) |
| Anzeigentext nachtragen (einmalig) | manuell | nach Bedarf | 4 (2 / 2) | 0 | – | 424 (Nachtrag (einmalig, erledigt)) | 424 (Nachtrag (einmalig, erledigt)) |
| Dispatcher | Zeitplan `*/2 8-17 * * 1-5`, Sub-Workflow | 300 / 0, sonst nach Bedarf | 21 (17 / 4) | 0 | – | 13 (Anrufzeit, alle Leitungen belegt) | 21 (wählt, LiveKit lehnt ab (danach Fehler-Stopp)) |
| Ergebnisabgleich | Zeitplan `*/10 8-19 * * 1-5` | 72 / 0 | 11 (6 / 5) | 0 | – | 5 (nichts zu tun) | 11 (je ein hängender Anruf, verpasster Zweittermin, überfälliger Rückruf) |
| Fehler-Stopp | Fehler | nach Bedarf | 2 (1 / 1) | 0 | – | 2 (Wählen abschalten) | 2 (Wählen abschalten) |
| Follow-up-Sequenz | Zeitplan `0 10 * * 1-5` | 1 / 0 | 7 (7 / 0) | 0 | Mail senden | 7 (Angebote da, kein Follow-up fällig) | 15 (ein Follow-up fällig) |
| Import Stichprobe → Leads | manuell | nach Bedarf | 2 (1 / 1) | 0 | – | 201 (Stichprobe importieren) | 201 (Stichprobe importieren) |
| Inbound | Webhook | nach Bedarf | 17 (11 / 6) | 0 | – | 10 (lookup_caller, Anrufer bekannt) | 10 (lookup_caller, Anrufer bekannt) |
| Kampagnen-Import | Webhook | nach Bedarf | 11 (4 / 7) | 1 | – | 4 (nur prüfen, oder die Kampagne gibt es schon und es wurde nichts gewählt) | 59 (neue Kampagne anlegen) |
| Lead-Quellen (TheirStack) | manuell, Webhook, Zeitplan `5 * * * *` | 24 / 24, sonst nach Bedarf | 19 (8 / 11) | 1 | – | 1 (Zeitplan, nicht fällig oder Scraping aus) | 1.089 (Import aus TheirStack) |
| Lead-Quellen (Apify) | manuell | nach Bedarf | 6 (2 / 4) | 0 | – | 305 (Import aus Apify) | 305 (Import aus Apify) |
| Lead-Stichprobe (Apify) | manuell | nach Bedarf | 0 | 0 | – | 0 | 0 |
| Leads aus Firmen | manuell | nach Bedarf | 8 (6 / 2) | 0 | – | 65 (Leads berechnen) | 65 (Leads berechnen) |
| LiveKit-Ereignisse | Webhook | nach Bedarf | 13 (7 / 6) | 0 | Dispatcher | 2 (room_finished, Ergebnis liegt vor) | 7 (room_finished ohne Ergebnis (der Sofort-Lauf des Dispatchers danach zählt eigens)) |
| Löschfrist Leads | Zeitplan `15 3 * * *` | 1 / 1 | 10 (5 / 5) | 0 | – | 6 (Probelauf) | 10 (ein Lead mit Anzeige, Anruf und Follow-up fällig) |
| Mail senden | Sub-Workflow | nach Bedarf | 10 (6 / 4) | 0 | – | 8 (Mail gesendet) | 8 (Mail gesendet) |
| Nach Zahlung | Zeitplan `*/10 * * * *`, Formular | 144 / 144, sonst nach Bedarf | 15 (9 / 6) | 1 | Mail senden | 6 (Zeitplan, nichts zu tun) | 18 (Zeitplan, eine neue Zahlung) |
| Tagesbericht | Zeitplan `30 7 * * 1-5` | 1 / 0 | 17 (16 / 1) | 0 | – | 16 (Bericht, kein neuer Hinweis je Kampagne) | 17 (Bericht, ein neuer Hinweis je Kampagne) |
| TheirStack-Eingang | Webhook | nach Bedarf | 1 (0 / 1) | 0 | – | 1 (Falsche Signatur (höchstens einmal je Stunde protokolliert)) | 1 (Falsche Signatur (höchstens einmal je Stunde protokolliert)) |
| TheirStack-Import | Zeitplan `7 * * * *`, Zeitplan `41 6 * * *` | 24 / 24 + 1 / 1 | 12 (5 / 7) | 1 | – | 314 (Sammel-Import aus dem Webhook-Puffer (höchstens 100 Ereignisse)) | 314 (Sammel-Import aus dem Webhook-Puffer (höchstens 100 Ereignisse)) |
| Transkript ablegen | Webhook | nach Bedarf | 1 (1 / 0) | 0 | – | 1 (Transkript eines Gesprächs ablegen) | 1 (Transkript eines Gesprächs ablegen) |
| Vorschlag umsetzen | Zeitplan `20 8-18 * * 1-5`, manuell | 11 / 0, sonst nach Bedarf | 9 (5 / 4) | 0 | – | 1 (kein offener Vorschlag) | 9 (ein Vorschlag angenommen, eine Regel geändert) |
| Zahlung | Sub-Workflow, Webhook, Zeitplan `30 8 * * 1-5` | 1 / 0, sonst nach Bedarf | 20 (8 / 12) | 0 | – | 1 (täglicher Abgleich, nichts auffällig) | 11 (Rechnung anlegen, Versand durch Stripe scheitert) |

Dispatcher im Takt: 300 Läufe je Arbeitstag, davon 233 in der Anrufzeit (09:00 bis 16:45 Uhr, Standard im „Gate“) und 67 davor oder danach.

### Tabelle B: alle Wege (gezählt)

Je Node in Klammern die Anfragen. „je k“ heißt: eine Anfrage je Eintrag bzw. je 100 Treffer. Die Variable steht hier auf 1, bei den manuellen Importen auf der Beispielmenge aus `EXAMPLE_VARS`.

| Workflow | Weg | Anfragen | Rechnung |
| --- | --- | --- | --- |
| Agent-Tools | report_error, technische Fehler (#697) (`report_error`) | 1 | Error report: store (1) |
| Agent-Tools | get_packages (`get_packages`) | 4 | Load config (1) + Get lead (1) + Find call (1) + List active packages (1) |
| Agent-Tools | qualify_lead (`qualify_lead`) | 4 | Load config (1) + Get lead (1) + Find call (1) + Qualify: update lead (1) |
| Agent-Tools | kanaele_empfehlen (`kanaele_empfehlen`) | 6 | Load config (1) + Get lead (1) + Find call (1) + Channels: find actions (1) + List active channels (1) + Channels: find statements (1) |
| Agent-Tools | kanaele_empfehlen mit Tabelle Empfehlungsregeln (`kanaele_empfehlen_rules`) | 7 | Load config (1) + Get lead (1) + Find call (1) + Channels: find actions (1) + List active channels (1) + Channels: find statements (1) + Channels: find rules (1) |
| Agent-Tools | kanal_suchen (ganzer Katalog, 198 Einträge) (`kanal_suchen`) | 6 | Load config (1) + Get lead (1) + Find call (1) + Search: list catalog (2) + Channels: find statements (1) |
| Agent-Tools | create_offer, neues Angebot (`create_offer`) | 9 | Load config (1) + Get lead (1) + Find call (1) + Offer: find existing (1) + Offer: find package (1) + Offer: find channels (1) + Offer: find actions (1) + Offer: create record (1) + Offer: update lead (1) |
| Agent-Tools | send_followup, Mail geht raus (`send_followup`) | 15 | Load config (1) + Get lead (1) + Find call (1) + Follow-up: find offer (1) + Follow-up: list packages (1) + Follow-up: list channels (1) + Mail senden (8) + Follow-up: mark offer sent (1) |
| Agent-Tools | schedule_second_call mit Bestätigungsmail (`schedule_second_call`) | 14 | Load config (1) + Get lead (1) + Find call (1) + Appointment: find existing (1) + Appointment: create record (1) + Appointment: update lead (1) + Mail senden (8) |
| Agent-Tools | send_payment_link, Rechnung entsteht (`send_payment_link`) | 13 | Load config (1) + Get lead (1) + Find call (1) + Zahlung (10) |
| Agent-Tools | send_payment_link, Versand durch Stripe scheitert (`send_payment_link_failed`) | 14 | Load config (1) + Get lead (1) + Find call (1) + Zahlung (11) |
| Agent-Tools | save_billing_address (`save_billing_address`) | 4 | Load config (1) + Get lead (1) + Find call (1) + Billing address: update lead (1) |
| Agent-Tools | log_call_outcome (der Sofort-Lauf des Dispatchers danach zählt eigens) (`log_call_outcome`) | 5 | Load config (1) + Get lead (1) + Find call (1) + Outcome: store call (1) + Outcome: update lead (1) |
| Agent-Tools | log_call_outcome, eingehender Anruf eines Leads mit Kampagne (#639) (`log_call_outcome_inbound`) | 6 | Load config (1) + Get lead (1) + Find call (1) + Outcome: find campaign (1) + Outcome: store call (1) + Outcome: update lead (1) |
| Agent-Tools | log_call_outcome, Person möchte einen Menschen sprechen (#637) (`log_call_outcome_human`) | 6 | Load config (1) + Get lead (1) + Find call (1) + Outcome: store call (1) + Outcome: update lead (1) + Outcome: log human request (1) |
| Agent-Tools | log_call_outcome mit offenen Fragen (#611) (`log_call_outcome_questions`) | 6 | Load config (1) + Get lead (1) + Find call (1) + Outcome: store call (1) + Outcome: update lead (1) + Outcome: store open questions (1) |
| Alert | nichts zu melden (`quiet`) | 4 | Load config (1) + Find recent log (1) + Find failed mails (1) + Find calls without result (1) |
| Alert | ein neuer Eintrag, eine Meldung (`alert`) | 6 | Load config (1) + Find recent log (1) + Find failed mails (1) + Find calls without result (1) + Write new log entries (1, je d) + Mark alerts sent (1, je a) |
| Anzeigentext nachtragen (einmalig) | Nachtrag (einmalig, erledigt) (`backfill`) | 424 | Stellenanzeigen lesen (3, je pa) + Firmen lesen (3, je pf) + Anzeige aktualisieren (216, je ads) + Firma aktualisieren (202, je known) |
| Dispatcher | Kill-Switch aus, außerhalb der Anrufzeit oder Sperrtag (`gate_closed`) | 3 | Load config (1) + Write heartbeat (1) + Find offerable channels (1) |
| Dispatcher | Anrufzeit, kein wählbarer Lead (`no_lead`) | 6 | Load config (1) + Write heartbeat (1) + Find offerable channels (1) + Find active calls (1, je pa) + Find campaigns (1) + Find eligible leads (1) |
| Dispatcher | Anrufzeit, alle Leitungen belegt (`lines_full`) | 13 | Load config (1) + Write heartbeat (1) + Find offerable channels (1) + Find active calls (1, je pa) + Find campaigns (1) + Find eligible leads (1) + Find priority leads (1) + Find due appointments (1) + Find guides (1) + Find actions (1) + Find calls today (1, je pc) + Find blocked leads (1) + Find blocked companies (1) |
| Dispatcher | wählt k Leads (`dial`) | 20 | Load config (1) + Write heartbeat (1) + Find offerable channels (1) + Find active calls (1, je pa) + Find campaigns (1) + Find eligible leads (1) + Find priority leads (1) + Find due appointments (1) + Find guides (1) + Find actions (1) + Find calls today (1, je pc) + Find blocked leads (1) + Find blocked companies (1) + Re-read lead (1, je k) + Reserve lead (1, je k) + Re-check kill switch (1) + Read reservations (1) + Find first calls (1) + Find postings (1) + Create call record (1, je k) |
| Dispatcher | wählt, LiveKit lehnt ab (danach Fehler-Stopp) (`dial_failed`) | 21 | Load config (1) + Write heartbeat (1) + Find offerable channels (1) + Find active calls (1, je pa) + Find campaigns (1) + Find eligible leads (1) + Find priority leads (1) + Find due appointments (1) + Find guides (1) + Find actions (1) + Find calls today (1, je pc) + Find blocked leads (1) + Find blocked companies (1) + Re-read lead (1, je k) + Reserve lead (1, je k) + Re-check kill switch (1) + Read reservations (1) + Find first calls (1) + Find postings (1) + Create call record (1, je k) + Dispatch failed: mark lead (1, je k) |
| Ergebnisabgleich | nichts zu tun (`quiet`) | 5 | Load config (1) + Find calls without result (1) + Find missed appointments (1) + Load callback config (1) + Find overdue callbacks (1) |
| Ergebnisabgleich | je ein hängender Anruf, verpasster Zweittermin, überfälliger Rückruf (`all`) | 11 | Load config (1) + Find calls without result (1) + Find missed appointments (1) + Load callback config (1) + Find overdue callbacks (1) + Mark calls failed (1, je k) + Lock leads for review (1, je k) + Find second calls (1) + Mark appointments rescheduled (1, je m) + Lock leads with missed appointment (1, je m) + Log overdue callbacks (1, je c) |
| Fehler-Stopp | Wählen abschalten (`stop`) | 2 | Load config (1) + Turn off dialing (1) |
| Follow-up-Sequenz | kein versendetes Angebot (`no_offers`) | 2 | Load config (1) + Find sent offers (1) |
| Follow-up-Sequenz | Angebote da, kein Follow-up fällig (`nothing_due`) | 7 | Load config (1) + Find sent offers (1) + Find follow-ups (1) + Find open leads (1) + List packages (1) + Find campaigns (1) + Find actions (1) |
| Follow-up-Sequenz | ein Follow-up fällig (`one_due`) | 15 | Load config (1) + Find sent offers (1) + Find follow-ups (1) + Find open leads (1) + List packages (1) + Find campaigns (1) + Find actions (1) + Mail senden (8) |
| Import Stichprobe → Leads | Stichprobe importieren (`import`) | 201 | Alle Leads lesen (1, je pl) + Neue Leads anlegen (200, je new) |
| Inbound | lookup_caller, Anrufer bekannt (`lookup_known`) | 10 | Load config (1) + Find call (1) + Find campaigns (1) + Find guides (1) + Find actions (1) + Lookup: find caller (1) + Lookup: find leads (1) + Lookup: find postings (1) + Lookup: store call (1) + Lookup: block dispatcher (1) |
| Inbound | link_inbound_call (`link`) | 9 | Load config (1) + Find call (1) + Find campaigns (1) + Find guides (1) + Find actions (1) + Link: get lead (1) + Link: find posting (1) + Link: store call (1) + Link: block dispatcher (1) |
| Inbound | create_inbound_lead, neuer Lead (`create`) | 8 | Load config (1) + Find call (1) + Find campaigns (1) + Find guides (1) + Find actions (1) + Create: find by phone (1) + Create: lead record (1) + Create: store call (1) |
| Kampagnen-Import | nur prüfen, oder die Kampagne gibt es schon und es wurde nichts gewählt (`check`) | 4 | Kampagne suchen (1) + Leitfäden lesen (1) + Lead-Regeln lesen (1) + Aktionen lesen (1) |
| Kampagnen-Import | neue Kampagne anlegen (`create`) | 59 | Kampagne suchen (1) + Leitfäden lesen (1) + Lead-Regeln lesen (1) + Aktionen lesen (1) + Kampagne anlegen (1) + Aufnahme-Datei anhängen (1, HTTP) + Leitfäden anlegen (20, je lf) + Lead-Regel anlegen (1) + Aktionen anlegen (30, je ak) + Kampagne abschließen (1) + Import protokollieren (1) |
| Kampagnen-Import | vorhandenen Entwurf ergänzen (`add`) | 59 | Kampagne suchen (1) + Leitfäden lesen (1) + Lead-Regeln lesen (1) + Aktionen lesen (1) + Kampagne ergänzen (1) + Aufnahme-Datei anhängen (1, HTTP) + Leitfäden anlegen (20, je lf) + Lead-Regel anlegen (1) + Aktionen anlegen (30, je ak) + Kampagne abschließen (1) + Import protokollieren (1) |
| Lead-Quellen (TheirStack) | Import aus TheirStack (`import`) | 1.089 | Config lesen (1) + Sperre setzen (1) + Sperren lesen (1) + Kampagnen lesen (1) + Lead-Regeln lesen (1) + Stellenanzeigen lesen (3, je pa) + Quell-Läufe des Monats lesen (1, je pm) + Quell-Läufe vormerken (5, je runs) + Firmen lesen (3, je pf) + Quell-Läufe speichern (5, je runs) + Firma aktualisieren (51, je known) + Firma anlegen (200, je new) + Firmen neu lesen (10, je pf_again) + Stellenanzeigen speichern (536, je ads_written) + Datensatz hochladen (268, HTTP) + Lauf protokollieren (1) + Sperre lösen (1) |
| Lead-Quellen (TheirStack) | Nur zählen (Webhook oder Zeitplan ohne scraping_schreiben) (`count_only`) | 10 | Config lesen (1) + Sperre setzen (1) + Sperren lesen (1) + Kampagnen lesen (1) + Lead-Regeln lesen (1) + Stellenanzeigen lesen (3, je pa) + Quell-Läufe des Monats lesen (1, je pm) + Sperre lösen (1) |
| Lead-Quellen (TheirStack) | Zeitplan, nicht fällig oder Scraping aus (`tick_idle`) | 1 | Config lesen (1) |
| Lead-Quellen (TheirStack) | Webhook abgelehnt (Scraping aus) (`start_refused`) | 2 | Config lesen (1) + Abbruch protokollieren (1) |
| Lead-Quellen (TheirStack) | Abbruch, weil ein anderer Lauf die Sperre hat (`locked`) | 5 | Config lesen (1) + Sperre setzen (1) + Sperren lesen (1) + Sperre-Abbruch protokollieren (1) + Sperre lösen (1) |
| Lead-Quellen (TheirStack) | Automatischer Start, jede Regel durch Deckel oder fehlenden Wert gestoppt (`plan_stopped`) | 11 | Config lesen (1) + Sperre setzen (1) + Sperren lesen (1) + Kampagnen lesen (1) + Lead-Regeln lesen (1) + Stellenanzeigen lesen (3, je pa) + Quell-Läufe des Monats lesen (1, je pm) + Planung melden (1) + Sperre lösen (1) |
| Lead-Quellen (Apify) | Import aus Apify (`import`) | 305 | Firmen lesen (3, je pf) + Quell-Läufe speichern (2, je runs) + Firma aktualisieren (14, je known) + Firma anlegen (80, je new) + Firmen neu lesen (6, je pf_again) + Stellenanzeigen speichern (200, je ads_written) |
| Leads aus Firmen | Leads berechnen (`build`) | 65 | Firmen lesen (3, je pf) + Stellenanzeigen lesen (3, je pa) + Leads lesen (1, je pl) + Kampagnen lesen (1) + Lead-Regeln lesen (1) + Config lesen (1) + Lead aktualisieren (55, je known) + Lead anlegen (0, je new) |
| LiveKit-Ereignisse | room_finished, Ergebnis liegt vor (`result_known`) | 2 | Find reserved lead (1) + Find call (1) |
| LiveKit-Ereignisse | room_finished ohne Ergebnis (der Sofort-Lauf des Dispatchers danach zählt eigens) (`release`) | 7 | Find reserved lead (1) + Find call (1) + Re-check call (1) + Re-check lead (1) + Mark call failed (1) + Re-check lead after call (1) + Release lead (1) |
| LiveKit-Ereignisse | Ergebnis kam beim Markieren an (#282): Lead bleibt frei, Eintrag im Fehler-Log (`late_outcome`) | 7 | Find reserved lead (1) + Find call (1) + Re-check call (1) + Re-check lead (1) + Mark call failed (1) + Re-check lead after call (1) + Write late outcome log (1) |
| LiveKit-Ereignisse | Merkmal dnc_pending, Sperre steht schon (#532) (`dnc_ok`) | 2 | DNC: find call (1) + DNC: find leads (1) |
| LiveKit-Ereignisse | Merkmal dnc_pending, Sperre fehlt: nachtragen und Fehler-Log (#532) (`dnc_repair`) | 5 | DNC: find call (1) + DNC: find leads (1) + DNC: lock lead (1) + DNC: store call result (1) + DNC: write log (1) |
| Löschfrist Leads | Probelauf (`dry_run`) | 6 | Load config (1) + Find leads (1, je pl) + Find ads (1, je pa) + Find calls (1) + Find follow-ups (1) + Log run (1) |
| Löschfrist Leads | ein Lead mit Anzeige, Anruf und Follow-up fällig (`delete`) | 10 | Load config (1) + Find leads (1, je pl) + Find ads (1, je pa) + Find calls (1) + Find follow-ups (1) + Log run (1) + Clear ad data (1, je n) + Clear personal data (1, je n) + Clear call data (1, je n) + Clear follow-up recipient (1, je n) |
| Mail senden | Mail gesendet (`sent`) | 8 | Load config (1) + Find template (1) + Find existing follow-up (1) + Get lead (1) + Find offer (1) + Find action (1) + Claim follow-up (1) + Store sent follow-up (1) |
| Mail senden | Gmail-Fehler (`failed`) | 8 | Load config (1) + Find template (1) + Find existing follow-up (1) + Get lead (1) + Find offer (1) + Find action (1) + Claim follow-up (1) + Store failed follow-up (1) |
| Mail senden | Versand blockiert (`blocked`) | 7 | Load config (1) + Find template (1) + Find existing follow-up (1) + Get lead (1) + Find offer (1) + Find action (1) + Store blocked follow-up (1) |
| Nach Zahlung | Zeitplan, nichts zu tun (`quiet`) | 6 | Load config (1) + Find paid payments (1) + Find submissions (1) + Find paid leads (1) + Find payment mails (1) + Find questions (1) |
| Nach Zahlung | Zeitplan, eine neue Zahlung (`new_customer`) | 18 | Load config (1) + Find paid payments (1) + Find submissions (1) + Find paid leads (1) + Find payment mails (1) + Find questions (1) + Create submissions (1, je n) + Mail senden (8) + Update submissions (1, je n) + Update leads (1, je n) + Write warnings (1, je n) |
| Nach Zahlung | Formular ausgefüllt, eine Datei (`form`) | 5 | Form: load config (1) + Form: find submission (1) + Form: find questions (1) + Save answers (1) + Upload file (1, HTTP) |
| Nach Zahlung | Formular ausgefüllt, Telegram-Aufgabe scheitert (#523) (`form_task_failed`) | 6 | Form: load config (1) + Form: find submission (1) + Form: find questions (1) + Save answers (1) + Upload file (1, HTTP) + Form: write warning (1) |
| Tagesbericht | Bericht, kein neuer Hinweis je Kampagne (`report`) | 16 | Load config (1) + Find calls (1, je pc) + Find open questions (1, je pc) + Find offers (1) + Find payments (1) + Find paid offers (1) + Find errors (1) + Find campaigns (1) + Find guides (1) + Find actions (1) + Find dialable leads (1, je pl) + Find offerable channels (1) + Find test calls (1, je pt) + Find month calls (1, je pm) + Find month runs (1) + Find month payments (1) |
| Tagesbericht | Bericht, ein neuer Hinweis je Kampagne (`report_notice`) | 17 | Load config (1) + Find calls (1, je pc) + Find open questions (1, je pc) + Find offers (1) + Find payments (1) + Find paid offers (1) + Find errors (1) + Find campaigns (1) + Find guides (1) + Find actions (1) + Find dialable leads (1, je pl) + Find offerable channels (1) + Find test calls (1, je pt) + Find month calls (1, je pm) + Find month runs (1) + Find month payments (1) + Write campaign notices (1, je m) |
| TheirStack-Eingang | Falsche Signatur (höchstens einmal je Stunde protokolliert) (`bad_signature`) | 1 | Signatur-Fehler protokollieren (1) |
| TheirStack-Import | Sammel-Import aus dem Webhook-Puffer (höchstens 100 Ereignisse) (`import`) | 314 | Stellenanzeigen lesen (3, je pa) + Firmen lesen (3, je pf) + Schalter lesen (1) + Quell-Läufe speichern (3, je runs) + Firma aktualisieren (10, je known) + Firma anlegen (80, je new) + Firmen neu lesen (3, je pf_again) + Stellenanzeigen speichern (100, je ads) + Datensatz hochladen (100, HTTP) + Online aus (10, je closed) + Import protokollieren (1) |
| TheirStack-Import | Tägliche Überwachung (Guthaben, Tage ohne Ereignis) (`monitor`) | 2 | Config lesen (1) + Meldungen schreiben (1, je m) |
| Transkript ablegen | Transkript eines Gesprächs ablegen (`store`) | 1 | Find call (1) |
| Vorschlag umsetzen | kein offener Vorschlag (`idle`) | 1 | Find open proposals (1) |
| Vorschlag umsetzen | Vorschläge warten auf die Entscheidung (`waiting`) | 4 | Find open proposals (1) + Load config (1) + Find applied proposals (1) + Find rules (1) |
| Vorschlag umsetzen | ein Vorschlag angenommen, eine Regel geändert (`apply`) | 9 | Find open proposals (1) + Load config (1) + Find applied proposals (1) + Find rules (1) + Re-read rules (1) + Mark proposals before write (1, je n) + Update rule terms (1, je n) + Update proposals (1, je n) + Log run (1) |
| Zahlung | Rechnung anlegen (`invoice`) | 10 | Invoice: load config (1) + Invoice: find offer (1) + Invoice: find payment (1) + Invoice: find follow-up (1) + Invoice: get lead (1) + Invoice: recheck payment (1) + Invoice: store payment (1) + Invoice: update offer (1) + Invoice: update lead (1) + Invoice: store follow-up (1) |
| Zahlung | Rechnung anlegen, Versand durch Stripe scheitert (`invoice_send_failed`) | 11 | Invoice: load config (1) + Invoice: find offer (1) + Invoice: find payment (1) + Invoice: find follow-up (1) + Invoice: get lead (1) + Invoice: recheck payment (1) + Invoice: store payment (1) + Invoice: update offer (1) + Invoice: update lead (1) + Invoice: store follow-up (1) + Invoice: write send log (1) |
| Zahlung | Rechnung gesperrt (`invoice_blocked`) | 6 | Invoice: load config (1) + Invoice: find offer (1) + Invoice: find payment (1) + Invoice: find follow-up (1) + Invoice: get lead (1) + Invoice: write block log (1) |
| Zahlung | Stripe meldet bezahlt (`webhook_paid`) | 4 | Webhook: find payment (1) + Webhook: update offer (1) + Webhook: update lead (1) + Webhook: update payment (1) |
| Zahlung | Stripe meldet anderen Betrag (`webhook_mismatch`) | 3 | Webhook: find payment (1) + Webhook: write log (1) + Webhook: mark mismatch (1) |
| Zahlung | täglicher Abgleich, nichts auffällig (`daily`) | 1 | Daily: pending payments (1) |
| Zahlung | täglicher Abgleich, ein Eintrag (`daily_log`) | 2 | Daily: pending payments (1) + Daily: write log (1, je n) |

### Tabelle C: Grundlast ohne Anruf, je Monat (22 Arbeitstage, 30 Tage)

| Verbraucher | heute aktiv (Alert, Tagesbericht, Inbound) | alle aktiv, Kill-Switch aus | alle aktiv, Wählen an, kein wählbarer Lead |
| --- | --- | --- | --- |
| Alert | 17.280 | 17.280 | 17.280 |
| Nach Zahlung | 0 | 25.920 | 25.920 |
| Ergebnisabgleich | 0 | 7.920 | 7.920 |
| Dispatcher im Takt | 0 | 19.800 | 35.178 |
| Tagesbericht | 352 | 352 | 352 |
| Follow-up-Sequenz, Zahlung (täglich), Löschfrist | 0 | 246 | 246 |
| Vorschlag umsetzen (Annahme: täglich warten Vorschläge, 8 Änderungen im Monat) | 0 | 1.008 | 1.008 |
| Lead-Quellen (TheirStack), Zeitplan stündlich | 0 | 720 | 720 |
| Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme) | 10.560 | 10.560 | 10.560 |
| **Summe je Monat** | **28.192** | **83.806** | **99.184** |
| Anteil an 100.000 | 28 % | 84 % | 99 % |

### Tabelle D: Hochrechnung, alle Workflows aus `main` aktiv

| Leitungen | Tempo (Umlauf je Versuch) | Versuche je Arbeitstag | Aufrufe je Monat | Anteil an der Grenze | Anfragen je Sekunde in der Anrufzeit (Mittel) | neue Datensätze in `Anrufe` je Monat |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | niedrig (300 s) | 93 | 223.188 | 223 % | 0,2 | 2.046 |
| 1 | mittel (150 s) | 186 | 318.828 | 319 % | 0,3 | 4.092 |
| 1 | hoch (75 s) | 372 | 542.950 | 543 % | 0,7 | 8.184 |
| 3 | niedrig (300 s) | 279 | 438.748 | 439 % | 0,5 | 6.138 |
| 3 | mittel (150 s) | 558 | 787.262 | 787 % | 1,0 | 12.276 |
| 3 | hoch (75 s) | 1.116 | 1.700.691 | 1701 % | 2,4 | 24.552 |
| 5 | niedrig (300 s) | 465 | 677.138 | 677 % | 0,9 | 10.230 |
| 5 | mittel (150 s) | 930 | 1.362.807 | 1363 % | 1,9 | 20.460 |
| 5 | hoch (75 s) | 1.860 | 3.386.041 | 3386 % | 5,1 | 40.920 |

### Tabelle E: Verbraucher bei mittlerem Tempo, je Monat

| Verbraucher | 1 Leitung | 3 Leitungen | 5 Leitungen |
| --- | --- | --- | --- |
| Dispatcher Sofort-Lauf je Anrufende | 90.024 | 368.280 | 777.480 |
| Dispatcher im Takt | 81.312 | 122.320 | 163.328 |
| Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme) | 34.320 | 60.720 | 60.720 |
| Nach Zahlung | 25.920 | 25.920 | 25.920 |
| Agent-Tools: Anrufergebnis | 20.460 | 61.380 | 102.300 |
| Alert | 17.280 | 17.280 | 17.280 |
| Agent-Tools im Gespräch | 14.240 | 42.720 | 71.201 |
| Lead-Nachschub (Import) | 8.717 | 26.152 | 43.586 |
| LiveKit-Ereignisse | 8.184 | 24.552 | 40.920 |
| Ergebnisabgleich | 7.920 | 7.920 | 7.920 |
| Tagesbericht, Follow-up-Sequenz, Zahlung (täglich), Löschfrist | 6.906 | 19.435 | 31.912 |
| Inbound (Rückrufe) | 2.537 | 9.575 | 19.232 |
| Vorschlag umsetzen (Annahme: täglich warten Vorschläge, 8 Änderungen im Monat) | 1.008 | 1.008 | 1.008 |
| **Summe** | **318.828** | **787.262** | **1.362.807** |

### Tabelle F: Vorschläge, Ersparnis bei mittlerem Tempo

| Nr. | Vorschlag | Ersparnis je Monat bei 1 Leitung | bei 3 Leitungen | bei 5 Leitungen |
| --- | --- | --- | --- | --- |
| V1 | „Nach Zahlung“ stündlich Mo–Fr 8–18 Uhr statt alle 10 Minuten rund um die Uhr | 24.468 | 24.468 | 24.468 |
| V2 | „Alert“ alle 10 Minuten nur Mo–Fr 8–19 Uhr, sonst stündlich | 9.120 | 9.120 | 9.120 |
| V3 | Dispatcher hört nach „Find active calls“ auf, wenn keine Leitung frei ist | 52.078 | 85.944 | 121.774 |
| V4 | „Find calls today“ durch ein Zählfeld an der Kampagne ersetzen | 27.899 | 158.827 | 389.928 |
| V5 | Dispatcher-Takt alle 5 Minuten, nur 9–16 Uhr | 50.160 | 74.624 | 99.088 |
| V6 | Dashboard: Zwischenspeicher 300 statt 60 Sekunden | 27.456 | 48.576 | 48.576 |
| | **V1 bis V4 und V6 zusammen** | **125.398** | **278.592** | **510.838** |
| | Verbrauch danach | 193.430 (193 %) | 508.670 (509 %) | 851.969 (852 %) |

### Tabelle G: Wie viele Wählversuche passen in die Grenze

| Budget für StepSales je Monat | Wählversuche je Arbeitstag, Stand `main` | nach V1 bis V4 und V6 |
| --- | --- | --- |
| 100.000 (100 % der Grenze) | 0 bis 1 (untere Zahl: die Grundlast liegt über dem Budget) | 57 bis 64 |
| 85.000 (85 % der Grenze) | keine (schon die Grundlast liegt über dem Budget) | 37 bis 44 |
| 60.000 (60 % der Grenze) | keine (schon die Grundlast liegt über dem Budget) | 4 bis 11 |

<!-- airtable-calls:end -->

## 5. Dashboard

Quelle: `dashboard/src/airtable.ts` (`loadRaw`, `MAX_PAGES`), `dashboard/src/index.ts`, `dashboard/public/app.js`, `dashboard/wrangler.jsonc`. Das Dashboard läuft seit dem 2026-12-01 auf `vc.activi.io` (`docs/runbooks/dashboard.md`).

| Größe | Wert | Art |
| --- | --- | --- |
| Anfragen je Abruf der Übersicht | 8: je eine für Config, Pakete, Angebote, Zahlungen, Fehler-Log, Kampagnen, dazu Leads und Anrufe der letzten 8 Tage je 100 eine | gezählt |
| Formel | 6 + Seiten(Leads) + Seiten(Anrufe der letzten 8 Tage), je höchstens 20 Seiten (`MAX_PAGES`, die Rechnung liest den Wert aus dem Quelltext), also höchstens 46 | gezählt |
| Zwischenspeicher | 60 Sekunden je Worker-Instanz (`CACHE_TTL_SECONDS`), mindestens 15 | gezählt |
| Abruf durch die Seite | alle 60 Sekunden, solange das Fenster sichtbar ist (`REFRESH_MS`), und beim Zurückkehren in das Fenster | gezählt |
| Folge | Der Zwischenspeicher ist bei jedem automatischen Abruf gerade abgelaufen. Ein sichtbares Fenster löst also rund 60 Abrufe je Stunde aus: 480 Anfragen je Stunde heute | gezählt |
| Sichtbar offen je Arbeitstag | 1 Stunde (Spanne: 15 Minuten bis 8 Stunden) | Annahme |
| Je Monat bei 1 Stunde | 22 × 60 × 8 = 10.560. Bei 8 Stunden: 84.480 | Rechnung aus der Annahme |

Mit dem Betrieb wächst der Abruf: Bei 186 Wählversuchen je Tag stehen in 8 Tagen rund 1.116 Anrufe (12 Seiten), ein Abruf kostet dann 6 + 8 + 12 = 26 Anfragen. So rechnet Tabelle E.

Mehrere Fenster zur selben Zeit kosten kaum mehr, solange sie dieselbe Worker-Instanz treffen (ein Abruf je 60 Sekunden). Bei mehreren Instanzen kann es mehr sein (`dashboard/README.md`).

Seit #284 (deployt mit dem Stand vom 2026-12-15) liest die Übersicht zusätzlich die Zahl der offenen Vorschläge zu den Suchbegriffen: eine Anfrage an `Suchbegriff-Vorschläge`, höchstens alle 3 Stunden je Worker-Instanz (`OPEN_PROPOSALS_TTL_MS` in `dashboard/src/page-routes.ts`; Entscheidung von Denis am 2026-12-14), getrennt vom Abruf der Übersicht. Bei 1 Stunde je Arbeitstag: 22 × 1 = 22 im Monat, bei 8 Stunden 22 × 3 = 66 (Rechnung aus der Annahme). In den Tabellen A bis G und in der Zeile „Dashboard“ ist dieser Posten nicht enthalten.

Der Wächter (#696, nicht deployt) fragt Airtable im Normalfall nicht. Eine Anfrage fällt an je abgestürztem Workflow und Tag sowie alle 5 Minuten, solange „Alert“ keinen Erfolg hat.

Der Worker schreibt bei jedem Abruf `airtable_refresh` mit der Zahl der Anfragen in sein Log. Der Verbrauch des Dashboards lässt sich also in den Cloudflare-Logs nachzählen.

### Seiten je Bereich (#222, #233, #284)

Quelle: `dashboard/src/airtable.ts` (`loadCampaignExtra`, `loadScrapingExtra`, `loadAlertsExtra`, `loadJobGroupsExtra`, `MAX_PAGES`), `dashboard/src/page-routes.ts`. Gezählt am Stand `main` vom 2026-12-15; die Seiten sind seit dem 2026-12-14 deployt (`docs/runbooks/dashboard.md`, Deploy-Verlauf). Eine Seite liest ihre Zusatztabellen nur, solange sie offen ist, und immer zusätzlich zum Grundstand der Übersicht.

| Seite | zusätzliche Anfragen je Abruf | Bemerkung |
| --- | --- | --- |
| Übersicht | 0 (bis 100 Kampagnen) | liest alle Kampagnen, höchstens 3 Seiten. Über 300 Kampagnen kommt eine Abfrage der wählbaren Kampagnen dazu (1 bis 3 Seiten) |
| Leads | 0 | rechnet aus dem Grundstand |
| Kampagnen, Historie eines Leads | Seiten(alle Anrufe, höchstens 20) + 1 für Aktionen + Seiten(Quell-Läufe für die Kosten, höchstens 5) | wächst mit der Tabelle `Anrufe`: bei 2.000 Anrufen und bis zu 100 Quell-Läufen 22 zusätzlich |
| Scraping | 2 bis 3 | Quell-Läufe (1 bis 2 Seiten), Lead-Regeln (1) |
| Fehler und Alerts | 1 | erledigte Einträge der letzten 7 Tage |
| Berufsgruppen | 3 bis 5 | Berichte (1), Vorschläge (1 bis 3 Seiten), Lead-Regeln (1) |

Die Zusatztabellen haben denselben Zwischenspeicher von 60 Sekunden. Ein dauerhaft sichtbares Fenster auf der Seite „Kampagnen“ kostet bei 2.000 Anrufen 60 × (8 + 22) = 1.800 Anfragen je Stunde (Rechnung; `dashboard/README.md` nennt rund 1.700, gerechnet vor der Abfrage der Kosten aus #233). In den Tabellen A bis G und in der Zeile „Dashboard“ sind die Seiten nicht enthalten: Dort steht nur die Übersicht.

## 6. Hochrechnung

### Aus dem Quelltext (gezählt)

- Anrufzeit: 09:00 bis 16:45 Uhr, Montag bis Freitag (`Gate`: `call_window_start` 09:00, `call_window_end` 17:00 minus 15 Minuten). Das sind 465 Minuten.
- Dispatcher im Takt: `*/2 8-17 * * 1-5`, 300 Läufe je Arbeitstag, davon 233 in der Anrufzeit.
- Nach jedem gespeicherten Anrufergebnis startet „Agent-Tools“ den Dispatcher sofort (ADR-0020). Dieser Sofort-Lauf liest alles neu: 20 Anfragen, wenn er einen Lead wählt. Zwei davon prüfen seit #687 den Sperrwunsch der Firma.
- Jeder ausgehende Anruf endet mit genau einem `log_call_outcome` (der Agent meldet das Ergebnis notfalls selbst, `agent/src/stepsales_agent/main.py`): 5 Anfragen.
- „LiveKit-Ereignisse“ prüft bei jedem `room_finished`, ob ein Ergebnis da ist: 2 Anfragen.
- Wähl-Timeout 60 Sekunden, Gespräch höchstens 600 Sekunden (`max_call_seconds`), Wartezeit im Dispatcher 8 Sekunden bei einer Leitung, 10 bei drei, 14 bei fünf.
- Leitungen: `max_parallel_calls`, gedeckelt durch `max_parallel_hard_limit` (Standard 3). Fünf Leitungen brauchen also zuerst einen höheren Deckel in `Config`.
- Zwei Abfragen im Dispatcher wachsen mit der Zahl der Anrufe: „Find active calls“ (Leads mit Versuch in den letzten 20 Stunden) und „Find calls today“ (Anrufe der letzten zwei Tage). Je 100 Treffer kostet jeder Lauf eine Anfrage mehr. Deshalb steigt der Verbrauch schneller als die Zahl der Anrufe.

### Annahmen

Alle stehen in `Assumptions` in `agent/tests/airtable_calls.py`. Keine ist gemessen.

| Annahme | Wert | Begründung |
| --- | --- | --- |
| Tage je Monat | 22 Arbeitstage, 4 Samstage, 4 Sonntage (30 Tage) | Ein Monat hat 21 bis 23 Arbeitstage und 4 oder 5 Samstage und Sonntage. Mit 23 Arbeitstagen und 31 Tagen liegen die Summen rund 4 % höher. Samstag und Sonntag werden getrennt gerechnet; die Aufteilung je zur Hälfte wirkt nur auf Zeitpläne, die beide Tage verschieden behandeln, und davon gibt es im Quelltext heute keinen |
| Dauer eines Umlaufs je Wählversuch (wählen, sprechen, speichern, nachfüllen) | niedrig 300 s, mittel 150 s, hoch 75 s | Aus dem Quelltext stehen nur die Grenzen fest: 60 s Wähl-Timeout, 600 s Gespräch, 8 bis 14 s Wartezeit. 75 s heißt: fast niemand nimmt ab. Im Repo steht keine gemessene Gesprächsdauer |
| Wählversuche je Leitung und Tag | 93, 186, 372 | 465 Minuten Anrufzeit geteilt durch den Umlauf, abgerundet |
| Leitungen sind in der Anrufzeit belegt | ja (Tabelle D, E, F) | Folgt aus dem Tempo. Sind Leitungen frei und kein Lead wählbar, kostet ein Lauf im Takt 4 statt 9 Anfragen; Tabelle G nennt deshalb eine Spanne |
| Anteil der Versuche mit Gespräch | 20 % | Schätzung; wirkt wenig: rund 3 von 35 Anfragen je Versuch |
| Tool-Aufrufe je Gespräch | `qualify_lead` und `kanaele_empfehlen` immer (4 + 6), in 25 % ein Angebot mit Mail (9 + 14), in 10 % ein Zweittermin mit Mail (14): 17,15 im Mittel | Ablauf aus `docs/agent-pack`; die Anteile sind geschätzt |
| Follow-up-Mails je Angebot | 3, je 8 Anfragen | `Config.fu_abstand_tage` hat drei Werte |
| Eingehende Rückrufe | 2 % der Wählversuche, je 9 + 5 + ein Sofort-Lauf | Schätzung |
| Leads mit Versuch in den letzten 20 Stunden | halbe Zahl der Versuche eines Tages | ADR-0016 legt die ersten zwei Versuche auf denselben Tag |
| Anrufe der letzten zwei Tage | 1,6 × Versuche eines Tages | rollende 48 Stunden: montags im Mittel 0,5, dienstags 1,5, sonst 2,0 Tage |
| Versuche je Lead | 6 | `Config.max_attempts` = 12 ist die Obergrenze |
| Neue Leads je Monat | Versuche je Monat ÷ 6 | folgt aus der Zeile darüber |
| Import je neuem Lead | 3,9 Anzeigen × 3 Anfragen + 1 | Bestand vom 2026-12-07 laut README: 216 Anzeigen, 55 echte Leads. Je Anzeige: speichern, Firma schreiben, Datensatz hochladen |
| Leads im Bestand | 59 plus die neuen Leads eines Monats | README, 2026-12-07 |
| Dashboard sichtbar offen | 1 Stunde je Arbeitstag | Abschnitt 5 |
| „Vorschlag umsetzen“ (#205) | jeder der 242 Läufe findet wartende Vorschläge (4 Anfragen); dazu 8 Änderungen im Monat, jede in einem eigenen Lauf (9 statt 4 Anfragen) | Vorschläge gibt es erst nach dem Monatslauf, und sie verfallen nach der Frist; wie viele Tage im Monat welche warten, ist nicht bekannt. 8 ist der Standard von `suchbegriffe_max_aenderungen_monat`. Ohne offene Vorschläge sind es 242 statt 1.008 |

Nicht eingerechnet, weil unbekannt: bei „Vorschlag umsetzen“ die Schreibzugriffe für Hinweise in `Notiz`, für verfallene Vorschläge und für die Zeile je Tag im Probelauf (je Vorschlag und Grund höchstens ein Schreibzugriff und eine Zeile im `Fehler-Log`; die Zahl der Vorschläge steht erst mit dem Monatslauf fest), die Schreibzugriffe des Tagesberichts für neue Hinweise je Kampagne (Weg `report_notice`: je neuem Hinweis eine Anfrage, höchstens 20 je Lauf; gerechnet ist in Tabelle C bis G nur der Weg `report` ohne neuen Hinweis, weil die Zahl an Ereignissen hängt wie Kampagnenende oder fehlender Leitfaden), der Verbrauch der anderen neun Bases, Sitzungen von Claude über den Airtable-Konnektor, Testläufe von Hand in n8n, Fehlerwege (Fehler-Stopp, Wiederholungen des Agenten nach einem Timeout), Zahlungen und das Formular nach der Zahlung (je Kunde rund 12 + 4 + 18 + 5 Anfragen, Tabelle B).

### Formel

Je Monat = Grundlast + Wählversuche je Monat × Anfragen je Versuch.

- **Grundlast** (Tabelle C): Läufe je Monat × Anfragen auf dem üblichen Weg. Beispiel „Alert“: 144 × 30 × 4 = 17.280.
- **Dispatcher im Takt** in der Anrufzeit: 22 × 233 × (9 + zusätzliche Seiten). Beispiel eine Leitung, mittel: 186 Versuche, also 93 aktive Leads (1 Seite) und 298 Anrufe in zwei Tagen (3 Seiten): 22 × (67 × 2 + 233 × 11) = 59.334.
- **Je Wählversuch:** Sofort-Lauf 16 + zusätzliche Seiten, Anrufergebnis 5, LiveKit-Ereignis 2. Dazu im Mittel 0,20 × 17,15 für das Gespräch.
- **Anfragen je Sekunde:** Anfragen in der Anrufzeit ÷ 27.900 Sekunden. Das ist ein Mittelwert. Spitzen liegen höher, weil ein Lauf seine Anfragen direkt nacheinander schickt.

### Ergebnis

Tabelle D zeigt alle neun Fälle, Tabelle E die Verbraucher.

| Leitungen | Aufrufe je Monat (niedrig / mittel / hoch) | Anteil an der Grenze | größte Verbraucher bei mittlerem Tempo |
| --- | --- | --- | --- |
| 1 | 191.659 / 277.896 / 483.190 | 192 % / 278 % / 483 % | Sofort-Lauf (73.656), Dispatcher im Takt (59.334), Dashboard (34.320), Nach Zahlung (25.920) |
| 3 | 388.391 / 708.674 / 1.565.619 | 388 % / 709 % / 1.566 % | Sofort-Lauf (319.176), Dispatcher im Takt (100.342), Anrufergebnis (61.380), Dashboard (60.720) |
| 5 | 607.953 / 1.246.563 / 3.175.678 | 608 % / 1.247 % / 3.176 % | Sofort-Lauf (695.640), Dispatcher im Takt (141.350), Anrufergebnis (102.300), Gespräch (66.086) |

Was die Zahlen tragen und was nicht:

- Die Grundlast (Tabelle C) und die 23 Anfragen je Wählversuch sind gezählt. Unsicher ist, wie viele Versuche es je Tag werden. Die Hochrechnung ist deshalb eine Spanne und keine Vorhersage.
- Reichen die Leads nicht, um die Leitungen zu füllen, sinkt die Zahl der Versuche, und die Läufe im Takt kosten 4 statt 9 Anfragen. Heute stehen 59 Leads in der Base (README, 2026-12-07); das trägt keinen der neun Fälle über einen Monat.
- Bei fünf Leitungen im hohen Tempo liegt schon der Mittelwert bei 4,8 Anfragen je Sekunde, knapp unter der Grenze von 5. Dieser Fall läuft nicht, egal in welchem Tarif.
- Neue Datensätze in `Anrufe`: bei drei Leitungen im mittleren Tempo rund 12.276 je Monat. Die Grenze von 50.000 Datensätzen je Base wäre nach rund vier Monaten erreicht.

## 7. Vorschläge

Nichts davon ist gebaut. „Alert“ und „Tagesbericht“ sind in n8n aktiv; jede Änderung dort ist ein eigenes Ticket mit Übernahme nach „bestätige“. Die Ersparnis steht in Tabelle F (mittleres Tempo) und ist mit `WhatIf` in `airtable_calls.py` gerechnet.

| Nr. | Vorschlag | Ersparnis je Monat (1 / 3 / 5 Leitungen) | Aufwand | Risiko |
| --- | --- | --- | --- | --- |
| V1 | „Nach Zahlung“ stündlich Mo–Fr 8–18 Uhr (`0 8-18 * * 1-5`) statt alle 10 Minuten rund um die Uhr | 24.468 in jedem Fall (25.920 − 22 × 11 × 6) | klein: eine Zeile, README, Test. Der Workflow ist in n8n inaktiv | Die Mail mit dem Formular kommt bis zu 60 Minuten nach der Zahlung, am Wochenende erst am Montag. Variante stündlich rund um die Uhr: Ersparnis 21.600 |
| V2 | „Alert“ alle 10 Minuten nur Mo–Fr 8–19 Uhr, sonst stündlich | 9.120 in jedem Fall (17.280 − 2.040 Läufe × 4) | klein bis mittel: zweiter Zeitplan am selben Trigger; ob ein Trigger mehrere Cron-Regeln trägt, ist an der n8n-Doku zu prüfen. Workflow ist aktiv | Ein Fehler nachts oder am Wochenende wird bis zu 60 Minuten später gemeldet. Gewählt wird in dieser Zeit nicht; eingehende Anrufe gibt es |
| V3 | Dispatcher hört nach „Find active calls“ auf, wenn keine Leitung frei ist | bis 52.078 / 85.945 / 121.774 | klein: eine Prüfung mit derselben Bedingung wie in „Select calls“ (`free <= 0`), Tests | gering. Die Ersparnis gilt nur für Läufe, die alle Leitungen belegt finden; bei freien Leitungen spart es nichts |
| V4 | „Find calls today“ durch ein Zählfeld an der Kampagne ersetzen | 27.900 / 158.828 / 389.928 | mittel: neues Feld in Airtable (Schemaänderung, „bestätige“), Dispatcher, Tests, `airtable/schema.md` | Tagesgrenze: Welchen Tageswechsel Airtable für `TODAY()` nimmt, ist laut `schema.md` nicht geprüft. Liegt er bei Mitternacht UTC, fällt das in der Anrufzeit 9 bis 17 Uhr nicht auf. Variante ohne Schemaänderung: nur lesen, wenn eine laufende Kampagne ein Tageslimit hat |
| V5 | Dispatcher-Takt alle 5 Minuten, nur 9–16 Uhr (`*/5 9-16 * * 1-5`) | 36.498 / 60.962 / 85.426 (ohne V3; mit V3 deutlich weniger) | klein: eine Zeile, README, Runbook Kill-Switch („spätestens nach 2 Minuten“) | Eine freie Leitung bleibt bis zu 5 Minuten leer, wenn kein Anruf endet (Tagesbeginn, nach einem Fehler, fällige Wiederwahl). Ein Stopp per Kill-Switch wirkt im Takt erst nach bis zu 5 Minuten. Der Zeitplan hängt dann an den Anrufzeiten: Wer `call_window_*` ändert, muss ihn nachziehen |
| V6 | Dashboard: Zwischenspeicher 300 statt 60 Sekunden (`CACHE_TTL_SECONDS`) | 27.456 / 48.576 / 48.576 (80 % des Dashboards) | klein: ein Wert in `wrangler.jsonc`, Deploy nach „bestätige“ | Zahlen sind bis zu 5 Minuten alt; auch „Aktualisieren“ liefert so lange denselben Stand |

V1 bis V4 und V6 zusammen: 125.398 / 278.593 / 510.838. Danach bleiben rund 193.000 / 508.000 / 851.000 Aufrufe im Monat (193 % / 508 % / 851 % der Grenze).

Weitere Stellen, nicht in Tabelle F gerechnet:

- **Kampagnen, Leitfäden, Aktionen und Pakete im Dispatcher zwischenspeichern** (zum Beispiel 5 Minuten): 4 Anfragen weniger je Lauf in der Anrufzeit, bei einer Leitung im mittleren Tempo (233 + 186) × 22 × 4 = 36.872. Risiko: Eine pausierte Kampagne würde bis zu 5 Minuten weiter gewählt. Der Kill-Switch bliebe davon unberührt, weil `Config` weiter frisch gelesen wird. Ob n8n einen solchen Speicher über Sub-Workflow-Läufe hält, ist zu prüfen. Aufwand mittel.
- **Ergebnisabgleich:** liest `Config` zweimal mit Filter; eine Abfrage weniger spart 72 × 22 = 1.584.
- **Agent-Tools:** Jeder Tool-Aufruf liest Config, Lead und Anruf (3 Anfragen), auch wenn das Tool den Anruf nicht braucht. Das spart je Gespräch wenige Anfragen.
- **Schreiben in den Importen:** Der Node schreibt je Eintrag einzeln. Ein HTTP-Request mit 10 Datensätzen je Anfrage würde die Importe auf rund ein Zehntel senken. Aufwand mittel, betrifft nur die manuellen Läufe.

Der größte Posten bleibt nach allen Vorschlägen der Sofort-Lauf: 19 bis 20 Anfragen je Wählversuch plus 5 für das Ergebnis und 2 für das LiveKit-Ereignis. Wer das senken will, ändert den Ablauf aus ADR-0020 (jeder Lauf liest alles neu, damit nie zwei Läufe denselben Lead wählen). Das ist kein kleiner Eingriff und gehört in die Entscheidung aus Abschnitt 9.

## 8. Überwachung

### Was Airtable bietet

- **Keine Schnittstelle, kein Header (belegt, soweit gelesen):** Die Seite „Rate limits“ und die Hilfeseite zu den Monatsgrenzen nennen weder einen Endpunkt noch einen Antwort-Header für den Monatsverbrauch. Die Hilfeseite beschreibt nur das Ablesen in der Oberfläche. Die übrige API-Referenz habe ich nicht Seite für Seite durchgesehen.
- **Keine Warnung vor der Grenze:** Die Hilfeseite nennt keine Nachricht bei 80 oder 90 %.
- **Ablesen:** Laut „Airtable workspace settings overview“ zeigen die Workspace-Einstellungen in allen Tarifen eine Übersicht zu Datensätzen, Anhängen und API-Aufrufen. Die Hilfeseite zu den Monatsgrenzen beschreibt den Zähler „Public API calls“ dagegen nur für den Free-Tarif. Ob der Team-Tarif die Zahl zeigt, weiß erst, wer nachsieht.

### Was Denis abliest (Akzeptanzkriterium „Gemessener Monatswert“, offen)

1. `https://airtable.com/account` öffnen, unter „Workspace settings“ den Workspace „My First Workspace“ (`wsp2SimxKmN9uhyS3`) wählen. Das geht nur als Owner des Workspace.
2. Im Bereich „Usage“ bzw. in der Zusammenfassung die Zahl der API-Aufrufe im laufenden Monat suchen („Public API calls“). Ein Beitrag im Airtable-Forum vom Oktober 2025 nennt für den Team-Tarif: Reiter „Usage“, ganz unten (keine offizielle Quelle).
3. Ins Ticket #226 schreiben:
   - die Zahl, mit Datum und Uhrzeit des Ablesens,
   - falls angezeigt: die Aufteilung je Base (StepSales und die neun anderen),
   - falls der Team-Tarif keine Zahl zeigt: genau das.

Zum Einordnen: Die Base liegt seit dem 2026-12-06 in diesem Workspace, „Alert“ läuft seit dem 2026-12-03. Aus StepSales sind seitdem mindestens 576 Aufrufe je Tag zu erwarten (144 Läufe × 4), dazu 5 je Arbeitstag vom Tagesbericht (Fassung in n8n; mit dem Stand aus #223 sind es 11), 480 je Stunde mit offenem Dashboard und alles, was Tests und Sitzungen über den Konnektor gelesen haben. Liegt die Zahl deutlich darüber, kommt der Rest aus den anderen Bases oder aus Quellen, die diese Zählung nicht kennt.

### Vorschlag für die Alerts bei 60 % und 85 % (nicht gebaut)

**Entscheidung Denis (Chat, 2026-12-22, 14:57 Uhr, #226): wird nicht gebaut.** Stattdessen liest jemand die Zahl zweimal im Monat in Airtable ab (Vorschlag: am Monatsersten und zur Monatsmitte). Wer das macht, ist nicht festgelegt. Der Vorschlag unten bleibt als Hintergrund stehen.

Ohne Schnittstelle gibt es zwei Wege. Empfohlen sind beide zusammen.

1. **Eigener Zähler in n8n (Schätzung, täglich):** Ein Workflow zählt einmal am Tag die Ausführungen je StepSales-Workflow aus n8n und rechnet sie mit den Anfragen je Weg aus Tabelle B hoch. Er hält den Monatsstand in einer n8n-Data-Table (kein Airtable-Aufruf) und meldet über den vorhandenen Telegram-Weg:
   - **60 %** des Budgets für StepSales: Warnung,
   - **85 %**: Fehler,
   - zusätzlich, sobald die Fortschreibung (Stand ÷ vergangene Tage × Tage des Monats) über 100 % liegt.
   Grenzen: Der Zähler sieht die anderen Bases, das Dashboard und den Konnektor nicht, und er schätzt die Wege. Wie n8n die Ausführungen zählbar macht, ist vor dem Bau an der n8n-Doku zu belegen.
2. **Ablesen durch Denis (Wahrheit, monatlich):** am Monatsersten und zur Monatsmitte die Zahl aus „Usage“ ins Ticket bzw. in `Config` (neuer Schlüssel, zum Beispiel `airtable_api_stand`). Daraus ergibt sich der Faktor, um den der Zähler aus Punkt 1 danebenliegt, und der Anteil der anderen Bases.

Das Budget für StepSales ist nicht 100.000, sondern 100.000 minus der Verbrauch der anderen neun Bases. Diese Zahl fehlt bis zum ersten Ablesen.

Was bei 85 % zu tun wäre (Vorschlag): Dashboard schließen, „Nach Zahlung“ und den Takt des Dispatchers strecken, keine weiteren Leitungen freigeben.

## 9. Entscheidungsvorlage: Wann wird ein anderer Speicher neu geprüft

Vorgabe von Denis: Für den Pilot bleibt es bei Airtable. Ein Wechsel der Technik darf keinen deutlich höheren Aufwand verursachen.

### Was die Hochrechnung dazu sagt

- Mit dem Stand von `main` passt der Betrieb nicht in den Team-Tarif: Die Grundlast liegt bei 76 bis 87 % der Grenze, bevor ein Anruf läuft. Es bleiben höchstens 16 Wählversuche je Arbeitstag (Tabelle G).
- Nach V1 bis V4 und V6 passen rund 83 bis 91 Wählversuche je Arbeitstag in 100.000 Aufrufe, rund 61 bis 68 in 85.000 (Tabelle G). Das ist ein kleiner Pilot auf einer Leitung.
- Drei oder fünf Leitungen brauchen ein Vielfaches der Grenze, auch nach den Vorschlägen (441 % und 747 % im mittleren Tempo).
- Die 5 Anfragen je Sekunde und Base gelten in jedem Tarif. Im Mittel liegen drei Leitungen bei 0,4 bis 2,2 und fünf Leitungen bei 0,7 bis 4,8 Anfragen je Sekunde.

### Schwellen

| Schwelle | Woran man sie erkennt | Was dann |
| --- | --- | --- |
| S1 | abgelesener Monatsstand des Workspace über 60 % | V1, V2 und V6 umsetzen, ab dann wöchentlich ablesen |
| S2 | über 85 %, oder die Fortschreibung liegt über 100 % | keine weitere Leitung; V3, V4, V5; Entscheidung zwischen Option B und C treffen |
| S3 | es sollen dauerhaft mehr als rund 90 Wählversuche je Arbeitstag laufen (mehr als eine Leitung im langsamen Tempo), gerechnet ohne die anderen Bases | Der Team-Tarif reicht auch nach den Vorschlägen nicht. Option B oder C entscheiden, bevor die Leitungen hochgesetzt werden |
| S4 | erster Status 429 von Airtable im Betrieb, oder im Mittel mehr als 1 Anfrage je Sekunde in der Anrufzeit (Tabelle D: drei Leitungen im hohen Tempo, fünf Leitungen ab dem mittleren) | Ein größerer Tarif hilft hier nicht. Anderen Speicher für den Wählpfad neu prüfen (Option C oder D) |
| S5 | die Base nähert sich 40.000 Datensätzen (80 % von 50.000) | Alte Anrufe auslagern oder Business-Tarif (125.000) oder anderer Speicher |

Die Grenze von 1 Anfrage je Sekunde in S4 ist ein Sicherheitsabstand von mir (ein Fünftel der Grenze, weil ein Lauf 20 und mehr Anfragen am Stück schickt und mehrere Läufe gleichzeitig laufen). Sie ist nicht gemessen.

### Optionen

| Option | Was | Aufwand | Löst | Löst nicht |
| --- | --- | --- | --- | --- |
| A | Airtable im Team-Tarif behalten, V1 bis V6 umsetzen, Verbrauch ablesen | klein bis mittel, in kleinen Tickets | Pilot auf einer Leitung mit bis zu rund 90 Versuchen je Tag | drei und fünf Leitungen |
| B | Airtable Business-Tarif | kein Umbau; Kosten 45 $ statt 20 $ je Nutzer und Monat bei jährlicher Zahlung (Preisseite, gelesen 2026-12-10). Wie viele Nutzer der Workspace hat und ob der Wechsel alle zehn Bases betrifft, muss Denis nachsehen | die Monatsgrenze; 125.000 statt 50.000 Datensätze je Base | 5 Anfragen je Sekunde und Base |
| C | Airtable bleibt die Oberfläche; der Wählpfad (Reservierung, Auswahl, Anruf anlegen) und seltene Stammdaten liegen in einem zweiten Speicher, zum Beispiel n8n-Data-Tables oder Postgres | mittel bis groß: Dispatcher und Agent-Tools umbauen, Abgleich nach Airtable, neues ADR | Monatsgrenze und Anfragen je Sekunde für den teuersten Teil | Zwei Speicher müssen gleich bleiben; neue Fehlerquelle |
| D | Postgres (oder ein anderer Speicher) für alles | groß: alle Workflows, Dashboard, Pflege durch den Owner ohne Airtable-Oberfläche | alle drei Grenzen | widerspricht der Vorgabe „kein deutlich höherer Aufwand“ |

### Empfehlung

1. **Für den Pilot: Option A.** Vor dem Aktivieren von „Nach Zahlung“ und Dispatcher V1 umsetzen, vor dem ersten Wähltag V3 und V6, vor einem höheren Tempo V4. Mit einer Leitung beginnen und den Monatsstand wöchentlich ablesen.
2. **Vor dem Schritt auf drei Leitungen: Option B prüfen.** Sie ist der einzige Weg ohne Umbau und passt deshalb zur Vorgabe. Die Entscheidung hängt an den Kosten; die Zahl der Nutzer im Workspace fehlt hier.
3. **Postgres oder ein zweiter Speicher wird neu geprüft, sobald S4 oder S5 eintritt.** Dann hilft kein Tarif mehr. Bis dahin spricht der Aufwand dagegen.
4. Fünf Leitungen im hohen Tempo sind mit Airtable im Wählpfad nicht erreichbar (4,8 Anfragen je Sekunde im Mittel). Wer das will, braucht Option C oder D.

Diese Vorlage entscheidet nichts. Die Entscheidung trifft Denis; ein Wechsel des Speichers bräuchte ein ADR (AGENTS.md §6).

## 10. Offen

| Punkt | Wer | Was fehlt |
| --- | --- | --- |
| Gemessener Monatswert | erledigt | Abgelesen am 2026-12-22: 20.309 für StepSales, 131.497 für den Workspace (1. bis 22.12.), je Base; der Team-Tarif zeigt den Zähler ([#226](https://github.com/dsactivi-2/StepSales_v2/issues/226)) |
| Ablesen zweimal im Monat | nicht festgelegt | wer abliest |
| Anrufe je Tag im Pilot | Betrieb | Die Spanne 93 bis 372 je Leitung ist eine Annahme. Der Tagesbericht liefert die Zahl, sobald gewählt wird |
| Verhalten des Airtable-Nodes auf n8n.activi.io | bei der nächsten Übernahme | gezählt ist der Quelltext von n8n `master`, nicht die Version auf dem Server |
| Zählt `content.airtable.com` (Anhang hochladen) zur Monatsgrenze? | – | nicht in der Doku gefunden; hier als Aufruf mitgezählt |
| Vorschläge V1 bis V6 | Denis | je ein Ticket und ein „bestätige“ |
| „Vorschlag umsetzen“ in n8n (#205) | bei der nächsten Übernahme, nach „bestätige“ | Gerechnet ist der Quelltext mit einer Annahme: 11 Läufe je Arbeitstag × 22 × 4 = 968 Anfragen im Monat, wenn an jedem Arbeitstag Vorschläge auf die Entscheidung warten, dazu 8 Änderungen × 5 = 40 (ein Lauf mit Änderung kostet 9 statt 4), zusammen 1.008; ohne offene Vorschläge 242 (11 × 22 × 1). Nicht eingerechnet: Schreibzugriffe für Hinweise, verfallene Vorschläge und den Probelauf (Abschnitt 6). In n8n ist der Workflow seit 2026-12-10 angelegt und inaktiv; dort steht noch die Fassung ohne den Vermerk vor dem Schreiben (ein Lauf mit einer Regeländerung: 8 statt 9 Anfragen). Solange er inaktiv ist, verbraucht er nichts |

## 11. Nachrechnen

Im Ordner `agent/`:

| Zweck | Befehl |
| --- | --- |
| Tabellen A bis G ausgeben | `uv run python tests/airtable_calls.py` |
| Tabellen in dieses Dokument schreiben | `uv run python tests/airtable_calls.py --write` |
| Prüfen, ob Zählung, Wege und Dokument zum Quelltext passen | `uv run pytest tests/test_airtable_calls.py` |

Der Test schlägt fehl, wenn

- ein Airtable-Node dazukommt oder wegfällt und `PATHS` nicht nachgezogen ist,
- ein Zeitplan im Quelltext vom README abweicht (jeder Zeitplan-Trigger jeder Datei wird verglichen),
- eine Suche ohne `executeOnce` oder ein `update` ohne `id` dazukommt (dann stimmt die einfache Rechnung nicht mehr),
- die Übersicht des Dashboards eine andere Tabelle liest oder Abrufabstand und Zwischenspeicher sich ändern,
- die Tabellen in diesem Dokument nicht mehr zum Quelltext passen.

Wer einen Workflow ändert, zieht also `PATHS` nach, führt `--write` aus und prüft, ob die Aussagen in den Abschnitten 1, 6, 7 und 9 noch stimmen. Andere Annahmen: `Assumptions` ändern und neu ausgeben.

Grenze der Zeitplan-Rechnung: Ein Cron-Ausdruck mit festem Tag des Monats, festem Monat oder nur einzelnen Tagen aus Montag bis Freitag wird abgewiesen statt falsch gezählt. Kommt so ein Zeitplan dazu, ist `Schedule` zu erweitern.
