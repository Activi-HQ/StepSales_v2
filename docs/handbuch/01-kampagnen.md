# 01 Kampagnen

- **Stand:** 2026-12-25, `main` `73c453f`. An diesem Tag nachgeprüft: Status, Test, Start, Pause, Leitfaden und Aktion (Schritte 3 bis 7). Der Rest ist vom 2026-12-10.
- **Belege:** [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) (wo man klickt), [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md) (was danach passiert), [`airtable/schema.md`](../../airtable/schema.md) (Abschnitt „Kampagnen“), [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts) (Prüfungen beim Wählen). Technik dazu: [06 Kampagnen](../technik/06-kampagnen.md).

> **Wichtig:** Der Dispatcher mit den Kampagnen-Regeln ist seit dem 2026-12-23 in n8n aktiv. **Gewählt wird trotzdem niemand, solange der Wählbetrieb aus ist** (`Config.dial_enabled` = `false`, gelesen am 2026-12-24); auch die Agents laufen noch im Web-Test. Die Schritte 3 bis 7 wirken auf Anrufe deshalb erst mit eingeschaltetem Wählbetrieb. Ihre Regeln sind am 2026-12-25 am Quelltext geprüft, der so in n8n läuft; mit einem echten Anruf ausprobiert sind sie nicht (#180).

Gearbeitet wird im Airtable-Interface **„Kampagnen-Verwaltung“** der Base StepSales. Es hat fünf Seiten: Kampagnen, Leitfäden, Lead-Regeln, Aktionen, Leads ([`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md), „Seiten“). Das Interface sperrt falsche Eingaben nicht. Das Feld `Prüfhinweis` zeigt bei Kampagnen, Aktionen und Lead-Regeln, was fehlt (seit 2026-12-24); leer = in Ordnung.

## Überblick: Lebenslauf einer Kampagne

```
Entwurf ──► Test ──► Aktiv ◄──► Pausiert
                        │
                        └──► Beendet
```

| Status | Was passiert |
| --- | --- |
| `Entwurf` | nichts. Kein Workflow liest die Kampagne |
| `Test` | nur Leads mit Häkchen `Testdaten` werden gewählt |
| `Aktiv` | die Leads der Kampagne werden gewählt, wenn alle Bedingungen stimmen (Schritt 4) |
| `Pausiert`, `Beendet` | keine neuen Anrufe. Für das System sind beide gleich; der Unterschied ist nur eine Auskunft für Menschen |

Ein Status ändert sich **nie von selbst**, auch nicht nach dem Enddatum. Quelle: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 1.2.

## 1. Kampagne vorbereiten

Vor dem Anlegen alle Angaben sammeln. Dafür gibt es die Checkliste [`docs/kampagnen/AUFNAHME.md`](../kampagnen/AUFNAHME.md) mit zwölf Fragegruppen. Einfacher geht es mit dem Skill **„stepsales-neue-kampagne“** in Claude: Er fragt alles ab und erzeugt eine Datei mit den Antworten und den offenen Punkten ([`docs/kampagnen/README.md`](../kampagnen/README.md)).

- Der Skill legt nichts in Airtable an. Die Datei lädt man in Voice Control hoch: Seite „Kampagnen“, Karte „Kampagne aus Datei anlegen“ (#245, seit 2026-12-25): „Prüfen“, Vorschau ansehen, „Entwurf anlegen“. Immer nur eine Person importiert. Die Rechtsgrundlage trägt danach ein Mensch in Airtable ein. Von Hand geht es weiterhin, wie unten.
- Preise, Rabatte, Rechtsgrundlage und Wortlaut des Leitfadens kommen nur von Denis. Fehlt etwas, bleibt die Kampagne `Entwurf`.

## 2. Kampagne anlegen

1. Interface „Kampagnen-Verwaltung“ → Seite **Kampagnen**.
2. In der Spalte **„Entwurf“** auf **„+“**.
3. Ausfüllen:

| Feld | Pflicht | Was eintragen |
| --- | --- | --- |
| Kampagne | ja | Name, höchstens 120 Zeichen |
| Kampagnen-ID | ja | nur Großbuchstaben, Ziffern und `_`, 3 bis 40 Zeichen, z. B. `K3_FRUEHJAHR`. Wird nie mehr geändert |
| Produkt | ja | was verkauft wird, zwei Sätze, höchstens 600 Zeichen, **ohne Preise** |
| Ziel | empfohlen | ein Satz, höchstens 600 Zeichen |
| Start | ja | erster Tag, an dem gewählt werden darf |
| Ende | nein | letzter Tag; leer = offen. Nicht vor dem Start |
| Rechtsgrundlage | ja | Auswahl; ohne sie wird nie gewählt. Ein neuer Wert braucht eine Entscheidung von Denis |
| Priorität | empfohlen | 1 = zuerst. Entscheidet, in welche Kampagne ein Lead kommt, der zu mehreren passt |
| Anteil Leitungen % | nein | 0 bis 100. Leer = keine eigene Grenze, `0` = keine Leitung |
| Tageslimit Anrufe | nein | Höchstzahl Wählversuche je Tag. Leer = keine Grenze, `0` = kein Anruf |
| Inbound-Bezug, Inbound-Hinweise | nein | worauf sich die Agentin bei einem Rückruf des Kunden bezieht |
| Verantwortlich, Notiz | nein | frei |

4. Danach auf den Seiten **Leitfäden** und **Lead-Regeln** je einen Datensatz anlegen und mit der Kampagne verknüpfen (Schritt 6 und 8).

**Ergebnis:** Die Karte steht in der Spalte „Entwurf“, das Feld `Läuft gerade` zeigt „nein“. Es passiert nichts.

**Achtung:** Eine Lead-Regel mit `Aktiv` und `Scraping aktiv` wird beim Abruf von Anzeigen auch für eine Kampagne im `Entwurf` verwendet. Beim Anlegen `Scraping aktiv` aus lassen, bis der Abruf gewollt ist ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 3.1).

## 3. Kampagne testen

Der Test braucht echte Technik und deshalb Freigaben. Wer was darf: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 3.

1. Karte in die Spalte **„Test“** ziehen.
2. Leitfaden der Kampagne auf `Status` = `Test` oder `Aktiv`.
3. Einen Test-Lead vorbereiten: `Testdaten` = an, `Kampagne` verknüpft, `Wählbar` = an, interne Testnummer.
4. `Config.test_mode` bleibt `true`. Dann kommen nur Test-Leads dran.
5. Technik (Dispatcher in n8n, Agent mit Telefon) und das Einschalten des Wählbetriebs nur nach „bestätige“ von Denis. Danach Wählbetrieb wieder aus.

**Ergebnis:** In der Tabelle `Anrufe` steht eine neue Zeile mit dieser Kampagne und der Version des Leitfadens unter `Prompt-Version`. In Voice Control steht die Kampagne als „Läuft im Test“.

Der Web-Test im Browser nimmt **nicht** den Leitfaden aus Airtable, sondern einen Entwurf im Code ([`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“).

## 4. Kampagne starten

**Braucht „bestätige“ von Denis:** Danach gehen echte Anrufe raus.

Vorher prüfen ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 3.3):

- [ ] Tests aus Schritt 3 gelaufen und in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) eingetragen.
- [ ] Mindestens ein Leitfaden der Kampagne mit `Status` = `Aktiv` (ein Leitfaden im `Test` zählt für echte Leads nicht).
- [ ] `Start` erreicht, `Rechtsgrundlage`, `Produkt`, `Kampagnen-ID` gesetzt.
- [ ] Die Leads haben die Kampagne. Das macht der n8n-Lauf „Leads aus Firmen“; er wird von Hand gestartet und braucht ein eigenes „bestätige“.
- [ ] Kill-Switch, Testbetrieb, Anrufzeiten sind gewollt offen ([`kill-switch.md`](../runbooks/kill-switch.md)).

