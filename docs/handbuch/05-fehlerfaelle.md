# 05 Fehlerfälle: Was sehe ich, was tue ich?

- **Stand:** 2026-12-10, `main` `e632554`.
- **Belege:** je Zeile verlinkt. Störungen von Voice Control: [`dashboard.md`](../runbooks/dashboard.md), „Störungen“; Schalter: [`control.ts`](../../dashboard/src/control.ts); Kampagnen: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md); Vorfälle: [`incident.md`](../runbooks/incident.md).

Grundregel: **Im Zweifel stoppen** ([Not-Stopp](03-alerts-und-tagesbericht.md#not-stopp)), dann Denis informieren und ein Issue anlegen. In Issues nur IDs, keine Firmennamen, Telefonnummern, E-Mail-Adressen oder Gesprächsinhalte.

## Anmeldung und Anzeige in Voice Control

| Was ich sehe | Bedeutung | Was tun |
| --- | --- | --- |
| Kein Einmal-Code kommt an | Die Adresse ist nicht zugelassen | Denis fragen. Zugang ändert der Owner an zwei Stellen ([`dashboard.md`](../runbooks/dashboard.md), „Zugang ändern“) |
| „Kein Zugriff“ nach der Anmeldung | Adresse fehlt in der Liste des Dashboards | wie oben |
| 503 „Zugangsprüfung ist nicht eingerichtet“ | Einstellung im Dashboard fehlt | an Technik (Adel, Claude) melden |
| „Die Anmeldung ist abgelaufen …“ | 24 Stunden sind um | Seite neu laden, neu anmelden |
| „Keine Verbindung zum Dashboard.“ | Netz oder Server weg | später neu laden |
| „Airtable-Ratenlimit erreicht (429)“ | Airtable sperrt die Base 30 Sekunden, **auch für Dispatcher und Agentin** | **Nicht neu laden.** Zweites Dashboard-Fenster schließen. Wiederholt es sich: Issue |
| „Airtable lehnt den Zugriff ab (401/403)“ | Lese-Token abgelaufen oder widerrufen | an Technik melden ([`dashboard.md`](../runbooks/dashboard.md), Schritt 1) |
| „Abfragegrenze erreicht.“ | Eine Tabelle ist größer, als das Dashboard liest | Zahlen sind Untergrenzen. Issue anlegen |
| „Die Zahlen unten sind von … und können veraltet sein.“ | Airtable war beim letzten Versuch nicht lesbar; die Zahlen sind älter | abwarten; nächster Versuch nach einer Minute |
| „Seite nicht geladen. Der Server antwortet mit einem Fehler (…)“ | Dashboard-Fehler, oft kurz nach einem Deploy | neu laden; bleibt es: Issue mit dem Inhalt der Klammer |
| „Seite nicht vollständig dargestellt.“ | Fehler beim Zeichnen im Browser | Konsole des Browsers öffnen, Eintrag `renderPage` ins Issue kopieren (ohne Firmennamen) |
| Nur die Übersicht, keine Navigation | `pages.js` nicht geladen (Seiten sind seit 2026-12-14 deployt) | neu laden; sonst Runbook `dashboard.md`, Fehlersuche |
| Zahlen passen nicht zu dem, was gewählt wird | Regeln im Dispatcher und im Dashboard laufen auseinander | Issue anlegen |

## Schalter in Voice Control

Meldung „Nicht gespeichert (*Code*)“. Es wurde **nichts** geändert.

| Code | Bedeutung | Was tun |
| --- | --- | --- |
| `status_transition_not_allowed` | Kampagne steht nicht auf `Aktiv` oder `Pausiert` | Status im Airtable-Interface ändern ([01](01-kampagnen.md)) |
| `rule_inactive` | Scraping lässt sich nur für eine aktive Lead-Regel einschalten | Regel im Interface auf `Aktiv` |
| `config_key_missing` | Der Schlüssel fehlt in `Config` oder steht doppelt | Technik melden |
| `hard_limit_unclear` | `max_parallel_hard_limit` fehlt, steht doppelt oder ist keine Zahl | Technik melden |
| `over_hard_limit` | Mehr Leitungen als die Obergrenze | kleinere Zahl; die Obergrenze ändert nur der Owner |
| `stopped_concurrently` | Beim Einschalten hat jemand oder der Fehler-Stopp gleichzeitig ausgeschaltet; das Dashboard hat wieder ausgeschaltet | Ursache im Fehler-Log ansehen, dann erneut einschalten |
| `dial_on_revert_failed` | Einschalten musste zurückgenommen werden, das Zurücksetzen ist gescheitert | **sofort** `Config.dial_enabled` in Airtable auf `false` setzen ([`kill-switch.md`](../runbooks/kill-switch.md)) |
| `not_configured` | Schreib-Token fehlt (so bis zum 2026-12-14, 21:05 Uhr; seitdem ist er gesetzt, in Cloudflare gelesen am 2026-12-17) | Owner setzt ihn ([`dashboard.md`](../runbooks/dashboard.md), Stufe 3). Bis dahin in Airtable ändern |
| `bad_response` oder nur eine Zahl (zum Beispiel `403`, `502`) | Das Dashboard hat den Klick nicht bestätigt: Die Antwort kam ohne Bestätigung des Workers, zum Beispiel weil die Anmeldung abgelaufen ist (seit dem Folge-Fix zu #221, gilt nach dem nächsten Deploy; vorher stand in diesem Fall „Keine Änderung“) | Seite neu laden und neu anmelden. Die Karte zeigt danach den Wert, der in Airtable steht; erst dann erneut klicken |
| `record_not_found` | Datensatz gibt es nicht mehr | Seite neu laden |
| `auth` | Schreib-Token abgelehnt | Technik melden |
| `rate_limit` | Airtable-Ratenlimit | eine Minute warten |
| `airtable_error`, `network` | Airtable oder Netz nicht erreichbar | später erneut; im Notfall direkt in Airtable |
| `log_failed_not_changed` | Der Eintrag im Fehler-Log ging nicht; es wurde nichts geändert (seit #364, deployt am 2026-12-14) | später erneut |
| `not_changed_log_stale` | Nichts geändert, aber im Fehler-Log steht ein Eintrag über die Änderung, und der berichtigende Eintrag ging nicht | Technik melden; Eintrag im Fehler-Log von Hand ergänzen |
| `change_unclear` | Zeitüberschreitung beim Schreiben; ob der Wert steht, ist offen | **In Airtable nachsehen**, welcher Wert steht; Technik melden |
| `log_failed_reverted`, `log_failed_not_reverted`, `log_failed_newer_value` | Nur bis zum Deploy von #364: Eintrag ging nicht, die Änderung wurde zurückgenommen bzw. nicht zurückgenommen | In Airtable nachsehen, welcher Wert steht |

## Kampagnen

| Was ich sehe | Wahrscheinliche Ursache | Was tun |
| --- | --- | --- |
| Kampagne `Aktiv`, aber keine Anrufe | Der Wählbetrieb ist aus (`Config.dial_enabled` = `false`, Stand 2026-12-24); es wählt niemand | abwarten: Eingeschaltet wird er erst zum Pilot (#180) |
| Kampagne „Läuft“, aber keine Anrufe | ungültiger oder fehlender aktiver Leitfaden (wird still übergangen); keine Leads mit Kampagne; Tageslimit oder Anteil Leitungen `0` oder erreicht; Kill-Switch; Testbetrieb | der Reihe nach prüfen, [01](01-kampagnen.md), Schritt 4 |
| Voice Control zeigt „Noch nicht gestartet“, „Start fehlt“ oder „Rechtsgrundlage fehlt“ | Feld in der Kampagne | Feld ergänzen (Rechtsgrundlage nur von Denis) |
| Voice Control zeigt „Zeitraum vorbei“, Status steht noch auf `Aktiv` | Status ändert sich nicht von selbst | Kampagne beenden ([01](01-kampagnen.md), Schritt 5) |
| `Prompt-Version` zeigt nach einer Änderung die alte Version | neuer Leitfaden ist ungültig oder seine Version ist nicht höher | Leitfaden-Regeln prüfen ([01](01-kampagnen.md), Schritt 6) |
| Rabatt einer Aktion wird nicht angeboten | Aktion aus oder nicht im Zeitraum; `Prozent` leer; `Max Rabatt %` beim Kanal leer oder so hoch, dass der Preis unter den Einkauf fiele; falsche Ebene in „Gilt für“; eine speziellere Aktion ohne `Prozent` geht vor | [01](01-kampagnen.md), Schritt 7 |
| **Falscher Leitfaden oder falscher Rabatt ist live** | – | [Not-Stopp](03-alerts-und-tagesbericht.md#not-stopp), dann [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 4 |
| Lead kommt in die falsche Kampagne | Priorität der Kampagnen, Lead-Regeln | Priorität prüfen. Beim nächsten Lauf von „Leads aus Firmen“ (von Hand, braucht „bestätige“) wechselt ein Lead von selbst in die Kampagne, die nach Priorität gewinnt (#215) |

Die Zeilen zu Kampagnen sind am 2026-12-25 am Quelltext geprüft, der so in n8n läuft; mit echten Anrufen noch nicht (#180).

## Anrufe, Leads, Zahlungen

| Was ich sehe | Was tun |
| --- | --- |
| Alarm „Kill-Switch ausgelöst“ | [03](03-alerts-und-tagesbericht.md), „Was bei welchem Alarm zu tun ist“ |
| Leads in der Prüfliste | [04](04-leads-rueckrufe-dnc.md), „Gesperrte Leads prüfen“ |
| „Rückruf vereinbart, Lead gesperrt“ größer 0 | [04](04-leads-rueckrufe-dnc.md), „Rückrufe“ |
| Jemand wurde trotz Sperrwunsch angerufen, Fehlanruf, Beschwerde | Kill-Switch, Lead auf DNC, Denis informieren ([`incident.md`](../runbooks/incident.md)) |
| Agentin sagt Falsches (Preis, Leistung, fehlender KI-Hinweis) | Kill-Switch, Denis informieren ([`incident.md`](../runbooks/incident.md)); bewertet wird nur am Transkript |
| Zahlung mit „Betrag weicht ab“, doppelte oder falsche Zahlung | `Config.payment_enabled` = `false`; in Stripe nichts löschen. Über Rückerstattung entscheidet Denis ([`incident.md`](../runbooks/incident.md)) |
| Daten an die falsche Person, Zugangsdaten irgendwo sichtbar | Denis sofort informieren; [`SECURITY.md`](../../SECURITY.md) |
| Mail an Kunden geht nicht raus | Solange Gmail in n8n fehlt, zu erwarten. Tabelle `Follow-ups`, Spalte `Fehler` |

## Wer hilft

| Thema | Wer |
| --- | --- |
| Entscheidungen, Inhalte, Freigaben („bestätige“), Datenpanne | Denis |
| Technik: Dashboard, n8n, Agent, Deploy | Adel; Claude nach Auftrag |
