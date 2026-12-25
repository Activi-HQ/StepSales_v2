# ADR-0020: Dispatcher füllt sofort nach, Leitungszahl mit Obergrenze

- **Status:** Vorgeschlagen (Claude). Das Ziel ist vom Owner entschieden (Entscheidungen 19 und 20 in `docs/PLAN.md`, Baufreigabe im Chat am 2026-12-01, 23:25 CET). Die Technik unten, die Standardwerte und die Zahl 20 sind Vorschlag und gelten mit dem Merge des PR zu #59 als angenommen.
- **Datum:** 2026-12-01, 23:52 CET
- **Issue:** #59
- **Geltung:** Quelltext im Repo. In n8n läuft bis zu einer eigenen Freigabe („bestätige“) der alte Stand; alle Workflows sind inaktiv.

## Kontext

- Der Dispatcher läuft alle 2 Minuten. Endet ein Anruf, gibt `log_call_outcome` die Reservierung sofort frei, die Leitung bleibt aber bis zum nächsten Takt leer: im Mittel eine Minute, höchstens zwei.
- `Config.max_parallel_calls` hat keine Obergrenze. Ein Tippfehler (30 statt 3) würde sofort gelten.
- Bisher lief immer nur ein Dispatcher zur selben Zeit. Kommt ein zweiter Auslöser dazu, können zwei Läufe gleichzeitig denselben Lead oder dieselbe freie Leitung sehen. Die bisherige Kontrolle (reservieren, zurücklesen, Werte vergleichen) erkennt das nicht: Beide Läufe schreiben fast dieselben Werte und finden sie beim Zurücklesen wieder.
- Airtable bietet kein „schreibe nur, wenn unverändert“.

## Entscheidung

### 1. Sofort-Lauf

- „StepSales – Agent-Tools“ startet nach einem **gespeicherten** Anrufergebnis den Dispatcher (Node „Outcome: refill lines“, Execute Workflow). Der Aufruf wartet nicht auf den Dispatcher; ein Fehler dabei ändert die Antwort an den Agent nicht.
- Der Dispatcher hat dafür einen zweiten Auslöser „On call ended“. Die übergebenen Daten nutzt er nicht; er liest alles neu und durchläuft dieselben Prüfungen wie im Takt (Kill-Switch, Anrufzeiten, Sperrtage, Testbetrieb).
- Der 2-Minuten-Takt bleibt unverändert als Sicherheitsnetz, zum Beispiel wenn ein Agent abstürzt und kein Ergebnis meldet.

### 2. Obergrenze der Leitungen

`wirksame Leitungen = min(max_parallel_calls, max_parallel_hard_limit)`

| Schlüssel | Standard | Bedeutung |
| --- | --- | --- |
| `max_parallel_calls` | 1 | Wunsch, wie bisher |
| `max_parallel_hard_limit` | 3 | Deckel. Fehlt der Schlüssel, gilt 3 (Test: 1 bis 3 Leitungen) |

Über 20 geht es auch mit beiden Schlüsseln nicht; das steht im Code. Unlesbare Werte fallen auf den Standard zurück, nie auf „unbegrenzt“. Das Dashboard rechnet gleich (`dashboard/src/summary.ts`, `lineLimits`) und zeigt an, wenn der Wunsch über dem Deckel liegt.

### 3. Reservierung, die gleichzeitige Läufe aushält

Jeder Lauf schreibt beim Reservieren eine eigene Kennung in das neue Feld `Leads.Reservierung` (die Call-ID des geplanten Anrufs). Danach:

1. **Warten** (Node „Settle“): 8 Sekunden bei bis zu 2 Leitungen, 10 bei 3, allgemein `max(8, 4 + 2 × Leitungen)`. Die Wartezeit hängt nur an der Leitungszahl, damit alle gleichzeitigen Läufe dieselbe verwenden.
2. **Kill-Switch und alle laufenden Reservierungen neu lesen** (Nodes „Re-check kill switch“ und „Read reservations“), nicht nur die eigenen.
3. **Bestätigen** (Node „Confirm reservation“). Steht `dial_enabled` nicht mehr auf `true`, wird nichts gewählt. Sonst wird ein Lead nur gewählt, wenn
   - er noch die Kennung dieses Laufs trägt (zwei Läufe, derselbe Lead: wer zuletzt schrieb, wählt; der andere findet eine fremde Kennung und lässt los), und
   - er in der Liste aller Reservierungen, älteste zuerst, innerhalb der Leitungszahl liegt (zwei Läufe, verschiedene Leads, eine freie Leitung: beide Läufe sehen dieselbe Liste und kommen zum selben Ergebnis; laufende Anrufe behalten ihre Leitung).

**Zeitbudget.** Das Verfahren trägt nur, wenn jeder Lauf vom ersten Lesen bis zum letzten Schreiben kürzer war als die Wartezeit. Deshalb:

