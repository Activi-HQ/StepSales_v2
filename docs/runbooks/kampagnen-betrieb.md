# Runbook: Kampagnen-Betrieb (#227)

- **Stand:** 2026-12-10; Abschnitt 0 am 2026-12-14 nachgezogen.
- **Quelle:** Quelltext auf `main`, Commit `b6d3da2`. Alle Zeilenangaben sind gegen diesen Stand gelesen (zuerst gegen `690cd53`; die neun zitierten Dateien unter `n8n/workflows/src/` sind in beiden Ständen gleich). Dazu [ADR-0028](../adr/0028-kampagnen-modell.md), [ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md), [`airtable/schema.md`](../../airtable/schema.md) (Abschnitt „Kampagnen“), [`n8n/workflows/README.md`](../../n8n/workflows/README.md), [`AGENTS.md`](../../AGENTS.md).
- **Nicht geprüft:** kein Live-System. Was in Airtable steht, was in n8n läuft und was auf LiveKit deployt ist, wurde für dieses Runbook nicht gelesen.
- **Abgrenzung:** Wo im Airtable-Interface geklickt wird, steht in [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md). Dieses Runbook sagt, **wer** einen Schritt auslösen darf, ob er „bestätige“ braucht, **was** er laut Quelltext bewirkt und **woran** man die Wirkung erkennt. Sicherung und Wiederherstellung: [`backup-wiederherstellung.md`](backup-wiederherstellung.md).

## 0. Zuerst lesen: Was heute wirkt

Stand am 2026-12-24 laut [`n8n/workflows/README.md`](../../n8n/workflows/README.md) (Abschnitte „Stand in n8n“) und [`deploy.md`](deploy.md):