Dann die Karte in die Spalte **„Aktiv“** ziehen.

**Ergebnis:** Nach dem nächsten Dispatcher-Lauf in der Anrufzeit stehen in `Anrufe` neue Zeilen mit dieser Kampagne. In Voice Control (Seite Kampagnen) steht „Läuft“.

**Kommt kein Anruf?** Der Reihe nach prüfen: Status, Start und Ende, Rechtsgrundlage, gültiger aktiver Leitfaden, Tageslimit und Anteil Leitungen nicht erreicht, Leads mit Kampagne und `Wählbar` = an, Kill-Switch. Ein Leitfaden mit ungültigem Feld wird **still übergangen**; seit dem 2026-12-14 meldet der Tagesbericht eine laufende Kampagne ohne gültigen aktiven Leitfaden als „Leitfaden fehlt“ ([03](03-alerts-und-tagesbericht.md)). Siehe [05 Fehlerfälle](05-fehlerfaelle.md).

## 5. Pausieren, fortsetzen, beenden

| Was | Wo | Wirkung |
| --- | --- | --- |
| Pausieren | Interface: Karte nach „Pausiert“ ziehen. Oder Voice Control, Karte „Steuerung“, Knopf **„Pausieren“** (Kapitel [02](02-voice-control.md)) | ab dem nächsten Dispatcher-Lauf keine neuen Anrufe dieser Kampagne |
| Fortsetzen | Karte nach „Aktiv“, oder Knopf **„Fortsetzen“** | wie Starten; braucht „bestätige“ |
| Beenden | Karte nach „Beendet“, oder `Ende` setzen | wie Pausieren |

