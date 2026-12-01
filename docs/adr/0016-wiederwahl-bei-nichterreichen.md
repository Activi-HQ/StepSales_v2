# ADR-0016: Wiederwahl bei Nichterreichen (No-Answer-Regel)

- **Status:** Akzeptiert (Entscheidung Denis im Chat 2026-12-01; Bestätigung durch Merge von #74)
- **Datum:** 2026-12-01
- **Issue:** #58 (Umsetzung), #61 (Status „inaktiv“)

## Kontext

Leads, die nicht abheben oder bei denen die Mailbox anspringt, gehen zurück in die Warteliste. Offen war, wie oft und in welchem Rhythmus erneut gewählt wird und wann Schluss ist.

Ist-Stand am 2026-12-01 (in n8n gelesen, Workflow „StepSales – Agent-Tools“, gespeicherte Version vom 2026-11-26):

- ein Versuch je Anruftag, nächster Versuch am nächsten Anruftag im nächsten Zeitfenster (`Config.retry_slots`, Standard `09:00-11:30,13:00-15:00,15:00-16:45`)
- eine Welle aus 3 Versuchen (`retry_wave_size`), danach 7 Tage Pause (`retry_wave_pause_days`), danach alle 2 Anruftage (`retry_wave2_gap_days`)
- Obergrenze `max_attempts`, Standard 5; danach `Wählbar` aus mit Fehlernotiz
- der Dispatcher sperrt dieselbe Telefonnummer 20 Stunden nach dem letzten Versuch

Der Quelltext `n8n/workflows/src/agent-tools.ts` enthält diese Wellen-Logik am Commit `7533c26` nicht (kein `retry_wave`, kein `Slot`, `max_attempts` Standard 3). Repo und n8n weichen hier ab.

## Entscheidung

1. Höchstens **2 Versuche pro Tag**.
2. An **2 Tagen pro Woche**, also höchstens 4 Versuche pro Woche. Danach Pause bis zur nächsten Woche.
3. In der Folgewoche eine **andere Tageszeit** als in der Vorwoche (Vormittag und Nachmittag wechseln).
4. Laufzeit **3 Wochen**, also höchstens 12 Versuche. Danach wird der Lead **inaktiv** gesetzt und nicht mehr angerufen.
5. Rückrufe und Zweittermine sind davon nicht betroffen; sie behalten ihre eigene Planung und Priorität.
6. Alle Werte stehen in der Airtable-Tabelle `Config` und sind ohne Deploy änderbar.

Ergänzt und freigegeben vom Owner am 2026-12-01, 21:02 CET (Kommentare in #58):

7. **Tag 1** ist der Tag der Freigabe; gezählt wird der Tag des ersten Wählversuchs, weil es am Lead kein Freigabedatum gibt. **Tag 2** ist der übernächste Werktag.
8. Die „Woche“ ist ein **7-Tage-Zyklus ab Tag 1**, keine Kalenderwoche. Drei Zyklen.
9. Die zwei Versuche eines Tages liegen in **verschiedenen Zeitfenstern** aus `Config.retry_slots`; die Fenster wechseln je Zyklus:

| Zyklus | Versuch 1 | Versuch 2 |
| --- | --- | --- |
| 1 | 09:00–11:30 | 13:00–15:00 |
| 2 | 13:00–15:00 | 15:00–16:45 |
| 3 | 09:00–11:30 | 15:00–16:45 |

Umsetzung (Entwurf von Claude, über `Config` änderbar): `retry_cycles` 3, `retry_cycle_days` 7, `retry_day_gap_workdays` 2, `retry_cycle_windows` `0+1,1+2,0+2`, Mindestabstand zwischen den zwei Versuchen eines Tages `retry_min_gap_minutes` 90. Passt der zweite Versuch nicht mehr ins Fenster, folgt er am nächsten Anruftag im selben Fenster. Verzögert sich ein Versuch, verschieben sich die folgenden Tage mit. Der Lead-Zustand heißt `inactive` und wird nur gesetzt, wenn der Lead noch `new` oder `reached` ist; weiter fortgeschrittene Leads behalten ihren Status und werden nur gesperrt.

## Konsequenzen

- Bis zu 12 statt 5 Versuche je Lead. Mehr Erreichte, aber mehr Anrufe je Lead und höheres Risiko, dass sich Angerufene belästigt fühlen.
- Die 20-Stunden-Sperre je Telefonnummer im Dispatcher gilt nur zwischen verschiedenen Leads mit derselben Nummer. Ein zweiter Versuch am selben Tag für denselben Lead ist damit möglich; der Dispatcher bleibt hier unverändert. (Korrektur vom 2026-12-01: Die erste Fassung dieses ADR behauptete, die Sperre verhindere das.)
- Neuer Lead-Zustand `inactive` (#58). Der Dispatcher wählt ihn nicht, weil `Wählbar` aus ist und `Versuche` die Obergrenze erreicht hat.
- Vor dem Umbau wird der Quelltext der Agent-Tools mit der Version in n8n abgeglichen (#58).
- Die Erreichquote je Versuch wird gemessen (Dashboard, [ADR-0019](0019-monitoring-dashboard-und-alerts.md)), damit die Grenze später mit Daten überprüft werden kann.

Noch nicht entschieden:

- ob ein inaktiver Lead bei einer neuen Stellenanzeige derselben Firma wieder anrufbar wird (#73)

## Verworfene Alternativen

- **Bisherige Regel beibehalten** (5 Versuche, eine Welle, 7 Tage Pause): vom Owner durch die neue Regel ersetzt.
- **Erst messen, dann Grenze festlegen** (Vorschlag Claude: Erreichquote je Versuch im Test erheben und die Obergrenze danach setzen): vom Owner verworfen; die Regel wird wie oben gebaut.
