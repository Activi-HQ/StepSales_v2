# Wissensdatenbank Kanäle: Recherche

- **Stand:** 2026-12-21. Issue #435 (Arbeitspakete 3 und 4), Architektur in [ADR-0038](../adr/0038-wissensdatenbank-kanaele.md).
- **Was das ist:** Belege und ein Entwurf, welcher Kanal zu welchem Kunden passt, und die Prüfung, ob Datensätze auf Hugging Face helfen. **Alles hier ist Vorarbeit und Vorschlag.** Entschieden ist nur, was im ADR unter „Entschieden“ steht. In Airtable, n8n und LiveKit wurde nichts geändert.
- **Wie gelesen:** Web-Recherche am 2026-12-21 (zwei Recherche-Läufe von Claude; die Quellen wurden dabei geöffnet, aber nicht ein zweites Mal gegengelesen). Vor der Übernahme einer Zeile nach Airtable die Quelle erneut öffnen. Je Aussage stehen Quelle, Art der Quelle und Belastbarkeit dabei. „Herstellerangabe“ heißt: Der Anbieter sagt das über sich selbst; es ist nicht unabhängig geprüft. Was nicht geöffnet oder nicht bestätigt werden konnte, ist so markiert. Preise vor jeder Verwendung neu lesen (AGENTS.md §4).
- **Kein Wortlaut für die Agentin:** Die Sätze hier sind Arbeitsnotizen. Was die Agentin sagt, gibt Denis frei (Tabelle „Marketing-Aussagen“, Pitch, Leitfaden).

## 1. Ausgangslage im Katalog

Airtable `Kanäle`, nur gelesen am 2026-12-21, ca. 11:25 Uhr (Europe/Sarajevo): 11 Kanäle sind `Aktiv`. Bei allen stehen die Testpreise aus #460 (Marktpreis 3.500 €, Verkaufspreis 3.000 €); sie sagen nichts über echte Preise.

| Kanal | Art | Laufzeit | `Empfehlen wenn` heute |
| --- | --- | ---: | --- |
| stepstone.de Pro | Jobbörse | 30 | Fachkräfte, kaufmännische Stellen, Kunde fragt nach StepStone |
| stepstone.de Pro Plus | Jobbörse | 30 | Schwer zu besetzende Stelle, Zeitdruck |
| stellenanzeigen.de 60 Tage | Jobbörse | 60 | Günstige große Jobbörse; regionale Stellen; Budget unter 1.000 € |
| indeed.de 600 € Budget | Jobbörse | 30 | Viele Bewerbungen schnell; einfache bis mittlere Profile |
| LinkedIn Pro (PJAS) | Jobbörse | 30 | Fach- und Führungskräfte, Büro mit Berufserfahrung |
| Kleinanzeigen + Google for Jobs | Basis | 30 | Immer als Grundlage; kleines Budget |
| JobIQ Programmatic | Programmatic | 30 | Hohe Reichweite ohne Jobbörse; schwer erreichbare Zielgruppen |
| JobIQ Social Media Ad | Social Media | 30 | Passiv Suchende erreichen; Ergänzung zur Jobbörse |
| Bundle Regional I | Regional | 60 | Regionale Stelle, ein Standort |
| salesjob.de | Fachportal | 30 | Vertriebsstellen |
| sekretaerin.de (30 Tage) | Fachportal | 30 | Assistenz, Sekretariat, Office |

Befunde am Bestand:

