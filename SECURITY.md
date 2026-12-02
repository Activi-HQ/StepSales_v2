# Sicherheit

## Secrets

- Nur in `.env` (ignoriert), LiveKit-Cloud-Secrets oder n8n-Credentials. Nie in Code, Issues, PRs, Chats.
- Geleaktes Secret: sofort beim Anbieter rotieren, alten Wert sperren, Issue mit Label `security` anlegen (ohne den Wert).

## Sicherheitsrelevante Regeln

- Zahlungsstatus nur per signaturgeprüftem Stripe-Webhook ([ADR-0006](docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)).
- n8n-Tool-Webhook nur mit Secret-Header ([ADR-0005](docs/adr/0005-agent-tools-ueber-einen-n8n-webhook.md)).
- Agent-Eingaben aus dem Gespräch sind unvertrauenswürdig (Prompt-Injection): n8n validiert jede Eingabe.
- Kill-Switch `Config.dial_enabled`; Fehler stoppen das Wählen (fail-closed).

## Automatische Prüfungen

`.github/workflows/security.yml` läuft bei jedem Pull Request, bei jedem Push auf `main` und montags früh (Issue #80):

| Prüfung | Werkzeug | Was sie findet |
| --- | --- | --- |
| Secret-Scan | gitleaks | eingecheckte Schlüssel, Tokens, Passwörter |
| Abhängigkeiten | `pip-audit` gegen `agent/uv.lock`, `npm audit` gegen `n8n/workflows/package-lock.json` und `dashboard/package-lock.json` | bekannte Sicherheitslücken in verwendeten Paketen |
| Code | ruff, Regelgruppe `S`, auf `agent/src` | riskante Muster im eigenen Code |

`.github/workflows/ci.yml` führt bei jedem Pull Request und bei jedem Push auf `main` die Tests und `ruff` aus (Issue #40). `.github/workflows/dashboard.yml` prüft bei Änderungen unter `dashboard/` zusätzlich Typen und Tests des Dashboards.

Lokal dieselben Befehle wie im Workflow. Zusätzlich sind der Secret-Scan und der Push-Schutz von GitHub im Repo aktiv (Stand 2026-12-01).

Fehlalarme des Secret-Scans stehen mit Begründung in `.gitleaksignore`. Dort darf nur stehen, was nachweislich kein Geheimnis ist (bisher: die Airtable-Base-ID in `dashboard/wrangler.jsonc`).

Die Prüfungen sehen nicht in n8n, Airtable oder LiveKit hinein und prüfen keine Geschäftslogik. Ein Fund im Secret-Scan heißt: Schlüssel sofort beim Anbieter rotieren (siehe oben), nicht nur die Zeile löschen – die Historie behält ihn.

## Schutz von `main`

Stand 2026-12-02, 15:15 CET, bei GitHub nachgelesen. Entscheidungen des Owners vom 2026-12-02 (Issue #100). Eingerichtet hat der Owner den Regelsatz „main schutz“ selbst (Settings → Rules → Rulesets).

| Regel | Einstellung |
| --- | --- |
| Änderungen an `main` | nur per Pull Request |
| Freigabe durch eine zweite Person | nicht nötig (0 Freigaben). Jeder mergt seinen PR selbst |
| Pflichtprüfungen | `Secret-Scan (gitleaks)`, `Abhängigkeiten (pip-audit, npm audit)`, `Code-Prüfung (ruff, Regelgruppe S)`, `Tests und ruff (agent, n8n-Code-Nodes)` |
| Zweig muss vor dem Merge auf dem Stand von `main` sein | nein |
| Force-Push und Löschen von `main` | gesperrt |
| Ausnahmen | keine. Auch der Owner kann die Regel nicht übergehen |
| Copilot-Prüfung | wird je PR einmal automatisch angefordert (nicht bei jedem Push, nicht bei Entwürfen); blockiert keinen Merge |
| Sichtbarkeit des Repos | öffentlich |

Was daraus folgt:

- **Rote Prüfung heißt: kein Merge, für niemanden.** Das gilt auch, wenn die Abhängigkeitsprüfung wegen einer neu veröffentlichten Lücke rot wird, ohne dass jemand etwas geändert hat. Dann kommt zuerst ein PR, der die Lücke behebt.
- **Namen der Prüfungen nicht nebenbei ändern.** Die Regel kennt die vier Prüfungen über ihren Namen (das Feld `name` der Jobs in `.github/workflows/security.yml` und `ci.yml`). Wer einen Namen ändert oder einen Job entfernt, blockiert damit jeden PR, auch den eigenen: GitHub wartet dann auf eine Prüfung, die nie läuft. Vorher mit dem Owner abstimmen; er passt den Regelsatz an.
- **Die Dashboard-Prüfung ist bewusst keine Pflicht.** Sie läuft nur bei Änderungen unter `dashboard/` und würde sonst jeden anderen PR blockieren.
- **Notausgang:** Der Owner kann den Regelsatz in den Einstellungen ändern oder abschalten. Niemand sonst.
- **Kein Mensch liest zwingend gegen.** Die Prüfungen finden kaputte Tests, Schlüssel im Code und bekannte Lücken, aber keine fachlichen Fehler. Die Freigaben aus AGENTS.md §4 („bestätige“ des Owners vor Deploy, Aktivieren, Schreiben in Produktions-Airtable) gelten unabhängig davon und werden von GitHub nicht durchgesetzt.
- **Öffentlich heißt: alles ist sofort lesbar.** Keine echten Leads, Telefonnummern, E-Mail-Adressen oder Schlüssel einchecken (AGENTS.md §7). Was einmal eingecheckt war, bleibt in der Historie.
- **Vor einem Wechsel auf „privat“ den Tarif prüfen.** Regelsätze wirken im Gratis-Tarif nur in öffentlichen Repos ([GitHub-Doku](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)). Privat ohne GitHub Pro oder Team würde diesen Schutz aufheben. Welchen Tarif das Konto hat, ist hier nicht geprüft.

## Personendaten

Transkripte und Leads liegen in Langfuse und Airtable, nie im Repo. Löschfristen und Zugriffe: offen, siehe `docs/PLAN.md`.

## Meldung

Sicherheitsprobleme direkt an den Owner (@dsactivi-2), nicht öffentlich als Issue mit Details.
