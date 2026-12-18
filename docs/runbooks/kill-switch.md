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

**Seit der Übernahme von #59 nach n8n am 2026-12-02 (#106; [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Stand in n8n (2026-12-02, #106)“; beide Workflows inaktiv):** Der Dispatcher wird zusätzlich von „StepSales – Agent-Tools“ nach jedem Anrufende gestartet ([ADR-0020](../adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)). Dieser Lauf prüft `dial_enabled` genauso; Schritt 1 stoppt also beide Wege. Geprüft am 2026-12-03 (#110): Ein deaktivierter Dispatcher wird über diesen Aufruf **nicht** gestartet; der Agent-Tools-Lauf endet dann mit Fehler, die Antwort an den Agenten ist vorher schon raus. „Dispatcher deaktivieren“ reicht also als harter Stopp.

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

## Eskalation

Owner (Denis). Bei Verdacht auf Datenpanne (falsche Person angerufen, Daten an Dritte): zusätzlich `SECURITY.md` und später `incident.md` (Stufe 4).

Nur eine Kampagne stoppen, oder ein falscher Leitfaden oder Rabatt ist live: [`kampagnen-betrieb.md`](kampagnen-betrieb.md), Abschnitt 4. Laut Quelltext stoppt der Kill-Switch weder Follow-up-Mails noch den Rabatt einer Aktion in einem laufenden Gespräch.
