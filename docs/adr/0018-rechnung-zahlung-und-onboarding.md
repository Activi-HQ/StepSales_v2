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
- Stripe-Live-Modus nur nach „bestätige“ des Owners (AGENTS.md §4). Nachtrag 2026-12-10: Ein „bestätige“ von Adel gilt wie das des Owners (Entscheidung Denis, Chat, 2026-12-10, 21:29 Uhr; `AGENTS.md` §4).

Nicht verifiziert und vor dem Bau gegen die Stripe-Doku zu prüfen:

- ob eine Stripe-Rechnung mit Online-Bezahlseite beide Wünsche mit einem Baustein abdeckt
- welche Stripe-Ereignisse den Zahlungseingang einer Rechnung melden

Noch nicht entschieden (#73): Mahnstufen, Storno, Rückerstattung, Umgang mit abgelaufenen Angeboten.

## Ergänzung 2026-12-04 (#134, #70)

Entscheidungen des Owners im Chat am 2026-12-04, ca. 15:05 CET. Vorlage für die Angaben ist die normale Rechnung der Step2Job GmbH (Nummernkreis „RE“).

1. **Steuernummer statt USt-IdNr.** Die Steuernummer steht in der Fußzeile (`Config.rechnung_fusszeile`). § 14 Abs. 4 Nr. 2 UStG verlangt Steuernummer oder USt-IdNr. (gesetze-im-internet.de, gelesen 2026-12-04).
2. **Eigener Nummernkreis „SA“** für StepSales-Rechnungen: Präfix `SA` im Stripe-Konto, Zählung über das ganze Konto, Format `SA-0001`. Stripe vergibt die Nummern; n8n setzt keine.
3. **Keine Bankverbindung der GmbH auf der StepSales-Rechnung.** Der Kunde zahlt an Stripe; das Bankkonto ist nur Auszahlungskonto. Sonst gingen Überweisungen an Stripe vorbei und `paid` käme nur noch per Handbuchung.
4. **Layout von Stripe** mit Logo der Step2Job GmbH. Das Layout der RE-Rechnung lässt sich in Stripe nicht nachbauen (anpassbar sind Logo, Farbe, Fußzeile, Notiz, Zusatzfelder, Seitengröße; Stripe-Doku „Customize invoices“, gelesen 2026-12-04).
5. PDF im Format **A4** (`rendering[pdf][page_size]=a4`); ohne die Angabe nimmt Stripe Letter.

Verworfen: eigene PDF im RE-Layout an Stripe vorbei (Rechnung und Zahlungsabgleich müssten selbst gebaut werden); Bankverbindung in der Fußzeile; Rechnungsnummern ohne Bindestrich aus n8n (wir müssten selbst für die fortlaufende Folge einstehen).

Nicht geprüft: ob die Stripe-Einstellungen (Präfix, Branding) für Test- und Live-Modus getrennt gelten; `rendering[pdf][page_size]` gegen Stripe ausgeführt. Offen, nicht Teil dieser Entscheidung: E-Rechnung (Pflicht für Aussteller ab 2027 bei Vorjahresumsatz über 800.000 €, sonst ab 2028; eine Stripe-PDF ist keine E-Rechnung), zu klären mit dem Steuerberater.

## Ergänzung 2026-12-05 (#138, #122)

Entscheidungen des Owners im Chat am 2026-12-05, 18:42 bis 19:04 CET. Stand in Stripe gelesen bzw. geändert im Live-Konto „Step2Job GmbH“ über das Dashboard.

1. **Zahlungsarten:** Karte und Banküberweisung. **SEPA-Lastschrift bleibt deaktiviert.** Banküberweisung ist am 2026-12-05 noch nicht aktiv: Stripe verlangt eine Identitätsprüfung des Kontoinhabers (geplant für 2026-12-07).
2. **Mail mit dem Rechnungslink** (`payment_link_v1`): Betreff „Ihre Rechnung für {{paket}}“; der Text nennt Rechnung, PDF, Zahlungsziel, „per Karte oder Überweisung“ und die Step2Job GmbH als Rechnungssteller. Stripe verschickt die Rechnung nicht selbst (`auto_advance=false`, kein Aufruf von `/send`); den Link verschickt unser Workflow. **Ersetzt durch [ADR-0024](0024-rechnungsversand-durch-stripe.md) (2026-12-07): Stripe verschickt die Rechnung.**
3. **Zahlungsbeleg von Stripe** („Erfolgreiche Zahlungen“) ist eingeschaltet; Belege für Rückerstattungen bleiben aus.
4. **Auszahlung** bleibt vorerst manuell. Auszahlungskonto ist vorhanden.
5. **Support-Kontakt in Stripe:** `info@stepsales.net`, +49 30 75435900 (vorher keine E-Mail, Mobilnummer). Der Schalter „Telefonnummer auf Belegen und Rechnungen anzeigen“ bleibt vorerst aus.
6. **Icon** im Branding: vorerst übersprungen; das Logo ist hochgeladen.

Gelesen am 2026-12-05: Rechnungsnummern fortlaufend auf Kontoebene, Präfix `SA`; der Präfix gilt für Test und Live, gezählt wird getrennt (nächste Nummer je 1). Damit ist der Punkt „nicht geprüft“ aus der Ergänzung vom 2026-12-04 zu Präfix und Modus beantwortet.

Nicht geprüft: ob Stripe dem Zahlungsbeleg das Rechnungs-PDF anhängt; ob ein Workflow zusätzlich `payment_confirmation_v1` verschickt.

## Ergänzung 2026-12-22 (#232)

„Signaturgeprüft“ in Punkt 3 ist seit 2026-12-22 in n8n und im Quelltext umgesetzt (Workflow „Zahlung“ seit 2026-12-23 aktiv); vorher prüfte der Workflow nur über die Abfrage des Events bei Stripe. Einzelheiten: [ADR-0006](0006-zahlungsstatus-nur-per-stripe-webhook.md), Ergänzung 2026-12-22.

## Verworfene Alternativen

- **Nur Sofortzahlung per Checkout-Link:** deckt Kunden nicht ab, die auf Rechnung zahlen wollen.
- **Abfrageliste im Code oder im Workflow fest hinterlegen:** jede Änderung bräuchte einen Entwickler; vom Owner nicht gewünscht.
- **Abgleich darf `paid` setzen:** widerspricht ADR-0006; bräuchte eine eigene Entscheidung.
