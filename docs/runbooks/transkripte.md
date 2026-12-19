# Runbook: Transkripte ablegen (R2) und lesen

Bezug: #483, [ADR-0035](../adr/0035-transkript-ablage-in-r2.md), [Vertrag](../contracts/transkript-ablage.md).

**Stand 2026-12-16, 14:15 Uhr (Europe/Sarajevo):** Der Bucket besteht (Schritt 1). In n8n gibt es die Credential `StepSales R2 Transkripte` (Schritt 3) und den Workflow, **inaktiv** und nie ausgeführt (Schritt 4). Der R2-Token besteht und die Schlüssel stehen in der Credential (Schritt 2, Adel). **Probe gegen 14:05 Uhr bestanden:** ein manueller Lauf des Workflows mit einem Satz „TEST“ zu einem vorhandenen Test-Anruf hat die Datei nach R2 geschrieben; mit Wrangler zurückgelesen (Inhalt nach Vertrag, `test: true`) und wieder gelöscht, der Bucket ist leer. n8n hat zu dem Lauf nichts gespeichert. Damit ist belegt, dass der S3-Node von n8n mit R2 schreibt. Das Dashboard mit der Seite „Gespräche“ ist deployt (Schritt 5). Offen: Workflow veröffentlichen, Adresse am Agent setzen und deployen (beides von Adel auf später gelegt). Es wird nichts abgelegt.