1. **Die Empfehlung hängt an Freitext.** `Empfehlen wenn` ist ohne Quelle und wird per Stichwort ausgewertet. „Budget unter 1.000 €“ bei stellenanzeigen.de ist eine Preisangabe im Regeltext, die mit dem Verkaufspreis nichts mehr zu tun haben muss.
2. **Behauptungen ohne Beleg:** `Enthält` von Pro Plus („ca. 15 % mehr Bewerbungen“), Pitch von Pro Plus („bringt spürbar mehr Bewerbungen“), Pitch von indeed.de („Auf Indeed suchen die meisten Leute nach Jobs“). Nach der Entscheidung von Denis vom 2026-12-15 gehören solche Sätze in „Marketing-Aussagen“ mit Quelle oder raus.
3. **Katalog und Zielgruppe:** Die Lead-Regeln suchen seit 2026-12-15 nach Pflege, Soziales, Kita, Zahnmedizin, Elektro, Kfz, SHK, Bau, Garten- und Landschaftsbau, Instandhaltung, Produktion, Technik und Planung, Logistik, Gastronomie und Hotel, Kundenservice, Einzelhandel und IT. Büro und Assistenz, Buchhaltung, Controlling, Versicherung und Führung im Verkauf sind gestrichen ([`airtable/schema.md`](../../airtable/schema.md), Abschnitt „Berufsgruppen“). Zwei der elf aktiven Kanäle sind Fachportale für Büro und Vertrieb. Ein Fachportal für Pflege, Handwerk oder Gastronomie ist nicht aktiv.

## 2. Welche Portale für welche Bewerber: unabhängige Quellen

Art der Quelle: U = unabhängig, F = Fachpresse (berichtet über eine Studie), H = Herstellerangabe oder Studie im Auftrag eines Anbieters.

| Nr. | Aussage | Quelle | Art | Belastbarkeit |
| --- | --- | --- | --- | --- |
| Q1 | „Deutschlands beste Jobportale 2026“ (ICR und Jobboersencheck, 2026-09-17): 118.267 Bewertungen, davon 91.325 von Bewerbern und 26.942 von Arbeitgebern. Gewichtet nach Sichtbarkeit, Zufriedenheit und Weiterempfehlung | <https://jobboersencheck.de/news/deutschlands-beste-jobportale-2026-ausgezeichnet-das-sind-die-testsieger> | U (Betreiber eines Bewertungsportals) | hoch |
| Q1a | Generalisten: 1. Stepstone, 2. LinkedIn und Stellenanzeigen.de, 4. Jobware. Jobsuchmaschinen: 1. Indeed, 2. HeyJobs und Stellenonline, 4. Kimeta | wie Q1 | U | hoch |
| Q1b | Blue Collar (1.917 Bewertungen von Bewerbern): 1. Indeed, 2. Yourfirm und Meinestadt.de, 4. HeyJobs. Pink Collar: 1. Indeed, 2. Stepstone, 3. Meinestadt.de | wie Q1 | U | mittel (kleine Basis) |
| Q1c | IT: 1. Stepstone, 2. Jobvector, 3. Indeed; LinkedIn von Platz 2 auf 5. Ingenieure und Technik: 1. Jobvector, 2. Stepstone, 3. e-fellows, 4. Yourfirm | wie Q1 | U | hoch |
| Q1d | Mittelstand (7.778 Bewertungen von Arbeitgebern): 1. Stellenanzeigen.de, 2. Yourfirm und Jobware, 5. Stepstone, 8. Indeed | wie Q1 | U | mittel |
| Q1e | Azubis: 1. Azubiyo, 2. Ausbildung.de, 3. Aubi-plus und Azubi.de. Studierende und Absolventen: 1. e-fellows | wie Q1 | U | hoch |
| Q2 | Jobboersencheck-Award 2026 (2026-04-15, nur Zufriedenheit und Weiterempfehlung). Aus Sicht der Bewerber: Generalisten Stellenanzeigen.de, Jobsuchmaschinen Indeed, Gesundheitswesen praktischArzt, Hotel und Gastronomie Hogapage | <https://jobboersencheck.de/news/jobboersencheck-award-2026-die-besten-jobboersen-fuer-arbeitgeber-und-bewerber-im-ueberblick> | U | hoch |
| Q3 | Trendence „Trend Report Recruiting“ (42.817 Befragte, 04/2022 bis 03/2023). Fachkräfte ohne Studium nutzen: Indeed 36 %, Arbeitsagentur 25 %, Kleinanzeigen 23 %, Stepstone 22 %, XING 18 %, meinestadt.de 16 %, LinkedIn 15 %. Akademiker: Indeed 35 %, LinkedIn 33 %, XING etwa 32 %, Stepstone 29 % | <https://www.personalwirtschaft.de/?p=157882> | F über U | hoch, Daten von 2023 |
| Q4 | Index Recruiting Report 2024 (683 HR-Entscheider): Bei 51 % der Firmen waren Stellenanzeigen auf Facebook, Instagram oder LinkedIn wenig oder nicht erfolgreich | <https://t3n.de/news/?p=1647040> | F über U | mittel |
| Q5 | Blue-Collar-Kompass (im Auftrag von mobileJob.com, 1.012 Nichtakademiker, 12/2018): 51 % haben einen Job per Smartphone gefunden, 38 % mindestens einmal über soziale Medien | <https://www.personalwirtschaft.de/?p=100442> | F über H | gering bis mittel (alt) |
| Q6 | Studie von meinestadt.de (Artikel von 2019, ohne Stichprobe): Fachkräfte mit Berufsausbildung suchen nah am Wohnort, meist online und per Smartphone | <https://www.personalwirtschaft.de/?p=103124> | F über H | gering |

