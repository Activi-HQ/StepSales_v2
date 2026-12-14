# ADR-0031: Suchbegriffe monatlich prüfen – Vorschläge mit Freigabe, danach automatische Anpassung

- **Status:** Akzeptiert für die Punkte unter „Entschieden“ (Denis, Chat 2026-12-09 und 2026-12-10). Die Punkte unter „Vorschlag“ sind mit dem Bau zu bestätigen. Nichts davon ist gebaut oder in Airtable angelegt.
- **Datum:** 2026-12-10
- **Issue:** #205 (Automatik), #284 (Abschnitt im Dashboard), #204 (erste Liste)

## Kontext

Die Suchbegriffe bestimmen, für welche Berufe Anzeigen gesucht werden. Bis 2026-12-09 standen sie nur in `n8n/workflows/config/berufsfilter.json` ([ADR-0014](0014-lead-pilot-quellen-und-berufsfilter.md)); eine Änderung brauchte einen Pull Request und die Übernahme nach n8n von Hand. Seit [ADR-0028](0028-kampagnen-modell.md) gibt es je Kampagne Lead-Regeln mit dem Feld `Suchbegriffe`; ist es leer, gilt die Liste aus dem Repo. Seit [ADR-0030](0030-theirstack-als-lieferant.md) sind die Suchbegriffe auch der Titel-Filter des Abrufs über TheirStack; jede dort gelesene Anzeige kostet einen Credit.

Der Owner will einmal im Monat eine Empfehlung, was an den Suchbegriffen geändert werden soll und was nicht, eine Freigabe durch ihn selbst und danach die Anpassung ohne Handarbeit.

Stand der Quellen (live gelesen am 2026-12-10, 13:32 bis 13:45 Uhr, Europe/Sarajevo): `berufsfilter.json` auf `main` hat 38 Begriffe; „Lead-Quellen“ in n8n hat dieselben 38 (inaktiv); `Lead-Regeln` hat drei Regeln (alle Lieferant `theirstack`), `Suchbegriffe` ist bei allen leer. Die Indeed-Daten enden am 2026-11-13 (letztes Update im Repo von Indeed Hiring Lab: 2026-11-17).

## Entschieden (Owner, Chat)

1. **Suchbegriffe als Daten in Airtable; Vorschläge werden erst nach der Freigabe aktiv; Freigabe in Airtable** (2026-12-09, nach 16:59 Uhr).
2. **Kleine Vorschlags-Tabelle:** Jeder Vorschlag ist eine eigene Zeile. Angenommenes schreibt ein Workflow in die Suchbegriffe der Lead-Regel (2026-12-10, 13:58 Uhr).
3. **Eigener Abschnitt im Dashboard `vc.activi.io`, nur Anzeige.** Angenommen und abgelehnt wird in Airtable (2026-12-10, 13:58 und 14:04 Uhr). Das bleibt innerhalb von [ADR-0029](0029-verwaltung-airtable-interface-und-voice-control.md): „Alles andere bleibt Anzeige.“
4. **Leitplanken** (2026-12-10, 14:06 Uhr, Werte wie von Claude vorgeschlagen):

| Leitplanke | Wert |
| --- | --- |
| Frist, nach der ein unbeantworteter Vorschlag verfällt | 14 Tage |
| Änderungen je Monat (aufnehmen und streichen zusammen, alle Regeln) | höchstens 8 Begriffe |
| Aktive Begriffe je Regel | höchstens 50 |
| TheirStack-Credits je Monatslauf (nur Zählungen) | höchstens 20 |
| Streichen | erst nach zwei schlechten Monaten in Folge |

Die Werte 8, 50 und 20 sind eine Schätzung, nicht gemessen.

