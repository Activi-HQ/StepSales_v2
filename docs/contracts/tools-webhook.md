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
 "seq": 3, "args": {"package_id": "MULTI_M", "discount_percent": 5, "discount_reason": "…"}}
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
| get_packages | – | `packages[]` mit package_id, name, leistungen, portale, laufzeit_tage, listenpreis_eur_netto, max_rabatt_prozent, empfehlen_wenn | nur `Aktiv`; sortiert nach Reihenfolge |
| qualify_lead | active_hiring, roles_hiring_for[], number_of_roles, urgency, timeline, current_channels, budget_signal, interest_level, decision_role, contact_name, contact_role | lead_id, score, status | nur gesendete Felder ändern; Score wie v1; kein Status-Downgrade |
| create_offer | **entweder** package_id **oder** kanal_ids (1–3 aus `kanaele_empfehlen` oder `kanal_suchen`), discount_percent, discount_reason | offer_id, package_name (bei Kanälen: Namen mit „ + “), positionen (nur bei Kanälen: kanal_id, name, laufzeit_tage, preis_netto), list_price, discount_percent, final_price, valid_until, aktion (nur wenn eine Aktion den Rabatt begründet: name, prozent, gueltig_bis) | Aktionen (#213): siehe unten. Pakete ohne Aktion: Rabatt ≤ Paket-Max (sonst `discount_too_high`); Endpreis serverseitig. Kanäle (#136 Schritt 5, #460): Preis je Kanal = `Kanäle.Verkaufspreis netto`, Summe = Listenpreis; Rabatt nur bis `Kanäle.Max Rabatt %` (je Kanal; leer = keiner) und nie unter `Einkauf netto`, bei mehreren Kanälen der kleinste Wert: darüber → `discount_too_high`, ist er 0 → `discount_not_allowed`; mit Rabatt ist `discount_reason` Pflicht; Aktionen gelten nicht; beides → `offer_args_conflict`, doppelt oder > 3 → `kanal_ids_invalid`, inaktiv, ohne Marktpreis/Verkaufspreis oder Verkaufspreis unter Einkauf → `kanal_not_found`. Gespeichert in `Angebote.Kanäle` und `Angebote.Positionen` (JSON, Preise zum Zeitpunkt des Angebots) |
| send_followup | email, email_confirmed, followup_type (offer/recap/material), offer_id, summary, agreed_next_contact, kanal_ids (Pflicht bei `material`: 1–3 aus `kanaele_empfehlen` oder `kanal_suchen`, #627) | fu_id, status | nur mit `email_confirmed=true` (sonst `email_not_confirmed`, #523); Vorlage + Config ([ADR-0010](../adr/0010-mail-und-kalender-konfigurierbar.md)); Vorlage der Kampagne des Leads, sonst die allgemeine (#231); Platzhalter fehlt → `ok:false` |
| schedule_second_call | start_iso, topic (Pflicht), email, email_confirmed | termin_id, start | mit `email` nur zusammen mit `email_confirmed=true` (sonst `email_not_confirmed`, kein Termin; #523); Kalender laut Config; Zeit in Anrufzeiten; Lead-Status `second_call_scheduled` |
| save_billing_address | company_name, street, postal_code, city, confirmed | lead_id, company_name, street, postal_code, city | nur mit `confirmed=true` (sonst `address_not_confirmed`); alle vier Angaben Pflicht, PLZ fünf Ziffern (sonst `address_incomplete`); schreibt die Rechnungsfelder am Lead ([ADR-0025](../adr/0025-rechnungsanschrift-im-gespraech.md)) |
| send_payment_link | offer_id, email, email_confirmed, purchase_confirmed | payment_ref, status (`sent`; `already_sent` nur, wenn der frühere Versand in Follow-ups belegt ist, sonst `invoice_send_failed`), invoice_number, amount, due_date | solange `Config.payment_enabled` ≠ `true`: `ok:false`, code `payment_not_enabled`, ohne Aufruf von „Zahlung“. Danach: nur mit `purchase_confirmed=true` (sonst `purchase_not_confirmed`) und `email_confirmed=true` (sonst `email_not_confirmed`, #523); nur Angebot dieses Leads; nicht bei DNC; nur mit Rechnungsanschrift am Lead, die `save_billing_address` als bestätigt gespeichert hat (`Rechnungsanschrift bestätigt am` gesetzt; sonst `billing_address_missing`); Stripe-Rechnung, die Stripe selbst verschickt ([ADR-0024](../adr/0024-rechnungsversand-durch-stripe.md), [Vertrag Zahlung](zahlung.md)); Lead `payment_pending`. Der Link zur Bezahlseite geht nicht an den Agenten |
| kanaele_empfehlen | branche, region, dringlichkeit (niedrig/mittel/hoch, Standard mittel), budget (EUR netto, optional), berufsfeld (optional, einer von 13 Werten; unbekannt = nicht genannt) | kanaele[≤3]: kanal_id, name, art, laufzeit_tage, preis_netto, max_rabatt_prozent (0 = kein Rabatt; nur für die Agentin, #460), pitch, leistungen (Liste, ≤5, sonst `[]`), aussagen (≤2, je text, art, quelle; sonst `[]`), warum, aktion (name, prozent, gueltig_bis oder null; #213), mit Schalter dazu listenpreis_anbieter_netto und ersparnis_prozent; regel (Name der getroffenen Empfehlungsregel oder null, nur zur Auswertung); hint; bei leerem Ergebnis `guenstigster` (gleiche Schlüssel) | #136 Schritt 4. Nur aktive Kanäle mit Einkauf > 0, Marktpreis (`Listenpreis SC`) > 0 und `Verkaufspreis netto` ≥ Einkauf (#460). Preis = `Verkaufspreis netto`, genau wie eingetragen; der Einkauf verlässt n8n nie, der Marktpreis nur mit Schalter (siehe unten). `aktion` ist seit #460 immer null. Kein Kanal übrig → `no_channels`; budget ≤ 0 → `invalid_budget`. Rangfolge: Treffer von Branche/Region in „Empfehlen wenn“ (stark) bzw. Name/Art/Enthält (schwach), Regionalportal nur bei passender Region, bei „hoch“ leichter Vorzug für Programmatic/Social/Bundle; Gleichstand → günstiger zuerst. Im Prompt noch nicht genannt (Prompt-PR für Denis, #136 Schritt 5). **#438 (ADR-0038, Schritt A):** `leistungen` = `Kanäle.Leistungen`, eine Tatsache je Zeile; `Enthält` geht weiter nicht an die Agentin. `aussagen` kommen nur aus der Tabelle `Marketing-Aussagen`, siehe unten. |
| kanal_suchen | suchbegriff (Pflicht, 2–80 Zeichen, nur der Name), berufsfeld, region (beide optional, für die Alternative) | gefunden; treffer[≤3]: name, anbietbar, enthalten_in (anbietbare Bundles: kanal_id, name, preis_netto), bei anbietbaren zusätzlich alle Schlüssel aus `kanaele_empfehlen` und bei Bundles bestandteile (Namen); alternative (ein Kanal wie in `kanaele_empfehlen` oder null); hint | nur lesend; siehe „Suche nach einem Kanal“ unten. Suchbegriff fehlt, zu kurz oder zu lang → `invalid_query`; gar kein Kanal anbietbar → `no_channels` |
| log_call_outcome | outcome, summary, next_step, objection_type, interest_level, callback_iso, confidence, technical, human_requested (#637), open_questions (#611) | stored; human_requested, wenn gespeichert | genau ein Ergebnis je call_id, Ausnahme `dnc_requested`: stuft ein schon gespeichertes Ergebnis hoch (Antwort `upgraded_from`) und trägt `DNC` nach, wenn das Lead-Update vorher gescheitert war (#516); `dnc_requested` → `DNC`=an; `technical:true` = Code-Fallback; `callback_iso` siehe unten; `open_questions` optional: Liste von 0 bis 5 kurzen Fragen, die die Agentin nicht beantworten konnte, ohne Namen/Nummern; leer oder weggelassen erlaubt. Agent und n8n begrenzen auf 5 Fragen zu je 300 Zeichen, entfernen E-Mail, Links und Telefonnummern; n8n speichert sie in `Anrufe.Offene Fragen` (eine je Zeile). Der Tagesbericht nennt neue Fragen einmal, höchstens 10 |
| report_error (#697) | errors (Liste, ≤10 Texte), test | stored | **kein** Modell-Tool: Der Agent-Code schickt nach dem Auflegen die gesammelten Log-Einträge der Stufe Fehler, nur fester Meldungstext und Name des Fehlertyps, ohne eingesetzte Werte. Zweigt vor „Load config“ ab; `lead_id` darf leer sein. Text ab „: “, ab Zeile 2 und in '…' wird verworfen. Ein Eintrag je `call_id` und `seq` im `Fehler-Log` (Stufe `error`, Quelle `agent`), den „Alert“ meldet. Scheitert das Schreiben, kommt `stored: false`; der Lauf bricht nicht ab, damit der Fehler-Stopp das Wählen nicht abschaltet |

`outcome`-Werte = `Anrufe.Ergebnis` (airtable/schema.md). Technische Werte vom Code: `no_answer` (auch SIP 486 besetzt / 603 abgelehnt, Code im `summary`), `voicemail`, `failed`.
Nie ein Agent-Tool: Zahlung als bezahlt markieren ([ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).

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
- **Anruf↔Lead (#523):** „Check call lead“ läuft direkt nach „Find call“, vor der Verzweigung. Gehört der Anruf (`Anrufe.Lead`) zu einem anderen Lead als `lead_id`, antworten alle schreibenden Tools mit `call_lead_mismatch`, bevor ihr Zweig etwas liest oder schreibt: `qualify_lead`, `create_offer`, `send_followup`, `schedule_second_call`, `send_payment_link`, `log_call_outcome`, `save_billing_address`. Die lesenden Tools `get_packages`, `kanaele_empfehlen` und `kanal_suchen` laufen weiter. Gibt es zur `call_id` noch keinen Anruf oder hat er keinen Lead, wird nicht verglichen. Vorher prüften das nur `create_offer` und `log_call_outcome`.
- **Wiederholung:** Der Idempotency-Key wird zur ID des Datensatzes (Angebot, Follow-up, Termin). Gibt es ihn schon, kommt die frühere Antwort mit `duplicate: true`.
- **qualify_lead:** `current_channels` hat noch kein Airtable-Feld und wird in `data.ignored` gemeldet.
- **send_followup:** Versand über „StepSales – Mail senden“. Vor dem Versand wird die FU-ID als `planned` gespeichert; eine Wiederholung innerhalb von 5 Min. bekommt `status: sending` und sendet nicht erneut. Blockiert mit `ok:false` (z. B. `placeholder_missing`, `test_mode`, `lead_dnc`, `invalid_email`). Nutzt die Vorlage einen Platzhalter der Aktion und läuft die Aktion des Angebots nicht mehr (abgeschaltet, `Gültig bis` vorbei oder kein Datum), kommt ebenfalls `placeholder_missing`, mit dem Zusatz „(Aktion des Angebots ist vorbei oder abgeschaltet)“ in `message`; ein eigener Code dafür existiert nicht (#231).
- **send_followup mit `material` (#627, Entscheidung Denis, 2026-12-22):** Die Mail nennt die im Gespräch empfohlenen Kanäle mit Leistung und Laufzeit, ohne Preis. `kanaele_empfehlen` speichert nichts, darum schickt der Agent `kanal_ids` mit. n8n prüft sie gegen die aktiven, anbietbaren Kanäle und holt `Kanal`, `Laufzeit Tage` und `Leistungen` selbst aus Airtable; Texte zu Kanälen nimmt es vom Agenten nicht an. Ohne Angabe (auch ein Agent-Stand vor #627) → `kanal_ids_missing`, mehr als drei oder doppelt → `kanal_ids_invalid`, unbekannt, inaktiv oder nicht anbietbar → `kanal_not_found`, Kanäle nicht lesbar oder keiner aktiv → `channels_unavailable`; dann geht keine Mail raus. Ein Lesefehler bei den Kanälen hält `offer` und `recap` nicht auf. Ist `Leistungen` leer, steht der Kanal nur mit Name und Laufzeit in der Mail. Ohne `agreed_next_contact` entfällt der Satz zum Rückruf. `offer` und `recap` brauchen `kanal_ids` nicht.
- **schedule_second_call:** `topic` Pflicht (wird Gesprächsstand für den Zweittermin), sonst `topic_missing`. Start ≥ 30 Min. in der Zukunft, ≤ 60 Tage, innerhalb `call_days`/`call_window_*`, nicht an `sperrtage` (#639) und spätestens 15 Min. vor Fensterende; sonst `outside_call_hours` usw. Bestätigungsmail nur mit `email`; ihr Ergebnis steht in `data.confirmation_mail`, ein Mail-Fehler macht den Termin nicht ungültig.
- **save_billing_address:** schreibt `Rechnungsempfänger`, `Rechnung Straße`, `Rechnung PLZ`, `Rechnung Ort` und `Rechnungsanschrift bestätigt am` am Lead. Ein erneuter Aufruf überschreibt (Korrektur im Gespräch). Kein Statuswechsel, keine Wählsperre.
- **send_payment_link:** „Payment link: check“ prüft Freischaltung, `offer_id`, E-Mail, Kaufzusage und bestätigte Adresse (#523), DNC und Rechnungsanschrift und ruft erst dann „StepSales – Zahlung“ (`Create invoice`) mit `angebot_id`, `email`, `lead_id` auf. Stand 2026-12-07: nur Quelltext (#144), in n8n antwortet das Tool weiter immer `payment_not_enabled`.
- **log_call_outcome:** Lead-Folgen: `dnc_requested` → DNC, Wählbar aus · `no_fit`/`no_interest` → Wählbar aus · `callback_agreed` mit gültiger Zeit → nächster Versuch = Rückruf · `no_answer`/`voicemail` → nächster Versuch nach der Wiederwahl-Regel ([ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md): je 7-Tage-Zyklus 2 Anruftage mit je 2 Versuchen, 3 Zyklen); danach Wählbar aus und, falls der Lead noch `new` oder `reached` ist, Status `inactive`; die Antwort enthält `next_attempt` · `failed` und `wrong_person` → Wählbar aus + Fehlernotiz (Prüfung durch Menschen).

### Fehlercodes (`error.code`)

`bad_request`, `no_packages`, `no_channels`, `invalid_budget`, `invalid_query`, `call_lead_mismatch`, `lead_dnc`, `package_not_found`, `price_missing`, `discount_invalid`, `discount_too_high`, `discount_reason_missing`, `followup_type_invalid`, `offer_not_found`, `offer_lead_mismatch`, `offer_not_open`, `invalid_email`, `test_mode`, `template_missing`, `mail_service_unsupported`, `placeholder_missing`, `mail_failed`, `start_invalid`, `start_too_soon`, `start_too_far`, `topic_missing`, `outside_call_hours`, `calendar_unsupported`, `payment_not_enabled`, `outcome_invalid`, `address_not_confirmed`, `address_incomplete`, `billing_address_missing`, `email_not_confirmed`, `purchase_not_confirmed`, `invoice_send_failed`, `payment_failed`; dazu von `send_payment_link` die Codes aus dem [Vertrag Zahlung](zahlung.md) (`already_paid`, `offer_expired`, `tax_rate_missing` usw.).

## Person will einen Menschen sprechen (`human_requested`, #637)

Entscheidung Denis (2026-12-22, 17:07 und 17:08 Uhr): Ein Kollege aus dem Callcenter-Vertrieb ruft zurück, intern bis Ende des nächsten Werktags. Die Agentin sagt nur „Gern, ein Kollege meldet sich bei Ihnen.“, nennt keine Frist und stellt nicht durch.

- **Agent:** `log_call_outcome` mit `human_requested: true`, zusätzlich zum Ergebnis; gibt es kein anderes, `callback_agreed` ohne `callback_iso` und ohne `confirm_callback`. Der Code merkt sich den Wunsch auch selbst (`human_guard.py`: Satz der Agentin oder eindeutiger Wunsch der Person) und meldet ihn am Gesprächsende nach, auch wenn schon ein Ergebnis gespeichert ist.
- **n8n:** `Wählbar` aus, `Nächster Versuch` und `Rückruf am` leer, `Fehlernotiz` mit Wunsch und Frist (nächster Mo–Fr, der kein Tag aus `sperrtage` ist). War schon ein Rückruf vereinbart, steht die Zeit in Notiz und Meldung; die Agentin ruft trotzdem nicht an. Dazu ein Eintrag im Fehler-Log (Stufe `error`, nur IDs und Lead-Link), den „Alert“ alle 10 Min. per Telegram und Mail meldet. Scheitert beides, versucht „Alert“ es im nächsten Lauf erneut.
- **Freigabe nur durch einen Menschen:** Solange `Wählbar` aus ist und die `Fehlernotiz` den Wunsch enthält, schaltet kein Ergebnis eines weiteren Anrufs den Lead frei; neue Notizen werden angehängt.
- **Sperrwunsch geht vor:** Bei `dnc_requested` zählt `human_requested` nicht. Kommt der Sperrwunsch nach dem Wunsch, überschreibt n8n den Eintrag mit „Nicht mehr anrufen“ und meldet ihn erneut.
- **Grenze:** Ein unbekannter Anrufer ohne zugeordneten Lead, der sofort auflegt, hinterlässt keinen Lead, an dem der Wunsch stehen kann.

## Offene Fragen (`open_questions`, #611)

Konnte die Agentin eine Frage nicht beantworten, gibt sie sie mit `log_call_outcome` als `open_questions` weiter (Liste kurzer Fragen, ohne Namen, Nummern, E-Mail oder Links). Fehlt das Feld oder ist die Liste leer, bleibt das Verhalten wie bisher. Der Agent bereinigt und begrenzt die Liste im Code (`open_questions.py`: höchstens 5, je 300 Zeichen, E-Mail/Links/Telefonnummern ersetzt); n8n prüft dasselbe noch einmal und schreibt `Offene Fragen` an den Anruf (eine je Zeile, höchstens 2.000 Zeichen). Der Tagesbericht liest das Feld und nennt neue Fragen im Zeitraum je einmal, höchstens 10, ohne Zuordnung zu Lead oder Anruf. Personenbezogene Angaben, die weder als E-Mail, Link noch Nummer erkennbar sind (insbesondere Namen), kann der Code nicht erkennen; die Agentin wird im Tool-Text angewiesen, keine zu nennen. Ein neues Airtable-Feld braucht ein eigenes „bestätige“; bis dahin steht es nur in `airtable/schema.md`.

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

## Aktionen in `create_offer` und `kanaele_empfehlen` (#213)

- Quelle: Tabelle `Aktionen`. Es zählt der Tag des Anrufs in `Config.timezone`; „Gültig bis“ gilt bis zum Ende dieses Tages.
- Eine Aktion kommt in Frage, wenn sie `Aktiv` ist, zur Kampagne des Leads gehört (`Leads.Kampagne`), im Zeitraum liegt, eine bekannte `Art` hat und `Prozent` größer 0 und höchstens der Deckel ist. Deckel: Paket-Max (sonst `default_max_rabatt_prozent`), als Zahl zwischen 0 und 100 gelesen (#522: „10,5“ und „10 %“ gehen; nicht lesbar oder außerhalb 0–100, etwa `Max Rabatt` = 10 statt 0,1, = 0, also kein Rabatt; Paket-Deckel auf 0,1 % abgerundet). Ein Rabatt über dem Deckel wird abgelehnt (`discount_too_high`), ein Endpreis von 0 oder weniger ebenfalls (`price_invalid`). Kanal-Angebote: Für Aktionen gilt seit #460 der Deckel 0, also gilt dort keine Aktion. Eine Aktion über dem Deckel wird verworfen.
- Passen mehrere, gewinnt die speziellste Ebene (`Gilt für`): angebot (Paket in `Pakete`), kanal (alle Kanäle des Angebots in `Kanäle`), kanal_art (alle Kanäle dieser Art), portal (`Portal` steht in `Leads.Quelle Portal`), kampagne. Danach kleinste `Priorität`, dann Name.
- `fester_aktionsrabatt`: Der Rabatt ist immer der Prozentwert der Aktion. `discount_percent` der Agentin zählt dann nicht, eine Begründung ist nicht nötig. `Rabattgrund` = „Aktion: Name“.
- `verhandlungsrabatt_bis`: Die Aktion ersetzt den Höchstwert. Die Agentin braucht weiter eine Begründung. `Rabattgrund` = „Aktion Name: Begründung“. Gibt sie keinen Rabatt, wird die Aktion nicht verknüpft.
- Ohne Aktion gilt bei Paketen das Paket-Max (sonst `default_max_rabatt_prozent`). Bei Kanälen gilt `Kanäle.Max Rabatt %` (#460).
- Mit Aktion: `Angebote.Aktion` und `Angebote.Kampagne` werden gesetzt. `Gültig bis` des Angebots ist höchstens das Ende der Aktion, sonst `Config.angebot_gueltig_tage`.
- Die Agentin bekommt nur Name, Prozent und gültig bis, nie die Regel. Die Rechnung nennt den Namen über `Rabattgrund` (`zahlung.ts`). Für die Angebotsmail gibt es die Variable `{{rabatt}}`, siehe `airtable/mail-vorlagen.md`.
- Platzhalter der Aktion in Mails (#231): `{{aktion_name}}`, `{{aktion_prozent}}`, `{{aktion_gueltig_bis}}`. „Mail senden“ liest sie selbst aus `Angebote.Aktion`; die Tools übergeben sie nicht. Quelle und Format: `airtable/mail-vorlagen.md`.
