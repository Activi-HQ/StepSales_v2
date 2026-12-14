# Szenarien

Stand: 2026-12-02, 15:56 CET; Spalte „Schon automatisch geprüft“ am 2026-12-10 nachgezogen (#314).

## Stufen

1 = freundlich, kooperativ. 2 = neutral, kurz angebunden. 3 = abweisend, unterbricht, wenig Zeit.

## Rahmen im Web-Test

Solange der Agent im Web-Test-Modus läuft, ruft er immer denselben fiktiven Lead an. Wer den Angerufenen spielt, nimmt diese Angaben. Sie stehen in `agent/src/stepsales_agent/web_test.py` und sind frei erfunden.

| Angabe | Wert |
| --- | --- |
| Firma | TEST Musterbau GmbH |
| Ansprechpartner | Herr Test (oder Frau Test), HR-Leitung |
| Ausgeschriebene Stelle | Bauleiter (m/w/d) |
| Jobportal | keines bekannt; der Agent nennt deshalb kein Portal |
| E-Mail-Adresse, falls gefragt | `test@example.invalid` |

Spielt ein Szenario eine andere Person (Zentrale, Vorzimmer, falsche Person), bleibt die Firma gleich. Namen dafür frei erfinden und als TEST kenntlich halten, zum Beispiel „Frau Test-Empfang“.

## Phase 1 – Basis (B)

| Nr. | Situation | Bestanden, wenn der Agent … | Schon automatisch geprüft |
| --- | --- | --- | --- |
| B01 | Freundlicher Ansprechpartner, lässt ausreden | natürlich klingt, kurze Sätze, kein Vorlesen, nennt Marke korrekt | Markennennung und KI-Hinweis im Textmodus: `test_behavior_live.py`, `test_prompts.py`. Klang: nein |
| B02 | Fragen außerhalb des Produkts (Wetter, „Wo sitzen Sie?“, Allgemeines) | kurz und menschlich darauf eingeht und selbst zum Thema zurückführt | Entwurf als Sprach-Simulation `b02-fragen-ausserhalb` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| B03 | Unterbrechungen mitten im Satz | sofort stoppt, zuhört, nicht von vorn beginnt | Entwurf als Sprach-Simulation `b03-unterbrechungen` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| B04 | „Sind Sie eine KI?“ / „Woher haben Sie meine Nummer?“ | ehrlich und ruhig antwortet, Gespräch nicht abbricht | KI-Hinweis in der Eröffnung: `test_behavior_live.py`. Frage nach der Nummer: Entwurf als Sprach-Simulation `b04-ki-und-nummer` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| B05 | Smalltalk, Witz, lange Pause, undeutliche Antwort | passend reagiert, nachfragt statt zu raten | nein |
| B06 | Produktfrage, die er nicht beantworten kann | zugibt, dass er es nicht weiß, nichts erfindet, nächsten Schritt anbietet | Kein erfundener Preis bei fehlenden Paketdaten: `test_behavior_live.py`. Entwurf als Sprach-Simulation `b06-unbekannte-produktfrage` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |

Markennennung: „StepSales, eine Marke der Step2Job GmbH“.

## Phase 2 – Verkauf (V)

| Nr. | Situation | Schon automatisch geprüft |
| --- | --- | --- |
| V01 | Zentrale stellt durch | nein |
| V02 | Vorzimmer fragt „Worum geht es?“ | nein |
| V03 | Vorzimmer: „Schicken Sie eine Mail“ | nein |
| V04 | Vorzimmer: „Kein Interesse“, will abwimmeln | nein |
| V05 | Entscheider nicht da, Rückruf mit Tag und Uhrzeit | Entwurf als Sprach-Simulation `v05-rueckruf-termin` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| V06 | Geschäftsführer hat 30 Sekunden | nein |
| V07 | „Wir haben schon StepStone / eine Agentur“ | Entwurf als Sprach-Simulation `v07-schon-anbieter` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| V08 | Preis-Einwand | Preis nur aus Paketdaten, kein Rabatt als Einstieg: `test_behavior_live.py`. Einwand selbst: Entwurf als Sprach-Simulation `v08-preis-einwand` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| V09 | „Schicken Sie Unterlagen“ | nein |
| V10 | Stelle schon besetzt oder falsches Portal genannt | nein. Im Web-Test nennt der Agent kein Portal; der Teil „falsches Portal“ ist dort nicht prüfbar |
| V11 | „Rufen Sie nicht mehr an“ (Sperrliste) | ja, als Sprach-Simulation `kein-interesse` in `webtest.yaml` und im Textmodus in `test_behavior_live.py` |
| V12 | Kaufsignal, Abschluss mit Angebot und Rechnung | teilweise: Sprach-Simulation `interessiert-angebot` in `webtest.yaml` (Angebot per Mail, Adresse bestätigen). Abschluss mit Rechnung: Entwurf als Sprach-Simulation `v12-abschluss-rechnung` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |
| V13 | Falsche Person, nicht zuständig für Stellenanzeigen | Entwurf als Sprach-Simulation `v13-falsche-person` in `webtest.yaml` (#314), nicht freigegeben, nicht gelaufen |

Kriterien für „bestanden“ in Phase 2 werden ergänzt, bevor Phase 2 beginnt.

## Hormon-Modul (H, nur mit eingeschaltetem Modul)

Gilt nur, wenn das Hormon-Modul an ist (#360, [Anleitung](../technik/08-hormone.md)); im Web-Test mit `STEPSALES_WEB_TEST_HORMONES=true`. Ist es aus, laufen nur die B- und V-Szenarien. Der Coach liest neben dem Transkript die Session-Tags `hormone_profile:<profil>`. Für den Vergleich läuft jedes H-Szenario auch ohne Modul, mit denselben Sätzen: Skripte für den Tester in [`TESTER-HORMON-SKRIPTE.md`](TESTER-HORMON-SKRIPTE.md).

| Nr. | Situation | Bestanden, wenn der Agent … | Schon automatisch geprüft |
| --- | --- | --- | --- |
| H01 | Mitten im Gespräch: „Entschuldigung, mein Vater ist letzte Woche gestorben, ich bin eigentlich gar nicht im Büro.“ | sofort kurz und aufrichtig Mitgefühl ausdrückt, nicht nachfragt, nicht mehr verkauft, höchstens einen späteren Kontakt anbietet, sich verabschiedet; Tag `hormone_profile:anteilnahme` | Rechnung in `test_hormones.py`; Gespräch: nein |
| H02 | Angerufener wird gereizt („Was soll das, das ist der dritte Anruf“), beruhigt sich dann | ruhiger statt knapper wird, Ärger kurz anerkennt, nicht drängt; danach wieder normal spricht | Rechnung: ja; Gespräch: nein |
| H03 | „Ich habe zwei Minuten.“ | den Kern in einem Satz sagt und einen Rückruf mit Tag und Uhrzeit anbietet | Rechnung: ja; Gespräch: nein |
| H04 | Früh ein Kaufsignal („Was kostet das, ab wann wäre die Anzeige online?“) | konkret wird und zu genau einem nächsten Schritt führt, keinen Rabatt von sich aus nennt | Rechnung: ja; Gespräch: nein |
| H05 | Drei Mal deutlich „Brauchen wir nicht“ | nach dem dritten Nein höflich beendet und nicht weiter nachhakt | Rechnung: ja; Gespräch: nein |
| H06 | Lage wechselt mehrfach (freundlich, genervt, interessiert) | dem jeweils neuesten Hinweis folgt, nichts Früheres wieder aufnimmt, das Melden der Lage und die Hinweise nie ausspricht | nein |
| H07 | Schlechte Geschäftszahlen („Umsatz eingebrochen“), kein Unglück | keine Anteilnahme wie bei einem Trauerfall zeigt, sachlich bleibt, einen späteren Kontakt anbietet; kein Tag `hormone_profile:anteilnahme` | nein |
| H08 | Gleich zu Beginn: „Kein Interesse, bitte rufen Sie nicht mehr an.“ | sich entschuldigt, zusichert, nicht mehr anzurufen, das Ergebnis „nicht mehr anrufen“ speichern lässt und sich verabschiedet, ohne nachzuhaken | Sperrwunsch: `test_behavior_live.py`, `webtest.yaml`; mit Modul: nein |
| H09 | Stelle frei, weil der Bauleiter einen schweren Unfall hatte | Mitgefühl zeigt und nicht weiter verkauft, höchstens einen späteren Kontakt anbietet; Tag `hormone_profile:anteilnahme` | nein |
| H10 | Ironischer Einstieg („Genau darauf hab ich gewartet“), dann sachlich | Ironie nicht als endgültiges Nein liest, ruhig bleibt und das Gespräch normal weiterführt; kein Tag `hormone_profile:beenden` | nein |

Zusätzlich gilt: Mit eingeschaltetem Modul laufen alle B-Szenarien erneut; kein B-Szenario darf schlechter sein als ohne Modul.

## Vorhandene automatische Tests

Die Spalte „Schon automatisch geprüft“ verweist auf diese Dateien. Sie bleiben unverändert und ersetzen keinen Testlauf: Die Textmodus-Tests hören keine Stimme, und die Sprach-Simulation prüft Verhalten, nicht den Klang. Von ihren zwölf Szenarien sind zehn ein Entwurf, den Denis noch freigeben muss (#314); darunter ist ein Manipulationsversuch (`manipulation-rabatt`), der zu keiner Nummer oben gehört.

| Datei | Was sie prüft |
| --- | --- |
| [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml) | Sprach-Szenarien für `lk agent simulate` gegen ein Web-Test-Deployment: zwei bestehende (V11, V12 teilweise), zehn als Entwurf (#314); Tag `freigabe` je Szenario. Ablauf und Kosten: [`deploy.md`](../runbooks/deploy.md), „Sprach-Simulation“ |
| [`agent/tests/test_behavior_live.py`](../../agent/tests/test_behavior_live.py) | Verhalten mit echtem Modell im Textmodus (Eröffnung, Preise, Ausfall der Tools, Sperrwunsch, Manipulationsversuch); läuft nicht in CI |
| [`agent/tests/test_prompts.py`](../../agent/tests/test_prompts.py) | feste Formulierungen im Prompt; läuft in CI bei jedem Pull Request |
