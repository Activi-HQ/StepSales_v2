# Runbook: Dashboard „Kommandozentrale“ (Stufe 1)

- **Stand:** 2026-12-01. Das Dashboard ist gebaut, aber **nicht deployt**. Dieses Runbook wurde noch nie gegen ein echtes Cloudflare-Konto ausgeführt; beim ersten Deploy jeden Schritt gegenprüfen und Abweichungen hier nachtragen.
- **Freigabe:** Deploy nur nach „bestätige“ des Owners (AGENTS.md §4).
- **Code und Hintergründe:** [`dashboard/README.md`](../../dashboard/README.md), [ADR-0019](../adr/0019-monitoring-dashboard-und-alerts.md).

## Auslöser

- Erster Deploy nach Freigabe.
- Neue Version des Dashboards (PR auf `main` gemergt).
- Zugang ändern (Person dazu oder weg).
- Störung: Dashboard zeigt einen roten Hinweis oder ist nicht erreichbar.

## Vorher klären (Owner)

| Was | Warum |
| --- | --- |
| Cloudflare-Konto, in dem der Worker läuft | Der Worker heißt `stepsales-dashboard` (`dashboard/wrangler.jsonc`). |
| Adresse: `workers.dev` oder eigene Domain | Bestimmt, wie Access eingerichtet wird (Schritt 3). Im Repo ist keine Domain festgelegt. |
| E-Mail-Adressen von Denis und Adel | Für die Access-Regel und für `ALLOWED_EMAILS`. Nicht ins Repo schreiben. |

## Erster Deploy

### 1. Airtable-Token anlegen (Owner)

Im Airtable Builder Hub einen Personal Access Token anlegen:

- Scope: nur `data.records:read`
- Zugriff: nur die Base „StepSales“
- Name z. B. „StepSales Dashboard (nur lesen)“

Nicht den Token von n8n wiederverwenden: Der darf schreiben.

### 2. Worker deployen

```
cd dashboard
npm ci --ignore-scripts
npm run check
npx wrangler deploy
```

Direkt nach diesem Schritt ist der Worker erreichbar, antwortet aber auf alles mit **503**, weil die Zugangsprüfung noch nicht eingerichtet ist. Das ist gewollt.

### 3. Cloudflare Access einrichten

Einmalig: Zero Trust → Integrations → Identity providers → „One-time PIN“ hinzufügen ([Doku](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)).

Dann je nach Adresse ([Doku](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)):

- **`workers.dev`:** Workers & Pages → `stepsales-dashboard` → Tab „Access“ → „Protect this Worker behind Access“ → „All traffic“ → Regel anlegen, die nur die zwei E-Mail-Adressen zulässt.
- **Eigene Domain:** Zero Trust → Access → Applications → Self-hosted-Anwendung mit dem Hostnamen, Regel wie oben.

Danach in der Access-Anwendung unter „Additional settings“ den **Application Audience (AUD) Tag** kopieren. Die Team-Domain hat die Form `https://<team-name>.cloudflareaccess.com`.

### 4. Secrets setzen

Jeder Befehl fragt den Wert ab; nichts davon in die Shell-Historie oder ins Repo schreiben.

```
npx wrangler secret put TEAM_DOMAIN
npx wrangler secret put POLICY_AUD
npx wrangler secret put ALLOWED_EMAILS     # kommagetrennt
npx wrangler secret put AIRTABLE_TOKEN
```

### 5. Kontrolle danach

| Prüfung | Erwartet |
| --- | --- |
| Adresse in einem privaten Browserfenster öffnen | Access-Anmeldeseite, nicht das Dashboard |
| Mit zugelassener Adresse anmelden | Dashboard mit Datenstand und der eigenen Adresse oben rechts |
| Mit nicht zugelassener Adresse versuchen | kein Code kommt an, kein Zugang |
| `curl -i https://<adresse>/api/summary` ohne Anmeldung | Weiterleitung zu Access oder 403, nie Daten |
| Zahlen stichprobenartig mit Airtable vergleichen | Leitungen, offene Fehler, Prüfliste stimmen |
| Workers-Logs: `airtable_refresh` | `ok: true`, im Testbetrieb 7 Anfragen |

Bleibt es nach der Anmeldung bei „Kein Zugriff“: in den Workers-Logs den Eintrag `access_denied` ansehen. `ERR_JWT_CLAIM_VALIDATION_FAILED` heißt falscher AUD-Tag oder falsche Team-Domain, `email_not_allowed` heißt die Adresse fehlt in `ALLOWED_EMAILS`.

## Neue Version

```
cd dashboard && npm ci --ignore-scripts && npm run check && npx wrangler deploy
```

Secrets bleiben erhalten. Kontrolle wie oben, mindestens Anmeldung und Datenstand.

## Zugang ändern

Immer an **beiden** Stellen: Access-Regel und `ALLOWED_EMAILS` (`npx wrangler secret put ALLOWED_EMAILS`). Eine Person entfernen heißt zusätzlich: in Zero Trust ihre aktive Sitzung widerrufen.

## Störungen

| Anzeige | Bedeutung | Vorgehen |
| --- | --- | --- |
| „Airtable-Ratenlimit erreicht (429)“ | Die Base ist 30 Sekunden gesperrt, auch für Dispatcher und Agent-Tools | Nicht neu laden. Prüfen, wer gerade viele Anfragen stellt (n8n-Ausführungen). Tritt es wiederholt auf: Dashboard-Fenster schließen und im Issue melden. |
| „Airtable lehnt den Zugriff ab (401/403)“ | Token abgelaufen, widerrufen oder ohne Zugriff auf die Base | Neuen Token anlegen (Schritt 1), `wrangler secret put AIRTABLE_TOKEN` |
| „Abfragegrenze erreicht“ | Eine Tabelle ist größer als die Seitengrenze | Zahlen sind Untergrenzen. Issue anlegen, Abfrage umbauen (README, „Schutz der Airtable-Base“) |
| 503 „Zugangsprüfung ist nicht eingerichtet“ | Ein Secret fehlt oder `TEAM_DOMAIN` hat die falsche Form | Schritt 4 |
| Zahlen passen nicht zu dem, was gewählt wird | Dispatcher-Regeln wurden geändert, `summary.ts` nicht | Issue anlegen, beide angleichen |

## Rollback

```
npx wrangler rollback            # vorherige Version wieder aktiv
```

Das Dashboard schreibt nirgends. Ein Ausfall oder Rollback hat keine Wirkung auf Anrufe, n8n oder Airtable. Ganz abschalten: Worker im Cloudflare-Dashboard deaktivieren und den Airtable-Token widerrufen.

## Eskalation

Verdacht, dass jemand Unbefugtes Zugriff hatte: Airtable-Token sofort widerrufen, Access-Sitzungen widerrufen, im Issue vermerken (`SECURITY.md`).
