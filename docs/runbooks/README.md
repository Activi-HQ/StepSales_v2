# Runbooks

Betriebsanleitungen. Werden mit den jeweiligen Stufen angelegt:

| Runbook | Stufe | Inhalt |
| --- | --- | --- |
| [`kill-switch.md`](kill-switch.md) | 3 ✓ | Wählen sofort stoppen und wieder freigeben |
| [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md) | – | Kampagnen, Leitfäden, Lead-Regeln, Aktionen im Airtable-Interface pflegen (#220) |
| [`deploy.md`](deploy.md) | 4 ✓ (Web-Test) | Agent auf LiveKit Cloud deployen, prüfen, Rollback-Befehle |
| [`dashboard.md`](dashboard.md) | – ✓ (einmal ausgeführt, 2026-12-01) | Dashboard deployen, Cloudflare Access einrichten, Störungen, Rollback |
| [`airtable-api-verbrauch.md`](airtable-api-verbrauch.md) | 6 | Airtable-API-Aufrufe je Workflow-Lauf (aus dem Quelltext gezählt), Hochrechnung für 1, 3 und 5 Leitungen, Vorschläge, Ablesen des Monatsstands, Entscheidungsvorlage zum Speicher (#226) |
| [`rollback.md`](rollback.md) | 4 | Vorherige Agent-Version wiederherstellen |
| [`inbound.md`](inbound.md) | 4 | Inbound-Agent `stepsales-inbound` und Gemini-Deployment einrichten, testen, zurückrollen (#69) |
| [`stripe-test.md`](stripe-test.md) | 5 | Stripe-Zahlung im Testmodus einrichten und prüfen (#20) |
| [`n8n-abgleich.md`](n8n-abgleich.md) | 3 ✓ (einmal ausgeführt, 2026-12-10) | Stand in n8n nur lesend mit dem Quelltext vergleichen: Code-Nodes Zeichen für Zeichen, Nodes, Verbindungen, Einstellungen (#283) |
| [`incident.md`](incident.md) | 4 | Vorgehen bei Fehlanrufen, falschen Zahlungen, Datenpannen |

Jedes Runbook: Auslöser · Schritte · Kontrolle danach · Eskalation.
