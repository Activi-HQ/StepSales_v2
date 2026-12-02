# Vorlage Testlauf

Stand: 2026-12-02, 16:39 CET.

Für die Laufdatei unter `runs/` und als Text des Pull Requests. Label: `coach:todo`.

Den Text unten kopieren und ausfüllen. Im Pull Request gehört er unter „Was“ der Vorlage des Repos (`.github/PULL_REQUEST_TEMPLATE.md`); die übrigen Abschnitte dort bleiben stehen.

## Testlauf

- Szenario / Stufe:
- Datum, Uhrzeit (CET):
- LiveKit Session-ID:
- Agent (`stepsales-gptlive` oder `stepsales-inbound`; Gemini nur, falls das Test-Deployment angelegt ist):
- Prompt-Commit und deployte Version (aus `lk agent versions`):
- Auffälligkeiten beim Ablauf:

## Für den Coach

- [ ] Transkript und Metriken geholt
- [ ] Bewertung nach Matrix
- [ ] Vorschlag: Prompt-Stelle, alter Text, neuer Text, Grund
- [ ] Pflichttests nach `CHANGE-RULES.md` benannt

## Hinweise

- Kein Transkript, keine Namen, Telefonnummern oder E-Mail-Adressen in die Laufdatei oder den Pull Request (`AGENTS.md` §7). Das gilt auch im privaten Repo.
- Vorschlag für den Dateinamen: `runs/JJJJ-MM-TT-HHMM-<Szenario>-s<Stufe>.md`, zum Beispiel `runs/2026-12-05-1030-B03-s2.md`.
- Offen: `AGENTS.md` §4 verlangt für jede Arbeit ein Issue, und der Branch-Name enthält dessen Nummer. Ob jeder Testlauf ein eigenes Issue bekommt oder ein Sammel-Issue je Phase reicht, ist nicht entschieden.
