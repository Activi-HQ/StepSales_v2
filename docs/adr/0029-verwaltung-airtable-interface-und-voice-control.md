# ADR-0029: Verwaltung über Airtable-Interface, Steuerung über Voice Control

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis, Chat 2026-12-09). Die Technik unter „Vorschlag“ ist nicht entschieden. Ergänzt ADR-0019.
- **Datum:** 2026-12-09
- **Issue:** #207 (Epic), #208 (dieses ADR), Umsetzung in #217, #220 bis #223, #233

## Kontext

Das Dashboard „Kommandozentrale“ läuft auf `vc.activi.io` (ADR-0019). Es liest Airtable mit einem Token, der nur Leserechte hat, und zeigt den Live-Zustand von LiveKit, n8n, Apify und Stripe. Schalten kann es nichts. Einstellungen werden heute in Airtable, in n8n oder im Code geändert; Scraping startet nur von Hand in n8n.

Denis will Kampagnen, Zeiträume, Lead-Regeln, Scraping und Alerts per Klick verwalten und überwachen, möglichst automatisiert, über ein mehrseitiges Online-Dashboard (Chat 2026-12-09, 16:51 Uhr).

## Entschieden (Owner, Chat 2026-12-09)

1. **Inhalte** (Kampagnen, Leitfäden, Lead-Regeln, Aktionen, Leads) werden über ein **Airtable-Interface** gepflegt (17:23 Uhr).
2. **Steuerung über alle Systeme** läuft über „Voice Control“, nicht über Airtable, weil sich die anderen Systeme dort schwer einbinden lassen (17:23 Uhr).
3. Claude liest „Voice Control“ als das Dashboard `vc.activi.io` und hat die Aufteilung so vorgeschlagen (17:23 Uhr). Denis hat mit „Okay, gut, dann setz es bitte um“ geantwortet (17:38 Uhr). **Sollte mit „Voice Control“ etwas anderes gemeint sein, gilt dieses ADR nicht.**

## Vorschlag (Claude, mit dem Bau zu bestätigen)

### Aufteilung

| Wo | Was |
| --- | --- |
| Airtable-Interface | Kampagnen anlegen, pausieren, beenden; Zeiträume; Leitfäden; Lead-Regeln; Aktionen; Leads ansehen und freigeben |
| Voice Control | Wählbetrieb an und aus, Leitungszahl, Kampagne pausieren, Scraping starten, stoppen und begrenzen; Zustand von LiveKit, n8n, Apify, Stripe; Alerts; Protokoll |

### Voice Control wird schreibend, in kleinen Schritten

- Zum Pilot nur vier Schalter: Wählbetrieb, Leitungszahl, Kampagne pausieren, Scraping mit Limit (#221). Alles andere bleibt Anzeige.
- Jede Aktion fragt nach. Aktionen, die Geld kosten oder Anrufe auslösen, nennen die Folge.
- Jede Aktion wird protokolliert: wer, wann, was, alter und neuer Wert.
- Ein eigener Schreib-Token mit den kleinsten nötigen Rechten; der Lese-Token bleibt getrennt.
- Zugang weiter nur über Cloudflare Access und die eigene Adressliste des Workers (ADR-0019).
- Der Kill-Switch bleibt fail-closed: Einschalten des Wählbetriebs ersetzt keine Prüfung des Dispatchers.
- Scraping wird über einen n8n-Webhook mit Secret gestartet; der Workflow prüft Limit und Kostendeckel selbst (#217).

### Seiten

Übersicht, Kampagnen, Leads, Scraping, Fehler und Alerts (#222). Zahlen je Kampagne.

## Konsequenzen

- ADR-0019 („nur Leserechte“ in Stufe 1) wird für die vier Schalter erweitert. Entscheidung 3 aus ADR-0019 (Leitungszahl „sichtbar und einstellbar“) wird damit im Dashboard selbst erfüllt.
- Ein schreibendes Dashboard ist ein neuer Angriffsweg. Deshalb Bestätigung, Protokoll, getrennte Tokens und die Prüfung in #232.
- Mehr Aufwand als reine Pflege in Airtable. Die Begrenzung auf vier Schalter hält den Pilot klein.
- Deploy des Dashboards weiter nur nach „bestätige“ (`AGENTS.md` §4).

## Verworfene Alternativen

- **Alles in Airtable steuern:** von Denis abgelehnt (Entscheidung 2).
- **Alles im eigenen Dashboard pflegen, auch Inhalte:** Formulare, Prüfungen und Rechte müssten neu gebaut werden; das Airtable-Interface liefert sie ohne Code.
- **Eigener Sprach-Assistent im Dashboard:** nicht verlangt; die Frage dazu war ein Missverständnis (Chat 17:01 Uhr).
