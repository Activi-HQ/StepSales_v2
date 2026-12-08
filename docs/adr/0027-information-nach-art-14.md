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

## Konsequenzen

- Ein Text an einer Stelle; Mail und Gespräch verweisen nur. Änderungen am Text brauchen keinen Code.
- Die Signatur mit Hinweis wird erst gesetzt, wenn die Pflichtangaben der GmbH (#70) und der Link stehen; bis dahin bleibt der Mailversand blockiert (wie heute).
- Prompt-Satz kommt als eigener Entwurf für Denis, nicht in diesem PR.

## Verworfene Alternativen

- **Voller Hinweis im Gesprächseinstieg:** zu lang am Telefon, Kunden legen auf (Skill `stepsales-voice-kb`, V3).
- **Nur Mail:** erreicht nur rund die Hälfte der Leads (26 von 55 mit E-Mail, Stand 2026-12-05).
