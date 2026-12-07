# Änderungsliste Prompt und Agent-Einstellungen

Stand: 2026-12-07. Regeln dazu: [`CHANGE-RULES.md`](CHANGE-RULES.md), Punkt 7. Der Changelog des Repos ist eine andere Datei: [`CHANGELOG.md`](../../CHANGELOG.md).

| Datum | Änderung | Grund (Szenario, Beobachtung) | Pflichttests | Ergebnis | Pull Request |
| --- | --- | --- | --- | --- | --- |
| 2026-12-07 | Metadaten: Text der Stellenanzeige steht neu im Datenblock `<<<LEAD-DATEN` (Zeile „Text der Stellenanzeige“, bereinigt, höchstens 7.000 Zeichen). Wortlaut der Regeln unverändert. Vorher-Stand: `main` `3efded4`. Wirkt erst nach Übernahme in n8n und Deploy. | #152, Entscheidung des Owners: Die Agentin soll wissen, für welche Anzeige sie anruft. Kein Szenario als Auslöser. | V10, V11, V12 und B01 (Regel 4, Zeile „Tools, Metadaten, Lead-Quelle“) | offen: noch nicht gelaufen, weil nichts übernommen und nichts deployt ist. Automatisch geprüft: `uv run pytest` grün; Live-Test „fremder Text“ geschrieben, nicht ausgeführt. | #165 |
