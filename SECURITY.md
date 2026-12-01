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

`.github/workflows/dashboard.yml` prüft bei Änderungen unter `dashboard/` zusätzlich Typen und Tests des Dashboards.

Lokal dieselben Befehle wie im Workflow. Zusätzlich sind der Secret-Scan und der Push-Schutz von GitHub im Repo aktiv (Stand 2026-12-01).

Fehlalarme des Secret-Scans stehen mit Begründung in `.gitleaksignore`. Dort darf nur stehen, was nachweislich kein Geheimnis ist (bisher: die Airtable-Base-ID in `dashboard/wrangler.jsonc`).

Die Prüfungen sehen nicht in n8n, Airtable oder LiveKit hinein und prüfen keine Geschäftslogik. Ein Fund im Secret-Scan heißt: Schlüssel sofort beim Anbieter rotieren (siehe oben), nicht nur die Zeile löschen – die Historie behält ihn.

## Personendaten

Transkripte und Leads liegen in Langfuse und Airtable, nie im Repo. Löschfristen und Zugriffe: offen, siehe `docs/PLAN.md`.

## Meldung

Sicherheitsprobleme direkt an den Owner (@dsactivi-2), nicht öffentlich als Issue mit Details.