Was beim Pausieren und Beenden **weiterläuft** ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 1.3):

- laufende Gespräche;
- Follow-up-Mails zu verschickten Angeboten;
- Rabatte aus Aktionen der Kampagne, auch bei Rückrufen.

Anzeigen für ihre Lead-Regeln ruft der TheirStack-Abruf bei `Pausiert` und `Beendet` nicht ab (#217, in n8n seit dem 2026-12-24; der Abruf selbst ist noch aus).

Vereinbarte Rückrufe und Zweittermine der Kampagne werden während der Pause **nicht** gewählt. Ist der „Ergebnisabgleich“ eingeschaltet, setzt er einen Zweittermin 45 Minuten nach Beginn auf `rescheduled` und sperrt den Lead (`Wählbar` = aus, Fehlernotiz). Heute ist er aus, dann bleibt ein verpasster Termin einfach liegen (#180). Vor dem Pausieren deshalb offene Rückrufe und Zweittermine ansehen; nach dem Fortsetzen gesperrte Leads prüfen ([04](04-leads-rueckrufe-dnc.md)).

Beim **Beenden** zusätzlich von Hand, weil es kein Workflow tut:

1. `Status` auf `Beendet`, auch wenn `Ende` schon vorbei ist.
2. Aktionen der Kampagne: `Aktiv` aus.
3. Lead-Regeln der Kampagne: `Scraping aktiv` aus.
4. Offene Rückrufe und Zweittermine klären.

Was mit Leads, Angeboten und Follow-ups einer beendeten Kampagne geschehen soll, ist **nicht entschieden** ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 5, Fragen 2 bis 6).

## 6. Leitfaden pflegen

Den Wortlaut bestimmt und gibt **Denis** frei. Eine Änderung am Leitfaden gilt als Änderung am Prompt: Test nach [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md) und Eintrag in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md).

**Neuen Leitfaden anlegen:** Seite **Leitfäden** → „+“.

