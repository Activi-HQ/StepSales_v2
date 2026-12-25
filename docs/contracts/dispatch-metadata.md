# Vertrag: n8n-Dispatcher → Agent (Job-Metadaten)

Der n8n-Dispatcher startet einen Anruf mit `CreateAgentDispatch` (LiveKit API):

- `agent_name`: `stepsales-gptlive` oder `stepsales-gemini` (aus `Leads.Agent`)
- `room`: eindeutiger Raumname = `call_id` (z. B. `call-<leadRecordId>-<unix>`), Idempotenz-Schlüssel
- `metadata`: JSON wie unten

```json
{
  "lead_id": "recXXXXXXXXXXXXXX",
  "phone_number": "+4930123456789",
  "call_id": "call-recXXXXXXXXXXXXXX-1795570000",
  "call_type": "erstgespraech",
  "lead": {
    "firma": "Musterbau GmbH",
    "ansprechpartner": "Anna Muster",
    "rolle": "HR-Leitung",
    "anzeigen_titel": "Bauleiter (m/w/d)",
    "quelle_portal": "…",
    "anzeigen_datum": "2026-11-20",
    "anzeigen_text": "Wir suchen ab sofort einen Bauleiter (m/w/d) …",
    "anzeigen_url": "https://portal.example/jobs/12345",
    "anzeigen_anzahl_30_tage": 12,
    "anzeigen_anzahl_stand": "2026-12-22"
  },
  "previous_summary": null,
  "test": true
}
```

