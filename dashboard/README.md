# Dashboard „Kommandozentrale“, Stufe 1

Gemeinsame Sicht für Denis und Adel auf den Betrieb. Stufe 1 liest **nur Airtable** und ändert nichts ([ADR-0019](../docs/adr/0019-monitoring-dashboard-und-alerts.md), Issue #63). Live-Daten aus LiveKit, n8n und Stripe kommen mit Stufe 2 (#67).

- **Stand:** 2026-12-01, 23:00 CET. Läuft auf `https://vc.activi.io` hinter Cloudflare Access (erster Deploy 2026-12-01, 22:51 CET). Betrieb, Zugang und Prüfergebnisse in [`docs/runbooks/dashboard.md`](../docs/runbooks/dashboard.md).
- **Laufzeit:** Cloudflare Worker mit statischen Dateien. Der Worker läuft vor jeder Datei (`run_worker_first`).
- **Zugang:** Cloudflare Access (Einmal-Code per E-Mail) davor; der Worker prüft das Access-Token zusätzlich selbst und lässt nur Adressen aus `ALLOWED_EMAILS` durch.

## Was es zeigt

| Bereich | Inhalt | Quelle in Airtable |
| --- | --- | --- |
| Wählbetrieb laut Config | Kill-Switch, Anrufzeit, Sperrtag, Testbetrieb mit Gründen | `Config`, `Pakete` |
| Leitungen | eingestellt, belegt, frei | `Config.max_parallel_calls`, `Leads.Reserviert bis` |
| Anrufe | heute und letzte 7 Tage, Ergebnisse, Quote „abgehoben“, Quote „fehlgeschlagen“, Anrufe ohne Ergebnis | `Anrufe` |
| Warteliste | jetzt wählbar, später geplant, Rückrufe fällig, überfällig, geplant, Rückruf bei gesperrtem Lead, Zweittermine | `Leads` |
| Prüfliste | gesperrte Leads mit Fehlernotiz, mit Link zum Datensatz | `Leads` |
| Angebote, Zahlungen, nach der Zahlung | Anzahl je Status, offene Summen, Fristen, Abweichungen | `Angebote`, `Zahlungen`, `Leads.Status` |
| Leads nach Status | Verteilung | `Leads` |
| Fehler-Log | offene Einträge | `Fehler-Log` |

Der Filter „Alle / Echtdaten / Testdaten“ gilt für alles außer den Leitungen; die sind eine gemeinsame Ressource.

## Was es nicht zeigt

- Ob die n8n-Workflows aktiv sind, und was in LiveKit gerade läuft. Die Kachel heißt deshalb „Wählbetrieb laut Config“.
- Stripe direkt. Zahlungen erscheinen so, wie sie in Airtable stehen.
- Telefonnummern, E-Mail-Adressen, Gesprächsinhalte. Der Worker liest `Telefon` nur, um „Nummer vorhanden“ zu bestimmen, und verwirft den Wert.
- Zweittermine aus der Tabelle `Termine` (nur die Zahl der Leads im Status `second_call_scheduled`).

Die Leitungszahl ist hier sichtbar, aber nicht einstellbar: Stufe 1 hat nur Leserechte. Geändert wird `max_parallel_calls` in Airtable.

## Regeln, die der Auswertung zugrunde liegen

„Jetzt wählbar“ und „Wählbetrieb“ spiegeln den Dispatcher (`n8n/workflows/src/dispatcher.ts`, Nodes „Gate“ und „Select calls“) und `airtable/schema.md`, Regeln 2, 3 und 10. **Ändert sich der Dispatcher, muss `src/summary.ts` mitgezogen werden**, sonst zeigt das Dashboard andere Zahlen, als gewählt wird.

Annahmen von Claude, nicht vom Owner entschieden:

| Annahme | Wert | Wo |
| --- | --- | --- |
| „Abgehoben“ = ein Mensch hat angenommen (alles außer `voicemail`, `no_answer`, `failed`) | – | `summary.ts`, `ANSWERED` |
| Quoten beziehen sich auf Anrufe mit Ergebnis | – | `callStats` |
| Rückruf gilt als überfällig nach | 60 Minuten | `CALLBACK_OVERDUE_MINUTES` |
| Angebot „läuft bald ab“ | Frist endet in höchstens 2 Tagen | `OFFER_EXPIRING_DAYS` |
| Anruf ohne Ergebnis gilt als hängen geblieben nach | `max_call_seconds` + 5 Minuten | `STUCK_GRACE_SECONDS` |

## Schutz der Airtable-Base

Airtable erlaubt [5 Anfragen pro Sekunde je Base](https://airtable.com/developers/web/api/rate-limits), über alle Tokens zusammen. Bei Überschreitung sperrt Airtable die Base 30 Sekunden, auch für den Dispatcher und die Agent-Tools während eines laufenden Gesprächs. Deshalb:

- alle Anfragen nacheinander, mindestens 350 ms Abstand (höchstens 3 pro Sekunde),
- Ergebnis 60 Sekunden zwischengespeichert, je Worker-Instanz,
- kein automatischer Wiederholversuch; nach einem 429 fragt das Dashboard 35 Sekunden nicht,
- Seitengrenzen je Tabelle (`MAX_PAGES` in `src/airtable.ts`, z. B. 2 000 Leads). Wird eine erreicht, zeigt das Dashboard „Abfragegrenze erreicht“ und die Zahlen sind Untergrenzen.

Im Testbetrieb sind das sieben Anfragen je Abruf. Mit vielen tausend Leads reicht dieser Ansatz nicht mehr; das ist vor dem Hochsetzen der Leitungen zu messen (Risiko in ADR-0019).

Fällt Airtable aus, zeigt das Dashboard einen roten Hinweis. Gibt es ältere Daten, bleiben sie mit ihrem Zeitstempel stehen; gibt es keine, bleibt die Seite leer. Es erscheinen nie Nullen anstelle fehlender Daten.

## Aufbau

```
src/index.ts      Einstieg: Zugangsprüfung, /api/summary, Sicherheits-Header, Zwischenspeicher
src/access.ts     Prüfung des Access-Tokens (jose), Adressliste, fail-closed
src/airtable.ts   Lesender Airtable-Zugriff, Tabellen-IDs, Feldnamen, Seitengrenzen
src/summary.ts    Auswertung als reine Funktionen
public/           Oberfläche ohne Framework und ohne Build-Schritt
test/             Tests mit fiktiven Daten (node --test)
dev/              Lokaler Airtable-Ersatz mit fiktiven Daten
```

## Befehle (im Ordner `dashboard/`, Node ≥ 22.18, geprüft mit 22.23)

| Zweck | Befehl |
| --- | --- |
| Setup | `npm ci --ignore-scripts` |
| Tests | `npm test` |
| Typen erzeugen und prüfen | `npm run typecheck` |
| Beides | `npm run check` |
| Build ohne Deploy | `npx wrangler deploy --dry-run` |

Lokal ansehen, ohne echte Daten und ohne Anmeldung:

```
cp .dev.vars.example .dev.vars
npm run mock        # Terminal 1: Airtable-Ersatz mit fiktiven Daten
npm run dev         # Terminal 2: http://localhost:8787
```

`.dev.vars` ist git-ignoriert und wird nie deployt. `DEV_NO_AUTH=true` wirkt nur auf `localhost`.

## Einstellungen

| Name | Art | Bedeutung |
| --- | --- | --- |
| `AIRTABLE_TOKEN` | Secret | Personal Access Token, nur Scope `data.records:read`, nur Base „StepSales“ |
| `TEAM_DOMAIN` | Secret | `https://<team>.cloudflareaccess.com` |
| `POLICY_AUD` | Secret | AUD-Tag der Access-Anwendung |
| `ALLOWED_EMAILS` | Secret | Kommagetrennte Adressen, die zugreifen dürfen |
| `AIRTABLE_BASE_ID`, `AIRTABLE_API_URL`, `CACHE_TTL_SECONDS` | Variable in `wrangler.jsonc` | keine Geheimnisse |
| `DEV_NO_AUTH` | Variable, immer `false` | nur `.dev.vars` setzt sie lokal auf `true` |

Fehlt `TEAM_DOMAIN`, `POLICY_AUD` oder `ALLOWED_EMAILS`, antwortet der Worker auf alles mit 503 und liefert auch keine Oberfläche aus.

## Bekannte Grenzen

- Der Zwischenspeicher gilt je Worker-Instanz. Bei mehreren Instanzen kann es mehr als einen Abruf pro Minute geben. Mit zwei Nutzern unkritisch.
- Die Tests laufen in Node, nicht in der Workers-Laufzeit. Zusätzlich wurde der Worker lokal mit `wrangler dev` und nach dem ersten Deploy auf `vc.activi.io` geprüft (Runbook).
- Die Oberfläche hat keinen automatischen Browser-Test; sie wurde von Hand angesehen.
- `package.json` legt `ws` per `overrides` auf 8.23.0 fest: Wrangler bringt über miniflare 8.21.0 mit, dafür meldet `npm audit` eine Lücke (GHSA-37g9-w4hg-h9qr). Betrifft nur die lokale Entwicklung. Kann entfallen, sobald Wrangler eine behobene Version mitbringt.
