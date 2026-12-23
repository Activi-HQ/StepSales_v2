# 03 Workflows in n8n

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** Quelltext in [`n8n/workflows/src/`](../../n8n/workflows/src/) auf `main`, Commit `cb51c8f` (18 Dateien; am 2026-12-14 auf `450a081` sind es 23), dazu [`n8n/workflows/README.md`](../../n8n/workflows/README.md). Der Abschnitt „Lead-Quellen (TheirStack)“ beschreibt eine Datei, die erst mit PR #287 nach diesem Commit auf `main` kam (gelesen über GitHub, Stand `04634f0`).
- **Nicht geprüft:** Was in n8n läuft. Diese Seite beschreibt den Quelltext. Ob ein Workflow in n8n angelegt, auf dem Stand des Quelltexts und aktiv ist, steht in [`n8n/workflows/README.md`](../../n8n/workflows/README.md) (Tabelle „Übersicht“, Abschnitte „Stand in n8n“ und „Quelltext weiter als n8n“). Offene Arbeit dazu: #281 (Kampagnen-Stand übernehmen) und #283 (n8n gegen den Quelltext abgleichen).

[Zurück zum Inhalt](README.md)

## Wie die Workflows im Repo liegen

- Jede Datei in `src/` ist ein Workflow als Code des n8n-Workflow-SDK. Sie enthält keine Credentials, nur deren Namen.
- Sechs Dateien sind **generiert**: `lead-quellen.ts`, `lead-quellen-theirstack.ts`, `leads-aus-firmen.ts`, `anzeigentext-nachtragen.ts`, `kampagnen-import.ts`, `theirstack-import.ts`. Die Vorlagen liegen in [`templates/`](../../n8n/workflows/templates/). Der Generator [`scripts/gen_lead_quellen.py`](../../n8n/workflows/scripts/gen_lead_quellen.py) bettet die Bibliothek aus [`src/lib/`](../../n8n/workflows/src/lib/) und die Dateien aus [`config/`](../../n8n/workflows/config/) ein. Ein Test prüft, dass die generierten Dateien aktuell sind. Geändert wird die Vorlage oder die Bibliothek, nie die generierte Datei.
- **Nicht im Quelltext** stehen: Workflow-ID, aktiv oder inaktiv, Zeitzone, Timeout, Error-Workflow, wer den Workflow aufrufen darf, und welches Credential einem Node wirklich zugewiesen ist. Das sind Einstellungen in n8n. Sie stehen in der Tabelle „Übersicht“ der README.
- Beim Anlegen aus dem Quelltext weist n8n Nodes von selbst ein Credential zu, das zu einem anderen Projekt gehören kann. Die README verlangt deshalb, die Credentials nach jedem Anlegen von Hand zu prüfen (Abschnitt „Credentials“).

## Muster, die in fast jedem Workflow vorkommen

| Muster | Bedeutung |
| --- | --- |
| Node „Load config“ | liest die ganze Tabelle `Config`. Ein Code-Node macht daraus `cfg.<schlüssel>` |
| Vorgabe im Code | Fehlt ein Schlüssel oder ist er leer, gilt ein Standard im Code. Welcher, steht in [`schema.md`](../../airtable/schema.md), „Config-Schlüssel“ |
| Antwortform | Sub-Workflows und Webhooks antworten mit `{ok: true, data}` oder `{ok: false, error: {code, message}}` |
| `onError: continueRegularOutput` | Der Fehler dieses einen Nodes bricht den Lauf nicht ab (zum Beispiel beim Versand eines Alerts) |
| Absichtlicher Fehler | Ein Code-Node wirft einen Fehler, damit der Error-Workflow „Fehler-Stopp“ das Wählen abschaltet |
| Upsert über einen Schlüssel | Schreiben mit `Call-ID`, `FU-ID` oder `Kurztext` als Schlüssel: eine Wiederholung ändert denselben Datensatz |

## Übersicht

