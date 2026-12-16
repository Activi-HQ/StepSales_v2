# ADR-0035: Transkripte dauerhaft in Cloudflare R2 ablegen und im Dashboard lesbar machen

- **Status:** Vorschlag. Entschieden sind nur die Punkte unter „Entschieden“. Frist, Leserkreis und Hinweis im Gespräch sind offen (Denis, #4). Leseseite, Agent und n8n-Workflow stehen als Quelltext im Repo; nichts davon ist deployt oder in n8n angelegt, es wird noch nichts abgelegt.
- **Datum:** 2026-12-16
- **Issue:** #483 (Ablage und Dashboard), #4 (Löschfrist und Zugriff), ergänzt [ADR-0008](0008-langfuse-tracing-mit-transkripten.md)

## Kontext

Der Wortlaut eines Gesprächs liegt heute an zwei Stellen: in Langfuse (ADR-0008) und 30 Tage in LiveKit (Agent Observability). In Airtable steht nur die Zusammenfassung. Das Dashboard `vc.activi.io` zeigt bisher mit Absicht keine Gesprächsinhalte.

Geprüft am 2026-12-16 (LiveKit-Doku, Seiten „Session observability“ und „LiveKit Cloud API“): Die LiveKit Cloud API liefert Transkripte je Sitzung, meldet sich aber als Person mit einem Sitzungs-Token an, nicht mit API-Key und -Secret des Projekts. Ein Worker kann sie deshalb nicht dauerhaft selbst abholen. Die Ablage muss beim Gesprächsende vom Agent ausgehen.

## Entschieden (Adel, Chat 2026-12-16)

1. **Ablage in Cloudflare R2**, Bucket mit EU-Jurisdiktion, privat.
2. **Lesen im bestehenden Dashboard `vc.activi.io`**, eigener Reiter „Gespräche“ mit der Gesprächshistorie; je Gespräch das Transkript. Kein eigener Worker und keine eigene Adresse: Cloudflare Access und `ALLOWED_EMAILS` gelten schon.

## Vorschlag (mit dem Bau zu bestätigen)

- **Format und Schlüssel:** [`docs/contracts/transkript-ablage.md`](../contracts/transkript-ablage.md). Eine JSON-Datei je Gespräch unter `transkripte/v1/<Call-ID>.json`.
- **Schreiben:** Der Agent schickt das Transkript am Gesprächsende, nach dem Auflegen, an n8n. Dort nimmt es ein **eigener Workflow** „StepSales – Transkript ablegen“ an und schreibt nach R2 (S3-Schnittstelle, eigene Credential nur für diesen Bucket). Kein Tool in „Agent-Tools“: Dort hängt jeder Aufruf an einem Lead (Inbound ohne Zuordnung hätte keinen), und ein Fehler beim Ablegen soll kein Verkaufs-Tool berühren. Der Agent bekommt kein neues Geheimnis, nur eine Adresse (`N8N_TRANSCRIPT_WEBHOOK_URL`); ohne sie ist das Ablegen aus. Ein Fehler beim Ablegen ändert das Anrufergebnis nicht.
- **Nur Testgespräche, doppelt gesichert:** Der Agent schickt nur Testgespräche (`STEPSALES_TRANSCRIPT_TEST_ONLY`), n8n legt nur ab, wenn `Anrufe.Testdaten` gesetzt ist. Beides bleibt, bis die Punkte unter „Offen“ entschieden sind.
- **Was nicht abgelegt wird:** Systemanweisungen, Argumente und Ergebnisse von Werkzeugen. Von einem Werkzeugaufruf bleibt der Name.
- **Ausführungsdaten in n8n:** Für diesen Workflow werden keine Ausführungen gespeichert, sonst läge der Wortlaut an einer vierten Stelle.
- **Lesen:** Der Worker liest über die R2-Bindung `TRANSCRIPTS` und schreibt nie. Der Schlüssel entsteht aus `Anrufe.Call-ID`, nie aus der Anfrage. Jedes Öffnen steht im Log des Workers (wer, welcher Anruf), ohne Inhalt.
- **Löschen:** Lifecycle-Regel am Bucket nach der Frist; einzelne Gespräche über den Löschfrist-Workflow (DNC, Löschersuchen).
- **Airtable:** kein Text in Airtable.

## Offen (Denis)

- Aufbewahrungsfrist für Transkripte (#4, #153, #466).
- Wer lesen darf. Heute liest jede Person aus `ALLOWED_EMAILS`.
- Hinweis im Gespräch, dass mitgeschrieben wird, und die Rechtsgrundlage dafür.

Bis dahin werden nur Gespräche von Testdaten-Leads abgelegt.

## Konsequenzen

- Das Dashboard zeigt erstmals Gesprächsinhalte. Die Aussage „keine Gesprächsinhalte“ gilt weiter für Übersicht, Kampagnen und die Historie eines Leads, nicht für den Reiter „Gespräche“.
- Eine dritte Stelle mit personenbezogenen Gesprächsdaten: Sie gehört in das Löschkonzept und in das Backup-Runbook.
- Der Deploy des Dashboards setzt voraus, dass der Bucket besteht (`docs/runbooks/dashboard.md`).

## Verworfene Alternativen

- **Dashboard holt die Transkripte selbst aus LiveKit:** scheitert an der Anmeldung der Cloud API (siehe Kontext) und an der Frist von 30 Tagen.
- **Transkript in Airtable:** Airtable ist die Arbeitsdatenbank mit vielen Lesenden und Automationen; lange Texte mit Gesprächsinhalt gehören dort nicht hin.
- **Eigene Adresse `stepsales.activi.io`:** zweiter Worker und zweite Access-Anwendung ohne fachlichen Vorteil.
