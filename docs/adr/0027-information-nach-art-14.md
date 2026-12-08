# ADR-0027: Information nach Art. 14 DSGVO für Leads aus Stellenanzeigen

- **Status:** Vorgeschlagen (Entwurf für Denis, #155). **Keine Rechtsberatung.** Texte und Vorgehen vor dem ersten echten Anruf von einer Fachperson für Datenschutz prüfen lassen.
- **Datum:** 2026-12-08

## Kontext

Kontaktdaten der Leads stammen aus Stellenanzeigen, nicht von den Personen selbst. Dafür sieht Art. 14 DSGVO eine Information der betroffenen Person vor. Heute gibt es im Repo keinen Informationstext und keinen Datenschutzhinweis (#155). Die Agentin nennt im Einstieg Marke, Firma, Anrufgrund und dass sie eine KI ist; bei Nachfrage zur Aufzeichnung sagt sie, dass schriftlich mitprotokolliert wird (`prompts.py`).

Verwandt: Löschfrist (#154, ADR-0026, jetzt in `Config`), Langfuse/Aufzeichnung (#4), Anzeigentext (#153).

## Vorschlag: drei Ebenen, ein Text

1. **Ein vollständiger Hinweis auf der Website** (z. B. `stepsales.net/datenschutz-kontakte`). Inhalt: Entwurf in [`docs/compliance/art14-hinweis-entwurf.md`](../compliance/art14-hinweis-entwurf.md). Er ist die einzige Stelle mit dem ganzen Text; alle anderen Wege verweisen darauf.
2. **Kurzhinweis in jeder Mail** über die Signatur (`Config.mail_signatur`, ohnehin noch leer, #70): eine Zeile mit Quelle der Daten, Widerspruchsmöglichkeit und Link. Keine Codeänderung nötig, „Mail senden“ setzt `{{signatur}}` schon in jede Vorlage.
3. **Im Gespräch** nur auf Nachfrage oder bei Widerspruch ein kurzer Satz mit Quelle und Link per Mail (Prompt-Änderung, gehört Denis, eigener Draft-PR nach `docs/testing/CHANGE-RULES.md`). Der Einstieg bleibt kurz.

**Verantwortlicher:** Step2Job GmbH (StepSales ist eine Marke, ADR-0017), nicht „StepSales“ wie in `docs/lead-intelligence/ARCHITECTURE.md`.

**Speicherdauer im Hinweis:** verweist auf die Löschfrist aus #154. Der Hinweis nennt den Wert, den Denis in `Config.loeschfrist_nicht_kunde_monate` einstellt; beide müssen zusammen geändert werden.

## Für Denis (mit Fachperson) zu entscheiden

1. Reichen die drei Ebenen, oder muss die Information **im ersten Gespräch aktiv** erfolgen?
2. Was gilt für Personen, die **nie erreicht** werden (kein Gespräch, keine Mail)? Ob Art. 14 Abs. 5 hier greift, ist eine Rechtsfrage und hier nicht beantwortet.
3. Rechtsgrundlage (Entwurf nennt Art. 6 Abs. 1 lit. f, berechtigtes Interesse) und die Interessenabwägung; Zusammenhang mit UWG § 7 (#73).
4. Wo die Website-Seite liegt und wer sie pflegt.
5. Zeitpunkt: vor dem Pilot (#21) oder danach. Empfehlung: vor dem ersten echten Anruf.
6. Wie die Speicherdauer im Website-Hinweis aktuell bleibt (siehe unten).

## Speicherdauer direkt aus Airtable (Option, Adel 2026-12-08)

Damit der Wert im Hinweis nicht von Hand nachgezogen werden muss, kann er aus `Config.loeschfrist_nicht_kunde_monate` kommen:

| Weg | Wie | Aufwand | Bewertung |
| --- | --- | --- | --- |
| **A. n8n-Webhook als Seite** (Empfehlung Claude) | `GET …/datenschutz-kontakte` liest Config und liefert den Hinweis als HTML mit dem aktuellen Wert | kleiner Workflow + Test | Text an einer Stelle, Wert immer aktuell; Seite hängt an der Verfügbarkeit von n8n |
| B. Seite im Dashboard (`vc.activi.io`) | Dashboard liest Config wie heute schon andere Werte | mittel | wie A, aber im Dashboard-Code |
| C. Statische Seite (z. B. stepsales.net) | Wert von Hand eintragen | keiner | Gefahr, dass Seite und Config auseinanderlaufen |

**Mail:** Der Kurzhinweis nennt keine Frist, nur den Link; dafür ist nichts nötig. Soll die Frist doch in die Mail, braucht „Mail senden“ eine kleine Änderung: Platzhalter werden heute nur einmal ersetzt, ein `{{…}}` innerhalb von `Config.mail_signatur` bliebe stehen (und würde den Versand mit `placeholder_missing` blockieren).

**Gespräch:** Der Agent könnte den Wert über n8n bekommen; das ist eine Prompt-Änderung (Denis).

Gebaut wird erst, wenn Denis Weg und Text freigibt.

## Konsequenzen

- Ein Text an einer Stelle; Mail und Gespräch verweisen nur. Änderungen am Text brauchen keinen Code.
- Die Signatur mit Hinweis wird erst gesetzt, wenn die Pflichtangaben der GmbH (#70) und der Link stehen; bis dahin bleibt der Mailversand blockiert (wie heute).
- Prompt-Satz kommt als eigener Entwurf für Denis, nicht in diesem PR.

## Verworfene Alternativen

- **Voller Hinweis im Gesprächseinstieg:** zu lang am Telefon, Kunden legen auf (Skill `stepsales-voice-kb`, V3).
- **Nur Mail:** erreicht nur rund die Hälfte der Leads (26 von 55 mit E-Mail, Stand 2026-12-05).
