# Kampagnen: Regeln je Status und Weg zu „Aktiv“ (#224)

- **Stand:** 2026-12-14, Issue #224. Gelesen gegen `main` bei `c9deebe`. Ergänzt am 2026-12-22: Entscheidungen von Denis und Textversion (Abschnitt 6).
- **Ziel:** Ein Leitfaden geht erst an echte Kunden, wenn er getestet ist.
- **Geprüft ist nur der Quelltext.** Von den Workflows ist nur der „Tagesbericht“ nach n8n übernommen (2026-12-14); Dispatcher, Inbound und Lead-Zuordnung sind es nicht (#281). In n8n wirkt `Kampagnen.Status` bis dahin nicht auf das Wählen. Der Hinweis aus Abschnitt 5 läuft dort seit dem 2026-12-14 für den Leitfaden und rechnet schon nach den Regeln des Quelltexts ([`n8n/workflows/README.md`](../../n8n/workflows/README.md)).
- **Abgrenzung:** Wer einen Schritt auslösen darf und woran man die Wirkung erkennt, steht in [`docs/runbooks/kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md). Die Regeln für jede Änderung am Prompt stehen in [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md). Diese Datei sagt, was in welchem Status gilt und was vor dem Wechsel auf „Aktiv“ erledigt sein muss.

## 1. Was ein Status bewirkt

Die beiden Tabellen sind die Regel. Der Test [`agent/tests/test_kampagnen_status_regeln.py`](../../agent/tests/test_kampagnen_status_regeln.py) liest sie aus dieser Datei und prüft jede Zeile gegen den Code-Node „Select calls“ im Dispatcher und gegen „Lookup: build“ und „Link: build“ im Inbound. Wer eine Zeile ändert, ohne den Quelltext zu ändern, macht den Test rot.

„Echter Lead“ heißt: `Leads.Testdaten` ist aus. „Test-Lead“ heißt: `Leads.Testdaten` ist an. „Mit Kampagne“ beim Rückruf heißt: Die Agentin bekommt nach der Zuordnung den Kampagnen-Block mit dem Leitfaden. „Neutral“ heißt: Sie führt das Gespräch ohne Kampagnen-Block.

### Status der Kampagne

Vorausgesetzt ist ein gültiger Leitfaden im Status `Aktiv`, `Start` erreicht, `Rechtsgrundlage` gesetzt.

<!-- status-kampagne:begin -->
| Status der Kampagne | Echter Lead wird gewählt | Test-Lead wird gewählt | Rückruf eines echten Leads | Rückruf eines Test-Leads |
| --- | --- | --- | --- | --- |
| `Entwurf` | nein | nein | neutral | neutral |
| `Test` | nein | ja | neutral | mit Kampagne |
| `Aktiv` | ja | ja | mit Kampagne | mit Kampagne |
| `Pausiert` | nein | nein | neutral | neutral |
| `Beendet` | nein | nein | neutral | neutral |
<!-- status-kampagne:end -->

### Status des Leitfadens

Vorausgesetzt ist eine Kampagne im Status `Aktiv`, die läuft, und kein zweiter Leitfaden.

<!-- status-leitfaden:begin -->
| Status des Leitfadens | Echter Lead wird gewählt | Test-Lead wird gewählt | Rückruf eines echten Leads | Rückruf eines Test-Leads |
| --- | --- | --- | --- | --- |
| `Entwurf` | nein | nein | neutral | neutral |
| `Test` | nein | ja | neutral | mit Kampagne |
| `Aktiv` | ja | ja | mit Kampagne | mit Kampagne |
| `Archiv` | nein | nein | neutral | neutral |
<!-- status-leitfaden:end -->

Weitere Stellen, die den Status lesen, mit ihren Tests:

| Stelle | Regel | Test |
| --- | --- | --- |
| Neue Leads zuordnen („Leads aus Firmen“) | Eine Kampagne im Status `Test` bekommt nur Test-Leads, `Entwurf`, `Pausiert` und `Beendet` bekommen keine | `test_lead_campaign.py` (`test_test_campaign_only_for_test_data`, `test_closed_campaign_gets_no_leads`) |
| Kampagnen-Import (#245) | legt Kampagne und Leitfäden immer als `Entwurf` an und ändert nie einen Status | `test_n8n_kampagnen_import.py` |
| Agent | lehnt einen ausgehenden Anruf ohne gültige Kampagne ab; den Status kennt er nicht | `test_campaign.py` |

Zusätzlich gilt der Testbetrieb des ganzen Systems: Solange `Config.test_mode` nicht `false` ist, kein Kanal anbietbar ist (#219) oder `Config.anzeigenummer` fehlt, wählt der Dispatcher in jeder Kampagne nur Test-Leads ([`kill-switch.md`](../runbooks/kill-switch.md)).

## 2. Was in welchem Status geändert werden darf

Texte, die in den Prompt der Agentin gehen: alle Felder eines Leitfadens, dazu `Kampagnen.Produkt`, `Kampagnen.Ziel`, `Kampagnen.Inbound-Bezug`, `Kampagnen.Inbound-Hinweise` und `Aktionen.Info für die Agentin`. Den Wortlaut bestimmt Denis (ADR-0022).

| Status der Kampagne | Leitfaden ändern | Übrige Angaben der Kampagne ändern | Wen eine Änderung erreicht |
| --- | --- | --- | --- |
| `Entwurf` | frei; kein Eintrag in der Änderungsliste nötig | frei | niemanden |
| `Test` | erlaubt. Jede Änderung ist eine Prompt-Änderung: eine Änderung, ein Grund, neue `Version`, danach die Pflichttests aus Abschnitt 3 neu | erlaubt | nur Test-Leads, ab dem nächsten Lauf des Dispatchers |
| `Aktiv` | **Der aktive Leitfaden wird nicht überschrieben.** Die Änderung kommt als neuer Datensatz: gleiche Kampagne, gleicher `Einsatz`, höhere `Version`, `Status` = `Test`. Nach den Pflichttests und der Freigabe wird er `Aktiv`, der alte `Archiv` ([Runbook 3.8](../runbooks/kampagnen-betrieb.md)) | `Start`, `Ende`, `Anteil Leitungen %`, `Tageslimit Anrufe`, `Priorität`: erlaubt, wirkt ab dem nächsten Lauf. Texte, die in den Prompt gehen: erlaubt (Abschnitt 6, Punkt 1). Die Textversion ändert sich von selbst; die Pflichttests aus Abschnitt 3 laufen danach neu, bis dahin warnt der Tagesbericht | echte Kunden, ab dem nächsten Anruf |
| `Pausiert` | wie `Aktiv`: Der Leitfaden, mit dem fortgesetzt wird, muss getestet sein | erlaubt | niemanden, bis fortgesetzt wird |
| `Beendet` | nicht vorgesehen; eine neue Runde ist eine neue Kampagne oder ein Fortsetzen wie bei `Pausiert` | nur Aufräumen ([Runbook 3.6](../runbooks/kampagnen-betrieb.md)) | niemanden |

Warum jede Änderung am Leitfaden eine neue `Version` braucht: Am Anruf steht nur die Version (`Anrufe.Prompt-Version`), nicht der Wortlaut. Bleibt die Version gleich, lässt sich weder ein Testlauf noch ein Vorfall dem Wortlaut zuordnen, und der Hinweis aus Abschnitt 5 hält einen geänderten Leitfaden für getestet.

## 3. Pflichttests für einen Leitfaden

Gilt für jeden neuen und jeden geänderten Leitfaden, zusätzlich zu den Regeln 1 bis 7 in [`CHANGE-RULES.md`](../testing/CHANGE-RULES.md).

| Was neu oder geändert ist | Was laufen muss |
| --- | --- |
| Neue Kampagne oder neuer Leitfaden (`Einsatz`) | KA01 bis KA05 und KA08 mit diesem Leitfaden; KA06 und KA07 nur, wenn die Kampagne eigene Rückruf-Texte hat (`Inbound-Bezug` oder `Inbound-Hinweise`); alle B-Szenarien |
| Geänderter Leitfaden (neue `Version`) | KA01 und die KA-Szenarien zum geänderten Feld; B01, B03, B04 |
| `Produkt` oder `Ziel` der Kampagne | KA01; B01, B03, B04 (wie beim geänderten Leitfaden; Vorschlag von Claude, 2026-12-22) |
| `Inbound-Bezug` oder `Inbound-Hinweise` der Kampagne | KA06, KA07 |
| Hinweis einer Aktion (`Info für die Agentin`) oder `Rabatt-Modus` des Leitfadens | KA05, V08 |

**Jedes Pflichtszenario läuft dreimal; bestanden ist es nur, wenn alle drei Läufe bestanden sind** (Entscheidung Denis, 2026-12-22).

Die Szenarien stehen in [`docs/testing/SCENARIOS.md`](../testing/SCENARIOS.md), Abschnitt „Kampagnen (KA)“. Bewertet wird nur am Transkript, vom Coach ([`COACH.md`](../testing/COACH.md)). Ein schlechteres Basis-Szenario blockiert (Regel 5).

**Womit getestet wird.** Ein Leitfaden aus Airtable lässt sich nur mit einem Testanruf prüfen: Kampagne oder Leitfaden im Status `Test`, Test-Lead mit interner Nummer ([Runbook 3.2](../runbooks/kampagnen-betrieb.md)). Der Web-Test im Browser nimmt den Entwurf von Kampagne 1 aus dem Code und sagt nichts über einen Leitfaden aus Airtable ([`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“). Der Testanruf braucht die Übernahme nach n8n (#281), einen deployten Agent mit Telefonie (#180) und je ein „bestätige“.

## 4. Vor dem Wechsel auf „Aktiv“

Die Kampagne wechselt erst auf `Aktiv`, wenn jeder Punkt erfüllt ist. Für das Fortsetzen nach `Pausiert` gilt dieselbe Liste.

1. Die Pflichttests aus Abschnitt 3 sind gelaufen, je dreimal, mit genau der `Version` des Leitfadens und den Textversionen, die aktiv werden sollen.
2. Der Coach hat jeden der drei Läufe je Pflichtszenario am Transkript als bestanden bewertet. Die Testläufe liegen unter `docs/testing/runs/`, das Ergebnis steht in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md).
3. Kein Basis-Szenario ist schlechter als beim letzten Stand.
4. Denis hat den Wortlaut freigegeben. Am Leitfaden ist `Freigegeben am` gefüllt; das reicht als Nachweis. Der `Status` ist `Aktiv`.
5. Die technischen Bedingungen aus [Runbook 3.3](../runbooks/kampagnen-betrieb.md) stimmen: `Start`, `Rechtsgrundlage`, `Produkt`, `Kampagnen-ID`, Leads mit Kampagne.
6. „bestätige“ von Denis oder Adel liegt vor: Nach dem Wechsel folgen echte Anrufe (`AGENTS.md` §4).

## 5. Was das System durchsetzt und was nur gemeldet wird

| Regel | Durchgesetzt | Wo |
| --- | --- | --- |
| Kampagne im Status `Test`: nur Test-Leads | ja, im Quelltext | Dispatcher „Select calls“ (`running`), Inbound (`campaignFor`), „Leads aus Firmen“ (`campaignOpen`) |
| Leitfaden im Status `Test`: nur Test-Leads | ja, im Quelltext | Dispatcher und Inbound (`pickGuide`) |
| Import legt nur Entwürfe an | ja, im Quelltext | „Kampagnen-Import“ |
| `Aktiv` erst nach Testlauf | **nein,** so entschieden (Abschnitt 6, Punkt 4). Den Status setzt ein Mensch in Airtable; kein Workflow verhindert es | – |
| Kampagne ohne Testlauf aktiv | nur gemeldet, einmal je Werktag | Tagesbericht, Hinweis „Aktiv ohne Testlauf“ |
| Text der Kampagne, der Aktion oder für Rückrufe ohne Testlauf | nur gemeldet, einmal je Werktag; im Quelltext, noch nicht in n8n | Tagesbericht, Hinweise „Kampagnentext ohne Testlauf“, „Aktionstext ohne Testlauf“, „Rückruf-Text ohne Testlauf“ |

**Der Hinweis „Aktiv ohne Testlauf“** (Quelltext seit #224, [`tagesbericht.ts`](../../n8n/workflows/src/tagesbericht.ts)): Für jede Kampagne, die für echte Leads läuft, nimmt der Bericht die Leitfäden, die echte Leads heute bekämen (je `Einsatz` die höchste aktive Version). Zu jedem sucht er einen Anruf mit `Testdaten`, derselben Kampagne, demselben Einsatz (`Anrufe.Strategie`) und derselben Version (`Anrufe.Prompt-Version`, Teil vor dem „+“), der ein Gespräch war. Fehlt er, steht je Leitfaden ein Hinweis im Bericht und einmal je Kampagne, Einsatz und Version im `Fehler-Log` (Stufe `warn`).

**Die drei Hinweise zu den Texten** (Quelltext seit 2026-12-22, Stufe `warn`) suchen genauso einen Testanruf mit Gespräch in der aktuellen Textversion (Abschnitt 6): „Kampagnentext …“ und „Aktionstext …“ einen ausgehenden, „Rückruf-Text …“ einen eingehenden. „Aktionstext …“ kommt nur für Hinweise, die echte Leads heute bekämen, „Rückruf-Text …“ nur bei eigenen Rückruf-Texten. Im Bericht steht die Kennung, nie der Text.

Was die Hinweise nicht können:

- Sie wissen nicht, ob der Testlauf **bestanden** ist und ob es drei Läufe waren. Das Urteil des Coachs steht im Repo, nicht in Airtable. Ein einziger Testanruf mit Gespräch reicht ihnen.
- Ein Rückruf zählt nur für die Rückruf-Texte, nicht als Test des Leitfadens oder der übrigen Texte.
- Sie prüfen Leitfaden und Texte einzeln, nicht ob beide zusammen in einem Anruf getestet wurden.
- Sie sehen keinen Web-Test und keine Sprach-Simulation.
- Sie kommen höchstens einen Werktag nach der Änderung, nicht sofort.
- Der Bericht liest bei jedem Lauf alle Testanrufe mit `Prompt-Version`, ohne Zeitraum. Das kostet je 100 Testanrufe eine Airtable-Anfrage und wächst mit jedem Testanruf.

## 6. Entschieden von Denis am 2026-12-22

Beide Antworten kamen um 13:29 Uhr über den Fragenkatalog (#224).

1. **Texte der Kampagne: dürfen auch im laufenden Betrieb geändert werden, mit eigener Versionsnummer.** Gemeint sind `Produkt`, `Ziel`, `Inbound-Bezug`, `Inbound-Hinweise` und `Aktionen.Info für die Agentin`. Umsetzung: Textversion, unten.
2. **Nachweis der Freigabe:** `Freigegeben am` am Leitfaden reicht. Ein eigenes Feld „Testlauf bestanden“ gibt es nicht.
3. **Stufe des Hinweises:** `warn`. Ein fehlender Test erscheint im Tagesbericht und im Fehler-Log, nicht als eigene Nachricht über „Alert“.
4. **Keine technische Sperre im Pilot.** Kein Workflow verhindert `Aktiv` ohne Testlauf.
5. **Drei Läufe je Szenario, alle bestanden.** Gilt für jedes Pflichtszenario aus Abschnitt 3.
6. **Rückruf-Test (KA06, KA07) nur, wenn die Kampagne eigene Rückruf-Texte hat,** also `Inbound-Bezug` oder `Inbound-Hinweise` gefüllt ist.

### Textversion

n8n rechnet die Versionsnummer aus dem Wortlaut (Prüfsumme, 8 Zeichen). Niemand trägt sie ein, und niemand kann sie vergessen: Ein geänderter Text hat ab dem nächsten Anruf eine andere Nummer. Wer den alten Wortlaut wiederherstellt, bekommt die alte Nummer zurück.

| Kennung | Texte | Steht am Anruf |
| --- | --- | --- |
| `k` + 8 Zeichen | `Produkt`, `Ziel` | immer |
| `a` + 8 Zeichen | `Info für die Agentin` der Aktion, die für diesen Anruf galt | nur mit Aktion |
| `i` + 8 Zeichen | `Inbound-Bezug`, `Inbound-Hinweise` | nur bei einem Rückruf und nur, wenn die Kampagne eigene hat |

- **Wo sie steht:** in `Anrufe.Prompt-Version`, nach dem „+“ hinter der Version des Leitfadens, zum Beispiel `2026-12-10.1+k1a2b3c4d.a5e6f7a8b`. Beim Rückruf schreibt „Inbound“ sie zusammen mit `Strategie`; `Anrufe.Kampagne` bleibt dort leer.
- **Warum kein Feld „Textversion“ in Airtable:** Eine von Hand gepflegte Nummer stimmt nur, solange jeder daran denkt. Wird sie vergessen, gilt ein ungetesteter Text als getestet. Außerdem braucht dieser Weg kein neues Feld.
- **Warum drei Kennungen:** Eine auslaufende Aktion oder ein geänderter Rückruf-Text macht den Test der übrigen Texte nicht ungültig (Abschnitt 3).
- **Was sie nicht kann:** Aus der Nummer lässt sich der Wortlaut nicht zurückrechnen. Deshalb gehört zu jeder Änderung ein Eintrag in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) mit Datum, Grund und der neuen Nummer; den früheren Wortlaut zeigt der Verlauf des Datensatzes in Airtable, soweit er dort noch aufbewahrt wird. Leerzeichen und Zeilenumbrüche innerhalb eines Textes ändern die Nummer nicht, weil die Agentin jeden Text auf eine Zeile bringt.
