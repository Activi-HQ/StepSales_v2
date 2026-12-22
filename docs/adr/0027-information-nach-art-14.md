# ADR-0027: Information nach Art. 14 DSGVO für Leads aus Stellenanzeigen

- **Status:** Vorgeschlagen (Entwurf für Denis, #155); Frage 1 entschieden, Antwort zu Frage 3 zur Prüfung (Denis, 2026-12-15); Fragen 4 (Ort) und 5 (Zeitpunkt der Prüfung) entschieden (Denis, 2026-12-22). **Keine Rechtsberatung, rechtlich nicht geprüft.** Die Prüfung durch eine Fachperson kommt nach Entscheidung von Denis nach dem Pilot.
- **Datum:** 2026-12-08; Stand gegen `main` nachgezogen am 2026-12-14 (Abschnitt „Nachtrag“)

## Kontext

Kontaktdaten der Leads stammen aus Stellenanzeigen, nicht von den Personen selbst. Dafür sieht Art. 14 DSGVO eine Information der betroffenen Person vor. Heute gibt es im Repo keinen Informationstext und keinen Datenschutzhinweis (#155). Die Agentin nennt im Einstieg Marke, Firma, Anrufgrund und dass sie eine KI ist; bei Nachfrage zur Aufzeichnung sagt sie, dass schriftlich mitprotokolliert wird (`prompts.py`).

Verwandt: Löschfrist (#154, ADR-0026, jetzt in `Config`), Langfuse/Aufzeichnung (#4), Anzeigentext (#153).

## Vorschlag: drei Ebenen, ein Text

1. **Ein vollständiger Hinweis auf der Website** (z. B. `stepsales.net/datenschutz-kontakte`). Inhalt: Entwurf in [`docs/compliance/art14-seite-stepsales-net.md`](../compliance/art14-seite-stepsales-net.md). Er ist die einzige Stelle mit dem ganzen Text; alle anderen Wege verweisen darauf.
2. **Kurzhinweis in jeder Mail** über die Signatur (`Config.mail_signatur`, seit 2026-12-03 mit den Pflichtangaben der GmbH gesetzt, #66): eine weitere Zeile mit Quelle der Daten, Widerspruchsmöglichkeit und Link. Keine Codeänderung nötig, „Mail senden“ setzt `{{signatur}}` schon in jede Vorlage.
3. **Im Gespräch** nur auf Nachfrage oder bei Widerspruch ein kurzer Satz mit Quelle und Link per Mail (Prompt-Änderung, gehört Denis, eigener Draft-PR nach `docs/testing/CHANGE-RULES.md`). Der Einstieg bleibt kurz.

**Verantwortlicher:** Step2Job GmbH (StepSales ist eine Marke, ADR-0017), nicht „StepSales“ wie in `docs/lead-intelligence/ARCHITECTURE.md`.

**Speicherdauer im Hinweis:** verweist auf die Löschfrist aus #154. Der Hinweis nennt den Wert, den Denis in `Config.loeschfrist_nicht_kunde_monate` einstellt; beide müssen zusammen geändert werden.

## Für Denis (mit Fachperson) zu entscheiden

1. Reichen die drei Ebenen, oder muss die Information **im ersten Gespräch aktiv** erfolgen?
   **Entschieden (Denis, Chat, 2026-12-15, 00:02 Uhr): Option A.** Keine aktive Information im Gespräch. Die Information steht auf der Website und in jeder Mail; am Telefon kommt sie nur auf Nachfrage (Ebene 3). Der Einstieg der Agentin bleibt unverändert. Die Prüfung durch die Fachperson bleibt offen (Status oben); fordert sie die aktive Information, wird diese Entscheidung neu vorgelegt.
2. Was gilt für Personen, die **nie erreicht** werden (kein Gespräch, keine Mail)? Ob Art. 14 Abs. 5 hier greift, ist eine Rechtsfrage und hier nicht beantwortet.
3. Rechtsgrundlage (Entwurf nennt Art. 6 Abs. 1 lit. f, berechtigtes Interesse) und die Interessenabwägung; Zusammenhang mit UWG § 7 (#73).
   **Antwort Denis (Chat, 2026-12-15, 00:10 Uhr), zur Prüfung durch die Fachperson:** Telefonische Ansprache nur von Unternehmen (B2B) auf Grundlage einer mutmaßlichen Einwilligung nach § 7 Abs. 2 Nr. 1 UWG, unter der Annahme, dass die Anrufe der KI-Agentin wie Anrufe eines Menschen eingestuft werden. Die Umstände der mutmaßlichen Einwilligung werden je Lead geprüft und dokumentiert (was genau, ist offen). Für personenbezogene Daten bleibt die Rechtsgrundlage nach DSGVO gesondert zu prüfen; StepSales speichert heute Personendaten (Ansprechpartner, Kontakt aus der Anzeige, Gesprächszusammenfassungen). **Vorbehalt:** Gilt die Agentin als automatische Anrufmaschine, verlangt § 7 Abs. 2 Nr. 2 UWG eine vorherige ausdrückliche Einwilligung, auch im B2B. Einzelheiten und offene Punkte: GitHub-Discussion zu Frage 3 (#155).
4. Wo die Website-Seite liegt und wer sie pflegt.
   **Ort entschieden (Denis, 2026-12-22, 13:30 Uhr): feste Seite auf stepsales.net** (Weg C unten). Veröffentlichen erst nach „bestätige“. Wer sie pflegt, ist offen.
5. Zeitpunkt: vor dem Pilot (#21) oder danach. Empfehlung: vor dem ersten echten Anruf.
   **Entschieden (Denis, 2026-12-22, 13:31 Uhr): Die Fachperson prüft nach dem Pilot.** Das weicht von der Empfehlung ab. Die Prüfung blockiert den Pilot nicht mehr; das Risiko bei echten Anrufen (§ 7 UWG, Art. 14 DSGVO) liegt bis dahin bei der Step2Job GmbH. Ob die Seite vor dem ersten echten Anruf online ist, ist offen.
6. Wie die Speicherdauer im Website-Hinweis aktuell bleibt (siehe unten).
   **Folge aus Frage 4:** von Hand. Wer `Config.loeschfrist_nicht_kunde_monate` ändert, ändert am selben Tag die Seite.

## Speicherdauer direkt aus Airtable (Option, Adel 2026-12-08)

Damit der Wert im Hinweis nicht von Hand nachgezogen werden muss, kann er aus `Config.loeschfrist_nicht_kunde_monate` kommen:

| Weg | Wie | Aufwand | Bewertung |
| --- | --- | --- | --- |
| A. n8n-Webhook als Seite (Empfehlung Claude bis 2026-12-22) | `GET …/datenschutz-kontakte` liest Config und liefert den Hinweis als HTML mit dem aktuellen Wert | kleiner Workflow + Test | Text an einer Stelle, Wert immer aktuell; Seite hängt an der Verfügbarkeit von n8n |
| B. Seite im Dashboard (`vc.activi.io`) | Dashboard liest Config wie heute schon andere Werte | mittel | wie A, aber im Dashboard-Code |
| **C. Statische Seite auf stepsales.net** (gewählt, Denis, 2026-12-22) | Wert von Hand eintragen | keiner | hängt nicht an n8n; Gefahr, dass Seite und Config auseinanderlaufen, daher die Regel unter Frage 6 |

**Mail:** Der Kurzhinweis nennt keine Frist, nur den Link; dafür ist nichts nötig. Soll die Frist doch in die Mail, braucht „Mail senden“ eine kleine Änderung: Platzhalter werden heute nur einmal ersetzt, ein `{{…}}` innerhalb von `Config.mail_signatur` bliebe stehen (und würde den Versand mit `placeholder_missing` blockieren).

**Gespräch:** Der Agent könnte den Wert über n8n bekommen; das ist eine Prompt-Änderung (Denis).

Gebaut wird erst, wenn Denis Weg und Text freigibt.

## Konsequenzen

- Ein Text an einer Stelle; Mail und Gespräch verweisen nur. Änderungen am Text brauchen keinen Code.
- Die Signatur steht seit 2026-12-03 (`airtable/schema.md`, `Config.mail_signatur`); der Mailversand ist deshalb nicht mehr blockiert. Der Kurzhinweis kommt als weitere Zeile dazu, sobald Text und Link freigegeben sind. Bis dahin gehen Mails ohne Hinweis raus.
- Prompt-Satz kommt als eigener Entwurf für Denis, nicht in diesem PR.

## Nachtrag 2026-12-14: was sich auf `main` seit dem Entwurf geändert hat

Nur Stand, keine Entscheidung. Die Fragen gehen an Denis und die Fachperson.

- **TheirStack (ADR-0030, seit 2026-12-10):** TheirStack liefert Stellenanzeigen neben Apify. Im Textentwurf steht TheirStack jetzt in der Liste der Empfänger. Offen (Hinweis in #155 vom 2026-12-10): ob TheirStack als Quelle, als Empfänger oder als beides zu nennen ist. Im Gespräch wird TheirStack nie genannt (ADR-0030, Entscheidung 2); das betrifft den Satz im Gespräch, nicht den Website-Hinweis.
- **`hiring_team`:** TheirStack kann Namen, Rollen und LinkedIn-Adressen einzelner Personen mitliefern, die nicht in der Anzeige stehen. Sie werden gespeichert (`Stellenanzeigen.Hiring-Team (TheirStack)`, Anhang `TheirStack Datensatz`) und nie für den Anruf verwendet (`airtable/schema.md`, Regel 26). Für diese Personen stimmt der Satz „aus einer öffentlich zugänglichen Stellenanzeige Ihres Unternehmens“ nicht. Bisher war das Feld bei allen Anzeigen leer (`airtable/schema.md`, Stand 2026-12-10). Offen: ob das Feld gespeichert bleibt und wie es im Hinweis steht.
- **Kampagnen (ADR-0028):** Was verkauft wird, steht je Kampagne in Airtable, und `Kampagnen.Rechtsgrundlage` wird je Kampagne gesetzt (bisher ein Wert, neue Werte entscheidet der Owner, #229). Der Entwurf nennt einen Zweck („Stellenanzeigen auf weiteren Portalen“) und eine Rechtsgrundlage. Offen: ob ein Hinweis für alle Kampagnen reicht.
- **Dashboard (Weg B):** `vc.activi.io` liegt hinter Cloudflare Access (`SECURITY.md`). Eine öffentliche Seite dort bräuchte eine Ausnahme.
- **Zahl „26 von 55 mit E-Mail“** unten: Stand 2026-12-05, vor dem Laden des Grundbestands über TheirStack (#256). Nicht neu gezählt.

## Nachtrag 2026-12-22

- **Aufzeichnung:** Der bisherige Text sagte nur „schriftlich mitprotokolliert“. Laut [ADR-0037](0037-aufzeichnung-von-gespraechen.md) werden auch Ton und Transkript aufgezeichnet. Der Seitenentwurf lässt den Wortlaut offen und führt ihn als Rechtsfrage.
- **Löschfrist:** 6 Monate ab letztem Kontakt, seit 2026-12-17 eingeschaltet ([ADR-0026](0026-loeschfrist-leads-ueber-config.md)). Geleert werden nur Kontaktfelder am Lead; die übrigen Fristen sind im Entwurf offen.
- **TheirStack** steht nicht mehr im Text der Seite, weil er Kunden nie genannt wird (ADR-0030). Ob das für Art. 14 genügt, ist eine offene Rechtsfrage.

## Verworfene Alternativen

- **Voller Hinweis im Gesprächseinstieg:** zu lang am Telefon, Kunden legen auf (Skill `stepsales-voice-kb`, V3).
- **Nur Mail:** erreicht nur rund die Hälfte der Leads (26 von 55 mit E-Mail, Stand 2026-12-05).