| Feld | Regel, sonst wird der Leitfaden still übergangen |
| --- | --- |
| Leitfaden (Name) | Pflicht, höchstens 120 Zeichen |
| Kampagne | genau eine |
| Einsatz | `standard` gilt, wenn kein anderer passt. Ohne Leitfaden für `standard` werden Leads, für deren Einsatz es keinen eigenen Leitfaden gibt, nicht gewählt |
| Ziel, Einstieg, Positionierung | Pflicht, je höchstens 600 Zeichen |
| Fragen, Verboten | je Zeile ein Eintrag, höchstens 8 Zeilen, je Zeile höchstens 300 Zeichen |
| Einwände | wie Fragen; jede Zeile `Einwand => Antwort` |
| Rabatt-Modus | leer oder `nie_als_einstieg` = Standard. `aktion_darf_genannt_werden` = die Agentin darf eine gerade gültige Aktion schon beim Einstieg nennen (#229). Agent und Workflows kennen den zweiten Wert seit dem 2026-12-22 |
| Version | Pflicht, nur Buchstaben, Ziffern, `.`, `_`, `-`, z. B. `2026-12-10.1` |
| Status | `Entwurf`, `Test`, `Aktiv`, `Archiv`. Nur `Aktiv` geht an echte Kunden |
| Freigegeben am, Freigegeben von | nach der Freigabe durch Denis; `Freigegeben am` reicht als Nachweis |

Belege: `dispatcher.ts`, `guideOk` und `pickGuide`; Einzelheiten [06 Kampagnen](../technik/06-kampagnen.md), Abschnitt 3.

**Leitfaden ändern: nie den aktiven überschreiben.** Jede Änderung an einem aktiven Leitfaden geht ohne Test an echte Kunden. So geht es richtig ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 3.8):

1. Neuen Datensatz anlegen: gleiche Kampagne, gleicher Einsatz, **höhere Version**, Status `Test`.
2. Testen wie in Schritt 3. Test-Leads bekommen die neue Fassung, echte Leads weiter die alte.
3. Nach Freigabe durch Denis: neuen Leitfaden auf `Aktiv` und Freigabe-Felder füllen, den alten auf `Archiv`.

