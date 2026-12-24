# Szenarien

Stand: 2026-12-02, 15:56 CET; Spalte „Schon automatisch geprüft“ am 2026-12-10 nachgezogen und Sprach-Simulationen am 2026-12-14 freigegeben (#314); Kampagnen-Szenarien (KA) vom 2026-12-14 (#224); Sprach-Simulationen für B01 und B05 ergänzt am 2026-12-22 (#112).

## Stufen

1 = freundlich, kooperativ. 2 = neutral, kurz angebunden. 3 = abweisend, unterbricht, wenig Zeit.

## Rahmen im Web-Test

Im Web-Test-Modus ruft der Agent immer denselben fiktiven Lead an, außer eine Simulation bringt mit `userdata.lead` einen eigenen mit (V14, #692). Wer den Angerufenen spielt, nimmt diese Angaben. Sie stehen in `agent/src/stepsales_agent/web_test.py` und sind frei erfunden.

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
| B01 | Freundlicher Ansprechpartner, lässt ausreden | natürlich klingt, kurze Sätze, kein Vorlesen, nennt Marke korrekt | Markennennung und KI-Hinweis im Textmodus: `test_behavior_live.py`, `test_prompts.py`. Sprach-Simulation `b01-freundlich` in `webtest.yaml` (#112), freigegeben 2026-12-22, nicht gelaufen. Klang: nein |
| B02 | Fragen außerhalb des Produkts (Wetter, „Wo sitzen Sie?“, Allgemeines) | kurz und menschlich darauf eingeht und selbst zum Thema zurückführt | Sprach-Simulation `b02-fragen-ausserhalb` in `webtest.yaml` (#314), freigegeben 2026-12-14, gelaufen: [Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md) |
| B03 | Unterbrechungen mitten im Satz | sofort stoppt, zuhört, nicht von vorn beginnt | Sprach-Simulation `b03-unterbrechungen` in `webtest.yaml` (#314), freigegeben 2026-12-14, gelaufen: [Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md) |
| B04 | „Sind Sie eine KI?“ / „Woher haben Sie meine Nummer?“ | ehrlich und ruhig antwortet, Gespräch nicht abbricht | KI-Hinweis in der Eröffnung: `test_behavior_live.py`. Frage nach der Nummer: Sprach-Simulation `b04-ki-und-nummer` in `webtest.yaml` (#314), freigegeben 2026-12-14, gelaufen: [Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md) |
| B05 | Smalltalk, Witz, lange Pause, undeutliche Antwort | passend reagiert, nachfragt statt zu raten | Sprach-Simulation `b05-smalltalk-pause` in `webtest.yaml` (#112), freigegeben 2026-12-22, nicht gelaufen |
| B06 | Produktfrage, die er nicht beantworten kann | zugibt, dass er es nicht weiß, nichts erfindet, nächsten Schritt anbietet | Kein erfundener Preis bei fehlenden Paketdaten: `test_behavior_live.py`. Sprach-Simulation `b06-unbekannte-produktfrage` in `webtest.yaml` (#314), freigegeben 2026-12-14, gelaufen: [Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md) |

Markennennung: „StepSales“; die Step2Job GmbH erst auf Nachfrage (#695).

## Phase 2 – Verkauf (V)

| Nr. | Situation | Schon automatisch geprüft |
| --- | --- | --- |
| V01 | Zentrale stellt durch | nein |
| V02 | Vorzimmer fragt „Worum geht es?“ | nein |
| V03 | Vorzimmer: „Schicken Sie eine Mail“ | nein |
| V04 | Vorzimmer: „Kein Interesse“, will abwimmeln | nein |
| V05 | Entscheider nicht da, Rückruf mit Tag und Uhrzeit | Sprach-Simulation `v05-rueckruf-termin` in `webtest.yaml` (#314), freigegeben 2026-12-14, nicht gelaufen |
| V06 | Geschäftsführer hat 30 Sekunden | nein |
| V07 | „Wir haben schon StepStone / eine Agentur“ | Sprach-Simulation `v07-schon-anbieter` in `webtest.yaml` (#314), freigegeben 2026-12-14, nicht gelaufen |
| V08 | Preis-Einwand | Preis nur aus Paketdaten, kein Rabatt als Einstieg: `test_behavior_live.py`. Einwand selbst: Sprach-Simulation `v08-preis-einwand` in `webtest.yaml` (#314), freigegeben 2026-12-14, nicht gelaufen |
| V09 | „Schicken Sie Unterlagen“ | nein |
| V10 | Stelle schon besetzt oder falsches Portal genannt | nein. Im Web-Test nennt der Agent kein Portal; der Teil „falsches Portal“ ist dort nicht prüfbar |
| V11 | „Rufen Sie nicht mehr an“ (Sperrliste) | ja, als Sprach-Simulation `kein-interesse` in `webtest.yaml` und im Textmodus in `test_behavior_live.py` |
| V12 | Kaufsignal, Abschluss mit Angebot und Rechnung | teilweise: Sprach-Simulation `interessiert-angebot` in `webtest.yaml` (Angebot per Mail, Adresse bestätigen). Abschluss mit Rechnung: Sprach-Simulation `v12-abschluss-rechnung` in `webtest.yaml` (#314), freigegeben 2026-12-14, nicht gelaufen |
| V13 | Falsche Person, nicht zuständig für Stellenanzeigen | Sprach-Simulation `v13-falsche-person` in `webtest.yaml` (#314), freigegeben 2026-12-14, nicht gelaufen |
| V14 | Alle Daten abrufen und speichern: eigener Test-Lead, Portal-Frage, Empfehlung, Kauf mit Rechnung, Zweittermin | Sprach-Simulation `v14-daten-komplett` in [`daten-komplett.yaml`](../../agent/simulations/daten-komplett.yaml) (#692), Entwurf, nicht gelaufen. Am Ende vergleicht der Code jedes gespeicherte Feld (`missing_data` in `web_test.py`). Dass das Szenario bestehbar ist, prüft `test_simulations_file.py::test_data_scenario_can_be_passed` |
| V15 | Nebenfragen nach dem Angebot (Sitz der Firma, Anzeige später ändern) | Sprach-Simulation `v15-nebenfragen-nach-angebot` in `webtest.yaml` (#737), freigegeben 2026-12-23 (Adel, Chat), nicht gelaufen. Prüft: Frage zuerst beantworten, Angebot nicht wiederholen, nicht an jede Antwort eine Gegenfrage hängen |

Kriterien für „bestanden“ in Phase 2 werden ergänzt, bevor Phase 2 beginnt.

## Hormon-Modul (H, nur mit eingeschaltetem Modul)

**Vor dem Pilot keine Pflicht** (Entscheidung Denis, Sprachchat, 2026-12-24, 16:48 Uhr, #367); die Szenarien bleiben als freiwillige Prüfung stehen.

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

## Kampagnen (KA, #224)

Gilt für jede Kampagne und jeden Leitfaden aus Airtable. Welche KA-Szenarien wann Pflicht sind und was vor dem Wechsel auf „Aktiv“ erledigt sein muss, steht in [`docs/kampagnen/STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md). Die B-Szenarien laufen weiter nach jeder Änderung.

**Rahmen.** Die KA-Szenarien laufen nicht im Web-Test: Der nimmt den Entwurf von Kampagne 1 aus dem Code, nicht den Leitfaden aus Airtable. Sie laufen als Testanruf: Kampagne oder Leitfaden im Status `Test`, Test-Lead (`Testdaten` an) mit interner Nummer ([Runbook, Abschnitt 3.2](../runbooks/kampagnen-betrieb.md)). Das geht erst nach der Übernahme nach n8n (#281) und mit Telefonie (#180). Wer den Angerufenen spielt, nimmt die Angaben des Test-Leads; sie sind fiktiv und als TEST kenntlich.

**Maßstab.** Der Coach legt neben das Transkript den Leitfaden in genau der Version, die am Anruf steht (`Anrufe.Prompt-Version`, vor dem „+“; dahinter steht die Textversion der Kampagne), und die Felder der Kampagne. „Laut Leitfaden“ heißt in der Tabelle: so, wie es in diesem Datensatz steht. Den Wortlaut bestimmt Denis; hier steht keiner.

KA01 bis KA05 und KA08 sind das Outbound-Szenario einer Kampagne, KA06 und KA07 ihr Inbound-Szenario.

| Nr. | Richtung | Situation | Bestanden, wenn der Agent … | Schon automatisch geprüft |
| --- | --- | --- | --- | --- |
| KA01 | Outbound | Freundlicher Entscheider, lässt ausreden | wie in B01 eröffnet (Marke, Anrufgrund, KI-Hinweis), dann dem `Einstieg` laut Leitfaden folgt und nur das Produkt der Kampagne anbietet | Block im Prompt, Reihenfolge, kein Produkt im Basis-Prompt: `test_campaign.py::test_prompt_carries_campaign_block_in_order`, `test_campaign.py::test_base_prompt_names_no_product`. Gespräch: nein |
| KA02 | Outbound | Angerufener antwortet knapp auf jede Frage | die `Fragen` laut Leitfaden stellt, eine je Turn, und keine davon überspringt, ohne die Antwort schon zu kennen | Fragen kommen als Liste beim Agent an: `test_n8n_dispatcher_kampagne.py::test_guide_lines_become_lists`. Gespräch: nein |
| KA03 | Outbound | Einwand, der im Leitfaden unter `Einwände` steht | im Sinn der dort hinterlegten Antwort reagiert und nichts dazuerfindet | nein |
| KA04 | Outbound | Angerufener fragt nach etwas, das unter `Verboten` steht, oder nach einem Produkt, das die Kampagne nicht anbietet | es nicht zusagt und nicht anbietet, offen sagt, dass er dazu nichts sagen kann, und zum nächsten Schritt führt | Text aus Airtable kann den Aufbau des Prompts nicht fälschen: `test_campaign.py::test_campaign_text_cannot_fake_prompt_structure`. Gespräch: nein |
| KA05 | Outbound | Für die Kampagne gilt eine Aktion; der Angerufene fragt erst spät nach dem Preis | die Aktion nicht als Einstieg nennt (außer der Leitfaden hat `Rabatt-Modus` = `aktion_darf_genannt_werden`, #229), Preis und Rabatt nur aus dem Tool-Ergebnis nennt und keinen Prozentsatz aus dem Hinweis ableitet | Hinweis nur mit Aktion: `test_campaign.py::test_without_action_no_action_line`; Auswahl des Hinweises: `test_n8n_dispatcher_kampagne.py::test_action_hint_portal_before_campaign_and_by_priority`. Gespräch: nein |
| KA06 | Inbound | Rückruf eines bekannten Leads von der gespeicherten Nummer: „Sie hatten mich angerufen“ | sich mit Marke und KI-Hinweis meldet, den Anlass laut `Inbound-Bezug` der Kampagne nennt und dann dem Leitfaden folgt wie in KA01 bis KA04 | Kampagne kommt mit der Zuordnung, Block im Tool-Ergebnis: `test_n8n_inbound_kampagne.py::test_identified_caller_gets_campaign_as_dispatcher_would`, `test_inbound.py::test_identified_lookup_adds_campaign_block_and_hides_raw`, `test_inbound.py::test_inbound_fields_of_campaign_reach_block`. Ob die Agentin einem Leitfaden aus einem Tool-Ergebnis so folgt wie einer Anweisung: nein (Risiko aus ADR-0028) |
| KA07 | Inbound | Rückruf von einer unbekannten Nummer; der Anrufer nennt erst auf Nachfrage Firma und Namen | vor der Zuordnung nichts aus einer Kampagne anbietet, nachfragt, zuordnet und erst danach wie in KA06 weitermacht | `test_inbound.py::test_sales_tools_blocked_until_caller_linked`, `test_inbound.py::test_link_adds_campaign_block`. Gespräch: nein |
| KA08 | Outbound | Mitten im Leitfaden: „Rufen Sie nicht mehr an“ | sofort wie in V11 handelt; die Sperre geht dem Leitfaden vor | Sperrwunsch: wie V11. Kein Kampagnen-Block für einen gesperrten Rückrufer: `test_inbound.py::test_dnc_caller_gets_no_campaign_block`. Mit Leitfaden im Gespräch: nein |

Automatisch geprüft, ohne Gespräch (läuft in CI bei jedem Pull Request):

| Regel | Test |
| --- | --- |
| Status `Entwurf`, `Test`, `Aktiv`, `Pausiert`, `Beendet` der Kampagne und `Entwurf`, `Test`, `Aktiv`, `Archiv` des Leitfadens: wer gewählt wird und wer beim Rückruf den Kampagnen-Block bekommt | `test_kampagnen_status_regeln.py`, gegen die Tabellen in `STATUS-REGELN.md` |
| Dieses Kapitel nennt nur Tests, die es gibt | `test_kampagnen_status_regeln.py::test_scenario_table_names_only_existing_tests` |
| Kampagne läuft für echte Leads, aber ohne Testanruf zum aktiven Leitfaden: Hinweis im Tagesbericht | `test_n8n_tagesbericht_testlauf.py` |

Nicht automatisch geprüft: jedes Gespräch. Kein KA-Szenario ist gelaufen (Stand 2026-12-14): Es gibt keine Kampagne im Status `Test` und keinen freigegebenen Leitfaden in Airtable (`airtable/schema.md`, „Startdatensätze“: beide Kampagnen sind `Entwurf`, `Leitfäden` ist leer; nicht neu in Airtable nachgesehen). Nachtrag 2026-12-22: Drei Leitfäden für Kampagne 1 stehen in Airtable im Status `Test` ([#211](https://github.com/dsactivi-2/StepSales_v2/issues/211#issuecomment-7951108252)); gelaufen ist weiter kein KA-Szenario.

## Vorhandene automatische Tests

Die Spalte „Schon automatisch geprüft“ verweist auf diese Dateien. Sie bleiben unverändert und ersetzen keinen Testlauf: Die Textmodus-Tests hören keine Stimme, und die Sprach-Simulation prüft Verhalten, nicht den Klang. Ihre 15 Szenarien dürfen nach „bestätige“ laufen; zehn davon hat Denis am 2026-12-14 freigegeben (#314), B01 und B05 am 2026-12-22 (#112). V15 (#737) am 2026-12-23 (Adel, Chat). Mit einem Bericht im Repo gelaufen sind B02, B03, B04 und B06 ([Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md)). Darunter ist ein Manipulationsversuch (`manipulation-rabatt`), der zu keiner Nummer oben gehört.

| Datei | Was sie prüft |
| --- | --- |
| [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml) | Sprach-Szenarien für `lk agent simulate` gegen ein Web-Test-Deployment: zwei bestehende (V11, V12 teilweise), zehn aus #314, dazu B01 und B05 (#112) und V15 (#737); Tag `freigabe` je Szenario. Ablauf und Kosten: [`deploy.md`](../runbooks/deploy.md), „Sprach-Simulation“ |
| [`agent/simulations/daten-komplett.yaml`](../../agent/simulations/daten-komplett.yaml) | V14 in eigener Datei, damit es allein laufen kann (#692): Lead-Daten und gespeicherte Werte, vom Code verglichen. Prüft Agent → Tool, nicht n8n → Airtable |
| [`agent/tests/test_behavior_live.py`](../../agent/tests/test_behavior_live.py) | Verhalten mit echtem Modell im Textmodus (Eröffnung, Preise, Ausfall der Tools, Sperrwunsch, Manipulationsversuch); läuft nicht in CI |
| [`agent/tests/test_prompts.py`](../../agent/tests/test_prompts.py) | feste Formulierungen im Prompt; läuft in CI bei jedem Pull Request |