| Teil | Stand |
| --- | --- |
| Dispatcher mit den Kampagnen-Regeln (#212) | in n8n **aktiv**, Code gleich `main`. Er wählt nicht, solange `Config.dial_enabled` = `false` ist |
| „Leads aus Firmen“ mit Zuordnung und Lead-Regeln (#215, #216) | in n8n, Code gleich `main`, inaktiv, Start nur von Hand |
| Tagesbericht je Kampagne (#223, #224, #233) | seit dem 2026-12-14 in n8n veröffentlicht |
| Aktionen in „Agent-Tools“ (#213), Kampagne im „Inbound“ (#214), Mail-Vorlagen je Kampagne in „Mail senden“ (#231) | in n8n aktiv |
| Follow-ups je Kampagne (#231) | in n8n, „Follow-up-Sequenz“ ist inaktiv |
| Kampagnen-Import (#245) | **aktiv** seit 2026-12-25, bisher nur mit Testdaten gelaufen |
| Agents auf LiveKit | seit dem 2026-12-24 auf `main` `5287389`, mit dem Kampagnen-Teil, im Web-Test |

In n8n und Airtable `Config` am 2026-12-24 gelesen (nur lesend). Das Live-Nehmen (#281) ist abgeschlossen; der Go-Live ist #180.

Das heißt für dieses Runbook:

- Jeder Schritt mit dem Vermerk **„wirkt erst im Wählbetrieb (#180)“** ist in n8n übernommen und wirkt, sobald `dial_enabled` = `true` ist und die Agents im Telefonie-Betrieb laufen. Ob es in n8n so läuft, ist nicht geprüft.
- **Solange `Config.dial_enabled` = `false` ist, wählt niemand,** mit oder ohne Kampagne. `Kampagnen.Status` hat bis dahin keine Wirkung auf das Wählen. Der Kill-Switch ([`kill-switch.md`](kill-switch.md)) bleibt der Stopp für alles.
- Pflegen kann man die vier Tabellen schon jetzt: Sie sind laut `schema.md` seit dem 2026-12-10 in Airtable angelegt, unabhängig von n8n.

## 1. Regeln aus dem Quelltext

Alle Regeln in diesem Abschnitt **wirken erst im Wählbetrieb (#180)**.

### 1.1 Wann „läuft“ eine Kampagne

Es gibt zwei Stellen. Sie prüfen nicht dasselbe.

| Stelle | Die Kampagne läuft, wenn | Beleg |
| --- | --- | --- |
| Wählen (Dispatcher) | `Status` = `Aktiv` (bei `Test` nur für Leads mit `Testdaten`), `Rechtsgrundlage` gesetzt, `Start` gesetzt und erreicht, `Ende` leer oder nicht vorbei. Der Tag zählt in `Config.timezone` | [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts), Node „Select calls“, Funktion `running`, Z. 248–249 |
| Neue Leads zuordnen („Leads aus Firmen“) | `Status` = `Aktiv` (bei `Test` nur für Testdaten), `Start` gesetzt und erreicht, `Ende` leer oder nicht vorbei. **`Rechtsgrundlage` wird hier nicht geprüft** | [`lead-core.js`](../../n8n/workflows/src/lib/lead-core.js), Funktion `campaignOpen`, Z. 800–804 |

Damit der Dispatcher einen Lead wirklich wählt, muss zusätzlich stimmen:

| Bedingung | Beleg |
| --- | --- |
| Die Kampagne ist gültig: `Kampagnen-ID` im Format (Großbuchstaben, Ziffern, Unterstrich, 3 bis 40 Zeichen), `Kampagne` und `Produkt` vorhanden und nicht zu lang; `Rufnummer` und `SIP-Trunk` beide leer oder beide gültig (#243) | `dispatcher.ts`, `campaignOk` und `lineOk` |
| Es gibt einen gültigen Leitfaden der Kampagne mit `Status` = `Aktiv` (bei `Test` nur für Testdaten-Leads) | `dispatcher.ts`, `guideOk` Z. 257–261, `pickGuide` Z. 265–270 |
| Die Grenzen der Kampagne sind nicht erreicht: `Anteil Leitungen %` und `Tageslimit Anrufe`. Der Wert `0` heißt: keine Leitung bzw. kein Anruf | `dispatcher.ts`, `lineCap` Z. 307–311, `dayCap` Z. 312 |
| Der Lead hat eine Kampagne im Status `Aktiv` oder `Test`. Leads ohne `Kampagne` oder aus anderen Kampagnen liest der Dispatcher nicht (#519) | `dispatcher.ts`, Nodes „Lead filter“, „Find eligible leads“ und „Find priority leads“ |
| Alle Sperren ohne Kampagnen-Bezug: `Config.dial_enabled`, Anrufzeiten, Sperrtage, Testbetrieb, `Wählbar`, DNC, Telefon, Versuche | `dispatcher.ts`, Node „Gate“ Z. 70–83; [`kill-switch.md`](kill-switch.md) |

Die Formel `Kampagnen.Läuft gerade` in Airtable ist nur Anzeige. Sie prüft weder `Rechtsgrundlage` noch den Leitfaden und ist mit einer aktiven Kampagne nicht ausprobiert (`schema.md`, „Offen und Annahmen“). Für das Wählen zählt nur die Rechnung in n8n.

### 1.2 Was ein Status bedeutet

Der Quelltext fragt an allen Stellen nur: Ist der Status `Aktiv`, oder ist er `Test` und der Lead hat `Testdaten`? Alles andere heißt „läuft nicht“.

| Status | Neue Leads zuordnen | Wählen | Rückruf des Kunden (Inbound) |
| --- | --- | --- | --- |
| `Entwurf` | nein | nein | neutraler Ablauf ohne Kampagnen-Block |
| `Test` | nur Testdaten | nur Leads mit `Testdaten` | Kampagnen-Block nur für Leads mit `Testdaten` |
| `Aktiv` | ja | ja | Kampagnen-Block |
| `Pausiert` | nein | nein | neutraler Ablauf |
| `Beendet` | nein | nein | neutraler Ablauf |

Belege: „Find campaigns“ liest nur `Aktiv` und `Test` (`dispatcher.ts` Z. 164); „Kampagnen lesen“ ebenso ([`leads-aus-firmen.ts`](../../n8n/workflows/src/leads-aus-firmen.ts) Z. 1025); Inbound gibt ohne laufende Kampagne `null` zurück ([`inbound.ts`](../../n8n/workflows/src/inbound.ts), `campaignFor`, Z. 96).

**`Pausiert` und `Beendet` unterscheidet der Quelltext nicht.** Kein Workflow liest einen der beiden Werte. Der Unterschied ist nur eine Auskunft für Menschen. Kein Workflow schreibt in `Kampagnen`, `Leitfäden`, `Aktionen` oder `Lead-Regeln`: Ein Status ändert sich nie von selbst, auch nicht nach `Ende`. Einzige Ausnahme im Quelltext seit #245: Der Kampagnen-Import legt neue Datensätze als Entwurf an (Abschnitt 3.1a); einen Status ändert auch er nie.

### 1.3 Was beim Pausieren oder Beenden passiert

| Thema | Was der Quelltext tut | Beleg |
| --- | --- | --- |
| Neue ausgehende Anrufe | Ab dem nächsten Dispatcher-Lauf keine mehr für diese Kampagne | `dispatcher.ts` Z. 319 |
| Dispatcher-Lauf, der gerade läuft | Liest den Status der Kampagne **nicht** noch einmal. Er kann noch einen Anruf starten. Ein zweites Mal gelesen wird nur `dial_enabled` | `dispatcher.ts`, „Re-check kill switch“ Z. 465, „Confirm reservation“ Z. 493 ff. |
| Laufende Gespräche | Laufen weiter. Der Leitfaden steht seit Gesprächsbeginn fest | [ADR-0028](../adr/0028-kampagnen-modell.md), „Weg zur Agentin“ |
| Leads der Kampagne | **Können wechseln** (gewollt: Denis, 2026-12-22, #215, bestätigt 2026-12-26): Beim nächsten Lauf von „Leads aus Firmen“ kommt ein Lead in eine andere laufende Kampagne, wenn er zu ihr passt, auch mit niedrigerer Priorität. Nach dem Fortsetzen kommt er nur zurück, wenn diese Kampagne nach Priorität gewinnt. Passt keine andere, behält er `Leads.Kampagne`, wird bis zum Fortsetzen nicht gewählt und ist danach wieder an der Reihe | `lead-core.js`, `campaignMove`; [Chronik](../../n8n/workflows/CHRONIK.md), „Wechsel“ |
| Vereinbarter Zweittermin | Wird **nicht** gewählt: Die Prüfung der Kampagne kommt vor der Prüfung des Termins. 45 Minuten nach Beginn setzt der Ergebnisabgleich den Termin auf `rescheduled`, den Lead auf `Wählbar` = aus und schreibt eine `Fehlernotiz` | `dispatcher.ts` Z. 319 vor Z. 325; [`ergebnisabgleich.ts`](../../n8n/workflows/src/ergebnisabgleich.ts) Z. 115–119, Z. 193 |
| Vereinbarter Rückruf | Wird nicht gewählt. Der Ergebnisabgleich schreibt nach `Config.callback_overdue_minutes` einen Eintrag ins Fehler-Log | `dispatcher.ts` Z. 319; `ergebnisabgleich.ts`, „Find overdue callbacks“ Z. 229 ff. |
| Follow-up-Mails (FU1 bis FU3) | **Laufen weiter.** Die Follow-up-Sequenz kennt keine Kampagne und keinen Kill-Switch. Sie schreibt je Lead zum neuesten verschickten Angebot, wenn es `Status` = `sent` hat, der Lead offen ist und kein DNC hat | [`follow-up-sequenz.ts`](../../n8n/workflows/src/follow-up-sequenz.ts) Z. 37, Z. 63, Z. 112 |
| Aktionen im Angebot | **Gelten weiter.** `create_offer` und `kanaele_empfehlen` prüfen die Aktion, nicht den Status der Kampagne. Das betrifft laufende Gespräche und Rückrufe | [`agent-tools.ts`](../../n8n/workflows/src/agent-tools.ts), `pickAktion`, Z. 42–68, Aufruf Z. 412 |
| Abruf neuer Anzeigen (TheirStack) | Seit #217 (in n8n seit dem 2026-12-24, Workflow inaktiv): `Pausiert` und `Beendet` werden ausgelassen. Abgerufen wird je Lead-Regel mit `Aktiv` und `Scraping aktiv` | [`theirstack-core.js`](../../n8n/workflows/src/lib/theirstack-core.js), Funktion `theirStackCaps` |
| Rechnungen und Zahlung | Unverändert. Schalter dafür ist `Config.payment_enabled` | [`zahlung.ts`](../../n8n/workflows/src/zahlung.ts) Z. 98 |

### 1.4 Ab wann eine Änderung wirkt

| Änderung | Wirkt | Beleg |
| --- | --- | --- |
| Status, Zeitraum, Grenzen einer Kampagne; Leitfaden; Hinweis einer Aktion | Ab dem nächsten Dispatcher-Lauf. Der Dispatcher läuft alle 2 Minuten (Mo bis Fr, 8 bis 17 Uhr) und nach jedem Anrufende. Er liest die drei Tabellen bei jedem Lauf neu | `dispatcher.ts` Z. 19, Z. 27, Z. 160–192 |
| Rabatt einer Aktion | Ab dem nächsten Aufruf von `create_offer` oder `kanaele_empfehlen`, auch in einem laufenden Gespräch | `agent-tools.ts`, „Offer: find actions“ Z. 349, „Channels: find actions“ Z. 1209 |
| Leitfaden in einem laufenden Gespräch | Gar nicht mehr | ADR-0028 |

### 1.5 Hinweise je Kampagne im Tagesbericht (#223)

**In n8n seit 2026-12-14** (Chronik (`n8n/workflows/CHRONIK.md`), „Übernahme Tagesbericht“; erster Lauf am 2026-12-15). Seitdem zeigt der Tagesbericht (Mo bis Fr, 07:30 Uhr) je laufender Kampagne Zustand, wählbare Leads und die Zahlen des Vortags. Für Kampagnen, die für echte Leads laufen, gibt es sechs Hinweise (der sechste seit #224):

| Hinweis | Bedeutung | Was tun |
| --- | --- | --- |
| Kampagne endet bald | `Ende` liegt in höchstens `Config.kampagne_ende_warn_tage` Tagen (Vorgabe 7) | `Ende` verlängern oder das Ende vorbereiten (Abschnitt 3.6) |
| Aktion läuft aus | `Gültig bis` einer aktiven Aktion liegt in höchstens `Config.aktion_ende_warn_tage` Tagen (Vorgabe 7) | Aktion verlängern oder auslaufen lassen (Abschnitt 3.7). Nach dem Ende gibt es zu ihren Angeboten keine Follow-ups mehr (Chronik (`n8n/workflows/CHRONIK.md`), „Mail-Vorlagen und Follow-ups je Kampagne“, #231; ebenfalls nur Quelltext) |
| Kampagne ohne wählbare Leads | Die Kampagne läuft, aber kein echter Lead ist wählbar | Leads nachladen oder die Kampagne pausieren |
| Leitfaden fehlt | Die Kampagne läuft, aber es gibt keinen gültigen Leitfaden im Status `Aktiv`, oder ein Teil der wählbaren Leads hat keinen. Diese Leads wählt der Dispatcher nicht (Abschnitt 1.1) | Leitfaden nach Abschnitt 3.8 prüfen: Status, Pflichtfelder, Format von `Einwände`, `Version` |
| Kampagne ungültig | Die Kampagne hat den Status `Aktiv`, aber eine Pflichtangabe fehlt oder ist ungültig: `Kampagnen-ID`, `Kampagne`, `Produkt`, `Ziel` oder `Rufnummer` ohne passenden `SIP-Trunk` (Abschnitt 1.1, `campaignOk`). Der Dispatcher wählt keinen ihrer Leads. Im Bericht steht „läuft nicht (Angaben der Kampagne ungültig)“ | Die Angabe korrigieren, die die Meldung nennt: `Kampagnen-ID` aus Großbuchstaben, Ziffern und Unterstrich (3 bis 40 Zeichen), `Kampagne` höchstens 120 Zeichen, `Produkt` vorhanden und höchstens 600 Zeichen, `Ziel` höchstens 600 Zeichen |
| Aktiv ohne Testlauf (#224) | Die Kampagne läuft für echte Leads, aber zu einem Leitfaden, den echte Leads bekämen, gibt es keinen Testanruf mit Gespräch (gleiche Kampagne, gleicher Einsatz, gleiche Version). Stufe `warn` | Den Leitfaden nach Abschnitt 3.2 testen. Bis dahin entscheidet Denis, ob die Kampagne pausiert wird. Regeln: [`docs/kampagnen/STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md) |
| Kampagnentext, Aktionstext, Rückruf-Text ohne Testlauf (#224, in n8n) | Zur aktuellen Fassung von `Produkt` und `Ziel`, vom Hinweis der Aktion oder von den eigenen Rückruf-Texten gibt es keinen Testanruf mit Gespräch. Die Meldung nennt die Kennung der Fassung. Stufe `warn` | Mit einem Test-Lead testen, beim Rückruf-Text die Inbound-Nummer anrufen. Regeln: `STATUS-REGELN.md`, Abschnitt 6 |

- Jeder Hinweis steht einmal im `Fehler-Log` und jeden Werktag im Bericht, solange er gilt. „Leitfaden fehlt“ und „Kampagne ungültig“ haben die Stufe `error` und kommen deshalb zusätzlich einmal über „Alert“. Die Stufen und die 7 Tage sind ein Vorschlag (Chronik (`n8n/workflows/CHRONIK.md`), „Offen“).
- Ist der Anlass behoben, im `Fehler-Log` `Erledigt` setzen. Der Eintrag verschwindet nicht von selbst. Tritt derselbe Zustand später wieder auf und der alte Eintrag ist noch offen, kommt **kein** neuer Eintrag.
- Der Hinweis kommt höchstens einen Werktag nach dem Ereignis, nicht sofort.
- **Testbetrieb:** Ist `Config.test_mode` nicht `false`, ist kein Kanal anbietbar (#219) oder fehlt `Config.anzeigenummer`, steht im Bericht „Testbetrieb: gewählt werden nur Test-Leads“ mit dem Grund, und echte Leads sind als „im Testbetrieb nicht gewählt“ ausgewiesen. Steht dort „Testbetrieb unklar“, waren die Kanäle nicht lesbar: im Dashboard nachsehen. Der Testbetrieb allein löst keinen Hinweis aus.
- Nicht gemeldet wird: ein erreichtes `Tageslimit Anrufe` (#233). Kostendeckel des Scrapings: seit #217 bei Webhook und Zeitplan als `error` im Fehler-Log; „Alert“ macht daraus eine eigene Meldung „Kostendeckel erreicht“ je Lead-Regel und Monat (#223). Beides ist in n8n, der Abruf selbst ist noch inaktiv.

## 2. Wer darf was

| Regel | Quelle |
| --- | --- |
| Zugang zum Interface „Kampagnen-Verwaltung“ haben Denis und Adel, mit derselben Rolle | [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md); ADR-0029, Entscheidung 7 |
| Den Wortlaut eines Leitfadens bestimmt und gibt Denis frei | [ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md) („Prompting liegt beim Owner“); `schema.md`, Tabelle `Leitfäden` |
| Rechtsgrundlage, Preise und Rabatte kommen von Denis. Niemand erfindet sie | `AGENTS.md` §4; `schema.md`, Feld `Rechtsgrundlage` |
| Claude und andere Coding-Agents schreiben nur nach „bestätige“ in die Produktions-Base | `AGENTS.md` §4 |
| Echte Anrufe an externe Nummern nur nach „bestätige“ | `AGENTS.md` §4 |

Ob Adel einen Kampagnen-Schritt ohne „bestätige“ von Denis auslösen darf, steht nirgends. In der Tabelle unten heißt das „nicht geregelt“ und steht als Frage 1 in Abschnitt 5.

Nachtrag 2026-12-10: Ein „bestätige“ von Adel gilt wie das von Denis (`AGENTS.md` §4; Entscheidung Denis, Chat, 2026-12-10, 21:29 Uhr). Wo dieses Runbook ein „bestätige“ von Denis verlangt, genügt das von Adel.

## 3. Abläufe

Die Klicks stehen in [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md), Abschnitt „Abläufe“. Hier steht das Drumherum.

| Schritt | Wer darf auslösen | Braucht „bestätige“ von Denis | Wirkt erst im Wählbetrieb (#180) |
| --- | --- | --- | --- |
| 3.1 Anlegen (`Entwurf`) | Denis; Adel: nicht geregelt; Claude nur mit Freigabe | Claude: ja. Adel: nicht geregelt | nein |
| 3.2 Testen (`Test`, Testanruf) | wie 3.1 | ja: Der Testanruf braucht `dial_enabled` = `true` | ja |
| 3.3 Aktivieren (`Aktiv`) | Denis | ja: Es folgen echte Anrufe an externe Nummern | ja |
| 3.4 Pausieren (`Pausiert`) | Denis; Adel: nicht geregelt; Claude nur mit Freigabe | Claude: ja (`AGENTS.md` §4 nennt keine Ausnahme für den Notfall). Adel: nicht geregelt, siehe Frage 1 | ja |
| 3.5 Fortsetzen (`Aktiv`) | wie 3.3 | ja | ja |
| 3.6 Beenden (`Beendet`) | wie 3.4 | wie 3.4 | ja |
| 3.7 Aktion anlegen | Prozent und Zeitraum kommen von Denis | Claude: ja. Sonst nicht geregelt | ja |
| 3.8 Leitfaden ändern | Wortlaut: Denis | Freigabe des Wortlauts durch Denis; ob das Wort „bestätige“ nötig ist: nicht geregelt, Frage 9 | ja |

### 3.1 Kampagne anlegen

1. Fragen der Aufnahme beantworten: [`docs/kampagnen/AUFNAHME.md`](../kampagnen/AUFNAHME.md), am einfachsten mit dem Skill `stepsales-neue-kampagne`. Den Import der Datei gibt es seit dem 2026-12-10 als Quelltext (#245); in n8n ist er nicht angelegt. Bis zur Übernahme wird von Hand angelegt. Was der Import danach tut: Abschnitt 3.1a.
2. Im Interface die Kampagne im Status `Entwurf` anlegen, dann Leitfaden und Lead-Regel verknüpfen ([`kampagnen-verwaltung.md`](kampagnen-verwaltung.md)).
3. Eine Kampagne mit offenen Punkten bleibt `Entwurf` (`AUFNAHME.md`, Abschnitt 12).

**Wirkung:** keine. Kein Workflow liest eine Kampagne im Status `Entwurf` (Abschnitt 1.2).
**Daran erkennt man es:** Der Datensatz steht in der Spalte „Entwurf“. `Läuft gerade` zeigt „nein“.
**Achtung:** Eine Lead-Regel mit `Aktiv` und `Scraping aktiv` wird beim Abruf auch dann verwendet, wenn die Kampagne `Entwurf` ist (Abschnitt 1.3, letzte Zeilen). Beim Anlegen deshalb `Scraping aktiv` aus lassen, bis der Abruf gewollt ist.

### 3.1a Kampagne aus der Aufnahme-Datei importieren (#245)

**In n8n angelegt (2026-12-24), inaktiv, bisher nur mit Testdaten gelaufen** ([`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Kampagnen-Import“). Dieser Abschnitt beschreibt, was der Quelltext kann. Vertrag: [`docs/contracts/kampagnen-import.md`](../contracts/kampagnen-import.md).

| Frage | Antwort aus dem Quelltext | Beleg |
| --- | --- | --- |
| Wer darf auslösen | Denis und Adel (Entscheidung Denis, 2026-12-22). Ein Schreiblauf nimmt als `ausgeloest_von` nur `Denis` oder `Adel`. Das ist eine Angabe, kein Nachweis: Das Secret des Webhooks bekommen deshalb nur die beiden | `kampagnen-import-core.js`, `KI_AUSLOESER` |
| Wo liegt die Datei | Als Anhang an der Kampagne, `Kampagnen.Aufnahme-Datei` (Entscheidung Denis, 2026-12-22). Das Feld ist seit dem 2026-12-22 angelegt; der Workflow steht noch nicht in n8n | `kiDecide`, `kiFileRow` |
| Braucht „bestätige“ | Ja für Claude und andere Coding-Agents: Ein Schreiblauf schreibt in die Produktions-Base (`AGENTS.md` §4). „Nur prüfen“ schreibt nichts, liest aber vier Tabellen | `AGENTS.md` §4 |
| Was passiert ohne Schalter | Nur Prüfung und Vorschau. Geschrieben wird nur mit `nur_pruefen` = `false` | `kampagnen-import-core.js`, `kiRequest` |
| Was wird angelegt | Kampagne und Leitfäden mit `Status` = `Entwurf`, eine Lead-Regel und Aktionen mit `Aktiv` = aus, `Scraping aktiv` = aus. `Rechtsgrundlage` und `Version` bleiben leer | `kampagnen-import-core.js`, `kiPlan` |
| Wirkung auf Wählen, Leads, Abruf, Angebote | keine. Dispatcher, „Leads aus Firmen“, TheirStack-Abruf und `create_offer` greifen nichts davon auf | Abschnitt 1.2; `agent/tests/test_n8n_kampagnen_import.py`, Tests unter „Der Import aktiviert nichts“ |
| Kampagnen-ID gibt es schon | Ohne Wahl wird nichts geschrieben. Mit `fehlendes_ergaenzen` nur Fehlendes anlegen, leere Felder füllen und die Datei anhängen, wenn genau diese fehlt. Status nicht `Entwurf`: nie | `kiDecide` |
| Woran man es erkennt | Fehler-Log: `Kampagnen-Import: <Kampagnen-ID> angelegt (Entwurf)`; an der Kampagne die Notiz `Import abgeschlossen: …` | `kiLogRow`, `kiDecide` |

**Anders als beim Anlegen von Hand:** Die Lead-Regel kommt mit `Aktiv` = aus an. Die Achtung aus 3.1 (Abruf trotz „Entwurf“) trifft eine importierte Regel deshalb erst, wenn ein Mensch `Aktiv` und `Scraping aktiv` einschaltet.

**Pflicht: nur ein Lauf zugleich.** Zwei gleichzeitige Schreibläufe können dieselbe Kampagne oder dieselben Leitfäden, Lead-Regeln und Aktionen doppelt anlegen: Beide lesen den Bestand, bevor einer schreibt, und Airtable kennt kein eindeutiges Feld. Der Quelltext verhindert das nicht. Der Einstellungsdialog des Workflows in n8n bietet keine solche Grenze (gelesen am 2026-12-24). Die n8n-Doku „Concurrency control“ (gelesen 2026-12-10) nennt nur eine Grenze für die ganze Instanz (`N8N_CONCURRENCY_PRODUCTION_LIMIT`, gilt für alle Läufe aus Webhooks und Triggern, Vorgabe aus) und keine Einstellung je Workflow; die Grenze der Instanz würde auch Agent-Tools und Inbound bremsen und ist deshalb kein Ersatz. Solange es keine technische Sperre gibt: Den Import löst immer nur eine Person aus und wartet die Antwort ab; ein Aufrufer in #220 oder #221 sperrt seinen Knopf, bis die Antwort da ist. Doppelte Datensätze erkennt man daran, dass der nächste Aufruf `kampagnen_id_nicht_eindeutig` meldet. Schritte der Übernahme: [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Kampagnen-Import“.

**Nach dem Import von Hand, bevor getestet werden kann:** `Kampagnen.Rechtsgrundlage` setzen, je Leitfaden `Version` eintragen, Lead-Regel und Aktionen einschalten. Dann weiter mit 3.2.

**Wenn der Import mittendrin stehen bleibt:** Die Antwort hat Status 500 und nennt unter `geschrieben` die Datensatz-IDs. Im Fehler-Log steht `Kampagnen-Import: <Kampagnen-ID> UNVOLLSTÄNDIG, Schritt <schritt>` (Stufe `error`, kommt als Alert). An der Kampagne steht die Notiz `Import unvollständig: …`. Alles Angelegte ist ohne Wirkung. Dann entweder denselben Aufruf mit `bei_vorhandener_kampagne` = `fehlendes_ergaenzen` wiederholen oder die genannten Datensätze in Airtable von Hand löschen. Der Import löscht nichts; Löschen in der Produktions-Base braucht für Claude ein „bestätige“.

### 3.2 Kampagne testen

**Wirkt erst im Wählbetrieb (#180).** Ein Leitfaden aus Airtable lässt sich nur mit einem Testanruf prüfen. Der Web-Test im Browser nimmt den Entwurf von Kampagne 1 aus dem Code, nicht Airtable ([`deploy.md`](deploy.md), „Deploy mit Kampagnen“).

Voraussetzungen, alle aus dem Quelltext:

1. Kampagne: `Status` = `Test`, `Start` erreicht, `Rechtsgrundlage` gesetzt, `Kampagnen-ID`, `Kampagne` und `Produkt` gefüllt.
2. Leitfaden der Kampagne: `Status` = `Test` oder `Aktiv`, alle Pflichtfelder, keine Grenze überschritten ([06 Kampagnen](../technik/06-kampagnen.md), Abschnitt 2).
3. Test-Lead: `Testdaten` = an, `Kampagne` verknüpft, `Wählbar` = an, `Telefon` ist eine interne Testnummer im Format `+49…`.
4. `Config.test_mode` bleibt `true`. Dann kommen nur Leads mit `Testdaten` in Frage.
5. Dispatcher in n8n veröffentlicht, Agent mit Kampagnen-Code und Telefonie deployt. Der Dispatcher ist veröffentlicht; der Telefonie-Betrieb gehört zu #180 und braucht ein eigenes „bestätige“.
6. `Config.dial_enabled` = `true` nur für die Dauer des Tests ([`kill-switch.md`](kill-switch.md), „Wieder freigeben“).

Danach die Szenarien nach [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md) fahren: die Kampagnen-Szenarien KA01 bis KA08 und die Basis-Szenarien ([`SCENARIOS.md`](../testing/SCENARIOS.md), Pflichttests in [`STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md), Abschnitt 3). Bewertet wird nur am Transkript ([ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md)).

**Daran erkennt man es:** In `Anrufe` steht eine neue Zeile mit `Kampagne`, `Strategie` = `<Kampagnen-ID>/<Einsatz>` und `Prompt-Version` = Version des Leitfadens (`dispatcher.ts` Z. 623–626). Im Agent-Log steht `call campaign` mit der `campaign_id` ([`deploy.md`](deploy.md), „Kontrolle danach“).
**Danach:** `dial_enabled` wieder auf `false`.

### 3.3 Kampagne aktivieren

**Wirkt erst im Wählbetrieb (#180).** Braucht „bestätige“ von Denis.

Vorher prüfen:

1. Die Tests aus 3.2 sind gelaufen und in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) eingetragen. Welche Szenarien Pflicht sind und was sonst vor „Aktiv“ erledigt sein muss: [`docs/kampagnen/STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md), Abschnitte 3 und 4 (#224). Fehlt der Testanruf, meldet es der Tagesbericht als „Aktiv ohne Testlauf“ (Abschnitt 1.5); verhindert wird der Wechsel nicht.
2. Mindestens ein Leitfaden der Kampagne hat `Status` = `Aktiv`. Ein Leitfaden im Status `Test` zählt für echte Leads nicht.
3. `Start`, `Rechtsgrundlage`, `Produkt`, `Kampagnen-ID` sind gesetzt. Fehlt die Rechtsgrundlage, wird nicht gewählt.
4. Die Leads haben die Kampagne. Die Zuordnung macht „Leads aus Firmen“. Der Lauf ist manuell und braucht ein eigenes „bestätige“ (Chronik (`n8n/workflows/CHRONIK.md`), „Kampagne am Lead“). Hinweis zur Lücke bei Kampagne 1: `schema.md`, „Startdatensätze“.
5. Die Sperren ohne Kampagnen-Bezug sind gewollt offen: `dial_enabled`, `test_mode`, anbietbare Kanäle (#219), `anzeigenummer` ([`kill-switch.md`](kill-switch.md), „Was automatisch stoppt“).

Dann `Status` auf `Aktiv` setzen.

**Daran erkennt man es:** Nach dem nächsten Dispatcher-Lauf in den Anrufzeiten stehen in `Anrufe` neue Zeilen mit dieser `Kampagne`. Kommt keine Zeile, die Bedingungen aus 1.1 der Reihe nach prüfen. Ein Leitfaden mit ungültigen Feldern wird still übergangen; eine Meldung gibt es dafür nicht (Chronik (`n8n/workflows/CHRONIK.md`), „Kampagnen im Dispatcher“).

### 3.4 Kampagne pausieren

**Wirkt erst im Wählbetrieb (#180).**

1. Vorher ansehen, wenn Zeit ist: offene Zweittermine (`Termine`, `Status` = `scheduled`) und Rückrufe (`Leads`, `Nächster Schritt` = `callback_agreed`) der Kampagne. Sie werden während der Pause nicht gewählt (Abschnitt 1.3).
2. `Kampagnen` → `Status` → `Pausiert`.

**Daran erkennt man es:** Nach dem nächsten Dispatcher-Lauf kommt in `Anrufe` keine neue Zeile mit dieser `Kampagne` mehr dazu. In n8n gibt „Select calls“ im Dispatcher keine Leads dieser Kampagne mehr aus.
**Was weiterläuft:** laufende Gespräche, Follow-up-Mails, Aktionen im Angebot, der Abruf (Abschnitt 1.3).

### 3.5 Kampagne fortsetzen

Wie 3.3. Vorher Leads ansehen, die der Ergebnisabgleich während der Pause gesperrt hat (`Wählbar` = aus, `Fehlernotiz` „Zweittermin … nicht gewählt“). Termine neu vereinbaren, dann `Wählbar` von Hand wieder setzen.

### 3.6 Kampagne beenden

**Wirkt erst im Wählbetrieb (#180).** Technisch dasselbe wie Pausieren (Abschnitt 1.2). Zwei Wege:

- `Ende` setzen: Der Tag in `Ende` ist der letzte Tag, an dem gewählt wird. Danach läuft die Kampagne nicht mehr, auch wenn `Status` weiter `Aktiv` zeigt.
- `Status` auf `Beendet` setzen: wirkt ab dem nächsten Lauf.

Von Hand zu erledigen, weil kein Workflow es tut:

1. `Status` auf `Beendet` setzen, auch wenn `Ende` schon vorbei ist. Sonst zeigt die Spalte „Aktiv“ eine Kampagne, die nicht läuft.
2. Aktionen der Kampagne: `Aktiv` aus. Sonst gelten sie bei Rückrufen weiter.
3. Lead-Regeln der Kampagne: `Scraping aktiv` aus. Sonst ruft der nächste Abruf weiter Anzeigen für sie ab.
4. Offene Zweittermine und Rückrufe klären (wie 3.4).

**Daran erkennt man es:** wie 3.4.
**Nicht geregelt:** was mit den Leads, den offenen Angeboten und den Follow-up-Mails einer beendeten Kampagne geschieht (Fragen 2 bis 6).

### 3.7 Aktion anlegen

**Wirkt erst im Wählbetrieb (#180).** Felder und Klicks: [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md). Regeln der Rechnung: [06 Kampagnen](../technik/06-kampagnen.md), Abschnitt „Aktionen“.

Was der Quelltext verlangt, damit die Aktion zählt (`agent-tools.ts`, `aktionenFuer` und `leadRabatt`):

- `Aktiv` = an und genau eine `Kampagne` verknüpft.
- Heute liegt zwischen `Gültig von` und `Gültig bis`. Ein leeres Datum heißt: auf dieser Seite offen.
- `Prozent` ist größer als 0. Je Kanal gilt der kleinere Wert aus `Prozent` und `Kanäle.Max Rabatt %` (#460). **Ist `Max Rabatt %` beim Kanal leer, gibt es dort trotz Aktion keinen Rabatt.**
- `Art` spielt für die Rechnung keine Rolle: Beide Werte wirken gleich, `Prozent` ist die Obergrenze (#460).
- `Gilt für` passt zum Lead und Kanal. Je nach Ebene sind `Portal`, `Kanal-Art` oder `Kanäle` zu füllen. Die Ebene `angebot` zählt nie. Passen mehrere Aktionen, zählt nur die speziellste: Kanal, Kanal-Art, Portal, Kampagne.

Für den Hinweis an die Agentin zählen nur die Ebenen `kampagne` und `portal`. `Info für die Agentin` darf höchstens 600 Zeichen haben, sonst gibt es keinen Hinweis (`dispatcher.ts`, `pickHint`, Z. 273–282).

**Daran erkennt man es:** Beim nächsten Angebot mit Rabatt für einen Lead dieser Kampagne liegt `Rabatt` höchstens beim erlaubten Wert und `Gültig bis` nicht nach dem Ende der Aktion (`agent-tools.ts`, „Offer: decide“). Eine Verknüpfung zur Aktion schreibt der Workflow seit #440 nicht mehr.
**Aktion beenden:** `Aktiv` aus. Das wirkt ab dem nächsten Angebot.

### 3.8 Leitfaden ändern

**Wirkt erst im Wählbetrieb (#180).** Eine Änderung am Leitfaden ist eine Änderung am Prompt (ADR-0028, „Regeln“). Sie folgt [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md) und bekommt einen Eintrag in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) (`AGENTS.md` §6).

**Nicht den aktiven Leitfaden überschreiben.** Jede Änderung an einem Datensatz mit `Status` = `Aktiv` geht ab dem nächsten Anruf an echte Kunden, ohne Test.

So geht es mit Test:

1. Den Leitfaden als neuen Datensatz anlegen: gleiche `Kampagne`, gleicher `Einsatz`, **höhere** `Version`, `Status` = `Test`. Bei mehreren Leitfäden mit gleichem Einsatz gewinnt die höchste Version (`dispatcher.ts`, `pickGuide`, Z. 268).
2. Testen wie in 3.2. Test-Leads bekommen die neue Fassung, echte Leads weiter die alte.
3. Nach der Freigabe durch Denis: neuen Leitfaden auf `Aktiv`, `Freigegeben am` und `Freigegeben von` füllen. Den alten auf `Archiv`.

**Daran erkennt man es:** `Anrufe.Prompt-Version` zeigt bei neuen Anrufen die neue Version.
**Achtung:** Ein Leitfaden mit einem ungültigen Feld wird still übergangen (Grenzen: [06 Kampagnen](../technik/06-kampagnen.md), Abschnitt 3). Dann nimmt der Dispatcher einen anderen aktiven Leitfaden mit gleichem Einsatz, sonst den mit Einsatz `standard`, sonst wählt er die Leads nicht. Zeigt `Prompt-Version` nach der Änderung weiter die alte Version, ist die neue ungültig.

## 4. Notfall: falscher Leitfaden oder falscher Rabatt ist live

Erst stoppen, dann aufschreiben ([`incident.md`](incident.md)).

### 4.1 Der schnellste Stopp

| Lage | Tabelle | Feld | Wert | Stoppt | Stoppt nicht |
| --- | --- | --- | --- | --- | --- |
| Unklar, oder es eilt | `Config` | Zeile `dial_enabled`, Spalte `Wert` | `false` | alle neuen ausgehenden Anrufe aller Kampagnen. Wirkt auch auf einen Lauf, der gerade läuft | laufende Gespräche, Rückrufe von Kunden, Angebote in laufenden Gesprächen, Follow-up-Mails |
| Eine Kampagne ist falsch | `Kampagnen` | `Status` | `Pausiert` | neue Anrufe dieser Kampagne ab dem nächsten Lauf; Rückrufe laufen neutral | einen Lauf, der gerade läuft; alles aus der Zeile darüber; Aktionen im Angebot |
| Ein Rabatt aus einer Aktion ist falsch | `Aktionen` | `Aktiv` | aus (Haken entfernen) | den Rabatt ab dem nächsten Angebot, auch in laufenden Gesprächen und bei Rückrufen | Angebote, die schon angelegt oder verschickt sind |
| Falsche Rechnungen drohen | `Config` | Zeile `payment_enabled`, Spalte `Wert` | `false` | neue Rechnungen | schon verschickte Rechnungen |

**Der Kill-Switch ist der schnellste und härteste Stopp für das Wählen.** Er ist ein Feld, gilt für alle Kampagnen und wird als einziger Schalter in einem laufenden Dispatcher-Lauf noch einmal gelesen. Einzelheiten und der noch härtere Weg (Dispatcher in n8n deaktivieren): [`kill-switch.md`](kill-switch.md).

**Kampagne pausieren ist der gezielte Stopp.** Die anderen Kampagnen wählen weiter. **Wirkt erst im Wählbetrieb (#180):** Vorher hat `Status` in n8n keine Wirkung, dann bleibt nur der Kill-Switch.

**Für einen falschen Rabatt reicht keiner der beiden.** Beide stoppen nur neue Anrufe. Den Rabatt stoppt `Aktionen.Aktiv` = aus (**wirkt erst im Wählbetrieb, #180**). Soll nur ein Kanal keinen Rabatt mehr bekommen: `Kanäle.Max Rabatt %` leeren (#460). Beides wirkt ab dem nächsten Angebot, auch in laufenden Gesprächen; die richtigen Werte nennt Denis.

### 4.2 Reihenfolge

1. **Stoppen.** Im Zweifel `dial_enabled` = `false`. Uhrzeit notieren.
2. **Falscher Rabatt:** zusätzlich die Aktion auf `Aktiv` = aus.
3. **Falscher Leitfaden, die Kampagne soll weiterlaufen:** den falschen Leitfaden auf `Status` = `Entwurf` setzen. Ab dem nächsten Lauf nimmt der Dispatcher den nächsten gültigen aktiven Leitfaden (siehe 3.8, „Achtung“). Gibt es keinen, wählt er die Leads nicht. Wurde die vorherige Fassung auf `Archiv` gesetzt, entscheidet Denis, ob sie wieder `Aktiv` wird.
4. **Laufende Gespräche:** Sie laufen mit dem falschen Leitfaden zu Ende. Notfalls im LiveKit-Dashboard den Raum `call-…` beenden ([`kill-switch.md`](kill-switch.md), „Sofort stoppen“, Punkt 3).
5. **Liegt der Fehler im Agent selbst** (Basis-Prompt, Code) und nicht in Airtable: [`rollback.md`](rollback.md).

### 4.3 Danach prüfen

Nur IDs notieren, keine Gesprächsinhalte und keine Kontaktdaten ([`incident.md`](incident.md), Abschnitt 2).

| Prüfen | Wo | Wonach suchen |
| --- | --- | --- |
| Hat der Stopp gewirkt? | `Anrufe` | keine neue Zeile mit dieser `Kampagne` nach der notierten Uhrzeit. In n8n: Dispatcher-Lauf endet am „Gate“ (Kill-Switch) oder „Select calls“ gibt nichts aus (Pause) |
| Welche Anrufe liefen mit dem falschen Leitfaden? | `Anrufe` | `Kampagne`, `Strategie` = `<Kampagnen-ID>/<Einsatz>`, `Prompt-Version` = falsche Version, `Start` seit der Änderung |
| Was wurde gesagt? | Transkript in LiveKit bzw. Langfuse | nur am Transkript bewerten, nie aus Erinnerung (ADR-0022) |
| Welche Angebote tragen den falschen Rabatt? | `Angebote` | `Kampagne` und `Rabatt` (`Aktion` ist nur bei Angeboten vor #440 gefüllt); dazu `Status` und `Gültig bis` |
| Sind diese Angebote schon beim Kunden? | `Follow-ups` | Zeilen zum Angebot mit `Stufe` = `offer` und `Status` = `sent` |
| Kommen weitere Mails? | `Angebote` | Jedes Angebot mit `Status` = `sent` bekommt werktags um 10 Uhr die nächste Follow-up-Mail (Abschnitt 1.3) |
| Gibt es Rechnungen dazu? | `Zahlungen` | Zeilen zu den betroffenen Angeboten |
| Welche Termine fallen durch den Stopp aus? | `Termine`, `Leads` | `Status` = `scheduled`; Rückrufe mit `Nächster Schritt` = `callback_agreed`. Nach dem Stopp: Leads mit `Fehlernotiz` „Zweittermin … nicht gewählt“ |
| Hat etwas von selbst gestoppt? | `Config.dial_enabled`, Spalte `Beschreibung`; `Fehler-Log` | `AUTO-STOP …` ([`kill-switch.md`](kill-switch.md), „Ursache prüfen“) |

Was mit schon verschickten Angeboten und Mails geschieht, entscheidet Denis. Der Quelltext regelt es nicht (Frage 5).

### 4.4 Wieder freigeben

1. Leitfaden korrigieren wie in 3.8: neue Version, `Test`, Szenarien, Freigabe. Aktion korrigieren wie in 3.7.
2. Vorfall im Issue festhalten ([`incident.md`](incident.md), Abschnitte 4 und 5).
3. Erst nach Test und „bestätige“ von Denis: `Status` der Kampagne auf `Aktiv`, danach `dial_enabled` nach [`kill-switch.md`](kill-switch.md), „Wieder freigeben“.

### 4.5 Eskalation

Owner (Denis). Bei Verdacht auf eine Datenpanne zusätzlich [`SECURITY.md`](../../SECURITY.md) und [`incident.md`](incident.md).

## 5. Nicht geregelt: offene Fragen für Denis

Der Quelltext und die Doku auf `main` beantworten diese Punkte nicht. Hier ist nichts erfunden.

1. **Wer darf was ohne Rückfrage?** Darf Adel Kampagnen anlegen, testen, pausieren oder beenden, ohne „bestätige“ von Denis? Dürfen Adel oder Claude im Notfall stoppen (Kill-Switch, Pausieren, Aktion aus), ohne vorher zu fragen? `AGENTS.md` §4 verlangt für Claude vor jedem Schreiben in die Produktions-Base eine Freigabe und nennt keine Ausnahme für den Notfall.
2. **`Pausiert` oder `Beendet`:** Der Quelltext behandelt beide gleich. Soll `Beendet` mehr bedeuten, zum Beispiel Aktionen und Abruf von selbst abschalten?
3. **Zugesagte Zweittermine und Rückrufe** einer pausierten oder beendeten Kampagne werden nicht gewählt; der Zweittermin wird nach 45 Minuten `rescheduled`, der Lead gesperrt. Sollen zugesagte Termine trotzdem geführt werden? In der Chronik (`n8n/workflows/CHRONIK.md`) als offen geführt („Kampagne im Inbound“, Verweis auf PR #269).
4. **Follow-up-Mails** laufen bei pausierter oder beendeter Kampagne weiter, und es gibt keinen Schalter dafür in `Config`. Ist das gewollt? Wie werden sie im Notfall gestoppt?
5. **Schon verschickte Angebote mit falschem Rabatt:** gelten lassen oder zurückziehen? Mit welchem `Angebote.Status`? Der Quelltext zeigt nur: Follow-up-Mails gehen an Angebote mit `Status` = `sent` (`follow-up-sequenz.ts` Z. 37), eine Rechnung gibt es nur für `sent`, `accepted` und `payment_pending` (`zahlung.ts` Z. 117).
6. **Leads einer beendeten Kampagne: entschieden** (Denis, 2026-12-22, #215): Ein Lead wechselt jederzeit nach Priorität. Beim nächsten Lauf von „Leads aus Firmen“ kommt er in die passende laufende Kampagne; das gilt auch für eine pausierte Kampagne. Passt keine, behält er seine und wird nicht gewählt. Quelltext, noch nicht in n8n (Chronik (`n8n/workflows/CHRONIK.md`), „Kampagnenwechsel und Höchstalter der Anzeige“).
7. **Aktionen gelten im Angebot auch bei pausierter Kampagne.** Gewollt?
8. **Ein laufender Dispatcher-Lauf liest den Status der Kampagne nicht noch einmal,** nur `dial_enabled`. Reicht das?
9. **Freigabe eines Leitfadens: entschieden** (Denis, 2026-12-22): `Freigegeben am` reicht als Nachweis. Das „bestätige“ für den Wechsel auf `Aktiv` folgt weiter aus `AGENTS.md` §4, weil danach echte Anrufe laufen.
10. **Keine Meldung bei ungültigem Leitfaden:** Er wird still übergangen (Chronik (`n8n/workflows/CHRONIK.md`), „Kampagnen im Dispatcher“). Soll es eine Meldung geben? Stand #223 (in n8n seit 2026-12-14): Der Tagesbericht meldet „Leitfaden fehlt“, sobald eine laufende Kampagne oder ein Teil ihrer wählbaren Leads keinen gültigen Leitfaden hat (Abschnitt 1.5). Ungültige Angaben der Kampagne selbst meldet er als „Kampagne ungültig“. Offen bleibt, ob einmal je Werktag reicht.
11. **Der Abruf prüft den Status der Kampagne nicht.** Soll eine Lead-Regel einer Kampagne im Status `Entwurf`, `Pausiert` oder `Beendet` weiter abgerufen werden?
12. **Wer setzt `Beendet`, wenn `Ende` vorbei ist?** Kein Workflow schreibt in `Kampagnen`.
13. **Kampagnen-Import (#245), Auslöser und Ablageort: entschieden** (Denis, 2026-12-22): Auslösen dürfen Denis und Adel; die Datei liegt als Anhang an der Kampagne (Abschnitt 3.1a). Das Feld `Kampagnen.Aufnahme-Datei` ist seit dem 2026-12-22 angelegt.
14. **Kampagnen-Import, zweiter Lauf: entschieden** (Denis, 2026-12-22): Er ergänzt nur Fehlendes, solange die Kampagne auf `Entwurf` steht (Abschnitt 3.1a).

Dazu die offenen Punkte aus [ADR-0028](../adr/0028-kampagnen-modell.md), Abschnitt „Offen“.
