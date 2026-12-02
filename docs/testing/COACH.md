# Coach-Runbook

Stand: 2026-12-02, 22:15 CET. Coach ist Claude, in Claude Code auf dem Mac von Denis (Entscheidung vom 2026-12-02, #112): Nur dort besteht die LiveKit-Anmeldung.

Form wie die Runbooks in [`docs/runbooks/`](../runbooks/README.md): Auslöser · Schritte · Kontrolle danach · Eskalation. Die Datei liegt hier und nicht dort, weil sie ein Testverfahren beschreibt und keinen Betrieb.

## Auslöser

- Offener Pull Request mit Label `coach:todo` (ein Testlauf). Die tägliche Prüfung meldet diese Pull Requests, bewertet sie aber nicht.
- Anstoß von Hand durch Denis. Erst damit beginnt die Bewertung.

## Schritte je Testlauf

1. Pull Request mit Label `coach:todo` öffnen, Szenario und Session-ID lesen.
2. Transkript, Metriken und bei Bedarf Aufnahme über die LiveKit Cloud API holen. Nie aus dem Gedächtnis oder aus Stichworten bewerten.
3. Gegen die „Bestanden“-Spalte des Szenarios ([`SCENARIOS.md`](SCENARIOS.md)) und die Matrix prüfen.
4. Je Befund: Zitat, Einstufung (bestätigter Fehler, wahrscheinliches Problem, Risiko, Vorschlag), vermutete Ursache, betroffene Prompt-Stelle, Änderungsvorschlag, Test zur Kontrolle.
5. Höchstens die drei wichtigsten Änderungen vorschlagen, einzeln.
6. Nichts mergen, nichts deployen. Entscheidung bei Denis.

Zu Schritt 2: Die Befehle heißen laut LiveKit-Doku `lk analytics session …` und brauchen die Anmeldung mit dem eigenen LiveKit-Konto ([LiveKit-CLI-Docs](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics/), gelesen 2026-12-02, nicht ausgeführt). Genaue Befehle dort nachschlagen. Daten können noch einige Minuten nach Gesprächsende eintreffen. LiveKit löscht sie 30 Tage nach dem Gespräch.

Zu Schritt 4: Die Prompt-Stelle wird mit Datei und Abschnitt genannt, zum Beispiel `agent/src/stepsales_agent/prompts.py`, Abschnitt „# Zuhören“. Wo welcher Text liegt, steht in [`README.md`](README.md) unter „Kennungen“.

## Was ins Repo darf

Transkripte und Aufnahmen bleiben in LiveKit ([`AGENTS.md`](../../AGENTS.md) §7). Ins Repo kommen nur kurze Zitate, die für einen Befund nötig sind:

- nur aus Testläufen mit fiktiven Daten,
- höchstens ein bis zwei Sätze je Befund, kein zusammenhängender Gesprächsverlauf,
- ohne Namen, Telefonnummern und E-Mail-Adressen.

## Matrix Phase 1

Natürlichkeit (Satzlänge, Füllwörter, kein Vorlesen) · Zuhören und Unterbrechung · Eingehen auf Fragen · Ehrlichkeit (KI-Frage, Nichtwissen) · Rückführung zum Thema · Markennennung · Technik (Antwortzeit, Abbrüche).

## Matrix Phase 2, zusätzlich

Einstieg mit Anlass · Vorzimmer · richtiger Entscheider · Bedarfsfragen · Einwand erst verstehen, dann beantworten · klarer nächster Schritt · Sperrwunsch respektiert.

## Ergebnis je Szenario

Bestanden, nicht bestanden oder nicht bewertbar (z. B. Verbindung abgebrochen), dazu der Vergleich mit dem letzten Lauf: besser, gleich, schlechter.

## Kontrolle danach

- Im Pull Request stehen: Ergebnis, Vergleich mit dem letzten Lauf, Befunde mit Zitat und Prompt-Stelle, die Pflichttests nach [`CHANGE-RULES.md`](CHANGE-RULES.md).
- Die Checkliste „Für den Coach“ aus [`TESTLAUF-VORLAGE.md`](TESTLAUF-VORLAGE.md) ist abgehakt.
- Im Diff stehen keine Namen, Telefonnummern, E-Mail-Adressen und kein Transkript.

## Eskalation

- **Transkript nicht abrufbar** (kein Zugriff, falsche Session-ID, Daten gelöscht): Ergebnis „nicht bewertbar“, Grund in den Pull Request. Nicht ersatzweise aus den Stichworten der Laufdatei bewerten.
- **Echte Personendaten im Transkript:** nichts davon zitieren, nur melden, dass und in welchem Lauf. Denis entscheidet.
- **Der Agent sagt etwas Falsches zu Preis, Leistung oder KI-Hinweis:** als bestätigten Fehler einstufen und sofort an Denis melden. Im echten Betrieb gilt dafür [`docs/runbooks/incident.md`](../runbooks/incident.md).
