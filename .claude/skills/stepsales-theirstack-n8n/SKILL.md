---
name: "stepsales-theirstack-n8n"
description: "Baut und ändert die Anbindung von TheirStack an n8n für StepSales – Webhook-Empfänger (job.new, job.closed) und API-Abruf per HTTP Request – samt Abbildung auf die Airtable-Base „StepSales“ (Quell-Läufe, Firmen, Stellenanzeigen). Immer verwenden, wenn ein TheirStack-Webhook, ein n8n-Workflow für TheirStack, die Signaturprüfung, das Feld-Mapping nach Airtable, ein Adapter in lead-core oder „TheirStack als Lead-Quelle“ für StepSales geplant, gebaut, geprüft oder nach n8n übernommen wird. Nicht für reine Zählungen und Suchfilter (stepsales-theirstack-suche) und nicht für Störungen im Betrieb (stepsales-theirstack-betrieb)."
---

# StepSales: TheirStack an n8n anbinden

Grundlage ist die TheirStack-Doku „N8N“ (`https://theirstack.com/en/docs/integrations/n8n`) und die Webhook-Doku. Diese Anleitung ergänzt sie um das, was nur für StepSales gilt. Die TheirStack-Doku empfiehlt Webhooks vor dem API-Abruf; für StepSales stimmt das nur für einen Teil der Fälle.

## Zuerst live lesen

- Projekt-Dokument „StepSales – Entscheidungen von Denis“, Abschnitte zu TheirStack. Dort steht, was entschieden ist; widerspricht es dieser Anleitung, gilt das Dokument. Tickets: Epic #250 mit #251 bis #258.
- Repo `dsactivi-2/StepSales_v2`: `AGENTS.md`, `n8n/workflows/README.md`, `n8n/workflows/src/lib/lead-core.js`, `n8n/workflows/config/sources.json`, `airtable/schema.md`, `docs/lead-intelligence/LEAD_DATA_CONTRACT.md`, offene Issues und PRs.
- n8n (`n8n.activi.io`): Workflows mit „StepSales“ im Namen, Credentials.
- Airtable-Base `appLXW1HK6fe213yO`: Tabellen und Auswahlwerte von `Quell-Läufe.Quelle`, `Quell-Läufe.Provider`, `Stellenanzeigen.Quelle`.
- TheirStack: `list_saved_searches`, `list_webhooks`, `get_credit_balance`; Doku über `search_docs` und `get_page`.
- n8n-Nodes: vor jedem Workflow-Code `get_workflow_sdk_reference` und `get_node_types`. Parameternamen nie raten.

## Webhook oder API-Abruf

| Fall | Weg | Grund |
| --- | --- | --- |
| Neue Anzeigen laufend (Kampagne 1, „frisch“) | Webhook `job.new` | TheirStack liefert jede Anzeige einmal, ohne Zeitplan und ohne eigene Dubletten-Logik |
| Bestand abarbeiten und Grundbestand laden (Kampagne 2 in zwei Altersfenstern, 60 bis 90 und 91 bis 180 Tage, noch offen; Kampagne 1 die letzten 7 Tage) | API-Abruf mit `limit` | Laut Doku meldet ein Webhook eine Anzeige, wenn TheirStack sie findet, nicht wenn sie ein Alter erreicht (nicht ausprobiert). Mit Tageslimit wird alles über dem Limit verworfen und nie nachgeliefert, der Bestand ginge verloren |
| Einmaliger Messlauf, Anreicherung | API-Abruf, manuell | |
| „Anzeige noch online?“ | Webhook `job.closed` | nur für Anzeigen, die derselbe Webhook vorher angenommen hat, und nur 30 Tage lang |

Nie dieselbe Suche über beide Wege ziehen: Webhook und API rechnen getrennt ab, dieselbe Anzeige kostet dann zweimal.

