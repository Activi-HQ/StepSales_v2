# Vertrag: Agent → n8n-Tools-Webhook

Ein Webhook für alle Tools ([ADR-0005](../adr/0005-agent-tools-ueber-einen-n8n-webhook.md)).
Implementierung Agent-Seite: `agent/src/stepsales_agent/n8n_client.py`, `sales_agent.py`.

## Request

`POST {N8N_TOOLS_WEBHOOK_URL}` (https)

| Header | Wert |
| --- | --- |
| `X-StepSales-Secret` | `N8N_TOOLS_WEBHOOK_SECRET` – n8n (Header-Auth) lehnt ohne gültiges Secret mit 4xx ab |
| `Idempotency-Key` | `<call_id>:<tool>:<seq>` – bei Wiederholung identisch; n8n führt denselben Schlüssel nur einmal aus |

```json
{"tool": "create_offer", "call_id": "call-…", "lead_id": "rec…", "agent": "stepsales-gemini",
 "seq": 3, "args": {"kanal_ids": ["recTESTKANAL0001"], "discount_percent": 5, "discount_reason": "…"}}
```

`args` enthält nur Felder, die im Gespräch genannt wurden (`null` wird nicht gesendet).

## Response

| Fall | Status | Body |
| --- | --- | --- |
| Erfolg | 200 | `{"ok": true, "data": {…}}` |
| Fachliche Ablehnung | 200 | `{"ok": false, "error": {"code": "…", "message": "…"}}` |
| Auth/Schema-Fehler | 4xx | `{"ok": false, "error": {"code": "bad_request", …}}` bei Schemafehlern – Agent wiederholt nicht |
| Technischer Fehler | 5xx | Agent wiederholt einmal (`send_payment_link` nie), dann „unklar“, siehe unten |

Timeout Agent-Seite: `STEPSALES_TOOLS_TIMEOUT_S` (Default 8 s), `send_payment_link` 30 s.

