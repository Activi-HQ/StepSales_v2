# 04 Leads, Rückrufe und „nicht mehr anrufen“

- **Stand:** 2026-12-10, `main` `e632554`.
- **Belege:** [`airtable/schema.md`](../../airtable/schema.md) (Regeln für n8n, Status-Werte), [`docs/contracts/tools-webhook.md`](../contracts/tools-webhook.md) (`log_call_outcome`), [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Rückruf absichern“, „Grundbestand geladen“), [`kill-switch.md`](../runbooks/kill-switch.md), [`incident.md`](../runbooks/incident.md), [`inbound.md`](../runbooks/inbound.md), [AGENTS.md](../../AGENTS.md) §5.

Leads ändert man in **Airtable**, Tabelle `Leads` (oder Seite „Leads“ im Interface „Kampagnen-Verwaltung“; dort soll sie nur lesbar werden, das ist offen, [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md)). Voice Control zeigt Leads nur an.

## Wann wird ein Lead angerufen?

Nur wenn **alles** stimmt (`schema.md`, Regel 2 und 3):

- `Wählbar` = an und `DNC` = aus;
- `Status` ist nicht `paid`, `onboarding_pending`, `fulfilled`, `closed_lost`, `no_fit` oder `dnc`;
- `Versuche` unter `Config.max_attempts`, `Nächster Versuch` leer oder erreicht, Telefon vorhanden;
- im Testbetrieb: `Testdaten` = an;
- ⏳ nach #281 zusätzlich: Der Lead hat eine Kampagne, und die Kampagne läuft ([01](01-kampagnen.md)).

Dazu der Wählbetrieb (Kill-Switch) und die Anrufzeiten.

## Neue Leads prüfen und freigeben

Neue Leads aus dem Abruf kommen mit **`Wählbar` = aus** an (`n8n/workflows/README.md`, „Grundbestand geladen“). Die Prüfregeln setzen `Eligibility Status`:

| Eligibility Status | Bedeutung |
| --- | --- |
| `eligible` | Regeln erfüllt |
| `needs_review` | ein Mensch soll prüfen; die Gründe stehen in `Eligibility Gründe` |
| `blocked` | von den Regeln gesperrt |

