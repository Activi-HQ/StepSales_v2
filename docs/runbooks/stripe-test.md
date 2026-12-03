# Runbook: Stripe-Zahlung im Testmodus prüfen (#20)

Für Denis. Ziel: der Workflow „StepSales – Zahlung“ läuft einmal komplett mit Stripe-**Test**-Schlüsseln. Kein Live-Modus, keine echten Kunden.

## 1. Vorbereitung in Stripe (Testmodus)

1. Stripe-Dashboard → oben **Testmodus** einschalten.
2. Einstellungen → Unternehmen: Name **Step2Job GmbH**, Anschrift Berlin, Steuer-ID (USt-IdNr. aus #70) eintragen.
3. Einstellungen → Billing → Rechnungen: Standard-Fußzeile „StepSales, eine Marke der Step2Job GmbH“.
4. Produkte → Steuersätze: **19 % USt, exklusiv** anlegen; ID `txr_…` notieren.
5. Einstellungen → Zahlungsmethoden: Karte und SEPA-Lastschrift an; Banküberweisung (falls angeboten) an.
6. Entwickler → API-Schlüssel: **Secret key `sk_test_…`** kopieren.

## 2. Vorbereitung in n8n

1. Credentials → neu → Typ **Stripe API** → Name genau **StepSales Stripe** → `sk_test_…` einfügen.
2. Workflow aus `n8n/workflows/src/zahlung.ts` anlegen (Claude macht das auf Zuruf: `validate_workflow` → `create_workflow_from_code`), Credentials „StepSales Stripe“ und „StepSales Airtable“ zuweisen.
3. **Keine Server-Variablen nötig** (seit 2026-12-03): der Workflow prüft die Echtheit eines Webhooks, indem er das Event mit dem eigenen API-Schlüssel bei Stripe abfragt (`GET /v1/events/{id}`). Ein Webhook-Secret (`whsec_…`) wird nicht gebraucht.

## 3. Webhook in Stripe

1. Entwickler → Webhooks → Endpunkt hinzufügen: `https://n8n.activi.io/webhook/stepsales-stripe`, Ereignis **`invoice.paid`**.
3. Workflow in n8n aktivieren (nur Testmodus-Schlüssel hinterlegt!).

## 4. Airtable Config

| Schlüssel | Wert |
| --- | --- |
| `payment_enabled` | `true` |
| `stripe_tax_rate_id` | `txr_…` aus 1.4 |
| `zahlungsziel_tage` | `14` (oder Wunschwert) |

## 5. Testfälle

Mit einem **Testdaten-Lead** und einem Angebot im Status `sent`:

| # | Schritt | Erwartung |
| --- | --- | --- |
| 1 | Sub-Workflow „Create invoice“ manuell mit `angebot_id` + eigener Test-Mail ausführen | Antwort `ok: true` mit Link; Zahlung `pending`, Angebot und Lead `payment_pending` |
| 2 | Gleicher Aufruf nochmal | gleicher Link, `existing: true`, keine zweite Rechnung in Stripe |
| 3 | Link öffnen | Rechnung zeigt Step2Job GmbH, Fußzeile, 19 % USt, Fälligkeit; **notieren: sind Bankdaten für Überweisung sichtbar?** |
| 4 | Mit Testkarte `4242 4242 4242 4242` zahlen | Zahlung `paid`, `Betrag erhalten` = erwartet, Angebot und Lead `paid` |
| 5 | In Stripe beim Webhook-Ereignis „Erneut senden“ | nichts ändert sich (Idempotenz) |
| 6 | Zweite Rechnung erzeugen, in Stripe „Als bezahlt markieren (außerhalb von Stripe)“ | `paid`, `Methode = bank_transfer` |
| 7 | Dritte Rechnung mit `zahlungsziel_tage = 1`, nicht zahlen, nächster Werktag 08:30 | Fehler-Log „Rechnung überfällig“ |
| 8 | Webhook mit erfundener Event-ID aufrufen (z. B. `{"id":"evt_FAKE00000000001"}`) | HTTP 400 `event_not_found` |

Ergebnis je Zeile ins Issue schreiben. Danach `payment_enabled` wieder auf `false`, bis Live freigegeben ist.

## Live-Modus

Erst nach erfolgreichem Test und „bestätige“ von Denis: Live-Schlüssel als eigenes Credential („StepSales Stripe Live“), neuer Webhook-Endpunkt im Live-Modus.
