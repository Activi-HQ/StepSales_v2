# 02 Voice Control (`vc.activi.io`)

- **Stand:** 2026-12-23, `main` `719ce9e`.
- **Belege:** [`dashboard/README.md`](../../dashboard/README.md), [`docs/runbooks/dashboard.md`](../runbooks/dashboard.md), [`docs/runbooks/transkripte.md`](../runbooks/transkripte.md), Texte der Oberfläche in [`dashboard/public/i18n.js`](../../dashboard/public/i18n.js), Schalter in [`dashboard/src/control.ts`](../../dashboard/src/control.ts), Wächter in [`dashboard/src/watch.ts`](../../dashboard/src/watch.ts), Kommentare in #221 und #222. Entscheidung: [ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md).

„Voice Control“ heißt das Dashboard. Es ist **keine Sprachsteuerung**. Es zeigt, was in Airtable steht, und hat fünf Schalter. Inhalte (Kampagnen, Leitfäden, Aktionen) pflegt man nicht hier, sondern im Airtable-Interface ([01 Kampagnen](01-kampagnen.md)).

> **Stand auf `vc.activi.io`** (Deploy-Verlauf im [Runbook](../runbooks/dashboard.md)): Zuletzt deployt am 2026-12-25, 13:14 Uhr, von `main` `140282b`, Version `b6733d6d-c88d-4226-ba16-0b7ca4fa4d62`. Enthalten sind die Übersicht, alle Seiten (darunter „Gespräche“, #483), fünf Schalter, „Freigeben“ und „Ablehnen“ (#288), der Wächter (#696) und die Kachel „Gesprächsqualität“ (#313; noch ohne Werte, solange die Agents im Web-Test laufen). Neu ist die Karte „Kampagne aus Datei anlegen“ (#245); sie ist eingerichtet und mit Testdaten geprüft. Der Schreib-Token `AIRTABLE_WRITE_TOKEN` ist seit dem 2026-12-14, 21:05 Uhr gesetzt; die Schalter sind nicht mehr auf Anzeige beschränkt. Ob ein Schalten klappt, ist laut Runbook nicht geprüft; Freigeben ist an einem Test-Lead geprüft, Ablehnen und DNC nicht. Wächter im Log geprüft und Probe-Nachricht gesendet; die Seite nach der Anmeldung wurde nicht geprüft. Die Bilder unten zeigen einen früheren Stand von `main` mit fiktiven Testdaten.

## Anmelden

1. `https://vc.activi.io` öffnen.
2. Cloudflare fragt nach der E-Mail-Adresse und schickt einen Einmal-Code. Zugelassen sind nur die Adressen von Denis und Adel.
3. Code eingeben. Die Anmeldung gilt 24 Stunden.

Kommt kein Code oder steht dort „Kein Zugriff“: [05 Fehlerfälle](05-fehlerfaelle.md).

## Kopfzeile: gilt auf jeder Seite

![Kopfzeile mit Navigation, Filter, Sprache und Design](bilder/01-kopf.png)

| Element | Bedeutung |
| --- | --- |
| Datenstand | Zeitpunkt der Zahlen. Das Dashboard liest Airtable höchstens einmal je Minute |
| Navigation | Übersicht, Kampagnen, Leads, Gespräche, Scraping, Fehler und Alerts, Berufsgruppen (Berufsgruppen nur Anzeige: Monatsbericht, Vorschläge zu den Suchbegriffen, Suchbegriffe je Lead-Regel) |
| Alle / Echtdaten / Testdaten | Filter nach dem Häkchen `Testdaten`. Gilt für alles außer den Leitungen |
| Aktualisieren | Zahlen neu holen |
| Sprache | Deutsch, Englisch, Bosnisch. Inhalte aus Airtable (Firmennamen, Fehlernotizen) werden nicht übersetzt |
| Dunkles / Helles Design | Darstellung |
| Blauer Hinweis „Testbetrieb.“ | Der Dispatcher wählt nur Test-Leads, mit dem Grund: `test_mode` ist nicht „false“, kein Kanal ist anbietbar (aktiv, mit Einkauf und Listenpreis), oder `anzeigenummer` ist leer |
| Roter Hinweis | Airtable war nicht lesbar. Die Zahlen darunter sind älter; der Hinweis nennt, seit wann. Siehe [05 Fehlerfälle](05-fehlerfaelle.md) |

Was Voice Control **nie** zeigt: Telefonnummern, E-Mail-Adressen, Ansprechpartner. Gesprächsinhalte zeigt nur die Seite „Gespräche“, und nur, wenn ein Transkript in der Ablage liegt (Abschnitt „Seite Gespräche“).

## Seite „Übersicht“

### Karte „Steuerung“: die fünf Schalter

![Karte Steuerung](bilder/02-steuerung.png)

Jede Änderung fragt vorher nach und nennt die Folge. Danach steht im Fehler-Log ein Eintrag (Stufe `info`, Workflow „Voice Control (Dashboard)“, schon als erledigt markiert) mit wer, wann, was, alt und neu.

| Schalter | Knopf | Was passiert | Grenzen |
| --- | --- | --- | --- |
| **Wählbetrieb** (`dial_enabled`) | „Einschalten“ / „Ausschalten“ | „Ausschalten“ steht immer da (seit #524): auch wenn der Wählbetrieb schon aus ist oder die Karte ihren Stand nicht lesen kann („unbekannt“). Ausschalten setzt den Kill-Switch auf `false`: Ab dem nächsten Dispatcher-Lauf startet kein neuer Anruf. Laufende Gespräche enden normal. Einschalten (seit #510) setzt `true`; gewählt wird nur, wenn Anrufzeit, Testbetrieb und Kampagnen es erlauben | Schaltet jemand gleichzeitig aus, nimmt das Dashboard das Einschalten sofort zurück (Meldung „stopped_concurrently“). Nach einem automatischen Stopp erst die Ursache beheben ([`kill-switch.md`](../runbooks/kill-switch.md), „Wieder freigeben“) |
| **Leitungen** (`max_parallel_calls`) | Zahl eingeben, „Setzen“ | so viele Anrufe gleichzeitig | 0 bis zur Obergrenze `max_parallel_hard_limit` (nie über 20). Mehr Leitungen heißt mehr gleichzeitige Anrufe und Kosten |
| **Kampagne …** | „Pausieren“ / „Fortsetzen“ | setzt den Status `Aktiv` ↔ `Pausiert` | Wirkt auf das Wählen erst mit eingeschaltetem Wählbetrieb (#180). Nur zwischen `Aktiv` und `Pausiert`. Bei `Entwurf`, `Test` oder `Beendet` steht zwar „Fortsetzen“ da, gespeichert wird aber nichts (Meldung „Nicht gespeichert (status_transition_not_allowed)“). Diese Status ändert man im Airtable-Interface. Fortsetzen heißt: echte Anrufe, also „bestätige“ von Denis |
| **Scraping: …** (je Lead-Regel) | „Einschalten“ / „Ausschalten“ | setzt `Scraping aktiv` der Regel | Einschalten nur bei aktiver Regel. **Startet keinen Abruf**; der läuft nur von Hand in n8n und kostet Credits |
| **Hormon-Modul der Agentin** (`hormones_enabled`) | „Einschalten“ / „Ausschalten“ | Die Agentin passt sich ab dem nächsten Anruf der Gesprächslage an, zum Beispiel mit Anteilnahme nach einer schlimmen Nachricht ([Anleitung](../technik/08-hormone.md)) | Wirkt nicht auf laufende Gespräche. Fehlt der Schlüssel in Airtable, steht dort nur ein Hinweis. Agent und Workflows kennen den Schalter (#360, am 2026-12-25 geprüft). Einschalten im Betrieb heißt verändertes Gesprächsverhalten, also vorher „bestätige“; die Testläufe H01 bis H06 sind vor dem Pilot keine Pflicht (#367) |

Meldungen nach dem Klick:

| Meldung | Bedeutung |
| --- | --- |
| „Gespeichert und protokolliert.“ | erledigt |
| „Keine Änderung, der Wert war schon so.“ | nichts geschrieben. Ausnahme: „Ausschalten“ des Wählbetriebs wird immer geschrieben |
| „Gespeichert, aber der Eintrag im Fehler-Log fehlt.“ | nur beim Ausschalten des Wählbetriebs möglich: Das Ausschalten bleibt, weil es der sichere Zustand ist |
| „Nicht gespeichert (…)“ | nichts geändert. Der Code in der Klammer sagt warum, siehe [05 Fehlerfälle](05-fehlerfaelle.md) |
| „Nur Anzeige: Schreib-Token ist nicht eingerichtet.“ | Schalter sind gesperrt. War bis zum 2026-12-14, 21:05 Uhr der Stand auf `vc.activi.io`; seitdem ist der Token gesetzt |

Ändern zwei Personen fast gleichzeitig Leitungen, Kampagne oder Scraping, gewinnt die zuletzt gespeicherte Änderung; beide stehen im Fehler-Log.

### Karte „Systeme live“

Zustand von LiveKit (Gespräche jetzt), n8n (Workflows aktiv, Fehler in 24 h), Apify (Verbrauch) und Stripe (offene Rechnungen). „Nicht eingerichtet“ heißt: Für diese Quelle ist kein Schlüssel hinterlegt; das sagt nichts über ihren Zustand.

### Kacheln

![Kacheln der Übersicht](bilder/03-kacheln.png)

| Kachel | Bedeutung |
| --- | --- |
| **Wählbetrieb laut Config** | „Wählbereit“: freigegeben und in der Anrufzeit. „Gestoppt“: Kill-Switch ist nicht `true`. „Pause“: außerhalb der Anrufzeit, kein Anruftag oder Sperrtag; seit #524 auch außerhalb des Takts des Dispatchers (Mo–Fr 8–18 Uhr, Europe/Berlin), wenn die Anrufzeit in Config weiter reicht. „Config-Fehler“: `livekit_api_key` fehlt oder ist ungültig. „Unbekannt“: `dial_enabled` fehlt in Config. Die Kachel liest nur Airtable; ob der Dispatcher in n8n läuft, zeigt „Systeme live“ |
| **Leitungen** | belegt, frei, eingestellt. „eingestellt X, Obergrenze Y“: Der Wunsch liegt über der Obergrenze, gewählt wird höchstens Y |
| **Anrufe heute** | Anrufversuche heute, davon abgehoben, nicht erreicht, laufend, ohne Ergebnis |
| **Abgehoben heute / Fehlgeschlagen heute** | Anteil an den Anrufen mit Ergebnis. „Abgehoben“ heißt: Ein Mensch hat angenommen |
| **Offene Fehler** | offene Einträge im Fehler-Log nach Stufe |

### Warteliste

![Warteliste](bilder/04-warteliste.png)

| Feld | Bedeutung | Was tun |
| --- | --- | --- |
| Jetzt wählbar | Leads, die der Dispatcher jetzt wählen darf | – |
| Später geplant | nächster Versuch liegt in der Zukunft | – |
| Rückrufe fällig | vereinbarte Rückrufe, deren Zeit erreicht ist; „länger als 60 Minuten überfällig“ zählt extra | Überfällige ansehen: Läuft der Wählbetrieb? Ist die Kampagne pausiert? |
| Rückrufe geplant | Zeitpunkt noch nicht erreicht | – |
| **Rückruf vereinbart, Lead gesperrt** | Der Kunde erwartet einen Anruf, der Lead hat aber `Wählbar` = aus oder die Firma ist über einen anderen Lead gesperrt (DNC) | **Prüfen.** Wird nicht angerufen ([04](04-leads-rueckrufe-dnc.md)) |
| Zweittermine | Leads mit vereinbartem Zweittermin | – |

### Leads in Prüfung

Knöpfe seit dem 2026-12-22 (#288). Freigeben ist mit einem Test-Lead geprüft, Ablehnen noch nicht.

Die Regeln lassen diese Leads nicht allein durch. Die Karte nennt Firma, Grund und Zeitpunkt der Prüfung, dazu zwei Knöpfe:

| Knopf | Was passiert |
| --- | --- |
| **Freigeben** | Der Lead gilt als passend **und** ist zum Anruf freigegeben. Läuft die Kampagne und ist der Wählbetrieb an, kann das einen echten Anruf auslösen. Die Nachfrage sagt das |
| **Ablehnen** | Der Lead wird nicht angerufen |

Leads mit „nicht anrufen“ (DNC, auch an der Firma) und gesperrte Leads lassen sich nicht freigeben. Hat sich der Lead seit der Anzeige geändert, sagt die Karte das und lädt neu. Wer entschieden hat, steht am Lead in `Prüfung Voice Control` und im Fehler-Log; `Prüfung von` zeigt bei diesem Weg nur das Konto des Dashboards. Eine Freigabe zurücknehmen: in Airtable `Prüfung Entscheidung` auf „abgelehnt“ und `Wählbar` ausschalten.

### Prüfliste

![Prüfliste](bilder/05-pruefliste.png)

Gesperrte Leads mit Fehlernotiz. **Hier muss ein Mensch entscheiden.** Ein Klick auf die Firma öffnet den Datensatz in Airtable. Vorgehen: [04 Leads](04-leads-rueckrufe-dnc.md), „Gesperrte Leads prüfen“.

### Angebote, Zahlungen, Nach der Zahlung, Leads nach Status

Zahlen je Status, so wie sie in Airtable stehen. Hinweise wie „laufen in 2 Tagen ab“, „mit abgelaufener Frist noch offen“ oder „mit abweichendem Betrag“ sind Anlass, den Datensatz anzusehen. Über Rückerstattungen entscheidet Denis ([`incident.md`](../runbooks/incident.md)).

### Fehler-Log

![Fehler-Log auf der Übersicht](bilder/06-fehler-log.png)

Offene Einträge, neueste zuerst, mit Stufe, Quelle, Workflow, Meldung und ob ein Alert gesendet wurde. Bedeutung und Vorgehen: [03 Alerts und Tagesbericht](03-alerts-und-tagesbericht.md).

## Seite „Kampagnen“

![Seite Kampagnen](bilder/07-kampagnen.png)

Oben eine Tabelle aller Kampagnen, darunter je Kampagne eine Karte. Die Zeile „Ohne Kampagne“ zeigt Leads, Anrufe, Angebote und Zahlungen ohne Kampagne.

**Zustand** heißt: Darf der Dispatcher jetzt Leads dieser Kampagne wählen?

| Zustand | Bedeutung |
| --- | --- |
| Läuft | ja |
| Läuft im Test | nur Leads mit `Testdaten` |
| Entwurf, Pausiert, Beendet | nein, wegen des Status |
| Rechtsgrundlage fehlt / Start fehlt | nein, das Feld ist leer |
| Noch nicht gestartet | nein, Start liegt in der Zukunft. Auch bei Status `Aktiv` |
| Zeitraum vorbei | nein, Ende ist vorbei. Status bleibt, bis jemand ihn ändert |

Ob die Kampagne einen **gültigen Leitfaden** hat, zeigt die Seite **nicht**; das prüft nur der Dispatcher. Ein „Läuft“ ohne Anrufe kann daran liegen ([05 Fehlerfälle](05-fehlerfaelle.md)).

Die Karte zeigt außerdem: Anrufe heute gegen das Tageslimit („11 von 40 heute“), Anteil Leitungen, offene Angebote und Zahlungen mit Summen, und die **Aktionen** der Kampagne mit „gilt heute“, „nicht im Zeitraum“ oder „aus“. Anrufe, Angebote und Zahlungen zählen über die ganze Laufzeit. Das Tageslimit zählt alle Anrufe des Tages, auch Testdaten.

## Seite „Leads“

![Seite Leads mit geöffneter Historie](bilder/08-leads.png)

- Suche nach Firma, Auswahl nach Status und Kampagne. Höchstens 100 Zeilen; mehr Treffer: Suche eingrenzen.
- Spalte **Wählen**: „Wählbar an“, „Wählbar aus“ (darunter die Fehlernotiz), „gesperrt (DNC)“ oder „keine wählbare Nummer“.
- Klick auf die Firma öffnet die **Historie**: Anrufe mit Zeit, Art, Ergebnis, Dauer, Agent, Kampagne; dazu Angebote und Zahlungen. Keine Gesprächsinhalte.
- Das Pfeilsymbol neben der Firma öffnet den Datensatz in Airtable. Geändert wird dort.
- Die Historie folgt dem Filter: Steht er auf „Echtdaten“ und der Lead ist ein Test-Lead, kommt „Dieser Lead steht nicht im aktuellen Datenstand oder gehört nicht zum gewählten Filter“.

## Seite „Gespräche“

Die Seite listet die neuesten Anrufe (höchstens 200, neueste zuerst) mit Zeit, Firma, Art, Ergebnis, Dauer, Agent und Kampagne. Der Filter Alle / Echtdaten / Testdaten gilt auch hier.

Je Anruf mit Call-ID gibt es „Lesen“. Dort erscheint das gespeicherte Transkript. Solange die Transkript-Ablage nicht aktiv ist (#483), wird nichts abgelegt und es steht „kein Transkript in der Ablage“ (Stand: Workflow in n8n inaktiv, [`transkripte.md`](../runbooks/transkripte.md)). Jedes Öffnen steht im Log des Workers (`transcript_read`), ohne Gesprächsinhalt. Frist, Leserkreis und Hinweis im Gespräch sind noch offen (#4); derzeit sind nur Denis und Adel zugelassen.

## Seite „Scraping“

![Seite Scraping](bilder/09-scraping.png)

| Bereich | Bedeutung |
| --- | --- |
| Läufe diesen Monat, Anzeigen gelesen, Anzeigen gültig, Kosten, Credits | aus der Tabelle `Quell-Läufe`, Kalendermonat. Ein Strich heißt: Der Lauf hat den Wert nicht gespeichert, nicht „0“ |
| Nach Quelle | dieselben Zahlen je Portal |
| Regeln und Grenzen | jede Lead-Regel mit Kampagne, Scraping an/aus, Lieferant, Quellen, Alter der Anzeige, Limit je Lauf, Kostendeckeln, Zeitplan. **„Scraping an“ startet nichts von selbst** |
| Läufe | die neuesten Läufe mit Status (läuft, erfolgreich, fehlgeschlagen, teilweise) und Fehler |

Wie weit eine Regel ihren Monatsdeckel ausgeschöpft hat, lässt sich nicht zeigen. Einen erreichten Kostendeckel meldet der Alert (#223, in n8n seit 2026-12-22).

## Seite „Fehler und Alerts“

![Seite Fehler und Alerts](bilder/10-alerts.png)

| Kachel | Bedeutung |
| --- | --- |
| Kritisch, Fehler | offen, lösen einen Alert aus |
| Warnung, Info oder andere Stufe | offen, ohne Alert |
| **Alert steht aus** | Fehler oder Kritisch, noch nicht gemeldet. Der Workflow „Alert“ meldet sie beim nächsten Lauf (alle 10 Minuten) |
| Alert gesendet | offene Einträge, zu denen schon eine Nachricht kam |
| Erledigt | in den letzten 7 Tagen in Airtable als erledigt markiert |

Darunter: offen nach Quelle und nach Workflow, die Liste der offenen und der erledigten Einträge. **Erledigt wird ein Eintrag in Airtable** (Tabelle `Fehler-Log`, Häkchen `Erledigt`), nicht hier. Vorgehen: [03 Alerts und Tagesbericht](03-alerts-und-tagesbericht.md).

## Was Voice Control nicht kann

- Kampagnen anlegen, Leitfäden oder Aktionen ändern: im Airtable-Interface.
- Vorschläge zu den Suchbegriffen annehmen oder ablehnen: in Airtable. Die Übersicht zeigt die Karte „Vorschläge zu den Suchbegriffen“ mit der Zahl der offenen Vorschläge (#284); die Zahl kann bis zu 3 Stunden alt sein, die Karte nennt ihren Stand und führt zur Seite „Berufsgruppen“.
- Leads außerhalb der Prüfung freigeben oder sperren: in Airtable ([04](04-leads-rueckrufe-dnc.md)). Nur Leads in Prüfung lassen sich hier freigeben oder ablehnen (Abschnitt „Leads in Prüfung“, #288).
- Einen Abruf von Anzeigen starten: nur von Hand in n8n.
- Laufende Gespräche beenden: im LiveKit-Dashboard ([`kill-switch.md`](../runbooks/kill-switch.md)).