> **Freigeben und Ablehnen (#288, Stand 2026-12-22):** in Voice Control auf der Übersicht, Karte „Leads in Prüfung“ ([02](02-voice-control.md)). Freigeben dürfen Denis und Adel; eine Freigabe gibt den Lead auch zum Anruf frei. Die Karte fragt vorher nach und lehnt gesperrte Leads ab. Freigeben ist mit einem Test-Lead geprüft, Ablehnen noch nicht. Auf der Seite im Airtable-Interface „Kampagnen-Verwaltung“ wirkt eine Freigabe erst, wenn die drei Automationen eingeschaltet sind (angelegt, ausgeschaltet).

In Voice Control (Seite „Leads“) steht der Eligibility-Stand als „Regeln erfüllt“, „von den Regeln gesperrt“ oder „in Prüfung“.

## Gesperrte Leads prüfen (Prüfliste)

**Wer:** Adel, jeden Werktag bis 10:00 Uhr; Vertretung Denis (Entscheidung Denis, 2026-12-22, [`pilot-ablaeufe.md`](../runbooks/pilot-ablaeufe.md)).

Leads mit `Wählbar` = aus und einer `Fehlernotiz` stehen in Voice Control in der **Prüfliste** auf der Übersicht ([02](02-voice-control.md)). Typische Fehlernotizen:

| Fehlernotiz (Wortlaut aus dem Quelltext) | Entstanden durch | Was tun |
| --- | --- | --- |
| „<Zeit> Anruf <Call-ID> ohne Ergebnis – bitte prüfen“ oder „… ohne Ergebnis beendet (room_finished) – bitte prüfen“ | Gespräch endete ohne gespeichertes Ergebnis (Ergebnisabgleich, LiveKit-Ereignisse) | Anruf in `Anrufe` ansehen (nur IDs notieren). War es technisch, Lead wieder freigeben |
| „<Zeit> Dispatch fehlgeschlagen (<Call-ID>): …“ | LiveKit hat den Anruf nicht angenommen (Dispatcher); dazu stoppt der Fehler-Stopp das Wählen | Ursache klären ([`kill-switch.md`](../runbooks/kill-switch.md)), dann freigeben |
| „Zweittermin am <Zeit> nicht gewählt – neu vereinbaren“ | Zweittermin wurde 45 Minuten nach Beginn nicht geführt (z. B. Kampagne pausiert) | Termin neu vereinbaren, dann freigeben |
| „Anrufer wünscht einen Anruf, wird nicht automatisch gewählt (…) – bitte selbst klären“ | Jemand hat uns angerufen und einen Rückruf vereinbart; der Grund in Klammern verhindert das automatische Wählen | Bis zur vereinbarten Zeit (`Rückruf am`) selbst anrufen; bei „Sperrwunsch“ erst klären, ob der Anruf wirklich gewünscht ist. „ausgeschlossene Firma“ heißt: Wir verkaufen dort normalerweise nicht (z. B. Personaldienstleister, zu groß); ein Mensch entscheidet, was er am Telefon anbietet |
| „<Zeit> Person möchte einen Menschen sprechen – Kollege ruft zurück bis Ende <Tag>“ | Wunsch im Gespräch (Agent-Tools, #637) | nicht freigeben, bevor der Kollege angerufen hat; Ablauf: [`pilot-ablaeufe.md`](../runbooks/pilot-ablaeufe.md), Abschnitt 7 |
| Ergebnis `wrong_person` oder `failed` am letzten Anruf | Agentin hat falsche Person oder einen Fehler gemeldet | Daten am Lead prüfen |

Belege: [`ergebnisabgleich.ts`](../../n8n/workflows/src/ergebnisabgleich.ts), [`livekit-ereignisse.ts`](../../n8n/workflows/src/livekit-ereignisse.ts), [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts); `wrong_person` und `failed`: [Vertrag](../contracts/tools-webhook.md), `log_call_outcome`.

**Freigeben** (nur korrekte Leads, [`kill-switch.md`](../runbooks/kill-switch.md), „Wieder freigeben“):

1. Airtable → `Leads` → Datensatz (aus der Prüfliste per Klick).
2. `Wählbar` = an.
3. `Fehlernotiz` leeren.

**Nie freigeben:** Leads mit `DNC` = an oder Status `dnc`, `no_fit`, `closed_lost`.

## Rückrufe

**Vereinbart die Agentin einen Rückruf** (Ergebnis „Rückruf vereinbart“), bleibt der Lead wählbar und bekommt als nächsten Versuch die vereinbarte Zeit. Fehlt die Uhrzeit, gilt 10:00 Uhr (`Config.callback_default_time`); fehlt die Angabe ganz, 7 Tage später (`Config.callback_default_days`). Die Zeit wird in die Anrufzeiten gelegt. Diese zwei Werte sind ein Vorschlag; die Bestätigung durch Denis ist offen (#60).

In Voice Control, Karte **Warteliste**:

| Anzeige | Was tun |
| --- | --- |
| Rückrufe fällig, „davon N länger als 60 Minuten überfällig“ | Prüfen, ob gewählt wird: Kachel „Wählbetrieb laut Config“; ⏳ ist die Kampagne pausiert? |
| **Rückruf vereinbart, Lead gesperrt** | Der Kunde wartet, aber der Lead hat `Wählbar` = aus. Lead öffnen, Grund in `Fehlernotiz` klären, freigeben oder Denis fragen |

Ist ein Rückruf mehr als 30 Minuten überfällig (`Config.callback_overdue_minutes`), schreibt der Ergebnisabgleich einen Eintrag ins Fehler-Log (Stufe `error`), der als Alert kommt. Der Ergebnisabgleich ist in n8n heute **inaktiv** (`n8n/workflows/README.md`, Übersicht).

⏳ Während eine Kampagne pausiert ist, werden ihre Rückrufe **nicht** gewählt ([01](01-kampagnen.md), Schritt 5).

**Ruft der Kunde selbst zurück**, nimmt der Inbound-Agent `stepsales-inbound` an, erkennt die Nummer und bezieht sich auf den letzten Kontakt. Unbekannte Anrufer werden als neuer Lead angelegt (nicht wählbar). Heute nur im Web-Test-Modus: Echte eingehende Anrufe gibt es erst mit Rufnummer und Telefonanschluss (#9, #18; [`inbound.md`](../runbooks/inbound.md)).

## „Nicht mehr anrufen“ (DNC)

Regeln aus [AGENTS.md](../../AGENTS.md) §5 (Entscheidung Denis vom 2026-12-17, #503):

- **„Nicht mehr anrufen“** (ausdrücklicher Sperrwunsch, auch „Rufen Sie mich nicht an, schicken Sie mir lieber eine Mail“) → höflich beenden, Lead auf DNC, nie erneut wählen.
- **„Kein Interesse“** → höflich beenden, Lead auf `closed_lost` und nicht wählbar, aber **kein** DNC. Schaltet die Firma später eine neue Anzeige, darf sie wieder angesprochen werden (#501).

**DNC gilt für die Firma, nicht nur für den einen Lead** (#518, im Quelltext; in n8n erst nach der Übernahme): Hat ein Lead DNC oder steht an der Firma `DNC` = an, legt „Leads aus Firmen“ für diese Firma keinen neuen Lead an und sperrt vorhandene. Das gilt auch, wenn dieselbe Firma unter anderem Namen oder mit anderer Nummer wieder auftaucht, solange Datensatz, Website-Domain, eine Nummer oder der Firmen-Schlüssel übereinstimmen. Gleicher Name in einer anderen PLZ kann eine andere Firma sein: Der Lead kommt dann in die Prüfung (Grund `dnc_same_name_other_plz`) und wird nur nach Ihrer Freigabe anrufbar. Steht in den Gründen `phone_of_other_company`, gehört die Nummer schon zu einem Lead einer anderen Firma; bitte beide vergleichen. Seit #687 (im Quelltext) wählt der Dispatcher andere Leads dieser Firma schon ab dem nächsten Lauf nicht mehr, auch ohne „Leads aus Firmen“. Am Lead selbst steht die Sperre erst nach diesem Lauf.

**Im Gespräch** macht das die Agentin selbst: Ergebnis „Sperrwunsch“ (`dnc_requested`) setzt am Lead `DNC` = an und `Wählbar` = aus. „Kein Interesse“ und „Passt nicht“ setzen `Wählbar` = aus ([Vertrag](../contracts/tools-webhook.md), `log_call_outcome`). Für einen Lead mit DNC lehnen die Werkzeuge der Agentin auch Angebot, Zweittermin, Mail und Rechnung ab (`lead_dnc`).

**Kam die Meldung der Agentin nicht an** (#532, im Quelltext; wirkt erst nach Deploy, Übernahme nach n8n und eingetragenem LiveKit-Webhook): Der Workflow „LiveKit-Ereignisse“ sperrt den Lead kurz nach dem Anruf selbst, und der Alert meldet „Sperrwunsch nachgetragen · <Call-ID>“. Bitte den Anruf ansehen. Bei „Sperrwunsch ohne Lead · <Call-ID>“ war der Anrufer keinem Lead zugeordnet: Lead suchen und von Hand sperren.

**Von Hand** (Wunsch kam per Mail, Telefon oder Beschwerde):

1. Airtable → `Leads` → Datensatz.
2. `DNC` = an.
3. `Wählbar` = aus.

**Wurde ein Sperrwunsch nicht beachtet** (Lead trotz Wunsch angerufen): Das ist ein Vorfall. Zuerst [Not-Stopp](03-alerts-und-tagesbericht.md#not-stopp) (Kill-Switch), dann wie oben sperren; Denis entscheidet, ob eine Entschuldigung rausgeht ([`incident.md`](../runbooks/incident.md), Abschnitt 3).

**Nie:** `DNC` wieder ausschalten, damit ein Lead angerufen wird.

Die DNC-Sperre gilt für alle Kampagnen. Beim Löschen alter Leads behält ein DNC-Lead seine Telefonnummer, damit die Sperre greift (`n8n/workflows/README.md`, „Löschfrist Leads“).

## Neue Anzeige einer bekannten Firma (Wiederansprache)

Entscheidung Denis vom 2026-12-17 (#500, Option B; #501): Jede neue Stellenanzeige einer bekannten Firma bringt einen neuen Anruf, außer die Firma oder der Lead steht auf DNC. **Stand: im Quelltext, noch nicht in n8n.** Auch danach passiert nichts, solange in `Config` der Schlüssel `wiederansprache_ab` fehlt.

Seit #650 (im Quelltext, noch nicht in n8n) schreibt „Leads aus Firmen“ nur Leads mit `Testdaten`, solange `Config.leads_nur_testdaten` nicht `false` ist. Echte Leads ändern sich erst nach dieser Umstellung.

Was Sie in Airtable sehen, wenn „Leads aus Firmen“ läuft:

- **Der Lead war abgeschlossen** („kein Interesse“ = `closed_lost`, `no_fit`, Kunde mit erledigtem Auftrag = `fulfilled`, oder alle Wählversuche verbraucht, auch `inactive`): Er steht wieder wie ein neuer Lead da. `Status` = `new`, `Wählbar` = aus, `Versuche` = 0, die alte Entscheidung in der Prüfung ist geleert. Im Feld `Anzeige` steht die neue Anzeige vorn (die früheren dahinter), `Anzeigen-Titel` nennt sie. Die Kampagne wird neu nach Priorität bestimmt und kann eine andere sein als vorher. **Sie prüfen und schalten `Wählbar` selbst ein**, wie bei jedem neuen Lead (Abschnitt „Neue Leads prüfen und freigeben“).
- **Der Lead läuft gerade** (offen, Versuche laufen, Rückruf oder Termin vereinbart, Angebot, Zahlung offen oder Auftrag in Arbeit): Nichts wird zurückgesetzt. Die neue Anzeige hängt nur zusätzlich im Feld `Anzeige`.
- **DNC an Lead oder Firma:** nichts. Die Firma wird nie wieder angesprochen.
- **Mehrere neue Anzeigen auf einmal:** ein Neuanlauf, nicht mehrere.

Was bleibt: die Anrufe in der Tabelle `Anrufe`, `Letzter Versuch`, Notizen und die Kontaktdaten am Lead. Hat die Löschfrist Telefon oder Ansprechpartner geleert, kommen sie aus den Anzeigen neu. Mit dem Neuanlauf beginnt die Löschfrist von vorn (Feld `Neuanlauf am`, #629). Ein Lead, dessen Kontaktdaten die Löschfrist ganz geleert hat, wird durch eine neue Anzeige auch dann neu gestartet, wenn er vorher noch offen war.

Kein Neuanlauf, wenn die neue Anzeige eine Ausbildung, ein Praktikum oder Ähnliches ist, wenn sie nicht mehr online ist, wenn keine laufende Kampagne zu ihr passt (Fundort, Alter) oder wenn die Firma ausgeschlossen ist. Passt später eine Kampagne, kommt der Neuanlauf dann.

Firmen mit vielen Anzeigen kommen dadurch öfter in die Prüfung. Die Bremse sind Sie: Ohne Ihr Häkchen bei `Wählbar` wird nicht gewählt.

## Status eines Leads: Voice Control und Airtable

| Voice Control | Airtable |
| --- | --- |
| Neu | `new` |
| Erreicht | `reached` |
| Qualifiziert | `qualified` |
| Angebot offen | `proposal_pending` |
| Zweittermin geplant | `second_call_scheduled` |
| In Verhandlung | `negotiating` |
| Mündlich zugesagt | `verbally_closed` |
| Zahlung offen | `payment_pending` |
| Bezahlt | `paid` (setzt nur der Stripe-Webhook) |
| Abfrage offen | `onboarding_pending` |
| Erfüllt | `fulfilled` |
| Verloren | `closed_lost` |
| Passt nicht | `no_fit` |
| Gesperrt (DNC) | `dnc` |
| Inaktiv | `inactive` (nach drei Zyklen nicht erreicht, ADR-0016) |

Quelle: `schema.md`, „Status-Werte“; Texte aus [`dashboard/public/i18n.js`](../../dashboard/public/i18n.js). Was die Status im Verkaufsprozess bedeuten: [`docs/agent-pack/`](../agent-pack/).
