# Runbook: SIP-Trunk LiveKit ↔ FusionPBX ↔ sipgate (#18)

Vorbereitet am 2026-12-08 (Entwurf), Stand nachgezogen am 2026-12-14. **Freigabe von Denis (Chat, 2026-12-10, 13:33 Uhr, #18):** Adel darf mit der Einrichtung bei sipgate, FusionPBX und LiveKit beginnen; das Ticket liegt bei Adel, der seit dem 2026-12-10 Zugang zu sipgate und FusionPBX hat. Die frühere Reihenfolge („letztes Ticket vor dem Pilot“, 2026-12-05) ist damit überholt. **Nicht Teil dieser Freigabe**, jeweils eigenes „bestätige“ (`AGENTS.md` §4): Deployments auf Telefonie umstellen (Abschnitt 3), Dispatcher veröffentlichen, `dial_enabled = true`, Anrufe an externe Nummern. Keine Zugangsdaten im Repo und nicht im Chat: Benutzer und Passwort gibt die Person, die den Zugang hat, selbst im Terminal ein.

Vorlagen: [`telephony/livekit/`](../../telephony/livekit/). Feldnamen nach LiveKit-Doku (Telephony: inbound trunk, outbound trunk, dispatch rule; gelesen 2026-12-08; Vorlagen und Befehle am 2026-12-14 erneut gegen die CLI-Referenz `docs.livekit.io/reference/developer-tools/livekit-cli/telephony` gelesen: Dateiaufbau, `--auth-user`, `--auth-pass` und die `delete`-Befehle stimmen). Vor dem Anlegen mit `lk sip … create --help` gegen die installierte `lk`-Version prüfen.

## 0. Voraussetzungen (Adel; bis 2026-12-10 bei Denis)

| Was | Wo | Ergebnis |
| --- | --- | --- |
| Berliner Nummer als Absendernummer (CLI) freigeschaltet | sipgate | Nummer in E.164 (`Config.anzeigenummer`) |
| Gateway zu sipgate, Status `REGED` | FusionPBX | – |
| Zugang für LiveKit: Benutzer + Passwort (Digest) **oder** ACL für LiveKit-IPs | FusionPBX | Benutzername (Passwort bleibt bei der Person mit Zugang) |
| Outbound-Route LiveKit → sipgate, Caller-ID = Berliner Nummer | FusionPBX | – |
| Inbound-Route Berliner Nummer → SIP-URI von LiveKit (aus Projekteinstellungen) | FusionPBX | – |
| SIP 5060/5061 und RTP-Ports von außen offen | FusionPBX/Firewall | – |
| Öffentliche IP von FusionPBX | FusionPBX | für `allowed_addresses` |
| Interne Testnummern (E.164) | Denis oder Adel | für Trunk und `STEPSALES_INBOUND_TEST_NUMBERS` |

## 1. Outbound-Trunk (LiveKit)

```powershell
# Platzhalter ersetzen, Datei NICHT committen
(Get-Content telephony/livekit/outbound-trunk.template.json) -replace '<ANZEIGENUMMER_E164>', '+49…' | Set-Content -Encoding utf8 $env:TEMP\outbound-trunk.json
lk sip outbound create $env:TEMP\outbound-trunk.json --auth-user "<benutzer>" --auth-pass "<passwort>"
lk sip outbound list
```

Die Trunk-ID (`ST_…`) notieren. Ohne eigene Nummer der Kampagne sendet der Agent keine `sip_number`; LiveKit nimmt die Nummer aus `numbers` des Trunks. `Config.anzeigenummer` ist im Dispatcher nur eine Sperre.

## 2. Inbound-Trunk und Dispatch-Regel

```powershell
(Get-Content telephony/livekit/inbound-trunk.template.json) -replace '<ANZEIGENUMMER_E164>', '+49…' -replace '<FUSIONPBX_IP>', '…' -replace '<TESTNUMMER_1_E164>', '+49…' | Set-Content -Encoding utf8 $env:TEMP\inbound-trunk.json
lk sip inbound create $env:TEMP\inbound-trunk.json
(Get-Content telephony/livekit/dispatch-rule.template.json) -replace '<INBOUND_TRUNK_ID>', 'ST_…' | Set-Content -Encoding utf8 $env:TEMP\dispatch-rule.json
lk sip dispatch create $env:TEMP\dispatch-rule.json
lk sip inbound list; lk sip dispatch list
```

- `allowed_numbers` lässt bis zum Pilot nur Testnummern durch. Zusätzlich lehnt der Agent jede Nummer außerhalb von `STEPSALES_INBOUND_TEST_NUMBERS` ab (`main.py`, `inbound_allowed`). Für den Pilot `allowed_numbers` entfernen.
- `agent_name` muss `stepsales-inbound` sein (geprüft in `agent/tests/test_sip_templates.py`).

## 3. Deployments umstellen (nur nach „bestätige“)

**Outbound `stepsales-gptlive`** (`agent/livekit.toml`): Secret `STEPSALES_WEB_TEST` entfernen, `LIVEKIT_SIP_OUTBOUND_TRUNK_ID=ST_…` setzen. Beide zusammen sind verboten (`config.py`), der Agent startet sonst nicht.

**Inbound `stepsales-inbound`** (`agent/livekit.inbound.toml`): `STEPSALES_WEB_TEST` entfernen, `STEPSALES_INBOUND_TEST_NUMBERS=+49…,+49…` setzen, `N8N_TOOLS_WEBHOOK_URL`/`_SECRET` prüfen. Ablauf: [`deploy.md`](deploy.md), Rücknahme: [`rollback.md`](rollback.md).

## 4. n8n und Airtable (nach „bestätige“)

- Erledigt seit 2026-12-07 (#173; in #18 am 2026-12-10 aus n8n und Airtable gelesen): Die Credential heißt „StepSales LiveKit“, der Node „Create LiveKit token“ im Dispatcher nutzt sie, und `Config.livekit_api_key` ist gesetzt. Vor dem Test nur prüfen, dass Key und Secret zum selben LiveKit-Projekt gehören wie die Trunks.
- Der Test-Lead braucht eine Kampagne: Im Quelltext wählt der Dispatcher einen Lead ohne `Leads.Kampagne` nicht (#212), und der Agent verlangt `campaign` in den Metadaten ([Dispatch-Vertrag](../contracts/dispatch-metadata.md)). Welche Fassung des Dispatchers in n8n läuft, steht in [`n8n/workflows/README.md`](../../n8n/workflows/README.md).
- Test-Lead mit interner Nummer, `Testdaten` = an, `Wählbar` = an (Stand 2026-12-10 laut #18: Der einzige Test-Lead mit Nummer hat `Wählbar` aus). `test_mode` bleibt `true`, `dial_enabled` nur für den Test.

## 5. Tests

| # | Test | Erwartung |
| --- | --- | --- |
| 1 | Dispatcher wählt Test-Lead | Telefon klingelt, Anzeige = Berliner Nummer, Agent spricht zuerst mit KI-Hinweis |
| 2 | Nicht abnehmen | Ergebnis `no_answer`, Wiederwahl nach ADR-0016 |
| 3 | Mailbox | Ergebnis `voicemail`, aufgelegt |
| 4 | Testnummer ruft Berliner Nummer an | landet bei `stepsales-inbound`, Lead per Nummer erkannt (#69) |
| 5 | Fremde Nummer ruft an | sofort abgelehnt (Trunk) bzw. aufgelegt (Agent) |
| 6 | Zwei Läufe gleichzeitig (#110 Prüfung 4) | höchstens `max_parallel_calls` Anrufe |

Danach `dial_enabled` wieder `false`.

## 6. Eigene Nummer je Kampagne (#243)

Stand 2026-12-25: nur Quelltext. **Nicht geprüft:** ob sipgate und FusionPBX mehrere Nummern auf einem Trunk tragen. Jeder Schritt am Live-System braucht ein eigenes „bestätige“.

Reihenfolge beim ersten Mal (eine spätere Nummer beginnt bei 4):

1. Airtable: in `Kampagnen` die Textfelder `Rufnummer` und `SIP-Trunk` anlegen, echte Feld-IDs in `airtable/schema.json` eintragen. Vorher keinen Schritt danach: Airtable lehnt eine Abfrage mit unbekanntem Feld ab, der Dispatcher und die Kampagnen in Voice Control fielen aus.
2. Beide Agents deployen ([`deploy.md`](deploy.md)). Ein älterer Outbound-Agent würde die eigene Nummer übergehen und mit der gemeinsamen wählen.
3. „Dispatcher“, „Inbound“ und „Tagesbericht“ nach n8n übernehmen, dann das Dashboard deployen.
4. sipgate: Nummer als Absendernummer freischalten. FusionPBX: Die Outbound-Route muss die Nummer durchreichen, die LiveKit schickt, statt fest die Berliner Nummer zu setzen; die Inbound-Route der neuen Nummer geht an dieselbe SIP-URI von LiveKit.
5. LiveKit: Outbound-Trunk mit der neuen Nummer in `numbers` anlegen (Abschnitt 1) oder sie beim vorhandenen Trunk ergänzen; beides trägt der Agent. Die Nummer zusätzlich in `numbers` des Inbound-Trunks aufnehmen (`lk sip inbound update`).
6. Airtable: `Rufnummer` (`+49…`, ohne Leerzeichen) und `SIP-Trunk` (`ST_…`) an der Kampagne eintragen. Nur eines davon: Die Kampagne wählt nicht, und der Tagesbericht meldet „Kampagne ungültig“.

| Test (zwei Testnummern, zwei Kampagnen) | Erwartung |
| --- | --- |
| Je ein Test-Lead pro Kampagne wird gewählt | Das Telefon zeigt die Nummer der jeweiligen Kampagne |
| Rückruf auf jede der beiden Nummern | `Anrufe.Strategie` beginnt mit der ID der richtigen Kampagne |
| `SIP-Trunk` einer Kampagne leeren | Für sie wird nicht gewählt |
| Sperrwunsch im Gespräch über Nummer 1 | Auch über Nummer 2 kein Anruf mehr |

Zurück: beide Felder an der Kampagne leeren, dann gilt wieder die gemeinsame Nummer.

## Rücknahme

`lk sip dispatch delete <id>`, `lk sip inbound delete <id>`, `lk sip outbound delete <id>` (nur mit Freigabe), Deployments mit `STEPSALES_WEB_TEST=true` zurück, `dial_enabled=false`.
