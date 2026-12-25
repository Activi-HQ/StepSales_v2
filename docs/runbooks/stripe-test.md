# Runbook: Stripe-Zahlung im Testmodus prüfen (#20)

Für Denis. Ziel: der Workflow „StepSales – Zahlung“ läuft einmal komplett mit Stripe-**Test**-Schlüsseln. Kein Live-Modus, keine echten Kunden.

## 1. Vorbereitung in Stripe (Testmodus)

1. Stripe-Dashboard → oben **Testmodus** einschalten.
2. Einstellungen → Unternehmen bzw. Public business information: Name **Step2Job GmbH**, Anschrift Friedrichstraße 155, 10117 Berlin. Keine Steuer-ID im Stripe-Konto nötig: die Steuernummer steht in der Fußzeile aus `Config.rechnung_fusszeile` (#134).
3. Einstellungen → Billing → Rechnungen: Nummerierung über das ganze Konto, Präfix **`SA`** (ergibt `SA-0001`; „RE“ bleibt den normalen Rechnungen der GmbH). Eine Standard-Fußzeile ist nicht nötig, der Workflow setzt die Fußzeile je Rechnung.
   Einstellungen → Branding: Logo der Step2Job GmbH (PNG oder JPG, unter 512 KB, mindestens 128 × 128 px) und ein quadratisches Icon.
   Keine Bankverbindung der GmbH auf die Rechnung schreiben; sie gehört nur als Auszahlungskonto ins Stripe-Konto.
4. Produkte → Steuersätze: **19 % USt, exklusiv** anlegen; ID `txr_…` notieren.
5. Einstellungen → Zahlungsmethoden: Karte an; Banküberweisungen an (Stripe verlangt dafür eine Identitätsprüfung des Kontoinhabers mit Ausweis und Selfie). **SEPA-Lastschrift bleibt aus** (Entscheidung des Owners 2026-12-05, #138).
   Einstellungen → Unternehmen → Kunden-E-Mails: „Erfolgreiche Zahlungen“ an (Stripe schickt dem Kunden einen Zahlungsbeleg), „Rückerstattungen“ aus.
   Einstellungen → Unternehmen → Unternehmensdaten, öffentliche Daten: Support-E-Mail `info@stepsales.net`, Support-Telefon +49 30 75435900; „Telefonnummer auf Belegen und Rechnungen anzeigen“ bleibt aus.
6. Entwickler → API-Schlüssel: **Secret key `sk_test_…`** kopieren.

## 2. Vorbereitung in n8n

1. Vorhandene Credential **StepSales Stripe Test** (Typ **Stripe API**) verwenden. Nur falls sie fehlt: unter Credentials neu anlegen, Name genau **StepSales Stripe Test**, Testschlüssel (`sk_test_…`) hinterlegen. Änderungen in n8n brauchen vorher ein eigenes „bestätige“; keine zweite Credential gleichen Namens anlegen.
2. Workflow aus `n8n/workflows/src/zahlung.ts` anlegen (Claude macht das auf Zuruf: `validate_workflow` → `create_workflow_from_code`), Credentials „StepSales Stripe Test“ und „StepSales Airtable“ zuweisen.
3. **Keine Server-Variablen nötig.** Der Workflow prüft einen Webhook zweifach (#232): zuerst die Signatur von Stripe, danach fragt er das Event mit dem eigenen API-Schlüssel bei Stripe ab. Für die Signatur braucht n8n das Signing Secret des Endpunkts (Abschnitt 3).

## 3. Webhook in Stripe

Für Denis oder Adel. Die Schritte 3 bis 5 ändern n8n und brauchen je ein eigenes „bestätige“. Das Secret nie in Chat, Ticket oder Bildschirmfoto; direkt von Stripe nach n8n kopieren.

1. Stripe im **Testmodus**: Workbench → Webhooks → „Create an event destination“ → „Your account“ → Format **Snapshot** (nicht „Thin“: der Workflow erwartet `invoice.paid` und eine ID `evt_…`) → Ereignis **`invoice.paid`** → „Webhook endpoint“ → Adresse `https://n8n.activi.io/webhook/stepsales-stripe`. Gibt es den Endpunkt schon, keinen zweiten anlegen.
2. Auf der Seite des Endpunkts „Reveal secret“ und den Wert (`whsec_…`) kopieren, vollständig mit `whsec_`.
3. In n8n unter Credentials neu anlegen: Typ **Crypto**, Name genau **`StepSales Stripe Webhook Test`**, Wert in das Feld **Hmac Secret**. Alle anderen Felder leer lassen.
4. Nach der Übernahme des Workflows prüfen, dass der Node „Sign payload“ genau dieses Credential trägt. n8n hat beim Anlegen schon fremde Credentials zugewiesen.
5. Workflow in n8n aktivieren (nur Testmodus-Schlüssel hinterlegt!). **Erst nach Schritt 3 und 4:** Ohne Secret lehnt der Workflow jede Meldung ab (`signature_unavailable`), auch echte.

**Secret wechseln:** in Stripe am Endpunkt „Roll secret“ und den alten Wert noch bis zu 7 Tage gelten lassen, dann den neuen Wert in n8n eintragen. In dieser Zeit schickt Stripe beide Signaturen, und eine passende genügt.

## 4. Airtable Config

| Schlüssel | Wert |
| --- | --- |
| `payment_enabled` | `true` |
| `stripe_tax_rate_id` | `txr_…` aus 1.4 |
| `zahlungsziel_tage` | `14` (oder Wunschwert) |

## 5. Testfälle

Mit einem **Testdaten-Lead** und einem Angebot im Status `sent`. Seit #144 (Stand 2026-12-07 nur im Quelltext, in n8n nach #145) braucht der Lead dazu eine Rechnungsanschrift (`Rechnung Straße`, `Rechnung PLZ`, `Rechnung Ort`, optional `Rechnungsempfänger`), und Stripe verschickt die Rechnung nach dem Anlegen selbst:

| # | Schritt | Erwartung |
| --- | --- | --- |
| 1 | Sub-Workflow „Create invoice“ manuell mit `angebot_id` + eigener Test-Mail ausführen | Antwort `ok: true` mit Link; Zahlung `pending`, Angebot und Lead `payment_pending` |
| 2 | Gleicher Aufruf nochmal | gleicher Link, `existing: true`, keine zweite Rechnung in Stripe |
| 3 | Link öffnen, PDF laden | Rechnung zeigt Step2Job GmbH mit Anschrift, Logo, Nummer `SA-…`, Fußzeile mit Steuernummer, 19 % USt, Fälligkeit; PDF im Format A4; **notieren: sind Bankdaten für Überweisung sichtbar?** (nur die von Stripe, nicht die der GmbH) |
| 4 | Mit Testkarte `4242 4242 4242 4242` zahlen | Zahlung `paid`, `Betrag erhalten` = erwartet, Angebot und Lead `paid` |
| 5 | In Stripe beim Webhook-Ereignis „Erneut senden“ | nichts ändert sich (Idempotenz) |
| 6 | Zweite Rechnung erzeugen, in Stripe „Als bezahlt markieren (außerhalb von Stripe)“ | `paid`, `Methode = bank_transfer` |
| 7 | Dritte Rechnung mit `zahlungsziel_tage = 1`, nicht zahlen, nächster Werktag 08:30 | Fehler-Log „Rechnung überfällig“ |
| 8 | Webhook ohne Signatur aufrufen, mit erfundener Event-ID (z. B. `{"id":"evt_FAKE00000000001"}`) | HTTP 400 `signature_missing`; im Lauf ist „Stripe: fetch event“ nicht ausgeführt |
| 8a | Wie 8, mit erfundenem Header `Stripe-Signature: t=<jetzt in Sekunden>,v1=<64 Hex-Zeichen>` | HTTP 400 `signature_invalid`; im Lauf ist „Stripe: fetch event“ nicht ausgeführt |
| 9 | Wie 1, Lead ohne `Rechnung Straße` | `billing_address_missing`; keine Rechnung und kein Kunde in Stripe |
| 10 | Wie 1, Lead mit `DNC` = an; danach ein Angebot eines Leads ohne `Testdaten` bei `test_mode=true` | `lead_dnc` bzw. `test_mode`; je ein Eintrag „Rechnung gesperrt“ im Fehler-Log (`warn`); nichts in Stripe |
| 11 | Nach 1: Tabelle Follow-ups und Postfach prüfen | ein Eintrag `payment_link`, `sent`, Empfänger = Test-Mail; **notieren: kommt im Testmodus eine Mail von Stripe an?** (offen, ADR-0024); das PDF zeigt Empfänger und Anschrift des Kunden und den Vermerk „StepSales, eine Marke der Step2Job GmbH · Angebot …“ |
| 12 | Nach 2 (`existing: true`) | kein zweiter Eintrag in Follow-ups, keine zweite Mail |
| 13 | Über den Tools-Webhook: `save_billing_address` ohne `confirmed`, dann mit; danach `send_payment_link` | erst `address_not_confirmed`, dann Felder am Lead gefüllt; danach `status: sent` ohne Link in der Antwort |

Ergebnis je Zeile ins Issue schreiben. Danach `payment_enabled` wieder auf `false`, bis Live freigegeben ist.

## Live-Modus

Erst nach erfolgreichem Test und „bestätige“ von Denis oder Adel: Live-Schlüssel als eigenes Credential („StepSales Stripe Live“), neuer Webhook-Endpunkt im Live-Modus und dessen Signing Secret als eigenes Credential („StepSales Stripe Webhook Live“, Typ Crypto, Feld „Hmac Secret“). Das Secret aus dem Testmodus gilt live nicht. Beide Credentials zusammen im Workflow umstellen (#180, Abschnitt 2).

### Rückweg

- **Zahlungen stoppen:** nur `Config.payment_enabled` = `false`. Offene Rechnungen werden weiter gebucht.
- **Ganz zurück auf den Testmodus:** erst, wenn keine Live-Rechnung mehr offen ist. Dann in Stripe den Live-Endpunkt „StepSales Zahlung Live“ ausschalten, in n8n die acht Stripe-Nodes zurück auf „StepSales Stripe Test“ und „Sign payload“ zurück auf „StepSales Stripe Webhook Test“ stellen und `Config.stripe_tax_rate_id` wieder auf den Testwert `txr_1UiaEtA6AybeMN1RkHw8sAs0` setzen. Der alte Live-Endpunkt „StepSales Zahlung Test“ bleibt aus.
- **Erstattung:** kommt in Airtable nicht an; Zahlung, Angebot und Lead von Hand nachtragen.
