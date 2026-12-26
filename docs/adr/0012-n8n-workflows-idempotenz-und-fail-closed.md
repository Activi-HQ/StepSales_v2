# ADR-0012: n8n-Workflows – Aufteilung, Idempotenz und fail-closed

- **Status:** Vorgeschlagen
- **Datum:** 2026-11-26

## Kontext

Stufe 3 baut die Steuerung in n8n (`n8n.activi.io`): Tools-Webhook für die Agents, Dispatcher, Follow-ups und Fehlerbehandlung. Der Agent wiederholt einen Tool-Aufruf bei 5xx genau einmal mit demselben `Idempotency-Key` ([Vertrag](../contracts/tools-webhook.md)). Mails, Angebote und Termine dürfen dabei nicht doppelt entstehen.

## Entscheidung

- **Sechs Workflows** mit klarer Aufgabe: Agent-Tools (ein Webhook, Routing per `tool`), Mail senden (einziger Mail-Baustein), Dispatcher, Ergebnisabgleich, Follow-up-Sequenz, Fehler-Stopp. Übersicht: [`n8n/workflows/README.md`](../../n8n/workflows/README.md).
- **Idempotency-Key = Datensatz-ID.** `Angebot-ID`, `FU-ID`, `Termin-ID` (und später `Zahlungs-Ref`) bekommen den Schlüssel `<call_id>:<tool>:<seq>`. Vor dem Schreiben wird nach der ID gesucht; Mails werden per Upsert auf `FU-ID` gespeichert. Keine zusätzliche Idempotenz-Tabelle.
- **Ein Ergebnis je Anruf:** `log_call_outcome` schreibt nur, wenn `Anrufe.Ergebnis` leer ist; spätere Aufrufe liefern `already_logged`. Nachtrag 2026-12-26 (Audit): Hält der Anruf den Lead noch (`Reserviert bis` gesetzt, `Reservierung` = Call-ID), ist das Lead-Update gescheitert; jede Wiederholung holt es bis 24 h nach Anrufende mit dem gespeicherten Ergebnis nach (`repaired: true`), der Anruf bleibt unverändert. Eingehend gibt es keine `Reservierung`; dort zählt, dass der Lead seit Beginn des Anrufs nicht neu gewählt wurde. Nachtrag 2026-12-18 (#516): Ausnahme Sperrwunsch – `dnc_requested` stuft ein gespeichertes Ergebnis hoch, und ist `Anrufe.Ergebnis` schon `dnc_requested`, der Lead aber ohne `DNC`, trägt jede Wiederholung die Sperre nach. Nachtrag 2026-12-22 (#532): Kommt diese Meldung gar nicht an, trägt „LiveKit-Ereignisse“ sie über das Merkmal `dnc_pending` am Raum nach ([ADR-0020](0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md), Nachtrag 2026-12-22).
- **Fail-closed:**
  - Dispatcher wählt nur bei `dial_enabled = true`, in Anrufzeiten, ohne Sperrtag. Fehlt `livekit_api_key`, bricht er mit Fehler ab.
  - Jeder Dispatch-Fehler sperrt den Lead und beendet den Lauf mit Fehler. Der Error-Workflow „Fehler-Stopp“ setzt dann `dial_enabled = false` und alarmiert.
  - Technischer Abbruch (`failed`), falsche Person und Anrufe ohne Ergebnis sperren den Lead zur Prüfung, statt automatisch neu zu wählen.
  - Der Mail-Baustein blockiert bei fehlendem Platzhalter (auch `{{signatur}}`), DNC, Testbetrieb ohne Testdaten-Lead oder nicht angebundenem `mail_dienst`.
- **Geheimnisse nie im Workflow:** Secrets nur in n8n-Credentials. Die LiveKit-Key-ID steht in `Config.livekit_api_key`, das Secret nur in der JWT-Credential.
- **Felder per Name:** Der n8n-Airtable-Node arbeitet mit Feldnamen. Umbenennen eines Feldes in Airtable erfordert eine Workflow-Änderung.
- **`send_payment_link` ist bis Stufe 5 aus** (`payment_not_enabled`). Stripe-Checkout und Stripe-Webhook folgen dort (Nachtrag: statt Checkout eine Stripe-Rechnung, die Stripe verschickt, ADR-0024).

## Konsequenzen

Wiederholungen sind sicher, ohne dass n8n Zustand außerhalb von Airtable braucht. Der Preis sind mehr Lesezugriffe je Aufruf (Config, Lead, Anruf: ~3 Airtable-Requests vor der eigentlichen Logik). Bei Airtable-Rate-Limits (5 Requests/s je Base) und `max_parallel_calls` > 2 muss die Last neu bewertet werden.

## Verworfene Alternativen

- **Ein Sub-Workflow je Tool:** mehr Workflows und Aufrufe, gleiche Logik. Ein Workflow mit Gruppen je Tool ist leichter zu testen und zu exportieren.
- **n8n Data Table als Idempotenz-Speicher:** zusätzliche Quelle, die mit Airtable auseinanderlaufen kann.
