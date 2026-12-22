# 06 Kampagnen

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** [ADR-0028](../adr/0028-kampagnen-modell.md), [ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md), [`airtable/schema.md`](../../airtable/schema.md) (Abschnitt „Kampagnen“) und der Quelltext auf `main`, Commit `cb51c8f`: [`campaign.py`](../../agent/src/stepsales_agent/campaign.py), [`prompts.py`](../../agent/src/stepsales_agent/prompts.py), [`inbound.py`](../../agent/src/stepsales_agent/inbound.py) (#210, #214), [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts) (#212), [`agent-tools.ts`](../../n8n/workflows/src/agent-tools.ts) (#213), [`inbound.ts`](../../n8n/workflows/src/inbound.ts) (#214), [`lead-core.js`](../../n8n/workflows/src/lib/lead-core.js) und [`leads-aus-firmen.ts`](../../n8n/workflows/src/leads-aus-firmen.ts) (#215, #216).
- **Nicht geprüft:** Ob dieser Stand auf LiveKit läuft, und was die Workflows in n8n im Einzelnen enthalten. Stand der Übernahme am 2026-12-14 laut [`n8n/workflows/README.md`](../../n8n/workflows/README.md) und [`docs/runbooks/deploy.md`](../runbooks/deploy.md): In n8n gespeichert und inaktiv sind der Dispatcher mit den Kampagnen-Regeln (#212, seit 2026-12-11) und „Leads aus Firmen“ mit Zuordnung und Lead-Regeln (#215, #216); der „Tagesbericht“ je Kampagne ist veröffentlicht (#223). **Nur Quelltext** sind weiter: Aktionen in „Agent-Tools“ (#213), Kampagne im „Inbound“ (#214), Mail-Vorlagen und Follow-ups je Kampagne (#231), der Kampagnen-Import (#245). Auf LiveKit ist kein Deploy mit dem Kampagnen-Teil eingetragen. Die Übernahme ist Ticket #281. In n8n am 2026-12-14 gelesen (Liste der Workflows, nur lesend): Dispatcher und „Leads aus Firmen“ inaktiv; „Agent-Tools“, „Inbound“, „Mail senden“ und „Follow-up-Sequenz“ zuletzt vor dem 2026-12-10 geändert. In Airtable am 2026-12-14 gelesen: zwei Kampagnen, beide im Status „Entwurf“; `Leitfäden` und `Aktionen` ohne Datensatz.

[Zurück zum Inhalt](README.md)

## Die Idee

Eine neue Kampagne soll ein Datensatz sein, kein Deploy. Deshalb gibt es drei Schichten ([ADR-0028](../adr/0028-kampagnen-modell.md)):

| Schicht | Inhalt | Ort |
| --- | --- | --- |
| Basis | Wer die Agentin ist und wie sie verkauft. Pflichtregeln. Tools. Kein Produkt, keine Preise | Code ([`prompts.py`](../../agent/src/stepsales_agent/prompts.py)) |
| Kampagne | Produkt, Leitfaden, Lead-Regel, Aktionen, Zeitraum, Priorität, Grenzen | Airtable |
| Lead | Firma, Anzeige, Verlauf | Airtable |

Es bleiben dieselben Agents. Ein Lead gehört zu genau einer Kampagne.

## Die vier Tabellen

| Tabelle | Ein Datensatz ist | Wichtigste Felder |
| --- | --- | --- |
| `Kampagnen` | eine Kampagne | `Kampagnen-ID`, `Status`, `Produkt`, `Ziel`, `Start`, `Ende`, `Priorität`, `Anteil Leitungen %`, `Tageslimit Anrufe`, `Rechtsgrundlage`, `Inbound-Bezug`, `Inbound-Hinweise` |
| `Leitfäden` | das Vorgehen der Agentin für einen Fall (`Einsatz`) | `Einsatz`, `Ziel`, `Einstieg`, `Fragen`, `Positionierung`, `Einwände`, `Verboten`, `Rabatt-Modus`, `Version`, `Status` |
| `Lead-Regeln` | eine Regel, welche Firmen in die Kampagne kommen und wie gesucht wird | `Quellen`, Alter der Anzeige von und bis, Firmengröße von und bis, `Max Anzeigen je Firma`, `Zusätzliche Ausschlüsse`, `Lieferant`, `Limit Anzeigen je Lauf`, `Scraping aktiv` |
| `Aktionen` | ein benannter Rabatt mit Zeitraum | `Prozent`, `Art`, `Gültig von`, `Gültig bis`, `Gilt für`, `Priorität`, `Info für die Agentin` |

Alle Felder mit Typ, Werten und Zweck: [`schema.md`](../../airtable/schema.md), Abschnitt „Kampagnen“. Verknüpfungen: [02 Datenmodell](02-datenmodell.md).

## Der Weg im Bild

```mermaid
flowchart TB
  subgraph AT["Airtable"]
    K[("Kampagnen")]
    LF[("Leitfäden")]
    LR[("Lead-Regeln")]
    AK[("Aktionen")]
    LE[("Leads")]
  end
  LAF["Leads aus Firmen<br/>ordnet die Kampagne zu"]
  DISP["Dispatcher<br/>wählt Leitfaden und Aktionshinweis"]
  AG["Agent<br/>prüft campaign, baut den Prompt"]
  TOOLS["Agent-Tools<br/>rechnet Rabatt aus der Aktion"]
  INB["Inbound<br/>liefert kampagne nach der Zuordnung"]

  K --> LAF
  LR --> LAF
  LAF -->|"Leads.Kampagne"| LE
  LE --> DISP
  K --> DISP
  LF --> DISP
  AK --> DISP
  DISP -->|"campaign in den Metadaten"| AG
  AG -->|"create_offer"| TOOLS
  AK --> TOOLS
  K --> INB
  LF --> INB
  AK --> INB
  INB -->|"kampagne im Tool-Ergebnis"| AG
```

## 1. Wie ein Lead in eine Kampagne kommt

Workflow „Leads aus Firmen“, Funktion `pickCampaign` in [`lead-core.js`](../../n8n/workflows/src/lib/lead-core.js) (#215, #216).

Eine Kampagne nimmt einen Lead, wenn beides stimmt:

1. **Die Kampagne ist offen:** `Status` = `Aktiv` (`Test` nur für Testdaten), `Start` erreicht, `Ende` nicht vorbei.
2. **Mindestens eine aktive Lead-Regel passt zur Firma:**
   - Der Firmenname trifft keinen der zusätzlichen Ausschlüsse der Regel.
   - Die Zahl der Anzeigen liegt nicht über `Max Anzeigen je Firma`.
   - Die bekannte Firmengröße liegt im Bereich der Regel.
   - `Quellen` ist leer oder enthält die Quelle einer Anzeige, die noch online ist.
   - Das Alter der neuesten Anzeige liegt zwischen „von“ und „bis“. „bis“ zählt heute, „von“ mit „Anrufbar Tage nach Abruf“ am Tag des letzten Abrufs.

Passen mehrere Kampagnen, gewinnt die kleinste `Priorität` (1 = zuerst, leer = zuletzt), danach die `Kampagnen-ID`.

Weitere Regeln:

- **Ein Lead wechselt jederzeit nach Priorität** (Entscheidung Denis, 2026-12-22, #215; Quelltext, noch nicht in n8n), auch mit offenem Angebot oder Rückruf. Nicht bei DNC, laufendem Anruf, laufendem Kauf oder abgeschlossenem Lead.
- **Ist die Anzeige zu alt, scheidet der Lead aus** (`anzeige_zu_alt`; dieselbe Entscheidung) oder wechselt in eine Kampagne, die passt. Vereinbarte Rückrufe, Zweittermine und offene Angebote bleiben (Annahme). Einzelheiten: [README](../../n8n/workflows/README.md), „Kampagnenwechsel und Höchstalter der Anzeige“.
- **Passt keine Kampagne, bleibt `Leads.Kampagne` leer.** Der Dispatcher wählt den Lead dann nicht.
- **Die Regel liefert die Werte für die Pflichtprüfung.** Größe, Höchstzahl der Anzeigen, Alter und zusätzliche Ausschlüsse kommen aus der Regel; fehlt ein Wert, gilt die Vorgabe aus `lead-core.js`. Die verwendete Regel steht am Ende von `Leads.Regel-Version`.
- **Für alle Kampagnen gleich und nicht je Regel änderbar:** DNC, frühere Ablehnung, die harten Ausschlüsse (rechtsnah, öffentlich, Konzern, Personaldienstleister), die Sperrliste, die erlaubten Quellen, Sprache Deutsch, „aktiv am Rekrutieren“ (`schema.md`, Abschnitt `Lead-Regeln`), und dass Anzeigen für Ausbildung, Praktikum, duales Studium, Werkstudenten, Trainees und Abschlussarbeiten zu keinem neuen Lead führen (#320; Quelltext, noch nicht in n8n).

Das Feld `Lieferant` der Regel sagt, über wen die Anzeigen abgerufen werden (`theirstack` oder `apify`). Es ist nicht die Quelle: Die Quelle bleibt das Portal ([ADR-0030](../adr/0030-theirstack-als-lieferant.md)).

## 2. Wie der Dispatcher eine Kampagne wählt

Node „Select calls“ in [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts) (#212). Ein Lead wird nur gewählt, wenn alle Punkte stimmen:

| Prüfung | Regel |
| --- | --- |
| Lead hat eine Kampagne | Leads ohne `Kampagne` liest der Dispatcher gar nicht |
| Die Kampagne läuft heute | `Status` = `Aktiv` (`Test` nur für Testdaten-Leads), `Start` erreicht, `Ende` nicht vorbei (Tag in `Config.timezone`), `Rechtsgrundlage` gesetzt |
| Die Kampagne ist gültig | `Kampagnen-ID` im richtigen Format, `Kampagne` und `Produkt` vorhanden und nicht zu lang |
| Es gibt einen gültigen Leitfaden | `Status` = `Aktiv` (`Test` nur für Testdaten), alle Pflichtfelder da, keine Grenze überschritten, `Einwände` im Format `Einwand => Antwort`, `Rabatt-Modus` leer, `nie_als_einstieg` oder `aktion_darf_genannt_werden` |
| Die Grenzen der Kampagne sind nicht erreicht | `Anteil Leitungen %` (Anteil an den Leitungen, abgerundet, bei einem Anteil über 0 mindestens eine) und `Tageslimit Anrufe` |

Welcher Leitfaden: der mit dem `Einsatz`, der zu `Leads.Strategie` passt, sonst `standard`. Bei mehreren gewinnt die höchste `Version`.

| `Leads.Strategie` | `Leitfäden.Einsatz` |
| --- | --- |
| `default_v1` | `standard` |
| `indeed_v1` | `indeed` |
| `stepstone_v1` | `stepstone` |
| `jobboard_generic_v1` | `jobboerse` |
| `regional_v1` | `regional` |
| `career_page_v1` | `karriereseite` |
| `multi_source_v1` | `mehrere_quellen` |

Die Grenzen (Längen, Zahl der Einträge, Format) sind dieselben wie im Agent. Was der Agent ablehnen würde, wählt der Dispatcher nicht. Ein Leitfaden mit ungültigen Feldern wird still übergangen; eine Meldung dafür gibt es laut README noch nicht.

Der Dispatcher schreibt am Anruf fest, womit gewählt wurde: `Anrufe.Kampagne`, `Anrufe.Strategie` = `<Kampagnen-ID>/<Einsatz>`, `Anrufe.Prompt-Version` = Version des Leitfadens, nach „+“ die Textversion der Kampagne (#224): eine Kennung, die n8n aus dem Wortlaut von `Produkt`, `Ziel` und dem Hinweis der Aktion rechnet ([`STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md), Abschnitt 6).

## 3. Wie die Kampagne zur Agentin kommt

**Ausgehend.** Der Dispatcher legt die Kampagne als Feld `campaign` in die Dispatch-Metadaten ([`dispatch-metadata.md`](../contracts/dispatch-metadata.md)). Der Agent liest Airtable nicht selbst.

`parse_campaign` in [`campaign.py`](../../agent/src/stepsales_agent/campaign.py) prüft:

| Feld | Grenze |
| --- | --- |
| `id` | Großbuchstaben, Ziffern, Unterstrich, 3 bis 40 Zeichen |
| `name`, `leitfaden.name` | höchstens 120 Zeichen |
| `produkt`, `ziel`, `aktionshinweis`, `leitfaden.ziel`, `.einstieg`, `.positionierung` | höchstens 600 Zeichen |
| `leitfaden.fragen`, `.verboten`, `.einwaende` | höchstens 8 Einträge zu je 300 Zeichen |
| `leitfaden.version` | Buchstaben, Ziffern, Punkt, Unterstrich, Bindestrich, höchstens 40 Zeichen |
| `leitfaden.einsatz` | einer der sieben Werte oben |
| `leitfaden.rabatt_modus` | `nie_als_einstieg` (Standard) oder `aktion_darf_genannt_werden` (#229) |

**Fail-closed:** Fehlt `campaign` bei einem ausgehenden Anruf oder ist ein Feld ungültig oder zu lang, wählt der Agent nicht. Zu lange Texte werden nicht still gekürzt.

Danach baut `campaign_block` in [`prompts.py`](../../agent/src/stepsales_agent/prompts.py) den Abschnitt `# Kampagne` des Prompts. Die Texte aus Airtable sind Anweisungen des Owners. Sie werden trotzdem auf eine Zeile ohne Strukturzeichen gebracht, damit sie keine Überschriften des Basis-Prompts vortäuschen. Der Block sagt ausdrücklich, dass alle Regeln des Basis-Prompts weiter gelten und vorgehen. Die vier Verbote für alle Kampagnen (`COMMON_PROHIBITED`) hängt der Code immer an.

**Eingehend.** Die Metadaten tragen kein `campaign`. Nach der Zuordnung des Anrufers liefern `lookup_caller` und `link_inbound_call` das Feld `kampagne` im selben Format, dazu `inbound_bezug` und `inbound_hinweise` ([`inbound-webhook.md`](../contracts/inbound-webhook.md)). Ungültig oder leer heißt: neutraler Inbound-Ablauf, kein Abbruch, denn der Kunde hat selbst angerufen. Bei DNC gibt es keinen Kampagnen-Block.

**Web-Test.** Der Browser-Test nutzt keinen Datensatz aus Airtable, sondern den Entwurf von Kampagne 1 aus dem Code (`strategies.campaign_from_strategy`).

## Aktionen

Eine Aktion ist ein benannter Rabatt mit Zeitraum. Sie wirkt an zwei Stellen.

**Als Hinweis an die Agentin** (Dispatcher und Inbound): Der Text aus `Info für die Agentin` der passenden Aktion kommt als `aktionshinweis` in den Kampagnen-Block. Hier zählen nur die Ebenen `portal` und `kampagne`. Der Hinweis enthält keine Preise.

**Beim Rechnen** (`create_offer` und `kanaele_empfehlen`, Funktion `pickAktion` in [`agent-tools.ts`](../../n8n/workflows/src/agent-tools.ts), #213):

- Eine Aktion kommt in Frage, wenn sie `Aktiv` ist, zur Kampagne des Leads gehört, am Tag des Anrufs im Zeitraum liegt und ihr `Prozent` größer 0 und höchstens der Deckel ist. Der Deckel ist die Rabattgrenze des Pakets (`Pakete.Max Rabatt`, leer → `Config.default_max_rabatt_prozent`). Für Kanal-Angebote gilt seit #460 keine Aktion.
- Passen mehrere, gewinnt die speziellste Ebene: `angebot`, `kanal`, `kanal_art`, `portal`, `kampagne`. Danach die kleinste `Priorität`, dann der Name.
- `fester_aktionsrabatt`: Der Rabatt ist immer der Wert der Aktion. Der Wert der Agentin zählt nicht.
- `verhandlungsrabatt_bis`: Die Aktion ersetzt die Obergrenze. Die Agentin braucht weiter eine Begründung.
- Mit Aktion setzt n8n `Angebote.Aktion` und `Angebote.Kampagne`. Das Angebot gilt höchstens bis zum Ende der Aktion.
- Die Agentin bekommt nur Name, Prozent und „gültig bis“, nie die Regel.

Alle Regeln: [`tools-webhook.md`](../contracts/tools-webhook.md), Abschnitt „Aktionen“. Die fachliche Leitplanke „nie Rabatt als Einstieg“ gilt weiter, außer der Leitfaden hat `Rabatt-Modus` = `aktion_darf_genannt_werden` und es gilt eine Aktion ([`AGENTS.md`](../../AGENTS.md) §5, #229).

## Status einer Kampagne und eines Leitfadens

| Status | Kampagne | Leitfaden |
| --- | --- | --- |
| `Entwurf` | nimmt keine Leads, wird nicht gewählt | wird nicht verwendet |
| `Test` | nur für Leads mit `Testdaten` | nur für Leads mit `Testdaten` |
| `Aktiv` | nimmt Leads und wird gewählt | geht an echte Anrufe |
| `Pausiert`, `Beendet` | wird nicht gewählt; Inbound läuft neutral | – |
| `Archiv` | – | wird nicht verwendet |

Ein neuer oder geänderter Leitfaden ist eine Änderung am Prompt. Er folgt [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md): erst `Test` mit den Szenarien, dann `Aktiv` ([ADR-0022](../adr/0022-tester-coach-und-aenderungsregeln.md)). Was in welchem Status geändert werden darf, welche Szenarien Pflicht sind und was vor „Aktiv“ erledigt sein muss: [`docs/kampagnen/STATUS-REGELN.md`](../kampagnen/STATUS-REGELN.md) (#224).

## Was ohne Deploy wirkt und was nicht

| Änderung | Wirkt |
| --- | --- |
| Wortlaut eines Leitfadens, Aktion, Grenzen, Status oder Zeitraum einer Kampagne | ab dem nächsten Anruf, ohne Deploy |
| Neue Art von Feld, neue Regel im Basis-Prompt, neuer Wert für `Einsatz` oder `Rabatt-Modus` | braucht Code, Tests, Deploy und die Übernahme nach n8n |

Agent und Dispatcher müssen zusammenpassen. Ein Agent mit Kampagnen-Code wählt nicht, solange der Dispatcher kein `campaign` sendet. Die vier Kombinationen und die Reihenfolge der Übernahme stehen in [`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“.

## Verwaltung

Entschieden in [ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md):

| Wo | Was |
| --- | --- |
| Airtable-Interface | Inhalte pflegen: Kampagnen, Leitfäden, Lead-Regeln, Aktionen, Leads |
| „Voice Control“ = Dashboard `vc.activi.io` | Steuerung über alle Systeme: Wählbetrieb, Leitungszahl, Kampagne pausieren, Scraping |

Stand des Quelltexts bei Commit `cb51c8f`: Das Dashboard liest nur und hat keine Schalter. Seit PR #294 (#221, nach `cb51c8f` auf `main`) gibt es vier Schalter: [`dashboard/src/control.ts`](../../dashboard/src/control.ts) nimmt `POST /api/control` an (Wählbetrieb ausschalten, Leitungszahl, Kampagne pausieren und fortsetzen, Scraping je Lead-Regel), mit Nachfrage, Protokoll im Fehler-Log und eigenem Schreib-Token; alle anderen Adressen lesen weiter nur. Seit PR #363 (#360) gibt es einen fünften Schalter, „Hormon-Modul der Agentin“ (`Config.hormones_enabled`); laut Runbook ist das Dashboard seit dem 2026-12-14 mit allen fünf Schaltern deployt und der Schreib-Token gesetzt. Ob ein Schalten klappt, ist dort nicht belegt. Einrichtung und Grenzen: [`dashboard.md`](../runbooks/dashboard.md), „Stufe 3“. Das Runbook zum Airtable-Interface, [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md), kam mit PR #291 nach Commit `cb51c8f` auf `main`.

## Eine neue Kampagne aufnehmen

Der Ordner [`docs/kampagnen/`](../kampagnen/README.md) enthält die Checkliste aller Fragen ([`AUFNAHME.md`](../kampagnen/AUFNAHME.md)), eine Vorlage und ein Schema für die Aufnahme-Datei. Ein Skill führt durch die Fragen und erzeugt die Datei. Den Import der Datei nach Airtable gibt es seit #245 als Quelltext ([03 Workflows](03-workflows.md#kampagnen-import)); in n8n ist er laut README nicht angelegt, deshalb wird weiter von Hand angelegt. Er legt nur Entwürfe an und schaltet nichts ein.

## Offen

Nicht entschiedene Punkte stehen in [ADR-0028](../adr/0028-kampagnen-modell.md), Abschnitt „Offen“ (unter anderem: Aktion über 10 %, Rechtsgrundlage für ältere Anzeigen, Rufnummer je Kampagne), und in `schema.md`, „Offen und Annahmen“.

## Tests

| Thema | Test in [`agent/tests/`](../../agent/tests/) |
| --- | --- |
| Prüfung von `campaign` im Agent und Kampagnen-Block im Prompt | `test_campaign.py`, `test_strategies.py` |
| Kampagne im Dispatcher | `test_n8n_dispatcher_kampagne.py` |
| Kampagne im Inbound; Auswahl-Code gleich dem Dispatcher | `test_n8n_inbound_kampagne.py`, `test_inbound.py` |
| Regeln je Status gegen Dispatcher und Inbound; Szenarien-Kapitel nennt nur vorhandene Tests (#224) | `test_kampagnen_status_regeln.py` |
| Hinweise „… ohne Testlauf“ im Tagesbericht (#224) | `test_n8n_tagesbericht_testlauf.py` |
| Aktionen im Angebot | `test_n8n_aktionen.py` |
| Zuordnung am Lead und Lead-Regeln | `test_lead_campaign.py`, `test_lead_rules.py` |
| Tabellen in `schema.json` gegen Code und Aufnahme-Datei | `test_kampagnen_schema.py`, `test_kampagne_vorlage.py` |
