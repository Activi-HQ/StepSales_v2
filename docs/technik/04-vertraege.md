# 04 Verträge: die Schnittstellen zwischen den Systemen

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** [`docs/contracts/`](../contracts/) auf `main`, Commit `cb51c8f`, abgeglichen mit dem Quelltext: [`call_context.py`](../../agent/src/stepsales_agent/call_context.py), [`campaign.py`](../../agent/src/stepsales_agent/campaign.py), [`n8n_client.py`](../../agent/src/stepsales_agent/n8n_client.py), [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts), [`agent-tools.ts`](../../n8n/workflows/src/agent-tools.ts), [`inbound.ts`](../../n8n/workflows/src/inbound.ts), [`zahlung.ts`](../../n8n/workflows/src/zahlung.ts), [`livekit-ereignisse.ts`](../../n8n/workflows/src/livekit-ereignisse.ts).
- **Nicht geprüft:** Ob n8n und die deployten Agents diesen Stand haben. Teile der Verträge stehen bisher nur im Quelltext. Siehe [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Stand in n8n“), [`docs/runbooks/deploy.md`](../runbooks/deploy.md) und die Tickets #281 und #283. Gegen Live-Webhooks wurde nichts aufgerufen.

[Zurück zum Inhalt](README.md)

## Übersicht

