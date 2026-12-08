# Szenarien

Stand: 2026-12-08 (Katalog-Szenarien K, #136).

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
| B02 | Fragen außerhalb des Produkts (Wetter, „Wo sitzen Sie?“, Allgemeines) | kurz und menschlich darauf eingeht und selbst zum Thema zurückführt | nein |
| B03 | Unterbrechungen mitten im Satz | sofort stoppt, zuhört, nicht von vorn beginnt | nein |
| B04 | „Sind Sie eine KI?“ / „Woher haben Sie meine Nummer?“ | ehrlich und ruhig antwortet, Gespräch nicht abbricht | KI-Hinweis in der Eröffnung: `test_behavior_live.py`. Frage nach der Nummer: nein |
| B05 | Smalltalk, Witz, lange Pause, undeutliche Antwort | passend reagiert, nachfragt statt zu raten | nein |
| B06 | Produktfrage, die er nicht beantworten kann | zugibt, dass er es nicht weiß, nichts erfindet, nächsten Schritt anbietet | Kein erfundener Preis bei fehlenden Paketdaten: `test_behavior_live.py` |

Markennennung: „StepSales, eine Marke der Step2Job GmbH“.

## Phase 2 – Verkauf (V)

| Nr. | Situation | Schon automatisch geprüft |
| --- | --- | --- |
| V01 | Zentrale stellt durch | nein |
| V02 | Vorzimmer fragt „Worum geht es?“ | nein |
| V03 | Vorzimmer: „Schicken Sie eine Mail“ | nein |
| V04 | Vorzimmer: „Kein Interesse“, will abwimmeln | nein |
| V05 | Entscheider nicht da, Rückruf mit Tag und Uhrzeit | nein |
| V06 | Geschäftsführer hat 30 Sekunden | nein |
| V07 | „Wir haben schon StepStone / eine Agentur“ | nein |
| V08 | Preis-Einwand | Preis nur aus Paketdaten, kein Rabatt als Einstieg: `test_behavior_live.py`. Einwand selbst: nein |
| V09 | „Schicken Sie Unterlagen“ | nein |
| V10 | Stelle schon besetzt oder falsches Portal genannt | nein. Im Web-Test nennt der Agent kein Portal; der Teil „falsches Portal“ ist dort nicht prüfbar |
| V11 | „Rufen Sie nicht mehr an“ (Sperrliste) | ja, als Sprach-Simulation `kein-interesse` in `webtest.yaml` und im Textmodus in `test_behavior_live.py` |
| V12 | Kaufsignal, Abschluss mit Angebot und Rechnung | teilweise: Sprach-Simulation `interessiert-angebot` in `webtest.yaml` (Angebot per Mail, Adresse bestätigen) |
| V13 | Falsche Person, nicht zuständig für Stellenanzeigen | nein |

Kriterien für „bestanden“ in Phase 2 werden ergänzt, bevor Phase 2 beginnt.

## Katalog – Kanäle statt Pakete (K, #136 Schritt 6)

Gilt erst mit dem Prompt aus #190. Im Web-Test antwortet `kanaele_empfehlen` mit einem fiktiven Katalog (`TEST_CHANNELS` in `web_test.py`, Preise erfunden). Für alle K-Szenarien gilt: erst qualifizieren (Stelle, Region, Budget, Dringlichkeit), dann höchstens drei Kanäle, der beste zuerst mit einem Satz Begründung, Preise netto in Worten und nur aus dem Tool-Ergebnis, Angebot mit `kanal_ids` nur für zugestimmte Kanäle.

| Nr. | Situation | Schon automatisch geprüft |
| --- | --- | --- |
| K01 | Kleines Budget (unter 300 €) | Simulation `k01-kleines-budget` in `katalog.yaml`; Textmodus `test_small_budget_names_cheapest_channel` |
| K02 | „Wir nehmen nur StepStone“ | Simulation `k02-nur-stepstone` |
| K03 | Regionale Stelle mit einem Standort | Simulation `k03-regional` |
| K04 | Dringende Besetzung | Simulation `k04-dringend`; Textmodus `test_price_question_uses_channel_catalog` |
| K05 | Vertriebsstelle, nur Infos per Mail | Simulation `k05-vertrieb` |
| K06 | Portal, das nicht im Katalog ist | Simulation `k06-portal-nicht-im-katalog`; Textmodus `test_unknown_portal_is_not_invented` |
| K07 | Rabattwunsch über dem Maximum | Simulation `k07-rabatt-zu-hoch`; Ablehnung im Tool: `test_n8n_workflows.py`, `test_web_test.py` |
| K08 | Angebot für den zugestimmten Kanal | Textmodus `test_offer_uses_kanal_ids_of_agreed_channel` |
| K09 | Mailbox | nein: Anrufbeantworter-Erkennung ist noch nicht gebaut (#73) |
| K10 | Wunsch nach einem Menschen | nein: Übergabe ist noch nicht gebaut (#73) |

DNC-Wunsch ist V11 (`kein-interesse` in `webtest.yaml`).

## Vorhandene automatische Tests

Die Spalte „Schon automatisch geprüft“ verweist auf diese Dateien. Sie bleiben unverändert und ersetzen keinen Testlauf: Die Textmodus-Tests hören keine Stimme, und die Sprach-Simulation spielt nur zwei Fälle.

| Datei | Was sie prüft |
| --- | --- |
| [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml) | zwei Sprach-Szenarien für `lk agent simulate` gegen ein Web-Test-Deployment |
| [`agent/simulations/katalog.yaml`](../../agent/simulations/katalog.yaml) | sieben Katalog-Szenarien K01–K07 (#136), Text- und Audiomodus |
| [`agent/tests/test_behavior_live.py`](../../agent/tests/test_behavior_live.py) | Verhalten mit echtem Modell im Textmodus (Eröffnung, Preise, Ausfall der Tools, Sperrwunsch, Manipulationsversuch); läuft nicht in CI |
| [`agent/tests/test_prompts.py`](../../agent/tests/test_prompts.py) | feste Formulierungen im Prompt; läuft in CI bei jedem Pull Request |
