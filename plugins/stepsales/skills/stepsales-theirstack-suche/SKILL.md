---
name: "stepsales-theirstack-suche"
description: "Baut, zählt und prüft TheirStack-Jobsuchen für StepSales-Kampagnen (Lead-Regel → Suchfilter, Fundorte je Kampagne, Kosten in Credits, Stichprobe, gespeicherte Suche, Budget auf Kampagnen und Fundorte aufteilen). Immer verwenden, wenn es um TheirStack-Filter, Zielkunden-Zählungen, Lead-Mengen je Kampagne, einen Messlauf, „wie viele Anzeigen/Firmen gibt es für Kampagne X“, Credits, das Laden eines Grundbestands oder das Anlegen bzw. Ändern einer gespeicherten Suche für StepSales geht, auch wenn das Wort „Skill“ nicht fällt. Nicht für den Bau des n8n-Workflows (stepsales-theirstack-n8n) und nicht für Störungen im laufenden Betrieb (stepsales-theirstack-betrieb)."
---

# StepSales: TheirStack-Suche je Kampagne

Übersetzt die Lead-Regel einer StepSales-Kampagne in eine TheirStack-Jobsuche, zählt sie, rechnet die Kosten und liefert eine Suche, die später ein Webhook oder ein API-Abruf in n8n benutzt.

Der Grund für die feste Reihenfolge unten: Bei TheirStack kostet jede gelesene Anzeige einen Credit, und was eine Suche einmal geliefert hat, ist bezahlt. Zählen ist billig, Lesen nicht. Eine zu breite Suche verbrennt das Monatsguthaben in einem Lauf.

## Zuerst live lesen (nichts aus Notizen übernehmen)

