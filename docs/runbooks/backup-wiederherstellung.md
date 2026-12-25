# Runbook: Backup und Wiederherstellung (#227)

- **Stand:** 2026-12-10.
- **Quelle:** offizielle Airtable-Hilfe und n8n-Doku (Adressen und Abrufdatum in Abschnitt 7), [`n8n/workflows/README.md`](../../n8n/workflows/README.md), [`airtable/schema.md`](../../airtable/schema.md), [`SECURITY.md`](../../SECURITY.md), die Runbooks in diesem Ordner. Quelltext und README auf `main`, Commit `b6d3da2` (mit dem Abgleich aus #283).
- **Nicht geprüft:** kein Live-System. Welche Snapshots es in Airtable gibt, welche Versionen n8n noch hat und ob die Instanz selbst gesichert wird, wurde nicht gelesen.
- **Geprobt am 2026-12-23 (Airtable, Teile A, B und C2):** Papierkorb, Revisionsverlauf und Snapshot einer Wegwerf-Base. Ergebnis in Abschnitt 5. **Nicht geprobt:** ein Snapshot der Produktions-Base (C1) und der n8n-Rückfall (Teil D, Abschnitt 3). Dafür bleibt dieses Runbook eine Anleitung nach der Dokumentation der Anbieter.

## Auslöser

- Datensätze, Felder oder eine Tabelle wurden gelöscht oder falsch überschrieben (von Hand, durch einen Workflow, durch einen Import).
- Ein Workflow in n8n ist nach einer Übernahme falsch und soll auf einen früheren Stand zurück.
- Vor einem Schritt, der viele Datensätze ändert: vorher sichern (Abschnitt 2.3, „Snapshot von Hand nehmen“).

Zuerst immer eindämmen: Wählen stoppen nach [`kill-switch.md`](kill-switch.md). Ein Workflow, der weiterläuft, schreibt sonst in die Daten, die gerade wiederhergestellt werden.

## 1. Überblick

| System | Was dort liegt | Sicherung | Rückweg |
| --- | --- | --- | --- |
| Airtable | alle Daten: Leads, Anrufe, Angebote, Kampagnen, `Config` | Papierkorb, Revisionsverlauf, Snapshots (alle von Airtable), CSV-Export von Hand | Abschnitt 2 |
| n8n | Workflows, Credentials, Ausführungen | Workflows: Quelltext im Repo. Alles andere: Abschnitt 4 | Abschnitt 3 |
| LiveKit Cloud | Agent-Versionen, Secrets, Telefonie | Agent-Code im Repo; Versionen in LiveKit | [`rollback.md`](rollback.md) |
| Cloudflare | Dashboard-Worker, Secrets, Access | Code im Repo unter `dashboard/` | [`dashboard.md`](dashboard.md), „Rollback“ |
| GitHub | Quelltext, Doku, Issues | das Repo selbst; `main` ist gegen Force-Push und Löschen gesperrt ([`SECURITY.md`](../../SECURITY.md)) | PR reverten |

## 2. Airtable

Die Base liegt laut [`schema.md`](../../airtable/schema.md) seit dem 2026-12-06 in einem Workspace mit Team-Tarif. Ob das heute noch gilt, wurde nicht gelesen. Die Fristen unten gelten für den Tarif „Team“.

### 2.1 Die Mittel

| Mittel | Was es enthält | Aufbewahrung (Team) | Wer | Beleg |
| --- | --- | --- | --- | --- |
| **Papierkorb der Base** | gelöschte Datensätze, Felder, Tabellen, Ansichten, Erweiterungen, Interfaces und Interface-Seiten | 7 Tage | Datensätze und Ansichten: ab Rolle Editor. Tabellen und Felder: ab Rolle Creator | Q2 |
| **Papierkorb des Workspace** | gelöschte Bases und Workspaces | 30 Tage. Lässt sich nicht von Hand leeren | nur Rolle Owner | Q2 |
| **Revisionsverlauf je Datensatz** | wer welchen Feldwert wann geändert hat: Personen, Automationen, Sync, API, Formulare. Dazu Kommentare. Nicht enthalten: Änderung einer Formel, eines Feldtyps, Umbenennen einer Auswahl | 1 Jahr | alle, die an der Base mitarbeiten | Q3 |
| **Snapshot der Base** | die ganze Base. Ausdrücklich genannt: Interfaces ja, Kommentare an Datensätzen ja, Revisionsverlauf nein. Zu einer Base zählt die Seite Tabellen, Ansichten, Datensätze, Interfaces, Automationen und Erweiterungen | 1 Jahr | von Hand nehmen: ab Rolle Editor. Wiederherstellen: wer in einem Workspace die Rolle Creator hat | Q1 |
| **CSV-Export einer Ansicht** | alle Feldwerte, die in der Ansicht sichtbar sind. Anhänge nur als Dateiname und Adresse; die Adresse läuft nach einigen Stunden ab. Nicht enthalten: Kommentare, Feldbeschreibungen | so lange, wie die Datei aufbewahrt wird. Airtable hebt sie nicht auf | Der Ersteller der Base kann den Download abschalten | Q4 |

Wichtig zu Snapshots (Q1):

- Airtable nimmt Snapshots **von selbst**, je nachdem, wie viel in der Base gearbeitet wird. Bei viel Nutzung ist das in der Regel mindestens einer am Tag. Einen festen Zeitplan kann man nicht einstellen.
- Einen Snapshot kann man **von Hand** nehmen. Danach muss man einige Stunden warten, bis der nächste geht.
- **Wiederherstellen legt immer eine neue Base an.** Die bestehende Base lässt sich nicht auf einen alten Stand zurücksetzen.
- In der neuen Base ändert sich nur die Base-ID. Die IDs von Datensätzen, Ansichten, Tabellen und Interfaces bleiben gleich. Feld-IDs nennt die Seite nicht ausdrücklich.
- Die neue Base hat keinen Revisionsverlauf.

### 2.2 Welches Mittel wann

| Lage | Erstes Mittel | Wenn das nicht reicht |
| --- | --- | --- |
| Datensatz, Feld oder Tabelle gelöscht, vor weniger als 7 Tagen | Papierkorb der Base | Snapshot |
| Ein Feldwert wurde falsch überschrieben, wenige Datensätze | Revisionsverlauf: alten Wert ablesen und von Hand zurückschreiben | Snapshot |
| Viele Datensätze falsch überschrieben (Workflow, Import) | Snapshot von vor dem Fehler | Revisionsverlauf je Datensatz |
| Gelöscht vor mehr als 7 Tagen | Snapshot | – |
| Ganze Base gelöscht, vor weniger als 30 Tagen | Papierkorb des Workspace | Snapshot, soweit noch erreichbar: nicht belegt (Abschnitt 2.5) |

Rückgängig mit Strg+Z hilft nur der Person, die den Fehler gerade selbst gemacht hat, im selben Browser-Tab. Änderungen durch API, Automation oder andere Personen nimmt es nicht zurück (Q3). Alle Workflows schreiben über die API.

### 2.3 Schritte

**Aus dem Papierkorb der Base wiederherstellen (Q2)**

1. Base öffnen.
2. Oben rechts neben „Share“ auf das Symbol für den Verlauf der Base klicken.
3. „Trash“ wählen.
4. Beim Datensatz, Feld oder bei der Tabelle auf „Restore“ klicken.
5. Kontrolle: Der Datensatz steht wieder in der Tabelle. Verknüpfungen zu anderen Datensätzen von Hand prüfen; ob sie mit zurückkommen, ist nicht belegt.

**Einen Feldwert aus dem Revisionsverlauf zurückholen (Q3)**

1. Den Datensatz aufklappen. Der Verlauf steht in der aufgeklappten Ansicht.
2. Den alten Wert, die Uhrzeit und den Urheber der Änderung ablesen.
3. Den alten Wert von Hand in das Feld schreiben. Einen Knopf „Wiederherstellen“ nennt die Hilfeseite nicht.
4. Kontrolle: Im Verlauf steht ein neuer Eintrag mit dem alten Wert.

**Snapshot von Hand nehmen (Q1)**

1. Base öffnen, oben rechts auf das Symbol für den Verlauf der Base klicken.
2. „Snapshots“ wählen, dann „Take a snapshot“.
3. Uhrzeit notieren. Sie ist später der Name, unter dem man den Snapshot findet.

**Aus einem Snapshot wiederherstellen (Q1)**

1. Base öffnen, Symbol für den Verlauf der Base, „Snapshots“.
2. Den Snapshot von vor dem Fehler wählen.
3. Der neuen Base einen Namen geben, der sie als Kopie kenntlich macht, und „Create“ klicken.
4. Es entsteht eine **zweite Base** mit dem alten Stand. Die Produktions-Base bleibt, wie sie ist.
5. Die fehlenden oder falschen Datensätze in der Kopie suchen und ihre Werte in die Produktions-Base übertragen (kopieren oder über einen CSV-Export der Kopie).
6. Verknüpfungen in der Produktions-Base von Hand neu setzen.
7. Kontrolle: Stichprobe gegen die Kopie, Feld für Feld.
8. Die Kopie löschen. Sie enthält alle Personendaten der Base. Nach dem Löschen liegt sie noch 30 Tage im Papierkorb des Workspace und lässt sich dort nicht von Hand entfernen (Q2).

Annahme, nicht belegt: Ein Datensatz, der in der Produktions-Base neu angelegt wird, bekommt eine neue Datensatz-ID. Dann zeigen alte Verknüpfungen und gespeicherte IDs (zum Beispiel `Anrufe`, `Angebote`) nicht mehr auf ihn. Deshalb zuerst den Papierkorb versuchen.

**Ganze Base gelöscht (Q2)**

Eine gelöschte Base wird nicht sofort entfernt, sie kommt in den Papierkorb des Workspace (Q5).

1. Airtable-Startseite, Profilbild, „Trash“.
2. Bei der Base auf „Restore“. Das kann nur die Rolle Owner.

**CSV-Export als zusätzliche Sicherung (Q4)**

1. Eine Grid-Ansicht ohne Filter und ohne ausgeblendete Felder öffnen. Exportiert wird nur, was die Ansicht zeigt.
2. Pfeil neben dem Namen der Ansicht, „Download CSV“. Das geht nur im Browser und in der Desktop-App.
3. Je Tabelle einmal. Die Datei enthält Personendaten: nicht ins Repo legen (`AGENTS.md` §7), Ablage entscheidet Denis.

### 2.4 Was eine wiederhergestellte Base für StepSales bedeutet

Eine Base aus einem Snapshot hat eine **neue Base-ID** (Q1). Die Base-ID steht fest im Quelltext jedes Workflows (Konstante `BASE`, zum Beispiel [`follow-up-sequenz.ts`](../../n8n/workflows/src/follow-up-sequenz.ts) Z. 3) und in der Einstellung des Dashboards (`dashboard/wrangler.jsonc`). Die Tokens sollen laut [`SECURITY.md`](../../SECURITY.md) nur für die eine Base gelten.

Daraus folgt:

- Die Kopie ist eine **Quelle zum Zurückkopieren**, kein Ersatz. Kein Workflow und nicht das Dashboard arbeiten von selbst mit ihr.
- Soll die Kopie die Produktions-Base ersetzen (die alte ist verloren), müssen die Base-ID in allen Workflow-Dateien, in `airtable/schema.md`, `schema.json` und im Dashboard geändert, zwei neue Tokens angelegt und alle Workflows neu übernommen werden. Das ist ein eigener Umbau mit PR und „bestätige“, kein Schritt dieses Runbooks.

### 2.5 Nicht belegt

Diese Punkte beantworten die gelesenen Hilfeseiten nicht. Die Probe vom 2026-12-23 (Abschnitt 5) hat zwei davon geklärt: Ein Datensatz kommt aus dem Papierkorb mit derselben ID und mit seiner Verknüpfung auf beiden Seiten zurück. In einer Base aus einem Snapshot bleiben Tabellen-, Feld- und Datensatz-IDs gleich, nur die Base-ID ist neu. Offen bleibt:

- Ob Automationen in einer Base aus einem Snapshot ein- oder ausgeschaltet sind. Die Base hat laut [`SECURITY.md`](../../SECURITY.md) (Prüfung vom 2026-12-10) keine Automationen.
- Ob Snapshots einer gelöschten Base noch erreichbar sind, wenn die 30 Tage im Papierkorb vorbei sind.
- Ob für Snapshots aus der Zeit im Free-Workspace (bis 2026-12-06) die Frist von 2 Wochen galt. Q1 nennt nur, dass Anhänge fehlen können, wenn die Frist unter einem früheren Tarif abgelaufen ist.
- Wie oft Airtable für diese Base wirklich einen Snapshot nimmt. Das zeigt nur die Liste „Snapshots“ in der Base.

## 3. n8n: Rückfall über das Repo

### 3.1 Warum über das Repo

- n8n hebt alte Versionen eines Workflows nur kurz auf. [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md) hält fest: „n8n hält alte Versionen nur etwa 24 Stunden“ (Abschnitt „Stand in n8n: Anzeige an die Agentin“, „Rückweg“). Am 2026-12-06 waren die Rückfall-Versionen vom 2026-12-02 weg; die Abfrage meldete „pruned by workflow history retention“ (Abschnitt „Stand in n8n (2026-12-02, #106)“, Nachtrag).
- Beim Abgleich am 2026-12-10 gab es in n8n je Workflow genau eine Version ([`n8n-abgleich.md`](n8n-abgleich.md), „Grenzen“).
- Die n8n-Doku nennt die Frist: Versionen der letzten 24 Stunden gibt es für alle; länger nur in höheren Tarifen (Q6). Welcher Tarif auf der Instanz läuft, ist nicht geprüft.
- Die Quelltexte in `n8n/workflows/src/` sind die versionierte Fassung der Workflows (README, Kopf). Der sichere Rückweg ist deshalb ein Commit im Repo.

**Innerhalb von 24 Stunden** geht es auch in n8n selbst: Workflow öffnen, Verlauf, bei der Version „Restore version“ (Q6). Die Version davor steht bei jeder Übernahme in der Chronik (`n8n/workflows/CHRONIK.md`) (Spalte „Version davor“ bzw. „Rückfall“).

### 3.2 Schritte: Workflow aus dem Quelltext eines Commits wiederherstellen

Jeder Schritt, der in n8n schreibt, braucht „bestätige“ (`AGENTS.md` §4).

1. **Eindämmen.** `Config.dial_enabled` = `false` ([`kill-switch.md`](kill-switch.md)).
2. **Ziel-Commit bestimmen.** Das ist der Stand, der vor der fehlerhaften Übernahme in n8n lief. Er steht in der README beim Eintrag der Übernahme (Tabelle in 3.3).
3. **Datei aus dem Commit holen,** ohne den Arbeitsstand zu wechseln:

   ```bash
   git show <commit>:n8n/workflows/src/<datei>.ts > /tmp/<datei>.<commit>.ts
   ```

   In einem flachen Klon fehlen ältere Commits. Dann meldet `git show` „Not a valid object name“. Abhilfe: die Datei über GitHub lesen (`gh api "repos/dsactivi-2/StepSales_v2/contents/n8n/workflows/src/<datei>.ts?ref=<commit>"`) oder den Klon vervollständigen.
4. **Stand in n8n lesen und mit der Datei vergleichen,** bevor etwas geändert wird: nach [`n8n-abgleich.md`](n8n-abgleich.md). Als `--source` dient die Datei aus Schritt 3 (am 2026-12-10 mit `--source-only` an `dispatcher.ts` aus `75f5285` ausprobiert). Die Regeln dort gelten auch hier: in n8n nur lesen, Definitionen aus n8n nicht ins Repo legen.
5. **Übernehmen** mit dem n8n-MCP: erst `validate_workflow`, dann `update_workflow` mit einzelnen Operationen (Code ersetzen, Nodes und Verbindungen anpassen). So bleiben Workflow-ID, Webhook-Pfad und die zugewiesenen Credentials erhalten (Chronik (`n8n/workflows/CHRONIK.md`), „Stand in n8n (2026-12-02, #106)“, „Wie übernommen“). **Nicht neu anlegen:** Ein neu angelegter Workflow bekommt eine neue ID, und n8n weist ihm von selbst Credentials zu, die zu einem anderen Projekt gehören können (README, „Credentials“, „Achtung“). Die IDs der Workflows stehen fest in den Aufrufern.
6. **Zurücklesen und vergleichen,** wieder nach [`n8n-abgleich.md`](n8n-abgleich.md): Code, Nodes und Verbindungen gleich der Datei aus dem Commit. Die Einstellungen (Zeitzone, Timeout, Error-Workflow, erlaubte Aufrufer) stehen nicht im Quelltext; sie von Hand gegen die Übersicht der README prüfen.
7. **Credentials je Node prüfen.** Kein Node darf ein Credential eines anderen Projekts tragen.
8. **Aktiv oder inaktiv wie vorher lassen.** n8n trennt Entwurf und veröffentlichte Version. Bei einem veröffentlichten Workflow wirkt die Änderung erst nach dem Veröffentlichen der neuen Version; das ist ein eigener Schritt mit eigenem „bestätige“ (Chronik (`n8n/workflows/CHRONIK.md`), „Stand in n8n: Anzeige an die Agentin“ und „Veröffentlicht und verknüpft“).
9. **Passt der Agent dazu?** Dispatcher und Agent müssen zusammenpassen ([`deploy.md`](deploy.md), „Deploy mit Kampagnen“, Tabelle). Bei Bedarf zusätzlich [`rollback.md`](rollback.md).
10. **Eintragen** in `n8n/workflows/README.md`: was, wann, mit welcher Freigabe, Version danach und davor, wie geprüft, was nicht geprüft, Rückweg.
11. **Freigeben** nach [`kill-switch.md`](kill-switch.md), „Wieder freigeben“.

Felder in Airtable, die ein neuerer Stand angelegt hat, können bleiben. Ein älterer Workflow liest und schreibt sie nicht (so in der README bei jeder Übernahme vermerkt).

### 3.3 Rückfall-Commits

Maßgeblich ist immer der Eintrag in [`n8n/workflows/README.md`](../../n8n/workflows/README.md). Diese Tabelle ist ein Auszug vom 2026-12-10.

| Übernahme | Rückfall laut README | Abschnitt der README |
| --- | --- | --- |
| Kampagnen im Dispatcher (#212) | `main` `75f5285` | „Quelltext weiter als n8n: Kampagnen im Dispatcher“ |
| Aktionen im Angebot (#213) | `main` vor #213 | „… Aktionen im Angebot“ |
| Kampagne im Inbound (#214) | `main` vor #214 | „… Kampagne im Inbound“ |
| Kampagne am Lead (#215) | `main` vor #215 | „… Kampagne am Lead“ |
| Lead-Regeln als Parameter (#216) | `main` vor #216 | „… Lead-Regeln als Parameter“ |
| Anzeige an die Agentin (#152, PR #165) | `3efded4` | „Stand in n8n: Anzeige an die Agentin“, „Rückweg“ |
| Lead-Workflows (#149) | Lead-Quellen: vier Code-Nodes aus `124f472`; „Leads berechnen“ aus `3351e75`; „Anzeigen vorbereiten“ aus `3c866e4` | „Stand in n8n: Lead-Workflows“ |
| #58, #59, #60 (Dispatcher, Ergebnisabgleich, Agent-Tools) | „Stand vor #58, #59, #60“, ohne Commit | „Stand in n8n (2026-12-02, #106)“, Nachtrag |

Die fünf Kampagnen-Stände (#212 bis #216) sind in n8n übernommen (#281). Die Rückfall-Versionen stehen in der README der Workflows.

Ergänzung aus `git log` (ermittelt am 2026-12-10 im Klon, nicht aus der README): Für `dispatcher.ts`, `agent-tools.ts`, `inbound.ts`, `leads-aus-firmen.ts` und `lib/lead-core.js` ist `75f5285` der letzte Stand auf `main` ohne Kampagnen. Die erste Kampagnen-Änderung an einer dieser Dateien ist der Merge direkt danach (`054e2ea`, PR #269). Achtung bei den Lead-Dateien: Zwischen `75f5285` und heute liegen auch Änderungen ohne Kampagnen-Bezug (#279). Wer auf `75f5285` zurückgeht, nimmt sie mit zurück. Die Commits `3efded4`, `124f472`, `3351e75` und `3c866e4` gibt es auf GitHub (über die API gelesen am 2026-12-10).

### 3.4 Was dieser Weg nicht leistet

Er stellt nur her, was im Repo steht, und er stellt keine Daten wieder her. Was ein falscher Workflow in Airtable geschrieben hat, behebt Abschnitt 2.

Ob n8n dem Quelltext gleicht, zeigt der Abgleich vom 2026-12-10 ([`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Stand in n8n: Abgleich mit dem Quelltext“). In n8n wurde dafür nur gelesen, zwischen 15:36 und 15:50 Uhr (Europe/Sarajevo); verglichen wurde mit `main` `04634f0`.

| Ergebnis laut README | Workflows |
| --- | --- |
| Gleich: Code, Nodes, Parameter, Credential-Namen, Verbindungen, Notiz, Gruppen | Mail senden, Nach Zahlung, Follow-up-Sequenz, Alert, Tagesbericht |
| Code, Nodes und Verbindungen gleich, Abweichung an anderer Stelle (nicht angeglichen) | Löschfrist Leads: eine Gruppe nur in n8n. LiveKit-Ereignisse: Credential-Name an einem Node, drei Gruppen nur in n8n. Zahlung: Credential-Name an acht Stripe-Nodes. Ergebnisabgleich: Hinweistext an einem Node |
| Nicht geprüft, weil archiviert (n8n gibt sie nicht heraus) | Lead-Stichprobe (Apify), Import Stichprobe → Leads |
| Nicht verglichen, weil der Quelltext weiter ist als n8n (#281) | Dispatcher, Inbound, Agent-Tools, Leads aus Firmen, Lead-Quellen (Apify) |
| Nicht Teil des Abgleichs | Fehler-Stopp, Anzeigentext nachtragen (einmalig) |

Was die README dazu einschränkt:

- **Übertragung von Hand:** Acht der neun gelesenen Definitionen kamen als Text und wurden von Hand in Dateien übertragen. Bei sieben war der Quelltext der Code-Nodes vorher nicht gelesen. Bei „Löschfrist Leads“ war er es; der Beleg ist dort schwächer.
- **Nicht geprüft:** kein Lauf in n8n; ob die Credentials funktionieren (verglichen wird nur der Name); Position und Größe auf der Arbeitsfläche, Beschreibung, Tags, Pin-Daten.
- **Stand zum Zeitpunkt des Lesens:** Der Quelltext der Löschfrist ist seitdem weiter als n8n (Chronik (`n8n/workflows/CHRONIK.md`), „Quelltext weiter als n8n: Löschfrist erfasst die TheirStack-Felder“).

Für einen Rückfall folgt daraus (Chronik (`n8n/workflows/CHRONIK.md`), „Erster Abgleich“, Abweichungen 1 und 2): Die Gruppen in „Löschfrist Leads“ und „LiveKit-Ereignisse“ stehen nur in n8n; wer den Workflow aus dem Quelltext neu anlegt, verliert sie. Die Credential-Namen für LiveKit und Stripe sind im Quelltext andere als in n8n; beim Neuanlegen weist n8n eine andere Credential zu. Auch deshalb Schritt 5: ändern, nicht neu anlegen, und danach Schritt 7.

## 4. Was nicht gesichert ist oder von Hand gesichert werden muss

| Was | Stand | Was im Verlustfall zu tun ist |
| --- | --- | --- |
| **Credentials in n8n** (Airtable, Gmail, Kalender, LiveKit, Stripe, Telegram, TheirStack, Apify, Tools-Secret) | Nicht im Repo, mit Absicht (`AGENTS.md` §7). Im Repo stehen nur Namen und Zweck ([`SECURITY.md`](../../SECURITY.md), „Tokens und Secrets: Name und Ort“) | Beim Anbieter neu ausstellen, in n8n neu anlegen, jedem Node neu zuweisen. Das Tools-Secret muss in n8n und beim Agent gleich sein |
| **Einstellungen je Workflow in n8n** (Zeitzone, Timeout, Error-Workflow, erlaubte Aufrufer, Zuweisung der Credentials) | Sollwerte in der Übersicht der README. Nach jedem Anlegen von Hand zu setzen | nach der README setzen und zurücklesen |
| **Ausführungen in n8n** und die Data Table „StepSales Lead-Stichprobe“ | nicht gesichert | nicht wiederherstellbar |
| **Die n8n-Instanz selbst** (Datenbank, Verschlüsselungs-Schlüssel) | nicht belegt: Im Repo steht nichts dazu | Frage 1 in Abschnitt 6 |
| **Secrets der Agents in LiveKit Cloud** | Nicht im Repo. Namen in [`deploy.md`](deploy.md), „Secrets je Modus“ | neu setzen (`lk agent update-secrets`, nur nach „bestätige“) |
| **Telefonie in LiveKit** (Trunks, Dispatch-Regel) und der eingetragene Webhook | von Hand eingerichtet, nicht im Repo | nach [`inbound.md`](inbound.md) und Chronik (`n8n/workflows/CHRONIK.md`) („Rückfall bei Anrufen ohne Ergebnis“) neu einrichten |
| **Secrets des Dashboards in Cloudflare** und die Access-Regel | Nicht im Repo. Namen in [`dashboard.md`](dashboard.md) | neu setzen nach [`dashboard.md`](dashboard.md), Schritte 3 und 4 |
| **Einstellungen in Stripe** (Unternehmensdaten, Nummernkreis, Steuersatz, Zahlungsarten, Webhook) | von Hand eingerichtet. Sollwerte in [`stripe-test.md`](stripe-test.md) | nach [`stripe-test.md`](stripe-test.md) neu einrichten. Die ID des Steuersatzes steht in `Config.stripe_tax_rate_id` |
| **Transkripte und Traces** (LiveKit, Langfuse) | liegen nur beim Anbieter | Aufbewahrung offen ([`SECURITY.md`](../../SECURITY.md), „Personendaten“) |
| **Airtable-Snapshot vor einem großen Schritt** | Airtable nimmt Snapshots von selbst, aber nicht zu einem festen Zeitpunkt | vor dem Schritt von Hand einen nehmen (Abschnitt 2.3) |
| **CSV-Export außerhalb von Airtable** | gibt es nur, wenn ihn jemand anlegt | Abschnitt 2.3; ob und wie oft, ist nicht entschieden (Frage 2) |
| **Revisionsverlauf** | steckt nicht im Snapshot und lässt sich nicht exportieren (Q1, Q3) | bleibt nur in der ursprünglichen Base |
| **Anhänge** (zum Beispiel der Datensatz an `Stellenanzeigen`) | im Snapshot, nicht im CSV-Export (dort nur eine Adresse, die abläuft) | nur über einen Snapshot |
| **Regelsatz „main schutz“ auf GitHub** | Einstellung im Repo, nicht in einer Datei | Sollwerte in [`SECURITY.md`](../../SECURITY.md), „Schutz von `main`“ |

## 5. Probe der Wiederherstellung mit Testdaten

**Stand: am 2026-12-23 durchgeführt, Teile A, B und C2 bestanden.** Freigabe: Adel im Chat („Kreni sa C2“). Durchgeführt von Claude über die Airtable-API und die Airtable-Oberfläche im Browser. Teil C1 und Teil D sind nicht durchgeführt.

### Ergebnis vom 2026-12-23

Zeiten in UTC. `Config.dial_enabled` stand vorher und nachher auf `false`.

| Teil | Ergebnis | Festgehalten |
| --- | --- | --- |
| Vorbereitung | fünf Test-Datensätze angelegt, 12:18 | `Kampagnen` `recTCEFNV9VbR7aMo`, `Leitfäden` `recgCFUfPBQDjXGjh`, `Lead-Regeln` `recn1w8e7QukzobWc`, `Aktionen` `rec48uPtv75aFM5zd` und `recbhYy5Q0f5iflDO` |
| A: Papierkorb | bestanden | „TEST Aktion 227“ gelöscht und nach etwa 20 Sekunden aus dem Papierkorb der Base zurückgeholt. Dieselbe Datensatz-ID, alle Feldwerte wie vorher. Die Verknüpfung zur Test-Kampagne ist auf beiden Seiten wieder da |
| B: Revisionsverlauf | bestanden, mit einer Lücke | `Ziel` auf „TEST Ziel B“ geändert. Der Verlauf im aufgeklappten Datensatz zeigt das Anlegen und die Änderung von „TEST Ziel A“ auf „TEST Ziel B“ mit Urheber und Zeit. Alten Wert zurückgeschrieben, `Ziel` zeigt „TEST Ziel A“. Lücke: Den Eintrag für das Zurückschreiben hat danach niemand im Verlauf abgelesen |
| C2: Snapshot | bestanden | Wegwerf-Base „TEST Restore-Probe 227“ (`appXK8e1WIkWKOya0`), eine Tabelle, drei Datensätze. Snapshot von Hand um 12:20. Danach einen Datensatz gelöscht und ein Feld geändert. Kopie aus dem Snapshot: „TEST KOPIE Probe 227 – löschen“ (`appcXd6DHNWZiTXy9`). Die Kopie hat alle drei Datensätze mit den alten Werten. Base-ID neu, Tabellen-ID, Feld-IDs und Datensatz-IDs gleich. Dauer vom Klick auf den Snapshot bis zur fertigen Kopie: unter 10 Sekunden. Die Kopie entsteht im selben Workspace |
| Aufräumen | erledigt | Die fünf Test-Datensätze gelöscht (7 Tage im Papierkorb der Base), beide Wegwerf-Bases gelöscht (im Papierkorb des Workspace). In `Kampagnen`, `Leitfäden`, `Lead-Regeln` und `Aktionen` steht kein „TEST … 227“ mehr |

Was die Probe nicht zeigt:

- **Kein Beweis an der Produktions-Base.** C2 zeigt nur, dass der Mechanismus geht. Die Wegwerf-Base lag in einem Free-Workspace (Snapshot-Frist dort 2 Wochen) und hatte drei Datensätze. Wie lange eine Kopie der echten Base braucht und ob Interface und Verknüpfungen mitkommen, ist nicht geprobt (C1).
- **Die Wahl von C2 hat Adel getroffen, nicht Denis** (Frage 3 in Abschnitt 6). Will Denis C1, ist das eine eigene Probe.
- **Kontrolle in n8n nicht gemacht:** Ob in der Zeit der Probe ein StepSales-Workflow geschrieben hat, wurde nicht gelesen. An echten Datensätzen hat die Probe nichts geändert.
- **Teil D (n8n) nicht durchgeführt.**

Die Probe schreibt und löscht in der Produktions-Base. Sie braucht ein „bestätige“ von Denis oder Adel für: fiktive Datensätze anlegen, ändern und löschen, einen Snapshot nehmen, eine Base aus dem Snapshot anlegen und diese Base wieder löschen (`AGENTS.md` §4: Schreiben in Produktions-Airtable, Löschen von Daten). Teil D braucht ein zweites „bestätige“ für n8n.

### Vorbereitung

1. `Config.dial_enabled` steht auf `false` und bleibt es.
2. Fünf fiktive Datensätze anlegen. Alle Namen beginnen mit „TEST“. Kein Workflow liest sie: Die Kampagne ist `Entwurf`, Regel und Aktion sind nicht aktiv ([`kampagnen-betrieb.md`](kampagnen-betrieb.md), Abschnitt 1.2).

| Tabelle | Felder |
| --- | --- |
| `Kampagnen` | `Kampagne` = „TEST Wiederherstellung 227“, `Kampagnen-ID` = `TEST_RESTORE_227`, `Status` = `Entwurf`, `Produkt` = „TEST Produkt, fiktiv“, `Testdaten` = an, `Notiz` = „fiktiv, Probe #227“. `Start` und `Rechtsgrundlage` leer |
| `Leitfäden` | `Leitfaden` = „TEST Leitfaden 227“, `Kampagne` = die Test-Kampagne, `Einsatz` = `standard`, `Status` = `Entwurf`, `Version` = `test-227.1`, `Ziel` = „TEST Ziel A“ |
| `Lead-Regeln` | `Regel` = „TEST Regel 227“, `Kampagne` = die Test-Kampagne, `Aktiv` = aus, `Scraping aktiv` = aus |
| `Aktionen` | `Aktion` = „TEST Aktion 227“, `Kampagne` = die Test-Kampagne, `Aktiv` = aus, `Prozent` = 5, `Art` = `verhandlungsrabatt_bis`, `Gilt für` = `kampagne` |
| `Aktionen` | `Aktion` = „TEST Aktion 227 B“, sonst wie die Zeile darüber |

3. Von allen fünf die Datensatz-ID und alle Feldwerte notieren. Uhrzeit notieren.

### Teil A: Papierkorb

1. „TEST Aktion 227“ löschen.
2. Nach Abschnitt 2.3 aus dem Papierkorb der Base wiederherstellen.
3. **Erfolg:** Der Datensatz ist wieder da, alle Feldwerte wie notiert.
4. **Festhalten:** Ist die Datensatz-ID dieselbe? Ist die Verknüpfung zur Test-Kampagne wieder da, auf beiden Seiten?

### Teil B: Revisionsverlauf

1. In „TEST Leitfaden 227“ das Feld `Ziel` auf „TEST Ziel B“ ändern.
2. Nach Abschnitt 2.3 den alten Wert im Verlauf ablesen und zurückschreiben.
3. **Erfolg:** `Ziel` zeigt „TEST Ziel A“. Der Verlauf zeigt beide Änderungen mit Uhrzeit und Urheber.

### Teil C: Snapshot

Vorher entscheidet Denis zwischen zwei Wegen. Die Wahl ist nicht getroffen (Frage 3).

| Weg | Was er zeigt | Preis |
| --- | --- | --- |
| C1: Snapshot der Produktions-Base | den echten Ernstfall | Es entsteht eine vollständige Kopie der Base mit allen echten Leads. Nach dem Löschen liegt sie noch 30 Tage im Papierkorb des Workspace (Q2) |
| C2: Snapshot einer eigenen Wegwerf-Base | nur, dass der Mechanismus geht | keine Personendaten in der Kopie, dafür kein Beweis an der echten Base |

Ablauf für C1 (für C2 dieselben Schritte in einer neuen, leeren Base „TEST Restore-Probe 227“ mit einer Tabelle und drei fiktiven Datensätzen):

1. Snapshot von Hand nehmen (Abschnitt 2.3). Uhrzeit notieren.
2. „TEST Aktion 227 B“ löschen und in „TEST Wiederherstellung 227“ das Feld `Produkt` auf „TEST Produkt, geändert“ setzen.
3. Aus dem Snapshot wiederherstellen (Abschnitt 2.3). Name der neuen Base: „StepSales KOPIE Probe 227 – löschen“.
4. In der Kopie prüfen: „TEST Aktion 227 B“ ist vorhanden, `Produkt` zeigt „TEST Produkt, fiktiv“.
5. In die Produktions-Base zurückübertragen: `Produkt` zurückschreiben, „TEST Aktion 227 B“ von Hand neu anlegen und mit der Test-Kampagne verknüpfen.
6. **Erfolg:** Die fünf Test-Datensätze in der Produktions-Base haben wieder die notierten Feldwerte.
7. **Festhalten:** Base-ID der Kopie (anders als das Original?). Datensatz-IDs in der Kopie (gleich wie notiert?). Feld-IDs einer Tabelle (gleich?). Ist das Interface „Kampagnen-Verwaltung“ in der Kopie vorhanden? Neue Datensatz-ID der neu angelegten Aktion. Dauer vom Start bis Schritt 6.
8. Kontrolle: An keinem echten Datensatz der Produktions-Base hat sich etwas geändert. In n8n gibt es in der Zeit der Probe keine Ausführung eines StepSales-Workflows mit Schreibzugriff.

### Teil D (optional): n8n

Braucht ein eigenes „bestätige“. Keinen bestehenden Workflow anfassen.

1. Eine Workflow-Datei aus einem älteren Commit holen (Abschnitt 3.2, Schritt 3), zum Beispiel `follow-up-sequenz.ts`.
2. Daraus in n8n einen **neuen, inaktiven** Workflow anlegen. Der Name beginnt mit „TEST“, damit ihn das Dashboard nicht zeigt (es zeigt nur Namen, die mit `StepSales` beginnen, [`dashboard.md`](dashboard.md)). Nicht ausführen, nicht veröffentlichen.
3. Den Workflow aus n8n lesen und mit der Datei vergleichen, nach [`n8n-abgleich.md`](n8n-abgleich.md).
4. **Erfolg:** gleich. **Festhalten:** welche Credentials n8n von selbst zugewiesen hat.
5. Den Test-Workflow archivieren.

### Aufräumen

1. Die fünf Test-Datensätze löschen (sie liegen dann 7 Tage im Papierkorb der Base).
2. Die Kopie der Base löschen (C1) bzw. die Wegwerf-Base (C2).
3. Prüfen: In `Kampagnen`, `Leitfäden`, `Lead-Regeln` und `Aktionen` gibt es keinen Datensatz mehr, dessen Name mit „TEST … 227“ beginnt.

### Beleg im Ticket

Kommentar in #227 mit: Datum und Uhrzeiten, wer freigegeben hat, je Teil „bestanden“ oder „nicht bestanden“, die Antworten zu „Festhalten“, die Dauer. Nur IDs der Test-Datensätze, keine echten Daten, keine Bildschirmfotos mit echten Leads. Danach die Punkte aus Abschnitt 2.5 hier nachtragen und das Kriterium in #227 abhaken.

## 6. Offene Fragen für Denis

1. **Wird die n8n-Instanz selbst gesichert** (Datenbank mit Workflows und Credentials, Verschlüsselungs-Schlüssel)? Im Repo steht dazu nichts. Ohne diese Sicherung sind bei einem Verlust der Instanz alle Credentials neu anzulegen.
2. **Soll es einen regelmäßigen Export außerhalb von Airtable geben** (CSV je Tabelle)? Wenn ja: wie oft, wer, wohin? Die Datei enthält Personendaten und fällt unter die Löschfrist.
3. **Probe Teil C:** Weg C1 (Kopie der echten Base, 30 Tage im Papierkorb) oder C2 (Wegwerf-Base)?
4. **Wer darf wiederherstellen?** Bases aus dem Papierkorb holt nur die Rolle Owner zurück. Wer die Rolle Owner im Workspace hat, wurde nicht gelesen.
5. **Snapshot vor großen Schritten als Pflicht?** Vorschlag von Claude, nicht entschieden: vor jedem Import, vor jedem Lauf von „Leads aus Firmen“, vor dem Schreiblauf der Löschfrist und vor jeder Änderung am Schema von Hand einen Snapshot nehmen und die Uhrzeit im Ticket notieren.

## 7. Quellen

Abgerufen am 2026-12-10 mit einem Werkzeug, das die Seite liest und Auszüge liefert. Bei fünf der sechs Seiten kam eine gespeicherte Kopie vom Vortag oder vom selben Morgen; die Zeit steht dabei. Vor einer echten Wiederherstellung die Seite selbst öffnen: Fristen und Knöpfe können sich ändern.

| Nr. | Seite | Adresse | Stand der gelesenen Fassung |
| --- | --- | --- | --- |
| Q1 | Airtable-Hilfe: Taking and restoring snapshots in Airtable | `https://support.airtable.com/articles/2163132802-taking-and-restoring-snapshots-in-airtable` | 2026-12-10 |
| Q2 | Airtable-Hilfe: Managing trash in Airtable | `https://support.airtable.com/articles/4837035377-managing-trash-in-airtable` | Kopie vom 2026-12-09, 17:56 UTC |
| Q3 | Airtable-Hilfe: Record-level revision history in Airtable | `https://support.airtable.com/articles/3516802427-record-level-revision-history-in-airtable` | Kopie vom 2026-12-09, 20:48 UTC |
| Q4 | Airtable-Hilfe: Getting started with Airtable views (Abschnitt zum CSV-Download) | `https://support.airtable.com/articles/5189551686-getting-started-with-airtable-views` | Kopie vom 2026-12-09, 21:49 UTC |
| Q5 | Airtable-Hilfe: Creating and managing Airtable bases (Base löschen) | `https://support.airtable.com/articles/7403739720-creating-and-managing-airtable-bases` | Kopie vom 2026-12-10, 02:38 UTC |
| Q6 | n8n-Doku: Workflow history | `https://docs.n8n.io/workflows/history/` | Kopie vom 2026-12-09, 23:18 UTC |

Fristen der anderen Tarife laut Q1 und Q3, zum Vergleich: Free 2 Wochen, Business 2 Jahre, Enterprise Scale 3 Jahre.

## Eskalation

Owner (Denis). Bei Verlust von Personendaten oder Zugriff durch Dritte zusätzlich [`incident.md`](incident.md) und [`SECURITY.md`](../../SECURITY.md).
