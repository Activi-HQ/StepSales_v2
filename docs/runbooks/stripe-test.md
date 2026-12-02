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
3. Server-Umgebung von n8n (Admin des Servers):
   - `NODE_FUNCTION_ALLOW_BUILTIN=crypto` (für die Signaturprüfung)
   - `STRIPE_WEBHOOK_SECRET=whsec_…` (aus Schritt 3.2)
   - Zugriff auf `$env` in Code-Nodes erlaubt (`N8N_BLOCK_ENV_ACCESS_IN_NODE=false`)
   - n8n neu starten.

## 3. Webhook in Stripe

1. Entwickler → Webhooks → Endpunkt hinzufügen: `https://n8n.activi.io/webhook/stepsales-stripe`, Ereignis **`invoice.paid`**.
2. Signing secret `whsec_…` kopieren → in n8n-Umgebung als `STRIPE_WEBHOOK_SECRET` (siehe 2.3).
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
| 8 | Webhook mit falschem Secret aufrufen (z. B. curl ohne Signatur) | HTTP 400 |

Ergebnis je Zeile ins Issue schreiben. Danach `payment_enabled` wieder auf `false`, bis Live freigegeben ist.

## Live-Modus

Erst nach erfolgreichem Test und „bestätige“ von Denis: Live-Schlüssel, neuer Webhook-Endpunkt im Live-Modus, neues `STRIPE_WEBHOOK_SECRET`.
