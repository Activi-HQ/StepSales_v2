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

## Vorschlag (Claude, noch nicht bestätigt)

- Schlüssel nur serverseitig; Art des Logins noch offen.
- Die Leitungszahl bleibt ein Wert in `Config` (`max_parallel_calls`) mit harter Obergrenze; hochgesetzt wird erst bei stabil niedriger Fehlerquote.
- Ein gemeinsamer n8n-Baustein „Alert“ schreibt ins Fehler-Log und sendet E-Mail und Telegram.
- Die tägliche Prüfung läuft als geplante Claude-Aufgabe, nur lesend, gegen die GitHub-Issues, den Code auf `main` und die in n8n und Airtable gespeicherten Stände.

Ein neuer Top-Level-Ordner für das Dashboard braucht nach AGENTS.md §3 dieses ADR oder eine Freigabe im Issue.

## Konsequenzen

- Stufe 1 liefert schnell eine brauchbare Sicht, ohne vier Schnittstellen zu pflegen; sie zeigt aber nur, was in Airtable ankommt.
- Fällt eine Quelle aus, muss das Dashboard das als Ausfall zeigen, nicht als „alles in Ordnung“.
- Bei 10 bis 20 Leitungen können der 2-Minuten-Takt des Dispatchers und die Zahl der Airtable-Zugriffe je Anruf zum Engpass werden. Das ist eine Einschätzung, keine Messung; vor dem Hochsetzen messen.
- Der Telegram-Bot und sein Token kommen vom Owner (#71); das Token liegt nur in n8n-Credentials.

## Verworfene Alternativen

- **Gleich alle Systeme direkt anbinden:** mehr Pflegeaufwand, späteres erstes Ergebnis.
- **Nur Airtable-Interfaces:** kein Live-Zustand von LiveKit und n8n, keine Alerts.
