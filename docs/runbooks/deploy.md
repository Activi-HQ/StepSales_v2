# Runbook: Agent auf LiveKit Cloud deployen

**Auslöser:** neue Agent-Version, Secret-Änderung, Wechsel Web-Test → Telefonie.

## Stand (2026-12-22; Issues #19, #69, #152, #210, #214, #327, #360, #146, #546; ADR-0021, ADR-0028, ADR-0033)

| Agent | Agent-ID | Region | Rolle | Modus | Config-Datei |
| --- | --- | --- | --- | --- | --- |
| `stepsales-gptlive` | `CA_hsZnEzmbGUk9` | `eu-central` | Outbound, GPT-Live (`STEPSALES_GPTLIVE_BACKEND=openai`) | Web-Test (kein SIP, simulierte Tools) | `agent/livekit.toml` |
| `stepsales-inbound` | `CA_ML4PuQ6Ybaw6` | `eu-central` | Inbound, GPT-Live (`STEPSALES_ROLE=inbound`) | Web-Test | `agent/livekit.inbound.toml` |

- **Zuletzt deployt am 2026-12-24, 15:45 und 15:47 Uhr, beide Agents von `main` (`5287389`):** `stepsales-gptlive` Version `Erf9eVPDT2p9` (14:45 UTC), `stepsales-inbound` Version `zHiCSemizAcS` (14:47 UTC); beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, kein Fehler beim Start, weiter Web-Test. **Rollback-Punkte:** gptlive `iFdoKzcV5QdU` (`ffbb283`), inbound `eyfTafrUwUMg` (`ffbb283`). Freigabe Adel im Chat, 2026-12-24 („bestätige“). CI auf PR #779 grün; lokal keine Tests vor dem Deploy. Neu am Agent seit `ffbb283`: #460 (Rabatt je Kampagne aus dem JSON, Rabatt-Regeln nicht mehr im Prompt), #499 (Prompt „Angaben zur Anzeige“). Secrets unverändert. Kein Gespräch geführt; **die Pflichttests stehen aus** (alle B-Szenarien, dazu V08, V10, V11, V12 und V15).
- **Davor am 2026-12-24, 11:43 und 11:45 Uhr, beide Agents von `main` (`ffbb283`):** `stepsales-gptlive` Version `iFdoKzcV5QdU` (10:43 UTC), `stepsales-inbound` Version `eyfTafrUwUMg` (10:45 UTC); beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, kein Fehler beim Start, weiter Web-Test. **Rollback-Punkte:** gptlive `ZhXBdQ5YtzoH` (`719ce9e`), inbound `aCWpjNeTX72U` (`719ce9e`). Freigabe Adel im Chat, 2026-12-24 („bestätige“). Vor dem Deploy `main` `ffbb283`, CI grün (4877 Tests); lokal unter Windows 36 Tests rot, alle auch in dieser CI enthalten und dort grün. Neu am Agent seit `719ce9e`: #611 (`open_questions`), #313 (`call_quality`), #737 Punkte 2 und 5 (Prompt), #146 (Tool-Beschreibung `send_payment_link`). Im Web-Test sind die Tools simuliert: Offene Fragen und Kennzahlen kommen erst im Telefonie-Betrieb in n8n und Airtable an. Secrets unverändert. Versions-Attribut nur `git_commit`, weil aus einem Checkout ohne Branch deployt wurde. Kein Gespräch geführt; **die Pflichttests stehen aus** (alle B-Szenarien, dazu V10, V11, V12 und V15).
- **Davor am 2026-12-23, 15:56 und 15:58 Uhr, beide Agents von `main` (`719ce9e`):** `stepsales-gptlive` Version `ZhXBdQ5YtzoH` (14:56 UTC), `stepsales-inbound` Version `aCWpjNeTX72U` (14:58 UTC); beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, kein Fehler beim Start, weiter Web-Test. **Rollback-Punkte:** gptlive `wND3VFRUjUGT` (`36c5908`), inbound `7MZK5pD922sN` (`36c5908`). Freigabe Adel im Chat, 2026-12-23 („bestätige“). Vor dem Deploy `main` `719ce9e`, CI grün; lokal keine Tests gefahren. Neu am Agent seit `36c5908`: #737 Punkt 1 (ein Satz im Prompt, PR #738), dazu Szenario V15 in `simulations/webtest.yaml`. Secrets unverändert. Versions-Attribut nur `git_commit`, weil aus einem Checkout ohne Branch deployt wurde. Kein Gespräch geführt; **die Pflichttests (alle B-Szenarien, dazu V15) stehen aus** und warten auf „bestätige“ von Denis (#737).
- **Davor am 2026-12-23, 14:55 und 14:57 Uhr, beide Agents von `main` (`36c5908`):** `stepsales-gptlive` Version `wND3VFRUjUGT` (13:55 UTC), `stepsales-inbound` Version `7MZK5pD922sN` (13:57 UTC); beide `Running`, je 1 Replica in `eu-central`, weiter Web-Test. **Rollback-Punkte:** gptlive `VVTkZVScdz5x` (`8153708`), inbound `48aSV3vvWmvR` (`8153708`). Freigabe Denis im Chat, 2026-12-23 („freigabe für #281“). Vor dem Deploy `main` `36c5908`, CI-Pflichtchecks grün, `ruff check` lokal sauber. Neu am Agent seit `8153708`: #499 (`call_context`, `inbound`; Prompt unverändert). Kein Gespräch geführt; Pflichttests stehen aus. `lk agent versions` zeigt `git_branch: main`, `git_commit: 36c5908`.
- **Davor am 2026-12-23, 03:29 Uhr, nur `stepsales-gptlive`, von `main` (`8153708`):** Version `VVTkZVScdz5x`, `Running`, 1 Replica in `eu-central`. **Rollback-Punkt:** `D3bkBkgZfkoL`. Freigabe Denis (Chat, 2026-12-23). `stepsales-inbound` läuft auf `8153708` (Version `48aSV3vvWmvR`, deployt 2026-12-23, 02:30 Uhr). Neu am Agent seit `0c31131`: #697 (`report_error`, PR #700); damit läuft das Fehler-Log nun auch beim Outbound-Agent. Vor dem Deploy: `main` `8153708`, 4796 Tests und `ruff` grün. Danach Sprach-Simulation `SR_K96SLLah2FvM` gefahren (Web-Test, nicht von Hand gesprochen): 14 Szenarien × 3, 42 Simulationen, 28 bestanden, 14 gefallen, **pass@3 13/14 (0,93)**, **pass^3 5/14 (0,36)**, B04 und B06 je 3/3; Laufdatei [`docs/testing/runs/2026-12-23-0330-basis-simulation-s3.md`](../testing/runs/2026-12-23-0330-basis-simulation-s3.md). Kein echtes Telefonat.
- **Davor am 2026-12-23, 01:30 Uhr, `stepsales-inbound` von `main` (`8153708`):** Version `48aSV3vvWmvR`, Region `eu-central`, `Running`, 1 Replica; Rollback `8zrvahZ2PuGM`. Damit ist der Inbound-Fix für Langfuse (#14) und die neue Begrüßung ohne Step2Job GmbH (#695) live. Vor dem Deploy 4796 Tests grün, ruff sauber. `stepsales-gptlive` stand zu diesem Zeitpunkt noch auf `D3bkBkgZfkoL` (`0c31131`).
- **Davor am 2026-12-22, 22:10 Uhr, nur `stepsales-gptlive`, von `main` (`0c31131`):** Version `D3bkBkgZfkoL`, `Running`, 1 Replica in `eu-central`; dieselbe Fassung lief zwei Minuten vorher schon als `84vRutPFEH5o`. **Rollback-Punkt:** `viQhw3Q7SQ3e`. Nachgetragen aus der Versionsliste in LiveKit (gelesen 23:52 Uhr); ein Bericht der Deploy-Sitzung lag nicht vor. `stepsales-inbound` steht weiter auf `435db08`.
- **Davor am 2026-12-22, 19:35 und 19:37 Uhr, von `main` (`435db08`):** gptlive Version `viQhw3Q7SQ3e`, inbound Version `8zrvahZ2PuGM`; beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, keine Warnungen oder Fehler seit dem Deploy. **Rollback-Punkte:** gptlive `CjKf37idBiwA`, inbound `x3aPNjMBX2Vz`. Gelesen mit `lk` 3.0.2 und dem LiveKit-MCP am 2026-12-22, 19:36–19:39 Uhr Europe/Sarajevo. Freigabe Denis im Chat, 17:57 und 18:47 Uhr. Vor dem Deploy 4690 Tests und ruff grün (`bb14535`, `agent/` bis `435db08` unverändert). Neu am Agent seit `37931be`: #14, #460, #495, #627, #637, #639 (Zweittermin, unklarer Ausgang), #640, #645, #669, #675, #682. Secrets und Web-Test-Modus unverändert. Versions-Attribut nur `git_commit`, weil aus einem Checkout ohne Branch deployt wurde. Kein Gespräch geführt; die Pflichttests stehen aus.
- **Davor am 2026-12-22, 16:46 und 16:48 Uhr, von `main` (`37931be`):** gptlive Version `CjKf37idBiwA`, inbound Version `x3aPNjMBX2Vz`. Neu am Agent seit `1e114a0`: #639 (Auflegen, PR #643). Nachgetragen aus der Versionsliste in LiveKit; ein Bericht dieser Deploy-Sitzung lag nicht vor.
- **Davor am 2026-12-22, 16:16 und 16:18 Uhr, von `main` (`1e114a0`):** gptlive Version `2vPGkwCs8ADT`, inbound Version `iEn5jdZ7HhRA`; beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, keine Fehler beim Start. **Rollback-Punkte:** gptlive `K8eNJjFg9rwQ`, inbound `uWPL9AaiBbMk`. Gelesen mit `lk` 3.0.2 am 2026-12-22, 16:20 Uhr Europe/Sarajevo. Freigabe Denis im Chat, 15:39 und 16:13 Uhr. Neu am Agent seit `48d3b2e`: #146, #224, #229, #438 (`kanal_suchen`), #440 (nur noch Kanäle), #532, #597, #598. Kein Gespräch geführt; die Pflichttests stehen aus. Deployt aus einer Cloud-Session: `lk cloud auth` gibt dort einen Link aus, den Denis im Browser bestätigt; danach `lk cloud auth --revoke`.
- **Davor am 2026-12-22 von `main` (`48d3b2e`, #592):** gptlive Version `K8eNJjFg9rwQ`, inbound Version `uWPL9AaiBbMk`; beide `Running`, je 1 Replica in `eu-central`, Log `registered worker` mit richtigem `agent_name`, kein `error initializing process`. **Rollback-Punkte:** gptlive `fksYSTYaSj4H`, inbound `9UBDmfzWeXhz`. Gelesen mit `lk` am 2026-12-22, 00:38–00:39 Uhr Europe/Sarajevo. Seit dem letzten Deploy hatte sich am Agent-Code **nur #592** geändert (PR #595); `dashboard/` unverändert.
- **Davor am 2026-12-21 (21:41/21:44, von `main` `feb9646`):** gptlive `fksYSTYaSj4H`, inbound `9UBDmfzWeXhz` (Modell GPT-Live 1.2 / Backend `gpt-6-luna`, [PR #581](https://github.com/dsactivi-2/StepSales_v2/pull/581)).
- **Davor am 2026-12-21 von `main` (`b6a235a`, erledigt #546):** gptlive Version `o9hoYEhATRhV`, inbound Version `f7GSWrmBXB2J`; beide `Running`, je 1 Replica in `eu-central`, Log `registered worker`, kein ConfigError. Versions-Attribut je `{"git_branch":"main","git_commit":"b6a235a"}`. Rollback-Punkte (beide `git_commit ba80a98…`): gptlive `x6sWeA6PDii4`, inbound `5cacHdTrt2nc`. Beide im Web-Test: `STEPSALES_WEB_TEST` ist gesetzt und `N8N_TOOLS_WEBHOOK_URL/_SECRET` fehlen – da der Worker mit dem `ba80a98`-Code läuft, der diese Webhook bei `web_test=false` zwingend verlangt, gilt `true`; `OPENAI_API_KEY` bei beiden vorhanden. Gelesen mit `lk` 3.0.2 am 2026-12-21, 16:12–16:24 Uhr Europe/Sarajevo.
- **Davor deployt am 2026-12-07 von `main` (`ba80a98`, enthält #152):** gptlive Version `x6sWeA6PDii4`, inbound Version `5cacHdTrt2nc`; beide `Running`, Log `registered worker`. Vor dem Deploy 567 Unit-Tests und ruff grün. Quelle: Bericht der Deploy-Sitzung, vom Owner am 2026-12-07 um 01:52 Uhr im Chat weitergegeben. **In LiveKit geprüft am 2026-12-14, 21:40 Uhr Europe/Sarajevo** (LiveKit-MCP, nur lesend; Projekt `StepSalesV2`, `p_5dj6vv0ce47`): Beide Agents laufen auf genau diesen Versionen, `Running`, je 1 Replica in `eu-central`; Version-Attribute `git_branch: main`, `git_commit: ba80a98…`; deployt 2026-12-07 um 00:43 bzw. 00:45 UTC. Seitdem gibt es keine neuere Version, also keinen Deploy nach dem 2026-12-07.
- **Mit dem Deploy vom 2026-12-21 (bis dahin „auf `main`, aber nicht deployt“):** Deployt ist `b6a235a`. Die folgende Tabelle ist der Prüfstand vom 2026-12-14 (`main` `8232f70`, 22 Commits an `agent/src` seit `ba80a98`); bis `b6a235a` kamen weitere Änderungen an `agent/src` dazu (zusammen 49 Commits seit `ba80a98`), u. a. GPT-Live 1.1 direkt über OpenAI (#549), Inbound-Zuordnung (#521), Aufzeichnung (#505, ADR-0037), Bestätigung im Code und Anruf↔Lead (#523/#569), `kanaele_empfehlen` mit Leistungen und Marketing-Aussagen (#438/#572).

  | Änderung | Tickets | Wirkung nach dem Deploy |
  | --- | --- | --- |
  | Tools `kanaele_empfehlen` und `save_billing_address`, `create_offer` mit `kanal_ids` | #136, #143, #189 | Agentin empfiehlt Kanäle und bestätigt die Rechnungsanschrift; braucht die Workflows „Agent-Tools“ und „Zahlung“ auf demselben Stand |
  | Basis-Prompt ohne Produkt, Abschnitt `# Kampagne` aus dem Pflichtfeld `campaign` | #210, ADR-0028 | **Ohne gültiges `campaign` wählt der Outbound-Agent nicht** (siehe „Deploy mit Kampagnen“) |
  | Inbound hängt nach der Zuordnung den Kampagnen-Block an | #214 | Wirkt erst, wenn „Inbound“ in n8n `kampagne` liefert |
  | Ungültiger Typ in `leitfaden.einsatz` oder `rabatt_modus` bricht sauber ab | PR #276 | Fehlerfall, kein neues Verhalten im Gespräch |
  | Session Tags (`role:`, `test:true`, `call_type:`, `campaign:`, `deployment:`, am Ende `outcome:`) | #327 | Die Tags stehen im Session-Bericht (Agent insights) und sind in Evals als Variable `tags` nutzbar; die Session-Liste zeigt und filtert sie nicht ([05 Agent](../technik/05-agent.md#session-tags), geprüft 2026-12-22). Kein neues Verhalten im Gespräch |
  | Prompt: Rechnungsanschrift vor der Rechnung zurücklesen und bestätigen lassen; die Rechnung mit Bezahllink schickt Stripe, kein „Zahlungslink“ mehr im Basis-Prompt (Outbound); die Inbound-Strategie `inbound_angebot_v1` in `inbound.py` ist mit #624 nachgezogen, die Tool-Beschreibung `send_payment_link` mit #146 am 2026-12-24 | #146 (PR #172 und PR #183, gemergt 2026-12-14; PR #624), ADR-0024, ADR-0025 | Prompt-Änderung: Eintrag und Pflichttests nach [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) |
  | Optionales Hormon-Modul, standardmäßig aus | #360, [ADR-0033](../adr/0033-hormon-modul.md) | Ohne `hormones_enabled: true` in den Dispatch-Metadaten bzw. in `lookup_caller` bleiben Prompt und Tools unverändert. Inbetriebnahme in sechs Schritten: #367 |

- **Kein Deploy nötig** für ADR-0029 (Verwaltung im Airtable-Interface, Steuerung im Dashboard `vc.activi.io`: [dashboard.md](dashboard.md)) und für ADR-0030 (TheirStack als Lieferant): Beide ändern den Agent-Code nicht. Die Agentin bekommt weiter nur den Portalnamen aus `Quelle Portal`; TheirStack wird ihr nicht genannt.
- Davor: beide am 2026-12-02 von `main` deployt (gptlive: Version `FL5FLuwqMDKC`, inbound: `bz9dEz884PzL`), Log `registered worker` mit richtigem `agent_name`.
- Der frühere Agent `stepsales-gemini` (`CA_gXnn4uWwoxzz`) wurde am 2026-12-02 von Adel gelöscht (Platz für Inbound, ADR-0021). Im Projekt `stepsalesv2` ist ein Gemini-Deployment bewusst **nicht** angelegt (gelesen 2026-12-17, 09:44 Uhr, `lk agent list`: beide Agents nur mit Deployment `production`).
- **Gemini-Tests in eigenem Projekt:** Seit dem 2026-12-11 gibt es das LiveKit-Projekt `stepsales-gemini-test` (`p_2ehyhktlsbh`) mit dem Agent `stepsales-gemini` (`CA_BGhX4z2FYQ25`, Version `vLinUXuBcVje`, deployt 2026-12-11, 15:49 UTC; gelesen 2026-12-17, 09:44 Uhr, `lk agent list --project stepsales-gemini-test`). Nur Tests, keine echten Anrufe: Das Projekt hat keinen SIP-Trunk und keine Dispatch-Regel (gelesen 2026-12-17, `lk sip outbound list`, `lk sip inbound list`, `lk sip dispatch list`, jeweils leer). Gemini ist ein Feature für später ([Discussion #459](https://github.com/dsactivi-2/StepSales_v2/discussions/459)); das Projekt bleibt bestehen (Entscheidung Denis, 2026-12-15, 15:52 Uhr, #467).
- **Ab #549 (GPT-Live 1.1):** Ohne `OPENAI_API_KEY` startet auch der **Inbound-Agent** nicht mehr, weil der Standard jetzt `openai` ist. Vor dem nächsten Deploy den Key beim Inbound-Agent im Dashboard eintragen; Rückfall: `STEPSALES_GPTLIVE_BACKEND=inference` und `STEPSALES_MODEL=openai/gpt-live-1`.
- **Inbound** lief bis #549 über LiveKit Inference (kein `OPENAI_API_KEY`). Für den eigenen Key: Key im Dashboard beim Inbound-Agent eintragen, dann `lk agent update-secrets --config livekit.inbound.toml -y --secrets STEPSALES_GPTLIVE_BACKEND=openai`.
- Bei **jedem** Befehl für Inbound `--config livekit.inbound.toml` angeben; ohne landet er beim Outbound-Agent.

**GPT-Live über eigenen OpenAI-Key ([ADR-0013](../adr/0013-gptlive-direkt-ueber-openai.md)):** `OPENAI_API_KEY` im Dashboard als Secret eintragen, dann `lk agent update-secrets -y --secrets STEPSALES_GPTLIVE_BACKEND=openai`. Zurück: `…=inference`.

**Inference-Guthaben:** Am 2026-11-26 ist das Realtime-Kontingent des Projekts ausgelaufen (`Realtime (sts) credit quota exhausted`, 429). Ohne Guthaben bricht jede Session sofort ab, auch in der Agent Console. Lösung: Plan erhöhen oder auf den nächsten Abrechnungszyklus warten.

**Grenze des LiveKit-Plans:** Ship-Plan, 2 produktive Agents (beide belegt) und 2 Non-Production-Deployments je Agent ([ADR-0021](../adr/0021-inbound-rolle-und-deployments.md)).

## Deploy mit Kampagnen (seit #210, ADR-0028)

Seit #210 steht das Produkt nicht mehr im Prompt. Es kommt je Anruf als `campaign` aus den Dispatch-Metadaten ([Vertrag](../contracts/dispatch-metadata.md)). Agent und n8n müssen deshalb zusammenpassen:

| Agent auf LiveKit | Dispatcher in n8n | Ergebnis |
| --- | --- | --- |
| vor #210 (Stand `ba80a98`) | vor #212 | wie bisher: alter Prompt mit Produkt |
| ab #210 | vor #212 | **kein Anruf:** `campaign` fehlt, der Agent beendet den Job ohne zu wählen (fail-closed) |
| vor #210 | ab #212 | Anruf mit dem alten Prompt; `campaign` wird ignoriert |
| ab #210 | ab #212 | Soll-Zustand: Basis-Prompt plus Kampagnen-Block |

Der Web-Test ist davon nicht betroffen: Er nutzt den Entwurf von Kampagne 1 aus `strategies.campaign_from_strategy`.

**Stand am 2026-12-24:** Beide Agents sind von nach #210, der Dispatcher ist auf dem Stand ab #212 und in n8n aktiv ([`n8n/workflows/README.md`](../../n8n/workflows/README.md)). Das entspricht Zeile 4 der Tabelle (Soll-Zustand). Es wählt niemand, solange `Config.dial_enabled` = `false` ist.

**Reihenfolge.** Entscheidung des Owners (Denis, Chat 2026-12-10, 14:03 Uhr, Europe/Sarajevo, auf Empfehlung von Claude): erst der Ausgangswert, dann die Agents, dann n8n. Das legt die Reihenfolge fest und gibt keinen der Schritte frei. Jeder Live-Schritt braucht ein eigenes „bestätige“ (`AGENTS.md` §4). Ticket für die Durchführung: #281.

0. **Ausgangswert fahren (#112):** B01 bis B06 gegen den deployten Stand, solange dort noch der Prompt von vor #210 läuft. Nach dem Deploy gibt es keinen Vorher-Wert mehr.
1. **Airtable:** eine Kampagne und ein Leitfaden im Status `Test` (#211), Testdaten-Leads mit dieser Kampagne (#215). Ohne das wählt der neue Dispatcher niemanden, auch keine Testdaten-Leads.
2. **Agents deployen** (Outbound und Inbound, Schritte unten). In dieser Reihenfolge kann nichts mit dem falschen Prompt wählen: Bis Schritt 3 gilt Zeile 2 der Tabelle.
3. **n8n übernehmen,** inaktiv lassen: „Dispatcher“ (#212), „Agent-Tools“ (#213), „Leads aus Firmen“ (#215), danach „Inbound“ (#214). Stand 2026-12-24: alle vier übernommen; „Dispatcher“, „Agent-Tools“ und „Inbound“ sind aktiv, „Leads aus Firmen“ ist inaktiv. Nicht geprüft: wie der deployte Inbound-Agent mit dem neuen Feld `kampagne` im Tool-Ergebnis umgeht.
4. **Eintragen:** Version und Commit oben unter „Zuletzt deployt“, Ergebnis der Pflichttests in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md) (Einträge vom 2026-12-07 und 2026-12-10 stehen auf „offen“). Die Basis-Szenarien laufen nach dem Deploy erneut ([CHANGE-RULES](../testing/CHANGE-RULES.md)).

**Was sich ohne Deploy ändert:** Wortlaut der Leitfäden, Aktionen, Grenzen und Status einer Kampagne stehen in Airtable und wirken ab dem nächsten Anruf. Eine Änderung am Leitfaden bleibt eine Prompt-Änderung nach CHANGE-RULES.

## Voraussetzungen

- LiveKit CLI (`lk --version`), Projekt verbunden: `lk cloud auth` (Browser) oder `lk project add <name> --url … --api-key … --api-secret … --default`. Mindestversion je Befehl laut LiveKit-Doku (über den Docs-MCP gelesen am 2026-12-14, Seiten „LiveKit CLI › Deploy agents“, „Agent testing“, „Agent development“, „Session analytics“, „Authentication“):

  | Befehle | Mindestversion laut Doku |
  | --- | --- |
  | `lk agent create`, `deploy`, `rollback`, `versions`, `delete` | keine genannt |
  | `lk agent simulate`, `lk agent debugger`; `lk agent dev` mit eigenem `dev-`Deployment | 2.19.0 |
  | `lk analytics logs`, `log-patterns`, `insights` (Daten des ganzen Projekts) | 2.20.2 |
  | `lk analytics session …` (Transkript, Logs, Metriken einer Session) | 3.0.0 |

  Die frühere Angabe hier („≥ 2.20“ für den Deploy) steht so nicht in der Doku. Mit welcher CLI-Version die oben eingetragenen Deploys gelaufen sind, ist nicht eingetragen. Gelesen am 2026-12-14 mit `lk --version`: Auf dem Windows-PC von Adel war 2.20.1 installiert; dort gingen keine Befehle `lk analytics …`. Seit dem 2026-12-22 ist dort 3.0.2 installiert (aus dem GitHub-Release `livekit/livekit-cli`, Prüfsumme geprüft; `lk --version`) und über `lk cloud auth` angemeldet; `lk analytics session …` und `lk agent eval …` laufen (#327). Auf dem Mac von Denis lief laut #315 Version 3.0.0; nicht nachgeprüft. Den Deploy vom 2026-12-21 hat die Deploy-Sitzung mit `lk` 3.0.2 gelesen (Abschnitt „Stand“); auf welchem Rechner, ist dort nicht eingetragen. Ohne CLI lässt sich der Stand des Projekts auch über den LiveKit-Cloud-MCP lesen (Anmeldung als Nutzer, eigene Rechte): am 2026-12-21, 19:40 Uhr (Europe/Sarajevo) damit gelesen, `list_agents` zeigt `stepsales-gptlive` `o9hoYEhATRhV` und `stepsales-inbound` `f7GSWrmBXB2J`, beide `Running` in `eu-central`, wie im Abschnitt „Stand“ (#315).
- Transkripte und Session-Daten lesen (Coach, [ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md)): laut LiveKit-Doku „Session analytics“ und „Authentication“ (gelesen 2026-12-14) nur mit Anmeldung als Nutzer (`lk cloud auth`; die Anmeldung gilt 30 Tage und verlängert sich nicht von selbst) und CLI ab 3.0.0, nicht mit einem API-Schlüssel. Transkript, Aufnahme, Logs, Traces und Metriken einer Session verlangen dazu die Rolle Admin im Projekt. Ab 3.0.0 ist die Anmeldung als Nutzer der Standard, auch für `lk agent simulate`; für einen API-Schlüssel `--legacy-auth` oder `LIVEKIT_LEGACY_AUTH=1`.
- Befehle im Ordner `agent/`. `LIVEKIT_URL`, `LIVEKIT_API_KEY` und `LIVEKIT_API_SECRET` setzt LiveKit Cloud im Container selbst (docs.livekit.io/deploy/agents/builds/).
- Secrets nie ins Repo: Secrets-Datei außerhalb des Repos anlegen (`umask 077`) und nach dem Deploy löschen.

## Secrets je Modus

| Variable | Web-Test | Telefonie (Stufe 4) |
| --- | --- | --- |
| `STEPSALES_VARIANT` | `gemini` oder `gptlive` | `gemini` oder `gptlive` |
| `STEPSALES_WEB_TEST` | `true` | weglassen |
| `STEPSALES_RECORD` | weglassen (Standard an) | weglassen (an, Entscheidung Denis #504); `false` schaltet die LiveKit-Aufzeichnung ab ([ADR-0037](../adr/0037-aufzeichnung-von-gespraechen.md)) |
| `STEPSALES_TEST_CALLS_ONLY` | `true` | `true` bis zum Pilot |
| `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` | **nicht setzen** (sonst Startfehler) | Pflicht |
| `N8N_TOOLS_WEBHOOK_URL` / `_SECRET` | nicht nötig | Pflicht |
| `LANGFUSE_BASE_URL` / `_PUBLIC_KEY` / `_SECRET_KEY` | optional | empfohlen |
| `STEPSALES_GPTLIVE_BACKEND` | `openai` (Default seit #549) oder `inference` (Rückfall mit `STEPSALES_MODEL=openai/gpt-live-1`) | wie Web-Test |
| `STEPSALES_MODEL` | weglassen (Standard `openai/gpt-live-1.2`, #580) | wie Web-Test; nur zum Zurückschalten auf `openai/gpt-live-1.1`, wenn der EU-Weg aus Discussion #558 gebraucht wird ([ADR-0039](../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)) |
| `STEPSALES_GPTLIVE_BACKEND_MODEL` | weglassen (Standard `gpt-6-luna`, #578) | wie Web-Test; **nackter Slug**, kein `openai/`-Präfix |
| `OPENAI_API_KEY` | Pflicht bei `openai`, also auch am **Inbound-Agent**; nur im Dashboard eintragen (Agents → Agent → Secrets) | wie Web-Test |
| `OPENAI_BASE_URL` | weglassen (globaler Endpunkt) | weglassen. Ein leerer Wert ist seit #586 unschädlich — `load_settings()` entfernt ihn aus der Umgebung; vorher brach er die Verbindung, und zwar **erst beim ersten Anruf**. Der EU-Endpunkt `https://eu.api.openai.com/v1` braucht einen Key aus einem EU-Projekt (#553) und **`gpt-live-1.1`** — 1.2 ist nicht EU-fähig ([ADR-0039](../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)). Kein Startfehler mehr (#556); echte Anrufe über den globalen Endpunkt erst nach geklärtem AVV (Entscheidung Denis, #550) |

Web-Test und SIP-Trunk schließen sich im Code aus (`load_settings` und `_run_call`). Ein Web-Test-Deployment kann daher nie wählen.

**Was deployt wird:** `lk agent deploy` lädt den Inhalt von `agent/` **aus dem lokalen Arbeitsverzeichnis** hoch, nicht aus GitHub. Deshalb immer von `main` deployen, nachdem der PR gemergt ist (`git checkout main && git pull`). Nur für Tests vor dem Merge darf vom Branch deployt werden; das gehört dann in den PR.

## Schritte

1. Unit-Tests: `uv run pytest`, Lint: `uv run ruff check src tests`.
2. Erstes Deployment: `lk agent create -y --region eu-central --config livekit.<variante>.toml --secrets-file <datei> .`
3. Neue Version: `lk agent deploy -y .`
4. Secrets ändern (startet neu): `lk agent update-secrets --secrets-file <datei>`
   - Variante umschalten (nur eine Variante setzen, bestehende Secrets bleiben): `lk agent update-secrets -y --secrets STEPSALES_VARIANT=gptlive`. Danach meldet sich der Agent als `stepsales-gptlive` an.

## Kontrolle danach

- `lk agent status` → `Running`, Name wie erwartet.
- `lk agent logs` → `registered worker`, kein `error initializing process`.
- Kampagne (seit #210): Beim Start eines Anrufs loggt der Agent `call campaign` mit `campaign_id`. In Airtable steht am Anruf `Anrufe.Strategie` = `<Kampagnen-ID>/<Einsatz>` und `Anrufe.Prompt-Version` = Version des Leitfadens; beides schreibt der Dispatcher ab #212.
- Sprach-Simulation: kostet, nur nach „bestätige“. Ablauf, Kosten und Grenzen im Abschnitt [„Sprach-Simulation“](#sprach-simulation-314).
- Selbst sprechen: LiveKit-Dashboard → Agents → Agent Console:
  `https://cloud.livekit.io/projects/d_stepsalesv2-walghbs5/agents/console?agentName=stepsales-gptlive&autoStart=false`
  Im Web-Test eröffnet der Agent, sobald du im Browser verbunden bist. Kommt der Teilnehmer über ein Telefon (`lk sip participant create`), wartet er wie im Telefonie-Betrieb, bis abgenommen ist und sich jemand gemeldet hat; bleibt es nach dem Abnehmen 10 Sekunden still, eröffnet er selbst, und bei einer Mailbox legt er auf (#495). Der Lead ist fiktiv („TEST Musterbau GmbH“), die Pakete heißen „TEST-Paket S/M“. Als Kampagne dient der Entwurf von Kampagne 1 aus dem Code, nicht Airtable. Es geht keine Mail raus, nichts wird gespeichert.

## Sprach-Simulation (#314)

`lk agent simulate` spielt die Szenarien aus [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml) gegen ein laufendes Web-Test-Deployment: Ein simulierter Anrufer spricht mit dem Agent, ein Bewerter prüft danach die `agent_expectations`. Die Simulation prüft Verhalten, nicht den Klang. Der Testlauf mit Tester und Coach ([ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md)) bleibt.

**Quellen.** Befehl, Schalter und Dateiformat stammen aus dem Quelltext der LiveKit-CLI 3.0.0 (`cmd/lk/simulate.go` im öffentlichen Repo `livekit/livekit-cli`, Zweig `main`, gelesen 2026-12-10). Die Doku-Seiten `docs.livekit.io/testing/simulations/` und `livekit.com/pricing` waren in der Sitzung, die diesen Abschnitt geschrieben hat, gesperrt (Netzwerk) und sind dort **nicht** gelesen. Der Preis unten stammt aus #314 (dort gelesen am 2026-12-10). Vor dem ersten Lauf beides auf der Doku-Seite gegenlesen und `lk agent simulate --help` der installierten CLI lesen.

### Szenarien

| Tag `freigabe` | Bedeutung | Darf laufen |
| --- | --- | --- |
| `bestand` | stand schon vor #314 in der Datei (V11, V12 teilweise) | ja, nach „bestätige“ |
| `entwurf` | Entwurf, den Denis noch freigeben muss (derzeit V14 in `daten-komplett.yaml`, #692) | **nein**, erst wenn Denis den Text freigegeben hat |
| `freigegeben` | von Denis freigegeben (Datum und Fundstelle im PR). Derzeit die zehn Szenarien aus #314 (B02, B03, B04, B06, V05, V07, V08, V12, V13, Manipulationsversuch), freigegeben am 2026-12-14, und B01 und B05 (#112), freigegeben am 2026-12-22 | ja, nach „bestätige“ |

Jedes Szenario trägt außerdem `phase` und `szenario` (Nummer aus [`SCENARIOS.md`](../testing/SCENARIOS.md)). `agent/tests/test_simulations_file.py` prüft die Datei bei jedem Commit nach den Regeln der CLI (Datei-`id`, eindeutige Szenario-IDs, Felder, Grenze je Lauf) und auf fiktive Daten. Ob LiveKit Cloud die IDs zusätzlich prüft, steht nicht im Quelltext der CLI; die IDs `interessiert-angebot` und `kein-interesse` haben dieselbe Form wie die neuen.

### Datenprüfung (V14, #692)

[`agent/simulations/daten-komplett.yaml`](../../agent/simulations/daten-komplett.yaml) prüft in einem Gespräch, ob die Agentin alle Lead-Daten kennt und alles richtig speichert. Die Datei steht für sich, weil die CLI einzelne Szenarien einer Datei nicht starten kann:

```
lk agent simulate audio --agent-name stepsales-gptlive --scenarios simulations/daten-komplett.yaml --concurrency 1 -y
```

- `userdata.lead` ersetzt den Standard-Lead („Frau Testmann“ statt „Herr Test“). `userdata.expected_calls` nennt je Werkzeug die Felder, die am Ende gespeichert sein müssen; den Vergleich macht `on_simulation_end` in `web_test.py`. Der Grund im Bericht nennt Werkzeug, Feld, erwarteten und gespeicherten Wert.
- `expected_calls` geht auch in `webtest.yaml`; dort prüfen es V05 (Rückruf) und V11 (Sperrwunsch), weil sich beides mit einem Kauf ausschließt.
- Braucht eine deployte Version mit #692. Ältere Versionen nehmen den Standard-Lead und vergleichen nichts.
- **Grenze:** Die Werkzeuge sind simuliert. Ob n8n den richtigen Lead aus Airtable liest und die Werte dort ankommen, zeigt nur ein Testanruf mit Test-Lead (#225).

### Befehl

Im Ordner `agent/`:

```
lk agent simulate audio --agent-name stepsales-gptlive --scenarios simulations/webtest.yaml -k 3 --concurrency 2 -y
```

| Schalter | Wirkung laut CLI 3.0.0 |
| --- | --- |
| `audio` | ganze Kette Spracherkennung, Modell, Sprachausgabe. **Für GPT-Live der einzige Weg:** GPT-Live hat keinen Textmodus (#314, `agent/tests/test_behavior_live.py`); `text` gilt nicht für diesen Agent. |
| `--agent-name` | läuft gegen den schon deployten Agent statt einen lokal zu starten |
| `--deployment <name>` | Non-Production-Deployment statt Produktion; nur mit `--agent-name` |
| `-k`, `--samples` | jedes Szenario K-mal; LiveKit Cloud nimmt 1 oder 3. Bericht: pass@k (mindestens einmal bestanden) und pass^k (jedes Mal) |
| `--pass-rate` | Anteil der Läufe, die bestehen müssen; Standard 0,75, bei K = 3 also 2 von 3 |
| `--concurrency` | parallele Simulationen je Lauf; ohne Angabe 15, höchstens 20; projektweit höchstens 30 gleichzeitig. Hier **2**: Mit mehr als 2 sind auf dieser Instanz Fehler aufgetreten (Agent tritt nicht bei, hört nicht). |
| `-y` | überspringt die Rückfragen; fehlt einem Szenario die ID, schreibt die CLI dann ohne Nachfrage eine in die Datei. Hier hat jedes Szenario eine ID (`test_simulations_file.py`), die Datei bleibt also unverändert. |
| `view RUN_ID`, `export RUN_ID`, `get RUN_ID` | alten Lauf ansehen bzw. als JSON ausgeben, ohne neuen Lauf |

Je Lauf höchstens 250 Simulationen (Szenarien × K). Einen Schalter, der nur einzelne Szenarien einer Datei startet, hat die CLI 3.0.0 nicht. Für einen Teillauf eine Kopie mit den gewünschten Szenarien außerhalb des Repos anlegen.

**Nicht verwenden:** `--to`, `--from`, `--trunk` (Telefon-Simulation). Sie ruft eine echte Nummer an und wirkt auf echte Systeme (`AGENTS.md` §4).

### Kosten

Schätzung, keine Messung:

```
Simulationen = Szenarien × K
Kosten LiveKit ≈ Simulationen × Turns je Simulation × Preis je Audio-Turn
```

| Lauf | Simulationen | Turns (10 bis 20 je Simulation) | bei 0,05 USD je Audio-Turn |
| --- | --- | --- | --- |
| nur `bestand` (2 Szenarien, `-k 3`) | 6 | 60 bis 120 | 3 bis 6 USD |
| nur Basis B01 bis B06 (6 Szenarien, `-k 3`) | 18 | 180 bis 360 | 9 bis 18 USD |
| alle 15 Szenarien, `-k 3` | 45 | 450 bis 900 | 22,50 bis 45 USD |

- Preis 0,05 USD je Audio-Turn im Plan Ship laut #314 (livekit.com/pricing, dort gelesen 2026-12-10). Wie LiveKit einen Turn zählt, ist offen: vor dem ersten Lauf an einem alten Lauf nachlesen (`lk agent simulate view RUN_ID`) und die Zahl im Ticket nennen.
- Dazu kommen Modellkosten: simulierter Anrufer, Agent und Bewerter verbrauchen Tokens (#314, LiveKit-Doku „Simulations“). `stepsales-gptlive` läuft über den eigenen OpenAI-Key (siehe oben); diese Kosten erscheinen bei OpenAI, nicht bei LiveKit.
- Fehlgeschlagene Simulationen kosten mit. Am 2026-11-26 hatten die vier Läufe mit 6 Jobs je 3 bis 5 Fehlschläge, Ursache ungeklärt (#314).

### Ablauf

1. **Freigabe der Texte:** Denis gibt die Szenarien frei; `freigabe` wird im selben PR auf `freigegeben` gesetzt.
2. **Kostenrechnung ins Ticket:** Zahl der Simulationen × erwartete Turns × Preis, dazu der Hinweis auf die Modellkosten. Start erst nach „bestätige“ (`AGENTS.md` §4; `lk agent simulate` ist in `.claude/settings.json` mit Rückfrage belegt).
3. **Deployte Version festhalten:** `lk agent versions` bzw. „Zuletzt deployt“ oben. Heute ist das `ba80a98`, nicht `main`. Auf `ba80a98` fehlen `kanaele_empfehlen` und `save_billing_address`; die Erwartungen verlangen diese Tools deshalb nicht.
4. **Lauf** mit dem Befehl oben, Lauf-ID notieren.
5. **Ergebnis ins Ticket:** je Szenario bestanden oder nicht, pass@k und pass^k, Lauf-ID, deployte Version. **Kein Transkript** ins Ticket oder Repo.
6. **Fehlschläge trennen:**

   | Art | Erkennbar an | Folge |
   | --- | --- | --- |
   | Agent | Gespräch lief, Bewerter nennt eine verletzte Erwartung | Beobachtung für Denis (Prompting, `CHANGE-RULES.md`) |
   | Szenario | simulierter Anrufer spielt die Rolle nicht oder die Erwartung ist unklar | Szenario-Text überarbeiten, wieder zur Freigabe |
   | Technik | Agent tritt nicht bei, kein Ton, Abbruch, Fehler der CLI oder des Kontingents | Logs sichern (`lk agent logs`), im Ticket vermerken; zählt nicht als Ergebnis des Agents |

### Grenzen

- Im Web-Test antwortet der simulierte Tools-Client immer (`agent/src/stepsales_agent/web_test.py`). Ein Tool-Ausfall ist so nicht prüfbar; den deckt im Textmodus `test_behavior_live.py` ab.
- Simulierte Sessions tauchen in den Eval-Auswertungen nicht auf (#314). Simulation und Evals ergänzen sich.
- Ob der simulierte Anrufer im Audiomodus wirklich mitten in den Satz spricht (B03), ist nicht geprüft. Bestanden zählt dort nur, wenn das Transkript eine Unterbrechung zeigt.
- Ohne Inference-Guthaben bricht jede Session ab (siehe „Inference-Guthaben“ oben).

## Rollback

- `lk agent versions` → Version wählen → `lk agent rollback --version <Version>` (Pflichtangabe). Ablauf und Eindämmung: [rollback.md](rollback.md).
- Rollback auf eine Version vor #210: Der Agent ignoriert `campaign` und spricht wieder mit dem alten Prompt samt Produkt, auch wenn der Dispatcher schon Kampagnen sendet. Soll auch die Auswahl der Leads zurück, zusätzlich den Dispatcher auf `main` `75f5285` zurücknehmen (`n8n/workflows/CHRONIK.md`, „Kampagnen im Dispatcher“).
- Notfall: `lk agent delete`. Danach ist die Agent-ID weg und es braucht ein neues `create`.

## Eskalation

Startfehler oder fehlerhafte Jobs: Logs sichern (`lk agent logs --log-type=build` für Builds) und im Issue vermerken. Während Stufe 4 bleibt zusätzlich `Config.dial_enabled = false` ([Kill-Switch](kill-switch.md)).
