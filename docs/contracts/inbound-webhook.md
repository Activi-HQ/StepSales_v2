# Vertrag: Inbound-Agent → n8n-Inbound-Webhook

Workflow „StepSales – Inbound“ (`jkSywgFAkTd5nmuJ`, inaktiv), Quelle [`n8n/workflows/src/inbound.ts`](../../n8n/workflows/src/inbound.ts).
Eigener Webhook nur für die Zuordnung des Anrufers. Verkauf, Angebot, Termin und Ergebnis laufen danach über den [Tools-Webhook](tools-webhook.md) mit derselben `call_id`.

Stand: Export des Live-Stands vom 2026-11-26 (#65). Agent-Seite gibt es noch nicht (#69).

## Request

`POST https://n8n.activi.io/webhook/stepsales-inbound`

| Header | Wert |
| --- | --- |
| `X-StepSales-Secret` | dasselbe Secret wie beim Tools-Webhook (Credential „StepSales Tools Secret“) |

```json
{"tool": "lookup_caller", "call_id": "call-…", "agent": "stepsales-inbound",
 "args": {"caller_number": "+49…"}}
```

Anders als beim Tools-Webhook: kein `lead_id` auf oberster Ebene, kein `seq`, kein `Idempotency-Key`. Wiederholungen sind trotzdem unschädlich, weil der Anruf per `Call-ID` upserted wird.

| Feld | Regel |
| --- | --- |
| `tool` | `lookup_caller`, `link_inbound_call` oder `create_inbound_lead` |
| `agent` | genau `stepsales-inbound` |
| `call_id` | `^[A-Za-z0-9_-]{1,100}$` |
| `args` | Objekt |

Telefonnummern (`caller_number`, `spoken_number`, `telefon`) werden zu E.164 normalisiert (`0…` → `+49…`, `00…` → `+…`); ungültige werden verworfen. `firma` und `name` werden auf 80 Zeichen gekürzt, Anführungszeichen, `\` und `{}` entfernt.

## Response

| Fall | Status | Body |
| --- | --- | --- |
| Erfolg | 200 | `{"ok": true, "data": {…}}` |
| Fachliche Ablehnung | 200 | `{"ok": false, "error": {"code": "…", "message": "…"}}` |
| Schemafehler | 400 | `{"ok": false, "error": {"code": "bad_request", "message": "…"}}` |

## Tools

### `lookup_caller`

Zu Gesprächsbeginn mit der SIP-Caller-ID, bei Bedarf erneut mit genannter Nummer, Firma oder Name.

- args: `caller_number`, `spoken_number`, `telefon`, `firma`, `name` (oder `ansprechpartner`) – alle optional
- Suche in `Leads`: Telefon normalisiert gleich **oder** Firma/Ansprechpartner enthält den Text (ab 3 Zeichen; bei der Firma ohne Rechtsform wie „GmbH“, „& Co. KG“, „e.K.“), max. 5 Treffer
- **Erkannt nur über `caller_number`** (SIP-Anruferkennung, #521): genau ein Treffer mit dieser Nummer → `identified: true`, Anruf mit Lead verknüpft, Lead gesperrt. Eine genannte Nummer (`spoken_number`, `telefon`), Firma oder Name liefert nur Kandidaten
- data: `identified`, `lead_id`, `confirm_needed`, `persona`, `firma_name`, `matches[]` (max. 3), `hint`, `kampagne` (nur bei `identified`, sonst `null`)
- `kampagne` (#214, in n8n; `angebot` seit 2026-12-24): Kampagne des Leads im Format von `campaign` der [Dispatch-Metadaten](dispatch-metadata.md) mit `angebot` (#460), dazu `inbound_bezug` (Text oder `null`) und `inbound_hinweise[]` aus `Kampagnen.Inbound-Bezug` und `Kampagnen.Inbound-Hinweise`. Gleiche Regeln wie im Dispatcher (laufende Kampagne, `Test` nur für Testdaten-Leads, gültiger Leitfaden nach `Leads.Strategie`, Aktionshinweis); der Code ist eine wörtliche Kopie aus `dispatcher.ts`, ein Test prüft das. Sonst `null`: unbekannter Anrufer, Lead ohne Kampagne, Kampagne pausiert oder beendet, kein gültiger Leitfaden, Lesefehler.
- Am Anruf (#224, Quelltext, noch nicht in n8n): Mit `kampagne` schreiben `lookup_caller` und `link_inbound_call` auch `Anrufe.Strategie` und `Anrufe.Prompt-Version` (Format wie beim Dispatcher, mit Textversion). Ohne Kampagne, bei DNC und bei zu langen Inbound-Texten nicht. `Anrufe.Kampagne` bleibt leer: Tageslimit und Fehler-Stopp des Dispatchers zählen darüber.
- Agent-Seite (#214): Der Agent prüft `kampagne` mit `campaign.parse_campaign` und hängt den Kampagnen-Block an die Inbound-Strategie in `strategie`. Ungültig oder `null` → neutraler Inbound-Ablauf, kein Abbruch. Bei DNC kein Kampagnen-Block. Das rohe Objekt geht nie ans Modell.
- `matches[]` bei `identified: true`: `lead_id`, `match` (`telefon`), `firma`, `ansprechpartner`, `rolle`, `anzeigen_titel`, `quelle_portal`, `anzeigen_datum`, `anzeigen_text`, `anzeigen_url`, `anzeigen_anzahl_30_tage`, `anzeigen_anzahl_stand`, `status`, `naechster_schritt`, `interesse`, `einwand`, `rueckruf_am`, `dnc`, `zuletzt_angerufen`, `anrufhistorie[]` (letzte 5 Zeilen). `Notizen Team` gehen nie an die Agentin (#521)
- `matches[]` ohne Erkennung (Kandidaten, #521): nur `lead_id`, `match: "kandidat"`, `firma`
- DNC-Lead: `hint` sagt „Anliegen aufnehmen, nicht verkaufen“
- `hormones_enabled` (#360, optional): Boolean aus `Config.hormones_enabled`. Der Agent liest ihn nur aus der ersten Suche vor der Begrüßung; nur `true` schaltet das Hormon-Modul ein. Aus allen Tool-Ergebnissen, die das Modell sieht, nimmt der Agent das Feld heraus. Der Quelltext von „Lookup: build“ sendet es seit PR 2 zu #360; in n8n noch nicht übernommen.
- `max_call_seconds` (#640, optional): Gesprächsgrenze aus `Config.max_call_seconds`, gleiche Regel wie in den [Dispatch-Metadaten](dispatch-metadata.md). Der Agent liest sie nur aus der ersten Suche vor der Begrüßung und nimmt sie aus allen Tool-Ergebnissen heraus, die das Modell sieht. Fehlt sie, ist sie ungültig oder scheitert die Suche, gilt `STEPSALES_MAX_CALL_SECONDS`. In n8n noch nicht übernommen.
- `anzeigen_text`, `anzeigen_url` (#152): Text (höchstens 7.000 Zeichen) und Link der Anzeige aus `Leads.Anzeige`, sonst `null`. Gleiche Regeln wie in den [Dispatch-Metadaten](dispatch-metadata.md). Gelesen in „Lookup: find postings“ bzw. „Link: find posting“; ein Fehler dort verhindert die Zuordnung nicht, die Felder sind dann `null`. **In n8n veröffentlicht am 2026-12-07, 02:05 Uhr** (Version `eb0267cf-6a4d-4139-89c6-1abee1d7bfe2`), nach dem Deploy der Agents ([`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Stand in n8n: Anzeige an die Agentin“).
- Agent-Seite: Der Anzeigentext ist fremder Inhalt. Er kommt nur bereinigt in den Datenblock des Prompts, und zwar wenn die Nummer den Lead vor der Begrüßung eindeutig erkennt. Aus den Tool-Ergebnissen von `lookup_caller` und `link_inbound_call`, die das Modell im Gespräch sieht, nimmt der Agent beide Felder heraus (`inbound.for_model`). Wird der Anrufer erst im Gespräch zugeordnet, kennt die Agentin den Anzeigentext deshalb nicht.
- `anzeigen_anzahl_30_tage`, `anzeigen_anzahl_stand` (#499, in n8n seit 2026-12-24): Anzahl aller Anzeigen der Firma in den letzten 30 Tagen laut TheirStack und Stand-Datum des Abrufs, gelesen aus denselben zwei Airtable-Feldern an der verknüpften Anzeige wie im [Dispatcher](dispatch-metadata.md) (Abschnitt „Optional: Kurzbrief“). Leer oder ungültig (z. B. Apify-Anzeige) → `null`. Der Agent übernimmt gültige Werte in den `CallContext` (`match_to_context`) und verwirft ungültige ohne Abbruch; `inbound.for_model` nimmt beide aus den Tool-Ergebnissen heraus, weil die Agentin keine Zahl nennen soll. Das Alter der Anzeige rechnet der Agent aus `anzeigen_datum` (Europe/Berlin, Tag des Anrufs).

- **Angerufene Nummer (#243, Quelltext, noch nicht in n8n):** Alle drei Tools nehmen optional `called_number` (`sip.trunkPhoneNumber`, setzt der Code des Agents, nie das Modell). Gehört sie genau einer Kampagne im Status `Aktiv` oder `Test` (`Kampagnen.Rufnummer`), kommt `kampagne` von dort, auch wenn der Lead zu einer anderen gehört. `Leads.Kampagne` ändert sich dadurch nicht; `angebot` folgt weiter der Kampagne des Leads (wie `create_offer`), und eine Aktion der anderen Kampagne wird nicht genannt. Fehlt die Nummer, ist sie `Config.anzeigenummer`, unbekannt oder bei mehreren Kampagnen eingetragen, zählt `Leads.Kampagne` wie bisher.

### `link_inbound_call`

Wenn der Anrufer einen Treffer bestätigt hat.

- args: `lead_id` (Pflicht, `rec…`), optional `caller_number`, `called_number` (#243)
- Fehler: `lead_not_found`; `call_lead_mismatch`, wenn der Anruf schon einem anderen Lead gehört
- data: `linked: true`, `lead` (wie `matches[]`, `match: "bestaetigt"`), `dnc`, `kampagne` (wie bei `lookup_caller`)

### `create_inbound_lead`

Wenn es keinen Treffer gibt.

- args: `firma` oder `name` (mind. eins, ≥ 2 Zeichen), optional `caller_number`/`telefon`, `email`, `rolle`, `anliegen`
- Gibt es die **Anrufernummer** (`caller_number`) schon als Lead, wird kein neuer angelegt (`existing: true`), der Anruf wird diesem Lead zugeordnet. Dasselbe gilt, wenn eine genannte Nummer (`telefon`) **und** die genannte `firma` (ohne Rechtsform, ab 3 Zeichen, in `Leads.Firma` enthalten) zum selben Lead passen, auch ohne Anruferkennung (#645, in n8n live seit 2026-12-22, 18:14 Uhr). Die Anruferkennung geht vor. Eine genannte Nummer allein ordnet nie einem bestehenden Lead zu (#521)
- Trägt der Anruf schon einen Lead (Wiederholung, auch bei unterdrückter Nummer), bleibt es dieser: `existing: true`, kein zweiter Lead. Das geht allen anderen Regeln vor (2026-12-26, nur Quelltext)
- Neuer Lead: `Status = reached`, `Quelle Portal = inbound`, `Wählbar = false`, `Testdaten` nach `Config.test_mode`, Anliegen in `Notizen Team`
- data: `lead_id`, `created`, `existing`, `status` (bei `existing` der Status des Leads, sonst `reached`), `dnc` (bei `existing` `Leads.DNC`), `hint`, `kampagne` (#243: nur wenn die angerufene Nummer einer laufenden Kampagne gehört, sonst `null`; ein neuer Lead bekommt dann auch `Leads.Kampagne`). Der Agent übernimmt Status und DNC; bei DNC Inbound-Strategie ohne Verkauf (#521)

### Call-ID (Agent)

Die Call-ID eines eingehenden Anrufs enthält keine Anrufernummer (#521, M24): Raumname ohne jede Ziffer (auch formatierte Nummern, #542), gekürzt, dazu ein Zufallsteil (`secrets.token_hex(6)`), z. B. `call-abc-1a2b3c4d5e6f`.

## Nebenwirkungen in Airtable

| Tabelle | Was |
| --- | --- |
| `Anrufe` | Upsert per `Call-ID`: `Typ = inbound`, `Agent = stepsales-inbound`, `Modell = inbound`, `Anrufer-Nummer`, `Start` (nur beim ersten Mal), `Lead` sobald bekannt, `Testdaten` |
| `Leads` | `Reserviert bis` = jetzt + `Config.inbound_hold_minutes` (Standard 60, min. 5) – sperrt den Lead für den Dispatcher |
| `Leads` | nur bei `create_inbound_lead` ohne Dublette: neuer Datensatz |

Config-Schlüssel: `anzeigenummer` (#243), `timezone`, `inbound_hold_minutes`, `test_mode`, `agent_persona`, `firma_name`, `hormones_enabled`, `max_call_seconds`.
