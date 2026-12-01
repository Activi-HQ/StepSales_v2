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

## Konsequenzen

- Bis zu 12 statt 5 Versuche je Lead. Mehr Erreichte, aber mehr Anrufe je Lead und höheres Risiko, dass sich Angerufene belästigt fühlen.
- Die 20-Stunden-Sperre je Telefonnummer im Dispatcher verhindert heute einen zweiten Versuch am selben Tag und muss angepasst werden, ohne die Sperre gegen Doppelwahl über mehrere Leads zu verlieren.
- Neuer Lead-Zustand „inaktiv“ (#61); der Dispatcher darf ihn nicht wählen.
- Vor dem Umbau wird der Quelltext der Agent-Tools mit der Version in n8n abgeglichen (#58).
- Die Erreichquote je Versuch wird gemessen (Dashboard, [ADR-0019](0019-monitoring-dashboard-und-alerts.md)), damit die Grenze später mit Daten überprüft werden kann.

Noch nicht entschieden (in #58 zu klären, nichts davon erfinden):

- Abstand zwischen den zwei Versuchen eines Tages
- welche zwei Wochentage, fest oder wechselnd
- ob ein inaktiver Lead bei einer neuen Stellenanzeige derselben Firma wieder anrufbar wird (#73)

## Verworfene Alternativen

- **Bisherige Regel beibehalten** (5 Versuche, eine Welle, 7 Tage Pause): vom Owner durch die neue Regel ersetzt.
- **Erst messen, dann Grenze festlegen** (Vorschlag Claude: Erreichquote je Versuch im Test erheben und die Obergrenze danach setzen): vom Owner verworfen; die Regel wird wie oben gebaut.
