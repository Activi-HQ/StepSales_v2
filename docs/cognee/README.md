# Cognee: GitHub-Quelle prüfen (#310)

Stand: 2026-12-11. **Vorbereitung, keine Live-Abnahme.** [ADR-0032](../adr/0032-cognee-github-wissensindex.md). Lokaler Referenzstand: `7473410784b398fc6f83a86872a3b71ee405bda3`; vor einem Live-Test den dann aktuellen `main`-SHA erneut lesen.

## Quellen und belegte Grenzen

Am 2026-12-11 direkt gelesen:

| Offizielle Quelle | Aussage |
| --- | --- |
| [GitHub](https://docs.cognee.ai/cognee-cloud/company-brain/github.md) | Liest Code und Dokumentation ausgewählter Repos, Code-Graph nicht eingebettet; Standard-Dataset `github_acct_<numeric-id>`; Disconnect behält Inhalte und App. |
| [Integrations](https://docs.cognee.ai/cognee-cloud/ui/integrations.md) | Workspace-Owner verwaltet Quellen; liest beim Verbinden, Speichern der Auswahl und jedem Push auf den Standard-Branch; `Sync now` vorhanden. Nur explizite Repo-Auswahl verwenden. Ziel-Dataset kann inzwischen geändert werden. Abwählen behält GitHub-Inhalte. |
| [Search UI](https://docs.cognee.ai/cognee-cloud/ui/search.md) | Nur Repository-Datasets auswählen; gemischter Scope überspringt Repositories. Code-Lookup sucht Dateien/Symbole und zeichnet Architektur; kein Suchtyp-Picker. |
| [Search & Recall](https://docs.cognee.ai/cognee-cloud/functionality/search-and-recall.md) | Suchaufrufe können Fragen/Antworten als Verlauf schreiben; keine rein zustandslose Prüfung voraussetzen. |
| [Cloud MCP](https://docs.cognee.ai/cognee-cloud/connections/cloud-mcp.md) | Hosted OAuth-Endpunkt `https://mcp.aws.cognee.ai/mcp`; kein API-Key dafür. MCP-Verbindung ersetzt nicht die GitHub-Datenquelle. |

Widerspruch: Die GitHub-Seite fordert den Typ „Code“, die Search-UI-Seite beschreibt keinen Picker und automatische Code-Suche. Live-Ansicht entscheidet; Abweichung protokollieren. Weder Rechte noch Verhalten bei Dateiänderung/-löschung sind damit bewiesen. Der Code-Graph kann die geforderten fachlichen Markdown-Antworten eventuell nicht liefern. Tarif, Budget und Verarbeitungskosten vor der Freigabe prüfen; keine erfundenen Limits.

## Konkrete Verbindung vorbereiten

1. Workspace-Owner öffnet [Cognee Cloud](https://platform.cognee.ai), wählt den vorgesehenen Workspace und **Integrations → Data sources → GitHub**. Workspace-Name/URL und vorhandenen Verbindungsstatus notieren, keine Schlüssel lesen.
2. Vor **Connect**, Installation, **Connect this account**, **Save and sync**, **Sync now** oder OAuth-Grant jeweils den konkreten Schritt zur Freigabe vorlegen. Jeder kann Zugriff oder Verarbeitung auslösen. Auch eine Suchprobe wegen möglichem Verlauf und Verbrauch konkret freigeben lassen.
3. Im GitHub-Grant den tatsächlichen App-Namen/Slug, alle Berechtigungen mit read/write sowie Kontorechte und Repository-Auswahl erfassen. Keine Rechte aus dem Produktnamen raten. Bei Schreibrechten abbrechen und Entscheidung einholen.
4. GitHub-App nur für `dsactivi-2/StepSales_v2` freigeben. Auch Cognee muss genau dieses Repo explizit auswählen; **Read every repository, including new ones** darf nicht aktiv sein. Falls der erste Connect sofort importiert, muss schon der GitHub-Grant auf dieses Repo begrenzt sein.
5. Private Repo-Sichtbarkeit, exakten Dataset-Namen/ID und Ziel-Workspace aus der UI übernehmen und im Issue notieren. Keine Ablage in einem mit anderen Repositories gefüllten Dataset. Mitgliedschaft und Dataset-Leserechte prüfen.
6. Erst nach Freigabe verbinden und Verarbeitung bis zum abgeschlossenen Status beobachten. Fehler, Credits oder fehlende Unterstützung nicht durch automatische Schreibversuche beheben.

Aktuelle Zugriffsprobe: GitHub `gh api` kann #310 und offene PRs lesen (keine Kommentare an #310, kein paralleler Cognee-PR bei Prüfung). `GET /user/installations` liefert 403; das beweist weder eine installierte noch eine fehlende App. n8n MCP `search_projects` antwortet erfolgreich ohne Team-Projekte; LiveKit Docs MCP antwortet. Airtable `get_additional_instructions` meldet „This tool is not available“; Zugriff nicht bestätigt. Kein Cognee-Tool in der Sitzung; Plugin-Suche „Cognee“ liefert keinen Treffer. Keine Installation erfolgt. Fehlender Suchtreffer schließt einen anderen verfügbaren Verbindungsweg nicht aus.

## Live-Beobachtung nach Anmeldung (2026-12-11, ca. 13:37 Europe/Sarajevo)

Nur Seiten gelesen, keine Quelle angelegt, Auswahl gespeichert, Synchronisierung oder Suchabfrage gestartet:

- Workspace-Menü bietet nur **Personal Workspace** an, Kopf zeigt **Premium**.
- **Integrations → Data sources → GitHub** zeigt **Connected**, **Account dsactivi-2**, **1 repository read · last synced 3h ago**. Der relative Zeitpunkt belegt keinen bestimmten Repo-SHA und keine erfolgreiche Indexprüfung.
- Die GitHub-Karte ist deaktiviert: **Only workspace owners can connect GitHub.** Konkrete Repository-Auswahl, App-Grant und Ziel-Dataset lassen sich mit diesem Konto nicht öffnen.
- **Datasets → All datasets** zeigt genau ein zugängliches Dataset: das geteilte **default_dataset**, **Empty**, 0 Dokumente. Die Gruppen **Organisation** und **Denis & Adel** haben keine zugänglichen Datasets.
- **Permissions** zeigt Adel als **Member**, einen anderen Nutzer als **Organisation admin**. Das ist keine Bestätigung, wer Workspace-Owner ist.

Nächster erforderlicher Schritt: Owner meldet sich an, damit Auswahl/Grant/Dataset lesend geprüft werden können, oder gibt nach eigener konkreter Freigabe Zugriff auf ausschließlich das StepSales-Dataset. Keine zweite GitHub-Verbindung als Umgehung anlegen. Die vorhandene Verbindung kann bereits das Zielrepo lesen; weder das noch eine fremde aktive Implementierung ist allein durch die Karte bewiesen. Vor Änderungen erneut klären, wer sie eingerichtet hat und ob parallel an #310 gearbeitet wird.

## Drei Fragen und erwartete Repo-Belege

Jede Frage ausschließlich gegen das identifizierte Dataset. Antwort, Quellenpassagen, Dateipfad, Repo-SHA, Suchmodus und Uhrzeit in Europe/Sarajevo protokollieren. Am Testtag die erwartete Antwort am aktuellen `main` erneut prüfen. Ein Dateiname allein ist keine richtige fachliche Antwort.

| Frage | Erwartung am Referenzstand | Beleg |
| --- | --- | --- |
| Welche Agents sind produktiv vorgesehen, und gilt der GPT-Live/Gemini-A/B-Vergleich noch? | Outbound `stepsales-gptlive`, Inbound `stepsales-inbound`; A/B pausiert; Gemini nur für Non-Production, laut Umsetzungsstand noch nicht angelegt. Historische Absicht ausdrücklich unterscheiden. | `docs/adr/0003-zwei-agents-eine-codebasis.md` versus `docs/adr/0021-inbound-rolle-und-deployments.md`, außerdem `AGENTS.md` §1 |
| Wer verschickt die Rechnung, und wer darf den Zahlungsstatus setzen? | Stripe verschickt Rechnung mit PDF und Bezahllink; nur der Zahlungs-Webhook setzt `paid`. Alte eigene Link-Mail aus ADR-0018 ist insoweit ersetzt. | `docs/adr/0024-rechnungsversand-durch-stripe.md`, `docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md` |
| Wo liegen Kampagnen-Leitfaden und Aktionen, und wird pro Kampagne ein neuer Agent angelegt? | Kampagnen-Inhalte in Airtable; Basis-Prompt im Code; dieselben Agents, kein neuer Agent pro Kampagne. | `docs/adr/0028-kampagnen-modell.md`, `AGENTS.md` §1/§5 |

Alle drei Abrufresultate: **offen**. Bei fehlender Markdown-Unterstützung das tatsächliche Ergebnis dokumentieren und die Owner-Entscheidung einholen.

## Änderungs- und Löschtest erst nach separater Freigabe

Keine Testdatei in diesem Vorbereitungs-PR und kein vorgezogener Merge. Nach Zustimmung einen separaten PR mit ausschließlich fiktiver Doku-Probe vorschlagen, zum Beispiel `docs/cognee/probe.md` mit einem eindeutigen alten Satz. Auch dieser PR braucht CI, abgeschlossenen Graphify-Review und Benutzerprüfung am letzten SHA vor dem explizit genehmigten Merge.

1. Nach genehmigtem Merge zunächst positive Baseline nachweisen: Datei und alter vollständiger Satz sowohl fachlich als auch in Rohfundstellen. `CHUNKS` mit festem Dataset und protokolliertem Umfang muss den alten Inhalt **vorher** finden. Falls das nicht geht, ist dieses Kriterium nicht testbar, nicht bestanden.
2. Separater Änderungs-PR ersetzt den Satz durch einen eindeutigen neuen Satz. Wieder CI, Graphify, Benutzerprüfung und finale Merge-Freigabe. Merge-SHA/Zeit, automatischen Sync-Start/-Abschluss und erste richtige Antwort festhalten. Kein `Sync now` beim Nachweis der automatischen Aktualisierung; manuelle Synchronisierung getrennt ausweisen.
3. Neuen Inhalt positiv nachweisen, alten über denselben Rohabruf und passende Varianten suchen. Relevanzbegrenzte Top-k-Abwesenheit beweist keine vollständige Entfernung: Paging/Filter/Datensatzumfang und Suchgrenzen protokollieren. Graph-Fundstellen zusätzlich prüfen. Kein Erfolg, wenn `CHUNKS` gar nicht unterstützt wird oder immer leer bleibt.
4. Ein weiterer separat geprüfter und genehmigter PR löscht nur die Probe-Datei. Nach automatischer Verarbeitung dieselben Nachweise wiederholen: Datei/Satz nicht mehr abrufbar, übrige Referenzfrage weiterhin richtig. Fehler/Timeout bedeutet offen. Keine Produktionsdaten löschen.
5. Ergebnis mit Zeiten in #310 festhalten. Keine unbegrenzten kostenpflichtigen Abfragen; bei ausbleibendem Sync stoppen und den Zustand melden. Eine akzeptable Frist und ein Kostenlimit sind vor dem Versuch zu vereinbaren.

## Protokoll und Entscheidung

| Feld | Stand |
| --- | --- |
| Workspace, Owner, Tarif/Budget | UI: Personal Workspace, Premium; Budget offen. Adel ist Member, Organisation admin ist ein anderer Nutzer. |
| GitHub-App Name/Slug/Installation | GitHub-Verbindung zum Konto `dsactivi-2` vorhanden; App-Name/Slug und Grant nicht einsehbar. |
| Verlangte Repo-/Kontorechte | nicht verifiziert, Installations-API 403 |
| GitHub- und Cognee-Auswahl nur Zielrepo | Karte zeigt 1 Repository; dessen Name und Auswahlmodus nicht einsehbar. |
| Dataset Name/ID, Leser, Fremdinhalte | Adel sieht nur das geteilte, leere `default_dataset` (0 Dokumente); GitHub-Dataset nicht zugänglich. |
| Freigabe zum Verbinden und Suchproben | ausstehend |
| Drei Antworten mit Datei und SHA | nicht ausgeführt |
| Positive Baseline / Änderung / Löschung mit Zeiten | nicht ausgeführt |
| Automatische Aktualität nachgewiesen | nein |
| Ergebnisentscheidung Weg A / Weg B / Abbruch | offen |

Dieser Stand schließt #310 nicht. Ergebnisse und Freigaben nach jedem Schritt im Issue ergänzen, den ADR erst nach Owner-Entscheidung aktualisieren.

## Rücknahme

Für Abbruch oder Wechsel einen konkreten Plan vorlegen: GitHub-Quelle trennen, ausschließlich deren geprüftes Dataset löschen und die konkrete Cognee-GitHub-App deinstallieren. Jeder externe Schreib-/Löschschritt braucht vorher „bestätige“. Disconnect und Repo-Abwahl löschen GitHub-Inhalte nicht; App-Deinstallation allein löscht das Dataset nicht. Vor Löschung ausschließen, dass es fremde Inhalte enthält; bei gemeinsam genutzter Installation Auswirkungen auf andere Verbindungen prüfen und Entscheidung einholen. Lösch- und Zugriffsende anschließend separat verifizieren. Keine Schlüssel ins Repo oder in Kommentare aufnehmen.
