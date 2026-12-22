# Runbook: Vorfall (Fehlanruf, falsche Zahlung, Datenpanne) (#19)

Ziel: Schaden stoppen, Betroffene richtig behandeln, Ursache beheben. Erst handeln, dann aufschreiben.

## 1. Sofort stoppen

| Vorfall | Sofortmaßnahme |
| --- | --- |
| Fehlanruf (falsche Nummer, Nicht-Testnummer, Beschwerde, „nicht mehr anrufen“ ignoriert) | [Kill-Switch](kill-switch.md): `Config.dial_enabled = false` |
| Agent sagt Falsches (Preis, Leistung, fehlende KI-Offenlegung) | Kill-Switch; bei Inbound Dispatch-Regel deaktivieren; ggf. [Rollback](rollback.md) |
| Falsche Zahlung (Betrag, falscher Kunde, doppelt) | `Config.payment_enabled = false`; in Stripe nichts löschen, nur ansehen |
| Datenpanne (Secret im Repo/Log, Daten an falsche Person) | Secret sofort rotieren (`SECURITY.md`, Schritte je Zugang in [`rotation.md`](rotation.md)); betroffenen Zugang sperren |

## 2. Lage erfassen (15 Minuten)

- Airtable **Fehler-Log**: Einträge zur Zeit des Vorfalls (Dashboard `https://vc.activi.io`).
- Airtable **Anrufe** / **Zahlungen** / **Leads**: betroffene Datensätze, Call-ID, Lead-ID.
- `lk agent logs` (Inbound: `--config livekit.inbound.toml`), n8n-Ausführungen, Langfuse-Trace.
- Nur IDs notieren, keine Gesprächsinhalte oder Kontaktdaten in Issues schreiben.

## 3. Betroffene

- **„Nicht mehr anrufen“ nicht beachtet:** Lead auf `DNC` = an, `Wählbar` = aus; Denis entscheidet, ob eine Entschuldigung rausgeht.
- **Falsche Zahlung:** Denis entscheidet über Rückerstattung (Storno und Erstattung von Hand in Stripe, [`pilot-ablaeufe.md`](pilot-ablaeufe.md), #73). Nie per Agent oder Workflow erstatten.
- **Datenpanne mit Personenbezug:** Denis sofort informieren. Meldepflicht nach DSGVO Art. 33 binnen 72 Stunden prüft der Owner, nicht Claude.

## 4. Beheben

- Issue anlegen (`type:bug`, ggf. `security`), Ursache und Zeitachse mit IDs.
- Fix per PR mit Test, der den Fall abdeckt; Deploy nach [deploy.md](deploy.md).
- Kill-Switch / `payment_enabled` / Dispatch-Regel erst nach Test und Freigabe wieder einschalten.

## 5. Nachbereitung

- Im Issue: was ist passiert, warum, was verhindert es künftig.
- Wenn eine Regel fehlte: AGENTS.md, ADR oder Runbook im selben PR ergänzen.