Für den Pilot gilt (Entscheidung vom 2026-12-10): zuerst der API-Abruf für den Grundbestand (#254, #256), der Webhook kommt später (#258).

Den Bestand nicht vorab in einer Sitzung lesen. Was über die App, einen Export oder den Zugriff aus Claude gelesen wurde, ist nur dort 90 Tage lang frei; die Schnittstelle, die n8n benutzt, und Webhooks berechnen dieselbe Anzeige noch einmal. Deshalb einmal über n8n direkt nach Airtable lesen.

## Regeln, die für beide Wege gelten

- **Jeder Live-Schritt braucht ein eigenes „bestätige“** von Denis (`AGENTS.md` §4): Felder oder Auswahlwerte in Airtable, Workflow in n8n anlegen oder ändern, Credential, gespeicherte Suche, Webhook, Aktivieren, erster Lauf. Gebaut wird als Issue → Branch → PR, der Workflow bleibt inaktiv.
- **Quelltext ist das Repo.** Neuer Workflow als `n8n/workflows/src/<name>.ts` im Workflow-SDK, dazu `n8n/workflows/README.md`, `airtable/schema.md`, Tests unter `agent/tests/`, bei neuer Quelle ein ADR. Bestehende Workflows in n8n mit `update_workflow` ändern, nicht neu anlegen.
- **Secrets nur in n8n-Credentials.** Der API-Schlüssel liegt in n8n als Credential „Theirstack“ (Header Auth, ID `VJI6uGlQq0uL42yl`, angelegt am 2026-12-10, Feld `Authorization`, Wert `Bearer …`). Der Name trägt bewusst kein „StepSales“ davor (Entscheidung von Denis), deshalb im Workflow die ID prüfen, nicht nur den Namen. Das Signatur-Secret für den Webhook wird eine eigene Credential. Die Abkürzung aus der TheirStack-App („API“ → „N8N“ → „Copy HTTP Request“) kopiert den API-Schlüssel im Klartext in den Node. Wird sie benutzt, den Schlüssel vor dem Speichern in die Credential verschieben; nie exportieren oder committen.
- **Nach dem Anlegen die Credentials prüfen.** n8n weist neuen Nodes von selbst fremde Credentials zu (zuletzt „Airtable – Lina Outbound“). Richtig sind „StepSales Airtable“ und die TheirStack-Credentials.
- **Fehler dürfen das Wählen nicht stoppen.** „StepSales – Fehler-Stopp“ setzt `Config.dial_enabled = false`. Für einen Import-Workflow ist das die falsche Wirkung; Fehler stattdessen ins `Fehler-Log` schreiben, der Workflow „Alert“ meldet sie.
- **LinkedIn-Anzeigen bleiben draußen** (ADR-0015): Suche mit `url_domain_not: ["linkedin.com"]`, und der Import verwirft jede Anzeige, deren Adresse auf linkedin.com liegt, falls doch eine ankommt.
- **`hiring_team` wird gespeichert, aber nie benutzt** (Entscheidung vom 2026-12-10): im Feld `Stellenanzeigen.Hiring-Team (TheirStack)` und im Datensatz-Anhang. Es geht nicht in `Ansprechpartner`, nicht an die Agentin und nicht in den Anruf. Das ist eine Ausnahme von ADR-0015 und gehört ins ADR zu TheirStack (#251).
- **Kontakt nur aus der Anzeige** (ADR-0014 F1, Entscheidung vom 2026-12-10): Telefon und Ansprechpartner für den Anruf kommen nur aus dem Text der Anzeige.
- **Firmendaten von TheirStack werden voll genutzt** (Entscheidung vom 2026-12-09): `company_domain` und `employee_count` werden gespeichert und dienen dem Zusammenführen von Firmen und dem Aussortieren nach Größe, nie als Kontaktweg.
- **Die Quelle ist das Portal, nicht TheirStack** (Entscheidung vom 2026-12-09): In `Quelle` steht das Portal, auf dem die Anzeige steht. TheirStack steht nur intern als `Provider`. Die Agentin nennt TheirStack nie; sie bekommt nur Portalnamen aus `PORTAL_NAMES`.
- **Fundorte je Kampagne** (Entscheidung vom 2026-12-10): Welche Fundorte erlaubt sind, steht je Kampagne in der Lead-Regel und greift schon in der Suche (`url_domain_or`), damit abgewählte Fundorte nichts kosten. Startwert: Indeed, StepStone, stellenanzeigen.de an, alles andere aus; ein unbekannter Fundort ist aus.
- **Der ganze Datensatz bleibt erhalten**: Was TheirStack zu einer Anzeige liefert, hängt unverändert als JSON-Datei an der Anzeige (`Stellenanzeigen.TheirStack Datensatz`) und ist am Lead über die Verknüpfung sichtbar. So lässt sich später prüfen, ob ein Feld fehlt.
- **Unpassende Anzeigen werden mit dem Grund für den Ausschluss gespeichert**, nicht verworfen (so geplant in #254): Jede gelesene Anzeige ist bezahlt, und ohne Eintrag würde sie beim nächsten Lauf noch einmal gelesen.

## Aufbau (Empfehlung)

```
TheirStack-Webhook ─▶ „TheirStack Eingang“ (prüfen, speichern, 200) ─▶ Puffer
TheirStack-API ──────────────────────────────────────────────────────▶ „Lead-Quellen (TheirStack)“
Puffer ──────────────────────────────────────────────────────────────▶   mapTheirStackItem → normalizePosting
                                                                          → groupCompanies → Quell-Läufe, Firmen, Stellenanzeigen
```

Der Import läuft gesammelt, nicht je Ereignis. Gründe: TheirStack schickt mindestens zwei Zustellungen gleichzeitig, Airtable erlaubt 5 Anfragen je Sekunde und 100.000 Aufrufe im Monat für den ganzen Workspace, und der bestehende Import („Lead-Quellen“) liest für den Firmen-Abgleich alle Firmen. Je Ereignis wäre das teuer und fehleranfällig. Der Sammel-Import ist der bestehende Ablauf mit anderer Eingabe; Leads entstehen weiter nur über „Leads aus Firmen“, neue Leads bleiben `Wählbar = aus`.

## Webhook-Empfänger in n8n

Reihenfolge der Nodes, mit Begründung:

1. **Webhook**: `POST`, eigener Pfad mit nicht erratbarem Teil, `authentication: none`, `responseMode: responseNode`, Option `rawBody: true`. TheirStack kann keinen eigenen Auth-Header senden; ein Node mit Header Auth bekäme nur 401/403. Die Echtheit prüft die Signatur.
2. **Signatur prüfen**: HMAC-SHA256 über den **rohen** Body mit dem Secret, Vergleich mit dem Header `X-TheirStack-Signature-256` (`sha256=<hex>`). Mit dem geparsten JSON stimmt die Prüfsumme nicht. Im Repo gibt es dafür ein Vorbild: `n8n/workflows/src/livekit-ereignisse.ts` (Prüfsumme über den Rohtext). Der Crypto-Node hat die Aktion `hmac` mit Eingabe aus dem Binärfeld; genaue Parameter mit `get_node_types` prüfen. Test der Rechnung mit den Werten aus der Doku: Secret `It's a Secret to Everybody`, Body `Hello, World!`, Ergebnis `sha256=757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17`.
3. **Falsch signiert** → `403` und Zeile im `Fehler-Log`. Nichts speichern.
4. **Ereignis speichern** im Puffer, Schlüssel ist die Ereignis-`id`. Ist die `id` schon da, überspringen: TheirStack stellt mindestens einmal zu, Wiederholungen tragen dieselbe `id`.
5. **`200` antworten**, sofort nach dem Speichern. TheirStack wartet 5 Sekunden; alles Langsame (Airtable, Auswertung) gehört in den Sammel-Import. Eine späte Antwort gilt als Fehler und wird 2 Tage lang stündlich wiederholt, obwohl die Arbeit erledigt war.

Weitere Vertragspunkte, die der Import beachten muss:

- Reihenfolge ist nicht garantiert. `job.closed` kann vor `job.new` kommen und ist der Endzustand: eine geschlossene Anzeige bleibt geschlossen.
- Umschlag: `{ id, type, version, payload }`. `job.new` trägt die ganze Anzeige samt `company_object`, `job.closed` nur `id` und `closed_at`.
- Gleiche Anzeige aus zwei Webhooks: Dubletten über `(type, payload.id)` erkennen. In Airtable leistet das der Schlüssel `Anzeigen-Key`.
- Der Puffer als n8n-Data-Table: vor dem Bau prüfen, ob eine Zeile den Anzeigentext fasst (bis 95.000 Zeichen). Sonst nur die abgebildeten Felder speichern.
- Die Webhook-Adresse muss öffentlich erreichbar sein; die Produktions-Adresse von n8n antwortet nur bei veröffentlichtem Workflow.

## Webhook in TheirStack anlegen (nur nach „bestätige“)

Voraussetzung ist eine gespeicherte Suche (Skill `stepsales-theirstack-suche`). Felder von `create_webhook` bzw. `POST /v0/webhooks`:

| Feld | Wert für StepSales | Warum |
| --- | --- | --- |
| `search_id` | ID der gespeicherten Suche | |
| `url` | Produktions-Adresse des n8n-Webhooks | Weiterleitungen folgt TheirStack nicht |
| `secret` | mindestens 16 Zeichen, erzeugt, nur in der n8n-Credential | Signatur |
| `max_events_per_day` | immer setzen, klein anfangen | einziger Kostendeckel; leer heißt unbegrenzt |
| `listening_start_time` | Zeitpunkt des Anlegens | ohne Wert liefert der Webhook alles, was die Suche je getroffen hat |
| `trigger_once_per_company` | bewusst entscheiden | `true` spart Credits, meldet eine Firma aber nie wieder; spätere Anzeigen derselben Firma fehlen dann |
| `active_event_types` | `job_new`, optional `job_closed` | `job_closed` kostet je geschlossener Anzeige einen weiteren Credit |
| `api_version` | aktuelle Fassung festhalten | die Fassung steht in jeder Zustellung im Header `TheirStack-Version` |

Danach `test_webhook`: Das Testereignis hat die `id` 1 und ist signiert. Erst wenn n8n mit `200` antwortet und ein falsch signierter Aufruf `403` bekommt, weitergehen.

Kosten-Fallen: TheirStack berechnet beim Finden, nicht beim Zustellen. Ein kaputter Endpunkt wird nicht pausiert und kostet weiter. Pausieren spart nichts, weil beim Einschalten der ganze Rückstand berechnet wird, außer mit `skip_events_while_inactive: true`. Treffer über dem Tageslimit sind weg.

## API-Abruf in n8n

- Node **HTTP Request**, `POST`, Body JSON mit den Filtern aus der gespeicherten Suche, Credential „Theirstack“ (ID `VJI6uGlQq0uL42yl`). Pfad und Version des Endpunkts in der API-Referenz nachlesen: Die n8n-Seite nennt `/v0/jobs/search`, die Seite „fetch jobs periodically“ `/v1/jobs/search`.
- `limit` immer setzen. Im kostenlosen Tarif höchstens 25 Ergebnisse je Seite und 5 Seiten je Suche (Stand 2026-12-09).
- Jede gelieferte Anzeige kostet einen Credit, auch eine schon gelesene. Dubletten vermeiden mit `discovered_at_gte` (Zeitpunkt des letzten erfolgreichen Laufs, aus `Quell-Läufe`) oder `job_id_not`. Für Kampagne 2 bietet sich ein Tagesfenster über das Alter an, damit jede Anzeige genau einmal ins Fenster fällt; vor dem Bau per Zählung prüfen.
- Ein Lauf = ein Datensatz in `Quell-Läufe` (`Lauf-ID` = `<quelle>:<lauf-id>`), mit Mengen, Kosten und Deckel, wie bei Apify.
- Grundbestand: je Kampagne, Fundort und Altersfenster ein eigener Abruf mit eigenem `limit` (so geplant in #254). Die Aufteilung des Budgets und die Regel zum Umlegen stehen im Entscheidungs-Dokument (2026-12-10). Der Workflow hat einen Schalter „nur zählen“ und liefert am Schluss die Übersicht: geplant, vorhanden, gelesen, umgelegt, Leads nach den Regeln.

## Abbildung TheirStack → lead-core → Airtable

| TheirStack | lead-core (`RawPosting`) | Airtable |
| --- | --- | --- |
| `id` | `source_posting_id` | `Stellenanzeigen.Quell-ID`; `Anzeigen-Key` = `<portal>:<id>` (Vorschlag, wird in #253 festgelegt) |
| `url` (sonst `final_url`) | `source_url` | `URL` |
| `job_title` | `title` | `Titel` |
| `company` | `company_name`, daraus `company_key`, `legal_form` | `Firma (wie gedruckt)`, `Firmen.Name`, `Firmen-Schlüssel`, `Rechtsform` |
| `date_posted` | `published_at` | `Veröffentlicht am` |
| `description` | `posting_text` (höchstens 95.000 Zeichen) | `Anzeigentext` |
| `location`, `postal_code` | `location_city`, `postal_code`, `address_text` | `Ort`, `PLZ`, `Adresse (Quelle)` |
| Telefon aus `description` (`phonesInText`) | `contact_phone` | `Kontakt Telefon`, `Firmen.Telefone` |
| Name aus `description` (`contactInText`) | `contact_name` | `Kontakt Name` |
| `company_object.num_jobs_last_30_days` | `posting_count` der Firma | Ausschluss `zu_viele_anzeigen` bei mehr als 9 |
| `company_object.employee_count` | `company_size_hint` | `Firmen.Größe`, `Größe Quelle`; über 249 schließt aus, eine Zahl unter 10 gilt als unbekannt (Entscheidung vom 2026-12-10) |
| `company_object.is_recruiting_agency` | Hinweis für die Ausschlussregel | `Firmen.Ausschlüsse` |
| `closed_at` bzw. `job.closed` | `online = false` | `Stellenanzeigen.Online` aus |
| Fundort (Domain aus `url`) | `source` = Portal | `Stellenanzeigen.Quelle` = Portal, `Quell-Läufe.Provider` = `theirstack`; steuert Fundort-Schalter, LinkedIn-Sperre und Portalname im Gespräch |
| `company_domain` | Firmen-Abgleich | Domain der Firma (Feldname in `airtable/schema.md` nachlesen); nie als Kontaktweg |
| `hiring_team` | keines der Kontaktfelder | `Stellenanzeigen.Hiring-Team (TheirStack)` |
| ganzer Datensatz, unverändert | – | `Stellenanzeigen.TheirStack Datensatz` (JSON-Datei als Anhang) |

`normalizePosting` kennt die Feldnamen `job_title` und `date_posted` nicht und lässt nur die Quellen aus `SOURCES` zu (`stellenanzeigen`, `stepstone`, `indeed`, Stand `2026-12-06.1`). Weil die Quelle das Portal ist, passen die drei Start-Fundorte ohne neuen Eintrag; jeder weitere Fundort braucht einen Eintrag in `SOURCES`, einen Namen in `PORTAL_NAMES` und eine Strategie, sonst endet die Anzeige mit `source_not_permitted`. Ohne Adapter `mapTheirStackItem` kommt keine TheirStack-Anzeige durch. `MAX_DATA_AGE_DAYS` und `active_recruiting` rechnen mit dem Alter der Daten (`last_seen_at`, `fetched_at`), nicht mit dem Alter der Anzeige; alte Anzeigen für Kampagne 2 fallen dadurch nicht heraus. Der Adapter gehört in `lead-core.js`, mit Tests in `agent/tests/test_lead_core.py` (`npm ci --ignore-scripts` in `n8n/workflows/`, dann `uv run pytest` in `agent/`).

## Prüfliste vor „bestätige Aktivierung“

- [ ] Issue, ADR (neue Quelle), PR gemergt, vier Pflichtprüfungen grün
- [ ] Auswahlwerte und Felder in Airtable angelegt und in `airtable/schema.md` samt `schema.json`
- [ ] Workflow in n8n Zeichen für Zeichen gleich `main` (Versions-Diff), Credentials richtig, inaktiv
- [ ] Signaturtest mit den Doku-Werten grün; falsch signiert → `403`
- [ ] Testereignis von TheirStack → `200` in unter 5 Sekunden; zweites Mal dieselbe `id` → keine zweite Zeile
- [ ] `max_events_per_day` gesetzt, Guthaben gelesen, Rechnung „Credits je Tag“ im Ticket
- [ ] Keine LinkedIn-Anzeigen in Suche und Import; `hiring_team` nur im eigenen Feld und im Anhang, nie in `Ansprechpartner`
- [ ] Fundorte der Kampagne in der Suche gesetzt; `Quelle` zeigt das Portal, `Provider` = `theirstack`
- [ ] Datensatz-Anhang an jeder geladenen Anzeige; die Löschregel leert Anhang und Hiring-Team mit (#257)
- [ ] Im Workflow hängt die Credential „Theirstack“ mit der ID `VJI6uGlQq0uL42yl`, keine fremde
- [ ] Rückweg beschrieben: Webhook aus (mit oder ohne `skip_events_while_inactive`), Workflow aus, Repo-Commit für den Rückfall

## Übergabe

Im PR oder Issue: was gebaut wurde, was live geändert wurde (mit Uhrzeit und Freigabe im Wortlaut), wie geprüft, was nicht geprüft ist, nächster Schritt für Denis.