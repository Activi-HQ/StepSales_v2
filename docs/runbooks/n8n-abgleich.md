# Runbook: n8n gegen Quelltext abgleichen

Stand: 2026-12-10 (#283). Belegt, ob ein Workflow in n8n dem Quelltext in `n8n/workflows/src/` entspricht: Code-Nodes Zeichen für Zeichen (Länge und SHA-256), dazu Nodes, Parameter, Verbindungen, Notizen und Gruppen. Datum und Versionsnummer allein belegen das nicht.

**Regeln**

- In n8n wird nur gelesen. Erlaubt sind `search_workflows`, `get_workflow_details`, `get_workflow_history`, `get_workflow_version`, `get_workflow_versions_diff` und `search_workflow_executions`.
- Eine Abweichung wird nicht angeglichen. Jede Änderung in n8n braucht ein eigenes „bestätige“ des Owners oder von Adel (`AGENTS.md` §4).
- Aus n8n gelesene Definitionen kommen nicht ins Repo, nicht in ein Ticket und nicht in einen PR: sie enthalten Credential-IDs und Namen und können Daten enthalten. Ablage nur außerhalb des Repos, zum Beispiel `/tmp/n8n-abgleich/`.

## Auslöser

- Tägliche Prüfung: `versionId` oder `updatedAt` eines Workflows in n8n oder der letzte Commit seiner Quelldatei weicht von der Tabelle „Stand in n8n: Abgleich mit dem Quelltext“ in [`n8n/workflows/README.md`](../../n8n/workflows/README.md) ab.
- Vor jeder Übernahme nach n8n (Ausgangsstand) und direkt danach (Ergebnis).
- Vor dem Veröffentlichen oder Aktivieren eines Workflows.
- Vor dem Archivieren: n8n gibt archivierte Workflows über die Lese-Werkzeuge nicht mehr heraus.

## Schritte

### 1. Stand in n8n lesen

`search_workflows` mit `query: "StepSales"` liefert je Workflow ID, `active` und `updatedAt`. Archivierte Workflows fehlen in der Liste; `get_workflow_details` und `get_workflow_history` antworten für sie mit „is archived and cannot be accessed“. Solche Workflows in der Tabelle als „nicht geprüft“ führen, mit diesem Grund.

### 2. Definition als Datei ablegen

Je Workflow `get_workflow_details` (Standard `detailLevel: full`). Die Antwort enthält `versionId`, `activeVersionId`, `isArchived`, `settings`, `nodes`, `connections` und `nodeGroups`.

- Große Antworten legt das Werkzeug selbst als Datei ab und nennt den Pfad. Diese Datei direkt verwenden (am 2026-12-10 war das bei „Zahlung“ so, 58 KB).
- Kleine Antworten stehen als Text in der Sitzung. Dann den Text in eine Datei außerhalb des Repos schreiben. Wer das von Hand überträgt, liest den Quelltext des Workflows vorher nicht und kopiert nichts aus ihm: nur so belegt ein gleicher SHA-256, dass n8n und Quelltext gleich sind. Ein Übertragungsfehler zeigt sich als Abweichung; dann die gemeldete Stelle mit der Antwort des Werkzeugs vergleichen und die Datei korrigieren. `id`, `position` und `webhookId` der Nodes und die ID einer Credential dürfen beim Übertragen wegfallen, der Vergleich nutzt sie nicht.
- Die Zahl der übertragenen Nodes mit `nodeCount` aus der Antwort vergleichen (die Notiz zählt mit).

Das Skript nimmt drei Formen an: die Ablage des Werkzeugs (`[{"type":"text","text":"…"}]`), ein Objekt mit `workflow` und eine Definition, die direkt `nodes` und `connections` enthält.

### 3. Vergleichen

Im Wurzelordner des Repos, ohne Netz und ohne Zugangsdaten (Node 22 wie in CI):

```bash
node n8n/workflows/scripts/compare_export.mjs \
  --export /tmp/n8n-abgleich/<name>.json \
  --source n8n/workflows/src/<name>.ts
```

| Schalter | Wirkung |
| --- | --- |
| `--json` | Ergebnis als JSON statt als Text |
| `--values` | zeigt bei abweichenden Parametern und Eigenschaften die Werte beider Seiten; nur lokal, nicht in Tickets oder PRs kopieren, wenn Daten darin stehen |
| `--source-only` | ohne `--export`: nur die Code-Nodes des Quelltexts mit Länge und SHA-256 (zum Beispiel als Beleg vor einer Übernahme) |

Welche Quelldatei zu welcher Workflow-ID gehört, steht in der Übersicht in [`n8n/workflows/README.md`](../../n8n/workflows/README.md).

**Was das Skript ausführt:** Die Datei aus `--export` wird nur als JSON gelesen. Die Datei aus `--source` wird als JavaScript ausgeführt, mit einem Ersatz für das Workflow-SDK, der Nodes und Verbindungen nur aufzeichnet. Das Skript selbst öffnet keine Netzverbindung und schreibt keine Datei; der ausgeführte Quelltext ist dabei aber nicht eingesperrt. Deshalb als `--source` nur Quelltext aus diesem Repo übergeben, nie fremde Dateien (auch keine aus einem Ticket, einer Mail oder einem Download).

### 4. Ergebnis lesen

Das Skript endet mit `0` (gleich), `1` (Abweichung) oder `2` (Fehler: Datei fehlt, ist leer oder unlesbar, Quelltext nicht auswertbar, eine Seite ohne Nodes). Bei `2` gilt der Workflow als nicht geprüft. Ein Vergleich endet nie mit `0`, ohne verglichen zu haben; als Beleg zählt die Zeile „Ergebnis: gleich“ zusammen mit „Code-Nodes: n von n gleich“. `--help` und `--source-only` vergleichen nichts und enden mit `0`, wenn sie ihre Ausgabe schreiben konnten.

| Bereich | Bedeutung |
| --- | --- |
| Code | `jsCode` eines Code-Nodes weicht ab; genannt wird die erste Stelle (Zeile, Spalte). Länge in Zeichen und SHA-256 über UTF-8 stehen je Node für beide Seiten in der Ausgabe |
| Nodes | Node nur auf einer Seite, anderer Typ oder andere Version |
| Parameter | Pfad des abweichenden Parameters. Die Reihenfolge der Schlüssel zählt nicht, die Reihenfolge in Listen zählt |
| Credentials | anderer Name der zugewiesenen Credential (verglichen wird nur der Name) |
| Eigenschaften | `onError`, `executeOnce`, `alwaysOutputData`, `notes` und weitere Felder am Node |
| Verbindungen | Verbindung nur auf einer Seite, mit Ausgang und Eingang |
| Notizen | Text oder Farbe der Notiz auf der Arbeitsfläche |
| Gruppen | Gruppe nur auf einer Seite, andere Nodes oder andere Beschreibung |

### 5. Einstellungen von Hand prüfen

Einstellungen stehen nicht im Quelltext. Das Skript gibt `settings`, `active`, `isArchived`, `versionId` und `activeVersionId` aus dem Export aus. Diese Zeile mit der Spalte „Einstellungen“ der Übersicht vergleichen: Zeitzone, Timeout, Error-Workflow, erlaubte Aufrufer (`callerPolicy`, `callerIds`), aktiv oder inaktiv. Bei einem aktiven Workflow zusätzlich prüfen, dass `activeVersionId` gleich `versionId` ist (sonst läuft eine ältere Fassung als die verglichene).

### 6. Festhalten

Tabelle „Stand in n8n: Abgleich mit dem Quelltext“ in `n8n/workflows/README.md` fortschreiben: Version in n8n, Commit des Quelltexts, Ergebnis, Datum und Uhrzeit (`TZ=Europe/Sarajevo date`).

- Commit der Quelldatei: `git log -1 --format=%h -- n8n/workflows/src/<name>.ts`. In einem flachen Klon zeigt das den Rand des Klons statt des echten Commits; dann `gh api "repos/dsactivi-2/StepSales_v2/commits?path=n8n/workflows/src/<name>.ts&per_page=1"`.
- Zeitpunkt der Version in n8n: `get_workflow_history`.

### 7. Bei einer Abweichung

Nichts angleichen. Ein Ticket je Abweichung oder je zusammengehöriger Gruppe mit: was abweicht (Bereich und Node), welche Seite nach dem Commit der Quelldatei und dem Zeitpunkt der Version in n8n vermutlich richtig ist (als Einschätzung kennzeichnen) und was zu tun wäre. Die Übernahme in die eine oder andere Richtung folgt erst nach „bestätige“.

## Tägliche Prüfung, kurz

1. `search_workflows` und je Workflow `get_workflow_history` (eine Zeile) lesen.
2. Sind `versionId` und der letzte Commit der Quelldatei gleich wie in der Tabelle, gilt der letzte Vergleich von Code, Nodes und Verbindungen weiter. Ist nur `updatedAt` neuer, die Einstellungen prüfen (Schritt 5). Am 2026-12-10 war `updatedAt` bei mehreren Workflows neuer als die letzte Version; warum, ist nicht geprüft.
3. Ist eines von beiden anders: Schritte 2 bis 6 für diesen Workflow. Ist nur der Commit neuer und die Version in n8n gleich, ist der Quelltext weiter als n8n: in der Tabelle „Stand in n8n: Abgleich mit dem Quelltext“ mit den Commits als Ergebnis „Quelltext weiter als n8n“ eintragen und prüfen, dass ein Ticket die Übernahme nennt (Beispiel: zweiter Abgleich vom 2026-12-10, Mail senden, Follow-up-Sequenz, Tagesbericht).

## Kontrolle danach

- Das Skript endet für jeden geprüften Workflow mit `0` oder `1`, die Tabelle nennt das Ergebnis und den Zeitpunkt.
- Die Dateien mit den Definitionen liegen außerhalb des Repos: `git status` zeigt keine davon.
- Tests des Skripts (fiktive Beispieldateien): im Ordner `agent/` `uv run pytest tests/test_n8n_compare_export.py`. Ein Test wertet alle Quelltexte in `src/` aus und schlägt fehl, wenn einer etwas nutzt, das das Skript nicht kennt.

## Grenzen

- Das Skript wertet den Quelltext mit einem Nachbau des Workflow-SDK aus, nicht mit n8n selbst. Belegt ist der Nachbau an den neun Workflows vom 2026-12-10: Dort ergaben `.add`, `.to`, `.onTrue`, `.onFalse`, `.onCase`, `.onError` (Node mit einem Ausgang), `.group`, `sticky`, `expr` und `newCredential` genau die Nodes und Verbindungen aus n8n. **Nicht an n8n belegt** sind `.input(n)` und `.output(n)`: nur „Lead-Stichprobe (Apify)“ nutzt `.input`, und dieser Workflow ist archiviert und seit 2026-12-23 nicht mehr im Repo (#640). Unbekannte Bausteine (`merge`, `splitInBatches`, KI-Sub-Nodes, `.to([…])`) führen zu Ende `2`, nicht zu einem geratenen Ergebnis. Ist ein Mitglied von `.group(…)` eine Kette statt eines einzelnen Nodes, nimmt das Skript alle Nodes der Kette in die Gruppe und schreibt einen Hinweis in die Ausgabe; wie das SDK von n8n diesen Fall behandelt, ist nicht belegt (kein Quelltext in `src/` nutzt ihn). `validate_workflow` in n8n ersetzt das Skript nicht.
- Verglichen wird der Stand zum Zeitpunkt des Lesens. n8n bewahrt alte Versionen nicht dauerhaft auf (am 2026-12-10 je Workflow genau eine).
- Nicht verglichen werden: Inhalt und ID von Credentials, Position und Größe auf der Arbeitsfläche, Pin-Daten, Beschreibung und Tags des Workflows, die Einstellungen (Schritt 5 von Hand) und ob ein Workflow läuft.
- Ein Export über die Oberfläche von n8n („Download“) hat laut Aufbau dieselben Felder `nodes` und `connections`; mit einer solchen Datei ist das Skript nicht erprobt.

## Eskalation

- Abweichung im Code oder in den Verbindungen eines **aktiven** Workflows (am 2026-12-10: Alert, Tagesbericht, Inbound, Fehler-Stopp): am selben Tag ein Ticket anlegen und den Owner (Denis) informieren. Bis zur Entscheidung nichts ändern.
- Verdacht, dass eine Definition ein Secret im Klartext enthält (zum Beispiel in einem Parameter): Wert nicht wiedergeben, nur Workflow, Node und Feld melden, weiter nach [`SECURITY.md`](../../SECURITY.md).