- Hat ein Lauf vor dem Reservieren schon mehr als die halbe Wartezeit gebraucht, reserviert er nichts. Kosten: keine; der nächste Lauf versucht es neu.
- Ist ein Lauf beim Bestätigen länger als die doppelte Wartezeit unterwegs, wählt er nicht. Kosten: Die Reservierung bleibt bis zu ihrem Ablauf stehen (Gesprächsgrenze + 10 Minuten), der Versuch ist gezählt.

Beide Abbrüche enden ohne Fehler, lösen also keinen Fehler-Stopp aus.

**Nachtrag 2026-12-18 (#519, Befund M5 der Tiefenprüfung vom 2026-12-17):** Gemessen wird ab dem Ende der Auswahl (`selected_at`, gesetzt in „Select calls“), nicht mehr ab dem Gate (`started_at`). Zwischen Gate und Auswahl liegen acht bis neun Lese-Aufrufe an Airtable; ab dem Gate gemessen hätte schon das Lesen die halbe Wartezeit (4 s) aufbrauchen können, und der Lauf hätte nie reserviert. Das Verfahren bleibt gleich: Die Lese-Aufrufe vor der Auswahl schreiben nichts, entscheidend ist der Abstand zwischen dem frischen Lesen in „Verify and reserve“ und dem Bestätigen. Die tatsächliche Laufzeit wird im ersten Testlauf gemessen.

## Konsequenzen

- Eine freie Leitung wird nach dem Anrufende in etwa 10 statt in bis zu 120 Sekunden neu belegt (Wartezeit plus Airtable-Aufrufe; nicht gemessen).
- Auch der Takt-Lauf wartet jetzt 8 bis 10 Sekunden vor dem Wählen. Damit ein Stopp in dieser Zeit trotzdem wirkt, liest der Lauf `dial_enabled` nach dem Warten noch einmal. Zwischen Stopp und letztem möglichen Anruf liegen damit weiter nur wenige Sekunden.
- Airtable-Aufrufe: je Lauf, der reserviert hat, zwei Abrufe (Kill-Switch, alle Reservierungen) statt bisher einem je Lead. Bei einem Lead ist das einer mehr, ab drei Leads weniger.
- „Read reservations“ liest nur die Felder, die für Bestätigung und Dispatch nötig sind.
- **Neues Airtable-Feld `Leads.Reservierung`** (einzeiliger Text). Es muss angelegt sein, bevor der neue Dispatcher in n8n läuft; sonst scheitert das Reservieren am unbekannten Feld (Fehler-Stopp, kein Anruf).
- Der harte Stopp „Dispatcher in n8n deaktivieren“ muss neu geprüft werden (siehe „Vor der Aktivierung zu prüfen“).
- Verliert ein Lauf wegen der Leitungszahl (zweiter Punkt in Schritt 3), bleibt seine Reservierung bis zum Ablauf stehen und belegt so lange eine Leitung. Das passiert nur, wenn zwei Läufe innerhalb von etwa einer Sekunde starten und ein Schreibzugriff genau zwischen zwei Leseabrufe des anderen fällt. Eine Freigabe solcher Reservierungen ist möglich, aber nicht gebaut (Folgearbeit, falls es im Betrieb auffällt).
- Timeout des Dispatchers in n8n: 90 Sekunden. Bis 10 Leitungen reicht das rechnerisch (Wartezeit 24 Sekunden). Vor mehr als 10 Leitungen messen und den Timeout anheben.

## Annahmen (nicht gemessen)

| Annahme | Woran sie hängt | Prüfung |
| --- | --- | --- |
| Ein Airtable-Aufruf aus n8n dauert unter einer Sekunde | Zeitbudget; sonst brechen Läufe ohne Anruf ab | Laufzeiten der Airtable-Nodes in den ersten Testläufen ablesen. In n8n gibt es bisher keine Ausführung der Workflows (geprüft 2026-12-01). |
| Airtable liefert nach einem Schreibzugriff sofort den neuen Stand, auch bei Abfragen mit Formel | Bestätigung | Test mit zwei gleichzeitig gestarteten Läufen im Testbetrieb |
| Gleichzeitige Läufe lesen dieselbe Leitungszahl | gleiche Wartezeit | `max_parallel_calls` und `max_parallel_hard_limit` nur ändern, wenn nicht gewählt wird |

## Vor der Aktivierung zu prüfen (in n8n, mit Testdaten)

1. **Error-Workflow im Sofort-Lauf:** Löst ein Fehler im Dispatcher den Fehler-Stopp auch dann aus, wenn der Dispatcher als nicht abgewarteter Sub-Workflow lief? Die n8n-Doku sagt dazu nichts; Aussagen im Forum widersprechen sich.
2. **Unveröffentlichter Dispatcher:** Startet „Outcome: refill lines“ den Dispatcher auch, wenn er nicht veröffentlicht ist? Wenn ja, stoppt „Dispatcher deaktivieren“ allein das Wählen nicht mehr; maßgeblich bleibt `Config.dial_enabled`. Das Kill-Switch-Runbook nennt den Fall.
3. **Aufrufrecht:** Einstellung „This workflow can be called by“ am Dispatcher muss Agent-Tools zulassen.
4. **Zwei gleichzeitige Läufe** mit einem wählbaren Test-Lead und einer Leitung: genau ein Anruf, ein Eintrag in `Anrufe`.

Stand 2026-12-02 (#110, Einzelheiten in [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), Abschnitt „Prüfungen vor der Aktivierung, Teil 1“): Punkt 3 ist erfüllt. Punkt 2 ist nur für den manuellen Lauf beantwortet (dort startet der unveröffentlichte Dispatcher). Die Punkte 1, 2 für echte Läufe und 4 sind offen, weil in n8n die Credentials für Gmail, Google Calendar und LiveKit fehlen. Gemessen in zwei Läufen mit `dial_enabled` = `false`: Airtable-Aufrufe im Dispatcher 0,6 bis 0,7 Sekunden.

Stand 2026-12-03 (#110, „Teil 2“ im README): **Punkt 1 erfüllt** (Fehler im nicht abgewarteten Sub-Workflow startet dessen Error-Workflow). **Punkt 2 beantwortet:** Im echten Lauf startet n8n einen unveröffentlichten Dispatcher nicht; „Dispatcher deaktivieren“ ist damit wieder ein harter Stopp. Fehler-Stopp ist veröffentlicht und Error-Workflow des Dispatchers. Offen: Punkt 4.

## Nachtrag 2026-12-09 (#201): Rückfall über `room_finished`

Der 2-Minuten-Takt fängt einen abgestürzten Agenten nur zum Teil ab: Die Reservierung bleibt bis zu ihrem Ablauf (Gesprächsgrenze + 10 Minuten) stehen, die Leitung ist so lange belegt. Neu: Der Workflow „StepSales – LiveKit-Ereignisse“ gibt sie auf das LiveKit-Ereignis `room_finished` frei und startet den Dispatcher, wenn der Lead noch die Kennung dieses Raums trägt und kein Ergebnis gespeichert ist.

- Das widerspricht nicht der verworfenen Alternative „Sofort-Lauf über einen eigenen Webhook“: Der Normalfall bleibt der Sub-Workflow-Aufruf aus Agent-Tools. Der Webhook ist nur der Rückfall.
- Kein neues Geheimnis: Die Signatur wird mit der vorhandenen Credential „StepSales LiveKit (Dispatcher)“ geprüft (JWT HS256 plus SHA-256 des Rohtexts).
- Der Rückfall erzeugt einen weiteren möglichen Dispatcher-Lauf. Die Reservierung oben gilt für ihn unverändert.

## Nachtrag 2026-12-22 (#532): Sperrwunsch über die Raum-Metadaten

Scheitert das Hochstufen auf `dnc_requested` am Gesprächsende, blieb das ältere Ergebnis stehen, und kein Abgleich sah den Fall. Der Agent legt deshalb bei jedem erkannten Sperrwunsch das Merkmal `dnc_pending` in den Metadaten des LiveKit-Raums ab, schon im Gespräch. `room_finished` bringt den Raum mit; „LiveKit-Ereignisse“ trägt eine fehlende Sperre nach und schreibt ins `Fehler-Log` (Stufe `error`, der Alert meldet ihn).

- **Warum Raum-Metadaten:** `room_finished` enthält laut Doku den Raum (Typ `Room` mit Feld `metadata`), und dieses Ereignis verarbeitet der Workflow schon. Kein neues Airtable-Feld, keine neue Credential.
- **Verworfen, Session-Tag:** steht nur im Session-Bericht; kein Webhook bringt ihn mit.
- **Verworfen, Teilnehmer-Attribut:** käme mit `participant_left`; dafür müsste der Workflow ein weiteres Ereignis verarbeiten.
- **Grenze:** Ist n8n so lange weg, dass auch LiveKit die Zustellung aufgibt, geht das Merkmal verloren. LiveKit wiederholt laut Doku mehrmals, garantiert die Zustellung aber nicht. Dann bleibt nur der Fehler im Agent-Log.


- **Takt auf 15 oder 30 Sekunden verkürzen:** einfacher, aber ein Vielfaches an Airtable-Aufrufen im Leerlauf (Limit 5 je Sekunde je Base, Monatskontingent) und weiterhin Wartezeit.
- **Nur Kennung schreiben und sofort zurücklesen:** schützt nicht, wenn der zweite Lauf erst nach dem Zurücklesen des ersten schreibt.
- **Sperre außerhalb von Airtable (n8n-Datentabelle, Redis):** neue Abhängigkeit und ein zweiter Ort für den Zustand der Leitungen; Airtable bleibt System of Record (ADR-0004).
- **Sofort-Lauf über einen eigenen Webhook:** braucht ein weiteres Geheimnis und eine öffentliche Adresse; der Aufruf als Sub-Workflow bleibt innerhalb von n8n.
- **Kein Deckel, nur Hinweis im Dashboard:** Ein Tippfehler in der Config würde trotzdem sofort wählen.