**Ergebnis:** In `Anrufe` zeigt `Prompt-Version` bei neuen Anrufen die neue Version (vor dem „+“; dahinter steht die Kennung der Kampagnentexte, #224). Zeigt sie weiter die alte, ist die neue ungültig (Tabelle oben prüfen) oder ihre Version ist nicht höher: Bei mehreren gültigen Leitfäden gewinnt die höchste Version.

Ein laufendes Gespräch behält immer den Leitfaden, mit dem es begonnen hat.

## 7. Aktion (Rabatt) pflegen

> **Wie viel Rabatt erlaubt ist, steht nur in Airtable.** Je Kanal gilt der kleinere Wert aus `Prozent` hier und `Max Rabatt %` beim Kanal; fehlt einer, gibt es keinen Rabatt (#460). Prozent und Zeitraum kommen von Denis.

**Anlegen:** Seite **Aktionen** (Kalender) → Tag anklicken oder „+“.

| Feld | Was eintragen |
| --- | --- |
| Aktion | Name, z. B. „Weihnachtsaktion“ |
| Kampagne | genau eine |
| Aktiv | an |
| Prozent | ganze Zahl, `10` = 10 %. Leer = kein Rabatt. Liegt der Wert über `Max Rabatt %` des Kanals, gilt der Wert des Kanals |
| Art | `verhandlungsrabatt_bis` oder `fester_aktionsrabatt`. Beide wirken heute gleich: `Prozent` ist die Obergrenze, die Agentin zieht nichts von selbst ab (#460) |
| Gültig von, Gültig bis | Zeitraum; Ende nicht vor Anfang. Ein Angebot gilt höchstens bis „Gültig bis“ |
| Gilt für | `kampagne`, `portal`, `kanal_art` oder `kanal`; dazu das passende Feld (`Portal`, `Kanal-Art`, `Kanäle`). Passen mehrere, zählt nur die speziellste: Kanal vor Kanal-Art vor Portal vor Kampagne. `angebot` nicht wählen, es wirkt nicht (#460) |
| Info für die Agentin | was die Agentin sagen darf, **ohne Preise**, höchstens 600 Zeichen. Kommt nur bei `kampagne` und `portal` bei ihr an |
| Priorität | 1 = zuerst, bei mehreren Aktionen gleicher Ebene |

Belege: [`airtable/schema.md`](../../airtable/schema.md), Tabelle `Aktionen`; [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 3.7.

**Ergebnis:** Ab dem nächsten Anruf darf die Agentin Leads dieser Kampagne bis zu diesem Rabatt geben. In Voice Control (Seite Kampagnen) steht die Aktion mit „gilt heute“.

**Beenden:** `Aktiv` aus. Wirkt ab dem nächsten Angebot, auch in laufenden Gesprächen. Schon verschickte Angebote bleiben.

## 8. Lead-Regeln und Scraping-Limit setzen

Eine Lead-Regel bestimmt, welche Firmen in die Kampagne kommen und wie Anzeigen gesucht werden. Seite **Lead-Regeln** → „+“ oder bestehende Regel öffnen.

| Feld | Bedeutung | Wirkt heute? |
| --- | --- | --- |
| Regel, Kampagne | Name, genau eine Kampagne | – |
| Aktiv | nur aktive Regeln zählen | ja (TheirStack-Abruf) |
| Lieferant | `theirstack` oder `apify`; leer = `apify`. Der TheirStack-Abruf nimmt nur Regeln mit `theirstack` | ja (TheirStack-Abruf) |
| Quellen | `indeed`, `stepstone`, `stellenanzeigen` | ja (TheirStack-Abruf) |
| Suchbegriffe | ein Begriff je Zeile | ja (TheirStack-Abruf) |
| Anzeige Alter von / bis Tage | Alter der Anzeige. Wer „von“ setzt, setzt auch „bis“ (#216) | ja, bei der Zuordnung neuer Leads zur Kampagne (Lauf „Leads aus Firmen“, von Hand) |
| Firmengröße von / bis, Max Anzeigen je Firma, Zusätzliche Ausschlüsse | Filter für Firmen | ja, wie die Zeile darüber |
| **Scraping aktiv** | aus = für diese Regel wird nichts abgerufen | ja |
| **Limit Anzeigen je Lauf** | Obergrenze je Abruf | ja (TheirStack-Abruf) |
| Kostendeckel USD je Lauf / je Monat | Kostendeckel | ja (TheirStack-Abruf, in n8n seit dem 2026-12-24, #217). Ein erreichtes Limit meldet der Alert (#223) |
| Zeitplan | `manuell`, `taeglich`, `woechentlich` | **nein**: Abgerufen wird heute nur von Hand |

Belege: [`airtable/schema.md`](../../airtable/schema.md), Tabelle `Lead-Regeln`; [`theirstack-core.js`](../../n8n/workflows/src/lib/theirstack-core.js) liest `Aktiv`, `Scraping aktiv`, `Lieferant`, `Limit Anzeigen je Lauf`, `Kostendeckel USD je Lauf`, `Kostendeckel USD je Monat`, `Suchbegriffe`, `Quellen` und den Zeitplan; ein erreichtes Limit meldet [`alert.ts`](../../n8n/workflows/src/alert.ts) (#223); [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Töpfe und Budget für den TheirStack-Abruf“; Zuordnung: dort „Kampagne am Lead“, Nachtrag 15:37 Uhr (in n8n seit 2026-12-10, nur für Kampagnen im Status `Aktiv` oder `Test`). Was für alle Kampagnen gleich bleibt (Sperrliste, DNC, harte Ausschlüsse): `schema.md`, Einleitung zu `Lead-Regeln`.

**„Scraping aktiv“ startet nichts.** Der Abruf bei TheirStack läuft nur von Hand in n8n, zuerst im Modus „nur zählen“, und kostet Credits. Starten nur nach „bestätige“. Ein- und ausschalten geht auch in Voice Control (Kapitel [02](02-voice-control.md)).

Neue Vorschläge für Suchbegriffe annehmen: [`suchbegriffe-vorschlaege.md`](../runbooks/suchbegriffe-vorschlaege.md) (Workflow in n8n seit dem 2026-12-10 angelegt, inaktiv; Stand 2026-12-14).

## Notfall

Falscher Leitfaden oder falscher Rabatt ist live: [03 Alerts und Tagesbericht](03-alerts-und-tagesbericht.md), „Not-Stopp“, und [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 4.
