---
name: "stepsales-theirstack-betrieb"
description: "Prüft und entstört die laufende TheirStack-Anbindung von StepSales – Webhook-Zustellungen, fehlgeschlagene oder fehlende Ereignisse, Credits und Tageslimit, Abgleich mit n8n und Airtable, Nachsenden, Pausieren und Wiederanlauf. Immer verwenden bei Fragen wie „kommen die TheirStack-Leads an“, „warum kommt nichts“, „Webhook schlägt fehl“, „Credits sind weg“, „doppelte Anzeigen“, „Webhook pausieren oder abschalten“ oder für den regelmäßigen Kontrollblick auf TheirStack, auch wenn nur „Lead-Import prüfen“ gesagt wird. Nicht für neue Suchen (stepsales-theirstack-suche) und nicht für den Bau oder Umbau des Workflows (stepsales-theirstack-n8n)."
---

# StepSales: TheirStack-Anbindung prüfen und entstören

Die Anbindung hat drei Stellen, an denen etwas hängen kann: TheirStack (findet und berechnet), n8n (nimmt an und importiert), Airtable (speichert). Eine Störung zeigt sich meist an einer anderen Stelle als ihre Ursache. Deshalb immer alle drei lesen, bevor etwas geändert wird.

## Grundsatz

- **Erst lesen, dann vorschlagen, dann auf „bestätige“ warten.** Lesen kostet bei den Verwaltungs-Werkzeugen nichts. Jede Änderung (Webhook ändern, pausieren, Limit, Nachsenden, Workflow, Airtable) braucht die Freigabe von Denis im Chat (`AGENTS.md` §4).
- **Nichts aus Notizen berichten.** Jede Zahl mit Uhrzeit (Europe/Sarajevo) und Quelle. Was entschieden ist (Fundorte je Kampagne, Größenregel, Umgang mit `hiring_team`), steht im Projekt-Dokument „StepSales – Entscheidungen von Denis“.
- **Keine Firmennamen, Personen, Nummern** im Bericht, in Issues oder Projekt-Dokumenten.
- **Doku vor Gedächtnis.** Verhalten von TheirStack über `search_docs` und `get_page` nachlesen; maßgeblich sind die Seiten unter `https://theirstack.com/en/docs/webhooks`.

## Kontrollblick (nur lesend)

| Stelle | Werkzeug | Worauf achten |
| --- | --- | --- |
| Guthaben | TheirStack `get_credit_balance`, `get_daily_credit_usage` | Rest, Ablaufdatum, Verbrauch je Tag gegen das Tageslimit |
| Webhooks | `list_webhooks`, `get_webhook` | aktiv, `max_events_per_day` gesetzt, Adresse, Suche, Secret vorhanden |
| Ereignisse | `count_webhook_events_per_day`, `list_webhook_events` (auch nur fehlgeschlagene) | Menge je Tag, Antwortcode und Antworttext von n8n |
| Suche | `get_saved_search`, `count_jobs` (kostet 1 Credit) | trifft die Suche überhaupt Neues; LinkedIn ausgeschlossen |
| n8n | `search_workflows`, `search_workflow_executions`, `get_workflow_execution` | Empfänger veröffentlicht, Läufe, Fehler, Dauer bis zur Antwort |
| Airtable (`appLXW1HK6fe213yO`) | `Quell-Läufe`, `Stellenanzeigen`, `Fehler-Log` | letzter Lauf, gelesen gegen gültig, Fehlerzeilen der Quelle n8n |

Abgleich: Ereignisse von TheirStack an einem Tag ≈ Zeilen im Puffer ≈ „Anzeigen gelesen“ im Quell-Lauf. Die Lücke zwischen „gelesen“ und „gültig“ ist gewollt (Sprache, Ausschlüsse); eine Lücke zwischen TheirStack und Puffer ist eine Störung.

## Symptom → Ursache → Maßnahme

