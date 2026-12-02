# Vorlage Testlauf

Stand: 2026-12-02, 22:15 CET.

Für die Laufdatei unter `runs/` und als Text des Pull Requests. Label: `coach:todo`. Laufdatei und Pull Request legt Claude an; Denis nennt dafür Szenario, Stufe, Uhrzeit und Session-ID (Entscheidung vom 2026-12-02, #112).

Den Text unten kopieren und ausfüllen. Im Pull Request gehört er unter „Was“ der Vorlage des Repos (`.github/PULL_REQUEST_TEMPLATE.md`); die übrigen Abschnitte dort bleiben stehen.

## Testlauf

- Szenario / Stufe:
- Datum, Uhrzeit (CET):
- LiveKit Session-ID:
- Agent (`stepsales-gptlive` oder `stepsales-inbound`; Gemini nur, falls das Test-Deployment angelegt ist):
- Prompt-Commit und deployte Version (aus `lk agent versions`; trägt der Coach auf dem Mac von Denis nach, wenn sie beim Anlegen fehlen):
- Auffälligkeiten beim Ablauf:

## Für den Coach

- [ ] Transkript und Metriken geholt
- [ ] Bewertung nach Matrix
- [ ] Vorschlag: Prompt-Stelle, alter Text, neuer Text, Grund
- [ ] Pflichttests nach `CHANGE-RULES.md` benannt

## Hinweise

- Kein Transkript, keine Namen, Telefonnummern oder E-Mail-Adressen in die Laufdatei oder den Pull Request (`AGENTS.md` §7). Das gilt auch im privaten Repo.
- Vorschlag für den Dateinamen: `runs/JJJJ-MM-TT-HHMM-<Szenario>-s<Stufe>.md`, zum Beispiel `runs/2026-12-05-1030-B03-s2.md`.
- Issue: Es gibt ein Sammel-Issue je Phase, kein Issue je Testlauf (Entscheidung vom 2026-12-02). Phase 1: #112. Der Pull Request nennt das Sammel-Issue mit „Teil von #112“, nicht mit „Closes“, damit es beim Merge offen bleibt.
- Vorschlag für den Branch: `docs/112-<szenario>-s<stufe>-lauf-<nr>`, zum Beispiel `docs/112-b03-s2-lauf-1`.
