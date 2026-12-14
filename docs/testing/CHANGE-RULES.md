# Regeln bei jeder Änderung

Stand: 2026-12-02, 15:56 CET.

Gilt für Prompt, Stimme, Modell, Modellversion, Unterbrechungs- und Pauseneinstellungen, Tools und Agent-Code.

1. **Eine Änderung pro Pull Request.** Nie Prompt und Einstellung gleichzeitig ändern, sonst ist die Ursache nicht zuzuordnen.
2. **Jede Änderung hat einen Grund.** Im Pull Request steht: welches Szenario, welches Zitat bzw. welche Beobachtung, welche Wirkung erwartet wird.
3. **Vorher-Stand festhalten.** Commit des alten Prompts und die letzten Ergebnisse der betroffenen Szenarien.
4. **Pflichttests nach der Änderung:**

| Was geändert wurde | Was erneut laufen muss |
| --- | --- |
| Prompt-Abschnitt zu Ton, Stil, Persönlichkeit | alle B-Szenarien |
| Prompt-Abschnitt zu einer Verkaufsstufe | die betroffenen V-Szenarien und B01, B03, B04 |
| Stimme, Modell, Modellversion | alle B-Szenarien, in Phase 2 zusätzlich V02, V07, V12 |
| Unterbrechung, Pausen, Sprecherwechsel | B03, B05, V06 |
| Tools, Metadaten, Lead-Quelle | V10, V11, V12 und B01 |
| Agent-Code ohne Prompt | B01 als Rauchtest, dazu die betroffenen Szenarien |

5. **Vergleich.** Ergebnis je Szenario besser, gleich oder schlechter als vorher. Ein schlechteres Basis-Szenario blockiert den Merge.
6. **Zurück.** Jede Änderung ist über den Commit rücknehmbar. Deploy erst nach Freigabe durch Denis oder Adel mit dem Wort „bestätige“.
7. **Protokoll.** Jede Änderung mit Datum, Grund, Tests und Ergebnis in [`CHANGELOG.md`](CHANGELOG.md) in diesem Ordner.

Die Szenarien stehen in [`SCENARIOS.md`](SCENARIOS.md). Die Regeln in [`AGENTS.md`](../../AGENTS.md) gelten daneben weiter: Issue, Branch, Pull Request, Doku im selben Pull Request (§4, §6).

## Wo die Änderung im Repo liegt

Beim Abgleich am 2026-12-02 gelesen. Alle Pfade unter `agent/src/stepsales_agent/`.

| Was | Wo |
| --- | --- |
| Prompt (Ton, Ablauf, Einwände, Gesprächsende) | `prompts.py` |
| Kampagnen-Block im Prompt (seit #210) | `prompts.py` (`campaign_block`), Vertrag in `campaign.py` |
| Leitfaden je Kampagne (Wortlaut) | Airtable `Leitfäden`; `strategies.py` ist nur noch der Entwurf für Kampagne 1 (#211) |
| Inbound-Einstieg und Inbound-Strategien | `prompts.py`, `inbound.py` |
| Anstoß-Sätze beim Gesprächsbeginn | `main.py` (`OPENING_NUDGE`, `INBOUND_NUDGE`) |
| Modell und Stimme (Voreinstellung) | `config.py` (`DEFAULT_MODELS`, `DEFAULT_VOICES`) |
| Modell und Stimme (im Betrieb) | Secrets in LiveKit Cloud: `STEPSALES_MODEL`, `STEPSALES_VOICE`, `STEPSALES_GPTLIVE_BACKEND_MODEL` |
| Spracherkennung für Unterbrechungen (VAD) | `models.py` (`build_vad`) |
| Tools | `sales_agent.py`, Vertrag in `docs/contracts/tools-webhook.md` |

## Was die Regeln oben noch nicht abdecken

Diese drei Punkte sind beim Abgleich mit dem Repo aufgefallen. Sie sind Hinweise, keine Entscheidungen.

### Änderungen ohne Commit

Stimme und Modell lassen sich als Secret in LiveKit Cloud ändern. Dann gibt es keinen Commit und keinen Pull Request, und Regel 1 und 6 greifen nicht von selbst. Vorschlag: Auch so eine Änderung bekommt ein Issue, einen Eintrag in der Änderungsliste und dieselben Pflichttests. `lk agent update-secrets` startet den Agent neu und ist für Claude nur mit Rückfrage erlaubt (`AGENTS.md` §4).

Aus demselben Grund reicht der Prompt-Commit allein nicht, um einen Testlauf festzuhalten. Die Vorlage fragt deshalb zusätzlich nach der deployten Version.

### Automatische Prüfungen

`agent/tests/test_prompts.py` prüft feste Formulierungen im Prompt, zum Beispiel den Namen der Agentin, den KI-Hinweis und die Regeln zu Rabatt und E-Mail-Adresse. Die Prüfung „Tests und ruff“ ist Pflicht für jeden Merge ([`SECURITY.md`](../../SECURITY.md)). Eine Prompt-Änderung kann sie rot machen.

- Vor dem Pull Request im Ordner `agent/` ausführen: `uv run pytest`.
- Ändert der Pull Request eine geprüfte Formulierung absichtlich, wird der Test im selben Pull Request angepasst. Das zählt nicht als zweite Änderung im Sinn von Regel 1.
- Eine neue oder geänderte Gesprächsregel gehört zusätzlich in `AGENTS.md` §5 (`AGENTS.md` §6).

### Wie die geänderte Fassung getestet wird

Regel 5 verlangt den Vergleich vor dem Merge. Der Agent läuft aber in LiveKit Cloud, und dort läuft die Fassung von `main`. Das Repo kennt zwei Wege, eine Fassung vor dem Merge zum Sprechen zu bringen:

- Deploy vom Branch, nur für Tests, vermerkt im Pull Request ([`docs/runbooks/deploy.md`](../runbooks/deploy.md), „Was deployt wird“). Braucht „bestätige“.
- Agent-Worker lokal starten (`AGENTS.md` §8). Er meldet sich bei LiveKit Cloud an.

Welcher Weg gilt und wer ihn ausführt, ist nicht entschieden.