| Workflow | Datei | Auslöser | Gruppe |
| --- | --- | --- | --- |
| [Dispatcher](#dispatcher) | `dispatcher.ts` | Zeitplan, Sub-Workflow | Anrufen |
| [Agent-Tools](#agent-tools) | `agent-tools.ts` | Webhook | Anrufen |
| [Inbound](#inbound) | `inbound.ts` | Webhook | Anrufen |
| [Ergebnisabgleich](#ergebnisabgleich) | `ergebnisabgleich.ts` | Zeitplan | Anrufen |
| [LiveKit-Ereignisse](#livekit-ereignisse) | `livekit-ereignisse.ts` | Webhook | Anrufen |
| [Fehler-Stopp](#fehler-stopp) | `fehler-stopp.ts` | Fehler eines anderen Workflows | Anrufen |
| [Mail senden](#mail-senden) | `mail-senden.ts` | Sub-Workflow | Mail und Geld |
| [Follow-up-Sequenz](#follow-up-sequenz) | `follow-up-sequenz.ts` | Zeitplan | Mail und Geld |
| [Zahlung](#zahlung) | `zahlung.ts` | Sub-Workflow, Webhook, Zeitplan | Mail und Geld |
| [Nach Zahlung](#nach-zahlung) | `nach-zahlung.ts` | Zeitplan, Formular | Mail und Geld |
| [Alert](#alert) | `alert.ts` | Zeitplan | Überwachung |
| [Tagesbericht](#tagesbericht) | `tagesbericht.ts` | Zeitplan | Überwachung |
| [Löschfrist Leads](#löschfrist-leads) | `loeschfrist.ts` | Zeitplan | Überwachung |
| [Lead-Quellen (Apify)](#lead-quellen-apify) | `lead-quellen.ts` | von Hand | Lead-Beschaffung |
| [Lead-Quellen (TheirStack)](#lead-quellen-theirstack) | `lead-quellen-theirstack.ts` (seit PR #287) | von Hand, Webhook, Zeitplan (seit #217) | Lead-Beschaffung |
| [TheirStack-Eingang](#theirstack-eingang-und-theirstack-import) | `theirstack-eingang.ts` (seit #258, nur Quelltext) | Webhook | Lead-Beschaffung |
| [TheirStack-Import](#theirstack-eingang-und-theirstack-import) | `theirstack-import.ts` (seit #258, nur Quelltext) | Zeitplan | Lead-Beschaffung |
| [Vorschlag umsetzen](#vorschlag-umsetzen) | `vorschlag-umsetzen.ts` (seit #205) | Zeitplan, von Hand | Lead-Beschaffung |
| [Leads aus Firmen](#leads-aus-firmen) | `leads-aus-firmen.ts` | von Hand | Lead-Beschaffung |
| [Anzeigentext nachtragen](#anzeigentext-nachtragen-einmalig) | `anzeigentext-nachtragen.ts` | von Hand | Lead-Beschaffung |
| [Lead-Stichprobe (Apify)](#lead-stichprobe-und-import-stichprobe) | `lead-stichprobe.ts` | von Hand | Lead-Beschaffung, älter |
| [Import Stichprobe → Leads](#lead-stichprobe-und-import-stichprobe) | `import-stichprobe.ts` | von Hand | Lead-Beschaffung, älter |
| [Kampagnen-Import](#kampagnen-import) | `kampagnen-import.ts` (seit #245, nur Quelltext) | Webhook | Kampagnen anlegen |
| Transkript ablegen ([Runbook](../runbooks/transkripte.md)) | `transkript-ablegen.ts` (seit #483, nur Quelltext) | Webhook | Gesprächsende: Transkript nach R2 |

Wer wen als Sub-Workflow aufruft:

```mermaid
flowchart LR
  TOOLS["Agent-Tools"] --> MAIL["Mail senden"]
  TOOLS --> PAY["Zahlung"]
  TOOLS -->|"ohne zu warten"| DISP["Dispatcher"]
  LKEV["LiveKit-Ereignisse"] -->|"ohne zu warten"| DISP
  FU["Follow-up-Sequenz"] --> MAIL
  POST["Nach Zahlung"] --> MAIL
  STOP["Fehler-Stopp"] -.->|"Error-Workflow von"| DISP
  STOP -.->|"Error-Workflow von"| TOOLS
  STOP -.->|"Error-Workflow von"| ABG["Ergebnisabgleich"]
```

n8n veröffentlicht einen Workflow nur, wenn alle aufgerufenen Sub-Workflows veröffentlicht sind und jeder Node sein Pflicht-Credential hat. Daraus folgt die Reihenfolge beim Aktivieren (README, „Aktivierung“ und „Prüfungen vor der Aktivierung“).

---

## Anrufen

### Dispatcher

| | |
| --- | --- |
| **Zweck** | Wählt fällige Leads aus, reserviert sie und startet je Lead einen Agent über LiveKit. n8n wählt nicht selbst; das tut der Agent |
| **Auslöser** | Zeitplan `*/2 8-17 * * 1-5` (alle zwei Minuten, Mo bis Fr). Dazu der Sub-Workflow-Eingang „On call ended“: Agent-Tools und LiveKit-Ereignisse starten ihn sofort, wenn eine Leitung frei wird |
| **Eingaben** | Keine Nutzdaten; ein Sofort-Lauf liest alles neu. Aus Airtable: `Config`, `Kanäle` (gibt es einen anbietbaren Kanal? #219), `Leads`, `Firmen` (nur gesperrte, #687), `Termine`, `Kampagnen`, `Leitfäden`, `Aktionen`, `Anrufe`, `Stellenanzeigen` |
| **Ausgaben** | `Config`: `dispatcher_last_run` (Lebenszeichen, bei jedem Lauf, #536). `Leads`: `Reserviert bis`, `Reservierung`, `Versuche`, `Letzter Versuch`, vorläufiger `Nächster Versuch`, beim ersten Wählen `Agent`. `Anrufe`: neuer Datensatz mit `Call-ID`, `Kampagne`, `Strategie`, `Prompt-Version`. LiveKit: `CreateDispatch` mit den Metadaten aus [`dispatch-metadata.md`](../contracts/dispatch-metadata.md) |
| **Fehlerfall** | Darf nicht gewählt werden (Kill-Switch, Anrufzeit, Sperrtag), endet der Lauf im Node „Gate“ ohne Fehler. Fehlt `livekit_api_key`, fehlt bei einem Zweittermin der Gesprächsstand oder fehlt die Kampagne, wirft der Lauf einen Fehler. Schlägt der Dispatch fehl, wird der Lead gesperrt (`Wählbar` aus, `Fehlernotiz`) und der Lauf wirft absichtlich einen Fehler. Jeder dieser Fehler löst den Fehler-Stopp aus, wenn er als Error-Workflow verknüpft ist. Ein Fehler beim Schreiben des Lebenszeichens bricht den Lauf nicht ab; läuft der Dispatcher gar nicht mehr, meldet das der [Alert](#alert) |
| **Config** | `dispatcher_last_run` (wird geschrieben, #536), `dial_enabled`, `test_mode`, `anzeigenummer`, `timezone`, `call_days`, `call_window_start`, `call_window_end`, `sperrtage`, `max_attempts`, `max_parallel_calls`, `max_parallel_hard_limit`, `max_call_seconds`, `retry_hours`, `retry_slots`, `ab_split_gptlive_percent`, `livekit_api_key`, `livekit_http_url`, `hormones_enabled` (nur weitergereicht, #360) |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales LiveKit“ (JWT) |

Vor dem Gate schreibt jeder Lauf sein Lebenszeichen: den Beginn des Laufs nach `Config.dispatcher_last_run` (Nodes „Heartbeat payload“ und „Write heartbeat“, eigener Zweig an „Load config“, #536). Das geschieht auch, wenn das Gate danach nichts durchlässt. Fehlt der Schlüssel in `Config`, schreibt der Lauf nichts.

Der Ablauf in sechs Schritten:

1. **Gate.** Nur weiter, wenn `dial_enabled` genau `true` ist, heute ein Anruftag und kein Sperrtag ist und die Uhrzeit im Fenster liegt. Das Fenster endet 15 Minuten vor `call_window_end`. Testbetrieb gilt, wenn `test_mode` nicht `false` ist, kein Kanal anbietbar ist (`Aktiv`, `Einkauf netto` > 0, `Listenpreis SC` > 0; #219) oder `anzeigenummer` leer ist; dann kommen nur Leads mit `Testdaten` in Frage. Leitungen = der kleinere Wert aus `max_parallel_calls` und `max_parallel_hard_limit` (im Code nie über 20).
2. **Kandidaten lesen.** Zuerst die Kampagnen im Status `Aktiv` oder `Test` („Find campaigns“); „Lead filter“ macht daraus eine Bedingung, sodass nur Leads dieser Kampagnen gelesen werden (#519). „Find eligible leads“ liest bis zu 50 wählbare Leads, neueste Anzeige zuerst (Formel im Node; Bedingungen siehe [02 Datenmodell](02-datenmodell.md#der-lead-status-und-wähl-steuerung)). „Find priority leads“ liest mit derselben Bedingung zusätzlich fällige Rückrufe und Zweittermine, damit sie nicht hinter diesen 50 verschwinden. Findet „Find eligible leads“ nichts, endet der Lauf.
3. **Auswählen** („Select calls“). Nur Leads, deren Kampagne heute läuft und einen gültigen Leitfaden hat ([06 Kampagnen](06-kampagnen.md)). Reihenfolge: fälliger Zweittermin, dann vereinbarter Rückruf, dann Leads ohne bisherigen Versuch, dann der Rest; innerhalb davon die frischere Anzeige zuerst. Je Kampagne gelten `Anteil Leitungen %` und `Tageslimit Anrufe`. Übersprungen wird eine Telefonnummer, die gerade reserviert ist oder in den letzten 20 Stunden über einen anderen Lead versucht wurde.
4. **Reservieren.** Lead frisch lesen und prüfen, dann `Reserviert bis` (jetzt plus `max_call_seconds` plus 10 Minuten) und die Kennung `Reservierung` schreiben.
5. **Warten und bestätigen.** Einige Sekunden warten („Settle“), `dial_enabled` noch einmal lesen, alle laufenden Reservierungen lesen. Weiter geht es nur für Leads, die noch die eigene Kennung tragen und innerhalb der Leitungszahl liegen. Ein Lauf, der zu lange gebraucht hat, wählt nicht. Die Zeit zählt ab dem Ende der Auswahl (`selected_at` aus „Select calls“, #519), nicht ab dem Gate.
6. **Dispatch.** Metadaten bauen (mit Anzeigentext, höchstens 7.000 Zeichen, `campaign` und seit #499 optional `anzeigen_anzahl_30_tage`/`anzeigen_anzahl_stand` aus der verknüpften Anzeige, nur Quelltext), Datensatz in `Anrufe` anlegen, Token erzeugen (fünf Minuten gültig, nur für diesen Raum), `CreateDispatch` aufrufen.

Hintergrund: [ADR-0011](../adr/0011-anrufablauf-und-dispatch-vertrag.md), [ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md), [ADR-0020](../adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md), [ADR-0028](../adr/0028-kampagnen-modell.md). Wer die Wählregeln hier ändert, zieht [`dashboard/src/summary.ts`](../../dashboard/src/summary.ts) im selben PR nach ([`AGENTS.md`](../../AGENTS.md) §6).

### Agent-Tools

| | |
| --- | --- |
| **Zweck** | Führt alle Tools der Agentin aus; dazu die zwei internen Meldungen des Agent-Codes (`report_error`, `report_call_quality`). Ein Webhook. Nur hier werden Preis, Rabatt, Status und IDs entschieden |
| **Auslöser** | Webhook `POST /webhook/stepsales-tools`, Header-Auth mit `X-StepSales-Secret` |
| **Eingaben** | `tool`, `call_id`, `lead_id`, `agent`, `seq`, `args` und der Header `Idempotency-Key` ([`tools-webhook.md`](../contracts/tools-webhook.md)). Aus Airtable je Aufruf: `Config`, der Lead, der Anruf; je Tool `Pakete`, `Kanäle`, `Aktionen`, `Angebote`, `Termine` |
| **Ausgaben** | Antwort an den Agent. `Leads` (Qualifizierung, Status, Rechnungsanschrift, Folgen des Ergebnisses), `Angebote`, `Termine`, `Anrufe` (Ergebnis; seit #313 im Quelltext auch die acht Felder zur Gesprächsqualität), `Fehler-Log` (Person will einen Menschen sprechen, #637; technische Fehler, #697). Aufrufe: „Mail senden“, „Zahlung“, Google Calendar, „Dispatcher“ |
| **Fehlerfall** | Ungültige Anfrage: HTTP 400 mit `bad_request`, nichts geschrieben. Fachliche Ablehnung: HTTP 200 mit `ok: false` und einem Fehlercode. Technischer Fehler: der Lauf bricht ab, der Agent bekommt einen 5xx, wiederholt einmal und sagt dann offen, dass die Bestätigung fehlt (#639). Der Start des Dispatchers am Ende darf scheitern, ohne die Antwort zu ändern. Die zwei internen Zweige `report_error` und `report_call_quality` zweigen vor „Load config“ ab und halten Fehler vom Fehler-Stopp fern (`onError`, Antwort `stored: false`) |
| **Config** | `kanal_listenpreis_nennen`, `empfehlungsregeln_tabelle` (beide seit #438 im Quelltext, in Airtable nicht angelegt), `timezone`, `call_days`, `call_window_start`, `call_window_end`, `sperrtage`, `max_attempts`, `retry_slots`, `retry_cycles`, `retry_cycle_days`, `retry_cycle_windows`, `retry_day_gap_workdays`, `retry_min_gap_minutes`, `callback_default_time`, `callback_default_days`, `default_max_rabatt_prozent`, `angebot_gueltig_tage`, `termin_dauer_min`, `kalender_dienst`, `kalender_id`, `zweittermin_durch`, `payment_enabled` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Tools Secret“ (Header-Auth), „StepSales Google Calendar“ |

Aufbau: „Validate request“ prüft die Anfrage, dann lesen drei Nodes Config, Lead und Anruf. „Check call lead“ lehnt alle schreibenden Tools mit `call_lead_mismatch` ab, wenn der Anruf zu einem anderen Lead gehört (#523). Dann verzweigt „Route by tool“ auf einen Zweig je Tool.

| Tool | Was der Zweig tut |
| --- | --- |
| `get_packages` | aktive Pakete lesen und zurückgeben |
| `kanaele_empfehlen` | höchstens drei aktive Kanäle; Preis = `Kanäle.Verkaufspreis netto` aus Airtable, Höchstrabatt je Kanal aus `Max Rabatt %` (#460); der Einkauf verlässt n8n nie, der Marktpreis nur mit `Config.kanal_listenpreis_nennen`. Seit #438 je Kanal `leistungen` und höchstens zwei `aussagen` aus `Marketing-Aussagen` (Node „Channels: find statements“; fail-closed, Regeln im [Vertrag](../contracts/tools-webhook.md)) |
| `kanal_suchen` | sucht im ganzen Katalog nach Name und Alias („Search: list catalog“, danach derselbe Weg wie `kanaele_empfehlen`); nicht anbietbar → nur der Name, dazu Bundle oder Alternative (ADR-0038) |
| `qualify_lead` | nur genannte Felder am Lead ändern, Score rechnen, Status höchstens anheben |
| `create_offer` | Paket oder ein bis drei Kanäle; Rabatt gegen die Grenze prüfen; gültige Aktion suchen; Angebot mit Endpreis anlegen |
| `send_followup` | nur mit `email_confirmed` aus dem Agent-Code (#523); Mail über „Mail senden“; bei einem Angebot danach Status „gesendet“; bei `material` die Kanäle aus `kanal_ids` mit Leistung und Laufzeit, ohne Preis (#627) |
| `schedule_second_call` | Zeit gegen die Anrufzeiten prüfen, Kalendereintrag, Termin anlegen, optional Bestätigungsmail (nur mit `email_confirmed`) |
| `save_billing_address` | bestätigte Rechnungsanschrift am Lead speichern |
| `send_payment_link` | Freischaltung, Kaufzusage (`purchase_confirmed`), bestätigte E-Mail, DNC und bestätigte Anschrift prüfen, dann „Zahlung“ aufrufen |
| `log_call_outcome` | Ergebnis am Anruf speichern, Folgen am Lead setzen (DNC, Rückruf, nächster Versuch nach [ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md)), danach den Dispatcher starten |
| `report_error` | technische Fehler der Agentin ins `Fehler-Log`, ein Eintrag je Meldung (eine je Anruf, am Ende); zweigt vor allen Abfragen ab, auch ohne Lead (#697) |
| `report_call_quality` | nur Agent-Code am Gesprächsende (#313): nur Zahlen und LiveKit-Session-ID; sucht den Anruf über die Call-ID und schreibt die acht Qualitätsfelder. Kein Modell-Tool; zweigt vor „Load config“ ab, auch ohne Lead. In Airtable noch nicht angelegt (Quelltext) |

Alle Regeln und Fehlercodes: [`tools-webhook.md`](../contracts/tools-webhook.md).

### Inbound

| | |
| --- | --- |
| **Zweck** | Ordnet einen eingehenden Anrufer einem Lead zu. Verkauf läuft danach über Agent-Tools mit derselben `call_id` |
| **Auslöser** | Webhook `POST /webhook/stepsales-inbound`, dasselbe Secret wie Agent-Tools |
| **Eingaben** | `tool` (`lookup_caller`, `link_inbound_call`, `create_inbound_lead`), `call_id`, `agent` = `stepsales-inbound`, `args` ([`inbound-webhook.md`](../contracts/inbound-webhook.md)). Aus Airtable: `Config`, `Leads`, `Anrufe`, `Stellenanzeigen`, `Kampagnen`, `Leitfäden`, `Aktionen` |
| **Ausgaben** | Antwort mit Treffern, Hinweis und `kampagne`. `Anrufe`: Upsert über `Call-ID` mit `Typ` = `inbound`. `Leads`: `Reserviert bis` (sperrt den Lead für den Dispatcher); bei `create_inbound_lead` ein neuer Lead, nicht wählbar |
| **Fehlerfall** | Ungültige Anfrage: 400. Ein Lesefehler bei Kampagnen, Leitfäden, Aktionen oder Anzeigen bricht nicht ab: Die Zuordnung läuft weiter, `kampagne` und Anzeigentext sind dann leer und die Agentin bleibt im neutralen Ablauf |
| **Config** | `timezone`, `inbound_hold_minutes`, `test_mode`, `agent_persona`, `firma_name`, `hormones_enabled` (nur weitergereicht, #360), `max_call_seconds` (nur weitergereicht, #640) |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Tools Secret“ |

Der Code, der die Kampagne auswählt, ist eine wörtliche Kopie aus `dispatcher.ts`. Ein Test schlägt fehl, wenn beide auseinanderlaufen (`agent/tests/test_n8n_inbound_kampagne.py`).

### Ergebnisabgleich

| | |
| --- | --- |
| **Zweck** | Räumt auf, was ohne Ergebnis hängen geblieben ist |
| **Auslöser** | Zeitplan `*/10 8-19 * * 1-5` |
| **Eingaben** | `Config`, `Anrufe`, `Termine`, `Leads` |
| **Ausgaben** | Drei Teile. (1) Anrufe ohne Ergebnis, deren Start länger als `max_call_seconds` plus 15 Minuten her ist: Anruf auf `failed`, Lead: Reservierung frei, `Wählbar` aus, `Fehlernotiz`. (2) Zweittermine, die 45 Minuten nach Beginn noch `scheduled` sind: `done`, wenn ein Zweittermin-Gespräch stattfand, sonst `rescheduled` und Lead gesperrt. (3) Rückrufe, die länger als `callback_overdue_minutes` überfällig sind und nicht gewählt wurden: Eintrag im `Fehler-Log` (Stufe `error`) |
| **Fehlerfall** | Kein automatischer neuer Versuch: gesperrte Leads prüft ein Mensch. Ein Fehler im Lauf löst den Fehler-Stopp aus, wenn er verknüpft ist |
| **Config** | `max_call_seconds`, `callback_overdue_minutes` |
| **Credentials im Quelltext** | „StepSales Airtable“ |

### LiveKit-Ereignisse

| | |
| --- | --- |
| **Zweck** | Schneller Rückfall, wenn ein Anruf ohne `log_call_outcome` endet (Absturz, Abbruch). Ohne ihn bliebe die Leitung bis zum Ablauf der Reservierung belegt |
| **Auslöser** | Webhook `POST /webhook/stepsales-livekit`. n8n antwortet sofort mit 200 und arbeitet danach |
| **Eingaben** | Das LiveKit-Ereignis mit Signatur im Header. Verarbeitet wird nur `room_finished` für Räume mit dem Namen `call-…` oder mit dem Merkmal `dnc_pending` in den Raum-Metadaten (#532, auch Inbound). Aus Airtable: der Lead mit dieser `Reservierung`, der Anruf mit dieser `Call-ID` |
| **Ausgaben** | Nach 15 Sekunden Wartezeit: Trägt der Lead noch genau diese Reservierung und hat der Anruf kein Ergebnis, dann Anruf auf `failed`, Lead: `Reserviert bis` leer, `Wählbar` aus, `Fehlernotiz`. Danach Start des Dispatchers. Mit Ergebnis: nichts. **Mit Merkmal `dnc_pending`** (#532, statt dieses Wegs): Fehlt `DNC` am Lead oder `dnc_requested` am Anruf, wird beides nachgetragen, und im `Fehler-Log` steht „Sperrwunsch nachgetragen · <Call-ID>“ (Stufe `error`, der Alert meldet ihn). Ohne zugeordneten Lead: „Sperrwunsch ohne Lead · <Call-ID>“, von Hand sperren |
| **Fehlerfall** | Falsche oder fehlende Signatur, falsche Prüfsumme, anderes Ereignis: nichts geschieht. Direkt vor dem Schreiben werden Anruf und Lead noch einmal gelesen, damit ein spät angekommenes Ergebnis nicht überschrieben wird. Abschalten heißt: Workflow deaktivieren; dann gilt wieder der Ergebnisabgleich |
| **Config** | keine |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales LiveKit“ (prüft die Signatur) |

### Fehler-Stopp

| | |
| --- | --- |
| **Zweck** | Schaltet das Wählen bei einem Fehler ab (fail-closed) |
| **Auslöser** | Error-Trigger: läuft, wenn ein Workflow fehlschlägt, der ihn als Error-Workflow eingetragen hat. Vorgesehen für Dispatcher, Ergebnisabgleich und Agent-Tools |
| **Eingaben** | Name des Workflows, letzter Node, Fehlermeldung, Link zur Ausführung. Aus Airtable: `Config` |
| **Ausgaben** | `Config.dial_enabled` = `false`; in `Beschreibung` steht `AUTO-STOP <Zeit>: <Workflow> / <Node>: <Fehler>`. Alarm-Mail an `alarm_email`, sonst an `absender_adresse` |
| **Fehlerfall** | Fehlt die Zeile `dial_enabled`, bricht er mit Fehler ab. Scheitert die Mail, bleibt das Wählen trotzdem abgeschaltet. Wieder einschalten nur von Hand: [`kill-switch.md`](../runbooks/kill-switch.md) |
| **Config** | `dial_enabled`, `alarm_email`, `absender_adresse` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Gmail“ |

---

## Mail und Geld

### Mail senden

| | |
| --- | --- |
| **Zweck** | Der einzige Baustein, der Mails an Kunden verschickt |
| **Auslöser** | Sub-Workflow. Aufrufer: Agent-Tools, Follow-up-Sequenz, Nach Zahlung |
| **Eingaben** | `zweck` (zum Beispiel `offer`, `recap`, `material`, `fu1` bis `fu3`, `appointment_confirmation`, `post_sale_request`, `published_confirmation`), `lead_id`, `empfaenger`, `fu_id`, `angebot_id`, `vars`. Aus Airtable: `Config`, aktive Vorlagen zum Zweck (genommen wird die der Kampagne des Leads, sonst die allgemeine), vorhandener Follow-up mit dieser `FU-ID`, der Lead, das Angebot zu `angebot_id` und dessen Aktion für die Platzhalter der Aktion (#231, [`n8n/workflows/README.md`](../../n8n/workflows/README.md)) |
| **Ausgaben** | Versand über die Gmail-API. `Follow-ups`: Upsert über `FU-ID` mit Status `planned`, dann `sent` oder `failed`. Antwort `{ok, data: {fu_id, status}}` |
| **Fehlerfall** | Blockiert ohne Versand und mit `ok: false` (Code in Klammern): `FU-ID` fehlt (`fu_id_missing`), Adresse des Empfängers ungültig (`invalid_email`), Lead auf DNC (`lead_dnc`), Testbetrieb ohne Testdaten-Lead (`test_mode`), keine aktive Vorlage (`template_missing`), `mail_dienst` nicht `gmail` (`mail_service_unsupported`), ein Platzhalter ohne Wert, auch `{{signatur}}` und die Platzhalter einer Aktion, die nicht mehr läuft (`placeholder_missing`; Ausnahme `{{rueckruf}}`: ohne Wert entfällt nur die Zeile, #627), `Config.absender_adresse` fehlt oder ist ungültig (`sender_missing`). Kein zweiter Versand, Antwort `ok: true` mit `duplicate: true`: Follow-up mit dieser `FU-ID` ist schon `sent` (Status `sent`), oder er ist `planned` und jünger als fünf Minuten (Status `sending`). Fehler bei Gmail: Follow-up `failed`, Antwort `mail_failed`; den Eintrag meldet der Alert |
| **Config** | `mail_dienst`, `absender_name`, `absender_adresse`, `reply_to`, `mail_bcc_intern`, `mail_signatur`, `test_mode`, `timezone` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Gmail“ |

Die Vorlagen stehen in der Tabelle `Mail-Vorlagen`; ihre Texte sind in [`airtable/mail-vorlagen.md`](../../airtable/mail-vorlagen.md) versioniert. Entscheidung: [ADR-0010](../adr/0010-mail-und-kalender-konfigurierbar.md).

### Follow-up-Sequenz

| | |
| --- | --- |
| **Zweck** | Schickt nach einem versendeten Angebot bis zu drei Erinnerungen (FU1 bis FU3) |
| **Auslöser** | Zeitplan `0 10 * * 1-5` |
| **Eingaben** | `Config`, Angebote mit Status `sent`, vorhandene `Follow-ups`, offene Leads (`proposal_pending`, `negotiating`, `verbally_closed`, kein DNC), `Pakete`, `Kampagnen` (Abstände je Kampagne) und `Aktionen` (#231) |
| **Ausgaben** | Je Angebot höchstens eine Mail je Lauf über „Mail senden“. `FU-ID` = `fu:<Angebot-ID>:fuN` |
| **Fehlerfall** | Hat `fu_abstand_tage` keine drei Werte, bricht der Lauf mit Fehler ab. FU2 entfällt, wenn das Angebot abgelaufen ist. Hat das Angebot eine Aktion, die vorbei, abgeschaltet oder nicht lesbar ist, gibt es kein Follow-up mehr; ebenso, wenn das Versanddatum oder die Zeitzone nicht lesbar ist (#231). Antworten von Kunden wertet niemand automatisch aus; den Lead-Status pflegt ein Mensch |
| **Config** | `fu_abstand_tage`, `timezone` |
| **Credentials im Quelltext** | „StepSales Airtable“ |

### Zahlung

| | |
| --- | --- |
| **Zweck** | Erzeugt die Stripe-Rechnung, bucht die Zahlung und prüft täglich nach. Einziger Weg zu `paid` |
| **Auslöser** | Drei: (A) Sub-Workflow „Create invoice“, aufgerufen von Agent-Tools; (B) Webhook `POST /webhook/stepsales-stripe`; (C) Zeitplan `30 8 * * 1-5` |
| **Eingaben** | (A) `angebot_id`, `email`, optional `lead_id`. (B) ein Stripe-Ereignis; verwendet wird nur dessen ID. (C) nichts. Aus Airtable: `Config`, `Angebote`, `Zahlungen`, `Follow-ups`, `Leads` |
| **Ausgaben** | (A) Stripe: Kunde, Rechnung, Positionen, Finalisieren, Versand. `Zahlungen` neu (`pending`), Angebot und Lead auf `payment_pending`, `Follow-ups` mit dem Versand. (B) Zahlung, Angebot und Lead auf `paid`, oder `amount_mismatch`. (C) nur Einträge im `Fehler-Log` |
| **Fehlerfall** | (A) Sperren vor jedem Stripe-Aufruf: Zahlung nicht freigeschaltet, DNC, Testbetrieb ohne Testdaten, Rechnungsanschrift fehlt; jeweils `ok: false` mit Code. Scheitert der Versand, bleibt die Rechnung offen, der Follow-up steht auf `failed`, ein Eintrag geht ins `Fehler-Log`, Antwort `invoice_send_failed`. (B) Signatur fehlt, ist falsch oder älter als 5 Minuten: 400, ohne Anfrage an Stripe. Unbekanntes Ereignis: 400. Anderer Typ als `invoice.paid`: 200 „ignored“. Betrag oder Modus passt nicht: nicht gebucht, Eintrag im `Fehler-Log`. Die Antwort kommt erst nach dem Schreiben, damit Stripe bei einem Fehler erneut sendet; die Zahlung wird zuletzt geschrieben, damit die Wiederholung nicht als doppelt gilt (#640). (C) bucht nie |
| **Config** | `payment_enabled`, `stripe_tax_rate_id`, `zahlungsziel_tage`, `rechnung_fusszeile`, `rechnung_position`, `test_mode`, `timezone` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Stripe Test“, „StepSales Stripe Webhook Test“ |

Die Echtheit des Webhooks prüft der Workflow zweifach: zuerst die Signatur von Stripe über den Rohtext (Secret im Credential „StepSales Stripe Webhook Test“), danach fragt er das Ereignis mit dem eigenen Schlüssel bei Stripe ab (#232). Alles Weitere: [`zahlung.md`](../contracts/zahlung.md), Testablauf in [`stripe-test.md`](../runbooks/stripe-test.md).

### Nach Zahlung

| | |
| --- | --- |
| **Zweck** | Holt nach der Zahlung die Angaben des Kunden ein und meldet dem Team, was zu veröffentlichen ist |
| **Auslöser** | Zeitplan `*/10 * * * *` und das Formular `/form/stepsales-angaben?token=…` |
| **Eingaben** | Zeitplan: bezahlte `Zahlungen`, `Einreichungen`, Leads im Status `paid` oder `onboarding_pending`, Follow-ups des Rechnungsversands (für die Mail-Adresse), aktive Fragen der `Abfrageliste`. Formular: der Token aus dem Link und die Antworten |
| **Ausgaben** | Zeitplan: neue `Einreichungen` mit Token, Lead auf `onboarding_pending`, Mail `post_sale_request` mit dem Formular-Link, eine Erinnerung nach `onboarding_reminder_days`, eine Warnung im `Fehler-Log` nach `onboarding_warn_days`. Seit #523 auch im `Fehler-Log`: Mail blockiert oder gescheitert, Lead zur Einreichung fehlt, „eingereicht“ seit `onboarding_publish_warn_days` Tagen ohne Veröffentlichung, Telegram-Aufgabe gescheitert. Steht eine Einreichung auf „veröffentlicht“ (setzt das Team von Hand), geht die Mail `published_confirmation` raus und der Lead wird `fulfilled`. Formular: Antworten und Dateien in `Einreichungen`, Aufgabe per Telegram ans Team |
| **Fehlerfall** | Ungültiger oder unbekannter Token: eine Hinweisseite statt des Formulars, nichts geschrieben. Solange eine aktive Frage `Platzhalter` ist, gibt es kein Onboarding für echte Leads (Regel 15 in `schema.md`). Fehler bei Mail, Datei-Upload oder Telegram brechen den Lauf nicht ab; Mail- und Telegram-Fehler stehen seit #523 im `Fehler-Log`, seit #639 auch Dateien, die nicht in Airtable ankommen (größer als 5 MB oder Upload gescheitert; Anzahl und Grund, kein Dateiname) |
| **Config** | `angaben_form_url`, `onboarding_reminder_days`, `onboarding_warn_days`, `onboarding_publish_warn_days`, `telegram_chat_id` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Alerts (Telegram)“ |

Entscheidung: [ADR-0018](../adr/0018-rechnung-zahlung-und-onboarding.md).

---

## Überwachung

### Alert

| | |
| --- | --- |
| **Zweck** | Meldet neue Fehler per E-Mail und Telegram |
| **Auslöser** | Zeitplan `*/10 * * * *` |
| **Eingaben** | `Config`, `Fehler-Log` (Stufe `error` oder `critical`, noch kein Alert, nicht erledigt), fehlgeschlagene Mails aus `Follow-ups`, Anrufe, die der Ergebnisabgleich auf `failed` gesetzt hat, eingehende Anrufe mit `no_answer`, deren Zusammenfassung mit „Agentin blieb stumm“ beginnt (#669, Eintrag „Agentin stumm“, `error`; Lead unverändert), ein automatischer Stopp in `Config.dial_enabled`, das Lebenszeichen des Dispatchers in `Config.dispatcher_last_run` (#536): bei `dial_enabled` = `true` in der Anrufzeit älter als 10 Minuten, leer oder nicht lesbar → Eintrag „Dispatcher läuft nicht“ (`error`); Schlüssel fehlt → „Dispatcher-Lebenszeichen nicht eingerichtet“ (`warn`) |
| **Kostendeckel (#223)** | Stoppt ein Kostendeckel eine Lead-Regel, macht „Alert“ aus der Zeile von „Lead-Quellen (TheirStack)“ im `Fehler-Log` einen eigenen Eintrag „Kostendeckel erreicht“ (`error`), einmal je Lead-Regel und Monat; die technische Zeile wird abgehakt, nicht zusätzlich gemeldet |
| **Ausgaben** | Fehlende Einträge im `Fehler-Log` (Upsert über `Kurztext`), eine Sammelnachricht per E-Mail und Telegram, danach „Alert gesendet“ = an |
| **Fehlerfall** | „Alert gesendet“ wird erst nach erfolgreichem Versand gesetzt, seit #223 über die Datensatz-ID; sonst versucht es der nächste Lauf erneut. Ein Fehler eines Versandwegs bricht den Lauf nicht ab |
| **Config** | `alert_max_items`, `alarm_email`, `absender_adresse`, `telegram_chat_id`, `dashboard_url`, `dial_enabled`; seit #536 `dispatcher_last_run`, `timezone`, `call_days`, `sperrtage`, `call_window_start`, `call_window_end` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Gmail“, „StepSales Alerts (Telegram)“ |

### Tagesbericht

| | |
| --- | --- |
| **Zweck** | Kennzahlen des Vortags (montags Freitag bis Sonntag) |
| **Auslöser** | Zeitplan `30 7 * * 1-5` |
| **Eingaben** | `Config`, `Anrufe` (seit #313 im Quelltext zusätzlich die Qualitätsfelder), `Angebote`, `Zahlungen`, `Fehler-Log` im Zeitraum, seit #233 `Quell-Läufe` des Monats. Seit #223 dazu: ein anbietbarer Kanal (wie der Dispatcher, seit #219; vorher ein aktives Paket mit `Platzhalter`), `Kampagnen`, `Leitfäden` (Aktiv, Test), aktive `Aktionen`, wählbare `Leads` (nur `Kampagne`, `Testdaten`, `Versuche`, `Strategie`), die Angebote der Zahlungen im Zeitraum und die früheren Einträge des Berichts im `Fehler-Log` |
| **Ausgaben** | Ein Bericht per Telegram und E-Mail: Anrufe, Ergebnisse, mittlere Gesprächsdauer, Angebote, Zahlungen, Fehler. Testdaten getrennt gezählt. Seit #223 dazu je Kampagne Zustand, wählbare Leads und Zahlen des Zeitraums sowie die Hinweise „Kampagne endet bald“, „Aktion läuft aus“, „Kampagne ohne wählbare Leads“, „Leitfaden fehlt“, „Kampagne ungültig“, seit #224 „Aktiv ohne Testlauf“, im Testbetrieb eine Zeile dazu. Seit #313 im Quelltext je Rolle und Kampagne eine Zeile „Gesprächsqualität“ (Median der Anruf-Mediane, Maximum, Messwerte, Antworten, Überlappungen, Tool-Fehler, Tool-Ausfälle), nur wenn Anrufe Kennzahlen tragen. Neue Hinweise schreibt er einmal ins `Fehler-Log` (Upsert über `Kurztext`); sonst schreibt er nichts in Airtable. Einzelheiten: [README](../../n8n/workflows/README.md), „Quelltext weiter als n8n: Berichte und Hinweise je Kampagne“ |
| **Fehlerfall** | Ein Fehler eines Versandwegs bricht den Lauf nicht ab. Seit #223: Ein Fehler beim Lesen der Kampagnen-Daten oder beim Schreiben der Hinweise bricht den Lauf nicht ab und erzeugt keinen Hinweis |
| **Config** | `alarm_email`, `absender_adresse`, `telegram_chat_id`, `dashboard_url`; seit #223 `timezone`, `max_attempts`, `test_mode`, `anzeigenummer`, `kampagne_ende_warn_tage`, `aktion_ende_warn_tage`; seit #233 `kosten_livekit_usd_je_min`, `kosten_openai_usd_je_min`, `kosten_telefonie_usd_je_min`, `kosten_stripe_fix_eur`, `kosten_stripe_prozent`, `budget_warnstufen_prozent` und die sechs Monatsbudgets `budget_livekit_usd_monat`, `budget_telefonie_usd_monat`, `budget_openai_usd_monat`, `budget_apify_usd_monat`, `budget_theirstack_credits_monat`, `budget_stripe_eur_monat` |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Gmail“, „StepSales Alerts (Telegram)“ |

Entscheidung für Alert und Tagesbericht: [ADR-0019](../adr/0019-monitoring-dashboard-und-alerts.md).

### Löschfrist Leads

| | |
| --- | --- |
| **Zweck** | Leert Personendaten von Leads ohne Kauf nach einer Frist, dazu die TheirStack-Daten der Anzeige, die am Lead hängt (#257) |
| **Auslöser** | Zeitplan `15 3 * * *` |
| **Eingaben** | `Config`; alle Leads ohne Zahlung, auch schon geleerte (die Frist zählt nach einem Neuanlauf ab `Neuanlauf am`, #629); von `Stellenanzeigen` nur `id` und `Leads` der TheirStack-Anzeigen (`Quell-ID` beginnt mit `ts-`), bei denen laut Filter in Airtable `TheirStack Datensatz` oder `Hiring-Team (TheirStack)` gefüllt ist. Von `Anrufe` und `Follow-ups` nur `Lead` und Datum (#640). Den Inhalt der zu leerenden Felder in diesen drei Tabellen liest der Lauf nicht |
| **Ausgaben** | Je Lauf eine Zeile im `Fehler-Log` (Stufe `info`) mit den Zahlen: fällige Leads, übersprungene, und die Anzeigen mit TheirStack-Daten in vier Gruppen (fällig, zurückgehalten, wartend, ohne Lead). Nur bei `loeschung_aktiv` = `true`, in dieser Reihenfolge: 1. An der Anzeige werden `TheirStack Datensatz` und `Hiring-Team (TheirStack)` geleert, wenn jeder Lead daran in diesem Lauf geleert wird oder schon geleert ist und seine Frist abgelaufen ist. 2. Am Lead werden `Ansprechpartner`, `Rolle`, `E-Mail`, `Telefon`, `Notizen Team`, `Prüfung Notiz`, `Prüfung Voice Control`, `Rechnungsempfänger`, `Rechnung Straße`, `Rechnung PLZ` und `Rechnung Ort` geleert, `Wählbar` aus. Die Firma bleibt. Ausnahme: Bei DNC bleibt `Telefon` stehen, damit die Firma nicht wieder angerufen wird. Unabhängig davon (#640): `Anrufe.Anrufer-Nummer`, `Anrufe.Zusammenfassung` und `Follow-ups.Empfänger`, wenn der Datensatz selbst älter als die Frist ist und die Frist jedes Leads daran abgelaufen ist; bei einem Anruf ohne Lead zählt nur sein eigenes Datum, ein Follow-up ohne Lead bleibt |
| **Nicht erfasst** | Anzeigen ohne Lead und der Anzeigentext (#153). Eine Anzeige, an der auch ein Kunde hängt, behält ihre TheirStack-Daten (Entscheidung von Denis, 2026-12-10). Übersicht aller Orte: [02 Datenmodell](02-datenmodell.md), „Personendaten“ |
| **Fehlerfall** | Fehlt ein Wert oder ist er ungültig, gilt der sichere Standard: 60 Monate, nur zählen. Leads mit laufendem Abschluss oder Kauf (`verbally_closed` bis `fulfilled`) und reservierte Leads fasst er nie an. Scheitert das Leeren einer Anzeige, stoppt der Lauf vor den Leads; sie bleiben fällig |
| **Config** | `loeschfrist_nicht_kunde_monate`, `loeschfrist_nicht_kunde_ab`, `loeschung_aktiv` |
| **Credentials im Quelltext** | „StepSales Airtable“ |

Entscheidung: [ADR-0026](../adr/0026-loeschfrist-leads-ueber-config.md).

---

## Lead-Beschaffung

Die Workflows dieser Gruppe haben im Stand `cb51c8f` nur den manuellen Start. Seitdem kamen dazu: Webhook und Zeitplan in „Lead-Quellen (TheirStack)“ (#217), „TheirStack-Eingang“ und „TheirStack-Import“ (#258) und „Vorschlag umsetzen“ (#205); diese lesen `Config`-Schlüssel (Tabelle unten). Keiner legt beim Abruf Leads an, keiner wählt, keiner setzt `Wählbar`. Die älteren lesen keine `Config`-Schlüssel; ihre Einstellungen stehen in [`n8n/workflows/config/`](../../n8n/workflows/config/) und werden beim Generieren eingebettet, oder sie kommen aus `Lead-Regeln`.

Die gemeinsame Logik liegt in [`src/lib/`](../../n8n/workflows/src/lib/):

| Datei | Inhalt |
| --- | --- |
| `lead-core.js` | Anzeige normalisieren (`normalizePosting`), Firmen zusammenführen (`groupCompanies`), Signale und Score (`extractSignals`, `scoreLead`), Pflichtprüfung (`evaluateEligibility`), Strategie wählen (`routeStrategy`), Zuordnung der Felder je Lieferant (`mapApifyItem`, `mapTheirStackItem`), Leads bauen (`buildLeadRows`) |
| `theirstack-core.js` | Töpfe aus den Lead-Regeln, Verteilung des Budgets, Abrufe je Topf, feste Grenzen |
| `backfill-core.js` | Rechnung für den Einmal-Workflow „Anzeigentext nachtragen“ |

Der fachliche Entwurf dazu steht in [`docs/lead-intelligence/`](../lead-intelligence/ARCHITECTURE.md), der Datenvertrag in [`LEAD_DATA_CONTRACT.md`](../lead-intelligence/LEAD_DATA_CONTRACT.md).

### Lead-Quellen (Apify)

| | |
| --- | --- |
| **Zweck** | Holt Stellenanzeigen über Apify-Actors und speichert sie. Zur Rolle von Apify gibt es zwei Aussagen: [ADR-0030](../adr/0030-theirstack-als-lieferant.md) sagt: TheirStack wird Lieferant **neben** Apify. Ein Kommentar in Issue #217 vom 2026-12-10 (Entscheidung von Adel) sagt: Apify wird nicht mehr genutzt und bleibt nur als Reserve; alle Lead-Quellen laufen über TheirStack. Der ADR ist auf diesen Stand noch nicht nachgezogen; in einer Datei im Repo steht die Entscheidung nicht |
| **Auslöser** | von Hand |
| **Eingaben** | Eingebettet: Quellen mit Actor und Kostendeckel aus `config/sources.json`, Suchbegriffe aus `config/berufsfilter.json`, Sperrliste aus `config/sperrliste.json`. Aus Airtable: `Firmen` |
| **Ausgaben** | `Quell-Läufe` (Upsert über `Lauf-ID`), `Firmen` (bekannt: aktualisieren, neu: anlegen), `Stellenanzeigen` (Upsert über `Anzeigen-Key`, mit Anzeigentext und Adresse; #499 `Anzahl Anzeigen 30 Tage` und `Anzahl Anzeigen Stand` bleiben bei Apify leer) |
| **Fehlerfall** | Der Fehler einer Quelle stoppt die anderen nicht. Im Testmodus (Standard in `sources.json`) laufen nur drei Suchbegriffe mit kleinem Kostendeckel. Firmen mit gleichem Namen und anderer PLZ werden nicht zusammengeführt, sondern mit `needs_review` markiert |
| **Config** | keine |
| **Credentials im Quelltext** | „StepSales Airtable“, „Apify account“ |

### Lead-Quellen (TheirStack)

> Die Datei kam mit PR #287 nach Commit `cb51c8f` auf `main` (`n8n/workflows/src/lead-quellen-theirstack.ts`, generiert aus `templates/lead-quellen-theirstack.template.ts`). Dieser Abschnitt beschreibt den Quelltext auf `450a081` (2026-12-14). In n8n ist der Workflow seit dem 2026-12-10 angelegt und inaktiv, auf dem Stand ohne #217 und #325 (README, Tabelle „Übersicht“; am 2026-12-14 in n8n gelesen: inaktiv, zuletzt geändert am 2026-12-10).

| | |
| --- | --- |
| **Zweck** | Liest Stellenanzeigen von TheirStack, getrennt nach Töpfen (Kampagne, Altersfenster, Fundort) |
| **Auslöser** | Drei Starts: von Hand („Lauf starten“); Webhook `POST /webhook/stepsales-scraping-start` (Header-Auth, Body `{}` oder `regel_ids`); Zeitplan `5 * * * *`, fällig nur in der Stunde `scraping_zeitplan_stunde`. Webhook und Zeitplan lesen nur mit `scraping_enabled` = `true` |
| **Eingaben** | Schalter `NUR_ZAEHLEN` im Node „Einstellungen“ (im Repo immer `true`, gilt für den Hand-Start). Aus Airtable: `Config`, `Kampagnen`, `Lead-Regeln` mit `Lieferant` = `theirstack`, `Quell-Läufe` des Monats, schon gespeicherte `Stellenanzeigen`, `Firmen`. Von TheirStack: Guthaben, Zählung je Topf, Anzeigen. Anzeigen für Ausbildung, Praktikum und Ähnliches schließt schon die Suche aus (`job_title_pattern_not`, #325), ebenso Firmen ausgeschlossener Branchen (`industry_id_not_or_null`, #498; im Repo, noch nicht in n8n) |
| **Ausgaben** | Nur zählen: eine Übersicht in der Ausführung (je Topf vorhanden, geplant, umgelegt, zu lesen); nichts wird gespeichert. Schreiben (Hand-Start mit `NUR_ZAEHLEN` = `false`; Webhook und Zeitplan mit `scraping_schreiben` = `true`): `Quell-Läufe` (ein Datensatz je Topf, mit `Credits verbraucht`, `Kosten USD`, `Kostendeckel USD`), `Firmen`, `Stellenanzeigen` mit dem vollständigen Datensatz als Anhang (seit #499 zusätzlich `Anzahl Anzeigen 30 Tage` und `Anzahl Anzeigen Stand`, nur Quelltext), Zeilen im `Fehler-Log` |
| **Fehlerfall** | Fail-closed: Fehlt ein Schlüssel, steht er doppelt oder ist `Config` nicht lesbar, startet weder Webhook noch Zeitplan, und es wird nur gezählt. Kostendeckel je Lauf und je Monat aus der Lead-Regel, umgerechnet mit `theirstack_usd_je_credit`; ein Deckel ohne Preis stoppt die Regel. Der höchste mögliche Verbrauch wird vor dem Lesen in `Quell-Läufe` vorgemerkt, damit auch ein abgebrochener Lauf zum Monatsdeckel zählt (#217; im Repo, noch nicht in n8n). Gestoppte Regeln stehen als `error` im `Fehler-Log`. Kampagnen im Status `Pausiert` oder `Beendet` ergeben keinen Topf. Eine Sperre über das `Fehler-Log` lässt von gleichzeitigen Starts nur den frühesten laufen. Feste Grenzen im Code: Höchstzahl Credits je Lauf, nur bekannte Fundorte, LinkedIn gesperrt. Kein Error-Workflow: Der Fehler-Stopp wäre hier falsch, weil er das Wählen abschaltet |
| **Config** | `scraping_enabled`, `scraping_schreiben`, `scraping_zeitplan_stunde`, `scraping_zeitplan_wochentag`, `theirstack_usd_je_credit` (seit 2026-12-15 in Airtable als Entwurf angelegt: `scraping_enabled` und `scraping_schreiben` = `false`, Stunde 6, Wochentag 1, `theirstack_usd_je_credit` leer; die Werte entscheidet Denis. Mit diesen Werten läuft weiter nur der Hand-Start). Die Regeln kommen aus `Lead-Regeln`, die Sucheinstellungen aus `config/theirstack.json` |
| **Credentials im Quelltext** | „StepSales Airtable“, „Theirstack“ (Header-Auth), „StepSales Scraping Secret“ (Header-Auth für den Webhook, seit 2026-12-17 in n8n angelegt und am Node gesetzt, #465) |

Regeln der Töpfe, des Budgets und der Starts: README, Abschnitte „Töpfe und Budget für den TheirStack-Abruf“, „Workflow Lead-Quellen (TheirStack)“, „Start, Zeitplan und Kostendeckel“ und „Ausbildung, Praktikum und ähnliche schon in der Suche ausgeschlossen“. Entscheidung: [ADR-0030](../adr/0030-theirstack-als-lieferant.md).

### TheirStack-Eingang und TheirStack-Import

> Beide Dateien kamen mit #258 (PR #349) dazu: `theirstack-eingang.ts` (von Hand geschrieben) und `theirstack-import.ts` (generiert aus `templates/theirstack-import.template.ts`). Laut README stehen beide nur im Repo: in n8n nicht angelegt, nie gelaufen (am 2026-12-14 in n8n gelesen: Es gibt keinen Workflow mit diesen Namen).

| | TheirStack-Eingang | TheirStack-Import |
| --- | --- | --- |
| **Zweck** | Nimmt Zustellungen des TheirStack-Webhooks an (`job.new`, `job.closed`), prüft die Echtheit und legt das Ereignis in einem Puffer ab | Wertet den Puffer gesammelt aus und speichert die Anzeigen wie „Lead-Quellen (TheirStack)“; überwacht täglich Guthaben, Zustellungen und Tage ohne Ereignis |
| **Auslöser** | Webhook `POST /webhook/stepsales-theirstack-…` ohne Header-Auth; die Echtheit prüft die Signatur `X-TheirStack-Signature-256` (HMAC-SHA256 über den Rohtext) | Zeitplan `7 * * * *` (Sammel-Import) und `41 6 * * *` (Überwachung) |
| **Eingaben** | Rohtext und Header der Zustellung; n8n-Data-Table „StepSales TheirStack-Puffer“ (Ereignis-`id` schon da?) | Offene Ereignisse aus dem Puffer (höchstens 100 je Lauf); aus Airtable `Config`, `Firmen`, `Stellenanzeigen`; von TheirStack Guthaben und fehlgeschlagene Zustellungen |
| **Ausgaben** | Eine Zeile im Puffer je neuem Ereignis; Antwort `200`. Sonst nichts in Airtable | `Quell-Läufe` (je Fundort und Import), `Firmen`, `Stellenanzeigen` mit Datensatz als Anhang (seit #499 zusätzlich `Anzahl Anzeigen 30 Tage` und `Anzahl Anzeigen Stand`, nur Quelltext; Felder in Airtable noch nicht angelegt); `job.closed` setzt `Stellenanzeigen.Online` aus; Ereignisse im Puffer als verarbeitet markiert; eine Zeile im `Fehler-Log`. Legt keine Leads an |
| **Fehlerfall** | Signatur falsch oder fehlend: `403`, nichts gespeichert, höchstens eine Zeile (`warn`) je Stunde im `Fehler-Log`. Speichern gescheitert: `500`, TheirStack wiederholt. Dubletten über die Ereignis-`id` | Ohne offenes Ereignis endet der Lauf vor dem ersten Airtable-Node. Bricht ein Lauf vor dem Markieren ab, nimmt der nächste die Ereignisse wieder (Upsert über `Anzeigen-Key`). Treffer der Überwachung stehen als `error` im `Fehler-Log`; „Alert“ meldet sie |
| **Config** | keine | `theirstack_min_credits`, `theirstack_max_tage_ohne_ereignis`, `theirstack_puffer_tage`, `theirstack_webhook_id` (laut `schema.md` offen; ohne Wert ist die jeweilige Prüfung aus) |
| **Credentials im Quelltext** | „StepSales TheirStack Webhook Secret“ (Typ Crypto, laut README noch nicht angelegt), „StepSales Airtable“ | „StepSales Airtable“, „Theirstack“ |

Beide haben keinen Error-Workflow „Fehler-Stopp“. Einzelheiten, geprüfte Stellen der TheirStack-Doku und die Live-Schritte: README, Abschnitt „Nur Quelltext: TheirStack-Webhook“. Wo dabei Personendaten liegen: [02 Datenmodell](02-datenmodell.md), „Personendaten aus dem TheirStack-Import“.

### Vorschlag umsetzen

> Die Datei kam mit #205 (PR #309, #326) dazu: `vorschlag-umsetzen.ts`, von Hand geschrieben. In n8n am 2026-12-10 angelegt, inaktiv; der Vermerk vor dem Schreiben der Regel (PR #326) ist laut README seit dem 2026-12-15 auch in n8n.

| | |
| --- | --- |
| **Zweck** | Schreibt angenommene Vorschläge aus `Suchbegriff-Vorschläge` in `Lead-Regeln.Suchbegriffe` und lässt unbeantwortete nach `Verfällt am` verfallen. Der Lauf nimmt nichts von selbst an und ändert an einer Regel nur das Feld `Suchbegriffe` |
| **Auslöser** | Zeitplan `20 8-18 * * 1-5`; von Hand („Lauf starten“) |
| **Eingaben** | `Suchbegriff-Vorschläge` (offene und entschiedene ohne `Entschieden am`; umgesetzte für die Grenze je Monat), `Config`, `Lead-Regeln` (`Regel`, `Suchbegriffe`) |
| **Ausgaben** | Ohne `suchbegriffe_automatik_aktiv` = `true`: Probelauf, nur eine Zeile im `Fehler-Log`. Sonst in dieser Reihenfolge: Regeln neu lesen und prüfen, Vermerk `Umgesetzt am` am Vorschlag, `Suchbegriffe` der Regel, dann `Status`, `Entschieden am` und `Notiz` am Vorschlag; eine Zeile im `Fehler-Log`, wenn etwas geschehen ist |
| **Fehlerfall** | Kein offener Vorschlag: Der Lauf endet nach einem Airtable-Aufruf. Hat sich eine Regel seit der Planung geändert, endet der Lauf als Fehler, bevor etwas geschrieben ist. Bricht ein Lauf nach dem Schreiben der Regel ab, schließt der nächste den Vorschlag ab. Kein Error-Workflow „Fehler-Stopp“: Der würde das Wählen abschalten |
| **Config** | `suchbegriffe_automatik_aktiv`, `suchbegriffe_max_aenderungen_monat`, `suchbegriffe_max_je_regel` |
| **Credentials im Quelltext** | „StepSales Airtable“ |

Entscheidung: [ADR-0031](../adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md). Betrieb: [`suchbegriffe-vorschlaege.md`](../runbooks/suchbegriffe-vorschlaege.md). Regeln je Vorschlag: README, Abschnitt „Vorschlag umsetzen: Quelltext und Stand in n8n“.

### Leads aus Firmen

| | |
| --- | --- |
| **Zweck** | Macht aus Firmen und Anzeigen Leads und hält bekannte Leads aktuell |
| **Auslöser** | von Hand |
| **Eingaben** | `Firmen`, `Stellenanzeigen`, `Leads`, `Kampagnen` (Status Aktiv oder Test), aktive `Lead-Regeln`, fünf Schlüssel aus `Config` |
| **Ausgaben** | Neue Leads nur für Firmen mit dem Ergebnis `eligible` oder `needs_review`, immer `Wählbar` = aus. Bekannte Leads: nur `Eligibility Status`, `Eligibility Gründe`, `Rechtsgrundlage`, `Strategie`, `Score`, Link zur Firma, `Firmen-Schlüssel`, `Anzeige` (nur wenn noch leer), `Kampagne` (wenn leer oder wenn nach Priorität eine andere gewinnt, #215; nur im Quelltext), `Geprüft am`, `Regel-Version`. `Status`, `Wählbar` und `DNC` bleiben unberührt. Ausnahme seit #501 (Wiederansprache, nur im Quelltext): Eine neue Anzeige startet einen abgeschlossenen Lead neu (`Status` = `new`, `Wählbar` = aus, `Versuche` = 0, `Neuanlauf am`, Kampagne neu nach Priorität), nie bei DNC; an einem laufenden Lead wird die Anzeige nur verknüpft. Regeln: [`n8n/workflows/README.md`](../../n8n/workflows/README.md), Abschnitt „Wiederansprache“ |
| **Fehlerfall** | Ein Fehler in der Bewertung einer Firma führt zu `blocked`, nicht zu einem Anruf. Passt keine Kampagne, bleibt `Leads.Kampagne` leer; der Dispatcher wählt den Lead dann nicht |
| **Config** | `wiederansprache_ab` (leer = keine Wiederansprache), `max_attempts`, `retry_cycles` (#501), `loeschfrist_nicht_kunde_monate` (#629), `leads_nur_testdaten` (#650: nur `false` lässt echte Leads zu, sonst schreibt der Lauf nur Leads mit `Testdaten`; nur im Quelltext) |
| **Credentials im Quelltext** | „StepSales Airtable“ |

Die Pflichtprüfung (`evaluateEligibility`) verlangt unter anderem: Telefon aus der Anzeige, kein DNC an Lead oder Firma (seit #518 auch über gleiche Domain, Nummer oder Firmen-Schlüssel eines DNC-Eintrags), kein Ausschluss (rechtsnah, öffentlich einschließlich Kammern, Krankenkassen und Kirchengemeinden seit #517, Konzern, Personaldienstleister, Sperrliste), Größe und Anzahl der Anzeigen im Rahmen der Lead-Regel, freigegebene Quelle, deutsche Anzeige, frische Daten, mindestens eine Anzeige, die keine Ausbildung, kein Praktikum, kein duales Studium, keine Werkstudenten- oder Trainee-Stelle und keine Abschlussarbeit ist (#320, nur für neue Leads; Quelltext, noch nicht in n8n). Die genaue Liste steht in der README (Abschnitt „Bibliothek `src/lib/`“) und im [Datenvertrag](../lead-intelligence/LEAD_DATA_CONTRACT.md).

### Anzeigentext nachtragen (einmalig)

| | |
| --- | --- |
| **Zweck** | Einmal-Workflow: füllt für ältere Anzeigen den Text und die Anschrift nach, aus gespeicherten Apify-Ergebnissen. Startet keinen neuen Abruf |
| **Auslöser** | von Hand |
| **Eingaben** | Schalter `NUR_ZAEHLEN`, `VON`, `BIS`, `EINTRAEGE_LIMIT` im Node „Einstellungen“. Von Apify: Liste der Läufe und gespeicherte Einträge. Aus Airtable: `Stellenanzeigen`, `Firmen` |
| **Ausgaben** | Mit `NUR_ZAEHLEN` = `true` (Standard): nur Zahlen im Node „Ergebnis“. Sonst: füllt **leere** Felder in `Stellenanzeigen` und `Firmen`; überschreibt nichts, legt nichts an, ändert keine Leads |
| **Fehlerfall** | Kein Lauf im Zeitraum: Abbruch. Liefert ein Datensatz so viele Einträge wie das Limit, bricht er ab und schreibt nichts, statt nur einen Teil zu füllen |
| **Config** | keine |
| **Credentials im Quelltext** | „StepSales Airtable“, „Apify account“ |

Laut README ist der Lauf erledigt (Abschnitt „Stand in n8n: Anzeigentext nachtragen“). Entscheidung: [ADR-0023](../adr/0023-anzeigentext-anschrift-und-domain-aus-email.md).

### Lead-Stichprobe und Import Stichprobe

Zwei ältere Workflows aus dem ersten Lead-Pilot. Sie sind ein Export eines früheren Stands und weichen von den heutigen Regeln ab (andere Portale, andere Suchbegriffe; README, Abschnitt „Lead-Workflows: Abweichungen“).

| | Lead-Stichprobe (Apify) | Import Stichprobe → Leads |
| --- | --- | --- |
| **Zweck** | Kleine Stichprobe von zwei Portalen holen | Stichprobe in `Leads` übernehmen |
| **Auslöser** | von Hand | von Hand |
| **Eingaben** | Suchbegriffe und Kostenlimit im Node „Stichproben-Parameter“ | n8n-Data-Table „StepSales Lead-Stichprobe“, alle `Leads` |
| **Ausgaben** | n8n-Data-Table „StepSales Lead-Stichprobe“, nicht Airtable | Neue Leads mit `Wählbar` = aus, höchstens 200 je Lauf |
| **Fehlerfall** | Der Fehler eines Portals stoppt das andere nicht | Dubletten über Telefonnummer und Firmen-Schlüssel werden übersprungen. Nicht zwei Läufe gleichzeitig starten |
| **Config** | keine | keine |
| **Credentials im Quelltext** | „StepSales Apify“ | „StepSales Airtable“ |

---

## Kampagnen anlegen

### Kampagnen-Import

> Diese Datei kam mit #245 dazu (`n8n/workflows/src/kampagnen-import.ts`, generiert aus `templates/kampagnen-import.template.ts`). Laut README steht der Workflow nur im Repo: in n8n nicht angelegt, nie gelaufen.

| | |
| --- | --- |
| **Zweck** | Prüft eine Aufnahme-Datei ([`docs/kampagnen/`](../kampagnen/README.md)) und legt daraus eine Kampagne als Entwurf an: Kampagne, Leitfäden, eine Lead-Regel, Aktionen, Verknüpfungen |
| **Auslöser** | Webhook `POST /webhook/stepsales-kampagnen-import` mit eigenem Secret. Kein Agent ruft ihn auf. Ein Aufrufer im Airtable-Interface oder in Voice Control ist nicht gebaut |
| **Eingaben** | Im Aufruf: die Datei, `nur_pruefen` (Vorgabe `true`), `bei_vorhandener_kampagne` (Vorgabe `nichts`), `ausgeloest_von`, `datei_name`, `testdaten`. Aus Airtable: die Kampagne mit dieser Kampagnen-ID, dazu `Leitfäden`, `Lead-Regeln`, `Aktionen` (nur Name und Kampagne) |
| **Ausgaben** | Mit „nur prüfen“: nur die Antwort, was angelegt würde. Mit `nur_pruefen` = `false`: Datensätze in `Kampagnen` (`Status` = `Entwurf`), `Leitfäden` (`Status` = `Entwurf`), `Lead-Regeln` und `Aktionen` (`Aktiv` aus, `Scraping aktiv` aus), die Datei als Anhang und eine Notiz an der Kampagne, eine Zeile im `Fehler-Log` |
| **Fehlerfall** | Ungültige Anfrage oder Datei: Antwort 400 vor dem ersten Airtable-Node. Kampagnen-ID schon vorhanden: ohne ausdrückliche Wahl wird nichts geschrieben; Status nicht `Entwurf`: nie. Anhangfeld `Kampagnen.Aufnahme-Datei` nicht angelegt (Stand 2026-12-22): nichts geschrieben. Bricht ein Schreibschritt ab, läuft kein weiterer; Antwort 500, Eintrag der Stufe `error` im Fehler-Log, Notiz `Import unvollständig` an der Kampagne. Der Import löscht nichts. Kein Error-Workflow: Der Fehler-Stopp würde das Wählen abschalten |
| **Config** | keine |
| **Credentials im Quelltext** | „StepSales Airtable“, „StepSales Kampagnen-Import Secret“ (Header-Auth, noch nicht angelegt) |

Die Prüfung nutzt das Schema `docs/kampagnen/kampagne.schema.json`; der Generator bettet es ein, ein Test prüft den Gleichlauf. Vertrag mit allen Antworten: [`kampagnen-import.md`](../contracts/kampagnen-import.md). Regeln im Einzelnen: README, Abschnitt „Nur Quelltext: Kampagnen-Import“. Entscheidung zum Modell: [ADR-0028](../adr/0028-kampagnen-modell.md).

---

## Config-Schlüssel je Workflow auf einen Blick

Ermittelt mit derselben Suche wie in [`agent/tests/test_config_keys.py`](../../agent/tests/test_config_keys.py) (`keys_read_by_workflows`): 74 Schlüssel im Quelltext auf `450a081` (2026-12-14), 58 auf `cb51c8f`. Die fünf Schlüssel von „Lead-Quellen (TheirStack)“ findet diese Suche nicht, weil der Workflow sie über eine Filterformel mit anderer Schreibweise liest; sie sind unten aus dem Quelltext ergänzt.

| Workflow | Anzahl | Schlüssel |
| --- | --- | --- |
| Agent-Tools | 23 | siehe [Agent-Tools](#agent-tools) |
| Dispatcher | 18 | siehe [Dispatcher](#dispatcher) |
| Tagesbericht | 16 | `alarm_email`, `absender_adresse`, `telegram_chat_id`, `dashboard_url`; seit #223 `timezone`, `max_attempts`, `test_mode`, `anzeigenummer`, `kampagne_ende_warn_tage`, `aktion_ende_warn_tage`; seit #233 `kosten_livekit_usd_je_min`, `kosten_openai_usd_je_min`, `kosten_telefonie_usd_je_min`, `kosten_stripe_fix_eur`, `kosten_stripe_prozent`, `budget_warnstufen_prozent`. Dazu sechs Monatsbudgets, die der Code über eine Liste liest und die die Suche deshalb nicht zählt: `budget_livekit_usd_monat`, `budget_telefonie_usd_monat`, `budget_openai_usd_monat`, `budget_apify_usd_monat`, `budget_theirstack_credits_monat`, `budget_stripe_eur_monat`. Bedeutung: [`kosten-und-budget.md`](../runbooks/kosten-und-budget.md) |
| Mail senden | 8 | `mail_dienst`, `absender_name`, `absender_adresse`, `reply_to`, `mail_bcc_intern`, `mail_signatur`, `test_mode`, `timezone` (seit #231) |
| Zahlung | 7 | `payment_enabled`, `stripe_tax_rate_id`, `zahlungsziel_tage`, `rechnung_fusszeile`, `rechnung_position`, `test_mode`, `timezone` |
| Alert | 12 | `alert_max_items`, `alarm_email`, `absender_adresse`, `telegram_chat_id`, `dashboard_url`, `dial_enabled`; seit #536 `dispatcher_last_run`, `timezone`, `call_days`, `sperrtage`, `call_window_start`, `call_window_end` |
| Inbound | 7 | `timezone`, `inbound_hold_minutes`, `test_mode`, `agent_persona`, `firma_name`; seit #360 `hormones_enabled`; seit #640 `max_call_seconds` |
| Lead-Quellen (TheirStack) | 6 | `scraping_enabled`, `scraping_schreiben`, `scraping_zeitplan_stunde`, `scraping_zeitplan_wochentag`, `theirstack_usd_je_credit` (seit #217), `theirstack_original_url` (#306) |
| Nach Zahlung | 5 | `angaben_form_url`, `onboarding_reminder_days`, `onboarding_warn_days`, `onboarding_publish_warn_days`, `telegram_chat_id` |
| TheirStack-Import | 5 | `theirstack_min_credits`, `theirstack_max_tage_ohne_ereignis`, `theirstack_puffer_tage`, `theirstack_webhook_id` (seit #258), `theirstack_original_url` (#306) |
| Fehler-Stopp | 3 | `dial_enabled`, `alarm_email`, `absender_adresse` |
| Löschfrist Leads | 3 | `loeschfrist_nicht_kunde_monate`, `loeschfrist_nicht_kunde_ab`, `loeschung_aktiv` |
| Vorschlag umsetzen | 3 | `suchbegriffe_automatik_aktiv`, `suchbegriffe_max_aenderungen_monat`, `suchbegriffe_max_je_regel` (seit #205) |
| Ergebnisabgleich | 2 | `max_call_seconds`, `callback_overdue_minutes` |
| Follow-up-Sequenz | 2 | `fu_abstand_tage`, `timezone` |
| Übrige Lead-Workflows, Kampagnen-Import, TheirStack-Eingang, LiveKit-Ereignisse | 0 | – |

Bedeutung und Startwert jedes Schlüssels: [`airtable/schema.md`](../../airtable/schema.md), „Config-Schlüssel“.

## Einen Workflow ändern

1. Quelltext in `src/` ändern (bei generierten Dateien: Vorlage oder Bibliothek ändern und den Generator ausführen).
2. Tests in [`agent/tests/`](../../agent/tests/) anpassen (`test_n8n_*.py` führen die Code-Nodes mit fiktiven Daten aus).
3. README und, falls betroffen, Vertrag und `schema.md` im selben PR nachziehen ([`AGENTS.md`](../../AGENTS.md) §6).
4. SDK-Syntax und Node-Parameter aus der offiziellen Quelle belegen, nicht aus dem Gedächtnis (n8n-MCP `get_workflow_sdk_reference`, `search_nodes`).
5. Die Übernahme nach n8n ist ein eigener Schritt und braucht „bestätige“. Sie wird in der README protokolliert, mit Rückweg.
