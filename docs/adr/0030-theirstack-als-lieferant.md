# ADR-0030: TheirStack als Lieferant – Quelle bleibt das Portal

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis, Chat 2026-12-09 und 2026-12-10). Die Punkte unter „Vorschlag“ und „Offen“ sind nicht entschieden.
- **Datum:** 2026-12-10
- **Issue:** #250 (Epic), #251 (dieses ADR), Umsetzung in #252 bis #258 und #260

## Kontext

Stellenanzeigen kommen bisher aus Apify-Actors je Portal (ADR-0015). Für Kampagne 2 (Reposting, ältere Anzeigen, ADR-0028) braucht StepSales einen Bestand an Anzeigen, die schon länger online sind. TheirStack liefert Anzeigen vieler Fundorte aus einer Datenbank, mit Filtern nach Alter, Land, Beruf und Text, und rechnet je gelesener Anzeige einen Credit ab.

Ein Messlauf am 2026-12-09 (50 Anzeigen, keine Zufallsauswahl) hat gezeigt: Es gibt kein Telefonfeld, die Nummer steht nur im Anzeigentext. Die Mitarbeiterzahl fehlte bei 42 von 50 Anzeigen und war bei 3 der 8 vorhandenen deutlich zu klein. `hiring_team` war immer leer.

Stand der Quellen: `main` `2d99089`; Airtable, n8n und TheirStack gelesen vom 2026-12-09, 23:36 Uhr, bis 2026-12-10, 01:00 Uhr (Europe/Sarajevo). Wortlaut der Entscheidungen: Projekt-Dokument „StepSales – Entscheidungen von Denis“.

## Entschieden (Owner, Chat)

1. **TheirStack wird Lieferant neben Apify.** Kampagne 2 nutzt den TheirStack-Bestand (2026-12-09, 22:02 Uhr). Für den Pilot bleibt Airtable der Speicher (2026-12-09, 23:58 Uhr).
2. **Die Quelle einer Anzeige ist das Portal, auf dem sie steht.** TheirStack steht nur intern als Lieferant (`Provider`) und wird dem Kunden nie genannt. Die Agentin muss wissen, für welches Portal sie anruft (2026-12-09, 23:54 und 23:56 Uhr).
3. **Firmendaten von TheirStack werden voll genutzt:** Domain und Mitarbeiterzahl aus der TheirStack-Datenbank werden gespeichert und dienen dem Zusammenführen von Firmen und dem Aussortieren nach Größe (2026-12-09, 23:56 Uhr).
4. **Größe:** Bei der Zahl von TheirStack sortiert nur „über 249“ aus. Eine Zahl unter 10 gilt als unbekannt (2026-12-10, 00:03 Uhr).
5. **Telefon und Ansprechpartner kommen weiter nur aus dem Text der Anzeige** (2026-12-10, 00:05 Uhr). ADR-0014 F1 gilt unverändert. Eine zentrale Firmennummer von der Website und Personendaten von Dritten sind nicht gewählt.
6. **Der komplette Datensatz von TheirStack wird abgelegt,** als Datei an der Anzeige und am Lead über die Verknüpfung sichtbar, damit sich später prüfen lässt, ob ein Feld fehlt (2026-12-09, 23:57 Uhr; Ablageort 2026-12-10, 00:07 Uhr).
7. **`hiring_team` wird gespeichert,** im Datensatz und zusätzlich in einem eigenen Feld (2026-12-10, 00:06 Uhr).
8. **Fundorte werden je Kampagne zugelassen oder abgewählt.** Startwert für Kampagne 1 und 2: Indeed, StepStone und stellenanzeigen.de an, alle anderen aus (2026-12-10, 00:11 und 00:13 Uhr).
9. **Grundbestand statt Leads je Tag:** Das vorhandene Guthaben wird einmal gelesen und in Airtable eingetragen, je zur Hälfte für Kampagne 1 (Anzeigen der letzten 7 Tage) und Kampagne 2. Kampagne 2 wird auf zwei Altersfenster geteilt, 60 bis 90 Tage und 91 bis 180 Tage, um sie später zu vergleichen. Credits aus Töpfen, die nicht voll werden, gehen nur an die beiden Fenster von Kampagne 2. Am Schluss steht eine Übersicht, was wohin umgelegt wurde (2026-12-10, 00:16 bis 00:31 Uhr; Lesart bestätigt um 00:55 Uhr).
10. **Der Zugang zu TheirStack liegt in n8n als Credential `Theirstack`** (Header Auth), ohne „StepSales“ im Namen (2026-12-10, 00:51 Uhr).
11. **Die Töpfe stehen in Airtable, die Grenzen im Repo.** Welche Kampagne mit welchem Altersfenster, welchen Fundorten und welchem Limit abgerufen wird, liest der Abruf aus `Lead-Regeln` (Regeln mit `Lieferant` = `theirstack`). Fest im Quelltext und mit Tests abgesichert bleiben die Grenzen, die eine Eingabe in Airtable nicht aufheben darf: Höchstzahl Credits je Lauf, nur bekannte Portale, LinkedIn gesperrt. Die Startwerte der Regeln liegen zusätzlich als Datei im Repo (2026-12-10, 13:00 Uhr). Angelegt in Airtable am 2026-12-10 um 13:14 Uhr: Feld `Lieferant`, zwei Kampagnen im Status Entwurf, drei Regeln (`airtable/schema.md`, Abschnitt „Startdatensätze“).

