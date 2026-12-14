# Kampagnen: Regeln je Status und Weg zu „Aktiv“ (#224)

- **Stand:** 2026-12-14, Issue #224. Gelesen gegen `main` bei `c9deebe`.
- **Ziel:** Ein Leitfaden geht erst an echte Kunden, wenn er getestet ist.
- **Geprüft ist nur der Quelltext.** Von den Workflows ist nur der „Tagesbericht“ nach n8n übernommen (2026-12-14); Dispatcher, Inbound und Lead-Zuordnung sind es nicht (#281). In n8n wirkt `Kampagnen.Status` bis dahin nicht auf das Wählen. Der Hinweis aus Abschnitt 5 läuft dort seit dem 2026-12-14 und rechnet schon nach den Regeln des Quelltexts ([`n8n/workflows/README.md`](../../n8n/workflows/README.md)).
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

Zusätzlich gilt der Testbetrieb des ganzen Systems: Solange `Config.test_mode` nicht `false` ist, ein aktives Paket `Platzhalter` hat oder `Config.anzeigenummer` fehlt, wählt der Dispatcher in jeder Kampagne nur Test-Leads ([`kill-switch.md`](../runbooks/kill-switch.md)).

## 2. Was in welchem Status geändert werden darf

Texte, die in den Prompt der Agentin gehen: alle Felder eines Leitfadens, dazu `Kampagnen.Produkt`, `Kampagnen.Ziel`, `Kampagnen.Inbound-Bezug`, `Kampagnen.Inbound-Hinweise` und `Aktionen.Info für die Agentin`. Den Wortlaut bestimmt Denis (ADR-0022).

| Status der Kampagne | Leitfaden ändern | Übrige Angaben der Kampagne ändern | Wen eine Änderung erreicht |
| --- | --- | --- | --- |
| `Entwurf` | frei; kein Eintrag in der Änderungsliste nötig | frei | niemanden |
| `Test` | erlaubt. Jede Änderung ist eine Prompt-Änderung: eine Änderung, ein Grund, neue `Version`, danach die Pflichttests aus Abschnitt 3 neu | erlaubt | nur Test-Leads, ab dem nächsten Lauf des Dispatchers |
| `Aktiv` | **Der aktive Leitfaden wird nicht überschrieben.** Die Änderung kommt als neuer Datensatz: gleiche Kampagne, gleicher `Einsatz`, höhere `Version`, `Status` = `Test`. Nach den Pflichttests und der Freigabe wird er `Aktiv`, der alte `Archiv` ([Runbook 3.8](../runbooks/kampagnen-betrieb.md)) | `Start`, `Ende`, `Anteil Leitungen %`, `Tageslimit Anrufe`, `Priorität`: erlaubt, wirkt ab dem nächsten Lauf. Texte, die in den Prompt gehen: siehe Abschnitt 6, Frage 1 | echte Kunden, ab dem nächsten Anruf |
| `Pausiert` | wie `Aktiv`: Der Leitfaden, mit dem fortgesetzt wird, muss getestet sein | erlaubt | niemanden, bis fortgesetzt wird |
| `Beendet` | nicht vorgesehen; eine neue Runde ist eine neue Kampagne oder ein Fortsetzen wie bei `Pausiert` | nur Aufräumen ([Runbook 3.6](../runbooks/kampagnen-betrieb.md)) | niemanden |

Warum jede Änderung eine neue `Version` braucht: Am Anruf steht nur die Version (`Anrufe.Prompt-Version`), nicht der Wortlaut. Bleibt die Version gleich, lässt sich weder ein Testlauf noch ein Vorfall dem Wortlaut zuordnen, und der Hinweis aus Abschnitt 5 hält einen geänderten Leitfaden für getestet.

## 3. Pflichttests für einen Leitfaden

Gilt für jeden neuen und jeden geänderten Leitfaden, zusätzlich zu den Regeln 1 bis 7 in [`CHANGE-RULES.md`](../testing/CHANGE-RULES.md).

| Was neu oder geändert ist | Was laufen muss |
| --- | --- |
| Neue Kampagne oder neuer Leitfaden (`Einsatz`) | KA01 bis KA05 und KA08 mit diesem Leitfaden; KA06 und KA07, wenn die Kampagne Rückrufe annimmt; alle B-Szenarien |
| Geänderter Leitfaden (neue `Version`) | KA01 und die KA-Szenarien zum geänderten Feld; B01, B03, B04 |
| `Inbound-Bezug` oder `Inbound-Hinweise` der Kampagne | KA06, KA07 |
| Hinweis einer Aktion (`Info für die Agentin`) | KA05, V08 |

Die Szenarien stehen in [`docs/testing/SCENARIOS.md`](../testing/SCENARIOS.md), Abschnitt „Kampagnen (KA)“. Bewertet wird nur am Transkript, vom Coach ([`COACH.md`](../testing/COACH.md)). Ein schlechteres Basis-Szenario blockiert (Regel 5).

**Womit getestet wird.** Ein Leitfaden aus Airtable lässt sich nur mit einem Testanruf prüfen: Kampagne oder Leitfaden im Status `Test`, Test-Lead mit interner Nummer ([Runbook 3.2](../runbooks/kampagnen-betrieb.md)). Der Web-Test im Browser nimmt den Entwurf von Kampagne 1 aus dem Code und sagt nichts über einen Leitfaden aus Airtable ([`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“). Der Testanruf braucht die Übernahme nach n8n (#281), einen deployten Agent mit Telefonie (#180) und je ein „bestätige“.

## 4. Vor dem Wechsel auf „Aktiv“

Die Kampagne wechselt erst auf `Aktiv`, wenn jeder Punkt erfüllt ist. Für das Fortsetzen nach `Pausiert` gilt dieselbe Liste.

1. Die Pflichttests aus Abschnitt 3 sind gelaufen, mit genau der `Version` des Leitfadens, die aktiv werden soll.
2. Der Coach hat jedes Pflichtszenario am Transkript als bestanden bewertet. Die Testläufe liegen unter `docs/testing/runs/`, das Ergebnis steht in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md).
3. Kein Basis-Szenario ist schlechter als beim letzten Stand.
4. Denis hat den Wortlaut freigegeben. Am Leitfaden sind `Freigegeben am` und `Freigegeben von` gefüllt, der `Status` ist `Aktiv`.
5. Die technischen Bedingungen aus [Runbook 3.3](../runbooks/kampagnen-betrieb.md) stimmen: `Start`, `Rechtsgrundlage`, `Produkt`, `Kampagnen-ID`, Leads mit Kampagne.
6. „bestätige“ von Denis oder Adel liegt vor: Nach dem Wechsel folgen echte Anrufe (`AGENTS.md` §4).

## 5. Was das System durchsetzt und was nur gemeldet wird

| Regel | Durchgesetzt | Wo |
| --- | --- | --- |
| Kampagne im Status `Test`: nur Test-Leads | ja, im Quelltext | Dispatcher „Select calls“ (`running`), Inbound (`campaignFor`), „Leads aus Firmen“ (`campaignOpen`) |
| Leitfaden im Status `Test`: nur Test-Leads | ja, im Quelltext | Dispatcher und Inbound (`pickGuide`) |
| Import legt nur Entwürfe an | ja, im Quelltext | „Kampagnen-Import“ |
| `Aktiv` erst nach Testlauf | **nein.** Den Status setzt ein Mensch in Airtable; kein Workflow verhindert es | – |
| Kampagne ohne Testlauf aktiv | nur gemeldet, einmal je Werktag | Tagesbericht, Hinweis „Aktiv ohne Testlauf“ |

**Der Hinweis „Aktiv ohne Testlauf“** (Quelltext seit #224, [`tagesbericht.ts`](../../n8n/workflows/src/tagesbericht.ts)): Für jede Kampagne, die für echte Leads läuft, nimmt der Bericht die Leitfäden, die echte Leads heute bekämen (je `Einsatz` die höchste aktive Version). Zu jedem sucht er einen Anruf mit `Testdaten`, derselben Kampagne, demselben Einsatz (`Anrufe.Strategie`) und derselben Version (`Anrufe.Prompt-Version`), der ein Gespräch war. Fehlt er, steht je Leitfaden ein Hinweis im Bericht und einmal je Kampagne, Einsatz und Version im `Fehler-Log` (Stufe `warn`).

Was der Hinweis nicht kann:

- Er weiß nicht, ob der Testlauf **bestanden** ist. Das Urteil des Coachs steht im Repo, nicht in Airtable. Ein einziger Testanruf mit Gespräch reicht ihm.
- Er zählt nur ausgehende Testanrufe. Bei einem Rückruf schreibt „Inbound“ keine Version an den Anruf.
- Er sieht keinen Web-Test und keine Sprach-Simulation.
- Er prüft nicht `Kampagnen.Produkt`, die Inbound-Felder und die Hinweise der Aktionen: Sie haben keine Version.
- Er kommt höchstens einen Werktag nach dem Wechsel auf `Aktiv`, nicht sofort.
- Er liest bei jedem Lauf alle Testanrufe mit Kampagne, ohne Zeitraum. Das kostet je 100 Testanrufe eine Airtable-Anfrage und wächst mit jedem Testanruf.

## 6. Nicht geregelt: Fragen an Denis

Hier ist nichts entschieden. Die Regeln oben gelten, bis Denis anders entscheidet.

1. **Texte der Kampagne ohne Version.** `Produkt`, `Ziel`, `Inbound-Bezug`, `Inbound-Hinweise` und `Aktionen.Info für die Agentin` gehen in den Prompt, haben aber weder `Version` noch einen Status `Test`. Eine Änderung an einer aktiven Kampagne erreicht echte Kunden ab dem nächsten Anruf, ohne Test. Vorschlag: Solche Texte nur ändern, während die Kampagne `Test` oder `Pausiert` ist, und danach die Pflichttests aus Abschnitt 3 fahren. Oder die Felder bekommen eine eigene Version.
2. **Reicht ein Testanruf je Leitfaden für den Hinweis?** Soll Airtable festhalten, dass der Testlauf bestanden ist, zum Beispiel über `Freigegeben am` am Leitfaden? Dann könnte der Bericht auch eine fehlende Freigabe melden. Hängt an Frage 9 im Runbook (reichen die Felder, oder braucht es „bestätige“).
3. **Stufe des Hinweises.** Jetzt `warn`: steht im Bericht und im Fehler-Log, kommt nicht als eigene Nachricht über „Alert“. Soll er `error` sein?
4. **Soll `Aktiv` ohne Testlauf technisch gesperrt werden?** Der Dispatcher könnte einen Leitfaden ohne Testanruf nicht wählen. Das wäre eine neue Wählregel und braucht eine Entscheidung.
5. **Wie viele Läufe je Szenario** gelten als bestanden, und auf welcher Stufe (1 bis 3)? `SCENARIOS.md` nennt die Stufen, aber keine Zahl.
6. **Rückruf-Test.** Für KA06 und KA07 muss ein Test-Lead die Inbound-Nummer anrufen. Der Inbound-Agent nimmt bis zum Piloten nur Testnummern an ([`inbound.md`](../runbooks/inbound.md)); ob das für jede neue Kampagne Pflicht ist, wenn sie keine eigenen Inbound-Felder hat, ist offen.
