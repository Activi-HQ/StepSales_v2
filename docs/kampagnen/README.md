# Kampagnen: Aufnahme und Skill „Neue Kampagne“

- **Stand:** 2026-12-09, Entwurf 0.1 (Issue #244); Import als Quelltext seit 2026-12-10 (Issue #245). Modell und Entscheidungen: [ADR-0028](../adr/0028-kampagnen-modell.md), Epic #207.
- **Zweck:** Für jede neue Kampagne wird dasselbe abgefragt. Das Ergebnis ist eine Datei, aus der die Kampagne angelegt wird.

StepSales ist das ganze System. Eine Kampagne ist darin ein Verkaufsprojekt mit eigenen Lead-Regeln, eigenem Leitfaden und eigenen Aktionen. Die Agents bleiben dieselben.

## Was hier liegt

| Datei | Wofür |
| --- | --- |
| [`AUFNAHME.md`](AUFNAHME.md) | Checkliste aller Fragen in zwölf Gruppen. Je Frage: Feld, Pflicht oder optional, und was das System heute schon je Kampagne kann. |
| [`kampagne.vorlage.json`](kampagne.vorlage.json) | Vorlage zum Ausfüllen, nur mit Beispielwerten. |
| [`kampagne.schema.json`](kampagne.schema.json) | Schema, gegen das eine ausgefüllte Datei geprüft wird. |
| [`../../.claude/skills/stepsales-neue-kampagne/SKILL.md`](../../.claude/skills/stepsales-neue-kampagne/SKILL.md) | Der Skill: führt durch die Fragen und erzeugt die Datei. |
| [`../../agent/tests/test_kampagne_vorlage.py`](../../agent/tests/test_kampagne_vorlage.py) | Test: Die Vorlage erfüllt das Schema; das Schema lehnt Gefährliches ab. |
| [`../contracts/kampagnen-import.md`](../contracts/kampagnen-import.md) | Vertrag des Imports (#245): Aufruf, Antworten, Fehlerarten, Protokoll, Abbruch. |
| [`PAKETE-PLAN.md`](PAKETE-PLAN.md) | Plan für die Pakete für AI-Agents (#239): Bestand, Inhalt, Format je Plattform, Varianten, offene Entscheidungen. Nichts davon ist gebaut. |
| [`STATUS-REGELN.md`](STATUS-REGELN.md) | Regeln je Status (#224): wer in `Entwurf`, `Test`, `Aktiv`, `Pausiert`, `Beendet` gewählt wird, was geändert werden darf, Pflichttests für einen Leitfaden, Liste vor dem Wechsel auf „Aktiv“, was das System durchsetzt und was nur gemeldet wird. |

## Der Skill „stepsales-neue-kampagne“

### Was er tut

1. Fragt Gruppe für Gruppe ab, was für die Kampagne nötig ist: Grunddaten, Auftritt, Produkt und Abschluss, Zielgruppe und Lead-Regeln, Leitfaden, Rückruf, Aktionen, Anrufregeln, Mails, Test und Freigabe, Erfolg.
2. Sagt bei jeder Gruppe, was heute für alle Kampagnen gleich ist, und fragt nur nach Abweichungen.
3. Erzeugt die Aufnahme-Datei als JSON und eine Liste der offenen Punkte.

### Was er nicht tut

- Er legt nichts in Airtable an, startet kein Scraping und keinen Anruf.
- Er erfindet nichts: Preise, Rabatte, Rufnummern, Rechtsgrundlagen und Firmennamen kommen nur von der Person. Fehlendes bleibt leer und steht unter `offene_punkte`.
- Er berät nicht zur Rechtsgrundlage.

### Wo er verfügbar ist

| Umgebung | Wie |
| --- | --- |
| Claude Code in diesem Repo | Der Skill liegt unter `.claude/skills/` und steht jeder Session in diesem Repo zur Verfügung. Kein Installieren nötig. |
| Claude-App (Chat) | Als eigener Skill gespeichert; die Datei `SKILL.md` aus diesem Repo ist die Quelle. Sie enthält den Aufbau der Datei selbst, falls das Repo nicht vorliegt. |
| Installierbares Paket für Claude | geplant: #240 |
| ChatGPT und Codex | geplant: #241 |
| Hermes | geplant: #242 |

Der Plan für die Pakete (ein Inhalt, drei Verpackungen) steht in [`PAKETE-PLAN.md`](PAKETE-PLAN.md) (#239); die Entscheidungen darin sind offen. Bis dahin gilt: Die Fassung im Repo ist die Quelle. Wer die Fassung in der Claude-App ändert, zieht das Repo per PR nach, und umgekehrt.

### So wird er benutzt

In einer Session sagen, dass eine neue Kampagne angelegt oder vorbereitet werden soll, zum Beispiel: „Neue Kampagne für StepSales aufnehmen“. Der Skill stellt die Fragen. Am Ende steht die Datei.

Ablegen der fertigen Datei: als Anhang an der Kampagne in Airtable (Entscheidung Denis, 2026-12-22, #245). Das macht der Import; das Feld `Kampagnen.Aufnahme-Datei` ist seit dem 2026-12-22 angelegt, der Workflow noch nicht in n8n. Die Datei enthält keine Secrets, kann aber Geschäftsdaten enthalten (Preise, Rabatte): nicht ins Repo legen.

## Vom Ergebnis zur Kampagne

| Schritt | Stand |
| --- | --- |
| Aufnahme-Datei erzeugen | geht (dieser Skill) |
| Datei gegen das Schema prüfen | Regeln im Skill; der Test im Repo prüft die Vorlage. Der Import prüft jede Datei selbst, mit demselben Schema |
| Kampagne automatisch in Airtable anlegen | **Quelltext da, in n8n nicht angelegt, nie gelaufen** (#245): Workflow „StepSales – Kampagnen-Import“, `n8n/workflows/src/kampagnen-import.ts`. Die Übernahme nach n8n, das Credential und jeder Schreiblauf brauchen je ein „bestätige“ von Denis. Bis dahin wird von Hand angelegt |
| Import aus dem Airtable-Interface oder aus Voice Control auslösen | **nicht gebaut.** Der Import hat einen Eingang (Webhook mit eigenem Secret); ein Knopf, der ihn aufruft, fehlt in beiden (#220, #221) |
| Leitfaden freigeben (Version, Status), Aktion und Lead-Regel einschalten, Rechtsgrundlage setzen | von Hand im Airtable-Interface; der Import setzt nichts davon |
| Kampagne testen und auf „Aktiv“ stellen | von Hand, nach [`STATUS-REGELN.md`](STATUS-REGELN.md) und `docs/testing/CHANGE-RULES.md`; Szenarien KA01 bis KA08 in `docs/testing/SCENARIOS.md` (#224). Kein Szenario ist gelaufen |

Der Import legt immer nur einen Entwurf an. Das Schema erzwingt `kampagne.status = "Entwurf"` und `lead_regel.scraping.aktiv = false`.

## Der Import (#245)

Vertrag mit allen Antworten: [`docs/contracts/kampagnen-import.md`](../contracts/kampagnen-import.md). Stand im Betrieb: [`n8n/workflows/README.md`](../../n8n/workflows/README.md), Abschnitt „Nur Quelltext: Kampagnen-Import“.

### Ablauf in einfachen Worten

1. **Prüfen.** Die Datei wird gegen `kampagne.schema.json` geprüft. Bei einem Fehler wird nichts gelesen und nichts geschrieben; die Antwort nennt je Fehler das Feld und die Art, nie den Inhalt.
2. **Zeigen.** Ohne weiteren Schalter zeigt die Antwort, was angelegt würde („nur prüfen“). Geschrieben wird nur mit `nur_pruefen` = `false` und nur, wenn Denis oder Adel als Auslöser genannt ist.
3. **Anlegen.** Kampagne, Leitfäden, eine Lead-Regel und Aktionen, alle mit der Kampagne verknüpft; die Datei hängt an der Kampagne. Alles ist ohne Wirkung: Kampagne und Leitfaden stehen auf „Entwurf“, Aktion und Lead-Regel sind nicht aktiv, Scraping ist aus.
4. **Protokoll.** Eine Zeile im Fehler-Log (wer, wann, welche Datei) und eine Notiz an der Kampagne.

Gibt es die Kampagnen-ID schon, schreibt der Import nichts und sagt das. Mit der ausdrücklichen Wahl `fehlendes_ergaenzen` legt er nur an, was fehlt, und füllt nur leere Felder. Er überschreibt nichts und löscht nichts. Eine Kampagne, die nicht mehr auf „Entwurf“ steht, ändert er nie.

### Was der Import schreibt

| Aus der Datei | Nach Airtable | Anmerkung |
| --- | --- | --- |
| `kampagne.name`, `.id`, `.ziel`, `.verantwortlich`, `.start`, `.ende`, `.prioritaet` | `Kampagnen`: `Kampagne`, `Kampagnen-ID`, `Ziel`, `Verantwortlich`, `Start`, `Ende`, `Priorität` | `Status` immer `Entwurf` |
| `produkt.beschreibung` | `Kampagnen.Produkt` | |
| `anrufregeln.anteil_leitungen_prozent`, `.tageslimit_anrufe` | `Kampagnen`: `Anteil Leitungen %`, `Tageslimit Anrufe` | nur ganze Zahlen |
| `inbound.bezug`, `.hinweise` | `Kampagnen`: `Inbound-Bezug`, `Inbound-Hinweise` | ein Hinweis je Zeile |
| `leitfaeden[]`: `name`, `ziel`, `einstieg`, `fragen`, `positionierung`, `verboten`, `rabatt_modus` | `Leitfäden`: `Leitfaden`, `Ziel`, `Einstieg`, `Fragen`, `Positionierung`, `Verboten`, `Rabatt-Modus` | Listen: ein Eintrag je Zeile. `Status` immer `Entwurf`; `Version` und Freigabe bleiben leer |
| `leitfaeden[].portal` | `Leitfäden.Einsatz` | leer = `standard`; sonst muss der Text einer der Auswahlwerte sein (`indeed`, `stepstone`, `jobboerse`, `regional`, `karriereseite`, `mehrere_quellen`), Groß- und Kleinschreibung egal |
| `leitfaeden[].einwaende[]` | `Leitfäden.Einwände` | je Zeile `Einwand => Antwort`, höchstens 8 Zeilen zu je 300 Zeichen |
| `lead_regel`: `quellen`, `suchbegriffe`, `region`, `anzeige_alter_tage`, `anrufbar_tage_nach_abruf`, `firmengroesse`, `max_anzeigen_je_firma`, `zusaetzliche_ausschluesse` | `Lead-Regeln`: `Quellen`, `Suchbegriffe`, `Region`, `Anzeige Alter von/bis Tage`, `Anrufbar Tage nach Abruf` (leer = nicht geschrieben), `Firmengröße von/bis`, `Max Anzeigen je Firma`, `Zusätzliche Ausschlüsse` | eine Regel je Datei, Name `<Kampagnen-ID> – Lead-Regel`. `Aktiv` immer aus. `quellen` nur Werte, die Airtable kennt |
| `lead_regel.scraping`: `limit_anzeigen_je_lauf`, `kostendeckel_usd_je_lauf`, `kostendeckel_usd_je_monat`, `zeitplan` | `Lead-Regeln`: `Limit Anzeigen je Lauf`, `Kostendeckel USD je Lauf`, `Kostendeckel USD je Monat`, `Zeitplan` | `Scraping aktiv` immer aus. `Lieferant` bleibt leer |
| `aktionen[]`: `name`, `info_fuer_agentin`, `prozent`, `art`, `gueltig_von`, `gueltig_bis`, `gilt_fuer.ebene` | `Aktionen`: `Aktion`, `Info für die Agentin`, `Prozent`, `Art`, `Gültig von`, `Gültig bis`, `Gilt für` | `Aktiv` immer aus. Der Import prüft keine Rabattregel; wie viel Rabatt erlaubt ist, steht nur in Airtable |
| `aktionen[].gilt_fuer.wert` | `Aktionen.Portal` (Ebene `portal`) oder `Aktionen.Kanal-Art` (Ebene `kanal_art`) | Ebene `kanal` und `angebot`: Die Verknüpfung zu `Kanäle` bzw. `Pakete` setzt ein Mensch; ohne sie passt die Aktion auf kein Angebot |

### Was danach nur in der Datei steht

Diese Angaben stehen in keinem Feld, sondern nur in der angehängten Datei (Entscheidung Denis, 2026-12-22). Der Import nennt sie in der Antwort, im Protokoll und in der Notiz der Kampagne (nur den Feldnamen, nicht den Inhalt).

| Angabe | Grund |
| --- | --- |
| `auftritt` (Anrufername, Vertragspartner, Rechnungssteller, Persona, Rufnummer, Absender, Antwort-Adresse) | kein Feld; Auftritt für alle Kampagnen gleich, Rufnummer je Kampagne #243 |
| `produkt.quelle`, `.positionen`, `.nicht_versprechen`, `.abschlussweg`, `.nach_dem_kauf` | kein Feld |
| `lead_regel.rechtsgrundlage` | `Kampagnen.Rechtsgrundlage` gibt es, den Wert setzt Denis von Hand. Ohne ihn wird nicht gewählt |
| `anrufregeln.abweichende_anrufzeiten` | kein Feld |
| `mails.eigene_vorlagen` | kein Feld |
| `mails.follow_up_abstand_tage` | Feld `Kampagnen.Follow-up Abstände Tage` ist vorgeschlagen, aber nicht angelegt (#231) |
| `tests`, `erfolg`, `offene_punkte` | kein Feld |

`kampagne.sprache` ist im Schema fest `de` und wird nicht gespeichert.

### Nach dem Import, von Hand

Damit eine importierte Kampagne wählen kann, muss ein Mensch im Airtable-Interface: `Kampagnen.Rechtsgrundlage` setzen, je Leitfaden `Version` eintragen und den Status nach den Regeln aus `docs/testing/CHANGE-RULES.md` auf „Test“ und später „Aktiv“ stellen, die Lead-Regel und die Aktionen einschalten, und die Kampagne selbst auf „Test“ bzw. „Aktiv“ stellen. Reihenfolge und Zuständigkeit: [`docs/runbooks/kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md).

## Ändern

- Neue Frage oder neues Feld: `AUFNAHME.md`, Vorlage, Schema und den Abschnitt „Aufbau der Datei“ im Skill im selben PR ändern. Das Schema verlangt jedes bekannte Feld und verbietet unbekannte; der Test prüft das.
- Den Import nachziehen: `python n8n/workflows/scripts/gen_lead_quellen.py` bettet das Schema neu in `n8n/workflows/src/kampagnen-import.ts` ein. Ein neues Feld braucht dazu einen Eintrag in `n8n/workflows/src/lib/kampagnen-import-core.js`: entweder in einer der Zuordnungen (`KI_MAP_…`) oder in `KI_NOT_STORED`. `agent/tests/test_n8n_kampagnen_import.py` schlägt fehl, solange das fehlt oder die generierte Datei veraltet ist.
- Prüfen: `cd agent && uv run pytest tests/test_kampagne_vorlage.py tests/test_n8n_kampagnen_import.py`
- `format_version` hochzählen, sobald sich Felder ändern. Stand heute: `0.1`, endgültig mit #209.

## Offen

- Auftritt je Kampagne (anderer Anrufername, anderer Rechnungssteller): wird abgefragt, ist aber nicht gebaut. Für jede Kampagne gilt „StepSales, eine Marke der Step2Job GmbH“ (ADR-0017), auch für Kampagne 2 (Entscheidung Denis, 2026-12-22).
- Eigene Rufnummer je Kampagne: #243.
- Eigene Produktliste statt Kanal-Katalog: nicht gebaut.
