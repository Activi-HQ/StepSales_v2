# Runbook: Doku-Prüfung im Pull Request (#793)

Prüft bei jedem Pull Request vor dem Merge, ob zu einer Änderung die Pflicht-Folgestellen
fehlen und ob feste Werte in der Doku noch zum Quelltext passen. Kein Bot-PR, kein Auto-Merge,
keine Schreibzugriffe auf n8n, Airtable, LiveKit oder Stripe.

## Was prüft was

| Prüfung | Ort | Läuft |
| --- | --- | --- |
| Feste Werte in `n8n/workflows/README.md`: Workflow-Liste, IDs, Querverweise, Cron-Ausdrücke je Zeile | `agent/tests/test_doku_werte.py` | pytest, jeder PR und Push auf `main` |
| `Config`-Schlüssel im Quelltext stehen in `airtable/schema.md` | `agent/tests/test_config_keys.py` | pytest |
| Airtable-Aufrufe und Cron-Tabellen sind erzeugt/aktuell | `agent/tests/test_airtable_calls.py` | pytest |
| Agent-Werte passen zu `airtable/schema.json` | `agent/tests/test_schema_contract.py` | pytest |
| Plugin-Paket und Version passen zu `.claude/skills/` | `agent/tests/test_plugin_paket.py` | pytest |
| Pflicht-Folgestellen nach geänderten Dateien | `agent/tests/doku_regeln.py` | eigener Schritt im bestehenden CI-Job „Tests und ruff (agent, n8n-Code-Nodes)“, bei jedem PR und wenn `opencode.yml` die CI nach einem eigenen Push per `workflow_dispatch` neu startet; nicht bei Push auf `main` |
| Alle Agent-Tools stehen in der Tool-Tabelle von `docs/PLAN.md` | `agent/tests/test_doku_werte.py` | pytest |

Die vier Pflichtprüfungen aus [`SECURITY.md`](../../SECURITY.md), Abschnitt „Schutz von `main`“,
behalten ihre Namen. Der Doku-Schritt läuft im selben Job wie pytest; ein Fehler macht diesen
Pflichtcheck rot.

## Regeln für Pflicht-Folgestellen

Die Tabelle steht im Quelltext in `agent/tests/doku_regeln.py` (`RULES`). Die Meldung nennt
jedes Mal die geänderte Quelldatei, die Regel-ID und die fehlende Stelle.

| Regel-ID | Stufe | Wenn geändert | Pflicht-Folgestelle | Quelle |
| --- | --- | --- | --- | --- |
| `prompt-changelog` | Fehler | `agent/src/stepsales_agent/prompts.py` | `docs/testing/CHANGELOG.md` | `AGENTS.md` §6, Agent-Prompt |
| `schema-md` | Fehler | `airtable/schema.json` | `airtable/schema.md` | `AGENTS.md` §6, Airtable-Schema |
| `plugin-paket` | Fehler | `.claude/skills/*` | `.claude/plugin-src/plugin.json` **und** `.claude/plugin-src/stand.json` **und** mindestens eine Datei unter `plugins/stepsales/` | `AGENTS.md` §6, Skill; ADR-0034 |
| `n8n-workflow-doku` | Warnung | `n8n/workflows/src/*` | mindestens eines: `n8n/workflows/README.md`, `n8n/workflows/CHRONIK.md`, `CHANGELOG.md`, `docs/contracts/*`, `docs/technik/*`, `docs/runbooks/*` | `AGENTS.md` §6, n8n-Workflow; nur bei Statusänderung ist die README Pflicht, reine Codeänderungen brauchen passende Fachdoku |
| `dashboard-airtable-schema` | Warnung | `dashboard/src/airtable.ts` | `airtable/schema.md` | `AGENTS.md` §6, Airtable-Feld, das das Dashboard liest |
| `dispatcher-waehlregeln` | Warnung | `n8n/workflows/src/dispatcher.ts` | `dashboard/src/summary.ts` **und** mindestens eine Datei unter `dashboard/test/` | `AGENTS.md` §6, Wählregeln im Dispatcher |

