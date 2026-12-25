# ADR-0022: Tester, Coach und Regeln für Änderungen am Prompt

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis im Chat, 2026-12-02; Bestätigung durch Merge des Pull Requests zu #104). Die Punkte unter „Offen“ sind nicht entschieden.
- **Datum:** 2026-12-02
- **Issue:** #104
- **Details:** [`docs/testing/`](../testing/README.md)

## Kontext

Für Änderungen am Agent-Prompt (zuletzt #28 und #68) gab es keine feste Liste von Gesprächssituationen, keinen Vorher-Nachher-Vergleich und keine Regel, was nach einer Änderung erneut zu prüfen ist. Wer den Prompt schreibt, stand nur in der Ticket-Zuordnung (heute `docs/PLAN-ARCHIV.md`: #68 bei Adel).

Vorhanden sind zwei Sprach-Szenarien für `lk agent simulate` (`agent/simulations/webtest.yaml`), Verhaltenstests im Textmodus (`agent/tests/test_behavior_live.py`) und Wortlaut-Prüfungen (`agent/tests/test_prompts.py`). Keiner davon prüft, wie der Agent klingt, ob er sich unterbrechen lässt oder wie er am Vorzimmer vorbeikommt.

Das Repo war bei dieser Entscheidung öffentlich (Entscheidung 28 in `docs/PLAN.md`). Seit dem Nachmittag des 2026-12-02 ist es privat (Entscheidung 30, siehe Nachtrag unten).

## Entschieden (Owner, 2026-12-02)

1. **Tester** ist ein Projekt in Codex bzw. ChatGPT. Es spielt im Sprachmodus den Angerufenen nach Szenario. Es bewertet nicht.
2. **Coach** ist Claude. Bewertet wird nur anhand des Transkripts aus LiveKit, nie aus Notizen oder Erinnerung. Der Coach schlägt Änderungen als Pull Request vor; er mergt und deployt nicht.
3. **Prompting** liegt bei Denis. Technische Aufgaben (Agent-Code, Einstellungen, Workflows, Deploy) können an Adel gehen.
4. **Zwei Phasen:** zuerst Basis (Klang, Zuhören, Eingehen auf Fragen), dann Verkauf (Vorzimmer, Einwände, Abschluss). Die Basis-Szenarien laufen nach jeder Änderung erneut.
5. Jede Änderung an Prompt oder Agent-Einstellungen folgt [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md): eine Änderung pro Pull Request, Grund, Pflichttests, Vergleich, Protokoll.
6. **Transkripte kommen nicht ins Repo** (bestehende Regel in `AGENTS.md` §7; sie gilt auch im privaten Repo). Im Pull Request eines Testlaufs stehen Szenario, Session-ID und Prompt-Commit.

## Offen

- **Abruf der Transkripte:** über die LiveKit Cloud API bzw. `lk analytics session …`. Laut LiveKit-Doku (gelesen 2026-12-02) Beta, nur mit Anmeldung über das eigene LiveKit-Konto, Einsicht nur für Projekt-Admins, Löschung nach 30 Tagen. Nicht ausprobiert; die Anmeldung macht Denis. Wo der Coach läuft, ist entschieden (Nachtrag zu #112); ob der Abruf klappt, zeigt erst der Probelauf.
- **Test vor dem Merge:** wie eine geänderte Fassung des Prompts zum Sprechen kommt, bevor sie auf `main` liegt (`docs/testing/CHANGE-RULES.md`).
- **Name der Agentin:** Im Code steht „Lena Berger“ (Entscheidung 16 in `docs/PLAN.md`), im Entwurf dieses Verfahrens stand „Alena“.
- **Zuständigkeit an den Tickets:** #68 und #69 tragen `owner:adel`; das ist mit Punkt 3 nicht abgeglichen.

## Konsequenzen

- Neue Doku unter `docs/testing/`: Szenarien, Anweisung für den Tester, Coach-Runbook, Änderungsregeln, Änderungsliste, Vorlage für Testläufe. `AGENTS.md` verweist darauf.
- Die Anweisung für den Tester heißt `TESTER-AGENTS.md`, nicht `AGENTS.md`. Sonst würde sie nach `AGENTS.md` (erster Absatz) als zusätzliche Arbeitsregel für den Ordner gelten.
- Szenarien, Bewertungsmatrix und Bewertungen liegen in diesem Repo und sind für alle lesbar, die Zugriff darauf haben.
- Die Quelle für die Bewertung ist LiveKit Agent Observability. [ADR-0008](0008-langfuse-tracing-mit-transkripten.md) (Tracing nach Langfuse) bleibt unverändert; ob Langfuse zusätzlich als Quelle dient, ist nicht festgelegt.
- Weil LiveKit die Daten nach 30 Tagen löscht, muss die Bewertung vorher im Pull Request stehen. Spätere Vergleiche stützen sich auf die Bewertung.
- Solange die Agents im Web-Test-Modus laufen ([`docs/runbooks/deploy.md`](../runbooks/deploy.md)), sind Testläufe Gespräche über die Agent Console mit einem fiktiven Lead und simulierten Tools. Echte Telefonanrufe bleiben Stufe 4 und brauchen „bestätige“.
- Jede Prompt-Änderung muss weiterhin `agent/tests/test_prompts.py` bestehen; die Prüfung ist Pflicht für den Merge.
- Mehr Aufwand je Änderung: mindestens die Basis-Szenarien, jedes zweimal.

## Verworfene Alternativen

- **Codex bzw. ChatGPT bewertet selbst:** vom Owner verworfen (2026-12-02). Der Tester spielt nur; bewertet wird anhand des Transkripts.
- **Transkripte als Dateien im Repo:** `AGENTS.md` §7 schließt Transkripte aus, und die Git-Historie behält, was einmal eingecheckt war.
- **Nur die vorhandenen Simulationen und Textmodus-Tests:** sie bleiben und laufen weiter, hören aber keine Stimme und decken nur einzelne der neunzehn Szenarien ab (Spalte „Schon automatisch geprüft“ in `docs/testing/SCENARIOS.md`).

## Nachtrag 2026-12-02 (Issue #108)

Der Owner hat das Repo am Nachmittag des 2026-12-02 auf privat gestellt und das Konto nach eigener Angabe auf GitHub Pro umgestellt. Bei GitHub gelesen um 16:38 CET: Repo privat, Regelsatz für `main` wirksam. Damit ist der offene Punkt „Ort der Coach-Dateien“ erledigt: Sie bleiben in diesem Repo. Punkt 6 gilt unverändert; Transkripte bleiben in LiveKit.

## Nachtrag 2026-12-02 (Issue #112)

Entscheidungen des Owners im Chat am 2026-12-02, 22:12 CET, für die Einrichtung von Phase 1:

1. **Ein Sammel-Issue je Phase** statt eines Issues je Testlauf. Phase 1: #112. Jeder Testlauf bleibt ein eigener Pull Request mit Label `coach:todo`.
2. **Laufdatei und Pull Request legt Claude an.** Denis nennt Szenario, Stufe, Uhrzeit und Session-ID.
3. **Der Coach läuft in Claude Code auf dem Mac von Denis.** Grund: Die LiveKit-Anmeldung braucht laut LiveKit-Doku (gelesen 2026-12-02) ein Terminal und eine Bestätigung im Browser.
4. **Anstoß des Coachs:** Die tägliche Prüfung meldet offene Pull Requests mit `coach:todo`; bewertet wird nach Anstoß von Hand. Damit ist der offene Punkt „Anstoß des Coachs“ erledigt. Eine GitHub Action ist zurückgestellt und ungeprüft.

Die tägliche Prüfung ist eine geplante Aufgabe bei Claude, nicht Teil dieses Repos. Sie liest nur und hat keinen Zugang zu LiveKit.
