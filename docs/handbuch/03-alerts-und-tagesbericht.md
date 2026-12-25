# 03 Alerts, Tagesbericht und Not-Stopp

- **Stand:** 2026-12-23, `main` `719ce9e`.
- **Belege:** [`alert.ts`](../../n8n/workflows/src/alert.ts), [`tagesbericht.ts`](../../n8n/workflows/src/tagesbericht.ts), [`fehler-stopp.ts`](../../n8n/workflows/src/fehler-stopp.ts), [`watch.ts`](../../dashboard/src/watch.ts), [`n8n/workflows/README.md`](../../n8n/workflows/README.md) (Übersicht), [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md) („Berichte und Hinweise je Kampagne“), [`kill-switch.md`](../runbooks/kill-switch.md), [`incident.md`](../runbooks/incident.md), [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md) Abschnitt 4.

## Wo die Nachrichten ankommen

| Weg | Stand |
| --- | --- |
| Telegram-Gruppe „StepSales Telegram“ (Bot @Verena_StepSales_bot) | kommt an |
| E-Mail an `Config.alarm_email` | **kommt heute nicht an:** In n8n fehlt die Gmail-Anmeldung, der Mail-Zweig scheitert |
| Voice Control | Fehler-Log auf der Übersicht und Seite „Fehler und Alerts“ (deployt seit 2026-12-14) |

Quelle: [`n8n/workflows/README.md`](../../n8n/workflows/README.md), Zeilen „Alert“ und „Tagesbericht“ der Übersicht.

## Alert

Der n8n-Workflow „StepSales – Alert“ läuft **alle 10 Minuten, rund um die Uhr** (aktiv seit 2026-12-03). Er schickt **eine** Nachricht je Lauf, nur wenn es Neues gibt.

**Aufbau:**

```
StepSales: 2 Fehler (1 kritisch)

🔴 Kill-Switch ausgelöst · 10.12. 21:02 – AUTO-STOP …
🟠 [TEST] Anruf ohne Ergebnis · <Call-ID> – Agent hat kein Ergebnis gemeldet; Lead zur Prüfung gesperrt.

Dashboard: https://vc.activi.io
```

