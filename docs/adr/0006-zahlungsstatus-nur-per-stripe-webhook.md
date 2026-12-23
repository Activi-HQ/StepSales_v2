# ADR-0006: Zahlungsstatus nur per Stripe-Webhook

- **Status:** Vorgeschlagen
- **Datum:** 2026-11-25

## Kontext

In v1 konnte jeder API-Key eine Zahlung als bezahlt markieren; ein Agent-Tool dafür ist per Gesprächsmanipulation ausnutzbar.

## Entscheidung

Stripe Checkout-Links werden von n8n erzeugt (seit ADR-0018 eine Stripe-Rechnung mit Bezahlseite, seit ADR-0024 verschickt Stripe sie selbst; die Regel zu `paid` gilt unverändert). Den Status `paid` setzt ausschließlich der signaturgeprüfte Stripe-Webhook, inkl. Abgleich Betrag ↔ Angebot und Idempotenz über die Stripe-Event-ID.

## Konsequenzen

Kein Agent kann Zahlungen fälschen. Bedarf: Stripe-Webhook-Secret in n8n.

## Ergänzung 2026-12-22 (#232, Befund M1)

Von 2026-12-03 bis 2026-12-22 prüfte der Quelltext die Echtheit nur über die Abfrage des Events bei Stripe, nicht über die Signatur. Entscheidung Denis, 2026-12-22, 13:30 Uhr: zusätzlich die Signatur prüfen, vor den ersten echten Zahlungen.

- Reihenfolge: erst Signatur über den Rohtext, dann Abfrage bei Stripe. Beide müssen bestehen; ohne gültige Signatur gibt es keine Anfrage an Stripe und keine Buchung.
- Das Signing Secret liegt in einem n8n-Credential vom Typ Crypto. Gerechnet wird im Crypto-Node, weil ein Code-Node Credentials nicht lesen kann und eine Server-Variable für alle Workflows lesbar wäre.
- Einzelheiten: [Vertrag](../contracts/zahlung.md), Abschnitt B. Seit 2026-12-22 in n8n übernommen (Workflow „Zahlung“ seit 2026-12-23 aktiv), Credential „StepSales Stripe Webhook Test“ zugeordnet; eine Test-Zustellung von Stripe steht aus.

## Verworfene Alternativen

Tool `mark_payment_received` im Agent.
