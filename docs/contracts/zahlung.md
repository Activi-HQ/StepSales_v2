# Vertrag: Zahlung über Stripe (#20)

Workflow „StepSales – Zahlung“, Quelle [`n8n/workflows/src/zahlung.ts`](../../n8n/workflows/src/zahlung.ts). Entscheidungen: [ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md), [ADR-0017](../adr/0017-marke-stepsales-vertragspartner-step2job.md), [ADR-0018](../adr/0018-rechnung-zahlung-und-onboarding.md), [ADR-0024](../adr/0024-rechnungsversand-durch-stripe.md) (Versand durch Stripe).

Stand 2026-12-02: nur Quelltext, in n8n nicht angelegt, nie gegen Stripe getestet (kein Test-Schlüssel). Test-Ablauf: [Runbook](../runbooks/stripe-test.md).

## Ein Baustein für beide Wünsche

Eine Stripe-Rechnung mit `collection_method=send_invoice` und `days_until_due` hat ein Zahlungsziel **und** eine Online-Bezahlseite (`hosted_invoice_url`), auf der der Kunde sofort mit den freigeschalteten Methoden zahlt (Stripe-Doku „Hosted invoice page“, „Send email“, gelesen 2026-12-02). Überweisung ohne Stripe bucht Denis in Stripe als „paid out of band“; auch das löst `invoice.paid` aus.

Nicht belegt: ob die Bezahlseite Bankdaten für Überweisung zeigt. Beim Test prüfen.

