# Runbook: Dashboard „Kommandozentrale“ (Voice Control, Stufen 1 bis 3)

- **Stand:** 2026-12-01, 23:00 CET. Das Dashboard läuft auf `https://vc.activi.io` (erster Deploy durch den Owner am 2026-12-01, 22:51 CET, Version `15526c77`). Dieses Runbook wurde dabei einmal ausgeführt; Abweichungen sind eingearbeitet.
- **Adresse:** `https://vc.activi.io` (Entscheidung des Owners im Chat, 2026-12-01, 22:38 CET).
- **Freigabe:** Deploy nur nach „bestätige“ des Owners oder von Adel (AGENTS.md §4). Für den ersten Deploy auf `vc.activi.io` liegt sie vor (Chat, 2026-12-01, 22:38 CET).
- **Code und Hintergründe:** [`dashboard/README.md`](../../dashboard/README.md), [ADR-0019](../adr/0019-monitoring-dashboard-und-alerts.md).
- **Spätere Stände:** Karte „Systeme live“ (Stufe 2, #67) und Karte „Steuerung“ (Stufe 3, #221) haben eigene Abschnitte unten. Zuletzt eingetragener Deploy: **2026-12-25, 13:14 Uhr (Europe/Sarajevo), von `main` `140282b`, Version `b6733d6d-c88d-4226-ba16-0b7ca4fa4d62`** (`wrangler deploy` 4.173.1 von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält #794 Live-Status; Rücknahme-Version `8c1cc60c-86ca-4330-b145-728e0fd7a9ae`; Wächter im Log geprüft; siehe „Deploy-Verlauf“). Davor: **2026-12-25, 11:03 Uhr (Europe/Sarajevo), von `main` `cbf32f7`, Version `3cdf265e-44dc-409b-9158-d9d60dfb18cb`** (`wrangler deploy` 4.173.1 von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält #788 „Kampagne aus Datei anlegen“ (Secrets danach gesetzt) und #789; Rücknahme-Version `e56d1e79-1ea3-4158-87d6-d9824f17337b`; Wächter im Log geprüft; Seite nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor: **2026-12-24, 12:07 Uhr (Europe/Sarajevo), von `main` `a9d44f0`, Version `e56d1e79-1ea3-4158-87d6-d9824f17337b`** (`wrangler deploy` 4.173.1 von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält die Kachel „Gesprächsqualität“ #313; Rücknahme-Version `b96c7e06-dd17-4bd1-abcc-0915d088e05b`; Wächter im Log geprüft; Seite nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor: **2026-12-23, 15:10 Uhr (Europe/Sarajevo), von `main` `719ce9e`, Version `b96c7e06-dd17-4bd1-abcc-0915d088e05b`** (`wrangler deploy` 4.173.1 von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält den Wächter #696; Rücknahme-Version `182ccb7f-e3e3-42d2-aee4-f24e9ad6e164`; Wächter im Log geprüft und Probe-Nachricht gesendet; Seite nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor: **2026-12-22, 16:21 Uhr (Europe/Sarajevo), von `main` `1e114a0`, Version `182ccb7f-e3e3-42d2-aee4-f24e9ad6e164`** (`wrangler deploy` 4.173.1 von Denis am Mac; enthält #524 und #608; Rücknahme-Version `809aee12-385b-4f74-ac7d-71292fdb8d12`; in Cloudflare gelesen: 100 %; nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor: **2026-12-19, 03:16 Uhr (Europe/Sarajevo), von `main` `324b5dd`, Version `809aee12-385b-4f74-ac7d-71292fdb8d12`** (`wrangler deploy` 4.173.1 von Denis am Mac; Freigabe Denis, Chat, 2026-12-19, 00:45 Uhr, #508; enthält #508 Sperrtage und Wochenende sowie #529 `call_days_invalid`; Rücknahme-Version `32bc8980-c99e-4936-a455-a6eab71063ca`; vor dem Deploy `npm run check` 271 pass / 0 fail; nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor: 2026-12-16, 14:10 Uhr, von `main` `40d0dea`, Version `32bc8980-c99e-4936-a455-a6eab71063ca` (`wrangler deploy` von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält #483, Seite „Gespräche“; Rücknahme-Version `eced0dce-5329-4529-a5cb-e336c9724d5d`; nach der Anmeldung geprüft: Seite lädt, sechs Test-Anrufe, „Lesen“ meldet „kein Transkript“; siehe „Deploy-Verlauf“). Davor: 2026-12-15, 16:20 Uhr, von `main` `d1689e8`, Version `eced0dce-5329-4529-a5cb-e336c9724d5d` (`wrangler deploy` von Claude in der Sitzung von Adel; Freigabe Adel im Chat; enthält #458; Rücknahme-Version `107f0141-cccf-409c-8b36-8e67b9d50136`; nach der Anmeldung nicht geprüft; siehe „Deploy-Verlauf“). Davor am selben Tag: 15:31 Uhr, von `main` `7196384`, Version `107f0141-cccf-409c-8b36-8e67b9d50136` (ebenso von Claude, Freigabe Adel im Chat; enthält #455; Rücknahme-Version `f66836c5-9f83-4aa1-a7b5-ac4722cd1cfa`), und 14:19 Uhr, von `main` `c7422c3`, Version `f66836c5-9f83-4aa1-a7b5-ac4722cd1cfa` (ebenso von Claude, Freigabe Adel im Chat; enthält #452; Rücknahme-Version `9e99c31b-7a01-4ab1-9d36-38a9a2908537`). Davor: 2026-12-14, 23:40 Uhr (Europe/Sarajevo), von `main` `eb0b0b5`, Version `9e99c31b-7a01-4ab1-9d36-38a9a2908537` (`wrangler deploy` 4.173.1 von Denis am Mac; Freigabe Denis, Chat, 22:21 Uhr für #401 und #402, 23:17 Uhr mit #403). Enthält #401, #402, #403 und #416 (`observability.issues`). Rücknahme-Version: `52ef4d6b-aa87-443c-8052-3bd13de48e1a`. In Cloudflare gelesen um 23:41 Uhr: 100 %, 10 Secrets inklusive `AIRTABLE_WRITE_TOKEN`, 7 Variablen, `ASSETS`, Observability mit Logs, Traces und Issues an. Einzelheiten unter „Deploy-Verlauf“.

## Auslöser

- Erster Deploy nach Freigabe.
- Neue Version des Dashboards (PR auf `main` gemergt).
- Zugang ändern (Person dazu oder weg).
- Störung: Dashboard zeigt einen roten Hinweis oder ist nicht erreichbar.

## Was eingerichtet ist (2026-12-01, von Claude über die Cloudflare-API, im Konto des Owners)

| Was | Stand |
| --- | --- |
| Worker `stepsales-dashboard` | zuerst als Platzhalter (immer 503) angelegt, seit 22:51 CET der echte Stand |
| Adresse `vc.activi.io` | als eigene Domain am Worker, mit Zertifikat; `workers.dev` und Vorschau-Adressen aus |
| Access-Anwendung „StepSales Kommandozentrale (vc.activi.io)“ | Self-hosted, Anmeldung nur per Einmal-Code, Sitzung 24 Stunden |
| Access-Regel „StepSales Dashboard – Zugang“ | wiederverwendbare Regel, lässt genau zwei Adressen zu (Denis, Adel); die Adressen stehen nur in Cloudflare |
| Secrets `TEAM_DOMAIN`, `POLICY_AUD`, `ALLOWED_EMAILS` | gesetzt |
| Secret `AIRTABLE_TOKEN` | vom Owner hinterlegt (eigener Token nur mit Leserecht) |

Geprüft nach dem ersten Deploy (2026-12-01, 22:53 CET):

| Prüfung | Ergebnis |
| --- | --- |
| `/`, `/app.js`, `/styles.css`, `/api/summary` ohne Anmeldung, auch mit gefälschtem Token-Header und per POST | Weiterleitung zur Access-Anmeldeseite |
| `workers.dev`-Adresse | 404 |
| Anmeldung des Owners mit Einmal-Code | Dashboard mit Datenstand und eigener Adresse |
| Zahlen gegen Airtable | 6 Leads im Status „new“, keiner wählbar; `dial_enabled` false → „Gestoppt“; 1 Leitung; `max_attempts` 5; kein Anruf in 7 Tagen; Fehler-Log leer: stimmt überein |
| Workers-Logs | `airtable_refresh` mit `ok: true`, 7 Anfragen; kein `access_denied` |

Bekannte Kleinigkeit: `/favicon.ico` antwortet 404 (kein Symbol hinterlegt).

Die Sitzungsdauer von 24 Stunden ist eine Annahme von Claude und in der Access-Anwendung änderbar.

## Erster Deploy

### 1. Airtable-Token anlegen und hinterlegen (Owner)

Anlegen ([Airtable-Anleitung](https://support.airtable.com/articles/9934989703-creating-personal-access-tokens)):

1. <https://airtable.com/create/tokens> öffnen, „Create token“.
2. Name: z. B. „StepSales Dashboard (nur lesen)“.
3. „Add a scope“: nur `data.records:read`.
4. „Add a base“: nur die Base „StepSales“.
5. Token erstellen und sofort kopieren. Airtable zeigt ihn nur einmal.

Nicht den Token von n8n wiederverwenden: Der darf schreiben.

Hinterlegen ([Cloudflare-Anleitung](https://developers.cloudflare.com/workers/configuration/secrets/)):

1. Cloudflare-Dashboard → Workers & Pages → `stepsales-dashboard` → Settings.
2. Unter „Variables and Secrets“ auf „Add“.
3. Type „Secret“, Variable name `AIRTABLE_TOKEN`, Value: der Token.
4. Im selben Fenster auf „Deploy“. Dieser Knopf speichert nur das Secret; er ist nicht der Deploy aus Schritt 2.

Der Token gehört nur an diese Stelle: nicht in den Chat, nicht ins Repo, nicht in ein Issue.

Reihenfolge beachten: erst den Token hinterlegen, dann Schritt 2. `wrangler deploy` bricht ab, solange ein Pflicht-Secret fehlt.

### 2. Worker deployen

```
cd dashboard
npm ci --ignore-scripts
npm run check
npx wrangler deploy
```

Wrangler meldet, wenn die Einstellungen am Worker von `wrangler.jsonc` abweichen (beim ersten Deploy wegen des Platzhalters, später nach jeder Änderung im Cloudflare-Dashboard), und fragt „Would you like to continue?“. Mit Ja bestätigen: Der Stand aus dem Repo gilt, die Secrets bleiben. Ist Wrangler nicht angemeldet, öffnet es den Browser zur Anmeldung im Cloudflare-Konto.

Auf einem frischen Konto ohne die Einrichtung oben antwortet der Worker nach diesem Schritt auf alles mit **503**, bis Schritt 3 und 4 erledigt sind. Das ist gewollt.

### 3. Cloudflare Access einrichten (für `vc.activi.io` erledigt)

Einmalig: Zero Trust → Integrations → Identity providers → „One-time PIN“ hinzufügen ([Doku](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)).

Dann je nach Adresse ([Doku](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)):

- **`workers.dev`:** Workers & Pages → `stepsales-dashboard` → Tab „Access“ → „Protect this Worker behind Access“ → „All traffic“ → Regel anlegen, die nur die zwei E-Mail-Adressen zulässt.
- **Eigene Domain:** Zero Trust → Access → Applications → Self-hosted-Anwendung mit dem Hostnamen, Regel wie oben.

Danach in der Access-Anwendung unter „Additional settings“ den **Application Audience (AUD) Tag** kopieren. Die Team-Domain hat die Form `https://<team-name>.cloudflareaccess.com`.

### 4. Secrets setzen (für `vc.activi.io` bis auf `AIRTABLE_TOKEN` erledigt)

Jeder Befehl fragt den Wert ab; nichts davon in die Shell-Historie oder ins Repo schreiben.

```
npx wrangler secret put TEAM_DOMAIN
npx wrangler secret put POLICY_AUD
npx wrangler secret put ALLOWED_EMAILS     # kommagetrennt
npx wrangler secret put AIRTABLE_TOKEN
```

### 5. Kontrolle danach

| Prüfung | Erwartet |
| --- | --- |
| Adresse in einem privaten Browserfenster öffnen | Access-Anmeldeseite, nicht das Dashboard |
| Mit zugelassener Adresse anmelden | Dashboard mit Datenstand und der eigenen Adresse oben rechts |
| Mit nicht zugelassener Adresse versuchen | kein Code kommt an, kein Zugang |
| `curl -i https://<adresse>/api/summary` ohne Anmeldung | Weiterleitung zu Access oder 403, nie Daten |
| Zahlen stichprobenartig mit Airtable vergleichen | Leitungen, offene Fehler, Prüfliste und „Leads in Prüfung“ (Leads mit `Eligibility Status` = `needs_review`, #288) stimmen |
| Workers-Logs: `airtable_refresh` | `ok: true`, im Testbetrieb 7 Anfragen |

Bleibt es nach der Anmeldung bei „Kein Zugriff“: in den Workers-Logs den Eintrag `access_denied` ansehen. `ERR_JWT_CLAIM_VALIDATION_FAILED` heißt falscher AUD-Tag oder falsche Team-Domain, `email_not_allowed` heißt die Adresse fehlt in `ALLOWED_EMAILS`.

## Neue Version

```
cd dashboard && npm ci --ignore-scripts && npm run check && npx wrangler deploy
```

Secrets bleiben erhalten. Kontrolle wie oben, mindestens Anmeldung und Datenstand.

## Zugang ändern

Immer an **beiden** Stellen: Access-Regel und `ALLOWED_EMAILS` (`npx wrangler secret put ALLOWED_EMAILS`). Format: kommagetrennt, je Adresse optional die voreingestellte Sprache, z. B. `a@example.com,b@example.com=bs` (`de`, `en`, `bs`; ohne Angabe Deutsch).

Reihenfolge bei einer neuen Sprachangabe: erst die Version deployen, die das Format kennt (ab Issue #86), dann das Secret ändern. Eine ältere Version liest `adresse=bs` als Adresse und sperrt die Person aus. Eine Person entfernen heißt zusätzlich: in Zero Trust ihre aktive Sitzung widerrufen.

## Seiten je Bereich (Issue #222)

Stand 2026-12-14: deployt mit Version `96a0e429` (siehe „Deploy-Verlauf“). Die Kontrolle unten nach der Anmeldung steht noch aus.

Seit #222 hat das Dashboard fünf Seiten: Übersicht, Kampagnen, Leads, Scraping, Fehler und Alerts; seit #284 dazu die sechste, „Berufsgruppen“ (eigener Abschnitt unten) ([`dashboard/README.md`](../../dashboard/README.md), Abschnitt „Seiten“). Alle lesen nur. Es braucht **kein neues Secret**: Der vorhandene Lese-Token (`data.records:read` auf die Base „StepSales“) reicht auch für `Kampagnen`, `Aktionen`, `Lead-Regeln` und `Quell-Läufe`.

Kontrolle nach dem Deploy, zusätzlich zu „Kontrolle danach“:

| Prüfung | Erwartet |
| --- | --- |
| Jede Seite über die Navigation öffnen | Inhalt erscheint, kein roter Hinweis; die Adresse endet auf `#campaigns`, `#leads`, `#scraping`, `#alerts` |
| Seite „Kampagnen“ gegen Airtable, Tabelle `Kampagnen` | Je Kampagne: Zahl der verknüpften `Leads`, `Anrufe`, `Angebote` stimmt mit den Spalten Leads, Anrufe, Angebote überein (Filter „Alle“). Zahlungen: über `Angebote` → `Zahlungen` nachzählen |
| Zeile „Ohne Kampagne“ | Leads, Anrufe, Angebote, Zahlungen ohne Kampagne; mit den Zeilen darüber ergibt sich die Gesamtzahl der Tabelle |
| Seite „Kampagnen“, Kosten und Budget (#233) | Ohne `kosten_*`/`budget_*` in `Config`: Strich bzw. „kein Budget in Config“, kein Fehler. Mit Werten: Stichprobe nach [`kosten-und-budget.md`](kosten-und-budget.md), „Kontrolle danach“ |
| Seite „Scraping“ gegen `Quell-Läufe` | Zahl der Läufe, „Anzeigen gelesen“ und „Anzeigen gültig“ des Monats stimmen |
| Seite „Leads“: eine Firma suchen, Historie öffnen | Zahl der Anrufe stimmt mit dem Feld `Anrufe` am Lead überein |
| `curl -i https://<adresse>/api/campaigns` ohne Anmeldung | Weiterleitung zu Access oder 403, nie Daten |
| Workers-Logs: `airtable_refresh` | je Abruf ein Eintrag mit `ok: true`; für die Seiten zusätzlich einer mit `part` = `campaigns`, `scraping` oder `alerts` |

### Seite „Berufsgruppen“ (Issue #284)

Stand 2026-12-14: deployt mit Version `96a0e429` (siehe „Deploy-Verlauf“); Kontrolle nach der Anmeldung steht noch aus. Sechste Seite, Adresse endet auf `#jobgroups`, Daten von `/api/jobgroups`. Sie liest `Berufsgruppen-Berichte`, `Suchbegriff-Vorschläge` und `Lead-Regeln` (drei Anfragen, nur wenn die Seite offen ist) mit dem vorhandenen Lese-Token; kein neues Secret. Sie schreibt nichts und hat keinen Knopf: Angenommen und abgelehnt wird in Airtable, der Begriff führt zur Zeile.

Kontrolle nach dem Deploy:

| Prüfung | Erwartet |
| --- | --- |
| Seite über die Navigation öffnen | Inhalt erscheint, kein roter Hinweis. Ohne Bericht und ohne Vorschläge stehen dort „Noch kein Monatsbericht angelegt.“ und „Keine offenen Vorschläge.“ |
| Kacheln gegen `Suchbegriff-Vorschläge`, gruppiert nach `Status` | Zahlen für vorgeschlagen, angenommen, umgesetzt, abgelehnt und verfallen stimmen |
| „Aktive Suchbegriffe je Lead-Regel“ gegen `Lead-Regeln.Suchbegriffe` | Anzahl je Regel stimmt (ein Begriff je Zeile); leeres Feld zeigt „Liste aus dem Quelltext“ |
| Begriff eines Vorschlags anklicken | Airtable öffnet die Zeile in `Suchbegriff-Vorschläge` |
| Workers-Logs: `airtable_refresh` | zusätzlich ein Eintrag mit `part` = `jobgroups` |

**Zahl auf der Übersicht (Stand 2026-12-14: im Repo, noch nicht deployt).** Die Übersicht zeigt die Karte „Vorschläge zu den Suchbegriffen“ mit der Zahl der offenen Vorschläge, ihrem Stand und einem Link zur Seite. Daten von `/api/jobgroups/open`: eine Anfrage an `Suchbegriff-Vorschläge`, höchstens alle 3 Stunden je Worker-Instanz, auch nach einem Fehler (`dashboard/README.md`, „Schutz der Airtable-Base“; Entscheidung von Denis am 2026-12-14). Die Zahl kann bis zu 3 Stunden alt sein. Die Karte schreibt nichts und hat keinen Knopf.

| Prüfung nach dem Deploy | Erwartet |
| --- | --- |
| Übersicht öffnen | Karte „Vorschläge zu den Suchbegriffen“ mit Zahl und „Stand …“. Ohne offene Vorschläge: „(0)“ und „Kein Vorschlag wartet auf eine Entscheidung.“ |
| Zahl gegen `Suchbegriff-Vorschläge`, gefiltert auf `Status` = `vorgeschlagen` | gleich; nach einer Änderung in Airtable spätestens nach 3 Stunden oder nach dem Öffnen der Seite „Berufsgruppen“ |
| Link in der Karte | öffnet die Seite „Berufsgruppen“; die Zahl dort („Offene Vorschläge“) ist dieselbe |
| Workers-Logs: `airtable_refresh` mit `part` = `open_proposals` | höchstens ein Eintrag je 3 Stunden und Instanz, `requests` = 1 |
| Karte fehlt | Die Zahl konnte nicht gelesen werden (Log-Eintrag mit `ok: false`). Die Übersicht läuft weiter; nächster Versuch nach 3 Stunden |

**Kachel „Gesprächsqualität“ (#313, deployt am 2026-12-24; Felder in Airtable am selben Tag angelegt).** Eigene Adresse `/api/quality?scope=…`; die Kachel liest die acht Qualitätsfelder an `Anrufe` der letzten 7 Tage (eine zusätzliche Airtable-Anfrage je 60-Sekunden-Stand, nur bei offener Übersicht) und zeigt je Rolle Ausgehend/Eingehend Anrufe (mit Daten), Median der Anruf-Mediane, Maximum, Messwerte, Antworten, Überlappungen, Tool-Fehler, Tool-Ausfälle. Die Session-ID verlässt die Antwort nicht. Fehlen die Felder in Airtable noch, antwortet `/api/quality` mit 200 und `readable: false` (kein Fehler-Log, keine Basis-Sperre), die Kachel bleibt aus; die Übersicht (`/api/summary`, weiter acht Anfragen) bleibt unberührt. Bei 429/5xx gilt die gemeinsame Pause wie bei den Seiten. Scheitert ein Abruf, bleiben frühere Zahlen stehen und die Kachel zeigt den Hinweis „Die Zahlen sind zuletzt nicht aktualisiert worden (Stand: …) und können veraltet sein.“ mit der Uhrzeit des letzten gültigen Stands; ein Filterwechsel setzt den Hinweis zurück und verwirft noch laufende Abrufe des vorigen Filters. Prüfung nach dem Deploy und Anlegen der Felder: ein Testanruf mit Kennzahlen erscheint unter „Ausgehend“, die Zahlen stimmen mit dem Anruf in Airtable und dem Agent-Insights-Bericht derselben Session-ID überein; ohne Messwert steht „–“, nie 0. Keine Session-ID in der Oberfläche.

Der Filter Alle / Echtdaten / Testdaten wirkt auf dieser Seite nicht (die Tabellen haben kein Feld `Testdaten`).

Verhalten, das bei der Kontrolle auffallen kann:

- **Historie und Filter.** Die Historie eines Leads folgt dem Filter Alle, Echtdaten, Testdaten. Steht der Filter auf „Echtdaten“ und der Lead hat `Testdaten` = an (oder umgekehrt), zeigt die Seite „Dieser Lead steht nicht im aktuellen Datenstand oder gehört nicht zum gewählten Filter“; `/api/lead` antwortet dann mit 404 und fragt Airtable nicht. Anrufe, Angebote und Zahlungen erscheinen nur, wenn ihr eigenes Kennzeichen `Testdaten` zum Filter passt. Nach einem Filterwechsel lädt die offene Historie neu.
- **Mehr als 300 Kampagnen.** Der Hinweis „Abfragegrenze erreicht“ nennt dann „Kampagnen“. Kampagnen im Status `Aktiv` und `Test` werden in diesem Fall eigens gelesen und fehlen nie; „jetzt wählbar“ bleibt richtig. Auf den Seiten fehlen nur Kampagnen in anderen Zuständen.
- **Zwei Personen gleichzeitig.** Alle Airtable-Anfragen einer Worker-Instanz laufen in einem gemeinsamen Takt (350 ms Abstand), und gleichzeitige Anfragen an dieselbe Seite teilen sich einen Abruf. Eine Seite kann deshalb einige Sekunden länger laden, wenn gerade jemand anderes lädt. Das gilt je Instanz: Startet Cloudflare mehrere Instanzen des Workers, teilen sie weder Takt noch Zwischenspeicher. Tritt „Airtable-Ratenlimit erreicht (429)“ auf, obwohl nur das Dashboard offen ist, ist das der erste Verdacht; in den Workers-Logs zeigen dann mehrere `airtable_refresh`-Einträge zur selben Sekunde darauf.
- **Betrag fehlt.** Ein Strich in der Historie heißt: Das Feld ist in Airtable leer. Auf einer Kampagnen-Karte nennt die Zeile „Ohne Betrag in Airtable“, wie viele Datensätze mit 0 in den Summen stehen.
- **Unbekannte Stufe im Fehler-Log.** Ein Eintrag mit leerer oder unbekannter `Stufe` steht in der Liste und zählt in der Kachel „Info oder andere Stufe“, nicht bei Kritisch, Fehler oder Warnung.

Stichprobe vom 2026-12-10, 15:42 Uhr (Europe/Sarajevo), ohne laufendes Dashboard: Die Werte unten wurden über den Airtable-Zugang von Claude gelesen (nur Zahlen, Status und Kennzeichen) und durch die Auswertung aus `dashboard/src/pages.ts` geschickt. Das prüft die Rechnung, nicht den Abruf des Workers mit seinem Token.

| Was | Airtable | Auswertung |
| --- | --- | --- |
| Kampagnen | 2, beide `Entwurf`, ohne verknüpfte Leads, Anrufe, Angebote, Quell-Läufe | 2 Zeilen, Zustand „Entwurf“, alle Zahlen 0 |
| Leads ohne Kampagne | 59, davon 4 mit `Testdaten` | 59 (Alle), 55 (Echtdaten), 4 (Testdaten) |
| Anrufe ohne Kampagne | 6, alle `Testdaten`, einer mit Ergebnis `no_answer` | 6, abgehoben 0, nicht erreicht 1 |
| Angebote ohne Kampagne | 6, davon 2 `payment_pending` mit zusammen 1.141,70 € | 6, offen 2 · 1.141,70 € |
| Zahlungen ohne Kampagne | 6: 4 `paid` mit zusammen 4.117,40 €, 2 `pending` mit zusammen 1.358,62 € | bezahlt 4 · 4.117,40 €, offen 2 · 1.358,62 € |
| Quell-Läufe | 12, alle über Apify, 5 `failed`; im Dezember 8 Läufe mit 257 gelesenen und 235 gültigen Anzeigen; `Kosten USD` überall leer | 12 geladen, 5 fehlgeschlagen; Dezember: 8 Läufe, 257 gelesen, 235 gültig, Kosten „–“ |

Keine Kampagne hat bisher Leads oder Anrufe. Ob die Zahlen je Kampagne stimmen, sobald welche zugeordnet sind, zeigt erst die Kontrolle oben am laufenden Dashboard.

### Seite „Gespräche“ und Transkript-Ablage (Issue #483)

Der Bucket besteht seit 2026-12-16 ([transkripte.md](transkripte.md), Schritt 1). Auf einem anderen Konto muss er **vor dem Deploy** angelegt werden, sonst bricht `wrangler deploy` ab (`wrangler.jsonc` nennt die Bindung `TRANSCRIPTS`):

```
npx wrangler r2 bucket create stepsales-transkripte --jurisdiction eu
```

- Bucket privat lassen: keine öffentliche Adresse (`r2.dev` aus), keine eigene Domain.
- Die Löschregel (Lifecycle) kommt erst, wenn die Frist entschieden ist (#4).
- Kontrolle nach dem Deploy: Reiter „Gespräche“ zeigt die Anrufe; ein Anruf mit Call-ID zeigt „kein Transkript in der Ablage“, solange nichts abgelegt wird. Steht dort „nicht angeschlossen“, fehlt die Bindung.
- Wer ein Transkript geöffnet hat: Logs des Workers, Meldung `transcript_read`.

## Stufe 2: Systeme live (Issue #67)

Karte „Systeme live“ oben im Dashboard, Quelle `/api/live` (60 s zwischengespeichert). Jede Quelle hat ihren eigenen Zustand: OK, „Nicht eingerichtet“ (Schlüssel fehlt) oder Ausfall (Zugriff abgelehnt / nicht erreichbar / Fehler). Ein Ausfall wird nie als OK gezeigt. Alle drei Schlüssel sind optional; der Deploy klappt auch ohne sie.

| Secret | Woher (Owner legt an, nur lesend) | Zeigt |
| --- | --- | --- |
| `N8N_API_KEY` | n8n.activi.io → Settings → n8n API → Create an API key (Scopes, falls angeboten: nur `workflow:list`, `execution:list`) | Workflows aktiv/inaktiv, letzter Lauf, Fehler in 24 h |
| `APIFY_TOKEN` | console.apify.com → Settings → API & Integrations → Personal API token | Verbrauch diesen Monat gegen Limit |
| `STRIPE_API_KEY` | dashboard.stripe.com → Developers → API keys → Create restricted key, nur **Invoices: Read** | offene, überfällige, diesen Monat bezahlte Rechnungen |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | cloud.livekit.io → Projekt stepsalesv2 → Settings → API Keys → eigener Schlüssel `stepsales-dashboard` (LiveKit kennt keine Nur-Lese-Schlüssel; der Worker signiert nur 60-s-Tokens mit `roomList`) | Gespräche jetzt (aktive Räume, Teilnehmer, seit wann) |

Setzen (oder in Cloudflare: Workers & Pages → `stepsales-dashboard` → Settings → Variables and Secrets → Add → Typ **Secret**):

```
npx wrangler secret put N8N_API_KEY
npx wrangler secret put APIFY_TOKEN
npx wrangler secret put STRIPE_API_KEY
```

Die n8n-Karte zeigt nur Workflows, deren Name mit `N8N_NAME_PREFIX` beginnt (Variable in `wrangler.jsonc`, Standard `StepSales`). Der Worker erreicht n8n nur über HTTPS: Configuration Rule „n8n HTTPS server“ (Hostname `n8n.activi.io` → SSL Strict) ist dafür nötig; ohne sie meldet die Karte 404.

Ein Secret wirkt sofort, ohne neuen Deploy. Agent-Deploy-Status (Running/Down) gibt LiveKit nur mit persönlicher Anmeldung heraus, nicht per API-Schlüssel; dafür bleibt `lk agent status` bzw. die LiveKit-Konsole. Kosten je Anruf (D7, #73) folgen später.

## Stufe 3: Steuerung (Voice Control, Issue #221)

Karte „Steuerung“ oben im Dashboard. Fünf Schalter (der fünfte, Hormon-Modul, seit #360):

Stand 2026-12-14, 16:03 Uhr: deployt mit Version `96a0e429`, fünf Schalter inklusive Hormon-Modul (#360, #367) und Reihenfolge aus #364. Ohne `AIRTABLE_WRITE_TOKEN` antwortet `/api/control` weiter mit 503 (`not_configured`); die Karte zeigt nur an.

Stand 2026-12-14, 21:05 Uhr: `AIRTABLE_WRITE_TOKEN` ist gesetzt (Version `52ef4d6b`), die Schalter schreiben. Seit 23:40 Uhr (Version `9e99c31b`) ist #401 deployt: Die Karte meldet Erfolg erst nach Bestätigung des Workers, 401/403 heißt Anmeldung. Nicht geprüft: ob der Token die Rechte aus dem Abschnitt „Schreib-Token“ hat und ob ein Schalten klappt.

| Schalter | Schreibt | Grenzen |
| --- | --- | --- |
| Wählbetrieb | `Config.dial_enabled` = `true` / `false` | Seit #524 (deployt am 2026-12-22): „Ausschalten“ steht immer in der Karte, auch ohne lesbare Auswahl; steht `dial_enabled` doppelt in Config, setzt Ausschalten jede Zeile auf `false` (ein Aufruf, Eintrag im Fehler-Log nennt die Zahl der Zeilen), Einschalten antwortet `config_key_duplicate`. **Ein und aus** seit #510 (Entscheidung Denis, 2026-12-17; vorher nur aus, Entscheidung Adel 2026-12-10). Ausschalten schreibt sofort, ohne auf das Protokoll zu warten. Einschalten: erst Eintrag im Fehler-Log, dann `true`, danach Prüfung: Steht der Wert nicht auf `true`, hat der Fehler-Stopp die `Beschreibung` geändert oder steht seit einer Minute vor dem Klick ein Ausschalten im Fehler-Log, setzt das Dashboard sofort wieder `false` (Code `stopped_concurrently`; scheitert das Zurücksetzen: `dial_on_revert_failed`, sofort in Airtable ausschalten). Die Prüfung läuft 3 Sekunden nach dem Schreiben; die `Beschreibung` stammt aus demselben Lesen wie der Wert. **Restrisiko** (Airtable kennt kein bedingtes Schreiben): Ein Ausschalten **direkt in Airtable**, das in denselben ein bis zwei Sekunden vor dem Schreiben des Einschaltens landet, wird überschrieben und nicht erkannt; ein Ausschalten über Voice Control oder den Fehler-Stopp wird erkannt. Deshalb ausschalten möglichst über Voice Control und nach jedem Einschalten den angezeigten Zustand ansehen. Ein Ausschalten in der Minute vor dem Klick blockiert das Einschalten (gewollt). Nach einem Fehler-Stopp erst die Ursache beheben und die `Beschreibung` zurücksetzen (`docs/runbooks/kill-switch.md`), dann einschalten. |
| Leitungen | `Config.max_parallel_calls` | 0 bis `max_parallel_hard_limit` (nie über 20). Fehlt die Grenze, steht sie doppelt oder ist sie keine Zahl, wird nichts geschrieben |
| Kampagne | `Kampagnen.Status` | nur `Aktiv` ↔ `Pausiert`; Entwurf, Test und Beendet bleiben in Airtable |
| Scraping | `Lead-Regeln.Scraping aktiv` | Einschalten nur bei aktiver Regel. Startet heute keinen Lauf: den Abruf steuert der TheirStack-Workflow (#217, #254) |
| Hormon-Modul | `Config.hormones_enabled` = `true`/`false` | Seit #360. Wirkt ab dem nächsten Anruf, nicht auf laufende Gespräche. Der Schlüssel muss in Airtable genau einmal stehen; fehlt er, zeigt die Karte nur einen Hinweis und schreibt nichts. Was das Modul tut: [`docs/technik/08-hormone.md`](../technik/08-hormone.md) |

Jede Änderung fragt im Browser nach und nennt die Folge. Im Fehler-Log steht dazu ein Eintrag (Stufe `info`, Workflow „Voice Control (Dashboard)“, schon als erledigt markiert) mit wer, wann, was, alt und neu. Gleicher Wert: nichts wird geschrieben (Ausschalten wird immer geschrieben). Doppelter oder fehlender Config-Schlüssel: nichts wird geschrieben.

**Reihenfolge seit #364 (Lösung 4, Entscheidung Denis 2026-12-14, 14:27 Uhr; ADR-0029, Entscheidung 8):** Der Worker schreibt zuerst den Eintrag ins Fehler-Log und danach den Wert. Eine Rücknahme gibt es nicht mehr. Das gilt für Leitungen, Kampagne, Scraping und Hormon-Modul; das Ausschalten des Wählbetriebs bleibt, wie es war.

| Fall | Was in Airtable steht | Antwort |
| --- | --- | --- |
| Eintrag klappt, Änderung klappt | neuer Wert, ein Eintrag | gespeichert und protokolliert |
| Eintrag klappt nicht | alter Wert, kein Eintrag; es wird nichts geschrieben. Lief der Eintrag in eine Zeitüberschreitung, kann er trotzdem angekommen sein; dann folgt ein zweiter Eintrag „nicht ausgeführt“ | `log_failed_not_changed` |
| „Wählbetrieb aus“ (Ausnahme: erst der Wert, dann der Eintrag, damit der Kill-Switch nie auf das Fehler-Log wartet) | `dial_enabled` = `false`; scheitert der Eintrag, bleibt der Wert stehen. Scheitert das Schreiben, sagt ein Eintrag „nicht ausgeführt“ bzw. „Ausführung unklar“ | gespeichert und protokolliert, sonst „gespeichert, Eintrag fehlt“; bei Schreibfehler dessen Code |
| Eintrag klappt, Änderung scheitert | alter Wert, dazu ein zweiter Eintrag „Voice Control: nicht ausgeführt: …“ (`ausgefuehrt: false`, `grund`) | Code des Schreibfehlers (`auth`, `rate_limit`, `airtable_error`, `record_not_found`) |
| Eintrag klappt, Änderung scheitert, zweiter Eintrag auch | alter Wert; im Fehler-Log steht nur der erste Eintrag und nennt eine Änderung, die es nicht gibt | `not_changed_log_stale` |
| Zeitüberschreitung beim Schreiben, erneutes Lesen scheitert | unbekannt; zweiter Eintrag „Voice Control: Ausführung unklar: …“, wenn er noch geschrieben werden kann | `change_unclear` |

Ein Eintrag ohne zweiten Eintrag heißt also in aller Regel: ausgeführt. Nach `not_changed_log_stale` oder `change_unclear` den Wert in Airtable ansehen und den Eintrag im Fehler-Log von Hand ergänzen.

Warum: Vorher schrieb der Worker erst den Wert und nahm ihn zurück, wenn der Eintrag scheiterte. Schalteten zwei Personen fast gleichzeitig auf denselben Wert und scheiterte bei einer der Eintrag, setzte deren Rücknahme die protokollierte Änderung der anderen zurück (#364). Airtable hat am Datensatz keine Versionsnummer, daran ließ sich der eigene Schreibvorgang nicht erkennen.

Grenze: Airtable kennt kein bedingtes Schreiben. Ändern zwei Personen Leitungen, Kampagne oder Scraping fast gleichzeitig, gewinnt die zuletzt gespeicherte Änderung; beide stehen im Fehler-Log. Die Reihenfolge der Einträge muss dabei nicht die Reihenfolge des Schreibens sein. Den Wählbetrieb betrifft das nicht, weil das Dashboard ihn nur ausschaltet.

Schutz: nur angemeldet (Access und `ALLOWED_EMAILS`), nur `POST` mit JSON vom eigenen Ursprung (gegen Anfragen fremder Seiten mit dem Access-Cookie).

**Schreib-Token (eigener Token, getrennt vom Lese-Token):** airtable.com/create/tokens → Name „StepSales Dashboard (Steuerung)“ → Scopes `data.records:read`, `data.records:write` → Access nur Base StepSales. Dann:

```
npx wrangler secret put AIRTABLE_WRITE_TOKEN
```

Ohne `AIRTABLE_WRITE_TOKEN` zeigt die Karte nur an („Nur Anzeige“) und `/api/control` antwortet 503. Zurücknehmen: Secret löschen (`npx wrangler secret delete AIRTABLE_WRITE_TOKEN`) oder den Token in Airtable widerrufen.

### Leads in Prüfung freigeben und ablehnen (Issue #288, Schritt 2)

Deployt am 2026-12-22, 16:21 Uhr (Europe/Sarajevo); Kontrolle in Voice Control am 2026-12-22: Freigeben bei einem Test-Lead geprüft (17:33 Uhr; Felder, `Prüfung Voice Control` und Fehler-Log stimmen, kein anderer Lead geändert). **Live noch nicht geprüft:** Ablehnen und die Verweigerung bei `DNC` (dafür gibt es automatische Tests); beides steht in #180 vor dem Einschalten des Wählbetriebs. Karte „Leads in Prüfung“ auf der Übersicht, zwei Knöpfe je Lead. Gleiche Adresse (`/api/control`), gleicher Schutz und gleicher Schreib-Token wie die Schalter; ohne Token sind die Knöpfe gesperrt.

| Knopf | Schreibt an `Leads` | Bedingung |
| --- | --- | --- |
| Freigeben | `Prüfung Entscheidung` = `freigegeben`, `Eligibility Status` = `eligible`, `Wählbar` = an, `Prüfung Voice Control` | `needs_review`; kein DNC am Lead oder an der Firma; nicht `blocked` oder abgeschlossen; Gründe und `Geprüft am` wie angezeigt |
| Ablehnen | `Prüfung Entscheidung` = `abgelehnt`, `Wählbar` = aus, `Prüfung Voice Control`; `blocked` setzt `lead-core` beim nächsten Lauf | `needs_review` |

**Eine Freigabe kann einen echten Anruf auslösen**, sobald Kampagne, Wählbetrieb und Anrufzeit es erlauben. Die Nachfrage nennt das.

Wer und wann: `Prüfung am` stimmt. `Prüfung von` zeigt das Airtable-Konto, dem der Schreib-Token gehört, nicht die Person. Die Person steht in `Prüfung Voice Control` („Zeit in UTC: freigegeben (Adresse)“, jede Entscheidung ersetzt den Wert) und im Fehler-Log (`Lead-ID`, Meldung `wer`).

Ablauf einer Freigabe: Lead und Firma prüfen, Eintrag im Fehler-Log, beide noch einmal prüfen, schreiben, Antwort und Firma prüfen. Beim Ablehnen entfällt die Firma. Steht noch eine Freigabe von vor dem letzten Prüflauf am Lead, wird nicht freigegeben (`review_old_approval`). Eine Freigabe braucht sieben Airtable-Anfragen, eine Ablehnung vier, eine Rücknahme drei mehr, im gemeinsamen Takt von 350 ms.

| Code | Bedeutung | Vorgehen |
| --- | --- | --- |
| `review_dnc`, `review_blocked`, `review_settled` | gesperrt oder abgeschlossen; nichts geändert | keins, das ist gewollt |
| `review_not_open`, `review_decided`, `review_changed` | inzwischen entschieden oder neu geprüft; nichts geändert | Liste ansehen, bei Bedarf neu entscheiden |
| `review_old_approval` | Am Lead steht noch eine Freigabe von vor dem letzten Prüflauf; ein neuer Klick gälte für `lead-core` als alt. Nichts geändert | den nächsten Lauf abwarten (`lead-core` leert sie), dann neu entscheiden; oder in Airtable `Prüfung Entscheidung` leeren. Ablehnen geht sofort |
| `review_company_unclear` | `Firma (Datensatz)` fehlt oder ist nicht lesbar, DNC an der Firma nicht prüfbar | Verknüpfung in Airtable prüfen |
| `review_taken_back` | Lead oder Firma änderte sich im Moment des Schreibens, oder die Firma war danach nicht lesbar; Freigabe zurückgenommen. Den genauen Grund nennt `grund` im Fehler-Log mit den Codes dieser Tabelle (`review_dnc` = DNC am Lead oder an der Firma). Der Lead steht auf `needs_review` oder, bei neuen Gründen oder einer Sperre, auf `blocked`, bis „Leads aus Firmen“ neu rechnet | steht er wieder in der Liste: neu entscheiden; sonst den nächsten Lauf abwarten |
| `review_revert_failed` | Freigabe nicht mehr gültig oder ihr Ausgang unbekannt, und die Rücknahme scheiterte | **sofort** in Airtable `Wählbar` am Lead ausschalten |
| `change_unclear` | Zeitüberschreitung, Ausgang unbekannt; bei einer Freigabe wurde `Wählbar` ausgeschaltet, die erste Änderung kann aber noch verspätet ankommen. Oder: Die Freigabe musste zurück, der Lead war dabei aber nicht lesbar; dann ist nur `Wählbar` aus, `freigegeben` und `eligible` können noch dastehen und der Lead fehlt in der Liste | Lead in Airtable ansehen, vor allem `Wählbar`. Steht dort noch `freigegeben`: `Prüfung Entscheidung` leeren und `Eligibility Status` auf `blocked` setzen, bis „Leads aus Firmen“ neu rechnet; nicht von Hand auf `needs_review`, die Freigabe kann eine Sperre überschrieben haben |

Die übrigen Codes (`log_failed_not_changed`, `not_changed_log_stale`, `auth`, `rate_limit`, `airtable_error`) bedeuten dasselbe wie bei den Schaltern.

Kontrolle nach dem Deploy (jeder Schritt schreibt in Airtable und braucht ein „bestätige“):

1. Rechte des Schreib-Tokens: `data.records:read` und `data.records:write` auf der Base „StepSales“. Gebraucht werden die Tabellen `Leads`, `Firmen` (nur lesen) und `Fehler-Log`.
2. Wählbetrieb aus. Einen Test-Lead (`Testdaten` = an, ohne Telefonnummer, mit verknüpfter Test-Firma) auf `needs_review` setzen, freigeben, Felder und Fehler-Log vergleichen, danach `Wählbar` ausschalten.
3. Dasselbe mit „Ablehnen“ und mit `DNC` = an (erwartet: `review_dnc`, keine Änderung).

Zurücknehmen: vorige Version des Workers ausrollen oder den Schreib-Token entfernen (sperrt auch die Schalter).

### Kampagne aus Datei anlegen (Issue #245)

Stand 2026-12-25: eingerichtet. Karte deployt (Version `3cdf265e`), beide Secrets gesetzt (dadurch neue Worker-Version `8c1cc60c-86ca-4330-b145-728e0fd7a9ae`, gleicher Code), Workflow in n8n aktiv. Testlauf mit `TEST_IMPORT_245` bestanden, Testdatensätze gelöscht. Was die Karte tut: [`dashboard/README.md`](../../dashboard/README.md), „Kampagne aus Datei anlegen“.

**Einrichten (Owner oder Adel; Deploy und Aktivieren je mit „bestätige“):**

1. Secrets setzen; die Werte tippt der Mensch ein. Das erste ist der Wert der n8n-Credential „StepSales Kampagnen-Import Secret“, das zweite hat die Form `a@example.com=Adel,b@example.com=Denis` mit den Adressen der Anmeldung.

```
npx wrangler secret put KAMPAGNEN_IMPORT_SECRET
npx wrangler secret put KAMPAGNEN_IMPORT_PERSONEN
```

2. Dashboard deployen, dann „StepSales – Kampagnen-Import“ in n8n aktivieren.
3. Kontrolle mit einer TEST-Datei und „Als Testdaten kennzeichnen“: prüfen, anlegen, Datensätze in Airtable und Eintrag im Fehler-Log ansehen, Testdatensätze löschen. Dazu einmal die Webhook-Adresse ohne Secret aufrufen: erwartet 403.

**Regel:** Immer nur eine Person importiert. Zwei gleichzeitige Läufe können doppelte Datensätze anlegen.

| Meldung | Vorgehen |
| --- | --- |
| „noch nicht eingerichtet“ | `KAMPAGNEN_IMPORT_SECRET` fehlt am Worker |
| „kein Name für das Protokoll“ | Adresse in `KAMPAGNEN_IMPORT_PERSONEN` ergänzen; der Name ist genau `Denis` oder `Adel` |
| „n8n lehnt das Secret ab“ | Worker und n8n haben verschiedene Werte: Secret am Worker neu setzen |
| „in n8n nicht aktiv“ | Workflow in n8n aktivieren |
| „Ausgang unbekannt“ | Zwei Minuten warten, in Airtable `Kampagnen` und `Fehler-Log` ansehen, danach neu prüfen |

Zurücknehmen: `npx wrangler secret delete KAMPAGNEN_IMPORT_SECRET` oder den Workflow in n8n abschalten.

## Wächter (Issue #696)

Was er prüft: [`dashboard/README.md`](../../dashboard/README.md), Abschnitt „Wächter“. Stand 2026-12-23: deployt mit Version `b96c7e06` (siehe „Deploy-Verlauf“), beide Secrets gesetzt, Probe der Nachricht bestanden.

**Einrichten (Owner, einmalig, vor dem Deploy):** dieselben Werte wie für „Alert“ in n8n, also Bot @Verena_StepSales_bot und die Gruppe „StepSales Telegram“. Das Token gibt @BotFather mit `/token` aus (nicht `/revoke`, sonst verliert n8n den Zugang). Die Chat-ID steht in Airtable, `Config`, Schlüssel `telegram_chat_id`. Jeder Befehl fragt nach dem Wert:

```
npx wrangler secret put TELEGRAM_BOT_TOKEN
npx wrangler secret put TELEGRAM_CHAT_ID
```

Den KV-Speicher `WATCH_STATE` legt `npx wrangler deploy` beim ersten Mal selbst an. Trägt Wrangler dabei die `id` in `wrangler.jsonc` ein, diese Zeile per PR übernehmen (kein Geheimnis). Wer über die Cloudflare-API deployt, legt Speicher und Zeitplan von Hand an.

**Kontrolle nach dem Deploy:**

1. Cloudflare → Workers & Pages → `stepsales-dashboard` → Logs: alle 5 Minuten `{"message":"watch","down":[],…}`.
2. Probe der Nachricht, mit „bestätige“: In n8n „StepSales – Alert“ kurz abschalten. Nach 5 bis 10 Minuten kommt „🔴 Alarm-Workflow: ist in n8n nicht aktiv“. Wieder einschalten, danach kommt „✅“.

| Nachricht | Vorgehen |
| --- | --- |
| 🔴 n8n | `https://n8n.activi.io` öffnen. Lädt es nicht: Server prüfen. Es wird nicht gewählt, solange n8n steht |
| 🔴 Alarm-Workflow … Airtable antwortet nicht | [status.airtable.com](https://status.airtable.com) und Token in n8n prüfen |
| 🔴 Alarm-Workflow, Airtable antwortet | Letzte Ausführungen von „StepSales – Alert“ in n8n ansehen |
| 🔴 LiveKit, Stripe oder Apify „Zugriff abgelehnt“ | Schlüssel am Worker abgelaufen oder widerrufen, Abschnitt „Stufe 2“ |
| 🟠 Workflow abgestürzt (kommt über „Alert“) | Link in der Meldung öffnen, Ursache beheben, im Fehler-Log `Erledigt` setzen |

**Abschalten:** `"crons": []` in `wrangler.jsonc` und neu deployen.

## Live-Status (Issue #794)

Stand 2026-12-25: aktiv, Issue [#806](https://github.com/dsactivi-2/StepSales_v2/issues/806). Service-Token und Policy `StepSales Live-Status` sind angelegt (Dauer 1 Jahr, läuft also im Dezember 2027 ab), alle drei Secrets gesetzt. Zwei Läufe hintereinander: der erste legte das Issue an, der zweite änderte dasselbe, ohne Kommentar. `/api/status` liefert den kurzen Stand als Markdown; `live-status.yml` schreibt ihn in das feste Issue **„Live-Status“**. Der Workflow legt das Issue beim ersten Lauf selbst mit dem `GITHUB_TOKEN` an: dadurch startet OpenCode nicht, es trägt kein `Backlog`-Label und hält keine Backlog-Stufe auf. Spätere Läufe ändern nur den Text desselben Issues, keine Kommentare.

Inhalt aus Voice Control: Zeitstempel, n8n-Workflows aktiv/inaktiv mit Version und sieben feste `Config`-Schalter (`dial_enabled`, `payment_enabled`, `test_mode`, `scraping_enabled`, `scraping_schreiben`, `hormones_enabled`, `leads_nur_testdaten`). Die GitHub Action ergänzt `main`-Commit und offene Issues je `Backlog N` (nur Zahlen, ohne das Live-Status-Issue selbst). Jede Quelle wird frisch gelesen; ein Ausfall steht als `nicht gelesen (Code)` im Text, nie ein alter Wert. Ausgabe ohne Secrets, Firmen, Umsätze, Telefonnummern und Gesprächsdaten.

**Einrichten (nur nach „bestätige“ von Denis oder Adel):**

1. **Service-Token in Cloudflare Access:** Zero Trust → Access controls → Service credentials → Service Tokens → Create Service Token, Name `StepSales Live-Status`, Dauer z. B. 1 Jahr. Client ID und Secret werden nur einmal angezeigt; Werte geheim halten und in Schritt 2 direkt in GitHub eintragen.
2. **Policy:** In der bestehenden Access-Anwendung für `vc.activi.io` eine Policy mit Aktion **Service Auth** und Include **Service Token** `StepSales Live-Status` anlegen (die bestehende E-Mail-Policy bleibt für Menschen unverändert). Cloudflare lässt das Service-Token damit an der Anwendung durch; der Worker akzeptiert nur das Token mit der Client-ID aus `STATUS_CLIENT_ID` (Schritt 4) und nur auf `/api/status`. Auf allen anderen Pfaden antwortet er mit 403 (`email_missing`), auch für Oberfläche, `/api/summary`, `/api/live` und `/api/me`. Es gelten weiter dieselben `TEAM_DOMAIN`- und `POLICY_AUD`-Werte; die Prüfung im Worker bleibt Pflicht (Access davor ist kein Ersatz).
3. **GitHub-Secrets:** Repository → Settings → Secrets and variables → Actions → New repository secret: `CF_ACCESS_CLIENT_ID` und `CF_ACCESS_CLIENT_SECRET` (beide Werte des Service-Tokens, nichts in den Code oder Chat).
4. **Dashboard deployen** (nach „bestätige“): `cd dashboard && npm ci --ignore-scripts && npm run check`, dann `npx wrangler deploy`. Danach die Client-ID aus Schritt 1 als Worker-Secret setzen: `npx wrangler secret put STATUS_CLIENT_ID`. Ohne sie lehnt der Worker jedes Service-Token ab.
5. **Kontrolle:** Zuerst ohne Service-Token `/api/status` aufrufen → ohne Anmeldung lehnt Cloudflare Access ab (302) bzw. der Worker ohne Token mit 403. Dann Actions → **Live-Status** → Run workflow oder `gh workflow run live-status.yml`. Erwartet: Lauf grün, festes Issue „Live-Status“ angelegt/aktualisiert, Text beginnt `# Live-Status` und `Stand: …`, enthält Abschnitte `## n8n`, `## Config`, `## GitHub`, `## Offene Issues`. Ein zweiter Lauf ändert dasselbe Issue (gleiche Nummer), legt kein zweites an und schreibt keinen Kommentar.
6. **Danach (eigener Doku-PR; erledigt am 2026-12-25):** Live-Werte aus `README.md`, `docs/PLAN.md` und der Übersicht in `n8n/workflows/README.md` entfernen und auf das Issue „Live-Status“ verlinken.

**Bei Störungen:**

| Beobachtung | Vorgehen |
| --- | --- |
| Workflow rot, `curl` scheitert | Service-Token abgelaufen/gesperrt oder Policy fehlt; Access-Log prüfen, Token erneuern und GitHub-Secrets aktualisieren. Das Issue bleibt auf dem letzten gültigen Stand, der Lauf überschreibt es nicht |
| `/api/status` antwortet 403 `email_missing` | `STATUS_CLIENT_ID` fehlt im Worker oder passt nicht zur Client-ID des Service-Tokens; auch nach dem Erneuern des Tokens neu setzen |
| Im Issue steht `nicht gelesen (auth)` | Der Worker-Schlüssel für die Quelle (n8n, Airtable) ist abgelehnt; Secrets in Cloudflare prüfen. |
| `nicht gelesen (not_configured)` | Zugehöriges Worker-Secret fehlt (n8n oder Airtable-Lese-Token) |
| `main: nicht gelesen` | GitHub hat den Commit nicht geliefert; nächster Lauf genügt meist |
| Workflow rot bei der Issue-Liste | GitHub-API gestört; das Issue behält seinen letzten Stand, Lauf wiederholen |
| Issue fehlt nach erstem Lauf | Workflow-Log ansehen; das Anlegen braucht `issues: write`, das der Workflow nur für diesen Job hat |

**Rücknahme:** GitHub-Secrets `CF_ACCESS_CLIENT_ID`/`CF_ACCESS_CLIENT_SECRET` löschen und/oder Service-Token in Cloudflare deaktivieren; Workflow `live-status.yml` deaktivieren. Für ganz zurück: vorige Worker-Version ausrollen. Das Issue „Live-Status“ bleibt als Text stehen, bis es jemand schließt/löscht.

## Störungen

| Anzeige | Bedeutung | Vorgehen |
| --- | --- | --- |
| „Airtable-Ratenlimit erreicht (429)“ | Die Base ist 30 Sekunden gesperrt, auch für Dispatcher und Agent-Tools | Nicht neu laden. Prüfen, wer gerade viele Anfragen stellt (n8n-Ausführungen). Tritt es wiederholt auf: Dashboard-Fenster schließen und im Issue melden. |
| „Airtable lehnt den Zugriff ab (401/403)“ | Token abgelaufen, widerrufen oder ohne Zugriff auf die Base | Neuen Token anlegen (Schritt 1), `wrangler secret put AIRTABLE_TOKEN` |
| „Abfragegrenze erreicht“ | Eine Tabelle ist größer als die Seitengrenze | Zahlen sind Untergrenzen. Issue anlegen, Abfrage umbauen (README, „Schutz der Airtable-Base“) |
| 503 „Zugangsprüfung ist nicht eingerichtet“ | Ein Secret fehlt oder `TEAM_DOMAIN` hat die falsche Form | Schritt 4 |
| Zahlen passen nicht zu dem, was gewählt wird | Dispatcher-Regeln wurden geändert, `summary.ts` nicht | Issue anlegen, beide angleichen |
| „Seite nicht geladen. Der Server antwortet mit einem Fehler (…)“ | Der Worker hat geantwortet, aber weder die Seite noch eine Airtable-Meldung geliefert. In der Klammer stehen der Status und, falls vorhanden, der Fehlercode (zum Beispiel `404, not_found`: Oberfläche und Worker sind kurz nach einem Deploy nicht auf demselben Stand; `500`: Fehler im Worker) | Seite neu laden. Bleibt es dabei: Workers-Logs ansehen (Eintrag `unhandled`), im Issue melden |
| „Seite nicht vollständig dargestellt“ | Die Daten kamen an, das Zeichnen im Browser ist gescheitert. Kein Netzfehler | Konsole des Browsers öffnen, den Eintrag `renderPage` mit Seite und Fehler ins Issue kopieren (ohne Firmennamen) |
| Navigation fehlt, nur die Übersicht ist da | `pages.js` wurde nicht geladen oder passt nicht zur `index.html` (in der Konsole steht `initPages`). Die Übersicht mit der Karte „Steuerung“ läuft trotzdem | Seite neu laden; bleibt es dabei, Deploy prüfen |

## Deploy-Verlauf

| Datum (Europe/Sarajevo) | `main` | Version | Weg | Inhalt | Freigabe |
| --- | --- | --- | --- | --- | --- |
| 2026-12-10, 17:23 | `9a4c3a7` | `5f24a680-abe9-4344-be87-86327535f91c` | `wrangler deploy` (Adel) | Steuerung mit vier Schaltern (#221) | Kommentar in #221 |
| 2026-12-14, 15:57 | `28e22bf` | `50b857ba-1e61-409a-891a-0a631a0f9090` | Cloudflare-API (Claude, zweite Sitzung, parallel) | wie Zeile darunter; nach 6 Minuten von `96a0e429` abgelöst, gleicher Code-Stand | Denis, Chat, 14:33 Uhr |
| 2026-12-14, 16:03 | `28e22bf` | `96a0e429-1549-4e4f-b7b1-9a4412725451` | Cloudflare-API über den Konnektor (Claude), siehe unten | #222 Seiten, #233 Kosten und Budget, #284 Berufsgruppen, #360 Hormon-Modul, #232 Sicherheitskorrekturen, #364 erst protokollieren, dann ändern | Denis, Chat, 14:33 Uhr („bestätige“) |
| 2026-12-14, 21:05 | `28e22bf` | `52ef4d6b-aa87-443c-8052-3bd13de48e1a` | Cloudflare-Dashboard, Konto `ds@activi.io` | nur Secret `AIRTABLE_WRITE_TOKEN` dazu, Code unverändert (`96a0e429`) | nicht im Repo vermerkt |
| 2026-12-14, 23:40 | `eb0b0b5` | `9e99c31b-7a01-4ab1-9d36-38a9a2908537` | `wrangler deploy` 4.173.1 (Denis, Mac) | #401 Rückmeldung und Sperre der Schalter, #402 Link ins Airtable-Interface, #403 Zahl der offenen Vorschläge, #416 `observability.issues` in `wrangler.jsonc` | Denis, Chat, 22:21 Uhr und 23:17 Uhr |
| 2026-12-15, 14:19 | `c7422c3` | `f66836c5-9f83-4aa1-a7b5-ac4722cd1cfa` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel) | #452 Randfälle der Karte „Steuerung“ (#221): Meldung folgt der Sprache, Knöpfe bis zum Nachladen gesperrt, gemeinsame Pause mit Grund, Sperre ab der Antwort; dazu der Dashboard-Teil von `d247b5b` (#219) | Adel, Chat, 2026-12-15 („Deployaj, imaš dozvolu“) |
| 2026-12-15, 15:31 | `7196384` | `107f0141-cccf-409c-8b36-8e67b9d50136` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel) | #455 offene Punkte der Seiten (#222): Übersicht meldet Fehlerantwort und Zeichenfehler wie die Seiten, Hinweis bei gekürzter Abfrage der wählbaren Kampagnen, geteilter Abruf stempelt den Zwischenspeicher nicht neu, erneute Prüfung von Zwischenspeicher und Pause nach dem Warten, Leerzeichen in der Lead-Suche bleiben |
| 2026-12-15, 16:20 | `d1689e8` | `eced0dce-5329-4529-a5cb-e336c9724d5d` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel) | #458 Rest aus #221: Sperre nach einem Fehler von Airtable zählt auch auf den Seiten und bei den offenen Vorschlägen ab der Antwort |
| 2026-12-16, 14:10 | `40d0dea` | `32bc8980-c99e-4936-a455-a6eab71063ca` | `wrangler deploy` 4.168.0 (Claude, Sitzung Adel, PC von Adel) | #483 Seite „Gespräche“ mit Transkript (PR 484, PR 485), Bindung `TRANSCRIPTS` an den Bucket `stepsales-transkripte` (EU) |
| 2026-12-22, 16:21 | `1e114a0` | `182ccb7f-e3e3-42d2-aee4-f24e9ad6e164` | `wrangler deploy` 4.173.1 (Denis, Mac, eigener Worktree) | #524 „Ausschalten“ immer sichtbar, „Wählbereit“ wie der Dispatcher, Schlüsselsatz von Access gemerkt; #288 Freigeben und Ablehnen (PR 608); drei Assets neu (`index.html`, `app.js`, `i18n.js`); `npm run check` 369 pass / 0 fail. In Cloudflare gelesen am selben Tag: 100 %, zehn Secrets, `workers.dev` und Vorschau aus; ohne Anmeldung Umleitung zu Access. Nicht geprüft: Karten nach der Anmeldung, Freigabe an einem Test-Lead | Denis, Chat, 2026-12-22 (Befehl selbst ausgeführt) |
| 2026-12-19, 03:16 | `324b5dd` | `809aee12-385b-4f74-ac7d-71292fdb8d12` | `wrangler deploy` 4.173.1 (Denis, Mac) | #508 ungültige Sperrtage stoppen, Samstag und Sonntag fest gesperrt; #529 ungültige `call_days` (`call_days_invalid`); hochgeladen nur `i18n.js` neu, übrige Assets unverändert | Denis, Chat, 2026-12-19, 00:45 Uhr |
| 2026-12-17, 21:07 | `3350d97` | `3f8184cb-45ec-4d54-ba30-a2dd5bb685f9` | `wrangler deploy` 4.173.1 (Denis, Mac, eigener Worktree von `origin/main`) | #510 Start-Knopf für den Wählbetrieb (PR 511) | Denis, Chat, 20:57 Uhr („ja“ auf die Frage nach genau diesem Deploy) |
| 2026-12-25, 13:14 | `140282b` | `b6733d6d-c88d-4226-ba16-0b7ca4fa4d62` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel, eigener Worktree von `origin/main`) | #794 Live-Status, Adresse `/api/status` (PR 801); `wrangler.jsonc` und Assets unverändert; `npm run check` 423 pass / 0 fail. In Cloudflare gelesen: 100 %. Ohne Anmeldung leiten `/`, `/api/status` und `/api/summary` zu Cloudflare Access um. Im Worker-Log danach zwei Läufe `{"message":"watch","down":[],"crashes":0}`. Danach Secret `STATUS_CLIENT_ID` gesetzt (dadurch Version `78f954e8-a207-4896-9bfe-f02d5a788807`, gleicher Code). Nicht geprüft: Service-Token auf anderen Adressen gegen das Live-System (nur im Test) | Adel, Chat, 2026-12-25 („bestätige deploy“) |
| 2026-12-25, 11:03 | `cbf32f7` | `3cdf265e-44dc-409b-9158-d9d60dfb18cb` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel, eigener Worktree von `origin/main`) | #245 Karte „Kampagne aus Datei anlegen“ (PR 788), Secrets erst danach gesetzt; #787 Firmensperre des Dispatchers bei „jetzt wählbar“ (PR 789); fünf Assets neu (`index.html`, `app.js`, `i18n.js`, `import.js`, `styles.css`), `wrangler.jsonc` unverändert; `npm run check` 413 pass / 0 fail. In Cloudflare gelesen: 100 %. Ohne Anmeldung leiten `/`, `/api/summary` und `/api/campaign-import` zu Cloudflare Access um. Im Worker-Log 11:05 Uhr `{"message":"watch","down":[],"crashes":0}`. Nicht geprüft: Seite nach der Anmeldung | Adel, Chat, 2026-12-25 („bestätige deploy“) |
| 2026-12-24, 12:07 | `a9d44f0` | `e56d1e79-1ea3-4158-87d6-d9824f17337b` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel, eigener Worktree von `origin/main`) | #313 Kachel „Gesprächsqualität“ auf der Übersicht (PR 730), sonst nichts Neues seit `719ce9e`; drei Assets neu (`index.html`, `app.js`, `i18n.js`), `wrangler.jsonc` unverändert, KV-Speicher übernommen (`inherited`); `npm run check` 392 pass / 0 fail. In Cloudflare gelesen: 100 %. Ohne Anmeldung leiten `/`, `/app.js`, `/api/summary` und `/api/quality` zu Cloudflare Access um. Im Worker-Log 12:15 Uhr `{"message":"watch","down":[],"crashes":0}`. Nicht geprüft: Seite nach der Anmeldung; Kachel mit echten Kennzahlen (die Agents laufen im Web-Test und senden keine) | Adel, Chat, 2026-12-24 („bestätige“) |
| 2026-12-23, 15:10 | `719ce9e` | `b96c7e06-dd17-4bd1-abcc-0915d088e05b` | `wrangler deploy` 4.173.1 (Claude, Sitzung Adel, PC von Adel, eigener Worktree von `origin/main`) | #696 Wächter: Zeitplan `*/5 * * * *`, KV-Speicher `stepsales-dashboard-watch-state` von Wrangler angelegt (`wrangler.jsonc` unverändert), Secrets `TELEGRAM_BOT_TOKEN` und `TELEGRAM_CHAT_ID` vorher gesetzt; dazu alles, was seit `1e114a0` auf `main` kam; zwei Assets neu (`app.js`, `i18n.js`); `npm run check` 384 pass / 0 fail. Im Worker-Log gelesen: 15:20 Uhr `{"message":"watch","down":[],"crashes":0}`. Probe: „StepSales – Alert“ gegen 15:47 Uhr aus, 15:50 Uhr `down: ["Alarm-Workflow"]`, 15:55 Uhr 🔴 gesendet (kein `watch_telegram` im Log), 15:56 Uhr wieder ein (gleiche Version `b7a749e2`), 16:00 Uhr ✅ gesendet, `down: []`. Nicht geprüft: Seite nach der Anmeldung; Nachricht in der Telegram-Gruppe nicht selbst gesehen (Telegram antwortete mit 200) | Adel, Chat, 2026-12-23 („bestätige“ für Deploy und Probe) |

Deploy vom 2026-12-17 (21:07 Uhr, Freigabe Denis im Chat), Ablauf und Prüfung:

- Vorher in `dashboard/` auf `3350d97`: `npm ci --ignore-scripts && npm run check` grün (269 von 269 Tests), Ausgabe von Denis in den Chat kopiert.
- `npx wrangler deploy`: zwei Dateien neu (`app.js`, `i18n.js`), sieben Variablen, `ASSETS` und `TRANSCRIPTS` wie vorher. Version `3f8184cb…`, eigene Domain `vc.activi.io`.
- Ohne Anmeldung (21:07 Uhr): `/`, `/app.js`, `/api/summary`, `/api/control` (GET und POST) leiten zur Access-Anmeldung um (302), keine Daten.
- **Nicht geprüft:** die Karte „Steuerung“ nach der Anmeldung; der Knopf „Einschalten“ wurde nicht betätigt, `Config.dial_enabled` bleibt `false`.
- Rücknahme: `npx wrangler rollback` auf die vorige Version oder im Cloudflare-Dashboard unter Deployments.

Deploy vom 2026-12-14, Ablauf und Prüfung:

- Vorher in `dashboard/` auf `28e22bf`: `npm ci --ignore-scripts && npm run check` grün (190 von 190 Tests). `dashboard/` ist bis `main` `bf3f475` unverändert (`git diff --stat 28e22bf bf3f475 -- dashboard/` leer).
- Ohne Cloudflare-Token in der Sitzung lief der Deploy nicht über `wrangler deploy`, sondern über die Cloudflare-API (Konnektor), mit denselben Daten: Bundle aus `npx wrangler deploy --dry-run --outdir` (`index.js`, SHA-256 `e4feda8b…0a80ea`), Assets aus `public/` mit dem Manifest-Hash von Wrangler (5 von 6 Dateien neu, `boot.js` unverändert), jede Datei vor dem Hochladen per SHA-256 gegen den Stand im Repo geprüft. Metadaten wie `wrangler.jsonc`: `compatibility_date` 2026-11-20, `nodejs_compat`, sieben Variablen, `ASSETS` mit `run_worker_first`, Observability wie vorher, Secrets behalten (`keep_bindings: secret_text`).
- Danach in Cloudflare gelesen: Deployment `e5174fec-7770-4dbc-9329-52761f1289be`, Version `96a0e429…` zu 100 %; Bindings gleich wie bei `5f24a680` (9 Secrets, 7 Variablen, `ASSETS`); eigene Domain `vc.activi.io` unverändert.
- Ohne Anmeldung (16:06 Uhr): `/`, `/app.js`, `/api/summary`, `/api/control` (GET und POST) leiten zur Access-Anmeldung um, keine Daten.
- **Nicht geprüft:** die Seiten nach der Anmeldung (Chrome-Erweiterung und eingebauter Browser waren nicht erreichbar; Anmeldung nur per Einmal-Code an Denis oder Adel). Kontrolle wie unter „Kontrolle danach“ und „Seiten je Bereich“ steht aus.
- Rücknahme: `npx wrangler rollback 5f24a680-abe9-4344-be87-86327535f91c` oder im Cloudflare-Dashboard unter Deployments.

Deploy vom 2026-12-15, Ablauf und Prüfung:

- Vorher in `dashboard/` auf `c7422c3`: `npm ci --ignore-scripts && npm run check` grün (225 von 225 Tests). In Cloudflare gelesen: live war `9e99c31b`, zehn Secrets, darunter `AIRTABLE_WRITE_TOKEN`.
- `npx wrangler deploy`: zwei Dateien neu (`app.js`, `i18n.js`), sieben Variablen und `ASSETS` wie vorher. Danach gelesen: Version `f66836c5…` zu 100 %, weiter zehn Secrets, eigene Domain `vc.activi.io`.
- Ohne Anmeldung (14:20 Uhr): `/`, `/app.js`, `/api/summary`, `/api/control/options` und `POST /api/control` leiten zur Access-Anmeldung um (302), keine Daten.
- **Nicht geprüft:** die Seiten und die Karte „Steuerung“ nach der Anmeldung; kein Schalter betätigt.
- Rücknahme: `npx wrangler rollback 9e99c31b-7a01-4ab1-9d36-38a9a2908537` oder im Cloudflare-Dashboard unter Deployments.

Zweiter Deploy vom 2026-12-15 (15:31 Uhr, Freigabe Adel im Chat), Ablauf und Prüfung:

- Vorher in `dashboard/` auf `7196384`: `npm ci --ignore-scripts && npm run check` grün (236 von 236 Tests). In Cloudflare gelesen: live war `f66836c5`, zehn Secrets.
- `npx wrangler deploy`: zwei Dateien neu (`app.js`, `pages.js`), sieben Variablen und `ASSETS` wie vorher. Danach gelesen: Version `107f0141…` zu 100 %, weiter zehn Secrets, eigene Domain `vc.activi.io`.
- Ohne Anmeldung (15:32 Uhr): `/`, `/app.js`, `/pages.js`, `/api/summary`, `/api/leads`, `/api/control/options` und `POST /api/control` leiten zur Access-Anmeldung um (302), keine Daten.
- **Nicht geprüft:** die Seiten und die Übersicht nach der Anmeldung; kein Schalter betätigt.
- Rücknahme: `npx wrangler rollback f66836c5-9f83-4aa1-a7b5-ac4722cd1cfa` oder im Cloudflare-Dashboard unter Deployments.

Dritter Deploy vom 2026-12-15 (16:20 Uhr, Freigabe Adel im Chat), Ablauf und Prüfung:

- Vorher in `dashboard/` auf `d1689e8`: `npm ci --ignore-scripts && npm run check` grün (238 von 238 Tests). In Cloudflare gelesen: live war `107f0141`, zehn Secrets.
- `npx wrangler deploy`: keine Datei unter `public/` neu (nur der Worker), Variablen und `ASSETS` wie vorher. Danach gelesen: Version `eced0dce…` zu 100 %, weiter zehn Secrets, eigene Domain `vc.activi.io`.
- Ohne Anmeldung (16:21 Uhr): `/`, `/app.js`, `/pages.js`, `/api/summary`, `/api/scraping`, `/api/jobgroups/open`, `/api/control/options` und `POST /api/control` leiten zur Access-Anmeldung um (302), keine Daten.
- **Nicht geprüft:** die Seiten und die Übersicht nach der Anmeldung; kein Schalter betätigt.
- Rücknahme: `npx wrangler rollback 107f0141-cccf-409c-8b36-8e67b9d50136` oder im Cloudflare-Dashboard unter Deployments.

## Rollback

```
npx wrangler rollback            # vorherige Version wieder aktiv
```

Geschrieben wird nur über die Karte „Steuerung“ und nur mit `AIRTABLE_WRITE_TOKEN` (Stufe 3). Ein Ausfall oder Rollback des Dashboards ändert an Anrufen, n8n und Airtable nichts; was über die Schalter schon geschrieben ist, bleibt in Airtable stehen und steht im Fehler-Log. Rollback auf eine Version vor #221 entfernt die Schalter. Ganz abschalten: Worker im Cloudflare-Dashboard deaktivieren und beide Airtable-Tokens widerrufen (Lese-Token und `AIRTABLE_WRITE_TOKEN`).

## Eskalation

Verdacht, dass jemand Unbefugtes Zugriff hatte: Airtable-Token sofort widerrufen, Access-Sitzungen widerrufen, im Issue vermerken (`SECURITY.md`).
