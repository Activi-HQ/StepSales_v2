# ADR-0028: Kampagnen als Daten, Basis-Prompt im Code

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis, Chat 2026-12-09). Die Punkte unter „Vorschlag“ und „Offen“ sind nicht entschieden.
- **Datum:** 2026-12-09
- **Issue:** #207 (Epic), #208 (dieses ADR), Umsetzung in #209 bis #220, #224, #225, #231

## Kontext

Heute steht das Produkt fest im Prompt (`agent/src/stepsales_agent/prompts.py`: „verkauft Multiposting“, „passendes Paket empfehlen“). Das Vorgehen je Fall liegt als sieben Strategien im Code (`strategies.py`) und wird nach der Portal-Quelle gewählt. Lead-Regeln sind feste Werte in `n8n/workflows/src/lib/lead-core.js` (höchstens 30 Tage alte Daten, 10 bis 249 Mitarbeitende, höchstens 9 Anzeigen je Firma). Rabatt und Angebotsfrist sind global in `Config` (`kanal_max_rabatt_prozent`, `angebot_gueltig_tage`).

Denis will verschiedene Kampagnen verkaufen, ohne je Kampagne einen neuen Agent zu bauen und ohne Code zu ändern (Stand der Quellen: `main` `278c42b`, Airtable und n8n gelesen am 2026-12-09, 16:42 bis 17:08 Uhr Europe/Sarajevo).

## Entschieden (Owner, Chat 2026-12-09)