Was die Quellen **nicht** hergeben:

- Keine eigene Kategorie für Vertrieb, Büro, Handwerk, Logistik oder Führungskräfte. salesjob.de und sekretaerin.de kommen in den gelesenen Ergebnissen nicht vor.
- **„Schneller“ ist für keinen Kanal unabhängig belegt.** Zu Programmatic gibt es nur Angaben internationaler Anbieter; zu „JobIQ Programmatic“ und „JobIQ Social Media Ad“ wurde keine Quelle gefunden. Q4 spricht eher gegen pauschale Versprechen für Social-Media-Anzeigen.
- Für regionale Zeitungsportale wurde kein Wirkungsbeleg gefunden. Das Bundle Regional I ist nur über seine Bestandteile gestützt (meinestadt.de und yourfirm.de in Q1b).
- Nicht gefunden oder nicht lesbar: Jobbörsen-Kompass (Crosswater), aktuelle „Recruiting Trends“ (Universität Bamberg), die Studie von KOFA und meinestadt.de von 2024 (PDF ließ sich nicht als Text lesen).

## 3. Herstellerangaben zu den aktiven Kanälen

> **Nachtrag 2026-12-22:** Neuere Belege je Kanal, auch zu StepStone, stellenanzeigen.de und JobIQ, dazu Vorschläge für `Leistungen`, Pitch und `Berufsfelder` stehen in [`KANAL-INHALTE.md`](KANAL-INHALTE.md). Bei Abweichungen gilt der neuere Stand dort.