1. Guthaben: TheirStack `get_credit_balance` (kostet nichts).
2. Bestand: `list_saved_searches`, `list_webhooks`. Eine vorhandene Suche ändern statt eine zweite anlegen, sonst laufen zwei Webhooks auf überlappende Treffer und jeder wird einzeln berechnet.
3. Lead-Regel der Kampagne:
   - Airtable-Base „StepSales“ (`appLXW1HK6fe213yO`), Tabelle `Lead-Regeln`, sobald sie existiert (Issue #209). Vorher prüfen, ob es sie gibt.
   - Solange sie fehlt: Repo `dsactivi-2/StepSales_v2`, `docs/adr/0014-…`, `docs/adr/0015-…`, `docs/adr/0028-…`, `n8n/workflows/src/lib/lead-core.js` (Konstanten `SIZE_MIN`, `SIZE_MAX`, `MAX_POSTINGS_PER_COMPANY`, `PHONE_IN_TEXT`, `EXCLUSION_PATTERNS`) und `n8n/workflows/config/berufsfilter.json`.
4. Filternamen und Preise: TheirStack `search_docs`, dann die Seite mit `get_page` ganz lesen. Filternamen ändern sich; die Tabelle unten ist ein Stand, kein Ersatz für die Doku.

## Feste Regeln

- **LinkedIn ist ausgeschlossen** (ADR-0015, D2). Jede Suche trägt `url_domain_not: ["linkedin.com"]`. Zählungen mit LinkedIn nur als Vergleich und so beschriftet.
- **Zählen vor Lesen.** Erst `count_jobs`, dann rechnen, dann fragen.
- **Lesen, Speichern, Ändern nur nach „bestätige“** von Denis, mit genannter Obergrenze in Credits. Auch Zählungen kosten Credits (Stand 2026-12-09: 1 je Zählung, Suchen ohne Treffer nichts): vor dem Zählen sagen, wie viele Zählungen geplant sind, und nur zählen, wenn der Auftrag das Zählen einschließt.
- **`limit` ist der Kostendeckel.** Nie ohne `limit` lesen. Reicht das Guthaben nicht für `limit` × Preis je Datensatz, antwortet die API mit 402, bevor sie sucht.
- **Keine Firmennamen, Personen oder Nummern** in Projekt-Dokumente, Issues oder das Repo (`AGENTS.md` §7). Ergebnisse als Zahlen und Quoten.
- **Fundorte je Kampagne** (Entscheidung von Denis, 2026-12-10). „Fundort“ ist die Stelle, an der TheirStack die Anzeige gefunden hat. Welche Fundorte erlaubt sind, steht je Kampagne in der Lead-Regel. Startwert für Kampagne 1 und 2: Indeed, StepStone, stellenanzeigen.de an; Bundesagentur, Karriereseiten, Bewerbersysteme und andere Portale aus; LinkedIn fest gesperrt. Ein unbekannter Fundort ist aus. Den Stand vor jeder Suche im Projekt-Dokument „StepSales – Entscheidungen von Denis“ bzw. in `Lead-Regeln` nachlesen. Jede Zählung nach Fundort aufteilen.
- **Die „Quelle“ ist das Portal, nicht TheirStack** (Entscheidung vom 2026-12-09). TheirStack ist nur der Lieferant und wird dem Kunden nie genannt.

## Lead-Regel → Filter (Stand 2026-12-09, vor Gebrauch in der Doku prüfen)

| Regel | Filter | Hinweis |
| --- | --- | --- |
| Deutschland | `job_country_code_or: ["DE"]` | |
| Kampagne 1: frisch | `posted_at_max_age_days: 7` | Zufluss je Woche |
| Kampagne 2: 60 bis 90 Tage, noch offen | `posted_at_min_age_days: 60`, `posted_at_max_age_days: 90`, `is_closed: false` | Bestand, kein Zufluss |
| Berufe | `job_title_or` mit den Begriffen aus `berufsfilter.json` | trifft Titel mit allen Wörtern eines Begriffs |
| kein LinkedIn | `url_domain_not: ["linkedin.com"]` | Pflicht, in jeder Kampagne |
| Fundorte der Kampagne | `url_domain_or` mit den Adressen der erlaubten Portale | abgewählte Fundorte werden nicht geliefert und kosten nichts |
| kein Personaldienstleister | `company_type: "direct_employer"` | undicht, Namensregel in `lead-core` bleibt |
| keine ausgeschlossenen Branchen (Kanzleien, Steuerberater und Buchhaltung, Banken, Versicherer, öffentlicher Dienst, Personaldienstleister) | `industry_id_not_or_null` mit den Ids aus `THEIRSTACK_EXCLUDED_INDUSTRIES` in `theirstack-core.js` | Unter-Ids einzeln, die API ergänzt sie nicht; `_or_null` behält Firmen ohne Branche; Namensregeln in `lead-core` bleiben (#498) |
| höchstens 249, unbekannt bleibt | `max_employee_count_or_null: 249` | keine Untergrenze: TheirStack gibt die Zahl oft zu klein an, unter 10 gilt als unbekannt (Entscheidung vom 2026-12-10) |
| Telefon in der Anzeige | `job_description_pattern_or` mit dem Muster `PHONE_IN_TEXT` ohne den Lookahead `(?!…)`; TheirStack (RE2) lehnt ihn mit 422 ab (#641) | bezahlt werden nur Treffer |
| wiederholter Abruf | `discovered_at_gte` (letzter Lauf) oder `job_id_not` | gegen doppelt bezahlte Anzeigen |
| höchstens 9 Anzeigen je Firma | kein Filter; Feld `company_object.num_jobs_last_30_days` | wird nach dem Lesen geprüft |

Kein Filter existiert für: Namensausschlüsse (Kanzlei, Konzern, öffentlich; die Branche filtert seit #498 vorab, ersetzt sie aber nicht), Sprache Deutsch, „Ausbildung/Praktikum ausschließen“ (als Titel-Ausschluss prüfen), Mitarbeiterzahl aus dem Anzeigentext. Diese Regeln bleiben in `lead-core`.

## Ablauf

1. **Regel lesen und als Filter aufschreiben.** Jede Abweichung von der Lead-Regel benennen.
2. **Zählen** in Stufen, damit sichtbar wird, welcher Filter wie viel wegnimmt: Land und Alter → Arbeitgeber und Größe → Berufe → Telefonmuster → ohne LinkedIn. Danach nach Herkunft (`url_domain_or` je Portal).
3. **Rechnen.** Anzeigen = Credits. Firmen/Anzeigen ist nur die Obergrenze für Leads. Erfahrungswert aus dem Messlauf vom 2026-12-09 (je 25 Anzeigen, keine Zufallsauswahl): etwa 10 bis 25 brauchbare Leads je 100 bezahlte Anzeigen. Als Rechenbeispiel kennzeichnen, nicht als Quote.
4. **Fragen.** Suche, Zählung, Kosten und offene Punkte zeigen; „bestätige“ für Stichprobe oder Speichern abwarten.
5. **Stichprobe** (nur nach Freigabe): `search_jobs` mit kleinem `limit`. TheirStack liefert die neuesten zuerst, das ist keine Zufallsauswahl; dazuschreiben. Auswerten mit den Funktionen aus `lead-core.js` (`phonesInText`, `detectLanguage`, `detectExclusions`, `companyKey`), nicht von Hand.
6. **Speichern** (nur nach Freigabe): `create_saved_search` bzw. `update_saved_search`. Name nach dem Muster `StepSales K<Nr> <Zweck> v<Version>`. Die ID gehört in die Lead-Regel der Kampagne bzw. bis dahin ins Ticket.

## Was man über die Daten wissen muss (Messlauf 2026-12-09)

- Es gibt kein Telefonfeld. Die Nummer steht nur im Anzeigentext; `matching_words` enthält die getroffene Stelle.
- `hiring_team` war leer und enthält laut Doku Namen und LinkedIn-Adressen, keine Nummern. Es wird gespeichert, aber nie für den Anruf verwendet: Telefon und Ansprechpartner kommen nur aus dem Anzeigentext.
- Die Firmengröße fehlte bei 42 von 50 und war bei 3 von 8 deutlich zu klein. Deshalb sortiert nur „über 249“ aus.
- `num_jobs_last_30_days` sortiert mehr aus als alle Namensregeln zusammen. Es ist das stärkste Signal.
- Kampagne 2 zieht Dauer-Anzeigen großer Firmen und viele Ausbildungsstellen an.
- Dieselbe Stelle wird nur einmal gespeichert, mit der Adresse, unter der TheirStack sie zuerst fand. Die Herkunft sagt deshalb nicht, auf welchen Portalen die Anzeige sonst steht.

## Bestand laden (Budget aufteilen)

So will Denis einen Grundbestand geladen haben (2026-12-10):

1. Budget in Credits festlegen und gleichmäßig auf die Kampagnen verteilen, darin gleichmäßig auf die erlaubten Fundorte.
2. Vorher je Kampagne und Fundort zählen. Reicht ein Fundort nicht, gehen seine übrigen Credits an Fundorte, die genug haben: zuerst in derselben Kampagne, dann in der anderen.
3. Am Schluss eine Übersicht: je Kampagne und Fundort geplant, vorhanden, gelesen, wohin umgelegt, Leads nach den Regeln.

Gelesen wird über den Import in n8n direkt nach Airtable, nicht vorab in einer Sitzung. Grund: Was über die App, einen Export oder den Zugriff aus Claude gelesen wurde, ist dort 90 Tage lang frei; die Schnittstelle, die n8n benutzt, berechnet dieselbe Anzeige trotzdem noch einmal.

## Ausgabe

```
Kampagne, Lead-Regel (Quelle und Stand)
Filter als JSON
Zählung in Stufen: Anzeigen | Firmen
Aufteilung nach Herkunft
Kosten: Credits für Stichprobe / ganzen Bestand / je Monat; Guthaben vorher und nachher
Abweichungen von der Lead-Regel und nicht geprüfte Punkte
Nächster Schritt mit dem Wort, das Denis sagen muss
```

Zahlen immer mit Datum und Uhrzeit (Europe/Sarajevo) und dem Hinweis „vor Ausschlussregeln“, solange `lead-core` nicht darübergelaufen ist.