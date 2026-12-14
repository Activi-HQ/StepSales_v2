# ADR-0032: Cognee-GitHub-Quelle zunächst als begrenzten Versuch prüfen

- **Status:** Vorgeschlagen; Weg A vom Owner am 2026-12-10 gewählt (#310), Ergebnisentscheidung offen
- **Datum:** 2026-12-11
- **Issue:** #310

## Kontext

Projektwissen soll nach jedem Merge nach `main` automatisch aktuell sein. Der fertige GitHub-Anschluss hat Vorrang. Eine eigene Action (Weg B) gehört nur bei belegtem Scheitern in ein eigenes Ticket. Dieser ADR hält die Vorbereitung fest, keine erfolgte Installation oder Abnahme.

Die am 2026-12-11 gelesene [GitHub-Dokumentation](https://docs.cognee.ai/cognee-cloud/company-brain/github.md) beschreibt einen nicht eingebetteten Code-Graphen. Eine Textsuche findet diese Inhalte nicht. Damit sind fachliche Fragen über Markdown und der geforderte Nachweis mit `CHUNKS` noch nicht als unterstützt belegt. Leere Treffer dürfen nicht als erfolgreiche Löschung gelten.

## Entscheidung zur Freigabe vorgeschlagen

1. Nur `dsactivi-2/StepSales_v2`, sowohl bei der GitHub-App als auch in der Cognee-Auswahl. Keine Freigabe aller oder künftiger Repositories. Kein anderer Datenlieferant und keine Laufzeitintegration.
2. Vor Installation den wirklichen App-Namen, sämtliche verlangten Rechte und den Repository-Umfang protokollieren. Verlangte Schreibrechte stoppen den Versuch bis zu einer neuen Owner-Entscheidung. Ohne konkretes „bestätige“ keine Verbindung, Synchronisierung oder Installation.
3. Ziel-Dataset und Workspace erst aus der verbundenen Ansicht übernehmen, nicht aus der Konto-ID ableiten. Vorhandene Fremdinhalte im Dataset ausschließen.
4. Den [Prüfablauf](../cognee/README.md) durchführen. Erst drei belegte Antworten, Änderung und Löschung einschließlich roher Fundstellen erlauben eine Ergebnisentscheidung. Repo-Dateien bleiben nach AGENTS.md §2 maßgeblich.
5. Keine Behauptung automatischer Aktualität allein aus der Dokumentation. Merge-Zeit, Sync-Ende, geprüften SHA, Suchmodus und Ergebnis festhalten. Kein Merge eines Test-PR ohne separaten Review und ausdrückliche finale Freigabe.
6. Falls Markdown-Antworten oder Nachweise nicht unterstützt werden: Versuch als nicht abgenommen dokumentieren; Owner entscheidet Weg B oder Abbruch. Kein stiller Ersatz von `CHUNKS` durch Code-Suche.

## Konsequenzen

Cognee kann das ganze ausgewählte private Repository lesen; ein Ordnerfilter ist nicht dokumentiert. Die GitHub-Quelle nennt Code und Dokumentation, nicht Issue-/PR-Kommentare. Historische ADRs bleiben vorhanden und müssen bei Antworten als ersetzt erkannt werden.

Auswahl entfernen und Disconnect stoppen das Lesen, entfernen aber für GitHub bereits Gelerntes nicht. Dataset-Löschung und App-Deinstallation sind getrennte, konkret freizugebende Schritte. Zugang zu einem Konto-Dataset darf keine anderen Repositories sichtbar machen.

In dieser Arbeit wurde keine Verbindung hergestellt und keine Cognee-Abfrage durchgeführt. Nach Anmeldung zeigt die UI bereits eine GitHub-Verbindung zum Konto `dsactivi-2` (1 Repository, letzter Sync laut Karte vor 3 Stunden). Adel ist Member und kann die Quellenauswahl nicht öffnen; er sieht nur das leere geteilte `default_dataset`. Zielrepo, App-Name, Rechte und GitHub-Dataset sind deshalb weiterhin nicht verifiziert (Details im Prüfprotokoll). GitHub-Installationsliste ist mit dem verwendeten Zugang nicht lesbar (HTTP 403). Es gibt keinen Erfolgsnachweis und keine Abschlussentscheidung für #310.

## Verworfene Alternativen

- Sofort eigene GitHub Action: widerspricht der vorgegebenen Reihenfolge; eigenes Ticket erst nach Ergebnisentscheidung.
- Alle Repositories freigeben: überschreitet #310.
- Leere `CHUNKS` als Löschbeweis: kann beim nicht eingebetteten Code-Graphen bereits vor der Änderung leer sein.