| Symptom | Wahrscheinliche Ursache | Maßnahme |
| --- | --- | --- |
| Es kommt nichts an | Webhook inaktiv oder archiviert; Guthaben leer; Tageslimit erreicht; Suche trifft nichts Neues; die Fundorte der Kampagne sind zu eng gewählt (von StepStone und stellenanzeigen.de kommt über TheirStack wenig); „einmal je Firma“ hat schon gefeuert; nächster Suchlauf steht noch aus (je nach Menge alle 10 Minuten, stündlich oder alle 3 Stunden) | in dieser Reihenfolge prüfen, dann `test_webhook` |
| `Request timed out` | n8n antwortet nicht in 5 Sekunden | Antwort im Empfänger direkt nach dem Speichern senden; langsame Schritte in den Sammel-Import |
| `401` oder `403` | Webhook-Node verlangt einen Auth-Header, oder die Signatur stimmt nicht | Node ohne Auth, Signatur über den rohen Body; Secret in TheirStack und in der n8n-Credential vergleichen, ohne es auszugeben |
| `404`, `405` | falscher Pfad, Workflow nicht veröffentlicht, Test-Adresse statt Produktions-Adresse | Adresse aus dem veröffentlichten Workflow |
| `301` bis `308` | Weiterleitung | TheirStack folgt keiner Weiterleitung; die Endadresse eintragen |
| `413` | Zustellung zu groß für n8n oder den Proxy davor | Grenze erhöhen oder Payload-Fassung prüfen |
| `5xx` | Fehler im Workflow | Ausführung in n8n lesen |
| Dieselbe Anzeige zweimal | Wiederholung mit derselben Ereignis-`id`, oder zwei Webhooks mit überlappenden Suchen | Dubletten-Schlüssel prüfen (`id` im Puffer, `Anzeigen-Key` in Airtable); überlappende Suche entfernen, sie wird doppelt berechnet |
| `job.closed` für unbekannte Anzeige | Reihenfolge ist nicht garantiert | kein Fehler; geschlossen ist der Endzustand |
| Credits fallen schneller als erwartet | kein Tageslimit; Webhook und API ziehen dieselbe Suche; Webhook nach Pause wieder eingeschaltet; „alle Zeit“ statt „ab jetzt“ | `get_daily_credit_usage`, `list_credit_usage_sources`, dann Limit setzen |
| Mail „Webhook is failing“ | die letzten drei Zustellungen bekamen 4xx oder 5xx | Zeitüberschreitungen lösen diese Mail nicht aus; trotzdem die fehlgeschlagenen Ereignisse lesen |

## Was Geld kostet, ohne dass man es sieht

- TheirStack berechnet beim Finden, nicht beim Zustellen. Ein Webhook, dessen Endpunkt ablehnt, wird **nicht** pausiert und zieht weiter Credits.
- Treffer über dem Tageslimit werden verworfen: nicht gesendet, nicht berechnet, nicht nachgeliefert. Das Limit erhöhen holt sie nicht zurück.
- Pausieren spart nichts: Beim Wiedereinschalten wird der ganze Rückstand berechnet. Nur `skip_events_while_inactive: true` verhindert das, dann fehlen diese Treffer aber endgültig.
- `job.closed` kostet einen Credit je geschlossener Anzeige, an dem Tag, an dem sie schließt, zusätzlich zum Tageslimit.
- Ist das Guthaben leer, steht die Beobachtung still. Ob dabei Treffer verloren gehen, hängt vom Altersfenster der Suche ab.
- Nachsenden kostet nichts.
- Eine Anzeige, die das Team über die App, einen Export oder aus Claude gelesen hat, bleibt dort 90 Tage frei. Die Schnittstelle und Webhooks berechnen dagegen jede Lieferung, auch für schon gelesene Anzeigen.

## Eingriffe (jeweils nur nach „bestätige“)

- **Sofort stoppen** (Endpunkt kaputt, Credits laufen): `update_webhook_status` auf inaktiv. Vorher sagen, was das Wiedereinschalten kostet, und Denis zwischen „Rückstand nachholen“ und „ab jetzt weiter“ wählen lassen.
- **Limit ändern**: `update_webhook` mit `max_events_per_day`. Niedriger als heute schon angenommen stoppt den Webhook bis Mitternacht UTC.
- **Nachsenden**: TheirStack wiederholt fehlgeschlagene Ereignisse 2 Tage lang stündlich. Danach `retry_webhook_events`, höchstens 100 IDs je Aufruf und nur von einem Webhook. Erst alle IDs der fehlgeschlagenen Ereignisse sammeln, dann senden, sonst rutschen beim Blättern welche durch.
- **Wiederanlauf nach längerem Ausfall**: Endpunkt reparieren → `test_webhook` → fehlgeschlagene IDs sammeln → in Gruppen nachsenden → Abgleich mit Airtable.
- **Abschalten für immer**: `archive_webhook`. Die Ereignis-Historie bleibt.

## Bericht

```
Stand: Datum, Uhrzeit (Europe/Sarajevo)
Guthaben: Rest / Monatsmenge, Verbrauch heute und in den letzten 7 Tagen
Webhooks: je Webhook aktiv?, Limit, Ereignisse heute, fehlgeschlagen
n8n: Empfänger veröffentlicht?, letzte Läufe, Fehler
Airtable: letzter Quell-Lauf, gelesen / gültig, neue Fehler-Log-Zeilen
Befund: bestätigter Fehler | wahrscheinliches Problem | mögliches Risiko
Vorschlag mit Kosten und dem Wort, das Denis sagen muss
Nicht geprüft
```