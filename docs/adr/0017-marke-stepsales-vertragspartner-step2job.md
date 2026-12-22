# ADR-0017: Marke StepSales, Vertragspartner Step2Job GmbH

- **Status:** Akzeptiert (Entscheidung Denis im Chat 2026-12-01; Bestätigung durch Merge von #74)
- **Datum:** 2026-12-01
- **Issue:** #66 (Mail-Vorlagen, Rechnungstext), #68 (Nennung im Gespräch), #70 (Rechnungsangaben)

## Kontext

Der Agent meldet sich als „StepSales“ (`docs/PLAN.md`, Entscheidung 6 und 16). Rechnungen stellt aber eine Firma, die im Gespräch bisher nicht genannt wird. Bekommt ein Kunde eine Rechnung von einem Namen, den er nie gehört hat, zahlt er im Zweifel nicht.

## Entscheidung

1. **StepSales** ist Marke und Projektname, keine eigene Firma.
2. **Vertragspartner und Rechnungssteller** ist die **Step2Job GmbH, Berlin** (Website `step2job.com`, vom Owner bestätigt).
3. Gespräch, Angebotsmail, Follow-ups und Rechnung nennen einheitlich: **„StepSales, eine Marke der Step2Job GmbH“**.
4. Die Persona („Lena Berger, StepSales“, Entscheidung 16) bleibt.

Das präzisiert Entscheidung 6 in `docs/PLAN.md` („Absender: Firma StepSales“).

## Konsequenzen

- Agent-Prompt und Eröffnung werden angepasst (#68); AGENTS.md §5 wird im selben PR nachgezogen.
- Mail-Vorlagen und Signatur in Airtable sowie Angebots- und Rechnungstexte werden angepasst (#66).
- Pflichtangaben der GmbH (USt-IdNr. bzw. Steuernummer, Anschrift, Register, Geschäftsführung) liefert der Owner (#70). Stand 2026-12-01: nicht vorhanden; ohne sie keine Rechnung. Stand 2026-12-04: geliefert, Steuernummer in der Rechnungs-Fußzeile ([ADR-0018](0018-rechnung-zahlung-und-onboarding.md), Ergänzung; #134).

## Verworfene Alternativen

- **Nur „StepSales“ nennen:** Rechnungssteller wäre für den Kunden nicht zuordenbar.
- **Nur „Step2Job GmbH“ nennen:** Die Marke des Angebots ginge verloren; nicht gewünscht.

## Ergänzung 2026-12-22 (#695)

Entscheidung Denis (Sprachchat, 2026-12-22): In der Begrüßung sagt die Agentin nur „StepSales“, bei ausgehenden und eingehenden Anrufen. Dass StepSales eine Marke der Step2Job GmbH ist und diese die Rechnung stellt, sagt sie auf Nachfrage. Das ändert Entscheidung 3 nur für das Gespräch; Angebotsmail, Follow-ups und Rechnung nennen weiter „StepSales, eine Marke der Step2Job GmbH“.

Das Risiko aus dem Kontext oben bleibt damit an einer Stelle offen: Wer im Gespräch kauft und nicht nachfragt, liest den Namen des Rechnungsstellers zuerst in der Angebotsmail.
