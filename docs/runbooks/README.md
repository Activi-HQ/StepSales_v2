# Runbooks

Betriebsanleitungen. Werden mit den jeweiligen Stufen angelegt:

| Runbook | Stufe | Inhalt |
| --- | --- | --- |
| [`kill-switch.md`](kill-switch.md) | 3 ✓ | Wählen sofort stoppen und wieder freigeben |
| [`deploy.md`](deploy.md) | 4 ✓ (Web-Test) | Agent auf LiveKit Cloud deployen, prüfen, Rollback-Befehle |
| [`dashboard.md`](dashboard.md) | – ✓ (einmal ausgeführt, 2026-12-01) | Dashboard deployen, Cloudflare Access einrichten, Störungen, Rollback |
| `rollback.md` | 4 | Vorherige Agent-Version wiederherstellen |
| `incident.md` | 4 | Vorgehen bei Fehlanrufen, falschen Zahlungen, Datenpannen |

Jedes Runbook: Auslöser · Schritte · Kontrolle danach · Eskalation.
