# 02 Datenmodell: Airtable-Base „StepSales“

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** [`airtable/schema.md`](../../airtable/schema.md) und [`airtable/schema.json`](../../airtable/schema.json) auf `main`, Commit `cb51c8f`. Die Spalten „schreibt“ und „liest“ stammen aus den Airtable-Nodes in [`n8n/workflows/src/`](../../n8n/workflows/src/) und aus [`dashboard/src/airtable.ts`](../../dashboard/src/airtable.ts).
- **Nicht geprüft:** Die Base selbst. `schema.json` ist ein Abbild, das von Hand nachgezogen wird; laut `schema.md` war der letzte vollständige Abgleich mit der Base am 2026-12-06. Was die Workflows in n8n tatsächlich schreiben, hängt vom Stand der Übernahme ab: [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Stand in n8n“), Tickets #281 und #283.

[Zurück zum Inhalt](README.md)

## Wo die Einzelheiten stehen

Diese Seite gibt den Überblick. Sie führt **keine** Feldliste. Verbindlich sind:

| Was | Wo |
| --- | --- |
| Felder mit Typ und Zweck, Statuswerte, Regeln 1 bis 29, Config-Schlüssel | [`airtable/schema.md`](../../airtable/schema.md) |
| Alle Tabellen- und Feld-IDs, maschinenlesbar | [`airtable/schema.json`](../../airtable/schema.json) |
| Texte der Mail-Vorlagen | [`airtable/mail-vorlagen.md`](../../airtable/mail-vorlagen.md) |

`schema.json` enthält 24 Tabellen mit 410 Feldern (gezählt aus der Datei). Je Feld stehen dort ID, Name und Typ. Wo es zutrifft, kommen dazu: `primary` (Primärfeld), `linksTo` (Zieltabelle eines Link-Felds, 60 Felder), `choices` (Auswahlwerte, 50 Felder), `symbol` (Währung), `formula` und `note`. Zweck und Regeln eines Felds stehen nur in `schema.md`.

Seit PR #292 (nach `cb51c8f`, über GitHub gelesen) gibt es zwei weitere Tabellen: `Suchbegriff-Vorschläge` und `Berufsgruppen-Berichte` ([ADR-0031](../adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md)). Am 2026-12-14 zählt `schema.json` 23 Tabellen und 389 Felder. Seit PR #309 liest und schreibt der Workflow „Vorschlag umsetzen“ die Tabelle `Suchbegriff-Vorschläge` ([03 Workflows](03-workflows.md)); das Dashboard liest beide Tabellen für die Seite „Berufsgruppen“ (#284). Ob in der Base Zeilen stehen, ist hier nicht gelesen.

Seit #438 (2026-12-21, [ADR-0038](../adr/0038-wissensdatenbank-kanaele.md)) gibt es die Tabelle `Marketing-Aussagen` (Primärfeld `Aussage`): Aussagen, die die Agentin zu einem Kanal sagen darf, je mit Quelle und Freigabe. Schreibt: Owner. Liest: Agent-Tools (`kanaele_empfehlen`), im Quelltext; in n8n noch nicht übernommen. `Kanäle` hat dazu die Felder `Leistungen`, `Quelle Inhalt`, `Geprüft am` und das Gegenfeld `Marketing-Aussagen`. `schema.json` zählt damit 24 Tabellen und 405 Felder (gezählt aus der Datei).

## Regeln, die man kennen muss

- **Feldnamen sind Schnittstelle.** n8n und das Dashboard lesen und schreiben Felder per Name, auch in Formeln. Wer ein Feld umbenennt, ändert im selben PR die Workflows und, falls betroffen, `dashboard/src/airtable.ts` (`schema.md`, Kopf und Regel 18).
- **Alle Links sind Mehrfach-Links.** n8n schreibt je Link genau einen Datensatz.
- **Prozentfelder** in `Pakete` und `Angebote` speichern Brüche (0.1 = 10 %). In `Aktionen` und `Config` stehen ganze Prozentzahlen (10 = 10 %).
- **`Testdaten`** gibt es in fast jeder Tabelle. Im Testbetrieb arbeiten Dispatcher, Mails und Rechnungen nur mit solchen Datensätzen.
- **Der Agent liest Airtable nie selbst.** Er bekommt alles über n8n ([ADR-0011](../adr/0011-anrufablauf-und-dispatch-vertrag.md)).