**Fehler** blockieren den PR. **Warnungen** blockieren nicht, werden aber im CI-Log genannt und
sollen im PR geprüft werden. Die n8n-Regel ist bewusst nur Warnung: Von 93 Commits seit
2026-12-10, 22:00 Uhr, die `n8n/workflows/src` änderten, berührten 12 die README nicht; das sind
überwiegend Code-Fehlerbehebungen, keine belegten Doku-Fehler.

## Ausnahme im PR-Text

Eine Ausnahme ist nur gültig, wenn sie sichtbar im **PR-Text** steht, eine Zeile je Regel:

```text
Doku-Ausnahme: <regel-id> – <Begründung>
```

Beispiel:

```text
Doku-Ausnahme: prompt-changelog – Tippfehler in einem Kommentar, kein Prompttext geändert.
```

- Regel-ID muss existieren; die Begründung muss mindestens 10 Zeichen lang sein.
- Die Zeile darf auch als Aufzählungspunkt oder Zitat beginnen (`- Doku-Ausnahme: …`,
  `> Doku-Ausnahme: …`).
- Eine Ausnahme ohne Begründung, in einer Datei oder als Kommentar im Code zählt nicht.
- In einem HTML-Kommentar (`<!-- … -->`) zählt sie nicht, weil sie dort niemand sieht.
- Nach dem Eintragen den roten Job neu starten („Re-run failed jobs“); der PR-Text wird live gelesen.
- Das Skript gibt jede anerkannte Ausnahme im Log aus (`Ausnahme anerkannt: …`).
- Unbekannte Regel-IDs und zu kurze Begründungen werden als Hinweis gemeldet; die Regel bleibt offen.

## Korrektur im selben PR

Vorhandene Generatoren nutzen, nicht von Hand nachbauen:

```bash
# Im Ordner agent/: Airtable-Aufruf-Tabellen im Runbook neu erzeugen, dann Text prüfen
uv run python tests/airtable_calls.py --write

# Im Repo-Root: Plugin-Paket und Fingerabdruck neu bauen, Version vorher in plugin.json erhöhen
python .claude/plugin-src/build_plugin.py --repo
```

## Lokal prüfen

```bash
# Im Ordner agent/ (dieselben Befehle wie in CI; die Pflicht-Folgestellen brauchen einen PR-Diff)
uv run pytest -m "not live"
uv run python tests/doku_regeln.py --base origin/main --head HEAD

# Ausnahme lokal prüfen (nur zur Diagnose; im Betrieb zählt der PR-Text)
PR_BODY="Doku-Ausnahme: prompt-changelog – Begründung mit mindestens zehn Zeichen." \
  uv run python tests/doku_regeln.py --base origin/main --head HEAD
```

Exit-Codes: `0` grün (auch mit Warnungen), `1` mindestens ein Fehler, `2` Diff nicht lesbar
(z. B. Basis-Revision fehlt). In CI wird `fetch-depth: 0` gesetzt, damit `git diff <Basis>...<Kopf>`
beide Seiten kennt. Gelöschte Dateien zählen mit (`--diff-filter=ACMRD`), damit z. B. ein
gelöschter Skill die Plugin-Regel auslöst.

## Grenzen

- Geprüft wird der **PR-Diff**, nicht die Live-Systeme. Der Live-Stand bleibt Aufgabe des
  Status-Issues (#794) und wird vor jeder Aussage frisch gelesen.
- Freie Formulierungen in Prosa werden **nicht** automatisch verglichen. Dafür gibt es die
  festen Werte in `test_doku_werte.py` und die Pflicht-Folgestellen-Regeln; inhaltliche
  Widersprüche in Fließtexten bleiben Review-Sache.
- Kein automatisches Ändern von Fließtext, Preisen, Geschäftsregeln oder Prompt-Texten.
- Nicht per Diff prüfbare Zeilen aus `AGENTS.md` §6 (Architektur/ADR, Leitfäden in Airtable,
  Stand in n8n, Betrieb, Release) bleiben manuelle Pflicht.
