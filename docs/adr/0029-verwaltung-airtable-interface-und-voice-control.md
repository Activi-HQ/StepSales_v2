# ADR-0029: Verwaltung über Airtable-Interface, Steuerung über Voice Control

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis, Chat 2026-12-09; Punkte 4 bis 7 vom 2026-12-10). Die Technik unter „Vorschlag“ ist nicht entschieden. Ergänzt ADR-0019.
- **Datum:** 2026-12-09
- **Issue:** #207 (Epic), #208 (dieses ADR), Umsetzung in #217, #220 bis #223, #233; Handbuch für Nutzer in #237; Freigabe von Leads in Prüfung: #289 (Ergänzung), #288 (Umsetzung)

## Kontext

Das Dashboard „Kommandozentrale“ läuft auf `vc.activi.io` (ADR-0019). Es liest Airtable mit einem Token, der nur Leserechte hat, und zeigt den Live-Zustand von LiveKit, n8n, Apify und Stripe. Schalten kann es nichts. Einstellungen werden heute in Airtable, in n8n oder im Code geändert; Scraping startet nur von Hand in n8n.

Denis will Kampagnen, Zeiträume, Lead-Regeln, Scraping und Alerts per Klick verwalten und überwachen, möglichst automatisiert, über ein mehrseitiges Online-Dashboard (Chat 2026-12-09, 16:51 Uhr).

## Entschieden (Owner, Chat 2026-12-09)

1. **Inhalte** (Kampagnen, Leitfäden, Lead-Regeln, Aktionen, Leads) werden über ein **Airtable-Interface** gepflegt (17:23 Uhr).
2. **Steuerung über alle Systeme** läuft über „Voice Control“, nicht über Airtable, weil sich die anderen Systeme dort schwer einbinden lassen (17:23 Uhr).
3. **„Voice Control“ ist das Dashboard `vc.activi.io`,** keine Sprachsteuerung. Claude hatte den Begriff zuerst als Sprachsteuerung gelesen (Missverständnis, 17:01 Uhr); Denis hat die Bedeutung um 17:58 Uhr bestätigt.

### Ergänzung vom 2026-12-10: Freigabe von Leads in der Prüfung (#289, Umsetzung #288)

Gemeint sind Leads mit `Leads.Eligibility Status` = `needs_review`. Entscheidungen von Denis im Chat, Uhrzeiten Europe/Sarajevo:

4. **Ort der Freigabe: beides nacheinander** (14:31 Uhr). Zuerst eine Seite im Airtable-Interface mit „Freigeben“ und „Ablehnen“; das Dashboard zeigt Zahl und Liste. Später dieselben Knöpfe im Dashboard, sobald der Schreibweg aus #221 steht.
5. **Freigeben dürfen Denis und Adel** (14:32 Uhr).
6. **Eine Freigabe gibt den Lead auch zum Anruf frei** (14:34 Uhr): Der Klick setzt die Entscheidung der Prüfung und `Wählbar` = an. Claude hatte empfohlen, `Wählbar` als eigenen Schalter zu lassen.
7. **Adel bekommt in Airtable dieselbe Rolle wie Denis** (14:37 Uhr). Die Rolle vergibt Denis in Airtable.

### Ergänzung vom 2026-12-14: Reihenfolge von Protokoll und Änderung (#364, Umsetzung PR #377)

Entscheidung von Denis im Chat, 2026-12-14, 14:27 Uhr (Europe/Sarajevo):