## Die Tabellen in fünf Gruppen

| Gruppe | Tabellen | Wofür |
| --- | --- | --- |
| Verkauf | `Leads`, `Anrufe`, `Angebote`, `Zahlungen`, `Follow-ups`, `Termine`, `Einreichungen` | Der Weg eines Leads vom ersten Anruf bis zur veröffentlichten Anzeige |
| Katalog und Texte | `Pakete`, `Einkaufspreise`, `Kanäle`, `Mail-Vorlagen`, `Abfrageliste` | Was verkauft wird und was dem Kunden geschrieben wird. Pflegt der Owner von Hand |
| Lead-Beschaffung | `Firmen`, `Stellenanzeigen`, `Quell-Läufe` | Rohdaten aus den Portalen, aus denen Leads entstehen ([ADR-0015](../adr/0015-lead-intelligence-architektur.md)) |
| Kampagnen | `Kampagnen`, `Leitfäden`, `Lead-Regeln`, `Aktionen` | Verkaufsprojekte als Daten ([ADR-0028](../adr/0028-kampagnen-modell.md)) |
| Betrieb | `Config`, `Fehler-Log` | Einstellungen und Protokoll |

## Beziehungen

Ein Pfeil heißt: Die Tabelle am Anfang hat ein Link-Feld, das auf die Tabelle am Ende zeigt. Der Text am Pfeil ist der Feldname. Airtable legt zu jedem Link ein Gegenfeld in der Zieltabelle an; die Gegenfelder sind hier nicht gezeichnet.

```mermaid
flowchart LR
  Anrufe -->|"Lead"| Leads
  Anrufe -->|"Kampagne"| Kampagnen
  Angebote -->|"Lead"| Leads
  Angebote -->|"Anruf"| Anrufe
  Angebote -->|"Paket"| Pakete
  Angebote -->|"Kanäle"| Kanaele["Kanäle"]
  Angebote -->|"Kampagne"| Kampagnen
  Angebote -->|"Aktion"| Aktionen
  Zahlungen -->|"Lead"| Leads
  Zahlungen -->|"Angebot"| Angebote
  FollowUps["Follow-ups"] -->|"Lead"| Leads
  FollowUps -->|"Angebot"| Angebote
  FollowUps -->|"Vorlage"| MailVorlagen["Mail-Vorlagen"]
  Termine -->|"Lead"| Leads
  Termine -->|"Erstgespräch"| Anrufe
  Einreichungen -->|"Lead"| Leads
  Einreichungen -->|"Zahlung"| Zahlungen
  Leads -->|"Firma (Datensatz)"| Firmen
  Leads -->|"Anzeige"| Stellenanzeigen
  Leads -->|"Kampagne"| Kampagnen
  Leads -->|"Empfohlenes Paket"| Pakete
  Stellenanzeigen -->|"Firma"| Firmen
  Stellenanzeigen -->|"Quell-Lauf"| QuellLaeufe["Quell-Läufe"]
  QuellLaeufe -->|"Kampagne"| Kampagnen
  Leitfaeden["Leitfäden"] -->|"Kampagne"| Kampagnen
  LeadRegeln["Lead-Regeln"] -->|"Kampagne"| Kampagnen
  Aktionen -->|"Kampagne"| Kampagnen
  Aktionen -->|"Kanäle"| Kanaele
  Aktionen -->|"Pakete"| Pakete
  Einkaufspreise -->|"Pakete"| Pakete
```

Ohne Links: `Config` (Schlüssel und Wert), `Fehler-Log` (bewusst nur Text-IDs, damit ein Eintrag nie an einem ungültigen Link scheitert, Regel 16) und `Abfrageliste`.

Die Link-Felder und ihre Zieltabellen sind aus `schema.json` gelesen (Typ `multipleRecordLinks`, Angabe `linksTo`).

## Je Tabelle: Zweck, wer schreibt, wer liest

