# ADR-0009: Pakete in Airtable, zur Laufzeit geladen

- **Status:** Abgelöst durch ADR-0028 und #440 (2026-12-23)
- **Datum:** 2026-11-25

## Kontext

Der Owner will Pakete leicht anpassen können, ohne Code-Deploy.

## Entscheidung

Tabelle `Pakete` (paket_id, name, leistungen, portale, laufzeit_tage, listenpreis_eur_netto, max_rabatt_prozent, empfehlen_wenn, aktiv). Der Agent lädt aktive Pakete über `get_packages` zu Gesprächsbeginn; n8n berechnet Endpreise.

## Konsequenzen

Änderungen wirken ab dem nächsten Anruf. Agent darf nichts nennen, was nicht in der Tabelle steht.

## Verworfene Alternativen

Pakete im Code oder Prompt (erfordert Deploy).

## Ablösung (2026-12-23, #440)

Der Paket-Pfad ist entfernt: Der Agent hat `get_packages` nicht mehr (#626), n8n liest die Tabelle `Pakete` nicht mehr (`agent-tools.ts`, `follow-up-sequenz.ts`; Stand nur Quelltext, n8n-Übernahme offen). Angebote entstehen nur noch aus Kanal-Positionen (`Kanäle`, `Positionen`). Die Tabelle `Pakete` bleibt vorerst als Altbestand in Airtable und wird erst nach ausdrücklicher Freigabe des Owners gelöscht. Maßgeblich sind ADR-0028 und [#440](https://github.com/dsactivi-2/StepSales_v2/issues/440).