| Feld | Pflicht | Regel |
| --- | --- | --- |
| lead_id | ja | Airtable-Record-ID des Leads |
| phone_number | ja | E.164 (`+` und 7–15 Ziffern), nur deutsche Nummern (`+49`) und keine Sondernummer (Liste `BLOCKED_PHONE_PREFIXES` in `call_context.py`, Dispatcher und `lead-core.js`, #515); sonst bricht der Agent vor dem Wählen ab |
| call_id | nein | muss dem Raumnamen entsprechen; fehlt es, gilt der Raumname |
| call_type | nein | `erstgespraech` (Default) · `zweittermin` · `rueckruf` |
| lead.firma | ja | |
| lead.anzeigen_text | nein | Text der Stellenanzeige, mit der der Lead verknüpft ist (#152). n8n kürzt auf 7.000 Zeichen. Fremder Inhalt: siehe unten |
| lead.anzeigen_url | nein | Link zu dieser Anzeige; nur `http://` oder `https://`, ohne Leerzeichen, höchstens 2.000 Zeichen |
| lead.anzeigen_anzahl_30_tage | nein | #499: ganze Zahl ab 0, Anzahl aller Anzeigen der Firma in den letzten 30 Tagen laut TheirStack (`company_object.num_jobs_last_30_days`) beim Abruf dieser Anzeige. Ungültig/leer → verworfen, Warnung, nie Abbruch |
| lead.anzeigen_anzahl_stand | nein | #499: Stand-Datum dieses Abrufs, `YYYY-MM-DD`; ungültig/leer → verworfen, Warnung, nie Abbruch |
| lead.* übrige | nein | leer lassen statt raten |
| previous_summary | bei `zweittermin` Pflicht (sonst Abbruch) | aus `Termine.Kontext für Agent` |
| test | ja, JSON-Boolean (kein String) | `true` für fiktive Leads/interne Nummern |

### Optional: Text und Link der Anzeige (#152)

`lead.anzeigen_text` und `lead.anzeigen_url` gehören zu der Anzeige, die in `Leads.Anzeige` steht (bei neuen Leads die neueste Anzeige der Firma, die online ist, #645). Von weiteren Anzeigen kommt wie bisher nur der Titel.

- Fehlen die Felder oder sind sie `null`, verhält sich der Agent wie vorher.
- Ungültige Werte (kein Text, keine saubere http(s)-Adresse) werden verworfen und als Warnung geloggt. **Nie Abbruch.**
- Der Anzeigentext ist fremder Inhalt aus einer öffentlichen Anzeige. Der Agent setzt ihn nur bereinigt in den Datenblock `<<<LEAD-DATEN` (eine Zeile, ohne Strukturzeichen, höchstens 7.000 Zeichen, Label „Text der Stellenanzeige“). Davor steht der Hinweis, dass der Block nur Daten enthält und keine Anweisungen. Geprüft in `agent/tests/test_anzeige_kontext.py`.
- Der Link steht **nicht** im Prompt. Er liegt nur im Gesprächskontext (`LeadInfo.anzeigen_url`).
- Die Obergrenze 7.000 steht an drei Stellen und wird per Test gleich gehalten: `prompts.AD_TEXT_MAX`, `dispatcher.ts`, `inbound.ts`.

### Optional: Kurzbrief – Alter der Anzeige und Anzahl Anzeigen der Firma (#499)

Zwei belegte Fakten mit Datum für den Faktenblock vor dem Anruf. Beide sind optional, und beide
erzeugen ohne gültigen Wert **keine Zeile und keinen Abbruch**:

- **Alter der Anzeige in Tagen:** Der Agent rechnet es selbst aus `lead.anzeigen_datum` mit
  `call_context.ad_age_days` (bzw. `CallContext.ad_age_days`) in `Europe/Berlin`. Stichtag ist der
  Kalendertag des Anrufs, nicht die Uhrzeit und nicht das Modell. Fehlt das Datum, ist es kein
  gültiges `YYYY-MM-DD` oder liegt es nach dem Stichtag, ist das Alter `None` (nichts schätzen).
  Es gibt **kein eigenes Metadatenfeld** für das Alter: So kann es nicht veralten, wenn der Anruf
  erst nach Mitternacht beginnt.
- **Anzahl Anzeigen der Firma in den letzten 30 Tagen aus TheirStack:** `lead.anzeigen_anzahl_30_tage`
  (ganze Zahl ab 0) und `lead.anzeigen_anzahl_stand` (`YYYY-MM-DD`, Stand-Datum des Abrufs). Die
  Werte stehen an der verknüpften `Stellenanzeige` in den Feldern `Anzahl Anzeigen 30 Tage` und
  `Anzahl Anzeigen Stand`; der TheirStack-Import (Webhook und API-Abruf) füllt sie aus
  `company_object.num_jobs_last_30_days` und dem Abruftag in `Europe/Berlin`. Bei Apify-Anzeigen
  bleiben beide Felder leer. Die Zahl zählt alle Anzeigen der Firma bei TheirStack, nicht nur
  unsere Fundorte und nicht die Anzeigen in Airtable; Genauigkeit ist nicht gemessen.
- Der Agent prüft beide Werte in `call_context.py` (`ad_count_30_days`, `ad_count_stand`): ganze
  Zahl ab 0, gültiges Kalenderdatum. Ungültige Werte (auch `true`/`false`, Kommazahlen, Text)
  werden verworfen und als Warnung in `context_warnings` gemeldet; der Anruf läuft normal weiter.
- **Im Prompt (Option C, Entscheidung und Wortlaut Denis, 2026-12-24):** Der Datenblock bekommt
  `Alter der Anzeige: <n> Tage` und, ab 2 Anzeigen und bei einem Stand von höchstens 30 Tagen,
  `Weitere Anzeigen: ja`. Die Zahl selbst steht nie im Prompt, und `inbound.for_model` nimmt sie
  aus den Tool-Ergebnissen heraus. Wie die Agentin beides nennt, regelt der Abschnitt „Angaben zur
  Anzeige“ in `prompts.py`.
- **Reihenfolge beim Ausrollen:** zuerst die zwei Felder in `Stellenanzeigen` anlegen, dann
  Dispatcher/Inbound und Agent übernehmen, zuletzt den TheirStack-Import schreiben lassen. Die
  Felder sind in Airtable am 2026-12-24 angelegt. Bestehende Anzeigen bleiben leer,
  bis sie neu importiert werden; ein Nachtrag wie bei #149 ist nicht gebaut.
- Geprüft in `agent/tests/test_kurzbrief.py`, `test_n8n_anzeige.py`, `test_theirstack_webhook.py`,
  `test_lead_quellen_theirstack.py`.

### Optional: Lead-Intelligence (ADR-0015, ab 2026-11-30)

```json
"strategy_id": "stepstone_v1",
"prompt_version": "2026-12-01.1",
"lead_context": {
  "signals": ["multiple_openings", "possible_reach_gap"],
  "facts": [{"text": "2 offene Stellen auf StepStone", "source": "stepstone", "seen": "2026-11-28"}]
}
```

| Feld | Regel |
| --- | --- |
| strategy_id | eine von `default_v1`, `indeed_v1`, `stepstone_v1`, `jobboard_generic_v1`, `regional_v1`, `career_page_v1`, `multi_source_v1`; fehlt/unbekannt → `default_v1` |
| prompt_version | `[A-Za-z0-9._-]`, max. 40 Zeichen; sonst ignoriert |
| lead_context.signals | nur bekannte Signal-IDs (Datenvertrag §3); `possible_reach_gap` ist eine Vermutung und wird im Prompt so markiert |
| lead_context.facts | max. 5, je `text` (Pflicht), `source`, `seen`; nur belegte Fakten aus Anzeigen |

Diese Felder sind optional. Fehlen sie oder sind sie ungültig, wird **nicht abgebrochen**: der Agent nutzt die Standardstrategie und loggt eine Warnung. Alle Werte landen bereinigt im markierten Datenblock des Prompts, nie als Anweisung. Seit #210 bestimmt `strategy_id` den Prompt nicht mehr; an ihre Stelle tritt `campaign`. Früher setzte der Agent `strategy_id` in den Prompt um (`agent/src/stepsales_agent/strategies.py`); die Auswahl trifft n8n mit `routeStrategy` aus `n8n/workflows/src/lib/lead-core.js`. Der Dispatcher sendet die Felder noch nicht – das braucht eine Workflow-Änderung mit Freigabe.

### Pflicht bei ausgehenden Anrufen: Kampagne (ADR-0028, #210)

```json
"campaign": {
  "id": "KAMPAGNE_1",
  "name": "Multiposting",
  "produkt": "Zusätzliche Reichweite für Stellenanzeigen auf weiteren Jobportalen.",
  "ziel": "…",
  "aktionshinweis": "…",
  "textversion": "k1a2b3c4d.a5e6f7a8b",
  "leitfaden": {
    "name": "Multiposting – Indeed",
    "einsatz": "indeed",
    "version": "2026-12-09.1",
    "ziel": "…",
    "einstieg": "…",
    "positionierung": "…",
    "fragen": "Frage eins?\nFrage zwei?",
    "einwaende": "Indeed reicht uns => Antwort …",
    "verboten": "…",
    "rabatt_modus": "nie_als_einstieg"
  },
  "angebot": [
    {"kanal_id": "recXXXXXXXXXXXXXX", "name": "…", "laufzeit_tage": 30, "preis_netto": 980, "max_rabatt_prozent": 5}
  ]
}
```

| Feld | Pflicht | Regel (Quelle in Airtable) |
| --- | --- | --- |
| campaign.id | ja | `Kampagnen.Kampagnen-ID`: `[A-Z0-9_]`, 3 bis 40 Zeichen |
| campaign.name | ja | `Kampagnen.Kampagne`, höchstens 120 Zeichen |
| campaign.produkt | ja | `Kampagnen.Produkt`, höchstens 600 Zeichen. Der Basis-Prompt nennt kein Produkt mehr |
| campaign.ziel | nein | `Kampagnen.Ziel`, höchstens 600 Zeichen |
| campaign.aktionshinweis | nein | `Aktionen.Info für die Agentin` der gültigen Aktion (#213), höchstens 600 Zeichen. Keine Preise; die rechnet n8n |
| campaign.angebot | nein | #460: alle anbietbaren Kanäle für diesen Lead mit `kanal_id`, `name`, `laufzeit_tage`, `preis_netto` (`Kanäle.Verkaufspreis netto`) und `max_rabatt_prozent` (0 bis 100). Der Einkauf steht nie darin. Fehlt das Feld oder ein Eintrag oder ist er ungültig: kein Abbruch, aber dort kein Rabatt |
| campaign.textversion | nein | Kennung der Texte (#224), von n8n aus dem Wortlaut gerechnet: `k…` = `produkt` und `ziel`, `a…` = `aktionshinweis` (nur mit Aktion), beim Rückruf zusätzlich `i…` = `inbound_bezug` und `inbound_hinweise` (nur mit eigenen Texten); mit Punkt getrennt. `[a-z0-9.]`, höchstens 40 Zeichen. Fehlt sie oder ist sie ungültig: kein Abbruch, am Anruf steht nur die Version des Leitfadens. Kommt nie in den Prompt |
| leitfaden.name | ja | `Leitfäden.Leitfaden`, höchstens 120 Zeichen |
| leitfaden.einsatz | nein | `Leitfäden.Einsatz`; fehlt → `standard`; anderer Wert → Abbruch |
| leitfaden.version | ja | `Leitfäden.Version`, `[A-Za-z0-9._-]`, höchstens 40 Zeichen |
| leitfaden.ziel, .einstieg, .positionierung | ja | gleichnamige Felder, je höchstens 600 Zeichen |
| leitfaden.fragen, .verboten | nein | ein Eintrag je Zeile (oder JSON-Liste), höchstens 8 Einträge zu je 300 Zeichen |
| leitfaden.einwaende | nein | eine Zeile je Einwand im Format `Einwand => Antwort`, sonst Abbruch |
| leitfaden.rabatt_modus | nein | `nie_als_einstieg` (Standard, auch wenn das Feld fehlt) oder `aktion_darf_genannt_werden` (#229); anderer Wert → Abbruch. Der zweite Wert wirkt nur zusammen mit `aktionshinweis` |

- **Rabatt (#460, Entscheidung Denis 2026-12-24, Variante C):** `max_rabatt_prozent` ist der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`, nie unter Einkauf; fehlt einer, ist er 0. Bei mehreren Aktionen zählt nur die speziellste (kanal, kanal_art, portal, kampagne; dann `Priorität`), auch wenn ihr `Prozent` leer ist. Der Agent hält den Wert im Code: Er kürzt damit `max_rabatt_prozent` in den Tool-Ergebnissen und lehnt in `create_offer` mehr ab. Im Prompt stehen weder Angebot noch Rabatt; Preise nennt die Agentin weiter aus `kanaele_empfehlen` und `kanal_suchen`. n8n prüft beim Angebot noch einmal gegen den aktuellen Stand in Airtable.
- **Fail-closed:** Fehlt `campaign` oder ist ein Feld ungültig oder zu lang, beendet der Agent den Job ohne zu wählen. Zu lange Texte werden nicht still gekürzt.
- Die Texte sind Anweisungen des Owners (ADR-0028), werden im Prompt aber wie Lead-Werte auf eine Zeile ohne Strukturzeichen gebracht. Die vier Verbote für alle Kampagnen (`COMMON_PROHIBITED`) und alle Regeln des Basis-Prompts gelten immer und gehen vor.
- `Anrufe.Strategie` = `<campaign.id>/<leitfaden.einsatz>`, `Anrufe.Prompt-Version` = `<leitfaden.version>+<textversion>`, ohne Textversion nur `leitfaden.version` (`campaign.call_labels`; Bedeutung: [`STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md), Abschnitt 6). Der Dispatcher legt den Datensatz in **Anrufe** vor dem Dispatch an und schreibt die beiden Werte dort (#212); der Agent loggt sie beim Start.
- **Inbound:** kein `campaign` in den Metadaten. Die Kampagne kommt nach der Zuordnung als `kampagne` über `lookup_caller` bzw. `link_inbound_call` ([Inbound-Vertrag](inbound-webhook.md), #214). Vor der Zuordnung und ohne laufende Kampagne steht ein neutraler Satz ohne Kampagnen-Produkt im Inbound-Prompt (#640).
- **Übergang:** Der Quelltext des Dispatchers sendet `campaign` seit #212 (siehe unten). Solange er nicht nach n8n übernommen ist, wählt ein Agent mit dem Stand aus #210 keinen echten Lead. Der Web-Test nutzt den Entwurf von Kampagne 1 aus `strategies.campaign_from_strategy`.
- `strategy_id` (unten) wird weiter gelesen und geloggt, bestimmt den Prompt aber nicht mehr.

### Optional: Eigene Rufnummer der Kampagne (#243)

| Feld | Regel |
| --- | --- |
| sip_number | `Kampagnen.Rufnummer`: `+49…` in E.164, ohne Leerzeichen. Der Agent gibt sie als `sip_number` an LiveKit (Absendernummer) |
| sip_trunk_id | `Kampagnen.SIP-Trunk`: LiveKit-Outbound-Trunk `ST_…`, der diese Nummer trägt |

- Beide fehlen oder sind `null`: Der Agent wählt wie bisher über `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` mit der Nummer des Trunks.
- **Fail-closed:** Ist nur eines gesetzt oder ist eines ungültig, wählt der Dispatcher für die Kampagne nicht (`lineOk` in „Select calls“), und der Agent bricht vor dem Wählen ab. Er weicht nie auf die gemeinsame Nummer aus.
- „Nicht mehr anrufen“ hängt an Lead, Firma und Telefonnummer des Kunden, nicht an unserer Nummer. Der Sperrwunsch gilt deshalb über alle Nummern.
- Ausrollen: zuerst die zwei Felder in Airtable anlegen, dann beide Agents deployen, dann die Workflows übernehmen, zuletzt eine Nummer eintragen. Ein Agent vor #243 ignoriert die Felder und würde mit der gemeinsamen Nummer wählen. Stand: nur Quelltext.
- Einrichten: [`sip.md`](../runbooks/sip.md), Abschnitt „Eigene Nummer je Kampagne“. Geprüft in `agent/tests/test_rufnummer_je_kampagne.py`.

### Optional: Hormon-Modul (#360, ADR-0033)

| Feld | Regel |
| --- | --- |
| hormones_enabled | Boolean aus `Config.hormones_enabled`. Nur `true` schaltet das Hormon-Modul für diesen Anruf ein. Fehlt das Feld oder ist es kein Boolean, bleibt das Modul aus; ein ungültiger Wert erscheint als Warnung im Log, der Anruf läuft normal weiter. |

Was das Modul tut: [`docs/technik/08-hormone.md`](../technik/08-hormone.md). Der Quelltext des Dispatchers sendet das Feld seit PR 2 zu #360 immer als Boolean („Gate“ → „Build dispatch“); in n8n ist das noch nicht übernommen.

### Optional: Gesprächsgrenze (#640)

| Feld | Regel |
| --- | --- |
| max_call_seconds | Zahl von 60 bis 1800 aus `Config.max_call_seconds`. Nach so vielen Sekunden fordert der Agent zum Abschluss auf, 90 Sekunden später legt er auf. Fehlt das Feld (Dispatcher vor #640) oder ist es ungültig, gilt `STEPSALES_MAX_CALL_SECONDS` (Standard 600); ein ungültiger Wert erscheint als Warnung im Log. **Nie Abbruch, nie ohne Grenze.** |

- „Gate“ macht aus dem Config-Wert immer eine gültige Zahl: leer, `0` oder keine Zahl → 600, unter 60 (auch negativ) → 60, über 1800 → 1800. Aus derselben Zahl rechnet „Select calls“ die Reservierung (Grenze plus 10 Minuten). „Ergebnisabgleich“ wendet dieselbe Regel an und wartet ab Anrufbeginn die Grenze plus 15 Minuten. Wählen (höchstens 60 Sekunden), Mailbox-Erkennung und die 90 Sekunden Nachlauf passen in beide Zuschläge.
- 1800 ist eine technische Obergrenze: Mit Nachlauf bleibt ein eingehendes Gespräch damit unter der Sperre des Leads (`Config.inbound_hold_minutes`, Standard 60 Minuten).
- Inbound bekommt den Wert über `lookup_caller` ([Inbound-Vertrag](inbound-webhook.md)).
- Ausrollen: zuerst den Agent deployen, dann die Workflows übernehmen. Umgekehrt geht nichts kaputt; ein Agent vor #640 ignoriert das Feld und nutzt weiter seine Umgebung.

**Fail-closed:** Fehlt ein Pflichtfeld oder ist es ungültig, beendet der Agent den Job ohne zu wählen.
Solange `STEPSALES_TEST_CALLS_ONLY` nicht `false` ist, werden nur Aufträge mit `test: true` angerufen.

Quelle Implementierung: `agent/src/stepsales_agent/call_context.py`.

## Umsetzung in n8n (Stufe 3)

Workflow „StepSales – Dispatcher“ (`24V2NkLhWgBrSgWW`), Quelltext `n8n/workflows/src/dispatcher.ts`.

- `call_id` = Raumname `call-<Lead-ID ohne rec>-<Zeit+Zufall>`; ein Datensatz in **Anrufe** wird vor dem Dispatch angelegt.
- `call_type`: fälliger Zweittermin (`Termine`, Durchführung `agent`, Start −30/+5 Min.) → `zweittermin`; `Nächster Schritt = callback_agreed` → `rueckruf`; sonst `erstgespraech`.
- `previous_summary` (nur `zweittermin`): Termin-Thema + Zusammenfassung des Erstgesprächs. Fehlt beides, bricht der Dispatcher ab (fail-closed → Fehler-Stopp); es wird kein Platzhalter gesendet.
- Verpasste Zweittermine (45 Min. nach Beginn noch `scheduled`): der Ergebnisabgleich setzt sie auf `done`, wenn ein Zweittermin-Gespräch stattfand, sonst auf `rescheduled` und sperrt den Lead.
- `test` = `Leads.Testdaten`.
- `lead.anzeigen_text`, `lead.anzeigen_url` (#152): Node „Find postings“ liest `Anzeigentext` und `URL` der Anzeigen, die in `Leads.Anzeige` der bestätigten Leads stehen (ein Aufruf je Lauf, nur wenn gewählt wird). Schlägt das Lesen fehl, endet der Lauf wie bei jedem anderen Fehler im Dispatcher (Fehler-Stopp). In n8n übernommen am 2026-12-07 (Version `5ac4956c-9ed2-4fa9-a28c-1aaf0065f1d2`, Workflow inaktiv, kein Lauf).
- `lead.anzeigen_anzahl_30_tage`, `lead.anzeigen_anzahl_stand` (#499, in n8n seit 2026-12-24): „Find postings“ liest zusätzlich `Anzahl Anzeigen 30 Tage` und `Anzahl Anzeigen Stand` derselben Anzeige (feste Feldliste). „Build dispatch“ setzt sie nur in die Metadaten, wenn sie gültig sind; sonst `null`. In n8n noch nicht übernommen; die Airtable-Felder sind am 2026-12-24 angelegt. Inbound liest dieselben zwei Felder in „Lookup: find postings“ und „Link: find posting“ und gibt sie in `matches[]`/`lead` weiter.
- `campaign` (#212): Die Nodes „Find campaigns“, „Find guides“, „Find actions“ und „Find calls today“ lesen `Kampagnen`, `Leitfäden`, `Aktionen` und die Anrufe der letzten zwei Tage. „Select calls“ wählt nur Leads mit `Leads.Kampagne`, deren Kampagne heute läuft (Status `Aktiv`, `Test` nur für Testdaten-Leads; `Start` erreicht, `Ende` nicht vorbei, beides in `Config.timezone`; `Rechtsgrundlage` gesetzt) und die einen gültigen Leitfaden haben (Status `Aktiv`, `Test` nur für Testdaten; Einsatz aus `Leads.Strategie`, sonst `standard`; bei mehreren die höchste Version). Die Grenzen sind dieselben wie im Agent; was er ablehnen würde, wird nicht gewählt. `aktionshinweis`: aktive Aktion der Kampagne im Zeitraum, Ebene `portal` (passend zu `Leads.Quelle Portal`) vor `kampagne`, dann `Priorität`. Je Kampagne gelten `Anteil Leitungen %` (Anteil an `max_parallel`, abgerundet, bei einem Anteil über 0 mindestens 1 Leitung) und `Tageslimit Anrufe`. „Create call record“ schreibt `Anrufe.Kampagne`, `Anrufe.Strategie` und `Anrufe.Prompt-Version`.
- Dispatch: `POST <livekit_http_url>/twirp/livekit.AgentDispatchService/CreateDispatch` mit `agent_name` = `Leads.Agent`, Token HS256, 5 Min. gültig, Grant `roomCreate` + `roomAdmin` für genau diesen Raum.
