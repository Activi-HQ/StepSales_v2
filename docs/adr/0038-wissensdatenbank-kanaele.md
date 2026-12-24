# ADR-0038: Wissensdatenbank Kanäle – Inhalte und Marketing-Aussagen in Airtable, Empfehlung und Suche über zwei Agent-Tools

- **Status:** Akzeptiert für alle Punkte unter „Entschieden“ (Denis, Sprachchat 2026-12-15 und 2026-12-16, Entscheidungsseite 2026-12-22). Schritte A bis D sind im Quelltext gebaut (Stand am Ende von Abschnitt 6), aus Schritt E (Prompt) die Regeln zu `kanal_suchen`, Listenpreis und Herstellerangaben (Wortlaut freigegeben von Denis (Chat, 2026-12-22, 14:42 Uhr)). Feld- und Tabellennamen, die es in Airtable noch nicht gibt, bleiben Vorschlag. Offen sind noch die Punkte 9 und 10 sowie die Prompt-Regel, wann die Agentin `kanaele_empfehlen` statt `get_packages` nutzt.
- **Datum:** 2026-12-21
- **Issue:** #435 (dieses ADR, Arbeitspaket 4), Umsetzung in #438; Bezug #434 (Produktwissen belegen), #136 (Katalog statt Pakete), #211 (Leitfaden Kampagne 1), #460 (Kanal-Preis), #439, #229, #230
- **Recherche dazu:** [`docs/wissensdatenbank/KANAL-RECHERCHE.md`](../wissensdatenbank/KANAL-RECHERCHE.md)

## Kontext

Stand der Quellen: `main` `012e7dd`; Airtable `Kanäle` nur gelesen am 2026-12-21, ca. 11:25 Uhr (Europe/Sarajevo). Nichts wurde geschrieben.

- **Katalog:** `Kanäle` (`tblRCiOn7gjjChedo`) hat 198 Einträge, 11 davon `Aktiv`. Je Kanal gibt es Name, Art, Laufzeit, drei Preise (Einkauf, Marktpreis `Listenpreis SC`, `Verkaufspreis netto`), `Enthält`, `Empfehlen wenn`, `Pitch (1 Satz)`, `Notiz` ([`airtable/schema.md`](../../airtable/schema.md)).
- **Empfehlung heute:** `kanaele_empfehlen` liest nur aktive Kanäle. Die Rangfolge entsteht aus Stichwort-Treffern von `branche` und `region` im Freitext `Empfehlen wenn` (stark) und in Name, Art, `Enthält` (schwach). Höchstens 3 Kanäle. An die Agentin gehen Name, Art, Laufzeit, Preis, Pitch und „warum“ (erster Satz aus `Empfehlen wenn`). `Enthält` geht nicht an die Agentin ([`tools-webhook.md`](../contracts/tools-webhook.md)).
- **Suche:** Es gibt kein Tool, das nach einem Namen sucht. Fragt ein Kunde „Haben Sie auch XING?“ oder „Was ist bei Pro Plus drin?“, hat die Agentin keine Daten dafür.
- **Inhalte:** Was ein Kanal enthält, ist nur als kurzer interner Text gepflegt. Quelle und Lesedatum stehen in `Notiz` („Stellencockpit 2026-12-04“), nicht je Aussage.
- **Aussagen ohne Beleg im Bestand:** `Enthält` von stepstone.de Pro Plus nennt „ca. 15 % mehr Bewerbungen“. Zwei Pitch-Sätze enthalten Behauptungen ohne Quelle: Pro Plus („bringt spürbar mehr Bewerbungen“) und indeed.de („Auf Indeed suchen die meisten Leute nach Jobs“). Nach der Entscheidung 5 unten darf die Agentin so etwas nur aus der Tabelle „Marketing-Aussagen“ sagen.
- **Preis:** Seit #460 (2026-12-16, PR #477) rechnet n8n keinen Kanal-Preis mehr. Verkauft wird zu `Verkaufspreis netto`. `Config.aufschlag_prozent` und `Config.kanal_max_rabatt_prozent` liest kein Workflow mehr. Einkauf und Marktpreis verlassen n8n heute nicht. Bei allen 11 aktiven Kanälen stehen Testpreise (3.500 € / 3.000 €).
- **Modell:** GPT-Live ist ein Realtime-Modell. Laut LiveKit-Doku („External data and RAG“, gelesen 2026-12-21) gibt es das Nachschlagen vor jeder Antwort über `on_user_turn_completed` nur für STT-LLM-TTS-Pipelines, weil nur dort der Text des Nutzers vorliegt. Der Abruf läuft bei GPT-Live deshalb über Tool-Aufrufe. Zeitlimit je Tool-Aufruf im Agent: 8 Sekunden.
- **Zielgruppe der Leads:** Die Lead-Regeln suchen seit 2026-12-15 vor allem gewerbliche und soziale Berufe (Pflege, Kita, Elektro, Kfz, SHK, Bau, Produktion, Instandhaltung, Logistik, Gastronomie, Einzelhandel, Kundenservice, IT). Büro, Buchhaltung und Controlling sind dort gestrichen ([`airtable/schema.md`](../../airtable/schema.md), Abschnitt „Berufsgruppen“). Der aktive Katalog ist dagegen auf Büro und Fachkräfte ausgerichtet (zum Beispiel sekretaerin.de, salesjob.de, LinkedIn). Einzelheiten in der Recherche.

## Entschieden (Denis)