- 🔴 = kritisch, 🟠 = Fehler. `[TEST]` = betrifft Testdaten.
- Gemeldet werden offene Einträge im Fehler-Log mit Stufe `error` oder `critical`, die noch keinen Alert hatten. Warnungen (`warn`) und Infos kommen **nicht** als Alert; sie stehen im Tagesbericht und in Voice Control.
- Zusätzlich erkennt der Alert selbst drei Fälle und schreibt sie ins Fehler-Log: Kill-Switch automatisch ausgelöst, Mail fehlgeschlagen, Anruf ohne Ergebnis. Ein vierter kommt mit #536 dazu (in n8n seit 2026-12-22): „Dispatcher läuft nicht“; er greift nur bei eingeschaltetem Wählbetrieb und in der Anrufzeit. Ein fünfter mit #223 (in n8n seit 2026-12-22): „Kostendeckel erreicht“ beim Holen neuer Anzeigen, eine Meldung je Lead-Regel und Monat; „Lead-Quellen (TheirStack)“ ist derzeit inaktiv, bis dahin gibt es keine solche Meldung. Ein sechster mit #669 (noch nicht in n8n): „Agentin stumm“ bei einem eingehenden Anruf.
- „Fehler der Agentin“ (#697) schreibt „Agent-Tools“ ins Fehler-Log; der Zweig ist seit 2026-12-23 in n8n und „Agent-Tools“ seit demselben Tag aktiv (in n8n gelesen); die Agents laufen im Web-Test.
- Höchstens 20 Zeilen je Nachricht (`Config.alert_max_items`), der Rest: „… und N weitere im Fehler-Log.“
- Jeder Eintrag wird **einmal** gemeldet. Er bleibt offen, bis jemand in Airtable `Erledigt` setzt.

### Wächter: Alarm, wenn der Alarm selbst ausfällt

Deployt am 2026-12-23 mit Version `b96c7e06` (#696). „Alert“ läuft in n8n und liest aus Airtable; fällt eins davon aus, schweigt er. Dafür prüft Voice Control alle 5 Minuten von außen und schreibt selbst in die Telegram-Gruppe („StepSales Wächter“): 🔴 beim Ausfall, ✅ wenn es wieder läuft. Im Worker-Log und mit einer Probe-Nachricht geprüft; die Seite nach der Anmeldung wurde nicht geprüft. Was dann zu tun ist: [`dashboard.md`](../runbooks/dashboard.md), „Wächter“.

### Was bei welchem Alarm zu tun ist

| Alarm (Anfang der Zeile) | Bedeutung | Was tun |
| --- | --- | --- |
| 🔴 **Kill-Switch ausgelöst** | Ein Fehler in Dispatcher, Ergebnisabgleich oder Agent-Tools hat das Wählen automatisch gestoppt (`dial_enabled` = `false`) | Nichts einschalten. Ursache steht in Airtable `Config` → Zeile `dial_enabled` → `Beschreibung` (`AUTO-STOP <Zeit>: <Workflow> / <Node>: <Fehler>`). Vorgehen: [`kill-switch.md`](../runbooks/kill-switch.md), „Ursache prüfen“ und „Wieder freigeben“ |
| 🟠 **Dispatcher läuft nicht** (#536, in n8n seit 2026-12-22; wirkt nur bei eingeschaltetem Wählbetrieb) | Das Wählen ist eingeschaltet und es ist Anrufzeit, aber der Dispatcher hat sich seit mehr als 10 Minuten nicht gemeldet. Es wird nicht gewählt. Kommt einmal je Tag | In n8n nachsehen, ob „StepSales – Dispatcher“ aktiv ist und was die letzten Ausführungen zeigen: [`kill-switch.md`](../runbooks/kill-switch.md), „Dispatcher läuft nicht“ |
| 🟠 **Kostendeckel erreicht** (#223, in n8n seit 2026-12-22) | Eine Lead-Regel hat ihren Kostendeckel für den Monat verbraucht und holt bis zum Monatsende keine neuen Anzeigen. Vorhandene Leads werden weiter angerufen. Kommt einmal je Lead-Regel und Monat, beim ersten Start, den der Deckel verhindert | Nichts, wenn das so gewollt ist: Im neuen Monat geht es von selbst weiter. Sonst entscheidet Denis über einen höheren Deckel (Airtable, `Lead-Regeln`, `Kostendeckel USD je Monat`) |
| 🟠 **Kostendeckel zu niedrig** (#223, in n8n seit 2026-12-22) | Der Kostendeckel je Lauf reicht nicht für eine einzige Anzeige; die Lead-Regel holt nichts | Denis entscheidet über den Wert (Airtable, `Lead-Regeln`, `Kostendeckel USD je Lauf`) |
| 🟠 **Anruf ohne Ergebnis** | Ein Gespräch endete, ohne dass ein Ergebnis gespeichert wurde. Der Lead ist zur Prüfung gesperrt | Lead in der Prüfliste ansehen ([04](04-leads-rueckrufe-dnc.md)). Häuft es sich: im Issue melden |
| 🟠 **Agentin stumm** (#669, noch nicht in n8n) | Bei einem eingehenden Anruf hat die Agentin nichts gesagt, der Anrufer hat frühestens 8 Sekunden nach dem Verbinden aufgelegt. Der Lead und ein vereinbarter Rückruf bleiben unverändert | Selbst anrufen und prüfen, ob die Agentin spricht. Häuft es sich: Agent-Logs ansehen ([`incident.md`](../runbooks/incident.md)) und im Issue melden |
| 🟠 **Fehler der Agentin** (#697, in n8n seit 2026-12-23; Agents im Web-Test) | Während eines Gesprächs trat ein technischer Fehler auf, z. B. „the model did not start speaking“ oder „dial failed“. Das Gespräch kann trotzdem gut gelaufen sein | Einmalig: Ergebnis des Anrufs ansehen. Häuft sich dieselbe Meldung: LiveKit-Logs zur Call-ID ansehen ([`incident.md`](../runbooks/incident.md)) und im Issue melden |
| 🟠 **Mail fehlgeschlagen** | Eine Mail an einen Kunden ging nicht raus | Tabelle `Follow-ups`, Spalte `Fehler`. Solange Gmail in n8n fehlt, ist das zu erwarten |
| 🟠 **Leitfaden fehlt** ⏳ | Eine laufende Kampagne hat keinen gültigen aktiven Leitfaden; ihre Leads werden nicht gewählt | Leitfaden prüfen ([01](01-kampagnen.md), Schritt 6) |
| 🟠 **Kampagne ungültig** ⏳ | Pflichtangabe der Kampagne fehlt oder ist ungültig; die Meldung nennt welche | Angabe korrigieren ([01](01-kampagnen.md), Schritt 2) |
| andere 🔴 / 🟠 | Fehler aus einem Workflow | Meldung lesen, in Voice Control nachsehen, im Zweifel [Not-Stopp](#not-stopp) und Issue |

⏳ = galt bis zur Veröffentlichung des Dispatchers. Er ist seit dem 2026-12-23 in n8n aktiv und veröffentlicht (dort gelesen); gewählt wird nur bei eingeschaltetem Wählbetrieb. Die Stellen mit ⏳ sind danach noch nicht einzeln nachgeprüft (#281). Tagesbericht und Hinweise sind seit 2026-12-14 in n8n.

### Eintrag erledigen

1. Ursache behoben.
2. Airtable → Tabelle `Fehler-Log` → Eintrag → Häkchen **`Erledigt`** setzen.

Ohne `Erledigt` bleibt der Eintrag in Voice Control offen und zählt im Tagesbericht unter „offen insgesamt“. Tritt derselbe Fall wieder auf, solange der alte Eintrag offen ist, kommt bei Hinweisen je Kampagne **kein** neuer Eintrag.

## Tagesbericht

Der n8n-Workflow „StepSales – Tagesbericht“ kommt **Mo bis Fr um 07:30 Uhr** (Europe/Berlin), montags für Freitag bis Sonntag. Er liest nur.

**Aufbau heute (in n8n):**

```
StepSales – Tagesbericht 09.12.2026

Anrufe: 12 (+1 Test) · davon eingehend 2
Gespräche: 3 · Ø 4:12 min
Ergebnisse: no_answer 5, voicemail 3, offer_promised 1, …
Angebote: 1 · 1.490,00 € netto
Zahlungen: 0
Fehler: 0 kritisch, 1 Fehler, 2 Warnungen · offen insgesamt: 1
```

Die Zahlen sind Beispiele. „(+N Test)“ heißt: so viele Testdaten zusätzlich, nicht in der Hauptzahl. „offen insgesamt“ zählt offene Einträge der Stufen Fehler und Kritisch ohne Testdaten.

**Offene Fragen (#611, in n8n seit 2026-12-24):** Konnte die Agentin eine Frage nicht beantworten, steht sie am Anruf in `Offene Fragen`. Der Tagesbericht nennt neue Fragen im Zeitraum einmal, höchstens 10 (`Offene Fragen (neu im Zeitraum):`), vollständig und ohne 300-Zeichen-Cut. Die Agentin soll keine Namen nennen; der Code entfernt Links (auch nackte Domains) und Nummern. E-Mail-Adressen bleiben im Klartext (Entscheidung Owner, 2026-12-24). Das Feld in Airtable ist angelegt. Echte Fragen kommen erst im Telefonie-Betrieb an (Prüfung: #495). Das Konzept für Mailanhänge in R2 steht in [ADR-0040](../adr/0040-mailanhaenge-in-r2.md), ohne Umsetzung.

**Was tun:**

| Zeile | Achten auf |
| --- | --- |
| Anrufe, Gespräche | Plötzlich 0 an einem Werktag: Wählbetrieb gestoppt? Voice Control, Kachel „Wählbetrieb laut Config“ |
| Ergebnisse | viele `failed`: technisches Problem, Issue anlegen. `no_answer` enthält auch Personen, die mitten im Gespräch aufgelegt haben |
| Fehler | „offen insgesamt“ größer 0: Fehler-Log ansehen und erledigen |

### Teil „Kampagnen“ und „Hinweise“

**In n8n seit 2026-12-14** (#223, erster Bericht am 2026-12-15); die Textversion der Kampagne seit 2026-12-22 (#224). Unter dem Bericht kommt je laufender Kampagne eine Zeile mit Zustand, wählbaren Leads und Zahlen, dazu Hinweise:

| Hinweis | Was tun |
| --- | --- |
| 🟡 Kampagne endet bald (in höchstens 7 Tagen) | `Ende` verlängern oder das Ende vorbereiten ([01](01-kampagnen.md), Schritt 5) |
| 🟡 Aktion läuft aus (in höchstens 7 Tagen) | Aktion verlängern oder auslaufen lassen. Nach dem Ende gibt es zu ihren Angeboten keine Follow-ups mehr |
| 🟡 Kampagne ohne wählbare Leads | Leads nachladen oder Kampagne pausieren |
| 🟡 Aktiv ohne Testlauf (#224) | Zu einem aktiven Leitfaden gibt es keinen Testanruf mit Gespräch. Testen, bevor weiter gewählt wird, oder die Kampagne pausieren ([Regeln je Status](../kampagnen/STATUS-REGELN.md)) |
| 🟡 Kampagnentext, Aktionstext oder Rückruf-Text ohne Testlauf (#224, in n8n seit 2026-12-22) | Der Text wurde geändert oder ist neu, und mit dieser Fassung gab es noch keinen Testanruf (beim Rückruf-Text: keinen Test-Rückruf). Testen; die Kampagne darf dabei weiterlaufen ([Regeln je Status](../kampagnen/STATUS-REGELN.md), Abschnitt 6) |
| Leitfaden fehlt | Leitfaden prüfen; kommt zusätzlich als Alert |
| Kampagne ungültig | Angabe korrigieren; kommt zusätzlich als Alert |
| „Testbetrieb: gewählt werden nur Test-Leads. Grund: …“ | kein Fehler, solange der Testbetrieb gewollt ist |

Die 7 Tage und die Stufen sind ein Vorschlag und **nicht entschieden** ([`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Offen (Denis)“). Einzelheiten: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 1.5.

Nicht im Tagesbericht gemeldet werden ein erreichtes Tageslimit und das Scraping-Limit (#217, #233). Einen erreichten Kostendeckel meldet der Alert (#223, in n8n seit 2026-12-22).

## Not-Stopp

**Im Zweifel: zuerst stoppen, dann aufschreiben.** Uhrzeit notieren.

| Lage | Wo | Was | Stoppt | Stoppt nicht |
| --- | --- | --- | --- | --- |
| **Unklar oder eilig** | Voice Control → „Steuerung“ → Wählbetrieb → **„Ausschalten“**. Falls der Schalter gesperrt ist oder das Speichern scheitert (der Schreib-Token ist seit dem 2026-12-14 gesetzt, ein Schalten ist laut Runbook aber noch nicht geprüft): Airtable → `Config` → Zeile `dial_enabled` → `Wert` = `false` | Kill-Switch | alle neuen Anrufe aller Kampagnen, spätestens nach 2 Minuten | laufende Gespräche, Rückrufe von Kunden, Follow-up-Mails, Rabatte in laufenden Gesprächen |
| Eine Kampagne ist falsch ⏳ | Voice Control → „Pausieren“, oder Interface → Status `Pausiert` | Kampagne pausieren | neue Anrufe dieser Kampagne ab dem nächsten Lauf | alles aus der Zeile darüber |
| Falscher Rabatt ⏳ | Interface → Aktionen → `Aktiv` aus | Aktion aus | den Rabatt ab dem nächsten Angebot | schon angelegte oder verschickte Angebote |
| Falsche Rechnungen drohen | Airtable → `Config` → `payment_enabled` → `false` | Zahlungen aus | neue Rechnungen | schon verschickte Rechnungen |
| Ein Gespräch muss sofort enden | LiveKit-Dashboard → Projekt → Rooms → Raum `call-…` beenden | – | dieses Gespräch | – |
| Airtable nicht erreichbar | n8n → Dispatcher deaktivieren | – | den Dispatcher ganz | – |

⏳ = galt bis zur Veröffentlichung des Dispatchers. Er ist seit dem 2026-12-23 in n8n aktiv und veröffentlicht (dort gelesen); gewählt wird nur bei eingeschaltetem Wählbetrieb. Die Stellen mit ⏳ sind danach noch nicht einzeln nachgeprüft (#281).

Quellen: [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), 4.1; [`kill-switch.md`](../runbooks/kill-switch.md); [`incident.md`](../runbooks/incident.md), Abschnitt 1.

**Danach:**

1. Lage erfassen und nur IDs notieren, keine Gesprächsinhalte oder Kontaktdaten ([`incident.md`](../runbooks/incident.md), Abschnitt 2).
2. Denis informieren. Bei Verdacht auf eine Datenpanne sofort ([`SECURITY.md`](../../SECURITY.md)).
3. Issue anlegen.
4. **Wieder einschalten** nach behobener Ursache und „bestätige“ von Denis: in Airtable oder in Voice Control mit „Einschalten“ (seit #510). Nach einem automatischen Stopp zuerst `Beschreibung` in `Config` zurücksetzen; Voice Control nimmt das Einschalten zurück, wenn gleichzeitig ausgeschaltet wird: [`kill-switch.md`](../runbooks/kill-switch.md), „Wieder freigeben“.

Ob Adel oder Claude im Notfall ohne Rückfrage stoppen dürfen, ist **nicht geregelt** ([`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 5, Frage 1).