Zahlungsarten (Entscheidung des Owners 2026-12-05, #138): Karte und Banküberweisung; SEPA-Lastschrift bleibt im Stripe-Konto deaktiviert. Banküberweisung ist erst nach der Identitätsprüfung des Kontoinhabers in Stripe aktiv. Stripe schickt dem Kunden nach erfolgreicher Zahlung einen Zahlungsbeleg (Einstellung „Erfolgreiche Zahlungen“).

## A) Rechnung erzeugen (Sub-Workflow „Create invoice“)

Eingabe: `{"angebot_id": "<Angebot-ID>", "email": "<Rechnungsadresse>"}`

| Prüfung | Fehlercode |
| --- | --- |
| `Config.payment_enabled` ≠ `true` | `payment_not_enabled` |
| Angebot fehlt / Lead fehlt | `offer_not_found` / `lead_not_found` |
| E-Mail ungültig | `invalid_email` |
| Angebot schon bezahlt | `already_paid` |
| Angebot nicht `sent`, `accepted`, `payment_pending` | `offer_not_open` |
| `Gültig bis` vorbei | `offer_expired` |
| `Endpreis` fehlt | `price_missing` |
| `Config.stripe_tax_rate_id` fehlt | `tax_rate_missing` |
| Lead hat `DNC` (ADR-0024, noch nicht gebaut, #144) | `lead_dnc` |
| `Config.test_mode=true` und Lead nicht `Testdaten` (ADR-0024, noch nicht gebaut, #144) | `test_mode` |

Gibt es schon eine offene Zahlung mit Link, kommt dieser zurück (`existing: true`), keine zweite Rechnung.

Stripe-Aufrufe (HTTP, Credential „StepSales Stripe“, Idempotency-Key je Schritt aus der Angebot-ID): Kunde → Rechnung (`send_invoice`, `days_until_due` = `Config.zahlungsziel_tage` (14, 1–60), EUR, `default_tax_rates[]`, Fußzeile `Config.rechnung_fusszeile` oder „StepSales, eine Marke der Step2Job GmbH“, PDF im Format A4 (`rendering[pdf][page_size]=a4`, #134), Metadaten `stepsales=1`, `angebot_id`, `lead_id`) → Position (Endpreis netto in Cent) → Finalisieren. Rechnung muss `open` sein und einen Link haben; Stripe-Modus muss zu `Testdaten` passen (live nur für echte Leads, Test nur für Testdaten), sonst Abbruch.

Danach: `Zahlungen` neu (`Zahlungs-Ref` = Stripe-Rechnungs-ID, `Betrag erwartet` = Brutto laut Stripe, `pending`, `Zahlungslink`), Angebot → `payment_pending`, Lead → `payment_pending` (nicht bei `paid`, `onboarding_pending`, `fulfilled`, `dnc`, `closed_lost`, `no_fit`).

Antwort: `{"ok": true, "data": {"payment_ref", "invoice_number", "link", "amount", "due_date", "existing"}}`. 
### Versand durch Stripe (ADR-0024, noch nicht gebaut, #144)

1. Die beiden Sperren `lead_dnc` und `test_mode` (Tabelle oben) greifen **vor** dem Anlegen der Rechnung.
2. Nach dem Finalisieren: `POST /v1/invoices/{id}/send` (Idempotency-Key aus der Angebot-ID). Stripe schickt die Rechnung mit PDF und Bezahllink an die E-Mail des Stripe-Kunden.
3. Danach ein Eintrag in `Follow-ups`: `Stufe=payment_link`, `Status=sent`, Empfänger = Rechnungsadresse. „Nach Zahlung“ liest die Adresse von dort. Schlägt der Versand fehl: `Status=failed` und Fehler-Log; die Rechnung bleibt offen und wird nicht doppelt angelegt (`existing: true` beim nächsten Aufruf).
4. Bei `existing: true` wird nicht erneut versendet.
5. Absender: Standard von Stripe, Anzeigename „Step2Job GmbH“, Antworten an `info@stepsales.net`.

Die Vorlage `payment_link_v1` wird nicht mehr verschickt (Wortlaut und Deaktivierung: #66, #122). Im Testmodus verschickt Stripe laut API-Referenz keine Mail; wie getestet wird, entscheidet #145.

## B) Webhook `POST /webhook/stepsales-stripe`

| Schritt | Regel |
| --- | --- |
| Echtheit | Aus dem Aufruf wird nur `id` (`evt_…`) genommen; das Event wird mit dem eigenen API-Schlüssel bei Stripe abgefragt (`GET /v1/events/{id}`) und nur dessen Inhalt verwendet. Unbekannte ID oder Abweichung → 400. Kein Webhook-Secret nötig. |
| Ereignis | nur `invoice.paid`; alles andere 200 `ignored` |
| Zuordnung | genau eine Zahlung mit `Zahlungs-Ref` = Rechnungs-ID, sonst Fehler-Log (error) |
| Idempotenz | gleiche `Stripe Event-ID` oder Zahlung schon `paid` → 200, nichts geschrieben |
| Modus | `livemode` muss zu `Testdaten` passen, sonst Fehler-Log (critical), nicht gebucht |
| Betrag | `amount_paid` = `Betrag erwartet` und Währung EUR → `paid`; sonst `amount_mismatch` + Fehler-Log |
| Folge | bei `paid`: Angebot und Lead → `paid`; `paid_out_of_band` → `Methode = bank_transfer` |

Nur dieser Weg setzt `paid` (ADR-0006). Antwort erst nach dem Schreiben, damit Stripe bei Fehlern erneut sendet.

## C) Täglicher Abgleich (Mo–Fr 08:30)

Liest offene und in den letzten 45 Tagen bezahlte Stripe-Rechnungen mit `metadata[stepsales]=1`:

- offen und fällig → Fehler-Log `warn` „Rechnung überfällig“
- bei Stripe bezahlt, in Airtable noch `pending` → Fehler-Log `error` „Zahlung ohne Webhook“

Bucht nie. Einträge per Upsert über `Kurztext`, also einmal je Rechnung.

## Config-Schlüssel

`payment_enabled` (Standard aus), `stripe_tax_rate_id` (Pflicht, `txr_…`; gehört zum Stripe-Modus: ein Testwert gilt nicht live, beim Umschalten in #122 mitwechseln, heute ein Testwert), `zahlungsziel_tage` (14), `rechnung_fusszeile`, `rechnung_position`, `timezone`.

## Offen

- Zahlungserinnerung an den Kunden: Stripe kann selbst erinnern (Einstellung im Stripe-Konto). Ob wir die nutzen oder eigene Mails, entscheidet #73 (Mahnstufen).
- Nach `paid` die Abfrageliste schicken: #62.
- Agent-Tool `send_payment_link` ruft diesen Sub-Workflow noch nicht auf; Anschluss in #144 (inaktiv).
- Rechnungsanschrift des Kunden: Der Stripe-Kunde hat heute nur E-Mail und Firmenname (#143).
- Pflichtangaben der Step2Job GmbH auf der Rechnung (Entscheidung des Owners 2026-12-04, #134, #70): Name und Anschrift kommen aus dem Stripe-Konto (Public business information). Die **Steuernummer** steht in der Fußzeile (`Config.rechnung_fusszeile`); eine USt-IdNr. wird nicht eingetragen (§ 14 Abs. 4 Nr. 2 UStG: Steuernummer oder USt-IdNr.).
- Rechnungsnummer: eigener Nummernkreis „SA“ im Stripe-Konto (Präfix `SA`, Zählung über das ganze Konto, Format `SA-0001`). n8n vergibt keine Nummern.
- Keine Bankverbindung der GmbH auf der Rechnung: der Kunde zahlt an Stripe. Eine Direktüberweisung müsste von Hand als „paid out of band“ gebucht werden (siehe oben).
