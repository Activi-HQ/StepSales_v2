# Runbook: Kill-Switch (Wählen stoppen und freigeben)

Gilt für den n8n-Workflow „StepSales – Dispatcher“ (`24V2NkLhWgBrSgWW`). Der Dispatcher startet **nur** Anrufe, wenn in Airtable `Config.dial_enabled` genau `true` ist.

## Auslöser

- Fehlanruf, Beschwerde, falsche Ansage, technischer Fehler, Verdacht auf Datenfehler.
- Alarm-Mail „StepSales: Wählen gestoppt“ (der Fehler-Stopp hat schon abgeschaltet).
- Alarm-Mail „StepSales: WÄHLEN NICHT GESTOPPT – sofort handeln“: Der Fehler-Stopp konnte `dial_enabled` nicht schreiben (Airtable antwortet nicht, drei Versuche, #520). **Sofort** wie unten stoppen, notfalls den Dispatcher in n8n deaktivieren.

## Sofort stoppen (unter 1 Minute)

1. Airtable-Base **StepSales** → Tabelle **Config** → Zeile `dial_enabled` → **Wert** auf `false`.
2. Wirkung: Der nächste Dispatcher-Lauf (spätestens nach 2 Minuten) startet keinen neuen Anruf. Ein Lauf, der in diesem Moment schon läuft, kann noch wenige Sekunden lang einen Anruf starten. Nach #59 liest er den Schalter dafür kurz vor dem Wählen ein zweites Mal; seine Reservierung bleibt dann bis zu ihrem Ablauf stehen.
3. **Laufende Gespräche** stoppt das nicht. Notfalls im LiveKit-Dashboard (Projekt StepSales → Rooms) den Raum `call-…` beenden.

Härter, falls Airtable nicht erreichbar ist: in n8n den Dispatcher deaktivieren (Unpublish).

**Seit der Übernahme von #59 nach n8n am 2026-12-02 (#106; [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Stand in n8n (2026-12-02, #106)“; beide Workflows inaktiv):** Der Dispatcher wird zusätzlich von „StepSales – Agent-Tools“ nach jedem Anrufende gestartet ([ADR-0020](../adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)). Dieser Lauf prüft `dial_enabled` genauso; Schritt 1 stoppt also beide Wege. Geprüft am 2026-12-03 (#110): Ein deaktivierter Dispatcher wird über diesen Aufruf **nicht** gestartet; der Agent-Tools-Lauf endet dann mit Fehler, die Antwort an den Agenten ist vorher schon raus. „Dispatcher deaktivieren“ reicht also als harter Stopp. **Nachtrag 2026-12-24:** Beide Workflows sind in n8n aktiv (gelesen); der Dispatcher endet vor dem Wählen, weil `dial_enabled` = `false` ist.

## Ursache prüfen

- `Config.dial_enabled` → **Beschreibung**: Bei automatischem Stopp steht dort `AUTO-STOP <Zeit>: <Workflow> / <Node>: <Fehler>`.
- n8n → Executions des Workflows aus der Beschreibung öffnen.
- Airtable **Leads** → Spalte **Fehlernotiz**; Leads mit Fehler sind auf **Wählbar** = aus gesetzt.
- Airtable **Anrufe** → Zeilen mit `Ergebnis = failed` und Zusammenfassung „Ergebnisabgleich“, „LiveKit-Ereignisse“, „Technischer Abbruch“, „nur Testanrufe“ oder „ohne SIP-Trunk“.

## Wieder freigeben

Erst wenn die Ursache behoben ist:

1. Betroffene Leads prüfen; nur korrekte wieder auf **Wählbar** = an, **Fehlernotiz** leeren.
2. **Beschreibung** auf „Kill-Switch (true/false)“ zurücksetzen, dann `Config.dial_enabled` → `true`: in Airtable oder in Voice Control mit „Einschalten“ (seit #510). Voice Control nimmt das Einschalten zurück, wenn gleichzeitig ausgeschaltet wird.
3. Beim nächsten Lauf in n8n prüfen: Execution grün, im Gate Ausgabe vorhanden, ein Anruf angelegt (Tabelle **Anrufe**).

## Kontrolle danach

- Erster Anruf nach Freigabe: Ergebnis in **Anrufe**, Trace in Langfuse.
- Keine neue Alarm-Mail innerhalb von 30 Minuten.

## Was automatisch stoppt

| Ereignis | Wirkung |
| --- | --- |
| Fehler in Dispatcher, Ergebnisabgleich oder Agent-Tools | Fehler-Stopp: `dial_enabled = false` + Alarm-Mail (sobald als Error-Workflow verknüpft) |
| Dispatch an LiveKit fehlgeschlagen | Lead gesperrt + Fehler-Stopp |
| Drei abgeschlossene Anrufe in Folge mit `Ergebnis = failed` in den letzten 30 Minuten (z. B. Trunk-Störung, falsches Secret, Agent nimmt nur Testanrufe an; Reihenfolge nach Anrufende) | „Select calls“ bricht ab, auch wenn alle Leitungen belegt sind → Fehler-Stopp (#520). Ursache in den LiveKit-Agent-Logs und in **Anrufe** → Zusammenfassung prüfen. Erst **10 Minuten nach dem letzten Fehlschlag** wieder einschalten; früher stoppt die alte Folge sofort erneut. Schlägt danach der nächste Anruf fehl und liegen zwei weitere Fehlschläge in den letzten 30 Minuten, stoppt es wieder |
| `livekit_api_key` fehlt | Dispatcher bricht ab → Fehler-Stopp |
| Zweittermin ohne Thema und ohne Erstgespräch | Dispatcher bricht ab → Fehler-Stopp (Lead bleibt bis Reservierungsende gesperrt) |
| Zweittermin 45 Min. nach Beginn nicht geführt | Termin `rescheduled`, Lead Wählbar aus + Fehlernotiz |
| Außerhalb `call_days` / `call_window_*`, am Wochenende (fest, auch wenn `call_days` 6 oder 7 enthält) oder an `sperrtage` | Gate startet nichts (kein Stopp, nur Pause) |
| Ungültiger Eintrag in `call_days` (keine Zahl von 1 bis 7, z. B. `Mo` oder `1;2`) | Gate bricht mit Fehler ab → Fehler-Stopp, es wird nicht gewählt (#529). Eintrag korrigieren (Zahlen 1 bis 7, kommagetrennt), dann `dial_enabled` wieder einschalten |
| Ungültiger Eintrag in `sperrtage` | Gate bricht mit Fehler ab → Fehler-Stopp, es wird nicht gewählt (#508). Eintrag korrigieren (`YYYY-MM-DD`, kommagetrennt), dann `dial_enabled` wieder einschalten |
| Testbetrieb (`test_mode` ≠ `false`, kein anbietbarer Kanal – `Aktiv`, `Einkauf netto` > 0, `Listenpreis SC` > 0, `Verkaufspreis netto` ≥ `Einkauf netto`, #219, #460 – oder `anzeigenummer` leer) | nur Leads mit **Testdaten** = an |

## Dispatcher läuft nicht

Gilt ab der Übernahme von #536 nach n8n (Stand 2026-12-22: nur Quelltext; der Schlüssel `dispatcher_last_run` ist in Airtable nicht angelegt).

Der Kill-Switch und der Fehler-Stopp fangen Fehler **in** einem Lauf ab. Läuft der Dispatcher gar nicht mehr (in n8n deaktiviert, n8n steht, Fehler vor dem Error-Workflow), gibt es keinen Lauf und keinen Fehler. Dafür schreibt jeder Lauf sein Lebenszeichen nach `Config.dispatcher_last_run` (Zeitpunkt in UTC), auch wenn er nicht wählt.

**Alert „🟠 Dispatcher läuft nicht · <Datum>“:** `dial_enabled` ist `true`, es ist Anrufzeit, und das Lebenszeichen ist älter als 10 Minuten, leer oder nicht lesbar. Die Meldung nennt den letzten Zeitpunkt. Sie kommt einmal je Tag.

1. n8n → „StepSales – Dispatcher“: Ist der Workflow aktiv (veröffentlicht)? Wenn nein: Das war entweder Absicht (dann `dial_enabled` auf `false` setzen, damit der Zustand stimmt) oder ein Versehen (Aktivieren braucht „bestätige“).
2. n8n → Executions des Dispatchers: Gibt es Läufe in den letzten Minuten? Keine Läufe bei aktivem Workflow: n8n selbst prüfen (läuft der Zeitplan anderer Workflows, z. B. „Alert“ alle 10 Minuten?).
3. Läufe vorhanden, aber rot, und kein Fehler-Stopp: Ist der Error-Workflow „Fehler-Stopp“ am Dispatcher eingetragen?
4. Läufe grün, Lebenszeichen trotzdem alt: Node „Write heartbeat“ in einer Ausführung ansehen. Ein Fehler dort (Airtable-Token, Feld) bricht den Lauf absichtlich nicht ab. Gibt „Heartbeat payload“ nichts aus, fehlt der Eintrag `dispatcher_last_run` in `Config`.
5. Nach der Behebung: `Config.dispatcher_last_run` zeigt wieder einen Zeitpunkt der letzten zwei Minuten (in der Zeit des Takts, Mo–Fr 8–18 Uhr). Eintrag im Fehler-Log auf `Erledigt` setzen.

**Hinweis „Dispatcher-Lebenszeichen nicht eingerichtet“ (`warn`, keine Nachricht):** Der Eintrag `dispatcher_last_run` fehlt in `Config`. Anlegen: Schlüssel `dispatcher_last_run`, Wert leer (braucht „bestätige“). Den Wert trägt danach der Dispatcher ein; von Hand wird er nicht geändert.

Nicht gemeldet wird außerhalb der Anrufzeit, am Wochenende, an Sperrtagen und bei `dial_enabled` = `false`: Dann soll nicht gewählt werden, und ein stehender Dispatcher schadet nicht. Der Schalter `dial_enabled` selbst hängt nicht am Lebenszeichen.

## Eskalation

Owner (Denis). Bei Verdacht auf Datenpanne (falsche Person angerufen, Daten an Dritte): zusätzlich `SECURITY.md` und später `incident.md` (Stufe 4).

Nur eine Kampagne stoppen, oder ein falscher Leitfaden oder Rabatt ist live: [`kampagnen-betrieb.md`](kampagnen-betrieb.md), Abschnitt 4. Laut Quelltext stoppt der Kill-Switch weder Follow-up-Mails noch den Rabatt einer Aktion in einem laufenden Gespräch.
