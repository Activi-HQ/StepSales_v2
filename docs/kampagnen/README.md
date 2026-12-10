# Kampagnen: Aufnahme und Skill „Neue Kampagne“

- **Stand:** 2026-12-09, Entwurf 0.1 (Issue #244). Modell und Entscheidungen: [ADR-0028](../adr/0028-kampagnen-modell.md), Epic #207.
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
| [`PAKETE-PLAN.md`](PAKETE-PLAN.md) | Plan für die Pakete für AI-Agents (#239): Bestand, Inhalt, Format je Plattform, Varianten, offene Entscheidungen. Nichts davon ist gebaut. |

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

Ablegen der fertigen Datei: noch nicht festgelegt. Sie enthält keine Secrets, kann aber Geschäftsdaten enthalten (Preise, Rabatte). Deshalb nicht ungeprüft ins Repo legen; Ort entscheidet Denis mit dem Import (#245).

## Vom Ergebnis zur Kampagne

| Schritt | Stand |
| --- | --- |
| Aufnahme-Datei erzeugen | geht (dieser Skill) |
| Datei gegen das Schema prüfen | Regeln im Skill; der Test im Repo prüft die Vorlage |
| Kampagne automatisch in Airtable anlegen | **noch nicht gebaut**: Import #245, braucht die Tabellen aus #209 |
| Kampagne testen und auf „Aktiv“ stellen | von Hand, nach `docs/testing/CHANGE-RULES.md`; Regeln und Szenarien in #224 |

Der Import legt immer nur einen Entwurf an. Das Schema erzwingt `kampagne.status = "Entwurf"` und `lead_regel.scraping.aktiv = false`.

## Ändern

- Neue Frage oder neues Feld: `AUFNAHME.md`, Vorlage, Schema und den Abschnitt „Aufbau der Datei“ im Skill im selben PR ändern. Das Schema verlangt jedes bekannte Feld und verbietet unbekannte; der Test prüft das.
- Prüfen: `cd agent && uv run pytest tests/test_kampagne_vorlage.py`
- `format_version` hochzählen, sobald sich Felder ändern. Stand heute: `0.1`, endgültig mit #209.

## Offen

- Auftritt je Kampagne (anderer Anrufername, anderer Rechnungssteller): wird abgefragt, ist aber nicht entschieden (#229) und nicht gebaut. Bis dahin gilt für jede Kampagne „StepSales, eine Marke der Step2Job GmbH“ (ADR-0017).
- Eigene Rufnummer je Kampagne: #243.
- Eigene Produktliste statt Kanal-Katalog: nicht gebaut.