**Abgrenzung (#505):** Dieses Runbook betrifft nur die eigene Ablage in R2. Die Aufzeichnung bei LiveKit (Ton, Transkript, Traces, Logs) steuert `STEPSALES_RECORD` am Agent, siehe [ADR-0037](../adr/0037-aufzeichnung-von-gespraechen.md).

## Auslöser

- Transkripte sollen zum ersten Mal abgelegt werden (Schritte 1 bis 6, in dieser Reihenfolge).
- Im Reiter „Gespräche“ fehlt ein Transkript (Abschnitt „Störungen“).
- Ablegen sofort stoppen (Abschnitt „Abschalten“).

## Weg der Daten

```
Agent (Gesprächsende, nach dem Auflegen)
  → n8n „StepSales – Transkript ablegen“ (POST /webhook/stepsales-transkript, Header X-StepSales-Secret)
  → Airtable: Anrufe über Call-ID suchen, Testdaten lesen
  → R2 stepsales-transkripte/transkripte/v1/<Call-ID>.json
Dashboard vc.activi.io, Reiter „Gespräche“ → liest über die Bindung TRANSCRIPTS
```

## Drei Schalter, alle zu

| Schalter | Wo | Voreinstellung |
| --- | --- | --- |
| Adresse des Webhooks | Agent, `N8N_TRANSCRIPT_WEBHOOK_URL` | leer = der Agent schickt nichts |
| Nur Testgespräche (Agent) | Agent, `STEPSALES_TRANSCRIPT_TEST_ONLY` | `true`; nur genau `false` hebt es auf |
| Nur Testgespräche (n8n) | Code-Node „Build file“, `ONLY_TEST = true` | maßgeblich ist `Anrufe.Testdaten`, nicht die Angabe des Agents |

Echte Gespräche werden erst abgelegt, wenn Denis Frist, Leserkreis und den Hinweis im Gespräch entschieden hat (#4). Dann beide „Nur Testgespräche“-Schalter mit eigenem PR und eigener Freigabe ändern.

## Einrichten

Jeder Schritt braucht die Freigabe nach AGENTS.md §4 (Deploy, Workflow aktivieren). Geheimnisse trägt eine Person ein, nie Claude.

1. **Bucket anlegen** (Cloudflare-Konto des Owners): `npx wrangler r2 bucket create stepsales-transkripte --jurisdiction eu`. Privat lassen: `r2.dev` aus, keine eigene Domain.
   **Erledigt am 2026-12-16** (Freigabe Adel im Chat; von Claude mit Wrangler angelegt, im selben Konto wie der Worker `stepsales-dashboard`). Danach gelesen: Standort `EEUR`, 0 Objekte, Zugriff über `r2.dev` aus, keine eigene Domain, als Lifecycle nur die Standardregel von Cloudflare (unfertige Multipart-Uploads nach 7 Tagen abbrechen). Wrangler bietet beim Anlegen an, die Bindung in `wrangler.jsonc` einzutragen: ablehnen, sie steht schon dort.
2. **R2-Token für n8n** (Cloudflare → R2 → API-Tokens): „Object Read & Write“, **nur** auf den Bucket `stepsales-transkripte`. Access Key ID und Secret nur in n8n eintragen.
3. **Credential in n8n** (Typ „S3“), Name genau `StepSales R2 Transkripte`: Endpoint `https://<Konto-ID>.eu.r2.cloudflarestorage.com`, Region `auto`, „Force Path Style“ an.
   **Angelegt am 2026-12-16** (Freigabe Adel im Chat; von Claude im Browser), mit Endpoint, Region und „Force Path Style“, **ohne Access Key ID und Secret**. Die zwei Schlüssel hat Adel am selben Tag eingetragen.
4. **Workflow nach n8n übernehmen** aus `n8n/workflows/src/transkript-ablegen.ts` ([n8n-Abgleich](n8n-abgleich.md)). In den Einstellungen des Workflows: erfolgreiche **und** fehlgeschlagene Ausführungen **nicht speichern**, sonst steht der Wortlaut zusätzlich in n8n. Dann veröffentlichen.
   **Angelegt am 2026-12-16** (Freigabe Adel im Chat; von Claude über n8n-MCP `create_workflow_from_code`, Stand `main` `40d0dea`): `7Nx2SoG7xwrSDfip`, **inaktiv**, nie ausgeführt. Danach gelesen: 12 Nodes; Credentials „StepSales Tools Secret“, „StepSales Airtable“, „StepSales R2 Transkripte“; Ausführungen werden nicht gespeichert (erfolgreich, fehlgeschlagen, manuell); Zeitzone Europe/Berlin. Beim Anlegen weist n8n dem Airtable-Node von selbst eine fremde Airtable-Credential zu: nach dem Anlegen prüfen und auf „StepSales Airtable“ stellen (hier geschehen). **Veröffentlichen steht aus** und braucht ein eigenes „bestätige“.
5. **Dashboard deployen** ([dashboard.md](dashboard.md)); der Bucket aus Schritt 1 muss bestehen.
   **Erledigt am 2026-12-16, 14:10 Uhr** (Freigabe Adel im Chat): Version `32bc8980`, von `main` `40d0dea`. Ohne Anmeldung leitet jede Adresse zu Access weiter (auch `/api/calls` und `/api/transcript`). Nach der Anmeldung: Seite „Gespräche“ zeigt die sechs Test-Anrufe, „Lesen“ meldet „kein Transkript in der Ablage“. Ein echtes Transkript war noch nicht zu sehen. In der ersten Minute nach dem Deploy kam einmal 404 auf `/api/calls` (alte Version noch im Umlauf), danach durchgehend 200.
6. **Agent:** `N8N_TRANSCRIPT_WEBHOOK_URL=https://n8n.activi.io/webhook/stepsales-transkript` als Secret setzen und den Agent deployen ([deploy.md](deploy.md)).

## Kontrolle danach

- Aufruf ohne Secret gegen den Webhook: `403`.
- Ein Testgespräch führen (Testdaten-Lead oder Testnummer). Im Log des Agents steht `transcript stored`.
- Reiter „Gespräche“: „Lesen“ beim Testgespräch zeigt die Wortmeldungen.
- In n8n steht für den Lauf **keine** gespeicherte Ausführung.
- Gegen R2 geprüft am 2026-12-16: Der S3-Node von n8n schreibt mit Endpoint `https://<Konto-ID>.eu.r2.cloudflarestorage.com`, Region `auto` und „Force Path Style“ ohne weitere Einstellung. Scheitert das Schreiben später, zuerst diese drei Werte und den Token (nur dieser Bucket, „Object Read & Write“) prüfen.

## Störungen

| Anzeige | Ursache | Was tun |
| --- | --- | --- |
| Dashboard: „kein Transkript in der Ablage“ | Agent hat nichts geschickt (Adresse leer, kein Testgespräch, Gespräch ohne Wortmeldung) oder n8n hat abgelehnt | Log des Agents: `transcript rejected` (mit Code), `transcript not stored` |
| Agent-Log: `transcript rejected`, Code `not_test` | `Anrufe.Testdaten` ist nicht gesetzt | gewollt, solange nur Testgespräche abgelegt werden |
| Code `call_unknown` | Zur Call-ID gibt es keinen Anruf in Airtable | prüfen, ob Dispatcher bzw. Inbound den Anruf angelegt hat |
| Code `too_large` | Datei über 1 MB | sollte nicht vorkommen: Der Agent kürzt vorher auf 900.000 Bytes (Log `transcript shortened`) |
| Inbound-Testgespräch fehlt | Anrufnummer steht nicht in `STEPSALES_INBOUND_TEST_NUMBERS` | nur eingetragene Testnummern gelten beim Inbound als Testgespräch |
| Abgelehnt mit `not_test`, obwohl Testgespräch | Call-ID steht mehrfach in `Anrufe`, eine Zeile ohne `Testdaten` | doppelte Zeile in Airtable klären |
| Agent-Log: `webhook unavailable` | Workflow nicht veröffentlicht, Secret falsch, R2 oder Airtable antwortet nicht (`500`) | Workflow und Credential prüfen |
| Dashboard: „nicht lesbar“ | Datei entspricht nicht dem Vertrag | Datei im Bucket ansehen (nur Owner), Workflow-Stand mit dem Repo vergleichen |

Ein Fehler beim Ablegen ändert nie das Ergebnis des Anrufs und hält das Auflegen nicht auf: Der Agent schickt erst nach dem Auflegen, einmal, mit höchstens 6 Sekunden Wartezeit.

## Abschalten

Schnellster Weg: den Workflow in n8n zurückziehen (unpublish). Der Agent meldet dann `webhook unavailable` und macht sonst nichts anders. Dauerhaft: `N8N_TRANSCRIPT_WEBHOOK_URL` am Agent leeren und deployen.

## Löschen

- Einzelnes Gespräch (Löschersuchen): Datei `transkripte/v1/<Call-ID>.json` im Bucket löschen (Owner). Die Call-ID steht in `Anrufe.Call-ID`.
- Nach Frist: Lifecycle-Regel am Bucket. Noch nicht eingerichtet; die Frist ist offen (#4).
- Die Löschfrist-Automatik (`loeschfrist.ts`) kennt die Ablage noch nicht.

## Eskalation

Fachliche Fragen (Frist, wer lesen darf, Hinweis im Gespräch): Denis. Technik: Adel.
