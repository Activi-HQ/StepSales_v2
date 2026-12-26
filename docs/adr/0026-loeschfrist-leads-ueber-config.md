# ADR-0026: Löschfrist für Leads ohne Kauf über Config

- **Status:** Angenommen (Frist 6 Monate ab letztem Kontakt, Entscheidung Denis 2026-12-16; eingeschaltet 2026-12-17, 19:13 Uhr nach Freigabe Denis im Chat, #466). Vorher: Vorgeschlagen (Entwurf für Denis, #154). Die Frist selbst entscheidet Denis; dieser ADR legt nur fest, **wo** sie eingestellt wird und was beim Ablauf passiert.
- **Datum:** 2026-12-08

## Kontext

ADR-0015 (D5) verlangt eine Löschfrist für Leads, die nicht kaufen (Vorschlag 6 Monate). Heute wird nichts gelöscht. Offen sind in #154: Frist, Startpunkt, was „löschen“ heißt, Verhältnis zu #153, Zeitpunkt. Adel (2026-12-08): Die Werte gehören in Airtable `Config`, damit Denis sie selbst ändern kann.

## Entscheidung (Vorschlag)

1. **Drei Schlüssel in `Config`**, alle ohne Code änderbar:
   - `loeschfrist_nicht_kunde_monate`: ganze Zahl 1–120. Fehlt der Wert oder ist er ungültig, gilt **60** (5 Jahre, derselbe Platzhalter wie #153).
   - `loeschfrist_nicht_kunde_ab`: `letzter_kontakt` (Standard; späterer Wert aus `Erstellt am` und `Letzter Versuch`) oder `import` (`Erstellt am`).
   - `loeschung_aktiv`: nur der Wert `true` ändert Daten. Sonst Probelauf: zählen und eine Zeile ins Fehler-Log.
2. **„Löschen“ heißt Personendaten leeren, nicht den Datensatz löschen:** `Ansprechpartner`, `Rolle`, `E-Mail`, `Telefon`, `Notizen Team`, Rechnungsanschrift; `Wählbar` aus. Die Firma und die Anrufstatistik bleiben.
3. **DNC überlebt:** Bei `DNC` oder Status `dnc` bleibt `Telefon` stehen, sonst würde die Firma beim nächsten Import wieder angerufen (Hinweis in #154).
4. **Nie betroffen:** Leads mit Zahlung oder Status `verbally_closed`, `payment_pending`, `paid`, `onboarding_pending`, `fulfilled` (dort gelten Aufbewahrungsfristen nach HGB/AO, nicht diese Frist); Leads mit laufender Reservierung.
5. **Workflow** „StepSales – Löschfrist Leads“ (`n8n/workflows/src/loeschfrist.ts`), nachts 03:15. Jeder Lauf schreibt eine Zeile ins Fehler-Log (Stufe `info`), auch im Probelauf.
6. **Abgrenzung:** Anzeigentext und Kontakt in `Stellenanzeigen` regelt #153 mit eigenen Fristen. Die Information nach Art. 14 DSGVO regelt #155.
   - Nachtrag 2026-12-10 (#257, ADR-0030): `Stellenanzeigen.TheirStack Datensatz` und `Stellenanzeigen.Hiring-Team (TheirStack)` werden mit dem Lead geleert, an dem die Anzeige hängt, zuerst die Anzeige, dann der Lead. Anzeigen ohne Lead bleiben bei #153; der Lauf zählt sie.
   - Nachtrag 2026-12-10, 16:24 Uhr (Europe/Sarajevo), Entscheidung von Denis im Chat, eingetragen in #257: Der Lauf liest den Inhalt dieser zwei Felder nicht nach n8n. Er fragt Airtable nur, welche Anzeigen gefüllt sind (Filter in Airtable), und holt von ihnen `id` und `Leads`. Grund: Wer Personendaten löscht, soll sie dabei nicht in die Ausführungsdaten von n8n kopieren. Unverändert bleibt die zweite Entscheidung vom selben Zeitpunkt: Eine Anzeige behält ihre TheirStack-Daten, solange einer ihrer Leads nicht geleert wird. Formel, Belege, Annahmen und was weiter in den Ausführungsdaten steht: `n8n/workflows/CHRONIK.md`, Abschnitt „Löschfrist erfasst die TheirStack-Felder“.
   - Nachtrag 2026-12-14 (#257, Fehlerbehebung, keine neue Entscheidung): „Find leads“ liest alle Leads ohne Zahlung, auch schon geleerte. Vorher stand ein Lead, den ein früherer Lauf geleert hatte, nicht mehr im Lauf und war von einem Kunden nicht zu unterscheiden; eine Anzeige mit zwei Leads, deren Fristen in verschiedenen Nächten ablaufen, hätte ihre TheirStack-Daten deshalb für immer behalten. Jetzt gilt: Die Anzeige wird geleert, wenn jeder Lead daran in diesem Lauf geleert wird oder schon geleert ist und seine Frist abgelaufen ist. Die Entscheidung zum Kunden-Lead (Anzeige bleibt) ist unverändert.
7. **Nachtrag 2026-12-22 (#629), Entscheidung von Denis im Chat, 15:16 Uhr** („ja“ auf den Vorschlag „Mit dem Neuanlauf beginnt die Löschfrist neu“): Startet eine neue Anzeige einen Lead neu (Wiederansprache, #501), zählt die Frist ab `Leads.Neuanlauf am`, wenn dieser Zeitpunkt später liegt als der Startpunkt nach Punkt 1; das gilt für beide Werte von `loeschfrist_nicht_kunde_ab`. Folge: Kontaktdaten einer Firma, die immer wieder neue Anzeigen schaltet, bleiben länger als 6 Monate nach dem letzten Anruf gespeichert. Datenschutzrechtlich nicht geprüft. Nur Quelltext; das Feld ist in Airtable noch nicht angelegt.
8. **Nachtrag 2026-12-22 (#640, Punkt 9), Entscheidung von Denis im Chat, 18:41 Uhr:** Mit derselben Frist (6 Monate) werden auch `Anrufe.Anrufer-Nummer`, `Anrufe.Zusammenfassung` und `Follow-ups.Empfänger` geleert. Bei einem Anruf ohne Lead zählt die Frist ab dem Anruf. Datum, Dauer und Ergebnis bleiben für die Statistik, Daten von Käufern bleiben. Umsetzung (Claude): Ein Datensatz wird nur geleert, wenn er selbst älter als die Frist ist und die Frist jedes Leads daran abgelaufen ist, denn ein eingehender Anruf ändert `Letzter Versuch` am Lead nicht. Ein Follow-up ohne Lead bleibt stehen (nicht entschieden). Die Inhalte liest der Lauf nicht nach n8n. Rechtlich nicht geprüft. Live in n8n seit 2026-12-22, 20:33 Uhr (Version `f46c8e60`, Freigabe Denis im Chat, 20:31 Uhr).
9. **Nachtrag 2026-12-26 (Audit vor dem ersten Anruf), Entscheidung von Denis im Chat** („Beides schützt“): Bei `letzter_kontakt` zählt auch der jüngste Anruf des Leads (`Anrufe.Start`), also auch ein eingehender; bisher zählte nur `Letzter Versuch`, den ein eingehender Anruf nicht ändert. Ein Lead mit künftigem Termin (`Termine.Status` = `scheduled`) wird übersprungen, bei beiden Werten von `loeschfrist_nicht_kunde_ab`. Grenze: Ein Anruf ohne `Anrufer-Nummer` und ohne `Zusammenfassung` steht nicht im Lauf und verlängert die Frist nicht.

## Für Denis zu entscheiden

- Wert für `loeschfrist_nicht_kunde_monate` (ADR-0015 schlägt 6 vor). **Entschieden am 2026-12-16 (#466): 6 Monate;** in `Config` gesetzt am 2026-12-17.
- Startpunkt: letzter Kontakt oder Import. **Entschieden am 2026-12-16 (#466): letzter Kontakt** (der bestehende Wert).
- Ab wann `loeschung_aktiv=true` (vor oder nach dem Pilot). **Entschieden am 2026-12-16 (#466): vor dem Pilot;** Stand 2026-12-17 noch nicht eingeschaltet, Probelauf mit Frist 6 gelaufen (0 fällig).
- Ob die DNC-Ausnahme (Telefon bleibt) so passt. Rechtlich nicht geprüft.

## Konsequenzen

- Ohne Eintrag in Config passiert nichts außer einer Zählung. Ein Tippfehler in der Frist führt zum sicheren Platzhalter, nicht zum Löschen.
- Geleerte Daten sind weg (Airtable-Verlauf ausgenommen). Vor dem ersten echten Lauf den Probelauf im Fehler-Log lesen.
- Die drei Schlüssel und der Workflow werden erst nach „bestätige“ in Airtable und n8n angelegt.

## Verworfene Alternativen

- **Datensatz ganz löschen:** verliert die DNC-Sperre und die Verknüpfungen zu Anrufen.
- **Frist im Code:** jede Änderung bräuchte einen Pull Request; Denis soll sie selbst stellen können.
