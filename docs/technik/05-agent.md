# 05 Agent: Code, Tools, Einstellungen

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“.
- **Quelle:** [`agent/src/stepsales_agent/`](../../agent/src/stepsales_agent/), [`agent/pyproject.toml`](../../agent/pyproject.toml), [`agent/Dockerfile`](../../agent/Dockerfile), [`.env.example`](../../.env.example) auf `main`, Commit `cb51c8f`.
- **Nicht geprüft:** Welche Version auf LiveKit Cloud läuft. Laut [`docs/runbooks/deploy.md`](../runbooks/deploy.md) sind beide Agents am 2026-12-24 von `5287389` deployt, mit dem Kampagnen-Teil (#281); der Abgleich von n8n mit dem Quelltext ist #283. Der Stand von n8n steht in [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Stand in n8n“).

[Zurück zum Inhalt](README.md)

## Ein Code, mehrere Agents

Der Agent ist ein Python-Paket (`stepsales_agent`, Python 3.12 oder 3.13, LiveKit Agents SDK; Versionen in [`pyproject.toml`](../../agent/pyproject.toml)). Ein Prozess bedient genau einen Agent-Namen. Welcher das ist, bestimmen Umgebungsvariablen ([`config.py`](../../agent/src/stepsales_agent/config.py)):

| Einstellung | Wirkung |
| --- | --- |
| `STEPSALES_VARIANT=gptlive` | Agent `stepsales-gptlive`, Modell GPT-Live. Ausgehende Anrufe |
| `STEPSALES_VARIANT=gemini` | Agent `stepsales-gemini`, Modell Gemini Live |
| `STEPSALES_ROLE=inbound` | Agent `stepsales-inbound`. Eingehende Anrufe. `STEPSALES_VARIANT` bleibt Pflicht; laut [`inbound.md`](../runbooks/inbound.md) (Abschnitt „Secrets / Umgebung“) ist es `gptlive` |
| `LIVEKIT_AGENT_DEPLOYMENT=gemini` (bei Variante `gptlive`) | Das Non-Production-Deployment `gemini` von `stepsales-gptlive` fährt Gemini. Der registrierte Name bleibt; in Tool-Aufrufen und in Airtable meldet er sich als `stepsales-gemini` |

Produktiv vorgesehen sind `stepsales-gptlive` und `stepsales-inbound`; der A/B-Vergleich mit Gemini ist pausiert ([ADR-0021](../adr/0021-inbound-rolle-und-deployments.md), [`AGENTS.md`](../../AGENTS.md) §1).

## Die Module

| Datei | Aufgabe |
| --- | --- |
| [`main.py`](../../agent/src/stepsales_agent/main.py) | Einstieg. Ein Anruf je Job: Metadaten prüfen, Session starten, wählen, Mailbox erkennen, Zeitlimit, Ergebnis-Rückfall, auflegen. Eigener Pfad für Inbound |
| [`config.py`](../../agent/src/stepsales_agent/config.py) | Liest die Umgebungsvariablen in `Settings`. Bricht beim Start ab, wenn ein Pflichtwert fehlt |
| [`call_context.py`](../../agent/src/stepsales_agent/call_context.py) | Prüft die Dispatch-Metadaten (`parse_metadata`). Fail-closed |
| [`campaign.py`](../../agent/src/stepsales_agent/campaign.py) | Prüft das Feld `campaign` (`parse_campaign`): Längen, Format, erlaubte Werte |
| [`prompts.py`](../../agent/src/stepsales_agent/prompts.py) | Baut die Anweisungen: Basis-Prompt, Kampagnen-Block, Datenblock mit Lead-Werten. Liste `PORTAL_NAMES` |
| [`sales_agent.py`](../../agent/src/stepsales_agent/sales_agent.py) | Die Agentin mit ihren Tools. Kennt kein Modell |
| [`inbound.py`](../../agent/src/stepsales_agent/inbound.py) | Inbound-Agentin: drei zusätzliche Tools, Strategie nach Lead-Status, Kampagnen-Block nach der Zuordnung |
| [`n8n_client.py`](../../agent/src/stepsales_agent/n8n_client.py) | HTTP-Clients für den Tools-Webhook und den Inbound-Webhook |
| [`models.py`](../../agent/src/stepsales_agent/models.py) | Baut das Sprachmodell je Variante (LiveKit Inference oder direkt OpenAI) |
| [`strategies.py`](../../agent/src/stepsales_agent/strategies.py) | Sieben Gesprächsstrategien. Seit #210 nur noch Entwurf für Kampagne 1, für den Web-Test und für Tests. Enthält die vier Verbote, die für alle Kampagnen gelten (`COMMON_PROHIBITED`) |
| [`dnc_guard.py`](../../agent/src/stepsales_agent/dnc_guard.py) | Erkennt „nicht mehr anrufen“ in den Äußerungen der Person. Sicherung, falls das Modell das Ergebnis nicht speichert |
| [`dnc_marker.py`](../../agent/src/stepsales_agent/dnc_marker.py) | Legt bei einem erkannten Sperrwunsch das Merkmal `dnc_pending` (Call-ID, Lead-ID) in den Raum-Metadaten ab. Damit findet n8n den Fall auch, wenn die Meldung am Gesprächsende scheitert (#532) |
| [`auto_hangup.py`](../../agent/src/stepsales_agent/auto_hangup.py) | Legt auf, wenn das Ergebnis gespeichert ist und einige Sekunden niemand spricht |
| [`telemetry.py`](../../agent/src/stepsales_agent/telemetry.py) | Langfuse-Tracing über OpenTelemetry, für ausgehende und eingehende Gespräche (#14). Inbound startet es nach der Zuordnung des Anrufers; ohne erkannten Lead bleibt `stepsales.lead_id` leer, auch wenn der Lead erst im Gespräch zugeordnet wird |
| [`session_tags.py`](../../agent/src/stepsales_agent/session_tags.py) | Session Tags in LiveKit (#327) und Hook am Gesprächsende (#313): Etiketten und Qualitätsmeldung, siehe [Session Tags](#session-tags) |
| [`call_quality.py`](../../agent/src/stepsales_agent/call_quality.py) | Kennzahlen zur Gesprächsqualität (#313) aus Session-Bericht und Code-Zustand, siehe [Gesprächsqualität](#gesprächsqualität-313) |
| [`web_test.py`](../../agent/src/stepsales_agent/web_test.py) | Browser-Test: fiktiver Lead, simulierte Tools, kein n8n, kein SIP |

## Wer entscheidet was

Der Code besitzt Zustand und Wirkung. Das Modell führt nur das Gespräch.

| Entscheidung | Wer |
| --- | --- |
| Ob überhaupt gewählt wird | Code (`parse_metadata`, Testanruf-Sperre, Trunk vorhanden) |
| Wählen, Mailbox erkennen, auflegen | Code (`main.py`) |
| Maximale Gesprächsdauer | `Config.max_call_seconds` über n8n (#640), sonst `STEPSALES_MAX_CALL_SECONDS` (Standard 600 Sekunden); danach 90 Sekunden zum Abschließen |
| Ergebnis speichern | Modell über `log_call_outcome`; tut es das nicht, meldet der Code ein technisches Ergebnis |
| Technische Fehler melden | Code (`error_report.py`, #697): sammelt Log-Einträge der Stufe Fehler, auch die von LiveKit, und schickt sie nach dem Auflegen über `report_error`, damit auch Fehler beim Speichern des Ergebnisses dabei sind. Stürzt der Prozess ab, fehlt die Meldung |
| Gesprächsqualität melden | Code (`call_quality.py`, #313, deployt am 2026-12-24): schickt am Gesprächsende in `on_session_end` Zahlen und LiveKit-Session-ID über `report_call_quality`; Überlappungen zählt `main.py` aus den Zustandsereignissen. Scheitert die Meldung, wird sie geloggt und verschluckt |
| Sperrwunsch | Modell; zusätzlich erkennt der Code eindeutige Sätze und meldet dann `dnc_requested` statt `failed`. Scheitert diese Meldung, trägt „LiveKit-Ereignisse“ die Sperre über das Merkmal `dnc_pending` nach (#532) |
| Preis, Rabatt, Status, IDs | n8n, nie der Agent |

## Ablauf eines ausgehenden Anrufs im Code

1. `parse_metadata` prüft die Metadaten. Ungültig: Job beenden, kein Anruf.
2. Sperren: nur Testanrufe, solange `STEPSALES_TEST_CALLS_ONLY` nicht `false` ist. Ohne SIP-Trunk kein Anruf. Web-Test und SIP-Trunk schließen sich aus.
3. Anweisungen bauen. GPT-Live bekommt zwei Teile: Sprach-Anweisungen (Persona, Gesprächsführung) und Backend-Anweisungen (wann welches Tool). Gemini bekommt beides zusammen.
4. Session starten, dann über SIP wählen (`CreateSIPParticipant`, wartet auf Annahme).
5. Besetzt oder abgelehnt zählt als `no_answer`, nicht als Fehler. Mailbox: auflegen, Ergebnis `voicemail`.
6. Gespräch. Tool-Aufrufe gehen an n8n.
7. Ende über `end_call`, über das automatische Auflegen oder über das Zeitlimit. Beim Beenden: Ergebnis-Rückfall, Clients schließen, Raum löschen.

Ergebnis-Rückfall (`fallback_outcome`, #639), wenn die Agentin kein Ergebnis gespeichert hat; der erste Treffer gilt:

1. Sperrwunsch erkannt: `dnc_requested`.
2. Zusage im Gespräch schon festgehalten: Zweittermin eingetragen (`second_appointment_booked`), Rückruf bestätigt (`callback_agreed`), Rechnung gesendet (`closed`), Angebot gesendet (`offer_promised`).
3. Person hat aufgelegt: `no_answer`, neuer Versuch nach [ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md) (Entscheidung Denis, 2026-12-22). Das gilt auch, wenn sie schon während der Mailbox-Erkennung auflegt. Ausnahme: Die Agentin war dran und blieb stumm, dann `failed`, damit der Fehler-Stopp greift. Die Ausnahme gilt nur ausgehend: Bei Inbound bleibt es `no_answer`, weil `failed` den Lead sperren und einen vereinbarten Rückruf stoppen würde; der Fehler-Stopp zählt eingehende Anrufe nicht. Hat die Inbound-Agentin in mindestens 8 Sekunden ab dem Verbinden (`SILENT_AGENT_AFTER_S`, Annahme; Zuordnung und Start der Session zählen mit) nichts gesagt, beginnt die Zusammenfassung stattdessen mit „Agentin blieb stumm“; daraus macht „Alert“ einen Eintrag im Fehler-Log (#669). Legt der Anrufer schon während der Zuordnung auf, meldet das SDK (livekit-agents 1.8.13) das nicht. Der Agent prüft deshalb nach dem Start der Session, ob der Anrufer noch im Raum ist, und beendet den Job sonst sofort nach denselben Regeln (#675).
4. Sonst der technische Grund (`failed`, `no_answer`, `voicemail`).

Der Inbound-Pfad steht in [01 Überblick](01-ueberblick.md#ablauf-eingehender-anruf) und in [`inbound.md`](../runbooks/inbound.md).

## Session Tags

Seit #327 trägt jede Session in LiveKit Etiketten (Session Tags). Evals können sie lesen und so nur auf der passenden Gesprächsart laufen. Die Session-Liste zeigt und filtert sie nicht, siehe „Wo die Tags stehen“ unten. Modul: [`session_tags.py`](../../agent/src/stepsales_agent/session_tags.py); Entscheidung: #312, Option 1.

| Tag | Quelle im Code | Zeitpunkt |
| --- | --- | --- |
| `role:outbound` / `role:inbound` | `Settings.role` | Start |
| `test:true` | `CallContext.test` oder Web-Test (`STEPSALES_WEB_TEST`) | Start |
| `call_type:<art>` | `CallContext.call_type` (`erstgespraech`, `zweittermin`, `rueckruf`, `inbound`) | Start |
| `campaign:<id>` | Outbound: `Campaign.id` aus den Metadaten | Start, falls vorhanden |
| `campaign:<id>` (Inbound) | `CallState.campaign_id`: geprüfte ID (`parse_campaign`) der Kampagne, die n8n bei der Zuordnung mitschickt (`lookup_caller` vor der Begrüßung oder `link_inbound_call`); nicht bei DNC | Ende, falls zugeordnet |
| `deployment:<name>` | `LIVEKIT_AGENT_DEPLOYMENT`: leer → `deployment:production`; beginnt mit `dev-` (`lk agent dev`) → `deployment:dev`; sonst der Name, klein geschrieben; fehlt die Variable → kein Tag | Start |
| `outcome:<ergebnis>` oder `outcome:not_logged` | `CallState.outcome`, nur Werte aus der festen Liste von `log_call_outcome` | Ende |
| `tools:unavailable` | `CallState.tool_failures > 0` | Ende |
| `hormones:on` | `CallContext.hormones_enabled` (Hormon-Modul, #360) | Start, falls eingeschaltet |
| `hormone_profile:<profil>` | `CallState.hormones.reached`: jedes erreichte Profil des Hormon-Moduls, nur Namen aus der festen Liste | Ende, falls eingeschaltet |

- Die Werte kommen nur aus geprüftem Code-Zustand, nie als freier Text vom Modell. Keine Namen, Nummern, Adressen, Lead- oder Anruf-IDs.
- Die Start-Tags setzt `main.py` in beiden Pfaden (`tag_session_start`). Die Tags am Ende setzt der Hook `on_session_end` in `build_server`. Laut Quelltext von `livekit-agents` 1.8.13 (`ipc/job_proc_lazy_main.py`) läuft er vor dem Hochladen des Session-Berichts, die Shutdown-Callbacks erst danach.
- `outcome:not_logged` heißt: Die Agentin hat kein Ergebnis gespeichert. Das Ersatzergebnis des Codes (siehe „Ergebnis-Rückfall“ oben) schreibt der Shutdown-Callback, also nach dem Hochladen; es steht deshalb nicht als Tag an der Session.
- Ein Fehler beim Taggen wird geloggt und bricht kein Gespräch ab.
- Ohne Session lädt das SDK keinen Bericht hoch, dann gibt es auch keine Tags. Im Outbound startet die Session vor dem Wählen; nicht angenommene Anrufe und Mailbox haben also Tags (`outcome:not_logged`). Im Inbound gibt es ohne beigetretenen Anrufer keine Tags.
- **Wo die Tags stehen** (in LiveKit gelesen am 2026-12-22, #327):
  - Im Session-Bericht: Dashboard, Session → Agent insights → Transcript → Eintrag „Session options“, Attribut `session.tags`. Belege: `RM_Gq46tD88FVJS` (Inbound: `call_type:inbound`, `deployment:production`, `outcome:not_logged`, `role:inbound`, `test:true`) und `RM_LaZKZNZvrhM2` (Outbound, zusätzlich `campaign:<id>`).
  - In Evals: Eine Regel liest sie als Variable `tags`, zum Beispiel `{"in": ["role:outbound", {"var": "tags"}]}`. Geprüft mit einem Probe-Eval ohne Judges an der Console-Session `RM_VXwz95NFcFHs`: beide Regeln (`role:outbound`, `test:true`) „pass“; das Probe-Eval ist wieder gelöscht.
  - **Nicht** im Feld `tags` der Session: `lk analytics session list --json` zeigt dort nur Tags der Plattform (bei Console-Sessions `lk.session.source` mit dem Wert `console`), `lk analytics session list --tag role:inbound` findet nichts, und die Session-Liste im Dashboard hat weder Spalte noch Filter für Tags.
- Werte von `LIVEKIT_AGENT_DEPLOYMENT` laut LiveKit-Doku ([Server options](https://docs.livekit.io/agents/server/options/), [Non-production deployments](https://docs.livekit.io/deploy/agents/deployments/)), gelesen in der Sitzung von Denis am 2026-12-10 (Kommentar in PR #330): Produktion = leere Zeichenkette, anderes Deployment = sein Name, `lk agent dev` = zufällige `dev-`-ID, sonst nicht gesetzt. In den Sessions vom 2026-12-21 steht `deployment:production` (#327).

## Gesprächsqualität (#313)

**Deployt am 2026-12-24 (zuerst mit `main` `ffbb283`); im Web-Test simuliert, also noch ohne echte Werte.** Am Gesprächsende bildet `call_quality.py` nur Zahlen und die LiveKit-Session-ID und schickt sie über den Tools-Webhook (`report_call_quality`, kein Modell-Tool) an n8n. Der Hook `on_session_end` (`session_tags.py`) läuft, während der Tools-Client noch offen ist; geschlossen wird er erst im Shutdown-Callback `on_shutdown`. Deshalb steht die Meldung dort und nicht in `log_call_outcome`, das meist mitten im Gespräch läuft. Ein Fehler wird geloggt und bricht weder das Gespräch noch die Session Tags ab.

| Kennzahl | Quelle (livekit-agents 1.8.13, in `agent/.venv` geprüft) |
| --- | --- |
| `LiveKit Session-ID` | `SessionReport.room_id` = `ctx.job.room.sid` (`RM_…`), nicht der Raumname |
| Antwortzeit Median/Max/Messwerte | `ChatMessage.metrics["e2e_latency"]` je Assistant-Nachricht (Sekunden → ms, gerundet); GPT-Live liefert den Wert nur, wenn eine unbeantwortete Nutzeräußerung vorausging. Ohne Messwert bleiben Median/Max leer, nie 0 |
| Antworten Agentin | Zahl der Assistant-`ChatMessage` in `report.chat_history` |
| Überlappungen | In `main.py` gezählt: `user_state_changed` auf `speaking`, während `agent_state_changed` zuletzt `speaking` war (`CallState.overlaps`). Keine bewiesene Unterbrechung; GPT-Live wertet Dazwischenreden im SDK nicht als Unterbrechung |
| Tool-Fehler | `FunctionCallOutput.is_error = true` im Session-Bericht, auch fachliche Ablehnungen |
| Tool-Ausfälle | `CallState.tool_failures` (Webhook nicht erreichbar) |

Es gehen nie Transkript, Nachrichtentexte, Namen, Nummern oder Lead-Daten hinaus. Die acht Felder in `Anrufe` sind in Airtable am 2026-12-24 angelegt ([`airtable/schema.md`](../../airtable/schema.md)); n8n schreibt sie über „Agent-Tools“, Tagesbericht und Dashboard lesen sie (Kachel „Gesprächsqualität“). Vertrag: [`tools-webhook.md`](../contracts/tools-webhook.md), Abschnitt „Gesprächsqualität“.

## Aufbau des Prompts

| Schicht | Inhalt | Woher |
| --- | --- | --- |
| Basis | Rolle, Sprechweise, Pflichtregeln (KI-Offenlegung, Marke, E-Mail bestätigen, „nicht mehr anrufen“, keine erfundenen Fakten), Gesprächsablauf | Code: [`prompts.py`](../../agent/src/stepsales_agent/prompts.py) |
| Kampagne | Produkt, Ziel, Einstieg, Fragen, Positionierung, Einwände, Aktionshinweis, Verbote | Airtable, über das Feld `campaign` |
| Lead | Firma, Ansprechpartner, Stelle, Portal, Anzeigentext, Gesprächsstand; #499 zusätzlich im `CallContext`: Alter der Anzeige in Tagen (aus `anzeigen_datum` in `Europe/Berlin` berechnet), Anzahl Anzeigen der Firma in 30 Tagen und Stand-Datum aus TheirStack. Im Prompt stehen daraus `Alter der Anzeige` und, ohne Zahl, `Weitere Anzeigen` | Airtable, über die Metadaten; steht in einem markierten Datenblock mit dem Hinweis, dass er nur Daten enthält |
| Gesprächslage (optional) | Abschnitt „Gesprächslage“ für die Sprecherin und Regeln zu `update_hormones` für das Backend-Modell; im Gespräch angehängte Lage-Hinweise | Code: [`hormones.py`](../../agent/src/stepsales_agent/hormones.py), nur mit `hormones_enabled` ([08 Hormon-Modul](08-hormone.md)) |

Ein Portal nennt die Agentin nur, wenn es in `PORTAL_NAMES` steht; sonst steigt sie neutral ein ([`AGENTS.md`](../../AGENTS.md) §5). Jede Änderung am Prompt oder an Stimme, Modell und Pausen folgt [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md) ([ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md)).

## Die Tools der Agentin

Neun Tools der Agentin gehen über den Tools-Webhook an n8n. Dazu kommen die zwei internen Meldungen des Agent-Codes (`report_error` #697, `report_call_quality` #313), `end_call` (LiveKit, kein Webhook) und im Inbound drei Tools über den Inbound-Webhook.

| Tool | Zweck | Prüfung schon im Agent |
| --- | --- | --- |
| `kanaele_empfehlen` | bis zu drei Kanäle aus dem Katalog mit Preis und Begründung; seit #438 liefert n8n je Kanal zusätzlich `leistungen` und `aussagen` (der Agent-Code reicht das Ergebnis unverändert durch; Tool-Beschreibung und Prompt nennen die Schlüssel noch nicht) | `dringlichkeit` nur niedrig, mittel, hoch; `budget` positiv; `berufsfeld` nur einer von 13 Werten |
| `kanal_suchen` | bestimmtes Portal oder Produkt im ganzen Katalog suchen; nicht im Angebot → klares Nein mit Alternative (ADR-0038) | `suchbegriff` 2 bis 80 Zeichen |
| `qualify_lead` | Qualifizierung speichern (nur genannte Felder) | – |
| `create_offer` | Angebot für ein bis drei Kanäle, keine Pakete (#440; n8n lehnt `package_id` ab) | ein bis drei verschiedene `kanal_ids`; Rabatt nicht negativ und höchstens der Wert aus dem JSON (#460); bei Rabatt Begründung Pflicht |
| `confirm_email` | bestätigte E-Mail-Adresse als Zustand festhalten (#523); läuft im Agent, kein Webhook | nur mit `confirmed=true` und gültiger Adresse |
| `confirm_callback` | im Gespräch vereinbarte Rückrufzeit als Zustand festhalten (#592); läuft im Agent, kein Webhook | nur mit `confirmed=true` und einer Zeitangabe in ISO 8601 (Zeitpunkt, Tag oder Woche, #645); `log_call_outcome` mit `callback_agreed` nur danach |
| `send_followup` | Mail (Angebot, Zusammenfassung, Material) an die bestätigte Adresse | bei `offer` muss eine `offer_id` da sein, bei `material` ein bis drei `kanal_ids` (#627); Adresse muss die aus `confirm_email` sein; höchstens 5 Mails je Gespräch |
| `schedule_second_call` | Zweittermin eintragen; `topic` ist Pflicht | mit `email` nur an die Adresse aus `confirm_email` |
| `save_billing_address` | bestätigte Rechnungsanschrift speichern | nur mit `confirmed=true` |
| `send_payment_link` | Rechnung zu einem Angebot auslösen | nur für eine `offer_id` aus diesem Gespräch, mit `purchase_confirmed=true`, nach `save_billing_address` in diesem Gespräch und an die Adresse aus `confirm_email` |
| `log_call_outcome` | Ergebnis speichern, genau einmal am Ende; mit `human_requested`, wenn die Person einen Menschen sprechen will (#637), und `open_questions` für unbeantwortete Fragen (#611) | den Wunsch meldet der Code am Ende nach, falls das Modell ihn nicht gespeichert hat (`human_guard.py`); ein Sperrwunsch geht vor; `open_questions` werden bereinigt und auf 5 Fragen mit insgesamt höchstens 10.000 Zeichen begrenzt (`open_questions.py`); E-Mail-Adressen bleiben im Klartext, Links und Nummern werden entfernt |
| `end_call` | auflegen | – |
| `lookup_caller`, `link_inbound_call`, `create_inbound_lead` | nur Inbound: Anrufer zuordnen | verknüpft werden nur Leads, die n8n vorgeschlagen hat |
| `update_hormones` | nur mit eingeschaltetem Hormon-Modul (#360): Das Backend-Modell meldet die Gesprächslage; läuft im Agent, kein Webhook. Anleitung: [08 Hormon-Modul](08-hormone.md) | unbekannte Lage → `neutral`, unbekannte Stärke → `mittel`; der genannte Grund wird nicht gespeichert |

Bewusst **kein** Tool: eine Zahlung als bezahlt markieren ([ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).

Tools liefern Fakten als kompaktes Objekt, keine fertigen Sätze. Lehnt n8n fachlich ab, bekommt das Modell den Fehlercode als Fakt. Ist n8n nicht erreichbar, bekommt es den Hinweis, das offen zu sagen. Bleibt nach einer Zeitüberschreitung unklar, ob n8n gearbeitet hat, behauptet die Agentin weder Erfolg noch Fehlschlag, und der Code löst die Aktion nicht noch einmal aus (#639). Im Inbound sind die Verkaufs-Tools gesperrt, bis der Anrufer einem Lead zugeordnet ist.

Argumente, Rückgaben und Regeln in n8n: [`tools-webhook.md`](../contracts/tools-webhook.md), [`inbound-webhook.md`](../contracts/inbound-webhook.md). Zusammenfassung: [04 Verträge](04-vertraege.md).

## Umgebungsvariablen

Namen ohne Werte. Die Vorlage ist [`.env.example`](../../.env.example); gelesen werden sie in [`config.py`](../../agent/src/stepsales_agent/config.py). Werte stehen lokal in `.env` (nicht im Repo) und auf LiveKit Cloud als Agent-Secrets.

| Variable | Pflicht | Bedeutung |
| --- | --- | --- |
| `STEPSALES_VARIANT` | ja | `gptlive` oder `gemini` |
| `STEPSALES_ROLE` | nein | `outbound` (Standard) oder `inbound` |
| `N8N_TOOLS_WEBHOOK_URL`, `N8N_TOOLS_WEBHOOK_SECRET` | ja, außer im Web-Test | Adresse (https) und Secret des Tools-Webhooks |
| `N8N_INBOUND_WEBHOOK_URL` | nur Inbound: ja, wenn die Tools-Adresse nicht auf `/stepsales-tools` endet | Adresse des Inbound-Webhooks (https). Fehlt sie, leitet `config.py` sie nur dann aus der Tools-Adresse ab, wenn diese auf `/stepsales-tools` endet (dann `…/stepsales-inbound`). Sonst bricht der Inbound-Agent beim Start mit einem Fehler ab. Im Web-Test nicht nötig |
| `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` | Outbound mit Telefonie: ja | SIP-Trunk für ausgehende Anrufe ohne eigene Nummer der Kampagne (`sip_trunk_id` in den Metadaten geht vor, #243). Zusammen mit `STEPSALES_WEB_TEST=true` bricht der Start ab (`config.py`). Für den Inbound-Agent sagt [`inbound.md`](../runbooks/inbound.md) „nicht setzen“ (er wählt nie); das ist eine Betriebsregel, der Code verbietet es nicht |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | lokal ja | Auf LiveKit Cloud setzt sie die Plattform selbst |
| `STEPSALES_TEST_CALLS_ONLY` | nein | Standard `true`: nur Testanrufe. Erst `false` erlaubt echte Leads |
| `STEPSALES_INBOUND_TEST_NUMBERS` | nein | Inbound nimmt bis zum Pilot nur diese Nummern an |
| `N8N_TRANSCRIPT_WEBHOOK_URL` | nein | #483: Adresse (https) des Webhooks „Transkript ablegen“. Leer (Standard): Der Agent schickt kein Transkript. Im Web-Test immer aus |
| `STEPSALES_TRANSCRIPT_TEST_ONLY` | nein | Standard `true`: nur Testgespräche verlassen den Agent. Nur genau `false` hebt das auf (erst nach Entscheidung Denis, #4) |
| `STEPSALES_WEB_TEST` | nein | `true`: Browser-Test mit simulierten Tools |
| `STEPSALES_WEB_TEST_HORMONES` | nein | nur zusammen mit `STEPSALES_WEB_TEST=true`: Hormon-Modul im fiktiven Lead einschalten (#360). Im Betrieb kommt der Schalter aus `Config.hormones_enabled` |
| `STEPSALES_GPTLIVE_BACKEND` | nein | `openai` (Standard seit #549) oder `inference` als Rückfall mit `STEPSALES_MODEL=openai/gpt-live-1` ([ADR-0013](../adr/0013-gptlive-direkt-ueber-openai.md), [ADR-0036](../adr/0036-gpt-live-1-1-direkt-ueber-openai.md), [ADR-0039](../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)) |
| `OPENAI_API_KEY` | bei `openai` (Standard) | eigener Schlüssel; nur als Secret |
| `OPENAI_BASE_URL` | nein | weglassen oder leer = globaler Endpunkt (USA). **Leer, aber vorhanden, wäre gefährlich:** die SDKs lesen die Variable selbst und kennen kein „leer heißt Standard“; `load_settings()` entfernt leere Werte deshalb aus der Umgebung (#586). EU-Endpunkt `https://eu.api.openai.com/v1` nur mit Key aus einem OpenAI-Projekt der Region Europa (#553). Der Code erzwingt keinen Endpunkt (#556) |
| `STEPSALES_MODEL`, `STEPSALES_VOICE`, `STEPSALES_GEMINI_MODEL`, `STEPSALES_GEMINI_VOICE` | nein | Sprachmodell und Stimme; sonst die Standards aus `config.py` (GPT-Live seit #580: `openai/gpt-live-1.2`, [ADR-0039](../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)) |
| `STEPSALES_GPTLIVE_BACKEND_MODEL` | nein | Backend-Responses-Modell bei GPT-Live; Voreinstellung `gpt-6-luna` aus `config.py`, das Secret gewinnt. **Nackter Slug**, kein `openai/`-Präfix — der Wert geht roh an die Responses-API. Weicht das Secret vom Code-Stand ab, steht beim Start eine Warnung im Log |
| `STEPSALES_MAX_CALL_SECONDS`, `STEPSALES_TOOLS_TIMEOUT_S` | nein | Gesprächsgrenze (600), wenn n8n keine gültige mitschickt (#640), und Zeitlimit je Tool-Aufruf (8 Sekunden) |
| `STEPSALES_COMPANY_NAME`, `STEPSALES_COMPANY_OWNER`, `STEPSALES_PERSONA_NAME`, `STEPSALES_TIMEZONE` | nein | Marke, Vertragspartner, Persona, Zeitzone |
| `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | nein | Tracing läuft nur, wenn alle drei gesetzt sind |

Welche Secrets ein Deployment je Modus braucht: [`deploy.md`](../runbooks/deploy.md), „Secrets je Modus“.

## Lokal arbeiten und testen

Alle Befehle im Ordner `agent/` ([`AGENTS.md`](../../AGENTS.md) §8):

| Zweck | Befehl |
| --- | --- |
| Setup | `uv sync` |
| Unit-Tests, ohne Netz | `uv run pytest` |
| Einmalig, damit die Tests der n8n-Code-Nodes laufen | `cd ../n8n/workflows && npm ci --ignore-scripts` |
| Lint und Format | `uv run ruff check src tests`, `uv run ruff format src tests` |
| Verhaltenstests mit echtem Modell (kostet) | `uv run --env-file ../.env pytest -m live` |

Die Tests unter [`agent/tests/`](../../agent/tests/) prüfen nicht nur den Agent. `test_n8n_*.py`, `test_lead_*.py` und `test_theirstack_core.py` führen die Code-Nodes der Workflows und die Bibliothek mit fiktiven Daten aus; weitere Tests halten Schema, Verträge und Doku gleich (zum Beispiel `test_config_keys.py`, `test_schema_contract.py`, `test_kampagnen_schema.py`).

Ohne Telefon testen: `STEPSALES_WEB_TEST=true` und die Agent Console von LiveKit oder `lk agent simulate` mit [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml). Der `console`-Modus geht nicht, weil der Agent einen SIP-Teilnehmer erwartet. Einzelheiten: [`deploy.md`](../runbooks/deploy.md).

## Deploy

`lk agent deploy` lädt den Inhalt von `agent/` aus dem lokalen Arbeitsverzeichnis hoch, gebaut mit dem [`Dockerfile`](../../agent/Dockerfile). Je produktivem Agent gibt es eine Config-Datei: [`livekit.toml`](../../agent/livekit.toml) (Outbound) und [`livekit.inbound.toml`](../../agent/livekit.inbound.toml) (Inbound). Deploy nur nach „bestätige“. Schritte, Kontrolle und Rollback: [`deploy.md`](../runbooks/deploy.md), [`inbound.md`](../runbooks/inbound.md), [`rollback.md`](../runbooks/rollback.md).
