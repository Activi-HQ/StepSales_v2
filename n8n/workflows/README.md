# n8n-Workflows (n8n.activi.io)

Stand: 2026-12-24 (Agent-Tools, Tagesbericht, Dispatcher, Inbound und drei inaktive Workflows auf `c960d6b`) · Stand je Workflow in der Übersicht (aktiv: Agent-Tools, Alert, Dispatcher, Inbound, Löschfrist Leads, Mail senden, Tagesbericht, TheirStack-Eingang, Zahlung; dazu Fehler-Stopp als Error-Workflow) · Kampagnen-Aufbau ([ADR-0028](../../docs/adr/0028-kampagnen-modell.md)): Abschnitte „Quelltext weiter als n8n“ vom 2026-12-10 und „Grundbestand geladen“, Übernahme in #281 · Entscheidungen: [ADR-0011](../../docs/adr/0011-anrufablauf-und-dispatch-vertrag.md), [ADR-0012](../../docs/adr/0012-n8n-workflows-idempotenz-und-fail-closed.md)

Die Quelltexte in `src/` sind n8n-Workflow-SDK-Code und die versionierte Fassung der Workflows. Sie enthalten keine Credentials. Neu anlegen: Inhalt per n8n-MCP `validate_workflow` → `create_workflow_from_code`, danach die Einstellungen unten setzen und die Credentials zuweisen.

## Stand in n8n: Rückstand auf `main` `c960d6b` (2026-12-24, #281)

Freigabe je Schritt: Adel im Chat, 2026-12-24 („bestätige“). Uhrzeiten in Europe/Sarajevo. Die Abschnitte „Quelltext weiter als n8n“ darunter gelten nur noch für Workflows, die hier nicht stehen.

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Agent-Tools `RxfOpzUAF6C7yyoa`, aktiv | `12cfa752-0c3d-4446-a19f-e108d935d76c` | `26c6f6d2-dbe8-46db-bb71-77d30d888cb6`, veröffentlicht 10:47 Uhr | Code 30/30, Nodes 90/90, Verbindungen 108/108, Gruppen 11/11, Notiz 1/1; 56 Abweichungen ohne Wirkung: Der Editor ergänzt `conditions.options.version: 1` und leeres `options` |
| Tagesbericht `V3McugqZJLzPvk3I`, aktiv | `e27fe487-1db9-4a6b-afab-214ee5bfe12e` | `94cf277c-9f49-4ee2-9674-5b99f7dfef7c`, veröffentlicht 10:52 Uhr | Code 5/5, Nodes 28/28, Verbindungen 28/28, Notiz 1/1; 4 Abweichungen ohne Wirkung wie oben |
| Dispatcher `24V2NkLhWgBrSgWW`, aktiv | `26bf6a30-c51c-4924-a06d-9e8fda0862ed` | `08ff7306-fb26-4026-8d0e-deb8a59356a6`, veröffentlicht 10:53 Uhr | Code 9/9, Nodes 35/35, Verbindungen 34/34, Gruppen 5/5, Notiz 1/1; nur Hinweise (`notes`) an vier Nodes fehlen |
| Inbound `jkSywgFAkTd5nmuJ`, aktiv | `8d1a1596-154b-4fab-a608-38a0ca13995d` | `04cecbe7-c273-4218-a8f4-1cf16ee59ac7`, veröffentlicht 10:53 Uhr | Code 12/12, Nodes 37/37, Verbindungen 41/41, Notiz 1/1; Abweichungen ohne Wirkung wie oben, dazu die vier Gruppen, die es nur in n8n gibt |

**Agent-Tools danach auf `main` `0bb7e87` (#640, „bestätige“ Adel, Chat, 2026-12-24):** veröffentlicht 13:20 Uhr, Version `d090d3d7-df54-4831-b959-0d6518b20470`, Rückweg `26c6f6d2-dbe8-46db-bb71-77d30d888cb6`. Geändert ist nur der Code in „Outcome: decide“ (Zweittermin bleibt nach dem Auflegen stehen), per `update_workflow` mit einer Operation. `compare_export.mjs`: Code 30/30, sonst wie in der Tabelle. Geprüft mit `test_workflow` und erfundenen Daten: `no_answer` mit `Versuche` 0 lässt den Termin stehen, mit `Versuche` 1 wird neu geplant. Nicht geprüft: `validate_workflow` und ein echter Anruf.

**Agent-Tools danach auf `main` `94b8107` (#640, zweiter Fix, „bestätige“ Adel, Chat, 2026-12-24):** veröffentlicht 15:27 Uhr, Version `db7cfbf8-95a7-4f94-a86f-e7e192c14957`, Rückweg `d090d3d7-df54-4831-b959-0d6518b20470`. Geändert ist nur der Code in „Outcome: decide“ (kein neuer Kaltanruf nach Kaufzusage oder Rechnung), per `update_workflow` mit einer Operation. `compare_export.mjs`: Code 30/30, sonst wie in der Tabelle. Geprüft mit `test_workflow` und erfundenen Daten: `no_answer` bei `verbally_closed` schaltet `Wählbar` aus und plant keinen Anruf, bei `reached` wird wie bisher neu geplant. Der Webhook antwortet ohne Secret mit 403. Nicht geprüft: `voicemail`, `payment_pending` und eingehende Anrufe in n8n (dafür gibt es Tests im Repo) und ein echter Anruf.

**„Agent-Tools“, „Dispatcher“ und „Inbound“ danach auf `main` `5287389` (#460, PR #779, „bestätige“ Adel, Chat, 2026-12-24):** veröffentlicht 15:43 Uhr. Übernommen per Import im Editor, danach Standardwerte und Gruppen per `update_workflow` zurückgesetzt. Credentials, Verbindungen und Einstellungen sonst unverändert; der Editor hat neue Node-IDs vergeben.

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Agent-Tools | `db7cfbf8-95a7-4f94-a86f-e7e192c14957` | `08c483fd-f84a-482b-b2b7-72f8a1d46643` | Code 30/30, Nodes 92/92, Verbindungen 110/110, Gruppen 11/11; 58 Abweichungen ohne Wirkung wie oben |
| Dispatcher | `08ff7306-fb26-4026-8d0e-deb8a59356a6` | `1de0ab9f-c4ad-43f4-8cb2-b6f424fa8fcc` | Code 9/9, Nodes 36/36, Verbindungen 35/35, Gruppen 5/5; 4 Abweichungen ohne Wirkung (leeres `options`) |
| Inbound | `04cecbe7-c273-4218-a8f4-1cf16ee59ac7` | `3f8b489a-2240-4db8-83a4-6c84fe626c4e` | Code 12/12, Nodes 38/38, Verbindungen 42/42; ohne Wirkung wie oben, dazu die vier Gruppen nur in n8n |

Geprüft mit `test_workflow` und erfundenen Daten (alle Airtable-Zugriffe, Mails und der Dispatch simuliert): `kanaele_empfehlen` und `kanal_suchen` nennen 5 % (Aktion 5, Deckel 10), `create_offer` lehnt 6 % ab und rechnet bei 5 % 980 → 931, `lookup_caller` liefert `angebot`, der Dispatcher nimmt bei Aktion 20 und Deckel 10 die 10. Der Einkaufspreis steht in keiner dieser Ausgaben an den Agent. Nach dem Veröffentlichen: Webhooks ohne Secret 403, der erste Lauf des Dispatchers nach Zeitplan (15:44 Uhr) ohne Fehler, `dial_enabled` unverändert. Nicht geprüft: ein echter Anruf, `link_inbound_call` und `create_inbound_lead` in n8n (Tests im Repo).

Drei inaktive Workflows, Quelltext von `main` `3d4fa38` (Workflow-Quelltext gleich `c960d6b`), 11:03 bis 11:07 Uhr. Nicht veröffentlicht, nicht aktiviert, kein Lauf:

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Follow-up-Sequenz `SfS9EqXM6nBJsj1v`, inaktiv | `60957f1f-d3cd-4447-b91f-33738bc1c136` | `49c77719-ee78-42f4-b610-79645af960d4` | Code 1/1, Nodes 9/9, Verbindungen 8/8, Gruppen 1/1, Notiz 1/1; nur Hinweise (`notes`) an drei Nodes weichen ab |
| TheirStack-Import `bwVQgIeJ0JszhvjT`, inaktiv | `37e61b07-ce36-447c-9773-53bb424e4197` | `f290e499-bebc-486c-ae28-b47487be4171` | Code 12/12, Nodes 42/42, Verbindungen 48/48, Notiz 1/1, Gruppen 3/4: „Speichern“ lehnt n8n ab (mehr als ein Ausgang, nur Darstellung); sonst ohne Wirkung wie oben |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP`, inaktiv | `97d22963-9193-4846-974b-3a21140f4e03` | `a3c65203-e818-4599-b856-46368de0c565` | Code 16/16, Nodes 54/54, Verbindungen 60/60, Gruppen 8/8, Notiz 1/1; ohne Wirkung wie oben |

Drei weitere Workflows am 2026-12-24 mit `main` `3347932` verglichen und **nicht geändert**: Der Code war schon gleich, es weichen nur Notizen und eine Gruppe ab.

| Workflow | Version in n8n | Vergleich mit `compare_export.mjs` |
| --- | --- | --- |
| Zahlung `w3giwJuK4l2xNV4D`, aktiv | `16cfde6f-54a2-4b19-a54c-4119580a23f5` | Code 24/24, Nodes 70/70, Verbindungen 77/77, Notiz 1/1; nur Hinweise (`notes`) an drei Nodes weichen ab |
| Mail senden `9uPWJkD0fqWwTC2R`, aktiv | `1381dbe6-20e6-4910-b265-76b78b1d10a8` | Code 9/9, Nodes 22/22, Verbindungen 21/21, Gruppen 4/4; der Text der Notiz und Hinweise an drei Nodes weichen ab |
| Leads aus Firmen `sxsIozeOtAoN4TBk`, inaktiv | `337a936c-1998-40ad-92fb-688473f9a1ed` | Code 3/3, Nodes 14/14, Verbindungen 13/13, Notiz 1/1; die Gruppe „Lesen“ gibt es nur in n8n |

- **Bleiben aktiv:** „Dispatcher“, „Agent-Tools“, „Zahlung“ und „Mail senden“ bis zum Go-Live (Entscheidung Adel, Chat, 2026-12-24, #281). Schutz bis dahin: `Config.dial_enabled` und `payment_enabled` = `false`, `test_mode` = `true`.
- **Weg:** Import im Editor, danach `update_workflow` für Standardwerte und Gruppen; bei der Follow-up-Sequenz nur `update_workflow` mit sechs Operationen, beim Dispatcher nur `update_workflow` mit zwei Operationen. Credentials wie vorher; der Editor hat bei Agent-Tools, Tagesbericht und Inbound `binaryMode: separate` in die Einstellungen geschrieben.
- **Geprüft:** Läufe mit erfundenen Daten (`test_workflow`, ohne Airtable, Mail und Telegram): Agent-Tools `report_call_quality` und `kanaele_empfehlen`, Tagesbericht mit offener Frage und Gesprächsqualität, Inbound `lookup_caller` mit Anzahl Anzeigen. Der Webhook von Agent-Tools antwortet ohne Secret mit 403.
- **Nicht geprüft:** ein Lauf der drei inaktiven Workflows, ein echter Anruf, die übrigen Tools und die zwei geänderten Nodes im Dispatcher (`dial_enabled` ist `false`, der Lauf endet vorher). Der Agent dazu ist seit 2026-12-24 deployt, simuliert die Tools aber im Web-Test; `report_call_quality` und offene Fragen kommen erst im Telefonie-Betrieb an.

## In n8n übernommen: Offene Fragen (#611, 2026-12-23)

**In n8n übernommen am 2026-12-24** (Abschnitt „Rückstand auf `main` `c960d6b`“), Airtable-Feld am selben Tag angelegt.

- „Agent-Tools“: `log_call_outcome` nimmt optional `open_questions` (Liste, höchstens 5 Fragen mit insgesamt höchstens 10.000 Zeichen); der Code in „Outcome: decide“ entfernt Links (auch nackte Domains) und Telefonnummern, E-Mail-Adressen bleiben im Klartext; keine Vorab-Kürzung des Rohtexts, keine 300-Zeichen-Grenze. „Outcome: store open questions“ schreibt die Fragen mehrzeilig in `Anrufe.Offene Fragen` (auch beim Sperrwunsch-Upgrade und bei Wiederholung nach gescheitertem Schreiben). Feld leer/weggelassen ändert nichts.
- „Tagesbericht“: liest `Anrufe.Offene Fragen` zusätzlich und nennt neue Fragen aus echten Anrufen im Zeitraum einmal, höchstens 10 (`Offene Fragen (neu im Zeitraum):`), vollständig und ohne 300-Zeichen-Cut, ohne Zuordnung zu Lead oder Anruf; Testanrufe (`Testdaten`) werden nicht genannt.
- Fehlt das Feld, gehen nur die Fragen verloren: „Outcome: store open questions“ und „Find open questions“ sind eigene, tolerante Schritte; Anrufergebnis und Tagesbericht laufen weiter.
- Konzept für Mailanhänge in R2: [ADR-0040](../../docs/adr/0040-mailanhaenge-in-r2.md); nicht umgesetzt, kein Workflow und keine Credential in diesem PR.

## In n8n übernommen: Inbound-Zusage an das Team (#597, 2026-12-24)

**In n8n übernommen am 2026-12-24** (Abschnitt „Rückstand auf `main` `c960d6b`“). „Agent-Tools“ schreibt bei eingehenden Anrufen, in denen die Agentin zusagt, dass sich das Team meldet, einen Eintrag ins Fehler-Log (`Stufe` `error`, `Alert gesendet` und `Erledigt` aus, Lead-Link, keine Personendaten); „Alert“ meldet ihn per Telegram und Mail:

- **Zahlender Kunde** (`Status` `paid`, `onboarding_pending` oder `fulfilled`) mit `material_promised` oder `offer_promised`: `Kurztext` „Zahlender Kunde ruft an · <Lead-ID>“.
- **Kontakt auf der Sperrliste** mit ausdrücklichem Angebot (`material_promised` oder `offer_promised`): `Kurztext` „Kontakt auf der Sperrliste will ausdrücklich ein Angebot · <Lead-ID>“; `DNC` bleibt, `Wählbar` aus, Rückruf und nächster Versuch leer.
- Der Team-Alert läuft unabhängig von den Human-Zweigen (#637): Auch bei `human_requested` oder einer offenen Fehlernotiz werden die Team-Meldung und ggf. die Human-Meldung getrennt ins Fehler-Log geschrieben (`_log` und `_teamLog`, je eigener Airtable-Eintrag).

## In n8n übernommen: Paket-Pfad entfernt (#440, 2026-12-23)

**In n8n übernommen am 2026-12-24** (Abschnitt „Rückstand auf `main` `c960d6b`“), „Follow-up-Sequenz“ inaktiv. Der Agent hatte `get_packages` bereits am 2026-12-22 verloren; jetzt ist der Paket-Pfad auch im n8n-Quelltext entfernt:

| Workflow | Änderung |
| --- | --- |
| Agent-Tools (`src/agent-tools.ts`) | `get_packages` aus `TOOLS` und Router entfernt; Nodes „List active packages“, „Packages result“, „Offer: find package“, „Follow-up: list packages“, „Offer: find actions“ und „Channels: find actions“ entfernt; `T_PAKETE`, `T_AKTIONEN`, `pkgCap`, `defaultCap`, `pickAktion` entfernt. `create_offer` nimmt nur noch `kanal_ids` (1–3) und lehnt `package_id` mit `package_not_supported` ab; Angebote schreiben nur `Kanäle`/`Positionen`. „Follow-up: prepare“ verlangt `Positionen` (`offer_positions_missing` bei Altangeboten ohne Positionen). |
| Follow-up-Sequenz (`src/follow-up-sequenz.ts`) | Node „List packages“ und Paket-Fallback in `offerName` entfernt; `{{paket}}` kommt nur noch aus `Angebote.Positionen`. `Angebote.Aktion` wird weiter für Altangebote geprüft. |
| übrige Workflows | unverändert |

- Die Tabelle `Pakete` bleibt vorerst als Altbestand in Airtable; **kein Workflow liest sie mehr**, auch nicht in n8n. Löschen braucht ein ausdrückliches „bestätige“ des Owners.
- Die frühere Mail-Variable `paketuebersicht` wird nicht mehr verwendet; `material` nutzt Kanäle aus `kanal_ids` (#627).
- Tests: `agent/tests/test_n8n_workflows.py`, `test_n8n_aktionen.py`, `test_n8n_follow_up_paket.py`, `test_mail_vorlagen.py`, `test_airtable_calls.py`; `docs/runbooks/airtable-api-verbrauch.md` neu erzeugt.
## In n8n übernommen: Kurzbrief (#499, 2026-12-23)

**In n8n übernommen am 2026-12-24** (Abschnitt „Rückstand auf `main` `c960d6b`“); „TheirStack-Import“ und „Lead-Quellen (TheirStack)“ sind inaktiv, deshalb kommen noch keine Zahlen an. Die zwei Airtable-Felder sind am 2026-12-24 angelegt. Die Agentin
bekommt vor dem Anruf das Alter der Anzeige in Tagen (im Agent-Code aus `Leads.Anzeigen-Datum`
gerechnet, `Europe/Berlin`, Stichtag = Tag des Anrufs) und die Anzahl aller Anzeigen der Firma bei
TheirStack in den letzten 30 Tagen mit Stand-Datum des Abrufs.

| Workflow | Änderung |
| --- | --- |
| TheirStack-Import | „Aufbereiten“ nimmt `company_object.num_jobs_last_30_days` (`extra.posting_count_30d`) und den Abruftag in `Europe/Berlin`; „Anzeigen vorbereiten“ schreibt `Stellenanzeigen.Anzahl Anzeigen 30 Tage` und `Anzahl Anzeigen Stand`, nur bei gültiger ganzer Zahl ab 0 und vorhandenem Datum. Fehlt der Wert oder ist er ungültig, bleiben beide Felder leer; die Anzeige wird trotzdem gespeichert |
| Lead-Quellen (TheirStack) | dieselben zwei Felder, gleicher Code in „Anzeigen vorbereiten“ (Test hält beide gleich) |
| Lead-Quellen (Apify) | unverändert; Apify-Anzeigen haben die zwei Felder nicht, bleiben also leer |
| Dispatcher | „Find postings“ liest die zwei Felder an der verknüpften Anzeige mit fester Feldliste; „Build dispatch“ setzt `lead.anzeigen_anzahl_30_tage` und `lead.anzeigen_anzahl_stand` gültig in die Metadaten, sonst `null` |
| Inbound | „Lookup: find postings“ und „Link: find posting“ lesen die zwei Felder; `matches[]`/`lead` tragen `anzeigen_anzahl_30_tage` und `anzeigen_anzahl_stand`, ungültig/leer → `null` |

- **Agent:** `call_context.py` prüft die zwei Werte (ganze Zahl ab 0, `YYYY-MM-DD`), verwirft
  Ungültiges mit Warnung und bricht nie ab. `CallContext.ad_age_days` rechnet das Alter in
  `Europe/Berlin` aus `anzeigen_datum`. `inbound.for_model` nimmt die zwei Werte aus den
  Tool-Ergebnissen heraus.
- **Prompt:** unverändert. Ob und wie die Agentin Alter und Anzahl nennt, ist Owner-Entscheidung
  (Denis, Prompting, `docs/testing/CHANGE-RULES.md`); bis dahin baut `prompts.lead_block` keine
  Zeile und `prompts.py` ist unverändert.
- **Reihenfolge:** erst Felder in `Stellenanzeigen` anlegen („bestätige“), dann Agent und
  Dispatcher/Inbound übernehmen, zuletzt TheirStack-Import schreiben lassen. Bestehende Anzeigen
  bleiben leer, bis sie erneut importiert werden.
- Tests: `agent/tests/test_kurzbrief.py`, `test_n8n_anzeige.py`, `test_theirstack_webhook.py`,
  `test_lead_quellen_theirstack.py`, `test_lead_quellen.py`, `test_n8n_loeschfrist.py`.

## In n8n übernommen: Fehler der Agentin (#697, 2026-12-23)

„Agent-Tools“, neuer Zweig zwischen „Request valid?“ und „Load config“:

| Node | Aufgabe |
| --- | --- |
| Error report? (IF) | `tool` = `report_error` → neuer Zweig, alles andere weiter nach „Load config“ wie bisher |
| Error report: entry (Code) | Zeile fürs `Fehler-Log`: `Kurztext` = `Fehler der Agentin · <Call-ID> · <seq>`, Stufe `error`, Quelle `agent`, höchstens 10 Meldungen |
| Error report: store (Airtable) | Upsert über `Kurztext`, `onError: continueRegularOutput` |
| Respond error report | `{"ok": true, "data": {"stored": …}}` |

Geändert außerdem „Validate request“ (neues Tool, bei ihm darf `lead_id` leer sein). **In n8n übernommen am 2026-12-23, 04:38 Uhr** (Freigabe Denis, Chat, 2026-12-23): `update_workflow` mit 12 Operationen — neuer Code in „Validate request“, vier neue Nodes („Error report?“, „Error report: entry“, „Error report: store“ mit `onError: continueRegularOutput` und `retryOnFail`, „Respond error report“) und der Umbau „Request valid?“ → „Error report?“ → (`report_error`: entry → store → respond | sonst: „Load config“). **Version vorher** `ffe82616-e681-4244-a2d7-ddfab96d0e5b` (Rückweg), **nachher** `12cfa752-0c3d-4446-a19f-e108d935d76c`. Bleibt **inaktiv**, nicht veröffentlicht, nicht ausgeführt. Vergleich mit `compare_export.mjs` gegen `main` `8153708`: Nodes 81/81, Verbindungen 100/100, Notizen 1/1, Gruppen 11/11; dieselben Abweichungen wie vorher und keine neue (die fünf bekannten Code-Nodes „Packages result“, „Qualify: compute“, „Payment link: check“, „Channels: options“, „Billing address: compute“ — laut Dokumentation ohne Wirkung — und der fehlende Hinweis an „List active channels“). Aufbau am 2026-12-22 lokal mit `@n8n/workflow-sdk` geprüft (gültig, Verbindungen gelesen).

**Testaufruf am 2026-12-23, 04:42 Uhr** (Freigabe Denis, Chat): `execute_workflow` (manuell) mit Testdaten — `tool` = `report_error`, `lead_id` = leer, `args.test` = `true`. Execution `214255`, Status `success`: „Validate request“ gültig, „Error report?“ nahm den neuen Zweig, „Error report: entry“ bildete `Kurztext` = „Fehler der Agentin · call-TEST-0001 · 1“, „Error report: store“ schrieb in den `Fehler-Log` (in Airtable gelesen: `Stufe` = `error`, `Quelle` = `agent`, `Testdaten` = true).

**Aktivieren ist blockiert:** „Agent-Tools“ verweist auf „Mail senden“ (`9uPWJkD0fqWwTC2R`), „Dispatcher“ (`24V2NkLhWgBrSgWW`) und „Zahlung“ (`w3giwJuK4l2xNV4D`), die nicht veröffentlicht sind; ein `publish_workflow` scheitert an genau diesen Verweisen und ändert nichts. Das ist so vorgesehen: **„Agent-Tools“ bleibt bis zum Pilot inaktiv** (#697; überholt: inzwischen aktiv, siehe oberster Abschnitt), und die Agents laufen im Web-Test, der nichts an n8n sendet. Aktivieren gehört damit zum Go-Live (Web-Test aus, Kette veröffentlichen), mit eigenem „bestätige“.

## In n8n übernommen: Gesprächsqualität (#313, 2026-12-23)

**In n8n übernommen am 2026-12-24** (Abschnitt „Rückstand auf `main` `c960d6b`“) und veröffentlicht; mit einem echten Anruf noch nicht geprüft. Änderungen in zwei Workflows:

**„Agent-Tools“ (`src/agent-tools.ts`):** neues internes Tool `report_call_quality` (kein Modell-Tool), Zweig zwischen „Request valid?“ und „Load config“. Vertrag: [`docs/contracts/tools-webhook.md`](../../docs/contracts/tools-webhook.md), Abschnitt „Gesprächsqualität“.

| Node | Aufgabe |
| --- | --- |
| Quality report? (IF) | `tool` = `report_call_quality` → eigener Zweig, alles andere weiter wie bisher |
| Quality: prepare (Code) | prüft die Zahlen (ganze Zahl ≥ 0) und die Session-ID (`RM_…`); ohne Messwert bleiben Median/Max leer; bei ungültigen Argumenten 400 `bad_request` |
| Quality valid? / Respond quality bad | 200-Antwort mit den Feldern oder 400 |
| Quality: find call (Airtable) | sucht den Anruf über `Call-ID`, `onError: continueRegularOutput` |
| Check quality call lead → Quality: lead matches? / Quality: payload / Quality: call found? | dieselbe zentrale Anruf↔Lead-Prüfung (#523) wie „Check call lead“, auch für `report_call_quality`: eine nicht-leere fremde `lead_id` geht mit `call_lead_mismatch` zu „Respond quality mismatch“, ohne zu schreiben; ohne `lead_id` bleibt der Bericht bei zugeordnetem Anruf erhalten. Sonst baut „Quality: payload“ die Aktualisierung; ohne Anruf `stored: false` |
| Quality: update call (Airtable) | schreibt die acht Felder per ID-Abgleich in `Anrufe`, `onError: continueRegularOutput` (ein Schreibfehler löst nicht den Fehler-Stopp aus); internes `_match` wird per `ignoreFields` nicht mitgeschickt |
| Respond quality / Respond quality missing / Respond quality mismatch | `{"ok": true, "data": {"stored": …}}` bzw. `call_lead_mismatch` |

„Validate request“ führt das Tool in `TOOLS` und erlaubt wie bei `report_error` eine leere `lead_id` (unbekannter Anrufer). Die Felder stehen in [`airtable/schema.md`](../../airtable/schema.md), „Gesprächsqualität je Anruf“; in Airtable am 2026-12-24 angelegt.

**„Tagesbericht“ (`src/tagesbericht.ts`):** Der eigene Node „Find call quality“ liest die Qualitätsfelder. „Build report“ hängt je Rolle (Ausgehend/Eingehend) und Kampagne eine Zeile mit Median (aus den Anruf-Medianen), Maximum, Messwerten, Antworten, Überlappungen, Tool-Fehlern und Tool-Ausfällen an, sobald echte Anrufe des Zeitraums Kennzahlen tragen. Ohne Kennzahlen bleibt der Text wie bisher. Ein Fehler beim Lesen (etwa weil Felder fehlen) hält den Bericht nicht auf; die Qualitätszeilen fehlen dann und der Bericht nennt „Gesprächsqualität: Kennzahlen nicht lesbar.“

**Übernommen am 2026-12-24:** die acht Felder in Airtable, „Agent-Tools“ und „Tagesbericht“ in n8n, beide Agents. Offen: B01-Rauchtest und Abgleich mit Agent Insights an derselben Session-ID (`RM_…`), siehe #495.

## Stand in n8n: „Leads aus Firmen“ auf `main` `5b70810` (2026-12-22, #639)

Freigabe Denis im Chat, 2026-12-22, 22:38 Uhr („bestätige“ zur Übernahme von „Leads aus Firmen“). Übernommen 22:41 Uhr (Europe/Sarajevo). Bleibt inaktiv, nicht veröffentlicht, nicht ausgeführt.

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Leads aus Firmen `sxsIozeOtAoN4TBk`, inaktiv | `9b3b92e9-60c2-4a4f-869d-1db616ee743c` | `337a936c-1998-40ad-92fb-688473f9a1ed` | Code 3/3, Nodes 14/14, Verbindungen 13/13, Notiz 1/1; einzige Abweichung die Gruppe „Lesen“ nur in n8n (wie bisher) |

- **Neu:** `lead-core` `2026-12-22.12` (#647): Die Freigabe eines gewünschten Rückrufs (`inbound_requested`) bleibt bis zum vereinbarten Anruf stehen. „Leads lesen“ liest dafür zusätzlich `Fehlernotiz`.
- **Weg:** einmaliger Hilfs-Workflow `grHycJZop28esXH4` (Lauf 213061, archiviert): Live-Fassung lesen, fünf Codestellen und die Feldliste ändern, Version und Prüfsummen vorher und nachher prüfen, per n8n-API mit `publishIfActive=false` schreiben. Alle anderen Nodes, Verbindungen, Gruppen und Einstellungen sind gleich geblieben.
- **Nicht übernommen:** `lead-core` `2026-12-22.12` in den Lead-Quellen (Apify, TheirStack) und im TheirStack-Import.
- **Nicht geprüft:** ein Lauf mit dem neuen Stand.

## Stand in n8n: „Agent-Tools“ auf `main` `e0247ca` (2026-12-22, #639)

Freigabe Denis im Chat, 2026-12-22, 22:04 Uhr („bestätige“ zur Übernahme von „Agent-Tools“). Übernommen 22:06 Uhr (Europe/Sarajevo) per `update_workflow`. Bleibt inaktiv, nicht veröffentlicht, nicht ausgeführt.

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Agent-Tools `RxfOpzUAF6C7yyoa`, inaktiv | `6bb56414-9e67-40a4-8b5e-c654032ae77f` | `ffe82616-e681-4244-a2d7-ddfab96d0e5b` | Code 21/26, Nodes 77/77, Verbindungen 96/96, Gruppen 11/11; dieselben fünf Code-Nodes ohne Wirkung anders wie im Abschnitt darunter, dazu fehlt der Hinweis an „List active channels“ |

- **Neu:** „Outcome: inbound with campaign?“ und „Outcome: find campaign“ vor „Outcome: decide“ (#647, #705). Alle anderen Nodes, Gruppen und Einstellungen sind gleich geblieben.
- **„Leads aus Firmen“** ist seit 22:41 Uhr nachgezogen (Abschnitt darüber).
- **„Dispatcher“** (`26bf6a30…`, inaktiv): beim Abgleich um 22:07 Uhr Code 9/9 gleich mit `main`.
- **Nicht geprüft:** ein Lauf mit dem neuen Stand.

## Stand in n8n: Rückstand auf `main` `61e8edc` übernommen (2026-12-22, #281)

Auftrag Denis (Sprachchat, 2026-12-22, 20:00 Uhr): alles, was auf `main` ist, live auf Stand bringen. Stand 20:11 Uhr (Europe/Sarajevo). Nichts eingeschaltet, nichts ausgeführt; veröffentlicht nur „Alert“, das schon aktiv war.

| Workflow | Vorher (Rückweg) | Nachher | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- |
| Ergebnisabgleich `1uidBkcPnCccRKnb`, inaktiv | `7caa7823…` | `62abf53d-08ef-4cb3-bdb8-cb25c7fd2a76` | gleich |
| Alert `0ClyhKXnoYzqQi3D`, **aktiv** | `e020d656-d812-450b-b5a9-1029b14b046d` | `b7a749e2-61c9-44c3-83ce-85159c1639e5`, veröffentlicht | gleich |
| Zahlung `w3giwJuK4l2xNV4D`, inaktiv | `48f82416…` | `e3b2663e-7e76-4314-b5e4-558f4403867b` | Code 24/24, Nodes 70/70, Verbindungen 77/77; `notes` an drei Nodes; Credential an „Sign payload“ seit 22:35 Uhr richtig (siehe unten) |
| Nach Zahlung `WTifjEUpn48261mn`, inaktiv | `396dfb9e…` | `020000ab-0115-4193-965c-057f10e087c3` | Code 13/13, Nodes 46/46, Verbindungen 50/50; Rest nur Standardwerte |
| Agent-Tools `RxfOpzUAF6C7yyoa`, inaktiv | `73b514dc-6264-434b-9b58-aecc4a8dd306` | `6bb56414-9e67-40a4-8b5e-c654032ae77f` | Code 21/26, Nodes 75/75, Verbindungen 93/93, Gruppen 11/11; fünf Code-Nodes ohne Wirkung anders (siehe unten) |

Offen:

- **Zahlung, Credential erledigt (2026-12-22, 22:35 Uhr, #232):** Denis hat „StepSales Stripe Webhook Test“ angelegt; „Sign payload“ nutzt sie seit Version `16cfde6f-54a2-4b19-a54c-4119580a23f5` (vorher „StepSales TheirStack Webhook Secret“, von n8n selbst zugeordnet; Rückweg `e3b2663e…`). Weiter inaktiv. **Noch nicht geprüft:** ob das Secret stimmt; das zeigt erst eine echte Test-Zustellung von Stripe ([Runbook](../../docs/runbooks/stripe-test.md)).
- **Agent-Tools:** „Packages result“, „Qualify: compute“, „Payment link: check“, „Channels: options“ und „Billing address: compute“ haben noch den alten gemeinsamen Vorspann. Es fehlen nur Kommentare und drei Hilfsfunktionen, die diese Nodes nicht aufrufen.
- **TheirStack-Import** `bwVQgIeJ0JszhvjT` (inaktiv, `37e61b07…`): `theirstack-core` steht auf dem Stand vor `2026-12-22.2` (#641). Der geänderte Suchfilter wird im Import nicht verwendet.
- **Löschfrist Leads** `uacEgAhxJw4RBGwt` (aktiv): #640, Punkt 9 ist seit 20:33 Uhr live (`f46c8e60-cf13-4b91-9ee2-9f2d2a812fc0`, Rückweg `f324b669-f25d-4a81-a353-0ee86642dc18`; Freigabe Denis im Chat, 20:31 Uhr). Vergleich: Code 5/5, Nodes 18/18, Verbindungen 18/18; nur der Hinweis an „Find leads“ fehlt in n8n (bekannt). Test 212637 mit simulierten Airtable-Nodes und fiktiven Daten. Ein Lauf mit echten Daten steht aus (nächster: 03:15 Uhr, Europe/Berlin).
- **Nicht geprüft:** ein Lauf mit den neuen Ständen.

Bei den übrigen StepSales-Workflows aus `src/` war der Code beim Abgleich (ca. 20:05 Uhr) gleich.

## Stand in n8n: Inbound live, Lead-Workflows auf `main` `69137a6` (2026-12-22, #645)

Freigabe Denis im Chat, 2026-12-22, 17:57 Uhr („setzet alles live“ zu Agent-Deploy, Inbound, `Neuanlauf am`, „Leads aus Firmen“ und Lead-Import). Uhrzeiten Europe/Sarajevo.

| Workflow | Vorher | Nachher | Vergleich mit `compare_export.mjs` gegen `69137a6` |
| --- | --- | --- | --- |
| Inbound `jkSywgFAkTd5nmuJ` | live `98ded52b`, Entwurf `0aaf495a` | **live** `8d1a1596-154b-4fab-a608-38a0ca13995d` (18:14 Uhr) | Code 12/12, Nodes 37/37, Verbindungen 41/41; nur die vier Gruppen fehlen im Quelltext (wie bisher) |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `7fbe99f3` | `9b3b92e9-60c2-4a4f-869d-1db616ee743c`, inaktiv | Code 3/3; nur die Gruppe „Lesen“ (wie bisher) |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | `9b89b446` | `7133c0db-8b61-4d07-ac4a-ebd69af589a6`, inaktiv | Code 5/5; 22 Abweichungen ohne Code (weggelassene Standardwerte, eine Gruppe; wie bisher) |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `f5d17747` | `aac46d10-0c67-407d-b87e-23b393a2ca2f`, inaktiv | gleich |
| TheirStack-Import `bwVQgIeJ0JszhvjT` | `b5afb2de` | `37e61b07-ce36-447c-9773-53bb424e4197`, inaktiv | Code 12/12; 22 Abweichungen ohne Code (Standardwerte, Gruppen; wie bisher) |

- **Weg:** Hilfs-Workflow `DzcCopIXXIqsid7l` (Läufe 212147, 212150, 212154, danach archiviert): Quelltext vom festen Commit, Prüfung von Version und Prüfsumme je Node, Schreiben per n8n-API mit `publishIfActive=false`. Einstellungen, Verbindungen und Gruppen sind unverändert.
- **Inbound vor dem Veröffentlichen getestet** (Lauf 212156, alle Airtable-Nodes simuliert, fiktive Daten): ohne Anruferkennung, mit passender Nummer und Firma → vorhandener Lead statt neuem. Danach: Aufruf ohne Secret → `403`. Rückfall: `98ded52b` wieder veröffentlichen.
- **`Leads.Neuanlauf am`** ist angelegt (`fldomecp9zQwa7lLV`).
- **„Leads aus Firmen“ schreibt nur Test-Leads**, solange `Config.leads_nur_testdaten` nicht `false` ist (#650). Der Schlüssel ist nicht angelegt, `wiederansprache_ab` auch nicht.
- **TheirStack nach #644 (#641):** „Lead-Quellen (TheirStack)“ wurde um 18:22 Uhr erneut übernommen (`97d22963`, Abschnitt „Telefonmuster der TheirStack-Suche“). „TheirStack-Import“ steht weiter auf `69137a6` und damit hinter `main`.
- **Nicht übernommen:** „Agent-Tools“, „Dispatcher“, „Ergebnisabgleich“, „Zahlung“, „Nach Zahlung“. „Löschfrist Leads“ steht seit 19:38 Uhr auf dem Stand mit #629 (Übersicht unten); das war Voraussetzung für die Wiederansprache.
- **Nicht geprüft:** ein Lauf mit echten Daten.

## Stand in n8n: Abgleich am Stack (2026-12-22, nur gelesen, #281)

Live gegen den Quelltext auf `main` `5b0f4d7` geprüft — nur gelesen (`get_workflow_details` + `n8n/workflows/scripts/compare_export.mjs`), nichts geändert, nichts veröffentlicht, nichts ausgeführt:

| Workflow | Stand in n8n | Ergebnis des Vergleichs |
| --- | --- | --- |
| Agent-Tools `RxfOpzUAF6C7yyoa` | `a727c335…`, inaktiv, nicht veröffentlicht | **gleich** (24/24 Code-Nodes, 68/68 Nodes, 84/84 Verbindungen, Notiz 1/1, Gruppen 10/10). Später am selben Tag ersetzt durch `73b514dc…` (Abschnitt „Agent-Tools und Leads aus Firmen übernommen“) |
| Dispatcher `24V2NkLhWgBrSgWW` | `5bdab6b1…`, inaktiv, nicht veröffentlicht | Code **8/8 gleich**, Nodes 31/31, Verbindungen 30/30, Gruppen 5/5; 3 Abweichungen nur `notes` („Find eligible leads“ fehlt in n8n, „Find calls today“ und „Select calls“ weichen ab) |
| Inbound `jkSywgFAkTd5nmuJ` | Entwurf `0aaf495a…`; **live/veröffentlicht weiter `98ded52b…`**, aktiv | Code **12/12 gleich**, Nodes 37/37, Verbindungen 41/41, Notiz 1/1; 4 Abweichungen nur Gruppen (die vier `nodeGroups` fehlen im Quelltext) |
| Tagesbericht `V3McugqZJLzPvk3I` | `d6d43242…` (`activeVersion.sameAsDraft: true`), aktiv, veröffentlicht | **gleich** (5/5 Code-Nodes, 26/26 Nodes, 26/26 Verbindungen, Notiz 1/1, Gruppen 0/0). Später am selben Tag ersetzt durch `e27fe487…` (Abschnitt „Textversion der Kampagne“) |

Was das heißt:

- **Agent-Tools, Dispatcher und Tagesbericht** stehen (im Entwurf bzw. veröffentlicht) auf dem Repo-Code; die Reste sind kosmetisch (`notes`, Gruppen).
- **Inbound ist der einzige offene Live-Schritt:** Der Entwurf `0aaf495a` steht auf dem Repo-Stand, ist aber **nicht veröffentlicht**; live läuft weiter `98ded52b`. Veröffentlichen (`publish_workflow`) braucht ein eigenes „bestätige“ (#281, Punkt 5 im Handover).
- **Korrigiert:** Frühere Abschnitte dieses READMEs sagten, „Dispatcher“ und „Tagesbericht“ liefen noch mit „Find placeholder packages“ (#219). Live haben **beide** den Node „Find offerable channels“ (`Kanäle`, Formel wie im Dashboard, #219/#460) — mit diesem Vergleich bestätigt.

Nicht erneut geprüft am 2026-12-22: die übrigen StepSales-Workflows (Lead-Quellen, Zahlung, Alert, Löschfrist u. a.). Ihr Stand steht in den datierten Abschnitten weiter unten; eine vollständige Runde läuft nach [`docs/runbooks/n8n-abgleich.md`](../../docs/runbooks/n8n-abgleich.md). Historische Abgleich-Tabellen beschreiben weiter ihren damaligen Stand.

## Stand in n8n: Agent-Tools und Leads aus Firmen übernommen (2026-12-22, #438, #501)

Freigaben Denis im Chat: „bestätige“ (15:04 Uhr, Agent-Tools), „ja“ (15:16 Uhr, Leads aus Firmen). Beide Workflows bleiben **inaktiv**, nicht veröffentlicht, nicht ausgeführt.

| Workflow | Vorher | Nachher | Quelltext | Vergleich mit `compare_export.mjs` |
| --- | --- | --- | --- | --- |
| Agent-Tools `RxfOpzUAF6C7yyoa` | `a727c335…` | `73b514dc-6264-434b-9b58-aecc4a8dd306` (15:08 Uhr) | `50b074f` | Nodes 72/72, Verbindungen 90/90, Gruppen 11/11, Notiz 1/1. Neun Abweichungen ohne Wirkung: In acht Code-Nodes unterscheiden sich nur zwei Kommentarzeilen in `PRE`; an „List active channels“ fehlt `notes` |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `943596bb…` | `7fbe99f3-7c3b-4a83-89f6-08ccbe202938` (15:28 Uhr) | `fb07cec` (mit #604) | Code 3/3, Nodes 14/14, Verbindungen 13/13, Notiz 1/1; einzige Abweichung die Gruppe „Lesen“ nur in n8n (wie bisher) |

- **Leads aus Firmen ist seitdem wieder hinter `main`:** #628 (#215) und #632 (#629, #630) sind nicht übernommen. `Config.wiederansprache_ab` ist nicht angelegt.
- **Weg für großen Code (133.059 Zeichen):** Struktur mit `update_workflow`, danach ein einmaliger Hilfs-Workflow in n8n: Quelltext vom festen Commit aus GitHub laden, Version, Zustand und Prüfsumme prüfen, per n8n-API (`PUT /workflows/{id}?publishIfActive=false`, Credential „StepSales n8n API“) schreiben. Löschen und Import im Editor entfallen, Gruppen und Parameter bleiben erhalten. Hilfs-Workflow `5y90eL2tNgtstfbb`, Lauf 211617, archiviert.
- **Nicht geprüft:** ein Lauf mit dem neuen Stand.

## Stand in n8n: Löschfrist aus PR #379 (2026-12-14)

Freigabe Adel im Chat: „Dozvoljavam kreni“. Übernommen aus `main` `a65be96`, Workflow `uacEgAhxJw4RBGwt`: „Find leads“ liest alle Leads ohne Zahlung und zusätzlich die drei Rechnungsadressfelder; „Plan deletion“ gibt Anzeigen auch über früher geleerte Leads frei, ohne diese erneut zu zählen oder zu beschreiben; „Deletion active?“ berücksichtigt `ad_count`.

Version vorher `373f85b7-ea15-415e-9940-eaef14465ba3`, nachher `84958b26-8fbb-4f40-b33c-25755ae3c35e` (2026-12-14, 13:25 MEZ). Zwischenversion `62999050-5077-4a6b-b620-01c0ed8170c4`: Der API-Aufruf für den Node-Hinweis schrieb ihn zunächst unter `parameters.notes`; im zweiten Aufruf entfernt. Der beschreibende Node-Hinweis aus dem Quelltext fehlt deshalb weiterhin in n8n. Keine funktionale Abweichung: Der anschließende Vergleich mit `compare_export.mjs` meldet ausschließlich diesen fehlenden Hinweis, Code 3 von 3 gleich, 12 Funktions-Nodes und 12 Verbindungen gleich, Notiz und Gruppe gleich. Einstellungen und Aktivierungsstand unverändert; inaktiv, unveröffentlicht, nicht ausgeführt. Vor dem Merge 57 lokale Tests und die vollständige CI grün.

Sicherungen der vor und nach dem Schreiben gelesenen Definitionen außerhalb des Repos: `C:/StepSales/reports/n8n-379-2026-12-14/`. Rückfall: die vorherigen Parameter von „Find leads“, „Plan deletion“ und „Deletion active?“ aus `before.json` wiederherstellen; die alte n8n-Version nur verwenden, solange sie verfügbar ist. Kein Probelauf, kein Airtable-Zugriff, keine Aktivierung. Die Proben und Entscheidungen aus dem Abschnitt zu #257 bleiben offen. Historische Abgleich-Tabellen beschreiben ihren damaligen Stand.

## Stand in n8n: Sicherheitskorrekturen aus PR #381 (2026-12-14)

Freigabe von Adel im Chat am 2026-12-14: „Da prenesi u n8n“. Nur drei Sicherheitsänderungen aus `main` `90204cd` übernommen, nicht den gesamten neueren Workflow-Stand. Beide Workflows bleiben inaktiv und unveröffentlicht; kein Lauf, keine Änderungen an Airtable.

| Workflow | Version vorher | Version nachher | Änderung |
| --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` | `6387c8d0-0e8d-450c-8974-7dc517a565c7` | `90b24880-e0fe-483f-ad75-7c801425d49e` | Nur „Gate“: LiveKit-Cloud-Adresse prüfen (N3). Hormon-Schalter aus #360 nicht übernommen. |
| Nach Zahlung `WTifjEUpn48261mn` | `f32ea799-1e56-4b20-a006-fdeb26d16131` | `e0a4236e-99de-483b-b270-f914a4413e49` | „Plan“: Einreichungs-ID statt Token-Anfang im Log; „Build form“: Token mit 16–64 Hex-Zeichen (N6). |

Kontrolle: Definitionen nach dem Speichern erneut gelesen. Exakt diese drei `jsCode`-Werte geändert; alle anderen Node-Eigenschaften, Verbindungen, Einstellungen und der Aktivierungsstand unverändert. „Plan“ und „Build form“ entsprechen dem Quelltext von `90204cd`; „Gate“ ist bewusst nur teilweise nachgezogen. JavaScript-Syntax geprüft; 119 lokale Tests für Workflows, Nach Zahlung und Action-Pins bestanden, mit den drei tatsächlich übertragenen Code-Werten, Luxon und UTF-8. Keine Ausführung in n8n. Bereits vorhandener Hinweis zur fehlenden Gruppierung in „Nach Zahlung“ bleibt offen.

Rückfall: die drei vorherigen Code-Werte aus der lokalen Sicherung außerhalb des Repos wiederherstellen; n8n-Versionen oben, soweit noch verfügbar. Vollständige Definitionen liegen lokal außerhalb des Repos unter `C:/StepSales/reports/n8n-381-2026-12-14/`. Historische Abgleich-Tabellen unten beschreiben ihren jeweiligen Prüftag und werden durch diesen Nachtrag ergänzt. Andere Abweichungen des Dispatchers zu `main` bleiben offen (#281); Dashboard nicht deployt.

## Übersicht

| Workflow | ID | Auslöser | Aufgabe | Einstellungen |
| --- | --- | --- | --- | --- |
| StepSales – Agent-Tools | `RxfOpzUAF6C7yyoa` | Webhook `POST /webhook/stepsales-tools` (Header-Auth) | Alle Agent-Tools ([Vertrag](../../docs/contracts/tools-webhook.md)) | Europe/Berlin, Timeout 30 s, Error-Workflow: Fehler-Stopp* |
| StepSales – Mail senden | `9uPWJkD0fqWwTC2R` | Sub-Workflow | Einziger Mail-Baustein: Vorlage, Platzhalter, Versand über Gmail-API (From `absender_adresse`, Reply-To `reply_to`), Follow-up-Datensatz | nur aufrufbar von Agent-Tools und FU-Sequenz |
| StepSales – Dispatcher | `24V2NkLhWgBrSgWW` | Cron `*/2 8-17 * * 1-5`; im Quelltext zusätzlich Sub-Workflow-Aufruf aus Agent-Tools nach jedem Anrufende (#59) | Leads auswählen, reservieren, A/B, LiveKit `CreateDispatch` | Europe/Berlin, Timeout 90 s, Error-Workflow: Fehler-Stopp* |
| StepSales – Ergebnisabgleich | `1uidBkcPnCccRKnb` | Cron `*/10 8-19 * * 1-5` | Anrufe ohne Ergebnis → `failed`, Lead zur Prüfung sperren; verpasste Zweittermine → `rescheduled` + Lead sperren (mit Gespräch → `done`) | Europe/Berlin, Error-Workflow: Fehler-Stopp* |
| StepSales – Follow-up-Sequenz | `SfS9EqXM6nBJsj1v` | Cron `0 10 * * 1-5` | FU1–FU3 nach versendetem Angebot | Europe/Berlin, Timeout 600 s |
| StepSales – Fehler-Stopp | `uXKc4PcGND3EImxI` | Error Trigger | `Config.dial_enabled = false`, Ursache in `Config.Beschreibung`, Alarm-Mail; live `c778afaa` seit 2026-12-21, 16:48 (#520: drei Versuche, Mail „WÄHLEN NICHT GESTOPPT“, wenn das Schreiben scheitert) | – |
| StepSales – Lead-Quellen (Apify) | `XTKudoj6KRgFuq69` | Manuell | Apify → Quell-Läufe, Firmen, Stellenanzeigen (keine Leads), Quelle `src/lead-quellen.ts` (generiert) | Testmodus < 0,50 $ |
| StepSales – Lead-Quellen (TheirStack) | `sfjTkghxLsk9h4iP` (angelegt 2026-12-10, 15:20 Uhr, **inaktiv**; Aktivieren nur mit eigenem „bestätige“; seit 2026-12-15 auf dem Stand von `main` `b83c234` mit den acht Gruppen aus PR #450, Version `21f3497c` (12:40 Uhr); seit 2026-12-16 auf `main` `84e7494`, Version `24cd0696` (Abschnitt „Lead-Workflows auf `main` `84e7494`“; am 2026-12-17, 09:44 Uhr in n8n nachgelesen: weiter `24cd0696-f701-4b7d-bc4a-38bf847da8ad`, inaktiv, keine aktive Version, der Vergleich vom 2026-12-16 gilt also weiter); seit 2026-12-17, 10:15 Uhr Version `42893106` mit der Credential „StepSales Scraping Secret“ am Webhook-Node und neuer Beschreibung, Webhook getestet (Abschnitt „Scraping-Secret gesetzt“, #465)) | Manuell; seit #217 zusätzlich Webhook `POST /webhook/stepsales-scraping-start` (Header-Auth „StepSales Scraping Secret“) und Cron `5 * * * *` (stündlich, fällig nur in der Stunde `Config.scraping_zeitplan_stunde`) | TheirStack → Quell-Läufe (je Topf), Firmen, Stellenanzeigen mit Datensatz als Anhang (keine Leads), Quelle `src/lead-quellen-theirstack.ts` (generiert) | Hand-Start: Schalter „nur zählen“, Standard an. Webhook und Zeitplan nur mit `scraping_enabled = true`, schreiben nur mit `scraping_schreiben = true`; Kostendeckel je Lauf und Monat aus der Lead-Regel (Abschnitt „Start, Zeitplan und Kostendeckel“). Kein Error-Workflow. Zähllauf und Schreiblauf am 2026-12-10 gelaufen (Abschnitt „Grundbestand geladen“). Seit 2026-12-15 mit #217 in n8n (Abschnitt „Übernahme nach n8n am 2026-12-15“) |
| StepSales – Anzeigentext nachtragen (einmalig) | `voEnN7tYhwFYoCVs` (angelegt 2026-12-06, **inaktiv**; Schreiblauf am 2026-12-07 erledigt, Schalter wieder auf „nur zählen“) | Manuell | Liest gespeicherte Apify-Ergebnisse (kein neuer Actor-Lauf) und füllt leere Felder in Stellenanzeigen und Firmen, Quelltext am 2026-12-23 aus dem Repo gelöscht (#640 Punkt 12), letzter Stand `ca47128`; in n8n archiviert | Standard: nur zählen, schreibt nichts (`NUR_ZAEHLEN = true`) |
| StepSales – Lead-Stichprobe (Apify) | `hDAtJV0zSiA3ru1p` | Manuell | Apify-Stichprobe → Data Table „StepSales Lead-Stichprobe“ (nicht Leads), Quelltext am 2026-12-23 aus dem Repo gelöscht (#640 Punkt 12), letzter Stand `ca47128`; in n8n archiviert | Kostendeckel je Actor |
| StepSales – Import Stichprobe → Leads | `zq90oBsDDCghpxYQ` | Manuell | Stichprobe mit Telefon, ohne Ausschluss → Leads (Wählbar = aus), Dubletten über Telefon/Firmen-Schlüssel, Quelltext am 2026-12-23 aus dem Repo gelöscht (#640 Punkt 12), letzter Stand `ca47128`; in n8n archiviert | max. 200 je Lauf |
| StepSales – Alert | `0ClyhKXnoYzqQi3D` (angelegt 2026-12-02, **aktiv seit 2026-12-03**) | Cron `*/10 * * * *` | Fehler sammeln (Fehler-Log error/critical, Kill-Switch-AUTO-STOP, Gmail-Fehler, Anrufe ohne Ergebnis), fehlende Einträge ins Fehler-Log, eine Nachricht per E-Mail und Telegram (HTML-sicher), danach „Alert gesendet“; Quelle `src/alert.ts` (#64). Kostendeckel des Lead-Abrufs als eigene Meldung: in n8n seit 2026-12-22 (Abschnitt „Quelltext weiter als n8n: Kostendeckel im Alert (#223)“). Hinweise je Kampagne schreibt der Tagesbericht ins Fehler-Log, „Alert“ meldet davon die Einträge mit `error` über den bestehenden Weg | Credentials „StepSales Airtable“, „StepSales Alerts (Telegram)“ (Bot @Verena_StepSales_bot, Gruppe „StepSales Telegram“, `Config.telegram_chat_id`); **Gmail-Credential fehlt** → Mail-Zweig scheitert, Telegram läuft. Getestet 2026-12-02 (Ausführungen 116652, 116657) |
| StepSales – Tagesbericht | `V3McugqZJLzPvk3I` (angelegt 2026-12-03, **aktiv seit 2026-12-03**, Zeitzone Europe/Berlin) | Cron `30 7 * * 1-5` | Kennzahlen des Vortags (montags Fr–So) aus Airtable: Anrufe, Ergebnisse, Ø Gesprächsdauer, Angebote, Zahlungen, Fehler; Testdaten getrennt gezählt; per Telegram (HTML-sicher) und E-Mail. Quelle `src/tagesbericht.ts` (#64). **In n8n seit 2026-12-14 (#223, #233, #224):** Kennzahlen und Hinweise je Kampagne, schreibt neue Hinweise ins Fehler-Log (Abschnitt „Quelltext weiter als n8n: Berichte und Hinweise je Kampagne“), Hinweis „Aktiv ohne Testlauf“, Kosten der Anrufe im Zeitraum und Monatsbudget je Anbieter mit Warnstufen (Abschnitt „Quelltext weiter als n8n: Kosten und Budget (#233)“) | Credentials wie Alert („StepSales Airtable“, „StepSales Alerts (Telegram)“, Gmail fehlt). Getestet 2026-12-03 (Ausführung 120323): Zeitraumformeln gegen Airtable geprüft, Bericht kam in der Telegram-Gruppe an |
| StepSales – Löschfrist Leads | `uacEgAhxJw4RBGwt` (angelegt 2026-12-08; **seit 2026-12-17, 19:13 Uhr aktiv und veröffentlicht**; seit 2026-12-22, 16:14 Uhr Version `97b7ed78` auf Stand `main` `1e114a0` (#288, leert auch `Prüfung Voice Control`; Freigabe Denis im Chat; Rücknahme `84958b26`); seit 2026-12-22, 19:38 Uhr Version `f324b669` auf Stand `f77ef11` (#629, Frist ab `Neuanlauf am`; Freigabe Denis im Chat, 19:37 Uhr; Rücknahme `97b7ed78`; Test 212454 mit simulierten Airtable-Nodes); seit 2026-12-22, 20:33 Uhr Version `f46c8e60` mit #640, Punkt 9 (Freigabe Denis im Chat, 20:31 Uhr; Rücknahme `f324b669`), `Config.loeschung_aktiv` = `true`, Freigabe Denis im Chat, #466; Zeitzone Europe/Berlin) | Cron `15 3 * * *` | Leads ohne Zahlung/Abschluss nach `loeschfrist_nicht_kunde_monate` (Standard 60): Personendaten leeren, Firma bleibt, DNC behält Telefon; ohne `loeschung_aktiv=true` nur Probelauf. Fehler-Log-Zeile je Lauf. Quelle `src/loeschfrist.ts` (ADR-0026). Leert vorher `TheirStack Datensatz` und `Hiring-Team (TheirStack)` der verknüpften Anzeige, ohne deren Inhalt zu lesen (Abschnitt „Löschfrist erfasst die TheirStack-Felder“). Seit 2026-12-22 (#640, Punkt 9): leert mit derselben Frist `Anrufe.Anrufer-Nummer`, `Anrufe.Zusammenfassung` und `Follow-ups.Empfänger`. In n8n seit dem 2026-12-14, 13:25 Uhr, auf dem Stand von `main` `a65be96` (#305, #288 und der Rest aus #257, PR #379; Version `84958b26-8fbb-4f40-b33c-25755ae3c35e`); es fehlt nur der Hinweis am Node „Find leads“ (Abschnitt „Stand in n8n: Löschfrist aus PR #379“, verglichen am 2026-12-14, 14:44 Uhr) | Credential „StepSales Airtable“. Config-Zeilen und Workflow am 2026-12-08 angelegt („bestätige“ Adel): Frist 60, ab `letzter_kontakt`, `loeschung_aktiv=false`. Probelauf (Ausführung 144831): 58 Leads gelesen, 0 fällig, Fehler-Log-Zeile geschrieben. Seit 2026-12-17 Frist `6` (Entscheidung Denis, #466), `loeschung_aktiv` weiter `false`; Probelauf mit Frist 6 (Ausführung 186887): 0 fällig (Abschnitt „Probelauf mit Frist 6 Monate“) |
| StepSales – Vorschlag umsetzen | `jfw9JJvg2hwUOhOq` (angelegt 2026-12-10, **inaktiv**, Zeitzone Europe/Berlin; seit 2026-12-15 auf dem Stand von `main` `11740af`) | Cron `20 8-18 * * 1-5`; manuell | Angenommene Vorschläge aus `Suchbegriff-Vorschläge` in `Lead-Regeln.Suchbegriffe` der einen verknüpften Regel aufnehmen oder streichen, dann `umgesetzt`; offene Vorschläge nach `Verfällt am` → `verfallen`. Ohne `suchbegriffe_automatik_aktiv=true` nur Probelauf. Quelle `src/vorschlag-umsetzen.ts` (#205, ADR-0031; Abschnitt „Vorschlag umsetzen: Quelltext und Stand in n8n“). Der Vermerk vor dem Schreiben der Regel (drei Nodes) ist seit dem 2026-12-15 auch in n8n | Europe/Berlin; Credential „StepSales Airtable“; **kein** Error-Workflow „Fehler-Stopp“ (der würde das Wählen stoppen) |
| StepSales – Nach Zahlung | `WTifjEUpn48261mn` (angelegt 2026-12-03, **inaktiv**, Zeitzone Europe/Berlin) | Cron `*/10 * * * *`; Formular `/form/stepsales-angaben?token=…` | Zahlung `paid` → Einreichung + Lead `onboarding_pending`, Formular-Link per Mail (`post_sale_request`), Erinnerung nach `onboarding_reminder_days` (3), Fehler-Log-Warnung nach `onboarding_warn_days` (7); Formular-Fragen aus der Abfrageliste, Antworten/Dateien in „Einreichungen“, Telegram-Aufgabe ans Team; Status „veröffentlicht“ (von Hand) → Mail `published_confirmation` + Lead `fulfilled`. Quelle `src/nach-zahlung.ts` (#62) | Credentials „StepSales Airtable“, „StepSales Alerts (Telegram)“; in „Mail senden“ als Aufrufer erlaubt (callerIds). Getestet 2026-12-03: Formular + Telegram (120383), Planer (120381, 120388); Mail scheitert noch in „Mail senden“ (Gmail fehlt; Lina-Credential seit 2026-12-08 ersetzt). Platzhalter-Fragen blockieren echte Kunden (#72). Am 2026-12-17 Fehler in „Plan“ behoben (Token aus dem Crypto-Node, Version `396dfb9e`) und Testlauf `paid` → `fulfilled` mit dem Test-Lead bestanden: Mail, Formular, Telegram, Bestätigungsmail (Abschnitt „Nach Zahlung: Token-Fix in n8n, Testlauf“) |
| StepSales – Zahlung | `w3giwJuK4l2xNV4D` (angelegt 2026-12-03, **aktiv und veröffentlicht seit 2026-12-23**, Version `16cfde6f`, in n8n gelesen; Zeitzone Europe/Berlin) | Sub-Workflow „Create invoice“; Webhook `POST /webhook/stepsales-stripe` (Echtheit zweifach: Signatur und Event-Abfrage bei Stripe; seit 2026-12-22 in n8n und im Quelltext, #232); Cron `30 8 * * 1-5` | Stripe-Rechnung mit Zahlungsziel und Bezahlseite, einziger Weg zu `paid`, täglicher Abgleich ([Vertrag](../../docs/contracts/zahlung.md)), Quelle `src/zahlung.ts` | Credentials „StepSales Airtable“, „StepSales Stripe Test“ (Testmodus); keine Server-Variablen nötig; Test: [Runbook](../../docs/runbooks/stripe-test.md). PDF in A4 (#134) seit 2026-12-05 auch in n8n („Invoice: prepare“). Versand durch Stripe (ADR-0024) noch nicht gebaut (#144) |
| StepSales – Inbound | `jkSywgFAkTd5nmuJ` | Webhook `POST /webhook/stepsales-inbound` (Header-Auth, gleiches Secret wie Agent-Tools) | Anrufer zuordnen: `lookup_caller`, `link_inbound_call`, `create_inbound_lead` ([Vertrag](../../docs/contracts/inbound-webhook.md)), Quelle `src/inbound.ts` | **aktiv**, live `3f8b489a` seit 2026-12-24, 15:43 Uhr (#460, erster Abschnitt); alle Airtable-Nodes auf „StepSales Airtable“ (gelesen 2026-12-07); kein Error-Workflow, kein Timeout gesetzt |
| StepSales – LiveKit-Ereignisse | `xuCd3R8o3PcI3Rjp` (angelegt 2026-12-09, **inaktiv**: lässt sich erst veröffentlichen, wenn der Dispatcher veröffentlicht ist) | Webhook `POST /webhook/stepsales-livekit` (LiveKit-Signatur: JWT mit API-Secret + SHA-256 des Rohtexts) | Rückfall bei `room_finished` ohne Ergebnis: Reservierung freigeben, Lead zur Prüfung sperren, Anruf `failed`, Dispatcher starten. Seit #532 (in n8n seit 2026-12-22, Version `2fe39083`): Merkmal `dnc_pending` am Raum → fehlende Sperre nachtragen und Fehler-Log. Quelle `src/livekit-ereignisse.ts` | Credentials „StepSales Airtable“, „StepSales LiveKit“ (dieselbe wie im Dispatcher; bis #335 im Quelltext „StepSales LiveKit (Dispatcher)“); in LiveKit Cloud Webhook-URL eintragen; Dispatcher muss den Aufruf erlauben |
| StepSales – Kampagnen-Import | `K94ERJMdFPOHAITS` (angelegt 2026-12-24, **inaktiv**, bisher nur mit Testdaten gelaufen; #245) | Webhook `POST /webhook/stepsales-kampagnen-import` (Header-Auth, eigenes Secret) | Aufnahme-Datei prüfen und als Entwurf anlegen: Kampagne, Leitfäden, Lead-Regel, Aktionen, Verknüpfungen, die Datei als Anhang, eine Zeile im Fehler-Log ([Vertrag](../../docs/contracts/kampagnen-import.md)), Quelle `src/kampagnen-import.ts` (generiert) | Vorgabe „nur prüfen“; geschrieben wird nur mit `nur_pruefen` = `false`. Kein Error-Workflow. Credentials „StepSales Airtable“, „StepSales Kampagnen-Import Secret“ |
| StepSales – TheirStack-Eingang | `MrQSS8p4vNWGsFVT` (angelegt 2026-12-22, **aktiv und veröffentlicht seit 2026-12-22**, Version `6cb14be7`, in n8n gelesen am 2026-12-25; in TheirStack ist laut #258 noch kein Webhook angelegt) | Webhook `POST /webhook/stepsales-theirstack-2fbee4dad6b4` (ohne Header-Auth; Signatur `X-TheirStack-Signature-256` = HMAC-SHA256 über den Rohtext) | Zustellung von TheirStack (`job.new`, `job.closed`) prüfen, im Puffer ablegen (Data Table „StepSales TheirStack-Puffer“, Dubletten über die Ereignis-`id`), sofort `200`; falsch signiert `403`, Speichern gescheitert `500`. Quelle `src/theirstack-eingang.ts` (Abschnitt „TheirStack-Webhook“) | Credentials „StepSales TheirStack Webhook Secret“ (Typ Crypto), „StepSales Airtable“ (nur Fehler-Log bei falscher Signatur). **Kein** Error-Workflow „Fehler-Stopp“ |
| StepSales – TheirStack-Import | `bwVQgIeJ0JszhvjT` (angelegt 2026-12-22, **inaktiv**, nie veröffentlicht, Version `f290e499`, in n8n gelesen am 2026-12-25; #258) | Cron `7 * * * *` (Sammel-Import); Cron `41 6 * * *` (Überwachung) | Stündlich: offene Ereignisse aus dem Puffer über lead-core nach Quell-Läufe, Firmen, Stellenanzeigen (mit Datensatz); `job.closed` → `Stellenanzeigen.Online` aus; Ereignisse markieren, Zeile im Fehler-Log. Täglich: Guthaben, fehlgeschlagene Zustellungen und Tage ohne Ereignis gegen `Config` (offen, ohne Wert aus) → Fehler-Log `error`. Quelle `src/theirstack-import.ts` (generiert) | Credentials „StepSales Airtable“, „Theirstack“ (`VJI6uGlQq0uL42yl`, nur Guthaben und fehlgeschlagene Zustellungen). **Kein** Error-Workflow „Fehler-Stopp“. Legt keine Leads an |
| StepSales – Transkript ablegen | `7Nx2SoG7xwrSDfip` (angelegt 2026-12-16, **inaktiv**, ein manueller Probelauf am 2026-12-16 hat nach R2 geschrieben, die Probedatei ist gelöscht; Zeitzone Europe/Berlin, Ausführungen werden nicht gespeichert; Aktivieren nur mit eigenem „bestätige“; #483) | Webhook `POST /webhook/stepsales-transkript` (Header-Auth, „StepSales Tools Secret“) | Transkript vom Agent prüfen, Anruf über die Call-ID in Airtable suchen, nur bei `Testdaten` als JSON nach R2 schreiben (`stepsales-transkripte`, `transkripte/v1/<Call-ID>.json`, [Vertrag](../../docs/contracts/transkript-ablage.md)). Quelle `src/transkript-ablegen.ts` | Credentials „StepSales Airtable“, „StepSales Tools Secret“, neu „StepSales R2 Transkripte“ (Typ S3). Ausführungen in n8n nicht speichern. [Runbook](../../docs/runbooks/transkripte.md) |

\* n8n akzeptiert einen Error-Workflow erst, wenn er veröffentlicht ist. Das Verknüpfen ist deshalb Teil der Aktivierung (Schritt 4 unten).

Die Cron-Zeiten begrenzen die Airtable-Aufrufe (Monatskontingent je Plan; seit 2026-12-06 Team-Tarif mit 100.000 Aufrufen je Workspace und Monat, geteilt mit den anderen Bases des Workspace, #150); die tatsächlichen Anrufzeiten steuert `Config.call_window_*` im Gate. Was jeder Lauf an Aufrufen kostet und was das im Monat ergibt, steht in [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md) (#226). Wer einen Airtable-Node oder einen Zeitplan ändert, zieht dort die Zählung nach (`agent/tests/airtable_calls.py`); ein Test erinnert daran.

## Konfiguration

- `config/berufsfilter.json`: Suchbegriffe für den Lead-Pilot, vom Owner freigegeben (2026-11-27) ([ADR-0014](../../docs/adr/0014-lead-pilot-quellen-und-berufsfilter.md)). Erweitert am 2026-12-09 um die erste Welle aus #204 (Bau gewerblich, Zahnmedizin, Instandhaltung und Service, Garten- und Landschaftsbau): 38 statt 22 Begriffe. **In n8n übernommen am 2026-12-09** (Freigabe Adel, „bestätige“): „Quellen planen“ und „Aufbereiten“ in Lead-Quellen (Version `d5b72c49-4718-45b7-a9ee-043bb227a449`, davor `31367237-be53-4428-bae6-12e60cfcffd1`), „Leads berechnen“ in Leads aus Firmen (Version `dc7e8b6a-20da-4ac4-8c9e-f5fd11e3dfd4`, davor `95042984-040a-4351-9f55-12362468b727`). Per Versionsvergleich in n8n geprüft: Code gleich `main` (`c6690a5`), einzige Änderung die Liste `TERMS`. Beide Workflows weiter inaktiv, nichts ausgeführt. Im Testmodus laufen weiter nur die ersten 3 Begriffe. Die Begriffe stehen in beiden Workflows (Suche und Signal `shortage_occupation`). **Geändert am 2026-12-15 (Entscheidung Denis, #204): 46 statt 38 Begriffe**, fünf Gruppen gestrichen (Buchhaltung, Büro und Assistenz, Controlling, Versicherung, Führung im Verkauf), sieben aufgenommen (Produktion, Technik und Planung, Logistik kaufmännisch, Gastronomie/Hotel/Tourismus, Kundenservice, Einzelhandel, IT/Software/Daten); Tabelle in ADR-0014. Die gestrichenen Gruppen stehen in der Datei unter `deaktiviert` und werden vom Generator nicht gelesen. **Nur Quelltext, nicht in n8n:** Die Liste `TERMS` ist in vier generierten Workflows neu („Lead-Quellen (Apify)“, „Leads aus Firmen“, „Lead-Quellen (TheirStack)“, „TheirStack-Import“); in n8n tragen sie weiter die 38 Begriffe vom 2026-12-09. Für den TheirStack-Abruf gilt die Liste der Lead-Regel in Airtable (dort seit dem 2026-12-15 dieselben 46 Begriffe); `TERMS` ist dort nur der Rückfall für eine Regel ohne eigene Begriffe. Übernahme nach n8n nur mit „bestätige“.

## Lead-Quellen (T5)

`src/lead-quellen.ts` – „StepSales – Lead-Quellen (Apify)“, **generiert**: Vorlage `templates/lead-quellen.template.ts`, Generator `python n8n/workflows/scripts/gen_lead_quellen.py` (bettet `src/lib/lead-core.js`, `config/sources.json` und die Suchbegriffe aus `config/berufsfilter.json` ein). Ein Test prüft, dass die generierte Datei aktuell ist.

- Manuell. Je aktiver Quelle ein Apify-Lauf über den Apify-Node „Run actor and get dataset“ (Kostendeckel je Aufruf); StepStone/Indeed je Suchbegriff. Abweichung von ADR-0014 („HTTP Request“): der HTTP-Node mit der Credential „Apify account“ lieferte im Testlauf 2026-11-30 nur 403; der Apify-Node nutzt dieselbe Credential erfolgreich (wie Lead-Stichprobe).
- Schreibt **Quell-Läufe**, **Firmen** (bekannt → Update, neu → Anlegen), **Stellenanzeigen** (Upsert per `Anzeigen-Key`, mit Links). Legt **keine Leads** an, wählt nicht, setzt keine Eligibility.
- **Seit #149 ([ADR-0023](../../docs/adr/0023-anzeigentext-anschrift-und-domain-aus-email.md)), seit 2026-12-06 in n8n übernommen (siehe „Stand in n8n: Lead-Workflows“):** speichert zusätzlich `Stellenanzeigen.Anzeigentext`, `Adresse (Quelle)` und `Straße` sowie `Firmen.Straße`, `Firmenadresse (Quelle)` und `Website-Domain Quelle`. Liefert die Quelle keine Website, wird die Domain aus der E-Mail-Adresse der Anzeige abgeleitet (ohne Freemail-Anbieter); eine abgeleitete Domain dient nie dem Firmen-Abgleich. „Leads aus Firmen“ (`src/leads-aus-firmen.ts`, vom selben Generator erzeugt) setzt `Leads.Anzeige`. Die Felder dafür sind seit 2026-12-06 in Airtable angelegt (`airtable/schema.md`); für die Anzeigen vom 2026-12-01 und 2026-12-04 sind sie seit dem 2026-12-07 nachgetragen (siehe „Anzeigentext nachtragen“).
- Quellen (`config/sources.json`): stellenanzeigen.de an (liefert Telefon/Kontakt), StepStone an (Telefon/Name nur aus dem Anzeigentext, Größe aus `company.employees`), **Indeed aus** (DE-Unterstützung des Actors `misceres/indeed-scraper` nicht belegt).
- **Verknüpfung Anzeige → Firma (#162, seit 2026-12-07 in n8n übernommen):** Hat eine neue Firma keine PLZ und kommt ihr Firmen-Schlüssel in `Firmen` mehrfach vor, verknüpft „Anzeigen vorbereiten“ die Anzeige mit der einen Zeile ohne PLZ. Vorher blieb die Anzeige ohne Firma und die neue Firmen-Zeile ohne Anzeige. Gibt es mehrere gleichnamige Zeilen ohne PLZ, wird weiter nicht verknüpft (kein Raten). Bestand vom 2026-12-04 (7 StepStone-Anzeigen ohne Firma, 6 Firmen-Zeilen ohne Anzeige) **am 2026-12-07 von Hand korrigiert** (Freigabe Adel, „bestätige“): 6 Anzeigen mit der gleichnamigen Firma am selben Ort verknüpft, für „Hilti – Sales Manager Eifel“ eine neue Firmen-Zeile `recnoLmYAFPjywN1u` (Hilti Deutschland AG, Eifel, `zu_gross`) angelegt. Danach 0 Anzeigen ohne Firma, 0 Firmen ohne Anzeige. Drei der Anzeigen entsprechen dem behobenen Fall; bei vier Anzeigen einer Firma gibt es drei gleichnamige Zeilen ohne PLZ (angelegt mit dem älteren lead-core), dort hilft die Regel nicht.
- Grenzen: Apify-Lauf-ID und Kosten werden nicht zurückgegeben → `Provider Run-ID` = eigene Lauf-ID, `Kosten USD` bleibt leer (Kostendeckel ist gesetzt). Bei bekannten **und** neuen Firmen im selben Lauf laufen „Firmen neu lesen“ und die Anzeigen zweimal (Upsert, daher ohne Dubletten).
- **Sperrliste:** `config/sperrliste.json` (Personaldienstleister, Konzerne; Entwurf, Owner ergänzt) wird beim Generieren eingebettet. Nach Änderung: Generator ausführen und Node „Aufbereiten“ in n8n aktualisieren.
- **Testmodus (Standard):** `config/sources.json` → `test_modus.aktiv = true`: nur die ersten 3 Suchbegriffe, stellenanzeigen.de max. 10 Anzeigen / 0,30 $, StepStone 3 je Begriff / 0,10 $ gesamt – zusammen unter 0,50 $. Lauf-IDs enthalten `test-`. Für den Normalbetrieb nach geprüftem Testlauf `aktiv` auf `false` setzen, `python n8n/workflows/scripts/gen_lead_quellen.py` ausführen und den Workflow in n8n aktualisieren. n8n und Repo sind seit 2026-12-07 wieder gleich (siehe „Stand in n8n: Lead-Workflows“, Punkt 1).
- **In n8n angelegt 2026-11-30:** „StepSales – Lead-Quellen (Apify)“ `XTKudoj6KRgFuq69` (Projekt von Denis, inaktiv, nur manueller Trigger, nie ausgeführt). Credentials seit 2026-11-30: alle Airtable-Nodes „StepSales Airtable“ (`4mKooIbYfKHIPPlE`, PAT nur für StepSales), Apify-Node die vorhandene Credential „Apify account“ (Typ `apifyApi`).

## Bibliothek `src/lib/`

- `lead-core.js` (T4, [ADR-0015](../../docs/adr/0015-lead-intelligence-architektur.md)): reine Funktionen für Lead-Adapter – `normalizePosting` (Datenvertrag v1, nur freigegebene Quellen, nur deutsche Anzeigen), `companyKey`, `normPhone`, `normDomain`, `detectLanguage`, `groupCompanies` (Abgleich Domain → Name+PLZ → Telefon nur bei gleichem Namen; gleicher Name ohne passende PLZ oder gleiche Nummer bei anderem Namen → `needs_review`, kein automatisches Zusammenführen; geteilte Domains zählen nie, #518). Wird an den Anfang der jeweiligen Code-Nodes kopiert; Tests: `agent/tests/test_lead_core.py`. T7: `extractSignals` (Signale mit Belegen, `possible_reach_gap` nur als Vermutung, ohne `now` Abbruch) und `scoreLead` (Gewichte laut Datenvertrag §5, Owner D4; nur Priorisierung). T8: `evaluateEligibility` (Pflicht-Gate, Datenvertrag §4: Telefon aus Anzeige, DNC Lead/Firma, früherer Einwand, Ausschlüsse inkl. Textsignale `detectExclusions`, >9 Anzeigen, Größe 10–249 bzw. unbekannt, nur freigegebene Quellen, nur Deutsch, Daten ≤30 Tage, aktiv rekrutierend; Fehler → `blocked`; Firmen-Abgleich `needs_review` → `needs_review`). T10: `routeStrategy` (deterministisch, erste Regel gewinnt: mehrere Portale → `multi_source_v1`, nur Karriereseite → `career_page_v1`, StepStone, Indeed, regional, stellenanzeigen, sonst `default_v1`; IDs = `agent/src/stepsales_agent/strategies.py`, per Test abgeglichen). T5: `mapApifyItem` (Feldzuordnung je Actor, Telefon/Ansprechpartner aus Anzeigentext). #253: `mapTheirStackItem` (TheirStack als Lieferant, siehe „Quelltext weiter als n8n: TheirStack-Adapter“). #279: `contactInText` mit weiteren Formen und `sizeInText` (Mitarbeiterzahl aus dem Anzeigentext, Prüfgrund `size_in_ad_text_above_max`), siehe „Quelltext weiter als n8n: Ansprechpartner und Mitarbeiterzahl“; Tests: `agent/tests/test_lead_text_hints.py`. Seit #320 `trainingAdKind` (Anzeige für Ausbildung, Praktikum, duales Studium, Werkstudenten, Trainees oder Abschlussarbeit, erkannt am Titel; Gründe `only_training_ads` und `training_ad_<gruppe>`), siehe „Quelltext weiter als n8n: Anzeigen für Ausbildung, Praktikum und Studierende“. Verwendet in `src/lead-quellen.ts`; der Dispatcher prüft `Eligibility Status` noch nicht (Änderung braucht Freigabe).
- `theirstack-core.js` (#254, [ADR-0030](../../docs/adr/0030-theirstack-als-lieferant.md)): `theirStackPots` (Lead-Regeln → Töpfe mit Suchfiltern), `theirStackBudget` (Aufteilung und Umlegen der Credits), `theirStackRequests` (Seiten je Abruf), `theirStackTitleExclusions` (Titel-Ausschluss für Ausbildung, Praktikum und ähnliche, abgeleitet aus der Wortliste in `lead-core`, #325) und die festen Grenzen. Reine Funktionen, brauchen `lead-core.js` im selben Code-Node. Eigene Datei: `lead-core.js` ist in Workflows eingebettet, die schon in n8n stehen; eine Änderung dort würde sie vom Repo abweichen lassen. Tests: `agent/tests/test_theirstack_core.py`.
- `kampagnen-import-core.js` (#245, [ADR-0028](../../docs/adr/0028-kampagnen-modell.md)): Prüfer für das Schema der Aufnahme-Datei (`kiSchemaErrors`, nur die Schlüsselwörter, die `docs/kampagnen/kampagne.schema.json` benutzt; ein unbekanntes Schlüsselwort ist ein Fehler), Zusatzprüfungen (`kiExtraErrors`), Abbildung auf Airtable-Zeilen (`kiPlan`), Entscheidung bei vorhandener Kampagne (`kiDecide`), Fortschritt der Schreibkette (`kiProgress`), Protokollzeile und Antwort (`kiLogRow`, `kiResult`). Reine Funktionen ohne `lead-core.js`. Tests: `agent/tests/test_n8n_kampagnen_import.py`.

## Eligibility-Gate im Dispatcher (2026-11-30, Owner-Freigabe)

„Find eligible leads“ und „Verify and reserve“ wählen echte Leads nur noch mit `Leads.Eligibility Status = eligible` ([ADR-0015](../../docs/adr/0015-lead-intelligence-architektur.md)). Leads mit `Testdaten` = an sind ausgenommen (nur interne Nummern). Leer, `blocked` oder `needs_review` = kein Anruf (fail-closed). In n8n als Version „Eligibility gate (ADR-0015)“ gespeichert, Workflow weiter inaktiv.

`src/dispatcher.ts` entspricht seit #57 dem Live-Stand (inkl. `Slot`/`retry_slots`, „Find active calls“ mit `Letzter Versuch`).

## Agent-Tools: Abgleich mit n8n (2026-12-01, #58)

`src/agent-tools.ts` war hinter der in n8n gespeicherten Version (Stand 2026-11-26) zurück. Nachgezogen, ohne n8n zu ändern:

- **„Validate request“:** akzeptiert zusätzlich den Agent-Namen `stepsales-inbound`.
- **„Outcome: decide“:** Wiederwahl nach `no_answer`/`voicemail` über `planRetry` statt fester `retry_hours`. Nächster Versuch am nächsten Anruftag im nächsten Zeitfenster (`Config.retry_slots`, `Leads.Slot`); nach `retry_wave_size` Versuchen (Standard 3) `retry_wave_pause_days` Pause (Standard 7) auf einem noch nicht genutzten Wochentag, danach alle `retry_wave2_gap_days` Anruftage (Standard 2); `Config.sperrtage` und `call_days` werden beachtet. Nach `max_attempts` (Standard jetzt 5 statt 3) wird der Lead mit Fehlernotiz gesperrt. Die Antwort enthält `next_attempt`.

Verglichen wurde über markante Textstellen je Code-Node, nicht Zeichen für Zeichen: außer diesen zwei Nodes wurde keine Abweichung gefunden. Ein vollständiger Export aus n8n steht aus. Diese Regel war der Ausgangspunkt für die neue Regel aus [ADR-0016](../../docs/adr/0016-wiederwahl-bei-nichterreichen.md).

## Wiederwahl bei Nichterreichen (ADR-0016, 2026-12-01, #58)

Seit 2026-12-02 in n8n übernommen (siehe „Stand in n8n“). Die alte Wellen-Regel ist damit auch in n8n ersetzt.

„Outcome: decide“ plant nach `no_answer`/`voicemail` über `Leads.Versuche` (Versuche inklusive des laufenden Anrufs):

| Versuche | Nächster Versuch |
| --- | --- |
| 1, 5, 9 | am selben Tag im zweiten Fenster des Zyklus, frühestens `retry_min_gap_minutes` (90) nach dem ersten; passt das nicht mehr ins Fenster, am nächsten Anruftag |
| 2, 6, 10 | am übernächsten Anruftag (`retry_day_gap_workdays`), erstes Fenster des Zyklus |
| 4, 8 | neuer Zyklus: `retry_cycle_days` (7) Tage nach Tag 1, erstes Fenster des neuen Zyklus |
| 3, 7, 11 | wie 1, 5, 9 |
| 12 | kein weiterer Versuch: `Wählbar` aus, `Slot` leer, Fehlernotiz; `Status` = `inactive`, wenn der Lead noch `new` oder `reached` ist |

Fenster je Zyklus: `retry_cycle_windows`, Standard `0+1,1+2,0+2` (Indizes in `retry_slots`). `call_days` und `sperrtage` werden beachtet. Wirksame Obergrenze: das Minimum aus `Config.max_attempts` und `retry_cycles` × 4. Im Dispatcher ändert sich nur der Standard von `max_attempts` (12 statt 5).

Übernahme nach n8n: erledigt am 2026-12-02, im selben Schritt `Config.max_attempts` in Airtable von 5 auf 12 gesetzt.

## Rückruf absichern (#60, 2026-12-02)

Seit 2026-12-02 in n8n übernommen (siehe „Stand in n8n“); die Workflows sind inaktiv.

- **Agent-Tools, „Outcome: decide“:** `callback_agreed` sperrt den Lead nicht mehr. `callback_iso` darf Zeitpunkt, Tag oder Woche sein; fehlt die Uhrzeit, gilt `Config.callback_default_time` (10:00), fehlt die Angabe, `callback_default_days` (7). Danach wird die Zeit in die Anrufzeiten gelegt. Regeln: [Vertrag](../../docs/contracts/tools-webhook.md#rückruf-log_call_outcome-mit-callback_agreed-60).
- **Ergebnisabgleich, Gruppe „Überfällige Rückrufe“:** Leads mit `Nächster Schritt = callback_agreed`, deren `Rückruf am` mehr als `callback_overdue_minutes` (30) zurückliegt (max. 7 Tage) und die seitdem nicht gewählt wurden → Eintrag im Fehler-Log (`Stufe = error`, Upsert über `Kurztext`, daher einmal je Lead und Rückrufzeit). Den Alert per Mail/Telegram sendet erst der Baustein aus #64.
- Standardwerte 10:00 und 7 Tage sind ein Vorschlag; Bestätigung durch Denis offen (#60).

## Quelltext weiter als n8n: Berichte und Hinweise je Kampagne (#223, 2026-12-10)

**In n8n übernommen und veröffentlicht am 2026-12-14** (Version `1792d65d-7ca4-45d5-9224-c7c2cd0c0103`, Abschnitt „Übernahme Tagesbericht“ unter „Stand in n8n: Abgleich mit dem Quelltext“). „Alert“ ist für #223 **nicht geändert** und brauchte keine Übernahme.

| Workflow | Datei | Stand | Rückfall |
| --- | --- | --- | --- |
| Tagesbericht `V3McugqZJLzPvk3I` | `src/tagesbericht.ts` | geändert | Quelltext von `main` `266ec7b` (letzter Commit an der Datei vor #223, 2026-12-03) nach n8n übernehmen. Laut Abgleich vom 2026-12-10 (Tabelle „Stand in n8n: Abgleich mit dem Quelltext“ unten) ist das in n8n die Version `b53777f2-59fc-4ec4-9387-c7313c507c8e`; ob n8n sie nach der Übernahme noch aufbewahrt, ist nicht sicher („Nachtrag 2026-12-06“ unten), deshalb zählt der Quelltext |
| Alert `0ClyhKXnoYzqQi3D` | `src/alert.ts` | unverändert, letzter Commit an der Datei `6a04bf3` (2026-12-02) | entfällt |

### Quelltext weiter als n8n: Hinweis „Aktiv ohne Testlauf“ (#224)

**In n8n übernommen und veröffentlicht am 2026-12-14** (Version `1792d65d-7ca4-45d5-9224-c7c2cd0c0103`, Abschnitt „Übernahme Tagesbericht“ unter „Stand in n8n: Abgleich mit dem Quelltext“). Zusammen mit dem Stand aus #223 und #233. „Tagesbericht“ (`src/tagesbericht.ts`) bekommt einen Lese-Node und einen sechsten Hinweis je Kampagne. Regeln dazu: [`docs/kampagnen/STATUS-REGELN.md`](../../docs/kampagnen/STATUS-REGELN.md).

| Node | Was |
| --- | --- |
| Find test calls | neu, nach „Find offerable channels“ (bis #219 „Find placeholder packages“): `Anrufe` mit `Testdaten`, `Kampagne` und `Prompt-Version`; Felder `Kampagne`, `Strategie`, `Prompt-Version`, `Ergebnis`, `Testdaten`. Nur lesend, `executeOnce`, `alwaysOutputData`, ein Fehler hält den Bericht nicht auf |
| Build report | neuer Hinweis „Aktiv ohne Testlauf“, Stufe `warn` (Vorschlag) |

- **Auslöser:** Eine Kampagne läuft für echte Leads und ist gültig. Zu einem Leitfaden, den echte Leads heute bekämen (je `Einsatz` die höchste aktive Version, `pickGuide`), gibt es keinen Anruf mit `Testdaten`, derselben Kampagne, demselben Einsatz und derselben Version, der ein Gespräch war. Der Dispatcher schreibt beides am Anruf fest („Build dispatch“: `Strategie` = `<Kampagnen-ID>/<Einsatz>`, `Prompt-Version`).
- **Im Fehler-Log** einmal je Kampagne und Leitfaden (`Kurztext`: `Aktiv ohne Testlauf · <Kampagnen-ID> · <Einsatz> <Version>`, ungekürzt); im Bericht je Leitfaden eine Zeile, jeden Werktag, solange es gilt. Nicht über „Alert“.
- **Ruhig bei Fehlern:** Sind die Testanrufe oder die Leitfäden nicht lesbar, entsteht kein Hinweis. In der Fassung in n8n vor der Übernahme gibt es den Node nicht; der Bericht bleibt dort, wie er ist.
- **Grenzen:** Der Hinweis weiß nicht, ob der Testlauf bestanden ist (das bewertet der Coach am Transkript). Er zählt nur ausgehende Testanrufe: „Inbound“ schreibt keine Version an den Anruf. Web-Test und Sprach-Simulation sieht er nicht.
- **Folgen nach der Übernahme:** je Lauf eine Airtable-Anfrage mehr (22 im Monat) und je 100 Testanrufe über die ersten 100 hinaus eine weitere: Der Node liest alle Testanrufe mit Kampagne, ohne Zeitraum. Eingetragen in `agent/tests/airtable_calls.py` (`pt`); die Monatsrechnung nimmt eine Seite an. Kein neues Feld, kein neuer `Config`-Schlüssel.
- **Entschieden (Denis, 2026-12-22):** Stufe `warn`, keine technische Sperre, `Freigegeben am` reicht als Nachweis (`STATUS-REGELN.md`, Abschnitt 6).
- Tests: `agent/tests/test_n8n_tagesbericht_testlauf.py`.

### Quelltext weiter als n8n: Rabatt-Modus (#229, 2026-12-22)

**Im Tagesbericht in n8n seit 2026-12-22 (Version `e27fe487`), im Dispatcher seit 2026-12-22, 18:48 Uhr (Version `20e4b07b`, inaktiv).** Der Wert ist in Airtable nirgends gesetzt. `guideOk` in Dispatcher, Inbound und Tagesbericht nimmt neben `nie_als_einstieg` auch `aktion_darf_genannt_werden` an; jeder andere Wert bleibt ungültig. Kein neues Feld.

- **Reihenfolge:** zuerst den Agent deployen, dann die drei Workflows übernehmen, erst danach den Wert in Airtable setzen. Ein Agent ohne diesen Stand lehnt den Wert ab: Der ausgehende Anruf bricht vor dem Wählen ab, der Rückruf läuft neutral.
- Tests: `test_campaign.py`, `test_n8n_dispatcher_kampagne.py`, `test_n8n_inbound_kampagne.py`, `test_n8n_tagesbericht.py`.

### Quelltext weiter als n8n: Textversion der Kampagne (#224, 2026-12-22)

**Tagesbericht in n8n übernommen und veröffentlicht am 2026-12-22** (Freigabe Denis im Chat, 14:52 Uhr): Version `e27fe487-1db9-4a6b-afab-214ee5bfe12e`, Stand `main` `9c8dc1d`; Code 5/5, Nodes 26/26, Verbindungen 26/26 gleich; abweichend nur die Node-Notizen an „Find campaigns“, „Find actions“ und „Find test calls“ (das Werkzeug ändert keine Notizen). Rückfall: Version `d6d43242-f672-42dc-b88e-3b6acd5696fb`. Erster Lauf: 2026-12-23, 07:30 Uhr. Dispatcher seit 2026-12-22, 18:48 Uhr in n8n (Abschnitt „Lebenszeichen des Dispatchers“). Kein neues Airtable-Feld, kein neuer Node, keine neue Anfrage. Die Kennung rechnet n8n aus dem Wortlaut (`STATUS-REGELN.md`, Abschnitt 6).

| Workflow | Was |
| --- | --- |
| Dispatcher | „Select calls“ gibt `campaign.textversion` mit; „Build dispatch“ schreibt `Anrufe.Prompt-Version` = `<Version des Leitfadens>+<Textversion>`. Feldlisten unverändert |
| Inbound | „Lookup: build“ und „Link: build“ schreiben am Rückruf mit Kampagne `Strategie` und `Prompt-Version`, `Kampagne` nicht (Tageslimit) |
| Tagesbericht | Hinweise „Kampagnentext …“, „Aktionstext …“ und „Rückruf-Text ohne Testlauf“ (`warn`). „Find campaigns“, „Find actions“ und „Find test calls“ lesen dafür vorhandene Felder zusätzlich; „Find test calls“ liest auch Rückrufe |

- **Reihenfolge der Übernahme:** Tagesbericht **vor** oder zusammen mit Dispatcher und Inbound. Die Fassung des Tagesberichts, die heute in n8n läuft, vergleicht `Prompt-Version` als Ganzes und würde wegen des „+“ jeden Leitfaden als ungetestet melden. Bis der Dispatcher folgt, meldet der neue Tagesbericht für laufende Kampagnen „Kampagnentext ohne Testlauf“, weil am Anruf noch keine Textversion steht.
- Der Agent läuft mit und ohne `textversion`; ein Deploy ist dafür nicht nötig.
- Tests: `test_n8n_dispatcher_kampagne.py`, `test_n8n_inbound_kampagne.py`, `test_n8n_tagesbericht_testlauf.py`.

### Quelltext weiter als n8n: Kosten und Budget (#233)

**In n8n übernommen und veröffentlicht am 2026-12-14** (Version `1792d65d-7ca4-45d5-9224-c7c2cd0c0103`, Abschnitt „Übernahme Tagesbericht“ unter „Stand in n8n: Abgleich mit dem Quelltext“). Zusammen mit dem Stand aus #223. Neue Nodes in „Tagesbericht“ (`src/tagesbericht.ts`), alle nur lesend, `executeOnce`, `alwaysOutputData`, Fehler halten den Bericht nicht auf:

| Node | Was |
| --- | --- |
| Budget window | Code: Monat des letzten Berichtstags (Europe/Berlin), vom Monatsersten bis zum Ende des Zeitraums |
| Find month calls | Anrufe des Monats, nur `Start` und `Dauer Sek` (alle Daten, auch Testdaten) |
| Find month runs | Quell-Läufe des Monats, nur `Provider`, `Gestartet`, `Kosten USD`, `Credits verbraucht` |
| Find month payments | bezahlte Zahlungen des Monats (`Bezahlt am`), nur `Betrag erhalten`, `Bezahlt am` |

„Build report“ rechnet daraus die Kosten der Anrufe im Zeitraum und den Monatsverbrauch je Anbieter und nennt ab 60 % (🟡), 85 % (🟠) und 100 % (🔴) des Budgets eine Zeile. Preise und Budgets kommen aus `Config` (`kosten_*`, `budget_*`, `budget_warnstufen_prozent`), alle in Airtable **nicht** angelegt und ohne Wert (#73, Punkt 8): Bis Denis sie einträgt, bleibt der Bericht wie bisher. Kosten: drei Anfragen mehr je Lauf, bei vielen Anrufen eine weitere je 100 Anrufe des Monats (`docs/runbooks/airtable-api-verbrauch.md`). Quelle jeder Zahl: [`docs/runbooks/kosten-und-budget.md`](../../docs/runbooks/kosten-und-budget.md).

**Warum im Tagesbericht und nicht in „Alert“:** „Alert“ läuft 144-mal am Tag, 4.320-mal im Monat. Jeder zusätzliche Lese-Node dort kostet 4.320 Anfragen im Monat; die fünf neuen wären 21.600 und mehr (heute braucht „Alert“ 17.280). Im Tagesbericht laufen sie einmal je Werktag: 5 × 22 = 110 Anfragen im Monat (mit der Abfrage der Platzhalter-Pakete aus dem Folge-PR 6 × 22 = 132). Der Preis: Ein Hinweis kommt erst mit dem nächsten Bericht (Mo–Fr 07:30), nicht innerhalb von 10 Minuten. Gewählt wird nur Mo–Fr; am Wochenende geht dadurch nichts verloren.

| Node | Änderung im Quelltext |
| --- | --- |
| Find calls, Find offers | lesen zusätzlich `Kampagne` |
| Find payments | liest zusätzlich `Angebot` |
| Find errors | Formel um `{Workflow}='StepSales – Tagesbericht'` ergänzt, liest zusätzlich `Kurztext`: So findet der Bericht seine früheren Hinweise wieder, auch erledigte. Die Zahlen in der Zeile „Fehler“ rechnet der Code unverändert |
| Paid offer filter (Code), Find paid offers | neu: die Angebote der Zahlungen im Zeitraum, nur das Feld `Kampagne`. `Zahlungen` hat kein Feld für die Kampagne; sie kommt vom Angebot (wie im Dashboard). Ohne Zahlung sucht der Node nach `none`. Höchstens 100 Angebote je Bericht (Länge der Formel); gibt es mehr, nennt der Bericht die Zahl der Zahlungen, die deshalb bei den Kampagnen fehlen. Die Summe oben bleibt vollständig |
| Find offerable channels | #219 (ersetzt „Find placeholder packages“ aus dem Folge-PR zu #223): kein anbietbarer Kanal ist der dritte Grund für den Testbetrieb. Parameter wörtlich wie im Dispatcher, dazu `onError: continueRegularOutput` |
| Find campaigns, Find guides, Find actions, Find dialable leads | neu: alle Kampagnen (mit `Ziel` und `Produkt`, nur für die Gültigkeitsprüfung `campaignOk`; ihr Inhalt steht nie im Bericht oder im Fehler-Log); Leitfäden wie im Dispatcher; aktive Aktionen; Leads, die der Dispatcher grundsätzlich wählen dürfte (seine Formel aus „Find eligible leads“ ohne die drei Bedingungen, die vom Zeitpunkt abhängen). Feste Feldlisten ohne Personendaten, siehe `airtable/schema.md`, „Tagesbericht und Hinweise je Kampagne“ |
| Build report | Abschnitt „Kampagnen“ mit Zustand, wählbaren Leads und Zahlen des Zeitraums; Abschnitt „Hinweise“; gibt neue Fehler-Log-Einträge als `log_entries` aus |
| Campaign notice payload, New campaign notices?, Write campaign notices | neu: Upsert ins Fehler-Log über `Kurztext`, nur wenn ein Hinweis neu ist. Der Bericht geht in beiden Zweigen raus |

Alle fünf neuen Lese-Nodes und der Schreib-Node haben `onError: continueRegularOutput`: Scheitert einer, geht der Bericht trotzdem raus.

**Bericht.** Die bisherigen Zeilen bleiben Wort für Wort gleich. Danach kommt, nur wenn es etwas zu zeigen gibt:

```
Kampagnen (Zahlen für 09.12.2026, Zustand von heute):
• TEST Kampagne Eins (TEST_K1): läuft · Ende 31.12.2026 · wählbare Leads 40 (+2 Test)
  Anrufe 12 (+1 Test) · Gespräche 3 · Angebote 1 · 1.490,00 € netto · Zahlungen 0
Hinweise:
🟡 Kampagne endet bald: TEST Kampagne Eins endet am 15.12.2026 (in 5 Tagen).
```

- Gezeigt werden Kampagnen, die heute laufen (auch nur für Testdaten), und Kampagnen mit Anrufen, Angeboten oder Zahlungen im Zeitraum. Reihenfolge: `Priorität`, dann `Kampagnen-ID`. Höchstens 10 Kampagnen und 15 Hinweise.
- „läuft“ rechnet der Bericht mit dem Code des Dispatchers (`running`, `campaignOk`, `pickGuide`): Eine Kampagne gilt nur als laufend, wenn auch ihre eigenen Angaben gültig sind (`Kampagnen-ID`, `Kampagne`, `Produkt`, `Ziel`), sonst steht dort „läuft nicht (Angaben der Kampagne ungültig)“ und keine Zahl wählbarer Leads. Der Block ist eine wörtliche Kopie aus `dispatcher.ts`, `test_n8n_tagesbericht.py` schlägt fehl, wenn beide auseinanderlaufen. Datumswerte liest er mit `day` aus `follow-up-sequenz.ts` (ebenfalls wörtlich, per Test abgesichert). „Heute“ zählt in `Config.timezone`.
- **Testbetrieb:** Im Testbetrieb wählt der Dispatcher nur Test-Leads (`testOnly` im „Gate“, gespiegelt in `dashboard/src/summary.ts`). Der Bericht prüft dieselben drei Gründe: `Config.test_mode` ist nicht `false`, kein Kanal ist anbietbar (Node „Find offerable channels“, #219, dieselbe Abfrage wie im Dispatcher und im Dashboard: Tabelle `Kanäle`, Formel `AND({Aktiv}, {Einkauf netto} > 0, {Listenpreis SC} > 0, {Verkaufspreis netto} >= {Einkauf netto})`, höchstens ein Datensatz, nur `Kanal`; ein Test schlägt fehl, wenn die Abfragen auseinanderlaufen), oder `Config.anzeigenummer` fehlt. Dann steht im Block die Zeile „Testbetrieb: gewählt werden nur Test-Leads. Grund: …“, und je Kampagne heißt es „wählbare Test-Leads N · echte Leads M (im Testbetrieb nicht gewählt)“ statt „wählbare Leads M (+N Test)“. Lassen sich die Kanäle nicht lesen und ist kein anderer Grund bekannt, behauptet der Bericht nicht „kein Testbetrieb“, sondern schreibt: „Testbetrieb unklar: Die Kanäle waren nicht lesbar. …“, und hinter wählbaren echten Leads steht „(echte nur, wenn ein Kanal anbietbar ist)“. Der Hinweis „Kampagne ohne wählbare Leads“ hängt auch im Testbetrieb nur am Bestand echter Leads: Der Testbetrieb löst ihn nicht aus und unterdrückt ihn nicht. **Stand in n8n (2026-12-22 live geprüft):** Dispatcher und Tagesbericht haben den Node „Find offerable channels“ (#219). Die frühere Angabe, beide liefen noch mit „Find placeholder packages“, ist überholt (siehe „Stand in n8n: Abgleich am Stack“ oben). Die drei Platzhalter-Pakete sind seit 2026-12-15 in Airtable ausgeschaltet (`Aktiv` aus), sodass die alte Abfrage bis dahin keinen Testbetrieb mehr auslöst.
- Ohne Kampagnen-Daten ändert sich nichts: keine Kampagne, nur Kampagnen im Status `Entwurf`, `Pausiert` oder `Beendet` ohne Zahlen im Zeitraum, oder die Fassung in n8n ohne die neuen Nodes ergeben denselben Bericht wie vor #223 (Test mit dem Wortlaut von `main`).

**Hinweise** gibt es nur für Kampagnen, die heute für echte Leads laufen (Status `Aktiv`, `Start` erreicht, `Ende` nicht vorbei, `Rechtsgrundlage` gesetzt):

| Hinweis | Auslöser | Stufe im Fehler-Log (Vorschlag) |
| --- | --- | --- |
| Kampagne endet bald | `Ende` in höchstens `Config.kampagne_ende_warn_tage` Tagen (Vorgabe 7, der letzte Tag zählt mit) | `warn` |
| Aktion läuft aus | aktive, begonnene Aktion der Kampagne, `Gültig bis` in höchstens `Config.aktion_ende_warn_tage` Tagen (Vorgabe 7) | `warn` |
| Kampagne ohne wählbare Leads | kein echter Lead der Kampagne ist wählbar; Testdaten-Leads zählen nicht, `Versuche` unter `Config.max_attempts` wie im „Gate“ | `warn` |
| Leitfaden fehlt | kein gültiger Leitfaden im Status `Aktiv`, oder wählbare Leads ohne Leitfaden (zum Beispiel nur ein Leitfaden für Indeed, keiner für `standard`) | `error` |
| Kampagne ungültig | eine Pflichtangabe der Kampagne fehlt oder ist ungültig (`campaignOk` des Dispatchers: `Kampagnen-ID`, `Kampagne`, `Produkt`, `Ziel`); der Dispatcher wählt dann keinen ihrer Leads. Die Meldung nennt, welche Angabe, nie ihren Inhalt. Für diese Kampagne gibt es dann keine Hinweise zu Leitfaden und Leads | `error` |

- **Im Bericht** steht jeder Hinweis an jedem Werktag, solange er gilt.
- **Im Fehler-Log** steht jeder Hinweis einmal. Schlüssel (`Kurztext`) und Regeln: `airtable/schema.md`, „Tagesbericht und Hinweise je Kampagne“. Kurz: Ein Schlüssel, der schon im Fehler-Log steht, wird nicht noch einmal geschrieben. „Kampagne ohne wählbare Leads“, „Leitfaden fehlt“ und „Kampagne ungültig“ tragen den Tag, an dem sie auffielen; solange der Eintrag offen ist, entsteht kein neuer. Fällt der Anlass weg, bleibt der Eintrag stehen, bis jemand `Erledigt` setzt, wie bei jedem Eintrag im Fehler-Log.
- **Über „Alert“** geht nur `error`, also „Leitfaden fehlt“ und „Kampagne ungültig“: einmal, im nächsten Lauf nach dem Bericht, über den bestehenden Weg (`Alert gesendet`). Die drei Hinweise mit `warn` stehen im Tagesbericht (gleiche Telegram-Gruppe, gleiche Mail-Adresse) und im Dashboard.
- **Ruhig bei Fehlern:** Lässt sich eine Tabelle nicht lesen, entfällt nur, was von ihr abhängt; es entsteht kein Hinweis aus fehlenden Daten. Sind die Kampagnen nicht lesbar, steht dafür eine Zeile im Bericht. Ein `Ende` oder `Gültig bis`, das kein Datum ist, erzeugt keinen Hinweis. Höchstens 20 neue Einträge je Lauf.
- **Keine Personendaten:** Bericht und Einträge nennen Kampagne, Kampagnen-ID, Aktion, Datum und Zahlen. Von Leads lädt der Bericht nur `Kampagne`, `Testdaten`, `Versuche` und `Strategie`.

Folgen nach der Übernahme:

- Am 2026-12-10 stehen laut `airtable/schema.md` zwei Kampagnen im Status `Entwurf` in Airtable, keine Aktion, kein Leitfaden. Dann bleibt der Bericht wie bisher, und es entsteht kein Eintrag.
- Je Lauf 11 statt 5 Airtable-Anfragen, im Monat 242 statt 110 (22 Werktage); dazu je 100 wählbare Leads über die ersten 100 hinaus eine Anfrage und je neuem Hinweis eine. Eingetragen in `agent/tests/airtable_calls.py`, Tabellen in [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md). „Alert“: unverändert 4 je Lauf.
- Der Tagesbericht schreibt zum ersten Mal: nur ins `Fehler-Log`, nur neue Hinweise je Kampagne. Die Credential „StepSales Airtable“ schreibt dort schon für „Alert“.
- Der Bericht liest neu die vorhandenen Schlüssel `timezone`, `max_attempts`, `test_mode` und `anzeigenummer` (nur „vorhanden“, die Nummer steht nie im Bericht). Die Schlüssel `kampagne_ende_warn_tage` und `aktion_ende_warn_tage` gibt es in Airtable nicht; es gilt die Vorgabe im Code (je 7). Anlegen ist ein eigener Schritt mit „bestätige“.

Offen (Denis):

1. **Schwellen:** je 7 Tage sind ein Vorschlag. 7 Tage vor dem Ende einer Kampagne ist eine Arbeitswoche Vorlauf. 7 Tage vor dem Ende einer Aktion beginnt die Aktion zu wirken: Ein Angebot gilt höchstens bis zum Ende der Aktion (`Config.angebot_gueltig_tage` = 7), und das dritte Follow-up (Tag 7) entfällt, wenn die Aktion vorher endet.
2. **Stufen:** `error` für „Leitfaden fehlt“ und „Kampagne ungültig“ (es wird nicht gewählt), `warn` für die anderen drei. Sollen auch sie als eigene Nachricht über „Alert“ kommen, wäre `error` die einfachste Lösung; dann zählen sie im Bericht und im Dashboard als offene Fehler, bis jemand `Erledigt` setzt.
3. **„Wählbar“ für den Hinweis:** Gezählt sind echte Leads, die der Dispatcher grundsätzlich wählen dürfte, auch wenn ihr nächster Versuch erst später fällig ist. Testdaten-Leads zählen nicht. Der Testbetrieb löst den Hinweis „Kampagne ohne wählbare Leads“ nicht aus (sonst käme an jedem Testtag einer je Kampagne); der Hinweis hängt nur am Bestand echter Leads, im Testbetrieb wie sonst. Dass echte Leads im Testbetrieb nicht gewählt werden, sagt die Zeile „Testbetrieb“.
4. **Hinweise für Kampagnen im Status `Test`:** nicht gebaut; der Bericht zeigt sie mit Zustand und Zahlen, ohne Hinweise.
5. **Später Hinweis:** höchstens einen Werktag nach dem Ereignis. Öfter prüfen ginge mit einem eigenen Zeitplan, zum Beispiel stündlich in der Anrufzeit: mindestens 5 Anfragen × 9 Läufe × 22 Tage = 990 im Monat, dazu je Lauf `Config` und Fehler-Log.

Hinweise „Scraping-Limit erreicht“ und „Kostendeckel erreicht“ (Umfang von #223): Beim Bau dieses Abschnitts fehlte die Grundlage (#217, #233). Stand 2026-12-14, gelesen im Quelltext von `main`:

- **Kostendeckel im Scraping (#217, nur Quelltext, in n8n nicht übernommen):** Stoppt „Lead-Quellen (TheirStack)“ eine Regel bei Webhook oder Zeitplan, zum Beispiel mit `monatsdeckel_erreicht`, schreibt „Planung melden“ eine Zeile mit Stufe `error` ins `Fehler-Log`, und „Alert“ meldet sie (Abschnitt „Start, Zeitplan und Kostendeckel“). Seit 2026-12-22 im Quelltext als eigene, verständliche Meldung (Abschnitt „Quelltext weiter als n8n: Kostendeckel im Alert (#223)“). Beim Hand-Start steht der Grund nur in der Übersicht des Laufs.
- **Monatsbudget je Anbieter (#233, in n8n seit dem 2026-12-14):** Der Tagesbericht nennt ab 60 %, 85 % und 100 % des Budgets eine Zeile (Abschnitt „Kosten und Budget (#233)“). Ohne `budget_*` in `Config` gibt es keine Zeile; die Schlüssel sind nicht angelegt. Dieser Hinweis steht nur im Bericht: kein Eintrag im `Fehler-Log`, keine eigene Nachricht über „Alert“.
- **Weiter nicht gebaut:** ein eigener Hinweis je Kampagne im Tagesbericht für diese zwei Fälle (mit Schlüssel im `Fehler-Log` wie die übrigen Hinweise je Kampagne) und ein Hinweis, wenn ein Lauf an `Limit Anzeigen je Lauf` endet.

Nicht geprüft: `validate_workflow` in n8n; echte Antworten von Airtable. Annahmen: Verknüpfte Felder kommen als Liste von Datensatz-IDs und leere Felder fehlen im Datensatz (so rechnen die Nodes aus #212 bis #215 und #231). Ein Airtable-Node mit `onError: continueRegularOutput` gibt bei einem Fehler einen Eintrag ohne `id` aus, üblich mit dem Feld `error` (so prüfen es `alert.ts`, „Mark sent payload“, und `lead-quellen-theirstack.ts`). Der Bericht wertet jeden Eintrag ohne `id`, der nicht leer ist, als Lesefehler; am Quelltext des n8n-Nodes ist die Form nicht nachgelesen.

Geprüft: `agent/tests/test_n8n_tagesbericht.py`, `agent/tests/test_n8n_alert.py`, `agent/tests/test_airtable_calls.py`, `agent/tests/test_config_keys.py`.

## Nach Zahlung: Token-Fix in n8n, Testlauf `paid` bis `fulfilled` (2026-12-17, #62)

Freigaben von Adel im Chat, 2026-12-17: Testlauf („imas bestätige za ovo“), Übernahme in n8n („bestätige“). Uhrzeiten in Europe/Sarajevo. Nicht veröffentlicht, nicht aktiviert. Nur Testdaten: Lead `rectoIhHIiRxMltkM` („TEST Beispiel Logistik AG“), Zahlung `recW0EZbHoFPljsPP`.

**Übernahme (11:38 Uhr):** `update_workflow` mit fünf Operationen: „Plan“ ohne Token, Node „Generate token“ neu, Verbindung „New submissions?“ → „Generate token“ → „Create submissions“. Version `396dfb9e-7d9b-4a94-9be4-fb196296d8eb`, vorher `167e3261-…` (Rückweg). Vergleich mit `main` `7a23947`: Code 12 von 12 gleich, Nodes 43/43, Verbindungen 46/46, Notiz 1/1. Das Skript meldet 75 Abweichungen, alle vom Typ „Parameter“ (Standardwerte, die n8n nicht speichert oder ergänzt); dieselben 75 gab es vor der Änderung, keine betrifft „Generate token“. Der neue Code von „Plan“ wurde von derselben Sitzung in den Aufruf geschrieben; der Vergleich der Prüfsumme ist der Beleg.

**Testlauf:**

| Schritt | Ausführung | Ergebnis |
| --- | --- | --- |
| Lauf 1 | `187080`, 11:39 Uhr | Einreichung `recZQfrkXTTl2rBkM` angelegt, Token mit 32 Hex-Zeichen aus „Generate token“, Lead `onboarding_pending` |
| Lauf 2 | `187082` (Mail: `187083`), 11:39 Uhr | Mail `post_sale_request` über Gmail gesendet, Follow-up `recTktzzoGpSrS02O` `sent`, `Eingeladen am` gesetzt. Adel hat den Eingang bestätigt |
| Formular | `187085`, 11:39 bis 11:40 Uhr | sieben Fragen aus der Abfrageliste, mit Testwerten ausgefüllt; `Antworten` gespeichert, Status `eingereicht`; Telegram-Aufgabe „[TEST] Neue Anzeige zur Veröffentlichung“ in die Gruppe gesendet (Nachricht 23) |
| „veröffentlicht“ | von Hand (Adel, in Airtable) | Status der Einreichung `veröffentlicht` |
| Lauf 3 | `187270` (Mail: `187271`), 12:34 Uhr | Mail `published_confirmation` gesendet, Follow-up `recZ78Ref6C1dXA7z` `sent`, `Bestätigt am` gesetzt, Lead `fulfilled`. Adel hat den Eingang bestätigt |

Danach gelesen: Lead `fulfilled`, Workflow inaktiv, keine aktive Version.

**Damit belegt:** der Weg von `paid` bis `fulfilled` (Kriterium 1 von #62); eine abgeschaltete Frage verschwindet ohne Codeänderung aus dem Formular (Kriterium 2, Nachtrag unten); „Generate token“ schreibt das Feld `Token`; „Mail senden“ versendet für diesen Aufrufer über „StepSales Gmail“; die Option `published_confirmation` in `Follow-ups.Stufe` wird angenommen.

**Nicht geprüft:**

- Das Formular wurde über den Test-Aufruf von n8n geöffnet (Start mit dem Token über das MCP-Werkzeug, Seite `/form-waiting/…`), nicht über den Link aus der Mail. Der Link `/form/stepsales-angaben?token=…` funktioniert erst, wenn der Workflow aktiv ist.
- Datei-Upload (Logo): Feld leer gelassen; „Upload file“ lief nicht.
- Erinnerung nach `onboarding_reminder_days` und Warnung nach `onboarding_warn_days`.
- Die Läufe waren von Hand gestartet; der Zeitplan lief nicht.

**Nachtrag 12:54 Uhr, Kriterium 2 von #62 (Änderung der Abfrageliste wirkt ohne Codeänderung):** Freigabe Adel im Chat („Testiraj“). In der Abfrageliste die Frage „Ab wann soll die Stelle besetzt werden?“ (`recB63QBmXfqotpUP`) auf nicht aktiv gesetzt; eine Test-Einreichung von Hand angelegt (`recxxT0r94hRKiNfJ`, Token aus `openssl rand -hex 16`, ohne Zahlung, `Eingeladen am` gesetzt, damit keine Mail entsteht); Formular über den Test-Aufruf gestartet (Ausführung `187336`). Ergebnis: „Build form“ liefert sechs Felder statt sieben, die Frage fehlt, die Nummern rücken nach (`q4` ist das Logo); die Seite zeigt dieselben sechs Felder. Workflow und Quelltext unverändert (Version `396dfb9e-…`). Danach: Frage wieder aktiv (sieben aktive Fragen gelesen), Einreichung auf `abgebrochen`. Das Formular wurde nicht abgeschickt; Ausführung `187336` bleibt im Zustand „waiting“.

Geprüft ist damit nur das Abschalten einer Frage. Nicht geprüft: neue Frage, geänderter Text, Typ, Pflicht, Reihenfolge, Auswahloptionen.

**Testdaten in Airtable, die bleiben:** die Einreichung `recZQfrkXTTl2rBkM`, vier von Hand angelegte Einreichungen `abgebrochen` (drei vor dem Testlauf, eine aus dem Nachtrag), zwei Follow-ups. Am Follow-up `recZ0ycUt53NAdz5W` (Zahlungslink-Mail vom 2026-12-08) wurde `Empfänger` auf die zweite Testadresse von Adel geändert, weil der Planer diese Adresse nimmt; der Datensatz zeigt damit nicht mehr, wohin die Mail damals ging.

## Nach Zahlung: Testlauf abgebrochen, Token aus dem Crypto-Node (2026-12-17, #62)

Freigabe für den Testlauf: Adel im Chat, 2026-12-17 („imas bestätige za ovo“, Schritte 1 bis 5). Uhrzeiten in Europe/Sarajevo. **Stand dieses Abschnitts: vor der Übernahme. Seit 11:38 Uhr läuft in n8n Version `396dfb9e-…` mit der Behebung, der Testlauf ist durch (Abschnitt darüber).**

**Vorher gelesen:** Workflow `WTifjEUpn48261mn` inaktiv, Version `167e3261-…` (geändert 2026-12-16, 16:32 Uhr; stand bisher nicht in dieser Datei). Vergleich mit `main` `3f6c905`: Code 12 von 12 gleich; die übrigen Meldungen des Skripts betreffen Standardwerte von Parametern. Vorlagen `post_sale_request_v1` und `published_confirmation_v1` aktiv, Credential „StepSales Gmail“ vorhanden, Abfrageliste mit 7 Platzhalter-Fragen (#72).

**Vorbereitung in Airtable (etwa 11:13 Uhr):**

- `Follow-ups.Stufe` hat jetzt die Option `published_confirmation`. Angelegt über eine Testzeile mit typecast (`recPxSLhtCfy9KMl3`), die danach gelöscht wurde; die Option danach im Schema gelesen.
- Der Test-Lead `rectoIhHIiRxMltkM` hat vier Zahlungen mit Status `paid` und keine Einreichung. Für drei davon je eine Einreichung von Hand: `recI9XyYT1sSREItu`, `recWSdtEfCtd9nZSo`, `rec51745H4SiyvHZE` (Status `abgebrochen`, `Testdaten` an, ohne Token, mit Notiz). Damit verarbeitet der Planer nur die Zahlung `recW0EZbHoFPljsPP`.

**Lauf 1 (Ausführung `186995`, 11:13 Uhr): Fehler in „Plan“.** `Cannot read properties of undefined (reading 'getRandomValues')`: Im Code-Node von n8n gibt es kein `globalThis.crypto`. Der Planer bricht ab, sobald eine bezahlte Zahlung ohne Einreichung vorliegt, also bei jeder neuen Zahlung. Nichts geschrieben: keine Einreichung mit Status `offen`, Lead weiter `paid`, keine Mail. Die Läufe vom 2026-12-03 sind in n8n nicht mehr vorhanden; ob das Token dort noch entstand, ist nicht nachprüfbar.

**Behebung im Quelltext:** „Plan“ legt die Einreichung ohne Token an; ein neuer Node „Generate token“ (`n8n-nodes-base.crypto`, `generate`, `hex`, Länge 32, Feld `Token`) setzt es zwischen „New submissions?“ und „Create submissions“. 43 Nodes statt 42. Das Format bleibt 32 Hex-Zeichen, die Prüfung in „Build form“ und im Planer ist unverändert.

**Nicht geprüft:** Der Node „Generate token“ ist in n8n noch nicht gelaufen; ob er das Feld `Token` so schreibt, zeigt erst der nächste Testlauf. Offen aus dem Testlauf: Mail mit Formular-Link, Formular, Telegram-Aufgabe, „veröffentlicht“ → Bestätigungsmail und `fulfilled`. Empfänger der Mail ist laut Planer die Adresse der zuletzt gesendeten Zahlungslink-Mail des Leads, erst danach `Leads.E-Mail`.

## Stand in n8n: Scraping-Secret gesetzt (2026-12-17, #465)

Freigabe von Adel im Chat (2026-12-17, „bestätige“) für die Credential am Node und die Beschreibung. Nicht veröffentlicht, nicht aktiviert; kein Aufruf bei TheirStack, nichts in Airtable geschrieben. Uhrzeiten in Europe/Sarajevo.

- **Credential:** „StepSales Scraping Secret“ (`mpFv9uTaAGHnP9Go`, Header Auth, Header `X-StepSales-Secret`, „Allowed HTTP Request Domains“ = All), von Adel angelegt, im selben Projekt wie „StepSales Tools Secret“. Den Wert hat Adel erzeugt und eingetragen; Claude hat ihn nicht verwendet.
- **Workflow:** `update_workflow` um 10:15 Uhr. Am Node „Start per Webhook“ hängt jetzt diese Credential (vorher „StepSales Tools Secret“). Neue Beschreibung des Workflows; der Vorschlag aus #465 hatte 273 Zeichen, das n8n-MCP-Werkzeug `update_workflow` nimmt höchstens 255 an (ob der Editor mehr erlaubt, ist nicht geprüft), deshalb gekürzt: „TheirStack-Abruf je Topf, keine Leads. Start von Hand, per Webhook (Credential „StepSales Scraping Secret“) oder Zeitplan; automatisch nur mit Config.scraping_enabled. Aktivieren nur mit „bestätige“. Quelle: src/lead-quellen-theirstack.ts (#217)“.
- **Version in n8n:** `42893106-43f5-4675-9390-32c32644a9ee`, vorher `24cd0696-f701-4b7d-bc4a-38bf847da8ad`. Inaktiv, keine aktive Version (nach den Tests erneut gelesen). Rückweg: Version `24cd0696-…` wiederherstellen; die Credential bleibt dann ungenutzt.
- **Vergleich:** `compare_export.mjs` gegen `main` `c3ab66a`: Ergebnis „gleich“ (Nodes 51/51, Verbindungen 57/57, Notizen 1/1, Gruppen 8/8). Die Abweichung bei der Credential ist weg.

Test des Webhooks über die Test-URL (`/webhook-test/stepsales-scraping-start`), Body jedes Mal `{"regel_ids":[]}`:

| Fall | Wer | Ergebnis | Beleg |
| --- | --- | --- | --- |
| a) ohne Header | Claude, 10:23 Uhr | `403` | kein Lauf in n8n |
| b) falscher Wert | Claude, 10:23 Uhr | `403` | kein Lauf in n8n |
| c) richtiges Secret, ungültiger Body | Adel | `400` | Ausführung `186842` (10:27 Uhr, 0,1 s); davor mit dem ersten Wert `186834` (10:25 Uhr) |

`400` heißt: Secret angenommen, „Anfrage prüfen“ lehnt die leere Liste ab; davor liegt kein Airtable- und kein TheirStack-Node. Nicht geprüft: die Produktions-URL (der Workflow ist inaktiv) und ein Aufruf mit dem Wert des Tools-Secrets. Die Daten der beiden Ausführungen hat Claude nicht gelesen: Der Webhook-Node speichert dort vermutlich die Header des Aufrufs, also auch das Secret (nicht nachgeprüft). Wer die Ausführungen dieses Workflows in n8n lesen darf, könnte es dann sehen; bei Bedarf die Ausführungen `186834` und `186842` in n8n löschen.

**Secret einmal ersetzt:** Der erste Wert stand am 2026-12-17 kurz in einem Chat mit Claude. Adel hat deshalb am selben Tag einen neuen Wert erzeugt und in die Credential eingetragen; Fall c) ist mit dem neuen Wert wiederholt (`186842`). Der Workflow war die ganze Zeit inaktiv.

## Stand in n8n: Lead-Workflows auf `main` `84e7494` (2026-12-16, #281)

Freigabe von Adel im Chat (2026-12-16, „Preuzmi oba“, danach „Uvezi kroz Chrome“), für die Übernahme von „Leads aus Firmen“ und „Lead-Quellen (TheirStack)“. Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; kein Aufruf bei TheirStack, nichts in Airtable geschrieben. Vor der Übernahme waren die vier Pflichtprüfungen auf `84e7494` grün.

| Workflow | Vorher | Nachher (inaktiv, keine aktive Version) | Ergebnis Vergleich (`compare_export.mjs` gegen `84e7494`) |
| --- | --- | --- | --- |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `b89265ce-a4a0-49e1-9d47-3d450b455d1c` (2026-12-14), „Leads berechnen“ 81.399 Zeichen | `5c58bf96-cb96-4784-9917-7b00e2e11a14` (2026-12-16, 11:10 Uhr), „Leads berechnen“ 87.992 Zeichen, SHA-256 `e3bc27c32fee…` | Code 3 von 3 gleich, Nodes 13/13, Verbindungen 12/12, Notiz 1/1. Einzige Abweichung: die Gruppe „Lesen“, die nur in n8n besteht (wie bisher) |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `21f3497c-b73b-4c6c-ac14-bac55236b5bd` (2026-12-15), Code 5 von 14 gleich | `24cd0696-f701-4b7d-bc4a-38bf847da8ad` (2026-12-16, 11:13 Uhr) | Code 14 von 14 gleich, Nodes 51/51, Verbindungen 57/57, Notiz 1/1, Gruppen 8/8. Einzige Abweichung: Credential an „Start per Webhook“ („StepSales Tools Secret“ statt „StepSales Scraping Secret“, #465) |

**Was neu in n8n läuft:** `lead-core` `2026-12-16.4` (vorher `2026-12-14.3` bzw. `2026-12-15.1`), Eligibility `2026-12-15.1`: geänderte Berufsliste (#204), Ansprechpartner aus dem Adressblock der Bewerbung und Inhaber im Firmennamen (#480), und in „Leads aus Firmen“ die obere Altersgrenze der Lead-Regel auch für Leads, die ihre Kampagne behalten (#215, `anzeige_zu_alt`). Geändert hat sich nur Code: in „Leads aus Firmen“ ein Code-Node, in „Lead-Quellen (TheirStack)“ neun.

**Wie übernommen:** Die Code-Nodes sind für `update_workflow` zu groß (88 KB und rund 920 KB). Deshalb je Workflow eine Import-Datei aus der aktuellen Definition in n8n, in der nur `jsCode` der abweichenden Nodes durch den Quelltext ersetzt ist (IDs, Positionen, Credentials und `webhookId` bleiben). Die Datei wurde vor dem Import mit `compare_export.mjs` geprüft. Import im Editor über den Browser von Adel (Erweiterung „Claude in Chrome“). Dabei gilt für diese n8n-Version:

- „Import → From file“ **fügt hinzu** und ersetzt nicht: Ohne leere Arbeitsfläche entstehen Kopien mit „1“ am Namen. Deshalb vorher alle Nodes markieren und löschen, dann importieren, dann speichern (Strg+S; nicht veröffentlichen).
- Eine Import-Datei mit dem Feld `nodeGroups` bricht im Editor ohne Meldung ab (Fehler nur in der Konsole). Die Datei enthält deshalb `name`, `nodes`, `connections`, `pinData`, `settings`, `meta`, `tags`.
- Der Editor entfernt beim Import Parameter mit Standardwert (zum Beispiel `resource`, `authentication`, `returnAll`, `mode`) und die Gruppen. Beides danach mit `update_workflow` wiederhergestellt: 13 Operationen in „Leads aus Firmen“, 48 in „Lead-Quellen (TheirStack)“ (`updateNodeParameters` mit `replace`, `setNodeParameter` für `mode`, `setNodeGroups`).

**Zwischenversionen** (nur gespeichert, nie aktiv): „Leads aus Firmen“ `1ab5f6c2-63bd-4a6c-bbc1-57ff1e4cb68c`, „Lead-Quellen (TheirStack)“ `58e33fb0-1714-4123-8849-951a39106971` (jeweils nach dem Import, vor dem Wiederherstellen der Parameter).

**Zusätzlich geprüft** (Definition vorher gegen nachher, ohne `jsCode`, `id` und `position`): alle übrigen Felder der Nodes, Verbindungen, Gruppen, Credentials und `webhookId` sind in beiden Workflows gleich wie vorher. `NUR_ZAEHLEN = true` steht unverändert in „Einstellungen“ (Code gleich).

**Abweichung in den Einstellungen:** „Leads aus Firmen“ hat seit dem Speichern im Editor zusätzlich `binaryMode: "separate"` (vorher nur `executionOrder` und `availableInMCP`). Der Editor setzt den Wert selbst; „Lead-Quellen (TheirStack)“ hatte ihn schon. Der Workflow verarbeitet keine Dateien. Nicht zurückgesetzt.

**Nicht geprüft:** ein Lauf mit dem neuen Stand (braucht ein eigenes „bestätige“; ein Schreiblauf bei TheirStack kostet Credits). Dieselbe Sitzung hat geändert und verglichen.

**Folgen beim nächsten Lauf von „Leads aus Firmen“:** Bestehende Leads können `Eligibility Status` und `Regel-Version` wechseln (`eligibility 2026-12-15.1 / lead-core 2026-12-16.4`); ein Lead mit Kampagne, dessen Anzeige älter ist als „Anzeige Alter bis Tage“ der Regel, bekommt den Grund `anzeige_zu_alt`.

**Offen:** „Lead-Quellen (Apify)“ (nur Reserve, ADR-0030) und „Anzeigentext nachtragen“ betten `lead-core` ein und stehen in n8n auf ihrem älteren Stand. „Inbound“ wartet weiter auf den Deploy des Inbound-Agents (#281, Schritt 4). Credential „StepSales Scraping Secret“: seit 2026-12-17 gesetzt (#465, Abschnitt „Scraping-Secret gesetzt“).

**Rückfall:** in n8n die Version von „Vorher“ wiederherstellen (`get_workflow_history`), solange n8n sie aufbewahrt; sonst den Quelltext von `main` `b83c234` („Lead-Quellen (TheirStack)“) bzw. `71d3798` („Leads aus Firmen“) übernehmen. Braucht ein „bestätige“.

## Stand in n8n: Lead-Workflows auf `main` `14c5b25` (2026-12-17)

Freigabe: Denis im Chat, 2026-12-17, 20:00 Uhr („Workflow alle auf live übertragen. Bestätige ich hiermit.“), gewertet als Übernahme des Codes, nicht als Aktivieren. Übernommen 23:37–23:41 Uhr (Europe/Sarajevo) von Claude, Import im Editor über „Claude in Chrome“ im Browser von Denis, wie am 2026-12-16 (Abschnitt „Lead-Workflows auf `main` `84e7494`“). Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; kein Aufruf bei TheirStack oder Apify, nichts in Airtable geschrieben.

| Workflow | Vorher | Nachher (inaktiv, keine aktive Version) | Ergebnis Vergleich (`compare_export.mjs` gegen `14c5b25`) |
| --- | --- | --- | --- |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `5c58bf96-…` | `9350401e-76fb-43f3-ae09-d75db75c9e75` | Code 3 von 3 gleich, Nodes 13/13, Verbindungen 12/12, Notiz 1/1. Einzige Abweichung: Gruppe „Lesen“ nur in n8n (wie bisher) |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `42893106-43f5-4675-9390-32c32644a9ee` | `f1ff6135-f8e2-4db5-808b-405a505a96bb` | gleich: Code 14 von 14, Nodes 51/51, Verbindungen 57/57, Notiz 1/1, Gruppen 8/8 |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | `140538c7-…` | `7507eb63-a8f4-4d8b-8a2e-bbc47e14feb3` | Code 5 von 5 gleich, Nodes 14/14, Verbindungen 14/14, Gruppen 3/3. 22 Abweichungen vom Typ „Parameter“ (Standardwerte, die n8n nicht speichert); dieselben gab es vorher |

**Was neu in n8n steht:** in „Lead-Quellen (TheirStack)“ der Branchenfilter (#498, `theirstack-core` `2026-12-17.1`, `industry_id_not_or_null`, nur mit `ohne_ausgeschlossene_branchen: true` aus `config/theirstack.json`); in allen drei Workflows `lead-core` `2026-12-17.7` von `main`: 46 Suchbegriffe (`TERMS`, #204) und die erweiterte Erkennung des Ansprechpartners ohne Anrede (#494). Geändert hat sich nur Code: 9 Nodes in „Lead-Quellen (TheirStack)“, 1 in „Leads aus Firmen“, 3 in „Lead-Quellen (Apify)“.

**Wie übernommen:** je Workflow eine Import-Datei aus der Definition in n8n, nur `jsCode` der abweichenden Nodes durch den Quelltext ersetzt, ohne `nodeGroups`; vor dem Import mit `compare_export.mjs` geprüft. Im Editor: alle Nodes löschen, importieren, speichern. Danach die vom Editor entfernten Standard-Parameter und die Gruppen mit `update_workflow` auf den Stand vor dem Import gesetzt (13, 48 und 2 Operationen; Zwischenversionen `9ab472fb-…`, `749cd476-…`, `41d1d6e3-…`). Ein Schreiben über den Konnektor scheitert mit HTTP 423, solange der Workflow im Editor offen ist.

**Zusätzlich geprüft** (Definition vorher gegen nachher, ohne `jsCode`, `id`, `position`, `webhookId`): alle Parameter, Credentials, Verbindungen, Gruppen und Einstellungen gleich wie vorher. **Abweichung:** In „Lead-Quellen (TheirStack)“ hat der Editor die `webhookId` von „Start per Webhook“ und „Warten“ neu vergeben. Die Adresse `POST /webhook/stepsales-scraping-start` hängt am festen `path` und bleibt; „Warten“ wartet nur 10 Sekunden und nutzt keine Rückruf-Adresse.

**Nicht geprüft:** ein Lauf mit dem neuen Stand (braucht ein eigenes „bestätige“; ein Schreiblauf bei TheirStack kostet Credits). Dieselbe Sitzung hat geändert und verglichen.

**Rückfall:** in n8n die Version „Vorher“ wiederherstellen (`get_workflow_history`), solange n8n sie aufbewahrt. Braucht ein „bestätige“.

## Stand in n8n: Dispatcher auf `main` `23ebaa6` (2026-12-19, #529)

Übernommen am 2026-12-19, 01:08 Uhr laut `updatedAt` in n8n (Freigabe Denis im Chat, 2026-12-19, 00:45 Uhr, „bestätige udn freigabe für #498, #508, #505, #529“). Nur der Code von „Gate“ per `update_workflow`; davor in derselben Nacht „Build dispatch“ mit dem Modell `openai/gpt-live-1.1` (#549, Version `4ca7a0b1-188a-48f6-a683-3aa5b8a44ce6`).

| Workflow | Vorher | Nachher (inaktiv, nicht veröffentlicht) | Ergebnis Vergleich (`compare_export.mjs` gegen `23ebaa6`) |
| --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` | `4ca7a0b1-188a-48f6-a683-3aa5b8a44ce6` | `262fda23-6b1d-446d-8603-88ebaa15cd4d` | Code gleich, Nodes 31/31, Verbindungen 30/30, Gruppen 5/5, Notiz 1/1. 3 Abweichungen, nur Hinweistexte (`notes`) an „Find eligible leads“, „Find calls today“ und „Select calls“; das MCP-Werkzeug setzt `notes` an bestehenden Nodes nicht |

Neu in „Gate“: Ein Eintrag in `Config.call_days`, der keine Zahl von 1 bis 7 ist, oder ein leerer Teil (`1,,2`, `1,2,`) stoppt das Wählen mit Fehler; leer oder nur Leerzeichen = Mo–Fr. Kein Lauf. Das Dashboard mit derselben Regel (`call_days_invalid`) ist noch nicht auf Cloudflare (#508).

## Stand in n8n: Lead-Workflows auf `main` `c8ca4dd` (2026-12-21, #517, #518)

Freigabe: Adel im Chat, 2026-12-21, gegen 17:05 Uhr („bestätige“ zur Übernahme der drei Lead-Workflows, ohne Aktivieren und ohne Lauf). Übernommen 17:08–17:13 Uhr (Europe/Sarajevo) von Claude, Import im Editor über „Claude in Chrome“ auf dem PC von Adel, im Browser mit der n8n-Anmeldung von Denis; Verfahren wie im Abschnitt „Lead-Workflows auf `main` `14c5b25`“. Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; kein Aufruf bei TheirStack oder Apify, nichts in Airtable geschrieben.

| Workflow | Vorher | Nachher (inaktiv, keine aktive Version) | Ergebnis Vergleich (`compare_export.mjs` gegen `c8ca4dd`) |
| --- | --- | --- | --- |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `68a86d3f-…` | `943596bb-4c79-430f-a4c4-913de441f2d8` | Code 3 von 3 gleich, Nodes 13/13, Verbindungen 12/12, Notiz 1/1; einzige Abweichung die Gruppe „Lesen“ nur in n8n (wie bisher) |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `b404dbe0-…` | `60c17d4b-5d86-42fa-a362-573c3d7683fc` | gleich: Code 14 von 14, Nodes 51/51, Verbindungen 57/57, Notiz 1/1, Gruppen 8/8 |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | `7e788a8d-…` | `9b89b446-720f-468f-9751-128b8814ca1a` | Code 5 von 5 gleich, Nodes 14/14, Verbindungen 14/14, Gruppen 3/3. 22 Abweichungen, keine im Code: 21 vom Typ „Parameter“ (Standardwerte, die n8n nicht speichert) und die Gruppe „Abruf“ mit anderen Nodes; dieselben 22 standen vor der Übernahme im Vergleich |

**Was neu in n8n steht:** `lead-core` `2026-12-21.2`, Regeln `2026-12-21.2` (vorher `2026-12-18.10`): die erweiterten Lead-Ausschlüsse mit Wortgrenzen (#517, PR #567) und der Firmen-Abgleich ohne geteilte Domains mit DNC an der Firma (#518, PR #570); Einzelheiten in den Abschnitten „Lead-Ausschlüsse erweitert, Wortgrenzen“ und „Firmen-Abgleich und DNC an der Firma“. Geändert hat sich nur Code: 1 Node in „Leads aus Firmen“ („Leads berechnen“, 118.755 Zeichen), 10 in „Lead-Quellen (TheirStack)“ (die acht mit `lead-core`, dazu „Läufe vorbereiten“ und „Firmen vorbereiten“), 3 in „Lead-Quellen (Apify)“ („Aufbereiten“, „Läufe vorbereiten“, „Firmen vorbereiten“). `NUR_ZAEHLEN = true` in „Einstellungen“ unverändert.

**Wie übernommen:** je Workflow eine Import-Datei aus der Definition in n8n (`get_workflow_details`), nur `jsCode` der abweichenden Nodes durch den Quelltext ersetzt, ohne `nodeGroups`; vor dem Import mit `compare_export.mjs` geprüft (Code gleich). Im Editor: alle Nodes löschen, importieren, speichern. Danach die vom Editor entfernten Standard-Parameter und die Gruppen mit `update_workflow` auf den Stand vor dem Import gesetzt (13, 48 und 2 Operationen, keine übersprungen). Zwischenversionen nach dem Import: `e163a750-…`, `c7dd44d5-…`, `6c9dd545-…`. Der Editor speichert in dieser n8n-Version selbst (`autosaved`): Zwischen dem Löschen und dem Import stand deshalb für einige Sekunden eine Version ohne Nodes im Verlauf (bei „Leads aus Firmen“ `9a2fa26e-…`). Die Workflows sind inaktiv; ein Lauf in diesen Sekunden hätte nichts getan.

**Zusätzlich geprüft** (Definition vorher gegen nachher, ohne `jsCode`, `id`, `position`, `webhookId`): Parameter, Credentials, Verbindungen, Gruppen, Einstellungen, Name, Beschreibung und Tags gleich wie vorher. Der Editor vergibt beim Import die `id` aller Nodes neu und in „Lead-Quellen (TheirStack)“ die `webhookId` von „Start per Webhook“ und „Warten“; die Adresse `POST /webhook/stepsales-scraping-start` hängt am festen `path`.

**Nicht übernommen:** „TheirStack-Import“ (in n8n nicht angelegt) und „Anzeigentext nachtragen“ (`voEnN7tYhwFYoCVs`, in n8n archiviert).

**Nicht geprüft:** ein Lauf mit dem neuen Stand (braucht ein eigenes „bestätige“; ein Schreiblauf bei TheirStack kostet Credits). Zahl der betroffenen Firmen und Leads im Bestand (kein Lesen aus Airtable). Dieselbe Sitzung hat geändert und verglichen.

**Folgen beim nächsten Lauf von „Leads aus Firmen“:** Ein bestehender Lead einer jetzt ausgeschlossenen Firma wird `blocked`. Ein Sperrwunsch (DNC) sperrt jede Firma mit demselben Datensatz, derselben echten Domain, einer gemeinsamen Nummer oder demselben Firmen-Schlüssel. Neu möglich sind die Prüfgründe `dnc_same_name_other_plz` und `phone_of_other_company`; Voice Control hat dafür noch keinen Text. `Regel-Version` der Leads wechselt auf `eligibility 2026-12-21.2 / lead-core 2026-12-21.2`.

**Rückfall:** in n8n die Version „Vorher“ wiederherstellen (`get_workflow_history`), solange n8n sie aufbewahrt; sonst den Quelltext von `main` `1df7638` übernehmen. Braucht ein „bestätige“.

## Stand in n8n: Lead-Workflows auf `main` `1df7638` (2026-12-18, #494)

Freigabe: Denis im Chat, 2026-12-18, 21:32 Uhr („bestätige“ zur Übernahme der Lead-Workflows). Übernommen 21:33–21:37 Uhr (Europe/Sarajevo) von Claude, Import im Editor über „Claude in Chrome“ im Browser von Denis, Verfahren wie im Abschnitt „Lead-Workflows auf `main` `14c5b25`“. Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; kein Aufruf bei TheirStack oder Apify, nichts in Airtable geschrieben.

| Workflow | Vorher | Nachher (inaktiv, keine aktive Version) | Ergebnis Vergleich (`compare_export.mjs` gegen `1df7638`) |
| --- | --- | --- | --- |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | `9350401e-…` | `68a86d3f-4621-4e58-b92a-9d850dee3713` | Code 3 von 3 gleich; einzige Abweichung die Gruppe „Lesen“ nur in n8n (wie bisher) |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `c3d26a22-…` | `b404dbe0-e1f7-44f0-8cea-1db483200802` | gleich (Code 14 von 14) |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | `7507eb63-…` | `7e788a8d-ed47-4e8f-8710-7caff88bf691` | Code 5 von 5 gleich; 22 Abweichungen vom Typ „Parameter“ wie vorher |

**Was neu in n8n steht:** `lead-core` `2026-12-18.10` (#494, PR #548): Anhängsel am erkannten Ansprechpartner (Straße danach, Füllwort, Partikel, Funktion) fallen weg; Platzhalter, Filiale und Einrichtungen gelten nicht als Person. Geändert hat sich nur Code: 1 Node in „Leads aus Firmen“, 9 in „Lead-Quellen (TheirStack)“, 2 in „Lead-Quellen (Apify)“. `NUR_ZAEHLEN = true` in „Einstellungen“ unverändert.

**Zusätzlich geprüft** (Definition vorher gegen nachher, ohne `jsCode`, `id`, `position`, `webhookId`): Parameter, Credentials, Verbindungen, Gruppen und Einstellungen gleich wie vorher, nachdem die vom Editor entfernten Standard-Parameter und Gruppen mit `update_workflow` wiederhergestellt wurden (13, 48 und 2 Operationen). Wie am 2026-12-17 hat der Editor in „Lead-Quellen (TheirStack)“ die `webhookId` von „Start per Webhook“ und „Warten“ neu vergeben; die Adresse hängt am festen `path`.

**Nicht übernommen:** „TheirStack-Import“ (in n8n nicht angelegt) und „Anzeigentext nachtragen“ (`voEnN7tYhwFYoCVs`, in n8n archiviert).

**Nicht geprüft:** ein Lauf mit dem neuen Stand (braucht ein eigenes „bestätige“). Dieselbe Sitzung hat geändert und verglichen.

**Rückfall:** in n8n die Version „Vorher“ wiederherstellen (`get_workflow_history`). Braucht ein „bestätige“.

## Stand in n8n: Übernahme #460 (2026-12-16)

Freigabe: „bestätige“ von Denis am 2026-12-16, 05:05 Uhr (Europe/Sarajevo), für die Übernahme von „Agent-Tools“, „Dispatcher“ und „Tagesbericht“ nach n8n. Stand von `main`: `99aaa3c` (PR #477). Übernommen per `update_workflow` (n8n-MCP), Claude, 05:09–05:19 Uhr. Kein Lauf ausgeführt, in Airtable nichts geschrieben.

| Workflow | Stand in n8n | Version (gespeichert) | Ergebnis Vergleich (`compare_export.mjs`) |
| --- | --- | --- | --- |
| Tagesbericht `V3McugqZJLzPvk3I` | **aktiv**, veröffentlicht (`activeVersionId` = `versionId`) | `d6d43242-f672-42dc-b88e-3b6acd5696fb`; davor `1792d65d…` | **gleich:** Code 5/5, Nodes 26/26, Verbindungen 26/26, Notiz 1/1 |
| Agent-Tools `RxfOpzUAF6C7yyoa` | inaktiv, nicht veröffentlicht | `c00ead60-3ab7-4984-9aec-d844cd27bdab`; davor `eaa90b4c…` (2026-12-08) | Code 22/23, Nodes 64/64, Verbindungen 80/80, Gruppen 10/10, Notiz 1/1. Zwei Abweichungen, beide bekannt: (1) „Channels result“, Regex in `norm()`: n8n speichert `[\u0300-\u036f]` als die Zeichen selbst (gleiche Wirkung; über das MCP-Werkzeug nicht als Escape übertragbar, so auch schon in der Fassung vom 2026-12-08). (2) „Appointment: calendar event“ ohne Credential „StepSales Google Calendar“ (vorher genauso; nicht Teil dieser Übernahme) |
| Dispatcher `24V2NkLhWgBrSgWW` | inaktiv, nicht veröffentlicht | `4f9dd4fa-355f-4f9b-8ce0-19a03da235b6`; davor `90b24880…` (2026-12-14) | **Nachgeholt am 2026-12-16, 11:15 Uhr** (`compare_export.mjs` gegen `main` `84e7494`, Version `4f9dd4fa…`): Code 7 von 7 gleich, Nodes 29/29, Verbindungen 28/28, Gruppen 5/5, Notiz 1/1. 42 Abweichungen, keine im Code: 41-mal fehlt in n8n ein Parameter, den der Quelltext mit dem Standardwert nennt (`authentication`, `resource`, `returnAll`, `mode`, `operation`, `contentType`, `misfirePolicy: skip`) oder n8n hat ein leeres `options`; einmal weicht der Hinweistext (`notes`) an „Select calls“ ab (n8n hat den Text von vor #212). Dass es Standardwerte sind, ist aus dem Verhalten des Editors geschlossen (er entfernt genau diese Parameter beim Import), nicht in einem Lauf geprüft. **Angeglichen um 11:17 Uhr** (Freigabe Adel im Chat, „Izravnaj Dispatcher“): `update_workflow` mit 21 Operationen, nur Parameter, kein Code; neue Version `e8255cdf-abbc-40d1-a404-b455e31ebc1d`, inaktiv, kein Lauf. Vergleich danach: Code 7 von 7 gleich, **eine Abweichung**: der Hinweistext (`notes`) an „Select calls“; das MCP-Werkzeug kann `notes` an einem bestehenden Node nicht setzen. Übrige Node-Felder, Verbindungen, Gruppen und Einstellungen gleich wie vorher (`4f9dd4fa…`, auch Rückfall-Version). Am Morgen: Geändert: „Find placeholder packages“ → „Find offerable channels“ (#219, #460), Code von „Gate“ und „Build dispatch“ (#219, #360 `hormones_enabled`), Notiz, Gruppe „Freigabe“. Von Hand nachgelesen: 30 Nodes, Verbindungen und Gruppe wie im Quelltext |

- **Einstellungen unverändert** (Zeitzone, Timeout, Error-Workflow, `callerPolicy`).
- **Wirkung jetzt:** nur der Tagesbericht läuft. Er nennt den Testbetrieb, solange kein Kanal einen Verkaufspreis ≥ Einkauf hat (Felder heute leer). Agent-Tools und Dispatcher bleiben inaktiv; Aktivieren ist ein eigener Schritt mit „bestätige“.
- **Nicht übernommen:** Dashboard (`vc.activi.io`). Deploy mit `wrangler` braucht die Anmeldung im Cloudflare-Konto; in dieser Sitzung nicht vorhanden. Schritte: `docs/runbooks/dashboard.md`.

## Quelltext weiter als n8n: Ansprechpartner ohne Anrede (#494, 2026-12-17)

**Nur Quelltext. In n8n läuft weiter `lead-core` `2026-12-16.4`; in Airtable ist nichts geändert.**

Anlass: Bei Leads fehlt der Ansprechpartner, obwohl er in der Anzeige steht. In Airtable gelesen am 2026-12-17: 91 Anzeigen ohne `Kontakt Name`, deren Text das Wort „Ansprechpartner“ enthält, davon 46 aus dem TheirStack-Abruf vom 2026-12-10. Acht dieser 46 Texte gelesen: in sieben steht eine Person, in einem keine. `contactInText` fand mit dem Stand von damals (`2026-12-10.8`) und mit `2026-12-16.4` in keinem der sieben einen Namen. Zwei Ursachen:

1. **Bestand nie nachgetragen.** Alle 46 Anzeigen stammen vom 2026-12-10. Die Verbesserungen aus #279 und #480 kamen danach und wirken nur auf neue Abrufe.
2. **Formen fehlten.** Neu in `lead-core` `2026-12-17.7`:

| Form in der Anzeige | Beispiel (fiktiv) |
| --- | --- |
| Stichwort mit Gender-Form oder im Plural | „Ansprechpartner/-in: Anna Test“, „Deine Ansprechpartner:innen …“, „Ansprechpartner(in):“ |
| „steht Ihnen … unter Tel. …“, auch ohne Nummer mit „zur Verfügung“ | „Für Rückfragen steht Ihnen gerne Anna Test unter Tel. 030 … zur Verfügung“, „Bei Fragen steht dir Anna Test gerne zur Verfügung.“ |
| „wenden Sie sich bitte an:“, Name in der nächsten Zeile | wie der Adressblock aus #480, jetzt auch mit „wenden“ und „melden“ |
| „an … unter …“, Verb am Satzende | „sich telefonisch an Anna Test unter 030 … zu wenden“ |
| „Ansprechpartner ist …“, „Ansprechpartnerinnen sind …“ | „Dein Ansprechpartner ist unser Geschäftsführer, Max Test.“ |
| Überschrift endet auf das Stichwort, Name weiter unten | „Ihre Ansprechpartnerin“, darunter erst der Block der Firma, dann eine Zeile nur mit dem Namen und direkt darunter Telefon oder E-Mail (höchstens 12 Zeilen Abstand) |
| Aufzählungszeichen vor dem Namen | „- Anna Test“ |

3. **Anhängsel am Namen** (Stichprobe 2026-12-18: 53 Erkennungen aus dem Schreiblauf 190479 von Hand gelesen, 44 richtig, 6 mit Anhängsel, 3 ohne Person). Neu in `lead-core` `2026-12-18.10` (nur Quelltext, noch nicht in n8n): Ein letztes Wort, auf das direkt hinter dem Namen `-Str.` oder `Straße` folgt, gehört zur Adresse, aber nur wenn der volle Name überall in der Anzeige so vor der Straße steht; vor einem eigenen Wort `Str.` oder `Straße` bleiben die führenden Vornamen und ein Nachname, der Rest gehört zur Straße („Anna Muster Hans Sachs Straße“ → „Anna Muster“, „Anna Maria Muster Hans-Sachs Str.“ → „Anna Maria Muster“); ein Komma beendet den Namen; Füllwörter, Partikel und Funktionen am Ende fallen weg („Über“, „von der“, „Geschäftsführer“); „Name Vorname“, „Filiale …“ und Wörter auf `schule` oder `zentrum` sind keine Person. Mit dieser Version sind alle 9 Fehler der Stichprobe weg, die 44 richtigen bleiben gleich. Tests: `test_contact_without_trailing_address_role_or_filler`, `test_contact_placeholder_branch_or_school_is_no_person`.

Die neuen Formen ohne Anrede gelten nur, wenn der Name wie eine Person aussieht: gängiger Vorname aus `FIRST_NAMES` plus Nachname (wie in #480; lieber kein Name als ein falscher). Ein Kandidat mit Straßenwort oder Ziffer gilt als Adresse („am Konrad Adenauer Platz 3“), nicht als Person. Vor dem Namen darf nur ein Wort für die Funktion stehen („Personalleiterin Anna Test“); ein „Nachname“, der ein Gewerbewort ist („Hans Bau“), zählt nicht. Name und Satz müssen in einer Zeile stehen.

**Nachnamen, die wie eine Straße enden (gilt für alle Formen, auch die bisherigen):** `cleanContactName` hat bisher jedes Wort auf „weg“, „ring“, „damm“ oder „ufer“ als Straße gestrichen; aus „Herr Max Döring“ wurde „Herr Max“. Jetzt bleibt ein solches Wort, wenn davor nur gängige Vornamen stehen oder nichts („Max Döring“, „Herr Hering“). Nach einem anderen Nachnamen fällt es weiter weg („Frau Test Mühlenweg 3“).

**Gemessen (nur gelesen):** Die sieben Texte liefern mit `2026-12-17.7` alle den Namen aus der Anzeige; das ist die Stichprobe, an der die Formen gebaut wurden. Eine zweite Stichprobe von sechs weiteren TheirStack-Anzeigen (fünf mit Person, eine ohne) ergab mit dem ersten Stand dieses PRs nur einen von fünf Namen: vier Vornamen fehlten in `FIRST_NAMES`. Deshalb ist die Liste von 399 auf 679 Vornamen erweitert (weiter eine Annahme, keine Quelle; „August“, „Rosa“, „Otto“, „Wolf“, „Falk“, „Meta“, „Hagen“ fehlen absichtlich, weil sie auch gewöhnliche Wörter oder Firmennamen sind). Danach: fünf von fünf, die Anzeige ohne Person bleibt leer. Auch die zweite Stichprobe hat damit den Code beeinflusst; ein unabhängiger Messwert über den ganzen Bestand fehlt weiter. Die längere Liste wirkt auch auf #480 (Inhaber im Firmennamen, Adressblock): dort zählen jetzt mehr Namen als Person. Tests mit fiktiven Daten und Gegenfällen: `agent/tests/test_lead_text_hints.py`, Abschnitt „#494“.

**Offen, jeweils eigenes „bestätige“:**

- Übernahme nach n8n: „Lead-Quellen (TheirStack)“, „Leads aus Firmen“, „TheirStack-Import“ betten `lead-core` ein.
- Bestand nachtragen: Der Einmal-Workflow „Anzeigentext nachtragen“ liest `Kontakt Name` nicht neu aus dem gespeicherten Text. Ein Nachtrag für `Stellenanzeigen.Kontakt Name` (und danach `Leads.Ansprechpartner`) ist nicht gebaut. Ein Probelauf ohne Schreiben würde auch die Quote über alle Anzeigen messen.

## Quelltext weiter als n8n: Rabatt je Kampagne im JSON (#460, 2026-12-24)

Entscheidung Denis, Variante C: Rabatt ist der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`. Vertrag: [`dispatch-metadata.md`](../../docs/contracts/dispatch-metadata.md).

- „Dispatcher“ und „Inbound“: neuer Node „Find channels“, `campaign.angebot` im JSON. „Dispatcher“ liest in „Find actions“ zusätzlich `Prozent`, `Kanal-Art`, `Kanäle`.
- „Agent-Tools“: neue Nodes „Offer: find actions“ und „Channels: find actions“.
- **Reihenfolge, je mit „bestätige“:** 1. „Agent-Tools“, „Dispatcher“ und „Inbound“ übernehmen. 2. Beide Agents deployen. 3. Leitfaden-Texte und Rabatt-Werte in Airtable. In jeder Zwischenstufe gibt es höchstens weniger Rabatt, nie mehr.
- Rückfall: vorherige Versionen in n8n und Agent; sofort ohne Rabatt: `Aktionen.Aktiv` aus.

## Höchstrabatt je Kanal (#460, 2026-12-22): in n8n übernommen

**„Agent-Tools“ enthält die Regel seit der Übernahme von `main` `61e8edc` (2026-12-22, Abschnitt oben).** Entscheidung Denis (Chat, 2026-12-22, 15:40 und 15:45 Uhr): Rabatt auf Kanäle ist erlaubt, mit eigenem Prozentsatz je Kanal in Airtable, nie unter Einkaufspreis. Ersetzt für den Rabatt die Entscheidung vom 2026-12-16 unten.

- „Agent-Tools“: neue Hilfsfunktion `kanalMaxRabatt` (liest `Kanäle.Max Rabatt %`; leer oder unlesbar = 0; läge der Rabatt unter `Einkauf netto`, ebenfalls 0). `create_offer` lehnt mehr ab (`discount_too_high`, bei 0 `discount_not_allowed`); bei mehreren Kanälen zählt der kleinste Wert. `kanaele_empfehlen` und `kanal_suchen` liefern `max_rabatt_prozent`. Aktionen gelten weiter nicht für Kanäle.
- **Reihenfolge, je mit „bestätige“:** 1. Feld `Max Rabatt %` (Zahl) in `Kanäle` anlegen (**erledigt am 2026-12-22**, noch ohne Werte). 2. „Agent-Tools“ übernehmen (**erledigt am 2026-12-22**). 3. Agent deployen (**erledigt am 2026-12-22**, `435db08`, [`deploy.md`](../../docs/runbooks/deploy.md)). Offen: Werte je Kanal (Denis), Test V08. Ohne Wert läuft alles weiter, nur ohne Rabatt.
- Rechnung und Angebotsmail kennen den Rabatt schon (`Rabatt`, `Rabattgrund`, `Endpreis`).
- Tests: `agent/tests/test_n8n_workflows.py` (`test_offer_channel_discount_*`), `test_web_test.py`. Rückfall: vorherige Version in n8n; oder `Max Rabatt %` leeren, dann gibt es sofort keinen Rabatt mehr.

## Quelltext weiter als n8n: Kanal-Preis aus Airtable (#460, 2026-12-16)

Entscheidung Denis (Sprachchat, 2026-12-16): n8n rechnet keinen Kanal-Preis mehr. „Agent-Tools“ (`kanaele_empfehlen`, `create_offer` mit `kanal_ids`) nimmt `Kanäle.Verkaufspreis netto` genau so, wie er eingetragen ist; kein Rabatt (`discount_not_allowed`), keine Aktion. Anbietbar nur mit Einkauf > 0, `Listenpreis SC` (Marktpreis) > 0 und Verkaufspreis ≥ Einkauf (Hilfsfunktion `kanalPreis`). „Find offerable channels“ in Dispatcher und Tagesbericht hat dieselbe Regel in der Formel. `Config.aufschlag_prozent` und `kanal_max_rabatt_prozent` liest kein Workflow mehr.

- Die Felder `Verkaufspreis netto` und `Rabatt zum Marktpreis %` sind seit 2026-12-16 in Airtable angelegt (leer).
- **Reihenfolge bei der Übernahme:** erst Verkaufspreise eintragen, dann „Agent-Tools“, „Dispatcher“ und „Tagesbericht“ übernehmen (je mit „bestätige“). Ohne Verkaufspreis ist kein Kanal anbietbar: Testbetrieb bleibt an, `kanaele_empfehlen` antwortet `no_channels`.
- Tests: `agent/tests/test_n8n_workflows.py` (Kanal-Angebote, Empfehlung, Abfrage), `test_n8n_aktionen.py`, `test_n8n_tagesbericht.py`.

## Quelltext weiter als n8n: Lead-Regeln als Parameter (#216, 2026-12-10)

Noch **nicht** in n8n übernommen. Übernahme nur nach „bestätige“ von Denis oder Adel.

**Nachtrag 2026-12-10, 15:37 Uhr:** „Leads aus Firmen“ läuft in n8n mit dem Stand von `main` (`lead-core` `2026-12-10.7`), siehe „Grundbestand geladen“. Für die anderen Workflows gilt der Text unten weiter.

- `lead-core` `2026-12-10.3`, Eligibility `2026-12-10.1`: `evaluateEligibility` nimmt `opts.rule` (eine Lead-Regel). Größe von/bis, höchstens Anzeigen je Firma, Alter bis (Tage) und zusätzliche Ausschlüsse kommen aus der Regel; fehlt ein Wert, gilt die Vorgabe (10–249, 9, 30, keine).
- Zuordnung (#215) prüft jetzt auch Größe und Anzeigenzahl. Neue Leads bekommen die erste passende Regel ihrer Kampagne (sortiert nach Name); bekannte Leads mit Kampagne die erste passende Regel dieser Kampagne, sonst ihre erste aktive.
- `Regel-Version` am Lead endet mit „/ regel <Name>“, wenn eine Regel verwendet wurde.
- „Lead-Regeln lesen“ liest die zusätzlichen Felder; nur neu erzeugt sind `lead-quellen.ts` und `anzeigentext-nachtragen.ts`.
- Regeln: `airtable/schema.md`, Abschnitt `Lead-Regeln`.
- **Nachtrag 2026-12-14 (#216):** Die Frage aus dem Ticket, dass „Anzeige Alter bis Tage“ zwei Dinge steuert, ist seit dem 2026-12-11 entschieden: Mit „Anrufbar Tage nach Abruf“ gilt „Anzeige Alter von/bis Tage“ nur noch für das Alter der Anzeige (Abschnitt „Frist nach dem Abruf je Lead-Regel“). Ohne das Feld bleibt es wie oben. Die Sperrliste bleibt auch mit der weitesten Regel wirksam: Test `test_blocklist_stays_global_with_widest_rule` in `agent/tests/test_lead_rules.py`.

Rückfall: Quelltext von `main` vor #216 nach n8n übernehmen.

## Quelltext weiter als n8n: Kampagne im Inbound (#214, 2026-12-10)

Noch **nicht** in n8n übernommen. Reihenfolge: erst Agent mit dem neuen Code deployen, dann „Inbound“ in n8n veröffentlichen; beides nur nach „bestätige“ von Denis oder Adel. Umgekehrt käme `kampagne` bei einem alten Agent an, der sie ignoriert; das ist harmlos, aber ohne Nutzen.

- Neue Nodes „Find campaigns“, „Find guides“, „Find actions“ nach „Find call“ (mit `onError: continueRegularOutput`: ein Lesefehler führt zum neutralen Ablauf, nicht zum Abbruch).
- „Lookup: build“ und „Link: build“ geben `kampagne` zurück (Vertrag: `docs/contracts/inbound-webhook.md`). Der Auswahl-Code ist eine wörtliche Kopie aus `dispatcher.ts`; `test_n8n_inbound_kampagne.py` schlägt fehl, wenn beide auseinanderlaufen.
- Pausierte oder beendete Kampagne: neutraler Inbound-Ablauf. Ob ein Rückruf nach dem Ende anders laufen soll, ist offen (gleiche Frage wie Zweittermin/Rückruf im Dispatcher, PR #269).

Rückfall: Quelltext von `main` vor #214 nach n8n übernehmen; der Agent kommt ohne `kampagne` zurecht.

## Quelltext weiter als n8n: Schalter des Hormon-Moduls (#360, 2026-12-13)

Noch **nicht** in n8n übernommen. `Config.hormones_enabled` ist seit 2026-12-14 in Airtable angelegt, Wert `true` (gelesen 2026-12-14, 21:00 Uhr); ohne Übernahme der Workflows wirkt er nicht. Übernahme und Anlegen nur nach „bestätige“ von Denis oder Adel.

Offene Schritte bis zum Betrieb (Agent, n8n, Airtable, Dashboard, Einschalten, Doku) mit Ist-Stand je System: #367 (geprüft 2026-12-14).

- „Dispatcher“: „Gate“ gibt `hormones_enabled` aus (`true` nur bei genau `true` in `Config`), „Build dispatch“ schreibt es als Boolean in die Metadaten (fehlt die Ausgabe des Gate: `false`).
- „Inbound“: „Lookup: build“ gibt `hormones_enabled` in der Antwort von `lookup_caller` zurück.
- Kein neuer Node, kein neuer Airtable-Aufruf: `Config` wird schon gelesen.
- Reihenfolge: zuerst den Agent mit #360 Teil 1 deployen, dann die Workflows übernehmen, dann den Schlüssel in Airtable auf `true` setzen. Ein alter Agent ignoriert das Feld; das ist harmlos.
- Tests: `agent/tests/test_n8n_hormone.py`.

Rückfall: `Config.hormones_enabled` auf `false` setzen oder löschen (wirkt ab dem nächsten Anruf); sonst Quelltext von `main` vor diesem PR übernehmen.

## Quelltext weiter als n8n: Gesprächsgrenze aus Config (#640, 2026-12-22)

„Dispatcher“ in n8n seit 2026-12-22, 18:48 Uhr (Version `20e4b07b`, inaktiv). „Ergebnisabgleich“ in n8n seit 2026-12-22 (Version `62abf53d`, inaktiv; am 2026-12-24 gelesen).

- „Dispatcher“: „Gate“ begrenzt `max_call_seconds` auf 60 bis 1800 (leer, `0` oder keine Zahl → 600), „Build dispatch“ schreibt den Wert in die Metadaten.
- „Inbound“: „Lookup: build“ gibt `max_call_seconds` in der Antwort von `lookup_caller` zurück.
- „Ergebnisabgleich“: „Find calls without result“ rechnet mit derselben Regel. Vorher hätte ein negativer Wert laufende Anrufe als fehlgeschlagen markieren können.
- Kein neuer Node, kein neuer Airtable-Aufruf.
- Reihenfolge: zuerst beide Agents mit #640 deployen, dann die Workflows übernehmen. Ein alter Agent ignoriert das Feld, ein neuer Agent kommt ohne es aus. `Config.max_call_seconds` erst danach ändern.
- Dashboard: „hängen geblieben“ rechnet mit derselben Regel (`stuckAfter` in `dashboard/src/summary.ts`); dafür muss Voice Control neu deployt werden, unabhängig von der Reihenfolge oben.
- Tests: `agent/tests/test_gespraechsdauer.py`.

Rückfall: Quelltext von `main` vor diesem PR übernehmen; der Agent nutzt dann wieder `STEPSALES_MAX_CALL_SECONDS`.

## Quelltext weiter als n8n: Mail-Vorlagen und Follow-ups je Kampagne (#231, 2026-12-10)

Noch **nicht** in n8n übernommen. Übernahme nur nach „bestätige“ von Denis oder Adel. Die zwei Felder dazu (`Mail-Vorlagen.Kampagne`, `Kampagnen.Follow-up Abstände Tage`) sind in Airtable noch nicht angelegt (Vorschlag in `airtable/schema.md`). Der Quelltext liest sie per Name und läuft ohne sie wie bisher.

| Workflow | Node | Änderung im Quelltext |
| --- | --- | --- |
| Mail senden | Find template | liest alle aktiven Vorlagen des Zwecks statt nur der ersten; die Formel ist unverändert und nennt `Kampagne` nicht |
| Mail senden | Find offer, Find action | neu, nach „Get lead“: das Angebot zu `angebot_id` (`Angebot-ID`, `Lead`, `Rabatt`, `Aktion`) und dessen Aktion (`Aktion`, `Aktiv`, `Gültig bis`). Ohne `angebot_id` suchen beide nach `none` und liefern nichts |
| Mail senden | Render mail | wählt die Vorlage der Kampagne des Leads (`Leads.Kampagne`), sonst die allgemeine (Feld `Kampagne` leer); füllt `{{aktion_name}}`, `{{aktion_prozent}}`, `{{aktion_gueltig_bis}}` aus Angebot und Aktion, aber nur, solange die Aktion läuft (gleiche Regel wie in „Plan due follow-ups“) |
| Follow-up-Sequenz | Find sent offers, Find open leads | lesen zusätzlich `Aktion` bzw. `Kampagne` (beide Felder gibt es seit 2026-12-10) |
| Follow-up-Sequenz | Find campaigns, Find actions | neu: alle Kampagnen (ohne Feldliste, damit das noch fehlende Feld den Lauf nicht abbricht) und alle Aktionen, auch abgeschaltete (`Aktion`, `Aktiv`, `Gültig bis`) |
| Follow-up-Sequenz | Plan due follow-ups | Abstände aus `Kampagnen.Follow-up Abstände Tage` der Kampagne des Leads, sonst `Config.fu_abstand_tage`; kein Follow-up, wenn die Aktion des Angebots vorbei, abgeschaltet oder nicht lesbar ist |

Regeln:

- **Vorlage:** Kampagne des Leads, sonst allgemein. Eine Vorlage nur für eine andere Kampagne wird nie genommen; ohne allgemeine Vorlage dann `template_missing`. Ein Lead ohne Kampagne bekommt die allgemeine Vorlage.
- **Platzhalter der Aktion:** Quelle und Format in `airtable/mail-vorlagen.md`. Es gibt sie nur für Mails mit Angebot (`offer`, `fu1` bis `fu3`). Fehlt ein Wert, blockiert „Mail senden“ mit `placeholder_missing` wie bei jedem Platzhalter (ADR-0010). Werte mit diesen Namen aus `vars` des Aufrufers zählen nicht. Ein `Gültig bis`, das kein Datum ist (zum Beispiel `2025-02-30`), bleibt leer und blockiert. Der Name wird nach 80 ganzen Zeichen gekürzt, ohne Marker am Ende.
- **Datumswerte ohne Datum (im selben Zug abgesichert):** Ist `Angebote.Gesendet am` oder `Config.timezone` nicht lesbar, plant die Sequenz für das Angebot nichts; vorher galt dann jeder Abstand als erreicht. Ist `Angebote.Gültig bis` kein Datum, entfällt FU2 wie bei einem abgelaufenen Angebot, und `{{gueltig_bis}}` bleibt leer statt „Invalid DateTime“.
- **Abstände:** genau drei Zahlen größer 0, streng aufsteigend, mit Komma getrennt. Leer, ungültig (auch `10,3,6`, `3,3,6` oder mehr oder weniger als drei Werte, zum Beispiel `3,6,10,14`) oder Feld nicht vorhanden = `Config.fu_abstand_tage`. Kommazahlen mit Punkt nimmt der Workflow an, wie bei `Config.fu_abstand_tage`; weil ganze Kalendertage gezählt werden, wirkt `2.5` wie 3. Maßgeblich ist die Kampagne des Leads, nicht `Angebote.Kampagne`. Der Wert in `Config` wird weiter nicht auf die Reihenfolge geprüft.
- **Ende der Aktion, jede Mail:** Die Regel unten gilt auch in „Mail senden“, also auch für eine Mail, die die Agentin über `send_followup` auslöst. Läuft die Aktion des Angebots nicht mehr (abgeschaltet, `Gültig bis` vorbei oder kein Datum; „heute“ in `Config.timezone`, ist die Zeitzone nicht lesbar, gilt die Aktion als vorbei), bleiben `{{aktion_name}}`, `{{aktion_prozent}}` und `{{aktion_gueltig_bis}}` leer. Eine Vorlage, die einen davon nutzt, wird dann nicht gesendet: `placeholder_missing` mit dem Zusatz „(Aktion des Angebots ist vorbei oder abgeschaltet)“. Vorlagen ohne diese Platzhalter gehen weiter raus; die Angebotsmail selbst sperrt „Mail senden“ nicht. Der Baustein, der ein Datum liest (`day`), ist in beiden Workflows wörtlich gleich; `test_mail_vorlagen.py` schlägt fehl, wenn sie auseinanderlaufen.
- **Ende der Aktion, Follow-ups:** Hat ein Angebot eine Aktion, gibt es FU1 bis FU3 nur, solange die Aktion `Aktiv` ist und `Gültig bis` nicht vorbei ist (der letzte Tag zählt ganz, `Config.timezone`, wie #213). Ein `Gültig bis`, das kein Datum ist, zählt als vorbei; ein leeres heißt Aktion ohne Ende. Der Lead bleibt in seinem Status; eine Meldung dazu gibt es nicht. Angebote ohne Aktion laufen wie bisher (FU2 nur, solange das Angebot gilt).

Folgen nach der Übernahme:

- Im Repo ist am 2026-12-10 keine Vorlage mit Kampagne, kein Abstand je Kampagne und laut `airtable/schema.md` keine Aktion eingetragen. Dann ändert sich am Versand nichts.
- Je Mail zwei Airtable-Abfragen mehr (8 statt 6 bei einer gesendeten Mail), je Lauf der Follow-up-Sequenz mit versendeten Angeboten ebenfalls zwei (7 statt 5). In die Zählung eingetragen: `agent/tests/airtable_calls.py`, Tabellen in [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md). „Mail senden“ liest neu `Config.timezone`.
- Reihenfolge: erst beide Workflows übernehmen, dann die Felder anlegen, dann Vorlagen einer Kampagne zuordnen. Die Fassung vor #231 nimmt je Zweck die erste aktive Vorlage ohne Blick auf die Kampagne.
- Eine Vorlage mit Platzhaltern der Aktion passt nur zu Angeboten mit Aktion. Für ein Angebot ohne Aktion wird sie blockiert; das Follow-up steht dann mit `failed` in `Follow-ups`, und die Sequenz versucht es am nächsten Werktag erneut.

Offen (Denis):

1. Laufendes Follow-up, wenn die Aktion endet: stoppen (gebaut), nur noch FU3 ohne Preis, oder mit Normalpreis weiter (bräuchte ein neues Angebot; nicht gebaut). Dieselbe Entscheidung gilt für eine von Hand ausgelöste Mail: Gebaut ist, dass sie eine beendete Aktion nicht mehr nennt. Die Angebotsmail ohne Aktions-Platzhalter geht nach dem Ende der Aktion weiter raus.
2. `{{aktion_prozent}}`: Rabatt des Angebots (gebaut) oder Prozentwert der Aktion. Bei `fester_aktionsrabatt` ist beides gleich, bei `verhandlungsrabatt_bis` wäre der Wert der Aktion die Obergrenze.
3. Abgeschaltete Aktion (`Aktiv` aus) vor ihrem Enddatum: zählt als beendet (gebaut, für Follow-ups und für die Platzhalter in jeder Mail) oder laufen die Follow-ups bis `Gültig bis` weiter.
4. Soll ein Recap ohne Angebot eine Aktion nennen können? Heute nicht möglich: ohne Angebot gibt es keine Aktion.
5. Die Texte der Vorlagen je Kampagne und die Abstände je Kampagne.

Nicht geprüft: `validate_workflow` in n8n; echte Antworten von Airtable. Annahmen: Verknüpfte Felder kommen als Liste von Datensatz-IDs und leere Felder fehlen im Datensatz (so rechnen die Nodes aus #212 bis #215); `RECORD_ID()` in der Formel wie im Dispatcher.

Rückfall: Quelltext von `main` vor #231 nach n8n übernehmen. Sind dann schon Vorlagen einer Kampagne zugeordnet, vorher deren Feld `Kampagne` leeren oder sie auf inaktiv setzen.

Geprüft: `agent/tests/test_mail_vorlagen.py`, `agent/tests/test_n8n_follow_up_paket.py`.

## Quelltext weiter als n8n: Mail „Unterlagen“ mit Kanälen (#627, 2026-12-22)

Nur Quelltext, **nicht in n8n übernommen**. Vorher ging die Mail `material` nie raus: `paketuebersicht` kam aus aktiven Paketen, und keins ist aktiv; auch ohne Rückruf blieb sie hängen (`placeholder_missing`).

| Workflow | Node | Änderung |
| --- | --- | --- |
| Agent-Tools | Follow-up: list channels | neu, zwischen „Follow-up: list packages“ und „Follow-up: prepare“: aktive Kanäle (eine Airtable-Abfrage mehr je `send_followup`); scheitert das Lesen, läuft der Zweig weiter (`onError`), nur `material` antwortet `channels_unavailable` |
| Agent-Tools | Follow-up: prepare | `material` baut `kanaluebersicht` aus `kanal_ids` (Name, Laufzeit, Leistungen, ohne Preis); ohne gültige Kanäle `kanal_ids_missing`, `kanal_ids_invalid`, `kanal_not_found` oder `channels_unavailable` |
| Mail senden | Render mail | ohne Wert für `{{rueckruf}}` entfällt dessen Zeile, statt den Versand zu blockieren |

**Stand 2026-12-22, 18:41 Uhr (Freigabe Denis, Chat, 18:23 Uhr):** Schritt 1 erledigt. „Mail senden“ übernommen: Version `1381dbe6-20e6-4910-b265-76b78b1d10a8`, vorher `10c82f69-b0e7-4b47-96c5-416e805e84ba` (Rückweg), inaktiv, Code 9 von 9 gleich, kein Lauf. „Agent-Tools“ und Agents offen.

Reihenfolge, je Schritt mit eigenem „bestätige“: 1. Vorlage `material_v1` in Airtable (Text in [`airtable/mail-vorlagen.md`](../../airtable/mail-vorlagen.md), freigegeben von Denis am 2026-12-22, 17:53 Uhr), 2. „Mail senden“, dann „Agent-Tools“ nach n8n, 3. Agents deployen (Argument `kanal_ids`). Zwischen den Schritten geht die Mail wie heute nicht raus; Angebot und Zusammenfassung laufen durchgehend weiter. Rückfall: Quelltext von `main` vor #627 übernehmen und die alte Vorlage eintragen.

Geprüft: `agent/tests/test_mail_vorlagen.py`. Nicht geprüft: `validate_workflow` in n8n und ein echter Versand.

## Quelltext weiter als n8n: Sperrtage beim Zweittermin, Dateien nach der Zahlung (#639, 2026-12-22)

Nur Quelltext, **nicht in n8n übernommen**. Vorher konnte ein Zweittermin auf einen Sperrtag fallen, an dem der Dispatcher nicht wählt. Beim Formular suchte „File payload“ die Dateien in der Airtable-Antwort, dort gibt es keine; Dateien über 5 MB fielen ohne Meldung weg.

| Workflow | Node | Änderung |
| --- | --- | --- |
| Agent-Tools | Appointment: check slot | prüft `Config.sperrtage` wie beim Rückruf; Termin an einem Sperrtag → `outside_call_hours` |
| Nach Zahlung | Collect answers | liest die Dateien, weil nur hier das Formular der Input ist; merkt sich je fehlender Datei den Grund |
| Nach Zahlung | Build form | neuer Typ `bestaetigung`: ein Kästchen, immer Pflicht (#72) |
| Nach Zahlung | File payload | baut nur noch die Uploads daraus |
| Nach Zahlung | Task text | zählt gespeicherte und fehlende Dateien; kürzt nur die Antworten, Hinweis und Airtable-Link bleiben |
| Nach Zahlung | Task sent? | zusätzlicher Eintrag „Datei nicht gespeichert“ im Fehler-Log (Stufe `error`) mit Anzahl und Grund, ohne Dateinamen |

Die n8n-Version der Instanz ist nicht geprüft: Der neue Weg liest die Datei per Name und braucht 1.114.0 nicht (erst ab da nimmt `getBinaryDataBuffer` ein Dateiobjekt an).

Reihenfolge, je Schritt mit eigenem „bestätige“: 1. „Agent-Tools“, 2. „Nach Zahlung“, danach das Formular mit einer kleinen Testdatei und einer über 5 MB prüfen (Einreichung mit Testdaten). Beide Workflows hängen hier nicht voneinander ab, auch nicht vom Deploy der Agents. „Agent-Tools“ enthält auch die übrigen noch nicht übernommenen Änderungen, deren Reihenfolge gilt weiter. Rückfall: Quelltext von `main` vor #639 übernehmen.

Geprüft: `agent/tests/test_n8n_workflows.py`, `agent/tests/test_n8n_nach_zahlung.py`. Nicht geprüft: `validate_workflow` in n8n und ein echter Upload.

## Person will einen Menschen sprechen (#637, 2026-12-22)

**In n8n seit 2026-12-22, ca. 20 Uhr** (mit `61e8edc`, Abschnitt „Rückstand auf `main` `61e8edc` übernommen“), „Agent-Tools“ weiter inaktiv; am 2026-12-22, 23:52 Uhr in Version `ffe82616…` gelesen. Die Agents sind seit 19:35 und 19:37 Uhr damit deployt, also vor n8n; folgenlos, weil „Agent-Tools“ inaktiv ist. Kein neues Airtable-Feld und kein neuer Auswahlwert.

| Workflow | Node | Änderung |
| --- | --- | --- |
| Agent-Tools | Outcome: decide | `human_requested` sperrt den Lead (`Wählbar` aus, keine geplante Zeit, `Fehlernotiz` mit Frist), auch nach einem schon gespeicherten Ergebnis; frei gibt ihn nur ein Mensch; `dnc_requested` geht vor |
| Agent-Tools | Outcome: store call | `ignoreFields` um `_log` ergänzt |
| Agent-Tools | Outcome: human request, Outcome: log human request | neu, hinter „Outcome: update lead“: ein Eintrag je Lead im Fehler-Log (Stufe `error`, nur IDs und Lead-Link) |

Telegram und Mail verschickt „Alert“ (aktiv, unverändert): Der Eintrag steht vorher im Fehler-Log, und „Alert“ versucht es weiter, bis eine der beiden Nachrichten rausging.

Reihenfolge bei einer neuen Übernahme, je Schritt mit eigenem „bestätige“: 1. „Agent-Tools“, 2. Agents deployen. Umgekehrt ist es bei aktivem „Agent-Tools“ **nicht sicher**: Die alte Fassung kennt `human_requested` nicht und plant bei `callback_agreed` ohne Zeit einen Rückruf durch die Agentin in 7 Tagen. Rückfall: zuerst die Agents zurücksetzen, dann den Quelltext von `main` vor #637 übernehmen.

Geprüft: `agent/tests/test_human_request.py`. Nicht geprüft: `validate_workflow` in n8n und eine echte Meldung.

## Quelltext weiter als n8n: Aktionen im Angebot (#213, 2026-12-10)

Noch **nicht** in n8n übernommen. Übernahme nur nach „bestätige“ von Denis oder Adel.

- „Agent-Tools“: neue Nodes „Offer: find actions“ und „Channels: find actions“ (Tabelle `Aktionen`, nur `Aktiv`). `pickAktion` steht in `PRE` und wird von „Offer: calculate“ und „Channels result“ benutzt. „Offer: find channels“ liest zusätzlich `Art`.
- Regeln: `docs/contracts/tools-webhook.md`, Abschnitt „Aktionen“. Ohne Aktion bleibt alles wie bisher.
- Angebotsmail: Variable `{{rabatt}}`; die Zeile in `offer_v1` ist ein Vorschlag (`airtable/mail-vorlagen.md`).
- Heute gibt es keine Aktion in Airtable, also ändert sich nach der Übernahme nichts, bis jemand eine anlegt.

Rückfall: Quelltext von `main` vor #213 nach n8n übernehmen.

## Quelltext weiter als n8n: Kampagne am Lead (#215, 2026-12-10)

Noch **nicht** in n8n übernommen. Übernahme nur nach „bestätige“ von Denis oder Adel.

**Nachtrag 2026-12-10, 15:37 Uhr:** „Leads aus Firmen“ läuft in n8n mit dem Stand von `main` (`lead-core` `2026-12-10.7`), siehe „Grundbestand geladen“. Für die anderen Workflows gilt der Text unten weiter. Der erste Lauf danach (16:37 Uhr) hat keinem Lead eine Kampagne gegeben: Beide Kampagnen stehen auf „Entwurf“.

- „Leads aus Firmen“ liest neu `Kampagnen` (Status Aktiv oder Test) und aktive `Lead-Regeln` und gibt sie an `buildLeadRows` (`lead-core` `2026-12-10.2`).
- Eine Kampagne nimmt neue Leads, wenn sie läuft (Status `Aktiv`, `Test` nur für Testdaten; `Start` erreicht, `Ende` nicht vorbei) und mindestens eine aktive Lead-Regel passt: `Quellen` (leer = alle) enthält die Quelle einer Online-Anzeige, und das Alter der neuesten Anzeige liegt in `Anzeige Alter von/bis Tage`. Seit #216 prüft die Zuordnung auch Größe und Anzeigenzahl der Regel.
- Passen mehrere, gewinnt die kleinste `Priorität` (1 = zuerst, leer = zuletzt), dann die `Kampagnen-ID`.
- Neue Leads und bekannte Leads **ohne** Kampagne bekommen sie. Eine vorhandene Kampagne blieb hier noch; seit der Entscheidung vom 2026-12-22 wechselt ein Lead jederzeit nach Priorität (Abschnitt „Kampagnenwechsel und Höchstalter der Anzeige“).
- Passt keine Kampagne, bleibt `Leads.Kampagne` leer; der Dispatcher wählt den Lead dann nicht (#212).
- Dubletten-Schutz (Verknüpfung, Firmen-Schlüssel, Telefon) und DNC gelten wie bisher über alle Kampagnen.
- `lead-quellen.ts` und `anzeigentext-nachtragen.ts` sind nur neu erzeugt (gleiche Bibliothek), ihr Ablauf ist unverändert.

Bestand: Die echten Leads bekommen Kampagne 1 beim ersten Lauf nach der Übernahme, sobald Kampagne 1 mit einer Lead-Regel in Airtable steht (#211, #216). Der Lauf ist manuell und braucht ein eigenes „bestätige“.

Rückfall: Quelltext von `main` vor #215 nach n8n übernehmen.

### Frist nach dem Abruf je Lead-Regel (#215, 2026-12-11) – nur Quelltext

Entscheidung von Denis im Chat am 2026-12-11: Das Alter der Anzeige und die Frist nach dem Abruf sind zwei Fragen und werden je Kampagne beantwortet. Kampagne 1 nimmt Anzeigen bis 14 Tage, Kampagne 2 ab 90 Tagen, und in beiden bleibt ein Lead 30 Tage nach dem Abruf anrufbar. Damit sind „Weg 1“ und die Wege A bis D aus #215 überholt.

Vorher (`lead-core` bis `2026-12-10.13`): „Anzeige Alter bis Tage“ entschied zugleich, welche Anzeige zur Regel passt und ab wann die Daten als zu alt gelten; das Alter zählte am Tag der Bewertung; „aktiv am Rekrutieren“ galt fest 14 Tage nach dem letzten Abruf. Ein Lead der Kampagne 1 fiel deshalb wenige Tage nach dem Abruf aus der Regel und war nach 7 Tagen gesperrt, ein Lead der Kampagne 2 nach 14 Tagen.

Neu (`lead-core` `2026-12-11.4`, Eligibility `2026-12-11.1`): Feld `Lead-Regeln.Anrufbar Tage nach Abruf` (ganze Zahl 1 bis 90).

- **Überholt am 2026-12-22 (Entscheidung Denis):** Die Obergrenze „Anzeige Alter bis Tage“ zählt wieder am Tag der Bewertung, siehe „Kampagnenwechsel und Höchstalter der Anzeige“. Der Rest dieses Abschnitts gilt weiter, für das Alter also nur noch das Mindestalter.
- **Gesetzt:** Das Alter der Anzeige zählt am Tag, an dem sie zuletzt gesehen wurde (`adAge`, in `ruleFits` und bei `anzeige_zu_neu`). Die Regel nimmt keine Firma, deren Anzeigen länger als der Wert nicht gesehen wurden. `data_too_old` und das Fenster von „aktiv am Rekrutieren“ (`extractSignals`, `activeDays`) benutzen den Wert.
- **Höchstalter für Leads, die ihre Kampagne behalten (Graphify an PR #356; nachgezogen 2026-12-15, `lead-core` `2026-12-15.1`, Eligibility `2026-12-15.1`):** Wird eine Anzeige später erneut gesehen und ist dann älter als „Anzeige Alter bis Tage“, sperrt die Bewertung den Lead mit `anzeige_zu_alt`. Sonst bliebe er in einer Kampagne für frische Anzeigen anrufbar. Der Lead wechselt dabei nicht in eine andere Kampagne (offen: #215, #73 Punkt 10). TheirStack liest jede Anzeige einmal; dort tritt der Fall nicht auf. Der Fix lag seit dem 2026-12-11 nur auf dem Branch `fix/215-fristen-je-kampagne` (nach dem Merge von PR #356 gepusht) und kam nicht nach `main`; gefunden bei der Branch-Hygiene am 2026-12-15. Nicht nach n8n übernommen.
- **Leer oder ungültig** (0, negativ, über 90, keine ganze Zahl): alles wie vorher.
- **Anzeige ohne Veröffentlichungsdatum (Entscheidung Denis, 2026-12-11):** Verlangt die Regel ein Mindestalter, bekommt der Lead die Kampagne und geht mit dem Grund `ad_age_unknown` in die Prüfung (`needs_review`); ein Mensch sieht nach, wie alt die Anzeige ist, und gibt frei oder lehnt ab (#288). Eine Regel ohne Mindestalter nimmt die Anzeige ohne Prüfung (sie zählt als 0 Tage alt). Zu alte Daten sperren weiter. Nimmt eine Kampagne mit höherer Priorität den Lead so in die Prüfung, bekommt ihn keine andere. Voice Control zeigt den Grund in drei Sprachen (`dashboard/public/i18n.js`). Am 2026-12-11 hatte keine von 476 Anzeigen ein leeres Datum.
- **Randfälle (Graphify an PR #356):** Eine Anzeige ohne eigenes „zuletzt gesehen“ zählt am jüngsten Abruf der Firma, nie an heute. Das Alter ist nie negativ; das gilt auch ohne das Feld (vorher fiel eine Anzeige mit Datum nach dem Abruf aus einer Regel mit „von“ 0). Gezählt werden Kalendertage (Datum gegen Datum), damit ein Zeitstempel mit Zeitzone keinen Tag kostet; auch das gilt ohne das Feld.
- **„Anzeige Alter bis Tage“ leer:** Für die Zuordnung gilt dann weiter die Vorgabe von 30 Tagen, auch wenn „Anrufbar Tage nach Abruf“ gesetzt ist. Die zwei Felder beantworten verschiedene Fragen; eine ältere Anzeige passt nicht zur Regel, und der Lead bleibt ohne Kampagne.
- „Leads aus Firmen“ liest das Feld im Node „Lead-Regeln lesen“. Die Signale werden jetzt nach der Wahl der Regel berechnet.
- Die Signale beim Abruf (`lead-quellen.ts`, `lead-quellen-theirstack.ts`) und im Nachtrag sind unverändert; dort gibt es keine Regel. Diese drei Dateien sind nur neu erzeugt.
- Aufnahme neuer Kampagnen: Frage und Schlüssel `lead_regel.anrufbar_tage_nach_abruf`. Seit das Feld angelegt ist (2026-12-11), schreibt der Kampagnen-Import den Wert in die Lead-Regel (der Import ist in n8n inaktiv und bisher nur mit Testdaten gelaufen).
- Tests: `agent/tests/test_lead_rules.py`, Abschnitt #215.

**Der Dispatcher prüft das Alter nicht.** Er liest den gespeicherten `Eligibility Status`. Die Frist wirkt nur, wenn „Leads aus Firmen“ läuft; ohne neuen Lauf bleibt ein Lead über die 30 Tage hinaus wählbar. Offen, nicht Teil dieser Änderung.

**Schritte, jeder mit eigenem „bestätige“, in dieser Reihenfolge:**

1. **Erledigt am 2026-12-11, gegen 18:10 Uhr** (Freigabe von Denis im Chat): Feld `Anrufbar Tage nach Abruf` in `Lead-Regeln` angelegt (`fldEW1L1cdkiM36HA`), Feld-ID in `schema.json`.
2. **Erledigt am 2026-12-11, gegen 18:10 Uhr** (dieselbe Freigabe): Regel K1 „Anzeige Alter bis Tage“ 7 → 14 und 30 Tage anrufbar; Regel K2 „91 bis 180“ auf „von“ 90 und 30 Tage anrufbar; Regel K2 „60 bis 90“ `Aktiv` und `Scraping aktiv` aus. Nach dem Schreiben nachgelesen. Die Regeln heißen nicht mehr wie ihr Inhalt. Der Wert 14 gilt für K1 sofort auch für den TheirStack-Abruf und, solange n8n den alten Stand hat, als Grenze für zu alte Daten.
3. „Leads aus Firmen“ in n8n auf diesen Stand bringen und mit `main` vergleichen (`docs/runbooks/n8n-abgleich.md`).

Die Startwerte in `config/theirstack.json` (7, 60 bis 90, 91 bis 180) sind nicht geändert; maßgeblich sind die Regeln in Airtable.

## Stand in n8n: Übernahme vom 2026-12-18, 17:50–18:08 Uhr (#519, #520, #521, #522, #542, #543, #546)

Freigabe: Denis im Chat, 2026-12-18, 17:46 Uhr („bestätige“ zur Übernahme der Workflows und zum Deploy der Agents). Übernommen von Claude mit `update_workflow` (n8n-MCP), Quelltext von `main` `ee3edbc`. Nur übernommen: **nichts aktiviert, nichts veröffentlicht, nichts ausgeführt**, nichts in Airtable geschrieben. Bei aktiven Workflows ändert die Übernahme nur den Entwurf; die laufende Version bleibt, bis veröffentlicht wird. Uhrzeiten Europe/Sarajevo.

| Workflow | Version vorher | Entwurf nachher | Live-Version | Vergleich `compare_export.mjs` gegen `ee3edbc` |
| --- | --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` (inaktiv) | `e8255cdf` | `3adabb26` | keine | Code 8/8, Nodes 31/31, Verbindungen 30/30, Gruppen 5/5; nur Node-Notizen weichen ab |
| Fehler-Stopp `uXKc4PcGND3EImxI` (aktiv) | `31a12aa6` | `c778afaa` | `31a12aa6` (alt), seit 2026-12-21, 16:48 `c778afaa` | Code 2/2, Nodes 6/6, Verbindungen 5/5; nur Notiz an „Load config“ fehlt |
| Alert `0ClyhKXnoYzqQi3D` (aktiv) | `62d8a9a7` | `2dc3137a` | `62d8a9a7` (alt) | gleich |
| Inbound `jkSywgFAkTd5nmuJ` (aktiv) | `eb0267cf` | `98ded52b` | `eb0267cf` (alt), seit 2026-12-21, 16:42 `98ded52b` | Code 12/12, Nodes 37/37, Verbindungen 41/41; vier Gruppen nur in n8n (wie vorher). Enthält auch #214 (Kampagne im Inbound) |
| Agent-Tools `RxfOpzUAF6C7yyoa` (inaktiv) | `723ee4a5` | `89bb0bbf` | keine | Code 23/23, Nodes 64/64, Verbindungen 80/80, Gruppen 10/10; Credential „StepSales Google Calendar“ am Kalender-Node fehlt (fehlte schon vorher, Credential gibt es in n8n nicht) |
| Zahlung `w3giwJuK4l2xNV4D` (inaktiv) | `8f316a2c` | `48f82416` | keine | gleich (Code 22/22, Nodes 65/65, Verbindungen 70/70) |

**Nicht übernommen:** die Lead-Workflows („Leads aus Firmen“, „Lead-Quellen (TheirStack)“, „Lead-Quellen (Apify)“) mit dem neuen `lead-core` aus #515/#533. Ihre Code-Nodes sind für `update_workflow` zu groß; sie werden wie am 2026-12-16 über den Editor im Browser importiert. Am 2026-12-18 war kein Browser verbunden. Wählbare Nummern prüfen Dispatcher und Agent unabhängig davon (#515).

**Veröffentlichen** (eigenes „bestätige“): Fehler-Stopp und Alert sofort möglich. Inbound erst zusammen mit dem Deploy von `stepsales-inbound`, weil der Workflow `status` und `dnc` neu zurückgibt und Kandidaten ohne Personendaten liefert (#521). Dispatcher, Agent-Tools und Zahlung bleiben inaktiv bis zum Pilot.

**Rückweg:** in n8n die Version „vorher“ wiederherstellen (`get_workflow_history`).

### Inbound veröffentlicht (2026-12-21, 16:42)

Freigabe: Denis im Chat, 2026-12-21, 16:41 Uhr („bestätige“ zur Veröffentlichung von Inbound). Veröffentlicht von Claude mit `publish_workflow` (n8n-MCP), Version `98ded52b-6fe2-4775-986e-a89d3d317033`. Antwort von n8n: `published`, `liveVersionId` = `98ded52b`, Webhook-Trigger `activated`. Vorher Live-Version `eb0267cf` (2026-12-07).

- Zuvor deployt: `stepsales-inbound` Version `f7GSWrmBXB2J` von `main` `b6a235a` (2026-12-21, 16:21; [`docs/runbooks/deploy.md`](../../docs/runbooks/deploy.md)). Damit sind Agent und Workflow aus #521 gemeinsam live.
- `src/inbound.ts` ist seit dem Abgleich gegen `ee3edbc`/`3e82e50` unverändert (geprüft gegen `main`, 2026-12-21, 16:41); `inbound.ts` bettet `lead-core` nicht ein.
- Nicht geprüft: ein Lauf des Workflows. Der Inbound-Agent läuft im Web-Test-Modus und ruft n8n dort nicht auf; ein echter Aufruf kommt erst mit Telefonie-Betrieb.
- Rückweg: Version `eb0267cf-6a4d-4139-89c6-1abee1d7bfe2` mit `publish_workflow` (`versionId`) wieder veröffentlichen, nur nach „bestätige“.

### Fehler-Stopp veröffentlicht (2026-12-21, 16:48)

Freigabe: Denis im Chat, 2026-12-21, 16:47 Uhr („ja“ auf die Frage, ob `c778afaa` veröffentlicht werden soll). Veröffentlicht von Claude mit `publish_workflow`, Version `c778afaa-32fd-4b40-9068-6e7abe2c1e91` (#520, PR #537). Antwort von n8n: `published`, `liveVersionId` = `c778afaa`, beide Trigger `activated`. Vorher Live-Version `31a12aa6` (2026-12-03).

- `src/fehler-stopp.ts` ist seit `ee3edbc` unverändert (geprüft gegen `main`, 2026-12-21, 16:48). Beim Abgleich vom 2026-12-18 fehlte in n8n nur die Notiz an „Load config“.
- Nicht geprüft: ein Lauf. Der Workflow startet nur, wenn ein anderer Workflow mit Error-Workflow „Fehler-Stopp“ fehlschlägt.
- Rückweg: Version `31a12aa6-69b4-4681-b961-9a51ea99c148` wieder veröffentlichen, nur nach „bestätige“.

### Agent-Tools: Kalender-Credential gesetzt (2026-12-21, 16:04)

Am Node „Appointment: calendar event“ ist jetzt die Credential „StepSales Google Calendar“ (`bUdQ0yNQD3tca2vm`, Typ `googleCalendarOAuth2Api`) eingetragen. Laut Denis im Chat hat Adel das erledigt. n8n verzeichnet die neue Version `89d0ca8d-e396-4a8d-8dee-8fbe3cd0b868` von 16:04 Uhr mit dem Vermerk „Sonst keine Änderung“; davor war es `89bb0bbf`. Der Workflow bleibt inaktiv. Geprüft von Claude um 2026-12-21, 16:50 Uhr mit `get_workflow_details` und `get_workflow_history`, nur lesend.

- Damit gelten die Hinweise „Credential fehlt“ in den Tabellen oben und in der Credential-Liste nicht mehr.
- Nicht geprüft: ob die OAuth-Verbindung funktioniert und ob `Config.kalender_id` stimmt. Das zeigt erst ein Lauf von `schedule_second_call`, und Agent-Tools ist inaktiv.

### Agent-Tools übernommen: #523 und #438 (2026-12-21, 16:58 bis 17:01)

Freigabe: Denis im Chat, 2026-12-21, 16:56 Uhr („Freigabe“ auf die Frage nach der Übernahme von Agent-Tools). Übernommen von Claude mit `update_workflow` aus dem Quelltext von `main` `c8ca4dd` in drei Schritten und einer Korrektur an der Notiz. Vorher `89d0ca8d` (Kalender-Credential), danach `6edd85b8-18fe-4473-a6da-b2c3c742b662`; nach dem Graphify-Hinweis in PR #575 die Gruppe `send_payment_link` wieder mit „bestätigte Rechnungsanschrift“, Version `a727c335-0d31-45a4-ad08-4a48a071cef6`. Der Workflow bleibt **inaktiv**, nichts veröffentlicht, nichts ausgeführt.

- Neu: „Check call lead“, „Call matches lead?“ und „Respond mismatch“ zwischen „Find call“ und „Route by tool“ (#523, `call_lead_mismatch` für alle schreibenden Tools); „Channels: find statements“ zwischen „List active channels“ und „Channels result“ (#438, Tabelle `Marketing-Aussagen`); Feld `Leistungen` in „List active channels“.
- Neuer Code in „Follow-up: prepare“, „Appointment: check slot“, „Payment link: check“, „Payment link result“ und „Channels result“.
- Zwei Gruppenbeschreibungen (`kanaele_empfehlen`, `send_payment_link`) waren länger als die 145 Zeichen, die `update_workflow` annimmt. Sie sind im Quelltext gekürzt; ein Test prüft die Grenze für alle Workflows (`test_group_descriptions_fit_n8n_limit`).
- Abgleich nach `docs/runbooks/n8n-abgleich.md` gegen diesen Quelltext (2026-12-21, 17:02 Uhr): „Ergebnis: gleich“, Code-Nodes 24 von 24 gleich, Nodes 68/68, Verbindungen 84/84, Notizen 1/1, Gruppen 10/10. Die Credential „StepSales Google Calendar“ an „Appointment: calendar event“ ist erhalten.
- Nicht geprüft: ein Lauf. Agent-Tools ist inaktiv; die Pflichttests V10, V11, V12 und B01 (`docs/testing/CHANGE-RULES.md`) brauchen den Telefonie-Betrieb.
- Rückweg: Version `89d0ca8d-e396-4a8d-8dee-8fbe3cd0b868` wiederherstellen, nur nach „bestätige“.

## Quelltext weiter als n8n: Leistungen und Marketing-Aussagen in `kanaele_empfehlen` (#438, 2026-12-21)

Nur Quelltext, **nicht in n8n übernommen** und nichts aktiviert (erst nach „bestätige“). Airtable ist vorbereitet: Tabelle `Marketing-Aussagen` (`tbldRL9ECYi3fxhWK`) und `Kanäle.Leistungen` sind am 2026-12-21 angelegt und leer ([`airtable/schema.md`](../../airtable/schema.md)). Die Übernahme hängt nicht am Agent-Deploy: Der Agent reicht das Tool-Ergebnis unverändert durch, und solange nichts eingetragen ist, kommen `leistungen: []` und `aussagen: []`. Wie die Agentin eine Aussage sagt, steht noch nicht im Prompt (ADR-0038, Schritt E; Prompting Denis).

| Workflow | Node | Änderung im Quelltext |
| --- | --- | --- |
| Agent-Tools | List active channels | liest zusätzlich `Leistungen` |
| Agent-Tools | Channels: find statements (neu) | zwischen „List active channels“ und „Channels result“: `Marketing-Aussagen` mit `{Aktiv}`, `executeOnce`, `alwaysOutputData`, `onError: continueRegularOutput` (Tabelle nicht lesbar → Kanäle ohne Aussagen); Credential „StepSales Airtable“ |
| Agent-Tools | Channels result | je Kanal `leistungen` (höchstens 5 Zeilen) und `aussagen` (höchstens 2: `text`, `art`, `quelle`); Regeln im [Vertrag](../../docs/contracts/tools-webhook.md), Abschnitt „Leistungen und Marketing-Aussagen“ |

Damit hat „Agent-Tools“ im Quelltext einen Airtable-Node und eine Verbindung mehr als die Fassung in n8n; die Gruppe `kanaele_empfehlen` hat vier statt drei Nodes. Vor der Übernahme `validate_workflow`, danach Vergleich nach [`docs/runbooks/n8n-abgleich.md`](../../docs/runbooks/n8n-abgleich.md). Tests: `agent/tests/test_n8n_marketing_aussagen.py`.

## Quelltext weiter als n8n: `kanal_suchen`, Empfehlungsregeln, Listenpreis (#438, 2026-12-22)

**Am 2026-12-22 übernommen (15:08 Uhr) und der Agent deployt (16:16 Uhr)**, siehe „Agent-Tools und Leads aus Firmen übernommen“; der Workflow bleibt inaktiv. Reihenfolge war: zuerst „Agent-Tools“ übernehmen, dann den Agent deployen; der bisherige Workflow lehnt `kanal_suchen` mit `bad_request` ab. Neue Airtable-Felder, die Tabelle `Empfehlungsregeln` und die zwei Config-Schlüssel sind für die Übernahme nicht nötig ([`airtable/schema.md`](../../airtable/schema.md), Abschnitt „Kanal-Wissen“).

| Workflow | Node | Änderung im Quelltext |
| --- | --- | --- |
| Agent-Tools | Validate request, Route by tool | zehntes Tool `kanal_suchen` (Ausgang 9) |
| Agent-Tools | List active channels | keine Feldliste mehr, damit noch nicht angelegte Felder kein Fehler sind |
| Agent-Tools | Search: list catalog (neu) | ganzer Katalog für `kanal_suchen`, zwei Seiten; danach „Channels: find statements“ |
| Agent-Tools | Channels: options, Channels: rules table set? (neu) | nur mit gültiger ID in `Config.empfehlungsregeln_tabelle` weiter zu „Channels: find rules“ |
| Agent-Tools | Channels: find rules (neu) | `Empfehlungsregeln` mit `{Aktiv}`, Tabelle als Ausdruck, `onError: continueRegularOutput`; Credential „StepSales Airtable“ |
| Agent-Tools | Channels result | Empfehlung mit Berufsfeld und Regeln, Suche, Listenpreis mit Schalter `Config.kanal_listenpreis_nennen` |

Die Gruppe `kanaele_empfehlen` ist geteilt: „Kanäle auswerten“ gehört jetzt beiden Tools. Regeln im [Vertrag](../../docs/contracts/tools-webhook.md). Zu prüfen bei der Übernahme: Der Node „Channels: find rules“ bekommt die Tabellen-ID über einen Ausdruck; ein Lauf damit steht aus.

## Quelltext weiter als n8n: Bestätigung im Code, Anruf↔Lead, stille Fälle (#523, 2026-12-21)

Nur Quelltext, **nicht in n8n übernommen** und nichts aktiviert (erst nach „bestätige“). Reihenfolge: zuerst den Agent deployen, dann „Agent-Tools“ übernehmen, weil der Workflow Mails und Rechnungen ohne `email_confirmed` bzw. `purchase_confirmed` ablehnt und ein Agent-Stand vor #523 diese Kennzeichen nicht schickt ([Vertrag](../../docs/contracts/tools-webhook.md), „Bestätigung als Zustand“). „Nach Zahlung“ hängt nicht am Agent.

| Workflow | Node | Änderung im Quelltext |
| --- | --- | --- |
| Agent-Tools | Check call lead, Call matches lead?, Respond mismatch (neu) | zwischen „Find call“ und „Route by tool“: `call_lead_mismatch` für alle sieben schreibenden Tools |
| Agent-Tools | Follow-up: prepare | ohne `email_confirmed: true` → `email_not_confirmed` |
| Agent-Tools | Appointment: check slot | `email` ohne `email_confirmed: true` → `email_not_confirmed`, kein Termin |
| Agent-Tools | Payment link: check | ohne `purchase_confirmed: true` → `purchase_not_confirmed`; ohne `email_confirmed: true` → `email_not_confirmed`; Anschrift ohne `Rechnungsanschrift bestätigt am` → `billing_address_missing` |
| Nach Zahlung | Plan | Fehler-Log „Einladung nicht möglich“ und „Bestätigung nicht möglich“ (Lead fehlt oder steht nicht auf `paid`/`onboarding_pending`), „Veröffentlichung offen“ nach `Config.onboarding_publish_warn_days` (Standard 2) |
| Nach Zahlung | Mark payload, Log payload | je nicht verschickter Mail ein Eintrag „… blockiert“ mit dem Fehlercode von „Mail senden“ |
| Nach Zahlung | Task sent?, Task failed?, Form: write warning (neu) | nach „Send task“: scheitert Telegram oder fehlt `telegram_chat_id`, Eintrag „Telegram-Aufgabe gescheitert“ (Stufe `error`, „Alert“ meldet); die Dankesseite kommt trotzdem |

Die Einträge von „Plan“ und „Mark payload“ haben Stufe `warn` und werden wie „Angaben fehlen“ per Upsert über `Kurztext` geschrieben, also je Einreichung eine Zeile, solange der Zustand besteht. Annahme, nicht in n8n geprüft: Der Telegram-Node liefert bei Erfolg `ok: true` mit `result` und bei einem Fehler mit „continueRegularOutput“ ein Item mit `error`; „Task sent?“ wertet alles andere als gescheitert.

## Quelltext weiter als n8n: Inbound-Erkennung (#521, 2026-12-18)

Nur Quelltext, **nicht in n8n übernommen** (erst nach „bestätige“, zusammen mit dem Deploy des Inbound-Agenten, weil Agent und Workflow die neuen Felder `status`/`dnc` gemeinsam brauchen).

| Node | Änderung im Quelltext |
| --- | --- |
| Validate inbound | `caller_phone` und `formula_caller` (nur SIP-Anruferkennung); Firmensuche ohne Rechtsform |
| Lookup: find caller (neu) | eigene Suche nur über `formula_caller`, höchstens 2 Treffer, damit Firmen-Treffer den erkannten Lead nicht aus den 5 Plätzen von „Lookup: find leads“ drängen (Graphify, PR #538) |
| Lookup: build | `identified` nur über `caller_phone`; Kandidaten nur mit `lead_id`, `match: kandidat`, `firma`; neuer Hinweistext |
| `view` (PRE) | ohne `notizen_team` |
| Create: find by phone | sucht nur über `formula_caller` |
| Create: decide, call payload, result | geben `status` und `dnc` eines bestehenden Leads zurück |

## Quelltext weiter als n8n: stumme Agentin im eingehenden Anruf (#669, 2026-12-22)

Noch **nicht** in n8n übernommen. Übernahme nur nach „bestätige“ von Denis oder Adel.

- „Alert“, Node „Find calls without result“: liest zusätzlich Anrufe mit `no_answer`, deren Zusammenfassung mit „Agentin blieb stumm“ beginnt, und das Feld `Ergebnis`. „Collect alerts“ macht daraus einmal je Anruf den Eintrag „Agentin stumm · <Call-ID>“ (`error`). Kein neuer Node, keine zusätzliche Abfrage; `Leads` wird nicht geschrieben.
- Den Text schreibt der Agent, wenn ein Anrufer ab dem Verbinden mindestens 8 Sekunden nichts von der Agentin gehört hat (`SILENT_AGENT_AFTER_S` in `main.py`, Annahme) und auflegt. Das Ergebnis bleibt `no_answer`.
- **Grenze:** Ohne zugeordneten Lead meldet der Agent kein Ergebnis. Diese Anrufe erfasst der „Ergebnisabgleich“ als „Anruf ohne Ergebnis“, sobald er aktiv ist. Auflegen schon während der Zuordnung zählt seit #675 mit.
- Reihenfolge beliebig: Ohne den neuen Agent findet „Alert“ nichts, ohne den neuen „Alert“ steht der Hinweis nur am Anruf.
- Tests: `test_main_lifecycle.py`, `test_n8n_alert.py`.

Rückfall: Quelltext von `main` vor diesem PR übernehmen.

## Quelltext weiter als n8n: Lebenszeichen des Dispatchers (#536, 2026-12-22)

Der Alert-Teil ist **seit 2026-12-22 in n8n** (Version `e020d656`, zusammen mit #223), der Schlüssel `dispatcher_last_run` in Airtable angelegt (leer, gelesen am 2026-12-22). Der Dispatcher-Teil folgte am selben Tag:

**Dispatcher in n8n seit 2026-12-22, 18:48 Uhr** (Freigabe Denis, Chat, 18:23 Uhr): Version `20e4b07b-2554-4526-8c82-52372f0b0dd9`, vorher `5bdab6b1-29f1-487f-bc93-999a54276637` (Rückweg), inaktiv, kein Lauf. `compare_export.mjs`: Code 9/9, Nodes 33/33, Verbindungen 32/32, Gruppen 5/5 gleich; abweichend nur drei Node-Hinweise und die Notiz. Mit übernommen: #215, #224, #229, #536, #640.

Rest aus #520 (Befund M19, zweiter Teil): Ein Dispatcher, der gar nicht mehr läuft (deaktiviert, Fehler vor dem Error-Workflow, n8n-Ausfall), fiel bisher nicht auf.

| Workflow / Node | Änderung im Quelltext |
| --- | --- |
| Dispatcher / Heartbeat payload (neu, Code) | hängt als eigener Zweig an „Load config“, neben „Find offerable channels“ → „Gate“. Sucht den Eintrag `dispatcher_last_run` in der schon gelesenen Config und gibt `id` und `Wert` (jetzt, UTC, ISO 8601) aus. Fehlt der Eintrag, gibt der Node nichts aus und der Zweig endet |
| Dispatcher / Write heartbeat (neu, Airtable) | `update` auf `Config`, Abgleich über `id`, `onError: continueRegularOutput`. Schreibt bei **jedem** Lauf (Takt und Sofort-Lauf), auch wenn das Gate danach nichts durchlässt. Ein Fehler beim Schreiben bricht den Lauf nicht ab und löst keinen Fehler-Stopp aus |
| Dispatcher / Gruppe „Freigabe“, Notiz | um die beiden Nodes und einen Satz ergänzt |
| Alert / Collect alerts | prüft das Lebenszeichen, kein neuer Airtable-Node (liest `dispatcher_last_run` aus „Load config“). Notiz ergänzt |

Regeln in „Collect alerts“:

- Geprüft wird nur, wenn gewählt werden soll: `dial_enabled` genau `true`, heute ein Anruftag (`call_days`, nur Mo–Fr) und kein Sperrtag, Uhrzeit in `Config.timezone` zwischen `call_window_start` und `call_window_end`, höchstens aber 08:00 bis 18:00 Uhr (Takt des Dispatchers `*/2 8-17 * * 1-5`). Die ersten 10 Minuten nach Beginn zählen nicht.
- Lebenszeichen älter als 10 Minuten (`HEARTBEAT_MAX_MINUTES`; fünf ausgefallene Takte, zugleich der Takt von „Alert“), leer oder nicht lesbar → Eintrag `Dispatcher läuft nicht · <Datum>` mit Stufe `error`; „Alert“ meldet ihn per E-Mail und Telegram. Ein Eintrag je Tag; erkannt spätestens rund 20 Minuten nach dem letzten Lauf.
- Schlüssel fehlt in `Config` → Eintrag `Dispatcher-Lebenszeichen nicht eingerichtet` mit Stufe `warn`: steht im Fehler-Log, im Tagesbericht und in Voice Control, es geht keine Nachricht raus.
- Außerhalb der Anrufzeit oder bei `dial_enabled` ≠ `true`: keine Prüfung, kein Eintrag.
- Ein Wert in `call_window_start` oder `call_window_end`, der keine Uhrzeit ist, bricht „Collect alerts“ nicht ab (sonst käme gar kein Alert mehr); dann gilt 09:00 bzw. 17:00 Uhr. Das Gate des Dispatchers bricht bei so einem Wert selbst ab.
- Steht `dispatcher_last_run` versehentlich doppelt in `Config`, schreibt der Dispatcher jede Zeile; „Alert“ liest die letzte.

Kosten: eine Airtable-Anfrage mehr je Dispatcher-Lauf (300 Takte je Arbeitstag, rund 6.600 im Monat, dazu die Sofort-Läufe); `docs/runbooks/airtable-api-verbrauch.md` ist neu erzeugt.

Reihenfolge beim Ausrollen, jeder Schritt mit „bestätige“:

1. In Airtable `Config` den Eintrag `dispatcher_last_run` anlegen, `Wert` leer, mit Beschreibung („Schreibt der Dispatcher. Nicht von Hand ändern.“).
2. „Dispatcher“ nach n8n übernehmen. Solange er inaktiv ist, schreibt er nichts.
3. „Alert“ nach n8n übernehmen. „Alert“ ist aktiv: ab hier gilt die Prüfung. Solange `dial_enabled` = `false` ist, meldet sie nichts. Wird „Alert“ vor dem Dispatcher übernommen und steht `dial_enabled` auf `true`, kommt in der Anrufzeit der Alert „Dispatcher läuft nicht“.

Tests: `agent/tests/test_n8n_alert.py` (Abschnitt #536; auch die beiden Dispatcher-Nodes), `agent/tests/test_airtable_calls.py`. Nicht geprüft: `validate_workflow` in n8n und ein echter Lauf; dass ein zweiter Zweig an „Load config“ das Wählen nicht verzögert oder stört, ist aus dem Aufbau geschlossen (n8n arbeitet Zweige nacheinander ab), nicht gemessen. Runbook: [`kill-switch.md`](../../docs/runbooks/kill-switch.md), „Dispatcher läuft nicht“.

## Quelltext weiter als n8n: Kostendeckel im Alert (#223, 2026-12-22)

**In n8n übernommen und veröffentlicht am 2026-12-22** (Freigabe Denis im Chat, 14:51 Uhr): Version `e020d656-d812-450b-b5a9-1029b14b046d`, Stand `main` `9c8dc1d`, `compare_export.mjs`: gleich (Code 3/3, Nodes 15/15, Verbindungen 17/17). Erster Lauf 211523 um 15:00 Uhr: Erfolg, ohne Nachricht. Mit übernommen: #520 und der Alert-Teil von #536; dieser wirkt erst bei `dial_enabled` = `true`. **Vor dem Einschalten muss der Dispatcher mit #536 in n8n laufen**, sonst meldet der Alert „Dispatcher läuft nicht“. Eine echte Kostendeckel-Meldung ist live nicht gesehen. Entscheidung Denis, 2026-12-22, 13:30 Uhr: Ein erreichter Kostendeckel löst sofort eine eigene Meldung aus.

Vorher: „Alert“ meldete den Fall schon, aber als `Lead-Quellen (TheirStack) · Regel gestoppt · 1` mit der Kennung `monatsdeckel_erreicht`. Und weil „Planung melden“ je Lauf eine neue Zeile mit demselben `Kurztext` anlegt, hätte „Mark alerts sent“ ab dem zweiten Tag nur die älteste Zeile markiert (der Upsert über `Kurztext` ändert bei mehreren Treffern nur den ersten, nachgelesen im Quelltext des Airtable-Nodes): Die neue Zeile wäre alle 10 Minuten wieder gemeldet worden.

| Node in „Alert“ | Änderung im Quelltext |
| --- | --- |
| Collect alerts | erkennt in Zeilen von „Lead-Quellen (TheirStack)“ die Kennungen `monatsdeckel_erreicht` und `laufdeckel_zu_klein` und legt je Lead-Regel und Monat (Europe/Berlin) einen Eintrag `Kostendeckel erreicht · <Regel> · <JJJJ-MM>` bzw. `Kostendeckel zu niedrig · …` mit Stufe `error` an. Nennt eine Zeile nur Kostendeckel, wird sie abgehakt (`Alert gesendet`), nicht zusätzlich gemeldet; andere Gründe darin (z. B. `usd_je_credit_fehlt`, `monatsdeckel_fehlt`) kommen weiter in der alten Meldung |
| Find recent log | liest zusätzlich die eigenen Kostendeckel-Einträge der letzten 32 Tage, damit die Meldung im Monat nicht wiederkommt. Dieselbe Abfrage, kein weiterer Node |
| Mark sent payload, Mark alerts sent | markiert über die Datensatz-ID statt über `Kurztext` (`update`, Abgleich über `id`): genau die Zeilen, die in der Nachricht standen; neue Einträge über die ID, die „Write new log entries“ zurückgibt. Gilt für alle Alerts. Gibt es nichts zu senden, werden nur Kostendeckel-Zeilen abgehakt, deren Fall diesen Monat schon gemeldet ist |
| Anything to send? | neue Verbindung: Ausgang „false“ → „Mark sent payload“ |

Grenzen:

- „Sofort“ heißt: höchstens rund 10 Minuten, nachdem der Lead-Abruf den Stopp ins Fehler-Log geschrieben hat. Das geschieht beim ersten Start, den der Deckel verhindert, nicht schon im Lauf, der den Deckel aufbraucht; bei täglichem Zeitplan also am nächsten Tag. Früher ginge es nur mit einer Änderung an „Lead-Quellen (TheirStack)“ oder einer weiteren Abfrage auf `Quell-Läufe` (4.320 Anfragen im Monat).
- Kürzt der Deckel je Lauf nur die Zahl der Anzeigen, steht das nirgends im Fehler-Log und wird nicht gemeldet.
- Hand-Start: gemeldet, wenn der Grund in der Übersicht eines Schreiblaufs steht. „Nur zählen“ und ein Hand-Start, bei dem jede Regel gestoppt ist, schreiben nichts ins Fehler-Log.
- Die Apify-Quellen (Reserve) halten einen erreichten Deckel nicht fest; Apify beendet den Lauf selbst.
- Wird der Deckel im selben Monat erhöht und wieder erreicht, kommt keine zweite Meldung.

Kosten: kein weiterer Lesezugriff, weiter 4 Anfragen je ruhigem Lauf. An Tagen mit einem Stopp kommen einzelne Schreibzugriffe dazu (abgehakte Zeile, beim ersten Mal der neue Eintrag).

Übernahme (jeder Schritt mit „bestätige“):

1. Vergleich davor: In n8n ist die Version `62d8a9a7-5e9e-498c-a63d-974876d5927b` veröffentlicht; ihre Code-Nodes und Formeln gleichen `alert.ts` aus Commit `6a04bf3`. Der Entwurf `2dc3137a-c551-46b6-a226-8f976bc88e1d` gleicht `aebdaa9` (#520) und ist nicht veröffentlicht (beides gelesen am 2026-12-22). Wer den Stand aus #223 übernimmt, bringt also #520 und #536 mit; vorher die Reihenfolge in „Lebenszeichen des Dispatchers“ beachten.
2. Am bestehenden Workflow `0ClyhKXnoYzqQi3D` ändern: Code von „Collect alerts“ und „Mark sent payload“; Formel von „Find recent log“ und „Find calls without result“; „Mark alerts sent“ auf „Update“ mit Abgleich über `id`; Verbindung „Anything to send?“ (false) → „Mark sent payload“; Notiz. Credentials bleiben.
3. Mit `scripts/compare_export.mjs` gegen den Quelltext vergleichen, dann veröffentlichen.
4. Nächsten Lauf ansehen: ohne neue Fehler endet er nach „Collect alerts“, ohne Nachricht.

Rückfall: in n8n Version `62d8a9a7-…` wieder veröffentlichen (Quelltext `6a04bf3`). Im Repo ist der Stand vor dieser Änderung `4d1b5ba`.

Tests: `agent/tests/test_n8n_alert.py`, Abschnitt „Kostendeckel des Lead-Abrufs“; die Zeilen im Fehler-Log kommen dort aus dem echten Code von „Lead-Quellen (TheirStack)“. Nicht geprüft: `validate_workflow`, die Formel gegen Airtable, ein Lauf in n8n. „Lead-Quellen (TheirStack)“ ist inaktiv und kein Deckel gesetzt: Bis dahin kommt die Meldung nicht.

## Quelltext weiter als n8n: Fehlschläge, Fehler-Stopp und Alert (#520, 2026-12-18)

Nur Quelltext, **nicht in n8n übernommen** (Übernahme erst nach „bestätige“ von Denis oder Adel).

| Workflow / Node | Änderung im Quelltext |
| --- | --- |
| Dispatcher / Find calls today | liest zusätzlich `Ende` und `Ergebnis` |
| Dispatcher / Select calls | bricht ab, wenn die drei jüngsten abgeschlossenen Anrufe der letzten 30 Minuten alle `failed` sind und der jüngste höchstens 10 Minuten zurückliegt → Fehler-Stopp |
| Fehler-Stopp / Load config, Turn off dialing | je drei Versuche im Abstand von 3 s (`retryOnFail`), `onError: continueRegularOutput` |
| Fehler-Stopp / Build alert (neu) | Mail „Wählen gestoppt“ oder „WÄHLEN NICHT GESTOPPT – sofort handeln“, je nach Antwort von „Turn off dialing“ |
| Alert / Find calls without result | findet auch „von LiveKit-Ereignisse gesetzt“ |

Beim Übernehmen prüfen: Stehen `retryOnFail`, `maxTries` und `waitBetweenTries` an den beiden Airtable-Nodes des Fehler-Stopps in den Node-Einstellungen? `validate_workflow` hat den Aufbau am 2026-12-18 als gültig gemeldet; ob n8n die Werte übernimmt, ist nicht geprüft. Danach den Fehler-Stopp einmal mit einem ungültigen Airtable-Token auslösen (Verifikation aus #520).
## Quelltext weiter als n8n: Zeitbudget und Lead-Abfragen im Dispatcher (#519, 2026-12-18)

Nur Quelltext, **nicht in n8n übernommen** (Übernahme erst nach „bestätige“ von Denis oder Adel, zusammen mit #508, #515, #533).

| Node | Änderung im Quelltext |
| --- | --- |
| Reihenfolge | „Find campaigns“ läuft jetzt direkt nach „Find active calls“, vor den Lead-Abfragen |
| Lead filter (neu, Code) | baut aus den Kampagnen im Status `Aktiv` oder `Test` die Bedingung `OR(ARRAYJOIN({Kampagne})="…", …)`; ohne solche Kampagne `FALSE()` (fail-closed) |
| Find eligible leads | zusätzlich diese Bedingung; Sortierung `Anzeigen-Datum` absteigend, dann `Nächster Versuch`; weiter höchstens 50 Leads; ohne Treffer endet der Lauf wie bisher |
| Find priority leads (neu, Airtable) | dieselbe Formel plus „Rückruf vereinbart mit Datum“ oder Status `second_call_scheduled`; `alwaysOutputData`. „Select calls“ nimmt diese Leads zuerst und jeden Lead nur einmal |
| Select calls | setzt `selected_at` (UTC) je Auswahl |
| Verify and reserve, Confirm reservation | messen die halbe bzw. doppelte Wartezeit ab `selected_at` statt ab `started_at` des Gates ([ADR-0020](../../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md), Nachtrag) |

Annahme, beim Übernehmen prüfen: `ARRAYJOIN()` eines Verknüpfungsfelds liefert in einer Airtable-Formel den Wert des Primärfelds (`Kampagnen.Kampagne`). Gleich benannte Kampagnen würden beide gelesen; „Select calls“ ordnet weiter über die Record-ID zu, gewählt wird also nie ein Lead einer pausierten Kampagne. Hat eine pausierte Kampagne denselben Namen wie eine laufende, können ihre Leads die 50 Plätze von „Find eligible leads“ belegen (Graphify, PR #535). Abhilfe ohne Namensabgleich bräuchte ein Lookup-Feld `Kampagnen-ID` in `Leads` (Schema-Änderung in Produktion, nur nach „bestätige“). Bis dahin gilt: Kampagnennamen eindeutig halten.

## Signatur am Stripe-Webhook (#232, 2026-12-22, 13:41 Uhr)

Seit 2026-12-22 in n8n übernommen, samt Credential „StepSales Stripe Webhook Test“ an „Sign payload“ (22:35 Uhr); der Workflow ist inaktiv. Ohne Secret lehnt der Webhook jede Meldung ab.

| Zahlung / Node | Änderung |
| --- | --- |
| Stripe event | `rawBody: true` (Rohtext als Binary `data`) |
| Read signature, Sign payload, Check signature, Signature valid? (neu) | Header zerlegen, HMAC-SHA256 im Crypto-Node, Vergleich und Zeitgrenze (5 Minuten); sonst „Respond 400“ |
| Parse event | Event-ID aus dem signierten Rohtext statt aus `body` |

Geprüft: die neue Kette verkürzt mit `validate_workflow` (gültig), nicht der ganze Workflow; kein Aufruf in n8n.

## Quelltext weiter als n8n: Reihenfolge am Stripe-Webhook, Meldung bei Entwurf (#640, 2026-12-22)

Nur Quelltext, **nicht in n8n übernommen** (erst nach „bestätige“, zusammen mit der Signatur aus #232).

| Zahlung / Node | Änderung im Quelltext |
| --- | --- |
| Webhook: route, Ausgang `paid` | Reihenfolge Angebot → Lead → Zahlung (vorher Zahlung zuerst) |
| Webhook: route, Ausgang `mismatch`; Webhook: mismatch? (neu) | erst „Webhook: write log“, dann „Webhook: mark mismatch“ (vorher umgekehrt) |
| Invoice: prepare | `offer_not_open` nennt bei `draft` den fehlenden Versand, sonst den Status; Angebot `paid` → `already_paid`, auch bei noch offener Zahlung |

## Quelltext weiter als n8n: Rabatt-Deckel und Zahlung (#522, 2026-12-18)

Nur Quelltext, **nicht in n8n übernommen** (erst nach „bestätige“).

| Workflow / Node | Änderung im Quelltext |
| --- | --- |
| Agent-Tools / PRE, Offer: calculate, Packages result | Deckel über `capPct` (Komma, Prozentzeichen, 0–100, nicht lesbar = 0); `price_invalid` bei Endpreis ≤ 0 |
| Zahlung / Invoice: find payment, find follow-up | exakte Suche `FIND(',<id>,', ',' & ARRAYJOIN({Angebot}, ',') & ',')` |
| Zahlung / Invoice: prepare | zählt nur Zahlungen, die mit diesem Angebot verknüpft sind |
| Zahlung / Stripe: check mode (neu) | `livemode` des Kunden gegen `Testdaten`, vor „Stripe: create invoice“ |
| Zahlung / Invoice: recheck payment (neu) | liest die Zahlung vor dem Schreiben; schon gebucht → Status bleibt, Angebot bleibt `paid`, Lead unverändert |
| Zahlung / Invoice: update offer? (neu, #543) | Zeile zur Rechnung gibt es schon → kein Status an Zahlung, Angebot und Lead; nur der Webhook ändert sie |
| Zahlung / Invoice: store payment | Upsert über `Zahlungs-Ref` statt Neuanlage |
| Zahlung / Webhook: find payment, decide | bis 5 Zeilen; gleiche Zeilen derselben Rechnung zählen als eine |

## Quelltext weiter als n8n: Kampagnen im Dispatcher (#212, 2026-12-10)

**In n8n übernommen am 2026-12-11, 10:42 Uhr, inaktiv** (Versionsverlauf in n8n, gelesen 2026-12-14): Version `6387c8d0-0e8d-450c-8974-7dc517a565c7` „#212 Select calls und Build dispatch aus main, Gruppe Auswahl“, laut Beschreibung Code von „Select calls“ und „Build dispatch“ aus `main` `7473410` und die Gruppe „Auswahl“ mit den vier neuen Nodes. Der Workflow hat keine aktive (veröffentlichte) Version. Nicht enthalten ist der Hormon-Schalter aus #362 (gemergt 2026-12-13, nach der Übernahme). **Verglichen am 2026-12-14, 14:44 Uhr** (Version `90b24880-e0fe-483f-ad75-7c801425d49e`, inaktiv, gegen `main` `450a081`; Tabelle „Abgleich Gruppen und Credential-Namen“): „Select calls“ ist Zeichen für Zeichen gleich `main`, „Build dispatch“ gleich dem Stand von `fe1dd74` (#212); die vier neuen Nodes, die Formel von „Find eligible leads“, die Feldliste von „Find active calls“, alle Verbindungen und die fünf Gruppen sind gleich. Im Code fehlt gegenüber `main` nur, was nach #212 kam (#360). Außerhalb des Codes haben der Hinweis an „Select calls“ und die Notiz in n8n einen anderen Text als der Quelltext, und 43 im Quelltext gesetzte Parameter fehlen in n8n (Tabelle). Wer die Übernahme freigegeben hat, steht weder hier noch in #212. Veröffentlichen erst mit dem Agent-Deploy (#281), nach „bestätige“ von Denis oder Adel.

| Node | Änderung im Quelltext |
| --- | --- |
| Find active calls | liest zusätzlich `Kampagne` (Leitungen je Kampagne) |
| Find eligible leads | Formel verlangt `{Kampagne}!=''`: Leads ohne Kampagne werden nicht gelesen |
| Find campaigns, Find guides, Find actions, Find calls today | neu: `Kampagnen` und `Leitfäden` (Status Aktiv oder Test), aktive `Aktionen`, Anrufe der letzten zwei Tage mit Kampagne |
| Select calls | nur laufende Kampagnen mit gültigem Leitfaden; `Anteil Leitungen %` und `Tageslimit Anrufe` je Kampagne; gibt `campaign` und `campaign_record_id` weiter |
| Build dispatch | `campaign` in die Metadaten (Vertrag `docs/contracts/dispatch-metadata.md`); `Kampagne`, `Strategie`, `Prompt-Version` für **Anrufe**; ohne Kampagne Fehler (fail-closed) |

Folgen nach der Übernahme:

- Heute hat kein Lead eine Kampagne (`Leads.Kampagne` leer bis #215) und es gibt keine Kampagne und keinen Leitfaden (#211). Der Dispatcher wählt dann **niemanden**, auch keine Testdaten-Leads. Für einen Test braucht es eine Kampagne im Status `Test`, einen Leitfaden im Status `Test` und Testdaten-Leads mit dieser Kampagne.
- Der Agent muss mindestens den Stand aus #210 haben, sonst ignoriert er `campaign`. Umgekehrt wählt ein Agent mit #210 keinen echten Lead, solange der alte Dispatcher läuft.
- Ein Leitfaden mit ungültigen Feldern (zu lang, `Einwände` ohne `=>`, Rabatt-Modus nicht freigegeben) wird still übergangen; die Leads seiner Kampagne werden dann nicht gewählt. Eine Meldung dafür gibt es noch nicht.
- Je Lauf vier Airtable-Abfragen mehr.

Rückfall: Quelltext von `main` `75f5285` (vor #212) nach n8n übernehmen.

Geprüft: `agent/tests/test_n8n_dispatcher_kampagne.py` (neu), angepasste Dispatcher-Tests in `test_n8n_workflows.py` und `test_n8n_anzeige.py`, Dashboard-Tests.

## Sofort nachfüllen und Obergrenze der Leitungen (ADR-0020, 2026-12-01, #59)

Seit 2026-12-02 in n8n übernommen (siehe „Stand in n8n“). Entscheidung und Begründung: [ADR-0020](../../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md).

| Workflow | Änderung im Quelltext |
| --- | --- |
| Dispatcher | zweiter Auslöser „On call ended“ (Execute Workflow Trigger); der Cron bleibt |
| Dispatcher | „Gate“: Leitungen = `min(max_parallel_calls, max_parallel_hard_limit)`, Standard-Deckel 3, nie über 20; gibt `started_at` und `settle_seconds` aus |
| Dispatcher | „Verify and reserve“ schreibt die Kennung `Leads.Reservierung` und reserviert nichts, wenn der Lauf schon zu lange braucht |
| Dispatcher | neu „Settle“ (Wait), „Re-check kill switch“ (liest `dial_enabled` nach dem Warten erneut) und „Read reservations“ (alle laufenden Reservierungen); „Confirm reservation“ (Code) ersetzt „Read reservation back“ und die Abzweigung „Reservation confirmed?“ |
| Agent-Tools | neu „Outcome: refill lines“ nach „Outcome: update lead“: startet den Dispatcher, wartet nicht, Fehler ohne Wirkung auf die Antwort. Steht außerhalb der Gruppe `log_call_outcome` |

Geprüft: Tests in `agent/tests/test_n8n_workflows.py` (Deckel, zwei Läufe auf demselben Lead in beiden Schreibreihenfolgen, zwei Läufe auf verschiedenen Leads bei einer Leitung, langsamer Lauf, Stopp während der Wartezeit, Verdrahtung). `validate_workflow` (n8n-MCP, 2026-12-01): Dispatcher-Quelltext gültig, 25 Nodes. Für Agent-Tools wurde nur der neue Node mit seiner Verdrahtung als Ausschnitt validiert, nicht die ganze Datei.

Übernahme nach n8n, Stand 2026-12-02:

1. Erledigt. Airtable: Feld `Leads.Reservierung` (einzeiliger Text) angelegt; `airtable/schema.json` nachgezogen. `Config.max_parallel_hard_limit` nicht angelegt (es gilt 3).
2. Erledigt. Dispatcher aus dem Quelltext aktualisiert; nur Agent-Tools darf ihn aufrufen.
3. Erledigt. Agent-Tools aus dem Quelltext aktualisiert (ohne `validate_workflow` für die ganze Datei, geprüft durch Vergleich nach der Übernahme).
4. Offen, eigene Freigabe. Die vier Prüfungen aus ADR-0020 („Vor der Aktivierung zu prüfen“) mit Testdaten ausführen und die Laufzeiten der Airtable-Nodes notieren.
5. Offen, eigene Freigabe. Dashboard deployen, damit es dieselbe Leitungszahl zeigt wie der Dispatcher.


## Rückfall bei Anrufen ohne Ergebnis (#201, 2026-12-09)

Neuer Workflow „StepSales – LiveKit-Ereignisse“ (`src/livekit-ereignisse.ts`). Endet ein Anruf ohne `log_call_outcome` (Absturz, Abbruch), blieb die Leitung bis zum Ablauf der Reservierung belegt (bis 20 Minuten), bis der Ergebnisabgleich den Anruf fand. Jetzt:

1. LiveKit schickt `room_finished` an `/webhook/stepsales-livekit`. n8n antwortet sofort mit 200.
2. „Hash body“ bildet den SHA-256 des Rohtexts; „Check event“ lässt nur `room_finished` zu Räumen `call-<Lead>-<Kennung>` durch (Simulationen und andere Räume: nichts).
3. „Verify signature“ prüft das JWT (HS256, gleiche Credential wie der Dispatcher), „Check signature“ vergleicht den Claim `sha256` mit der Prüfsumme.
4. 15 Sekunden warten, damit ein gerade laufendes `log_call_outcome` fertig wird.
5. Trägt der Lead noch genau diese `Reservierung` und hat der Anruf kein `Ergebnis`: `Reserviert bis` leeren, `Wählbar = false`, `Fehlernotiz`; Anruf `failed`. Dann den Dispatcher starten (wie „Outcome: refill lines“). Direkt vor dem Schreiben werden Anruf und Lead noch einmal gelesen („Confirm still open“), damit ein spät angekommenes Ergebnis nicht als `failed` überschrieben wird (Graphify, PR #202). Seit #282 wird zuerst der Anruf auf `failed` gesetzt und danach der Lead neu gelesen („Still reserved?“). `log_call_outcome` leert `Reserviert bis`; ist die Reservierung jetzt weg, kam das Ergebnis im Restfenster an: der Lead wird nicht gesperrt, und ein Fehler-Log-Eintrag (Stufe `warn`, „Ergebnis evtl. überschrieben · <Call-ID>“) bittet um Prüfung des Anrufs. Kommt das Ergebnis erst nach dem Markieren, überschreibt es `failed` selbst (Upsert über Call-ID). Airtable kennt kein bedingtes Schreiben; still verloren geht so kein Ergebnis mehr. Übernahme nach n8n erst nach „bestätige“.
6. Mit Ergebnis ist die Reservierung schon weg: nichts zu tun.

Geprüft: `agent/tests/test_n8n_livekit_ereignisse.py`; `validate_workflow` (n8n-MCP) gültig.

Übernahme nach n8n (nach „bestätige“):

1. Workflow aus dem Quelltext anlegen, Zeitzone Europe/Berlin, Error-Workflow Fehler-Stopp.
2. Am Dispatcher „This workflow can be called by“ um diesen Workflow ergänzen.
3. In LiveKit Cloud (Projekt StepSales, Settings → Webhooks) die URL eintragen, signiert mit dem API-Key `Config.livekit_api_key`. Die Credential „StepSales LiveKit“ muss das zugehörige Secret haben (Adel).
4. Test: Testanruf ohne Ergebnis beenden → Lead frei und gesperrt, Anruf `failed`, Dispatcher-Lauf sichtbar.

Abschalten: Workflow deaktivieren. Dann gilt wieder der Ergebnisabgleich.

### Sperrwunsch, dessen Meldung nicht ankam (#532, 2026-12-22)

**In n8n seit 2026-12-22, inaktiv (Freigabe Denis im Chat, gegen 16:08 Uhr):** „LiveKit-Ereignisse“ Version `2fe39083-68e3-423c-81ed-82a64e68f825`, vorher `f17c95fd-dd16-4573-a13e-546bd8ebfc03` (Rückweg). Code 12/12, Nodes 35/35, Verbindungen 38/38 gleich. Abweichend: Die Notiz am Node „Check event“ und die drei Gruppen fehlen, weil n8n die Gruppe „Sperrwunsch“ ablehnt (kein einzelner Ein- und Ausgang); das ändert nur die Ansicht. Offen: Webhook in LiveKit Cloud, Veröffentlichen, Testanruf.

Der Agent legt bei jedem erkannten Sperrwunsch `dnc_pending` in den Raum-Metadaten ab ([Vertrag](../../docs/technik/04-vertraege.md#livekit-webhook-livekit--n8n)). „Check event“ lässt damit auch Inbound-Räume durch; ihr Name (enthält die Rufnummer) wird nicht weitergegeben. Nach der Signaturprüfung und 15 Sekunden Wartezeit verzweigt „DNC pending?“:

1. „DNC: find call“ und „DNC: find leads“ lesen den Anruf und den Lead aus Merkmal und Anruf. Nennen beide verschiedene Leads, werden beide gesperrt.
2. „DNC: decide“: `DNC` am Lead und `dnc_requested` am Anruf vorhanden → nichts. Liegt `Ende` 24 Stunden oder länger zurück → nichts, damit eine von Hand aufgehobene Sperre bleibt.
3. Sonst zuerst der Lead (`DNC` an, `Wählbar` aus, Rückruf und nächster Versuch leer, Status `dnc` außer bei zahlenden Kunden), dann der Anruf (`dnc_requested`, Hinweis in der Zusammenfassung), dann `Fehler-Log` mit Stufe `error`, dann der Dispatcher. Der Alert meldet jeden offenen `error`-Eintrag; `alert.ts` ist unverändert.
4. Scheitert das Sperren, bricht der Lauf ab, und der Fehler-Stopp schaltet das Wählen ab.

Geprüft: `agent/tests/test_dnc_pending.py`. Übernahme nach „bestätige“: Agents deployen, Workflow übernehmen und veröffentlichen, Webhook in LiveKit Cloud eintragen (Schritte oben), dann mit einem Testanruf prüfen, dass `room.metadata` in `room_finished` ankommt.

Stand in n8n (2026-12-09, „bestätige“ Adel):

- Angelegt als `xuCd3R8o3PcI3Rjp` aus `f7da163`. n8n hatte automatisch Lina-Credentials zugewiesen; von Hand umgestellt auf „StepSales Airtable“ (`4mKooIbYfKHIPPlE`) und „StepSales LiveKit“ (`fn378RXRbZDJUJCz`). Zeitzone Europe/Berlin, Timeout 120 s, Error-Workflow Fehler-Stopp, drei Gruppen.
- Dispatcher: `callerIds` = `RxfOpzUAF6C7yyoa,xuCd3R8o3PcI3Rjp`. Der Dispatcher bleibt unveröffentlicht.
- **Nicht veröffentlicht.** n8n lehnt das ab, solange der aufgerufene Dispatcher nicht veröffentlicht ist. Veröffentlichen zusammen mit dem Dispatcher beim Go-Live (#180). Erst danach in LiveKit Cloud den Webhook eintragen; vorher liefert die URL 404.

## Stand in n8n: Abgleich mit dem Quelltext (2026-12-10, #283)

Wiederholen: [`docs/runbooks/n8n-abgleich.md`](../../docs/runbooks/n8n-abgleich.md), Skript [`scripts/compare_export.mjs`](scripts/compare_export.mjs). Die jüngste Tabelle steht oben; die erste („Erster Abgleich“) bleibt darunter als Beleg.

### Übernahme #578/#580 in Dispatcher und Inbound (2026-12-21, 22:53 Uhr)

Freigabe: Denis im Chat, 2026-12-21 („bestätige“ für Deploy und n8n-Übernahme). Stand von `main`: `feb9646`; letzter Commit beider Quelldateien `29f912d` (PR #581, #578/#580). Übernommen mit `update_workflow` (n8n-MCP), **nur der Code von vier Nodes**; nichts veröffentlicht, nichts aktiviert, nichts ausgeführt, nichts in Airtable geschrieben. Uhrzeiten Europe/Sarajevo.

| Workflow | Stand in n8n | Version in n8n vorher → nachher | Commit des Quelltexts | Ergebnis | Verglichen |
| --- | --- | --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` | inaktiv | `262fda23-6b1d-446d-8603-88ebaa15cd4d` → `5bdab6b1-29f1-487f-bc93-999a54276637` | `29f912d` (#580) | **Code 8 von 8 gleich**, Nodes 31/31, Verbindungen 30/30, Notiz 1/1, Gruppen 5/5. Offen bleiben **3 Abweichungen, keine im Code**: `notes` an „Find eligible leads“ (fehlt in n8n), „Find calls today“ und „Select calls“ (älterer Text; das MCP kann `notes` an einem bestehenden Node nicht setzen) | 2026-12-21, 22:53 |
| Inbound `jkSywgFAkTd5nmuJ` | **aktiv**, live weiter `98ded52b-…` | `98ded52b-6fe2-4775-986e-a89d3d317033` → `0aaf495a-c7c9-4e0d-afa9-73a17ea93cfc` | `29f912d` (#580) | **Code 12 von 12 gleich**, Nodes 37/37, Verbindungen 41/41, Notiz 1/1. Offen bleiben **4 Abweichungen, keine im Code**: die Gruppen „Gemeinsam“, „lookup_caller“, „link_inbound_call“ und „create_inbound_lead“ nur in n8n. **Nur der Entwurf ist geändert — die laufende Version bleibt `98ded52b-…`**; Veröffentlichen ist ein eigener Schritt | 2026-12-21, 22:53 |

**Was übernommen wurde** — nur der Code dieser vier Nodes, sonst nichts:

| Node | vorher → nachher | Prüfsumme nachher |
| --- | --- | --- |
| Dispatcher „Build dispatch“ | 3103 → 3356 Zeichen | `12d553f2…` = Quelltext |
| Inbound „Lookup: build“ | 9854 → 9853 Zeichen | `0dcc44ea…` = Quelltext |
| Inbound „Link: build“ | 8416 → 8415 Zeichen | `feffbcc9…` = Quelltext |
| Inbound „Create: call payload“ | 8167 → 8166 Zeichen | `a962436d…` = Quelltext |

Der neue Code wurde aus der Definition in n8n gebaut (gezielte Ersetzung), **vor** dem Schreiben im Speicher geprüft und erst danach geschrieben. Der Vergleich der SHA-256 nach dem Schreiben ist der Beleg, dass er zeichengleich mit dem Quelltext ist; `compare_export.mjs` bestätigt es danach für den ganzen Workflow.

**Warum genau diese vier Nodes:** der Abgleich vor der Übernahme zeigte im Dispatcher **eine** Code-Abweichung („Build dispatch“) und im Inbound **drei** („Lookup: build“, „Link: build“, „Create: call payload“). Die `call_days`-Prüfung aus #529 und das Modell aus #549 steckten bereits in n8n (letzter Dispatcher-Takeover `2026-12-19T00:08:09Z`, #529 gemergt `2026-12-19T00:07:35Z`).

**Beobachtung:** `update_workflow` meldete für den Inbound die Warnung `TOP_LEVEL_ITEMS_OVER_CEILING`. Sie ist nirgends dokumentiert und betrifft den Quelltext genauso — der Code ist nach der Übernahme zeichengleich. Ob sie schon vorher auftrat, ist **nicht geprüft**.

### Abgleich Gruppen und Credential-Namen (2026-12-14, 14:44 Uhr, #334, #335)

Nur gelesen: in n8n wurde nichts geändert, nichts veröffentlicht, nichts aktiviert und nichts ausgeführt. Stand von `main`: `450a081`. n8n gelesen am 2026-12-14 zwischen 14:43 und 14:47 Uhr (Europe/Sarajevo): `search_workflows`, je Workflow `get_workflow_details` und `get_workflow_history`, dazu `list_credentials`. Jeder Workflow lief mit `scripts/compare_export.mjs` gegen seine Quelldatei auf diesem Stand. Anlass: das offene Kriterium aus #334 (Gruppen in „Löschfrist Leads“ und „LiveKit-Ereignisse“) und das aus #335 (Credential-Namen in „LiveKit-Ereignisse“ und „Zahlung“). Die übrigen fünf Workflows sind mitgelaufen, weil #281 ihren Stand braucht.

| Workflow | Stand in n8n | Version in n8n (gespeichert) | Commit des Quelltexts | Ergebnis | Verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Löschfrist Leads `uacEgAhxJw4RBGwt` | inaktiv | `84958b26-8fbb-4f40-b33c-25755ae3c35e` (2026-12-14, 13:25, „PR #379 Löschfrist – Parameter bereinigt“) | `767a018` (2026-12-14, 12:08, #257) | Code 3 von 3 gleich, Nodes 12/12, Verbindungen 12/12, Notiz 1/1, **Gruppen 1/1, keine Abweichung bei „Gruppen“**. Eine Abweichung: Der Hinweis (`notes`) an „Find leads“ fehlt in n8n (bekannt, Abschnitt „Stand in n8n: Löschfrist aus PR #379“). Skript-Ende `1` | 2026-12-14, 14:44 |
| LiveKit-Ereignisse `xuCd3R8o3PcI3Rjp` | inaktiv | unverändert `f17c95fd-dd16-4573-a13e-546bd8ebfc03` (2026-12-10, 18:19) | `b74dc94` (2026-12-11, 13:40, #335) | Code 8 von 8 gleich, Nodes 23/23, Verbindungen 23/23, **Gruppen 3/3, keine Abweichung bei „Gruppen“ und keine bei „Credentials“**. Eine Abweichung, vom Skript als zwei Meldungen gezählt: Text der Notiz (in n8n steht dort noch der alte Credential-Name „StepSales LiveKit (Dispatcher)“). Skript-Ende `1` | 2026-12-14, 14:44 |
| Zahlung `w3giwJuK4l2xNV4D` | inaktiv | unverändert `8f316a2c-1129-4de3-a441-891bd03ff283` (2026-12-08, 12:02) | `b74dc94` (2026-12-11, 13:40, #335) | **gleich:** Code 21 von 21, Nodes 62/62, Verbindungen 66/66, Notiz 1/1, keine Gruppen; keine Abweichung bei „Credentials“. Skript-Ende `0` | 2026-12-14, 14:44 |
| Dispatcher `24V2NkLhWgBrSgWW` | inaktiv | `90b24880-e0fe-483f-ad75-7c801425d49e` (2026-12-14, 13:13, „Security fixes PR #381“) | `feaa975` (2026-12-14, 11:49, #232) | Code 5 von 7 gleich, Nodes 29/29, Verbindungen 28/28, Gruppen 5/5, keine Abweichung bei „Credentials“. **Quelltext weiter als n8n:** „Gate“ und „Build dispatch“ stehen in n8n ohne den Hormon-Schalter aus #360; jede Zeile ihres Codes in n8n steht auch im Quelltext (N3 aus #232 ist in „Gate“ enthalten, „Build dispatch“ ist der Stand von `fe1dd74`, #212). „Select calls“ ist gleich `main` (9.451 Zeichen, SHA-256 `d5a1e5f2…b6ae29d`). Dazu 43 Parameter, die im Quelltext ausdrücklich gesetzt sind und in n8n fehlen (`authentication`, `resource`, `mode`, `returnAll`, `operation`, `misfirePolicy`, `contentType`) oder dort als leeres `options` stehen, der Hinweis an „Select calls“ und der Text der Notiz. Skript-Ende `1`, 48 Meldungen | 2026-12-14, 14:44 |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | inaktiv | `5a557864-b4d8-44f5-8fe4-37cb4854a397` (2026-12-15, 12:22; vor der Übernahme `18fa6acc-066f-4832-a232-2d078fe47e48`) | `c3dde31` (2026-12-15, #215) | **6 Abweichungen**, verglichen mit `main` `b83c234`: Code 14 von 14 gleich, Nodes 51/51, Verbindungen 57/57, Notiz gleich. Abweichend: Credential an „Start per Webhook“ (n8n „StepSales Tools Secret“, Quelltext „StepSales Scraping Secret“, die es nicht gibt) und alle fünf Gruppen (n8n lehnt sie ab). Siehe „Übernahme nach n8n am 2026-12-15“ im Abschnitt zur Scraping-Steuerung. **Seit 12:40 Uhr** Version `21f3497c-b73b-4c6c-ac14-bac55236b5bd` mit den acht neu geschnittenen Gruppen: nur noch **1 Abweichung** (die Credential) | 2026-12-15, 12:41 |
| Inbound `jkSywgFAkTd5nmuJ` | **aktiv**, `activeVersionId` gleich `versionId` | unverändert `eb0267cf-6a4d-4139-89c6-1abee1d7bfe2` (2026-12-07, 01:25) | `ac37b15` (2026-12-13, 03:04, #360) | **Quelltext weiter als n8n:** Code 8 von 12 gleich, drei Nodes und fünf Verbindungen nur im Quelltext (#214, #360). Gegen den Quelltext von `dc1b6ab` (vor #214): Code 12 von 12 gleich, abweichend nur die vier Gruppen, die nur in n8n stehen. Skript-Ende `1` | 2026-12-14, 14:47 |
| Agent-Tools `RxfOpzUAF6C7yyoa` | inaktiv | unverändert `eaa90b4c-5f28-433e-91f5-0e25521da9d5` (2026-12-08, 12:01) | `b1c3a87` (2026-12-10, #213) | **Quelltext weiter als n8n:** Code 14 von 23 gleich, zwei Nodes und sechs Verbindungen nur im Quelltext (#213). Gegen den Quelltext von `95ebb57` (vor #213): Code 22 von 23 gleich; abweichend „Channels result“ (Regex-Bereich als Zeichen statt als Escape, bekannt seit 2026-12-07) und die fehlende Credential an „Appointment: calendar event“ („StepSales Google Calendar“ ist in n8n nicht angelegt). Skript-Ende `1` | 2026-12-14, 14:47 |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | inaktiv | unverändert `572643d8-d071-4560-b3f3-8254a5ab632a` (2026-12-14, 12:35) | `0ae0613` (2026-12-14, 14:01, #387) | **Quelltext weiter als n8n:** Code 2 von 3 gleich, „Leads berechnen“ weicht ab (`lead-core` aus #387). Gegen den Quelltext von `9962d09`: Code 3 von 3 gleich, abweichend nur die Gruppe „Lesen“ in n8n. Skript-Ende `1` | 2026-12-14, 14:47 |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | inaktiv | unverändert `140538c7-8a66-44e4-bb5f-dd7aaa035fb7` (2026-12-10, 21:20) | `0ae0613` (2026-12-14, 14:01, #387) | **Quelltext weiter als n8n:** Code 3 von 5 gleich („Aufbereiten“, „Läufe vorbereiten“). Gegen den Quelltext von `6291dbd`: Code 5 von 5 gleich; es bleiben 21 Parameter, die im Quelltext gesetzt sind und in n8n fehlen, und die Gruppe „Abruf“ mit anderen Nodes. Skript-Ende `1` | 2026-12-14, 14:47 |

**Wie verglichen**

- Fünf Antworten von `get_workflow_details` (Zahlung, Lead-Quellen TheirStack, Agent-Tools, Leads aus Firmen, Lead-Quellen Apify) hat das Werkzeug selbst als Datei abgelegt. Die übrigen vier (Löschfrist Leads, LiveKit-Ereignisse, Dispatcher, Inbound) kamen als Text; sie wurden per Skript unverändert aus dem Protokoll der Sitzung in Dateien außerhalb des Repos geschrieben, nicht von Hand übertragen. Die Zahl der Nodes stimmt je Workflow mit `nodeCount` überein (13, 24, 63, 30, 29, 34, 63, 14, 15; die Notiz zählt mit).
- Ältere Stände einer Quelldatei (`git show <commit>:…`) lagen nur für den Lauf im Arbeitsverzeichnis und sind wieder gelöscht.
- Credentials: `list_credentials` nennt „StepSales LiveKit“ (JWT) und „StepSales Stripe Test“ (Stripe API); eine Credential mit dem Namen „StepSales LiveKit (Dispatcher)“ oder „StepSales Stripe“ gibt es in n8n nicht. In den gelesenen Definitionen tragen „Verify signature“ (LiveKit-Ereignisse) und „Create LiveKit token“ (Dispatcher) „StepSales LiveKit“, die acht Stripe-Nodes in „Zahlung“ „StepSales Stripe Test“.
- Einstellungen gegen die Übersicht: unverändert (Löschfrist: Europe/Berlin, kein Error-Workflow; LiveKit-Ereignisse: Europe/Berlin, Timeout 120 s, Error-Workflow Fehler-Stopp; Zahlung: Europe/Berlin, aufrufbar nur von Agent-Tools; Dispatcher: Europe/Berlin, Timeout 90 s, Error-Workflow Fehler-Stopp, aufrufbar von Agent-Tools und LiveKit-Ereignisse).
- **Nicht geprüft:** ob die 43 fehlenden Parameter im Dispatcher und die 21 in „Lead-Quellen (Apify)“ jeweils dem Standardwert von n8n entsprechen. Ein Lauf ist nicht Teil dieses Abgleichs.

**Ergebnis in einem Satz:** Bei „Gruppen“ gibt es in „Löschfrist Leads“ und „LiveKit-Ereignisse“ keine Abweichung mehr (#334), bei „Credentials“ keine in „LiveKit-Ereignisse“, „Zahlung“ und Dispatcher (#335); sechs Workflows sind hinter `main`, weil gemergter Quelltext nicht übernommen ist (Dispatcher #360, Lead-Quellen TheirStack #217 und #325, Inbound #214 und #360, Agent-Tools #213, Leads aus Firmen und Lead-Quellen Apify #387), die Übernahme steht in #281, #367, #217 und #325.

### Übernahme Tagesbericht (2026-12-14, 13:23 Uhr, #223, #233, #224)

Freigabe: „bestätige“ von Adel am 2026-12-14 (Chat), für die Übernahme von „StepSales – Tagesbericht“ nach n8n samt Veröffentlichen. Stand von `main`: `39a0e06`. Geändert wurde nur dieser eine Workflow; in Airtable wurde nur gelesen (Schema), nichts ausgeführt.

| Workflow | Stand in n8n | Version in n8n (gespeichert) | Commit des Quelltexts | Ergebnis | Verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Tagesbericht `V3McugqZJLzPvk3I` | **aktiv**, `activeVersionId` gleich `versionId` | `1792d65d-7ca4-45d5-9224-c7c2cd0c0103` (2026-12-14, 13:22); davor `68b6faf7…` (Zwischenstand, 12:47, nie veröffentlicht) und `b53777f2…` (2026-12-03) | `ee4e517` (2026-12-14, #224) | **gleich:** Code-Nodes 5 von 5 gleich, Nodes 26/26, Verbindungen 26/26, Notiz 1/1 (`compare_export.mjs`, Ende `0`). „Build report“: 26.553 Zeichen, SHA-256 `3b1432aa…086d4b` auf beiden Seiten | 2026-12-14 13:22, vor dem Veröffentlichen; veröffentlicht wurde genau diese Version |

- **Vorgehen:** Ausgangsstand gelesen (`b53777f2…`, 12 Nodes mit Notiz). Zwei Aufrufe von `update_workflow` am Entwurf (15 neue Nodes, Feldlisten von „Find calls“, „Find offers“, „Find payments“, „Find errors“, Verbindungen, Notiz; danach der Code von „Build report“ und die Beschreibung des Workflows). Entwurf mit `get_workflow_details` gelesen und verglichen, dann `publish_workflow` mit dieser Version. Zwischen den beiden Aufrufen lief weiter die alte veröffentlichte Version (`activeVersionId` `b53777f2…`, gelesen).
- **Vorher in Airtable geprüft (nur gelesen):** Alle Tabellen und Felder, die die neue Fassung liest oder schreibt, sind vorhanden, auch `Anrufe.Kampagne`, `Angebote.Kampagne`, `Zahlungen.Angebot`, `Anrufe.Prompt-Version`, `Fehler-Log.Kurztext`. `Fehler-Log.Stufe` hat `warn` und `error`, `Quelle` hat `n8n`.
- **Einstellungen unverändert:** Zeitzone Europe/Berlin, Timeout 120 s, `callerPolicy` `none`, kein Error-Workflow. Die Beschreibung des Workflows sagt nicht mehr „Liest nur“: Er schreibt neue Hinweise ins Fehler-Log.
- **Nicht geprüft:** Ein Lauf der neuen Fassung. Es wurde nichts ausgeführt; der erste Lauf ist der Zeitplan am 2026-12-15, 07:30 Uhr. Die Konfiguration der Nodes hat n8n beim Speichern angenommen; `validate_workflow` mit dem ganzen Quelltext lief nicht.
- **Ab dem ersten Lauf neu:** Zeilen je Kampagne und Hinweise im Bericht; neue Hinweise einmal im Fehler-Log (höchstens 20 je Lauf); „Leitfaden fehlt“ und „Kampagne ungültig“ sind `error` und gehen einmal über „Alert“. Kosten und Budget bleiben ohne Zeile, solange die `Config`-Schlüssel `kosten_*` und `budget_*` fehlen. Airtable-Anfragen je Lauf: [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md).
- **Rückfall:** `publish_workflow` mit `versionId` `b53777f2-59fc-4ec4-9387-c7313c507c8e` (am 2026-12-14, 13:23 in `get_workflow_history` noch vorhanden). Bewahrt n8n sie nicht mehr auf: Quelltext von `266ec7b` übernehmen. Braucht ein „bestätige“.

### Archivierte Workflows verglichen (2026-12-11, #337, Option B)

Adel wählte im Chat Option B und bestätigte für jeden der drei Workflows das Zurückholen aus dem Archiv und das erneute Archivieren jeweils einzeln mit „bestatige“. Nur diese Archivzustände wurden geändert: keine Definition angepasst, nichts veröffentlicht, nichts aktiviert und nichts ausgeführt. Alle drei Workflows waren beim Lesen inaktiv (`active: false`, `activeVersionId: null`) und sind danach wieder archiviert; `archive_workflow` bestätigte jeweils `archived: true`, der anschließende Leseversuch meldete jeweils „is archived and cannot be accessed“.

Verglichen gegen den Quelltext auf `main` `7473410` mit `scripts/compare_export.mjs`. Die vollständigen Antworten von `get_workflow_details` wurden maschinell und ohne Übernahme aus dem Quelltext in temporäre Dateien außerhalb des Repos geschrieben. Jeweils alle Nodes einschließlich Notiz erfasst (8, 7, 17). Die folgenden Versions-IDs bezeichnen die gelesenen Definitionen vor dem erneuten Archivieren; die alten Tabellen bleiben historische Belege.

| Workflow | Stand nach Prüfung | Gelesene Version in n8n | Commit des Quelltexts | Ergebnis | Gelesen und verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Lead-Stichprobe (Apify) `hDAtJV0zSiA3ru1p` | wieder archiviert | `afde4bdc-0deb-4b32-8e8a-635127cf5d8c` | `a7ae9b2` | **Code 1 von 1 gleich**, 7 Nodes und 7 Verbindungen gleich, Notiz gleich. Vier Abweichungen: Credential-Name an beiden Apify-Nodes (Quelltext „StepSales Apify“, n8n „Apify account“); Gruppen „Abruf“ und „Aufbereitung“ nur in n8n. Skript-Ende `1` | 2026-12-11, 13:32 |
| Import Stichprobe → Leads `zq90oBsDDCghpxYQ` | wieder archiviert | `dad5b497-c089-4d6a-bb00-3f990d97396e` | `bd6f670` | **gleich**, Code 2 von 2, 6 Nodes, 5 Verbindungen, Notiz 1/1, Gruppe 1/1. Skript-Ende `0` | 2026-12-11, 13:37 |
| Anzeigentext nachtragen (einmalig) `voEnN7tYhwFYoCVs` | wieder archiviert | `7b96240e-83d0-4132-bd49-4f3ca379d882` | `f9388ab` | **Code 4 von 6 gleich**, 16 Nodes und 15 Verbindungen gleich, keine Gruppen. Abweichend: Code „Datensätze wählen“ und „Nachtrag berechnen“ sowie Text der Notiz (Skript meldet dafür zwei Notiz-Einträge). Skript-Ende `1` | 2026-12-11, 13:40–13:41 |

**Code-Belege:** „Normalisieren & markieren“ beidseits 3185 Zeichen, SHA-256 `0680000ba8ffa34b9f47d5e55415af3e8ac8382f4589b1f42a3e45a4e0d40577`. Beim Import „Dubletten entfernen“ beidseits 3407 Zeichen, `7a6e4b7bebb0404419f3c8c02a3fda3c0be24653910811d7c0a346ac8ccae074`; „Zusammenfassung“ beidseits 215 Zeichen, `312eb67277d581333441ee4aaae1c983b139a6e503b14935936e6108eb866289`. Damit stimmen auch die durch `.input(n)` erzeugten Verbindungen der Lead-Stichprobe mit der gelesenen Definition überein; das ist kein Ausführungstest.

Beim Anzeigentext-Nachtrag hat „Datensätze wählen“ im Quelltext 1151 Zeichen (`e19033731cc5eb171c8b4321af2a562ade9e10e6968becd578b46d6f37683c0e`), in n8n 1134 (`2184ad5c0977c73cd01565008f3e1d6485287f9e360ffbfb2dafe64dc686220d`). „Nachtrag berechnen“ hat im Quelltext 75972 Zeichen (`be5c29d0dd360db595c6a54edfd59d1547a240508295b4c766868948b8277143`), in n8n 43633 (`11bb210535f735404b2e5a1ada6d62b8675e9237f0f30b7a3f04e89fc2d09479`). Eingebetteter `lead-core`: Quelltext `2026-12-10.13`, n8n `2026-12-06.1`; der spätere Quelltext wurde nicht übernommen (siehe auch den bisherigen Nachtrag unten).

**Einstellungen und Grenzen:** Alle drei gelesenen Definitionen hatten `executionOrder: v1` und `availableInMCP: true`; keine explizite Zeitzone, kein Timeout, kein Error-Workflow und keine Aufruferregel in `settings`. Das belegt die zurückgegebenen Einstellungen, keine impliziten Instanzwerte. Nur beim Import ist vollständige Gleichheit im Umfang des Vergleichsskripts belegt. Die beiden anderen Quellen sind kein unveränderter Export der gelesenen n8n-Version. Die Prüfung berechtigt weder zum Löschen noch zum erneuten Einsatz; jede spätere Übernahme oder operative Änderung braucht eine eigene Entscheidung und Freigabe.

### Nachzug Ergebnisabgleich (2026-12-11, 10:23 Uhr, #336)

Live-Schritt nach „bestätige“ von Adel im Chat (2026-12-11). Geändert wurde in n8n nur der Hinweis (`notes`) am Node „Build missed updates“ im „Ergebnisabgleich“ (`1uidBkcPnCccRKnb`); der Text kommt aus `src/ergebnisabgleich.ts`. Nichts veröffentlicht, nichts aktiviert, nichts ausgeführt; der Workflow bleibt inaktiv (`activeVersionId` leer).

| Workflow | Stand in n8n | Version in n8n (gespeichert) | Commit des Quelltexts | Ergebnis | Verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Ergebnisabgleich `1uidBkcPnCccRKnb` | inaktiv | vorher `b2bbe029…` (2026-12-08, 15:08); **neu:** `7caa7823-2c93-488a-947d-fdcca5d00dc5` (2026-12-11, 10:23, „Hinweis an „Build missed updates“ wie Quelltext (#336)“) | unverändert `fd00bac` | Vorher: Code 5 von 5 gleich, einzige Abweichung `notes` an „Build missed updates“. Nachher Skript: **gleich** (Code 5 von 5, 17 Nodes, 16 Verbindungen, Notiz 1/1, Gruppen 3/3) | 2026-12-11, 10:23 |

**Wie geändert:** `update_workflow` kennt keine Operation nur für `notes` eines Nodes; `notes` nimmt nur `addNode` an. Deshalb in einem atomaren Aufruf: Node entfernt und mit derselben ID, demselben Namen, derselben Position, denselben Parametern und demselben Code (645 Zeichen, `5f4190ab84c0`) und dem neuen Hinweis wieder angelegt; die zwei Verbindungen („Find second calls“ → „Build missed updates“ → „Mark appointments rescheduled“) und die Gruppe „Verpasste Zweittermine“ wiederhergestellt. Einstellungen danach unverändert (Europe/Berlin, Timeout 120 s, `callerPolicy: none`, kein Error-Workflow). Die Definition nach der Änderung lag nur außerhalb des Repos.

### Zweiter Abgleich (2026-12-10, 21:16 Uhr)

Nur gelesen: in n8n wurde nichts geändert, nichts veröffentlicht, nichts aktiviert und nichts ausgeführt. Stand von `main`: `e632554`. n8n gelesen am 2026-12-10 zwischen 21:13 und 21:16 Uhr (Europe/Sarajevo): `search_workflows`, je Workflow `get_workflow_history`, für vier Workflows `get_workflow_details`. Vorgehen nach dem Runbook, Abschnitt „Tägliche Prüfung, kurz“: Ist die Version in n8n gleich wie beim ersten Abgleich, gilt dessen Vergleich weiter; ist die Version anders, lief der Vergleich mit dem Skript neu. „Fehler-Stopp“ ist neu in der Tabelle (aktiv, Error-Workflow).

| Workflow | Stand in n8n | Version in n8n (gespeichert) | Commit des Quelltexts | Ergebnis | Verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Löschfrist Leads `uacEgAhxJw4RBGwt` | inaktiv | **neu:** `e0d34407-e9c8-4f6b-b01b-f3a2164a30bd` (2026-12-10, 16:24, „Stand main 690cd53“) | `f7b3628` (2026-12-10, 16:44, #305) | Skript neu: Code 2 von 3 gleich. **Quelltext weiter als n8n:** „Plan deletion“ (Code) und „Find ads“ (Formel, Feldliste, Hinweis) stammen in n8n aus #297, im Quelltext aus #305. Gegen den Quelltext von `690cd53` ist n8n gleich (Code 3 von 3, 12 Nodes, 12 Verbindungen) bis auf die Gruppe „Löschfrist“ (nur in n8n, wie beim ersten Abgleich). Übernahme von #305 steht in #257 („Offen“, Punkt 2) | 2026-12-10, 21:15 |
| Mail senden `9uPWJkD0fqWwTC2R` | inaktiv | unverändert `0721bdcd…` | `8573c7b` (2026-12-10, 17:00, #231) | n8n gleich dem Quelltext von `99878c5` (erster Abgleich, Version unverändert; Definition um 21:14 erneut gelesen, `versionId` gleich). **Quelltext weiter als n8n:** drei Commits aus #231 (PR #296), laut CHANGELOG „nicht in n8n übernommen“ | 2026-12-10, 21:14 |
| Nach Zahlung `WTifjEUpn48261mn` | inaktiv | unverändert `f32ea799…` | unverändert `a544736` | **gleich** (erster Abgleich gilt weiter) | 2026-12-10, 21:14 |
| Lead-Stichprobe (Apify) `hDAtJV0zSiA3ru1p` | archiviert | nicht lesbar | unverändert `a7ae9b2` | **nicht geprüft** (archiviert, „is archived and cannot be accessed“) | 2026-12-10, 21:14 (Leseversuch) |
| LiveKit-Ereignisse `xuCd3R8o3PcI3Rjp` | inaktiv | **neu:** `f17c95fd-dd16-4573-a13e-546bd8ebfc03` (2026-12-10, 18:19, „#282“, aus `main` `2aea084`) | `b2b2b97` (2026-12-10, 18:03, #282) | Skript neu: Code gleich (8 von 8), 23 Nodes und 23 Verbindungen gleich. **Abweichungen wie beim ersten Abgleich:** Credential-Name an „Verify signature“; drei Gruppen nur in n8n. Damit ist auch die Übernahme aus #282 belegt (CHANGELOG nannte sie nur aus dem Kommentar in #282) | 2026-12-10, 21:14 |
| Follow-up-Sequenz `SfS9EqXM6nBJsj1v` | inaktiv | unverändert `a9d10e17…` | `8573c7b` (2026-12-10, 17:00, #231) | n8n gleich dem Quelltext von `0f604bf` (erster Abgleich, Version unverändert). **Quelltext weiter als n8n:** drei Commits aus #231, nicht übernommen | 2026-12-10, 21:14 |
| Zahlung `w3giwJuK4l2xNV4D` | inaktiv | unverändert `8f316a2c…` | unverändert `95ebb57` | wie erster Abgleich: Code gleich (21 von 21); **Abweichung:** Credential-Name an acht Stripe-Nodes | 2026-12-10, 21:14 |
| Ergebnisabgleich `1uidBkcPnCccRKnb` | inaktiv | unverändert `b2bbe029…` | unverändert `fd00bac` | wie erster Abgleich: Code gleich (5 von 5); **Abweichung:** Hinweistext an „Build missed updates“ | 2026-12-10, 21:14 |
| Import Stichprobe → Leads `zq90oBsDDCghpxYQ` | archiviert | nicht lesbar | unverändert `bd6f670` | **nicht geprüft** (archiviert) | 2026-12-10, 21:14 (Leseversuch) |
| Alert `0ClyhKXnoYzqQi3D` | **aktiv** | unverändert `62d8a9a7…` | unverändert `6a04bf3` | **gleich** (erster Abgleich gilt weiter) | 2026-12-10, 21:14 |
| Tagesbericht `V3McugqZJLzPvk3I` | **aktiv** | unverändert `b53777f2…` | `a25e5f0` (2026-12-10, 21:03, #223) | n8n gleich dem Quelltext von `266ec7b` (erster Abgleich, Version unverändert). **Quelltext weiter als n8n:** vier Commits aus #223 (PR #319, #329); Übernahme laut Abschnitt „Quelltext weiter als n8n: Berichte und Hinweise je Kampagne“ offen, braucht „bestätige“ | 2026-12-10, 21:14 |
| Fehler-Stopp `uXKc4PcGND3EImxI` | **aktiv**, aktive Version = gespeicherte Version | `31a12aa6-69b4-4681-b961-9a51ea99c148` (2026-12-03, 15:37) | `49c12db` (2026-11-26, 00:19) | Skript: **gleich** (Code 1 von 1, „Build stop“ 1478 Zeichen, `4bd22c96f02a`; 5 Nodes, 4 Verbindungen) | 2026-12-10, 21:16 |

**Wie verglichen (zweiter Abgleich)**

- Die drei Antworten von `get_workflow_details` (LiveKit-Ereignisse, Löschfrist Leads, Fehler-Stopp) kamen als Text und wurden in Dateien außerhalb des Repos übertragen, ohne IDs, Positionen und Webhook-IDs. Die Quelltexte dieser drei Dateien waren vorher in dieser Sitzung nicht gelesen. Die Zahl der Nodes stimmt mit `nodeCount` überein (24, 13, 6).
- Mail senden, Follow-up-Sequenz und Tagesbericht: Version in n8n unverändert, nur der Quelltext ist neuer. Das Skript lief hier nicht gegen den neuen Quelltext; es würde nur die Commits aus #231 und #223 als Abweichung zeigen, die laut CHANGELOG und Tickets nicht übernommen sind. Belegt ist damit: n8n entspricht dem Stand des ersten Abgleichs, nicht `main`.
- „Löschfrist Leads“ zusätzlich gegen `git show 690cd53:n8n/workflows/src/loeschfrist.ts` verglichen (Datei nur für den Lauf angelegt und wieder gelöscht).
- Einstellungen gegen den ersten Abgleich: unverändert (LiveKit-Ereignisse: Error-Workflow Fehler-Stopp, Timeout 120 s, Europe/Berlin; Löschfrist: Europe/Berlin, kein Error-Workflow; Fehler-Stopp: Europe/Berlin, fehlerhafte Ausführungen speichern). „Anzeigentext nachtragen (einmalig)“ `voEnN7tYhwFYoCVs` ist ebenfalls archiviert (Leseversuch 21:16) und nicht in der Tabelle.

**Ergebnis in einem Satz:** Kein Code-Node in n8n weicht von dem Stand des Quelltexts ab, aus dem er übernommen wurde. Vier Workflows sind hinter `main`, weil gemergter Quelltext noch nicht übernommen ist (Löschfrist #305, Mail senden und Follow-up-Sequenz #231, Tagesbericht #223); die Abweichungen außerhalb des Codes sind dieselben vier wie beim ersten Abgleich, mit Folge-Tickets #334 bis #337 (angelegt 2026-12-10). Neue Abweichungen gibt es nicht.

### Erster Abgleich (2026-12-10, 15:53 Uhr)

Nur gelesen: in n8n wurde nichts geändert, nichts veröffentlicht und nichts ausgeführt. Verglichen wurde der Stand von `main` (`04634f0`) mit dem Stand in n8n, gelesen am 2026-12-10 zwischen 15:36 und 15:50 Uhr (Europe/Sarajevo).

| Workflow | Stand in n8n | Version in n8n (gespeichert) | Commit des Quelltexts | Ergebnis | Verglichen (Europe/Sarajevo) |
| --- | --- | --- | --- | --- | --- |
| Löschfrist Leads `uacEgAhxJw4RBGwt` | inaktiv | `e1b18c6e-e577-4b5a-ac3f-ed6e1d3762b1` (2026-12-08, 14:21) | `1fe283b` (2026-12-08, 14:22) | Code gleich (2 von 2), Nodes und Verbindungen gleich. **Abweichung:** Gruppe „Löschfrist“ nur in n8n | 2026-12-10, 15:53 |
| Mail senden `9uPWJkD0fqWwTC2R` | inaktiv | `0721bdcd-02eb-4cbd-8f0e-377322ea4c99` (2026-12-03, 15:45) | `99878c5` (2026-12-03, 15:52) | **gleich** (Code 9 von 9, 20 Nodes, 19 Verbindungen, 4 Gruppen) | 2026-12-10, 15:53 |
| Nach Zahlung `WTifjEUpn48261mn` | inaktiv | `f32ea799-1e56-4b20-a006-fdeb26d16131` (2026-12-03, 11:15) | `a544736` (2026-12-03, 11:16) | **gleich** (Code 12 von 12, 42 Nodes, 45 Verbindungen) | 2026-12-10, 15:53 |
| Lead-Stichprobe (Apify) `hDAtJV0zSiA3ru1p` | archiviert (seit 2026-12-10, #219) | nicht lesbar | `a7ae9b2` (2026-11-30, 14:44) | **nicht geprüft:** n8n gibt archivierte Workflows nicht heraus („is archived and cannot be accessed“, bei `get_workflow_details` und `get_workflow_history`) | 2026-12-10, 15:42 (Leseversuch) |
| LiveKit-Ereignisse `xuCd3R8o3PcI3Rjp` | inaktiv | `24cae0c4-1e86-466b-ba82-b81461fa762a` (2026-12-09, 13:11) | `f7da163` (2026-12-09, 13:09) | Code gleich (6 von 6), Nodes und Verbindungen gleich. **Abweichungen:** Credential-Name an „Verify signature“; drei Gruppen nur in n8n | 2026-12-10, 15:53 |
| Follow-up-Sequenz `SfS9EqXM6nBJsj1v` | inaktiv | `a9d10e17-c760-4d39-81cf-d0a502cbb06d` (2026-12-08, 15:15) | `0f604bf` (2026-12-08, 15:15) | **gleich** (Code 1 von 1, 8 Nodes, 7 Verbindungen, 1 Gruppe) | 2026-12-10, 15:53 |
| Zahlung `w3giwJuK4l2xNV4D` | inaktiv | `8f316a2c-1129-4de3-a441-891bd03ff283` (2026-12-08, 12:02) | `95ebb57` (2026-12-08, 12:01) | Code gleich (21 von 21), Nodes und Verbindungen gleich. **Abweichung:** Credential-Name an acht Stripe-Nodes | 2026-12-10, 15:53 |
| Ergebnisabgleich `1uidBkcPnCccRKnb` | inaktiv | `b2bbe029-ad65-4fa4-80e3-18fc6b7fbd78` (2026-12-08, 15:08) | `fd00bac` (2026-12-02, 10:49) | Code gleich (5 von 5), Nodes, Verbindungen und Gruppen gleich. **Abweichung:** Hinweistext am Node „Build missed updates“ | 2026-12-10, 15:53 |
| Import Stichprobe → Leads `zq90oBsDDCghpxYQ` | archiviert (seit 2026-12-10, #219) | nicht lesbar | `bd6f670` (2026-11-30, 15:00) | **nicht geprüft:** wie Lead-Stichprobe | 2026-12-10, 15:42 (Leseversuch) |
| Vorschlag umsetzen `jfw9JJvg2hwUOhOq` | inaktiv (angelegt 2026-12-10, 20:28, nach den übrigen Zeilen dieser Tabelle) | `2a79f75b-22ba-4b15-907c-4b93e17fb2d2` (2026-12-15, 12:05; vorher `57b1ae1b-0b8b-47cf-bad4-f977c9b7dc83` vom 2026-12-10, 20:28) | `044924a` (2026-12-10) | **gleich** (Code 7 von 7, 20 Nodes, 21 Verbindungen, 1 Notiz, keine Gruppen), verglichen mit `main` `11740af`. Bis zum 2026-12-15 lief die Fassung aus `334c7f8` (17 Nodes); der Vergleich dieser Fassung mit `main` ergab 11 Abweichungen, alle aus dem Vermerk vor dem Schreiben. Siehe Abschnitt „Vorschlag umsetzen: Quelltext und Stand in n8n“ | 2026-12-15, 12:07 |
| Alert `0ClyhKXnoYzqQi3D` | **aktiv**, aktive Version = gespeicherte Version | `62d8a9a7-5e9e-498c-a63d-974876d5927b` (2026-12-03, 15:37) | `6a04bf3` (2026-12-02, 15:44) | **gleich** (Code 3 von 3, 15 Nodes, 16 Verbindungen) | 2026-12-10, 15:53 |
| Tagesbericht `V3McugqZJLzPvk3I` | **aktiv**, aktive Version = gespeicherte Version | `b53777f2-59fc-4ec4-9387-c7313c507c8e` (2026-12-03, 15:37) | `266ec7b` (2026-12-03, 10:48) | **gleich** (Code 2 von 2, 11 Nodes, 10 Verbindungen) | 2026-12-10, 15:53 |
| Dispatcher, Inbound, Agent-Tools, Leads aus Firmen, Lead-Quellen (Apify) | – | – | – | hier nicht verglichen: der Quelltext ist weiter als n8n, siehe #281. „Leads aus Firmen“ ist seit dem 2026-12-14 verglichen: Abschnitt „Stand in n8n: Leads aus Firmen auf `main` `9962d09`“ | – |

„Gleich“ heißt: jeder Code-Node Zeichen für Zeichen gleich; gleiche Nodes mit gleichem Typ, gleicher Version, gleichen Parametern, gleichem Credential-Namen und gleichen Eigenschaften (`onError`, `executeOnce`, `alwaysOutputData`, `notes`); gleiche Verbindungen; gleicher Text und gleiche Farbe der Notiz; gleiche Gruppen. „Commit des Quelltexts“ ist der letzte Commit, der die Datei geändert hat. „Fehler-Stopp“ und „Anzeigentext nachtragen (einmalig)“ waren nicht Teil dieses Abgleichs (Befund in #283).

**Wie verglichen**

- „Zahlung“: Die Antwort von `get_workflow_details` (58 KB) hat das Werkzeug als Datei abgelegt; das Skript hat diese Datei gelesen.
- Die acht anderen Antworten kamen als Text. Sie wurden von Hand in je eine Datei außerhalb des Repos übertragen (ohne IDs und Positionen der Nodes) und dann vom Skript gelesen. Bei sieben davon war der Quelltext der Code-Nodes vorher nicht gelesen; bei „Löschfrist Leads“ schon, der Beleg ist dort deshalb schwächer. Die Zahl der übertragenen Nodes stimmt bei allen mit `nodeCount` aus n8n überein.
- Die Definitionen aus n8n liegen nicht im Repo.
- Nachtrag 2026-12-10, 16:07 Uhr: Nach zwei Korrekturen am Skript aus der Prüfung des PR #301 (Start über Pfade mit „#“ oder „%“ und über Links; Gruppen, deren Mitglied eine Kette ist) liefen alle neun Vergleiche erneut, mit denselben Dateien und denselben Ergebnissen. Keine der gemeldeten Abweichungen bei Gruppen kam von dem Fehler: In `src/loeschfrist.ts` und `src/livekit-ereignisse.ts` gibt es gar kein `.group(…)`, und kein Quelltext in `src/` gibt eine Kette als Gruppenmitglied an.

**Code-Nodes: Länge und SHA-256** (61 Nodes; Quelltext und n8n haben je Node dieselbe Länge und denselben SHA-256, deshalb eine Spalte für beide)

| Workflow | Node | Zeichen | SHA-256 (erste 12 Zeichen) |
| --- | --- | --- | --- |
| Löschfrist Leads | Plan deletion | 2975 | `de3fd145b34d` |
| Löschfrist Leads | Split updates | 81 | `a42e31b4d7b7` |
| Mail senden | Render mail | 3356 | `41f80c2b830b` |
| Mail senden | Prepare claim | 308 | `ef3e481c7e6a` |
| Mail senden | Build MIME | 1162 | `1683e65d0c67` |
| Mail senden | Prepare sent record | 81 | `892ddb2fb111` |
| Mail senden | Result sent | 59 | `700208b501ef` |
| Mail senden | Result blocked | 59 | `700208b501ef` |
| Mail senden | Result already sent | 35 | `fa399522a4bc` |
| Mail senden | Prepare failed record | 415 | `dad4b8f492be` |
| Mail senden | Result failed | 69 | `20d9055e2090` |
| Nach Zahlung | Plan | 4187 | `63e35d0a0aed` |
| Nach Zahlung | Create payload | 124 | `c09896953120` |
| Nach Zahlung | Mail payload | 122 | `2fe8fc6a9810` |
| Nach Zahlung | Mark payload | 484 | `e704d1f5ac37` |
| Nach Zahlung | Submission updates | 165 | `5024914108b3` |
| Nach Zahlung | Lead updates | 388 | `e366ac11f118` |
| Nach Zahlung | Log payload | 121 | `80008fc9950e` |
| Nach Zahlung | Build form | 2306 | `9e6606b5a83e` |
| Nach Zahlung | Collect answers | 860 | `6d85ee22ea31` |
| Nach Zahlung | Save payload | 57 | `9bf2ef8a44ee` |
| Nach Zahlung | File payload | 636 | `ad5d38172dc0` |
| Nach Zahlung | Task text | 884 | `1aeff03c24ab` |
| LiveKit-Ereignisse | Check event | 907 | `18249a419bbb` |
| LiveKit-Ereignisse | Check signature | 202 | `272708920caf` |
| LiveKit-Ereignisse | Decide | 857 | `a05ea98e3d6f` |
| LiveKit-Ereignisse | Confirm still open | 466 | `c486a7af39d0` |
| LiveKit-Ereignisse | Lead payload | 49 | `da5c2e2d3405` |
| LiveKit-Ereignisse | Call payload | 71 | `1bae831afb20` |
| Follow-up-Sequenz | Plan due follow-ups | 2537 | `866af65e90f6` |
| Zahlung | Invoice: prepare | 6878 | `cd655711b381` |
| Zahlung | Invoice: items | 256 | `3446884e474b` |
| Zahlung | Invoice: build records | 1205 | `dcd959b30294` |
| Zahlung | Invoice: payment payload | 68 | `e0626582e907` |
| Zahlung | Invoice: offer payload | 66 | `26d7afdb43d8` |
| Zahlung | Invoice: lead payload | 65 | `aa6a4e90dc1b` |
| Zahlung | Invoice: block log payload | 59 | `f7cf95e6ee3f` |
| Zahlung | Invoice: reply | 63 | `b73e21ac0123` |
| Zahlung | Invoice: after send | 1687 | `4515ef6fd81b` |
| Zahlung | Invoice: follow-up payload | 66 | `28603bd204ea` |
| Zahlung | Invoice: result | 66 | `11fbbdaa9c05` |
| Zahlung | Invoice: send log payload | 61 | `79f1951363af` |
| Zahlung | Parse event | 249 | `93228ad7e4be` |
| Zahlung | Verify event | 465 | `d1e1d16b833e` |
| Zahlung | Webhook: decide | 2828 | `997cdca4977d` |
| Zahlung | Webhook: payment payload | 61 | `c46f0d94ce57` |
| Zahlung | Webhook: offer payload | 59 | `816ad8d3ff4a` |
| Zahlung | Webhook: lead payload | 58 | `7c4eeea8c816` |
| Zahlung | Webhook: mismatch payload | 61 | `c46f0d94ce57` |
| Zahlung | Webhook: log payload | 58 | `11a573e8154d` |
| Zahlung | Daily: build log | 1753 | `b539e816a32a` |
| Ergebnisabgleich | Build call updates | 382 | `d28f9eae87e7` |
| Ergebnisabgleich | Build lead updates | 551 | `bf0412cbde64` |
| Ergebnisabgleich | Build missed updates | 645 | `5f4190ab84c0` |
| Ergebnisabgleich | Build missed lead updates | 711 | `b24796b50e87` |
| Ergebnisabgleich | Build overdue callback log | 1286 | `12ca8de4efdf` |
| Alert | Collect alerts | 3595 | `9605acba6504` |
| Alert | Derived log payload | 134 | `2f07205856d5` |
| Alert | Mark sent payload | 446 | `340ec2c1ccd0` |
| Tagesbericht | Report window | 496 | `3f8f77c6608b` |
| Tagesbericht | Build report | 3325 | `da2cba62277e` |

Für die zwei archivierten Workflows nur der Quelltext, als Vergleichswert für später: Lead-Stichprobe „Normalisieren & markieren“ 3185 Zeichen, `0680000ba8ff`; Import „Dubletten entfernen“ 3407 Zeichen, `7a6e4b7bebb0`, „Zusammenfassung“ 215 Zeichen, `312eb67277d5`.

**Abweichungen (gefunden, nicht angeglichen)**

Welche Seite richtig ist, ist jeweils eine Einschätzung aus den Commits der Quelldatei und dem Zeitpunkt und Namen der Version in n8n. Die Entscheidung liegt beim Owner.

1. **Gruppen nur in n8n.** „Löschfrist Leads“ hat in n8n die Gruppe „Löschfrist“ (7 Nodes), „LiveKit-Ereignisse“ die Gruppen „Echtheit“ (4), „Prüfen“ (7) und „Freigeben“ (5). In `src/loeschfrist.ts` und `src/livekit-ereignisse.ts` fehlt `.group(…)`. Die Versionen in n8n heißen „Credential StepSales Airtable, Gruppe, Zeitzone“ und „Credentials StepSales, Fehler-Stopp, Zeitzone, Gruppen“, die Gruppen wurden dort also bewusst angelegt. Einschätzung: n8n ist richtig, der Quelltext ist nachzuziehen. Gruppen ändern den Ablauf nicht (SDK-Referenz von n8n). Folge-Ticket #334: **„Quelltext nachziehen: Gruppen aus n8n in Löschfrist und LiveKit-Ereignisse“** – Die vier Gruppen stehen nur in n8n; wer den Workflow aus dem Quelltext neu anlegt, verliert sie. `.group(…)` mit Namen, Nodes und Beschreibung aus n8n in beide Quelldateien übernehmen und mit dem Skript gegenprüfen. **Erledigt im Quelltext am 2026-12-10 (#334):** Beide Dateien tragen die Gruppen mit denselben Namen, Nodes und Beschreibungen wie n8n (dort gelesen gegen 22:10 Uhr). Belegt über die Gruppenliste aus dem Nachbau des Skripts; ein voller Vergleich gegen einen Export folgt beim nächsten Abgleich.
2. **Credential-Namen.** „Verify signature“ in LiveKit-Ereignisse: Quelltext „StepSales LiveKit (Dispatcher)“, n8n „StepSales LiveKit“ (so auch in der Tabelle „Credentials“ unten vermerkt). Acht Stripe-Nodes in „Zahlung“: Quelltext „StepSales Stripe“, n8n „StepSales Stripe Test“; [`docs/runbooks/stripe-test.md`](../../docs/runbooks/stripe-test.md) nennt „StepSales Stripe“, die Übersicht oben „StepSales Stripe Test“. Einschätzung: n8n ist richtig, weil die Credentials dort unter diesen Namen zugewiesen sind (LiveKit am 2026-12-09 von Hand, siehe „Rückfall bei Anrufen ohne Ergebnis“); ob es in n8n daneben Credentials mit den Namen aus dem Quelltext gibt, ist nicht geprüft. Folge beim Neuanlegen aus dem Quelltext: n8n weist eine andere Credential zu (so geschehen am 2026-12-09). Folge-Ticket #335: **„Credential-Namen in Quelltext und n8n auf einen Stand bringen (LiveKit, Stripe)“** – Quelltext und Runbook nennen andere Namen als n8n. Denis entscheidet je Credential den gültigen Namen; danach Quelltext und Doku anpassen oder die Credential in n8n umbenennen (Live-Schritt, eigenes „bestätige“). `src/dispatcher.ts` nutzt denselben LiveKit-Namen und gehört dazu (Stand in n8n: #281).
3. **Hinweistext am Node „Build missed updates“ (Ergebnisabgleich).** Quelltext (seit `898f15b`, 2026-12-02): Termin mit geführtem Gespräch wird `done`, sonst `rescheduled`. n8n: älterer Text, der nur `rescheduled` nennt. Der Code des Nodes ist auf beiden Seiten gleich und setzt `done` oder `rescheduled`. Einschätzung: der Quelltext ist richtig, in n8n wurde am 2026-12-02 der Code ersetzt, der Hinweis nicht. Folge-Ticket #336: **„Ergebnisabgleich: Hinweistext an ‚Build missed updates‘ in n8n nachziehen“** – Der Hinweis in n8n beschreibt den Node unvollständig. Bei der nächsten Übernahme das Feld `notes` aus dem Quelltext setzen (Live-Schritt, nach „bestätige“); ohne Wirkung auf den Ablauf. **Erledigt in n8n am 2026-12-11, 10:23 Uhr (#336):** Version `7caa7823…`, Skript „gleich“, siehe „Nachzug Ergebnisabgleich“.
4. **Archivierte Workflows, Nachprüfung #337 abgeschlossen.** Beim Abgleich am 2026-12-10 waren „Lead-Stichprobe (Apify)“, „Import Stichprobe → Leads“ und „Anzeigentext nachtragen (einmalig)“ nicht lesbar. Am 2026-12-11 nach Adels Wahl von Option B jeweils mit eigener Freigabe zurückgeholt, ohne Ausführung verglichen und mit eigener Freigabe erneut archiviert. Ergebnis: Import gleich; Lead-Stichprobe mit abweichenden Credential-Namen und Gruppen; Anzeigentext-Nachtrag mit zwei abweichenden Code-Nodes und abweichender Notiz. Versionen, Quelltext-Commits und Belege stehen im Abschnitt „Archivierte Workflows verglichen“ oben. Keine Inhalte angeglichen, keine Löschfreigabe.

**Einstellungen gegen die Übersicht oben** (stehen nicht im Quelltext, von Hand gelesen)

- Zeitzone Europe/Berlin: bei allen außer „Alert“. „Alert“ hat keine Zeitzone gesetzt; sein Zeitplan `*/10 * * * *` hängt nicht davon ab.
- Timeout: Follow-up-Sequenz 600 s, Ergebnisabgleich, LiveKit-Ereignisse und Tagesbericht 120 s; die anderen ohne.
- Error-Workflow: nur „LiveKit-Ereignisse“ hat „Fehler-Stopp“ eingetragen. Beim „Ergebnisabgleich“ ist keiner gesetzt; die Übersicht nennt ihn dort mit Fußnote (Schritt 4 der Aktivierung).
- Aufrufer: „Mail senden“ erlaubt Agent-Tools, Follow-up-Sequenz und Nach Zahlung (die Zeile der Übersicht nennt nur die ersten zwei); „Zahlung“ erlaubt Agent-Tools.
- Aktiv sind von den neun gelesenen nur „Alert“ und „Tagesbericht“, beide mit `activeVersionId` gleich `versionId`.
- Bei „Zahlung“, „Alert“, „Tagesbericht“ und „Mail senden“ ist `updatedAt` des Workflows neuer als die gespeicherte Version (bei Alert und Tagesbericht 2026-12-08, 14:58, Version vom 2026-12-03). n8n zeigt je Workflow nur eine Version; was sich dazwischen geändert hat, ist nicht geprüft.

**Nicht geprüft**

- Kein Lauf in n8n. Ob die Credentials funktionieren, zeigt der Vergleich nicht (verglichen wird nur der Name).
- Position und Größe auf der Arbeitsfläche, Beschreibung und Tags der Workflows, Pin-Daten.
- Zwei Stellen der Übersicht oben wirken nach dem gelesenen Stand überholt und wurden hier nicht geändert: „Zahlung“ („Versand durch Stripe … noch nicht gebaut“; in n8n gibt es den Node „Stripe: send invoice“, Code gleich `main`) und „Alert“/„Tagesbericht“ („Gmail-Credential fehlt“; die Mail-Nodes tragen in n8n die Credential „StepSales Gmail“).

## Stand in n8n (2026-12-02, #106)

Freigabe des Owners im Chat am 2026-12-02 („Übernahme nach n8n: jetzt übernehmen, inaktiv lassen“). Übernommen wurde der Stand von `main` (`46a0211`) für #58, #59 und #60. **Alle Workflows sind inaktiv; es wurde nichts ausgeführt.**

| Workflow | Übernommen (MEZ) | Version in n8n danach | Version davor (Rückfall) |
| --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` | 15:52 | `f14a16ca-b4cb-41a7-b725-b2cb7c4e53be` | `8f45dff1-6073-4266-8343-9412c3baff86` |
| Ergebnisabgleich `1uidBkcPnCccRKnb` | 15:54 | `49f57433-1aa6-4f7c-bb59-336210902b5a` | `7a9a1f9f-bb79-4375-a26d-ab9e708e8057` |
| Agent-Tools `RxfOpzUAF6C7yyoa` | 15:55 bis 15:59 | `63c82447-98c0-4b42-bace-8dac5ae8f678` | `efdca2a6-0cc9-46ea-b5d0-6f22f81113ab` |

Dazu in Airtable: Feld `Leads.Reservierung` angelegt (`fldGJ57Jp0pc9xHeb`), `Config.max_attempts` von 5 auf 12.

**Wie übernommen:** nicht als Neuanlage, sondern mit einzelnen Operationen des n8n-MCP (`update_workflow`: Code ersetzen, Nodes und Verbindungen ergänzen). IDs, Webhook-Pfad und zugewiesene Credentials der bestehenden Nodes blieben dadurch erhalten.

**Wie geprüft:** jeden Workflow danach aus n8n gelesen und mit dem Quelltext verglichen.

- Code-Nodes: `jsCode` Zeichen für Zeichen gleich dem Quelltext (Dispatcher 7, Ergebnisabgleich 5, Agent-Tools 19).
- Node-Namen: gleiche Menge wie im Quelltext (n8n hat zusätzlich die Notiz auf der Arbeitsfläche).
- Neuer Node „Outcome: refill lines“: Parameter, `onError` und Verbindung gelesen und gleich dem Quelltext.
- Einstellungen: alle drei inaktiv. Dispatcher darf nur von Agent-Tools aufgerufen werden (`callerPolicy: workflowsFromAList`, `callerIds: RxfOpzUAF6C7yyoa`).

**Nicht geprüft:**

- Kein Lauf in n8n, weder manuell noch mit Testdaten. Die vier Punkte aus [ADR-0020](../../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md) („Vor der Aktivierung zu prüfen“) sind offen.
- Parameter der Nodes, die keine Code-Nodes sind und bei der Übernahme nicht angefasst wurden (Airtable, If, Switch), wurden nicht Feld für Feld mit dem Quelltext verglichen.
- `validate_workflow` lief für den Dispatcher-Quelltext (2026-12-01), nicht für die ganze Datei `src/agent-tools.ts`.

**Abweichung gefunden und behoben:** Der Quelltext führte „Outcome: refill lines“ in der Gruppe `log_call_outcome`. n8n lehnt das ab (eine Gruppe braucht genau einen Eingang und einen Ausgang). Der Node steht jetzt in n8n und im Quelltext außerhalb der Gruppe; an Logik und Verbindungen ändert das nichts.

**Credentials (Stand der Übernahme, überholt):** Die bei der Übernahme neu angelegten Airtable-Nodes nutzen „StepSales Airtable“. Die älteren Nodes hingen an „Airtable – Lina Outbound“ (Dispatcher 10, Ergebnisabgleich 8, Agent-Tools 17), der Token-Node des Dispatchers an „LiveKit lina-oai“. Dispatcher und Agent-Tools sind seit #110 umgestellt, siehe „Prüfungen vor der Aktivierung, Teil 1“.

**Zurück auf den alten Stand:** in n8n unter „Versionen“ die Version aus der Spalte „Rückfall“ wiederherstellen, alle drei Workflows zusammen, und `Config.max_attempts` wieder auf 5 setzen. Das Feld `Leads.Reservierung` kann bleiben; der alte Dispatcher liest es nicht.

**Nachtrag 2026-12-06:** Die Versionen aus der Spalte „Rückfall“ gibt es in n8n nicht mehr. n8n zeigt für Dispatcher und Agent-Tools nur noch je eine Version; die Abfrage der alten Version des Ergebnisabgleichs (`7a9a1f9f…`) meldet „not found … pruned by workflow history retention“. Wie lange n8n alte Versionen aufbewahrt, ist nicht geprüft. Ein Rückfall geht deshalb nur über den Quelltext im Repo (Stand vor #58, #59, #60), nicht über „Versionen“.

## Prüfungen vor der Aktivierung, Teil 1 (2026-12-02, #110)

Freigabe des Owners im Chat am 2026-12-02, 16:50 MEZ. Ausgeführt 16:52 bis 16:55 MEZ. **Kein Workflow wurde veröffentlicht; `Config.dial_enabled` blieb `false`.**

**Geändert (bleibt so):** Airtable-Nodes von „Airtable – Lina Outbound“ auf „StepSales Airtable“ umgestellt.

| Workflow | Nodes | Version danach | Version davor |
| --- | --- | --- | --- |
| Fehler-Stopp `uXKc4PcGND3EImxI` | 2 | `654ea269-d048-456c-b010-55d562d5d17e` | `0fc15c41-e61a-42a6-92bd-7aa57b07e0c7` |
| Agent-Tools `RxfOpzUAF6C7yyoa` | 17 | `4acd9b94-d146-4a70-ae9e-39c0c0502a84` | `63c82447-98c0-4b42-bace-8dac5ae8f678` |
| Dispatcher `24V2NkLhWgBrSgWW` | 10 | `92262105-6ac3-4b0a-98b1-9c8e0eaf9129` | `f14a16ca-b4cb-41a7-b725-b2cb7c4e53be` |

Nachtrag 2026-12-08: Die restlichen 15 Lina-Nodes umgestellt (Ergebnisabgleich `1uidBkcPnCccRKnb` 8, Follow-up-Sequenz `SfS9EqXM6nBJsj1v` 5, Import Stichprobe `zq90oBsDDCghpxYQ` 2). Danach alle StepSales-Workflows geprüft: kein Node nutzt mehr „Airtable – Lina Outbound“ (`g5dfKy5MBf8tpzKf`) oder „LiveKit lina-oai“. Die Credential selbst ist nicht gelöscht (Entscheidung Denis).

**Testläufe (alle im Modus „manual“ über den n8n-MCP, mit dem Test-Lead „TEST Musterbau GmbH“):**

| Lauf | Ausführung | Ergebnis |
| --- | --- | --- |
| Dispatcher über den Takt-Auslöser | `116879` | Erfolg. „Load config“ 722 ms, „Find placeholder packages“ 624 ms. „Gate“ gibt nichts aus, weil `dial_enabled` = `false` ist |
| Agent-Tools, `get_packages` | `116880` | Erfolg. Lead und drei Pakete gelesen (Pakete tragen noch Platzhalter) |
| Agent-Tools, `log_call_outcome` mit `no_answer` | `116882` | Erfolg. Anruf `pruef-110-a` in `Anrufe` angelegt (Testdaten), Lead bekam `Nächster Versuch` = 2026-12-03 13:15 MEZ und `Slot` = 1, Antwort `stored: true` |
| Dispatcher als Sofort-Lauf aus `116882` | `116883` | Gestartet von „Outcome: refill lines“ (Modus „integrated“), Erfolg nach 1,2 s, Ende am „Gate“. „Respond“ lief vor „Outcome: refill lines“: Die Antwort an den Aufrufer wartet nicht auf den Dispatcher |

Danach: `Nächster Versuch` und `Slot` des Test-Leads wieder geleert. Die Zeile `pruef-110-a` in `Anrufe` bleibt stehen (Löschen braucht eine eigene Freigabe).

**Stand der vier Punkte aus [ADR-0020](../../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md):**

| Punkt | Stand |
| --- | --- |
| 1 Error-Workflow im Sofort-Lauf | **erfüllt am 2026-12-03, siehe Teil 2.** Stand 2026-12-02: offen. Der Fehler-Stopp lässt sich nicht veröffentlichen, solange „Alert owner“ keine Gmail-Credential hat, und n8n trägt einen unveröffentlichten Workflow nicht als Error-Workflow ein |
| 2 Unveröffentlichter Dispatcher | **beantwortet am 2026-12-03, siehe Teil 2.** Stand 2026-12-02: nur für den manuellen Lauf beantwortet: Dort startet der Sofort-Lauf den unveröffentlichten Dispatcher. Für einen echten Lauf (veröffentlichte Agent-Tools) offen, weil Agent-Tools sich nicht veröffentlichen lässt, solange „Appointment: calendar event“ keine Google-Calendar-Credential hat |
| 3 Aufrufrecht | **erfüllt.** Agent-Tools durfte den Dispatcher aufrufen (`callerPolicy: workflowsFromAList`) |
| 4 Zwei gleichzeitige Läufe | **offen.** Braucht die LiveKit-Credential für StepSales, `Config.livekit_api_key` und ein Ziel für den Testanruf |

**Was dabei herauskam:**

- n8n veröffentlicht einen Workflow nur, wenn jeder Node seine Pflicht-Credential hat. Vor Schritt 3 der Aktivierung müssen deshalb „StepSales Gmail“ und „StepSales Google Calendar“ angelegt und zugewiesen sein.
- Die Reihenfolge „erst Fehler-Stopp veröffentlichen, dann als Error-Workflow setzen“ (Schritte 3 und 4) erzwingt n8n.
- Das Fenster im „Gate“ endet 15 Minuten vor `call_window_end`. Nach 16:45 Uhr hört der Dispatcher auch bei `dial_enabled` = `true` ohne Fehler auf, noch vor der Prüfung von `livekit_api_key`.
- Über den n8n-MCP lässt sich Agent-Tools manuell starten, ohne das Webhook-Secret zu kennen. Das betrifft nur angemeldete Nutzer von n8n, nicht die öffentliche Adresse.
- In n8n vorhanden: „StepSales Airtable“, „StepSales Tools Secret“, „StepSales Alerts (Telegram)“. Es fehlen: „StepSales Gmail“, „StepSales Google Calendar“, „StepSales LiveKit (Dispatcher)“.

## Prüfungen vor der Aktivierung, Teil 2 (2026-12-03, #110)

Freigabe: Adel im Chat am 2026-12-03 („Hajmo sad #110“), im Rahmen der Freigabe vom 2026-12-02. Agent-Tools lässt sich weiter nicht veröffentlichen (Google-Calendar-Credential fehlt). Punkte 1 und 2 wurden deshalb mit drei Wegwerf-Workflows im **gleichen Aufbau** geprüft: veröffentlichter Webhook-Workflow → „Execute Workflow“ mit `waitForSubWorkflow: false` → Sub-Workflow mit Error-Workflow. Danach archiviert. Kein StepSales-Workflow hat gewählt oder Mails an Kunden geschickt; `Config.dial_enabled` blieb `false`.

| Prüfung | Ausführungen | Ergebnis |
| --- | --- | --- |
| 1 Error-Workflow im Sofort-Lauf | Parent 121379, Sub 121380 (error, Modus `integrated`), Error-Workflow 121381 (Modus `error`) | **erfüllt.** Ein Fehler im nicht abgewarteten Sub-Workflow startet dessen Error-Workflow |
| 2 Unveröffentlichter Dispatcher | Parent 121383, 121384 (error) | **beantwortet:** Im echten Lauf startet n8n einen unveröffentlichten Sub-Workflow **nicht** („Workflow is not active and cannot be executed.“). Der Aufrufer läuft auf einen Fehler |
| — Veröffentlichen | — | n8n lässt einen Workflow, der einen unveröffentlichten Sub-Workflow aufruft, gar nicht erst veröffentlichen („Please publish all referenced sub-workflows first“) |

**Geändert (bleibt so):**

- „StepSales – Fehler-Stopp“ `uXKc4PcGND3EImxI` veröffentlicht (Version `31a12aa6-69b4-4681-b961-9a51ea99c148`). Er läuft nur bei einem Fehler eines Workflows, der ihn als Error-Workflow hat. Gmail-Credential seit #118 vorhanden.
- Dispatcher `24V2NkLhWgBrSgWW`: Error-Workflow = Fehler-Stopp. Dispatcher bleibt unveröffentlicht.

**Folgen:**

- „Dispatcher deaktivieren“ stoppt auch den Sofort-Lauf aus Agent-Tools. Die Antwort an den Agenten geht vorher raus („Respond“ läuft vor „Outcome: refill lines“); der Agent-Tools-Lauf endet danach mit Fehler. Agent-Tools hat keinen Error-Workflow, löst also keinen Fehler-Stopp aus.
- Reihenfolge bei der Aktivierung: erst Dispatcher, dann Agent-Tools veröffentlichen (n8n erzwingt das).

Punkt 4 (zwei gleichzeitige Läufe): erfüllt am 2026-12-07, siehe Teil 3.

## Prüfungen vor der Aktivierung, Teil 3 (2026-12-07, #173)

Freigabe: Adel im Chat am 2026-12-07 („bestätige“), Testnummer von Adel. **Dispatcher blieb inaktiv; `Config.dial_enabled` stand nur für den Test auf `true` und ist danach wieder `false`.**

**Geändert (bleibt so):**

- Token-Node „Create LiveKit token“ im Dispatcher nutzt jetzt die JWT-Credential **„StepSales LiveKit“** (`fn378RXRbZDJUJCz`) statt „LiveKit lina-oai“. Der Quelltext (`dispatcher.ts`) nennt sie „StepSales LiveKit (Dispatcher)“; in n8n heißt sie „StepSales LiveKit“. Beim nächsten Übernehmen aus dem Quelltext die Credential von Hand zuweisen.
- `Config.livekit_api_key` gesetzt: Key-ID des LiveKit-Projekts StepSales. Der Wert steht nur in Airtable (`airtable/schema.md`, Abschnitt „Config-Schlüssel“); hier stand er bis zum 2026-12-14 (#232, Befund N1).
- Test-Lead „TEST Musterbau GmbH“: `Telefon` = Testnummer von Adel, `Wählbar` = an.

**Punkt 4 (zwei gleichzeitige Läufe):** zwei manuelle Läufe über den Takt-Auslöser, rund 1 s versetzt, `max_parallel_calls` = 1.

| Lauf | Ausführung | Ergebnis |
| --- | --- | --- |
| 1 | `139733` | Lead reserviert, Reservierung nach der Wartezeit bestätigt, Zeile `call-SqxBI8dQB4VjwN-mxd7cwtbaccs` in `Anrufe`, `CreateDispatch` 200 OK (`AD_VgUNs7vYafJ8`) |
| 2 | `139734` | denselben Lead gewählt, beim frischen Lesen die Reservierung von Lauf 1 gesehen, nichts reserviert, kein Dispatch |

**Erfüllt:** genau ein Dispatch, genau eine Zeile in `Anrufe`. Nicht abgedeckt: zwei Läufe, die beide vor dem Schreiben der Reservierung lesen (Entscheidung erst nach der Wartezeit). Ob der Anruf selbst zustande kam, ist nicht geprüft (SIP, #18).

## Stand in n8n: Lead-Workflows (2026-12-06, #149)

Freigabe des Owners im Chat am 2026-12-06, 20:03 MEZ („bestätige schritt 3“). Übernommen wurde der Stand von `main` (`b809b99`, PR #156) für #149. **Beide Workflows sind inaktiv; es wurde nichts ausgeführt.**

| Workflow | Übernommen (MEZ) | Version in n8n danach | Version davor |
| --- | --- | --- | --- |
| Lead-Quellen `XTKudoj6KRgFuq69` | 20:20 | `be7d2498-c3c5-4c4d-a071-64bc23d4f74f` | `d483d98b-8da2-4179-a73d-7ae84a1fddf0` |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | 20:13 und 20:17 | `95042984-040a-4351-9f55-12362468b727` (Zwischenstand `15d9e237-13c6-426c-9cdf-81126b18a011`) | `9b9e292e-9bb2-449d-96f0-a6737b31726f` |

**Geändert:**

- Lead-Quellen: Code-Nodes „Aufbereiten“, „Läufe vorbereiten“, „Firmen vorbereiten“, „Anzeigen vorbereiten“. „Firmen lesen“ liest zusätzlich `Website-Domain Quelle`, `Straße`, `Firmenadresse (Quelle)`; „Firmen neu lesen“ zusätzlich `Website-Domain Quelle`.
- Leads aus Firmen: Code-Node „Leads berechnen“. „Leads lesen“ liest zusätzlich `Anzeigen-Titel` und `Anzeige`.
- Nicht geändert: alle anderen Nodes, Verbindungen, IDs, Credentials, Beschreibung und Notiz der Workflows.

**Wie übernommen:** `update_workflow` (n8n-MCP) mit `updateNodeParameters` je Node. Lead-Quellen in einem Aufruf (sechs Operationen), Leads aus Firmen in zwei.

**Wie geprüft:** n8n rechnet den Unterschied zwischen zwei Versionen selbst (`get_workflow_versions_diff`) und gibt bei Code-Nodes den alten und den neuen Code vollständig aus. Diese Ausgabe wurde als Datei mit dem Quelltext verglichen (Zeichen für Zeichen, dazu Länge und SHA-256). Der Code „davor“ ist gleich dem genannten Commit, der Code „danach“ gleich `main`:

| Node | davor = Commit | Zeichen danach | SHA-256 danach (erste 12 Zeichen) |
| --- | --- | --- | --- |
| Lead-Quellen / Aufbereiten | `124f472` | 38728 | `7d7cb20de438` |
| Lead-Quellen / Läufe vorbereiten | `124f472` | 569 | `aa5f0865545d` |
| Lead-Quellen / Firmen vorbereiten | `124f472` | 1034 | `841d184bc014` |
| Lead-Quellen / Anzeigen vorbereiten | `124f472` | 2270 | `520e945b0b10` |
| Leads aus Firmen / Leads berechnen | `3351e75` | 36282 | `6e123ac0d357` |

- Laut n8n-Diff sind sonst keine Nodes geändert, hinzugefügt oder entfernt und keine Verbindungen geändert. Die Feldlisten zeigen genau die oben genannten Zusätze.
- Lead-Quellen danach ganz aus n8n gelesen: Aufbereiten, Läufe vorbereiten, Firmen vorbereiten und Anzeigen vorbereiten sind gleich `main`; „Quellen planen“ weicht ab (siehe unten).
- Beide Workflows: `active: false`, keine aktive Version. Abfrage der Ausführungen für den 2026-12-06: keine.

**Nicht geprüft:**

- Kein Lauf in n8n, auch kein Probelauf. Ob Airtable die neuen Felder so annimmt, zeigt erst ein Lauf.
- Nodes, die nicht geändert wurden und keine Code-Nodes sind (Airtable, If, Filter, Apify), wurden nicht Feld für Feld mit dem Quelltext verglichen.

**Abweichungen zwischen n8n und Repo (gefunden, nicht geändert):**

1. **„Quellen planen“ in Lead-Quellen.** In n8n steht ein Testmodus „Lauf 2026-12-04 (Adel)“: 22 Suchbegriffe, stellenanzeigen.de bis 200 Anzeigen (10 je Suchbegriff) mit Deckel 4 $, StepStone 5 je Suchbegriff mit Deckel 1 $. Im Repo (`config/sources.json`): 3 Suchbegriffe, 10 Anzeigen mit Deckel 0,30 $, StepStone 3 je Suchbegriff mit Deckel 0,10 $. Außerdem ist in n8n der Hinweistext zu Indeed gekürzt. Der übrige Code des Nodes ist gleich. Die Beschreibung des Workflows in n8n und die Übersicht oben nennen noch „Testmodus < 0,50 $“. **Erledigt am 2026-12-07** (Entscheidung Adel: „vrati na 0,50 $“, dann „bestätige“): Code von „Quellen planen“ in n8n durch den Stand von `main` ersetzt; Länge 3.848 Zeichen, SHA-256 `cbb9e2dae536…`, Zeichen für Zeichen gleich. Workflow inaktiv, kein Lauf. Größere Läufe künftig über `config/sources.json` und den Generator, damit Repo und n8n gleich bleiben.
2. **Stand vor der Übernahme.** Lead-Quellen lief in n8n mit lead-core `2026-12-01.2` (Commit `124f472`). Der Stand `2026-12-01.3` (`3351e75`) war dort nicht übernommen.
3. **Versionen in n8n.** n8n bewahrt alte Versionen nicht dauerhaft auf (siehe Nachtrag bei „Stand in n8n (2026-12-02, #106)“). Die Versionen aus der Spalte „Version davor“ waren direkt nach der Übernahme noch vorhanden (Lead-Quellen 20:20 MEZ, Leads aus Firmen 20:17 MEZ).
4. **Erledigt: „Anzeigen vorbereiten“ in Lead-Quellen (#162).** Die Korrektur der Verknüpfung für Anzeigen ohne PLZ ist seit 2026-12-07, 00:49 MEZ, in n8n übernommen (siehe Nachtrag unten).

**Nachtrag 2026-12-07 (#162):** Freigabe des Owners im Chat, 00:48 MEZ („bestätige übernahme“). In Lead-Quellen wurde nur der Code-Node „Anzeigen vorbereiten“ auf den Stand von `main` (`dca5998`, PR #163) gebracht, mit `update_workflow` (eine Operation). Version danach `1ec9f130-6406-473a-8f0f-65c92c9d4907`, davor `be7d2498-c3c5-4c4d-a071-64bc23d4f74f`. Der Workflow ist weiter inaktiv; es wurde nichts ausgeführt.

- Vor der Änderung den Workflow ganz gelesen: „Anzeigen vorbereiten“ gleich dem Stand vor #162 (2270 Zeichen, `520e945b0b10`).
- Nach der Änderung ganz gelesen: „Anzeigen vorbereiten“ ist Zeichen für Zeichen gleich `main` (2586 Zeichen, `fc98af1a1b17`). „Aufbereiten“, „Läufe vorbereiten“ und „Firmen vorbereiten“ sind unverändert gleich `main`. Alle übrigen Nodes und die Verbindungen sind gegenüber vorher unverändert (Vergleich über Hash). „Quellen planen“ weicht weiter ab wie in Punkt 1.
- Abfrage der Ausführungen seit 2026-12-05: keine.
- Nicht geprüft: kein Lauf. Ob die Verknüpfung in einem echten Lauf greift, zeigt erst der nächste Lead-Lauf.
- Rückweg: „Anzeigen vorbereiten“ aus `3c866e4` (`git show 3c866e4:n8n/workflows/src/lead-quellen.ts`).

**Zurück auf den alten Stand:** in n8n unter „Versionen“ die „Version davor“ wiederherstellen, solange es sie gibt. Sonst aus dem Repo: die vier Code-Nodes von Lead-Quellen aus `124f472`, „Leads berechnen“ aus `3351e75` (jeweils `git show <commit>:n8n/workflows/src/<datei>`), und die oben genannten Zusätze aus den drei Feldlisten entfernen. „Quellen planen“ dabei nicht anfassen. Die neuen Felder in Airtable können bleiben; der alte Stand schreibt sie nicht.

## Stand in n8n: Anzeigentext nachtragen (2026-12-06, #149)

Freigabe des Owners im Chat am 2026-12-06, 23:48 MEZ („bestätige punkt 2“). Angelegt wurde der Stand von `main` (`4935c01`, PR #158). **Der Workflow ist inaktiv.** Beim Anlegen wurde nichts ausgeführt und nichts in Airtable geändert; Zähllauf und Schreiblauf stehen weiter unten.

| Workflow | Angelegt (MEZ) | Version in n8n | Was |
| --- | --- | --- | --- |
| Anzeigentext nachtragen `voEnN7tYhwFYoCVs` | 23:52 | `b92cd4c9-022a-497a-aa5a-0b08c6ec493c` | angelegt mit `create_workflow_from_code` (n8n-MCP) aus `src/anzeigentext-nachtragen.ts` |
| | 23:52 | `4b851697-f4ec-4cca-abb0-8a25ef7f3575` | Credential der vier Airtable-Nodes umgestellt |
| | 2026-12-07, 00:11 | `d232f5a9-6714-40e6-b699-be8d2e3c36a2` | nur für den Schreiblauf: `NUR_ZAEHLEN = false` |
| | 2026-12-07, 00:16 | `305a95f4-86f5-4817-afa7-ed9da6113c85` (aktueller Stand) | `NUR_ZAEHLEN` wieder `true`; wieder gleich dem Quelltext |

- Ort: persönliches Projekt des Owners in n8n, kein Ordner. Nur manueller Trigger, nicht veröffentlicht (`active: false`, keine aktive Version, `triggerCount` 0).
- **Credentials:** n8n wies beim Anlegen den vier Airtable-Nodes von selbst „Airtable – Lina Outbound“ zu. Sie stehen jetzt auf „StepSales Airtable“ (`4mKooIbYfKHIPPlE`). Die beiden Apify-Nodes nutzen „Apify account“ (`geTBM1kNRbgHPjRp`).
- Schalter im Node „Einstellungen“: `NUR_ZAEHLEN = true`.

**Wie geprüft:** Der Workflow wurde nach dem Anlegen ganz aus n8n gelesen (`get_workflow_details`) und per Skript mit `main` verglichen.

| Node | Zeichen | SHA-256 (erste 12 Zeichen) | Ergebnis |
| --- | --- | --- | --- |
| Einstellungen | 802 | `e4d7a121c01d` | gleich dem Quelltext |
| Datensätze wählen | 1134 | `2184ad5c0977` | gleich dem Quelltext |
| Nachtrag berechnen (mit `lead-core.js` und `backfill-core.js`) | 43633 | `11bb210535f7` | gleich dem Quelltext |
| Anzeige vorbereiten, Firma vorbereiten, Ergebnis | je 107 | `f39b7406e71c` | gleich dem Quelltext |

- Ebenfalls gleich dem Quelltext: Typ und Version aller 16 Nodes, alle Parameter der Apify-, Airtable- und Filter-Nodes (Base, Tabellen, Feldlisten, `limit`, Bedingungen), die Schalter `executeOnce` und `alwaysOutputData`, alle Verbindungen und die Notiz. Zusammen 17 Nodes.
- Abfrage der Ausführungen des Workflows: keine.

### Zähllauf (2026-12-07, #149)

Freigabe des Owners im Chat am 2026-12-07, 00:00 MEZ („bestätige punkt 3“). Ausführung `137210`, manuell, 00:01 MEZ, 19 Sekunden, Erfolg. Vor dem Start erneut geprüft: Workflow unverändert (Version `4b851697-f4ec-4cca-abb0-8a25ef7f3575`), `NUR_ZAEHLEN = true`.

**Der Lauf hat nichts geschrieben.** „Anzeige vorbereiten“, „Anzeige aktualisieren“, „Firma vorbereiten“ und „Firma aktualisieren“ liefen nicht (die Filter davor gaben nichts weiter). Gegenprobe in Airtable nach dem Lauf: 0 Anzeigen mit `Anzeigentext`, `Adresse (Quelle)` oder `Straße`; 0 Firmen mit `Straße`, `Firmenadresse (Quelle)` oder `Website-Domain Quelle`.

Gelesen: 31 Datensätze aus dem Zeitraum 2026-12-01 bis 2026-12-04, 257 Einträge, keiner ohne ID, keiner mit unklarer Quelle. In Airtable: 216 Anzeigen, 202 Firmen.

| | stellenanzeigen.de | StepStone | zusammen |
| --- | --- | --- | --- |
| Einträge gelesen | 129 | 128 | 257 |
| davon verschiedene Anzeigen | 118 | 98 | 216 |
| in Airtable gefunden | 118 | 98 | 216 |
| nicht in Airtable | 0 | 0 | 0 |
| Anzeigen in Airtable ohne Treffer | 0 | 0 | 0 |
| bekäme `Anzeigentext` | 118 | 98 | 216 |
| Text schon da / Eintrag ohne Text | 0 / 0 | 0 / 0 | 0 / 0 |
| bekäme `Adresse (Quelle)` | 118 | 64 | 182 |
| bekäme `Straße` | 14 | 37 | 51 |

- Textlänge der 216 Texte: kleinste 648, Median 3.076, 90 % bis 4.589, größte 6.403 Zeichen. 115 Texte haben mehr als 3.000 Zeichen, einer mehr als 6.000 (für #152).
- Firmen: 150 von 202 bekämen mindestens ein Feld. `Straße` 50, `Firmenadresse (Quelle)` 83, `Website-Domain` aus der E-Mail-Adresse 56, aus einer Website 0.
- **6 E-Mail-Domains kämen bei mehr als einer Firma vor** (zum Beispiel Vermittler). Vor dem Schreiblauf entscheidet der Owner, ob das so geschrieben wird. Eine abgeleitete Domain dient nie dem Firmen-Abgleich (ADR-0023).
- **7 Anzeigen haben in Airtable keine verknüpfte Firma** (alle StepStone, angelegt am 2026-12-04). Sie bekämen ihren Text; eine Firma bekäme aus ihnen nichts. Das ist ein Befund am Bestand, der Lauf hat daran nichts geändert. Ursache nicht untersucht.

### Schreiblauf (2026-12-07, #149)

Freigabe des Owners im Chat am 2026-12-07, 00:06 MEZ („bestätige punkt 4“), dazu die Wahl „Schreiben wie gezählt“ für die 6 E-Mail-Domains, die bei mehr als einer Firma vorkommen.

1. 00:11 MEZ: im Node „Einstellungen“ `NUR_ZAEHLEN` auf `false` gestellt. Danach den Workflow ganz gelesen: genau diese eine Zeile weicht vom Quelltext ab.
2. 00:12 bis 00:15 MEZ: Ausführung `137248`, manuell, 3 Minuten 27 Sekunden, Erfolg. Die Zusammenfassung ist Zahl für Zahl gleich dem Zähllauf.
3. 00:16 MEZ: `NUR_ZAEHLEN` wieder auf `true`. Danach den Workflow ganz gelesen: wieder gleich `main`.
4. 00:17 MEZ: Kontroll-Zähllauf, Ausführung `137264`: 0 Anzeigen und 0 Firmen zu ändern; bei allen 216 Anzeigen „Text schon da“.

**In Airtable nach dem Lauf gezählt (gleich den Zahlen des Zähllaufs):**

| Tabelle | Feld | gefüllt |
| --- | --- | --- |
| Stellenanzeigen (216) | `Anzeigentext` | 216 (keine Anzeige ohne Text) |
| | `Adresse (Quelle)` | 182 |
| | `Straße` | 51 |
| Firmen (202) | `Straße` | 50 |
| | `Firmenadresse (Quelle)` | 83 |
| | `Website-Domain Quelle` | 56, alle `email` |

- Stichprobe: eine StepStone-Anzeige ganz gelesen. Text lesbar und mit Zeilenumbrüchen, `Adresse (Quelle)`, `Straße` und `PLZ` passen zueinander. Die übrigen Texte wurden nicht einzeln gelesen.
- Der Workflow schreibt nur die genannten Felder (ein Test prüft das) und hat keinen Node für Leads. Die Zahl der Anzeigen (216) und Firmen (202) ist unverändert; `Leads.Anzeige` ist weiter bei allen Leads leer (nach dem Lauf geprüft).
- Die 7 StepStone-Anzeigen ohne verknüpfte Firma haben ihren Text bekommen; seit 2026-12-07 sind sie mit ihrer Firma verknüpft (siehe „Verknüpfung Anzeige → Firma“).

**Rückweg, falls nötig:** Vor dem Lauf waren diese Felder überall leer (geprüft). Leeren von `Anzeigentext`, `Adresse (Quelle)` und `Straße` in `Stellenanzeigen` sowie von `Straße` und `Firmenadresse (Quelle)` in `Firmen` stellt den alten Stand her; bei den 56 Firmen mit `Website-Domain Quelle` = `email` zusätzlich `Website-Domain` und `Website-Domain Quelle`. Das gilt nur, bis ein neuer Import diese Felder schreibt.

**Abweichung zwischen n8n und Repo:** keine am Workflow. n8n meldet beim Anlegen einen Hinweis zur Darstellung (16 Nodes ohne Gruppen); der Quelltext hat bewusst keine Gruppen.

**Workflow danach:** Er ist erledigt und kann unberührt bleiben; ein neuer Lauf im Zählmodus ändert nichts. Er lässt sich in n8n archivieren; das macht der Owner oder gibt es frei.

## Stand in n8n: Anzeige an die Agentin (2026-12-07, #152)

Freigabe des Owners im Chat am 2026-12-07, 01:21 Uhr („bestätige übernahme 152“). Übernommen wurde der Stand von `main` (`fef749e`, PR #165). **Kein Lauf, nichts aktiviert, nichts veröffentlicht.**

| Workflow | Übernommen (MEZ) | Version in n8n danach | Version davor | Zustand |
| --- | --- | --- | --- | --- |
| Dispatcher `24V2NkLhWgBrSgWW` | 01:23 | `5ac4956c-9ed2-4fa9-a28c-1aaf0065f1d2` | `92262105-6ac3-4b0a-98b1-9c8e0eaf9129` | inaktiv wie vorher |
| Inbound `jkSywgFAkTd5nmuJ` | 01:25 als Entwurf, **veröffentlicht um 02:05** | `eb0267cf-6a4d-4139-89c6-1abee1d7bfe2` | `b9cbceb0-e63d-4f37-8c85-b2ed34a47aa7` | aktiv; **seit 02:05 Uhr läuft live die neue Version** |

**Inbound war von 01:25 bis 02:05 Uhr nur Entwurf.** n8n trennt Entwurf und veröffentlichte Version (`activeVersionId` und `versionId`). Veröffentlicht wurde erst nach dem Deploy der Agents, in dieser Reihenfolge:

1. Agents mit dem Stand von `main` ab `fef749e` deployen. **Erledigt am 2026-12-07** laut Bericht der Deploy-Sitzung (`ba80a98`; Versionen in [`docs/runbooks/deploy.md`](../../docs/runbooks/deploy.md)).
2. Erst dann „Inbound“ in n8n veröffentlichen. **Erledigt am 2026-12-07, 02:05 Uhr** (siehe unten).
3. Erst dann „Leads aus Firmen“ laufen lassen (füllt `Leads.Anzeige`). **Erledigt am 2026-12-07, 02:06 Uhr** (siehe unten).

Grund: Ein Inbound-Agent mit Code vor PR #165 gibt die Antwort von `lookup_caller` und `link_inbound_call` unverändert an das Modell weiter. Mit der neuen n8n-Version stünde der Anzeigentext dann roh im Tool-Ergebnis, außerhalb des geschützten Datenblocks. Erst der neue Agent-Code nimmt die beiden Felder aus den Tool-Ergebnissen heraus (`inbound.for_model`). Zum Zeitpunkt der Übernahme war nicht bekannt, welcher Stand in LiveKit läuft; seit dem Deploy vom 2026-12-07 ist es laut Bericht `ba80a98`. Beim Dispatcher gibt es das Problem nicht: Ein älterer Agent liest die zusätzlichen Felder in den Metadaten nicht.

**Geändert:**

| Workflow | Was |
| --- | --- |
| Dispatcher | neuer Node „Find postings“ (Airtable, Tabelle `Stellenanzeigen`, Felder `Anzeigentext` und `URL`, einmal je Lauf, immer mit Ausgabe, Credential „StepSales Airtable“) zwischen „Find first calls“ und „Build dispatch“; „Read reservations“ liest zusätzlich `Anzeige`; „Build dispatch“ setzt `lead.anzeigen_text` (höchstens 7.000 Zeichen) und `lead.anzeigen_url`; Gruppe „Dispatch“ um den Node ergänzt |
| Inbound (Entwurf) | neue Nodes „Lookup: find postings“ und „Link: find posting“ (wie oben, dazu `onError: continueRegularOutput`); der gemeinsame Code-Vorspann in „Lookup: build“, „Link: build“, „Create: decide“ und „Create: call payload“ liefert `anzeigen_text` und `anzeigen_url` je Treffer; Gruppen „lookup_caller“ und „link_inbound_call“ um die Nodes ergänzt |

**Geprüft (2026-12-07, 01:23 bis 01:26 Uhr):**

- Vor der Übernahme beide Workflows in n8n gelesen (Dispatcher inaktiv, Inbound aktiv, Versionen wie in der Tabelle unter „davor“).
- `validate_node_config` für den neuen Airtable-Node: gültig. `update_workflow`: 8 bzw. 16 Operationen angewendet, keine übersprungen; einzige Warnung ist die bekannte zur Zahl der Gruppen (schon vorher da).
- Versions-Diff von n8n für beide Workflows gelesen: genau die oben genannten Änderungen, sonst nichts.
- Code der fünf geänderten Code-Nodes und die drei Formeln: aus dem Diff in eine Datei übertragen und per Skript mit dem Quelltext verglichen, Zeichen für Zeichen gleich.

| Node | Zeichen | SHA-256 (Anfang) |
| --- | --- | --- |
| Dispatcher „Build dispatch“ | 2.364 | `4fa49c0f18f2` |
| Inbound „Lookup: build“ | 3.826 | `c7849e0772fe` |
| Inbound „Link: build“ | 3.137 | `982c36f282c4` |
| Inbound „Create: decide“ | 3.006 | `f13ef8c14fe7` |
| Inbound „Create: call payload“ | 2.864 | `4a15d32f7b3d` |

- Keine Ausführung beider Workflows seit 2026-12-07, 00:00 Uhr MEZ (in n8n abgefragt).
- **Nicht geprüft (Stand der Übernahme, 01:26 Uhr):** ein Lauf (weder Dispatcher noch Inbound-Entwurf), die Dauer des zusätzlichen Airtable-Aufrufs, der Stand der Agents in LiveKit. Was danach geprüft wurde, steht im nächsten Abschnitt.

**Rückweg:** n8n hält alte Versionen nur etwa 24 Stunden; so lange lässt sich Inbound in n8n wieder auf `b9cbceb0…` setzen. Danach über das Repo: Stand vor PR #165 ist Commit `3efded4`. Die Verknüpfung in Airtable lässt sich zurücknehmen, indem `Leads.Anzeige` geleert wird; sonst hat der Lauf nichts geändert, was sich nicht neu berechnen lässt.

### Veröffentlicht und verknüpft (2026-12-07, 02:05 bis 02:10 Uhr)

Anweisung des Owners im Chat am 2026-12-07, 02:03 Uhr („mach das fertig“ zu den offenen Punkten: Inbound veröffentlichen, „Leads aus Firmen“ laufen lassen). Voraussetzung: Die Agents laufen laut Bericht der Deploy-Sitzung auf `ba80a98` ([`docs/runbooks/deploy.md`](../../docs/runbooks/deploy.md)).

**Inbound veröffentlicht**

- Vorher ein Testlauf des Entwurfs mit simulierten Daten (`test_workflow`, Ausführung `137622`): Trigger und alle Airtable-Nodes waren durch fiktive Daten ersetzt, es wurde nichts gelesen und nichts geschrieben. Ergebnis von `lookup_caller`: Treffer erkannt, `anzeigen_text` (bereinigt um Leerzeichen am Rand) und `anzeigen_url` im Treffer. Damit ist auch belegt, dass der Verweis auf den nicht ausgeführten Node „Link: find posting“ den Lookup-Pfad in n8n nicht stört.
- Veröffentlicht mit `publish_workflow` für genau die Version `eb0267cf-6a4d-4139-89c6-1abee1d7bfe2`. Danach in n8n gelesen: `active: true`, `activeVersionId` = `versionId` = `eb0267cf…`.
- **Nicht geprüft:** ein echter Aufruf des Webhooks (er würde einen Anruf in `Anrufe` anlegen), die Formeln der beiden Lese-Nodes gegen das echte Airtable, die Dauer des zusätzlichen Aufrufs.

**„Leads aus Firmen“ gelaufen** (`sxsIozeOtAoN4TBk`, Ausführung `137628`, 02:06:39 bis 02:07:16 Uhr, Erfolg)

- Vor dem Lauf, nur lesend: `Leads`, `Firmen` und `Stellenanzeigen` aus Airtable gelesen (59, 202 und 216 Datensätze, jeweils alle) und den Code von „Leads berechnen“ lokal damit ausgeführt. Der Code in n8n war am 2026-12-06 Zeichen für Zeichen gleich `main` (36.282 Zeichen, `6e123ac0d357`), die Version in n8n seitdem unverändert (`95042984…`). Vorschau: 55 Aktualisierungen, 0 neue Leads; jede Aktualisierung setzt genau eine Anzeige (gleicher Titel, gleiche Firma), sonst ändern sich nur `Geprüft am` und `Regel-Version`.
- Nach dem Lauf `Leads` erneut gelesen und Feld für Feld mit dem Stand davor verglichen:

| Punkt | Wert |
| --- | --- |
| Leads vorher und nachher | 59 und 59, dieselben Datensätze |
| `Anzeige` gesetzt | 55 (alle echten Leads), bei allen 55 die berechnete Anzeige |
| Geänderte Felder | `Anzeige`, `Geprüft am`, `Regel-Version` (je 55 Leads); sonst keines |
| Leads ohne Änderung | 4 (die Test-Leads) |
| Neue Leads | 0 |
| `Wählbar` | weiter bei keinem Lead gesetzt |

- `Regel-Version` steht jetzt auf `eligibility 2026-12-01.1 / lead-core 2026-12-06.1` (vorher `lead-core 2026-12-01.3`). `Eligibility Status`, `Strategie`, `Score` und `Status` sind bei allen Leads gleich geblieben.
- Der Workflow ist weiter inaktiv und hat nur den manuellen Start.

- Gelesen wird nur die Anzeige aus `Leads.Anzeige` (erste Verknüpfung). Leads ohne Verknüpfung laufen wie bisher. In Airtable ist `Leads.Anzeige` seit dem Lauf vom 2026-12-07 (Ausführung `137628`) bei den 55 echten Leads gesetzt; neue Leads bekommen die Verknüpfung beim Anlegen.
- Fehlerverhalten: Im Dispatcher endet ein Lesefehler wie jeder andere Fehler dort im Fehler-Stopp (fail-closed, `AGENTS.md` §5). Im Inbound-Workflow läuft die Zuordnung des Anrufers ohne Anzeigentext weiter.
- Mehr Aufrufe: ein Airtable-Aufruf je Dispatcher-Lauf, in dem gewählt wird, und einer je `lookup_caller` bzw. `link_inbound_call`. Bei `lookup_caller` liegt er vor der Begrüßung; wie lange er dauert, ist nicht gemessen.
- Geprüft: `agent/tests/test_n8n_anzeige.py` (Code-Nodes mit fiktiven Daten, Formeln der Lese-Nodes, Tabellen und Felder gegen `airtable/schema.json`). Beide Dateien lassen sich mit einem Platzhalter für das SDK laden (25 bzw. 33 Nodes, vorher 24 und 31). Die Prüfung in n8n steht oben.
- Verträge: [`dispatch-metadata.md`](../../docs/contracts/dispatch-metadata.md), [`inbound-webhook.md`](../../docs/contracts/inbound-webhook.md).

## Quelltext weiter als n8n: Stripe-Versand und Rechnungsanschrift (2026-12-07, #144)

**Nur Quelltext. In n8n, Airtable und Stripe ist nichts geändert.** „Agent-Tools“ antwortet in n8n auf `send_payment_link` weiter immer `payment_not_enabled`; `save_billing_address` kennt n8n noch nicht (400 `bad_request`). Entscheidungen: [ADR-0024](../../docs/adr/0024-rechnungsversand-durch-stripe.md), [ADR-0025](../../docs/adr/0025-rechnungsanschrift-im-gespraech.md).

| Workflow | Was im Quelltext neu ist |
| --- | --- |
| Zahlung (`src/zahlung.ts`) | Eingabe optional `lead_id`; Sperren `lead_dnc`, `test_mode` (mit Fehler-Log `warn`) und `billing_address_missing` vor jedem Stripe-Aufruf; Stripe-Kunde mit Anschrift; Vermerk mit Marke; neue Nodes „Invoice: find follow-up“ (liest vor „Invoice: get lead“, ob die offene Rechnung schon verschickt wurde), „Stripe: send invoice“, „Invoice: after send“, „Invoice: follow-up payload“, „Invoice: store follow-up“, „Invoice: sent?“, „Invoice: send log payload“, „Invoice: write send log“, „Invoice: blocked?“, „Invoice: block log payload“, „Invoice: write block log“; „Invoice: result“ antwortet aus „Invoice: after send“ |
| Agent-Tools (`src/agent-tools.ts`) | Tool `save_billing_address` (Router-Ausgang 8, nach `kanaele_empfehlen`; „Billing address: compute“, „save?“, „update lead“, „result“); `send_payment_link`: „Payment link: not enabled“ ersetzt durch „Payment link: check“, „create?“, „create invoice“ (ruft „Zahlung“ `w3giwJuK4l2xNV4D` auf), „Payment link result“ |

**Stand der Übernahme (#145):**

| Schritt | Stand |
| --- | --- |
| 1 Felder am Lead | erledigt (2026-12-07): alle fünf Felder in Airtable vorhanden, Typen geprüft |
| 2 „Zahlung“ | erledigt (2026-12-07, „bestätige“ von Adel): Version `96517799-ce5f-4edb-8a5d-501b24ebcb63`, Rückfall `b9382cf0-d0f2-4646-909f-40cecb46fca9`. 11 neue Nodes, 62 insgesamt. Alle Code-Nodes Zeichen für Zeichen gleich `main`; „Stripe: send invoice“ auf „StepSales Stripe Test“; Aufrufer nur „Agent-Tools“ (`RxfOpzUAF6C7yyoa`). Workflow inaktiv, `payment_enabled` unverändert `false`, kein Lauf |
| 3 „Agent-Tools“ | **erledigt** 2026-12-07: Stand `main` (`kanaele_empfehlen`, `save_billing_address`, `send_payment_link` ruft „Zahlung“), Version `347a5a8b…`, Rückfall `4acd9b94…`, inaktiv. Code-Nodes gegen den Quelltext geprüft; in „Channels result“ steht der Regex-Bereich U+0300–U+036F als Zeichen statt als Escape (gleiche Wirkung). |
| 4 Agents deployen, Prompt (#146) | zurückgestellt bis Go-Live (#180): Prompt-PRs #172 und #183 warten auf Ausgangswert #112 und Freigabe des Wortlauts |
| 5 Testfälle im Runbook | teilweise (2026-12-07, „bestätige“ von Adel): Fälle 1, 2, 4, 5, 11, 12, 13 bestanden über „Agent-Tools“ im manuellen Lauf (Stripe-Testmodus, Test-Lead, Angebot `TEST-STRIPE-4`, Rechnung `SA-0001`). `payment_enabled` nur für die Läufe an, danach wieder `false`. Fall 4/5: `invoice.paid` von `SA-0001` (Testkarte, Adel) manuell an „Zahlung“ übergeben, weil der Workflow inaktiv ist → Zahlung, Angebot, Lead `paid`, 583,10 €; zweimal → `duplicate: true`. Stripe-Mail im Testmodus kommt nicht an, auch nicht an eine Team-Adresse (`SA-0002`) → Mailtest im Go-Live (#180). Fall 8: erfundene Event-ID → 400 `event_not_found`. Fall 9/10 über „Agent-Tools“: Lead ohne Anschrift → `billing_address_missing`, DNC-Lead → `lead_dnc`, „Zahlung“ nicht aufgerufen, nichts in Stripe. Die Sperre `test_mode` in „Zahlung“ ist live nicht erreichbar, ohne an einem echten Lead eine Anschrift einzutragen; geprüft nur durch Unit-Tests. Fall 3: PDF A4 mit allen Pflichtangaben und Logo, keine Bankdaten (nur „Online bezahlen“). Fall 6: `SA-0002` in Stripe „außerhalb von Stripe bezahlt“ → `paid`, `Methode = bank_transfer`. Offen: 7 (braucht aktiven Workflow, Go-Live #180) |

Reihenfolge für die Übernahme (#145), jeder Schritt mit eigenem „bestätige“:

1. **Erledigt am 2026-12-07, 13:10 Uhr:** die fünf Felder am Lead in Airtable angelegt (`airtable/schema.md`, „Rechnungsanschrift am Lead“), `schema.json` nachgezogen. Sonst in Airtable nichts geändert.
2. „Zahlung“ übernehmen. Der neue Node „Stripe: send invoice“ braucht dasselbe Credential wie die übrigen Stripe-Nodes („StepSales Stripe Test“); n8n weist beim Anlegen sonst ein fremdes zu. In den Einstellungen „Agent-Tools“ (`RxfOpzUAF6C7yyoa`) als Aufrufer zulassen.
3. „Agent-Tools“ übernehmen. n8n veröffentlicht einen Workflow nur, wenn alle aufgerufenen Sub-Workflows veröffentlicht sind (Prüfungen Teil 2): erst „Zahlung“, dann „Agent-Tools“.
4. Agents deployen (Tool `save_billing_address`), danach die Prompt-Regel aus #146.
5. Testfälle im [Runbook](../../docs/runbooks/stripe-test.md), mit `Config.payment_enabled=true` nur für die Dauer des Tests.

Nicht geprüft: `validate_workflow` in n8n für beide Dateien; ob der Trigger „Create invoice“ (`inputSource: jsonExample`) das neue Feld `lead_id` vom Aufrufer durchreicht; ob Stripe im Testmodus eine Mail verschickt. Alle drei gehören zur Übernahme.

## Nur Quelltext: Töpfe und Budget für den TheirStack-Abruf (2026-12-10, #254, Teil 1)

**In n8n und TheirStack ist nichts geändert; in n8n gibt es weiter keinen Workflow, der TheirStack abruft.** Dieser Teil liefert die Rechenregeln mit Tests und die Startwerte. Der Workflow selbst (`lead-quellen-theirstack.ts`) steht seit Teil 2 im Repo, siehe den nächsten Abschnitt.

Entscheidung des Owners vom 2026-12-10, 13:00 Uhr: Die Regeln stehen in Airtable (`Lead-Regeln` mit `Lieferant` = `theirstack`), die festen Grenzen und die Startwerte im Repo.

**Was in Airtable steht und dort geändert wird:** Kampagne, Altersfenster, Fundorte (`Quellen`), `Limit Anzeigen je Lauf`, `Firmengröße bis`, eigene `Suchbegriffe`, die Schalter `Aktiv` und `Scraping aktiv`.

**Was im Repo steht:**

| Wo | Was | Wert |
| --- | --- | --- |
| `src/lib/theirstack-core.js` | Höchstzahl Credits je Lauf (`THEIRSTACK_MAX_CREDITS_PER_RUN`) | 268 |
| `src/lib/theirstack-core.js` | Seitengröße und Seiten je Suche im kostenlosen Tarif | 25 und 5, also höchstens 125 Anzeigen je Topf und Lauf |
| `src/lib/theirstack-core.js` | Gesperrte Adressen, in jeder Abfrage | `linkedin.com` (ADR-0015) |
| `src/lib/theirstack-core.js` | Erlaubte Fundorte und ihre Adressen | `indeed.com`, `stepstone.de`, `stellenanzeigen.de`; jeder andere Fundort ist aus |
| `config/theirstack.json` | Einstellungen der Suche ohne Feld in Airtable | Deutschland, nur offene Anzeigen, nur direkte Arbeitgeber, Telefonnummer im Anzeigentext; seit #325 `ohne_ausbildung_praktikum` (Titel-Ausschluss, siehe Abschnitt zu #325) |
| `config/theirstack.json` | Wohin freie Credits gehen (`umlegen_an_kampagnen`) | `K2_REPOSTING` |
| `config/theirstack.json` | Startwerte | die zwei Kampagnen und drei Regeln, wie am 2026-12-10 um 13:14 Uhr in Airtable angelegt |

**Regeln der Rechnung** (Entscheidungen vom 2026-12-10, 00:16 bis 00:55 Uhr, ADR-0030 Punkt 9):

- Je Regel und Fundort ein Topf. Jede Regel teilt ihr Limit gleichmäßig auf ihre Fundorte.
- Was ein Topf nicht lesen kann, geht nur an die Regeln der Kampagnen aus `umlegen_an_kampagnen`, zu gleichen Teilen, und dort an die Fundorte, die noch Anzeigen haben. Eine andere Kampagne bekommt nichts dazu. Was niemand aufnehmen kann, bleibt ungenutzt.
- Ist das Budget kleiner als die Summe der Limits, behalten die Regeln ihre Anteile.
- Eine Regel, die sich nicht eindeutig lesen lässt, ergibt keinen Topf und eine Meldung: keine oder mehrere Kampagnen, kein Alter „bis“, „von“ größer als „bis“, kein Limit, keine Fundorte, unbekannter Fundort, eine Region außer Deutschland, keine Suchbegriffe, doppelter Topf, Regel ohne Datensatz-Kennung. Fehlt die Zählung zu einem Topf, liest er nichts.
- Je Kampagne, Altersfenster und Fundort gilt genau eine Regel. Eine zweite Regel für denselben Topf wird gemeldet und nicht gelesen, auch wenn sie andere Suchbegriffe hat: Zwei Suchen über dasselbe Fenster können dieselbe Anzeige liefern, und jede Lieferung kostet. Mehrere Suchbegriffe gehören in dieselbe Regel.
- Schon gespeicherte Anzeigen gehen als `job_id_not` in jede Abfrage und in jede Zählung. Ein Topf wird mit Versatz gelesen (`offset`, `limit`), lückenlos und ohne Überschneidung: zuerst der Teil, der keine volle Seite füllt, danach volle Seiten zu 25. Grund: Der kostenlose Tarif erlaubt einen Versatz nur unter dem Fünffachen von `limit` (geändert in Teil 2; vorher war ein zweiter Abruf für den Rest vorgesehen).

Mit den Zählungen vom 2026-12-10, 00:29 bis 00:32 Uhr, und 268 Credits rechnet `theirStackBudget` wie am 2026-12-10 um 00:55 Uhr bestätigt: Kampagne 1 liest 45, 4 und 2 Anzeigen, die zwei Fenster von Kampagne 2 lesen 108 und 109 (Test `test_budget_of_the_owner_decision_from_00_31`).

**Annahmen von Claude, nicht einzeln vom Owner entschieden:**

- Die Höchstzahl 268 je Lauf ist das Guthaben, das für den Grundbestand freigegeben wurde. Nach einer Tariferhöhung muss sie per PR angehoben werden.
- `is_closed: false` gilt für jeden Topf, auch für Kampagne 1. Grund: Die Zuordnung (#215) verlangt eine offene Anzeige; eine geschlossene wäre bezahlt und nie zugeordnet. Kampagne 1 wurde in der Nacht ohne diesen Filter gezählt; die Zahlen können kleiner ausfallen.
- Ein Credit, der sich nicht gleich teilen lässt, geht an den Topf mit dem größeren Vorrat.
- Ob eine Kampagne `Entwurf` oder `Aktiv` ist, zählt für den Abruf nicht; es zählen nur `Aktiv` und `Scraping aktiv` der Regel.

**Nicht geprüft:** Ob TheirStack das Telefonmuster aus `lead-core` (`PHONE_IN_TEXT`) in genau dieser Schreibweise annimmt und ob die drei Adressen dieselben Treffer liefern wie die Zählungen der Nacht, zeigt erst der Zähllauf. Filternamen, Endpunkte (`POST /v1/jobs/search`, `POST /v1/jobs/search/count`), Kosten und die Grenzen des kostenlosen Tarifs sind am 2026-12-10 in der API-Referenz von TheirStack nachgelesen („Search Jobs“, „Counting results“, „Credits and metering“, „Avoiding getting the same job twice“).

## Workflow „Lead-Quellen (TheirStack)“ (2026-12-10, #254, Teil 2)

**Seit 2026-12-10, 15:20 Uhr, in n8n angelegt (`sfjTkghxLsk9h4iP`, inaktiv). Ein Zähllauf (15:21 Uhr) und ein Schreiblauf (16:25 Uhr) sind gelaufen; der Schalter steht wieder auf „nur zählen“.** Einzelheiten unter „Stand in n8n“ am Ende dieses Abschnitts und unter „Grundbestand geladen“.

`src/lead-quellen-theirstack.ts` ist **generiert**: Vorlage `templates/lead-quellen-theirstack.template.ts`, Generator `python n8n/workflows/scripts/gen_lead_quellen.py`. Eingebettet sind `lib/lead-core.js`, `lib/theirstack-core.js` (`2026-12-14.2`, seit #325), die Suchbegriffe, die Sperrliste und aus `config/theirstack.json` nur die Sucheinstellungen und die Empfänger freier Credits. Die Startwerte sind nicht eingebettet: Die Regeln liest der Workflow bei jedem Lauf aus Airtable. Tests: `agent/tests/test_lead_quellen_theirstack.py`.

**Ablauf**

1. „Einstellungen“: Schalter `NUR_ZAEHLEN`, im Repo immer `true`.
2. „Guthaben vorher“ (`GET /v1/billing/credit-balance`), „Kampagnen lesen“, „Lead-Regeln lesen“, „Stellenanzeigen lesen“ (nur Anzeigen mit `Quell-ID` `ts-…`).
3. „Töpfe planen“: je Regel mit `Lieferant` = `theirstack` und Fundort ein Topf. Ohne Topf bricht der Lauf mit Meldung ab.
4. „Zählen“ (`POST /v1/jobs/search/count`), ein Aufruf je Topf, 1,5 Sekunden Abstand. Kostet 1 Credit je Topf mit Treffern.
5. „Budget verteilen“: Budget = kleinerer Wert aus Guthaben und 268, minus die Kosten der Zählungen. Ausgabe ist die Übersicht (je Topf vorhanden, geplant, umgelegt, zu lesen). **Mit `NUR_ZAEHLEN = true` endet der Lauf hier.** Nur ein ausdrückliches `false` liest und schreibt.
6. „Verbrauch vormerken“ → „Quell-Läufe vormerken“ (#217, seit 2026-12-22 im Quelltext): je Topf ein Quell-Lauf mit `Status` = `running` und dem Höchstwert in `Credits verbraucht`. Danach „Abrufe“ und „Anzeigen lesen“ (`POST /v1/jobs/search`), je Topf höchstens fünf Abrufe zu höchstens 25 Anzeigen.
7. „Aufbereiten“: `mapTheirStackItem` → `normalizePosting` → `groupCompanies`. Jede gelieferte Anzeige wird gespeichert, auch eine unpassende, mit dem Grund in `Fehler`.
8. Speichern wie beim Apify-Import: `Quell-Läufe` (ein Datensatz je Topf, auch wenn er nichts gelesen hat, mit `Topf`, `Anzeigen vorhanden`, `Credits geplant`, `Credits umgelegt`, `Credits verbraucht`, `Kampagne`, `Provider` = `theirstack`), `Firmen`, `Stellenanzeigen` (mit `Hiring-Team (TheirStack)` und `Online`).
9. „Datensatz hochladen“: der unveränderte Datensatz je Anzeige als JSON-Datei in `Stellenanzeigen.TheirStack Datensatz` (Airtable „Upload attachment“, `content.airtable.com`, höchstens 5 MB je Datei). Eine Anzeige, die schon eine Datei hat, bekommt keine zweite.
10. „Guthaben nachher“, „Übersicht“, „Lauf protokollieren“: eine Zeile im `Fehler-Log` (Stufe `info`, bei Auffälligkeiten `warn`) mit Guthaben vorher und nachher und der Tabelle je Topf.

**Abweichungen vom Ticket #254**

- Guthaben vorher und nachher stehen in der Übersicht im `Fehler-Log`, nicht im Quell-Lauf: Es gibt je Topf einen Quell-Lauf und dort kein Feld dafür.
- Die Übersicht nennt „gültig“ je Topf, nicht „eligible“. Ob eine Firma anrufbar ist, rechnet erst „Leads aus Firmen“.
- `Credits verbraucht` ist die Zahl der gelieferten Anzeigen (laut TheirStack 1 Credit je Anzeige), nicht aus der Abrechnung gelesen. Die Übersicht meldet, wenn die Differenz der Guthaben davon abweicht.
- Stürzt ein Node ab, bevor die Übersicht geschrieben ist, steht der Fehler nur in der Ausführung in n8n. Ein Error-Workflow ist nicht angehängt; „Fehler-Stopp“ wäre falsch, weil er das Wählen abschaltet.
- Liest ein Schreiblauf keine einzige gültige Anzeige, endet er nach „Quell-Läufe speichern“ ohne Zeile im `Fehler-Log` (gleiches Verhalten wie der Apify-Import).
- Hat ein Schreiblauf nichts zu lesen (alle Zählungen null oder kein Budget), endet er nach „Budget verteilen“. Die Übersicht steht dann nur in der Ausführung in n8n; Quell-Läufe und `Fehler-Log` bleiben unberührt.
- Ausschlüsse einer bekannten Firma bleiben erhalten: Der Workflow liest `Firmen.Ausschlüsse` und schreibt die alten zusammen mit den neuen zurück. Grund: Das Update ersetzt das ganze Feld, und einen Ausschluss, den nur TheirStack kennt (Personaldienstleister), würde sonst der nächste Lauf löschen. Der Apify-Import ersetzt das Feld weiterhin (Verhalten von vorher, nicht in diesem PR geändert).

**Nicht geprüft** (Stand nach dem Schreiblauf vom 2026-12-10)

- Ein zweiter Schreiblauf: ob schon gelesene Anzeigen ausgelassen werden und eine Anzeige mit Datei keine zweite bekommt, ist nur durch Tests belegt.
- Ein Lauf, in dem eine Firma schon bekannt ist: Im ersten Lauf waren alle 186 Firmen neu, „Firma aktualisieren“ und das Erhalten der Ausschlüsse liefen also nicht.
- Fehlerwege: Abruf scheitert, Guthaben reicht nicht, Upload scheitert.
- Die 260 Anhänge sind in Airtable gezählt, nicht einzeln geöffnet.

Durch den Schreiblauf belegt: Abrufe mit Versatz und ungleichem `limit` werden angenommen (13 Abrufe für 260 Anzeigen); die Airtable-Credential von n8n gilt im HTTP-Request-Node für `content.airtable.com` (260 Dateien); Lesen, Aufbereiten, Speichern und Übersicht laufen.

**Nachgelesen am 2026-12-10:** n8n-SDK-Referenz und Typen des HTTP-Request-Nodes 4.5 über den n8n-MCP; TheirStack „Get Credit Balance“, „Pagination“, „Search Jobs“, „Counting results“; Airtable „Upload attachment“.

**Schritte bis zum Grundbestand, jeder mit eigenem „bestätige“**

1. Erledigt (2026-12-10, 15:20 Uhr): in n8n angelegt (inaktiv), Code-Nodes gegen `main` geprüft, Credentials richtiggestellt.
2. Erledigt (2026-12-10, 15:21 Uhr): Zähllauf. Der Schlüssel gilt (#255), die Filter werden angenommen.
3. Erledigt (2026-12-10, 16:22 und 16:24 Uhr): Löschregel für Anhang und Hiring-Team gemergt (#297) und in n8n. Der Nachzug #305 ist seit 16:50 Uhr gemergt, in n8n nicht übernommen.
4. Erledigt (2026-12-10, 16:25 Uhr): Schreiblauf mit `NUR_ZAEHLEN = false`, danach zurück auf `true` (#256). Ergebnis unter „Grundbestand geladen“.

### Stand in n8n (2026-12-10, 15:20 bis 15:23 Uhr)

Freigabe des Owners im Chat, 15:01 Uhr, für Anlegen, Zähllauf und die folgenden Schritte.

- **Angelegt** um 15:20 Uhr aus `src/lead-quellen-theirstack.ts`, Repo-Stand `main` `04634f0`, im persönlichen Projekt des Owners, ohne Ordner: `sfjTkghxLsk9h4iP`, 29 Nodes, inaktiv, kein Error-Workflow. `lead-core` `2026-12-10.7`, `theirstack-core` `2026-12-10.3`.
- **Vergleich mit `main`:** Der Code aller 10 Code-Nodes ist Zeichen für Zeichen gleich dem Quelltext (aus dem Quelltext berechnet und mit dem Stand in n8n verglichen). Adressen, Tabellen, Filter und Verbindungen der übrigen Nodes nachgelesen.
- **Credentials:** n8n hatte beim Anlegen 10 Airtable-Nodes „Airtable – Lina Outbound“ zugewiesen und die fünf HTTP-Nodes leer gelassen. Um 15:20 Uhr gesetzt und nachgelesen: alle Airtable-Nodes und „Datensatz hochladen“ = „StepSales Airtable“, die vier TheirStack-Nodes = `Theirstack`. **Nach jeder Änderung über den Quelltext erneut prüfen.**
- **Nicht gemacht:** `validate_workflow` mit dem vollen Quelltext. Geprüft war vorher eine Kopie mit gleichem Aufbau; n8n hat den vollen Quelltext beim Anlegen angenommen.

**Zähllauf** (Ausführung `154536`, 15:21:30 bis 15:22:16 Uhr, Modus „manuell“, `NUR_ZAEHLEN = true`): ohne Fehler, endet nach „Lesen?“, schreibt nichts. Guthaben vorher 268, nachher 264 (bei TheirStack nachgelesen); vier Zählungen mit Treffern, je 1 Credit. Die Suchbegriffe kamen aus den drei Lead-Regeln (seit #205 dort eingetragen).

| Topf | vorhanden (Anzeigen / Firmen) | geplant | umgelegt | würde lesen |
| --- | ---: | ---: | ---: | ---: |
| Kampagne 1, letzte 7 Tage, Indeed | 1.114 / 612 | 44 | 0 | 44 |
| Kampagne 1, letzte 7 Tage, StepStone | 3 / 2 | 44 | −41 | 3 |
| Kampagne 1, letzte 7 Tage, stellenanzeigen.de | 0 | 44 | −44 | 0 |
| Kampagne 2, 60 bis 90 Tage, Indeed | 1.968 / 1.175 | 22 | +86 | 108 |
| Kampagne 2, 60 bis 90 Tage, StepStone | 0 | 22 | −22 | 0 |
| Kampagne 2, 60 bis 90 Tage, stellenanzeigen.de | 0 | 22 | −22 | 0 |
| Kampagne 2, 91 bis 180 Tage, Indeed | 4.180 / 2.238 | 22 | +87 | 109 |
| Kampagne 2, 91 bis 180 Tage, StepStone | 0 | 22 | −22 | 0 |
| Kampagne 2, 91 bis 180 Tage, stellenanzeigen.de | 0 | 22 | −22 | 0 |

Summe 264 in 13 Abrufen, nichts ungenutzt. Zahlen vor den Ausschlussregeln von `lead-core`. Ein Schreiblauf zählt selbst noch einmal (wieder bis zu 4 Credits) und liest dann entsprechend weniger.

## Quelltext weiter als n8n: Start, Zeitplan und Kostendeckel (2026-12-11, #217)

**Übernahme nach n8n am 2026-12-15 (Freigabe Adel im Chat, etwa 12:10 Uhr, Europe/Sarajevo; #217, #325):** „Lead-Quellen (TheirStack)“ (`sfjTkghxLsk9h4iP`) steht in n8n auf dem Stand von `main` `b83c234` (Quelldatei zuletzt `c3dde31`): Scraping-Steuerung (#217), Titel-Ausschluss (#325), `lead-core` `2026-12-15.1`, `theirstack-core` `2026-12-14.2`. Inaktiv, keine aktive Version, kein Lauf, kein Aufruf bei TheirStack, nichts in Airtable. `NUR_ZAEHLEN = true`.

- **Weg:** Die zehn großen Code-Nodes tragen je rund 110 KB; über `update_workflow` wären das etwa 900 KB von Hand gewesen. Deshalb hat ein Skript aus dem ausgewerteten Quelltext eine Import-Datei gebaut (außerhalb des Repos; vor dem Import mit `compare_export.mjs` geprüft: gleich). Import im Editor über den Browser von Adel (Erweiterung „Claude in Chrome“), danach `update_workflow` mit 50 Operationen.
- **Fehlgriffe dabei, alle behoben:** Um 12:15 Uhr speicherte der Editor den alten Stand ohne Parameter mit Standardwert (Version `7a7bfe92…`). Der erste Import fügte die 51 Nodes neben die alten 28 ein, und der Editor speicherte das von selbst (Version `f73100c2…`, 80 Nodes, inaktiv). Danach alle Nodes gelöscht und neu importiert (Version `d92c5016…`).
- **Was der Editor geändert hat:** Er lässt Parameter mit Standardwert weg (83 Stellen, zum Beispiel `mode`, `resource`, `returnAll`) und setzt in den Workflow-Einstellungen `binaryMode: separate`. Die Parameter sind mit `update_workflow` wieder gesetzt; `binaryMode` steht noch.
- **Offen 1 (erledigt am 2026-12-17, #465; der Text beschreibt den Stand davor):** An „Start per Webhook“ hing die Credential „StepSales Tools Secret“ (die von „Agent-Tools“). Der Import hatte „Theirstack“ zugewiesen, das neue Anlegen des Nodes dann „StepSales Tools Secret“; `update_workflow` kann eine Credential nicht entfernen und keine setzen, die es nicht gibt. Sobald „StepSales Scraping Secret“ angelegt ist, dort eintragen. Solange der Workflow inaktiv ist, ist der Webhook nicht erreichbar. **Live nachgelesen am 2026-12-15, etwa 16:25 Uhr (#465, nur lesend):** unverändert, am Node hängt „StepSales Tools Secret“ (`rteOcTivL6tOwlYO`, Header-Auth, laut n8n Header `X-StepSales-Secret`); eine Credential „StepSales Scraping Secret“ gibt es nicht. Die Schritte für die Freigabe (Secret erzeugen, Credential anlegen, am Node setzen, Beschreibung, Test mit und ohne Secret) stehen in #465. **Erledigt am 2026-12-17:** Am Node hängt „StepSales Scraping Secret“ (Abschnitt „Scraping-Secret gesetzt“).
- **Beschreibung des Workflows in n8n veraltet (erledigt am 2026-12-17, #465):** Dort stand „Nur manuell, nie aktivieren. … Standard NUR_ZAEHLEN = true …“ (Stand #254). Seit #217 gibt es Webhook und Zeitplan. Vorschlag für den neuen Text in #465; geändert wird sie nur mit „bestätige“, zusammen mit der Credential. **Erledigt am 2026-12-17** (Abschnitt „Scraping-Secret gesetzt“).
- **Offen 2:** n8n lehnt alle fünf Gruppen aus dem Quelltext ab („must form a single connected subgraph with a single entry and exit“). In n8n gibt es jetzt keine Gruppe; vorher waren es vier. Dazu erlaubt n8n höchstens 145 Zeichen Beschreibung je Gruppe; die der Gruppe „Start“ ist länger. **Nachtrag 2026-12-15, nur Quelltext:** Die Gruppen sind im Quelltext neu geschnitten: acht Gruppen („Start“, „Sperre“, „Planen“, „Zählen“, „Lesen und aufbereiten“, „Speichern“, „Anhang und Übersicht“, „Freigabe“), jede zusammenhängend mit einem Eingang und einem Ausgang, Beschreibung höchstens 145 Zeichen. Nodes, Verbindungen und Code sind unverändert. Verzweigungen mit einem Ausgang nach außen und die Nodes der Webhook-Antwort bleiben ohne Gruppe (16 Nodes). Geprüft mit einem Skript gegen die Regel aus der Fehlermeldung. **In n8n übernommen am 2026-12-15, 12:40 Uhr (Freigabe Adel im Chat, nur Gruppen):** `update_workflow` mit `setNodeGroups`, n8n hat alle acht Gruppen angenommen, keine übersprungen. Damit ist belegt: In den Eingangs-Node einer Gruppe dürfen mehrere Verbindungen von außen führen („Start“: 3, „Freigabe“: 6). Version `21f3497c-b73b-4c6c-ac14-bac55236b5bd` (inaktiv, keine aktive Version). Vergleich danach mit `compare_export.mjs` gegen diesen Quelltext: Code 14 von 14 gleich, 51 Nodes, 57 Verbindungen, Gruppen 8/8, **eine Abweichung** (Credential an „Start per Webhook“).
- **Vergleich um 12:23 Uhr** mit `scripts/compare_export.mjs` gegen `main` `b83c234`: 6 Abweichungen (die Credential und die fünf Gruppen), Code 14 von 14 gleich, 51 Nodes, 57 Verbindungen, Notiz gleich. Die Antwort von `get_workflow_details` hat das Werkzeug als Datei abgelegt. Dieselbe Sitzung hat geändert und verglichen.
- **Version in n8n:** `21f3497c-b73b-4c6c-ac14-bac55236b5bd` (2026-12-15, 12:40 Uhr, „#217: acht Gruppen aus PR #450 (Probe, nur Gruppen)“; live nachgelesen am 2026-12-15, etwa 16:25 Uhr: inaktiv, keine aktive Version, acht Gruppen, `nodeCount` 52 mit der Notiz). Davor `5a557864-b4d8-44f5-8fe4-37cb4854a397` (12:22 Uhr, Übernahme von `main` `b83c234`). Rückweg vor die Übernahme: Version `18fa6acc-066f-4832-a232-2d078fe47e48` wiederherstellen.
- **Nicht geprüft:** ein Lauf mit dem neuen Stand, auch kein Hand-Start. Die fünf `Config`-Schlüssel fehlten zu diesem Zeitpunkt in Airtable. **Nachtrag 2026-12-15, 13:14 Uhr (Freigabe Adel im Chat):** als Entwurf angelegt: `scraping_enabled` = `false`, `scraping_schreiben` = `false`, `scraping_zeitplan_stunde` = `6`, `scraping_zeitplan_wochentag` = `1`, `theirstack_usd_je_credit` leer (den Preis kennt nur Denis). Die Werte entscheidet Denis; mit ihnen startet weder Webhook noch Zeitplan. Kein Lauf danach.

**Stand bis 2026-12-15: nur Quelltext. In n8n lief „Lead-Quellen (TheirStack)“ (`sfjTkghxLsk9h4iP`, inaktiv) ohne diese Erweiterung; in Airtable sind weder die Config-Schlüssel noch Werte angelegt, die Credential „StepSales Scraping Secret“ gibt es nicht.** Freigabe des Plans: Adel im Chat, 2026-12-11 („bestätige“; Antworten: `scraping_enabled`, `scraping_schreiben`, `theirstack_usd_je_credit`, Zeitplan über Config, pausierte und beendete Kampagnen auslassen). Apify wird nicht gesteuert (Entscheidung Adel, 2026-12-10, ADR-0030).

`theirstack-core` `2026-12-11.3`: neu `theirStackConfig`, `theirStackStartRequest`, `theirStackStart`, `theirStackRunRule`, `theirStackCaps`. Tests: `agent/tests/test_theirstack_core.py`, `test_lead_quellen_theirstack.py`, `test_n8n_webhook_auth.py`.

**Drei Starts**

| Start | Wann er liest | Schreibt? |
| --- | --- | --- |
| Hand („Lauf starten“) | immer; alle Regeln mit `Aktiv` und `Scraping aktiv` | nur mit `NUR_ZAEHLEN = false` im Node „Einstellungen“ (wie bisher) |
| Webhook `POST /webhook/stepsales-scraping-start` | nur mit `Config.scraping_enabled = true`. Body `{}` (alle Regeln) oder `{ "regel_ids": ["rec…"] }` (1 bis 20); eine leere Liste oder jedes andere Feld → `400`. Antwort `202` sofort, der Lauf folgt danach | nur mit `Config.scraping_schreiben = true`, sonst nur zählen |
| Zeitplan (Cron `5 * * * *`) | nur mit `scraping_enabled = true` und nur in der Stunde `scraping_zeitplan_stunde` (0–23, Europe/Berlin). Regeln mit `Zeitplan` = `taeglich`; `woechentlich` nur am Tag `scraping_zeitplan_wochentag` (1 = Montag … 7 = Sonntag); `manuell` nie | wie Webhook |

**Fail-closed**

- Fehlt ein Schlüssel, steht er doppelt oder ist der Wert unklar, gilt er als nicht gesetzt: kein automatischer Start, nur zählen, keine Stunde.
- Ist `Config` nicht lesbar, startet weder Webhook noch Zeitplan. Ein abgelehnter Webhook schreibt eine Zeile (`warn`) ins `Fehler-Log`; ein nicht fälliger Zeitplan-Takt schreibt nichts.
- Kampagne `Pausiert` oder `Beendet`: ihre Regeln ergeben keinen Topf, bei jedem Start.
- Kostendeckel: `Kostendeckel USD je Lauf` und `je Monat` aus der Lead-Regel, umgerechnet mit `Config.theirstack_usd_je_credit`. Ein Deckel ohne Preis je Credit stoppt die Regel. Ein automatischer Start braucht den Monatsdeckel. Jeder Topf hält 1 Credit für seine Zählung zurück. Der Monat ist der Kalendermonat in Europe/Berlin; verbraucht ist die Summe `Credits verbraucht` der Quell-Läufe des Monats, die zur Regel gehören: seit #217 über die Regel-ID am Ende der `Lauf-ID` (`<fundort>:ts-<Zeit>-<Kampagne>-<von>-<bis>-<Regel-ID>`), ältere Läufe über Kampagne, Altersfenster und Fundort der heutigen Töpfe. Sind die Quell-Läufe nicht lesbar, liest keine Regel. Die Grenze der Regel wird das Kleinste aus `Limit Anzeigen je Lauf`, Laufdeckel und Rest des Monats, für alle Fundorte der Regel zusammen; auch das Umlegen freier Credits geht nicht über die Deckel. Die feste Grenze von 268 Credits je Lauf bleibt.
- Wird eine Regel bei Webhook oder Zeitplan gestoppt (Deckel erreicht, Wert fehlt, Regel unbekannt), schreibt „Planung melden“ eine Zeile mit Stufe `error` ins `Fehler-Log`; „Alert“ meldet sie. Beim Hand-Start stehen dieselben Gründe in der Übersicht, ohne Topf bricht er wie bisher mit Meldung ab.

**Sperre gegen parallele Läufe** (alle drei Starts, nach „Start frei?“ und vor dem ersten Aufruf bei TheirStack; Befund Graphify zu PR #350, Auftrag Adel 2026-12-11): Grund ist, dass die Quell-Läufe erst am Ende eines Laufs gespeichert werden; zwei gleichzeitige Starts läsen sonst denselben Monatsstand und könnten zusammen den Monatsdeckel überschreiten. Ablauf: „Sperre setzen“ schreibt eine Zeile ins `Fehler-Log` (`Kurztext` = `Lead-Quellen (TheirStack) · Start · ts-<Zeit> · <Ausführung>`, Stufe `info`, `Erledigt` an), „Warten“ 10 Sekunden, „Sperren lesen“ holt die Zeilen der letzten 30 Minuten. Weiter läuft nur der Start mit der frühesten Zeile (Zeitpunkt aus Airtable, sonst `Zeit`; bei Gleichstand die Datensatz-ID). Jeder andere Start bricht ab, schreibt eine Zeile `warn` („Sperre-Abbruch protokollieren“) und gibt seine eigene Sperrzeile sofort frei. Ist die Zeile nicht geschrieben oder sind die Sperren nicht lesbar, bricht der Start ebenfalls ab. Am Ende gibt „Freigabe vorbereiten“ → „Sperre lösen“ die Sperre frei (Entscheidung Adel, 2026-12-11): Die Zeile bekommt den Kurztext `Lead-Quellen (TheirStack) · Ende · …` und zählt nicht mehr. Freigegeben wird nach der Planung ohne Topf (mit oder ohne Meldung), nach einem Lauf „nur zählen“ oder ohne etwas zu lesen, nach „Quell-Läufe speichern“, wenn keine Anzeige gültig ist, und sonst nach „Lauf protokollieren“. Bricht ein Lauf mit Fehler ab (auch der Hand-Start ohne Topf), bleibt die Sperre bis zum Ablauf der 30 Minuten. Die 30 Minuten sind eine Annahme von Claude (länger als der bisher längste Lauf, kürzer als der Takt des Zeitplans).

**Abgebrochener Lauf zählt mit (#217, 2026-12-22, nur Quelltext, nicht in n8n):** Vorher schrieb erst „Quell-Läufe speichern“ den Verbrauch, also nach „Anzeigen lesen“, „Firmen lesen“ und „Aufbereiten“. Brach dort etwas ab, waren die Credits bezahlt, fehlten aber im Monatsdeckel. Jetzt steht der Höchstwert (geplante Anzeigen plus Zählung) schon vor dem ersten Kauf in `Quell-Läufe`. „Quell-Läufe speichern“ überschreibt dieselbe Zeile über die `Lauf-ID` mit dem echten Wert, es zählt also nichts doppelt. Scheitert das Vormerken, wird nichts gelesen. Bleibt eine Zeile auf `running`, ist der Lauf abgebrochen und der Wert eine Obergrenze; wer den echten Verbrauch kennt, kann ihn in Airtable berichtigen. Die Lauf-ID entsteht nur noch in „Budget verteilen“. Übernahme nur nach „bestätige“, inaktiv lassen.

**Geändert im Speichern:** `Credits verbraucht` = gelesene Anzeigen plus 1 für eine Zählung mit Treffern (vorher nur die gelesenen Anzeigen). `Kosten USD` und `Kostendeckel USD` werden geschrieben, wenn der Preis je Credit bzw. der Laufdeckel bekannt ist.

**Grenzen**

- Quell-Läufe von vor #217 (Schreiblauf vom 2026-12-10) zählen in `Credits verbraucht` nur die gelesenen Anzeigen, ohne die Zählungen; im Dezember 2026 fehlen dem Monatsstand dadurch 4 Credits (Zählungen jenes Laufs laut Abschnitt „Grundbestand geladen“).
- Quell-Läufe des Webhook-Imports „TheirStack-Import“ (#258) haben keine Regel im Lauf-Schlüssel und zählen nicht zum Monatsdeckel einer Lead-Regel; dessen Kosten begrenzt `max_events_per_day` des Webhooks.
- Zählungen eines Laufs „nur zählen“ schreiben keinen Quell-Lauf; ihre Credits (höchstens 1 je Topf) fehlen in der Summe des Monats.
- „Stopp“ heißt: `Scraping aktiv` aus oder `scraping_enabled` aus; der nächste Start liest nichts. Eine laufende Ausführung bricht nur ein Abbruch in n8n ab.
- Die Sperre (siehe oben) hält höchstens 30 Minuten. Ein Lauf, der länger dauert, ist danach nicht mehr geschützt (bisher längster Lauf: 8 Minuten). Kommt die Zeile eines zweiten Starts erst nach den 10 Sekunden Wartezeit in Airtable an, sieht der erste Start sie nicht; der zweite sieht beide und bricht ab, solange die Reihenfolge der Zeilen stimmt.
- Zuordnung der Läufe zur Regel: seit #217 über die Regel-ID in der `Lauf-ID`, auch wenn sich Fenster oder Fundorte der Regel im Monat ändern. Läufe von vorher (ohne Regel-ID) zählen nur, wenn ihr Topf (Kampagne, Fenster, Fundort) zu einem heutigen Topf der Regel passt.
- Die Werte der Schlüssel sind offen; ohne sie läuft nur der Hand-Start.

**Nicht geprüft (Stand 2026-12-11; seit 2026-12-15 ist der Workflow übernommen, siehe oben):** in n8n weder angelegt noch mit `validate_workflow` geprüft; die Airtable-Formel für die Quell-Läufe des Monats ist nicht gegen Airtable gelaufen. Parameter von Webhook 2.2, Respond to Webhook 1.5 und Schedule Trigger 1.4 am 2026-12-11 über `get_node_types` nachgelesen.

**Schritte bis zum Betrieb, jeder mit eigenem „bestätige“:** fünf Config-Zeilen mit Werten (Denis; seit 2026-12-15 als Entwurf angelegt, Preis je Credit noch leer); Kostendeckel je Regel setzen; Aktivieren. Erledigt: Workflow in n8n übernommen (2026-12-15); Credential „StepSales Scraping Secret“ am Node „Start per Webhook“, Beschreibung angepasst, Webhook mit und ohne Secret aufgerufen (2026-12-17, #465).

## Quelltext weiter als n8n: Kampagnenwechsel und Höchstalter der Anzeige (2026-12-22, #215)

**Nur Quelltext. In n8n und in Airtable ist nichts geändert.** `lead-core` `2026-12-22.8`, Regeln `2026-12-22.1`, Zuordnung `2026-12-22.1`. Die Logik wirkt in „Leads aus Firmen“ (`buildLeadRows`), dazu eine Prüfung im Dispatcher; die anderen Workflows mit `lead-core` sind nur neu erzeugt. Grundlage: zwei Entscheidungen von Denis vom 2026-12-22, 13:28 Uhr (#215): Wechsel „Jederzeit nach Priorität“ und „Ja, er scheidet aus“, wenn die Anzeige zu alt wird. Die zweite ersetzt die Regel vom 2026-12-11.

**1. Wechsel** (`campaignMove`, `moveOf`). Bei jedem Lauf wird für bekannte Leads neu geprüft, welche Kampagne nach Priorität gewinnt (`pickCampaign`, gleiche Bedingungen wie bei neuen Leads). Ist es eine andere, schreibt der Lauf `Leads.Kampagne` neu und bewertet den Lead nach der Regel der neuen Kampagne. Das gilt auch bei offenem Angebot und vereinbartem Rückruf; so stand es bei der gewählten Antwort. `Status`, `Rückruf am`, `Nächster Schritt`, `Wählbar`, `Versuche`, `Anzeige`, Termine und Angebote bleiben. `Angebote.Kampagne` und `Anrufe.Kampagne` behalten die Kampagne von damals.

- Läuft die eigene Kampagne nicht mehr (beendet, pausiert, `Ende` vorbei) oder passt der Lead nicht mehr zu ihr, wechselt er auch in eine mit niedrigerer Priorität.
- Gleiche Priorität ist kein Grund zu wechseln, solange die eigene Kampagne läuft und passt.
- Passt keine Kampagne, bleibt das Feld, wie es ist.

**2. Wer nicht wechselt:** DNC an Lead oder Firma (auch an einem zweiten Firmen-Datensatz desselben Leads); abgeschlossene Leads (nur die Wiederansprache #501 gibt ihnen eine neue Kampagne); ein Lead mit laufender Reservierung (`Reserviert bis` in der Zukunft; er wechselt im nächsten Lauf). „Leads lesen“ holt dafür `Reserviert bis`.

**Dispatcher:** „Verify and reserve“ vergleicht beim frischen Lesen die Kampagne des Leads mit der ausgewählten. Hat der Lead dazwischen gewechselt, wird er in diesem Lauf nicht reserviert (Hinweis von Graphify an PR #628). Rest: Liest „Leads aus Firmen“ den Lead vor der Reservierung und schreibt erst danach, läuft dieser eine Anruf mit dem Leitfaden der alten Kampagne.

**3. Höchstalter** (`tooOld`, Grund `anzeige_zu_alt`). Ist die neueste Anzeige der Firma **heute** älter als „Anzeige Alter bis Tage“ der Regel, nimmt die Regel keinen neuen Lead und ein Lead der Kampagne wird `blocked`, auch wenn die Anzeige noch online ist. Passt eine andere Kampagne (z. B. die für alte Anzeigen), wechselt er dorthin. Folge für Kampagne 1 (bis 14 Tage): Die 30 Tage aus „Anrufbar Tage nach Abruf“ werden dort nicht mehr ausgeschöpft. Das **Mindestalter** zählt weiter am Tag, an dem die Anzeige zuletzt gesehen wurde.

**Annahmen, offen für Denis** (nirgends entschieden, vorsichtige Variante gebaut):

- **Vereinbartes scheidet nicht aus.** Bei Rückruf mit Termin, Zweittermin, offenem Angebot (`proposal_pending`, `negotiating`, `verbally_closed`), Kauf oder laufendem Anruf zählt das Höchstalter wie vor dem 2026-12-22 am Tag des letzten Abrufs und nur mit „Anrufbar Tage nach Abruf“ (`leadInProgress`). `data_too_old` und „aktiv am Rekrutieren“ gelten auch für sie.
- **Während eines Kaufs kein Wechsel** (`payment_pending`, `paid`, `onboarding_pending`).
- **Ein Wechsel macht keinen anrufbaren Lead unanrufbar:** nicht in eine Kampagne, in der er gesperrt wäre, und nicht von anrufbar in die Prüfung.
- **`Wählbar` bleibt beim Wechsel.** Ein freigegebener Lead kann danach ohne neue Freigabe in der neuen Kampagne angerufen werden.
- **„Anzeige Alter bis Tage“ leer:** Es gilt die Vorgabe von 30 Tagen, wie schon bei der Zuordnung. In Airtable haben die drei angelegten Regeln laut `airtable/schema.md` einen Wert.

**Bekannte Grenzen:**

- Beides wirkt nur, wenn „Leads aus Firmen“ läuft, und das geht nur von Hand. Der Dispatcher liest den gespeicherten `Eligibility Status`; ohne Lauf bleibt ein Lead mit zu alter Anzeige wählbar. Eine Prüfung im Dispatcher bräuchte dort die Lead-Regeln, also alle 2 Minuten eine weitere Airtable-Abfrage.
- Ob die neue Kampagne einen gültigen Leitfaden und eine Rechtsgrundlage hat, prüft der Wechsel nicht; ohne beides wählt der Dispatcher den Lead nicht. Beides gehört vor `Aktiv` (`docs/kampagnen/STATUS-REGELN.md`, Abschnitt 4).
- Ein neues oder geändertes Angebot nach dem Wechsel rechnet mit den Aktionen der neuen Kampagne.
- Bekannte Leads werden weiter nach allen Anzeigen der Firma bewertet, auch nach Ausbildungsanzeigen (#320). Eine Ausbildungsanzeige allein löst keinen Wechsel aus.
- Treffen zwei Firmen-Datensätze denselben Lead, wechselt er nur, wenn beide zur selben Kampagne führen.

**Tests:** `agent/tests/test_lead_campaign.py`, `agent/tests/test_lead_rules.py` (Abschnitte #215).

**Live-Schritte (je mit eigenem „bestätige“):** zuerst den Dispatcher, dann „Leads aus Firmen“ übernehmen und vergleichen (`docs/runbooks/n8n-abgleich.md`), dann ein Lauf von Hand. Der Lauf schreibt in Airtable: Er kann `Kampagne` und `Eligibility Status` vieler Leads ändern. Kein neues Airtable-Feld nötig. Rückfall: vorherige Version in n8n wiederherstellen; schon geänderte Kampagnen stehen im Verlauf des Datensatzes in Airtable.

## Telefonmuster der TheirStack-Suche (2026-12-22, #641)

**Live seit 2026-12-22, 18:22 Uhr (Europe/Sarajevo; Freigabe Denis im Chat, 18:21 Uhr):** „Lead-Quellen (TheirStack)“ (`sfjTkghxLsk9h4iP`) steht in n8n auf `main` `78ddc03`, Version `97d22963-9193-4846-974b-3a21140f4e03`, vorher `aac46d10-0c67-407d-b87e-23b393a2ca2f` (Rückweg), inaktiv. `compare_export.mjs`: gleich (Code 14/14, Nodes 51/51, Verbindungen 57/57, Gruppen 8/8). Übernommen mit einem einmaligen Hilfs-Workflow (`pXDOlX69sxcS8Qhy`, archiviert). `theirstack-core` `2026-12-22.2`. `PHONE_IN_TEXT` enthält seit #515 einen Lookahead. TheirStack wertet Muster mit RE2 aus und lehnt damit jede Suche und jede Zählung mit `422` ab. Gesendet wird das Muster jetzt ohne den Lookahead: Die Suche findet dieselben Anzeigen oder mehr, die Nummer wählt weiter `phonesInText` mit dem vollen Muster.

**Zähllauf** (Ausführung `212248`, 18:35 bis 18:36 Uhr, von Hand, `NUR_ZAEHLEN = true`, Freigabe Denis im Chat, 18:35 Uhr): sechs Zählungen, kein `422`, keine Fehler. Kampagne 2 (90 bis 180 Tage): indeed 3.875, stepstone 0, stellenanzeigen 0. Kampagne 1 (letzte 14 Tage): indeed 2.283, stepstone 3, stellenanzeigen 1. Guthaben 1.271 vorher, 1.267 nachher. Keine Anzeige gelesen.

**Auch „nur zählen“ schreibt in Airtable:** eine Zeile im `Fehler-Log` als Sperre gegen parallele Läufe, am Ende auf „Ende“ gesetzt. Vor einem Zähllauf in der Freigabe nennen.

## Original-Adresse der Anzeige (2026-12-22, #306)

**Live seit 2026-12-22 (Freigabe Denis im Chat, gegen 16:08 Uhr, Europe/Sarajevo):** „Lead-Quellen (TheirStack)“ (`sfjTkghxLsk9h4iP`) steht in n8n auf `main` `1e114a0`, Version `f5d17747-636c-45ff-b1ad-6f779d29d324`, vorher `60c17d4b-5d86-42fa-a362-573c3d7683fc` (Rückweg), inaktiv. `compare_export.mjs`: gleich (Code 14/14, Nodes 51/51, Verbindungen 57/57, Gruppen 8/8). Feld `Original-URL` (`fldVodubYcke3nCrF`) und `Config.theirstack_original_url` = `true` angelegt. Kein Lauf. „TheirStack-Import“ gibt es in n8n nicht (#258). Übernommen über die n8n-API mit einem einmaligen Hilfs-Workflow (`isA2B682p7HyzYu3`, archiviert). `lead-core` `2026-12-22.9`, `theirstack-core` `2026-12-22.1`. Entscheidung Denis, 2026-12-22, 13:29 Uhr (#306, Punkt 3): „Ja, neues Feld“.

- **Was gespeichert wird** (`originalUrl`): die Adresse der Anzeige bei der Firma selbst, also Karriereseite oder Bewerbersystem. Zuerst `final_url` aus dem Datensatz, sonst `url`. `Stellenanzeigen.URL` bleibt die Adresse auf dem Portal; `Quelle` und der Portalname im Gespräch ändern sich nicht.
- **Leer bleibt es,** wenn die Adresse kein `http(s)` ist, schon in `URL` steht, auf ein anderes Jobportal oder auf den Lieferanten zeigt oder länger als 2.000 Zeichen ist. Dann schreibt der Import das Feld gar nicht und leert nichts.
- **Schalter `Config.theirstack_original_url`:** Nur bei genau `true` schreiben „Lead-Quellen (TheirStack)“ und „TheirStack-Import“ das Feld. Fehlt der Schlüssel, steht er doppelt oder ist Config nicht lesbar, laufen beide wie bisher. Grund: Airtable lehnt einen Datensatz mit unbekanntem Feldnamen ab, und die Credits wären dann schon ausgegeben.
- **Nie an Agentin oder Kunden:** Das Feld ist nur zum Nachsehen. Kein Workflow liest es; der Test `test_n8n_feldlisten.py` prüft, dass es weder in die Daten für die Agentin noch in Mail, Rechnung oder Lead gelangt.
- „TheirStack-Import“ hat dafür den neuen Node „Schalter lesen“ (eine Airtable-Anfrage je Lauf mit Ereignissen). „Lead-Quellen (TheirStack)“ liest den Schlüssel mit der vorhandenen Abfrage.
- Anzeigen aus Apify haben keine zweite Adresse; dort ändert sich nichts.

**Live-Schritte, in dieser Reihenfolge (am 2026-12-22 erledigt, siehe oben; für „TheirStack-Import“ gilt nur noch Schritt 1):**

1. „Lead-Quellen (TheirStack)“ und „TheirStack-Import“ nach n8n übernehmen und vergleichen (`docs/runbooks/n8n-abgleich.md`). Ohne Schalter ändert sich am Schreiben nichts.
2. In Airtable `Stellenanzeigen` das Feld `Original-URL` (Typ URL) anlegen, genau so geschrieben; Feld-ID in `airtable/schema.json` und `schema.md` nachtragen.
3. Erst danach `Config.theirstack_original_url` = `true` anlegen. **Nie vor Schritt 2:** Der Import würde beim Speichern der Anzeigen abbrechen.

Rückfall: Schlüssel auf `false`.

**Grenzen:** Schon gespeicherte Anzeigen bekommen die Adresse nicht; ein Nachtrag aus dem Anhang `TheirStack Datensatz` wäre ohne Credits möglich und braucht einen eigenen Auftrag. Ein Jobportal, das nicht in der Liste `SHARED_DOMAIN_NAMES` steht, wird nicht erkannt und kann im Feld landen. Der Schreibweg gegen das echte Feld ist nicht geprüft.

## Quelltext weiter als n8n: Wiederansprache (2026-12-22, #501)

**„Leads aus Firmen“ steht seit dem 2026-12-22, 15:28 Uhr, mit dem Stand von #604 in n8n, inaktiv; siehe „Agent-Tools und Leads aus Firmen übernommen“. In Airtable ist nichts geändert, kein Config-Schlüssel angelegt.** `lead-core` stand mit #501 auf `2026-12-22.7` (Regeln unverändert `2026-12-21.2`), mit #629 und #630 (Punkte 7 und 8) auf `2026-12-22.10`, mit #645 (Punkt 9) auf `2026-12-22.11`. Die Logik wirkt nur in „Leads aus Firmen“ (`buildLeadRows`); „Lead-Quellen (Apify)“, „Lead-Quellen (TheirStack)“, „TheirStack-Import“ und „Anzeigentext nachtragen“ betten `lead-core` ein und sind deshalb neu erzeugt, rufen `buildLeadRows` aber nicht auf. Grundlage: Entscheidung Denis vom 2026-12-17 (#500, Option B; E1 in #503).

**Regel:** Jede neue Stellenanzeige einer bekannten Firma bringt einen neuen Anruf, außer die Firma oder der Lead steht auf DNC.

**1. Was eine neue Anzeige ist** (`reapproachAds`). Eine reguläre Anzeige (keine Ausbildung, kein Praktikum usw., #320), die online ist und deren Datensatz Airtable **nach** allen diesen Zeitpunkten angelegt hat: `Config.wiederansprache_ab`, `Letzter Versuch` des Leads, `Erstellt am` des Leads und der Anlage jeder Anzeige, die schon in `Leads.Anzeige` verknüpft ist. Gemessen wird `createdTime`, das die Airtable-API zu jedem Datensatz liefert; `Abgerufen am` überschreibt jeder spätere Abruf. Ohne `wiederansprache_ab` oder ohne Anlagezeit gilt keine Anzeige als neu.

**2. Kein massenhaftes Zurücksetzen.** `wiederansprache_ab` fehlt in Airtable. Solange das so ist, ändert der neue Stand an bestehenden Leads nichts gegenüber `2026-12-21.2`. Wer den Schlüssel anlegt, setzt ihn auf den Zeitpunkt der Übernahme oder später: Dann lösen nur Anzeigen aus, die danach importiert werden. Ein Datum in der Vergangenheit würde alle seitdem importierten Anzeigen abgeschlossener Leads auf einmal auslösen. Nicht lesbare Config, doppelter Schlüssel oder ein Wert, der kein Datum ist: aus.

**3. Abgeschlossen oder laufend** (`leadFinished`). Abgeschlossen: `closed_lost`, `no_fit`, `fulfilled`, `inactive` (setzt „Agent-Tools“, wenn die Wählversuche verbraucht sind, ADR-0016); außerdem `new` oder `reached` mit `Versuche` an der Grenze und ohne `Rückruf am` in der Zukunft. Die Grenze ist dieselbe wie in „Agent-Tools“: der kleinere Wert aus `max_attempts` und `retry_cycles` × 4; ein größeres `max_attempts` wird also mit Absicht gekappt. Treffen zwei Firmen-Datensätze mit demselben Schlüssel denselben Lead, hängt das Ergebnis nicht an ihrer Reihenfolge: `buildLeadRows` ordnet zuerst alle Firmen ihren Leads zu und rechnet dann je Lead mit den Anzeigen aller Datensätze zusammen. Es gibt eine Zeile je Lead und einen Neuanlauf mit allen neuen Anzeigen, die zuletzt importierte vorn; den Neuanlauf startet der Datensatz, an dem die zuletzt importierte neue Anzeige hängt. Bewertet wird der Neuanlauf nur nach den neuen Anzeigen (Sprache, Quelle, Alter, Signale); eine frühere Anzeige der Firma sperrt ihn nicht. Was die Firma beschreibt (Ausschlüsse, Zahl der Anzeigen, Größe), zählt weiter. Hat die neue Anzeige keine Nummer, zählt die Nummer, die der Lead schon hat. Kommt der Neuanlauf nicht zustande (keine Kampagne passt, Firma gesperrt), wird die neue Anzeige auch nicht über den Titel verknüpft und bleibt neu. Eine Nummer, die in diesem Lauf ein neuer Lead einer anderen Firma bekommt, geht nicht zugleich an einen neu gestarteten Lead und umgekehrt: einer von beiden geht mit `phone_of_other_company` in die Prüfung. An einem laufenden Lead werden alle verknüpft. Steht DNC an einem der Datensätze, gibt es für den Lead weder Neuanlauf noch Verknüpfung. Eine Nummer, die in diesem Lauf schon ein anderer neu gestarteter Lead bekommen hat, wird nicht noch einmal vergeben (`phone_of_other_company`, Prüfung). Alles andere läuft, auch `paid` und `onboarding_pending` (der Kauf wird noch abgewickelt).

**4. Laufender Lead:** nichts wird zurückgesetzt. Die neuen Anzeigen werden hinten an `Leads.Anzeige` angehängt und gelten ab dann als bekannt. Die erste Anzeige im Feld bleibt die, für die angerufen wird.

**5. Abgeschlossener Lead: Neuanlauf.** Die Kampagne wird neu nach Priorität bestimmt (`pickCampaign`, ADR-0028 Entscheidung 6), und zwar aus den neuen Anzeigen allein: Fundort und Alter der neuen Anzeige entscheiden. Bewertet wird wie ein neuer Lead (nur reguläre Anzeigen, ohne die frühere Ablehnung). Passt keine Kampagne oder wäre die Firma als neuer Lead gesperrt, passiert nichts; die Anzeige bleibt neu und kann in einem späteren Lauf auslösen. Mehrere neue Anzeigen in einem Lauf sind ein Neuanlauf.

Geschrieben wird beim Neuanlauf: `Status` = `new`, `Wählbar` = aus, `Versuche` = 0, `Nächster Versuch`, `Nächster Schritt`, `Rückruf am` und `Prüfung Entscheidung` geleert, `Prüfung Gründe` leer, `Neuanlauf am` = Zeitpunkt des Laufs (#629), `Kampagne`, `Anzeige` (die neuen Anzeigen vorn, die zuletzt importierte zuerst; die bisher verknüpften bleiben dahinter), `Anzeigen-Titel`, `Anzeigen-Datum`, `Quelle Portal`, `Aktiv am Rekrutieren`, `Offene Rollen`, `Anzahl Rollen`, dazu die Felder jedes Laufs (Eligibility, Strategie, Score, `Geprüft am`, `Regel-Version`). `Telefon`, `Ansprechpartner`, `Rolle` und `E-Mail` nur, wo der Lead nichts hat. Gehört die Nummer aus der Anzeige schon zu einem Lead einer anderen Firma (#518), wird sie nicht eingetragen, und der Lead geht mit `phone_of_other_company` in die Prüfung. **Nicht** angefasst: `DNC`, `Letzter Versuch`, die Anrufe, Notizen, Felder der Qualifizierung, Rechnungsanschrift. `Wählbar` schaltet weiter nur ein Mensch ein.

**6. DNC:** an Lead (`DNC`, Status `dnc`) oder Firma (#518: Datensatz, Domain, Nummer, Firmen-Schlüssel) → weder Neuanlauf noch Anhängen.

**7. Löschfrist (#629).** Der Neuanlauf schreibt seinen Zeitpunkt nach `Leads.Neuanlauf am`; „Löschfrist Leads“ rechnet ab dem späteren Wert aus diesem Zeitpunkt und dem bisherigen Startpunkt. Vorher war ein Lead mit altem letzten Kontakt in der Nacht nach dem Neuanlauf wieder fällig. Ein von der Löschfrist geleerter Lead zählt in den Status `new`, `reached`, `qualified`, `proposal_pending`, `second_call_scheduled` und `negotiating` als abgeschlossen (`leadEmptied`): Er ist nicht mehr anrufbar, erst eine neue Anzeige bringt wieder eine Nummer. Geleert heißt: `Telefon`, `Ansprechpartner`, `Rolle` und `E-Mail` sind leer **und** die Frist aus `Config.loeschfrist_nicht_kunde_monate` (ungültig oder leer = 60) ist abgelaufen, mindestens aber 60 Tage (so weit im Voraus kann ein Zweittermin liegen). Leere Felder allein reichen nicht: Ein junger Lead, der nie Kontaktdaten hatte, läuft weiter, und die Entscheidung der Prüfung bleibt stehen. Ausgenommen sind Leads mit Rückruf in der Zukunft oder laufender Reservierung. „Config lesen“ und „Leads lesen“ holen dafür den Schlüssel bzw. `Neuanlauf am`. **Das Feld `Neuanlauf am` ist in Airtable noch nicht angelegt.** Es muss vor der Übernahme von „Löschfrist Leads“ und „Leads aus Firmen“ da sein: Airtable lehnt eine Abfrage mit unbekanntem Feldnamen ab, der nächtliche Lauf bräche jede Nacht ab und es würde nichts gelöscht. „Löschfrist Leads“ hat in n8n keinen Error-Workflow (gelesen am 2026-12-22), der Ausfall würde also nicht gemeldet.

**8. Portal (#630).** `Quelle Portal` nennt nur noch die Portale, auf denen die Stelle aus `Anzeigen-Titel` steht: das Portal der Anzeige selbst und weitere Portale, auf denen eine Anzeige mit demselben Titel online ist (`adPortals`). Ist die Stelle nirgends mehr online, bleibt das Portal der Anzeige stehen. Das gilt beim Neuanlauf und bei neuen Leads. Vorher standen dort die Portale aller Anzeigen der Firma, und die Agentin nannte sie im Einstieg. Bestehende Leads ändert das nicht. Aktionen mit `Gilt für` = `portal` richten sich damit ebenfalls nach dem Portal dieser Anzeige. `Strategie` kommt weiter aus allen Anzeigen der Firma, die online sind.

**9. Anzeige eines neuen Leads (#645).** `lead-core` `2026-12-22.11`: Ein neuer Lead nimmt die neueste Anzeige, die online ist (`Anzeige`, `Anzeigen-Titel`, `Anzeigen-Datum`, `Quelle Portal`). Vorher zählte auch eine neuere, die schon offline war. Dazu bleibt „Freitag“ als Nachname im Ansprechpartner stehen (`trimContactName`; wirkt in allen Workflows mit `lead-core`). Ebenfalls nur Quelltext: „Inbound“, Nodes „Validate inbound“, „Create: find by phone“ und „Create: decide“, siehe [Vertrag](../../docs/contracts/inbound-webhook.md), `create_inbound_lead`.

**Workflow „Leads aus Firmen“:** neuer Node „Config lesen“ (`wiederansprache_ab`, `max_attempts`, `retry_cycles`; ein Aufruf je Lauf, Fehler stoppt den Lauf nicht, sondern schaltet die Wiederansprache aus; `max_attempts` oder `retry_cycles`, die keine Zahl sind, zählen als leer: 12 bzw. 3). „Leads lesen“ holt zusätzlich `Versuche`, `Letzter Versuch`, `Rückruf am`, `Erstellt am`, `Ansprechpartner`, `Rolle`, `E-Mail`. „Leads berechnen“ reicht `createdTime` der Datensätze durch. Ein Node mehr als bisher.

**Annahmen, nicht geprüft:**

- Der Airtable-Node von n8n liefert `createdTime` je Datensatz auch im Node „Stellenanzeigen lesen“. „Lead-Quellen (TheirStack)“ liest das Feld so aus dem Fehler-Log (`flat` im Node „Start prüfen“); für `Stellenanzeigen` ist es in n8n nicht nachgesehen. Fehlt es, löst nichts aus (kein Schaden, aber auch keine Wiederansprache). Vor dem ersten Lauf an einer Ausführung prüfen.
- Zusammenspiel mit der Löschfrist (#154, ADR-0026): geprüft und behoben mit #629, siehe Punkt 7. Ein neu gestarteter Kunde (`fulfilled` → `new`) mit einer Zahlung bleibt geschützt: „Find leads“ liest nur Leads ohne Eintrag in `Zahlungen`.
- Ein Kunde (`fulfilled`) verliert am Lead den Status des Kaufs; Zahlungen und Angebote bleiben verknüpft. Ob „Nach Zahlung“ oder der Tagesbericht den Status später noch brauchen, ist nicht geprüft.

**Bekannte Grenzen:**

- Endet ein Lead ohne Wählversuch (eingehender Anruf, Änderung von Hand), bleibt `Letzter Versuch` alt. Anzeigen, die verknüpft wurden, während er lief, lösen dann nicht aus; eine noch nicht verknüpfte, nach dem letzten Versuch importierte schon.
- Ein neu gestarteter Lead, den niemand freigibt, bleibt `new` und gilt als laufend: Weitere Anzeigen hängen nur dran, bis die Löschfrist seine Kontaktdaten leert (#629).
- Ob eine Anzeige neu ist, hängt am Datensatz in Airtable. Wer Anzeigen löscht und neu importiert, macht sie neu.
- Was in `Eligibility Gründe` steht, sagt nicht, dass ein Lead neu gestartet wurde. Erkennbar ist es an `Status` = `new` mit vorhandenem `Letzter Versuch`.

**Folgen beim nächsten Lauf von „Leads aus Firmen“ nach der Übernahme:** ohne `wiederansprache_ab` nur eine: neue Leads bekommen das Portal ihrer Anzeige statt aller Portale der Firma (#630). Mit dem Schlüssel: neue Anzeigen an laufenden Leads erscheinen in `Leads.Anzeige`; abgeschlossene Leads mit neuer Anzeige stehen wieder in der Prüfung.

**Tests:** `agent/tests/test_lead_core.py` (Abschnitt „#501“): neue Anzeige → Neuanlauf; DNC an Lead, Firma oder anderem Lead mit gleicher Nummer → nichts; zwei neue Anzeigen → ein Neuanlauf; laufender Lead → nur verknüpft; Bestand beim ersten Lauf unverändert; ohne Startzeit oder Anlagezeit nichts; Kampagne neu nach Priorität; Code-Node mit „Config lesen“.

**Schritte bis zum Betrieb, jeder mit eigenem „bestätige“, in dieser Reihenfolge:** Feld `Leads.Neuanlauf am` (Datum mit Uhrzeit) in Airtable anlegen und in `airtable/schema.json` nachtragen; „Löschfrist Leads“ in n8n übernehmen (der Workflow ist aktiv); „Leads aus Firmen“ in n8n übernehmen und mit `main` vergleichen (`docs/runbooks/n8n-abgleich.md`); an einer Ausführung prüfen, dass `createdTime` ankommt; `wiederansprache_ab` in `Config` anlegen (Wert: Zeitpunkt der Übernahme oder später).

## Quelltext weiter als n8n: „Leads aus Firmen“ nur für Testleads (2026-12-22, #650)

Entscheidung Denis, Chat, 2026-12-22, 16:53 und 17:00 Uhr. Nur Quelltext; `lead-core` unverändert, kein anderer Workflow betroffen.

- **Schalter:** `Config.leads_nur_testdaten`. Nur `false` lässt echte Leads zu. Fehlt der Schlüssel, ist er leer, doppelt oder „Config lesen“ nicht lesbar, schreibt der Lauf nur Testleads.
- **Was als Testlead zählt:** bei bekannten Leads `Testdaten` am Lead selbst (eine Test-Firma kann über Telefon oder Firmen-Schlüssel einen echten Lead treffen, der bleibt dann unberührt), bei neuen Leads `Testdaten` des neuen Leads (von Firma oder Anzeige).
- **Ergebnis:** „Leads berechnen“ gibt im Testschutz zusätzlich eine Zeile `_op` = `none` mit `nur_testdaten` und `echte_ausgelassen` aus. Sie wird nicht geschrieben.
- **Gerechnet und gelesen** wird weiter mit allen Datensätzen; die Zahl der Lesezugriffe bleibt gleich.
- **Warum nicht `test_mode`:** Der steuert das Wählen. Echte Leads müssen angelegt und geprüft sein, bevor er ausgeht.

**Schritte, jeder mit eigenem „bestätige“:** Feld `Leads.Neuanlauf am` anlegen; „Leads aus Firmen“ übernehmen und mit `main` vergleichen; Testlauf und `echte_ausgelassen` prüfen; vor dem Pilot `leads_nur_testdaten` = `false` anlegen.

## Quelltext weiter als n8n: Firmen-Abgleich und DNC an der Firma (2026-12-21, #518)

**Nachtrag 2026-12-21, 17:13 Uhr:** „Leads aus Firmen“, „Lead-Quellen (TheirStack)“ und „Lead-Quellen (Apify)“ stehen in n8n auf diesem Stand (`lead-core` `2026-12-21.2`), siehe „Stand in n8n: Lead-Workflows auf `main` `c8ca4dd`“. Nichts aktiviert, kein Lauf. Der Text unten beschreibt den Stand davor.

**Nur Quelltext. In n8n und in Airtable ist nichts geändert; kein Workflow wurde übernommen oder ausgeführt.** `lead-core` steht im Repo auf `2026-12-21.2` (Regeln `2026-12-21.2`). Betroffen: „Lead-Quellen (TheirStack)“, „TheirStack-Import“, „Lead-Quellen (Apify)“ (Abgleich, Node „Firmen vorbereiten“ bzw. „Bekannte Firmen“/„Neue Firmen“) und „Leads aus Firmen“ (DNC, Zuordnung zum Lead). Grundlage: Befund M12 der Tiefenprüfung vom 2026-12-17.

**1. Geteilte Domains sind keine Firmen-Domain** (`isSharedDomain`, wirkt in `normDomain` und `emailDomain`). Jobportale und Sammelseiten nach Namen mit jeder Länderendung (`SHARED_DOMAIN_NAMES`: StepStone, Indeed, XING, LinkedIn, kununu, Monster und weitere); Bewerbersysteme (join.com, personio.de/.com, softgarden, recruitee, greenhouse, workable und weitere), Social Media und Kurzlinks (facebook.com, instagram.com, linktr.ee, google.com und weitere), Baukästen mit Unterseiten je Kunde (wixsite.com, jimdofree.com und weitere) nach genauer Domain samt Unterdomains (`SHARED_DOMAINS`); dazu die Freemail-Anbieter (`FREEMAIL_DOMAINS`). Eine solche Adresse wird nicht gespeichert und ist kein Abgleich-Schlüssel. Steht sie bei einer bekannten Firma schon in `Website-Domain`, zählt sie beim Abgleich nicht mehr, und der nächste Import, der die Firma sieht, leert das Feld (`Website-Domain Quelle` bleibt dabei stehen).

**2. Die gleiche Nummer allein legt Firmen nicht zusammen** (`groupCompanies`). Reihenfolge bleibt Domain → Name + PLZ → Telefon. Über die Nummer wird nur noch zusammengelegt, wenn auch der Firmen-Schlüssel gleich ist (gleiche Firma, anderer Standort). Hat die Nummer eine Firma mit anderem Namen, entsteht eine eigene Firma mit `Abgleich` = `needs_review` und `Prüfen gegen` = Datensatz-ID (oder Name) der Firma mit der Nummer: Ein Mensch entscheidet, ob es dieselbe Firma ist.

**3. Der Prüfvermerk bleibt stehen.** Die Importe schreiben `Abgleich` und `Prüfen gegen` nur noch, wenn sie eine Firma anlegen. Bei einer bekannten Firma fehlen beide Felder im Update; vorher setzte jeder Abruf `Abgleich` zurück auf `ok`. Den Vermerk ändert damit nur ein Mensch in Airtable.

**4. DNC gilt für die Firma** (`buildLeadRows`). Ein DNC-Eintrag ist ein Lead mit `DNC` = an oder `Status` = `dnc` oder eine Firma mit `DNC` = an. Er sperrt (`dnc`, kein neuer Lead, bestehender Lead `blocked`) jede Firma,

- die mit dem Lead verknüpft ist (`Firma (Datensatz)`),
- mit derselben echten `Website-Domain` (nicht aus der E-Mail abgeleitet, nicht geteilt),
- mit einer gemeinsamen Nummer (`Telefone` der Firma, `Telefon` des Leads, `Kontakt Telefon` ihrer Anzeigen),
- mit demselben `Firmen-Schlüssel`. Ausnahme: Beide PLZ sind bekannt und verschieden. Das kann eine Namensvetterin sein; der Lead geht mit dem Grund `dnc_same_name_other_plz` in die Prüfung statt in die Sperre.

Geschrieben wird `Firmen.DNC` weiterhin von keinem Workflow; die Prüfung rechnet bei jedem Lauf aus dem, was in `Leads` und `Firmen` steht.

**5. Ein Lead wird nicht mehr umgehängt.** Passt eine Firma nur über die Nummer zu einem Lead, der mit einer anderen Firma verknüpft ist oder einen anderen Firmen-Schlüssel trägt, bleibt der Lead, wo er ist. Die Firma bekommt einen eigenen Lead in der Prüfung, Grund `phone_of_other_company` (an erster Stelle). Ein Lead ohne Verknüpfung und ohne Schlüssel wird wie bisher über die Nummer gefunden. Eine Sperre bleibt eine Sperre.

**Zu #501 (Wiederansprache, Option B):** kein Widerspruch. #501 verlangt „DNC an Firma oder Lead → nie“; genau das prüft Punkt 4 jetzt über Datensatz, Domain, Nummer und Schlüssel. An „kein Interesse“ (`closed_lost`, `previously_objected`) ändert dieser Stand nichts; das bleibt Sache von #501.

**Neue Prüfgründe in `Eligibility Gründe`:** `dnc_same_name_other_plz`, `phone_of_other_company`. Voice Control zeigt dafür noch keinen eigenen Text (`dashboard/` ist in diesem Stand nicht angefasst).

**Nicht geprüft (Annahmen):** wie viele Firmen im Bestand eine geteilte Domain tragen oder über die Nummer zusammengelegt wurden (kein Lesen aus Airtable); schon zusammengelegte Firmen trennt dieser Stand nicht. Die Liste der geteilten Domains ist eine Auswahl bekannter Anbieter, keine vollständige.

**Tests:** `agent/tests/test_company_match.py`.

**Übernahme nach n8n:** erst nach „bestätige“, nach `docs/runbooks/n8n-abgleich.md`.

## Quelltext weiter als n8n: Lead-Ausschlüsse erweitert, Wortgrenzen (2026-12-21, #517)

**Nachtrag 2026-12-21, 17:13 Uhr:** „Leads aus Firmen“, „Lead-Quellen (TheirStack)“ und „Lead-Quellen (Apify)“ stehen in n8n auf `lead-core` `2026-12-21.2` (enthält diesen Stand), siehe „Stand in n8n: Lead-Workflows auf `main` `c8ca4dd`“. Nichts aktiviert, kein Lauf, kein Aufruf bei TheirStack. Der Text unten beschreibt den Stand davor.

**Nur Quelltext. In n8n, in Airtable und bei TheirStack ist nichts geändert; kein Workflow wurde übernommen oder ausgeführt, kein Aufruf der TheirStack-Schnittstelle.** `lead-core` steht im Repo auf `2026-12-21.1` (Regeln `2026-12-21.1`); in n8n steht weiter `2026-12-18.10`. Betroffen sind alle Workflows, die `lead-core` einbetten: „Lead-Quellen (TheirStack)“, „TheirStack-Import“, „Lead-Quellen (Apify)“, „Leads aus Firmen“, „Anzeigentext nachtragen“.

Grundlage: Entscheidung Denis vom 2026-12-18, 00:49 Uhr (E5, Option A) und Befund M13 der Tiefenprüfung vom 2026-12-17.

**Firmenname (`detectExclusions`, `EXCLUSION_PATTERNS`).** Geprüft wird der Name in Kleinbuchstaben mit aufgelösten Umlauten.

| Gruppe | Neu ausgeschlossen | Nicht mehr ausgeschlossen |
| --- | --- | --- |
| `rechtsnah` | jede Schreibweise mit „…anwalt/…anwälte“ (Patentanwälte, Fachanwälte, Anwaltsbüro, „Anwälte … & Kollegen“), Sozietät, Steuerkanzlei und die anderen „…kanzlei“-Zusammensetzungen (Rechts-, Notar-, Patent-, Wirtschaftskanzlei), Notare, Notarin, Notariat | „Notar“ nur noch als ganzes Wort: Notarzt bleibt Lead |
| `oeffentlich` | Landratsamt, Finanzamt, Jobcenter, Agentur für Arbeit, Hochschule (auch Fach-, Volkshochschule), Landeshauptstadt, Hansestadt, Kreisstadt, Universitätsstadt, Bundesstadt, „Kreisfreie Stadt …“, eine Einrichtung „der Stadt …“ (Magistrat, Verwaltung, Rat, Bürgermeister, Eigenbetrieb, Klinikum, Krankenhaus, Kindertagesstätten, Kitas, Schulen, Feuerwehr, Bauhof, Jobcenter), „…-Kreis“ (Rhein-Kreis; seit #518 nur ohne private Rechtsform, „Bio-Kreis GmbH“ bleibt Lead). Landratsamt, Finanzamt und Jobcenter nur als ganzes Wort („Finanzamtsberatung“ bleibt Lead) | „Stadt“ und „Kreis“ nur am Namensanfang („Stadt Köln“, „Kreis Soest“), nach einer öffentlichen Einrichtung („Verwaltung der Stadt …“; nicht „Apotheke der Stadt …“) oder in festen Zusammensetzungen (Stadtverwaltung, Stadtwerke, Stadtreinigung, Stadtentwässerung, Stadtkasse, Stadtbibliothek, Stadtarchiv, Stadtbetrieb(e); Kreisverwaltung, Kreisausschuss, Kreisklinik(en), Kreisklinikum, Kreiskrankenhaus, Kreisvolkshochschule). Stadtbäckerei, Stadtapotheke, „Hotel Stadt Hamburg“, „Autohaus Kreis“ bleiben Leads |
| `oeffentlich` (E5) | Kammern: IHK, HWK, Handelskammer, Handwerkskammer und die Berufskammern (Ärzte-, Apotheker-, Psychotherapeuten-, Rechtsanwalts-, Notar-, Steuerberater-, Wirtschaftsprüfer-, Architekten-, Ingenieur-, Landwirtschafts-, Pflege-, Arbeitnehmerkammer). Krankenkassen: Krankenkasse, Ersatzkasse, AOK, BKK, IKK, DAK-Gesundheit. Kirchengemeinden: Kirchengemeinde, Kirchgemeinde, Pfarrgemeinde, Pfarrei, Pfarramt | – |

Kammern, Krankenkassen und Kirchengemeinden laufen unter `oeffentlich`, weil `Firmen.Ausschlüsse` eine feste Auswahlliste ist; eine eigene Gruppe bräuchte neue Optionen in Airtable.

**Titel (`trainingAdKind`).** Bisher zählte ein Titelteil nur, wenn er mit dem Wort beginnt. Neu:

- **Wort am Ende eines Titelteils**, auch mit Jahr: „Mechatroniker Ausbildung 2027“, „Kaufmann für Büromanagement Ausbildung ab 2027“, „Sales Trainee“, „Marketing Praktikum“, „Controlling Werkstudent“.
- **Wort allein in Klammern**, auch mit Jahr: „Kaufmann für Büromanagement (Ausbildung)“, „Koch (Ausbildung 2027)“, „Vertriebsmitarbeiter (Trainee)“. Eine Klammer mit mehr Text („(Ausbildung oder Studium)“, „(Ausbildung erwünscht)“) zählt nicht.
- Beides zählt **nicht**, wenn davor Personal steht, das ausbildet oder betreut („Referent Ausbildung“, „Leiter Ausbildung“, „Betreuer Werkstudenten“, „Personalreferent (Ausbildung)“), oder das Wort eine Bedingung ist („ohne Ausbildung“, „mit Ausbildung“, „mit kaufmännischer Ausbildung“, „nach der Ausbildung“, „Studium oder Ausbildung“): „mit“, „ohne“, „nach“, „statt“, „trotz“, „oder“, „inkl.“, „plus“ irgendwo davor im Titelteil genügt. Ausnahme seit #518: „mit Schwerpunkt …“ nennt das Fachgebiet und ist keine Bedingung. Im Zweifel bleibt die Anzeige eine gewöhnliche Stelle.
- **Neue Schreibweisen am Anfang:** „IT-Praktikum“ (Vorsilbe mit Bindestrich), „Studentische Abschlussarbeit“, „Bachelor- oder Masterarbeit“, „Bachelor- und Masterarbeiten“.
- **„Intern“, „Internship“** (E5), Gruppe `praktikum`: am Anfang oder Ende eines Titelteils; „Internship“ auch allein in Klammern. Nicht: „Interne Revision“, „Interner Vertrieb“, „Internal Auditor“, „Sachbearbeiter (intern)“.

**TheirStack-Suche (Bezug #325, #498).** Die Muster für `job_title_pattern_not` entstehen weiter aus `TRAINING_AD_HEADS`; die neuen Titelanfänge („IT-Praktikum“, „Studentische Abschlussarbeit“, „Bachelor- oder Masterarbeit“, „Intern“, „Internship“) stehen damit nach der nächsten Übernahme von selbst in der Suche. Titelende und Klammern prüft nur `lead-core` nach dem Lesen: Die Suche schaut wie bisher nur auf den Titelanfang und kommt ohne Vorausschau aus, also kann sie „Referent Ausbildung“ nicht von „Mechatroniker Ausbildung“ trennen. Solche Anzeigen kosten weiter einen Credit. Der Branchenfilter (#498) ist nicht geändert: Patentanwälte fallen unter Legal Services, Krankenkassen unter Insurance Carriers, beide stehen schon in `THEIRSTACK_EXCLUDED_INDUSTRIES`. Für Kammern und Kirchengemeinden ist keine Branche eingetragen; dafür müsste der Branchenkatalog von TheirStack gelesen werden (nicht geschehen, Annahme ungeprüft).

**Wirkung auf den Bestand:** `Firmen.Ausschlüsse` schreiben die Importe für Firmen, die im Lauf vorkommen. „Leads aus Firmen“ prüft den Namen bei jedem Lauf neu (`evaluateEligibility`): Ein bestehender Lead einer jetzt ausgeschlossenen Firma wird `blocked` (`excluded_oeffentlich`, `excluded_rechtsnah`); ein bisher zu Unrecht gesperrter Lead (z. B. Stadtapotheke) wird nur frei, wenn der Ausschluss nicht schon in `Firmen.Ausschlüsse` gespeichert ist. Gespeicherte Ausschlüsse nimmt kein Workflow zurück. Die Titelregel gilt wie bei #320 nur für neue Leads.

**Nicht geprüft (Annahmen):** wie viele Firmen und Anzeigen des Bestands betroffen sind (kein Lesen aus Airtable); Marken ohne das Wort „Krankenkasse“ (z. B. Barmer, Techniker) erkennt die Namensregel nicht, dafür ist die Sperrliste (`config/sperrliste.json`) da; Bistum, Diözese und Landeskirche sind nicht aufgenommen (die Entscheidung nennt Kirchengemeinden).

**Tests:** `agent/tests/test_lead_core.py` (`test_exclusions_extended_and_whole_words`, `test_training_word_at_title_end_and_in_brackets`), `agent/tests/test_theirstack_core.py` (neue Titel in beiden Listen, ausgelassene Einträge jetzt 1, 17, 18).

**Übernahme nach n8n:** erst nach „bestätige“, nach `docs/runbooks/n8n-abgleich.md`.

## Quelltext weiter als n8n: ausgeschlossene Branchen schon in der Suche (2026-12-17, #498)

**Nur Quelltext. In n8n, Airtable und bei TheirStack ist nichts geändert; es gab keinen Aufruf der TheirStack-Schnittstelle, auch keine Zählung** (Zählung entfällt, Entscheidung Denis im Sprachchat 2026-12-17, 17:07 Uhr). `theirstack-core` steht im Repo auf `2026-12-17.1`; `lead-core` ist nicht angefasst. Übernahme nach n8n erst nach „bestätige“.

**Was sich ändert:** Jeder Topf trägt zusätzlich den Filter `industry_id_not_or_null` mit den Ids aus `THEIRSTACK_EXCLUDED_INDUSTRIES` (`src/lib/theirstack-core.js`). Anzeigen von Firmen dieser Branchen liefert TheirStack nicht; sie kosten keinen Credit. Firmen ohne bekannte Branche bleiben drin. Schalter: `suche.ohne_ausgeschlossene_branchen` in `config/theirstack.json` (im Repo `true`; nur genau `true` schaltet ein).

**Beleg aus der Doku von TheirStack** (gelesen 2026-12-17): API-Referenz „Search Jobs“ (`industry_id_not_or_null`: Branchen ausschließen, Firmen ohne bekannte Branche bleiben); Anleitung „How to find companies by industry“: Die API ergänzt keine Unterbranchen, eine Ober-Id trifft nur Firmen mit genau dieser Id. Darum stehen alle Unter-Ids einzeln in der Liste. Ids aus dem Katalog `GET /v0/catalog/industries` (LinkedIn Industry Codes V2, kostenlos).

| Gruppe (Ausschluss nach ADR-0014) | Ids | Bewusst nicht ausgeschlossen |
| --- | --- | --- |
| Kanzleien, Notare | 10 Legal Services, 9 Law Practice, 120 Alternative Dispute Resolution | |
| Steuerberater, Wirtschaftsprüfer, Buchhaltungsbüros | 47 Accounting (Entscheidung Denis 2026-12-17, 17:05 Uhr: ganz raus) | |
| Banken | 1673 Credit Intermediation, 41 Banking, 1678 Savings Institutions, 45 Investment Banking | 1696 Loan Brokers, 141 International Trade and Development, übrige Capital Markets |
| Versicherer | 42 Insurance, 1725 Insurance Carriers | 1737 Agenturen und Makler, 1738 Schadenregulierung (auch `lead-core` sperrt nur Versicherungsgesellschaften) |
| öffentlicher Dienst | 75 Government Administration, 79, 76, 72, 73, 77, 3065, 3068, 2391, 74, 71, 2369, 2374, 3081, 2375, 3085, 3086 | 2353 Health and Human Services mit 69, 2358, 2360 (Pflege, Soziales, Kita), 78 Public Safety (private Rettungsdienste), 3070 Fire Protection (Brandschutz), 3089 Space Research, 388 mit 2368, 2366 (Entsorgung) |
| Personaldienstleister | 104 Staffing and Recruiting, 1923 Executive Search, 1925 Temporary Help | |

Die Namensregeln in `lead-core` (`rechtsnah`, `konzern_verbund`, `oeffentlich`, `personaldienstleister`) bleiben als zweites Netz: falsche oder fehlende Branche bei TheirStack, Konzerne, öffentliche Träger in den bewusst offenen Branchen.

**Tests** (`agent/tests/test_theirstack_core.py`, ohne Netz): Filter in jedem Topf und nie `industry_id_not`; Gruppen wie entschieden; Ids eindeutig; die bewusst offenen Branchen stehen nicht in der Liste; Schalter im Repo an; Schalter aus entfernt den Filter.

**Nicht geprüft (Annahmen):** wie genau TheirStack deutschen KMU eine Branche zuordnet und wie viele Anzeigen der Filter spart. Beim ersten echten Lauf 10 bis 20 aussortierte Firmen von Hand ansehen (Hinweis aus #498). Die gespeicherte Suche für den Webhook-Weg (#258) bekommt den Filter erst, wenn jemand ihn im TheirStack-Konto einträgt.

**„TheirStack-Import“** (`src/theirstack-import.ts`) bettet `theirstack-core` ein und ist neu erzeugt; sein Verhalten ändert sich nicht (er sucht nicht).

## Quelltext weiter als n8n: Ausbildung, Praktikum und ähnliche schon in der Suche ausgeschlossen (2026-12-14, #325)

**Seit dem 2026-12-15 ist der Filter in n8n übernommen** (inaktiv, kein Lauf; siehe „Übernahme nach n8n am 2026-12-15“ im Abschnitt zur Scraping-Steuerung). **In Airtable und bei TheirStack ist nichts geändert; es gab keinen Aufruf der TheirStack-Schnittstelle, auch keine Zählung.** `theirstack-core` steht im Repo auf `2026-12-14.2`; `lead-core` ist nicht angefasst.

**Was sich ändert:** Jeder Topf trägt zusätzlich den Filter `job_title_pattern_not`. Eine Anzeige, deren Titel auf eines der Muster passt, liefert TheirStack nicht; sie kostet keinen Credit und wird nicht gespeichert. Der Filter steht in der Zählung und in jedem Abruf, weil beide dieselben Filter des Topfs benutzen. Schalter: `suche.ohne_ausbildung_praktikum` in `config/theirstack.json` (im Repo `true`; nur genau `true` schaltet ein).

**Beleg aus der Doku von TheirStack** (API-Referenz „Search Jobs“, gelesen am 2026-12-14):

- `job_title_pattern_not`: Liste von Regex-Mustern, ohne Unterschied von Groß- und Kleinschreibung; geliefert werden die Anzeigen, deren Titel auf keines der Muster passt.
- `job_title_not` (Wörter statt Regex) schließt Titel aus, die alle Wörter eines Eintrags enthalten, an beliebiger Stelle. Nicht benutzt: „Elektriker mit abgeschlossener Ausbildung“ wäre damit ausgeschlossen, und `lead-core` behält diese Anzeige.
- `employment_statuses_or` kennt die Werte `internship` und `apprenticeship`, aber nur als Auswahl; einen Ausschluss (`…_not`) gibt es nicht. Nicht benutzt.
- Zählung (`POST /v1/jobs/search/count`, Seite „Counting results“): 1 Credit je Zählung mit mindestens einem Treffer, keine Anzeigen-Credits.

**Eine Quelle für die Wörter:** `theirStackTitleExclusions` übersetzt die Einträge von `TRAINING_AD_HEADS` aus `lead-core` (#320, PR #323) in Muster für TheirStack. Kein Wort steht ein zweites Mal im Quelltext. Ein neues Wort in `lead-core` steht nach dem nächsten Erzeugen auch in der Suche.

**Die Suche schließt weniger aus als `lead-core`, mit Absicht:**

- Sie schaut nur auf den Anfang des Titels. „Kaufmann – Ausbildung zur Kauffrau“ wird weiter gelesen und danach von `lead-core` aussortiert.
- Nach dem Wort muss der Titel enden oder es folgt ein Trennzeichen, eine Zahl oder eines der Wörter `zum`, `zur`, `als`, `im`, `in`, `für`, `bei`, `ab`, `und` (`THEIRSTACK_TITLE_NEXT_WORDS`). „Ausbildung zum Koch“, „Praktikant (m/w/d) im Vertrieb“ und „Werkstudent (m/w/d)“ fallen weg. „Werkstudent Controlling“ und „Auszubildender Mechatroniker“ werden weiter gelesen. Grund: `lead-core` behält Titel wie „Azubi-Betreuer“ und „Trainee Manager“ über eine Vorausschau im Regex; ob TheirStack Vorausschau annimmt, steht nicht in der Doku, also kommen die Muster ohne aus.
- Drei Einträge von `lead-core` werden nicht übersetzt, weil sie Vorausschau brauchen: „Praxisintegrierte Ausbildung zum …“ (Adjektive davor) und die zwei Werbesätze („Starte deine Ausbildung als …“, „Teilnehmer für berufsbegleitende Ausbildung zum …“).
- „… möglich“ direkt nach dem Wort schließt nicht aus (wie in `lead-core`).

**Eine bekannte Abweichung in die andere Richtung:** Beginnt ein Titel mit dem Wort und nennt es im selben Titelteil als Anforderung („Ausbildung zum Kaufmann erforderlich“), schließt die Suche die Anzeige aus, `lead-core` würde sie behalten. Annahme von Claude: solche Titel kommen praktisch nicht vor; nicht gemessen. Graphify hat das zu PR #380 als Befund gemeldet. Entscheidung von Adel im Chat (2026-12-14): bleibt so. Die strengere Fassung (Ausschluss nur, wenn nach dem Wort der Titel endet oder ein Trennzeichen folgt) hätte die Abweichung beseitigt, aber „Ausbildung zum …“ wieder gelesen und bezahlt. Ob Denis das anders sieht, ist offen.

**Tests** (`agent/tests/test_theirstack_core.py`, alle ohne Netz):

- `test_search_and_word_list_of_lead_core_do_not_drift_apart`: schlägt fehl, wenn `lead-core` eine Gruppe oder einen Eintrag bekommt, den die Suche weder übersetzt noch als bekannt ausgelassen führt.
- `test_search_never_excludes_more_than_lead_core_over_built_titles`: rund 310.000 zusammengesetzte Titel; was die Suche ausschließt, schließt auch `trainingAdKind` aus. Dazu dieselbe Probe über die Titel aus `test_lead_core.py`.
- `test_search_patterns_need_no_lookaround`: kein Muster benutzt Vorausschau, Rückschau oder `\b`.
- Die Muster werden in den Tests mit dem Regex von JavaScript geprüft, nicht mit dem von TheirStack.

**Nicht geprüft (Annahmen):**

- Ob TheirStack die Muster in dieser Schreibweise annimmt (Umlaute, `^`, `$`, Zeichenklassen) und ob `job_title_pattern_not` neben `job_title_or` wie erwartet wirkt. Die Doku nennt den Regex-Dialekt nicht. Lehnt TheirStack ein Muster ab, scheitert die Zählung des Topfs, und der Topf liest nichts.
- Wie viele Anzeigen der Filter spart. Das zeigt erst die Zählung vorher und nachher (Akzeptanzkriterium von #325, Live-Schritt).

**Gespeicherte Suchen bei TheirStack:** Im Repo steht keine gespeicherte Suche als Quelltext. Der Webhook-Weg (#258) hängt an einer gespeicherten Suche im TheirStack-Konto; sie bekommt den Filter erst, wenn jemand ihn dort einträgt (Muster: Ausgabe von `theirStackTitleExclusions().patterns`).

**„TheirStack-Import“** (`src/theirstack-import.ts`) bettet `theirstack-core` ein und ist neu erzeugt; sein Verhalten ändert sich nicht (er sucht nicht).

**Schritte bis zum Betrieb, jeder mit eigenem „bestätige“:**

1. Zählung vorher und nachher je Topf, Ergebnis ins Ticket #325 (ohne Firmennamen). Kostet je Zählung mit Treffern 1 Credit.
2. „Lead-Quellen (TheirStack)“ in n8n übernehmen (`sfjTkghxLsk9h4iP`), Vergleich nach `docs/runbooks/n8n-abgleich.md`.
3. Gespeicherte Suche bei TheirStack anpassen, falls der Webhook-Weg in Betrieb geht.
## Stand in n8n: Leads aus Firmen auf `main` `71d3798` (2026-12-14, #387)

Entscheidung von Denis im Chat: 14:34 Uhr „bestätige“ für die Übernahme, 15:47 Uhr Variante A (übernehmen gestützt auf die lokale Prüfung, weil die Pflichtprüfungen in GitHub nicht liefen, siehe #387). Nur „Leads aus Firmen“ (`sxsIozeOtAoN4TBk`). Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; nichts in Airtable geschrieben. Vorher in #387 angekündigt.

| | Vorher | Nachher |
| --- | --- | --- |
| Version in n8n | `572643d8-d071-4560-b3f3-8254a5ab632a` (2026-12-14, 12:35 Uhr, #357) | `b89265ce-a4a0-49e1-9d47-3d450b455d1c` (2026-12-14, 15:52 Uhr), inaktiv, 14 Nodes |
| „Leads berechnen“ | `lead-core` `2026-12-14.2`, Eligibility `2026-12-11.1`, 81.362 Zeichen, SHA-256 `9888f629a4d0…` | `lead-core` `2026-12-14.3`, Eligibility `2026-12-14.1`, 81.399 Zeichen, SHA-256 `092f06fbb601…` |

Sonst nichts geändert: Gegenüber `9962d09` ändert der Quelltext nur diesen Code-Node (Regel `oeffentlich` und zwei Versionsnummern; Quelldatei zuletzt geändert in `0ae0613`, PR #388).

**Wie übernommen:** `update_workflow` (n8n-MCP) mit einer Operation `setNodeParameter` (`/jsCode` von „Leads berechnen“).

**Abgleich vorher** (`compare_export.mjs`): gegen `9962d09` Code 3 von 3 gleich; einzige Abweichung die Gruppe „Lesen“, die nur in n8n besteht. Seit der Übernahme vom Vormittag hat niemand den Workflow geändert (eine Version in der Historie).

**Abgleich danach** (`compare_export.mjs`, `docs/runbooks/n8n-abgleich.md`, 15:52 Uhr, gegen `main` `71d3798`): Code 3 von 3 gleich, 13 Nodes, 12 Verbindungen, 1 Notiz. Einzige Abweichung: die Gruppe „Lesen“ (nicht angefasst). Skript-Ende `1` nur wegen dieser Gruppe. Einstellungen unverändert (`executionOrder` `v1`), `activeVersionId` leer. Keine Ausführung seit 12:00 Uhr (`search_workflow_executions`).

**Pflichtprüfungen:** In GitHub liefen sie für #388 und `main` nicht (Abrechnung des Kontos, siehe #387). Ersatzweise lokal auf `main` `450a081` (enthält #388): `uv run pytest` 2514 passed, `ruff check`, `ruff format --check` und `ruff check --select S` grün. gitleaks und pip-audit/npm audit liefen nicht.

**Betroffene bestehende Leads:** in Airtable `Leads` nur gelesen (2026-12-14, ca. 15:25 Uhr): 3 Leads, deren Feld `Firma` „Samtgemeinde“ oder „Zweckverband“ enthält, alle `Status` new, 2 `eligible`, 1 `needs_review`. Der Abschnitt zu #387 unten nennt für 13:24 Uhr zwei; woher der Unterschied kommt (anderes Feld oder anderer Bestand gezählt), ist nicht geklärt. `lead-core` wertet den Namen im Datensatz `Firmen` aus, nicht das Feld am Lead.

**Folgen beim nächsten Lauf** (braucht ein eigenes „bestätige“): Firmen mit „Samtgemeinde“ oder „Zweckverband“ im Namen bekommen keinen neuen Lead; bestehende Leads solcher Firmen wechseln auf `blocked` (`excluded_oeffentlich`); alle bewerteten Leads bekommen `Regel-Version` `eligibility 2026-12-14.1 / lead-core 2026-12-14.3`.

**Offen:** „Lead-Quellen (Apify)“, „Lead-Quellen (TheirStack)“ und weitere Workflows betten `lead-core` ein und laufen in n8n weiter mit ihrem älteren Stand (#281).

**Rückfall:** in n8n die Version `572643d8-d071-4560-b3f3-8254a5ab632a` wiederherstellen (am 2026-12-14, 15:53 Uhr in `get_workflow_history` vorhanden); sonst Quelltext von `main` `9962d09` übernehmen. Braucht ein „bestätige“.

## Stand in n8n: Leads aus Firmen auf `main` `9962d09` (2026-12-14, #357)

Freigabe von Adel im Chat („bestätige“, danach „Da, prenesi“ auf die Frage nach dem ganzen Stand von `main`). Nur „Leads aus Firmen“ (`sxsIozeOtAoN4TBk`). Nicht aktiviert, nicht veröffentlicht, nicht ausgeführt; nichts in Airtable geschrieben.

| | Vorher | Nachher |
| --- | --- | --- |
| Version in n8n | `9dc56226-d307-4d98-a5b2-fd82276b51f7` (2026-12-10, 21:15 Uhr, #299) | `572643d8-d071-4560-b3f3-8254a5ab632a` (2026-12-14, 12:35 Uhr MEZ), inaktiv, 14 Nodes |
| „Leads berechnen“ | `lead-core` `2026-12-10.9`, 59.451 Zeichen | `lead-core` `2026-12-14.2`, Eligibility `2026-12-11.1`, 81.362 Zeichen, SHA-256 `9888f629a4d0…` |
| „Leads lesen“, Felder | 11 | 16: dazu `Eligibility Gründe`, `Geprüft am`, `Prüfung Entscheidung`, `Prüfung am`, `Prüfung Gründe` (#288) |
| „Lead-Regeln lesen“, Felder | 10 | 11: dazu `Anrufbar Tage nach Abruf` (#215) |

Damit laufen in diesem Workflow jetzt auch: Entscheidung der Prüfung (#288), E-Mail aus dem Anzeigentext (#306), Anzeigen für Ausbildung, Praktikum und Studierende (#320), Frist nach dem Abruf je Lead-Regel (#215) und die Sperre bei mehreren passenden Leads (#357).

**Wie übernommen:** `update_workflow` (n8n-MCP) mit drei Operationen `updateNodeParameters` in einem Aufruf. Vorher in Airtable nur gelesen: Die sechs neuen Felder bestehen (IDs wie in `airtable/schema.json`).

**Abgleich danach** (`compare_export.mjs`, `docs/runbooks/n8n-abgleich.md`): Code 3 von 3 gleich, 13 Nodes, 12 Verbindungen, 1 Notiz. Einzige Abweichung: die Gruppe „Lesen“, die nur in n8n besteht (nicht angefasst, wie am 2026-12-10).

**Nicht geprüft:** Ob der Code in n8n vor der Übernahme Zeichen für Zeichen dem Commit `6291dbd` entsprach; geprüft ist, dass die Version seit der Übernahme vom 2026-12-10 dieselbe war. Kein Probelauf.

**Folgen beim nächsten Lauf** (von Hand, braucht ein eigenes „bestätige“): Firmen mit nur Anzeigen für Ausbildung und Ähnliches bekommen keinen Lead; eine gesperrte Firma mit mehreren passenden Leads bekommt keinen Prüf-Lead; bestehende Leads können `Eligibility Status` und `Regel-Version` wechseln (Abschnitte zu #215, #279, #288, #320 und #357).

**Offen:** „Lead-Quellen (Apify)“, „Lead-Quellen (TheirStack)“ und „Anzeigentext nachtragen“ betten `lead-core` ein und laufen in n8n weiter mit ihrem älteren Stand (#281). `buildLeadRows` läuft nur in „Leads aus Firmen“.

**Rückfall:** in n8n die Version `9dc56226-d307-4d98-a5b2-fd82276b51f7` wiederherstellen, solange n8n sie aufbewahrt; sonst Quelltext von `main` `6291dbd` übernehmen.

## Stand in n8n: Lead-Workflows auf `main` `6291dbd` (2026-12-10, #299)

Freigabe von Adel im Chat („bestätige 1–3“). In n8n nur den Code der Code-Nodes ersetzt und bei Apify ein Feld in „Firmen lesen“ ergänzt. Kein Workflow aktiviert oder ausgeführt, keine Credits verbraucht, nichts in Airtable geschrieben. Vor jeder Änderung geprüft, dass in n8n nichts von Hand geändert war: Der Code in n8n war gleich dem Code eines früheren Commits.

| Workflow | Stand in n8n vorher | Geändert | Version danach | Zeit (Europe/Sarajevo) | Abgleich danach |
| --- | --- | --- | --- | --- | --- |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | Code gleich `defd41c` | Töpfe planen, Läufe vorbereiten, Anzeigen vorbereiten, Anhänge vorbereiten, Budget verteilen, Aufbereiten | `18fa6acc-066f-4832-a232-2d078fe47e48`, inaktiv | 21:11 | Code aller 9 Code-Nodes gleich; abweichend nur die bekannte Notiz |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | Code gleich `7df0349` | Leads berechnen | `9dc56226-d307-4d98-a5b2-fd82276b51f7`, inaktiv | 21:15 | Code aller 3 Code-Nodes gleich; abweichend nur die Gruppe „Lesen“, die nur in n8n besteht (nicht angefasst) |
| Lead-Quellen (Apify) `XTKudoj6KRgFuq69` | Code gleich `c6690a5` (Stand vom 2026-12-09; damit kommen auch #275 und #279 nach n8n) | Aufbereiten, Läufe vorbereiten, Anzeigen vorbereiten; „Firmen lesen“ liest jetzt auch `Ausschlüsse` | `140538c7-8a66-44e4-bb5f-dd7aaa035fb7`, inaktiv | 21:20 | Code aller 5 Code-Nodes gleich, Felder von „Firmen lesen“ gleich; abweichend nur Parameter mit Standardwert, die n8n nicht speichert, und die Gruppe „Abruf“ (wie vorher) |

`lead-core` ist in allen drei Workflows jetzt `2026-12-10.9`. „Anzeigentext nachtragen“ (`voEnN7tYhwFYoCVs`) ist archiviert und nicht übernommen.

## Grundbestand geladen: Stand in n8n und Ergebnis (2026-12-10, #256)

Freigabe des Owners im Chat, 15:01 Uhr („bestätige alle Punkte, keiner soll warten wenn es keine Blocker gibt“, Tippfehler berichtigt). Übersicht je Topf, Feldvergleich und Auffälligkeiten stehen im Ticket #256 (Kommentar von 16:43 Uhr). Keine Firmennamen, Personen oder Nummern.

**Workflows in n8n**

| Workflow | Stand | Wie geprüft |
| --- | --- | --- |
| Lead-Quellen (TheirStack) `sfjTkghxLsk9h4iP` | `main` `690cd53`, Version `9c5c8447-025e-46b3-b2b9-c6e9c44be58a`, inaktiv, Schalter `NUR_ZAEHLEN = true` | nach dem Schreiblauf: Code aller 10 Code-Nodes Zeichen für Zeichen gleich dem Quelltext, Credentials nachgelesen |
| Leads aus Firmen `sxsIozeOtAoN4TBk` | seit 15:37 Uhr `main` (`lead-core` `2026-12-10.7`, Eligibility `2026-12-10.3`, vorher `2026-12-06.1`), Version `87b736b3-9a55-47d9-b072-0d18120d8ce9`, 14 Nodes, inaktiv | `update_workflow` mit 18 Operationen; Code von „Leads berechnen“ (58.968 Zeichen) Zeichen für Zeichen gleich, Einstellungen, Credentials und Verbindungen nachgelesen. Neu in n8n: „Kampagnen lesen“, „Lead-Regeln lesen“ |
| Löschfrist Leads `uacEgAhxJw4RBGwt` | seit 16:24 Uhr Stand #297 (`690cd53`); `main` ist seit dem Merge von #305 (16:50 Uhr, `b6d3da2`) einen Schritt weiter. Version `e0d34407-e9c8-4f6b-b01b-f3a2164a30bd`, 13 Nodes, inaktiv, kein Lauf seitdem, `loeschung_aktiv` unverändert `false` | `update_workflow` in einem Aufruf (24 Operationen); Aufbau, Einstellungen der Nodes, Credentials und Verbindungen nachgelesen. Der Code von „Plan deletion“ ist durch Lesen verglichen, nicht über eine Prüfsumme |

„Lead-Quellen (Apify)“ und „Anzeigentext nachtragen“ sind nicht angefasst und laufen mit dem älteren `lead-core`. Überholt: seit 21:20 Uhr ist Apify auf `main` `6291dbd` (siehe „Stand in n8n: Lead-Workflows auf `main` `6291dbd`“).

**Löschfrist: der Abschnitt darunter ist an einer Stelle überholt.** Dort steht noch, der Workflow laufe in n8n ohne die Erweiterung aus #297; seit 16:24 Uhr hat er sie. Zur selben Zeit hat der Owner in einer anderen Sitzung entschieden, dass der Lauf den Inhalt von `TheirStack Datensatz` und `Hiring-Team (TheirStack)` nicht nach n8n holen soll (#257, Kommentar von 16:26 Uhr; PR #305, gemergt um 16:50 Uhr, Abschnitt „Nachzug“). In n8n steht weiter die Fassung aus #297, die diesen Inhalt lesen würde (in n8n gelesen zwischen 17:26 und 17:27 Uhr: Version unverändert, zuletzt geändert 16:24 Uhr). **Deshalb kein Probelauf von „Löschfrist Leads“, bevor #305 in n8n übernommen ist.** Der Workflow ist inaktiv und seit der Übernahme nicht gelaufen. Die erste Tabelle unter „Stand in n8n: Abgleich mit dem Quelltext“ (#283) zeigt für „Löschfrist Leads“ den Stand vor 16:24 Uhr; der zweite Abgleich (21:16 Uhr) belegt die Fassung aus #297 in n8n. „Leads aus Firmen“ ist dort nicht verglichen; dafür gilt dieser Abschnitt. Stand der Daten (16:42 Uhr): 260 Anzeigen tragen einen Datensatz, 117 hängen an einem Lead, 143 nicht; die 143 erfasst die Regel nicht (#153).

**Schreiblauf** (Ausführung `154748`, 16:25:14 bis 16:33:23 Uhr, Erfolg, Lauf-Kennung `ts-20261210-162514`)

- Schalter um 16:25 Uhr auf `false`, um 16:25:21 Uhr zurück auf `true` (der laufende Lauf behält seinen Stand).
- Guthaben vorher 264, nachher 0 (bei TheirStack gelesen). 4 Credits für die Zählungen, 260 für 260 Anzeigen in 13 Abrufen.
- In Airtable: 9 Quell-Läufe (alle `succeeded`, `Provider` = `theirstack`; der Auswahlwert entstand beim Schreiben), 260 Stellenanzeigen mit `Quell-ID` `ts-…`, 260 Anhänge, 186 neue Firmen, eine Zeile im `Fehler-Log` (Stufe `info`).
- Gelesen: Kampagne 1 Indeed 44, StepStone 3, stellenanzeigen.de 0; Kampagne 2 Indeed 106 (60 bis 90 Tage) und 107 (91 bis 180 Tage), sonst 0. 254 Anzeigen gültig; 3 ohne Firmen-Schlüssel, 3 `source_not_permitted`.
- **Sammelportal:** Die drei StepStone-Anzeigen hat TheirStack bei einem Sammelportal gefunden (`source_url`), die Anzeige liegt bei StepStone (`url`). Der Filter `url_domain_or` trifft beide Felder, `mapTheirStackItem` liest das Portal nur aus `source_url`. Die Anzeigen sind mit Quelle `stepstone` und dem Fehler gespeichert. Ob solche Anzeigen gelten sollen, entscheidet Denis.
- **Reihenfolge:** TheirStack liefert die neuesten zuerst. Gelesen sind nur Anzeigen von 0 bis 2, 60 bis 62 und 91 bis 92 Tagen.
- **Grenzen laut Antwort-Headern von TheirStack (kostenloser Tarif, 2026-12-10):** Suche 4 je Sekunde, 10 je Minute, 50 je Stunde, 400 je Tag; Zählen 60 je Minute; Guthaben 20 je Sekunde, 120 je Minute.

**„Leads aus Firmen“** (Ausführung `154789`, 16:37:41 bis 16:39:28 Uhr, Erfolg)

- 117 Leads neu, 55 bestehende neu bewertet (nur Felder der Lead-Bewertung).
- Neue Leads, in Airtable nachgelesen: alle `Wählbar = aus`, Status `new`, Quelle Indeed, je eine Anzeige; 99 `eligible`, 18 `needs_review` (16 `size_in_ad_text_above_max`, 2 `large_legal_form_unknown_size`). Keine Kampagne (#215).
- 69 Firmen ohne Lead: 68 mit Ausschluss (`zu_viele_anzeigen` 53, `oeffentlich` 17, `rechtsnah` 1), 1 ohne Telefon.
- Bestehende Leads danach: 41 `eligible`, 14 `needs_review`. Der Stand davor ist nicht verglichen.

**Was der Import aus dem Datensatz nicht übernimmt** (steht nur in der Datei im Anhang; Zahlen über alle 260): E-Mail-Adresse im Anzeigentext (160, `Kontakt E-Mail` ist bei allen leer), `url`/`final_url` der Karriereseite (260/254), `employment_statuses` (218; 41 als Ausbildung markiert), `num_jobs_last_30_days` als Zahl (260), Branche (105), Bundesland und Koordinaten (257/260). Leer geliefert: `hiring_team`, Gehalt, `date_reposted`, `closed_at`.

## Quelltext weiter als n8n: Löschfrist erfasst die TheirStack-Felder (2026-12-10, #257)

**Nur Quelltext. In n8n läuft „Löschfrist Leads“ (`uacEgAhxJw4RBGwt`, inaktiv) ohne diese Erweiterung; in Airtable ist nichts geändert.**

- Neu „Find ads“: fragt Airtable, welche Anzeigen von TheirStack (`Quell-ID` beginnt mit `ts-`) `TheirStack Datensatz` oder `Hiring-Team (TheirStack)` gefüllt haben, und holt von ihnen nur `id` und `Leads`. Den Inhalt der zwei Felder liest der Lauf nicht (Nachzug vom 2026-12-10, siehe unten).
- „Plan deletion“: Wird ein Lead geleert, werden an jeder Anzeige, die über `Stellenanzeigen.Leads` an ihm hängt und eines der zwei Felder gefüllt hat, beide Felder geleert. Die Firma bleibt. Hängt an der Anzeige ein weiterer Lead, der in diesem Lauf nicht geleert wird (Kunde, reserviert, Frist läuft noch), bleibt die Anzeige; der Lauf zählt sie als „zurückgehalten“.
- Reihenfolge: zuerst „Clear ad data“, dann „Clear personal data“. Scheitert das Leeren der Anzeige, stoppt der Lauf und der Lead bleibt fällig.
- Ein DNC-Lead, der sonst schon geleert ist, wird wieder fällig, wenn dadurch eine seiner Anzeigen geleert werden kann. Bleibt die Anzeige ohnehin (weiterer Lead daran), zählt er nicht mit. Seit dem 2026-12-14 (unten, „Rest“) gibt er die Anzeige nur noch frei und wird selbst nicht mehr gezählt oder beschrieben.
- Die Zeile im `Fehler-Log` nennt zusätzlich die Anzeigen mit TheirStack-Daten in vier Gruppen: fällig (im scharfen Lauf „zu leeren“), zurückgehalten (ein Lead daran wird geleert, ein anderer nicht), wartend (kein Lead daran ist fällig oder steht im Lauf), ohne Lead. Der Probelauf zählt also mit. Die Zeile entsteht vor dem Leeren, wie schon bei den Leads: Scheitert ein Update, steht der Fehler in der Ausführung, nicht in dieser Zeile.

**Was die Regel nicht erfasst**

- **Anzeigen ohne Lead.** „Leads aus Firmen“ legt für gesperrte Firmen keinen Lead an und verknüpft je Lead nur eine Anzeige. Die übrigen Anzeigen behalten Datensatz und Hiring-Team, bis es Fristen je Anzeige gibt (#153). Der Lauf zählt sie jede Nacht („ohne Lead“).
- Anzeigen, die an einem Kunden hängen: „Find leads“ liest nur Leads ohne Zahlung. Eine solche Anzeige bleibt (Entscheidung des Owners vom 2026-12-10, 16:24 Uhr, Punkt 2); der Lauf zählt sie als „wartend“ oder „zurückgehalten“. Bis zum 2026-12-14 galt das auch für eine Anzeige an einem schon geleerten Lead; das ist behoben (unten, „Rest“).
- Eine Regel, die den Anzeigentext leert, gibt es weiterhin nicht (#153).

### Nachzug: Der Lauf liest den Inhalt der zwei Felder nicht (Entscheidung des Owners vom 2026-12-10, 16:24 Uhr)

Bis zum Nachzug holte „Find ads“ jede Nacht von allen TheirStack-Anzeigen `TheirStack Datensatz` und `Hiring-Team (TheirStack)`. Namen und LinkedIn-Adressen standen damit in den Ausführungsdaten von n8n. Jetzt:

- „Find ads“ fordert nur noch `Leads` an (Feldliste `['Leads']`). Airtable liefert dazu die `id` der Anzeige.
- Welche Anzeigen gefüllt sind, entscheidet Airtable über `filterByFormula`:
  `AND(LEFT({Quell-ID}, 3) = 'ts-', IF(ISERROR(G), TRUE(), G))` mit
  `G = OR({TheirStack Datensatz}, {Hiring-Team (TheirStack)} != '', LEN({TheirStack Datensatz} & {Hiring-Team (TheirStack)}) > 0)`.
- „Plan deletion“ behandelt jede Anzeige aus „Find ads“ als gefüllt und liest nur `id` und `Leads`. Geschrieben wird wie bisher: leere Liste und leerer Text.
- Sonst ist nichts geändert: Schalter, Probelauf, Frist, Kundenschutz, Reservierung, DNC-Regel, Reihenfolge und die Regel „Anzeige bleibt, solange einer ihrer Leads nicht geleert wird“.

**Belege (gelesen am 2026-12-10) und Annahmen**

| Teil der Formel | Beleg | Stand |
| --- | --- | --- |
| Airtable liefert nur die genannten Felder | Web-API „List records“, Parameter `fields` | belegt |
| Ein Datensatz zählt, wenn das Ergebnis nicht `0`, `false`, `""`, `NaN`, `[]` oder `#Error!` ist | Web-API „List records“, Parameter `filterByFormula` | belegt |
| `OR({Feld 1}, {Feld 2})` ist wahr, wenn ein Feldwert wahr ist | Formelreferenz, `OR()` | belegt; was bei einem Anhang als „wahr“ gilt, steht dort nicht |
| `{Hiring-Team (TheirStack)} != ''` | Formelreferenz, `!=` („Is not equal to“). Dieselbe Prüfung an Textfeldern nutzt „Find leads“ in diesem Workflow seit #154 (`{Ansprechpartner}!=''`) | Operator belegt; dass ein leeres Textfeld gleich `''` ist, steht in der Formelreferenz nicht ausdrücklich |
| `LEN(...)`, `&`, `ISERROR(...)`, `IF(...)`, `TRUE()` | Formelreferenz | belegt |
| Ein Anhang-Feld als Text in einer Formel | Airtable-Hilfe „Attachment URL behavior“ wendet `LEFT()` und `FIND()` auf ein Anhang-Feld an | belegt, dass es geht; das Format des Texts ist nicht beschrieben |
| **Annahme 1:** Ein gefülltes Anhang-Feld gilt in `OR()` als wahr, ein leeres nicht | nur Airtable-Community (zwei Beiträge mit angenommener Antwort, keine von Airtable selbst) | nicht in der offiziellen Doku |
| **Annahme 2:** `{Anhang} & {Text}` ergibt bei gefülltem Anhang einen Text mit Länge über 0, bei zwei leeren Feldern Länge 0 | abgeleitet aus `&`, `LEN()` und dem Beispiel der Airtable-Hilfe | nicht ausdrücklich belegt |
| **Annahme 3:** `IF(ISERROR(G), TRUE(), G)` liefert „wahr“, wenn `G` einen Fehler ergibt | `ISERROR()` und `IF()` sind einzeln beschrieben, die Kombination nicht | nicht ausdrücklich belegt |

Ein Vergleich des Anhang-Felds mit `''` oder `BLANK()` steht bewusst nicht in der Formel: Laut zwei Beiträgen in der Airtable-Community liefert er bei Anhängen nicht das Erwartete.

**Was bei einem Irrtum passiert**

- Für den Anhang gibt es zwei Signale (Wert und Textlänge), für das Hiring-Team ebenfalls (ungleich leer und Textlänge). Eine gefüllte Anzeige fehlt nur, wenn beide Signale ihres Felds falsch „leer“ melden. Bei einer Anzeige, die nur den Anhang trägt, hieße das: Annahme 1 und Annahme 2 sind beide falsch. Dann würde der Lead geleert und der Anhang bliebe, ohne Zählung. Das schließt nur eine Probe mit einem Testdatensatz aus (unten).
- Meldet ein Signal falsch „gefüllt“, steht eine leere Anzeige in der Zählung und wird beim Leeren ihres Leads noch einmal mit leeren Werten beschrieben. Ein schon geleerter DNC-Lead daran würde jede Nacht wieder fällig. Beides ist im Fehler-Log sichtbar und löscht nichts Zusätzliches.
- Kann Airtable `G` für eine Anzeige nicht auswerten, zählt sie als gefüllt (Annahme 3). Ohne diese Klammer ließe Airtable sie still weg.
- Lehnt Airtable die Formel ganz ab, scheitert „Find ads“. Der Lauf stoppt vor „Plan deletion“: keine Zeile im Fehler-Log, nichts geleert. Zu sehen ist das an der fehlgeschlagenen Ausführung und an der fehlenden Zeile.

**Zählung im Fehler-Log**

Die vier Zahlen (fällig bzw. zu leeren, zurückgehalten, wartend, ohne Lead) bedeuten dasselbe wie vorher, mit einer Verschiebung: „Anzeige mit TheirStack-Daten“ heißt jetzt „laut Filter in Airtable gefüllt“, vorher „in n8n nachgesehen“. Unterschied im Ergebnis: Ein Hiring-Team, das nur aus Leerzeichen oder Zeilenumbrüchen besteht, zählte vorher als leer und zählt jetzt als gefüllt. Der Import schreibt laut Quelltext keinen solchen Wert (`hiringTeamText` in `lead-core.js` lässt leere Zeilen weg, geschrieben wird nur ein nicht leerer Text).

**Was weiter in den Ausführungsdaten von n8n steht (nicht geändert, abgeleitet aus Doku und Quelltext des Airtable-Nodes, nicht an einem Lauf geprüft)**

- „Find leads“ liest seit #154 jede Nacht `Ansprechpartner`, `Rolle`, `E-Mail`, `Telefon`, `Notizen Team` und `Rechnungsempfänger` aller Leads ohne Zahlung, die noch Personendaten tragen.
- „Clear ad data“ und „Clear personal data“ geben aus, was Airtable auf das Update antwortet. Der Airtable-Node kennt keine Option, die Antwort einzuschränken. Hat das Token Leserechte, ist das der Datensatz nach dem Schreiben mit allen gefüllten Feldern. Bei der Anzeige sind das auch `Kontakt Name`, `Kontakt Telefon`, `Kontakt E-Mail` und `Anzeigentext`. Die zwei geleerten Felder sind nicht mehr dabei, sofern Airtable leere Felder auch in dieser Antwort weglässt (für „List records“ belegt, für „Update record“ nicht).
- Wird ein Lead geleert, dessen Anzeige zurückgehalten wird, zeigt seine Antwort die Nachschlagefelder `TheirStack Datensatz (Anzeige)` und `Hiring-Team (Anzeige)` mit dem Inhalt der Anzeige. Auf diesem Weg kommt das Hiring-Team in diesem einen Fall weiter nach n8n.
- Wie lange n8n Ausführungsdaten aufbewahrt, ist nicht geprüft.

Mögliche Abhilfen, nicht gebaut, Entscheidung des Owners: für diesen Workflow in n8n „Save successful production executions“ abschalten (dann fehlt der Verlauf erfolgreicher Läufe; die Zeile im Fehler-Log bleibt); ein eigenes Airtable-Token nur mit Schreibrecht für die zwei Update-Nodes (laut Airtable-Doku enthält die Antwort dann nur die geschriebenen Felder); „Find leads“ wie „Find ads“ umbauen.

**Nicht geprüft:** Die Formel ist nie gegen Airtable gelaufen (kein Lesen in Airtable in diesem Schritt). Ob der Airtable-Node ein Anhangfeld mit einer leeren Liste leert (kein Schreiblauf; laut Airtable-API leert eine leere Liste das Feld). Gegen n8n validiert ist der Aufbau mit 13 Nodes aus #297, mit verkürztem Code in „Plan deletion“; der Nachzug ändert weder Nodes noch Verbindungen und ist nicht erneut validiert.

**Schritte, jeder mit eigenem „bestätige“:** Workflow in n8n auf diesen Stand bringen und mit `main` vergleichen; Probelauf lesen. Vor dem Einschalten mit einer fiktiven Testanzeige (`Quell-ID` `ts-…`, `Testdaten`) prüfen: nur Anhang gefüllt → der Probelauf zählt sie; nur Hiring-Team gefüllt → zählt sie; beide leer → zählt sie nicht; und in der Ausführung von „Find ads“ stehen nur `id` und `Leads`. Das Einschalten (`loeschung_aktiv = true`) ist Löschen von Daten und bleibt eine eigene Freigabe.

### Rest: Ein früher geleerter Lead hält die Anzeige nicht mehr fest (2026-12-14, #257)

**Nur Quelltext. Diese Änderung ist in n8n nicht übernommen.**

**Stand in n8n seit dem 2026-12-14, 11:54 Uhr (Europe/Sarajevo), „bestätige“ von Adel im Chat für die Übernahme:** „Löschfrist Leads“ (`uacEgAhxJw4RBGwt`) steht auf `main` `c562f10`, also mit #305 und #288 und ohne diese Änderung (PR #379 war nicht gemergt). Version `373f85b7-ea15-415e-9940-eaef14465ba3` („Stand main c562f10 (#305, #288)“), 13 Nodes, inaktiv, kein Lauf. Vorher: `e0d34407-e9c8-4f6b-b01b-f3a2164a30bd` (Stand #297); das ist auch der Rollback.

- Geändert mit `update_workflow` in einem Aufruf (9 Operationen): „Find leads“ (Filter und Feldliste mit `Prüfung Notiz`), „Plan deletion“ (Code), „Find ads“ (entfernt und mit gleicher ID neu angelegt, weil sich der Hinweis am Node nicht anders setzen lässt: Formel, Feldliste `['Leads']`, Hinweis; Credential „StepSales Airtable“ wie vorher), zwei Verbindungen, Gruppe „Löschfrist“.
- Verglichen nach `docs/runbooks/n8n-abgleich.md` mit `compare_export.mjs` gegen `loeschfrist.ts` von `c562f10`: **Ergebnis gleich.** Code 3 von 3 gleich („Plan deletion“ 5792 Zeichen, SHA-256 `c8bcdba33f63…`), 12 Nodes, 12 Verbindungen, Notiz und Gruppe gleich. Einstellungen unverändert: Europe/Berlin, kein Error-Workflow, `activeVersionId` leer.
- Schwäche des Belegs: Die Antwort von `get_workflow_details` kam als Text und wurde von Hand in eine Datei außerhalb des Repos übertragen (ohne IDs und Positionen); der Quelltext war vorher gelesen.
- Nicht getan: kein Lauf, nichts in Airtable, nicht veröffentlicht.

Der Fehler: „Find leads“ holte nur Leads, die noch Personendaten tragen. Ein Lead, den ein früherer Lauf geleert hatte, stand danach nicht mehr im Lauf. „Plan deletion“ konnte ihn nicht von einem Kunden unterscheiden und hielt die Anzeige zurück. Beispiel: Zwei Leads an einer Anzeige, die Frist des ersten läuft im März ab, die des zweiten im Mai. Im März bleibt die Anzeige zu Recht (der zweite Lead ist nicht fällig). Im Mai wäre sie wieder geblieben, und in jeder Nacht danach. Dasselbe galt für eine Anzeige, die ihre Felder erst nach dem Leeren ihres Leads bekommt, etwa wenn TheirStack ein `job.new` für eine gespeicherte Anzeige noch einmal zustellt („TheirStack-Import“ lädt den Datensatz hoch, wenn an der Anzeige keiner hängt).

Geändert:

- „Find leads“: Filter `COUNTA({Zahlungen})=0`, ohne die Bedingung auf Personendaten. Zusätzlich kommen damit die Leads, deren Personendaten leer sind. Die Feldliste hat drei Felder mehr: `Rechnung Straße`, `Rechnung PLZ`, `Rechnung Ort`.
- „Plan deletion“: Ein Lead ohne Personendaten gilt als schon geleert (bei DNC darf die Nummer noch stehen, wie bisher). Die Rechnungsanschrift zählt als Personendaten: Ein Lead, an dem nur noch Straße, PLZ oder Ort der Rechnung steht, ist fällig (Befund von Graphify in PR #379; vorher fand „Find leads“ einen solchen Lead gar nicht).
- Ein schon geleerter Lead wird nicht gezählt und nicht beschrieben. Ist seine Frist abgelaufen, gibt er aber seine Anzeige frei. Das gilt jetzt auch für den geleerten DNC-Lead: Seit #297 stand er in diesem Fall noch einmal in der Zählung „Personendaten geleert“ und wurde mit leeren Werten überschrieben, obwohl an ihm nichts mehr zu leeren war (Befund von Graphify in PR #379).
- „Deletion active?“ lässt den Lauf weiter, wenn `loeschung_aktiv` gesetzt ist und es fällige Leads **oder** zu leerende Anzeigen gibt. Vorher nur bei fälligen Leads; die Anzeige eines schon geleerten Leads wäre sonst nie geleert worden.
- Regel für die Anzeige jetzt: Sie wird geleert, wenn jeder Lead daran in diesem Lauf geleert wird oder schon geleert ist und seine Frist abgelaufen ist.

Nicht geändert: Kunden und laufende Abschlüsse (Status `verbally_closed` bis `fulfilled`, oder mit Zahlung) und reservierte Leads halten die Anzeige weiter fest. Ein Lead ohne Personendaten, dessen Frist noch läuft, ebenfalls. Schalter, Probelauf, Frist, Reihenfolge und Text der Zeile im Fehler-Log sind gleich.

Folgen: Der Lauf liest etwas mehr Datensätze (die geleerten Leads; ihre Personenfelder sind leer). Die Zahl „Übersprungen (Kunde/reserviert)“ zählt jetzt auch Leads in einem Abschluss-Status, die keine Personendaten tragen. Die Rechnungsanschrift der Leads ohne Zahlung steht damit ebenfalls in den Ausführungsdaten von n8n.

Tests: `agent/tests/test_n8n_loeschfrist.py`, Abschnitt „Rest“. Gegen den Quelltext davor schlagen vier fehl. Dazu prüft die Datei jetzt, dass jedes Feld, das „Lead-Quellen (TheirStack)“ und „TheirStack-Import“ in `Stellenanzeigen` schreiben, einer Löschregel zugeordnet ist (hier geleert, #153, oder kein Personenbezug), und dass `docs/technik/02-datenmodell.md` jeden Ort nennt.

**Nicht geprüft:** kein Lauf in n8n, nichts in Airtable gelesen oder geschrieben. Die offenen Proben aus dem Abschnitt darüber gelten weiter (Formel von „Find ads“; ob eine leere Liste den Anhang leert).

### Probelauf mit fiktiven Testanzeigen (2026-12-15, #257)

Freigabe: Denis im Sprachanruf, 2026-12-15, 01:19 Uhr („ja, mach das“ / „beides“ auf die Frage nach dem Probelauf für #257).

**Vorher geprüft:** `Config.loeschung_aktiv` = `false` (in Airtable gelesen, direkt vor dem Lauf noch einmal). Workflow `uacEgAhxJw4RBGwt` inaktiv, Version `84958b26-8fbb-4f40-b33c-25755ae3c35e`; das ist die Version, die beim Abgleich vom 2026-12-14 dem Quelltext von `767a018` entsprach; `src/loeschfrist.ts` ist seitdem auf `main` unverändert.

**Testdaten:** drei Anzeigen in `Stellenanzeigen`, alle `Testdaten` = an, ohne Lead, ohne echte Daten (Anhang ist die öffentliche Datei `.mcp.json` aus diesem Repo):

| Anzeige | `Quell-ID` | `TheirStack Datensatz` | `Hiring-Team (TheirStack)` | erwartet | Ergebnis |
| --- | --- | --- | --- | --- | --- |
| A | `ts-TEST-257-A` | gefüllt | leer | gezählt | in „Find ads“, gezählt |
| B | `ts-TEST-257-B` | leer | „TEST Person – TEST Rolle (fiktiv)“ | gezählt | in „Find ads“, gezählt |
| C | `ts-TEST-257-C` | leer | leer | nicht gezählt | nicht in „Find ads“ |

**Lauf:** manuell über den Auslöser „Nightly 03:15“, Ausführung `175534`, 2026-12-15, 01:22:28 bis 01:22:31 Uhr (Europe/Sarajevo), Erfolg. „Find ads“ lieferte 262 Anzeigen, je nur `id` und `Leads` (dazu die Metadaten `createdTime`), keinen Inhalt der zwei Felder. „Plan deletion“: 0 fällige Leads, 0 Anzeigen fällig, 0 zurückgehalten, 117 wartend, 145 ohne Lead (darunter A und B). „Deletion active?“ ging in den Zweig „nein“; „Clear ad data“ und „Clear personal data“ liefen nicht. Fehler-Log-Zeile `recY1dsx61CgZmFNr` („Löschfrist Leads · 2026-12-15“, `info`) geschrieben; ihre Zahl „ohne Lead: 145“ enthält die zwei Testanzeigen.

**Danach:** die drei Testanzeigen gelöscht und nachgelesen (keine Zeile mit `TEST-257` mehr). Workflow weiter inaktiv, `loeschung_aktiv` weiter `false`.

**Damit belegt:** Die Formel von „Find ads“ läuft gegen Airtable; der Probelauf zählt Anzeigen mit nur Anhang oder nur Hiring-Team und lässt Anzeigen ohne beides weg (Kriterium 2 von #257). Kriterium 1 (fiktiver Lead: nach der Frist sind Anhang und Hiring-Team leer, Firma bleibt) ist durch `agent/tests/test_n8n_loeschfrist.py` belegt.

**Weiter nicht geprüft:** ob eine leere Liste den Anhang in Airtable wirklich leert. Das zeigt erst ein scharfer Lauf (`loeschung_aktiv = true`), und der ist Löschen von Daten mit eigener Freigabe.

### Probelauf mit Frist 6 Monate (2026-12-17, #466)

Entscheidung Denis vom 2026-12-16 (Kommentar in #466): Frist 6 Monate ab letztem Kontakt. Freigabe für die zwei Schritte hier: Adel im Chat, 2026-12-17, je ein „bestätige“. Uhrzeiten in Europe/Sarajevo.

**Vorher gelesen:** `loeschfrist_nicht_kunde_monate` = `60`, `loeschfrist_nicht_kunde_ab` = `letzter_kontakt`, `loeschung_aktiv` = `false`. Workflow `uacEgAhxJw4RBGwt` inaktiv, Version `84958b26-8fbb-4f40-b33c-25755ae3c35e`; `src/loeschfrist.ts` ist seit `a65be96` unverändert. `Leads` hat 176 Zeilen, die älteste vom 2026-11-25; erwartet waren deshalb 0 fällige Leads (Grenze 2026-06-17).

**Schritt 1, Airtable (etwa 10:39 Uhr):** `Config.loeschfrist_nicht_kunde_monate` von `60` auf `6` gesetzt (Zeile `recGtYK9wLltMgE8G`), danach alle drei Schlüssel gelesen: `6`, `letzter_kontakt`, `false`. Rückweg: Wert wieder auf `60`.

**Schritt 2, Lauf:** manuell über den Auslöser „Nightly 03:15“, Ausführung `186887`, 10:40:13 bis 10:40:17 Uhr, Erfolg. Direkt davor `loeschung_aktiv` noch einmal gelesen: `false`. „Plan deletion“: `active` false, Frist 6 Monate ab letztem Kontakt, **0 fällige Leads** (0 Test), 0 übersprungen, Anzeigen mit TheirStack-Daten: 0 fällig, 0 zurückgehalten, 117 wartend, 143 ohne Lead. Letzter Node „Deletion active?“; „Clear ad data“ und „Clear personal data“ liefen nicht. Fehler-Log-Zeile `recXototpfv7f3n80` („Löschfrist Leads · 2026-12-17“, `info`) geschrieben.

**Danach gelesen:** Workflow inaktiv, keine aktive Version, Version unverändert.

**Damit belegt:** Der Lauf liest die Frist 6 aus `Config` und rechnet damit; im heutigen Bestand wird nichts fällig.

**Nicht geprüft und weiter offen:** Von den Ausführungsdaten hat Claude nur „Plan deletion“ und „Log run“ gelesen. Kein Lauf mit `loeschung_aktiv = true`; ob Airtable die Felder dann wirklich leert, zeigt erst ein scharfer Lauf. Einschalten und Aktivieren (von Denis am 2026-12-16 entschieden) sind nicht ausgeführt und brauchen je ein eigenes „bestätige“. Bei Denis offen laut #466: die DNC-Ausnahme und ein Schutz für Leads mit Rückruf oder Termin; „Plan deletion“ liest `Rückruf am` und `Nächster Versuch` nicht.

## Vorschlag umsetzen: Quelltext und Stand in n8n (2026-12-10, #205)

**In n8n angelegt und inaktiv; nicht veröffentlicht. Ein Probelauf von Hand am 2026-12-10 (Ausführung 155587), sonst nie ausgeführt.** Die drei `Config`-Schlüssel stehen in Airtable, der Schalter auf `false`.

**Seit dem 2026-12-15 auf dem Stand von `main` `11740af`:** Der Vermerk vor dem Schreiben der Regel ist in n8n übernommen. Seit der Übernahme nicht ausgeführt; der Probelauf vom 2026-12-10 lief mit der Fassung davor.

**Übernahme am 2026-12-15 (Freigabe Adel im Chat, etwa 12:00 Uhr, Europe/Sarajevo):**

- Mit `update_workflow` in einem Schritt (12 Operationen, 12:05 Uhr): „Plan changes“ ersetzt, `Umgesetzt am` in die Feldliste von „Find open proposals“, drei Nodes neu („Split pre-marks“, „Mark proposals before write“ mit Credential „StepSales Airtable“, „Rule updates after mark“), „Verify rules unchanged“ mit der neuen Notiz neu angelegt (Code unverändert), fünf Verbindungen gesetzt. Die Parameter kamen aus dem ausgewerteten Quelltext, nicht von Hand.
- Version in n8n: `2a79f75b-22ba-4b15-907c-4b93e17fb2d2`. Rückweg: Version `57b1ae1b-0b8b-47cf-bad4-f977c9b7dc83` wiederherstellen.
- Danach gelesen: inaktiv, keine aktive Version, 21 Nodes mit der Notiz, Zeitzone Europe/Berlin, kein Error-Workflow, alle neun Airtable-Nodes auf „StepSales Airtable“.
- Vergleich um 12:07 Uhr mit `scripts/compare_export.mjs` gegen `main` `11740af`: **gleich** (Code 7 von 7, 20 Nodes, 21 Verbindungen, 1 Notiz, keine Gruppen). Die Antwort von `get_workflow_details` wurde von einem Skript unverändert aus dem Sitzungsprotokoll in eine Datei außerhalb des Repos geschrieben, nicht von Hand übertragen. Dieselbe Sitzung hat die Änderung geschrieben und verglichen.
- Nicht geprüft: ein Lauf mit der neuen Fassung. Kein Lauf gestartet, nichts in Airtable geschrieben, `suchbegriffe_automatik_aktiv` nicht neu gelesen.

**Anlegen in n8n (2026-12-10, „bestätige“ des Owners im Chat um 20:24 Uhr, Europe/Sarajevo; #205 Schritt 4):**

- Angelegt um 20:28 Uhr als `jfw9JJvg2hwUOhOq` aus `main` `1e6c365` (Quelldatei zuletzt geändert in `334c7f8`), im persönlichen Projekt von Denis, ohne Ordner. Version in n8n: `57b1ae1b-0b8b-47cf-bad4-f977c9b7dc83`.
- n8n hatte allen acht Airtable-Nodes automatisch „Airtable – Lina Outbound“ zugewiesen. Umgestellt auf „StepSales Airtable“ (`4mKooIbYfKHIPPlE`), dabei die Zeitzone auf Europe/Berlin gesetzt. Kein Error-Workflow (Grund unter „Grenzen“). Keine Gruppen.
- Airtable, 20:27 Uhr: `suchbegriffe_automatik_aktiv` = `false`, `suchbegriffe_max_aenderungen_monat` = `8`, `suchbegriffe_max_je_regel` = `50`. Danach gelesen: `Config` hat 61 Einträge.
- Vergleich um 20:30 Uhr mit `scripts/compare_export.mjs`: **gleich** (Code 5 von 5, 17 Nodes, 18 Verbindungen, 1 Notiz, keine Gruppen). Einschränkung: Die Antwort von `get_workflow_details` kam als Text und wurde von derselben Sitzung in eine Datei übertragen, die auch den Quelltext kennt. Das ist kein unabhängiger Beleg im Sinn von [`docs/runbooks/n8n-abgleich.md`](../../docs/runbooks/n8n-abgleich.md); die nächste tägliche Prüfung wiederholt den Vergleich.
- Vor dem Anlegen mit `validate_workflow` geprüft, diesmal mit dem vollständigen Quelltext: gültig, 18 Nodes.
- **Probelauf um 20:39 Uhr** (Freigabe des Owners im Chat um 20:38 Uhr): ein Testvorschlag „TEST Probelauf“ (aufnehmen, Regel „K1 – letzte 7 Tage“, `angenommen`) in `Suchbegriff-Vorschläge` angelegt, Workflow einmal über „Lauf starten“ gestartet (Ausführung 155587, erfolgreich, 3,4 Sekunden), Testvorschlag danach gelöscht. Ergebnis: „Plan changes“ las den Schalter als `false`, die Grenzen 8 und 50, plante eine Änderung (38 Begriffe plus den Testbegriff) und gab leere Änderungslisten aus; „Update rule terms“ und „Update proposals“ liefen nicht. Der Lauf schrieb eine Zeile ins `Fehler-Log` („Vorschlag umsetzen · Probelauf · 2026-12-10“, Stufe `info`); sie steht dort noch. Die drei Regeln vor und nach dem Lauf gelesen: unverändert, je 38 Begriffe. Gesehen dabei: Der Airtable-Node liefert Datensätze als `{id, createdTime, fields}`, `Verfällt am` als `JJJJ-MM-TT`, `Lead-Regel` als Liste von IDs; so liest es „Plan changes“.

Entscheidung: [ADR-0031](../../docs/adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md). Betrieb: [Runbook](../../docs/runbooks/suchbegriffe-vorschlaege.md).

`src/vorschlag-umsetzen.ts` – „StepSales – Vorschlag umsetzen“, von Hand geschrieben (kein Generator), 18 Nodes und zwei Auslöser.

| Node | Aufgabe |
| --- | --- |
| „Find open proposals“ | Vorschläge mit `angenommen`, `vorgeschlagen` oder `abgelehnt` ohne `Entschieden am`. Kein Treffer: Der Lauf endet hier nach einem Airtable-Aufruf |
| „Load config“, „Find applied proposals“, „Find rules“ | Einstellungen, umgesetzte Vorschläge mit Zeitpunkt (Grenze je Monat), alle Lead-Regeln mit `Regel` und `Suchbegriffe` |
| „Plan changes“ | Entscheidet je Vorschlag und baut die zwei Änderungslisten und die Zeile fürs Fehler-Log |
| „Re-read rules“, „Verify rules unchanged“ | Nur wenn eine Regel geändert werden soll: Regeln direkt vor dem Schreiben noch einmal lesen. Stehen in einer davon nicht mehr die Begriffe, mit denen geplant wurde, endet der Lauf als Fehler, bevor etwas geschrieben ist (kein Vermerk, keine Regel, kein Status) |
| „Split pre-marks“, „Mark proposals before write“, „Rule updates after mark“ | Nach bestandener Prüfung: schreibt `Umgesetzt am` an jeden Vorschlag, der die Regel ändert, direkt bevor die Regel geschrieben wird. Der Status bleibt `angenommen`. Fehlt der Vermerk zu einer Regeländerung, endet der Lauf als Fehler. Der dritte Node gibt danach wieder die Änderungen der Regeln weiter, damit „Update rule terms“ nur Regeln schreibt |
| „Update rule terms“ | Schreibt je Regel nur `Suchbegriffe` |
| „Update proposals“ | `Status`, `Entschieden am`, `Umgesetzt am`, `Notiz`; ohne typecast, damit kein neuer Auswahlwert entsteht |
| „Build log entry“, „Log run“ | Eine Zeile im `Fehler-Log`, nur wenn etwas geschehen ist |

**Was „Plan changes“ je Vorschlag tut** (Regeln 30 bis 33 in [`airtable/schema.md`](../../airtable/schema.md)):

| Fall | Ergebnis |
| --- | --- |
| `angenommen`, `aufnehmen`, Begriff fehlt in der Regel | Begriff als neue letzte Zeile; `umgesetzt`, `Umgesetzt am` |
| `angenommen`, `streichen`, Begriff steht in der Regel | alle Zeilen mit diesem Begriff entfernt (Groß- und Kleinschreibung egal); `umgesetzt`, `Umgesetzt am` |
| Begriff steht schon da (aufnehmen) oder fehlt (streichen), Vorschlag ohne `Umgesetzt am` | Regel bleibt; `umgesetzt` ohne `Umgesetzt am`, Zeile in `Notiz`; zählt nicht für die Grenze je Monat |
| Wie die Zeile darüber, aber der Vorschlag trägt schon `Umgesetzt am` (ein früherer Lauf hat die Regel geschrieben und ist danach abgebrochen) | Regel bleibt; `umgesetzt`, `Umgesetzt am` bleibt, Zeile `[Automatik] Abschluss nachgeholt (…)` in `Notiz`; zählt für die Grenze im Monat des Vermerks |
| Regel ohne eigene Begriffe; letzter Begriff der Regel; Regel voll; Begriff leer, mit Komma oder über 80 Zeichen; `Art` unbekannt; keine, mehrere oder eine unbekannte Regel; aufnehmen und streichen desselben Begriffs im selben Lauf | Regel bleibt; Vorschlag bleibt `angenommen`; einmal eine Zeile `[Automatik] nicht umgesetzt (…)` in `Notiz` und eine Zeile mit Stufe `error` im `Fehler-Log` (der Alert meldet sie) |
| Grenze je Monat erreicht | Vorschlag bleibt `angenommen` und wird im nächsten Monat umgesetzt; einmal eine Zeile `[Automatik] wartet (…)` und eine Meldung |
| `vorgeschlagen`, `Verfällt am` liegt vor heute | `verfallen` |
| `vorgeschlagen`, `Verfällt am` fehlt | bleibt offen; einmal eine Zeile `[Automatik] verfällt nicht (frist_fehlt)` und eine Meldung |
| `abgelehnt` ohne `Entschieden am` | nur `Entschieden am` |

- Die übrigen Zeilen einer Regel bleiben in ihrer Reihenfolge und Schreibweise; nur Leerzeichen am Rand und leere Zeilen fallen beim Schreiben weg.
- Reihenfolge: erst die Prüfung „Verify rules unchanged“, dann der Vermerk „Mark proposals before write“, dann „Update rule terms“, dann „Update proposals“. Scheitert die Prüfung, ist nichts geschrieben. Scheitert das Schreiben der Regel, bleibt der Vorschlag `angenommen` mit Vermerk; der nächste Lauf setzt die Änderung um und den Vermerk neu. Bricht der Lauf nach dem Schreiben der Regel ab, erkennt der nächste Lauf den Vermerk, schließt den Vorschlag ab und zählt die Änderung. (Erste Fassung im PR #326: Vermerk vor der Prüfung. Geändert nach dem Befund der Graphify-Prüfung, weil ein Abbruch an der Prüfung sonst einen Vermerk hinterließ.)
- **Probelauf (Standard):** Ohne `suchbegriffe_automatik_aktiv = true` bleiben beide Änderungslisten leer. Der Lauf schreibt dann höchstens eine Zeile je Tag ins `Fehler-Log` (Stufe `info`), was er tun würde.
- Airtable-Aufrufe: 1 je Lauf ohne offene Vorschläge, sonst 4 Lesezugriffe und die Änderungen, dazu je Lauf, der eine Regel ändert, ein Lesezugriff und der Vermerk (ein Vorschlag, eine Regel: 9 Anfragen). Bei 11 Läufen an Werktagen sind das 242 Lesezugriffe im Monat ohne offene Vorschläge (11 × 22 × 1) und 968, wenn an jedem Arbeitstag Vorschläge warten (11 × 22 × 4); jede Änderung kostet 5 Anfragen mehr. Gezählt in `agent/tests/airtable_calls.py`; in den Summen von [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md) steht der Workflow mit 1.008 (Annahme: täglich warten Vorschläge, dazu 8 Änderungen im Monat; Tabellen C bis G). Schreibzugriffe für Hinweise, verfallene Vorschläge und den Probelauf sind dort nicht eingerechnet.
- Tests: `agent/tests/test_n8n_vorschlag_umsetzen.py` (79 Fälle, nur fiktive Daten): „Plan changes“ in allen Fällen der Tabelle, der Vermerk und das Nachholen, „Verify rules unchanged“, Tabellen-IDs, Feldnamen und Auswahlwerte gegen `airtable/schema.json`, Schreibzugriffe nur auf Regeln, Vorschläge und Fehler-Log.
- Der Aufbau (18 Nodes mit Notiz, Verbindungen, Parameter) wurde am 2026-12-10 mit `validate_workflow` von n8n geprüft, dabei mit verkürztem Code in „Plan changes“ und verkürzter Notiz. Dabei wird nichts angelegt. Das Vergleichsskript des Repos (`scripts/compare_export.mjs --source-only`) las aus dem Quelltext 17 Nodes und 18 Verbindungen, ohne Warnung. Mit dem Vermerk vor dem Schreiben (2026-12-10, 20:48 Uhr): `validate_workflow` mit dem vollständigen Quelltext gültig, 20 Nodes mit Notiz; das Vergleichsskript las 19 Nodes und 20 Verbindungen. Nach dem Umstellen der Reihenfolge (21:49 Uhr): `validate_workflow` gültig, 21 Nodes mit Notiz, dabei wieder mit verkürztem Code in „Plan changes“ und verkürzter Notiz (beide gegenüber der Prüfung von 20:48 Uhr unverändert); das Vergleichsskript liest 20 Nodes und 21 Verbindungen.

**Nicht geprüft**

- Kein Lauf mit dem Schalter auf `true`: ob der Airtable-Node bei „Mark proposals before write“ und „Update proposals“ je Item nur die mitgegebenen Felder schreibt (so nutzt ihn „Löschfrist Leads“ für die Leads), ob Airtable die Zeitpunkte ohne typecast annimmt und ob „Update rule terms“ die Zeilenumbrüche so schreibt, wie „Verify rules unchanged“ sie liest. Der Probelauf vom 2026-12-10 hat nur die Lesewege, „Plan changes“ und „Log run“ gezeigt.
- Der Vermerk vor dem Schreiben ist nur mit Tests geprüft; in n8n steht er noch nicht.
- Ob der Zeitplan in der Zeitzone des Workflows läuft, zeigt sich erst nach dem Veröffentlichen. Die Einstellung Europe/Berlin ist gesetzt.

**Grenzen**

- **Zwei Läufe zugleich oder eine Änderung von Hand während eines Laufs** (Befund der Graphify-Prüfung am PR #309): Jeder Lauf schreibt die ganze Liste einer Regel. „Verify rules unchanged“ liest die Regel deshalb direkt vor dem Schreiben noch einmal und bricht ab, wenn sie sich seit dem Planen geändert hat. Das verkleinert das Zeitfenster von der Dauer des Laufs auf den Moment zwischen dieser Prüfung und dem Schreiben; ganz schließen lässt es sich nicht, weil Airtable kein bedingtes Schreiben kennt. In diesem Rest kann ein Begriff verloren gehen, obwohl sein Vorschlag auf `umgesetzt` steht. Deshalb den Workflow nicht von Hand starten, während ein Lauf läuft.
- **Vermerk ohne Änderung durch den Workflow:** Ein Vermerk bei `angenommen` bleibt nur stehen, wenn ein Lauf zwischen Vermerk und Status abbricht (Fehler von Airtable oder n8n), nicht bei einem Abbruch an der Prüfung. Trägt in dieser Lage jemand den Begriff von Hand in die Regel ein (oder streicht ihn), bevor der nächste Lauf kommt, hält dieser das für seine eigene Änderung: Er schließt den Vorschlag als „Abschluss nachgeholt“ ab und zählt ihn für die Grenze. Der Zähler liegt dann um eins zu hoch, nie zu niedrig. Der Workflow kann nicht erkennen, wer eine Regel geändert hat.
- **Der Vermerk liegt zwischen Prüfung und Schreiben der Regel.** Das Zeitfenster aus dem Punkt oben wird dadurch um einen Schreibzugriff je umgesetztem Vorschlag länger (bei der Grenze von 8 Änderungen im Monat meist ein bis zwei Zugriffe).
- Ein fehlgeschlagener Lauf steht nur in den Ausführungen von n8n. „Fehler-Stopp“ darf hier nicht Error-Workflow sein: Er schaltet `dial_enabled` aus. Der nächste Lauf holt alles nach.
- Wird ein Vorschlag aus demselben Grund ein zweites Mal nicht umgesetzt, gibt es keine zweite Meldung (die Zeile steht schon in `Notiz`).
- Der Abruf über Apify liest die Suchbegriffe bis #217 aus dem Repo; eine umgesetzte Änderung wirkt nur auf Abrufe, die `Lead-Regeln.Suchbegriffe` lesen (TheirStack, #254).

**Schritte, jeder mit eigenem „bestätige“:** ~~die drei `Config`-Schlüssel und den Workflow in n8n anlegen~~ (erledigt 2026-12-10); ~~Probelauf mit einem Testvorschlag lesen~~ (erledigt 2026-12-10, 20:39 Uhr); den Quelltext mit dem Vermerk nach n8n übernehmen; Schreibtest mit einem Testvorschlag und dem Schalter auf `true`; Workflow veröffentlichen. ~~Den Workflow in die Summen von [`docs/runbooks/airtable-api-verbrauch.md`](../../docs/runbooks/airtable-api-verbrauch.md) einrechnen~~ (erledigt 2026-12-10).

## Quelltext weiter als n8n: TheirStack-Adapter in `lead-core` (2026-12-10, #253)

**Nur Quelltext. In n8n, Airtable und TheirStack ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-10.1`, in n8n laufen „Lead-Quellen“, „Leads aus Firmen“ und „Anzeigentext nachtragen“ weiter mit `2026-12-06.1`. Die Übernahme braucht ein eigenes „bestätige“. Einen Workflow, der TheirStack abruft, gibt es noch nicht (#254).

**Nachtrag 2026-12-10:** Der Workflow für TheirStack ist seit 15:20 Uhr in n8n, „Leads aus Firmen“ läuft seit 15:37 Uhr mit `lead-core` `2026-12-10.7` (siehe „Grundbestand geladen“). „Lead-Quellen (Apify)“ und „Anzeigentext nachtragen“ laufen weiter mit dem älteren Stand.

Was neu ist:

- `mapTheirStackItem(datensatz, { allowedSources })` liefert `{ source, item, errors, extra }`. `item` hat die Form, die `normalizePosting` liest; `source` gehört in dessen Kontext.
- **Quelle ist das Portal, nicht TheirStack.** Das Portal wird aus `source_url` abgelesen (laut TheirStack-Doku die Adresse, von der TheirStack die Anzeige gelesen hat), ersatzweise aus `url`. Bekannt sind Indeed, StepStone und stellenanzeigen.de. Ein anderer Fundort lässt `source` leer, `normalizePosting` meldet dann `source_not_permitted`.
- Fehler aus dem Adapter: `linkedin_excluded` (Anzeige liegt auf linkedin.com, ADR-0015) und `fundort_not_allowed` (Portal ist bekannt, aber für die Kampagne nicht erlaubt).
- `Quell-ID` beginnt mit `ts-`, der Schlüssel der Anzeige ist damit `<portal>:ts-<id>`.
- Telefon und Ansprechpartner kommen nur aus dem Anzeigentext. `hiring_team` steht als Text in `extra.hiring_team_text` und nie in einem Kontaktfeld.
- Größe: Eine Mitarbeiterzahl von TheirStack unter 10 gilt als unbekannt, erst über 249 sperrt (`size_out_of_range`). Für Größen aus anderen Quellen bleibt 10 bis 249.
- `extra.exclusions`: `zu_viele_anzeigen` bei mehr als 9 Anzeigen in 30 Tagen laut TheirStack (`num_jobs_last_30_days`), `personaldienstleister` bei `is_recruiting_agency`. Der Import schreibt sie in `Firmen.Ausschlüsse`; `evaluateEligibility` ist unverändert.
- Die Domain aus der TheirStack-Datenbank ist ein Schlüssel für den Firmen-Abgleich und trägt die Herkunft `theirstack` (`company_website_domain_source`, in `groupCompanies` als `website_domain_source`). Domains aus der Anzeige behalten `website`.

Für die drei bestehenden Workflows ändert sich nach der Übernahme nur der Text in `Leads.Regel-Version`. Apify-Anzeigen laufen wie bisher: Ihre Domain trägt `website` oder `email`.

Offen, bevor ein Workflow damit schreibt: der Auswahlwert `theirstack` in `Firmen.Website-Domain Quelle` (#252; `Firmen.Größe Quelle` ist ein Textfeld und braucht keinen); das ADR (#251).

## Quelltext weiter als n8n: E-Mail aus dem Anzeigentext, Anzeigen von Sammelportalen (2026-12-10, #306)

**Nur Quelltext. In n8n, Airtable und TheirStack ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-10.13`, in n8n laufen „Lead-Quellen (TheirStack)“, „Leads aus Firmen“ und „Lead-Quellen (Apify)“ mit `2026-12-10.9`. Die Übernahme braucht ein eigenes „bestätige“. Die Nummern `.11` und `.12` kamen mit #293 (Leads in Prüfung); `.10` trägt der offene PR #323.

Entscheidungen von Denis im Chat, 2026-12-10, 21:47 Uhr (#306, Punkte 1 und 2). Betrifft nur den Adapter für TheirStack (`mapTheirStackItem`); für Apify-Anzeigen ändert sich nichts.

**E-Mail aus dem Anzeigentext**

- TheirStack liefert kein Feld für die E-Mail. Der Adapter liest sie jetzt aus dem Anzeigentext, wie Telefon und Ansprechpartner (ADR-0014 F1): `contactEmailInText(text)` nimmt die erste Adresse im Text.
- Übersprungen werden automatische Absender und die Datenschutz-Adresse: `noreply@`, `no-reply@`, `donotreply@`, `datenschutz…@`, `dsb@`, `privacy@`. Steht nur eine solche Adresse im Text, bleibt das Feld leer. **Die Liste ist eine Annahme von Claude**, nicht Teil der Entscheidung.
- `emailsInText(text)` liefert alle Adressen des Texts, klein geschrieben, jede einmal. Dateinamen wie `logo@2x.png` zählen nicht. Umlaute und andere Buchstaben vor dem @ und im Namen der Domain gehören zur Adresse; sie wird nie verkürzt gespeichert. Mehr als 64 Zeichen vor dem @ sind keine Adresse. Die Suche bleibt auch bei langem Text ohne Leerzeichen schnell (beides aus der Prüfung von PR #344).
- `stripHtml` entfernt jetzt `<script>`- und `<style>`-Blöcke samt Inhalt, bevor Telefon, Ansprechpartner und E-Mail gelesen werden: Nur sichtbarer Text zählt (ebenfalls aus der Prüfung). Das gilt für alle Quellen, auch Apify. Wie im Browser endet ein Block nur an seinem eigenen Ende (`</scriptx>` schließt ihn nicht), und ein Block, der nie geschlossen wird, verbirgt den Rest des Texts: lieber zu wenig Text als eine versteckte Adresse als Kontakt (zweite Prüfung von PR #344). Folge: Nennt ein Anzeigentext „<script>“ oder „<style>“ wörtlich und ohne Ende, fehlt der Text danach in `Anzeigentext`; der unveränderte Datensatz liegt bei TheirStack-Anzeigen im Anhang. Im Grundbestand enthält keiner der 260 Anzeigentexte HTML.
- `stripHtml` wandelt jetzt auch Zeichen in Zahlenschreibweise um (`&#64;` wird `@`, `&#43;` wird `+`), in einem Durchgang zusammen mit `&nbsp;` und `&amp;` (dritte Prüfung). Benannte Schreibweisen wie `&commat;` bleiben stehen.
- HTML-Kommentare werden ganz entfernt; ein „<script>“ in einem Kommentar zählt nicht als Block. Ein Kommentar, der nie geschlossen wird, verbirgt wie im Browser den Rest (vierte Prüfung).
- Eine Endung in Punycode-Schreibweise (`xn--…`) gehört ganz zur Adresse (vierte Prüfung).
- Text, der ohne Leerzeichen auf die Adresse folgt, gehört nicht zur Adresse (fünfte und sechste Prüfung). Zwei Fälle werden erkannt: Die Endung hört dort auf, wo Kleinschreibung in Großschreibung wechselt („…@firma.deWir freuen uns“ ergibt `…@firma.de`). Und ein groß geschriebenes Wort nach einem Punkt hinter einer der gängigen, klein geschriebenen Endungen (`de`, `com`, `net`, `org`, `eu`, `at`, `ch`, `info`, `biz`) wird abgeschnitten („…@firma.de.Wir freuen uns“). Grenze: Klein geschriebener Text („…@firma.dewir“, „…@firma.de.wir“) lässt sich ohne eine Liste aller gültigen Endungen nicht von einer Endung unterscheiden und bleibt Teil der Adresse; eine solche Liste ist nicht eingebaut. In den 260 Datensätzen kommt keiner dieser Fälle vor (215 Adressen im Text: 214 Endungen klein, eine ganz groß geschrieben).
- Bewusst nicht gebaut: groß geschriebene benannte Zeichen (`&AMP;`, `&NBSP;`) bleiben wie bisher stehen.
- Bewusst nicht gebaut: Aus einer Adresse mit Umlaut in der Domain entsteht keine Firmen-Domain (`emailDomain`, Bestand von vor diesem PR). Die Adresse selbst wird gespeichert, falsch gespeichert wird nichts.
- Rechts endet eine Adresse mit dem letzten Buchstaben ihrer Endung: Aus „max@firma.de-Team“ wird `max@firma.de`. Das ist gewollt; eine Grenze nach rechts würde solche Adressen ganz verwerfen.
- Die Adresse steht dann in `Stellenanzeigen.Kontakt E-Mail` (der Import schreibt das Feld schon) und beim Anlegen eines Leads in `Leads.E-Mail`. Ihre Domain geht wie beim Apify-Import als Ersatz für eine fehlende Website an die Firma (`company_email_domain`), nie als Schlüssel für den Abgleich.
- Die Agentin lässt die Adresse weiter im Gespräch bestätigen (`AGENTS.md` §5).

**Anzeigen von Sammelportalen**

- Bisher: Portal aus `source_url` (dort hat TheirStack die Anzeige gelesen), ersatzweise aus `url`, wenn `source_url` fehlt.
- Neu: Ist der Fundort kein erlaubtes Portal, die Anzeige selbst (`url`) liegt aber auf einem erlaubten Portal, zählt die Anzeige für dieses Portal. Gespeichert wird dann die Adresse der Anzeige auf dem Portal. Ein erlaubtes Portal in `source_url` gewinnt immer.
- Unverändert: LinkedIn bleibt gesperrt, gleich in welchem der zwei Felder es steht (`linkedin_excluded`, ADR-0015). Die Fundorte der Kampagne gelten auch hier (`fundort_not_allowed`). Liegt die Anzeige auf keiner erlaubten Seite, bleibt es bei `source_not_permitted`. `extra.fundort_host` nennt weiter die Seite, auf der TheirStack die Anzeige gelesen hat.

**Gemessen an den 260 Datensätzen des Grundbestands** (aus der Ausführung `154748`, außerhalb des Repos, nur Zahlen):

| | vorher | mit diesem Stand |
| --- | ---: | ---: |
| Anzeigen mit E-Mail | 0 | 160 |
| davon Sammeladresse (bewerbung@, info@, jobs@ …) | – | 102 |
| Anzeigen mit mehr als einer Adresse im Text (die erste gilt) | – | 21 |
| Adresse wegen der Liste übersprungen | – | 0 |
| Anzeigen mit Quelle StepStone | 0 (drei verworfen) | 3 |

**Grenzen**

- 2 der 160 Adressen sind unbrauchbar: Die Anzeige selbst zeigt sie verschlüsselt (Schutz gegen Sammler). Der Adapter prüft nicht, ob die Endung einer Adresse existiert.
- Fehlt im Text das Leerzeichen nach der Adresse, kann ein folgendes Wort an der Adresse hängen bleiben.
- Eine persönliche Adresse ist ein Personendatum. `Leads.E-Mail` leert die Löschfrist; für `Stellenanzeigen.Kontakt E-Mail` gilt wie für den Anzeigentext #153.
- Für die 260 schon gespeicherten Anzeigen und die 117 Leads daraus wird nichts nachgetragen: Der Import überspringt gelesene Anzeigen, und „Leads aus Firmen“ ändert an bestehenden Leads nur die Felder der Bewertung. Ein Nachtrag wäre aus dem gespeicherten Anzeigentext möglich, ohne Credits, und braucht einen eigenen Auftrag.
- Punkt 3 (Original-Adresse) ist seit dem 2026-12-22 entschieden und als Quelltext gebaut, siehe „Original-Adresse der Anzeige“. Punkt 4 (Beschäftigungsart): kein eigenes Feld (Entscheidung Denis, 2026-12-15).

## Quelltext weiter als n8n: Ansprechpartner im Bewerbungs-Adressblock und Inhaber im Firmennamen (2026-12-16, #480)

**Nur Quelltext. In n8n und Airtable ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-16.4`. Betroffen sind alle Workflows, die `lead-core` einbetten (Lead-Quellen, TheirStack-Import, Lead-Quellen TheirStack, Leads aus Firmen, Anzeigentext nachtragen). Die Übernahme nach n8n braucht ein eigenes „bestätige“.

Anlass: Lead von Denis am 2026-12-16 (Stellenanzeige `reckivy8VLGCZbUJ3`, TheirStack, Fundort Indeed). Der Anzeigentext nennt den Inhaber nach „Dann senden Sie Ihre Bewerbung bitte an:“, ohne Anrede, mit Anschrift und Telefon. `contactInText` fand nichts.

- **Neues Muster 5:** Eine Zeile endet auf „an:“ (oder „z. Hd.:“; der Doppelpunkt ist Pflicht) und fordert zur Bewerbung auf („Bewerbung“, „Unterlagen“, „Lebenslauf“, „senden“, „schicken“, „richten“). In den nächsten zwei Zeilen steht ein Name, mit Anrede oder als Vor- und Nachname. Gilt nur mit Telefonnummer oder E-Mail-Adresse in den folgenden Zeilen. Eine Firmenzeile vor dem Namen wird übersprungen. Steht nach „an:“ kein Name, sondern nur Firma, Anschrift oder `info@…`, gibt es keinen Ansprechpartner (Vorgabe Denis, 2026-12-16).
- **Inhaber im Firmennamen (Weg 1, Entscheidung Denis, 2026-12-16):** Ein Fund, dessen Wörter alle im Firmennamen stehen, gilt weiter als Firmenzeile, außer (a) vor ihm steht „Herr“ oder „Frau“ oder (b) sein erstes Wort steht in der Liste gängiger Vornamen (`FIRST_NAMES` in `lead-core.js`). So ist „Michael Krüschet“ bei „KFZ Reparaturen Michael Krüschet – Meisterbetrieb“ eine Person, „Testbau Muster“ bei „Testbau Muster Bau GmbH“ bleibt Firmenzeile. Steht der Fund für den ganzen Firmennamen ohne Rechtsform („Peter Test“ bei „Peter Test GmbH“), bleibt er Firmenzeile, weil Inhaber und Firma nicht zu unterscheiden sind. Ein Name ohne Anrede im Adressblock nach „Bewerbung an:“ zählt nur, wenn er aus genau Vor- und Nachname besteht und der Vorname in der Liste steht, auch ohne bekannten Firmennamen („Thomas Test Elektro“ und „Testbau Muster“ zählen nicht). Die Liste ist eine Annahme (gängige Vornamen in Deutschland, keine Quelle); fehlt ein seltener Vorname, bleibt der Ansprechpartner leer – lieber kein Name als ein falscher. Ein erster Versuch in diesem PR (Firmenzeile nur, wenn alle Wörter des Firmennamens im Fund stehen) ist nach der Graphify-Prüfung verworfen: Er machte verkürzte Firmennamen zu Personen.

Tests: `agent/tests/test_lead_text_hints.py` (fiktive Daten, auch Gegenfälle ohne Name). Geprüft am gespeicherten TheirStack-Datensatz der Beispielanzeige: vorher kein Name, jetzt der Inhaber.

Folgen nach der Übernahme: Neue Anzeigen aus allen Quellen bekommen in diesen Fällen einen Ansprechpartner. Für Anzeigen, die schon in Airtable stehen, wird nichts nachgetragen; das wäre ein eigener Lauf mit Freigabe. Bekannte Grenze: Ein Inhaber mit seltenem Vornamen, dessen Name im Firmennamen steht, bleibt ohne Anrede außen vor.

## Quelltext weiter als n8n: Ansprechpartner und Mitarbeiterzahl aus dem Anzeigentext (2026-12-10, #279)

**Nur Quelltext. In n8n, Airtable und TheirStack ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-10.6`, die Eligibility-Regeln auf `2026-12-10.2`. Die Übernahme braucht ein eigenes „bestätige“.

**Nachtrag 2026-12-10:** Seit 15:20 Uhr im Workflow für TheirStack, seit 15:37 Uhr in „Leads aus Firmen“ (siehe „Grundbestand geladen“). Nach dem Lauf um 16:37 Uhr tragen 11 der 55 bestehenden Leads den Prüfgrund `size_in_ad_text_above_max`; ihr Stand vor dem Lauf ist nicht verglichen.

Was neu ist:

- `contactInText(text, firma)` erkennt mehr Formen, weiter nur aus dem Text der Anzeige (ADR-0014 F1):
  1. Anrede oder Titel nach „Ansprechpartner“, „Kontakt“, „Fragen“, „Rückfragen“, „Auskunft“, auch bis zu zwei Zeilen tiefer. Nach „Kontakt“, „Fragen“, „Rückfragen“ und „Auskunft“ zählt der Name nur im selben Satz, unter einer Überschrift „Kontakt“ oder mit Telefonnummer oder E-Mail-Adresse in den folgenden Zeilen. Sonst würde eine Person, die im Fließtext nur erwähnt wird, zum Ansprechpartner.
  2. Anrede direkt vor einer Telefonnummer in derselben Zeile.
  3. „wenden Sie sich an Vorname Nachname unter …“, „bei Vorname Nachname anrufen: …“, „Ansprechpartnerin, Vorname Nachname, unter …“.
  4. Zeile nur mit „Kontakt“ oder „Ansprechpartner“, darunter Vor- und Nachname ohne Anrede; oder beides in einer Zeile. Zählt nur, wenn in den folgenden Zeilen eine Telefonnummer oder E-Mail-Adresse steht.
- Jeder Fund wird geprüft; ist der erste kein Name, wird der nächste versucht.
- Ein Name ohne Anrede braucht Vor- und Nachname. Wörter wie „Recruiting Team“ oder „Personalabteilung“ sind kein Name. Besteht der Fund nur aus Wörtern des Firmennamens, ist es die Firmenzeile und kein Ansprechpartner.
- `sizeInText(text)` liefert die größte Mitarbeiterzahl, die der Anzeigentext selbst nennt („über 1.100 Mitarbeitern“), sonst `null`. Zahlen über Kunden und Jahreszahlen zählen nicht.
- `evaluateEligibility` kennt den neuen Prüfgrund `size_in_ad_text_above_max`: Nennt der Text mehr als 249 Mitarbeitende, wird der Lead `needs_review`. Kein Ausschluss, weil die Zahl aus einem Textmuster stammt und auch die Firmengruppe meinen kann. Sperrt die Größe aus der Quelle schon (`size_out_of_range`), bleibt es dabei.
- `buildLeadRows` liest die Zahl aus `Stellenanzeigen.Anzeigentext`, aus allen Anzeigen der Firma, auch aus geschlossenen: Die Zahl beschreibt die Firma, wie die Ausschlüsse aus den Titeln. „Stellenanzeigen lesen“ in „Leads aus Firmen“ liest alle Felder; wer die Feldliste dort einschränkt, muss `Anzeigentext` behalten.

Gemessen an den 50 Anzeigen des Messlaufs vom 2026-12-09 (TheirStack, nur lokal, nicht im Repo): Ansprechpartner vorher bei 0, jetzt bei 30 von 50; alle 30 Funde am Text geprüft, kein falscher. Mehr als 249 Mitarbeitende nennt der Text bei 10 von 50.

Folgen nach der Übernahme:

- Neue Anzeigen aus allen Quellen bekommen häufiger einen Ansprechpartner. Für Anzeigen, die schon in Airtable stehen, wird kein Name nachgetragen.
- Beim nächsten Lauf von „Leads aus Firmen“ kann ein bestehender Lead von `eligible` auf `needs_review` wechseln, wenn sein Anzeigentext eine große Mitarbeiterzahl nennt. Wie viele das im Bestand sind, ist nicht gezählt.
- `Leads.Regel-Version` nennt die neuen Versionen.

Annahme, nicht entschieden: `needs_review` statt Ausschluss. Bekannte Grenze: `cleanContactName` verwirft Namensteile, die wie ein Straßenname enden („…ring“, „…weg“); das war schon so.

## Quelltext weiter als n8n: Anzeigen für Ausbildung, Praktikum und Studierende (2026-12-10, #320)

**Nachtrag 2026-12-14, 12:35 Uhr:** in „Leads aus Firmen“ nach n8n übernommen (Abschnitt „Stand in n8n: Leads aus Firmen auf `main` `9962d09`“). Für die anderen Workflows gilt der Text unten weiter.

**Nur Quelltext. In n8n, Airtable, TheirStack und Apify ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-10.14` (`.9` ist #299; zuerst als `.10` geschrieben, beim Merge mit #288 und #306 auf `.14` gehoben), die Eligibility-Regeln auf `2026-12-10.4`. Die Übernahme braucht ein eigenes „bestätige“ (#281).

Entscheidungen von Denis vom 2026-12-10: Anzeigen für Ausbildung und Praktikum werden als Leads ausgeschlossen (20:17 Uhr); ebenso duales Studium, Werkstudent, Trainee und Abschlussarbeit (20:46 Uhr). Nicht aufgenommen werden Lehrstelle, Lehrling, Umschulung, FSJ, BFD und Volontariat (20:46 Uhr) sowie Studienarbeit und Praxissemester (20:56 Uhr). „… möglich“ direkt nach dem Wort gilt als Zusatzangabe und schließt nicht aus; „Dualstudium“ und „Diplomarbeit“ sind aufgenommen (20:56 Uhr). Denis hat der Wortliste am 2026-12-10 um 21:27 Uhr zugestimmt; die dritte Fassung (Lücken aus der Prüfung und fünf Muster aus dem Bestand, siehe unten) wird ihm vor dem Merge gezeigt.

Die Regel in einem Satz: Eine Anzeige zählt als solche, wenn eines der Wörter unten den Titel trägt, also am Anfang des Titels oder eines Titelteils steht, und der Teil keine Anforderung ist.

- `trainingAdKind(titel)` liefert `ausbildung`, `praktikum`, `duales_studium`, `werkstudent`, `trainee`, `abschlussarbeit` oder leer. Gelesen wird nur der Titel (`Stellenanzeigen.Titel`): das einzige Feld, das jede Quelle liefert und das in Airtable steht. Die Regel gilt für Anzeigen aus TheirStack und aus Apify gleich.
- Der Titel wird an `:`, `/`, `|`, `,`, `;`, am Gedankenstrich und am Bindestrich mit Leerzeichen geteilt; Klammern wie „(m/w/d)“ fallen vorher weg. Vor dem Wort dürfen nur „Duale“, „Betriebliche“, „Freie“ oder eine Jahreszahl stehen. Ausnahmen für „Ausbildung“ (dritte Fassung): eine Vorsilbe mit Bindestrich („IHK-Berufsausbildung“); beliebige Adjektive vor „Ausbildung zum/zur/als“ („Praxisintegrierte vergütete Ausbildung zur …“), aber nicht „eine“, „keine“, „ohne“, „oder“, „gerne“, „idealerweise“ und nicht Leiter, Ausbilder, Trainer, Betreuer, Manager; „deine/Ihre/eure/unsere Ausbildung zum/zur/als“ an beliebiger Stelle des Teils („Starte deine Ausbildung als …“); „für <Adjektiv> Ausbildung zum/zur/als“, wenn vor „für“ kein Wort für Lehr- oder Betreuungspersonal steht („Teilnehmer für berufsbegleitende Ausbildung zum …“).
- Ein Teil zählt nicht, wenn er eine Anforderung nennt: „erwünscht“, „wünschenswert“, „von Vorteil“, „vorteilhaft“, „vorausgesetzt“, „Voraussetzung“, „erforderlich“, „notwendig“, „bevorzugt“, „abgeschlossen…“. „mit Praktikum …“ oder „eine Ausbildung zum …“ beginnen nicht mit dem Wort und zählen deshalb nicht.
- Ein Teil zählt auch nicht, wenn „möglich“ direkt auf das Wort folgt („Werkstudent möglich“, „Praktikum auch möglich“; dazwischen dürfen nur „ist“, „sind“, „auch“, „ebenfalls“, „gerne“ stehen). Steht „möglich“ später im Teil („Praktikum im Marketing mit Übernahme möglich“) oder in einem anderen Teil („Ausbildung zum Koch, Teilzeit möglich“), bleibt es beim Ausschluss.
- Endungen wie „/in“, „/r“, „*in“, „:in“ fallen vor dem Teilen weg („Werkstudent/in“ bleibt ein Wort).

| Gruppe | Wörter am Anfang eines Titelteils | trifft z. B. | trifft bewusst nicht |
| --- | --- | --- | --- |
| `ausbildung` | „Ausbildung“, „Berufsausbildung“, „Ausbildungsplatz“, „Ausbildungsplätze“, „Ausbildungsstelle(n)“, „Azubi(s)“, „Auszubildende(r/n)“ | „Ausbildung zum Industriekaufmann (m/w/d)“, „Duale Ausbildung zum Koch“, „Kaufmann – Ausbildung zur Kauffrau“, „Start 2027: Ausbildung zum Koch“, „Ausbildung zum Kaufmann – Ausbildungsbeauftragter“, „Praxisintegrierte vergütete Ausbildung zur Erzieherin“, „IHK-Berufsausbildung Fachinformatiker“, „Starte deine Ausbildung als Koch“, „Teilnehmer für berufsbegleitende Ausbildung zum Erzieher“ | „Ausbilder/in“, „Ausbildungsleiter“, „Ausbildung Leiter“, „Azubi-Betreuer“, „Referent Ausbildung“, „… mit abgeschlossener Ausbildung“, „Pflegefachkraft – Ausbildung zur Pflegefachkraft erwünscht“, „Lagerist – eine Ausbildung zum Fachlagerist“, „Helfer ohne Ausbildung als Lagerhelfer“, „Lehrkraft für praktische Ausbildung zur Pflegefachkraft“, „Ausbilder für die Ausbildung zum Koch“ |
| `praktikum` | „Praktikum“ (auch „Pflichtpraktikum“, „Schülerpraktikum“), „Praktika“, „Praktikumsplatz“, „Praktikumsstelle(n)“, „Praktikantenstelle“, „Praktikant“, „Praktikantin“, „Praktikanten“ | „Praktikum im Marketing“, „Praktikant/in Controlling“, „Praktikum / Werkstudent Vertrieb“ | „Praktikumsbetreuer“, „Praktikantenbetreuer“, „Praktikum Betreuer“, „Buchhalter – Praktikum von Vorteil“, „Buchhalter – Praktikum möglich“, „Sachbearbeiter - mit Praktikum im Vertrieb“ |
| `duales_studium` | „Duales Studium“, „Duales …studium“, „Dualstudium“, „Dualer Student“, „Duale Studentin“, „Dual Studierende“ | „Duales Studium BWL“, „Dualer Student/Duale Studentin BWL“, „Informatik (B.Sc.) – Duales Studium 2027“ | „Referent Duales Studium“, „Ingenieur – abgeschlossenes duales Studium“ |
| `werkstudent` | „Werkstudent“, „Werkstudentin“, „Werkstudenten“, „Werkstudierende“, „Working Student“, „Werkstudentenstelle“, „Werkstudentenjob“ | „Werkstudent/in Marketing“, „Controlling: Werkstudent (m/w/d)“, „Werkstudent Recruiting“, „Werkstudent Koordination Events“ | „Betreuer Werkstudenten“, „Werkstudentenbetreuer“, „Werkstudent Betreuer“, „Studentische Aushilfe“, „Mitarbeiter Vertrieb, Werkstudent möglich“ |
| `trainee` | „Trainee“, „Traineeprogramm“, „Trainee-Programm“, „Traineestelle“, „Traineeship“ | „Trainee Vertrieb (m/w/d)“, „Traineeprogramm Vertrieb“, „Trainee Management“ | „Trainer“, „Trainee-Betreuer“, „Trainee Manager“ |
| `abschlussarbeit` | „Abschlussarbeit“, „Diplomarbeit“, „Bachelorarbeit“, „Masterarbeit“, „Bachelorand“, „Masterand“, „Thesis“, „Master Thesis“, „Masterthesis“, „Student zur Erstellung einer Abschlussarbeit“ | „Bachelor-/Masterarbeit Qualitätsmanagement“, „Thesis im Bereich Vertrieb“ | „Master of Science Informatik“, „Bachelor Professional Vertrieb“, „Entwickler – Masterarbeit von Vorteil“, „Studienarbeit Technik“, „Praxissemester Marketing“ |

Nach einem Wort für eine Person („Azubi“, „Auszubildende“, „Praktikant“, „Dualer Student“, „Werkstudent“, „Trainee“) und nach „Ausbildung“, „Berufsausbildung“, „Praktikum“, „Praktikumsplatz“ (seit der Prüfung von Graphify zu PR #323: „Praktikum Betreuer“, „Ausbildung Leiter“) hebt ein direkt folgendes Wort für eine Rolle, die solche Leute betreut, den Treffer auf: Betreuer, Coach, Recruiter, Koordinator, Mentor, Beauftragte, Verantwortliche, Ausbilder, Leiter, Manager (auch die weibliche Form). Ein Tätigkeitsfeld hebt ihn nicht auf: „Werkstudent Recruiting“, „Trainee Management“. Ein Titel, der mit „Ausbildung zum …“ beginnt, bleibt eine Azubi-Anzeige, auch wenn später „Ausbilderschein“ oder „Ausbildungsbeauftragter“ steht.

Im Zweifel trifft die Regel nicht. Bekannte Grenzen: Steht das Angebot im selben Titelteil wie ein Wort für eine Anforderung, ohne Trenner dazwischen („Ausbildung zum Koch Erfahrung erwünscht“), zählt der Teil nicht, und die Anzeige gilt als gewöhnliche Stelle (#357, Punkt 2; dieselbe Form wie das gewollte „Ausbildung zur Pflegefachkraft erwünscht“, eine Änderung braucht eine Entscheidung von Denis). Steht vor dem Wort eine Berufsbezeichnung ohne Trenner („Kaufmann Ausbildung 2027“, „Junior Trainee Vertrieb“), wird die Anzeige nicht erkannt. „Werkstudent Betreuer“ und „Trainee Manager“ gelten als Personal, auch wenn ein Werkstudent oder Trainee für diesen Bereich gesucht sein könnte. Getroffen wird: ein Titelteil, der mit dem Wort beginnt und eine Anforderung ohne eines der Wörter oben meint („Ausbildung und Berufserfahrung als Elektriker“); eine Berufsbezeichnung auf -e, -er, -es, -en direkt vor „Ausbildung zum/zur/als“ („Sachbearbeiter Ausbildung als Kaufmann“); „für <Adjektiv> Ausbildung zum …“, wenn das Personal davor nicht an einem der Wörter für Lehr- und Betreuungspersonal zu erkennen ist („Mitarbeiter für technische Ausbildung zum Mechatroniker“).

Wirkung:

- `evaluateEligibility` zählt solche Anzeigen nicht mit. Hat eine Firma nur solche Anzeigen, ist das Ergebnis `blocked` mit dem Grund `only_training_ads` und je gefundener Gruppe `training_ad_<gruppe>` (zum Beispiel `training_ad_trainee`). Hat sie daneben eine gewöhnliche Stelle, entscheidet diese Stelle.
- Das gilt auch, wenn mehrere vorhandene Leads zum Firmen-Schlüssel oder zur Telefonnummer passen (`multiple_existing_leads`): Eine Firma mit nur solchen Anzeigen bleibt `blocked`, es entsteht kein neuer Lead. Seit #357 gilt das für jede Sperre (Abschnitt „Sperre bleibt bei mehreren passenden Leads“).
- `buildLeadRows` baut einen **neuen** Lead nur aus den gewöhnlichen Stellen: `Anzeigen-Titel`, `Anzeige`, `Offene Rollen`, `Anzahl Rollen`, `Quelle Portal`, Ansprechpartner, Telefon, Signale, Score, Strategie und die Wahl der Kampagne. Die Telefonnummer aus dem Feld `Firmen.Telefone` bleibt der Rückfall, auch wenn sie aus einer solchen Anzeige stammt.
- Der Abgleich mit vorhandenen Leads über die Telefonnummer nutzt weiter alle Anzeigen der Firma. Sonst würde ein Lead, der bisher gefunden wurde, nicht mehr gefunden und ein zweiter angelegt.
- Für die Grenze „zu viele Anzeigen“, die Ausschlüsse aus den Titeln und die Mitarbeiterzahl aus dem Text zählen weiter alle Anzeigen der Firma: Diese Werte beschreiben die Firma.
- Die Importe („Lead-Quellen (Apify)“, „Lead-Quellen (TheirStack)“) speichern solche Anzeigen weiter in `Stellenanzeigen` und legen die Firma an. Grund: ADR-0030 („jede gelesene Anzeige ist bezahlt; ohne Eintrag würde sie beim nächsten Lauf noch einmal gelesen“). In `Firmen.Ausschlüsse` kommt kein neuer Wert: Der Ausschluss hängt an der Anzeige, nicht an der Firma. Ein Filter schon in der TheirStack-Suche ist #325.

Airtable: kein neues Feld, kein neuer Auswahlwert. Die neuen Gründe stehen nur in der Ausgabe des Laufs („übersprungen“); gesperrte Firmen bekommen keinen Lead, also werden sie in keinen Datensatz geschrieben. `Leads.Eligibility Gründe` ist ohnehin ein Textfeld.

Bestehende Leads: **keine Änderung** (Entscheidung vom 2026-12-10, 20:46 Uhr: erst in Airtable zählen, dann entscheiden). Für einen Lead, den es schon gibt, bewertet `buildLeadRows` wie vorher mit allen Anzeigen (`keepTrainingAds`). Ein Lead, der aus einer Azubi-Anzeige entstanden ist, bleibt `eligible`, behält Titel und Anzeige und kann gewählt werden, wenn `Wählbar` an ist.

Folgen nach der Übernahme in „Leads aus Firmen“:

- Firmen, die nur solche Anzeigen haben, bekommen keinen Lead mehr.
- `Leads.Regel-Version` nennt bei allen Leads die neuen Versionen.
- Die drei anderen Workflows betten `lead-core` nur ein; ihr Verhalten ändert sich nicht.

Nicht gemessen: wie viele Anzeigen und Firmen im Bestand das trifft. Der einzige Anhaltspunkt im Repo: Im Grundbestand vom 2026-12-10 hat TheirStack 41 von 260 Anzeigen in `employment_statuses` als Ausbildung markiert (Abschnitt „Grundbestand geladen“); dieses Feld liest die neue Regel nicht.

## Quelltext weiter als n8n: Samtgemeinde und Zweckverband sind öffentlich (2026-12-14, #387)

**Nachtrag 2026-12-14, 15:52 Uhr:** in „Leads aus Firmen“ nach n8n übernommen (Abschnitt „Stand in n8n: Leads aus Firmen auf `main` `71d3798`“). Für die anderen Workflows gilt der Text unten weiter.

**Nur Quelltext. In n8n und Airtable ist nichts geändert.** `lead-core` `2026-12-14.3`, Eligibility-Regeln `2026-12-14.1`. Die Übernahme nach n8n braucht ein eigenes „bestätige“.

Entscheidung von Denis (Chat, 2026-12-14, 13:19 Uhr) nach der Stichprobe aus #320: Die Regel `oeffentlich` in `EXCLUSION_PATTERNS` schließt jetzt auch Firmennamen aus, in denen ein Wort mit „Samtgemeinde“ oder „Zweckverband“ beginnt, am Anfang des Namens, nach einem Leerzeichen oder nach einem Bindestrich (etwa „Abwasser-Zweckverband“). Mitten in einem Wort zählt es nicht („Gesamtgemeinde“ trifft nicht; Graphify an PR #388); ein Wort, das mit „Zweckverband“ beginnt, trifft dagegen („Zweckverbandsversammlung“). Für die übrigen Wörter gilt weiter: nur am Wortanfang nach Leerzeichen oder am Anfang des Namens; eine allgemeine Regel für Bindestriche gibt es nicht (#320, Punkt 3 verworfen). Kirchliche Verwaltungsämter und Klinika sind nicht Teil der Entscheidung.

Gemessen: je ein Fall unter 191 Firmennamen der 260 TheirStack-Anzeigen (Stichprobe #320). Folgen nach der Übernahme in „Leads aus Firmen“: Solche Firmen bekommen keinen neuen Lead. Ein bestehender Lead einer solchen Firma wird beim nächsten Lauf auf `blocked` gesetzt (Grund `excluded_oeffentlich`), nicht gelöscht (Tests `test_existing_lead_of_a_public_employer_is_blocked_on_the_next_run`, `test_new_public_employer_gets_no_lead`). Im Bestand betrifft das zwei Leads (in Airtable gelesen 2026-12-14, 13:24 Uhr): beide `Status` new, `Wählbar` aus, ohne Kampagne, einer `eligible`, einer `needs_review`. `Leads.Regel-Version` nennt `eligibility 2026-12-14.1 / lead-core 2026-12-14.3`. Tests: `test_detect_exclusions` in `agent/tests/test_lead_core.py`.

Workflow-Quellen mit `gen_lead_quellen.py` neu erzeugt (`leads-aus-firmen.ts`, `lead-quellen.ts`, `lead-quellen-theirstack.ts`, `theirstack-import.ts`, `anzeigentext-nachtragen.ts`).

Rückfall: Quelltext von `main` vor #387 nach n8n übernehmen.

## Quelltext weiter als n8n: Sperre bleibt bei mehreren passenden Leads (2026-12-14, #357)

**Nachtrag 2026-12-14, 12:35 Uhr:** in „Leads aus Firmen“ nach n8n übernommen (Abschnitt „Stand in n8n: Leads aus Firmen auf `main` `9962d09`“). Für die anderen Workflows gilt der Text unten weiter.

**Nur Quelltext. In n8n und Airtable ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-14.2`, die Eligibility-Regeln unverändert auf `2026-12-11.1`. Die Übernahme nach n8n braucht ein eigenes „bestätige“.

Fehler (Graphify an PR #323, schon vor #320 auf `main`): Passte eine Firma ohne eigenen Lead über `Firmen-Schlüssel` oder Telefon zu zwei oder mehr vorhandenen Leads, setzte `buildLeadRows` das Ergebnis auf `needs_review` mit dem einzigen Grund `multiple_existing_leads`. Das überschrieb auch eine Sperre aus `evaluateEligibility` (`dnc` an der Firma, Ausschluss, zu viele Anzeigen, zu alte Daten, kein Telefon …). Übersprungen wird nur `blocked`, also entstand ein neuer Lead in der Prüfung, und der Sperrgrund stand nirgends mehr.

Neu: `multiple_existing_leads` gilt nur, wenn die Firma nicht schon gesperrt ist (`elig.status !== 'blocked'`). Eine gesperrte Firma bleibt `blocked` mit ihren Gründen und steht in der Ausgabe unter „übersprungen“; es entsteht kein Lead. Die Ausnahme für `only_training_ads` aus #320 ist darin enthalten. Für eine nicht gesperrte Firma bleibt es bei einem neuen Lead mit `needs_review`; `multiple_existing_leads` steht als erster Grund, und Gründe, die schon vorher in die Prüfung führten (zum Beispiel `company_match_needs_review`), bleiben dahinter stehen (Graphify an PR #378; vorher wurden sie überschrieben).

Nicht Teil der Änderung: `DNC` an einem der passenden Leads. Bei mehreren Treffern wird keiner davon als Lead der Firma gelesen (deshalb die Prüfung); gesperrt wird hier nur, was an der Firma oder ihren Anzeigen hängt.

Folgen nach der Übernahme in „Leads aus Firmen“: Für solche Firmen entsteht kein Prüf-Lead mehr. Bereits angelegte Leads bleiben, wie sie sind (für einen vorhandenen Lead greift die Zeile nicht). `Leads.Regel-Version` nennt `lead-core 2026-12-14.2`. Die anderen Workflows betten `lead-core` nur ein.

Nicht gemessen: ob es im Bestand solche Fälle gibt. Tests: `agent/tests/test_lead_core.py` (`test_dnc_company_stays_blocked_with_ambiguous_key_match`, `…_phone_match`, `test_excluded_company_stays_blocked_with_ambiguous_match`, `test_ambiguous_match_keeps_the_other_review_reasons`).

Punkt 2 aus #357 (Anforderung im selben Titelteil) ist nicht geändert; der Stand ist als Test festgehalten (`test_training_ad_with_requirement_in_same_title_part_is_a_known_limit`) und oben unter „Bekannte Grenzen“ beschrieben.

Rückfall: Quelltext von `main` vor #357 nach n8n übernehmen.

## Quelltext weiter als n8n: Entscheidung der Prüfung (2026-12-10, #288)

**Nachtrag 2026-12-14, 12:35 Uhr:** in „Leads aus Firmen“ nach n8n übernommen (Abschnitt „Stand in n8n: Leads aus Firmen auf `main` `9962d09`“). Für die anderen Workflows gilt der Text unten weiter.

**Nur Quelltext. In n8n ist nichts geändert.** `lead-core` steht im Repo auf `2026-12-10.12`, die Eligibility-Regeln auf `2026-12-10.4`. In Airtable sind fünf Felder an `Leads` angelegt (`airtable/schema.md`, Abschnitt „Leads in der Prüfung“). Die Übernahme nach n8n braucht ein eigenes „bestätige“.

Was neu ist:

- `applyReviewDecision(elig, lead)`: beachtet `Leads.Prüfung Entscheidung`. `freigegeben` hebt `needs_review` für die Gründe auf, die beim Klick in `Eligibility Gründe` standen, und hält sie in `Prüfung Gründe` fest. Ein neuer Grund bringt den Lead zurück in die Prüfung und leert die Entscheidung. `abgelehnt` hält den Lead auf `blocked` (Grund `review_rejected`); die Prüfgründe bleiben darunter stehen, damit eine spätere Freigabe weiß, was sie abdeckt. Sperrt noch etwas anderes, steht `review_rejected` nicht dabei: Die Automation „Prüfung: Freigabe nach Ablehnung“ in Airtable verlässt sich darauf (`airtable/schema.md`). `blocked` und DNC hebt eine Freigabe nie auf.
- `buildLeadRows` ruft die Regel für bestehende Leads auf und schreibt bei Bedarf `Prüfung Gründe` oder leert `Prüfung Entscheidung`. `Wählbar` fasst es weiterhin nicht an.
- „Leads lesen“ in „Leads aus Firmen“ liest zusätzlich `Eligibility Gründe`, `Geprüft am`, `Prüfung Entscheidung`, `Prüfung am` und `Prüfung Gründe` (Vorlage `templates/leads-aus-firmen.template.ts`). Fehlt eines davon in der Feldliste, wirkt die Regel nicht.
- Ein freigegebener Lead trägt in `Eligibility Gründe` den Text `review_approved: <Gründe>`.

Folgen bis zur Übernahme: „Leads aus Firmen“ ist manuell und inaktiv (gelesen am 2026-12-10, 15:02 Uhr). Startet jemand den Workflow mit der alten Fassung, schreibt er einen freigegebenen Lead wieder auf `needs_review`. `Wählbar` bleibt dann an; der Dispatcher wählt den Lead trotzdem nicht, weil er `eligible` verlangt. Eine solche Freigabe zählt auch nach der Übernahme nicht mehr, weil seit dem Klick schon ein Lauf lief und nichts festgehalten ist: Der Lead geht zurück in die Prüfung, die Entscheidung wird geleert, ein Mensch klickt neu (fail-closed, Graphify P1 an PR #293).

Weitere Regeln seit `2026-12-10.11`: Verschwindet ein freigegebener Grund, wird er aus `Prüfung Gründe` gestrichen; kommt er wieder, braucht es einen neuen Klick. Seit `2026-12-10.12` gilt das auch für eine harte Sperre: Solange der Lead gesperrt ist, sind die festgehaltenen Gründe gestrichen; landet er danach wieder in der Prüfung, klickt ein Mensch neu. Bekannte Grenze: Ändert jemand die Entscheidung, während „Leads aus Firmen“ läuft, kann der Lauf die Änderung überschreiben. Der Workflow läuft von Hand; nicht starten, solange jemand prüft.

**In n8n seit 2026-12-22, 16:14 Uhr (Version `97b7ed78`):** „Löschfrist Leads“ leert auch `Leads.Prüfung Voice Control` (Adresse der Person, die im Dashboard entschieden hat). Verglichen mit `compare_export.mjs` gegen `1e114a0`: Code 3 von 3 gleich, einzige Abweichung der bekannte Hinweis an „Find leads“.

„Löschfrist Leads“ (`src/loeschfrist.ts`) leert seit #288 auch `Leads.Prüfung Notiz`: Das Feld ist freier Text wie `Notizen Team` und kann Personendaten enthalten. In n8n seit dem 2026-12-14; der Workflow ist seit dem 2026-12-17 aktiv.

Tests: `agent/tests/test_lead_review_decision.py`, `agent/tests/test_n8n_loeschfrist.py`.

## Kampagnen-Import (2026-12-10, #245)

`src/kampagnen-import.ts` – „StepSales – Kampagnen-Import“, **generiert**: Vorlage `templates/kampagnen-import.template.ts`, derselbe Generator (`python n8n/workflows/scripts/gen_lead_quellen.py`). Er bettet `src/lib/kampagnen-import-core.js`, das Schema `docs/kampagnen/kampagne.schema.json` und die Auswahlwerte von `Lead-Regeln.Quellen`, `Leitfäden.Einsatz` und `Aktionen.Kanal-Art` aus `airtable/schema.json` ein. Vertrag: [`docs/contracts/kampagnen-import.md`](../../docs/contracts/kampagnen-import.md). Feldzuordnung: [`docs/kampagnen/README.md`](../../docs/kampagnen/README.md), „Was der Import schreibt“.

**Stand 2026-12-24: in n8n angelegt, inaktiv, bisher nur mit Testdaten gelaufen** („bestätige“ von Adel). Workflow `K94ERJMdFPOHAITS`, Version `f19e952b-e35c-4450-8a2b-b01fa7b6da14`, nicht veröffentlicht.

- **Vergleich mit `main` `ab6d146`** (`scripts/compare_export.mjs --values`, aus n8n zurückgelesen): Code 10/10, Nodes 35/35, Verbindungen 42/42, Gruppen 2/2, Notiz 1/1. 18 Abweichungen ohne Wirkung: Der Editor ergänzt in den neun IF-Nodes `conditions.options.version: 1` und leeres `options`.
- **Credentials:** „Import-Aufruf“ nutzt „StepSales Kampagnen-Import Secret“, die zwölf Airtable-Zugriffe nutzen „StepSales Airtable“.
- **Einstellungen:** Ausführungen werden nicht gespeichert (`saveDataErrorExecution` und `saveDataSuccessExecution` = `none`, `saveManualExecutions` = `false`), weil sie die Datei enthalten. Beim Import der Datei im Editor kamen diese Werte nicht an; sie sind von Hand gesetzt und nachgelesen. `availableInMCP` = `true` (Freigabe Adel): Wer über MCP mit diesem n8n-Konto verbunden ist, kann den Workflow lesen, ändern und starten. Kein Error-Workflow.
- **Prüflauf am 2026-12-24, 17:02 Uhr** (`nur_pruefen` = `true`, „bestätige“ von Adel, Test-URL, fiktive Datei `TEST_IMPORT_245`): Status 200. Die Antwort stimmt bis auf die Laufnummer mit dem lokalen Ergebnis aus dem Quelltext überein (1 Kampagne, 2 Leitfäden, 1 Lead-Regel, 1 Aktion). Danach in Airtable gelesen: nichts angelegt, keine Zeile im Fehler-Log. n8n hat keine Ausführung gespeichert.
- **Falsches und fehlendes Secret** (2026-12-24, Test-URL): je 403, der Workflow startet nicht.
- **Zwei Schreibläufe am 2026-12-24, 17:06 und 17:08 Uhr** („bestätige“ von Adel, Test-URL, `testdaten` = `true`, `TEST_IMPORT_245`), je Status 200 und danach in Airtable gelesen:
  1. Neue Datei: 1 Kampagne und 2 Leitfäden (`Entwurf`), 1 Lead-Regel und 1 Aktion (beide aus), 1 Anhang, 1 Zeile im Fehler-Log (`info`, erledigt).
  2. Geänderte Datei mit `fehlendes_ergaenzen`: der fehlende Leitfaden kam dazu, das leere `Ende` ist gefüllt. Geänderte Texte (`Ziel`, `Einstieg`) hat der Import nicht überschrieben. **Der erste Anhang blieb stehen**, der zweite kam dazu.
- **Nicht geprüft:** `validate_workflow` von n8n, ein Abbruch mitten im Schreiben (nur in den Tests), die Produktions-URL.

- **Eingang:** Webhook `POST /webhook/stepsales-kampagnen-import`, Header-Auth mit dem eigenen Credential „StepSales Kampagnen-Import Secret“. Bewusst nicht „StepSales Tools Secret“: Das kennen die Agents, und der Import schreibt Texte, die später Anweisungen an die Agentin sind (ADR-0028). Auslösen dürfen Denis und Adel (Entscheidung Denis, 2026-12-22): Nur sie bekommen das Secret, und ein Schreiblauf nimmt als `ausgeloest_von` nur `Denis` oder `Adel`.
- **Datei an der Kampagne** (Entscheidung Denis, 2026-12-22): „Aufnahme-Datei anhängen“ lädt die Datei direkt nach dem Anlegen der Kampagne in `Kampagnen.Aufnahme-Datei` (Airtable „Upload attachment“, höchstens 5 MB). Das Feld ist seit dem 2026-12-22 angelegt. Fehlt es in `airtable/schema.json`, lehnt der Import jeden Schreiblauf vor dem ersten Schreiben ab (`feld_nicht_angelegt`).
- **Erst prüfen:** „Anfrage prüfen“ prüft Anfrage und Datei, bevor ein Airtable-Node läuft. Ungültig: Antwort 400 mit Feldpfad und Art je Fehler, ohne Inhalt der Datei; 0 Airtable-Anfragen.
- **Vorgabe „nur prüfen“:** Ohne `nur_pruefen` = `false` endet der Lauf nach dem Lesen (4 Anfragen: „Kampagne suchen“, „Leitfäden lesen“, „Lead-Regeln lesen“, „Aktionen lesen“) und zeigt, was angelegt würde.
- **Schreiben:** Kampagne (`Status` = `Entwurf`), Leitfäden (`Status` = `Entwurf`, ohne `Version`), eine Lead-Regel (`Aktiv` und `Scraping aktiv` aus, `Lieferant` leer), Aktionen (`Aktiv` aus), je verknüpft über `Kampagne`. Danach die Notiz der Kampagne und eine Zeile im Fehler-Log. `Rechtsgrundlage` setzt der Import nie. Ohne `typecast`: Ein Auswahlwert, den Airtable nicht kennt, wird vor dem Schreiben abgelehnt und nie neu angelegt.
- **Anfragen je Lauf:** nur prüfen 4. Neue Kampagne: 4 lesen + 1 Kampagne + 1 Datei + 1 je Leitfaden + 1 Lead-Regel + 1 je Aktion + 1 Notiz + 1 Fehler-Log, also 9 + Leitfäden + Aktionen (Vorlage mit einem Leitfaden und einer Aktion: 11; Obergrenze der Datei mit 20 Leitfäden und 30 Aktionen: 59). Zählung: `agent/tests/airtable_calls.py`.
- **Vorhandene Kampagnen-ID:** ohne Wahl nichts schreiben (`kampagne_vorhanden`). Mit `bei_vorhandener_kampagne` = `fehlendes_ergaenzen`: nur fehlende Leitfäden, Lead-Regel und Aktionen anlegen (Abgleich über den Namen), leere Felder der Kampagne füllen und die Datei anhängen, wenn genau diese fehlt. Kein Überschreiben, kein Löschen. Status nicht `Entwurf`: immer abgelehnt (`kampagne_nicht_entwurf`).
- **Abbruch mittendrin:** Jeder Schreib-Node hat `onError: continueRegularOutput`; ein Schritt zählt nur, wenn jeder Datensatz mit ID zurückkam. Nach dem ersten Fehler schreibt kein weiterer Schritt. Antwort 500 mit den Datensatz-IDs, Fehler-Log-Eintrag der Stufe `error` (der Workflow „Alert“ meldet ihn), Notiz `Import unvollständig` an der Kampagne. Aufräumen: Aufruf mit `fehlendes_ergaenzen` wiederholen oder die genannten Datensätze von Hand löschen. Der Import löscht nichts.
- **Protokoll:** Fehler-Log, `Kurztext` „Kampagnen-Import: …“, `Meldung` als JSON (wer, wann, Datei mit Name und SHA-256, Datensatz-IDs). Kein Inhalt der Datei.
- **Kein Error-Workflow „Fehler-Stopp“ anhängen:** Er würde das Wählen abschalten.
- **Gleichlauf mit dem Schema:** Das Schema ist eingebettet; `test_generated_source_is_up_to_date` schlägt fehl, wenn `kampagne.schema.json` geändert und nicht neu generiert wurde. `test_js_checker_agrees_with_the_reference_checker_on_every_variant` vergleicht den Prüfer im Workflow mit dem Prüfer aus `test_kampagne_vorlage.py` an rund 1.900 Abwandlungen einer Datei.
- **Tests:** `agent/tests/test_n8n_kampagnen_import.py` (gültige, unvollständige und fehlerhafte Datei; nichts wird aktiviert, gegengeprüft an „Select calls“ des Dispatchers, `pickCampaign`, `theirStackPots` und `create_offer`; vorhandene Kampagne; Abbruch; Protokoll ohne Inhalt), `test_n8n_webhook_auth.py` (eigenes Secret, Prüfung vor Airtable). Nur fiktive Daten.

Schritte bis zum Betrieb (je ein eigenes „bestätige“):

1. Anhangfeld `Kampagnen.Aufnahme-Datei` in Airtable: **erledigt am 2026-12-22**.
2. Credential „StepSales Kampagnen-Import Secret“ (Header Auth) mit einem neuen, eigenen Wert anlegen: **erledigt am 2026-12-24** (von Adel), Header `X-StepSales-Secret`.
3. Workflow anlegen, alle Airtable-Nodes auf „StepSales Airtable“: **erledigt am 2026-12-24** (oben).
4. **Pflicht: nur ein Lauf zugleich.** Zwei gleichzeitige Schreibläufe können dieselbe Kampagne oder dieselben Leitfäden, Lead-Regeln und Aktionen doppelt anlegen: Beide lesen den Bestand, bevor einer schreibt, und Airtable kennt kein eindeutiges Feld. Der Quelltext verhindert das nicht. Der Einstellungsdialog des Workflows in n8n bietet keine solche Grenze (gelesen am 2026-12-24). Die n8n-Doku „Concurrency control“ (gelesen 2026-12-10) nennt nur eine Grenze für die ganze Instanz (`N8N_CONCURRENCY_PRODUCTION_LIMIT`, gilt für alle Läufe aus Webhooks und Triggern, Vorgabe aus) und keine Einstellung je Workflow; die Grenze der Instanz würde auch Agent-Tools und Inbound bremsen und ist deshalb kein Ersatz. Solange es keine technische Sperre gibt: Den Import löst immer nur eine Person aus und wartet die Antwort ab; ein Aufrufer in #220 oder #221 sperrt seinen Knopf, bis die Antwort da ist. Doppelte Datensätze erkennt man daran, dass der nächste Aufruf `kampagnen_id_nicht_eindeutig` meldet.
5. Erster Lauf nur mit `nur_pruefen` = `true`: **erledigt am 2026-12-24** (oben). Schreiblauf mit einer TEST-Datei und zweiter Lauf mit `fehlendes_ergaenzen`: **erledigt am 2026-12-24** (oben). Die acht Testdatensätze sind am selben Tag gelöscht.
6. Ausführungsdaten enthalten die Datei: **erledigt am 2026-12-24**, sie werden für diesen Workflow nicht gespeichert. Folge: Ein Fehler lässt sich nur über die Antwort und das Fehler-Log nachlesen.

## TheirStack-Webhook (2026-12-11, #258)

**Stand (Kommentare in #258 vom 2026-12-22; Workflows in n8n gelesen am 2026-12-25):** Data Table, Credential und beide Workflows sind angelegt. „TheirStack-Eingang“ ist veröffentlicht und lehnt falsch signierte Aufrufe mit `403` ab; „TheirStack-Import“ ist inaktiv. Offen, je mit eigenem „bestätige“: Test mit richtiger Signatur, gespeicherte Suche und Webhook in TheirStack, Config-Zeilen, „TheirStack-Import“ veröffentlichen.

**Zwei Workflows:**

- **„TheirStack-Eingang“** (`src/theirstack-eingang.ts`, von Hand): Webhook ohne Header-Auth (TheirStack kann keinen eigenen Header senden), `rawBody`, Antwort über „Respond to Webhook“. „Sign body“ (Crypto-Node, `hmac`, SHA256, Hex) rechnet über das Binary des Rohtexts mit dem Secret aus der Credential „StepSales TheirStack Webhook Secret“; „Check signature“ vergleicht in fester Laufzeit mit dem Header `X-TheirStack-Signature-256` (`sha256=<hex>`). Falsch oder fehlend → `403`, nichts gespeichert; eine Fehler-Log-Zeile (`warn`) höchstens je Stunde (statische Daten des Workflows), damit falsche Aufrufe keine Airtable-Anfragen verbrauchen. Gültig → „Puffer prüfen“ (Ereignis-`id` schon da?) → „Ereignis speichern“ → `200`. Schon da → `200` ohne Speichern. Speichern gescheitert → `500`, TheirStack wiederholt. Signiert, aber ohne lesbare `id` oder Art: gespeichert unter `hmac-<32 Zeichen der Prüfsumme>`, damit TheirStack nicht zwei Tage lang wiederholt; der Import meldet es.
- **„TheirStack-Import“** (`src/theirstack-import.ts`, erzeugt aus `templates/theirstack-import.template.ts` mit lead-core und theirstack-core): stündlich höchstens 100 offene Ereignisse, älteste zuerst. Ohne offenes Ereignis endet der Lauf vor dem ersten Airtable-Node (0 Anfragen). `job.new` → `mapTheirStackItem` → `normalizePosting` → `groupCompanies`, gespeichert wie in „Lead-Quellen (TheirStack)“ (gleiche Felder, Datensatz als Anhang, `hiring_team` nur im eigenen Feld). Ein Quell-Lauf je Fundort und Import (`<fundort>:tswh-<Zeit>`, `Topf` = `Webhook`, `Credits verbraucht` = gespeicherte `job.new` dieses Fundorts). LinkedIn-Anzeigen mit erlaubtem Portal in der anderen Adresse werden mit Fehler gespeichert (bezahlt), ohne erlaubtes Portal gar nicht (keine gültige `Quelle`); die Übersicht zählt sie.
- **`job.closed`**: geschlossen ist der Endzustand. Der Import liest dazu alle `job.closed` im Puffer, auch verarbeitete. Eine gespeicherte Anzeige mit `Quell-ID` `ts-<id>` bekommt `Online` aus; ein späteres `job.new` derselben Anzeige schaltet sie nicht wieder an (auch wenn Airtable schon `Online` = aus zeigt). `job.closed` für eine noch unbekannte Anzeige ist kein Fehler.
- **Jede Stufe genau einmal:** Jede Vorbereitung gibt ihre Zeilen oder ein Kennzeichen `_skip` aus; das IF danach schickt entweder alle Zeilen in den Schreib-Node oder das Kennzeichen daran vorbei. So läuft „Firmen neu lesen“ und „Stellenanzeigen speichern“ nie doppelt (anders als in „Lead-Quellen“, wo bekannte und neue Firmen im selben Lauf beide Zweige auslösen). Erst nach allen Schreibschritten werden die Ereignisse als verarbeitet markiert; bricht ein Lauf vorher ab, nimmt der nächste sie wieder (Upsert über `Anzeigen-Key`, kein zweiter Anhang). Scheitert das Hochladen eines Datensatzes, bleibt sein Ereignis offen, und der nächste Lauf lädt ihn erneut (Graphify, PR #349).
- **Grenze der Dubletten-Prüfung im Eingang:** Prüfen und Speichern sind zwei Schritte; die Data Table kennt keinen eindeutigen Schlüssel. Kommen zwei Zustellungen derselben `id` gleichzeitig, können zwei Zeilen entstehen. Wiederholungen kommen laut Doku stündlich, gleichzeitig ist also selten; der Import nimmt jede `id` und jede Anzeige trotzdem nur einmal, und „Puffer markieren“ setzt alle Zeilen derselben `id`.
- **Überwachung (täglich):** `theirstack_min_credits` (Guthaben darunter oder nicht lesbar), `theirstack_max_tage_ohne_ereignis` (letztes Ereignis im Puffer älter). Beide **offen, ohne Wert = Prüfung aus**; Treffer als Fehler-Log `error` mit Datum im Kurztext (Upsert, eine Zeile je Tag), „Alert“ meldet sie. `theirstack_puffer_tage` (offen, leer = nichts löschen) löscht verarbeitete Puffer-Zeilen, nie `job.closed` (nur `id` und `closed_at`, damit ein spätes `job.new` die Anzeige nicht wieder öffnet; Graphify, PR #349).

- **Fehlgeschlagene Zustellungen (täglich):** mit `theirstack_webhook_id` (offen, wird beim Anlegen des Webhooks bekannt) liest der Lauf `GET /v0/webhooks/{id}/events?status=FAILED&limit=100` (Credential „Theirstack“). Jede Zustellung mit Status `FAILED` ergibt eine Fehler-Log-Zeile `error` mit Zahl, Antwortcodes und letztem Zeitpunkt; ohne ID keine Anfrage an TheirStack.

**Gegen die TheirStack-Doku geprüft am 2026-12-11** (nach Freigabe des Hosts durch Adel): „Verify webhook signatures“ (Header `X-TheirStack-Signature-256`, `sha256=<hex>`, HMAC über den rohen Body, Vergleich in fester Laufzeit, `403`, Testwerte), „Receive TheirStack events in your webhook endpoint“ (Umschlag `{ id, type, version, payload }`, Header `TheirStack-Version`, jeder `2xx` ist Erfolg, 5 Sekunden, Wiederholung stündlich 2 Tage, mindestens einmal, Dubletten über die Ereignis-`id` und `(type, payload.id)`, Reihenfolge nicht garantiert, `job.closed` ist Endzustand), „Job.Closed“ (`payload` = `id`, `closed_at`), „Test and recover webhook deliveries“ (Testereignis mit `id` 1, signiert), API „List Webhook Events“ (OpenAPI: Liste von `WebhookEvent` mit `status`, `response_status_code`, `response_body`, `triggered_at`). Offen in n8n: Feldname des HMAC-Secrets in der Credential vom Typ „Crypto“ und ob eine Zeile der Data Table den ganzen Anzeigentext fasst (bis 95.000 Zeichen).

**Vorschläge im Code, Wert entscheidet Denis oder Adel:** Zeitplan des Imports (stündlich, Minute 7) und der Überwachung (06:41), höchstens 100 Ereignisse je Lauf, Name der Data Table.

**Live-Schritte, jeder mit eigenem „bestätige“:**
1. Erledigt am 2026-12-22. Data Table „StepSales TheirStack-Puffer“ anlegen: `event_id`, `event_type`, `job_id`, `body` (Text), `received_at` (Datum), `processed` (Ja/Nein), `processed_at`, `result`.
2. Erledigt am 2026-12-22. Credential „StepSales TheirStack Webhook Secret“ (Crypto, HMAC-Secret, mindestens 16 Zeichen, erzeugt, nur dort und im TheirStack-Webhook).
3. Erledigt am 2026-12-22. Beide Workflows anlegen (inaktiv), Credentials prüfen (n8n setzt fremde ein), Versions-Diff gegen `main`.
4. Teilweise erledigt am 2026-12-22 (falsch signiert → `403`), der Rest ist offen. Signaturtest gegen den Testpfad: richtig signiert → `200`, falsch → `403`, zweimal dieselbe `id` → eine Zeile.
5. In TheirStack: gespeicherte Suche (Skill `stepsales-theirstack-suche`), Webhook mit `max_events_per_day`, `listening_start_time` = jetzt, Secret; `test_webhook` → `200` in unter 5 Sekunden.
6. `theirstack_webhook_id` eintragen; Schwellen nur nach Entscheidung; „Eingang“ veröffentlichen (erledigt am 2026-12-22), dann „Import“.

**Rückweg:** Webhook in TheirStack auf inaktiv (Kosten beim Wiedereinschalten beachten, `skip_events_while_inactive`), „Eingang“ unveröffentlichen (TheirStack bekommt dann 404 und wiederholt 2 Tage), „Import“ unveröffentlichen. Im Puffer bleibt alles erhalten.

## Angebot aus Kanälen (2026-12-08, #136 Schritt 5)

**In n8n übernommen am 2026-12-08** („bestätige“ von Adel), beide Workflows weiter inaktiv: „Zahlung“ (neuer Node „Invoice: items“, „Invoice: prepare“ neu, „Stripe: add item“ je Position, „Stripe: finalize invoice“ `executeOnce`), danach „Agent-Tools“ (neuer Node „Offer: find channels“ mit Credential „StepSales Airtable“, „Offer: calculate“ und „Follow-up: prepare“ neu; Gruppe `create_offer` neu angelegt). Manuell geprüft mit Test-Lead: `create_offer` mit zwei Kanälen → 686 € Liste, 5 % → 651,70 €, `Kanäle` und `Positionen` gesetzt (Ausführung 144289); `send_followup` offer → Mail mit beiden Kanälen an die Testadresse (144290); `send_payment_link` → `payment_not_enabled`, weil `payment_enabled=false` (144293). Gefunden im Test: Laufzeit doppelt, wenn der Kanalname sie schon enthält („60 Tage, 60 Tage“); behoben in #192 und in n8n übernommen. **Testrechnung am 2026-12-08** (`payment_enabled` nur für den Test auf `true`, danach sofort wieder `false`): `send_payment_link` (Ausführung 144371, Zahlung 144372) → Stripe-Testrechnung SA-0003 mit drei Positionen: stellenanzeigen.de 60 Tage 630,00 €, Kleinanzeigen + Google for Jobs 30 Tage 56,00 €, Rabatt 5 % −34,30 €; netto 651,70 €, USt 19 % 123,82 €, gesamt 775,52 €. Laufzeit nicht doppelt. Agent-Tools-Ausführung 144371 erfolgreich nach 10 s, Antwort `ok: true`, `status: sent`, Betrag 775,52 €, fällig 2026-12-22.

Ursprünglicher Stand des Quelltexts: Die Felder `Angebote.Kanäle` und `Angebote.Positionen` sind seit 2026-12-08 in Airtable angelegt (`airtable/schema.md`).

| Workflow | Was im Quelltext neu ist |
| --- | --- |
| Agent-Tools (`src/agent-tools.ts`) | `create_offer` nimmt `package_id` **oder** `kanal_ids` (1–3); neuer Node „Offer: find channels“ (aktive Kanäle, mit Einkauf) zwischen „Offer: find package“ und „Offer: calculate“; Preis je Kanal wie `kanaele_empfehlen`, Rabatt ≤ `Config.kanal_max_rabatt_prozent`; schreibt `Kanäle` und `Positionen` statt `Paket`. „Follow-up: prepare“ füllt `{{paket}}` und `{{leistungen}}` aus `Positionen` (ein Kanal je Zeile mit Laufzeit und Preis netto). |
| Zahlung (`src/zahlung.ts`) | „Invoice: prepare“ liefert `items` statt `item_form`: eine Rechnungsposition je Kanal, Rabatt als Minus-Position, Summe = Endpreis (sonst `price_mismatch`); Paket-Angebote weiter mit einer Position. Neuer Node „Invoice: items“ vor „Stripe: add item“ (läuft je Position, eigener Idempotency-Key; die erste behält `-item`). „Stripe: finalize invoice“ läuft einmal (`executeOnce`). |

Übernahme, jeder Schritt mit eigenem „bestätige“: 1. Felder in Airtable (erledigt 2026-12-08), 2. „Zahlung“, 3. „Agent-Tools“, 4. Agents deployen (Tool `create_offer` mit `kanal_ids`), Prompt erst mit dem Prompt-PR für Denis. Nicht geprüft: `validate_workflow` in n8n; ob Stripe eine negative Rechnungsposition mit `default_tax_rates` so rechnet wie erwartet (Testrechnung bei der Übernahme).

## Credentials (vom Owner in n8n anzulegen)

Stand #335 (2026-12-11): Adel hat die vorhandenen n8n-Namen „StepSales LiveKit“ (Dispatcher und LiveKit-Ereignisse) und „StepSales Stripe Test“ (Zahlung, Testmodus) als kanonische Namen akzeptiert. Quelltext und Stripe-Test-Runbook verwenden diese Namen. Historische Abgleichsberichte oben beschreiben den damaligen Stand. Keine Credential umbenannt, kein Workflow geändert oder aktiviert. Die in #335 verlangte Entscheidung von Denis im Issue bleibt separat nachzuweisen. Stripe Live (#122) und Kampagnen-Deploy (#281) gehören nicht zu dieser Änderung.

Lesender Abgleich mit `compare_export.mjs` am 2026-12-11 (#335): Zahlung (Version `8f316a2c-1129-4de3-a441-891bd03ff283`) vollständig gleich, 21/21 Code-Nodes. LiveKit-Ereignisse (Version `f17c95fd-dd16-4573-a13e-546bd8ebfc03`): keine Credential-Abweichung, 8/8 Code-Nodes gleich; nur die Notiz unterscheidet sich, weil der Credential-Name dort im Quelltext ebenfalls korrigiert ist. Dispatcher zusätzlich geprüft: keine Credential-Abweichung; übrige Abweichungen bleiben bei #281. Alle drei Workflows waren inaktiv; Exporte nur außerhalb des Repos abgelegt.

Erneut gelesen am 2026-12-14, 14:44 Uhr (#335, `main` `450a081`): `list_credentials` und die drei Definitionen. Ergebnis unverändert, keine Abweichung bei „Credentials“ in LiveKit-Ereignisse, Zahlung und Dispatcher (Tabelle „Abgleich Gruppen und Credential-Namen“). Die übrige Doku nennt seitdem dieselben Namen: `SECURITY.md`, `docs/technik/03-workflows.md`, `docs/technik/07-betrieb-und-einrichtung.md`, `docs/contracts/zahlung.md`. ADR-0020 und die Abgleichsberichte behalten den alten Namen als damaligen Stand.

| Name in n8n | Typ | Wofür | Hinweis |
| --- | --- | --- | --- |
| StepSales Airtable | Airtable Personal Access Token | alle Airtable-Nodes | Token **nur** für Base `appLXW1HK6fe213yO`, Scopes `data.records:read`, `data.records:write` |
| StepSales Airtable | Airtable Personal Access Token | Lead-Quellen (angelegt 2026-11-30, `4mKooIbYfKHIPPlE`) | seit 2026-12-08 in allen StepSales-Workflows |
| StepSales Tools Secret | Header Auth | Webhook „Tool call“ | Name `X-StepSales-Secret`, Wert = `N8N_TOOLS_WEBHOOK_SECRET` des Agents |
| StepSales Scraping Secret | Header Auth | Webhook „Start per Webhook“ in „Lead-Quellen (TheirStack)“ (#217, #465) | angelegt am 2026-12-17 von Adel (`mpFv9uTaAGHnP9Go`, in n8n gelesen) und am Node gesetzt. Name `X-StepSales-Secret` (Auftrag Denis zu #465, 2026-12-15), eigener Wert, nicht der von „StepSales Tools Secret“ |
| StepSales TheirStack Webhook Secret | Crypto (HMAC-Secret) | „Sign body“ in „TheirStack-Eingang“ (#258) | angelegt am 2026-12-22 von Denis (`jyJlFTFLjzNyttE1`, laut #258). Derselbe Wert wie das `secret` des Webhooks in TheirStack; nicht der API-Schlüssel („Theirstack“) |
| StepSales Kampagnen-Import Secret | Header Auth | Webhook „Import-Aufruf“ (#245) | Angelegt am 2026-12-24. Header `X-StepSales-Secret`, eigener Wert, nicht der von „StepSales Tools Secret“ |
| StepSales Gmail | Gmail OAuth2 | Mail senden, Fehler-Stopp-Alarm | Konto laut `Config.absender_adresse` |
| StepSales Google Calendar | Google Calendar OAuth2 | `schedule_second_call` | Kalender laut `Config.kalender_id` |
| StepSales Stripe Test | Stripe API | Zahlung: alle acht Stripe-Nodes | Nur Testmodus; Stripe Live bleibt #122 |
| StepSales Stripe Webhook Test | Crypto (HMAC-Secret) | „Sign payload“ in „Zahlung“ (#232) | angelegt am 2026-12-22 (Denis), noch nicht mit einer Zustellung geprüft. Signing Secret des Webhook-Endpunkts im Testmodus (`whsec_…`), nicht der API-Schlüssel; Anleitung: [Runbook](../../docs/runbooks/stripe-test.md), Abschnitt 3 |
| StepSales LiveKit | JWT (Passphrase, HS256) | Dispatcher-Token für `CreateDispatch` und Signaturprüfung in LiveKit-Ereignisse | Secret = API-Secret des LiveKit-Projekts StepSales |

**Achtung:** Beim Anlegen hat n8n den Airtable-Nodes automatisch die Credential „Airtable – Lina Outbound“ und dem Token-Node „LiveKit lina-oai“ zugewiesen. Beide gehören zu anderen Projekten. Ein Testlauf hat gezeigt, dass der Lina-Token keinen Zugriff auf die StepSales-Base hat (403). Vor jeder Aktivierung müssen alle Nodes auf die StepSales-Credentials umgestellt werden (Schritt 2).

## Neue Config-Schlüssel (in Airtable `Config` anzulegen)

| Schlüssel | Pflicht | Bedeutung |
| --- | --- | --- |
| `livekit_api_key` | ja, für den Dispatcher | API-Key-ID des LiveKit-Projekts (kein Secret). Fehlt sie, bricht der Dispatcher mit Fehler ab. |
| `livekit_http_url` | nein | Standard `https://stepsalesv2-walghbs5.livekit.cloud`. Nur `https://<projekt>.livekit.cloud`; bei jedem anderen Wert bricht „Gate“ ab und es wird nicht gewählt (#232) |
| `sperrtage` | nein | Tage ohne Anrufe, `YYYY-MM-DD,YYYY-MM-DD` (z. B. Feiertage). Ungültiger Eintrag → „Gate“ bricht mit Fehler ab (#508, Quelltext, noch nicht in n8n) |
| `max_parallel_hard_limit` | nein | Obergrenze für `max_parallel_calls`, Standard 3, im Code nie über 20 (#59, ADR-0020) |
| `alarm_email` | nein | Empfänger der Fehler-Stopp-Mail; sonst `absender_adresse` |
| `suchbegriffe_automatik_aktiv` | nein | Nur `true` lässt „Vorschlag umsetzen“ schreiben; sonst Probelauf (#205). Angelegt 2026-12-10 mit `false` |
| `suchbegriffe_max_aenderungen_monat` | nein | Standard 8 (1–50): Änderungen an Suchbegriffen je Kalendermonat. Angelegt 2026-12-10 mit `8` |
| `suchbegriffe_max_je_regel` | nein | Standard 50 (1–200): verschiedene Suchbegriffe je Lead-Regel. Angelegt 2026-12-10 mit `50` |
| `theirstack_min_credits` | nein | Schwelle für das TheirStack-Guthaben (#258). **Offen**, kein Standard: leer = Prüfung aus |
| `theirstack_max_tage_ohne_ereignis` | nein | Tage ohne Webhook-Ereignis bis zur Meldung (#258). **Offen**, leer = Prüfung aus |
| `theirstack_webhook_id` | nein | ID des Webhooks in TheirStack für die Prüfung fehlgeschlagener Zustellungen (#258). **Offen**, leer = keine Abfrage |
| `theirstack_puffer_tage` | nein | Tage, nach denen verarbeitete Puffer-Zeilen gelöscht werden (#258). **Offen**, leer = nichts löschen |

## Aktivierung (erst nach „bestätige“, Stufe 4)

1. Credentials oben anlegen; Config-Schlüssel `livekit_api_key` eintragen; `mail_signatur` füllen (sonst blockiert jede Mail). Ohne Gmail- und Google-Calendar-Credential lehnt n8n das Veröffentlichen von Fehler-Stopp und Agent-Tools ab (geprüft 2026-12-02).
2. In allen sechs Workflows die Credentials auf die StepSales-Credentials umstellen und prüfen, dass keine Lina-Credential mehr zugewiesen ist.
3. Fehler-Stopp veröffentlichen.
4. Fehler-Stopp als Error-Workflow bei Agent-Tools, Dispatcher und Ergebnisabgleich setzen.
5. Mail senden und Agent-Tools veröffentlichen. Webhook-URL `https://n8n.activi.io/webhook/stepsales-tools` als `N8N_TOOLS_WEBHOOK_URL` beim Agent setzen.
6. Tools mit echtem Aufruf prüfen (Testdaten-Lead, siehe unten).
7. Ergebnisabgleich und Follow-up-Sequenz veröffentlichen.
8. Dispatcher veröffentlichen – `dial_enabled` bleibt `false`, bis der erste Testanruf freigegeben ist ([Kill-Switch-Runbook](../../docs/runbooks/kill-switch.md)).

## Geprüft (Stufe 3, mit Pin-Daten, ohne Airtable-Zugriff)

| Workflow | Fall | Ergebnis |
| --- | --- | --- |
| Agent-Tools | `create_offer` 15 % bei Max 10 % | `discount_too_high`, nichts geschrieben |
| Agent-Tools | `create_offer` 5 % mit Begründung | Endpreis 1415,50 €, Angebot-ID = Idempotency-Key, Lead → `proposal_pending` |
| Agent-Tools | `log_call_outcome` `dnc_requested` | Anruf gespeichert, Lead `dnc`, DNC an, Wählbar aus |
| Agent-Tools | falscher Idempotency-Key | 400 `bad_request` |
| Agent-Tools | `get_packages` | aktive Pakete, Rabattgrenze 10 % als Fallback |
| Agent-Tools | `qualify_lead` | Score 95 nach v1-Regeln, Status `qualified`, `current_channels` als ignoriert gemeldet |
| Agent-Tools | `schedule_second_call` | Termin in Anrufzeiten, Lead `second_call_scheduled`, Nächster Versuch = Termin |
| Agent-Tools | `send_followup` offer | Variablen korrekt (Preis „1.415,50 €“), Angebot → `sent` |
| Mail senden | Signatur leer | blockiert `placeholder_missing: signatur` |
| Mail senden | Signatur gesetzt | Betreff/Text vollständig gerendert |
| Dispatcher | `dial_enabled = false` | Lauf endet im Gate, keine weiteren Zugriffe |
| Dispatcher | Zweittermin + Neu-Lead + ungültige Nummer | Zweittermin zuerst (mit Gesprächsstand), ungültige Nummer übersprungen, A/B gesetzt |
| Follow-up-Sequenz | drei Angebote | FU2 fällig, zu frisch → nichts, abgelaufen → FU2 übersprungen, FU3 |
| Ergebnisabgleich | zwei hängende Anrufe, ein Lead | beide `failed`, Lead einmal gesperrt |
| Agent-Tools | `schedule_second_call` ohne `topic` | `topic_missing` |
| Mail senden | Wiederholung, FU-ID `planned` < 5 Min. | `status: sending`, kein zweiter Versand |
| Ergebnisabgleich | Zweittermin ohne / mit Gespräch | `rescheduled` + Lead gesperrt / `done` |

Noch nicht geprüft: echte Airtable-, Gmail-, Kalender- und LiveKit-Aufrufe (fehlende Credentials, Stufe 4).