1. **Schalter „Anbieten erlaubt“** ist das bestehende Feld `Aktiv` in `Kanäle`. Kein neues Feld, keine Umbenennung (Sprachchat 2026-12-15, 01:12 Uhr, #435).
2. **Die Agentin nennt nie einen Einkaufspreis** (2026-12-15, 01:09 Uhr).
3. **Anbietbar** ist ein Kanal nur mit `Aktiv`, Einkauf > 0 und Marktpreis (`Listenpreis SC`) > 0 (2026-12-15), seit #460 zusätzlich mit `Verkaufspreis netto` ≥ Einkauf (2026-12-16). Ein Kanal, der das nicht erfüllt, wird auch auf Nachfrage nicht angeboten, und es wird kein Preis genannt.
4. **Preisgrundlage:** Die Agentin bekommt den Listenpreis und einen Rabatt (Prozent oder Betrag), nie den Einkauf (2026-12-15). Am 2026-12-16 festgelegt (#460): Je Kanal stehen Marktpreis und Verkaufspreis fest in Airtable. Verkauft wird zum Verkaufspreis, nie darunter. Der „Rabatt“ ist der Abstand zwischen Marktpreis und Verkaufspreis und nur ein Verkaufsargument. n8n rechnet keinen Preis. Auf Kanal-Angebote gibt es keinen Abschlag und keine Aktion. _[Geändert 2026-12-22, #460: Rabatt je Kanal bis `Kanäle.Max Rabatt %`, nie unter Einkauf. Geändert 2026-12-24, #460, Variante C: Es gilt der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`.]_
5. **Marketing-Aussagen und Herstellerangaben** stehen in einer eigenen Airtable-Tabelle (Arbeitstitel „Marketing-Aussagen“) mit Quelle. Die Agentin sagt sie nur, wenn sie dort stehen (2026-12-15, ca. 01:40 Uhr, #434, #435).
6. **Umfang der Wissensdatenbank:** Neben Preis und Laufzeit gehören Inhalte, Marketing-Aussagen, Aktionen und Rabatte hinein (2026-12-15, ca. 01:40 Uhr).
7. **Verhalten im Gespräch** (Auftrag vom 2026-12-15, 01:06 bis 01:08 Uhr): proaktiv nur 2 bis 3 Vorschläge. Auf die Frage nach einem bestimmten Portal oder Produkt eine Suche im ganzen Katalog; wenn anbietbar, ein aktives Angebot, sonst ein klares Nein mit einer Alternative. Inhalte, Laufzeiten und Preise nur aus Daten.
8. **Airtable bleibt** der Speicher im Pilot ([ADR-0028](0028-kampagnen-modell.md), Entscheidung 5). Mit Entscheidung 5 oben liegt auch die Wissensdatenbank dort.

### Entscheidungen vom 2026-12-22 (Entscheidungsseite, im Chat bestätigt um 13:32 Uhr, Europe/Sarajevo; #435)

| ID | Uhrzeit | Frage | Entscheidung | Folge |
| --- | --- | --- | --- | --- |
| `ersparnis` | 13:27 | Darf die Agentin Listenpreis und Ersparnis als Zahl nennen? | **Ja, sobald echte Preise drin sind** | Gesperrt, bis echte Preise stehen: Schalter `Config.kanal_listenpreis_nennen`, Standard aus. Bezeichnung „Listenpreis des Anbieters“, nicht „Marktpreis“. Offen 2 |
| `ueber-markt` | 13:27 | Sperren wir Kanäle, die bei uns teurer sind als beim Anbieter? | **Nein** | Keine weitere Bedingung in „anbietbar“. Liegt der Verkaufspreis nicht unter dem Listenpreis, wird keine Ersparnis genannt. Offen 7 |
| `kanaele-regeln` | 13:28 | Übernehmen wir sechs kleinere Regeln für die Kanal-Empfehlung? | **Alle sechs übernehmen** | (1) bis zu drei Vorschläge, einer zuerst; (2) Aktion = geänderter Verkaufspreis; (3) klares Nein mit Alternative; (4) die 13 Berufsfelder; (5) Hinweis nach 180 Tagen; (6) zwei alte Config-Schlüssel löschen, mit eigenem „bestätige“. Offen 1, 3, 4, 5, 6, 8 |
| `neue-kanaele` | 13:28 | Welche Kanäle bereiten wir zusätzlich vor? | **Zuerst Pflege, Handwerk und Gastronomie** | Inhalt und Quelle je Kanal sammeln (#136, #434). Preise und Aktivieren bleiben bei Denis. Teil von Offen 10 |

## Vorschlag (Claude, mit dem Bau zu bestätigen)

Feld- und Tabellennamen sind Vorschläge. Sobald sie angelegt sind, sind sie Schnittstelle ([`airtable/schema.md`](../../airtable/schema.md)).

### 1. Ablage: drei Stellen in Airtable

```
Empfehlungsregeln >── Kanäle ──< Marketing-Aussagen
        │               │
     Kampagnen       Kanäle (Bestandteile, Alternative)
```

#### 1.1 `Kanäle`: neun neue Felder

| Feld | Typ | Zweck | Geht an die Agentin |
| --- | --- | --- | --- |
| Leistungen | Text, mehrzeilig | Was der Kanal enthält. Eine Tatsache je Zeile, höchstens 5 Zeilen, als gesprochener Satzteil („Auffrischung nach fünfzehn Tagen“). Keine Vergleiche, keine Wirkungsversprechen, keine Preise | ja, als Liste |
| Aliasse | Text, mehrzeilig | Andere Namen und Schreibweisen für die Suche, einer je Zeile („Step Stone“, „eBay Kleinanzeigen“, „Arbeitsagentur“) | nein |
| Berufsfelder | Mehrfachauswahl | Für welche Berufsfelder der Kanal passt (Liste in 1.4). Wert `alle` für Generalisten | nein |
| Region | Einfachauswahl | `bundesweit`, `regional`, `oesterreich`, `schweiz` | nein |
| Gebiet | Text | Nur bei `regional`: Orte, Bundesländer oder PLZ-Bereiche, durch Komma getrennt | nein |
| Bestandteile | Link → `Kanäle`, mehrere | Nur bei Bundles: die enthaltenen Einzelkanäle. Damit findet die Suche „meinestadt“ im Bundle | nur die Namen |
| Alternative | Link → `Kanäle`, einer | Welcher Kanal genannt wird, wenn dieser nicht anbietbar ist. Leer: n8n wählt selbst (2.3) | über die Suche |
| Quelle Inhalt | URL | Seite des Anbieters oder Produktblatt, aus dem `Leistungen` stammt | nein |
| Geprüft am | Datum | Wann `Leistungen` zuletzt gegen die Quelle gelesen wurde | nein |

Bestehende Felder:

- `Aktiv` bleibt der einzige Schalter (Entscheidung 1).
- `Pitch (1 Satz)` bleibt die gesprochene Kurzbeschreibung. Neue Regel: Der Pitch beschreibt, was der Kanal ist und für wen. Vergleiche, Zahlen und Wirkungsversprechen stehen nicht im Pitch, sondern in „Marketing-Aussagen“.
- `Enthält` bleibt als interne Notiz und geht weiter nicht an die Agentin. `Leistungen` ersetzt es für das Gespräch. Grund für ein neues Feld statt Umbau: `Enthält` enthält heute Kurzschrift („wie Pro“) und eine Herstellerangabe; `kanaele_empfehlen` nutzt es als schwachen Treffer.
- `Empfehlen wenn` bleibt als Rückfall für die Rangfolge, solange keine Regel passt (2.2).
- Preise: unverändert nach #460.

#### 1.2 Neue Tabelle `Marketing-Aussagen` (Entscheidung 5; Felder sind Vorschlag)

Eine Zeile ist eine Aussage, die die Agentin sagen darf.

| Feld | Typ | Zweck |
| --- | --- | --- |
| Aussage | Text (primär) | Der Satz, wie er gesagt werden darf, ohne Quellenangabe davor. Zahlen als Ziffern; die Agentin spricht sie aus |
| Kanäle | Link → `Kanäle`, mehrere | Für welche Kanäle die Aussage gilt. Ohne Kanal wird sie nie geliefert |
| Art | Einfachauswahl | `herstellerangabe` (Behauptung des Anbieters, wird mit „laut …“ zugeschrieben), `slogan` (Werbesatz des Anbieters), `eigene_aussage` (Aussage von StepSales) |
| Quelle Name | Text | Wie die Quelle gesprochen heißt: „StepStone“ |
| Quelle URL | URL | Seite, auf der die Aussage steht |
| Gelesen am | Datum | Wann die Aussage dort zuletzt gelesen wurde |
| Gültig bis | Datum, optional | Danach wird die Aussage nicht mehr geliefert |
| Aktiv | Checkbox | Freigabe. Setzt nur Denis |
| Priorität | Zahl | 1 = zuerst. Entscheidet, welche Aussagen bei mehreren geliefert werden |
| Notiz | Text | Frei, für das Team |

Regeln in n8n (fail-closed):

- Geliefert wird eine Aussage nur mit `Aktiv`, mindestens einem Kanal, nicht leerer `Aussage`, nicht abgelaufenem `Gültig bis` und, bei `herstellerangabe` und `slogan`, mit `Quelle Name` und `Quelle URL`. Fehlt etwas, gibt es die Aussage für die Agentin nicht.
- Je Kanal höchstens 2 Aussagen, nach `Priorität`.
- An die Agentin gehen `text`, `art` und `quelle` (der Name). URL und Datum bleiben in Airtable.
- Ist die Tabelle nicht lesbar, liefern die Tools Kanäle ohne Aussagen. Das Gespräch geht weiter, es fehlt nur das Argument.
- Eine Aussage gilt nur für die Kanäle, mit denen sie verknüpft ist. Eine Angabe zu Pro Plus ist keine Angabe zu einem Bundle, das StepStone enthält.

Beispiel (fiktiv im Wortlaut, Zahl laut StepStone-Seite, gelesen 2026-12-15 in #434; am 2026-12-21 war die Seite nicht abrufbar): Aussage „Pro Plus bringt rund 15 Prozent mehr Bewerbungen als Pro“, Art `herstellerangabe`, Quelle Name „StepStone“, Kanäle: stepstone.de Pro Plus. Den Wortlaut jeder Aussage gibt Denis frei.

#### 1.3 Neue Tabelle `Empfehlungsregeln`

Eine Zeile sagt: Für diesen Kundentyp diese Kanäle in dieser Reihenfolge, mit Begründung und Quelle. Das ist die Matrix aus der Recherche.

| Feld | Typ | Zweck |
| --- | --- | --- |
| Regel | Text (primär) | Name, zum Beispiel „Handwerk regional, eilig“ |
| Berufsfeld | Einfachauswahl | Werte aus 1.4, dazu `alle` |
| Region | Einfachauswahl | `egal`, `bundesweit`, `regional` |
| Dringlichkeit | Einfachauswahl | `egal`, `niedrig`, `mittel`, `hoch` |
| Budget bis | Währung, optional | Regel gilt nur, wenn das genannte Budget höchstens so hoch ist |
| Kanal 1, Kanal 2, Kanal 3 | je ein Link → `Kanäle` | Reihenfolge der Vorschläge. Drei einzelne Felder, weil die Reihenfolge zählt |
| Begründung | Text | Ein gesprochener Satz, warum Kanal 1 passt. Keine Zahlen, keine Vergleiche mit Zahlen |
| Quelle | Text | Beleg für die Regel: Studie, Seite des Anbieters oder „eigene Erfahrung“, mit Datum |
| Kampagne | Link → `Kampagnen`, optional | Leer = gilt für alle Kampagnen |
| Aktiv | Checkbox | Freigabe durch Denis |
| Priorität | Zahl | Entscheidet bei gleich genauen Regeln |

#### 1.4 Berufsfelder

Eine feste Liste, gleich in `Kanäle.Berufsfelder`, `Empfehlungsregeln.Berufsfeld` und im Tool-Argument `berufsfeld`. Abgeleitet aus den Berufsgruppen der Lead-Regeln (Stand 2026-12-15), ergänzt um Felder, nach denen Kunden für andere Stellen fragen können:

`pflege_soziales` · `medizin_praxis` · `handwerk_bau` · `produktion_instandhaltung` · `technik_ingenieure` · `it` · `logistik_lager` · `gastro_hotel` · `handel_kundenservice` · `buero_kaufmaennisch` · `vertrieb` · `ausbildung` · `sonstiges`

Die Werte sind klein und ohne Umlaute geschrieben, wie die übrigen Auswahlwerte, die n8n liest. Ein Test hält die drei Stellen gleich.

### 2. Abruf: zwei Agent-Tools über den bestehenden Tools-Webhook

Beide Tools laufen in n8n „Agent-Tools“ ([ADR-0005](0005-agent-tools-ueber-einen-n8n-webhook.md)), nur lesend. Die Regel „anbietbar“ bleibt an einer Stelle (`kanalPreis`). Der Einkauf verlässt n8n nie.

#### 2.1 Was die Agentin je Kanal bekommt

| Schlüssel | Herkunft | Neu |
| --- | --- | --- |
| `kanal_id`, `name`, `art`, `laufzeit_tage`, `preis_netto`, `pitch` | wie heute | nein |
| `leistungen` | `Kanäle.Leistungen`, als Liste von höchstens 5 Zeilen; leer = `[]` | ja |
| `aussagen` | höchstens 2 aus `Marketing-Aussagen`: `text`, `art`, `quelle`; sonst `[]` | ja |
| `bestandteile` | nur bei Bundles und nur in `kanal_suchen`: Namen der enthaltenen Kanäle. `kanaele_empfehlen` liest nur aktive Kanäle und könnte die Namen inaktiver Bestandteile nicht auflösen; eine halbe Liste wäre falsch | ja |
| `warum` | `Empfehlungsregeln.Begründung` der getroffenen Regel, nur bei Kanal 1 dieser Regel (1.3); sonst wie heute der erste Satz aus `Empfehlen wenn` | geändert |
| `listenpreis_anbieter_netto`, `ersparnis_prozent` | `Listenpreis SC` und der Abstand zum Verkaufspreis, in n8n gerechnet und auf ganze Prozent abgerundet. Nur mit `Config.kanal_listenpreis_nennen` = `true` und nur, wenn der Verkaufspreis mindestens 1 % unter dem Listenpreis liegt; sonst fehlen beide Schlüssel (Entscheidungen `ersparnis`, `ueber-markt`) | ja |
| `aktion` | bleibt `null` (seit #460). Eine Aktion ist ein geänderter Verkaufspreis (Entscheidung `kanaele-regeln`) | nein |

Tools liefern weiter Fakten als kompaktes Objekt, keine fertigen Sätze.

#### 2.2 `kanaele_empfehlen` (bestehend, erweitert)

- **Argumente:** wie heute `branche`, `region`, `dringlichkeit`, `budget`. Neu und optional: `berufsfeld` (einer der Werte aus 1.4). Das Modell ordnet die Stelle selbst einem Berufsfeld zu; n8n prüft nur, ob der Wert in der Liste steht. Ein unbekannter Wert zählt als nicht genannt.
- **Ablauf:**
  1. Anbietbare Kanäle bestimmen (Entscheidung 3). Keiner übrig: `no_channels`, wie heute.
  2. Passende Regeln suchen: `Aktiv`, Kampagne leer oder gleich der Kampagne des Leads, und jedes gesetzte Kriterium stimmt (`egal` und leeres Budget stimmen immer; `Berufsfeld` = `alle` stimmt immer). Es gewinnt die Regel mit den meisten gesetzten Kriterien, bei Gleichstand eine Regel mit Kampagne, dann die kleinste `Priorität`, dann der Name.
  3. Kanäle der Regel in der Reihenfolge 1, 2, 3 übernehmen. Nicht anbietbare und solche über dem Budget fallen weg.
  4. Auffüllen bis zur Höchstzahl mit der heutigen Rangfolge (Stichwörter, Regionalportal nur bei passender Region). Neu dabei: ein Treffer von `berufsfeld` in `Kanäle.Berufsfelder` zählt stark, `alle` zählt schwach.
  5. Passt keine Regel, gilt nur Schritt 4. Das ist das heutige Verhalten.
- **Höchstzahl:** 3 (wie heute). Der `hint` bleibt: erst den ersten Kanal mit einem Satz Begründung nennen, die anderen nur auf Nachfrage. Siehe Offen 1.
- **Budget:** unverändert (`guenstigster`, `invalid_budget`).
- **Neu im Ergebnis:** `regel` (Name der getroffenen Regel oder `null`) für die Auswertung; die Agentin nennt ihn nicht.

#### 2.3 `kanal_suchen` (neu)

- **Wann:** nur wenn der Kunde ein bestimmtes Portal oder Produkt nennt oder fragt, was in einem Kanal steckt.
- **Argumente:** `suchbegriff` (Pflicht, 2 bis 80 Zeichen: der Name, wie der Kunde ihn gesagt hat), optional `berufsfeld` und `region` für die Alternative.
- **Ergebnis:**

  | Schlüssel | Inhalt |
  | --- | --- |
  | `gefunden` | `true`, wenn mindestens ein Katalogeintrag passt |
  | `treffer` | höchstens 3. Je Treffer `name` und `anbietbar`. Bei anbietbaren zusätzlich alles aus 2.1. Bei nicht anbietbaren nur der Name, kein Preis, keine Leistungen |
  | `enthalten_in` | je Treffer: anbietbare Bundles, die diesen Kanal als Bestandteil haben (`kanal_id`, `name`, `preis_netto`) |
  | `alternative` | ein anbietbarer Kanal mit `warum`, wenn kein Treffer anbietbar ist und kein Bundle ihn enthält; sonst `null` |
  | `hint` | Vorgehen als Fakt, zum Beispiel „Nicht im Angebot. Das klar sagen und die Alternative nennen.“ |

- **Suche, Stufe 1 (in n8n, ohne neue Infrastruktur):**
  1. Ganzen Katalog lesen (198 Einträge, zwei Seiten), nur `Kanal`, `Aliasse`, `Art`, `Aktiv`, die Preise und die Felder aus 2.1.
  2. Normalisieren: Kleinbuchstaben, Umlaute und ß auflösen, Leerzeichen, Bindestriche und Punkte entfernen, Endung wie „.de“ abschneiden. Dieselbe Funktion `norm()` wie in `kanaele_empfehlen`.
  3. Rang: gleich mit Name oder Alias; dann Name oder Alias beginnt mit dem Suchbegriff oder enthält ihn als ganzes Wort; dann unscharf (Abstand 1 ab 5 Zeichen, Abstand 2 ab 9 Zeichen; unter 5 Zeichen nie unscharf, damit „IT“ oder „BA“ nichts Falsches trifft).
  4. Bei gleichem Rang: anbietbare zuerst, dann günstiger zuerst.
- **Alternative:** zuerst `Kanäle.Alternative` des besten Treffers, wenn sie anbietbar ist. Sonst der erste Kanal aus der Empfehlung (2.2) mit `berufsfeld` und `region` aus dem Aufruf. Bei `gefunden: false` immer der Weg über die Empfehlung.
- **Drei Fälle im Gespräch:**

  | Fall | Ergebnis | Was die Agentin tut (Wortlaut: Prompting, Denis) |
  | --- | --- | --- |
  | Im Katalog und anbietbar | Treffer mit Preis, Leistungen, Aussagen | aktiv anbieten |
  | Im Katalog, nicht anbietbar | Treffer ohne Preis; `enthalten_in` oder `alternative` | klar sagen, dass es das einzeln nicht gibt; Bundle oder Alternative nennen |
  | Nicht im Katalog | `gefunden: false`, `alternative` | klar Nein sagen; Alternative nennen |

- **Fehlercodes:** `invalid_query` (Suchbegriff fehlt oder zu kurz), `no_channels` (kein Kanal anbietbar). Technische Fehler wie bei allen Tools.
- **Kein Schreiben in Stufe 1.** Welche Portale Kunden verlangen, die fehlen, sieht man vorerst in den Ausführungsdaten von n8n und im Transkript. Ein eigenes Protokoll ist eine Folgearbeit.

#### 2.4 Suche, Stufe 2 (nicht jetzt)

Semantische Suche über Embeddings („Was haben Sie für Pflegekräfte?“) wird erst gebaut, wenn Stufe 1 in Testläufen messbar zu oft danebenliegt. Solche Fragen deckt zuerst `kanaele_empfehlen` mit `berufsfeld` ab. Stufe 2 braucht ein eigenes ADR (Ort der Vektoren, Anbieter, Kosten).

### 3. Preis: was sich gegenüber `Config.aufschlag_prozent` ändert

| Punkt | Bis 2026-12-15 | Seit #460 (Quelltext, `main`) | Mit diesem ADR |
| --- | --- | --- | --- |
| Verkaufspreis | Einkauf × (1 + `aufschlag_prozent`/100), in n8n gerechnet | `Kanäle.Verkaufspreis netto`, wie eingetragen | unverändert |
| Rabatt | bis `kanal_max_rabatt_prozent`, als Abschlag | keiner (`discount_not_allowed`) | unverändert |
| Marktpreis | verlässt n8n nie | verlässt n8n nie | geht als `listenpreis_anbieter_netto` an die Agentin, zusammen mit `ersparnis_prozent`, sobald der Schalter an ist |
| Einkauf | verlässt n8n nie | verlässt n8n nie | unverändert, auch nicht über die Suche |
| `Config.aufschlag_prozent`, `Config.kanal_max_rabatt_prozent` | gelesen | von keinem Workflow gelesen | bleiben ungelesen; Aufräumen siehe Offen 8 |
| Aktionen auf Kanäle | Prozent als Abschlag | gelten nicht (`aktion` immer `null`) | unverändert; eine Aktion ist ein geänderter Verkaufspreis |

Die Entscheidung „Listenpreis und Rabatt, nie Einkauf“ (Entscheidung 4) ist beim Preis selbst umgesetzt. Was fehlt: Die Agentin kennt den Marktpreis nicht und kann das Verkaufsargument „Sie sparen gegenüber dem Listenpreis“ nicht mit einer Zahl nennen. Der Vorschlag liefert beide Zahlen aus n8n, damit sie nichts rechnet und nichts erfindet. Das ändert den Satz „Einkauf und Marktpreis verlassen n8n nie“ im Vertrag und in `agent-tools.ts`: künftig verlässt nur der Einkauf n8n nie.

Der Rabatt-Hinweis je Lead vor dem Anruf (Entscheidung Denis, 2026-12-16, 05:03 Uhr, #460) ist ein eigener Weg über den Dispatch und bleibt Text ohne Zahlen. Er ersetzt die Zahlen aus dem Tool nicht und umgekehrt.

Voraussetzung, bevor ein Marktpreis genannt wird: Bei den aktiven Kanälen stehen echte Preise statt der Testpreise, und die Herkunft des Marktpreises ist belegt (Recherche, Abschnitt „Rechtlicher Hinweis“).

### 4. Wie die Agentin es lernt

Kein Training, kein Fine-Tuning. Drei Schichten wie in ADR-0028:

| Schicht | Inhalt | Ort |
| --- | --- | --- |
| Basis-Prompt | nur Tool-Regeln: wann `kanaele_empfehlen`, wann `kanal_suchen`; Inhalte, Laufzeiten, Preise und Aussagen nur aus Tool-Ergebnissen; eine `herstellerangabe` nur mit „laut“ und dem Namen der Quelle; ohne Eintrag in `aussagen` keine Zahl und kein Vergleich | `prompts.py`. Wortlaut: Denis, nach [`CHANGE-RULES.md`](../testing/CHANGE-RULES.md) |
| Leitfaden der Kampagne | wie verkauft wird: erst Bedarf, dann ein Vorschlag mit Begründung | Airtable `Leitfäden`, #211 |
| Wissensdatenbank | was ein Kanal ist, kann und kostet; was dazu gesagt werden darf; welcher Kanal zu wem passt | Airtable `Kanäle`, `Marketing-Aussagen`, `Empfehlungsregeln`; nur über die zwei Tools |

Es steht weiter kein Produktwissen im Prompt. Die Liste der Berufsfelder im Tool-Argument ist eine Einteilung von Stellen, kein Produktwissen.

### 5. Befüllen und Pflegen

- **Befüllen:** Claude legt je aktiven Kanal `Leistungen`, `Aliasse`, `Berufsfelder` und Vorschläge für Aussagen als Liste mit Quelle und Lesedatum vor (#434). Denis gibt den Wortlaut frei. Geschrieben wird erst nach „bestätige“.
- **Regeln:** Die Matrix aus der Recherche ist der erste Entwurf für `Empfehlungsregeln`. Jede Regel braucht die Freigabe von Denis.
- **Pflegen:** `Geprüft am` und `Gelesen am` stehen an jedem Eintrag. Ein Hinweis im Tagesbericht auf alte Einträge ist eine Folgearbeit (Offen 6).
- **Bestand bereinigen:** Die zwei Pitch-Sätze und das `Enthält` mit Behauptung (Kontext) werden beim Befüllen umgestellt: Behauptung raus aus dem Pitch, bei Beleg als Zeile in „Marketing-Aussagen“.

### 6. Reihenfolge für den Bau

| Schritt | Inhalt | Ticket |
| --- | --- | --- |
| A | Tabelle `Marketing-Aussagen`, Felder `Leistungen`, `Quelle Inhalt`, `Geprüft am` in `Kanäle`; `kanaele_empfehlen` liefert `leistungen` und `aussagen`; Vertrag, Schema, Tests, Web-Test-Attrappe | #438 |
| B | Felder `Aliasse`, `Bestandteile`, `Alternative`; Tool `kanal_suchen` (n8n, Agent, Vertrag, Tests mit mindestens 20 Fragen, darunter Tippfehler und alte Namen) | #438 |
| C | Felder `Berufsfelder`, `Region`, `Gebiet`; Tabelle `Empfehlungsregeln`; Argument `berufsfeld` | #438; die Regeln selbst nach Freigabe der Matrix |
| D | `listenpreis_anbieter_netto` und `ersparnis_prozent` | #438; einschalten erst mit echten Preisen (#460) |
| E | Tool-Regeln im Basis-Prompt, Szenarien und Simulationen | Denis (Prompting), #211, #224 |

**Stand Schritt A (2026-12-21, #438):** im Quelltext gebaut, nicht in n8n übernommen. In Airtable angelegt und leer (nach „bestätige“ von Adel): Tabelle `Marketing-Aussagen` mit den zehn Feldern aus 1.2 und in `Kanäle` die Felder `Leistungen`, `Quelle Inhalt`, `Geprüft am`; die Namen sind damit Schnittstelle ([`airtable/schema.md`](../../airtable/schema.md)). Über 1.2 hinaus festgelegt: Eine Aussage ohne oder mit unbekannter `Art` wird nicht geliefert, und `Quelle URL` muss mit `http://` oder `https://` beginnen.

**Stand Schritte B bis D (2026-12-22, #438):** im Quelltext gebaut, nicht in n8n übernommen und nicht deployt. In Airtable ist nichts davon angelegt; ohne die neuen Felder, die Tabelle und die zwei Config-Schlüssel liefert `kanaele_empfehlen` dieselben Kanäle wie bisher. Beim Bau festgelegt:

- **Fehlende Felder:** „List active channels“ und „Search: list catalog“ lesen ohne Feldliste, weil Airtable eine Abfrage mit einem unbekannten Feldnamen ablehnt. Ein Feld wirkt, sobald es angelegt und gefüllt ist.
- **Fehlende Tabelle:** `Empfehlungsregeln` wird nur gelesen, wenn `Config.empfehlungsregeln_tabelle` eine Tabellen-ID (`tbl…`) enthält. Vorher läuft der Lese-Node nicht und kostet nichts. Ist die Tabelle trotz ID nicht lesbar, gilt die Rangfolge ohne Regeln.
- **Regeln:** Eine Regel ohne Namen oder ohne gültiges `Berufsfeld` zählt nicht; leere `Region` und `Dringlichkeit` zählen wie `egal`. `regional` heißt: Ein Ort ist genannt und er lautet nicht „bundesweit“, „deutschlandweit“ oder „Deutschland“. `Budget bis` gilt nur, wenn ein Budget genannt wurde. Bei `kanal_suchen` gelten Regeln mit Dringlichkeit nicht. `regel` ist `null`, wenn kein Kanal der Regel übrig bleibt.
- **`Region` und `Gebiet`:** `Region` = `regional` wirkt wie Art „Regional“; `Gebiet` zählt beim Ortsvergleich mit. PLZ-Bereiche und die Werte `oesterreich` und `schweiz` wertet noch nichts aus.
- **Suche:** Der Anfang eines Namens zählt ab 4 Zeichen. Ähnliche Namen kommen nur, wenn kein Name wirklich passt; der `hint` verlangt dann eine Rückfrage. Als Alternative dient ein Bundle, das den Kanal enthält, vor `Kanäle.Alternative`.

Jede Übernahme nach n8n und jedes Schreiben in Airtable braucht ein eigenes „bestätige“.

Was #438 beim Bau mitziehen muss (AGENTS.md §6): `airtable/schema.md` und `schema.json`, `docs/contracts/tools-webhook.md`, Tool-Tabelle in `docs/PLAN.md`, `PATHS` in `agent/tests/airtable_calls.py` (neue Airtable-Nodes), `web_test.py`.

## Offen (Denis)

Je Punkt die Möglichkeiten und eine Empfehlung von Claude. Die Punkte 1 bis 8 hat Denis am 2026-12-22 entschieden; der Text bleibt als Begründung stehen. Offen sind 9 und der Rest von 10.

1. **Wie viele Vorschläge proaktiv?** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Möglichkeit 1]_
   1. Das Tool liefert bis zu 3, die Agentin nennt zuerst einen und die anderen auf Nachfrage (heute).
   2. Das Tool liefert höchstens 2.
   - Empfehlung: 1. Es entspricht „2 bis 3“ und „eine Frage pro Turn“ und braucht keine Änderung.
2. **Bekommt die Agentin Marktpreis und Ersparnis als Zahl?** _[Entschieden 2026-12-22, `ersparnis`, 13:27 Uhr: Möglichkeit 1, sobald echte Preise eingetragen sind; Bezeichnung „Listenpreis des Anbieters“]_
   1. Ja: `marktpreis_netto` und `ersparnis_prozent` aus dem Tool. Sie darf sagen, was der Kanal laut Liste kostet und was er bei StepSales kostet.
   2. Nur die Ersparnis in Prozent.
   3. Keine Zahl; nur der Text-Hinweis je Lead vor dem Anruf.
   - Empfehlung: 1, aber erst mit echten, belegten Preisen. Mit Testpreisen wäre jede genannte Ersparnis falsch. Zu klären ist dabei auch das Wort: „Listenpreis des Anbieters“ ist belegbar, „Marktpreis“ ist eine eigene Behauptung.
3. **Wie erscheinen Aktionen am Kanal?** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Möglichkeit 1]_ (Entscheidung 6 nennt Aktionen; nach #460 mindern sie den Preis nicht.)
   1. Eine Aktion ist ein geänderter Verkaufspreis in Airtable. Die Agentin nennt nur Preis und Ersparnis.
   2. Zusätzlich eine benannte Aktion aus `Aktionen` als Hinweis (Name, `Info für die Agentin`, gültig bis), ohne Rechnung.
   3. Wieder ein gerechneter Abschlag.
   - Empfehlung: 1 für den Pilot, 2 danach. 3 widerspricht #460. Bei 2 muss jemand den Verkaufspreis am Ende der Aktion zurückstellen; das spricht für einen späteren, eigenen Schritt.
4. **Kunde fragt nach einem Kanal, der im Katalog steht, aber nicht anbietbar ist.** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Möglichkeit 1]_ Nicht angeboten wird er in jedem Fall (Entscheidung 3). Offen ist, was danach geschieht:
   1. Klares Nein und Alternative, sonst nichts.
   2. Zusätzlich ein Vermerk für das Team, damit sichtbar wird, welche Portale verlangt werden.
   - Empfehlung: 1 für den ersten Bau. 2 als Folgearbeit, sobald klar ist, wohin der Vermerk geht.
5. **Berufsfelder:** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Liste übernommen]_ Die Liste in 1.4 übernehmen oder ändern? Empfehlung: übernehmen und nach den ersten Testläufen prüfen.
6. **Veraltete Inhalte:** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Möglichkeit 1 mit 180 Tagen; der Hinweis im Tagesbericht ist noch nicht gebaut]_
   1. Hinweis im Tagesbericht, wenn `Geprüft am` oder `Gelesen am` älter als N Tage ist; geliefert wird weiter.
   2. Harte Sperre: Nach N Tagen liefert n8n die Aussage nicht mehr.
   - Empfehlung: 1 mit N = 180 für Inhalte, dazu `Gültig bis` an Aussagen, die ein Enddatum haben. Eine harte Sperre nähme der Agentin ohne Vorwarnung ihre Argumente.
7. **Preis über dem Marktpreis** _[Entschieden 2026-12-22, `ueber-markt`, 13:27 Uhr: Möglichkeit 2, keine Sperre]_ (Frage 6 aus #435): Soll ein Kanal mit `Verkaufspreis netto` über `Listenpreis SC` als nicht anbietbar gelten?
   1. Ja, als weitere Bedingung in „anbietbar“.
   2. Nein.
   - Empfehlung: 1. Sonst wäre StepSales teurer als der Anbieter selbst, und die Ersparnis wäre negativ.
8. **`Config.aufschlag_prozent` und `Config.kanal_max_rabatt_prozent`:** _[Entschieden 2026-12-22, `kanaele-regeln`, 13:28 Uhr: Möglichkeit 2; das Löschen braucht ein eigenes „bestätige“]_
   1. Stehen lassen, als veraltet beschrieben (heute).
   2. In Airtable löschen, sobald #439 und #229 entschieden sind.
   - Empfehlung: 2, mit eigenem „bestätige“. Ein Schlüssel, den nichts liest, verleitet dazu, ihn zu ändern und eine Wirkung zu erwarten.
9. **Kampagne 2 (Reposting):** Welche Kanäle dort angeboten werden, ist nicht entschieden (#230). `Empfehlungsregeln.Kampagne` reicht für eigene Regeln je Kampagne. „Zuerst dasselbe Portal neu schalten“ braucht zusätzlich `Leads.Quelle Portal` im Tool und ist nicht Teil dieses ADR. Empfehlung: mit #230 entscheiden.
10. **Katalog und Zielgruppe passen nicht zusammen** _[Entschieden 2026-12-22, `neue-kanaele`, 13:28 Uhr: zuerst Pflege, Handwerk und Gastronomie vorbereiten; welche Kanäle aktiv werden, bleibt offen]_ (Kontext, Recherche): Welche Kanäle werden für die Berufsfelder der Lead-Regeln aktiv (#136)? Ohne passende aktive Kanäle bleibt die Matrix für Pflege, Handwerk und Produktion dünn. Empfehlung: die Liste aus der Recherche, Abschnitt „Lücken im aktiven Katalog“, durchgehen.

## Konsequenzen

- Die Agentin kann erstmals sagen, was in einem Kanal steckt, und auf die Frage nach einem Portal richtig antworten. Beides kommt nur aus Daten.
- Jede Behauptung hat eine Zeile mit Quelle und Freigabe. Was dort nicht steht, wird nicht gesagt.
- Die Empfehlung ist nachvollziehbar: Regel, Begründung und Quelle stehen in Airtable und sind ohne Code änderbar.
- Mehr Pflege: neun Felder und zwei Tabellen. Leere Felder schaden nicht (`leistungen` und `aussagen` sind dann leer), bringen aber auch nichts.
- Mehr Airtable-Aufrufe je Tool-Aufruf: `kanaele_empfehlen` liest zusätzlich `Marketing-Aussagen` und `Empfehlungsregeln`; `kanal_suchen` liest den ganzen Katalog in zwei Seiten. Das gehört in [`airtable-api-verbrauch.md`](../runbooks/airtable-api-verbrauch.md). Die Antwortzeit wird in der Simulation gemessen; liegt sie spürbar über der heutigen, kommt ein kurzer Statussatz oder ein Wartegeräusch dazu (LiveKit-Doku, „User feedback“).
- Die Liste der Berufsfelder steht an drei Stellen und im Tool-Argument. Ein Test hält sie gleich.
- Der Vertrag ändert sich: Der Listenpreis des Anbieters darf n8n verlassen, aber nur mit `Config.kanal_listenpreis_nennen` = `true`.
- Rechtlich: Herstellerangaben und Preisvergleiche müssen stimmen und belegt sein (Recherche, „Rechtlicher Hinweis“; keine Rechtsberatung). Die Quelle je Aussage ist dafür die Grundlage.
- Der Lerneffekt hängt am Modell: Ob GPT-Live die Regel „Zahl nur aus `aussagen`“ hält, zeigen erst Testläufe (ADR-0022).

## Verworfene Alternativen

- **Produktwissen in den Prompt oder in den Leitfaden schreiben:** widerspricht ADR-0028 und Entscheidung 5. Der Prompt wüchse mit jedem Kanal, und eine Preis- oder Inhaltsänderung bräuchte eine Prompt-Änderung mit Testlauf.
- **Katalog beim Gesprächsstart in den Agent laden und dort suchen:** spart die Wartezeit des Tool-Aufrufs. Verworfen für den Pilot: Die Regel „anbietbar“ gäbe es dann zweimal (n8n und Python), und Preise lägen außerhalb von n8n. Wieder prüfen, wenn die gemessene Antwortzeit stört.
- **Embeddings und Vektor-Suche gleich zu Beginn:** bei 198 Einträgen mit Namen und Aliassen unnötig; neue Infrastruktur, schwerer zu testen. Bleibt Stufe 2.
- **Eigene Wissensdatenbank außerhalb von Airtable (zum Beispiel Cognee, #310):** Denis pflegt den Katalog im Airtable-Interface; Cognee ist als Versuch für Repo-Wissen gedacht (ADR-0032), nicht für Daten im Gespräch.
- **Aussagen als Feld am Kanal** (wie im ersten Vorschlag in #435: „Herstellerangabe“ und „nennen erlaubt“): durch Entscheidung 5 ersetzt. Die eigene Tabelle erlaubt mehrere Aussagen je Kanal, eine Aussage für mehrere Kanäle und eine Quelle je Aussage.
- **Empfehlung nur über `Kanäle.Berufsfelder` und eine Rangzahl, ohne Regel-Tabelle:** einfacher, kann aber Region, Dringlichkeit und Budget nicht abbilden und hat keine Begründung mit Quelle je Kundentyp. Das war ausdrücklich gefragt.
- **`Enthält` umbauen statt `Leistungen` neu anlegen:** `kanaele_empfehlen` nutzt `Enthält` für die Rangfolge, und der Text ist interne Kurzschrift. Ein Umbau änderte still das Verhalten des bestehenden Tools.
- **Datensätze von Hugging Face als Wissensquelle oder für Fine-Tuning:** Kein geprüfter Datensatz enthält Wissen über deutsche Jobbörsen; GPT-Live wird nicht nachtrainiert. Brauchbar sind sie höchstens für Testszenarien (Recherche, Abschnitt „Hugging Face“).
- **Neuer Schalter „Anbieten erlaubt“ oder Umbenennung von `Aktiv`:** durch Entscheidung 1 ausgeschlossen.
