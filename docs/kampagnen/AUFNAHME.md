# Kampagnen-Aufnahme: was für eine neue Kampagne abgefragt wird

- **Stand:** 2026-12-09, Entwurf 0.1 (Issue #244). Die Felder folgen [ADR-0028](../adr/0028-kampagnen-modell.md) und werden endgültig, sobald die Tabellen aus #209 stehen.
- **Auftrag:** Denis, Chat 2026-12-09, 18:06 Uhr: eine Checkliste, was für eine neue Kampagne abgefragt werden muss, als Datei importierbar, damit die Kampagne automatisch erstellt wird.

## So wird es benutzt

1. Fragen unten beantworten, am einfachsten mit dem Skill `stepsales-neue-kampagne` (`.claude/skills/`). Er fragt Gruppe für Gruppe.
2. Ergebnis ist eine Datei nach [`kampagne.vorlage.json`](kampagne.vorlage.json), geprüft gegen [`kampagne.schema.json`](kampagne.schema.json).
3. Der Import (#245) legt daraus Kampagne, Leitfäden, Lead-Regel und Aktionen in Airtable an. **Den Import gibt es als Quelltext; in n8n ist er nicht angelegt** (Stand 2026-12-10, [`README.md`](README.md), Abschnitt „Der Import“). Bis dahin ist die Datei die Vorlage für das Anlegen von Hand.

Der Import legt immer nur einen **Entwurf** an. Er startet kein Scraping und keinen Anruf. Auf „Test“ und „Aktiv“ stellt ein Mensch um, nach den Regeln in `docs/testing/CHANGE-RULES.md`.

## Regeln für das Ausfüllen

- Nichts erfinden: keine Preise, keine Rufnummern, keine Rechtsgrundlage. Was fehlt, bleibt leer (`null`) und kommt unter `offene_punkte`.
- Keine Secrets, keine Bankdaten, keine echten Leads in die Datei.
- Datum als `JJJJ-MM-TT`, Rufnummer als `+49…` ohne Leerzeichen.
- Die Spalte „Heute“ sagt, was das System am 2026-12-09 kann. „geplant“ heißt: Das Feld wird gespeichert, wirkt aber erst nach dem genannten Ticket.

Längen und Anzahl (nie mehr, als „Dispatcher“, „Inbound“ und Agent annehmen; Längeres lehnt der Import ab, nichts wird gekürzt):

- `produkt.beschreibung`: höchstens 600 Zeichen.
- `leitfaeden[].einstieg` und `leitfaeden[].positionierung`: höchstens 600 Zeichen. `leitfaeden[].ziel` und `kampagne.ziel`: höchstens 400 Zeichen.
- `leitfaeden[].fragen`, `leitfaeden[].verboten` und `inbound.hinweise`: höchstens 8 Einträge zu je 300 Zeichen.
- `leitfaeden[].einwaende`: höchstens 8 Einträge; Einwand und Antwort zusammen höchstens 296 Zeichen (die Zeile `Einwand => Antwort` hat höchstens 300).
- `inbound.bezug`: höchstens 600 Zeichen.
- `aktionen[].info_fuer_agentin`: höchstens 600 Zeichen.

## 1. Grunddaten (`kampagne`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Kurzname in Großbuchstaben, ohne Leerzeichen | `id` | ja | geplant #209 |
| Wie heißt die Kampagne? | `name` | ja | geplant #209 |
| Was soll sie in einem Satz erreichen? | `ziel` | ja | geplant #209 |
| Wer ist verantwortlich? | `verantwortlich` | ja | geplant #209 |
| Ab wann läuft sie? | `start` | ja | geplant #212 |
| Bis wann? Leer = ohne Ende | `ende` | nein | geplant #212 |
| Wie wichtig ist sie gegenüber anderen Kampagnen? 1 = am wichtigsten | `prioritaet` | ja | geplant #215 |
| Sprache der Gespräche | `sprache` | ja | nur Deutsch |

`status` ist immer „Entwurf“.

## 2. Auftritt (`auftritt`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Unter welchem Namen ruft die Agentin an? | `anrufer_name` | ja | für alle gleich: „StepSales, eine Marke der Step2Job GmbH“ (ADR-0017), auch für Kampagne 2 (Entscheidung Denis, 2026-12-22) |
| Wer ist Vertragspartner? | `vertragspartner` | ja | Step2Job GmbH, für alle Kampagnen gleich |
| Wer stellt die Rechnung? | `rechnungssteller` | ja | Step2Job GmbH, für alle Kampagnen gleich |
| Wie heißt die Agentin? Leer = wie bisher | `persona_name` | nein | für alle gleich (`Config.agent_persona`) |
| Mit welcher Nummer ruft sie an? | `anzeigenummer` | nein | leer = gemeinsame Nummer (`Config.anzeigenummer`). Eine eigene Nummer trägt ein Mensch nach dem Import an der Kampagne ein, zusammen mit dem Trunk (#243, [`sip.md`](../runbooks/sip.md), Abschnitt 6) |
| Absender der Mails | `absender_adresse` | nein | für alle gleich (`Config.absender_adresse`); geplant #231 |
| Antwort-Adresse der Mails | `reply_to` | nein | für alle gleich (`Config.reply_to`); geplant #231 |

Die Offenlegung, dass eine KI spricht, ist Pflicht und nicht abschaltbar (`AGENTS.md` §5).

## 3. Produkt und Abschluss (`produkt`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Was wird verkauft? | `beschreibung` | ja | geplant #210 |
| Woher kommen Produkte und Preise: Kanal-Katalog oder eigene Liste? | `quelle` | ja | Kanal-Katalog vorhanden (#136); eigene Liste nicht gebaut |
| Bei eigener Liste: Name, Beschreibung, Laufzeit, Preis netto je Position | `positionen` | nein | nicht gebaut |
| Was darf die Agentin nie versprechen? | `nicht_versprechen` | ja | geplant #210 |
| Wie wird abgeschlossen: Angebot per Mail, Rechnung per Stripe, Zweittermin? | `abschlussweg` | ja | alle drei vorhanden |
| Was muss der Kunde nach der Zahlung liefern? | `nach_dem_kauf` | nein | Abfrageliste für alle gleich (#72) |

Preise und Rabatte rechnet immer n8n, nie die Agentin.

## 4. Zielgruppe und Lead-Regeln (`lead_regel`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Aus welchen Quellen kommen die Leads? | `quellen` | ja | stellenanzeigen.de und StepStone; je Kampagne geplant #216 |
| Nach welchen Begriffen wird gesucht? | `suchbegriffe` | ja | Datei im Repo (#204); je Kampagne geplant #216 |
| Region | `region` | ja | bundesweit |
| Wie alt darf die Anzeige sein (Tage von, bis)? | `anzeige_alter_tage` | ja | fest höchstens 30; geplant #216 |
| Wie viele Tage nach dem Abruf der Anzeige darf noch angerufen werden? | `anrufbar_tage_nach_abruf` | nein | Ganze Zahl von 1 bis 90 oder leer. Mit einer Zahl zählt das Mindestalter der Anzeige am Tag des Abrufs, und der Lead bleibt so viele Tage anrufbar, auch wenn die Anzeige seitdem nicht wieder gesehen wurde, längstens bis zum Höchstalter der Anzeige („bis“; Entscheidung Denis, 2026-12-22, #215). Leer: wie bisher (Alter am Tag der Bewertung, höchstens 14 Tage nach dem Abruf). Im Quelltext seit #215 (noch nicht in n8n); Feld `Lead-Regeln.Anrufbar Tage nach Abruf` angelegt am 2026-12-11. Mehr als 14 Tage berührt die Rechtsgrundlage „sucht gerade Personal“; den Wert entscheidet Denis |
| Firmengröße (Mitarbeitende von, bis) | `firmengroesse` | ja | fest 10 bis 249; geplant #216 |
| Höchstens wie viele Anzeigen je Firma? | `max_anzeigen_je_firma` | ja | fest 9; geplant #216 |
| Zusätzliche Ausschlüsse | `zusaetzliche_ausschluesse` | nein | geplant #216 |
| Worauf stützt sich der Anruf rechtlich? | `rechtsgrundlage` | nein | entscheidet Denis; für Kampagne 1 ADR-0014 F1 |
| Wie viele Anzeigen je Scraping-Lauf höchstens? | `scraping.limit_anzeigen_je_lauf` | nein | geplant #217 |
| Kostendeckel je Lauf und je Monat in USD | `scraping.kostendeckel_usd_je_lauf`, `…_je_monat` | nein | geplant #217 |
| Start von Hand, täglich oder wöchentlich? | `scraping.zeitplan` | ja | nur von Hand |

Harte Ausschlüsse (zum Beispiel Rechtsanwälte, Notare) und die Sperrliste gelten für jede Kampagne und sind nicht abwählbar. `scraping.aktiv` ist beim Import immer `false`.

## 5. Leitfaden (`leitfaeden`, mindestens einer)

| Frage | Feld | Pflicht |
| --- | --- | --- |
| Name des Leitfadens | `name` | ja |
| Gilt er nur für ein Portal? Leer = für alle | `portal` | nein |
| Ziel des Gesprächs | `ziel` | ja |
| Anlass des Anrufs, als Einstiegssatz | `einstieg` | ja |
| Welche Fragen stellt die Agentin? | `fragen` | ja |
| Nutzen für den Kunden in einem Satz | `positionierung` | ja |
| Typische Einwände und die Antworten | `einwaende` | ja |
| Was darf sie nie sagen? | `verboten` | ja |
| Darf die Aktion genannt werden, oder nie als Einstieg? | `rabatt_modus` | ja |

`rabatt_modus`: `nie_als_einstieg` ist der Standard. `aktion_darf_genannt_werden` erlaubt, eine gültige Aktion schon beim Einstieg zu nennen (Entscheidung Denis, 2026-12-22, #229); ohne gültige Aktion ändert er nichts.

Heute: sieben feste Strategien im Code. Als Daten geplant in #210 und #211. Den Wortlaut gibt Denis frei.

## 6. Rückruf (`inbound`)

| Frage | Feld | Pflicht |
| --- | --- | --- |
| Worauf bezieht sich die Agentin, wenn der Kunde zurückruft? | `bezug` | nein |
| Besondere Hinweise für Rückrufe | `hinweise` | nein |

Umgesetzt in #214 (Quelltext): Felder `Kampagnen.Inbound-Bezug` und `Kampagnen.Inbound-Hinweise`.

## 7. Aktionen und Rabatte (`aktionen`, beliebig viele)

| Frage | Feld | Pflicht |
| --- | --- | --- |
| Name der Aktion, zum Beispiel „Weihnachtsrabatt“ | `name` | ja |
| Was darf die Agentin dazu sagen? | `info_fuer_agentin` | ja |
| Wie viel Prozent? | `prozent` | nein, bis entschieden |
| Rabatt bis zu diesem Wert oder fester Aktionsrabatt? | `art` | ja |
| Gültig von, gültig bis | `gueltig_von`, `gueltig_bis` | ja |
| Gilt für: ganze Kampagne, ein Portal, eine Kanal-Art, einen Kanal oder ein einzelnes Angebot | `gilt_fuer` | ja |

Heute (Quelltext, #460): Kanal-Angebote gibt es zum Verkaufspreis aus Airtable. Der erlaubte Rabatt ist der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`; fehlt einer, gibt es keinen. Wie viel Rabatt erlaubt ist, steht nur in Airtable (#229).

## 8. Anrufregeln (`anrufregeln`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Wie viel Prozent der Leitungen bekommt die Kampagne? | `anteil_leitungen_prozent` | nein | geplant #212 |
| Höchstens wie viele Anrufe am Tag? | `tageslimit_anrufe` | nein | geplant #212 |
| Andere Anrufzeiten als Mo bis Fr, 09:00 bis 17:00 Uhr? | `abweichende_anrufzeiten` | nein | für alle gleich (`Config`) |

Die Regel für Nichterreichen (ADR-0016) und „nicht mehr anrufen“ gelten für jede Kampagne.

## 9. Mails (`mails`)

| Frage | Feld | Pflicht | Heute |
| --- | --- | --- | --- |
| Braucht die Kampagne eigene Mail-Texte? | `eigene_vorlagen` | ja | Quelltext #231 (noch nicht in n8n; Feld `Mail-Vorlagen.Kampagne` noch nicht angelegt). Die Texte schreibt Denis |
| Andere Abstände für Nachfass-Mails als 2, 4, 7 Tage? | `follow_up_abstand_tage` | nein | für alle gleich (`Config.fu_abstand_tage`); je Kampagne im Quelltext #231 (noch nicht in n8n; Feld `Kampagnen.Follow-up Abstände Tage` noch nicht angelegt). Genau drei Zahlen mit Komma, aufsteigend, zum Beispiel `3,6,10` |

## 10. Test und Freigabe (`tests`)

| Frage | Feld | Pflicht |
| --- | --- | --- |
| Wen spielt der Tester beim Anruf, und was will er? | `szenario_outbound` | ja |
| Wie läuft der Rückruf im Test? | `szenario_inbound` | ja |
| Wer gibt die Kampagne frei? | `freigabe_durch` | ja |

Regeln und Szenarien in #224, Testläufe je Kampagne wie in #225.

## 11. Erfolg (`erfolg`)

| Frage | Feld | Pflicht |
| --- | --- | --- |
| Woran wird die Kampagne gemessen? | `kennzahlen` | ja |
| Welches Ziel? | `ziel` | nein |
| Monatsbudget in EUR | `budget_eur_je_monat` | nein |

## 12. Offene Punkte (`offene_punkte`)

Alles, was beim Ausfüllen nicht beantwortet werden konnte. Eine Kampagne mit offenen Punkten bleibt „Entwurf“.