## Was das an früheren Entscheidungen ändert

- **„Vorerst nur Daten aus der Anzeige“ (2026-12-05, 23:49 Uhr; ADR-0014 F1):** Punkt 3 erweitert diese Entscheidung für Firmendaten. Für den Kontakt (Punkt 5) bleibt sie bestehen.
- **„LinkedIn ausgeschlossen“ (ADR-0015, D2):** Anzeigen von LinkedIn bleiben ausgeschlossen, in der Suche und im Import. Punkt 7 ist eine Ausnahme für LinkedIn-Adressen von Personen, die TheirStack im Feld `hiring_team` mitliefert: Sie werden gespeichert, aber nie für den Anruf benutzt. Sie gehen nicht in `Ansprechpartner` und nicht an die Agentin.
- **Datenminimierung (`airtable/schema.md`, Regel 13; ADR-0023):** Mit Punkt 6 liegt je Anzeige ein vollständiger Fremddatensatz in Airtable. Die Löschregel muss ihn und das Feld für `hiring_team` mit leeren, bevor echte Daten hineinlaufen (#257).
- **Berichtigung:** `lead-core` sperrt nach dem Alter der Daten (`MAX_DATA_AGE_DAYS`, `active_recruiting`: `last_seen_at`, `fetched_at`), nicht nach dem Alter der Anzeige. Eine 60 Tage alte Anzeige, heute abgerufen, wird nicht gesperrt. Ein Projekt-Dokument vom 2026-12-09 hatte das Gegenteil behauptet.

## Vorschlag (Claude, mit dem Bau zu bestätigen)

### Abbildung

| Thema | Vorschlag | Stand |
| --- | --- | --- |
| Portal | aus `source_url` (laut TheirStack-Doku die Adresse, von der die Anzeige gelesen wurde), ersatzweise `url`. Seit #306 (Entscheidung von Denis, 2026-12-10, 21:47 Uhr): Ist der Fundort kein erlaubtes Portal (Sammelportal), die Anzeige selbst (`url`) liegt aber auf einem erlaubten, zählt sie für dieses Portal | PR #259; #306. Am Grundbestand gemessen (260 Datensätze): 257 Indeed über `source_url`, 3 StepStone über `url`. Stichprobe in Airtable (#320, 2026-12-14): 257 von 260 stimmig (Portal und gespeicherter Link gleich); bei den 3 StepStone-Anzeigen zeigt der gespeicherte Link noch auf das Sammelportal, weil sie vor #306 importiert wurden. Ob die Anzeigen auf dem Portal online stehen, ist nicht geprüft |
| Schlüssel der Anzeige | `<portal>:ts-<id>`; das `ts-` trennt TheirStack-IDs von denen eines Portal-Scrapers | PR #259 |
| Unbekannter Fundort | `source_not_permitted`; ein weiterer Fundort braucht einen Eintrag in `SOURCES`, einen Namen in `PORTAL_NAMES` und eine Strategie | PR #259 |
| Herkunft der Domain | `Firmen.Website-Domain Quelle` = `theirstack`; zählt wie `website` als Schlüssel für den Abgleich | PR #259, Auswahlwert in #252 |
| Zu viele Anzeigen | `num_jobs_last_30_days` über 9 setzt den Ausschluss `zu_viele_anzeigen`. Die Zahl zählt alle Anzeigen der Firma bei TheirStack, nicht nur die in Airtable | PR #259 |
| Personaldienstleister | `is_recruiting_agency` setzt den Ausschluss `personaldienstleister`; die Namensregel bleibt | PR #259 |
| E-Mail | TheirStack liefert kein Feld dafür. Die erste Adresse im Anzeigentext, wie das Telefon; automatische Absender und die Datenschutz-Adresse werden übersprungen (Entscheidung von Denis, 2026-12-10, 21:47 Uhr; die Liste der übersprungenen Adressen ist eine Annahme) | #306 |
| Felder in Airtable | `Stellenanzeigen.TheirStack Datensatz` (Anhang, JSON), `Stellenanzeigen.Hiring-Team (TheirStack)`, dazu je ein Nachschlagefeld in `Leads` | angelegt am 2026-12-10, 00:30 Uhr, nach „bestätige“; in `airtable/schema.md` mit #252 |
| Fundorte je Kampagne | Ankreuzliste in `Lead-Regeln` (#209); der Filter greift schon in der Suche (`url_domain_or`), damit abgewählte Fundorte nichts kosten; ein unbekannter Fundort ist aus | #252, #254 |

### Weg der Daten

- **Erst der Abruf über die Schnittstelle, der Webhook später (#258).** Ein Webhook meldet eine Anzeige, wenn TheirStack sie findet, nicht wenn sie ein Alter erreicht, und verwirft alles über dem Tageslimit. Für einen Bestand passt das nicht.
- **Lesen direkt über n8n nach Airtable (#254, #256).** Der Workflow hat einen Schalter „nur zählen“, einen Deckel je Kampagne, Fundort und Altersfenster und liefert die Übersicht aus Punkt 9.
- **Unpassende Anzeigen werden mit dem Grund für den Ausschluss gespeichert.** Jede gelesene Anzeige ist bezahlt; ohne Eintrag würde sie beim nächsten Lauf noch einmal gelesen. Nachtrag vom 2026-12-14 (#325, Quelltext, nicht in n8n): Anzeigen für Ausbildung, Praktikum, duales Studium, Werkstudenten, Trainees und Abschlussarbeiten, die am Anfang des Titels sicher zu erkennen sind, schließt schon die Suche aus (`job_title_pattern_not`). Sie werden nicht gelesen, nicht bezahlt und nicht gespeichert. Was die Suche nicht sicher erkennt, wird weiter gelesen und mit dem Grund gespeichert.
- **Leads entstehen weiter nur über „Leads aus Firmen“.** Neue Leads bleiben `Wählbar = aus`.

## Offen

- Löschfrist für den Datensatz-Anhang und `hiring_team` sowie die Information nach Art. 14 DSGVO (#257, dazu #153, #154, #155). Voraussetzung, bevor echte Daten geladen werden.
- Ob der TheirStack-Tarif erhöht wird, entscheidet Denis, sobald die ersten Leads stehen und das Guthaben verbraucht ist (2026-12-10, 00:23 Uhr).
- Ausbildung und Praktikum: entschieden am 2026-12-10, 20:17 Uhr („ausschließen“, #320); um 20:46 Uhr dazu: duales Studium, Werkstudent, Trainee und Abschlussarbeit ebenfalls, Lehrstelle, Lehrling, Umschulung, FSJ, BFD und Volontariat nicht; um 20:56 Uhr: „… möglich“ nach dem Wort schließt nicht aus, „Dualstudium“ und „Diplomarbeit“ zählen mit, Studienarbeit und Praxissemester nicht. Gebaut als Quelltext: erkannt am Titel der Anzeige, die Anzeige wird weiter gespeichert, führt aber zu keinem neuen Lead. Offen: die Wortliste (Vorschlag im PR zu #320), die Übernahme nach n8n, ob bestehende Leads aus solchen Anzeigen gesperrt werden (erst zählen) und ein Filter schon in der TheirStack-Suche (#325: als Quelltext gebaut am 2026-12-14, `theirStackTitleExclusions` in `theirstack-core`, abgeleitet aus der Wortliste von `lead-core`; Zählung vorher und nachher und die Übernahme nach n8n stehen aus). Das Feld `employment_statuses` von TheirStack wird dafür nicht gelesen: Der Import speichert es nicht in Airtable.
- Mitarbeiterzahl aus dem Anzeigentext lesen: gebaut mit #279.
- Mit den drei Start-Fundorten liefert TheirStack fast nur Anzeigen von Indeed (Zählung vom 2026-12-10, vor den Ausschlussregeln). Ob weitere Fundorte zugelassen werden, entscheidet Denis je Kampagne.

## Konsequenzen

- `lead-core` bekommt einen Adapter (`mapTheirStackItem`, PR #259). Für Apify-Anzeigen ändert sich nichts.
- Airtable bekommt Auswahlwerte und Felder (#252), n8n einen eigenen Abruf-Workflow (#254). Jeder Live-Schritt braucht ein eigenes „bestätige“.
- Die Agentin bleibt unverändert: Sie bekommt wie bisher nur Portalnamen aus `PORTAL_NAMES`.
- Kosten: Jede gelesene Anzeige kostet einen Credit, auch eine unpassende. Was über die TheirStack-App, einen Export oder den Zugriff aus Claude gelesen wurde, ist dort 90 Tage lang frei; die Schnittstelle, die n8n benutzt, und Webhooks berechnen dieselbe Anzeige noch einmal (TheirStack-Doku „Credits“, gelesen 2026-12-10).
- Risiko: Die Mitarbeiterzahl von TheirStack ist lückenhaft und oft zu klein. Große Firmen können deshalb durchrutschen; die Namensregeln und die Anzeigenzahl fangen einen Teil ab.
- Risiko: Ein Fehler in der Domain von TheirStack führt zwei Firmen zusammen. Die Herkunft `theirstack` macht solche Fälle auffindbar.
- Risiko: In Airtable liegen mit `hiring_team` Namen und LinkedIn-Adressen von Personen, die nicht aus der Anzeige stammen. Ohne Löschregel und Information der Betroffenen ist das für echten Betrieb nicht geklärt (#257).

## Verworfene Alternativen

- **`Quelle = theirstack` mit eigenem Herkunftsfeld:** Die Agentin bekäme keinen Portalnamen und stiege neutral ein. Widerspricht Entscheidung 2. Erste Empfehlung von Claude, nach der Vorgabe von 23:54 Uhr geändert.
- **Firmendaten von TheirStack nur als Hinweis speichern:** Empfehlung von Claude wegen der Lücken im Messlauf. Denis hat die volle Nutzung entschieden (Punkt 3); die Größenregel aus Punkt 4 begrenzt den Schaden.
- **Datensatz ohne `hiring_team` ablegen:** Empfehlung von Claude wegen ADR-0015. Denis will den Datensatz vollständig (Punkt 6 und 7).
- **Anzeigen zuerst in einer Sitzung lesen und danach importieren:** Die Schnittstelle, die n8n benutzt, würde dieselben Anzeigen noch einmal berechnen, und große Datenmengen lassen sich aus einer Sitzung nicht nach Airtable übertragen.
- **Webhook als erster Weg (Empfehlung der TheirStack-Doku „N8N“):** passt für laufend neue Anzeigen, nicht für einen Bestand. Kommt später (#258).
