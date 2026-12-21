# ADR-0014: Lead-Pilot – Quellen und Berufsfilter

- **Status:** Vorgeschlagen (Owner-Entscheidungen F1–F3, Firmengröße und Ausschlüsse vom 2026-11-26 eingearbeitet; Suchbegriffe freigegeben 2026-11-27; erste Welle der Erweiterung freigegeben 2026-12-09, #204; Berufsliste geändert 2026-12-15, #204)
- **Datum:** 2026-11-26
- **Issue:** #36

## Kontext

Für den Pilot brauchen wir Firmen mit frischen Stellenanzeigen und einer Kontaktperson aus der Anzeige. Der Owner hat entschieden:

| Punkt | Entscheidung |
| --- | --- |
| F1 Recht | Ohne Anwaltsprüfung. Argumentation: Eine aktuelle Stellenanzeige zeigt konkreten Bedarf, die Firma nutzt solche Dienste bereits (mutmaßliche Einwilligung, UWG § 7 Abs. 2 Nr. 1). Kontakt nur aus der Anzeige selbst, nicht aus dem Impressum. |
| F2 Quellen | kimeta.de und meinestadt.de über Apify |
| F3 Region / Filter | Bundesweit, kein Regionsfilter. Filter nach Berufen: gefragte, schwer zu besetzende kaufmännische Berufe (White-Collar) |
| Anbindung | Apify-API direkt per n8n HTTP Request (keine Community-Node) |

Die BA-Engpassanalyse lehnt der Owner als zu alt ab. Gesucht war eine aktuelle, kostenlose, zuverlässige Quelle mit wenig Aufwand.

## Entscheidung

**Datenbasis: Indeed Hiring Lab, Datei `DE/job_postings_by_sector_DE.csv`** im Repo [`hiring-lab/job_postings_tracker`](https://github.com/hiring-lab/job_postings_tracker).

Verifiziert am 2026-11-26:

- Tageswerte, wöchentlich aktualisiert; letzter Datenpunkt 2026-11-13.
- Lizenz CC BY 4.0. Nutzung erlaubt, Quellenangabe „Indeed Hiring Lab“ ist Pflicht.
- Werte sind ein Index (1.2.2020 = 100), saisonbereinigt, je Sektor getrennt für `total postings` (alle offenen) und `new postings` (neu geschaltete). Es sind **keine absoluten Stellenzahlen**.

**Methode (Annahme, kein offizieller Indeed-Indikator):**
Verhältnis `total / new` je Sektor. Liegt es über 1, sind im Verhältnis zu 2020 mehr Anzeigen online, als neu dazukommen. Anzeigen bleiben also länger stehen. Das werten wir als Signal für „schwer zu besetzen“.

Stand 2026-11-13, kaufmännische Sektoren:

| Sektor (Indeed) | total | neu | total/neu | total ggü. Vorjahr |
| --- | ---: | ---: | ---: | ---: |
| Insurance | 91,5 | 54,8 | **1,67** | −11,7 % |
| Accounting | 122,2 | 100,9 | **1,21** | −11,3 % |
| Banking & Finance | 102,6 | 89,8 | **1,14** | +0,1 % |
| Administrative Assistance | 100,9 | 92,7 | **1,09** | −16,0 % |
| Customer Service | 68,3 | 62,8 | 1,09 | −24,6 % |
| Legal | 91,4 | 86,0 | 1,06 (ausgeschlossen) | −1,5 % |
| Project Management | 79,9 | 79,6 | 1,00 | −9,1 % |
| Sales | 93,5 | 103,0 | 0,91 | −11,0 % |
| Management | 106,4 | 118,9 | 0,89 | −8,2 % |
| Marketing | 62,2 | 74,5 | 0,84 | −15,5 % |
| Human Resources | 79,4 | 99,1 | 0,80 | −4,6 % |

**Pilot-Filter (Beruf):** Buchhaltung, Büro/Assistenz, Controlling, Versicherungskaufleute, Pflege und Soziales. Suchbegriffe in [`n8n/workflows/config/berufsfilter.json`](../../n8n/workflows/config/berufsfilter.json). Recht (Legal) ist trotz Wert 1,06 komplett raus, Customer Service ebenfalls (stärkster Rückgang).

**Arbeitgeber-Filter (Owner, 2026-11-26):**

- **Größe 10–249 Mitarbeitende.** Ist die Größe unbekannt, bleibt der Lead, sofern keine Ausschlussregel greift.
- **Keine rechtsnahen Arbeitgeber:** Rechtsanwälte, Notare, Steuerberater, Wirtschaftsprüfer. Begründung Owner: Diese suchen gezielt nach Angriffspunkten für Abmahnungen; einen Rechtsstreit sparen wir uns, auch wenn die Begründung für den Anruf trägt.
- **Keine Konzerne und Verbünde:** Banken, Sparkassen, Volks- und Raiffeisenbanken, Versicherungsgesellschaften, DAX/MDAX/SDAX. Sie haben Rahmenverträge und entscheiden nicht frei.
- **Kein öffentlicher Dienst:** Vergaberecht, Ausschreibungspflicht.
- **Soziales, Pflege, Kita bleiben drin** (Owner, 2026-11-26). Raus nur, wenn der Träger ein Konzern bzw. Großträger ist oder öffentlich (Kommune, Land, Uniklinik, Körperschaft). Indeed-Signal: Nursing 1,35, Childcare 1,06, Community & Social Service 1,02.
- **Ergänzung (Entscheidung Denis, Chat, 2026-12-18, 00:49 Uhr, E5 Option A; #517):** zusätzlich raus sind Patentanwälte (rechtsnah) sowie Kammern (IHK, Handwerkskammer, Ärztekammer …), Krankenkassen und Kirchengemeinden; im Code laufen die drei letzten unter `oeffentlich`. Bei den Anzeigen zählen zusätzlich Bachelor-/Masterarbeit und „Intern“/„Internship“ nicht (wie Ausbildung und Praktikum, #320).
- **Keine Personaldienstleister:** nicht der echte Arbeitgeber.
- **Mehr als 9 Anzeigen einer Firma im Lauf:** raus (Konzern-Signal, Grenze ist eine Annahme).
- **Rechtsform AG, SE, KGaA:** nur Warnsignal, kein Ausschluss.

Umsetzung: Textsignale und Zählung pro Firma auf den Apify-Daten (kostenlos). Eine bezahlte Größenabfrage (North Data ab 500 €/Monat) erst, wenn im Pilot zu viele große Firmen durchrutschen. Inoffizielle North-Data-Scraper nutzen wir nicht.

**Ergänzung Berufe (Owner, 2026-11-27):** Zusätzlich die KOFA-Engpassberufe Rang 1, 5, 6, 9, 10 (Jahresrückblick 2025): Bauelektrik, Kfz-Technik, Elektrische Betriebstechnik, Führung im Verkauf, Bauplanung. Grund: größte Fachkräftelücke, viele Anzeigen, lange Vakanz, überwiegend KMU. Kaufmännische Büroberufe sind laut KOFA kaum Engpass. Rang 2–4 (Alten-, Krankenpflege, Kita) waren schon enthalten. Dazu Anlagenmechaniker SHK (295 Tage Vakanz).

**Erweiterung Berufe, erste Welle (Owner, 2026-12-09, Issue #204):** Ausgewertet wurden alle 45 Sektoren der Datei, nicht nur die kaufmännischen. Datenstand unverändert 2026-11-13 (letztes Update im Indeed-Repo: 2026-11-17, seitdem keins). „neu“ ist hier der Mittelwert der letzten 28 Tage; die Tabelle oben nennt einen anderen Wert für „neu“, weil dort kein Mittel gerechnet wurde. Vorjahr = 364 Tage früher.

| Sektor (Indeed) | gesamt | gesamt ggü. Vorjahr | neu (28 Tage) | neu ggü. Vorjahr | Suchbegriffe |
| --- | ---: | ---: | ---: | ---: | --- |
| Construction | 161,3 | +4,7 % | 118,4 | +12,9 % | Maurer, Zimmerer, Dachdecker, Straßenbauer, Tiefbaufacharbeiter, Baugeräteführer, Polier |
| Dental | 270,5 | +44,3 % | 198,3 | +7,5 % | Zahnmedizinische Fachangestellte, Zahnmedizinische Prophylaxeassistentin, Zahntechniker |
| Installation & Maintenance | 133,7 | +0,5 % | 109,6 | −3,4 % | Servicetechniker, Mechatroniker, Industriemechaniker, Mechatroniker für Kältetechnik |
| Agriculture & Forestry | 151,0 | +15,5 % | 134,9 | +13,6 % | Landschaftsgärtner, Gärtner (als Test) |

- **Auswahl:** nach dem Zufluss neuer Anzeigen und dem Trend, nicht mehr allein nach „total/neu“. Grund: Gesucht werden Anzeigen der letzten 7 Tage. Bei Insurance entsteht der hohe Wert „total/neu“ (1,67), weil kaum neue Anzeigen dazukommen (neu 54,3, −21,0 % zum Vorjahr).
- **Annahmen:** Die deutschen Suchbegriffe je Sektor sind unsere Zuordnung. Dass die Arbeitgeber dieser Sektoren überwiegend kleine und mittlere Betriebe sind, ist eine Einschätzung. Menge der Anzeigen und Lead-Quote mit Telefon sind für diese Begriffe nicht gemessen.
- **Firmengröße (Owner, 2026-12-09):** 10–249 bleibt, auch für Zahnarzt- und Therapiepraxen. Ist die Größe unbekannt, bleibt der Lead wie bisher.
- **Bestehende Begriffe:** bleiben alle. Buchhaltung, Büro, Pflege und Kita werden nicht weiter ausgebaut (Rückgang zum Vorjahr zwischen −11,3 % und −16,9 %).
- **Zweite Welle** (Therapie, Produktion, Technik und Planung, Logistik kaufmännisch): nicht freigegeben, erst nach der Stichprobe der ersten Welle.
- **Nicht aufgenommen:** Hospitality & Tourism (−25,9 %), Customer Service, Retail, IT, Softwareentwicklung, Marketing, Medien. Für Deutschland fehlen in den Daten die Sektoren Driving und Food Preparation & Service.
- **Folgen im Workflow:** Die Liste wächst von 22 auf 38 Begriffe. Die Begriffe dienen auch dem Signal `shortage_occupation` (15 Punkte im Score). Die Kostendeckel in `config/sources.json` sind nicht geändert: stellenanzeigen.de liest im Normalbetrieb höchstens 100 Anzeigen für alle Begriffe zusammen, StepStone teilt 1 $ auf alle Begriffe auf. Im Testmodus laufen nur die ersten 3 Begriffe, also keiner der neuen.

**Änderung der Berufsliste (Owner, 2026-12-15, Issue #204):** Entscheidungen von Denis im Chat, nach dem Monatsbericht vom 2026-12-15 (Indeed Hiring Lab, letzter Datentag 2026-12-04). Die Liste hat danach 46 statt 38 Suchbegriffe, in `berufsfilter.json` und in `Lead-Regeln.Suchbegriffe` der drei Regeln in Airtable.

| Was | Gruppe | Suchbegriffe | Indeed-Sektor: gesamt (ggü. Vorjahr) · neu, 28 Tage (ggü. Vorjahr) |
| --- | --- | --- | --- |
| gestrichen | Buchhaltung | Finanzbuchhalter, Bilanzbuchhalter, Lohnbuchhalter | Accounting: 119,6 (−16,9 %) · 96,7 (−15,2 %) |
| gestrichen | Büro und Assistenz | Kaufmännischer Sachbearbeiter, Office Manager, Assistenz der Geschäftsführung | Administrative Assistance: 103,3 (−13,2 %) · 97,3 (−12,3 %) |
| gestrichen | Controlling | Controller | Banking & Finance: 98,9 (−4,4 %) · 84,0 (−5,7 %) |
| gestrichen | Versicherung | Kaufmann für Versicherungen und Finanzanlagen, Sachbearbeiter Versicherung | Insurance: 96,2 (−17,8 %) · 41,4 (−53,1 %) |
| gestrichen | Führung im Verkauf | Filialleiter, Verkaufsleiter | kein eigener Sektor (KOFA) |
| aufgenommen | Produktion | Zerspanungsmechaniker, CNC-Fräser, Maschinen- und Anlagenführer, Schweißer | Production & Manufacturing: 134,0 (+1,3 %) · 104,8 (−6,6 %) |
| aufgenommen | Technik und Planung | Elektroingenieur, SPS-Programmierer, Konstrukteur | Electrical Engineering: 108,4 (−3,5 %) · 88,8 (+8,3 %); Mechanical Engineering: 105,4 (+3,1 %) · 98,2 (+5,7 %) |
| aufgenommen | Logistik kaufmännisch | Disponent, Speditionskaufmann | Logistic Support: 92,3 (−0,9 %) · 94,1 (+2,0 %) |
| aufgenommen | Gastronomie, Hotel, Tourismus | Koch, Servicekraft, Hotelfachkraft | Hospitality & Tourism: 66,1 (−23,2 %) · 62,6 (−24,3 %) |
| aufgenommen | Kundenservice | Kundenberater, Callcenter-Agent | Customer Service: 68,3 (−24,3 %) · 61,0 (−41,1 %) |
| aufgenommen | Einzelhandel | Verkäufer, Kassierer | Retail: 90,0 (−22,0 %) · 111,6 (−16,1 %) |
| aufgenommen | IT, Software, Daten | Softwareentwickler, Systemadministrator, Datenanalyst | Software Development: 46,5 (−17,6 %) · 59,2 (−23,9 %); IT Infrastructure, Operations & Support: 60,8 (−21,5 %) · 68,2 (−29,0 %); Data & Analytics: 65,3 (−25,4 %) · 70,8 (−30,0 %) |

- **Einordnung:** Die Entscheidung liegt beim Owner. Der Monatsbericht hatte Buchhaltung, Büro und Controlling zum Halten empfohlen (eigene Lead-Quote im Schnitt) und Gastronomie, Kundenservice, Einzelhandel und IT nicht zur Aufnahme (Sektoren deutlich unter Vorjahr). Produktion, Technik und Planung und Logistik waren die „zweite Welle“, die nach der Entscheidung vom 2026-12-09 erst nach einer Stichprobe kommen sollte; sie sind jetzt ohne Stichprobe aufgenommen. Therapie aus der zweiten Welle ist nicht aufgenommen.
- **Nicht gemessen:** Menge der Anzeigen, Lead-Quote mit Telefon und Anteil der Ausschlüsse (Konzern, Kette, Zeitarbeit) für die neuen Begriffe. Kurze, breite Begriffe wie „Verkäufer“, „Koch“ oder „Servicekraft“ treffen viele Anzeigen; TheirStack liefert die neuesten zuerst, und das Limit je Lauf gilt für alle Begriffe einer Regel zusammen.
- **Die deutschen Suchbegriffe** der vier Gruppen Gastronomie, Kundenservice, Einzelhandel und IT standen im Bericht nur als Beispiele; der Owner hat sie so übernommen.
- **Folgen im Workflow:** Die Begriffe dienen weiter auch dem Signal `shortage_occupation` (15 Punkte im Score). Leads aus den gestrichenen Gruppen verlieren dieses Signal bei der nächsten Bewertung, Leads aus den neuen Gruppen bekommen es. Das wirkt erst, wenn „Leads aus Firmen“ in n8n auf diesem Stand ist. Im Testmodus des Apify-Workflows laufen weiter die ersten 3 Begriffe; das sind jetzt Pflegefachkraft, Altenpfleger und Heilerziehungspfleger.
- **Nachvollziehbarkeit:** Die gestrichenen Gruppen stehen in `berufsfilter.json` unter `deaktiviert`; der Generator liest nur `sektoren`.

**Lead-Definition (Owner, 2026-11-27):** Pflicht sind Firma 10–249 Mitarbeitende ohne Ausschluss und eine Telefonnummer in der Anzeige. Der Name des Ansprechpartners ist wichtig, aber kein Ausschlussgrund.

**Messung (26./27.11.2026, 680 Anzeigen, 6 Suchbegriffe, letzte 7 Tage; 95-%-Intervall):**

| Portal | Leads mit Telefon je 100 Anzeigen | Kosten für 100 Leads | davon mit Name |
| --- | ---: | ---: | ---: |
| stellenanzeigen.de | 17,0 (12,4–22,8) | 4,41 $ (3,29–6,05) | 50 % |
| StepStone | 6,7 (4,1–10,6) | 0,60 $ (0,38–0,98) | 44 % |
| meinestadt.de | 3,3 (1,7–6,4) | 25,50 $ (13,28–50,00) | 100 % |

Grenzen: Nur StepStone liefert die Firmengröße; bei den anderen wurden große Firmen per Regeln und Prüfung jedes Namens aussortiert. „Telefon“ ist jede Nummer im Anzeigentext, oft die Personalabteilung.

**Quellen (Owner-Freigabe 2026-11-27):** stellenanzeigen.de als Hauptquelle, StepStone als Ergänzung. meinestadt und kimeta entfallen (kimeta: kein Apify-Actor). Damit ändert sich die Owner-Entscheidung F2.

**Volumen-Check:** Der Index sagt nichts über die Menge. Der erste Pilotlauf zählt je Suchbegriff die Treffer auf kimeta und meinestadt (kleine Obergrenze). Begriffe mit zu wenig Treffern fliegen raus. So entsteht die eigene Statistik aus den Pilotportalen.

**Aktualisierung:** monatlich neu berechnen (CSV abrufen, Tabelle oben ersetzen). Später kann das ein n8n-Schritt übernehmen. Seit 2026-12-09 berichtet das die geplante Aufgabe „StepSales Berufsgruppen-Empfehlung“ in Claude (am 15. jedes Monats, nur lesend); der Ausbau zu Vorschlag, Freigabe und automatischer Anpassung ist Issue #205.

## Konsequenzen

- Kostenlos, ohne Konto, ohne Scraping, rechtlich sauber (CC BY 4.0).
- Indeed-Sektoren sind englische Oberbegriffe. Die deutschen Suchbegriffe je Sektor sind unsere Zuordnung (Annahme) und brauchen Owner-Freigabe.
- Index ist relativ zu 2020. Ein Sektor kann gut aussehen, obwohl er klein ist. Deshalb der Volumen-Check.
- Daten nur von Indeed, nicht vom ganzen Markt. Für den Piloten reicht das.

## Verworfene Alternativen

- **BA-Engpassanalyse:** Owner lehnt ab, Stand zu alt.
- **StepStone:** Keine öffentliche, maschinenlesbare Berufsstatistik gefunden, nur Artikel ohne Liste.
- **Bullhorn DACH Job Market Trends:** monatlich, aber Berichtsform, nicht maschinenlesbar.
- **Nur eigene Zählung auf 1–3 Portalen:** zeigt Menge, aber nicht „schwer zu besetzen“. Wird als Volumen-Check ergänzt, nicht als einzige Quelle.
