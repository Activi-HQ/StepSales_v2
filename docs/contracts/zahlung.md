# Vertrag: Zahlung über Stripe (#20)

Workflow „StepSales – Zahlung“, Quelle [`n8n/workflows/src/zahlung.ts`](../../n8n/workflows/src/zahlung.ts). Entscheidungen: [ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md), [ADR-0017](../adr/0017-marke-stepsales-vertragspartner-step2job.md), [ADR-0018](../adr/0018-rechnung-zahlung-und-onboarding.md), [ADR-0024](../adr/0024-rechnungsversand-durch-stripe.md) (Versand durch Stripe), [ADR-0025](../adr/0025-rechnungsanschrift-im-gespraech.md) (Rechnungsanschrift).

Stand 2026-12-07: Der Workflow ist in n8n angelegt (`w3giwJuK4l2xNV4D`, inaktiv). Versand durch Stripe, die Sperren und die Rechnungsanschrift (#144) stehen nur im Quelltext und sind in n8n noch nicht übernommen (#145). Test-Ablauf: [Runbook](../runbooks/stripe-test.md).

## Ein Baustein für beide Wünsche

Eine Stripe-Rechnung mit `collection_method=send_invoice` und `days_until_due` hat ein Zahlungsziel **und** eine Online-Bezahlseite (`hosted_invoice_url`), auf der der Kunde sofort mit den freigeschalteten Methoden zahlt (Stripe-Doku „Hosted invoice page“, „Send email“, gelesen 2026-12-02). Überweisung ohne Stripe bucht Denis in Stripe als „paid out of band“; auch das löst `invoice.paid` aus.

Nicht belegt: ob die Bezahlseite Bankdaten für Überweisung zeigt. Beim Test prüfen.

Zahlungsarten (Entscheidung des Owners 2026-12-05, #138): Karte und Banküberweisung; SEPA-Lastschrift bleibt im Stripe-Konto deaktiviert. Banküberweisung ist erst nach der Identitätsprüfung des Kontoinhabers in Stripe aktiv. Stripe schickt dem Kunden nach erfolgreicher Zahlung einen Zahlungsbeleg (Einstellung „Erfolgreiche Zahlungen“).

## A) Rechnung erzeugen (Sub-Workflow „Create invoice“)

Eingabe: `{"angebot_id": "<Angebot-ID>", "email": "<E-Mail für die Rechnung>", "lead_id": "<Lead-ID, optional>"}`. Mit `lead_id` muss das Angebot zu diesem Lead gehören (so ruft `send_payment_link` auf).

| Prüfung | Fehlercode |
| --- | --- |
| `Config.payment_enabled` ≠ `true` | `payment_not_enabled` |
| Angebot fehlt / Lead fehlt | `offer_not_found` / `lead_not_found` |
| `lead_id` übergeben und Angebot gehört zu einem anderen Lead | `offer_lead_mismatch` |
| Lead hat `DNC` oder Status `dnc` (ADR-0024); Eintrag im Fehler-Log (`warn`) | `lead_dnc` |
| `Config.test_mode` ≠ `false` und weder Lead noch Angebot sind `Testdaten` (ADR-0024); Eintrag im Fehler-Log (`warn`) | `test_mode` |
| E-Mail ungültig | `invalid_email` |
| Angebot schon bezahlt: Angebot `paid` (auch wenn die Zahlung noch `pending` ist, siehe Teil B „Reihenfolge“) oder Zahlung `paid` | `already_paid` |
| Für denselben Lead gibt es ein später verschicktes Angebot (`sent`, `accepted`, `payment_pending` oder `paid`; Entscheidung Denis, 2026-12-26). Gilt auch, wenn zum älteren schon eine offene Rechnung besteht; diese bleibt in Stripe offen. Die Meldung nennt das neuere Angebot | `offer_superseded` |
| Angebot nicht `sent`, `accepted`, `payment_pending`. Bei `draft` nennt die Meldung den fehlenden Schritt (erst mit `send_followup` verschicken), sonst den Status (#640) | `offer_not_open` |
| `Gültig bis` vorbei | `offer_expired` |
| `Endpreis` fehlt | `price_missing` |
| `Config.stripe_tax_rate_id` fehlt | `tax_rate_missing` |
| `Rechnung Straße`, `Rechnung PLZ` (fünf Ziffern) oder `Rechnung Ort` am Lead fehlt (ADR-0025) | `billing_address_missing` |

Die Sperren `lead_dnc` und `test_mode` kommen vor allen anderen fachlichen Prüfungen und vor jedem Stripe-Aufruf. Offene oder bezahlte Zahlungen zählen nur, wenn sie mit genau diesem Angebot verknüpft sind (exakte Suche über `ARRAYJOIN({Angebot}, ',')`, #522; vorher passte „…:2“ auch auf „…:20“). Gibt es schon eine offene Zahlung mit Link, kommt dieser zurück (`existing: true`), keine zweite Rechnung und kein zweiter Versand. Die Antwort trägt dann `sent`: `true` nur, wenn es in `Follow-ups` den Eintrag `<Zahlungs-Ref>:payment_link` mit `Status=sent` gibt („Invoice: find follow-up“); sonst `false`.

Stripe-Aufrufe (HTTP, Credential „StepSales Stripe Test“, Idempotency-Key je Schritt aus der Angebot-ID): Kunde → **Modus-Prüfung** („Stripe: check mode“, #522: `livemode` des Kunden muss zu `Testdaten` passen, sonst Abbruch vor der Rechnung) → Kunde (`name` = `Rechnungsempfänger`, sonst `Firma`; `address[line1]`, `address[postal_code]`, `address[city]`, `address[country]=DE`; Sprache `de`) → Rechnung (`send_invoice`, `days_until_due` = `Config.zahlungsziel_tage` (14, 1–60), EUR, `default_tax_rates[]`, Fußzeile `Config.rechnung_fusszeile` oder „StepSales, eine Marke der Step2Job GmbH“, PDF im Format A4 (`rendering[pdf][page_size]=a4`, #134), Vermerk (`description`) „StepSales, eine Marke der Step2Job GmbH · Angebot <Angebot-ID>“, Metadaten `stepsales=1`, `angebot_id`, `lead_id`) → Position (Endpreis netto in Cent) → Finalisieren. Rechnung muss `open` sein und einen Link haben; Stripe-Modus muss zu `Testdaten` passen (live nur für echte Leads, Test nur für Testdaten), sonst Abbruch.

Danach: Stand der Zahlung frisch lesen („Invoice: recheck payment“). Gibt es zur Rechnung schon eine Zeile, schreibt der Lauf keinen Status mehr, weder an Zahlung noch an Angebot noch an Lead (#543): Ab da ändert nur der Webhook den Status, auch wenn er genau während eines zweiten Laufs bucht. Sonst `Zahlungen` per Upsert über `Zahlungs-Ref` (#522; zwei parallele Läufe bekommen von Stripe dieselbe Rechnung und schreiben dieselbe Zeile) (`Zahlungs-Ref` = Stripe-Rechnungs-ID, `Betrag erwartet` = Brutto laut Stripe, `pending`, `Zahlungslink`), Angebot → `payment_pending`, Lead → `payment_pending` (nicht bei `paid`, `onboarding_pending`, `fulfilled`, `dnc`, `closed_lost`, `no_fit`).

Antwort nach dem Versand: `{"ok": true, "data": {"payment_ref", "invoice_number", "link", "amount", "due_date", "existing": false, "sent": true, "sent_to"}}`. Bei `existing: true` fehlt `sent_to`, und `sent` sagt, ob der Versand belegt ist.

### Versand durch Stripe (ADR-0024, gebaut in #144, in n8n noch nicht übernommen)

1. Die beiden Sperren `lead_dnc` und `test_mode` (Tabelle oben) greifen **vor** dem Anlegen der Rechnung.
2. Reihenfolge nach dem Finalisieren: erst `Zahlungen`, Angebot und Lead in Airtable schreiben, dann `POST /v1/invoices/{id}/send` (Idempotency-Key `<Zahlungs-Ref>-send`). So findet der Webhook die Zahlung auch dann, wenn der Versand scheitert. Stripe schickt die Rechnung mit PDF und Bezahllink an die E-Mail des Stripe-Kunden.
3. Danach ein Eintrag in `Follow-ups` (Upsert über `FU-ID` = `<Zahlungs-Ref>:payment_link`, also je Stripe-Rechnung eindeutig): `Stufe=payment_link`, `Status=sent`, `Empfänger` = E-Mail der Rechnung, `Gesendet am`, Lead, Angebot. „Nach Zahlung“ liest die Adresse von dort. Als gesendet gilt nur HTTP 200 mit der ID dieser Rechnung. Sonst: `Status=failed` mit `Fehler`, Eintrag im Fehler-Log (`error`, „Rechnungsversand fehlgeschlagen · <Rechnungs-ID>“, den liest der Alert) und Antwort `ok:false`, Code `invoice_send_failed`. Die Rechnung bleibt offen und wird nicht doppelt angelegt (`existing: true` beim nächsten Aufruf); verschickt wird sie dann von Hand in Stripe.
4. Bei `existing: true` wird nicht erneut versendet. Ist der Versand nicht belegt (`sent: false`, zum Beispiel nach einem gescheiterten Versand), meldet `send_payment_link` `invoice_send_failed` und nicht „verschickt“.
5. Absender: Standard von Stripe, Anzeigename „Step2Job GmbH“, Antworten an `info@stepsales.net`.

Die Vorlage `payment_link_v1` wird nicht mehr verschickt (Wortlaut und Deaktivierung: #180, Abschnitt 2). Im Testmodus verschickt Stripe laut API-Referenz keine Mail; wie getestet wird, entscheidet #145.

## B) Webhook `POST /webhook/stepsales-stripe`

| Schritt | Regel |
| --- | --- |
| Echtheit 1: Signatur (#232, seit 2026-12-22 in n8n und im Quelltext; Workflow seit 2026-12-23 aktiv) | Header `Stripe-Signature`: genau ein `t`, mindestens ein `v1`; andere Einträge (`v0`, `secret`, `destination`, `payload`) zählen nicht. Erwartet wird HMAC-SHA256(Signing Secret, `t` + `.` + Rohtext) als Hex. Ein passendes `v1` genügt, weil Stripe beim Wechsel des Secrets je Secret eine Signatur schickt. Vergleich in fester Laufzeit. `t` darf höchstens 300 Sekunden von der Uhr abweichen, in beide Richtungen ([Stripe-Doku](https://docs.stripe.com/webhooks?verify=verify-manually#verify-manually), gelesen 2026-12-22). Ohne gültige Signatur: 400, keine Anfrage an Stripe, keine Buchung |
| Echtheit 2: Abfrage | Aus dem signierten Rohtext wird nur `id` (`evt_…`) genommen; das Event wird mit dem eigenen API-Schlüssel bei Stripe abgefragt (`GET /v1/events/{id}`) und nur dessen Inhalt verwendet. Unbekannte ID oder Abweichung → 400 |
| Ereignis | nur `invoice.paid`; alles andere 200 `ignored` |
| Zuordnung | genau eine Zahlung mit `Zahlungs-Ref` = Rechnungs-ID, sonst Fehler-Log (error). Mehrere Zeilen derselben Rechnung mit gleichem Betrag und Angebot (alter Stand vor dem Upsert) gelten als eine; gebucht wird die erste (#522) |
| Idempotenz | gleiche `Stripe Event-ID` oder Zahlung schon `paid` → 200, nichts geschrieben |
| Modus | `livemode` muss zu `Testdaten` passen, sonst Fehler-Log (critical), nicht gebucht |
| Betrag | `amount_paid` = `Betrag erwartet` und Währung EUR → `paid`; sonst `amount_mismatch` + Fehler-Log |
| Folge | bei `paid`: Angebot und Lead → `paid`; `paid_out_of_band` → `Methode = bank_transfer` |
| Reihenfolge (#640) | Die Zahlung wird **zuletzt** geschrieben: Angebot → Lead → Zahlung, bei `amount_mismatch` Fehler-Log → Zahlung. An der Zahlung erkennt der Webhook eine Wiederholung. Scheitert ein Schritt davor, bleibt sie `pending`, Stripe bekommt keine 200 und stellt erneut zu; der nächste Lauf schreibt alles noch einmal mit denselben Werten. Im Zwischenstand können Angebot und Lead schon `paid` sein, die Zahlung noch nicht: „Nach Zahlung“ schickt dann noch keine Einladung, Dashboard und Tagesbericht zählen noch keinen Geldeingang, der tägliche Abgleich meldet „Zahlung ohne Webhook“ |

Codes der Antwort 400 (`{"ok": false, "error": "<Code>"}`):

| Code | Bedeutung |
| --- | --- |
| `signature_missing` | Header fehlt oder ist unvollständig, oder der Aufruf hat keinen Text |
| `signature_unavailable` | n8n konnte die Signatur nicht berechnen: Credential fehlt oder „Hmac Secret“ ist leer |
| `signature_invalid` | kein `v1` passt: falsches Secret (auch Test statt Live) oder veränderter Text |
| `signature_expired` | Signatur passt, ist aber mehr als 5 Minuten alt; oder die Uhr des Servers geht falsch |
| `event_id_invalid`, `event_not_found`, `event_invalid` | zweite Prüfung gescheitert |

Secret: Credential „StepSales Stripe Webhook Test“ (Typ Crypto, Feld „Hmac Secret“), gelesen nur vom Node „Sign payload“ ([n8n-Doku](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.crypto/)). Es gehört zum selben Stripe-Modus wie „StepSales Stripe Test“; beide werden zusammen auf live umgestellt. Lehnt n8n echte Meldungen ab, wiederholt Stripe die Zustellung (live bis zu drei Tage) mit neuer Signatur; der tägliche Abgleich (C) meldet die Zahlung als „Zahlung ohne Webhook“.

Nur dieser Weg setzt `paid` (ADR-0006). Antwort erst nach dem Schreiben, damit Stripe bei Fehlern erneut sendet.

## C) Täglicher Abgleich (Mo–Fr 08:30)

Liest offene und in den letzten 45 Tagen bezahlte Stripe-Rechnungen mit `metadata[stepsales]=1`:

- offen und fällig → Fehler-Log `warn` „Rechnung überfällig“
- bei Stripe bezahlt, in Airtable noch `pending` → Fehler-Log `error` „Zahlung ohne Webhook“

Bucht nie. Einträge per Upsert über `Kurztext`, also einmal je Rechnung.

## Config-Schlüssel

`payment_enabled` (Standard aus), `stripe_tax_rate_id` (Pflicht, `txr_…`; gehört zum Stripe-Modus: ein Testwert gilt nicht live, beim Umschalten (#180) mitwechseln, heute ein Testwert), `zahlungsziel_tage` (14), `rechnung_fusszeile`, `rechnung_position`, `timezone`.

## Offen

- Zahlungserinnerung an den Kunden: Stripe kann selbst erinnern (Einstellung im Stripe-Konto). Ob wir die nutzen oder eigene Mails, entscheidet #73 (Mahnstufen).
- Nach `paid` die Abfrageliste schicken: #62.
- Agent-Tool `send_payment_link` ruft diesen Sub-Workflow im Quelltext auf (#144), in n8n noch nicht (#145). „Zahlung“ muss vor „Agent-Tools“ veröffentlicht sein und „Agent-Tools“ als Aufrufer zulassen.
- Eine fehlgeschlagene Rechnung nach dem Speichern der Zahlung wird nicht automatisch erneut verschickt.
- Ob Stripe im Testmodus eine Rechnungsmail verschickt, klärt #145.
- Pflichtangaben der Step2Job GmbH auf der Rechnung (Entscheidung des Owners 2026-12-04, #134, #70): Name und Anschrift kommen aus dem Stripe-Konto (Public business information). Die **Steuernummer** steht in der Fußzeile (`Config.rechnung_fusszeile`); eine USt-IdNr. wird nicht eingetragen (§ 14 Abs. 4 Nr. 2 UStG: Steuernummer oder USt-IdNr.).
- Rechnungsnummer: eigener Nummernkreis „SA“ im Stripe-Konto (Präfix `SA`, Zählung über das ganze Konto, Format `SA-0001`). n8n vergibt keine Nummern.
- Keine Bankverbindung der GmbH auf der Rechnung: der Kunde zahlt an Stripe. Eine Direktüberweisung müsste von Hand als „paid out of band“ gebucht werden (siehe oben).
