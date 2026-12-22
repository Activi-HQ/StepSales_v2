# Tester und Coach – Überblick

Stand: 2026-12-02, 22:15 CET; nachgezogen am 2026-12-10 (#315, gelesen im Repo `main` `696c8c7` und in #112) und am 2026-12-14 (Angaben zur LiveKit-CLI aus der LiveKit-Doku; in LiveKit selbst nichts gelesen) und am 2026-12-21 (#315, Deploy-Stand und Console-Transkript über den LiveKit-Cloud-MCP in LiveKit gelesen). Eingerichtet wird Phase 1. In `runs/` liegt ein Lauf, die Sprach-Simulation vom 2026-12-21; in #112 sind 0 von 12 Läufen abgehakt (gelesen 2026-12-22). Issue #104, Entscheidungen in [ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md). Sammel-Issue für die Testläufe der Phase 1: #112.

## Ziel

Der StepSales-Agent wird über wiederholbare Testanrufe schrittweise besser, ohne dass eine Änderung unbemerkt etwas anderes verschlechtert.

## In einfachen Worten

Zwei KI-Systeme telefonieren miteinander. Das eine ist der Verkäufer (StepSales-Agent auf LiveKit), das andere spielt den Kunden (Tester in Codex bzw. ChatGPT auf dem Telefon). Ein drittes, Claude, hört nicht mit, sondern liest danach das Transkript und sagt, was am Verkäufer zu ändern ist.

Drei Angaben halten das zusammen:

- **Szenario-Nummer:** sagt dem Tester, wen er spielt, und dem Coach, woran er misst.
- **Session-ID:** verbindet den Testlauf mit dem richtigen Transkript in LiveKit.
- **Prompt-Commit:** hält fest, mit welchem Stand des Prompts getestet wurde. Ohne ihn gibt es keinen Vorher-Nachher-Vergleich.

## Dateien in diesem Ordner

| Datei | Inhalt |
| --- | --- |
| [`AGENTEN-VERZEICHNIS.md`](AGENTEN-VERZEICHNIS.md) | welche Agenten und Versionen es zum Testen gibt, mit den Befehlen zum Starten |
| [`SCENARIOS.md`](SCENARIOS.md) | Szenarien mit Kriterien für „bestanden“ |
| [`TESTER-AGENTS.md`](TESTER-AGENTS.md) | Anweisung für das Tester-Projekt (dort als `AGENTS.md` ablegen) |
| [`TESTER-HORMON-SKRIPTE.md`](TESTER-HORMON-SKRIPTE.md) | Sätze für den Tester zu H01 bis H10, je einmal mit und ohne Hormon-Modul (ins Tester-Projekt kopieren) |
| [`TESTER-PROJEKTANWEISUNG.md`](TESTER-PROJEKTANWEISUNG.md) | Projektanweisung für Codex bzw. ChatGPT |
| [`COACH.md`](COACH.md) | Coach-Runbook und Bewertungsmatrix |
| [`EVALS.md`](EVALS.md) | Katalog der Evals in LiveKit (Vorprüfung für den Coach, #328): „Pflichtregeln v1“, Wortlaut der Fragen, Ergebnisse, Kosten, Stand der Eichung, Vorschlag für Tag-Filter und Inbound |
| [`CHANGE-RULES.md`](CHANGE-RULES.md) | Regeln bei jeder Änderung an Prompt oder Agent-Einstellungen |
| [`CHANGELOG.md`](CHANGELOG.md) | Änderungsliste zu Prompt und Agent-Einstellungen |
| [`TESTLAUF-VORLAGE.md`](TESTLAUF-VORLAGE.md) | Vorlage für Laufdatei und Pull-Request-Text |
| `runs/` | eine Laufdatei je Testlauf |

`TESTER-AGENTS.md` heißt bewusst nicht `AGENTS.md`: Sie ist eine Rollenspiel-Anweisung für ein anderes Projekt. Unter dem Namen `AGENTS.md` würde sie in diesem Repo als zusätzliche Arbeitsregel für den Ordner gelten ([`AGENTS.md`](../../AGENTS.md), erster Absatz).

## Rollen

| Rolle | Wer | Aufgabe |
| --- | --- | --- |
| Tester | Projekt in Codex bzw. ChatGPT, Sprachmodus am Telefon | Spielt den Angerufenen nach Szenario. Bewertet nicht, coacht nicht. |
| Agent | StepSales-Agent auf LiveKit Cloud, Start über die Konsole | Führt das Gespräch wie im echten Betrieb. |
| Coach | Claude, in Claude Code auf dem Mac von Denis | Holt Transkript und Metriken, bewertet nach Matrix, schlägt Änderungen als Pull Request vor. |
| Freigabe, Prompting | Denis | Schreibt und entscheidet den Prompt, mergt. |
| Technik | Adel | Agent-Code, Einstellungen, Deploy, Anstoß-Automatik. |

## Phasen

**Phase 1 – Basis.** Wie der Agent klingt und spricht, ob er zuhört, auf Fragen eingeht und ein normales Gespräch führen kann. Keine Vorzimmer- oder Einwandtechnik.

Übergang zu Phase 2 erst, wenn alle Basis-Szenarien in zwei Läufen hintereinander bestanden sind. Nicht „perfekt“, sondern „Schwelle erreicht“.

**Phase 2 – Verkauf.** Vorzimmer, Entscheider finden, Bedarf, Einwände, Abschluss. Die Basis-Szenarien laufen nach jeder Änderung weiter mit.

## Was heute geht: Web-Test ohne Telefonie

Im Repo gelesen ([`docs/runbooks/deploy.md`](../runbooks/deploy.md), Abschnitt „Stand“, dort 2026-12-10), nicht in LiveKit geprüft:

- Beide Agents laufen im **Web-Test-Modus**: kein Telefonanruf, simulierte Tools, fiktiver Lead. Es geht keine Mail raus, nichts wird gespeichert.
- Gesprochen wird über die **Agent Console** im LiveKit-Dashboard (Adresse in `deploy.md`, Abschnitt „Kontrolle danach“). Der Agent eröffnet, sobald jemand im Browser verbunden ist; bei einem Testanruf über das Telefon wartet er auf die Begrüßung des Angerufenen (#495).
- Ein Testlauf heißt deshalb vorerst: Die Agent Console läuft am Rechner, das Telefon mit dem Tester liegt daneben, beide hören und sprechen über Lautsprecher und Mikrofon.
- Der Agent ruft im Web-Test immer denselben fiktiven Lead an. Der Tester muss diese Person spielen (Rahmen in [`SCENARIOS.md`](SCENARIOS.md)).
- Echte Telefonanrufe sind Stufe 4, nur an interne Nummern und erst nach „bestätige“ ([`AGENTS.md`](../../AGENTS.md) §4 und §8). Voraussetzungen: SIP-Trunk (#18) und Rufnummer (#9).

## Ablauf eines Testlaufs

1. Denis wählt ein Szenario und nennt dem Tester Szenario-Nummer und Stufe, bevor die Verbindung steht.
2. Denis startet den Agent in der LiveKit-Konsole. Tester und Agent sprechen miteinander.
3. Nach dem Gespräch nennt Denis Claude: Szenario, Stufe, Uhrzeit, Session-ID aus LiveKit.
4. Claude legt daraus die Laufdatei unter `runs/` und einen Pull Request mit Label `coach:todo` an (Vorlage: [`TESTLAUF-VORLAGE.md`](TESTLAUF-VORLAGE.md)). Der Pull Request verweist auf das Sammel-Issue der Phase (Phase 1: #112). Das Transkript kommt nicht ins Repo ([`AGENTS.md`](../../AGENTS.md) §7).
5. Der Coach holt Transkript und Metriken anhand der Session-ID aus LiveKit, bewertet und schreibt das Ergebnis in den Pull Request ([`COACH.md`](COACH.md)). Das geschieht in Claude Code auf dem Mac von Denis, weil nur dort die LiveKit-Anmeldung besteht. Prompt-Commit und deployte Version trägt der Coach dort nach; aus einer Cloud-Sitzung sind sie nicht lesbar.
6. Ändert sich der Prompt, gelten die Regeln in [`CHANGE-RULES.md`](CHANGE-RULES.md).

## Einrichtung

1. **Tester-Projekt anlegen** (Denis): Projekt in Codex bzw. ChatGPT. `TESTER-AGENTS.md` dort als `AGENTS.md` ablegen, `SCENARIOS.md` hochladen, `TESTER-PROJEKTANWEISUNG.md` als Projektanweisung einfügen.
2. **Probelauf Tester** (Denis): Sprachmodus starten, „B01, Stufe 1“ sagen. Antwortet er nur mit „Bereit“ und bleibt danach in der Rolle, ist das Projekt richtig eingerichtet.
3. **LiveKit-Zugriff für den Coach** (Denis): LiveKit CLI aktualisieren, im Terminal anmelden, im Browser bestätigen. Das kann nur ein Projekt-Admin und nur von Hand. Befehle aus den LiveKit-CLI-Docs nehmen ([Anmeldung](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth/), [Session-Auswertung](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics/)), nicht aus diesem Dokument.
4. **Probelauf Transkript** (Claude in Claude Code auf dem Mac von Denis): ein Testgespräch per Session-ID abrufen. Erst wenn das klappt, ist der Weg bestätigt.

   Stand von Schritt 3 und 4 am 2026-12-10: In #112 sind beide Kriterien nicht abgehakt. #315 beschreibt einen lesenden Lauf in LiveKit vom 2026-12-10 auf dem Mac von Denis; die Sitzung, die das hier einträgt, hat keinen Zugang zu LiveKit und hat ihn nicht nachgeprüft. Beide Schritte bleiben **offen**, bis das Ergebnis in #112 steht.

5. **Label `coach:todo`** und Suche danach in der täglichen Prüfung: beides am 2026-12-02 erledigt. Die tägliche Prüfung ist eine geplante Aufgabe bei Claude und liegt nicht im Repo.
6. **Ausgangswert:** alle B-Szenarien je zweimal, vor jeder Prompt-Änderung.

Kontrolle: Nach Schritt 6 gibt es je Basis-Szenario zwei bewertete Läufe mit Session-ID und Prompt-Commit. Der Stand steht als Checkliste in #112.

## Anstoß des Coachs

Claude wird von einem Pull Request nicht von selbst benachrichtigt. Entschieden von Denis am 2026-12-02 (#112):

- Die tägliche Prüfung meldet offene Pull Requests mit `coach:todo`. Sie bewertet nicht, weil sie keinen Zugang zu LiveKit hat.
- Bewertet wird nach Anstoß von Hand: Denis startet Claude Code auf seinem Mac und nennt den Pull Request.

Zurückgestellt und ungeprüft: eine GitHub Action, die bei diesem Label eine Claude-Code-Sitzung startet. Zu klären wären die Einrichtung im Repo, ein Secret für Claude und ein LiveKit-Zugriff ohne Browser-Anmeldung.

## Kennungen

Nur gelesene Werte, mit Quelle. Nichts raten. Was im Code steht, ist eine Voreinstellung: Secrets in LiveKit Cloud können sie überschreiben, und die sind von hier aus nicht prüfbar.

| Was | Wert | Quelle |
| --- | --- | --- |
| GitHub-Repo | `dsactivi-2/StepSales_v2`, privat seit 2026-12-02 | [`SECURITY.md`](../../SECURITY.md), „Schutz von `main`“ |
| LiveKit-Projekt | `stepsalesv2-walghbs5` | [`agent/livekit.toml`](../../agent/livekit.toml), [`agent/livekit.inbound.toml`](../../agent/livekit.inbound.toml) |
| Agent Outbound | `stepsales-gptlive`, ID `CA_hsZnEzmbGUk9`, Modell GPT-Live | `agent/livekit.toml`, [`docs/runbooks/deploy.md`](../runbooks/deploy.md) |
| Agent Inbound | `stepsales-inbound`, ID `CA_ML4PuQ6Ybaw6`, Modell GPT-Live | `agent/livekit.inbound.toml`, `docs/runbooks/deploy.md` |
| Gemini | kein eigener Agent mehr; das Test-Deployment `gemini` ist nicht angelegt | [ADR-0021](../adr/0021-inbound-rolle-und-deployments.md) |
| Betriebsart | Web-Test (kein SIP, simulierte Tools) | `docs/runbooks/deploy.md` |
| Agent-Name im Gespräch | „Lena Berger“ (Voreinstellung, änderbar über `STEPSALES_PERSONA_NAME`). „Alena“ kommt im Repo nicht vor. | [`agent/src/stepsales_agent/config.py`](../../agent/src/stepsales_agent/config.py), `docs/PLAN.md` Entscheidung 16 |
| Markennennung | „StepSales“; die Step2Job GmbH erst auf Nachfrage (#695) | [`AGENTS.md`](../../AGENTS.md) §5, [ADR-0017](../adr/0017-marke-stepsales-vertragspartner-step2job.md) |
| Prompt | eine Datei für alle Agents: [`agent/src/stepsales_agent/prompts.py`](../../agent/src/stepsales_agent/prompts.py) (`voice_instructions` für das Sprachmodell, `backend_instructions` für Tools, `combined_instructions` für Gemini, Inbound-Einstieg) | Datei selbst |
| Weitere Gesprächstexte | [`strategies.py`](../../agent/src/stepsales_agent/strategies.py) (Strategie je Lead-Quelle), [`inbound.py`](../../agent/src/stepsales_agent/inbound.py) (Inbound-Strategien, Entwurf), [`main.py`](../../agent/src/stepsales_agent/main.py) (Anstoß-Sätze `OPENING_NUDGE`, `INBOUND_NUDGE`) | Dateien selbst |
| Modell und Stimme | Voreinstellung GPT-Live: `openai/gpt-live-1.2` direkt über OpenAI über den globalen Endpunkt (#580), Stimme `marin`; Backend-Modell `gpt-6-luna` (#578). Änderbar über `STEPSALES_MODEL`, `STEPSALES_VOICE` und `STEPSALES_GPTLIVE_BACKEND_MODEL` | `agent/src/stepsales_agent/config.py` |
| Fiktiver Lead im Web-Test | „TEST Musterbau GmbH“, „Herr Test“, HR-Leitung, Stelle „Bauleiter (m/w/d)“, Pakete „TEST-Paket S/M“ | [`agent/src/stepsales_agent/web_test.py`](../../agent/src/stepsales_agent/web_test.py) |
| Vorhandene Simulationen | Sprach-Szenarien für `lk agent simulate`: zwei bestehende (Angebot per Mail, „nicht mehr anrufen“), zehn aus #314, von Denis am 2026-12-14 freigegeben, dazu B01 und B05, freigegeben am 2026-12-22 (#112). Gelaufen sind B02, B03, B04 und B06 ([Lauf 2026-12-21](runs/2026-12-21-2319-basis-simulation-s2.md)); Ablauf und Kosten in [`deploy.md`](../runbooks/deploy.md), „Sprach-Simulation“ | [`agent/simulations/webtest.yaml`](../../agent/simulations/webtest.yaml) |
| Automatische Tests zum Prompt | Wortlaut-Prüfungen und Verhaltenstests im Textmodus | [`agent/tests/test_prompts.py`](../../agent/tests/test_prompts.py), [`agent/tests/test_behavior_live.py`](../../agent/tests/test_behavior_live.py) |
| Agent Observability | laut Denis eingeschaltet (2026-12-02), nicht im Repo prüfbar | Angabe Denis |
| Label `coach:todo` | angelegt am 2026-12-02 | GitHub |
| Sammel-Issue Phase 1 | #112 | GitHub |
| Deployte Version | Deploy vom 2026-12-21 von `main` `b6a235a`: gptlive `o9hoYEhATRhV`, inbound `f7GSWrmBXB2J`, beide `Running`. Am 2026-12-21, 19:40 Uhr (Europe/Sarajevo) über den LiveKit-Cloud-MCP (`list_agents`) in LiveKit gelesen | `docs/runbooks/deploy.md`, „Stand“ |
| Name des Tester-Projekts | „StepSales Terster“ (Schreibweise wie gemeldet), laut Screenshot von Denis vom 2026-12-03; von Claude nicht nachgeprüft | #112, Akzeptanzkriterien |
| Deployte Stimme | offen | – |

## Offene Punkte und Risiken

- Das Repo ist seit dem 2026-12-02 privat. Transkripte bleiben trotzdem draußen: Sie enthalten im echten Betrieb Personendaten, und die Git-Historie lässt sich nicht bereinigen.
- LiveKit Cloud API ist Beta, Endpunkte können sich ändern. Transkripte lesen nur Projekt-Admins. Lesbar sind nur Gespräche, die mit eingeschalteter Agent Observability liefen.
- **LiveKit löscht Transkript, Aufnahme und Metriken 30 Tage nach dem Gespräch** (Voreinstellung; [LiveKit-Doku, Session analytics](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics/), Abschnitt „Agent insights“, über den Docs-MCP gelesen 2026-12-14). Die Bewertung muss vorher im Pull Request stehen. Ein späterer Vergleich stützt sich auf die Bewertung, nicht auf das Transkript.
- Die Befehle `lk analytics session …` brauchen die Anmeldung mit dem eigenen LiveKit-Konto (`lk cloud auth`), nicht einen API-Schlüssel, und für Transkript, Logs und Metriken die Rolle Admin im Projekt. Die Anmeldung verlangt eine Bestätigung im Browser, gilt 30 Tage und verlängert sich nicht von selbst. Nötig ist die CLI ab 3.0.0 ([LiveKit-Doku „Session analytics“](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics/) und [„Authentication“](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth/), über den Docs-MCP gelesen 2026-12-14; selbst nicht ausgeführt). Deshalb läuft der Coach auf dem Mac von Denis und nicht in einer Cloud-Sitzung. Die Tabelle der Mindestversionen steht an einer Stelle: [`docs/runbooks/deploy.md`](../runbooks/deploy.md), „Voraussetzungen“. Die frühere Angabe hier („ab 2.19.4“, gelesen 2026-12-02) ist damit ersetzt. Auf dem Windows-PC von Adel war am 2026-12-14 Version 2.20.1 installiert; seit dem 2026-12-22 ist es 3.0.2 mit Anmeldung über `lk cloud auth`, die Session-Auswertung geht von dort (#327).
- Geprüft am 2026-12-21, 19:40 Uhr (Europe/Sarajevo), über den LiveKit-Cloud-MCP (`get_session_transcript`): Ein Gespräch aus der Agent Console im Web-Test erzeugt ein Transkript in Agent Observability. Beleg: Session `RM_Gq46tD88FVJS` (Raum `console-…`, Tag `lk.session.source=console`, nach dem Deploy vom 2026-12-21) hat ein Transkript mit Nachrichten beider Seiten und der Tool-Liste; den Inhalt hat Claude nicht gelesen (#315).
- Lautsprecher an Mikrofon ist nicht exakt wiederholbar. Jedes Szenario mindestens zweimal laufen lassen.
- Ungeprüft: ob der Sprachmodus in Codex bzw. ChatGPT Projektdateien und Projektanweisung zuverlässig nutzt.
- Die Szenarien sind ein Vorschlag aus allgemeiner Vertriebspraxis, noch nicht gegen echte StepSales-Gespräche geprüft.
- Recherche zu Prompting-Guides und Vertriebsmethodik für Phase 2 ist nicht abgeschlossen.
- Für den Inbound-Agent gibt es noch keine Szenarien.
- Eine geänderte Fassung des Prompts lässt sich erst testen, wenn sie läuft. Wie das vor dem Merge geschieht, ist offen ([`CHANGE-RULES.md`](CHANGE-RULES.md), „Wie die geänderte Fassung getestet wird“).

## Begriffe

- **Szenario:** festgelegte Gesprächssituation mit Rolle für den Tester und Kriterien für „bestanden“.
- **Stufe:** Schwierigkeit 1 bis 3 innerhalb eines Szenarios. Nicht zu verwechseln mit den Stufen 0 bis 6 des Bauplans in `docs/PLAN.md`.
- **Lauf:** ein einzelnes Testgespräch.
- **Basis-Szenario (B):** prüft Klang und Gesprächsführung, läuft nach jeder Änderung erneut.
- **Regression:** etwas, das vorher funktionierte, ist nach einer Änderung schlechter.
- **Session-ID:** Kennung eines Gesprächs in LiveKit.
