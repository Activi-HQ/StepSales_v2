# ADR-0025: Rechnungsanschrift wird im Gespräch bestätigt und am Lead gespeichert

- **Status:** Akzeptiert für die Entscheidung des Owners (Denis, Chat 2026-12-05, 23:26 bis 23:43 Uhr Europe/Sarajevo, zwei Kommentare in #143). Tool-Weg und Feldnamen: Wahl des Owners am 2026-12-07 („Eigenes neues Tool“) und Vorschlag von Claude; Freigabe mit dem Merge dieses ADR.
- **Datum:** 2026-12-07
- **Issues:** #143 (Entscheidung), #144 (Bau), #146 (Prompt), #145 (Übernahme nach n8n)

## Kontext

§ 14 Abs. 4 Nr. 1 UStG verlangt auf der Rechnung Name und vollständige Anschrift des Leistungsempfängers. Bis zu diesem ADR legte `zahlung.ts` den Stripe-Kunden nur mit E-Mail und Firmenname an ([ADR-0024](0024-rechnungsversand-durch-stripe.md), „Offen“). `Leads` hat keine Adressfelder; `Firmen` und `Stellenanzeigen` haben PLZ, Ort und seit #149 eine `Straße` als Vorschlag aus der Anzeige.

Entschieden in #143:

1. Die Rechnungsanschrift wird im Gespräch geklärt. Eine vorhandene liest die Agentin vor und lässt sie bestätigen, eine fehlende fragt sie ab und liest sie zurück, wie bei der E-Mail-Adresse.
2. Ein Lead darf ohne vollständige Anschrift angerufen werden. Eine fehlende Anschrift ist keine Wählsperre.
3. Die Anschrift aus den Lead-Quellen ist ein Vorschlag, keine Rechnungsanschrift.

## Entscheidung

1. **Eigenes Agent-Tool `save_billing_address`** mit `company_name`, `street` (Straße und Hausnummer), `postal_code`, `city`, `confirmed`. `send_payment_link` behält Name und Eingaben (`offer_id`, `email`).
2. **Bestätigung ist Pflicht:** Ohne `confirmed=true` speichert weder der Agent-Code noch n8n (`address_not_confirmed`). Unvollständige Angaben lehnt n8n ab (`address_incomplete`, mit den fehlenden Feldern): Firmenname ab 2 Zeichen, Straße ab 3 Zeichen, PLZ genau fünf Ziffern, Ort ab 2 Zeichen.
3. **Gespeichert wird am Lead**, in eigenen Feldern, getrennt vom Vorschlag aus der Anzeige: `Rechnungsempfänger`, `Rechnung Straße`, `Rechnung PLZ`, `Rechnung Ort`, `Rechnungsanschrift bestätigt am` (`airtable/schema.md`). `Firmen.Straße`, `Firmen.PLZ` und `Firmen.Ort` werden nicht überschrieben.
4. **Keine Rechnung ohne Anschrift:** `send_payment_link` lehnt mit `billing_address_missing` ab, solange Straße, PLZ oder Ort am Lead fehlen. Dieselbe Prüfung steht in `zahlung.ts` vor jedem Stripe-Aufruf, damit auch ein manueller Aufruf von „Create invoice“ keine Rechnung ohne Anschrift erzeugt.
5. **Stripe-Kunde:** `name` = `Rechnungsempfänger` (sonst `Leads.Firma`), `address[line1]`, `address[postal_code]`, `address[city]`, `address[country]=DE`. Stripe druckt die Anschrift des Kunden als Rechnungsadresse auf das PDF (Stripe-Doku „Customize invoices“, Abschnitt „Billing addresses“, gelesen 2026-12-07).
6. **Keine Wählsperre:** Dispatcher, Eligibility und `dashboard/src/summary.ts` bleiben unverändert.

## Konsequenzen

- Die erste echte Rechnung (#122) ist nicht mehr durch die fehlende Anschrift blockiert, sobald Felder, Workflows und Agent übernommen sind (#145, Deploy).
- Ein Tool mehr für das Modell. Es ändert das Verhalten erst mit der Prompt-Regel aus #146; bis dahin kennt die Agentin den Ablauf nur aus der Tool-Beschreibung.
- Die Fragen 110 (Rechnungsadresse) und 120 (Rechnungs-E-Mail) der Abfrageliste (#72) entfallen, sobald der Ablauf live ist.
- Die fünf Felder müssen in Airtable angelegt sein, bevor „Agent-Tools“ übernommen wird. Sonst scheitert der Schreibaufruf.

## Offen

- **Land:** fest `DE`. Die Lead-Quellen liefern nur deutsche Anzeigen (Datenvertrag v1). Ein Kunde mit Rechnungsanschrift im Ausland braucht ein weiteres Feld und eine Entscheidung zur Umsatzsteuer.
- **Vorhandene Anschrift vorlesen:** Die Dispatch-Metadaten tragen noch keine Anschrift. Die Agentin kann heute nur abfragen und zurücklesen. Ob `Firmen.Straße`, `PLZ` und `Ort` als Vorschlag in die Metadaten kommen, ist ein eigener Schritt (mit #146 zu entscheiden).
- **Abweichender Rechnungsempfänger** (zum Beispiel eine Holding): möglich über `company_name`; ob die Agentin danach fragt, regelt der Prompt (#146).
- **Hausnummer:** nicht technisch erzwungen. Ob eine Straße ohne Ziffer abgelehnt werden soll, zeigt der Test.

## Verworfene Alternativen

- **Eingaben von `send_payment_link` erweitern:** ein Schritt weniger im Gespräch, aber Speichern und Auslösen der Rechnung wären ein Aufruf; eine abgelehnte Rechnung ließe die bestätigte Anschrift ungespeichert. Widerspricht #144 („Tool-Name und Eingaben bleiben“).
- **Formular nach der Zusage** (Option B in #143): Daten vom Kunden selbst geschrieben, aber ein Schritt mehr und Abbruchrisiko vor der Rechnung.
- **Anschrift aus der Anzeige ungeprüft übernehmen:** unvollständig (Straße nur bei 51 von 216 Anzeigen, Stand 2026-12-07) und oft der Arbeitsort, nicht der Firmensitz.