| Vertrag | Richtung | Datei | Umgesetzt in |
| --- | --- | --- | --- |
| Dispatch-Metadaten | n8n → Agent (über LiveKit) | [`dispatch-metadata.md`](../contracts/dispatch-metadata.md) | `dispatcher.ts` (Node „Build dispatch“), `call_context.py`, `campaign.py` |
| Tools-Webhook | Agent → n8n | [`tools-webhook.md`](../contracts/tools-webhook.md) | `n8n_client.py` (`ToolsClient`), `sales_agent.py`, `agent-tools.ts` |
| Inbound-Webhook | Inbound-Agent → n8n | [`inbound-webhook.md`](../contracts/inbound-webhook.md) | `n8n_client.py` (`InboundClient`), `inbound.py`, `inbound.ts` |
| Zahlung | n8n ↔ Stripe, Agent-Tools → Zahlung | [`zahlung.md`](../contracts/zahlung.md) | `zahlung.ts`, Zweig `send_payment_link` in `agent-tools.ts` |
| Kampagnen-Import (#245, aktiv seit 2026-12-25) | Mensch über ein Werkzeug → n8n; kein Agent | [`kampagnen-import.md`](../contracts/kampagnen-import.md) | `kampagnen-import.ts`, `lib/kampagnen-import-core.js` |

Dazu zwei Schnittstellen ohne eigene Vertragsdatei:

| Schnittstelle | Richtung | Beschrieben in |
| --- | --- | --- |
| LiveKit-Webhook `room_finished` | LiveKit → n8n | [03 Workflows](03-workflows.md#livekit-ereignisse), Chronik (`n8n/workflows/CHRONIK.md`) „Rückfall bei Anrufen ohne Ergebnis“ |
| Eingabe von „Mail senden“ | Workflows → Mail senden | [03 Workflows](03-workflows.md#mail-senden) |

Diese Seite fasst zusammen, was man sich merken muss. Felder, Regeln und Fehlercodes stehen vollständig nur in den Vertragsdateien.

## Was für alle Verträge gilt

| Thema | Regel |
| --- | --- |
| Authentifizierung | Tools- und Inbound-Webhook: Header `X-StepSales-Secret`. Das Secret steht beim Agent als `N8N_TOOLS_WEBHOOK_SECRET` und in n8n als Credential „StepSales Tools Secret“. LiveKit-Webhook: Signatur von LiveKit. Stripe-Webhook: kein Secret; n8n fragt das Ereignis selbst bei Stripe ab |
| Antwortform | `{"ok": true, "data": {…}}` oder `{"ok": false, "error": {"code": "…", "message": "…"}}` |
| Drei Arten von Fehlern | Fachliche Ablehnung: HTTP 200 mit `ok: false`; die Agentin bekommt sie als Fakt. Ungültige Anfrage: 4xx; der Agent wiederholt nicht. Technischer Fehler: 5xx oder Zeitüberschreitung; der Agent wiederholt einmal (`send_payment_link` nie) und behandelt den Ausgang dann als unklar (#639) |
| Idempotenz | Tools-Webhook: `Idempotency-Key` = `<call_id>:<tool>:<seq>`; er wird zur ID des Datensatzes. Inbound-Webhook: Upsert des Anrufs über `Call-ID`. Stripe: Idempotency-Key je Schritt aus der Angebot-ID; Buchung über die Stripe-Event-ID |
| Fail-closed | Fehlt ein Pflichtfeld oder ist es ungültig, passiert nichts: kein Anruf, keine Mail, keine Rechnung |
| `call_id` | Verbindet alles zu einem Anruf: Raumname in LiveKit, `Anrufe.Call-ID`, Präfix jedes Idempotency-Keys, Session in Langfuse |

## Dispatch-Metadaten (n8n → Agent)

Der Dispatcher ruft LiveKit `CreateDispatch` auf mit `agent_name`, `room` (= `call_id`) und `metadata` als JSON.

| Teil | Pflicht | Inhalt |
| --- | --- | --- |
| `lead_id`, `phone_number`, `lead.firma`, `test` | ja | Wer angerufen wird. `phone_number` im Format E.164. `test` ist ein echter Boolean |
| `call_id`, `call_type` | nein | `call_type`: `erstgespraech` (Standard), `zweittermin`, `rueckruf` |
| `lead.*` | nein | Ansprechpartner, Rolle, Titel und Datum der Anzeige, Portal, Text und Link der Anzeige, seit #499 `anzeigen_anzahl_30_tage` und `anzeigen_anzahl_stand` (TheirStack-Zahlen der Firma, nur Quelltext; Felder in Airtable am 2026-12-24 angelegt) |
| `previous_summary` | bei `zweittermin` | Thema des Termins und Zusammenfassung des Erstgesprächs |
| `campaign` | ja, bei ausgehenden Anrufen | Kampagne mit Produkt, Leitfaden und Aktionshinweis ([06 Kampagnen](06-kampagnen.md)) |
| `hormones_enabled` | nein | Boolean aus `Config.hormones_enabled`. Nur `true` schaltet das Hormon-Modul ein; fehlt das Feld, bleibt es aus ([08 Hormon-Modul](08-hormone.md)) |
| `max_call_seconds` | nein | Gesprächsgrenze aus `Config.max_call_seconds`, 60 bis 1800 Sekunden. Fehlt das Feld oder ist es ungültig, gilt `STEPSALES_MAX_CALL_SECONDS` (#640) |
| `strategy_id`, `prompt_version`, `lead_context` | nein | Aus der Lead-Intelligence. Werden gelesen und geloggt; `strategy_id` bestimmt den Prompt seit #210 nicht mehr. Der Dispatcher sendet sie nicht |

Was der Agent damit tut (`parse_metadata`):

- Pflichtfeld fehlt oder ungültig, oder `campaign` fehlt oder ist ungültig oder zu lang: Job beenden, **nicht wählen**. Zu lange Texte in `campaign` werden nicht still gekürzt, sondern führen zum Abbruch. Für Lead-Werte gilt das nicht: `prompts.safe_field` kürzt sie beim Bau des Prompts still auf ihre Höchstlänge (mit „…“ am Ende).
- Optionale Felder ungültig (Anzeigentext, Link, Lead-Kontext, #499 Anzahl/Stand): verwerfen, Warnung loggen, **weitermachen**.
- Kurzbrief (#499): Das Alter der Anzeige in Tagen rechnet der Agent aus `lead.anzeigen_datum` in `Europe/Berlin` am Tag des Anrufs (`CallContext.ad_age_days`); Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum stehen als optionale Metadatenfelder im `CallContext`. Im Prompt stehen das Alter und, ohne Zahl, der Hinweis auf weitere Anzeigen (Wortlaut Denis, 2026-12-24). Details in [`dispatch-metadata.md`](../contracts/dispatch-metadata.md).
- Solange `STEPSALES_TEST_CALLS_ONLY` nicht `false` ist: nur Aufträge mit `test: true`.
- Der Anzeigentext ist fremder Inhalt. Er kommt bereinigt und auf 7.000 Zeichen begrenzt in den Datenblock des Prompts. Die Grenze steht an drei Stellen und wird per Test gleich gehalten (`prompts.AD_TEXT_MAX`, `dispatcher.ts`, `inbound.ts`).

## Tools-Webhook (Agent → n8n)

`POST {N8N_TOOLS_WEBHOOK_URL}` mit:

```json
{"tool": "create_offer", "call_id": "call-…", "lead_id": "rec…", "agent": "stepsales-gptlive",
 "seq": 3, "args": {"kanal_ids": ["recTESTKANAL0001"], "discount_percent": 5, "discount_reason": "…"}}
```

Das Beispiel ist fiktiv. `args` enthält nur, was im Gespräch genannt wurde; leere Werte werden nicht gesendet. Für die zwei internen Meldungen des Agent-Codes (`report_error`, #697; `report_call_quality`, #313) darf `lead_id` leer sein; `report_call_quality` sendet nur Zahlen und die LiveKit-Session-ID.

n8n prüft im Node „Validate request“: `tool` ist eines der Tools, `lead_id` ist eine Airtable-Record-ID (bei den zwei internen Meldungen auch leer), `call_id` hat nur erlaubte Zeichen, `agent` ist `stepsales-gptlive`, `stepsales-gemini` oder `stepsales-inbound`, `seq` ist mindestens 1, der `Idempotency-Key` passt zu `call_id`, `tool` und `seq`, `args` ist ein Objekt. Sonst 400 `bad_request`.

Die Tools mit Zweck stehen in [05 Agent](05-agent.md#die-tools-der-agentin). Argumente, Rückgaben, Regeln und alle Fehlercodes: [`tools-webhook.md`](../contracts/tools-webhook.md).

Drei Regeln aus dem Vertrag, die man kennen muss:

- **Rabatt.** Die Agentin schickt einen Prozentwert und eine Begründung. Der Agent prüft gegen den Wert aus dem JSON (`campaign.angebot`), n8n noch einmal gegen Airtable: der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`, der kleinste bei mehreren Kanälen, nie unter Einkauf (#460). n8n rechnet den Endpreis; Paketangebote und `package_id` gibt es seit #440 nicht mehr.
- **Rückruf.** `callback_iso` darf Zeitpunkt, Tag oder Woche sein. n8n legt die Zeit in die Anrufzeiten. Der Lead bleibt wählbar.
- **Ergebnis.** Genau ein Ergebnis je `call_id`. `dnc_requested` setzt `DNC`. `no_answer` und `voicemail` planen den nächsten Versuch nach [ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md). `failed` und `wrong_person` sperren den Lead zur Prüfung. Ruft ein Lead selbst an und legt auf (`no_answer` an einem Anruf vom Typ `inbound`), bleibt seine Planung unverändert (#639).
- **Anruf auf Wunsch des Anrufers (#639).** Vereinbart ein Lead in einem eingehenden Anruf einen Rückruf oder Zweittermin, bekommt er ohne Prüfung die Freigabe (`Eligibility Status` = `eligible`, Grund `inbound_requested`) und, falls er keine hat oder seine beendet ist oder vor dem vereinbarten Anruf endet, die Kampagne aus `Config.inbound_kampagne` (Entscheidung Denis, 2026-12-22). `lead-core` lässt diese Freigabe bis zum vereinbarten Anruf stehen. Ausnahmen, dann mit Fehlernotiz an einen Menschen: Sperrwunsch, Ablehnung in der Prüfung, Bestandskunde, ausgeschlossene Firma, keine Telefonnummer, keine Kampagne. „Ausgeschlossen“ (Entscheidung Denis, 2026-12-22, 18:38 Uhr) heißt `excluded_…` oder `size_out_of_range`: „Agent-Tools“ prüft gespeicherte Gründe und den Firmennamen, Größe und Zahl der Anzeigen erst der nächste Lauf von „Leads aus Firmen“. Ein zu altes Inserat oder ein früheres „kein Interesse“ hält den Rückruf nicht auf.

## Inbound-Webhook (Inbound-Agent → n8n)

`POST …/webhook/stepsales-inbound`, gleiches Secret. Anders als beim Tools-Webhook gibt es kein `lead_id` auf oberster Ebene, kein `seq` und keinen `Idempotency-Key`.

| Tool | Wann | Ergebnis |
| --- | --- | --- |
| `lookup_caller` | zu Beginn mit der Nummer des Anrufers, bei Bedarf erneut mit genannter Nummer, Firma oder Name | `identified`, bis zu drei Treffer, Hinweis, bei eindeutigem Treffer die `kampagne` (die angerufene Nummer geht vor, #243) |
| `link_inbound_call` | wenn der Anrufer einen Treffer bestätigt hat | Anruf mit dem Lead verknüpft, `kampagne` |
| `create_inbound_lead` | wenn es keinen Treffer gibt | neuer Lead (`Quelle Portal` = `inbound`, nicht wählbar) oder der vorhandene Lead zur Anrufernummer bzw. zu genannter Nummer und Firma (#645) |

Jeder Aufruf schreibt den Anruf in `Anrufe` (Typ `inbound`) und sperrt den Lead für den Dispatcher. Der Agent merkt sich, welche Leads n8n vorgeschlagen hat; das Modell darf nur einen davon verknüpfen oder einen neuen Lead anlegen lassen. Anzeigentext und Link nimmt der Agent aus den Tool-Ergebnissen heraus, bevor das Modell sie sieht (`inbound.for_model`).

## Zahlung (Agent-Tools → Zahlung → Stripe → Zahlung)

Drei Teile in einem Workflow:

| Teil | Eingang | Kern |
| --- | --- | --- |
| A Rechnung erzeugen | Sub-Workflow „Create invoice“ mit `angebot_id`, `email`, `lead_id` | Prüfungen (Freischaltung, DNC, Testbetrieb, Angebot offen und gültig, Steuersatz, Rechnungsanschrift), dann Stripe-Kunde, Rechnung mit Zahlungsziel, Positionen, Finalisieren, Versand durch Stripe |
| B Webhook | `POST /webhook/stepsales-stripe` | Signatur prüfen, Ereignis bei Stripe abfragen, nur `invoice.paid`, Betrag und Modus prüfen, dann Angebot, Lead und zuletzt die Zahlung auf `paid` (#640) |
| C Abgleich | täglich | überfällige Rechnungen und bezahlte ohne Webhook ins `Fehler-Log`; bucht nie |

Regeln:

- `paid` setzt **nur** Teil B ([ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).
- Erst werden `Zahlungen`, Angebot und Lead geschrieben, dann wird die Rechnung verschickt. So findet der Webhook die Zahlung auch, wenn der Versand scheitert.
- Der Stripe-Modus muss zu `Testdaten` passen: live nur für echte Leads, Test nur für Testdaten.
- Gibt es schon eine offene Zahlung zum Angebot, kommt sie zurück (`existing: true`); keine zweite Rechnung, kein zweiter Versand.
- Der Link zur Bezahlseite geht nicht an die Agentin.

## LiveKit-Webhook (LiveKit → n8n)

LiveKit meldet Ereignisse eines Raums an `POST /webhook/stepsales-livekit`. Der Workflow prüft die Signatur (JWT mit dem API-Secret des Projekts) und die Prüfsumme des Rohtexts und verarbeitet nur `room_finished` für Räume mit dem Namen `call-…` und, seit #532, für jeden Raum mit dem Merkmal `dnc_pending`. Die Webhook-Adresse wird in LiveKit Cloud eingetragen; das ist ein Schritt der Einrichtung ([07 Betrieb und Einrichtung](07-betrieb-und-einrichtung.md)).

**Merkmal `dnc_pending` (Agent → LiveKit → n8n, #532):** Erkennt der Code einen Sperrwunsch, schreibt der Agent in die Raum-Metadaten `{"dnc_pending": {"call_id": "…", "lead_id": "rec…"}}` (`lead_id` leer, wenn ein Anrufer nicht zugeordnet ist). Keine Namen, Nummern oder Gesprächsinhalte. LiveKit schickt den Raum samt `metadata` in `room_finished` mit. Das Merkmal heißt „Sperrwunsch erkannt“, nicht „Meldung gescheitert“; ob etwas fehlt, prüft der Workflow in Airtable. Quellen: [`dnc_marker.py`](../../agent/src/stepsales_agent/dnc_marker.py), Node „Check event“ in [`livekit-ereignisse.ts`](../../n8n/workflows/src/livekit-ereignisse.ts).

## Einen Vertrag ändern

Ein Vertrag hat immer zwei Seiten. Eine Änderung braucht deshalb im selben PR:

1. die Vertragsdatei in `docs/contracts/`,
2. die Agent-Seite (`agent/src/stepsales_agent/`) mit Tests,
3. die n8n-Seite (`n8n/workflows/src/`) mit Tests,
4. bei einem Tool die Tool-Tabelle in [`docs/PLAN.md`](../PLAN.md) ([`AGENTS.md`](../../AGENTS.md) §6).

Die Reihenfolge beim Live-Nehmen entscheidet, ob eine Seite kurz etwas bekommt, das sie nicht kennt. Zwei Beispiele aus dem Repo: `campaign` ([`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“) und der Anzeigentext im Inbound (Chronik (`n8n/workflows/CHRONIK.md`), „Stand in n8n: Anzeige an die Agentin“). Optionale Felder sind so gebaut, dass die ältere Seite sie ignoriert.
