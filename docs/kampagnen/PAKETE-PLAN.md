# Plan für die Pakete: ein Inhalt, drei Verpackungen (Claude, ChatGPT und Codex, Hermes)

- **Stand:** 2026-12-10, 16:30 Uhr (Europe/Sarajevo). Issue #239, Teil von Epic #235.
- **Status:** Plan. Nichts davon ist gebaut. Es gibt kein neues Paket, keinen neuen Skill und keine Änderung am Bauskript. Die Entscheidungen in Abschnitt 6 sind offen.
- **Grundlage im Repo:** `main`, Commit `a481aad`. Alles in Abschnitt 1 ist aus den Dateien gelesen, nicht aus Erinnerung.
- **Grundlage außerhalb:** die offizielle Doku der drei Plattformen, abgerufen am 2026-12-10. Jede Aussage über ein Format trägt eine Quelle aus Abschnitt 8. Was nicht an einer offiziellen Seite gelesen wurde, steht als „nicht belegt“ da.
- **Nicht geprüft:** Keine Installation wurde ausprobiert, auf keiner Plattform. Live-Systeme (n8n, Airtable, LiveKit, Stripe, TheirStack) wurden für diesen Plan nicht gelesen.
- **Ort dieser Datei:** `docs/kampagnen/`, weil die Pakete einem Kollegen beibringen, eine Kampagne zu bauen, und das erste Paket-Stück (die Aufnahme, #244) schon hier liegt.

**Zum Wort „Paket“:** In diesem Dokument ist ein Paket eine Datei oder ein Ordner, den ein Kollege in seinem AI-Agent installiert. Gemeint sind nicht die Multiposting-Pakete, die StepSales verkauft (Tabelle `Pakete` in Airtable).

**Zum Wort „Projekt“:** Entschieden von Denis am 2026-12-09 (Kommentar in #239): „Projekt“ heißt Kampagne innerhalb von StepSales, auch für andere Kunden oder Produkte. Die Pakete erklären also, wie man eine neue Kampagne baut, nicht, wie man StepSales ein zweites Mal aufsetzt.

## 0. Kurzfassung

1. **Es gibt schon mehr, als das Ticket annimmt.** Fünf Skills liegen unter `.claude/skills/`. Ein Bauskript packt sie zum Claude-Plugin `stepsales` (Version 0.1.0). Die Doku für Kampagnen, Technik und Betrieb ist da.
2. **Es fehlt der Weg zwischen Aufnahme und Start.** Für „Kampagne in Airtable anlegen“, „Leitfaden schreiben“, „Lead-Regeln“, „Prüfungen vor dem Start“ und „Betrieb“ gibt es Doku, aber keinen Skill. Es fehlt auch ein Einstiegs-Skill, der sagt, welcher Skill wofür da ist.
3. **Alle drei Plattformen lesen dasselbe Grundformat.** Ein Skill ist ein Ordner mit einer Datei `SKILL.md`, die oben `name` und `description` trägt. Das gilt für Claude, für ChatGPT und Codex und für Hermes Agent von Nous Research (Quellen [C7], [C14], [O1], [H1]). Die fünf Skills im Repo halten diese Regeln schon ein.
4. **Die drei Verpackungen unterscheiden sich deshalb nur in der Hülle:** eine kleine Beschreibungsdatei und der Ort, an den das Paket kopiert wird. Der Inhalt bleibt eine Quelle.
5. **Empfehlung:** Die Quelle bleibt `.claude/skills/`. Das vorhandene Bauskript bekommt zwei weitere Ausgaben (ChatGPT und Codex, Hermes). Verteilt werden die Dateien zuerst von Hand. Ein Marktplatz im Repo kommt erst, wenn mehr Kollegen dazukommen.
6. **Kein Format kann erzwingen, dass Denis „bestätige“ gesagt hat.** Die Plattformen können nur erzwingen, dass ein Mensch klickt. Wirklich begrenzen lässt sich ein Paket nur über die Zugänge, die der Kollege bekommt.
7. **Hermes ist eine Annahme.** Recherchiert wurde „Hermes Agent“ von Nous Research. Welches Hermes Denis meint, ist nicht geklärt (Frage in Abschnitt 6, Entscheidung 3).

## 1. Bestand: was es im Repo schon gibt

### 1.1 Skills unter `.claude/skills/`

Fünf Skills. Jeder besteht aus genau einer Datei `SKILL.md`, ohne Skripte und ohne Beilagen.

| Skill | Zweck in einem Satz | Liest | Schreibt |
| --- | --- | --- | --- |
| `stepsales-neue-kampagne` | Fragt Gruppe für Gruppe ab, was eine neue Kampagne braucht, und erzeugt die Aufnahme-Datei (JSON) mit einer Liste der offenen Punkte. | `docs/kampagnen/AUFNAHME.md`, Vorlage und Schema; ohne Repo den Aufbau, der im Skill selbst steht | nur die Aufnahme-Datei in der Sitzung; nichts in Airtable, kein Scraping, kein Anruf |
| `stepsales-voice-kb` | Regeln für Änderungen am Voice-Agenten (Prompt, Tools, Angebotslogik, Simulationen), je Regel mit Quelle. | keine feste Datei; verweist auf die LiveKit-Doku | nichts |
| `stepsales-theirstack-suche` | Übersetzt die Lead-Regel einer Kampagne in eine TheirStack-Suche, zählt in Stufen und rechnet die Kosten in Credits. | TheirStack (Guthaben, gespeicherte Suchen, Doku), Airtable `Lead-Regeln`, im Repo ADR-0014, ADR-0015, ADR-0028, `lead-core.js`, `berufsfilter.json` | nur nach „bestätige“: gespeicherte Suche in TheirStack; Zählen und Lesen kosten Credits |
| `stepsales-theirstack-n8n` | Anleitung, wie die Anbindung von TheirStack an n8n und Airtable gebaut und geändert wird. | Repo (`n8n/workflows/`, `airtable/schema.md`, Datenvertrag), n8n, Airtable, TheirStack | im Repo per PR; nur nach „bestätige“: Workflow in n8n, Felder in Airtable, Suche oder Webhook in TheirStack |
| `stepsales-theirstack-betrieb` | Prüft die laufende TheirStack-Anbindung an drei Stellen und schlägt bei Störungen eine Maßnahme vor. | TheirStack (Guthaben, Webhooks, Ereignisse), n8n (Ausführungen), Airtable (`Quell-Läufe`, `Stellenanzeigen`, `Fehler-Log`) | nur nach „bestätige“: Webhook an oder aus, Tageslimit, Nachsenden |

Beobachtungen an den Skills (gelesen und gezählt am 2026-12-10):

- **Format:** Alle fünf tragen oben nur `name` und `description`. Die Namen bestehen aus Kleinbuchstaben und Bindestrichen und sind gleich dem Ordnernamen. Die Beschreibungen sind 270 bis 667 Zeichen lang. Das passt zu den Grenzen des offenen Formats „Agent Skills“ (Name bis 64 Zeichen, Beschreibung bis 1024 Zeichen, [C14]). Geprüft durch Nachzählen, nicht mit dem Prüfwerkzeug `skills-ref`.
- **Verweis auf ein Dokument, das ein Kollege nicht sieht:** Die drei TheirStack-Skills nennen das Projekt-Dokument „StepSales – Entscheidungen von Denis“. Dasselbe steht inzwischen in [ADR-0030](../adr/0030-theirstack-als-lieferant.md). Die README des Plugins weist darauf hin, die Skills selbst noch nicht.
- **Veralteter Stand in `stepsales-voice-kb`:** Der Skill nennt das Tool `kanaele_empfehlen` „geplant“. Im Quelltext gibt es das Tool (`agent/src/stepsales_agent/sales_agent.py`, `n8n/workflows/src/agent-tools.ts`). Der Skill verweist außerdem auf einen Skill `reading-livekit-docs`, der nicht im Repo und nicht im Paket liegt.
- **Freigabe-Regel:** Vier Skills nennen das Wort „bestätige“. `stepsales-voice-kb` nennt es nicht. Auf `AGENTS.md` verweisen nur die drei TheirStack-Skills.
- **Werkzeugnamen:** Die TheirStack-Skills nennen Werkzeuge so, wie sie in Claude heißen (zum Beispiel `get_credit_balance`, `get_workflow_sdk_reference`). Ob dieselben Verbindungen in ChatGPT und Hermes vorhanden sind und so heißen, ist nicht geprüft.
- **Zwei Orte:** Laut [`THEIRSTACK_SKILLS.md`](../lead-intelligence/THEIRSTACK_SKILLS.md) liegt jeder Skill auch im Claude-Konto von Denis. Eine Änderung hat damit heute zwei Orte.

### 1.2 Das Claude-Plugin aus #240 (PR #263 und #266, beide gemergt)

| Frage | Antwort aus den gemergten Dateien |
| --- | --- |
| Wo liegt das Bauskript? | `.claude/plugin-src/build_plugin.py`. Daneben `plugin.json` (Name `stepsales`, Version 0.1.0) und `README.md` (liegt im Paket). |
| Was packt es ein? | `.claude-plugin/plugin.json`, `README.md` und jeden Ordner unter `.claude/skills/`, der eine `SKILL.md` hat, unverändert als `skills/<name>/…`. Verknüpfungen (Symlinks) und die Zieldatei selbst bleiben draußen. |
| Was kommt heraus? | `dist-plugin/stepsales.plugin`, ein ZIP. Die Datei wird nicht eingecheckt (`.gitignore`). Zwei Läufe ergeben dieselbe Datei. |
| Wie wird gebaut? | `python .claude/plugin-src/build_plugin.py [Zielordner]`, nur Standardbibliothek. |
| Wie wird installiert (laut README im Paket)? | Claude-App: Datei als Plugin hinzufügen. Claude Code außerhalb des Repos: entpacken und mit `--plugin-dir <Ordner>` starten. Claude Code im Repo: nichts zu tun, die Skills liegen unter `.claude/skills/`. |
| Was prüft der Test? | `agent/tests/test_plugin_paket.py`: Manifest gültig, jeder Skill Zeichen für Zeichen gleich, nur erwartete Dateien, README nennt jeden Skill, kein Secret-Muster, gleiche Prüfsumme bei zwei Läufen, keine Verknüpfungen, kein Paket im Paket. |
| Was ist offen? | Die Installation in einer frischen Session und das Anlegen einer Test-Kampagne sind nicht geprüft (Akzeptanzkriterium von #240). Einen Marktplatz-Eintrag gibt es nicht. |

Das Paket hat den Aufbau, den die Claude-Doku heute beschreibt: Manifest unter `.claude-plugin/plugin.json`, Skills unter `skills/<name>/SKILL.md` ([C1], [C6]). Im ZIP liegt die Beschreibungsdatei in der obersten Ebene; so verlangt es die Claude-App beim Hochladen ([C11]). Die Endung `.plugin` nimmt sie an ([C9]).

### 1.3 Doku, aus der die Pakete schöpfen können

| Ordner | Was da ist | Brauchbar für |
| --- | --- | --- |
| [`docs/kampagnen/`](README.md) | Checkliste [`AUFNAHME.md`](AUFNAHME.md) (zwölf Gruppen), JSON-Vorlage, Schema, README | Aufnahme einer Kampagne (fertig, #244) |
| [`docs/technik/`](../technik/README.md) (neu seit 2026-12-10, #236) | sieben Seiten: Überblick, Datenmodell, Workflows, Verträge, Agent, Kampagnen, Betrieb und Einrichtung | Einstieg, Kampagne anlegen, Leitfaden, Lead-Regeln, Startprüfung, Einrichtung |
| [`docs/runbooks/`](../runbooks/README.md) | acht Runbooks: Kill-Switch, Kampagnen-Verwaltung, Deploy, Dashboard, Rollback, Inbound, Stripe-Test, Vorfall | Kampagne anlegen (Interface), Startprüfung, Betrieb |
| [`docs/testing/`](../testing/README.md) | Szenarien, Coach-Runbook, Änderungsregeln, Vorlage für Testläufe | Leitfaden (ist eine Prompt-Änderung), Startprüfung |
| [`docs/adr/`](../adr/README.md) | Entscheidungen, darunter ADR-0028 (Kampagnen), ADR-0029 (Verwaltung), ADR-0030 (TheirStack) | Begründungen; ersetzt den Verweis auf das Projekt-Dokument |
| [`AGENTS.md`](../../AGENTS.md) | Arbeitsregeln, Freigaben, fachliche Leitplanken | gilt vor jedem Skill |

Wichtig für die Ehrlichkeit der Pakete: Laut [`docs/technik/06-kampagnen.md`](../technik/06-kampagnen.md) ist der Kampagnen-Teil am 2026-12-10 **nur Quelltext**. Er ist nicht nach n8n übernommen und nicht deployt (Tickets #281, #283). Ein Paket darf einem Kollegen deshalb nicht den Eindruck geben, eine neue Kampagne würde heute schon gewählt.

### 1.4 Was für das Ziel fehlt

| Lücke | Folge für den Kollegen | Wo sie geschlossen würde |
| --- | --- | --- |
| Kein Einstieg | Er weiß nach der Installation nicht, womit er anfängt und welche Regeln immer gelten. | neuer Skill, Abschnitt 2.5 |
| Kein Skill von der Aufnahme-Datei zum Entwurf in Airtable | Die Aufnahme endet mit einer Datei. Wie daraus Kampagne, Leitfaden, Lead-Regel und Aktionen werden, steht nur im Runbook. | neuer Skill; später der Import #245 |
| Kein Skill für den Leitfaden | Die Grenzen (Längen, Zahl der Einträge, Format der Einwände) stehen nur in der Technik-Doku. | neuer Skill |
| Kein Skill für Lead-Regeln | Was je Kampagne änderbar ist und was für alle gilt, steht verteilt in `schema.md`, ADRs und Technik-Doku. | neuer Skill |
| Kein Skill für die Prüfung vor dem Start | Die Bedingungen des Dispatchers stehen in der Technik-Doku. Die Regeln und Szenarien für Kampagnen sind noch offen (#224). | neuer Skill, nach #224 |
| Kein Skill für den Betrieb | Welches Runbook wann gilt, steht in `07-betrieb-und-einrichtung.md`. Das Runbook für den Kampagnen-Betrieb fehlt (#227). | neuer Skill, nach #227 |
| Pakete für ChatGPT und Codex und für Hermes | Es gibt nur das Claude-Paket. | #241, #242 |
| Probelauf des Claude-Pakets | Niemand hat es bisher in einer frischen Session installiert. | #240 |
| Handbuch für Nutzer | Noch nicht geschrieben (#237). Die Pakete ersetzen es nicht. | #237 |

## 2. Inhalt der Pakete

### 2.1 Was ein Kollege nach der Installation können soll

1. Sagen, was StepSales ist, was eine Kampagne ist und welche Regeln immer gelten.
2. Eine neue Kampagne aufnehmen und wissen, welche Daten dafür fehlen.
3. Die Kampagne als Entwurf anlegen, mit Leitfaden, Lead-Regel und Aktionen.
4. Prüfen, ob die Kampagne startbereit ist, und sagen, was fehlt.
5. Wissen, wer was freigibt und welchen Schritt er nicht allein machen darf.
6. Im Betrieb das richtige Runbook finden.

### 2.2 Der Weg einer neuen Kampagne

Die Reihenfolge folgt [`06-kampagnen.md`](../technik/06-kampagnen.md), [`07-betrieb-und-einrichtung.md`](../technik/07-betrieb-und-einrichtung.md) (Schritte 12, 13, 16) und [`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“.

| Nr. | Schritt | Womit | Live-Schritt, der „bestätige“ braucht? |
| --- | --- | --- | --- |
| 1 | Aufnahme: Fragen beantworten, Aufnahme-Datei erzeugen | Skill `stepsales-neue-kampagne`, [`AUFNAHME.md`](AUFNAHME.md) | nein |
| 2 | Offene Punkte klären: Rechtsgrundlage, Auftritt, Rufnummer, Rabatt über 10 % | Denis; Tickets #229, #243; ADR-0028, „Offen“ | nein, aber eine Entscheidung des Owners |
| 3 | Kampagne als Entwurf anlegen und mit Leitfaden, Lead-Regel und Aktionen verknüpfen | [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) (Airtable-Interface); später der Import #245 | ja: Schreiben in Airtable |
| 4 | Leitfaden entwerfen und gegen die Grenzen prüfen. Den Wortlaut gibt Denis frei. | [`06-kampagnen.md`](../technik/06-kampagnen.md), [`CHANGE-RULES.md`](../testing/CHANGE-RULES.md), `docs/agent-pack/01`, `02`, `07` | Eintragen in Airtable: ja |
| 5 | Lead-Regel festlegen, Suche bauen und zählen | [`schema.md`](../../airtable/schema.md), Abschnitt „Lead-Regeln“; Skill `stepsales-theirstack-suche` | ja: Zählen kostet Credits |
| 6 | Leads beschaffen: Abruf zuerst „nur zählen“, dann lesen, dann „Leads aus Firmen“ | Skill `stepsales-theirstack-n8n`, [`n8n/workflows/README.md`](../../n8n/workflows/README.md) | ja |
| 7 | Prüfung vor dem Start: Kampagne offen, Rechtsgrundlage gesetzt, gültiger Leitfaden, Grenzen, Testdaten-Leads | [`06-kampagnen.md`](../technik/06-kampagnen.md), Abschnitt 2; README von n8n, „Prüfungen vor der Aktivierung“ | nein, nur lesen |
| 8 | Status „Test“: Testanrufe mit Testdaten-Leads, Szenarien, Bewertung durch den Coach | [`docs/testing/`](../testing/README.md) | ja: Status ändern, Anrufe nur an interne Nummern |
| 9 | Status „Aktiv“ und Wählbetrieb freigeben | [`kill-switch.md`](../runbooks/kill-switch.md), „Wieder freigeben“ | ja |
| 10 | Betrieb: Kontrollblick, Störung, Pausieren, Beenden | Runbooks, Skill `stepsales-theirstack-betrieb` | jeder Eingriff: ja |

Voraussetzungen, die nicht je Kampagne anfallen, sondern einmal für das System:

- Die Einrichtung von Grund auf (17 Schritte in [`07-betrieb-und-einrichtung.md`](../technik/07-betrieb-und-einrichtung.md), Teil B).
- Der Kampagnen-Stand muss live sein (#281). Vorher enden die Schritte 6 bis 10 im Quelltext.

### 2.3 Nötige Daten

Die Daten für eine neue Kampagne sind die zwölf Gruppen aus [`AUFNAHME.md`](AUFNAHME.md): Grunddaten, Auftritt, Produkt und Abschluss, Zielgruppe und Lead-Regeln, Leitfaden, Rückruf, Aktionen und Rabatte, Anrufregeln, Mails, Test und Freigabe, Erfolg, offene Punkte. Die Pakete führen keine zweite Liste der Felder. Sie verweisen auf diese Datei und auf das Schema.

Was ein Paket nie liefert und nie erfindet: Preise, Rabatte, Rufnummern, Rechtsgrundlagen, Firmennamen, Laufzeiten ([`AGENTS.md`](../../AGENTS.md) §4 und §5). Diese Angaben kommen von der Person oder bleiben offen.

### 2.4 Konten und Zugänge

Die vollständige Liste der Konten steht in [`07-betrieb-und-einrichtung.md`](../technik/07-betrieb-und-einrichtung.md), Teil B, Abschnitt 1. Für die Arbeit an einer Kampagne braucht ein Kollege davon nur einen Teil:

| Zugang | Wofür | Hinweis |
| --- | --- | --- |
| GitHub-Repo `dsactivi-2/StepSales_v2`, lesen | Die Skills verweisen auf Dateien im Repo. | privat; Zugang vergibt Denis |
| Airtable, Interface „Kampagnen-Verwaltung“ | Kampagnen, Leitfäden, Lead-Regeln, Aktionen pflegen | Rolle vergibt Denis ([`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md)) |
| Sein AI-Agent mit dem installierten Paket | die Skills | Abschnitt 3 und 4 |
| Verbindungen seines AI-Agents zu Airtable, n8n, TheirStack | nur, wenn er an den Live-Systemen lesen oder arbeiten soll | Zugangsdaten gibt jeder selbst ein; im Paket steht keiner |

Welche Zugänge ein Kollege tatsächlich bekommt und ob sie nur lesen dürfen, ist eine Entscheidung von Denis (Abschnitt 6, Entscheidung 6). Dieser Plan legt das nicht fest.

### 2.5 Liste der Skills

**Vorhanden (fünf):** siehe Abschnitt 1.1.

**Fehlend (sieben, Namen sind Vorschläge):**

| Skill | Zweck in einem Satz | Würde gebaut aus |
| --- | --- | --- |
| `stepsales-start` | Erklärt auf einer Seite, was StepSales ist, welche Regeln immer gelten und welcher Skill für welche Aufgabe da ist. | [`AGENTS.md`](../../AGENTS.md) §1, §2, §4, §5; [`docs/technik/README.md`](../technik/README.md) („Drei Zustände“, „Begriffe“); [`01-ueberblick.md`](../technik/01-ueberblick.md) |
| `stepsales-kampagne-anlegen` | Führt von der Aufnahme-Datei zum Entwurf in Airtable: Kampagne, Leitfaden, Lead-Regel und Aktionen anlegen und verknüpfen. | [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md); [`06-kampagnen.md`](../technik/06-kampagnen.md) („Die vier Tabellen“, „Status“); [`schema.md`](../../airtable/schema.md), Abschnitt „Kampagnen“; später #245 |
| `stepsales-leitfaden` | Hilft, einen Leitfaden zu entwerfen, und prüft ihn gegen die Grenzen des Systems; den Wortlaut gibt Denis frei. | [`06-kampagnen.md`](../technik/06-kampagnen.md), Abschnitte 2 und 3 (Grenzen, Werte für `Einsatz`); [`CHANGE-RULES.md`](../testing/CHANGE-RULES.md); `docs/agent-pack/01`, `02`, `07`; [`AGENTS.md`](../../AGENTS.md) §5; `stepsales-voice-kb`, Abschnitt 4 |
| `stepsales-lead-regeln` | Erklärt die Felder einer Lead-Regel, was je Kampagne änderbar ist und was für alle gilt, und leitet zur Zählung über. | [`schema.md`](../../airtable/schema.md), Abschnitt „Lead-Regeln“; [`06-kampagnen.md`](../technik/06-kampagnen.md), Abschnitt 1; ADR-0014, ADR-0015, ADR-0030; [`AUFNAHME.md`](AUFNAHME.md), Gruppe 4 |
| `stepsales-startpruefung` | Geht vor „Test“ und vor „Aktiv“ eine Prüfliste durch, liest nur und meldet, was fehlt. | [`06-kampagnen.md`](../technik/06-kampagnen.md), Abschnitt 2; [`deploy.md`](../runbooks/deploy.md), „Deploy mit Kampagnen“; [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Prüfungen vor der Aktivierung“; [`SCENARIOS.md`](../testing/SCENARIOS.md); [`kill-switch.md`](../runbooks/kill-switch.md); Regeln aus #224, sobald es sie gibt |
| `stepsales-betrieb` | Sagt, welches Runbook in welcher Lage gilt, und führt durch Kontrollblick, Stoppen und Pausieren. | [`07-betrieb-und-einrichtung.md`](../technik/07-betrieb-und-einrichtung.md), Teil A; alle Dateien unter [`docs/runbooks/`](../runbooks/README.md); Runbook aus #227, sobald es das gibt |
| `stepsales-einrichtung` | Führt durch die Einrichtung des ganzen Systems von Grund auf: Konten, Credentials (nur Namen), Reihenfolge. | [`07-betrieb-und-einrichtung.md`](../technik/07-betrieb-und-einrichtung.md), Teil B; README von n8n („Credentials“, „Aktivierung“); Runbooks Deploy, Inbound, Stripe-Test, Dashboard |

Regeln für jeden neuen Skill (Vorschlag):

- Oben nur `name` und `description`. Andere Felder lehnt die Claude-App beim Hochladen mit einem Fehler ab ([C7]).
- Der Skill führt keine zweite Liste von Feldern, IDs oder Grenzen. Er nennt die Datei, in der sie verbindlich stehen. So veraltet er langsamer.
- Jeder Skill nennt die Freigabe-Regel im Wortlaut von `AGENTS.md` §4 und sagt, was er nie tut.
- Jeder Skill sagt ehrlich, was heute nur Quelltext ist.
- Verweise gehen auf Dateien im Repo, nicht auf Projekt-Dokumente, die ein Kollege nicht sieht.

## 3. Format je Plattform, belegt an der offiziellen Doku

Abruf aller Seiten: 2026-12-10. Die Kürzel in eckigen Klammern stehen in Abschnitt 8. Dort steht auch, welche Seite nur als gespeicherte Fassung oder nur zum Teil gelesen wurde.

### 3.1 Die gemeinsame Grundlage: „Agent Skills“

Das offene Format „Agent Skills“ ([C14]) legt fest:

- Ein Skill ist ein Ordner mit mindestens einer Datei `SKILL.md`.
- Die Datei beginnt mit einem Kopf. Pflicht sind `name` (bis 64 Zeichen, Kleinbuchstaben, Ziffern, Bindestriche, gleich dem Ordnernamen) und `description` (bis 1024 Zeichen).
- Erlaubt sind außerdem `license`, `compatibility`, `metadata` und `allowed-tools`.
- Neben `SKILL.md` dürfen beliebige Dateien liegen; üblich sind `scripts/`, `references/`, `assets/`.
- Empfehlung: `SKILL.md` unter 500 Zeilen.

Alle drei Plattformen berufen sich auf dieses Format: Claude ([C7], [C12], [C13]), ChatGPT und Codex ([O1]), Hermes Agent ([H1]).

### 3.2 Claude

**Skill.** Claude Code lädt Skills aus `~/.claude/skills/<name>/SKILL.md` (für die Person, in allen Projekten), aus `.claude/skills/<name>/SKILL.md` im Projekt und aus Plugins ([C7]). In der Claude-App wird ein einzelner Skill als ZIP hochgeladen, mit dem Skill-Ordner als oberster Ebene; das geht in den Tarifen Pro, Max, Team und Enterprise und braucht eingeschaltete Code-Ausführung ([C12], [C13]).

**Plugin.** Ein Plugin ist ein Ordner mit einer Beschreibungsdatei `.claude-plugin/plugin.json` und Bausteinen daneben. In der Datei ist nur `name` Pflicht. Skills liegen unter `skills/<name>/SKILL.md` und heißen nach der Installation `/<plugin>:<skill>` ([C1], [C6]). Derselbe Ordner lässt sich in der Claude-App, in Cowork und in Claude Code installieren; jede Oberfläche lädt nur die Bausteine, die sie kennt ([C10]):

| Baustein | Chat | Cowork | Claude Code |
| --- | --- | --- | --- |
| Skills | ja | ja | ja |
| Hooks (`hooks/hooks.json`) | werden übergangen | ja | ja |
| Ausführbare Dateien in `bin/` | Plugin lässt sich nicht installieren | Plugin lässt sich nicht installieren | ja |

Eine Datei `CLAUDE.md` im Plugin wird nicht als Projektregel geladen. Regeln gehören in einen Skill ([C6]).

**Verteilen und installieren.** Die Doku nennt drei Wege ([C3]):

| Weg | Wie der Kollege installiert | Bekommt er Updates von selbst? |
| --- | --- | --- |
| Ohne Marktplatz: Ordner oder ZIP weitergeben | Claude-App: „Customize“ → „Plugins“ → „Add“ → „Upload plugin“, als `.zip` oder `.plugin` ([C9]). Claude Code: `claude --plugin-dir <Pfad>` für eine Sitzung, wobei der Pfad ein Ordner oder das ZIP ist; oder den Plugin-Ordner unter `~/.claude/skills/` ablegen, dann lädt er in jeder Sitzung ([C3]). | nein, er lädt die Fassung, die er bekommen hat |
| Eigener Marktplatz: ein Git-Repo mit `.claude-plugin/marketplace.json` | `claude plugin marketplace add <owner>/<repo>`, dann `claude plugin install <name>@<marktplatz>` ([C2], [C4]). In der Claude-App: „Add marketplace“ mit der Adresse des Repos ([C9]). Das Repo darf privat sein; Claude Code nimmt die Git-Zugangsdaten, die auf dem Rechner schon gespeichert sind, und fragt nicht nach ([C4], [C5]). | nur auf Befehl (`claude plugin update …`) oder wenn der Kollege die automatische Aktualisierung für diesen Marktplatz einschaltet; sie ist für eigene Marktplätze aus ([C3], [C5]) |
| Verzeichnis von Anthropic | öffentlich, mit Prüfung durch Anthropic ([C3]) | ja |

Weitere belegte Punkte:

- Ein Plugin, das in der Claude-App hinzugefügt wurde, ist am Konto gespeichert und steht danach auch in Cowork und in Claude Code bereit. Umgekehrt gilt das nicht: Was auf der Kommandozeile installiert wurde, bleibt auf dem Rechner ([C4], [C9]).
- Cloud-Sitzungen von Claude Code laden keine Plugins, die nur auf dem Rechner installiert sind. Dafür muss das Plugin am Konto hinzugefügt sein ([C4]).
- Für ein hochgeladenes Plugin gelten höchstens 5.000 Dateien und 200 MB ([C10]).
- In Team- und Enterprise-Tarifen bestimmt ein Owner, welche Quellen Mitglieder sehen und ob sie eigene Plugins hinzufügen dürfen ([C9]).
- Ein Marktplatz lässt sich für alle, die in einem Repo arbeiten, vormerken: `claude plugin marketplace add … --scope project` schreibt in `.claude/settings.json` ([C5]). Jeder Kollege installiert das Plugin trotzdem einmal selbst ([C4]).

**Version.** Steht `version` in `plugin.json`, bekommt ein Kollege eine neue Fassung erst, wenn sich diese Zahl ändert. Wer die Zahl nicht erhöht, lässt alle auf der alten Fassung. Die Alternative in einem Git-Marktplatz: `version` weglassen, dann zählt der Commit ([C3], [C5]). Prüfen lässt sich ein Plugin mit `claude plugin validate` ([C2], [C3]).

**Nicht belegt für Claude:** ob `claude --plugin-dir` eine Datei mit der Endung `.plugin` annimmt. Belegt ist nur die Endung `.zip` ([C3]). Die README des Pakets empfiehlt das Entpacken; das passt zur Doku.

### 3.3 ChatGPT und Codex

OpenAI führt beide heute unter einer gemeinsamen Doku. Mehrere Adressen unter `developers.openai.com/codex/…` leiten auf `learn.chatgpt.com` weiter.

**Skill.** Ein Skill ist ein Ordner mit `SKILL.md`, die `name` und `description` enthalten muss. Dazu kommen wahlweise `scripts/`, `references/`, `assets/` und eine Datei `agents/openai.yaml` für Aussehen, Aufruf-Regel und benötigte Werkzeuge ([O1]). Codex sucht Skills an festen Orten ([O1]):

| Ort | Gilt für |
| --- | --- |
| `.agents/skills` im Arbeitsordner und in den Ordnern darüber bis zur Wurzel des Repos | alle, die in diesem Repo arbeiten |
| `$HOME/.agents/skills` | die Person |
| `/etc/codex/skills` | den Rechner (Verwaltung) |

Einzelne Skills laufen laut Doku in der ChatGPT-Desktop-App, in der Codex-CLI und in der IDE-Erweiterung. Skills, die in einem Plugin stecken, laufen zusätzlich in ChatGPT im Web, auf dem Desktop und mobil ([O1]). Aufgerufen wird ein Skill ausdrücklich (in ChatGPT mit `@`, in Codex mit `/skills` oder `$`) oder von selbst, wenn die Aufgabe zur Beschreibung passt. Das Aufrufen von selbst lässt sich je Skill abschalten: `allow_implicit_invocation: false` in `agents/openai.yaml` ([O1]).

**Plugin.** Für die Weitergabe empfiehlt die Doku Plugins; ChatGPT und Codex teilen sich ein Plugin-Verzeichnis ([O1]). Ein Plugin kann Skills, verbundene Apps und weitere Teile enthalten; manche Plugins enthalten nur Skills ([O6]). Zwei Aufbauten sind beschrieben ([O4]):

- übertragbar: `plugin.json` in der Wurzel, daneben wahlweise `skills/`, `mcp.json`, `hooks/`, `assets/`;
- Codex-Aufbau: `.codex-plugin/plugin.json`. Das ist der Aufbau, den das Werkzeug `@plugin-creator` heute anlegt.

In der Beschreibungsdatei stehen `name`, `version`, `description`. Skills liegen unter `skills/<name>/SKILL.md` ([O3], [O4]).

**Verteilen und installieren.**

| Weg | Wie | Quelle |
| --- | --- | --- |
| Marktplatz-Datei im Repo | `$REPO_ROOT/.agents/plugins/marketplace.json`; die Plugins liegen üblicherweise unter `plugins/` im Repo. Jeder Eintrag braucht `name`, `source`, `policy`, `category`. | [O4] |
| Marktplatz-Datei der Person | `~/.agents/plugins/marketplace.json` | [O4] |
| Marktplatz hinzufügen | `codex plugin marketplace add` nimmt `owner/repo`, eine Git-Adresse oder einen lokalen Ordner; mit `--ref` lässt sich ein Stand festhalten | [O4], [O8] |
| Installieren | in der ChatGPT-Desktop-App im Plugin-Verzeichnis den Marktplatz wählen und installieren; ein Plugin nur aus Skills braucht keinen Server | [O4], [O5] |
| Arbeitsbereich (Workspace) | Admins laden ein Plugin als ZIP hoch (Admin-Konsole → „Plugins“ → „Add“ → „Upload plugin“) oder binden einen Marktplatz aus einem öffentlichen oder privaten GitHub-Repo ein; dieser wird täglich abgeglichen. Neue Plugins sind zuerst privat. | [O6] |
| Öffentlich | Einreichung mit Prüfung; für StepSales nicht gewollt | [O4] |

Rollen im Arbeitsbereich regeln, wer Plugins benutzen, hochladen, teilen und veröffentlichen darf ([O6]).

**`AGENTS.md`.** Codex liest beim Start `AGENTS.md`: zuerst die Datei der Person (`~/.codex/AGENTS.md`), dann von der Wurzel des Repos bis zum Arbeitsordner je Ordner eine Datei. Die Dateien werden aneinandergehängt, bis zu einer Grenze von 32 KiB in der Voreinstellung ([O2]). Die `AGENTS.md` dieses Repos ist rund 12 KB groß und liegt darunter. Folge: Ein Kollege, der mit Codex im geklonten Repo arbeitet, bekommt die Arbeitsregeln ohne jedes Paket.

**Nicht belegt für ChatGPT und Codex:**

| Punkt | Seite, die dafür nötig gewesen wäre | Warum nicht gelesen |
| --- | --- | --- |
| Skills in ChatGPT aus Sicht der Hilfe: Tarife, Hochladen eines einzelnen Skills, Teilen, Sprachmodus | `https://help.openai.com/en/articles/20001066-skills-in-chatgpt` | Abruf schlug fehl (Fehler der Seite); ein zweiter Versuch wurde vom Werkzeug nicht ausgeführt |
| Projekte in ChatGPT: Projektanweisung, Projektdateien, Grenzen | `https://help.openai.com/en/articles/10169521-projects-in-chatgpt` | Abruf schlug fehl (Fehler der Seite) |
| Plugins bauen aus Sicht von Codex | `https://developers.openai.com/codex/build-plugins` | Abruf wurde nicht freigegeben (Weiterleitung auf eine andere Adresse); nicht umgangen |
| Ob ChatGPT im Chat `AGENTS.md` liest | – | Die Seite [O2] beschreibt nur Codex |
| Ob das Hochladen im Arbeitsbereich genau den Codex-Aufbau `.codex-plugin/plugin.json` annimmt | – | nirgends gelesen, nicht ausprobiert |
| Eigene GPTs als Verpackung | – | nicht recherchiert |

Was das Repo selbst dazu sagt: Für den Tester gibt es schon ein Projekt in Codex bzw. ChatGPT mit Projektanweisung und `AGENTS.md` ([`docs/testing/README.md`](../testing/README.md)). Dieselbe Datei hält fest, dass nicht geprüft ist, ob der Sprachmodus Projektdateien und Projektanweisung zuverlässig nutzt.

### 3.4 Hermes (Annahme: Hermes Agent von Nous Research)

**Achtung, Annahme.** Ticket #242 sagt, es sei nicht geklärt, welche Hermes-Installation gemeint ist. Dieser Abschnitt beschreibt „Hermes Agent“ von Nous Research. Ob Denis dieses Programm meint, in welcher Version und wie es läuft, ist offen (Abschnitt 6, Entscheidung 3). Die Adresse `hermes-agent.nousresearch.com/docs/…` leitet auf `hermesagent.com/docs/…` weiter; die Seiten dort nennen ihren Herausgeber nicht, ihre Verweise führen zum GitHub-Bereich von Nous Research. Eine Versionsnummer zeigt die Doku nicht.

**Skill.** Skills sind auch hier Ordner mit `SKILL.md`; die Doku nennt sie verträglich mit dem offenen Format ([H1]). Im Kopf stehen `name` und `description`, wahlweise `version`, `platforms` und Angaben unter `metadata.hermes` ([H1]).

| Frage | Antwort | Quelle |
| --- | --- | --- |
| Wo liegen Skills? | `~/.hermes/skills/`, geordnet in Unterordnern | [H1] |
| Geht ein Ordner außerhalb? | ja: `skills.external_dirs` in `~/.hermes/config.yaml`; das Beispiel der Doku nennt `~/.agents/skills` | [H1] |
| Wie wird installiert? | `hermes skills install <Quelle>`; Quellen sind unter anderem ein GitHub-Pfad, eine Adresse einer `SKILL.md` oder ein eigenes Skill-Repo, das mit `hermes skills tap add <owner>/<repo>` angemeldet wird | [H1] |
| Wird beim Installieren geprüft? | ja, ein Scanner prüft Skills aus Sammlungen; ein Ergebnis „gefährlich“ lässt sich nicht übergehen | [H1] |
| Wie wird aufgerufen? | als Schrägstrich-Befehl, in der Kommandozeile und in jedem angebundenen Chat-Dienst | [H1] |
| Kann Hermes Skills selbst ändern? | ja, über das Werkzeug `skill_manage`; die Einstellung `skills.write_approval` steht in der Voreinstellung auf „aus“, Hermes schreibt dann ohne Rückfrage | [H1] |

**Plugin.** Ein Hermes-Plugin ist Python-Code: eine Datei `plugin.yaml` und ein Modul mit einer Funktion `register()`. Es kann Werkzeuge, Hooks, Befehle und auch Skills anmelden, ist nach der Installation abgeschaltet und muss eingeschaltet werden ([H2]). Für reine Anleitungen ist das nicht nötig; Skills reichen.

**Projektregeln.** Hermes lädt beim Start Regeldateien aus dem Arbeitsordner, darunter `AGENTS.md` und `CLAUDE.md`; es gilt die erste gefundene Art. Die Dateien werden auf eingeschleuste Anweisungen geprüft ([H3]).

**Nicht belegt für Hermes:** ob `hermes skills install` und `tap add` mit einem privaten GitHub-Repo arbeiten und wie sie sich anmelden; ob ein von Hand nach `~/.hermes/skills/` kopierter Ordner ohne weiteren Schritt erkannt wird; ob der Chat-Zugang (Gateway) die Regeldateien eines Projekts lädt ([H3] sagt dazu nichts).

### 3.5 Vergleich

| | Claude | ChatGPT und Codex | Hermes Agent (Annahme) |
| --- | --- | --- | --- |
| Skill-Datei | `SKILL.md` mit `name`, `description` | gleich | gleich |
| Hülle für mehrere Skills | Plugin: `.claude-plugin/plugin.json` + `skills/` | Plugin: `plugin.json` oder `.codex-plugin/plugin.json` + `skills/` | nicht nötig; Ordner mit Skills oder ein Skill-Repo |
| Ort im Repo, der von selbst geladen wird | `.claude/skills/` | `.agents/skills/` (Codex) | keiner; `external_dirs` zeigt auf einen Ordner |
| Katalog für die Installation per Befehl | `.claude-plugin/marketplace.json` | `.agents/plugins/marketplace.json` | Skill-Repo, angemeldet mit `tap add` |
| Datei weitergeben | `.zip` oder `.plugin` hochladen | ZIP, durch Admin im Arbeitsbereich | Ordner |
| Liest `AGENTS.md` des Repos | über `CLAUDE.md`, die darauf verweist | ja (Codex) | ja, wenn im Repo gestartet |

## 4. Eine Quelle, drei Verpackungen

### 4.1 Was „eine Quelle“ heißt

- **Der Inhalt** sind die Skill-Ordner. Sie liegen an einer Stelle im Repo und werden nur dort geändert.
- **Die Verpackungen** sind Bauergebnisse. Sie werden nicht eingecheckt und nie von Hand geändert.
- **Im Kopf der Skills** stehen nur `name` und `description`. Zusätze einer Plattform (zum Beispiel `agents/openai.yaml` für ChatGPT oder Angaben unter `metadata.hermes`) kommen beim Bauen in die Verpackung dieser Plattform, nicht in die Quelle. Annahme: Zusätze in der Quelle könnten das Hochladen bei einer anderen Plattform scheitern lassen; für Claude ist das belegt ([C7]).
- **Nachschlage-Doku** bleibt in `docs/`. Die Skills verweisen dorthin.

### 4.2 Variante A: ein Bauskript, drei Dateien, Weitergabe von Hand

Die Quelle bleibt `.claude/skills/`. Das vorhandene Bauskript `.claude/plugin-src/build_plugin.py` bekommt zwei weitere Ausgaben. Kein neuer Ordner auf oberster Ebene.

| Ausgabe | Inhalt | Für |
| --- | --- | --- |
| `stepsales.plugin` (gibt es) | `.claude-plugin/plugin.json`, `README.md`, `skills/…` | Claude-App, Cowork, Claude Code |
| `stepsales-chatgpt.zip` (neu) | `.codex-plugin/plugin.json`, `README.md`, `skills/…` | ChatGPT und Codex |
| `stepsales-skills.zip` (neu) | nur die Skill-Ordner und eine kurze Anleitung | Hermes; außerdem jeder Agent, der das offene Format liest |

So installiert ein Kollege:

| Plattform | Schritte |
| --- | --- |
| Claude-App | „Customize“ → „Plugins“ → „Add“ → „Upload plugin“ → `stepsales.plugin` wählen |
| Claude Code im Repo | nichts; die Skills liegen unter `.claude/skills/` |
| Claude Code außerhalb | `claude --plugin-dir <entpackter Ordner>` oder den Ordner unter `~/.claude/skills/` ablegen |
| Codex im Repo | `AGENTS.md` gilt von selbst. Skills: `stepsales-skills.zip` nach `~/.agents/skills/` entpacken |
| ChatGPT | ein Admin des Arbeitsbereichs lädt `stepsales-chatgpt.zip` hoch, oder die Person installiert aus einem eigenen Marktplatz in der Desktop-App. Test durch Denis (#241) |
| Hermes | `skills.external_dirs` auf den Ordner `.claude/skills/` des geklonten Repos zeigen lassen (dann ist nichts zu bauen und ein `git pull` aktualisiert), oder `stepsales-skills.zip` entpacken und diesen Ordner eintragen. Test durch Denis (#242) |

- **Aufwand:** klein. Zwei Ausgaben im Bauskript, Tests wie für das Claude-Paket (gleicher Inhalt, keine Secrets, wiederholbarer Bau), zwei kurze Anleitungen. Passt in die Tickets #241 und #242.
- **Risiko:** Ein Kollege arbeitet mit einer alten Fassung, weil niemand ihm die neue schickt. Der Weg über den Arbeitsbereich in ChatGPT braucht eine Admin-Rolle. Der genaue Aufbau für das Hochladen in ChatGPT ist nicht ausprobiert.
- **Rückweg:** Ausgaben wieder aus dem Bauskript nehmen. Live-Systeme sind nicht betroffen.

### 4.3 Variante B: Marktplatz im Repo, Installation per Befehl

Das Repo wird selbst zum Katalog. Kollegen installieren mit einem Befehl aus dem privaten Repo und holen Updates mit einem zweiten.

Dafür kämen ins Repo:

- `.claude-plugin/marketplace.json` für Claude,
- `.agents/plugins/marketplace.json` und wahlweise `.agents/skills/` für ChatGPT und Codex,
- für Hermes nichts Zusätzliches; `tap add` oder `external_dirs` zeigen auf das Repo.

Das sind **zwei neue Ordner auf oberster Ebene** (`.claude-plugin/`, `.agents/`). Sie brauchen laut `AGENTS.md` §3 eine Freigabe oder ein ADR.

Offene technische Frage: Ein Marktplatz-Eintrag zeigt auf einen Plugin-Ordner im Repo, in dem die Skills unter `skills/` liegen. Heute liegen sie unter `.claude/skills/`. Drei Lösungen, keine ausprobiert:

1. Das Manifest zeigt mit dem Feld `skills` auf `./.claude/skills`, und der Eintrag im Marktplatz zeigt auf die Wurzel des Repos (`"source": "./"`). Dann holt jede Installation das ganze Repo in den Zwischenspeicher des Kollegen.
2. Die Skills ziehen in einen Plugin-Ordner um; `.claude/skills/` wird leer oder verweist dorthin. Das ändert die Quelle und den Test.
3. Das Bauergebnis wird als Kopie eingecheckt. Dann gibt es zwei Fassungen im Repo, und ein Test muss erzwingen, dass sie gleich sind.

- **Aufwand:** mittel. Freigabe der Ordner, eine der drei Lösungen bauen und mit `claude plugin validate` prüfen, Katalog-Dateien für zwei Plattformen, Tests, Anleitung. Für Claude und für ChatGPT und Codex je einzeln auszuprobieren.
- **Risiko:** Jeder Kollege braucht Git-Zugang zum privaten Repo mit gespeicherten Zugangsdaten, sonst schlägt die Installation ohne Rückfrage fehl ([C4], [C5]). Wer die Versionsnummer nicht erhöht, liefert kein Update aus ([C3]). Bei Lösung 3 droht eine zweite Fassung.
- **Gewinn:** ein Befehl zum Installieren, ein Befehl zum Aktualisieren, alle auf demselben Stand.

### 4.4 Variante C: eigenes kleines Repo nur für die Pakete

Ein zweites privates Repo enthält nur die gebauten Pakete und die Katalog-Dateien. Ein Ablauf im Haupt-Repo baut bei jeder Änderung und schiebt das Ergebnis hinüber.

- **Aufwand:** groß. Neues Repo, automatischer Bau mit Schreibrecht auf das zweite Repo, ein Zugangsschlüssel dafür, Pflege von zwei Repos.
- **Risiko:** mehr Betrieb und ein weiteres Secret. Der Nutzen ist klein, solange die Skills ohnehin auf Dateien im Haupt-Repo verweisen und der Kollege dieses also auch braucht.
- **Gewinn:** saubere Trennung; ein Kollege könnte Pakete bekommen, ohne den Quelltext zu sehen.

### 4.5 Empfehlung

**Jetzt Variante A.** Begründung: Das Team ist klein, das Bauskript und seine Tests gibt es schon, es braucht keinen neuen Ordner auf oberster Ebene, und alle drei Plattformen nehmen laut Doku eine weitergegebene Datei oder einen Ordner an. Für Hermes braucht es vermutlich gar kein Paket, nur eine Zeile in der Einstellung.

**Später Variante B, zuerst nur für Claude,** sobald mehr als zwei Personen die Pakete benutzen oder sobald Updates von Hand lästig werden. Dann mit einem ADR, weil neue Ordner auf oberster Ebene entstehen.

**Variante C nicht,** solange die Skills auf das Haupt-Repo verweisen.

### 4.6 Versionierung (gilt für jede Variante)

- **Eine Zahl für alle drei Pakete.** Quelle ist `version` in `.claude/plugin-src/plugin.json`. Die anderen Verpackungen übernehmen sie beim Bauen.
- **Jede Änderung an einem Skill erhöht die Zahl.** Vorschlag für später: Ein Test hält eine Prüfsumme der Skills neben der Version fest und schlägt fehl, wenn sich der Inhalt geändert hat und die Zahl nicht. Das verhindert den Fall aus der Claude-Doku, in dem Kollegen auf der alten Fassung bleiben ([C3]).
- **Bedeutung der Stellen:** erste Stelle bei einem Bruch (ein Skill fällt weg oder heißt anders), zweite bei einem neuen Skill, dritte bei einer Korrektur. Solange die Pakete Entwurf sind, bleibt die erste Stelle 0.
- **Jedes Paket nennt in seiner README** Version, Datum und den Commit, aus dem es gebaut wurde.
- **Weitergabe:** Vorschlag ist ein Git-Tag je Fassung und die drei Dateien als Anhang einer Veröffentlichung in GitHub. Das Anlegen eines Tags und einer Veröffentlichung ist ein Schritt auf GitHub und gehört in das Bau-Ticket, nicht in diesen Plan.
- **Das Claude-Konto von Denis** bleibt ein zweiter Ort für einzelne Skills ([`THEIRSTACK_SKILLS.md`](../lead-intelligence/THEIRSTACK_SKILLS.md)). Vorschlag: Sobald das Plugin am Konto installiert ist, werden die einzelnen Skills dort entfernt, damit es nur noch eine Fassung gibt. Das entscheidet Denis, weil es sein Konto ist.

## 5. Was ein Paket darf

### 5.1 Die Regel

Ein Paket liest und leitet an. Schreiben in ein Live-System (n8n, Airtable, LiveKit, Stripe, TheirStack) geschieht nur nach „bestätige“ des Owners. Das ist `AGENTS.md` §4 und gilt für jede Plattform gleich. Ein Skill ist eine Anleitung, keine Freigabe.

Auch kostenpflichtiges Lesen zählt dazu: Bei TheirStack kostet schon eine Zählung Credits (`stepsales-theirstack-suche`).

### 5.2 Vier Schichten, von schwach nach stark

| Schicht | Was sie leistet | Grenze |
| --- | --- | --- |
| 1. Text im Paket | Jeder Skill und jede README nennt die Regel. Das Modell hält sich in der Regel daran. | Ein Text ist keine Sperre. Ein Modell kann ihn übergehen, ein Mensch kann es dazu auffordern. |
| 2. Rückfrage der Plattform | Die Plattform hält vor einem schreibenden Schritt an und fragt den Menschen am Gerät. | Der Mensch am Gerät ist der Kollege, nicht Denis. Die Rückfrage prüft, dass jemand klickt, nicht wer. |
| 3. Sperren im Repo | `.claude/settings.json`, Pflichtprüfungen vor dem Merge, `main` nur per PR. | Wirken nur für Arbeit im Repo und, bei `settings.json`, nur in Claude Code. |
| 4. Zugänge | Ein Kollege, dessen Verbindung nur lesen darf, kann nicht schreiben, gleich was ein Skill oder ein Modell will. | Muss je Kollege und je System eingerichtet werden. |

**Keine Plattform kann prüfen, ob Denis „bestätige“ gesagt hat.** Das Wort ist eine Regel zwischen Menschen. Technisch erzwingen lässt sich nur Schicht 4.

### 5.3 Je Plattform

**Claude**

| | |
| --- | --- |
| Verankert | Regel im Text jedes Skills und in der README des Plugins (dort schon vorhanden); `AGENTS.md` im Repo. |
| Technisch gesichert, heute | Im Repo in Claude Code: `.claude/settings.json` sperrt `.env`-Lesen, Force-Push und `lk agent delete` und erzwingt eine Rückfrage vor `git push`, vor `lk`-Befehlen und vor schreibenden n8n- und Airtable-Werkzeugen. Laut `AGENTS.md` §4 gilt das nicht in Cloud-Threads eines claude.ai-Projekts. |
| Technisch möglich | Ein Plugin kann einen Hook mitbringen, der vor einem Werkzeug-Aufruf läuft und ihn ablehnt ([C6], [C8]). Die Claude-Doku empfiehlt selbst einen Hook statt eines Skills, wenn eine Regel jedes Mal gelten muss ([C6]). |
| Grenzen des Hooks | Im Chat der Claude-App werden Hooks übergangen ([C10]). Ein Hook gilt in jeder Sitzung, in der das Plugin eingeschaltet ist, also auch in anderen Projekten des Kollegen ([C6]). Er muss die Werkzeuge beim Namen nennen; die Namen hängen davon ab, wie der Kollege seine Verbindungen eingerichtet hat. |
| Nicht belegt | Ob ein Hook statt abzulehnen eine Rückfrage erzwingen kann. Die gelesene Stelle von [C8] nennt nur Ablehnen und Erlauben. |
| Nicht zu verwenden | Das Feld `allowed-tools` im Kopf eines Skills. Es gibt Werkzeuge ohne Rückfrage frei ([C7]), also das Gegenteil. Die Felder `disallowed-tools` und `disable-model-invocation` gelten nur in Claude Code und lassen das Hochladen in der Claude-App scheitern ([C7]). |
| Nicht erzwingbar | Dass die Freigabe von Denis kommt. In Chat und Cowork ist die einzige Sperre die Rückfrage der Verbindung und das Recht des Zugangs. |

**ChatGPT und Codex**

| | |
| --- | --- |
| Verankert | Regel im Text jedes Skills. In Codex im Repo zusätzlich `AGENTS.md`, das von selbst geladen wird ([O2]). Für Skills, die zu Live-Schritten führen: `allow_implicit_invocation: false`, dann startet der Skill nur auf ausdrücklichen Aufruf ([O1]). |
| Technisch gesichert (Codex) | Codex arbeitet in einer abgeschirmten Umgebung. In der Voreinstellung ist der Netzzugang aus, und Schritte außerhalb der Umgebung brauchen eine Zustimmung. Aufrufe von Apps und Verbindungen, die sich selbst als zerstörend kennzeichnen, brauchen immer eine Zustimmung ([O7]). |
| Grenzen | Die Zustimmung hängt davon ab, wie die Verbindung ihre Werkzeuge kennzeichnet. Wer die Abschirmung ausschaltet, schaltet auch diese Sperre aus ([O7]). |
| Nicht belegt | Ob ChatGPT im Chat vor jedem schreibenden Schritt einer App nachfragt; ob ein Plugin oder ein Skill eine Zustimmung erzwingen kann ([O7] sagt dazu nichts); was die Hooks in einem Plugin ([O4]) durchsetzen können. |
| Nicht erzwingbar | Dass die Freigabe von Denis kommt. Im Arbeitsbereich lässt sich über Rollen nur regeln, wer Plugins benutzen und hochladen darf ([O6]). |

**Hermes Agent (Annahme)**

| | |
| --- | --- |
| Verankert | Regel im Text jedes Skills. Im Repo gestartet, lädt Hermes `AGENTS.md` ([H3]). |
| Technisch gesichert | Hermes fragt bei gefährlichen Befehlen nach; die Voreinstellung lässt ein Hilfsmodell das Risiko einschätzen, die Einstellung „manual“ fragt immer. Kommt keine Antwort, wird abgelehnt. Schreibende Aufrufe einer Verbindung, die als nicht vertrauenswürdig eingetragen ist, lösen eine Rückfrage aus ([H4]). |
| Grenzen | Die Liste gefährlicher Befehle betrifft Befehle auf dem Rechner, zum Beispiel Löschen. Einen Schritt der Zustimmung für gewöhnliche Netz-Aufrufe beschreibt die Seite nicht ([H4]); ein Aufruf an Airtable oder n8n über die Kommandozeile wäre davon nicht erfasst. Mit ausgeschalteter Prüfung entfallen die Rückfragen ([H4]). |
| Besonderes Risiko | Hermes kann seine Skills selbst ändern, in der Voreinstellung ohne Rückfrage ([H1]). Damit könnte auch die Freigabe-Regel aus einem installierten Skill verschwinden. Gegenmittel laut Doku: `skills.write_approval` einschalten ([H1]). Zusätzlich hilft es, die Skills aus dem Repo-Ordner laden zu lassen, weil dort jede Änderung im Git-Stand sichtbar ist. |
| Nicht belegt | Ob ein Skill selbst eine Zustimmung verlangen kann; wie der Chat-Zugang mit Regeldateien umgeht. |
| Nicht erzwingbar | Dass die Freigabe von Denis kommt. Wer Hermes über einen Chat-Dienst erreicht, bestimmt die Liste der zugelassenen Nutzer ([H4]). |

### 5.4 Vorschlag

1. **Jeder Skill trägt die Regel.** Ein Test im Repo prüft, dass jeder Skill das Wort „bestätige“ und den Verweis auf `AGENTS.md` §4 enthält. Heute fehlt beides in `stepsales-voice-kb`; in `stepsales-neue-kampagne` fehlt der Verweis auf `AGENTS.md`.
2. **Kein Skill gibt Werkzeuge frei.** Kein `allowed-tools` im Kopf; ein Test prüft das.
3. **Kollegen bekommen zuerst nur lesende Zugänge** zu Airtable, n8n und TheirStack (Entscheidung 6). Das ist die einzige Sperre, die auf allen drei Plattformen gleich wirkt.
4. **Kein Hook im ersten Paket.** Er wirkt nur auf zwei von drei Claude-Oberflächen, greift in fremde Projekte des Kollegen ein und hängt an Werkzeugnamen. Neu zu bewerten, wenn ein Kollege schreibende Zugänge bekommt.
5. **Die Anleitung je Plattform nennt die sichere Einstellung:** Codex mit Abschirmung und Zustimmung, Hermes mit `skills.write_approval` an und Verbindungen als nicht vertrauenswürdig.

## 6. Entscheidungen für Denis

Jede Entscheidung nennt alle Möglichkeiten, was jede bedeutet, und eine Empfehlung mit Grund. Nichts davon ist umgesetzt.

### Entscheidung 1: Wie viel sollen die Pakete enthalten?

Die Frage: Reicht es, das Vorhandene zu verpacken, oder sollen die fehlenden Anleitungen dazukommen?

| Möglichkeit | Was drin ist | Was das bedeutet |
| --- | --- | --- |
| A „Nur das Vorhandene“ | die fünf Skills von heute | Sofort machbar. Ein Kollege kann eine Kampagne aufnehmen und mit TheirStack arbeiten. Für Leitfaden, Startprüfung und Betrieb liest er die Doku selbst. Das Ziel aus dem Epic wird nur zum Teil erreicht. |
| B „Kampagne von der Aufnahme bis zum Betrieb“ | die fünf Skills und sechs neue: Einstieg, Kampagne anlegen, Leitfaden, Lead-Regeln, Startprüfung, Betrieb | Ein Kollege wird durch den ganzen Weg einer Kampagne geführt. Sechs Skills sind zu schreiben und zu pflegen. Zwei davon (Startprüfung, Betrieb) hängen an offenen Tickets (#224, #227) und kommen zuletzt. |
| C „Alles, auch die Einrichtung von Grund auf“ | wie B, dazu ein Skill für die Einrichtung des ganzen Systems | Ein Kollege könnte StepSales neu aufsetzen. Die Einrichtung von Grund auf ist laut Technik-Doku nie als Ganzes ausgeführt worden; der Skill würde eine ungeprüfte Reihenfolge weitergeben. Der Fall kommt selten vor. |

**Empfehlung: B.** Grund: Du hast „Projekt“ als Kampagne festgelegt. B deckt genau den Weg einer Kampagne ab. Die Einrichtung von Grund auf (C) ist eine andere Aufgabe, betrifft wenige Personen und ist nicht erprobt. A lässt die Lücke offen, wegen der es die Pakete geben soll.

Vorgeschlagene Reihenfolge beim Bau: Einstieg, Leitfaden, Lead-Regeln, Kampagne anlegen, dann Startprüfung (nach #224) und Betrieb (nach #227).

### Entscheidung 2: Wie kommen die Pakete zum Kollegen?

Die Frage: Datei weitergeben oder Installation per Befehl aus dem Repo?

| Möglichkeit | Was das bedeutet |
| --- | --- |
| A „Ein Bauskript, drei Dateien“ (Abschnitt 4.2) | Du oder Claude bauen die Dateien, der Kollege bekommt sie und lädt sie hoch oder entpackt sie. Kein neuer Ordner im Repo. Updates kommen nur an, wenn jemand die neue Datei weitergibt. Kleiner Aufwand. |
| B „Marktplatz im Repo“ (Abschnitt 4.3) | Der Kollege installiert und aktualisiert mit je einem Befehl. Dafür braucht das Repo zwei neue Ordner auf oberster Ebene, also deine Freigabe und ein ADR, und der Kollege braucht Git-Zugang mit gespeicherten Zugangsdaten. Mittlerer Aufwand, technisch noch nicht ausprobiert. |
| C „Eigenes Repo für die Pakete“ (Abschnitt 4.4) | Saubere Trennung vom Quelltext. Zweites Repo, automatischer Bau, ein weiteres Secret. Großer Aufwand. |

**Empfehlung: A jetzt, B später für Claude.** Grund: A nutzt, was schon gebaut und getestet ist, und reicht für wenige Kollegen. B lohnt sich, sobald Updates von Hand lästig werden. C bringt wenig, solange die Skills auf Dateien im Haupt-Repo verweisen.

### Entscheidung 3: Welches Hermes ist gemeint?

Die Frage: Recherchiert wurde „Hermes Agent“ von Nous Research. Das ist eine Annahme. Bevor ein Hermes-Paket gebaut wird, braucht es von dir drei Angaben:

1. **Welches Hermes?** Das Programm „Hermes Agent“ von Nous Research, ein anderes Produkt mit dem Namen Hermes, oder nur ein Sprachmodell mit dem Namen Hermes in einem anderen Programm?
2. **Welche Version?** Bei Hermes Agent zeigt sie der Befehl `hermes --version` (Befehl nicht geprüft; sonst die Anzeige beim Start).
3. **Wie läuft es?** Auf welchem Rechner oder Server, in der Kommandozeile oder über einen Chat-Dienst, wer benutzt es außer dir, und darf es auf das geklonte Repo zugreifen?

| Antwort | Was das bedeutet |
| --- | --- |
| Hermes Agent von Nous Research, mit Zugriff auf das geklonte Repo | Vermutlich ist kein eigenes Paket nötig. Eine Zeile in der Einstellung lässt Hermes die Skills aus dem Repo lesen. Zu testen durch dich (#242). |
| Hermes Agent, ohne Zugriff auf das Repo | Das Paket ist ein Ordner mit den Skills (`stepsales-skills.zip`). Verweise auf Dateien im Repo laufen dann ins Leere; die wichtigsten Inhalte müssten im Skill selbst stehen (Entscheidung 5). |
| Ein anderes Produkt | Abschnitt 3.4 gilt nicht. Das Format muss neu recherchiert werden. |
| Nur ein Sprachmodell | Es gibt kein Skill-Format. Die Verpackung wäre ein Anweisungstext für das Programm, in dem das Modell läuft. |

**Empfehlung:** #242 bleibt blockiert, bis du die drei Angaben gemacht hast. Grund: Jede der vier Antworten führt zu einem anderen Paket, und ohne Zugang zu Hermes kann Claude keine davon prüfen.

### Entscheidung 4: Kommt Englisch oder Bosnisch dazu?

Die Frage: Sollen die Skills außer auf Deutsch auch in einer anderen Sprache vorliegen?

Zum Verständnis: Ein Skill ist eine Anweisung an den AI-Agent, kein Text für den Menschen. Der Agent kann einem Kollegen in dessen Sprache antworten, auch wenn die Anweisung deutsch ist (Annahme aus dem üblichen Verhalten der Modelle, mit den Paketen nicht geprüft). Feldnamen, Statuswerte und Namen der Tabellen in Airtable sind deutsch und müssen in jeder Sprache deutsch bleiben.

| Möglichkeit | Was das bedeutet |
| --- | --- |
| A „Nur Deutsch“ | Eine Fassung, keine Übersetzung zu pflegen. Ein Kollege, der kein Deutsch liest, kann den Skill selbst nicht prüfen. |
| B „Deutsch als Quelle, dazu eine Sprach-Zeile und übersetzte Anleitungen“ | Die Skills bleiben deutsch. Jeder Skill bekommt den Satz: „Antworte in der Sprache der Person; Feldnamen und Statuswerte bleiben deutsch.“ Nur die kurze Installations-Anleitung gibt es zusätzlich auf Englisch und Bosnisch. Wenig Pflege, weil sich die Anleitung selten ändert. |
| C „Skills vollständig auf Englisch oder Bosnisch oder beides“ | Jede Änderung an einem Skill muss in zwei oder drei Fassungen gemacht werden. Kein Test kann prüfen, ob die Fassungen dasselbe sagen. Bei Regeln wie der Freigabe ist eine abweichende Übersetzung ein Risiko. |

**Empfehlung: B.** Grund: Die Regel „eine Quelle“ aus dem Epic bleibt erhalten, und ein Kollege wird trotzdem in seiner Sprache geführt. Das Dashboard gibt es schon auf Deutsch, Englisch und Bosnisch ([`dashboard/README.md`](../../dashboard/README.md)); dort sind es kurze Texte der Oberfläche, hier wären es lange Anweisungen mit Regeln.

### Entscheidung 5: Braucht der Kollege das Repo, oder soll das Paket allein tragen?

Die Frage: Die Skills verweisen auf Dateien im Repo. Soll das so bleiben?

| Möglichkeit | Was das bedeutet |
| --- | --- |
| A „Repo ist Voraussetzung“ (heutiger Stand) | Die Pakete bleiben klein und veralten langsam, weil sie nur verweisen. Jeder Kollege braucht Lesezugang zum privaten Repo. In einem Chat ohne Zugriff auf Dateien helfen die Verweise nicht. |
| B „Das Paket bringt Kopien der Nachschlage-Doku mit“ | Ein Kollege kann auch ohne Repo arbeiten. Jede Kopie kann veralten; das Bauskript müsste sie bei jedem Bau frisch aus `docs/` nehmen. Im Paket lägen dann auch Kennungen von Tabellen und Workflows, die heute nur im privaten Repo stehen. |

**Empfehlung: A, mit einer Ausnahme.** Grund: Wer eine Kampagne baut, braucht ohnehin das Interface in Airtable und die Tickets, also Zugang zum Projekt. Die Ausnahme ist das, was `stepsales-neue-kampagne` schon tut: Kleine, stabile Dinge (der Aufbau der Aufnahme-Datei) stehen im Skill selbst. Diese Entscheidung hängt mit Entscheidung 3 zusammen, falls Hermes keinen Zugriff auf das Repo hat.

### Entscheidung 6: Welche Zugänge bekommt ein Kollege, und soll es eine technische Sperre im Paket geben?

Die Frage: Wie stark soll „Schreiben nur nach bestätige“ abgesichert sein?

| Möglichkeit | Was das bedeutet |
| --- | --- |
| A „Nur die Regel im Text“ | Kein Aufwand. Die Regel steht in jedem Skill. Es gibt keine Sperre; ein Kollege mit schreibendem Zugang kann schreiben. |
| B „Regel im Text und lesende Zugänge“ | Ein neuer Kollege bekommt für Airtable, n8n und TheirStack zuerst Zugänge, die nur lesen dürfen. Schreiben bleibt bei dir, Adel und Claude. Wirkt auf allen drei Plattformen gleich. Aufwand: je Kollege und je System einen eigenen Zugang anlegen. Ob jedes der drei Systeme einen nur lesenden Zugang anbietet, ist je System zu prüfen. |
| C „Zusätzlich ein Hook im Claude-Plugin“ | Das Plugin lehnt schreibende Werkzeuge ab. Wirkt nur in Cowork und Claude Code, nicht im Chat, nicht in ChatGPT, nicht in Hermes. Wirkt auch in anderen Projekten des Kollegen und kann dort stören. |

**Empfehlung: B.** Grund: Nur der Zugang ist eine Sperre, die kein Modell und kein Klick umgehen kann. Ein Hook (C) deckt eine von drei Plattformen zum Teil ab und hat Nebenwirkungen. A verlässt sich ganz auf den Text.

## 7. Was nach den Entscheidungen folgt

| Ticket | Was es aus diesem Plan übernimmt |
| --- | --- |
| #240 Claude-Plugin | fehlende Skills nach Entscheidung 1; Verweise auf das Projekt-Dokument durch ADR-0030 ersetzen; veralteten Stand in `stepsales-voice-kb` berichtigen; Tests für Freigabe-Regel und Version; Probelauf in einer frischen Session |
| #241 ChatGPT-Paket | zweite Ausgabe des Bauskripts; Anleitung; Probelauf durch Denis. Vorher klären, was in Abschnitt 3.3 „nicht belegt“ ist |
| #242 Hermes-Paket | wartet auf Entscheidung 3 |
| #245 Import | ersetzt später den Hand-Schritt im Skill „Kampagne anlegen“ |
| #224, #227 | liefern die Regeln, auf die die Skills „Startprüfung“ und „Betrieb“ verweisen |
| #228 Doku nachziehen | siehe unten |

Die Titel von #240, #241 und #242 heißen noch „StepSales-Projekt bauen“. Nach der Entscheidung vom 2026-12-09 wäre „Kampagne bauen“ genauer. Dieser Plan ändert keine Tickets.

Was in #228 nachzuziehen wäre (dieser PR fasst die Dateien nicht an):

- `AGENTS.md` §3: Die Struktur nennt `.claude/` (Skills, Quelle des Plugins), `docs/kampagnen/`, `docs/technik/` und `docs/lead-intelligence/` nicht.
- `AGENTS.md` §6: eine Zeile „Skill geändert → Version in `.claude/plugin-src/plugin.json` erhöhen, README des Pakets, Konto nachziehen“.
- `docs/PLAN.md`: Zuordnung der Tickets #235 bis #245.
- `README.md`: Hinweis auf Skills und Plugin.
- `CHANGELOG.md`: Eintrag für diesen Plan.
- [`docs/kampagnen/README.md`](README.md), Tabelle „Wo er verfügbar ist“: Die Zeile „Installierbares Paket für Claude: geplant #240“ ist seit PR #263 überholt.

## 8. Quellen

Alle Seiten wurden am 2026-12-10 abgerufen. Gelesen wurde über ein Abruf-Werkzeug. „Gespeicherte Fassung“ heißt: Das Werkzeug hat eine Kopie von diesem Datum geliefert, nicht den Stand der Minute. „Zusammenfassung“ heißt: Das Werkzeug hat die Fragen zur Seite beantwortet; der volle Text lag nicht vor. „Zum Teil“ heißt: Die Seite war länger als das, was gelesen wurde.

### Claude (Anthropic)

| Kürzel | Seite | Adresse | Hinweis |
| --- | --- | --- | --- |
| C1 | Plugins overview | `https://code.claude.com/docs/en/plugins` | voller Text |
| C2 | Create a marketplace | `https://code.claude.com/docs/en/plugin-marketplaces` | voller Text; die Adresse lieferte diese Seite |
| C3 | Publish and distribute a plugin | `https://code.claude.com/docs/en/plugins/publish.md` | voller Text |
| C4 | Install and manage plugins | `https://code.claude.com/docs/en/plugins/install.md` | voller Text |
| C5 | Host and maintain a marketplace | `https://code.claude.com/docs/en/plugins/host-marketplace.md` | voller Text |
| C6 | Add components to a plugin | `https://code.claude.com/docs/en/plugins/components.md` | voller Text |
| C7 | Skills (Claude Code) | `https://code.claude.com/docs/en/skills.md` | Zusammenfassung, zum Teil (die ersten 100.000 von 112.511 Zeichen) |
| C8 | Hooks | `https://code.claude.com/docs/en/hooks.md` | Zusammenfassung, zum Teil (die ersten 100.000 von 301.881 Zeichen) |
| C9 | Plugins (claude.ai und Cowork) | `https://claude.com/docs/plugins/overview` | voller Text, gespeicherte Fassung vom 2026-10-23 |
| C10 | Plugin feature support across platforms | `https://claude.com/docs/plugins/platform-support` | voller Text, gespeicherte Fassung vom 2026-10-23 |
| C11 | Plugin structure and testing | `https://claude.com/docs/plugins/build` | voller Text, gespeicherte Fassung vom 2026-10-23 |
| C12 | Skills overview | `https://claude.com/docs/skills/overview` | voller Text, gespeicherte Fassung vom 2026-10-27 |
| C13 | Create custom skills | `https://claude.com/docs/skills/how-to` | voller Text, gespeicherte Fassung vom 2026-10-27 |
| C14 | Agent Skills, Specification | `https://agentskills.io/specification` | voller Text; offenes Format, auf das sich alle drei Plattformen berufen |

### ChatGPT und Codex (OpenAI)

| Kürzel | Seite | Adresse | Hinweis |
| --- | --- | --- | --- |
| O1 | Build skills | `https://developers.openai.com/codex/skills.md`, leitet weiter auf `https://learn.chatgpt.com/docs/build-skills.md` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| O2 | AGENTS.md | `https://developers.openai.com/codex/guides/agents-md`, leitet weiter auf `https://learn.chatgpt.com/docs/agent-configuration/agents-md` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| O3 | Build skills (Plugins) | `https://developers.openai.com/plugins/build/skills` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| O4 | Package your plugin | `https://developers.openai.com/plugins/build/plugins` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| O5 | Connect and test your plugin | `https://developers.openai.com/plugins/deploy/connect-chatgpt` | Zusammenfassung, gespeicherte Fassung vom 2026-12-09 |
| O6 | Plugins in ChatGPT (Hilfe) | `https://help.openai.com/en/articles/20001256-plugins-in-chatgpt` | Zusammenfassung, gespeicherte Fassung ohne Datum; die Seite nennt „Updated: 7 days ago“ |
| O7 | Agent approvals & security | `https://learn.chatgpt.com/docs/agent-approvals-security.md` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| O8 | Developer commands | `https://learn.chatgpt.com/docs/developer-commands.md?surface=cli` | Zusammenfassung |

Nicht gelesen (siehe Abschnitt 3.3): `https://help.openai.com/en/articles/20001066-skills-in-chatgpt`, `https://help.openai.com/en/articles/10169521-projects-in-chatgpt`, `https://developers.openai.com/codex/build-plugins`.

### Hermes Agent (Nous Research, Zuordnung ist eine Annahme)

| Kürzel | Seite | Adresse | Hinweis |
| --- | --- | --- | --- |
| H1 | Skills System | `https://hermes-agent.nousresearch.com/docs/user-guide/features/skills`, leitet weiter auf `https://hermesagent.com/docs/user-guide/features/skills` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| H2 | Plugins | `https://hermesagent.com/docs/user-guide/features/plugins` | Zusammenfassung, zum Teil (die ersten 100.000 von 124.995 Zeichen) |
| H3 | Context Files | `https://hermesagent.com/docs/user-guide/features/context-files` | Zusammenfassung, gespeicherte Fassung vom 2026-12-10 |
| H4 | Security | `https://hermesagent.com/docs/user-guide/security` | Zusammenfassung, zum Teil (die ersten 100.000 von 122.066 Zeichen) |

### Im Repo gelesen (Commit `a481aad`)

`.claude/skills/*/SKILL.md` (fünf Dateien), `.claude/plugin-src/` (drei Dateien), `.claude/settings.json`, `agent/tests/test_plugin_paket.py`, `docs/kampagnen/` (vier Dateien), `docs/technik/README.md`, `06-kampagnen.md`, `07-betrieb-und-einrichtung.md`, `docs/runbooks/README.md`, `kampagnen-verwaltung.md`, `deploy.md` (Abschnitt „Deploy mit Kampagnen“), `docs/testing/README.md`, `CHANGE-RULES.md`, `TESTER-AGENTS.md`, `TESTER-PROJEKTANWEISUNG.md`, `docs/lead-intelligence/THEIRSTACK_SKILLS.md`, `docs/adr/0028-…`, `0030-…`, `AGENTS.md`. Von den übrigen Runbooks, Technik-Seiten und `n8n/workflows/README.md` nur die Überschriften.

Auf GitHub gelesen (2026-12-10): Issues #239, #235, #240, #241, #242, #244, #245 mit Kommentaren; PR #263 und #266 mit Dateiliste.
