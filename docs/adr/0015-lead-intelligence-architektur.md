# ADR-0015: Lead-Intelligence – Akquise-Architektur und Strategie-Routing

- **Status:** Akzeptiert (Freigabe im Chat 2026-11-30; schriftliche Bestätigung durch Denis im Issue offen)
- **Datum:** 2026-11-30
- **Issue:** #36 (Folge-Issue anzulegen)
- **Details:** [`docs/lead-intelligence/`](../lead-intelligence/)

## Kontext

Der Lead-Pilot (ADR-0014) besteht aus zwei n8n-Workflows außerhalb des Repos und einer flachen Tabelle `Leads` (eine Quelle, eine Anzeige je Firma). Es fehlen Datenvertrag, Herkunftsnachweis, Signale, Eligibility-Prüfung und quellenabhängige Gesprächsstrategien.

## Entscheidung

1. **Orchestrierung in n8n**, Logik als reine, versionierte und getestete Funktionen in Code-Nodes (`n8n/workflows/src/lib/`). Kein neuer Dienst.
2. **MCP nur zur Entwicklungszeit** (Apify-Discovery, Playwright, Firecrawl). In Produktion direkte REST-Aufrufe (Apify per HTTP Request).
3. **Quellen (D2):** stellenanzeigen.de, StepStone, **neu Indeed** – je ein Adapter mit gleichem Ausgabeformat. LinkedIn ausgeschlossen. Owner trägt das AGB-Risiko der Portale.
4. **Nur deutschsprachige Anzeigen (D6)**; Filter im Adapter und erneut im Eligibility-Gate.
5. **Neue Airtable-Tabellen (D3):** Companies, Postings, Source runs. `Leads` bleibt die anrufbare Einheit, verlinkt auf Company.
6. **Signale und Score (D4)** wie im Datenvertrag vorgeschlagen (14/30 Tage, Gewichte §5); Score priorisiert nur.
7. **Eligibility** ist ein eigenes Pflicht-Gate mit gespeicherten Gründen und Rechtsgrundlage; bei Fehlern nie anrufbar.
8. **Strategie-Routing** deterministisch nach Quelle/Signalen, Fallback `default_v1`; Strategie und Prompt-Version werden je Anruf gespeichert. Anzeigendaten gehen nur bereinigt und als markierter Datenblock in den Prompt.

## Konsequenzen

- Bestehende Bausteine (Dispatcher, Tools-Webhook, DNC, Prompt-Split) bleiben unverändert nutzbar; Dispatch-Metadaten werden rückwärtskompatibel erweitert.
- Mehr Airtable-Tabellen → API-Kontingent beobachten.
- Indeed-Actor ist ein Community-Actor: Ausfallrisiko, Adapter isoliert.
- **Offen (D5):** Löschfrist nicht konvertierter Leads (Vorschlag 6 Monate) und Art.-14-Information – Voraussetzung für echten Betrieb, nicht für die Umsetzung.

## Verworfene Alternativen

- Eigener Python-Dienst: zusätzliches Hosting und Secrets ohne Nutzen im Pilot.
- MCP-Server im Produktionspfad: LLM im Batch, Kosten, Prompt-Injection-Risiko.
- Bright Data, offizielle Indeed-/StepStone-APIs (nur zum Veröffentlichen), LinkedIn.
