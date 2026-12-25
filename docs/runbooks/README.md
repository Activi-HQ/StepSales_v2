# Runbooks

Betriebsanleitungen. Werden mit den jeweiligen Stufen angelegt:

| Runbook | Stufe | Inhalt |
| --- | --- | --- |
| [`kill-switch.md`](kill-switch.md) | 3 ✓ | Wählen sofort stoppen und wieder freigeben |
| [`kampagnen-verwaltung.md`](kampagnen-verwaltung.md) | – | Kampagnen, Leitfäden, Lead-Regeln, Aktionen im Airtable-Interface pflegen (#220) |
| [`kampagnen-betrieb.md`](kampagnen-betrieb.md) | – (wirkt auf das Wählen erst mit `dial_enabled` = `true`) | Kampagne anlegen, testen, aktivieren, pausieren, beenden; Aktion anlegen; Leitfaden ändern; Notfall bei falschem Leitfaden oder Rabatt (#227) |
| [`backup-wiederherstellung.md`](backup-wiederherstellung.md) | – (nicht geprobt) | Airtable: Papierkorb, Revisionsverlauf, Snapshots, Export; n8n: Rückfall über das Repo; was nicht gesichert ist; Probe mit Testdaten (#227) |
| [`suchbegriffe-vorschlaege.md`](suchbegriffe-vorschlaege.md) | – | Vorschläge zu Suchbegriffen annehmen, Meldungen des Workflows „Vorschlag umsetzen“ lesen, anhalten, zurücknehmen (#205; Workflow in n8n angelegt, nicht veröffentlicht) |
| [`hormon-lokal-testen.md`](hormon-lokal-testen.md) | – ✓ (mit Modul einmal ausgeführt, 2026-12-13) | Hormon-Modul auf dem eigenen Rechner im Web-Test mit und ohne Modul vergleichen; Skript `hormon-lokal-test.sh` (#360) |
| [`deploy.md`](deploy.md) | 4 ✓ (Web-Test) | Agent auf LiveKit Cloud deployen, prüfen, Rollback-Befehle |
| [`dashboard.md`](dashboard.md) | – ✓ (einmal ausgeführt, 2026-12-01) | Dashboard deployen, Cloudflare Access einrichten, Störungen, Rollback |
| [`airtable-api-verbrauch.md`](airtable-api-verbrauch.md) | 6 | Airtable-API-Aufrufe je Workflow-Lauf (aus dem Quelltext gezählt), Hochrechnung für 1, 3 und 5 Leitungen, Vorschläge, Ablesen des Monatsstands, Entscheidungsvorlage zum Speicher (#226) |
| [`kosten-und-budget.md`](kosten-und-budget.md) | 6 (nur Quelltext) | Kosten je Anruf und je Lead, Monatsbudget je Anbieter mit Warnstufen 60 % und 85 %; Quelle jeder Zahl (gemessen oder gerechnet); Preise und Budgets offen (#233) |
| [`rollback.md`](rollback.md) | 4 | Vorherige Agent-Version wiederherstellen |
| [`inbound.md`](inbound.md) | 4 | Inbound-Agent `stepsales-inbound` und Gemini-Deployment einrichten, testen, zurückrollen (#69) |
| [`transkripte.md`](transkripte.md) | – (noch nie ausgeführt) | Transkripte in R2 ablegen und im Dashboard lesen: einrichten, Störungen, abschalten, löschen (#483) |
| [`sip.md`](sip.md) | 4 | SIP-Trunks und Dispatch-Regel LiveKit ↔ FusionPBX ↔ sipgate anlegen, Deployments auf Telefonie umstellen, Testanrufe (#18) |
| [`stripe-test.md`](stripe-test.md) | 5 | Stripe-Zahlung im Testmodus einrichten und prüfen (#20) |
| [`n8n-abgleich.md`](n8n-abgleich.md) | 3 ✓ (einmal ausgeführt, 2026-12-10) | Stand in n8n nur lesend mit dem Quelltext vergleichen: Code-Nodes Zeichen für Zeichen, Nodes, Verbindungen, Einstellungen (#283) |
| [`rotation.md`](rotation.md) | 6 (nicht ausgeführt) | Zugänge tauschen: Reihenfolge je Wert, wo neu erzeugen, wo eintragen, wie prüfen, wann den alten Wert sperren (#232) |
| [`pilot-ablaeufe.md`](pilot-ablaeufe.md) | 6 | Wer im Pilot was von Hand erledigt: gesperrte Leads, Antworten auf Mails, Storno, abgelaufenes Angebot, Wunsch nach einem Menschen (#73) |
| [`abfrageliste-entwurf.md`](abfrageliste-entwurf.md) | 6 (freigegeben, in Airtable eingetragen) | Fragen an den Kunden nach dem Kauf und Pflicht-Häkchen für die Rechte an Text und Logo (#72, #487) |
| [`incident.md`](incident.md) | 4 | Vorgehen bei Fehlanrufen, falschen Zahlungen, Datenpannen |
| [`doku-pruefung.md`](doku-pruefung.md) | – | Doku-Prüfung im Pull Request: feste Werte, Pflicht-Folgestellen, sichtbare Ausnahme im PR-Text, Generatoren (#793) |

Jedes Runbook: Auslöser · Schritte · Kontrolle danach · Eskalation.