Das ist der Rohstoff für `Leistungen` und „Marketing-Aussagen“ (#434, #438). Jede Zeile braucht vor der Übernahme die Freigabe von Denis.

| Kanal | Angabe des Anbieters | Quelle | Stand |
| --- | --- | --- | --- |
| stepstone.de Pro, Pro Plus, Pro Ultimate, Pro Campus | Laufzeit, Auffrischung, „Priorisierte Anzeige“, „bis zu 700 Partner-Jobbörsen“; Pro Plus „ca. 15 % mehr Bewerbungen als Pro“, Pro Ultimate „ca. 50 % mehr“ | <https://www.stepstone.de/e-recruiting/produkte/einzelne-stellenanzeigen> | gelesen am 2026-12-15 (#434). **Am 2026-12-21 nicht abrufbar** (mehrere Versuche, Zeitüberschreitung); nicht erneut bestätigt |
| stellenanzeigen.de | „SmartReach“ platziert die Anzeige bei Reichweitenpartnern; Netz aus regionalen Plattformen, Tageszeitungen und Fachportalen; Veröffentlichung „innerhalb von 24 Stunden“ | Seite eines Partners mit Angaben des Anbieters: <https://www.der-paritaetische.de/leistungen-angebote/ihr-verband-ihre-einkaufsvorteile/einkaufsportal/dienstleistungen/stellenanzeigen/stellenanzeigende/> | Seite des Anbieters selbst war gesperrt. Zahl der Partner und Inhalt des 60-Tage-Produkts **nicht belegt** |
| indeed.de (gesponsert) | Abrechnung für Klicks oder begonnene Bewerbungen; Tagesbudget, täglich kündbar; keine feste Preisliste. „3X mehr Bewerbungen als bei kostenlosen Stellenanzeigen“ | <https://de.indeed.com/hire/preise>, <https://de.indeed.com/help/employers/articles/360026629712?co=DE&hl=de> | gelesen 2026-12-21. Wie unser Eintrag „600 € Budget, 30 Tage“ dazu passt, steht im Stellencockpit, nicht bei Indeed |
| LinkedIn | gesponserte Anzeige mit Tages- oder Gesamtbudget, Zahlung pro Aufruf; „3-mal mehr qualifizierte Bewerbungen“ | <https://business.linkedin.com/de/de/hire/jobs-101/pricing> | gelesen 2026-12-21 |
| salesjob.de | „Deutschlands größter Stellenmarkt für Vertriebsjobs“, „seit mehr als 20 Jahren“ | <https://www.salesjob.de/> | gelesen 2026-12-21; keine Zahl zur Reichweite |
| sekretaerin.de | „Deutschlands führender Stellenmarkt für Sekretariat, Assistenz und Office-Management“ | <https://www.sekretaerin.de/> | gelesen 2026-12-21; keine Zahl zur Reichweite |
| Kleinanzeigen | 32,803 Mio. monatlich aktive Nutzer der ganzen Plattform (01 bis 06/2026, Pflichtangabe). Keine Zahl für die Rubrik Jobs gefunden | <https://www.kleinanzeigen.de/impressum.html> | gelesen 2026-12-21 |
| Google for Jobs | Job-Darstellung in der Google-Suche; Aufnahme über strukturierte Daten oder eine Jobseite als Drittanbieter | <https://developers.google.com/search/docs/appearance/structured-data/job-posting?hl=de> | gelesen 2026-12-21. Wie „Kleinanzeigen + Google for Jobs“ technisch zusammenhängt, ist nicht belegt |
| JobIQ Programmatic, JobIQ Social Media Ad, Bundle Regional I | keine öffentliche Quelle gefunden | – | Inhalt nur aus dem Stellencockpit belegbar |

Folgerungen für die Wissensdatenbank:

- Superlative wie „größter“ oder „führender Stellenmarkt“ sind Eigenangaben ohne Zahl. Wenn die Agentin sie sagen soll, dann als Zeile in „Marketing-Aussagen“ mit Art `slogan` und Quelle.
- Vier der elf aktiven Kanäle haben keine öffentliche Quelle für ihren Inhalt. Dort ist das Produktblatt im Stellencockpit die Quelle; es muss mit Lesedatum festgehalten werden (#434).
- Die Zahl „15 %“ ist seit dem 2026-12-15 nicht erneut gelesen. Vor der Freigabe als Aussage noch einmal öffnen.

## 4. Entwurf der Matrix: Berufsfeld → Kanäle

**Entwurf für `Empfehlungsregeln` (ADR-0038, 1.3). Nicht freigegeben.** Nur Kanäle, die heute aktiv sind. Die Berufsfelder sind die aus ADR-0038, 1.4. „Beleg“ verweist auf die Nummern aus Abschnitt 2 und auf Abschnitt 3.

| Berufsfeld | Kanal 1 | Kanal 2 | Kanal 3 | Warum | Beleg | Stärke |
| --- | --- | --- | --- | --- | --- | --- |
| `handwerk_bau` | indeed.de | Kleinanzeigen + Google for Jobs | Bundle Regional I | Fachkräfte ohne Studium suchen am häufigsten auf Indeed und oft auf Kleinanzeigen; meinestadt.de und yourfirm.de stecken im Bundle | Q1b, Q3 | gut |
| `produktion_instandhaltung` | indeed.de | Kleinanzeigen + Google for Jobs | Bundle Regional I | wie Handwerk | Q1b, Q3 | gut |
| `logistik_lager` | indeed.de | Kleinanzeigen + Google for Jobs | JobIQ Social Media Ad | wie Handwerk; Suche per Smartphone und über soziale Medien | Q1b, Q3, Q5 | mittel (Kanal 3 umstritten, Q4) |
| `pflege_soziales` | indeed.de | Bundle Regional I | Kleinanzeigen + Google for Jobs | Indeed liegt bei „Pink Collar“ vorn, meinestadt.de auf Platz 3 | Q1b | **dünn**: kein Pflege-Portal aktiv |
| `medizin_praxis` | indeed.de | Bundle Regional I | – | wie Pflege | Q1b | **dünn** |
| `gastro_hotel` | indeed.de | Kleinanzeigen + Google for Jobs | Bundle Regional I | nur über Blue und Pink Collar gestützt | Q1b, Q3 | **dünn**: Fachportal Hogapage nicht aktiv |
| `handel_kundenservice` | indeed.de | stepstone.de Pro | Bundle Regional I | Plätze 1 bis 3 bei „Pink Collar“ (meinestadt.de über das Bundle) | Q1b | mittel |
| `it` | stepstone.de Pro | indeed.de | LinkedIn Pro | Stepstone Platz 1 und Indeed Platz 3 bei IT; LinkedIn dort zuletzt gefallen | Q1c | gut |
| `technik_ingenieure` | stepstone.de Pro | stellenanzeigen.de 60 Tage | LinkedIn Pro | Stepstone Platz 2 bei Ingenieuren; Stellenanzeigen.de vorn im Mittelstand | Q1c, Q1d, Q3 | mittel: Jobvector (Platz 1) nicht aktiv |
| `buero_kaufmaennisch` | stellenanzeigen.de 60 Tage | stepstone.de Pro | sekretaerin.de (nur Assistenz) | Generalisten auf den Plätzen 1 und 2; sekretaerin.de nur durch Eigenangabe gestützt | Q1a, Q1d, Abschnitt 3 | mittel |
| `vertrieb` | stepstone.de Pro | LinkedIn Pro | salesjob.de | kein Ranking für Vertrieb; Generalisten tragen, salesjob.de nur durch Eigenangabe | Q1a, Abschnitt 3 | schwach |
| `ausbildung` | – | – | – | Die belegten Portale sind nicht aktiv | Q1e | **keine Regel möglich** |
| `sonstiges` | keine Regel; es gilt die heutige Rangfolge über Stichwörter | | | | | |

Region, Dringlichkeit und Budget:

| Kundentyp | Vorschlag | Beleg | Stärke |
| --- | --- | --- | --- |
| Regional, ein Standort, Beruf mit Ausbildung | Bundle Regional I nach vorn (Kanal 1 oder 2) | Q1b, Q6 | mittel |
| Kleines Budget | Kleinanzeigen + Google for Jobs zuerst; die Budget-Grenze rechnet weiter das Tool über den Verkaufspreis | Abschnitt 3 | nur Preislogik, kein Wirkungsbeleg |
| Dringend | **keine eigene Regel.** „Schneller“ ist nicht belegt. Bei stepstone.de kann Pro Plus statt Pro Kanal 1 sein, wenn die Herstellerangabe als Aussage freigegeben ist | Abschnitt 3 | nur Herstellerangabe |
| Längere Suche | stellenanzeigen.de 60 Tage (Laufzeit ist eine Tatsache aus dem Katalog) | Katalog | Tatsache |

Hinweise zum Entwurf:

- Die heutige Regel im Code „bei Dringlichkeit hoch leichter Vorzug für Programmatic, Social Media und Bundle“ hat keinen Beleg. Vorschlag: mit den Regeln entfallen lassen oder nur behalten, wenn Denis sie aus eigener Erfahrung bestätigt (Quelle dann „eigene Erfahrung“).
- JobIQ Programmatic steht in keiner Regel, weil es keine Quelle gibt. Der Kanal bleibt über die Suche und über die Stichwort-Rangfolge erreichbar.
- Die Reihenfolge innerhalb einer Zeile ist ein Vorschlag aus den Rängen der Quellen. Preis und Marge sind nicht eingerechnet; das kann die Reihenfolge ändern und ist eine Entscheidung von Denis.

### Lücken im aktiven Katalog

Im Katalog (198 Einträge) gibt es zu den dünnen Feldern Einträge, die nicht `Aktiv` sind (Namen gelesen am 2026-12-21; Preise und Inhalte nicht geprüft):

| Berufsfeld | Im Katalog vorhanden, nicht aktiv | Beleg für das Portal |
| --- | --- | --- |
| `pflege_soziales`, `medizin_praxis` | Bundle Fachbereich Pflege, Bundle Fachbereich Medizin, pflegejob.de, Pflegestellenmarkt, kliniken.de 60 Tage Pflege, medi-jobs.de, medi-karriere.de, praktischarzt.de | praktischArzt: Q2 (Gesundheitswesen). Für die übrigen kein Beleg gesucht |
| `handwerk_bau` | Handwerkerstellenmarkt.de (drei Pakete), handwerkerstellen.de (45 Tage), meinestadt (mehrere Produkte), bauingenieur24.de | meinestadt.de: Q1b |
| `gastro_hotel` | hogapage SC | Q2 |
| `technik_ingenieure`, `it` | jobvector.de (Professional 30 und 60), ingenieur.de, ingenieurcenter.de, IT-Jobs Matching Machine, jobware.de | Jobvector: Q1c; Jobware: Q1a |
| `ausbildung` | Bundle Auszubildende / Azubi, azubi.de (90 Tage), meinestadt.de 90 Tage Azubis, stepstone.de Pro Campus, jobware.de Campus-Anzeige | Azubi.de: Q1e |

> **Nachtrag 2026-12-22:** Pflege, Medizin, Handwerk und Gastronomie sind geprüft, mit Quellen und einer Empfehlung für die ersten fünf Kanäle: [`KANAL-INHALTE.md`](KANAL-INHALTE.md), Abschnitte 1 bis 4 (Entscheidung Denis vom selben Tag, #434, #136).

Welche davon aktiv werden, entscheidet Denis (#136; ADR-0038, Offen 10). Für jeden braucht es Einkauf, Marktpreis, Verkaufspreis, `Leistungen` mit Quelle und einen Pitch.

## 5. Rechtlicher Hinweis zu Aussagen und Preisvergleichen

Keine Rechtsberatung; die Einordnung ist eine Ableitung von Claude und gehört vor dem Echtbetrieb geprüft.

- **§ 5 UWG gilt auch zwischen Unternehmen.** Absatz 1 schützt „Verbraucher oder sonstige Marktteilnehmer“. Unwahre oder täuschende Angaben über Preis, Preisvorteil oder Merkmale der Leistung sind auch gegenüber Firmenkunden unlauter. <https://www.gesetze-im-internet.de/uwg_2004/__5.html>
- **§ 11 PAngV** (niedrigster Preis der letzten 30 Tage bei Preisermäßigungen) gilt nach dem Wortlaut nur gegenüber Verbrauchern. <https://www.gesetze-im-internet.de/pangv_2022/__11.html>
- **Vergleich mit einem Listenpreis:** Der Vergleichspreis muss stimmen und zum Zeitpunkt der Aussage noch gelten (Fachbeitrag: <https://www.it-recht-kanzlei.de/streichpreise-was-gilt-es-hier-zu-beachten.html>). Für uns heißt das: `Listenpreis SC` muss der Preis sein, den der Anbieter aktuell selbst verlangt, mit Quelle und Lesedatum. „Listenpreis des Anbieters“ lässt sich belegen; „Marktpreis“ ist eine weiter gehende Behauptung. Bei Bundles ist zu klären, was der Vergleichspreis ist (Summe der Einzelpreise).
- **Herstellerangaben** („ca. 15 % mehr Bewerbungen“) sollten als Angabe des Anbieters gesagt werden („laut StepStone“), mit der Quelle in Airtable. Wer sie als eigene Aussage sagt, steht selbst dafür ein.
- Mit den Testpreisen (3.500 € / 3.000 €) wäre jede genannte Ersparnis falsch. Ein Marktpreis geht erst an die Agentin, wenn echte Preise eingetragen sind (ADR-0038, Offen 2).

## 6. Datensätze auf Hugging Face

Geprüft am 2026-12-21 über `https://huggingface.co/api/datasets/<id>`, `https://huggingface.co/api/models/<id>` und die jeweilige Datenkarte. „Keine Angabe“ heißt: Auf der Karte fehlt das Lizenzfeld, und im Repo liegt keine Lizenzdatei. Zugangsbeschränkte Datensätze wurden nicht angefragt, weil das eine Anmeldung und die Zustimmung zu Bedingungen verlangt.

### 6.1 Die Datensätze aus #435, nachgeprüft

| Datensatz | Sprache | Größe | Lizenz laut Karte | Zugang | Kommerziell nutzbar |
| --- | --- | --- | --- | --- | --- |
| `ICIP/TeleSalesCorpus` | Feld fehlt; Inhalt ist Chinesisch (Stichprobe) | etwa 2.000 Dialoge | keine Angabe | offen | ungeklärt |
| `gong-io-research/call-playbook` | Englisch | 1.000 bis 10.000 Zeilen | „other“ (eigene Lizenz, nicht gelesen) | nach Anmeldung | ungeklärt |
| `AIxBlock/91706-real-world-call-center-scripts-english` (leitet um auf `AIxBlock/92k-real-world-call-center-scripts-english`) | Englisch | 91.706 Transkripte | CC BY-NC 4.0 | offen | **nein** |
| `goendalf666/sales-conversations` | Englisch | 3.412 Zeilen, synthetisch | keine Angabe | offen | ungeklärt |
| `DeepMostInnovations/saas-sales-conversations` | Englisch | Angaben widersprüchlich (10.000 bis 1 Mio.), synthetisch | Apache-2.0 | offen | ja |
| `liva-ai/real-sales` | Englisch | unter 1.000, Audio mit Transkript | keine Angabe | offen | ungeklärt |
| `liva-ai/mock-sales` | – | – | – | **nicht abrufbar** (401) | – |

Berichtigung zu #435: `ICIP/TeleSalesCorpus` ist chinesisch, nicht „Sprache nicht angegeben“. `liva-ai/mock-sales` ist nicht (mehr) öffentlich; am ähnlichsten ist `liva-ai/roleplay-sales-1` (Englisch, nach Anmeldung, keine Lizenzangabe).

### 6.2 Suche nach Kanalwissen, Berufsfeldern und deutschen Gesprächen

| Treffer | Inhalt | Lizenz | Nutzen |
| --- | --- | --- | --- |
| `mischeiwiller/german-job-postings` | 70.584 Stellen aus der Jobbörse der Bundesagentur: Titel, Region, KldB 2010, ESCO-Beruf; ohne Anzeigentext | CC BY 4.0 | Beispielpaare „Jobtitel → Berufsgruppe“ zum Testen der Zuordnung |
| `theirstack/germany-job-postings-dataset` | 5.000 Stellen als Stichprobe; **kein Feld für das Quellportal** | CC BY 4.0 | echte Jobtitel als Testmaterial |
| `Jobs-database/job-titles` | 105.323 Jobtitel mit Häufigkeit, mehrsprachig, ohne Berufscode | CC BY 4.0 | reale Schreibweisen für Tests |
| `serbog/job_listing_german_cleaned` | 718.430 deutsche Anzeigen mit ESCO-Codes | keine Angabe, Herkunft unklar | nicht verwenden |
| Modell `TechWolf/JobBERT-v3` | Embeddings für Jobtitel, auch Deutsch | MIT | Rückfall, falls die Zuordnung zum Berufsfeld über das Sprachmodell nicht reicht |
| Modell `mischeiwiller/jobbert-de` | Klassifikator Jobtitel → ESCO-Beruf | Apache-2.0 | dünn belegt (208 Prüfzeilen) |
| Modell `agne/jobGBERT` | Sprachmodell auf Schweizer Anzeigen | CC BY-NC-SA 4.0 | **nicht nutzbar** |
| `umitunker/b2b-sales-objection-taxonomy` | acht Kategorien von B2B-Einwänden (Englisch, Türkisch) | MIT | Checkliste für Einwand-Szenarien |
| `InfoBayAI/German_Call_Center_Audio_Dataset_*` | deutsche Callcenter-Audios, öffentlich nur zwei Beispiele | CC BY 4.0, nach Anmeldung | nicht geprüft |

Ohne Treffer blieben unter anderem „stellenanzeigen“, „jobbörse“, „verkaufsgespräch“, „german sales“, „recruiting channel“ und „stepstone“. **Einen Datensatz über Reichweite, Eignung oder Leistung deutscher Jobbörsen gibt es dort nicht**, ebenso keine deutschen Telesales-Dialoge.

Amtliche Quellen für Berufsgruppen, außerhalb von Hugging Face:

- **KldB 2010, Fassung 2020** (Bundesagentur für Arbeit): Berufs- und Tätigkeitsverzeichnis und „Berufssektoren und Berufssegmente“ als freier Download, <https://statistik.arbeitsagentur.de/DE/Navigation/Grundlagen/Klassifikationen/Klassifikation-der-Berufe/KldB2010-Fassung2020/Arbeitsmittel/Arbeitsmittel-Nav.html>. Die 14 Berufssegmente liegen nah an den Berufsfeldern aus ADR-0038. Eine ausdrückliche Lizenz wurde nicht gefunden; vor einer Übernahme ins Repo die Hinweise der Bundesagentur zur Quellenangabe lesen.
- **ESCO** (EU): Download in allen Sprachen, <https://esco.ec.europa.eu/en/use-esco/download>. Die Seite verweist auf die Legal Notice der Kommission (CC BY 4.0, sofern nicht anders angegeben); eine eigene Lizenzseite von ESCO wurde nicht gefunden.

### 6.3 Urteil

| Zweck | Hilft Hugging Face? |
| --- | --- |
| Wissen über Kanäle (welches Portal für wen, Inhalt, Preis) | **Nein.** Das kommt aus den Seiten der Anbieter, aus Umfragen (Abschnitte 2 und 3) und aus eigener Erfahrung |
| Stelle einem Berufsfeld zuordnen | Kaum nötig. ADR-0038 lässt das Sprachmodell das Berufsfeld aus einer festen Liste wählen. Die Datensätze mit KldB taugen als Testmaterial dafür (20 bis 50 Jobtitel mit erwartetem Feld), nicht als Laufzeit-Baustein |
| Testszenarien und Einwände für Tester und Coach (ADR-0022, #224) | Als Anregung: `DeepMostInnovations/saas-sales-conversations` (Apache-2.0) und die Einwand-Taxonomie (MIT). Englisch und synthetisch; deutsche Szenarien müssen selbst geschrieben werden |
| Fine-Tuning | Nein. GPT-Live wird nicht nachtrainiert |

Lizenzrisiken: Datensätze ohne Lizenzangabe geben keine Nutzungsrechte; „NC“ schließt StepSales aus. CC BY auf gesammelten Stellenanzeigen deckt laut Datenkarte von TheirStack nur die Zusammenstellung, der Anzeigentext gehört dem Arbeitgeber. Firmennamen und Anzeigentexte aus solchen Daten gehören nicht ins Repo (AGENTS.md §7).