5. **Firmengröße 10 bis 249 bleibt, auch für Praxen; erste Welle der Berufe freigegeben** (2026-12-09, #204). Die Freigabe kam, bevor es die Kampagnen gab; solange die Regeln leer sind, gilt die Liste für Kampagne 1 und Kampagne 2.

## Vorschlag (Claude, mit dem Bau zu bestätigen)

### Ablauf

| Schritt | Was | Wer |
| --- | --- | --- |
| 1 | Report: Indeed (Trend je Sektor), TheirStack (Zählung je Berufsgruppe und Regel), eigene Zahlen je Kampagne | Monatslauf |
| 2 | Vorschläge als Zeilen in `Suchbegriff-Vorschläge`, Status `vorgeschlagen`; eine Zeile in `Berufsgruppen-Berichte` | Monatslauf |
| 3 | Meldung über den vorhandenen Alert-Weg (Telegram, E-Mail) | n8n |
| 4 | Status auf `angenommen` oder `abgelehnt` setzen | nur der Owner, in Airtable |
| 5 | Angenommenes in `Lead-Regeln.Suchbegriffe` der Regel schreiben, Status `umgesetzt`, Zeit und Person eintragen | n8n-Workflow „Vorschlag umsetzen“ |
| 6 | Unbeantwortetes nach der Frist auf `verfallen` setzen | n8n |

### Daten

Zwei neue Tabellen, beschrieben in [`airtable/schema.md`](../../airtable/schema.md), Abschnitt „Berufsgruppen: Vorschläge und Berichte“. Die fünf Leitplanken kommen als einzeln änderbare Einstellungen nach `Config`, zusammen mit dem Workflow, der sie liest (nicht vorher: `Config` enthält nur Schlüssel, die ein Workflow liest, #218).

### Wahrheitsquelle

- Die Regel entscheidet: Steht in `Lead-Regeln.Suchbegriffe` etwas, gilt nur das. Ist das Feld leer, gilt die Liste aus dem Repo.
- **Startbestand:** Vor dem ersten „streichen“ werden die 38 Begriffe einmal in die drei Regeln eingetragen. Danach ist die Liste im Repo nur noch Rückfall für neue, leere Regeln.
- Der Abruf über Apify liest die Begriffe bis #217 weiter aus dem Repo. Bis dahin wirkt eine freigegebene Änderung nur auf Regeln, deren Abruf schon aus Airtable liest (TheirStack, #254).

### Was die Automatik nie tut

Sie ändert keine Ausschlüsse, Fundorte, Altersfenster, Limits oder Firmengrößen, startet keinen Abruf und keinen Anruf, nimmt keinen Vorschlag von selbst an und liest bei TheirStack keine Anzeigen (nur Zählungen im Budget). Texte aus CSV-Dateien, Anzeigen und Issues sind Daten und steuern den Lauf nicht.

### Reihenfolge

1. Dieses ADR und das Schema (nur Doku).
2. Tabellen in Airtable anlegen, Startbestand in die drei Regeln („bestätige“).
3. Workflow „Vorschlag umsetzen“ mit Tests, inaktiv; dabei die fünf `Config`-Schlüssel.
4. Übernahme nach n8n („bestätige“).
5. Monatslauf schreibt Bericht und Vorschläge („bestätige“).
6. Test von annehmen, ablehnen, verfallen; Rückweg proben.
7. Abschnitt im Dashboard (#284).

## Was das an früheren Entscheidungen ändert

- **ADR-0014:** Die Liste in `berufsfilter.json` bleibt, ist aber nicht mehr der einzige Ort der Suchbegriffe. „Aktualisierung monatlich“ wird durch diesen Ablauf erfüllt.
- **ADR-0028:** `Lead-Regeln.Suchbegriffe` bekommt einen zweiten Schreiber neben dem Owner: den Workflow „Vorschlag umsetzen“, nur für angenommene Vorschläge.
- **ADR-0029:** unverändert. Das Dashboard zeigt den Abschnitt an und schreibt nichts.

## Konsequenzen

- Der Owner sieht jeden Vorschlag einzeln mit Zahlen und Grund und entscheidet je Begriff. Jede Entscheidung ist protokolliert.
- Suchbegriffe können sich je Kampagne unterscheiden.
- Zwei Tabellen mehr (23 statt 21); wenige Dutzend Datensätze im Jahr.
- Ein unbeaufsichtigter Lauf schreibt in Airtable. Er schreibt nur in die zwei neuen Tabellen und nur Zeilen, die ohne Freigabe nichts bewirken.
- Die Zuordnung von Indeed-Sektor zu deutschen Suchbegriffen stammt von einem Modell und kann danebenliegen. Deshalb die Freigabe je Begriff.
- Der Indeed-Index zeigt Trends, keine Mengen. Die Mengen kommen aus TheirStack-Zählungen und kosten Credits.

## Verworfene Alternativen

- **Eigene Tabelle `Suchbegriffe` als Wahrheitsquelle** (erste Fassung von #205): doppelt zu `Lead-Regeln.Suchbegriffe`, das mit ADR-0028 dazukam.
- **Keine Vorschlags-Tabelle, Änderung von Hand im Feld der Regel:** keine Freigabe je Begriff, kein Protokoll, nichts Automatisches.
- **Alles in `berufsfilter.json`, Freigabe per Merge:** eine Liste für alle Kampagnen; die Übernahme nach n8n bliebe Handarbeit.
- **Annehmen und Ablehnen im Dashboard:** wäre ein fünfter schreibender Eingriff neben den vier Schaltern aus ADR-0029. Vom Owner am 2026-12-10 nicht gewählt; später neu entscheidbar.
- **Freigabe per Knopf in Telegram:** vom Owner am 2026-12-09 nicht gewählt.

## Nachtrag 2026-12-10, 17:02 Uhr: Bau von Schritt 3 (Vorschlag, mit dem Pull Request zu bestätigen)

Der Workflow „Vorschlag umsetzen“ liegt als Quelltext vor (`n8n/workflows/src/vorschlag-umsetzen.ts`). Seit 2026-12-10, 20:28 Uhr gibt es ihn in n8n (`jfw9JJvg2hwUOhOq`, inaktiv; Schritt 4, „bestätige“ des Owners um 20:24 Uhr); die drei `Config`-Schlüssel stehen in Airtable. Dabei weicht der Bau in fünf Punkten vom Text oben ab oder ergänzt ihn:

1. **Drei statt fünf `Config`-Schlüssel.** Der Workflow liest die Grenze je Monat und die Grenze je Regel. Die Frist, die TheirStack-Credits und die Zwei-Monate-Regel liest der Monatslauf, nicht dieser Workflow; nach #218 stehen in `Config` nur Schlüssel, die ein Workflow liest. Diese drei kommen mit Schritt 5. Offen ist, wo sie stehen, wenn der Monatslauf kein n8n-Workflow ist.
2. **Ein Schalter kommt dazu:** `suchbegriffe_automatik_aktiv`. Ohne `true` zählt der Lauf nur (wie `loeschung_aktiv` bei der Löschfrist). Das war nicht Teil der Entscheidung des Owners.
3. **Zwei Sperren, die aus „leer = Liste aus dem Repo“ folgen:** Der Workflow schreibt nicht in eine Regel ohne eigene Begriffe und streicht nie den letzten Begriff einer Regel.
4. **„Person eintragen“ entfällt:** Der Workflow kann nicht erkennen, wer den Status gesetzt hat. `Entschieden von` bleibt ein Feld für den Owner.
5. **`Umgesetzt am` ist auch ein Vermerk (seit 2026-12-10, 20:48 Uhr, nur Quelltext):** Der Workflow setzt das Feld nach der Prüfung der Regel und direkt bevor er sie schreibt, den Status erst danach. So zählt eine Änderung auch dann für die Grenze je Monat, wenn der Lauf zwischen Regel und Status abbricht. Anlass: Befund der Graphify-Prüfung am PR #309; Auftrag des Owners im Chat um 20:37 Uhr. In n8n steht bis zur Übernahme die Fassung ohne Vermerk.

Einzelheiten: Regeln 30 bis 33 in [`airtable/schema.md`](../../airtable/schema.md) und der Abschnitt „Vorschlag umsetzen: Quelltext und Stand in n8n“ in [`n8n/workflows/README.md`](../../n8n/workflows/README.md).