**Unklarer Ausgang (#639, Entscheidung Denis, 2026-12-22, 17:09 Uhr):** Nach Zeitüberschreitung, Verbindungsabbruch, 5xx, unlesbarer Antwort oder `status: sending` kann n8n die Aktion ausgeführt haben. Die Agentin behauptet dann weder Erfolg noch Fehlschlag, sondern sagt, dass die Bestätigung fehlt, und bittet bei Mail oder Rechnung um einen Blick ins Postfach. Der Agent-Code löst danach im selben Gespräch dieselbe Mail (auch an eine andere Adresse), dieselbe Rechnung, dasselbe Angebot und jeden weiteren Zweittermin nicht mehr aus (`ONCE_TOOLS`); eine unklare Mail zählt zur Obergrenze. „Nichts wurde gespeichert oder gesendet“ gilt nur ohne Verbindung oder bei 4xx.

## Tools

| tool | args | data (mind.) | n8n-Regeln |
| --- | --- | --- | --- |
| qualify_lead | active_hiring, roles_hiring_for[], number_of_roles, urgency, timeline, current_channels, budget_signal, interest_level, decision_role, contact_name, contact_role | lead_id, score, status | nur gesendete Felder ändern; Score wie v1; kein Status-Downgrade |
| create_offer | kanal_ids (1–3 aus `kanaele_empfehlen` oder `kanal_suchen`), discount_percent, discount_reason; `package_id` ist nicht mehr erlaubt | offer_id, package_name (Namen mit „ + “), positionen (kanal_id, name, laufzeit_tage, preis_netto), list_price, discount_percent, final_price, valid_until | #440: nur noch Kanal-Positionen; `package_id` → `package_not_supported`; Preis je Kanal = `Kanäle.Verkaufspreis netto`, Summe = Listenpreis; Rabatt nur bis zum erlaubten Wert für diesen Lead (der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`; fehlt einer = keiner) und nie unter `Einkauf netto`, bei mehreren Kanälen der kleinste Wert: darüber → `discount_too_high`, ist er 0 → `discount_not_allowed`; mit Rabatt ist `discount_reason` Pflicht; doppelt oder > 3 → `kanal_ids_invalid`, inaktiv, ohne Marktpreis/Verkaufspreis oder Verkaufspreis unter Einkauf → `kanal_not_found`. Gespeichert in `Angebote.Kanäle` und `Angebote.Positionen` (JSON, Preise zum Zeitpunkt des Angebots) |
| send_followup | email, email_confirmed, followup_type (offer/recap/material), offer_id, summary, agreed_next_contact, kanal_ids (Pflicht bei `material`: 1–3 aus `kanaele_empfehlen` oder `kanal_suchen`, #627) | fu_id, status | nur mit `email_confirmed=true` (sonst `email_not_confirmed`, #523); Vorlage + Config ([ADR-0010](../adr/0010-mail-und-kalender-konfigurierbar.md)); Vorlage der Kampagne des Leads, sonst die allgemeine (#231); Platzhalter fehlt → `ok:false` |
| schedule_second_call | start_iso, topic (Pflicht), email, email_confirmed | termin_id, start | mit `email` nur zusammen mit `email_confirmed=true` (sonst `email_not_confirmed`, kein Termin; #523); eine Wiederholung mit gleicher Aufruf-ID behält die eingetragene Zeit; Kalender laut Config; Zeit in Anrufzeiten; Lead-Status `second_call_scheduled` |
| save_billing_address | company_name, street, postal_code, city, confirmed | lead_id, company_name, street, postal_code, city | nur mit `confirmed=true` (sonst `address_not_confirmed`); alle vier Angaben Pflicht, PLZ fünf Ziffern (sonst `address_incomplete`); schreibt die Rechnungsfelder am Lead ([ADR-0025](../adr/0025-rechnungsanschrift-im-gespraech.md)) |
| send_payment_link | offer_id, email, email_confirmed, purchase_confirmed | payment_ref, status (`sent`; `already_sent` nur, wenn der frühere Versand in Follow-ups belegt ist, sonst `invoice_send_failed`), invoice_number, amount, due_date | solange `Config.payment_enabled` ≠ `true`: `ok:false`, code `payment_not_enabled`, ohne Aufruf von „Zahlung“. Danach: nur mit `purchase_confirmed=true` (sonst `purchase_not_confirmed`) und `email_confirmed=true` (sonst `email_not_confirmed`, #523); nur Angebot dieses Leads; nicht bei DNC; nur mit Rechnungsanschrift am Lead, die `save_billing_address` als bestätigt gespeichert hat (`Rechnungsanschrift bestätigt am` gesetzt; sonst `billing_address_missing`); Stripe-Rechnung, die Stripe selbst verschickt ([ADR-0024](../adr/0024-rechnungsversand-durch-stripe.md), [Vertrag Zahlung](zahlung.md)); Lead `payment_pending`. Der Link zur Bezahlseite geht nicht an den Agenten |
| kanaele_empfehlen | branche, region, dringlichkeit (niedrig/mittel/hoch, Standard mittel), budget (EUR netto, optional), berufsfeld (optional, einer von 13 Werten; unbekannt = nicht genannt) | kanaele[≤3]: kanal_id, name, art, laufzeit_tage, preis_netto, max_rabatt_prozent (für diesen Lead; 0 = kein Rabatt; nur für die Agentin, #460), pitch, leistungen (Liste, ≤5, sonst `[]`), aussagen (≤2, je text, art, quelle; sonst `[]`), warum, aktion (name, prozent, gueltig_bis oder null; #213), mit Schalter dazu listenpreis_anbieter_netto und ersparnis_prozent; regel (Name der getroffenen Empfehlungsregel oder null, nur zur Auswertung); hint; bei leerem Ergebnis `guenstigster` (gleiche Schlüssel) | #136 Schritt 4. Nur aktive Kanäle mit Einkauf > 0, Marktpreis (`Listenpreis SC`) > 0 und `Verkaufspreis netto` ≥ Einkauf (#460). Preis = `Verkaufspreis netto`, genau wie eingetragen; der Einkauf verlässt n8n nie, der Marktpreis nur mit Schalter (siehe unten). `aktion` ist seit #460 immer null. Kein Kanal übrig → `no_channels`; budget ≤ 0 → `invalid_budget`. Rangfolge: Treffer von Branche/Region in „Empfehlen wenn“ (stark) bzw. Name/Art/Enthält (schwach), Regionalportal nur bei passender Region, bei „hoch“ leichter Vorzug für Programmatic/Social/Bundle; Gleichstand → günstiger zuerst. Im Prompt noch nicht genannt (Prompt-PR für Denis, #136 Schritt 5). **#438 (ADR-0038, Schritt A):** `leistungen` = `Kanäle.Leistungen`, eine Tatsache je Zeile; `Enthält` geht weiter nicht an die Agentin. `aussagen` kommen nur aus der Tabelle `Marketing-Aussagen`, siehe unten. |
| kanal_suchen | suchbegriff (Pflicht, 2–80 Zeichen, nur der Name), berufsfeld, region (beide optional, für die Alternative) | gefunden; treffer[≤3]: name, anbietbar, enthalten_in (anbietbare Bundles: kanal_id, name, preis_netto), bei anbietbaren zusätzlich alle Schlüssel aus `kanaele_empfehlen` und bei Bundles bestandteile (Namen); alternative (ein Kanal wie in `kanaele_empfehlen` oder null); hint | nur lesend; siehe „Suche nach einem Kanal“ unten. Suchbegriff fehlt, zu kurz oder zu lang → `invalid_query`; gar kein Kanal anbietbar → `no_channels` |
| log_call_outcome | outcome, summary, next_step, objection_type, interest_level, callback_iso, confidence, technical, human_requested (#637), open_questions (#611) | stored; human_requested, wenn gespeichert | genau ein Ergebnis je call_id, Ausnahme `dnc_requested`: stuft ein schon gespeichertes Ergebnis hoch (Antwort `upgraded_from`) und trägt `DNC` nach, wenn das Lead-Update vorher gescheitert war (#516); `dnc_requested` → `DNC`=an; `technical:true` = Code-Fallback; `callback_iso` siehe unten; `open_questions` optional: Liste von 0 bis 5 Fragen, die die Agentin nicht beantworten konnte, ohne Namen, Nummern oder Links; E-Mail-Adressen bleiben im Klartext; leer oder weggelassen erlaubt. Agent und n8n begrenzen auf 5 Fragen mit insgesamt höchstens 10.000 Zeichen, entfernen Links (auch nackte Domains) und Telefonnummern; n8n speichert sie in `Anrufe.Offene Fragen` (eine je Zeile). Der Tagesbericht nennt neue Fragen einmal, höchstens 10, vollständig |
| report_error (#697) | errors (Liste, ≤10 Texte), test | stored | **kein** Modell-Tool: Der Agent-Code schickt nach dem Auflegen die gesammelten Log-Einträge der Stufe Fehler, nur fester Meldungstext und Name des Fehlertyps, ohne eingesetzte Werte. Zweigt vor „Load config“ ab; `lead_id` darf leer sein. Text ab „: “, ab Zeile 2 und in '…' wird verworfen. Ein Eintrag je `call_id` und `seq` im `Fehler-Log` (Stufe `error`, Quelle `agent`), den „Alert“ meldet. Scheitert das Schreiben, kommt `stored: false`; der Lauf bricht nicht ab, damit der Fehler-Stopp das Wählen nicht abschaltet |
| report_call_quality (#313) | livekit_session_id (optional), response_ms_median (optional), response_ms_max (optional), response_ms_count, assistant_messages, overlaps, tool_errors, tool_failures | stored | **kein** Modell-Tool: Der Agent-Code schickt am Gesprächsende nur Zahlen und die LiveKit-Session-ID. Zweigt vor „Load config“ ab; `lead_id` darf leer sein (unbekannter Anrufer). Sucht den Anruf über `Call-ID` und schreibt acht Felder in `Anrufe`; ohne Anruf oder bei Schreibfehler `{"ok":true,"data":{"stored":false}}`, der Lauf bricht nicht ab (kein Fehler-Stopp). Gehört der Anruf zu einem anderen als der mitgeschickten `lead_id`, kommt wie bei den anderen schreibenden Tools `call_lead_mismatch` (`ok:false`), bevor ein Feld geschrieben wird. Ohne `lead_id` (unbekannter Anrufer) werden die Kennzahlen auch dann geschrieben, wenn der Anruf bereits einem Lead zugeordnet ist. Siehe „Gesprächsqualität“ unten |

`outcome`-Werte = `Anrufe.Ergebnis` (airtable/schema.md). Technische Werte vom Code: `no_answer` (auch SIP 486 besetzt / 603 abgelehnt, Code im `summary`), `voicemail`, `failed`.
Nie ein Agent-Tool: Zahlung als bezahlt markieren ([ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).

## Gesprächsqualität am Gesprächsende: `report_call_quality` (#313)

**In n8n und im Agent seit 2026-12-24 live; im Web-Test simuliert, also noch ohne echte Werte.** Kein Modell-Tool und keine Prompt-Änderung: Der Agent-Code bildet die Kennzahlen am Gesprächsende und schickt sie über denselben Tools-Webhook und ToolsClient (Idempotency-Key `<call_id>:report_call_quality:<seq>`, seq fortlaufend je Anruf). `log_call_outcome` läuft meist mitten im Gespräch; der passende Ort ist `on_session_end` (`session_tags.py`). Der Tools-Client ist dort noch offen und wird erst danach in `on_shutdown` geschlossen. Scheitert die Meldung, wird sie geloggt und verschluckt; das Gespräch und die Session Tags laufen weiter.

**Argumente (`args`) – nur Zahlen und Session-ID:**

| Schlüssel | Typ | Quelle / Regel |
| --- | --- | --- |
| `livekit_session_id` | Text, optional | `SessionReport.room_id` = `ctx.job.room.sid` (`job.py:473`), Format `RM_[A-Za-z0-9_-]{1,64}`; ein anderer Wert wird nicht gesendet. Nicht der Raumname (`ctx.room.name`). |
| `response_ms_median` | ganze Zahl ≥ 0, optional | Median der `e2e_latency` (Sekunden → ms, gerundet) über alle Antworten mit Messwert. **Fehlt ohne Messwert, ist nie 0.** |
| `response_ms_max` | ganze Zahl ≥ 0, optional | Größte `e2e_latency` in ms. **Fehlt ohne Messwert, ist nie 0.** |
| `response_ms_count` | ganze Zahl ≥ 0, Pflicht | Zahl der Antworten mit `e2e_latency`; 0 heißt: kein Messwert. |
| `assistant_messages` | ganze Zahl ≥ 0, Pflicht | Zahl der `ChatMessage` mit `role="assistant"` im Session-Bericht (`report.chat_history.items`). |
| `overlaps` | ganze Zahl ≥ 0, Pflicht | Wie oft die Person zu sprechen beginnt (`user_state_changed` auf `speaking`, vorher nicht `speaking`), während die Agentin spricht (`agent_state_changed` zuletzt `speaking`). Aus Code-Zustand (`CallState.overlaps` in `main.py`) gezählt. **Eine Überlappung, keine bewiesene Unterbrechung:** Bei GPT-Live wertet das SDK Dazwischenreden nicht als Unterbrechung (`agent_activity.py:2337-2339, 2515-2518`); `ChatMessage.interrupted` wäre fast immer falsch. |
| `tool_errors` | ganze Zahl ≥ 0, Pflicht | Zahl der `FunctionCallOutput` mit `is_error = true` in `report.chat_history.items`, auch fachliche Ablehnungen (`ToolError`). |
| `tool_failures` | ganze Zahl ≥ 0, Pflicht | `CallState.tool_failures` (`sales_agent.py`): Webhook nicht erreichbar oder technischer Fehler nach Wiederholung. |

Die SDK-Felder wurden gegen das installierte `livekit-agents` 1.8.13 unter `agent/.venv` geprüft (`ChatMessage.metrics` mit `e2e_latency`, `ChatMessage.role`, `FunctionCallOutput.is_error`, `SessionReport.room_id` und `chat_history`). Die Vorprüfung aus dem Issue (Kommentar vom 2026-12-22) belegt: GPT-Live liefert `e2e_latency` im Agent-Prozess, aber nur für Antworten mit vorausgehender unbeantworteter Nutzeräußerung; Begrüßung und Folgeantworten ohne neue Äußerung haben keinen Wert. Das 95. Perzentil je Anruf entfällt bewusst; es wäre erst je Kampagne sinnvoll. Es werden **keine Gesprächsinhalte, Namen, Nummern, Lead- oder Anruf-IDs in `args`** gesendet (nur die bestehenden Umschlagfelder `call_id`, `lead_id`, `agent`, `seq`).

**n8n (Stufe 3, Quelltext):** `Validate request` kennt `report_call_quality`; `lead_id` darf bei diesem Tool (wie bei `report_error`) leer sein. Der Zweig „Quality report?“ zweigt vor „Load config“ ab und braucht weder Lead noch Config. „Quality: prepare“ validiert die Zahlen (ganze Zahl ≥ 0, keine Booleans) und die Session-ID; bei `response_ms_count = 0` müssen Median und Max fehlen/null sein, bei `> 0` müssen sie da sein; sonst 400 `bad_request`. „Quality: find call“ sucht den Anruf per `Call-ID`; danach läuft dieselbe zentrale Prüfung wie „Check call lead“ (eigener Node „Check quality call lead“ mit identischem Code, auch für `report_call_quality`; ohne `lead_id` bleibt der Bericht bei zugeordnetem Anruf erhalten). „Quality: lead matches?“ trennt beides: bei einer nicht-leeren fremden `lead_id` antwortet „Respond quality mismatch“ mit `call_lead_mismatch`, ohne zu schreiben. Sonst baut „Quality: payload“ die Aktualisierung (ohne Anruf `stored: false`), und „Quality: update call“ schreibt per ID-Abgleich genau diese acht Felder in `Anrufe`:

`LiveKit Session-ID`, `Antwortzeit Median ms`, `Antwortzeit Max ms`, `Antwortzeit Messwerte`, `Antworten Agentin`, `Überlappungen`, `Tool-Fehler`, `Tool-Ausfälle`.

Ohne Messwert schreibt n8n `null` in Median/Max (Feld bleibt leer, nie 0). Suche und Schreiben stehen auf `onError: continueRegularOutput`; fehlt der Anruf oder scheitert das Schreiben (z. B. weil ein Feld in Airtable noch fehlt), antwortet n8n `200 {"ok": true, "data": {"stored": false}}`, damit der Fehler-Stopp nicht das Wählen abschaltet. Eine fremde, nicht-leere `lead_id` wird dagegen mit `200 {"ok": false, "error": {"code": "call_lead_mismatch", …}}` abgelehnt; geschrieben wird nichts. Kein neuer Webhook, kein neues Geheimnis, keine neue Tabelle. Feldnamen und Platzhalter-IDs: [`airtable/schema.md`](../../airtable/schema.md), Abschnitt „Gesprächsqualität je Anruf“.

**Tagesbericht:** „Find call quality“ liest die Qualitätsfelder in einer eigenen Abfrage (fehlen sie, fehlen nur diese Zeilen); „Build report“ ergänzt je Rolle (Ausgehend/Eingehend) und Kampagne eine Zeile, sobald Anrufe des Zeitraums Kennzahlen tragen: Median der Anruf-Mediane, größtes Anruf-Maximum, Summe der Messwerte, Antworten, Überlappungen, Tool-Fehler, Tool-Ausfälle. Ohne Kennzahlen bleibt der Bericht unverändert.

**Live seit 2026-12-24:** die acht Felder in `Anrufe`, „Agent-Tools“ und „Tagesbericht“ in n8n, beide Agents und die Dashboard-Kachel. Offen: B01-Rauchtest und Abgleich mit Agent Insights (Kriterium 2), beides in #495. Der Web-Test nutzt `FakeToolsClient` und schreibt daher nichts nach Airtable; bis zum Telefonie-Betrieb sind die Felder leer, und die Kachel „Gesprächsqualität“ bleibt aus.

## Bestätigung als Zustand (#523)

Bis #523 standen E-Mail-Bestätigung, Kaufzusage und bestätigte Anschrift nur im Prompt. Jetzt hält der Agent-Code sie als Zustand des Gesprächs (`CallState` in `sales_agent.py`), und n8n lehnt ohne die Kennzeichen ab.

| Was | Agent (`sales_agent.py`) | n8n |
| --- | --- | --- |
| E-Mail-Adresse | Tool `confirm_email(email, confirmed)` läuft nur im Agent, ohne Webhook. Es merkt sich die bestätigte Adresse (klein geschrieben, ohne Leerzeichen am Rand). `send_followup`, `send_payment_link` und `schedule_second_call` mit `email` gehen nur an diese Adresse; fehlt sie oder weicht das Argument ab, wird nichts gesendet. Eine Korrektur braucht ein neues `confirm_email` | verlangt `email_confirmed: true`, sonst `email_not_confirmed` |
| Rückruf (#592) | Tool `confirm_callback(start_iso, confirmed)` läuft nur im Agent, ohne Webhook. Es merkt sich die vereinbarte Rückrufzeit. `log_call_outcome` mit `outcome='callback_agreed'` wird ohne diese Bestätigung abgelehnt; die gespeicherte Zeit kommt aus dem Zustand, nicht aus dem Argument. Angenommen werden nur Zeitpunkt, Tag oder Woche in ISO 8601 (Formate unter „Rückruf“); verglichen wird der Zeitpunkt, nicht die Schreibweise (#645). Eine Korrektur braucht ein neues `confirm_callback` | – (n8n nimmt `callback_agreed` unverändert an; das Kennzeichen gibt es hier noch nicht) |
| Kaufzusage | `send_payment_link` braucht `purchase_confirmed=true` | verlangt `purchase_confirmed: true`, sonst `purchase_not_confirmed` |
| Rechnungsanschrift | `send_payment_link` erst, nachdem `save_billing_address` in diesem Gespräch gespeichert hat | Anschrift zählt nur mit `Leads.Rechnungsanschrift bestätigt am`, sonst `billing_address_missing` |
| Obergrenze Mails | höchstens `MAX_MAILS_PER_CALL` (5) erfolgreiche oder unklare (#639) Mails je Gespräch über alle drei Tools; danach wird jede weitere abgelehnt, auch an eine neu bestätigte Adresse. Der Wert ist eine Startannahme von Claude | zählt nicht mit |

`email_confirmed` und `purchase_confirmed` setzt der Agent-Code, nachdem er seinen Zustand geprüft hat. Das Sprachmodell kann `email_confirmed` nicht selbst angeben. Ob die Person wirklich zugestimmt hat, kann kein Code prüfen: Das meldet weiter das Modell, jetzt aber als eigener Schritt, an den der Empfänger gebunden ist.

**Reihenfolge beim Ausrollen:** erst den Agent deployen, dann den Workflow übernehmen. Ein Agent-Stand vor #523 schickt die Kennzeichen nicht; der neue Workflow lehnt dann jede Mail und jede Rechnung mit `email_not_confirmed` bzw. `purchase_not_confirmed` ab (fail-closed). Der neue Agent läuft auch gegen den alten Workflow.

## Umsetzung in n8n (Stufe 3)

Workflow „StepSales – Agent-Tools“ (`RxfOpzUAF6C7yyoa`), Quelltext `n8n/workflows/src/agent-tools.ts`, Entscheidungen [ADR-0012](../adr/0012-n8n-workflows-idempotenz-und-fail-closed.md).

- **Validierung:** `tool` bekannt, `lead_id` = Airtable-Record-ID, `call_id` nur `[A-Za-z0-9_-]`, `agent` einer der beiden Namen, `seq` ≥ 1, `Idempotency-Key` = `<call_id>:<tool>:<seq>`, `args` ist ein Objekt. Sonst 400.
- **Anruf↔Lead (#523):** „Check call lead“ läuft direkt nach „Find call“ (im Qualitätszweig nach „Quality: find call“), vor der Verzweigung. Gehört der Anruf (`Anrufe.Lead`) zu einem anderen Lead als `lead_id`, antworten alle schreibenden Tools mit `call_lead_mismatch`, bevor ihr Zweig etwas liest oder schreibt: `qualify_lead`, `create_offer`, `send_followup`, `schedule_second_call`, `send_payment_link`, `log_call_outcome`, `save_billing_address`, `report_call_quality` (bei letzterem ist eine leere `lead_id` für unbekannte Anrufer weiter erlaubt). Die lesenden Tools `kanaele_empfehlen` und `kanal_suchen` laufen weiter. Gibt es zur `call_id` noch keinen Anruf oder hat er keinen Lead, wird nicht verglichen. Vorher prüften das nur `create_offer` und `log_call_outcome`.
- **Wiederholung:** Der Idempotency-Key wird zur ID des Datensatzes (Angebot, Follow-up, Termin). Gibt es ihn schon, kommt die frühere Antwort mit `duplicate: true`.
- **qualify_lead:** `current_channels` hat noch kein Airtable-Feld und wird in `data.ignored` gemeldet.
- **send_followup:** Versand über „StepSales – Mail senden“. Vor dem Versand wird die FU-ID als `planned` gespeichert; eine Wiederholung innerhalb von 5 Min. bekommt `status: sending` und sendet nicht erneut. Blockiert mit `ok:false` (z. B. `placeholder_missing`, `test_mode`, `lead_dnc`, `invalid_email`; Altangebot ohne `Positionen` → `offer_positions_missing`). Nutzt die Vorlage einen Platzhalter der Aktion und läuft die Aktion des Angebots nicht mehr (abgeschaltet, `Gültig bis` vorbei oder kein Datum), kommt ebenfalls `placeholder_missing`, mit dem Zusatz „(Aktion des Angebots ist vorbei oder abgeschaltet)“ in `message`; ein eigener Code dafür existiert nicht (#231).
- **send_followup mit `material` (#627, Entscheidung Denis, 2026-12-22):** Die Mail nennt die im Gespräch empfohlenen Kanäle mit Leistung und Laufzeit, ohne Preis. `kanaele_empfehlen` speichert nichts, darum schickt der Agent `kanal_ids` mit. n8n prüft sie gegen die aktiven, anbietbaren Kanäle und holt `Kanal`, `Laufzeit Tage` und `Leistungen` selbst aus Airtable; Texte zu Kanälen nimmt es vom Agenten nicht an. Ohne Angabe (auch ein Agent-Stand vor #627) → `kanal_ids_missing`, mehr als drei oder doppelt → `kanal_ids_invalid`, unbekannt, inaktiv oder nicht anbietbar → `kanal_not_found`, Kanäle nicht lesbar oder keiner aktiv → `channels_unavailable`; dann geht keine Mail raus. Ein Lesefehler bei den Kanälen hält `offer` und `recap` nicht auf. Ist `Leistungen` leer, steht der Kanal nur mit Name und Laufzeit in der Mail. Ohne `agreed_next_contact` entfällt der Satz zum Rückruf. `offer` und `recap` brauchen `kanal_ids` nicht.
- **schedule_second_call:** `topic` Pflicht (wird Gesprächsstand für den Zweittermin), sonst `topic_missing`. Start ≥ 30 Min. in der Zukunft, ≤ 60 Tage, innerhalb `call_days`/`call_window_*`, nicht an `sperrtage` (#639) und spätestens 15 Min. vor Fensterende; sonst `outside_call_hours` usw. Bestätigungsmail nur mit `email`; ihr Ergebnis steht in `data.confirmation_mail`, ein Mail-Fehler macht den Termin nicht ungültig. Eine Wiederholung liefert `duplicate: true`; ist das Lead-Update gescheitert (der Anruf hält den Lead noch), holt sie Lead-Update und Mail nach, ohne zweiten Termin oder Kalendereintrag.
- **save_billing_address:** schreibt `Rechnungsempfänger`, `Rechnung Straße`, `Rechnung PLZ`, `Rechnung Ort` und `Rechnungsanschrift bestätigt am` am Lead. Ein erneuter Aufruf überschreibt (Korrektur im Gespräch). Kein Statuswechsel, keine Wählsperre.
- **send_payment_link:** „Payment link: check“ prüft Freischaltung, `offer_id`, E-Mail, Kaufzusage und bestätigte Adresse (#523), DNC und Rechnungsanschrift und ruft erst dann „StepSales – Zahlung“ (`Create invoice`) mit `angebot_id`, `email`, `lead_id` auf. Stand 2026-12-07: nur Quelltext (#144), in n8n antwortet das Tool weiter immer `payment_not_enabled`.
- **log_call_outcome:** Eine Wiederholung liefert `already_logged` und das gespeicherte `outcome`; weicht es vom gemeldeten ab, gilt das gespeicherte, und die Agentin bekommt einen Tool-Fehler statt „gespeichert“; ist das Lead-Update gescheitert, holt sie es bis 24 h nach Anrufende mit dem gespeicherten Ergebnis nach und meldet `repaired: true` ([ADR-0012](../adr/0012-n8n-workflows-idempotenz-und-fail-closed.md)). Lead-Folgen: `dnc_requested` → DNC, Wählbar aus · `no_fit`/`no_interest` → Wählbar aus · `callback_agreed` mit gültiger Zeit → nächster Versuch = Rückruf · `no_answer`/`voicemail` → nächster Versuch nach der Wiederwahl-Regel (ein im selben Anruf gebuchter Zweittermin bleibt stehen; nach Kaufzusage oder Rechnung ohne vereinbarten Anruf → Wählbar aus und Fehlernotiz, #640) ([ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md): je 7-Tage-Zyklus 2 Anruftage mit je 2 Versuchen, 3 Zyklen); danach Wählbar aus und, falls der Lead noch `new` oder `reached` ist, Status `inactive`; die Antwort enthält `next_attempt` · `failed` und `wrong_person` → Wählbar aus + Fehlernotiz (Prüfung durch Menschen).

### Fehlercodes (`error.code`)

`bad_request`, `no_channels`, `invalid_budget`, `invalid_query`, `call_lead_mismatch`, `lead_dnc`, `package_not_supported`, `discount_invalid`, `discount_too_high`, `discount_not_allowed`, `discount_reason_missing`, `followup_type_invalid`, `offer_positions_missing`, `offer_not_found`, `offer_lead_mismatch`, `offer_not_open`, `invalid_email`, `test_mode`, `template_missing`, `mail_service_unsupported`, `placeholder_missing`, `mail_failed`, `start_invalid`, `start_too_soon`, `start_too_far`, `topic_missing`, `outside_call_hours`, `calendar_unsupported`, `payment_not_enabled`, `outcome_invalid`, `address_not_confirmed`, `address_incomplete`, `billing_address_missing`, `email_not_confirmed`, `purchase_not_confirmed`, `invoice_send_failed`, `payment_failed`; dazu von `send_payment_link` die Codes aus dem [Vertrag Zahlung](zahlung.md) (`already_paid`, `offer_superseded`, `offer_expired`, `tax_rate_missing` usw.).

## Person will einen Menschen sprechen (`human_requested`, #637)

Entscheidung Denis (2026-12-22, 17:07 und 17:08 Uhr): Ein Kollege aus dem Callcenter-Vertrieb ruft zurück, intern bis Ende des nächsten Werktags. Die Agentin sagt nur „Gern, ein Kollege meldet sich bei Ihnen.“, nennt keine Frist und stellt nicht durch.

- **Agent:** `log_call_outcome` mit `human_requested: true`, zusätzlich zum Ergebnis; gibt es kein anderes, `callback_agreed` ohne `callback_iso` und ohne `confirm_callback`. Der Code merkt sich den Wunsch auch selbst (`human_guard.py`: Satz der Agentin oder eindeutiger Wunsch der Person) und meldet ihn am Gesprächsende nach, auch wenn schon ein Ergebnis gespeichert ist.
- **n8n:** `Wählbar` aus, `Nächster Versuch` und `Rückruf am` leer, `Fehlernotiz` mit Wunsch und Frist (nächster Mo–Fr, der kein Tag aus `sperrtage` ist). War schon ein Rückruf vereinbart, steht die Zeit in Notiz und Meldung; die Agentin ruft trotzdem nicht an. Dazu ein Eintrag im Fehler-Log (Stufe `error`, nur IDs und Lead-Link), den „Alert“ alle 10 Min. per Telegram und Mail meldet. Scheitert beides, versucht „Alert“ es im nächsten Lauf erneut.
- **Freigabe nur durch einen Menschen:** Solange `Wählbar` aus ist und die `Fehlernotiz` den Wunsch enthält, schaltet kein Ergebnis eines weiteren Anrufs den Lead frei; neue Notizen werden angehängt.
- **Sperrwunsch geht vor:** Bei `dnc_requested` zählt `human_requested` nicht. Kommt der Sperrwunsch nach dem Wunsch, überschreibt n8n den Eintrag mit „Nicht mehr anrufen“ und meldet ihn erneut.
- **Grenze:** Ein unbekannter Anrufer ohne zugeordneten Lead, der sofort auflegt, hinterlässt keinen Lead, an dem der Wunsch stehen kann.

## Offene Fragen (`open_questions`, #611)

Konnte die Agentin eine Frage nicht beantworten, gibt sie sie mit `log_call_outcome` als `open_questions` weiter (Liste von Fragen, ohne Namen, Nummern oder Links; E-Mail-Adressen bleiben im Klartext – Entscheidung Owner, 2026-12-24). Fehlt das Feld oder ist die Liste leer, bleibt das Verhalten wie bisher. Der Agent bereinigt und begrenzt die Liste im Code (`open_questions.py`: höchstens 5 Fragen mit insgesamt höchstens 10.000 Zeichen; Links auch ohne Protokoll/www. und Telefonnummern werden ersetzt, E-Mail-Adressen bleiben unverändert; keine Vorab-Kürzung des Rohtexts). n8n prüft dasselbe noch einmal und schreibt `Offene Fragen` an den Anruf (eine je Zeile, höchstens 10.000 Zeichen). Der Tagesbericht liest das Feld und nennt neue Fragen im Zeitraum je einmal, höchstens 10, vollständig (kein 300-Zeichen-Cut), ohne Zuordnung zu Lead oder Anruf. Namen und andere personenbezogene Angaben, die nicht als Link oder Nummer erkennbar sind, kann der Code nicht erkennen; die Agentin wird im Tool-Text angewiesen, keine Namen zu nennen. Ein neues Airtable-Feld braucht ein eigenes „bestätige“; bis dahin steht es nur in `airtable/schema.md`. Das Konzept für Mailanhänge in R2 steht in [ADR-0040](../adr/0040-mailanhaenge-in-r2.md), ohne Umsetzung in diesem PR.

## Rückruf (`log_call_outcome` mit `callback_agreed`, #60)

Seit #592 nimmt der Agent `callback_agreed` nur an, wenn die Person dem Rückruf im Gespräch
zugestimmt hat und das mit `confirm_callback` festgehalten wurde (siehe „Bestätigung als Zustand“).
Die Zeit im Datensatz kommt aus diesem Zustand.

`callback_iso` darf sein:

| Form | Beispiel | Ergebnis |
| --- | --- | --- |
| Zeitpunkt | `2026-12-09T14:30:00+01:00` | genau diese Zeit |
| Tag | `2026-12-09` | dieser Tag um `Config.callback_default_time` (10:00) |
| Woche | `2026-W50` | Montag dieser Woche um `callback_default_time`; laufende Woche → in einer Stunde |
| leer, ungültig, Vergangenheit | – | heute + `callback_default_days` (7) um `callback_default_time`, Fehlernotiz „bitte prüfen“ |

Danach wird die Zeit in die Anrufzeiten gelegt (`call_days`, `sperrtage`, `call_window_start`/`_end`, letzte 15 Min. ausgenommen): Nicht-Anruftag → nächster Anruftag zur selben Uhrzeit; vor Fensterbeginn → Fensterbeginn; nach Fensterende → nächster Anruftag, Fensterbeginn (mit Fehlernotiz). Der Lead bleibt immer wählbar; gesperrt wird nicht mehr.

## Leistungen und Marketing-Aussagen in `kanaele_empfehlen` (#438)

Entscheidung Denis (2026-12-15, [ADR-0038](../adr/0038-wissensdatenbank-kanaele.md), Entscheidung 5): Marketing-Aussagen und Herstellerangaben sagt die Agentin nur, wenn sie in der Tabelle `Marketing-Aussagen` stehen, mit Quelle.

- **`leistungen`:** `Kanäle.Leistungen`, je Zeile ein Eintrag (Aufzählungszeichen am Zeilenanfang fallen weg), höchstens 5, je höchstens 200 Zeichen. Leeres Feld → `[]`.
- **`aussagen`:** höchstens 2 je Kanal, nach `Priorität` (leer zuletzt), dann nach Text. Je Aussage `text` (höchstens 300 Zeichen), `art` (`herstellerangabe`, `slogan`, `eigene_aussage`) und `quelle` (`Quelle Name`, bei `eigene_aussage` auch `null`).
- **Fail-closed:** Geliefert wird eine Aussage nur mit `Aktiv`, nicht leerer `Aussage`, bekannter `Art`, mindestens einem verknüpften Kanal und nicht abgelaufenem `Gültig bis` (der letzte Tag zählt ganz, `Config.timezone`). Bei `herstellerangabe` und `slogan` zusätzlich nur mit `Quelle Name` und einer `Quelle URL`, die mit `http://` oder `https://` beginnt. Fehlt etwas, gibt es die Aussage für die Agentin nicht. Ohne Eintrag: `[]`.
- Eine Aussage gilt nur für die Kanäle, mit denen sie verknüpft ist.
- `Quelle URL`, `Gelesen am` und `Notiz` verlassen n8n nicht.
- Ist die Tabelle nicht lesbar (Node „Channels: find statements“, `onError: continueRegularOutput`), kommen die Kanäle ohne Aussagen; das Tool schlägt deshalb nicht fehl.
- Die Regel, wie die Agentin eine Aussage sagt („laut …“, keine Zahl ohne Eintrag), ist Prompting und noch nicht im Prompt (Schritt E, Denis).

## Berufsfeld und Empfehlungsregeln in `kanaele_empfehlen` (ADR-0038, Schritt C)

- **`berufsfeld`:** `pflege_soziales`, `medizin_praxis`, `handwerk_bau`, `produktion_instandhaltung`, `technik_ingenieure`, `it`, `logistik_lager`, `gastro_hotel`, `handel_kundenservice`, `buero_kaufmaennisch`, `vertrieb`, `ausbildung`, `sonstiges`. Ein Treffer in `Kanäle.Berufsfelder` zählt stark, `alle` schwach.
- **Regel wählen:** nur `Aktiv`, mit Namen und gültigem `Berufsfeld`, Kampagne leer oder die des Leads, jedes gesetzte Kriterium stimmt. Es gewinnt die Regel mit den meisten gesetzten Kriterien, dann eine mit Kampagne, dann kleinste `Priorität`, dann Name.
- **Reihenfolge:** Kanal 1 bis 3 der Regel, ohne nicht anbietbare und solche über dem Budget; aufgefüllt bis 3 mit der Rangfolge ohne Regel. `warum` kommt nur bei Kanal 1 aus der Regel.
- **Rückfall:** Ohne `Config.empfehlungsregeln_tabelle`, ohne passende Regel oder bei nicht lesbarer Tabelle gilt nur die Rangfolge; `regel` ist dann `null`.

## Listenpreis des Anbieters und Ersparnis (ADR-0038, Schritt D)

`listenpreis_anbieter_netto` (EUR) und `ersparnis_prozent` (ganze Prozent, abgerundet) kommen nur, wenn `Config.kanal_listenpreis_nennen` = `true` ist **und** der Verkaufspreis mindestens 1 % unter `Listenpreis SC` liegt. Sonst fehlen beide Schlüssel. Ein Kanal, der bei StepSales gleich viel oder mehr kostet, bleibt anbietbar (Entscheidung Denis, 2026-12-22, #435). Gesprochen heißt der Wert „Listenpreis des Anbieters“. Der Schalter bleibt aus, solange Testpreise eingetragen sind.

## Suche nach einem Kanal: `kanal_suchen` (ADR-0038, Schritt B)

- **Umfang:** ganzer Katalog, auch inaktive Kanäle. Verglichen werden `Kanal` und `Aliasse`, ohne Groß-/Kleinschreibung, Umlaute, Trennzeichen und Endungen wie „.de“.
- **Rang:** (1) gleich; (2) beginnt so (ab 4 Zeichen) oder enthält den Begriff als ganzes Wort; (3) ähnlich: Abstand 1 ab 5 Zeichen, 2 ab 9 Zeichen. Ähnliche Namen kommen nur, wenn nichts anderes passt; der `hint` verlangt dann eine Rückfrage. Bei gleichem Rang anbietbare zuerst, dann günstiger.
- **Nicht anbietbar:** nur `name`, `anbietbar: false` und `enthalten_in`. Kein Preis, keine Inhalte.
- **`alternative`:** nur, wenn kein Treffer anbietbar ist und kein Bundle einen Treffer enthält. Zuerst `Kanäle.Alternative` des besten Treffers, sonst der erste Kanal der Empfehlung mit `berufsfeld` und `region`.
- **Reihenfolge beim Ausrollen:** erst den Workflow übernehmen, dann den Agent deployen. Der bisherige Workflow lehnt `kanal_suchen` mit `bad_request` ab; das Argument `berufsfeld` übergeht er.

## Aktionen und Rabatt (#460, Variante C)

Entscheidung Denis, 2026-12-24: Der erlaubte Rabatt je Kanal ist der kleinere Wert aus `Aktionen.Prozent` (Kampagne des Leads) und `Kanäle.Max Rabatt %`, nie unter Einkauf. Fehlt einer, gibt es keinen. `create_offer` liest dafür „Offer: find actions“, `kanaele_empfehlen` und `kanal_suchen` lesen „Channels: find actions“; die Rechnung (`leadRabatt`) steht wörtlich gleich in „Agent-Tools“, „Dispatcher“ und „Inbound“. Ein Angebot mit Rabatt gilt höchstens bis `Aktionen.Gültig bis`. `Art` wird nicht ausgewertet: `Prozent` ist immer eine Obergrenze. `aktion` bleibt in den Antworten `null`, und neue Angebote setzen `Angebote.Aktion` nicht.