8. **Erst protokollieren, dann ändern** (Lösung 4 aus #364). Voice Control schreibt den Eintrag ins Fehler-Log vor der Änderung. Scheitert der Eintrag, wird nichts geändert. Eine Rücknahme gibt es nicht mehr. Scheitert nach dem Eintrag die Änderung, stellt ein zweiter Eintrag „nicht ausgeführt“ das richtig; er hat Stufe `info` und löst keinen Alert aus (so gewollt). Ausnahme: Das Ausschalten des Wählbetriebs schreibt zuerst den Wert, damit der Kill-Switch nie auf das Fehler-Log wartet.
   Nicht gewählt: Sperre im Worker (Durable Object), Versionsfeld in Airtable, keine Rücknahme mit Alert.

### Ergänzung vom 2026-12-22: Freigeben und Ablehnen im Dashboard (#288, Schritt 2)

Umsetzung von Entscheidung 4, zweiter Teil: weitere Schreibaktion neben den fünf Schaltern. Keine neue Entscheidung von Denis; die Technik darunter ist von Claude gewählt (Stand 2026-12-22, 11:55 Uhr, Europe/Sarajevo; im Quelltext, nicht deployt).

- Knöpfe „Freigeben“ und „Ablehnen“ in der Karte „Leads in Prüfung“, nur bei `Eligibility Status` = `needs_review`. „Freigeben“ nennt vorher, dass ein echter Anruf folgen kann (Entscheidung 6).
- Der Worker schreibt dieselben Felder wie Interface und Automationen und setzt sie in einem Aufruf. Er braucht die Automationen nicht; sind sie an, ändern sie nichts mehr.
- Der Worker prüft an frisch gelesenen Daten, fail-closed: DNC am Lead, DNC an der Firma, `blocked`, abgeschlossene Leads und ein seit der Anzeige geänderter Prüfstand verhindern die Freigabe.
- Reihenfolge nach Entscheidung 8 (erst Protokoll, dann Änderung). Abweichung wie beim Einschalten des Wählbetriebs: Zeigt sich nach dem Schreiben, dass im selben Moment eine Sperre (Lead oder Firma) oder ein neuer Prüflauf dazukam, nimmt der Worker die Freigabe zurück: `Wählbar` aus, Entscheidung leer, Status `needs_review`, bei neuen Gründen oder einer Sperre `blocked`, bis `lead-core` neu rechnet. Das geht nur in die sichere Richtung.
- `Prüfung von` füllt Airtable mit dem Konto des Schreib-Tokens, nicht mit der angemeldeten Person. Wer entschieden hat, steht deshalb in `Prüfung Voice Control` und im Fehler-Log (Adresse aus Cloudflare Access). Das Feld ist seit 2026-12-22 eigens dafür da (Entscheidung Denis, Chat, 15:47 Uhr): Airtable kann nicht anhängen, und ein Schreiben in `Prüfung Notiz` hätte eine gleichzeitig ergänzte Zeile eines Menschen gelöscht.

## Vorschlag (Claude, mit dem Bau zu bestätigen)

### Aufteilung

| Wo | Was |
| --- | --- |
| Airtable-Interface | Kampagnen anlegen, pausieren, beenden; Zeiträume; Leitfäden; Lead-Regeln; Aktionen; Leads ansehen und freigeben |
| Voice Control | Wählbetrieb an und aus, Leitungszahl, Kampagne pausieren, Scraping starten, stoppen und begrenzen; Zustand von LiveKit, n8n, Apify, Stripe; Alerts; Protokoll |

### Voice Control wird schreibend, in kleinen Schritten

- Zum Pilot nur vier Schalter: Wählbetrieb, Leitungszahl, Kampagne pausieren, Scraping mit Limit (#221). Alles andere bleibt Anzeige. Mit Entscheidung 4 kommt später eine fünfte Schreibaktion dazu: Leads in Prüfung freigeben oder ablehnen (#288).
- Jede Aktion fragt nach. Aktionen, die Geld kosten oder Anrufe auslösen, nennen die Folge.
- Jede Aktion wird protokolliert: wer, wann, was, alter und neuer Wert.
- Ein eigener Schreib-Token mit den kleinsten nötigen Rechten; der Lese-Token bleibt getrennt.
- Zugang weiter nur über Cloudflare Access und die eigene Adressliste des Workers (ADR-0019).
- Der Kill-Switch bleibt fail-closed: Einschalten des Wählbetriebs ersetzt keine Prüfung des Dispatchers.
- Scraping wird über einen n8n-Webhook mit Secret gestartet; der Workflow prüft Limit und Kostendeckel selbst (#217).

### Seiten

Übersicht, Kampagnen, Leads, Scraping, Fehler und Alerts (#222). Zahlen je Kampagne.

## Konsequenzen

- ADR-0019 („nur Leserechte“ in Stufe 1) wird für die vier Schalter erweitert. Entscheidung 3 aus ADR-0019 (Leitungszahl „sichtbar und einstellbar“) wird damit im Dashboard selbst erfüllt.
- Ein schreibendes Dashboard ist ein neuer Angriffsweg. Deshalb Bestätigung, Protokoll, getrennte Tokens und die Prüfung in #232.
- Mehr Aufwand als reine Pflege in Airtable. Die Begrenzung auf vier Schalter hält den Pilot klein.
- Deploy des Dashboards weiter nur nach „bestätige“ (`AGENTS.md` §4).

### Aus der Ergänzung vom 2026-12-10

- Die Freigabe ist die erste Aktion, die im Interface und später im Dashboard einen Anruf auslösen kann (Entscheidung 6). Der Knopf nennt diese Folge und fragt nach, an beiden Orten.
- Alle anderen Sperren gelten weiter: DNC, Telefon vorhanden, Kampagne läuft, `dial_enabled`, Anrufzeiten, Max-Versuche. Die Freigabe umgeht keine davon. `lead-core` setzt `Wählbar` weiterhin nie selbst.
- Beide Wege schreiben dieselben Felder, damit es nur eine Wahrheit gibt. Am Lead steht, wer wann entschieden hat (Entscheidung 5).
- Mit derselben Rolle wie Denis kann Adel die Base technisch frei ändern (Entscheidung 7). Felder in der Produktions-Base brauchen trotzdem je ein „bestätige“ von Denis (`AGENTS.md` §4). Nachtrag 2026-12-10: Ein „bestätige“ von Adel gilt wie das von Denis (Entscheidung Denis, Chat, 2026-12-10, 21:29 Uhr; `AGENTS.md` §4).
- Stand 2026-12-10: `buildLeadRows` in `lead-core` schreibt `Eligibility Status` bei jedem Lauf neu; eine Freigabe von Hand hält deshalb nicht. Vorschlag von Claude in #288, nicht entschieden: eigene Felder für die Entscheidung an `Leads`, und `lead-core` beachtet sie. Ein freigegebener Lead mit neuem Prüfgrund geht zurück in die Prüfung; `blocked` und DNC hebt eine Freigabe nie auf.
- Die Seite „Leads in Prüfung“ wird nur in #288 gebaut; #220 und #222 sind entsprechend angepasst.

### Aus der Ergänzung vom 2026-12-14

- Jede Änderung über Voice Control steht im Fehler-Log, bevor sie in Airtable steht (außer „Wählbetrieb aus“). Die Kehrseite: Im Fehler-Log kann ein Eintrag über eine Änderung stehen, die nicht ausgeführt wurde. Der zweite Eintrag stellt das richtig; fehlt er (Abbruch zwischen den Schritten, `not_changed_log_stale`, `change_unclear`), den Wert in Airtable ansehen. Fälle und Codes: `docs/runbooks/dashboard.md`, „Stufe 3: Steuerung“.
- Ändern zwei Personen fast gleichzeitig auf verschiedene Werte, gewinnt weiter die zuletzt gespeicherte Änderung; Airtable kennt kein bedingtes Schreiben.

### Aus der Ergänzung vom 2026-12-22 (#288)

- Voice Control kann jetzt einen einzelnen Lead zum Anruf freigeben. Wer das Dashboard öffnen darf (Denis und Adel), darf das; eine feinere Rolle gibt es nicht.
- `Prüfung Voice Control` enthält die Adresse der Person, die im Dashboard entschieden hat. „Löschfrist Leads“ leert das Feld mit.
- Restlücke: Airtable kennt kein bedingtes Schreiben. Lehnt jemand im selben Augenblick ab (zwischen dem zweiten Lesen und dem Schreiben), überschreibt die Freigabe das; ebenso ein von Hand gesetztes `blocked` ohne neuen Grund. Beide Entscheidungen stehen im Fehler-Log, wenn sie über Voice Control kamen.

### Aus der Ergänzung vom 2026-12-17 (#510)

- Voice Control kann den Wählbetrieb auch **einschalten** (Entscheidung Denis im Sprachchat, 2026-12-17, 20:02 Uhr: alles vorbereiten, zum Loslegen nur noch „Start“ im Dashboard). Damit ist „nur ausschalten“ (Adel, 2026-12-10) abgelöst.
- Der Grund der alten Regel bleibt gesichert: Nach dem Einschalten prüft das Dashboard Wert, `Beschreibung` (Fehler-Stopp) und Fehler-Log (Ausschalten seit einer Minute vor dem Klick). Findet es eines davon, schaltet es sofort wieder aus. Ausschalten gewinnt immer.

## Verworfene Alternativen

- **Alles in Airtable steuern:** von Denis abgelehnt (Entscheidung 2).
- **Alles im eigenen Dashboard pflegen, auch Inhalte:** Formulare, Prüfungen und Rechte müssten neu gebaut werden; das Airtable-Interface liefert sie ohne Code.
- **Eigener Sprach-Assistent im Dashboard:** nicht verlangt; die Frage dazu war ein Missverständnis (Chat 17:01 Uhr).
