# ADR-0018: Rechnung, Zahlung und Onboarding nach Zahlung

- **Status:** Akzeptiert für die fachlichen Entscheidungen (Denis im Chat 2026-12-01; Bestätigung durch Merge von #74). Technische Umsetzung offen (#20).
- **Datum:** 2026-12-01
- **Issue:** #20 (Stripe), #62 (Ablauf nach Zahlung), #61 und #72 (Abfrageliste), #70 (Rechnungsangaben)

## Kontext

Bisher geplant war ein Stripe-Checkout-Link (`send_payment_link`, bis Stufe 5 abgeschaltet). Nicht festgelegt war, ob der Kunde eine Rechnung mit Zahlungsziel bekommt, wie der Zahlungseingang überwacht wird und was nach der Zahlung passiert. Die Lead-Zustände `paid`, `onboarding_pending` und `fulfilled` existieren, aber kein Workflow bedient sie.

## Entscheidung

1. **Beides anbieten:** Rechnung mit Zahlungsziel **und** Sofortzahlung. Der Kunde wählt im Gespräch.
2. Rechnungssteller ist die Step2Job GmbH ([ADR-0017](0017-marke-stepsales-vertragspartner-step2job.md)).
3. **Zahlungseingang wird regelmäßig geprüft.** Den Status `paid` setzt weiterhin nur der signaturgeprüfte Stripe-Webhook ([ADR-0006](0006-zahlungsstatus-nur-per-stripe-webhook.md)). Ein täglicher Abgleich ist nur Sicherheitsnetz: er meldet Abweichungen und überfällige Rechnungen, bucht aber nicht selbst.
4. **Nach der Zahlung** bekommt der Kunde eine **Abfrageliste**, über die er seine Stellenanzeige einreicht.
5. Die Abfrageliste ist eine **Tabelle in Airtable**, die der Owner ohne Codeänderung pflegt. Sie startet mit Platzhaltern; die Inhalte liefert der Owner (#72).
6. Die **Veröffentlichung** der Anzeige macht der Owner vorerst **manuell**. Automatisierung später.

## Konsequenzen

- Der Umfang von #20 wächst um Rechnung, Zahlungsziel, Abgleich und Zahlungserinnerung.
- Neuer Workflow für den Ablauf `paid` → `onboarding_pending` → `fulfilled` (#62).
- Solange die Abfrageliste Platzhalter enthält, gibt es kein Onboarding mit echten Kunden.
- Stripe-Live-Modus nur nach „bestätige“ des Owners (AGENTS.md §4).

Nicht verifiziert und vor dem Bau gegen die Stripe-Doku zu prüfen:

- ob eine Stripe-Rechnung mit Online-Bezahlseite beide Wünsche mit einem Baustein abdeckt
- welche Stripe-Ereignisse den Zahlungseingang einer Rechnung melden

Noch nicht entschieden (#73): Mahnstufen, Storno, Rückerstattung, Umgang mit abgelaufenen Angeboten.

## Verworfene Alternativen

- **Nur Sofortzahlung per Checkout-Link:** deckt Kunden nicht ab, die auf Rechnung zahlen wollen.
- **Abfrageliste im Code oder im Workflow fest hinterlegen:** jede Änderung bräuchte einen Entwickler; vom Owner nicht gewünscht.
- **Abgleich darf `paid` setzen:** widerspricht ADR-0006; bräuchte eine eigene Entscheidung.