1. **Basis-Prompt** (16:42 Uhr): Im Code steht nur, wer die Agentin ist und wie sie verkauft (Telesales für StepSales, eine Marke der Step2Job GmbH). Keine Pakete, Preise oder Aktionen.
2. **Kampagne = komplette Arbeitsweise** (16:51 Uhr): eigene Lead-Regeln, eigener Leitfaden, eigene Angebote, eigene Workflows. Es bleiben dieselben Agents.
3. **Leitfaden je Kampagne** (17:23 Uhr): Er liegt in der Kampagne, nicht im Prompt. Die Agentin bekommt ihn vor dem Anruf.
4. **Inbound** (17:29 Uhr): Die Agentin lädt den Fall, nachdem sie den Anrufer erkannt hat. Einige Sekunden Wartezeit sind in Ordnung.
5. **Airtable bleibt** für den Pilot (17:23 Uhr). Der Aufwand für den Pilot wird begrenzt; kein Technologiewechsel (17:04 Uhr).
6. **Ein Lead gehört zu genau einer Kampagne.** Die von Denis gesetzte Priorität entscheidet, in welche (17:23 Uhr). Nachtrag (Denis, 2026-12-22, 13:28 Uhr, #215): Er darf jederzeit nach Priorität wechseln, und er scheidet aus, wenn seine Anzeige für die Lead-Regel zu alt ist.
7. **Rabatte sind benannte Aktionen** mit Name, Info, Prozent und Zeitraum, je Kampagne und Zeitraum anpassbar, zum Beispiel Weihnachtsrabatt oder Frühjahrsrabatt (17:23 Uhr).

## Vorschlag (Claude, mit dem Bau zu bestätigen)

### Drei Schichten

| Schicht | Inhalt | Ort |
| --- | --- | --- |
| Basis | Rolle, Sprechweise, Zuhören, Pflichtregeln (KI-Offenlegung, E-Mail bestätigen, „nicht mehr anrufen“, keine erfundenen Fakten), Tools | Code |
| Kampagne | Leitfaden, Lead-Regel, Aktionen, Zeitraum, Priorität | Airtable |
| Lead | Firma, Anzeige, Historie | Airtable |

### Tabellen

- `Kampagnen`: Name, Status (Entwurf, Test, Aktiv, Pausiert, Beendet), Start, Ende, Priorität, Anteil Leitungen, Tageslimit Anrufe, Rechtsgrundlage, Formel „läuft gerade“.
- `Leitfäden`: Ziel, Einstieg, Fragen, Positionierung, Einwände, Verbotenes, Rabatt-Modus, Portal (optional), Version. Das sind die Felder der heutigen `Strategy`; die sieben Strategien werden die Leitfäden von Kampagne 1.
- `Lead-Regeln`: Quellen, Suchbegriffe, Alter der Anzeige von/bis, Firmengröße von/bis, höchstens Anzeigen je Firma, Ausschlüsse, Limit je Lauf, Kostendeckel, Zeitplan.
- `Aktionen`: Name, Info für die Agentin, Prozent, Art, gültig von/bis, gilt für (Kampagne, Portal, Kanal-Art, Kanal, einzelnes Angebot), Priorität, aktiv.
- Verknüpfungen: `Leads.Kampagne`, `Anrufe.Kampagne`, `Angebote.Kampagne`, `Angebote.Aktion`, `Quell-Läufe.Kampagne`.

### Weg zur Agentin

- **Outbound:** Der Dispatcher legt Leitfaden und Aktionshinweis in die Dispatch-Metadaten (Feld `campaign`), wie heute die Lead-Daten. Der Agent liest Airtable weiter nicht selbst (ADR-0011).
- **Inbound:** `lookup_caller` liefert den Leitfaden im Tool-Ergebnis, wie heute die Inbound-Strategie.
- GPT-Live lässt während eines Gesprächs keine neuen Anweisungen zu (LiveKit-Doku „OpenAI GPT-Live“, gelesen 2026-12-09). Bei Outbound steht der Block deshalb vor Gesprächsbeginn fest.

### Regeln

- Fehlt der Leitfaden oder ist er ungültig, wird nicht gewählt (fail-closed).
- Preis, Rabatt und Frist rechnet nur n8n am Tag des Anrufs (ADR-0009 bleibt). Bei mehreren passenden Aktionen gewinnt die speziellste. Ein globaler Deckel in `Config` schützt die Marge.
- Ein Angebot gilt höchstens bis zum Ende seiner Aktion.
- Ein neuer oder geänderter Leitfaden ist eine Prompt-Änderung und folgt `docs/testing/CHANGE-RULES.md` (ADR-0022): Status „Test“, Szenarien, dann „Aktiv“.
- Kampagnentexte sind Anweisungen an die Agentin, anders als der Anzeigentext (ADR-0023). Schreiben darf nur, wer die Base bearbeiten darf.
- Harte Ausschlüsse (zum Beispiel Rechtsanwälte, Notare) und die Sperrliste bleiben global.

## Offen (Owner, laut Chat 17:23 Uhr „später“)

- Rechtsgrundlage für Kampagne 2 (Anzeigen, die 60 bis 90 Tage alt sind). ADR-0014 F1 stützt sich auf eine aktuelle Anzeige.
- ~~Darf Rabatt je Kampagne der Aufhänger sein?~~ **Entschieden (Denis, 2026-12-22, 13:28 Uhr, #229): je Kampagne erlauben**, über `Leitfäden.Rabatt-Modus` = `aktion_darf_genannt_werden`. Standard bleibt „nie Rabatt als Einstieg“.
- ~~Rufnummern getrennt je Projekt (Denis, 17:58 Uhr, #243).~~ **Entschieden (Denis, 2026-12-09, 18:05 Uhr): „Projekt“ heißt Kampagne innerhalb von StepSales.** Umsetzung im Quelltext (#243): `Kampagnen.Rufnummer` und `Kampagnen.SIP-Trunk`, beide leer = gemeinsame Nummer. Die angerufene Nummer bestimmt bei Rückrufen die Kampagne des Gesprächs, `Leads.Kampagne` bleibt.

## Konsequenzen

- Eine neue Kampagne ist ein Datensatz, kein Deploy. Braucht sie eine neue Fähigkeit (neue Quelle, neuer Ablauf), wird diese einmal gebaut.
- `prompts.py`, `strategies.py`, `call_context.py`, der Dispatch-Vertrag, Dispatcher, Agent-Tools, Inbound, `lead-core.js` und die Lead-Workflows ändern sich.
- Die Entwurfs-PRs #190, #183 und #172 ändern denselben Prompt. Ihr Inhalt wird über #211 in Basis oder Leitfaden eingeordnet. Nachtrag 2026-12-15: #172 und #183 sind am 2026-12-14 gemergt. #190 und die Szenarien dazu (#191) sind ungemergt geschlossen (Entscheidung Denis): Der Katalogverkauf kommt als Leitfaden von Kampagne 1 (#211); Preise bleiben in `Kanäle`, Rabatte als `Aktionen` der Kampagne.
- Risiko: Bei Inbound kommt der Leitfaden als Tool-Ergebnis. Ob die Agentin ihm so zuverlässig folgt wie einer Anweisung, ist nicht gemessen (Szenario in #224).
- Risiko: Die Airtable-API hat im Team-Tarif 100.000 Aufrufe je Workspace und Monat (Airtable-Hilfe, gelesen 2026-12-09). Messung in #226.

## Verworfene Alternativen

- **Je Kampagne ein eigener Agent oder Prompt im Code:** Jede Kampagne wäre ein Deploy. Widerspricht Entscheidung 2.
- **Agent liest die Kampagne selbst aus Airtable:** mehr Wartezeit vor dem Gespräch und ein weiterer Fehlerweg; ADR-0011 bleibt.
- **Postgres statt Airtable schon zum Pilot:** Umbau aller Airtable-Schritte in den Workflows, im Dashboard und in den Tests, und die Pflege per Klick müsste selbst gebaut werden. Neu zu prüfen nach dem Pilot (#226).