„Schreibt“ und „liest“ nennen die Workflows, deren Quelltext einen Airtable-Node auf diese Tabelle hat. Die Namen der Workflows stehen in [03 Workflows](03-workflows.md). „Owner“ heißt: Pflege von Hand in Airtable.

### Verkauf

| Tabelle | Primärfeld | Zweck | Schreibt | Liest (zusätzlich) |
| --- | --- | --- | --- | --- |
| `Leads` | `Firma` | Firma, Ansprechpartner, Status, Wähl-Steuerung, Eligibility, Kampagne, Rechnungsanschrift | Leads aus Firmen, Import Stichprobe, Inbound (anlegen); Dispatcher (Reservierung, Versuche); Agent-Tools (Qualifizierung, Status, Rechnungsanschrift, Ergebnisfolgen); Ergebnisabgleich und LiveKit-Ereignisse (sperren); Zahlung und Nach Zahlung (Status); Löschfrist (Personendaten leeren) | Follow-up-Sequenz, Mail senden, Dashboard, Tagesbericht (seit #223, nur `Kampagne`, `Testdaten`, `Versuche`, `Strategie`) |
| `Anrufe` | `Call-ID` | Ein Datensatz je Anrufversuch | Dispatcher (anlegen vor dem Dispatch); Agent-Tools (Ergebnis; seit #313 im Quelltext die acht Qualitätsfelder, in Airtable noch nicht angelegt); Inbound (eingehende Anrufe); Ergebnisabgleich und LiveKit-Ereignisse (`failed`) | Alert, Tagesbericht (seit #313 auch die Qualitätsfelder), Dashboard (dort nur die Kachel „Gesprächsqualität“ über `/api/quality`) |
| `Angebote` | `Angebot-ID` | Angebot mit Endpreis, den n8n gerechnet hat | Agent-Tools (`create_offer`, „gesendet“); Zahlung (Status) | Follow-up-Sequenz, Tagesbericht, Dashboard |
| `Zahlungen` | `Zahlungs-Ref` | Eine Stripe-Rechnung mit Status | Zahlung | Nach Zahlung, Tagesbericht, Dashboard |
| `Follow-ups` | `FU-ID` | Jede ausgehende Mail, auch der Rechnungsversand durch Stripe | Mail senden; Zahlung | Alert, Follow-up-Sequenz, Nach Zahlung |
| `Termine` | `Termin-ID` | Zweittermine | Agent-Tools (`schedule_second_call`); Ergebnisabgleich (verpasste Termine) | Dispatcher |
| `Einreichungen` | `Token` | Angaben des Kunden nach der Zahlung | Nach Zahlung; das Team setzt „veröffentlicht“ von Hand | – |

### Katalog und Texte

| Tabelle | Primärfeld | Zweck | Schreibt | Liest |
| --- | --- | --- | --- | --- |
| `Pakete` | `Paket-ID` | Verkaufbare Pakete, Preise, Rabattgrenze ([ADR-0009](../adr/0009-pakete-in-airtable.md)) | Owner | Agent-Tools, Follow-up-Sequenz (die Platzhalter-Prüfung in Dispatcher, Tagesbericht und Dashboard ist seit #219 die Kanal-Prüfung) |
| `Einkaufspreise` | `Leistung` | Einkaufspreise je Leistung, nur intern | Owner | kein Workflow |
| `Kanäle` | `Kanal` | Katalog einzelner Kanäle mit Einkaufspreis, Marktpreis und festem Verkaufspreis (`Verkaufspreis netto`); n8n rechnet ihn nicht (#460) | Owner | Agent-Tools (`kanaele_empfehlen`, `kanal_suchen`, `create_offer`); Dispatcher, Tagesbericht und Dashboard (anbietbarer Kanal, sonst Testbetrieb; #219) |
| `Mail-Vorlagen` | `Vorlagen-ID` | Betreff und Text mit Platzhaltern | Owner | Mail senden |
| `Abfrageliste` | `Frage` | Fragen an den Kunden nach der Zahlung | Owner | Nach Zahlung |

### Lead-Beschaffung

| Tabelle | Primärfeld | Zweck | Schreibt | Liest |
| --- | --- | --- | --- | --- |
| `Firmen` | `Name` | Eine Firma über alle Quellen: Abgleich-Schlüssel, Ausschlüsse, Signale, Firmen-DNC | Lead-Quellen (Apify), Lead-Quellen (TheirStack), TheirStack-Import | Leads aus Firmen |
| `Stellenanzeigen` | `Anzeigen-Key` | Eine Anzeige je Quelle, mit Text und Adresse | Lead-Quellen (Apify), Lead-Quellen (TheirStack), TheirStack-Import; Löschfrist leert `TheirStack Datensatz` und `Hiring-Team (TheirStack)` | Leads aus Firmen, Dispatcher, Inbound |
| `Quell-Läufe` | `Lauf-ID` | Ein Abruf je Quelle: Status, Mengen, Kosten | Lead-Quellen (Apify), Lead-Quellen (TheirStack), TheirStack-Import | Tagesbericht, Dashboard |

Der Workflow „Lead-Quellen (TheirStack)“ (PR #287, nach `cb51c8f`) schreibt dieselben drei Tabellen und zusätzlich ins `Fehler-Log` (sechs schreibende Nodes). Er liest `Kampagnen` und `Lead-Regeln`.

Seit #499 (nur Quelltext; Felder in Airtable noch nicht angelegt, siehe `airtable/schema.md`, „Kurzbrief“): Der TheirStack-Import und „Lead-Quellen (TheirStack)“ schreiben an `Stellenanzeigen` zusätzlich `Anzahl Anzeigen 30 Tage` (aus `company_object.num_jobs_last_30_days`) und `Anzahl Anzeigen Stand` (Abruftag in `Europe/Berlin`). Bei Apify-Anzeigen bleiben beide leer. Dispatcher und Inbound lesen sie über die verknüpfte Anzeige und geben sie optional an den Agent weiter; das Alter der Anzeige rechnet der Agent aus `Leads.Anzeigen-Datum` in `Europe/Berlin` am Tag des Anrufs. Keine Personendaten, keine neue Löschregel.

Neben Airtable gibt es eine n8n-Data-Table „StepSales Lead-Stichprobe“. Sie gehörte zu zwei älteren Stichproben-Workflows (in n8n archiviert, Quelltext seit 2026-12-23 nicht mehr im Repo) und ist kein Teil der Base.

### Kampagnen

| Tabelle | Primärfeld | Zweck | Schreibt | Liest |
| --- | --- | --- | --- | --- |
| `Kampagnen` | `Kampagne` | Zeitraum, Status, Priorität, Grenzen, Produkt | Owner; Kampagnen-Import; Dashboard (nur `Status`: pausieren und fortsetzen) | Dispatcher, Inbound, Leads aus Firmen, Dashboard, Tagesbericht (seit #223) |
| `Leitfäden` | `Leitfaden` | Vorgehen der Agentin je Kampagne und Einsatz | Owner; Kampagnen-Import | Dispatcher, Inbound, Tagesbericht (seit #223) |
| `Lead-Regeln` | `Regel` | Welche Firmen in die Kampagne kommen und wie gesucht wird | Owner; Kampagnen-Import; Vorschlag umsetzen (`Suchbegriffe`); Dashboard (nur `Scraping aktiv`) | Leads aus Firmen |
| `Aktionen` | `Aktion` | Benannte Rabatte mit Zeitraum | Owner; Kampagnen-Import | Agent-Tools, Dispatcher, Inbound, Tagesbericht (seit #223) |

Mehr dazu: [06 Kampagnen](06-kampagnen.md).

### Betrieb

| Tabelle | Primärfeld | Zweck | Schreibt | Liest |
| --- | --- | --- | --- | --- |
| `Config` | `Schlüssel` | Einstellungen als Schlüssel und Wert | Owner; Fehler-Stopp setzt `dial_enabled` auf `false`; Dashboard über die Schalter (`dial_enabled`, `max_parallel_calls`, `hormones_enabled`) | 15 Workflows und das Dashboard |
| `Fehler-Log` | `Kurztext` | Fehler, Warnungen und wichtige Ereignisse | Alert, Ergebnisabgleich, LiveKit-Ereignisse, Zahlung, Nach Zahlung, Löschfrist, Tagesbericht (Hinweise je Kampagne, seit #223), Kampagnen-Import, Lead-Quellen (TheirStack), TheirStack-Eingang, TheirStack-Import, Vorschlag umsetzen; Dashboard (Protokoll der Schalter) | Alert, Tagesbericht, Dashboard |

## Schlüssel, die Doppeltes verhindern

| Feld | Aufbau | Schützt vor |
| --- | --- | --- |
| `Anrufe.Call-ID` | Raumname `call-<Lead-ID ohne rec>-<Zeit und Zufall>` | zwei Ergebnisse zum selben Anruf |
| `Angebote.Angebot-ID`, `Follow-ups.FU-ID`, `Termine.Termin-ID` | der `Idempotency-Key` des Tool-Aufrufs: `<call_id>:<tool>:<seq>` | doppeltem Angebot, doppelter Mail, doppeltem Termin |
| `Follow-ups.FU-ID` der Sequenz | `fu:<Angebot-ID>:fuN` | doppeltem Follow-up |
| `Zahlungen.Zahlungs-Ref` | Stripe-Rechnungs-ID | zweiter Rechnung zum selben Angebot |
| `Zahlungen.Stripe Event-ID` | ID des Stripe-Ereignisses | doppelter Buchung |
| `Stellenanzeigen.Anzeigen-Key` | `<quelle>:<id>`, bei TheirStack `<portal>:ts-<id>` | doppelter Anzeige |
| `Quell-Läufe.Lauf-ID` | `<quelle>:<run-id>` | doppeltem Lauf |
| `Leads.Reservierung` | Kennung des Dispatcher-Laufs (= Call-ID) | zwei Anrufen auf denselben Lead |
| `Kampagnen.Kampagnen-ID` | Großbuchstaben, Ziffern, Unterstrich, 3 bis 40 Zeichen | – (fester Schlüssel in Metadaten und Logs) |

Quelle: `schema.md`, Regeln 6, 12, 19 und 25, sowie die Verträge in [`docs/contracts/`](../contracts/).

## Der Lead: Status und Wähl-Steuerung

Ein Lead trägt drei Dinge, die man nicht verwechseln darf:

| Was | Felder | Bedeutung |
| --- | --- | --- |
| Verkaufsstand | `Status`, `Nächster Schritt` | Wo der Lead im Verkauf steht (`new` bis `fulfilled`, dazu `closed_lost`, `no_fit`, `dnc`, `inactive`). Ein Status wird nie zurückgestuft |
| Darf er angerufen werden? | `Eligibility Status`, `DNC`, `Wählbar`, `Kampagne` | Pflichtprüfung aus `lead-core` (`eligible`, `blocked`, `needs_review`), Sperrwunsch, Freigabe durch einen Menschen, Zuordnung zur Kampagne |
| Wann und wie oft? | `Versuche`, `Nächster Versuch`, `Letzter Versuch`, `Slot`, `Reserviert bis`, `Reservierung`, `Rückruf am`, `Neuanlauf am` (#629) | Steuerung der Wiederwahl ([ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md)) und der Reservierung ([ADR-0020](../adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)) |

Der Dispatcher wählt einen Lead nur, wenn alles zusammenkommt: `Wählbar` an, `DNC` aus, Telefon vorhanden, `Kampagne` gesetzt, `Eligibility Status` = `eligible` (oder `Testdaten`), kein Endstatus, Versuche unter der Grenze, nächster Versuch fällig, nicht reserviert. Die Formel steht im Node „Find eligible leads“ in [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts); die Regeln stehen in `schema.md` (Regeln 2, 3, 10, 19).

Alle Statuswerte: `schema.md`, Abschnitt „Status-Werte“.

## Config

`Config` hat je Einstellung eine Zeile mit `Schlüssel`, `Wert` und `Beschreibung`. Die Workflows lesen 74 Schlüssel (Zählung der Suche aus `test_config_keys.py` auf `main` `24751b8`; Aufteilung je Workflow in [03 Workflows](03-workflows.md)). Jeder Schlüssel, den ein Workflow liest, muss in `schema.md` im Abschnitt „Config-Schlüssel“ stehen; das prüft [`agent/tests/test_config_keys.py`](../../agent/tests/test_config_keys.py).

Die wichtigsten Schalter:

| Schlüssel | Wirkung |
| --- | --- |
| `dial_enabled` | Kill-Switch. Nur `true` lässt den Dispatcher wählen |
| `test_mode` | Alles außer `false` heißt Testbetrieb: nur Testdaten-Leads, Mails nur an Testdaten-Leads, Rechnungen nur für Testdaten |
| `max_parallel_calls`, `max_parallel_hard_limit` | Gewünschte und höchste Zahl gleichzeitiger Anrufe |
| `call_days`, `call_window_start`, `call_window_end`, `sperrtage` | Anrufzeiten |
| `max_attempts` und die `retry_*`-Schlüssel | Wiederwahl |
| `payment_enabled` | Nur `true` schaltet Rechnungen frei |
| `loeschung_aktiv` | Nur `true` leert Personendaten; sonst zählt „Löschfrist“ nur |

Welcher Workflow welchen Schlüssel liest, steht je Workflow in [03 Workflows](03-workflows.md). Bedeutung und Startwerte: `schema.md`, „Config-Schlüssel“.

## Zugriff

| Wer | Recht | Quelle |
| --- | --- | --- |
| n8n | Token nur für diese Base, lesen und schreiben (Credential „StepSales Airtable“) | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Credentials“ |
| Dashboard | zwei eigene Tokens: einer nur lesen, ein Schreib-Token (`AIRTABLE_WRITE_TOKEN`) nur für die Schalter und die Freigabe von Leads in Prüfung | [`dashboard/README.md`](../../dashboard/README.md) |
| Agent | kein Zugriff | [ADR-0011](../adr/0011-anrufablauf-und-dispatch-vertrag.md) |
| Menschen | Airtable-Oberfläche; für Kampagnen ein Airtable-Interface ([ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md)) | – |

Grenzen des Airtable-Tarifs (Datensätze je Base, Aufrufe je Monat, Anfragen je Sekunde) stehen im Kopf von `schema.md`. Die Anfragen je Sekunde teilen sich n8n und das Dashboard; deshalb fragt das Dashboard langsam und speichert zwischen ([`dashboard/README.md`](../../dashboard/README.md), „Schutz der Airtable-Base“).

## Personendaten

- Kontaktdaten kommen nur aus der Anzeige ([ADR-0014](../adr/0014-lead-pilot-quellen-und-berufsfilter.md), `schema.md` Regel 13). Das Feld `Hiring-Team (TheirStack)` ist nie ein Kontakt für den Anruf (Regel 26).
- Das `Fehler-Log` enthält keine Secrets, keine Gesprächsinhalte und keine Kontaktdaten, nur IDs (Regel 17).
- Leads ohne Kauf werden nach einer Frist geleert: Workflow „Löschfrist Leads“, [ADR-0026](../adr/0026-loeschfrist-leads-ueber-config.md). Nach einem Neuanlauf (Wiederansprache) beginnt die Frist neu (#629).
- Im Repo stehen keine echten Leads; Testdaten sind fiktiv und so benannt ([`AGENTS.md`](../../AGENTS.md) §7).

### Personendaten aus dem TheirStack-Import: wo sie liegen und was sie leert

Stand: Quelltext auf `main`, 2026-12-14 (#257). Was davon in n8n läuft, steht in [`n8n/workflows/README.md`](../../n8n/workflows/README.md). Die Fristen sind Platzhalter; sie entscheidet Denis (#153, #154, #258). Der Test `agent/tests/test_n8n_loeschfrist.py` schlägt fehl, wenn ein TheirStack-Import ein Feld in `Stellenanzeigen` schreibt, das hier keiner Regel zugeordnet ist.

| Ort | Inhalt | Was es leert | Offen |
| --- | --- | --- | --- |
| `Stellenanzeigen`: `TheirStack Datensatz` (Anhang) | Der ganze Datensatz von TheirStack als JSON-Datei: Anzeigentext, Firmendaten, `hiring_team` | „Löschfrist Leads“, zusammen mit dem Lead, an dem die Anzeige hängt. Hängen mehrere Leads daran, erst wenn alle geleert sind | Anzeigen ohne Lead bleiben (#153; der Lauf zählt sie). Eine Anzeige an einem Kunden bleibt (Entscheidung von Denis, 2026-12-10) |
| `Stellenanzeigen`: `Hiring-Team (TheirStack)` | Je Person Name, Rolle, LinkedIn-Adresse | wie oben, im selben Schritt | wie oben |
| `Leads`: `TheirStack Datensatz (Anzeige)`, `Hiring-Team (Anzeige)` | Nachschlagefelder, zeigen den Inhalt der Anzeige | keine eigene Regel nötig: leer, sobald die Anzeige geleert ist | – |
| `Stellenanzeigen`: `Anzeigentext`, `Kontakt Name`, `Kontakt Rolle`, `Kontakt Telefon`, `Kontakt E-Mail` | Text der Anzeige und der Ansprechpartner daraus. Keine Felder von TheirStack: Apify füllt dieselben | noch keine Regel | Fristen je Anzeige: #153 |
| `Stellenanzeigen`: `Anzahl Anzeigen 30 Tage`, `Anzahl Anzeigen Stand` (#499, Felder noch nicht angelegt) | Firmenzahl aus TheirStack und Abrufdatum, keine Personendaten | keine Regel nötig (Firma bleibt) | – |
| `Leads`: `Ansprechpartner`, `Rolle`, `E-Mail`, `Telefon`, `Notizen Team`, `Prüfung Notiz`, `Prüfung Voice Control`, Rechnungsempfänger und Rechnungsanschrift | Kontakt des Leads, aus der Anzeige übernommen oder im Gespräch erfasst | „Löschfrist Leads“ (bei DNC bleibt `Telefon`) | Frist: #154 |
| `Anrufe`: `Anrufer-Nummer`, `Zusammenfassung`; `Follow-ups`: `Empfänger` | Nummer bei eingehenden Anrufen, Inhalt des Gesprächs, Adresse der Mail | „Löschfrist Leads“ mit derselben Frist wie der Lead (#640) | – |
| n8n-Data-Table „StepSales TheirStack-Puffer“, Spalte `body` | Zustellungen des Webhooks im Wortlaut, also der ganze Datensatz mit Anzeigentext und `hiring_team` | „TheirStack-Import“, Node „Puffer aufräumen“: verarbeitete Ereignisse älter als `Config.theirstack_puffer_tage` | Ohne Wert wird nichts gelöscht; die Frist ist offen (#258). Nicht verarbeitete Ereignisse bleiben. `job.closed` bleibt immer (enthält nur ID und Datum) |
| Ausführungsdaten in n8n | Was die Imports und „Löschfrist Leads“ in einem Lauf gelesen und geschrieben haben. Dazu der Inhalt der TheirStack-Felder in den Lese-Nodes ohne feste Feldliste (sieben auf `Leads` mit den zwei Nachschlagefeldern, einer auf `Stellenanzeigen`) und in den Antworten von Airtable auf das Schreiben eines Leads (Agent-Tools, Dispatcher, Inbound, Leads aus Firmen, Mail senden, Zahlung; Liste in [`airtable/schema.md`](../../airtable/schema.md), „Feldlisten geprüft“, #252). Kein Node reicht sie weiter | nichts im Quelltext | Aufbewahrung in n8n nicht geprüft; mögliche Abhilfen in der README, Abschnitt „Löschfrist erfasst die TheirStack-Felder“. Entscheidung bei Denis |
| Verlauf eines Datensatzes in Airtable | frühere Feldwerte | nichts im Quelltext | Wie lange Airtable den Verlauf und geleerte Anhänge behält, ist nicht geprüft ([ADR-0026](../adr/0026-loeschfrist-leads-ueber-config.md), „Konsequenzen“) |

In `Firmen` und `Quell-Läufe` legt der TheirStack-Import kein neues Feld mit Personendaten an. `Firmen.Telefone` und `Firmen.Signal-Belege` füllt er wie der Apify-Import aus dem Anzeigentext. Für die Firma gibt es keine Löschregel („die Firma bleibt“, ADR-0026); ob eine Nummer dort die Durchwahl einer einzelnen Person ist, prüft kein Workflow.
