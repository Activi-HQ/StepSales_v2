# ADR-0037: Aufzeichnung von Gesprächen bei LiveKit und Langfuse

- **Status:** Akzeptiert (Denis, Chat 2026-12-17, 18:01, 18:11 und 18:18 Uhr, #504); Löschfrist bei LiveKit: 30 Tage hingenommen (Denis, Chat 2026-12-19, 03:15 Uhr); Langfuse noch nicht umgesetzt (siehe unten)
- **Datum:** 2026-12-19

## Kontext

Die Agents nutzen zwei Stellen, die Gesprächsdaten speichern:

- **LiveKit Agent-Observability** (Projekt StepSalesV2): Ton, Transkript, Traces und Logs je Sitzung. Bis #505 setzte der Code kein `record=`; das SDK (livekit-agents 1.8.13, `AgentSession.start`) folgt dann der Projekt-Einstellung „Aufzeichnung“. Ein Umschalten im Projekt hätte das Verhalten still geändert.
- **Langfuse** (Projekt „stepsales“, ADR-0008): Traces mit Gesprächstext und Tool-Daten.

Die eigene Ablage in R2 (ADR-0035) ist davon getrennt und bleibt auf Testgespräche beschränkt.

Entscheidungen von Denis (#504): echte Gespräche werden aufgezeichnet (Option A, 18:01 Uhr); der Hinweis kommt als Ansage des Dialers vor dem Gespräch, die Agentin fragt nicht nach Einwilligung (18:11 Uhr; nicht von Claude geprüft: Dialer und Wortlaut); Löschfrist bei LiveKit und Langfuse **15 Tage** (18:18 Uhr).

## Entscheidung

1. Beide Agents (Outbound und Inbound) übergeben `record=settings.record` ausdrücklich an `session.start`. `STEPSALES_RECORD` ist standardmäßig an (Ton, Transkript, Traces, Logs); nur genau `false` schaltet die Aufzeichnung bei LiveKit ab. Langfuse wird davon nicht berührt.
2. Die Löschfrist von 15 Tagen ist eine Einstellung der Anbieter, nicht des Codes.

## Konsequenzen

- **LiveKit:** Laut Doku (gelesen 2026-12-19, 00:57 Uhr: „Agent insights“, „Session observability“, „Projects“-API) löscht LiveKit Aufzeichnungen 30 Tage nach Sitzungsende. Eine kürzere Frist ist in der Doku nicht vorgesehen: Die Projekt-API kann `userDataLifetimeDays` lesen, aber nicht ändern, und es gibt keinen Aufruf zum Löschen einzelner Sitzungsdaten. **15 Tage lassen sich bei LiveKit nach heutigem Stand nicht einstellen.** Entscheidung Denis (Chat, 2026-12-19, 03:15 Uhr, #505: „A (fest 30 Tage hinnehmen)“): Bei LiveKit gelten die festen 30 Tage; die Aufzeichnung bleibt an (`STEPSALES_RECORD` Standard). Die 15 Tage gelten damit nur dort, wo sie einstellbar sind.
- **Langfuse:** Die Einstellung „Data Retention“ (Project Settings → Data Retention, Minimum 3 Tage) gibt es laut Doku nur in den Plänen Pro und Enterprise. Welcher Plan genutzt wird, ist hier nicht geprüft. Eintragen kann sie ein Owner oder Admin des Projekts.
- Abschalten im Notfall: `STEPSALES_RECORD=false` als Secret setzen (startet den Agent neu). Schon gespeicherte Daten bleiben bis zum Ablauf der Frist.

## Verworfene Alternativen

- Weiter der Projekt-Einstellung folgen: ein Klick im LiveKit-Dashboard würde das Verhalten ändern, ohne dass Code oder Doku es zeigen.
