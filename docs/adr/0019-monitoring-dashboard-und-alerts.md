# ADR-0019: Monitoring-Dashboard, Alerts und tägliche Prüfung

- **Status:** Akzeptiert für die Punkte unter „Entschieden“, darunter seit 2026-12-01, 21:59 CET der Aufbau des Dashboards in zwei Stufen (Owner im Chat). Die Punkte unter „Vorschlag“ sind weiter offen.
- **Datum:** 2026-12-01
- **Issue:** #63 (Dashboard Stufe 1), #64 (Alerts), #67 (Dashboard Stufe 2), #61 (Fehler-Log), #71 (Telegram-Bot)

## Kontext

Der Betrieb verteilt sich auf LiveKit Cloud, n8n, Airtable und künftig Stripe. Fehler meldet heute nur „StepSales – Fehler-Stopp“ per Alarm-Mail. Es gibt keine gemeinsame Sicht auf Leitungen, Anrufe, Ergebnisse, Zahlungen und Fehler.

## Entschieden (Owner)

1. Denis und Adel bekommen ein **live deploytes Dashboard** als gemeinsame Sicht auf alle Systeme: was läuft, Kennzahlen, Fehler, Logs.
2. **Alerts** gehen per **E-Mail und Telegram**.
3. Die **Zahl paralleler Leitungen** ist dort sichtbar und einstellbar: im Test 1 bis 3, später höher.
4. Eine **tägliche Prüfung** stellt fest, was erledigt ist, was offen ist und ob Erledigtes richtig erledigt wurde.
5. Das Dashboard wird in **zwei Stufen** gebaut (bestätigt 2026-12-01, 21:59 CET):
   - **Stufe 1 (#63):** kleine Web-App auf Cloudflare, die nur Airtable liest. Dort liegen Leads, Anrufe, Angebote, Zahlungen und Config bereits; dazu die Tabelle „Fehler-Log“ (#61). Zugang nur mit Login für Denis und Adel.
   - **Stufe 2 (#67):** Live-Daten direkt aus LiveKit, n8n und Stripe.

   Freigegeben ist damit die Bauweise. Online gestellt wird erst nach einem eigenen „bestätige“ (AGENTS.md §4).
6. **Login über Cloudflare Access** mit Einmal-Code per E-Mail, nur für die Adressen von Denis und Adel (bestätigt 2026-12-01, 22:05 CET, zusammen mit der Baufreigabe für Stufe 1).

## Vorschlag (Claude, noch nicht bestätigt)

- Die Leitungszahl bleibt ein Wert in `Config` (`max_parallel_calls`) mit harter Obergrenze; hochgesetzt wird erst bei stabil niedriger Fehlerquote. Die Obergrenze ist im Quelltext umgesetzt: [ADR-0020](0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md).
- Ein gemeinsamer n8n-Baustein „Alert“ schreibt ins Fehler-Log und sendet E-Mail und Telegram.
- Die tägliche Prüfung läuft als geplante Claude-Aufgabe, nur lesend, gegen die GitHub-Issues, den Code auf `main` und die in n8n und Airtable gespeicherten Stände.

Ein neuer Top-Level-Ordner für das Dashboard braucht nach AGENTS.md §3 dieses ADR oder eine Freigabe im Issue. Mit Entscheidung 5 ist das der Ordner `dashboard/`.

## Umsetzung Stufe 1 (Claude, 2026-12-01, Issue #63)

Gebaut, geprüft und seit 2026-12-01, 22:51 CET auf `https://vc.activi.io` ausgeliefert (Adresse und Deploy-Freigabe: Owner im Chat, 22:38 CET). Einzelheiten in [`dashboard/README.md`](../../dashboard/README.md), Betrieb in [`docs/runbooks/dashboard.md`](../runbooks/dashboard.md).

- **Cloudflare Worker mit statischen Dateien**, ohne Framework und ohne Build-Schritt. Der Worker läuft vor jeder Datei.
- **Doppelte Zugangsprüfung:** Access meldet an; der Worker prüft das Access-Token selbst (Aussteller, Anwendung, Signatur) und zusätzlich eine eigene Adressliste. Fehlt die Einrichtung, bleibt alles gesperrt. Grund: Ein Fehler in der Access-Regel allein darf das Dashboard nicht öffnen. `ctx.access` steht bei Workern mit statischen Dateien nicht zur Verfügung ([Cloudflare-Doku](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)), deshalb die Prüfung des Headers nach der [Doku „Validate JWTs“](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/).
- **Nur Leserechte:** eigener Airtable-Token mit Scope `data.records:read`. Die Leitungszahl ist deshalb in Stufe 1 sichtbar, aber nicht einstellbar; geändert wird sie in Airtable. Entscheidung 3 („einstellbar“) ist damit nur über Airtable erfüllt, nicht im Dashboard selbst.
- **Keine Kontaktdaten im Browser:** Die Antwort enthält Firmenname, Status und Fehlernotiz, aber keine Telefonnummern und E-Mail-Adressen.
- **Schonung der Base:** Airtable erlaubt 5 Anfragen pro Sekunde je Base und sperrt bei Überschreitung 30 Sekunden ([Doku](https://airtable.com/developers/web/api/rate-limits)). Das träfe auch Dispatcher und Agent-Tools. Das Dashboard fragt deshalb nacheinander mit Abstand, speichert 60 Sekunden zwischen und wiederholt nach einem Fehler nicht sofort.
- **Dieselben Regeln wie der Dispatcher:** „Jetzt wählbar“ und „Wählbetrieb“ sind in `dashboard/src/summary.ts` nachgebaut. Das ist doppelte Logik und muss bei Änderungen am Dispatcher mitgezogen werden (AGENTS.md §6).

## Umsetzung Alerts (Claude, 2026-12-02, Issue #64)

Nur Quelltext, nicht in n8n: Workflow „StepSales – Alert“ (`n8n/workflows/src/alert.ts`). Statt jeden Workflow einzeln an einen Alert-Baustein anzuschließen, **sammelt** er alle 10 Minuten selbst:

- Fehler-Log-Einträge `error`/`critical` ohne „Alert gesendet“ und nicht erledigt (schreiben schon: überfällige Rückrufe, Stripe-Webhook, täglicher Zahlungsabgleich)
- Kill-Switch vom Fehler-Stopp ausgelöst (`Config.dial_enabled` mit „AUTO-STOP“) – deckt Dispatch-Fehler ab
- Gmail-Fehler aus „Mail senden“ (Follow-ups `failed` mit `mail_failed`)
- Anrufe ohne Ergebnis (vom Ergebnisabgleich auf `failed` gesetzt)

Fehlende Einträge schreibt er ins Fehler-Log (Upsert über `Kurztext`), dann geht **eine** Nachricht per E-Mail und Telegram raus. „Alert gesendet“ wird erst nach erfolgreichem Versand über mindestens einen Kanal gesetzt; sonst versucht es der nächste Lauf. Vorteil: bestehende Workflows bleiben unverändert, neue Fehlerquellen brauchen nur einen Fehler-Log-Eintrag.

Täglicher Bericht, zweigeteilt (2026-12-03):

- **Issue- und PR-Stand:** die tägliche Prüfung als geplante Claude-Aufgabe (läuft seit 2026-12-02, liest GitHub, siehe ADR-0022).
- **Kennzahlen des Vortags:** n8n-Workflow „StepSales – Tagesbericht“ (`n8n/workflows/src/tagesbericht.ts`), Mo–Fr 07:30, liest Airtable und schickt Anrufe, Ergebnisse, Ø Gesprächsdauer, Angebote, Zahlungen und Fehler per Telegram und E-Mail. Grund für die Teilung: die geplante Aufgabe hat keinen Zugang zu Airtable, n8n keinen zu GitHub.

Telegram-Bot und Gruppe stehen seit 2026-12-02 (#71).

## Umsetzung Wächter (Claude, 2026-12-22, Issue #696)

Auftrag Denis (Sprachchat, 2026-12-22, 20:36 Uhr). Nur Quelltext, nicht deployt. „Alert“ hängt an n8n und Airtable und kann deren Ausfall nicht melden. Der Dashboard-Worker prüft deshalb im Zeitplan (alle 5 Minuten) von außen und meldet Ausfälle direkt an Telegram; abgestürzte Workflows schreibt er ins Fehler-Log. Das Bot-Token liegt damit an zwei Stellen, in n8n und als Worker-Secret. Verworfen: ein externer Überwachungsdienst (neuer Anbieter, neue Kosten) und ein Error-Workflow an jedem n8n-Workflow (fällt mit n8n aus; „Fehler-Stopp“ würde außerdem das Wählen stoppen).

## Konsequenzen

- Stufe 1 liefert schnell eine brauchbare Sicht, ohne vier Schnittstellen zu pflegen; sie zeigt aber nur, was in Airtable ankommt.
- Fällt eine Quelle aus, muss das Dashboard das als Ausfall zeigen, nicht als „alles in Ordnung“.
- Bei 10 bis 20 Leitungen können der 2-Minuten-Takt des Dispatchers und die Zahl der Airtable-Zugriffe je Anruf zum Engpass werden. Das ist eine Einschätzung, keine Messung; vor dem Hochsetzen messen.
- Der Telegram-Bot und sein Token kommen vom Owner (#71); das Token liegt nur in n8n-Credentials.
- Das Dashboard liest ganze Tabellen bis zu einer Seitengrenze (2 000 Leads). Darüber meldet es „Abfragegrenze erreicht“; für große Bestände muss die Abfrage umgebaut werden.
- Das Dashboard verbraucht einen Teil des Airtable-Limits der Base. Im Test sind das 7 Anfragen je Minute bei geöffnetem Fenster.

## Verworfene Alternativen

- **Gleich alle Systeme direkt anbinden:** mehr Pflegeaufwand, späteres erstes Ergebnis.
- **Nur Airtable-Interfaces:** kein Live-Zustand von LiveKit und n8n, keine Alerts.
