# Airtable-Base „StepSales“

- **Base-ID:** `appLXW1HK6fe213yO` (Workspace `wsp2SimxKmN9uhyS3` „My First Workspace“, Team-Tarif). Bis 2026-12-06 lag die Base im Free-Workspace `wsp776xCeBFbhigym` „Workspace“; die Base-ID ist beim Verschieben gleich geblieben (Issue #150).
- **Grenzen des Team-Tarifs (Airtable-Hilfe, gelesen 2026-12-06):** 50.000 Datensätze je Base, 100.000 API-Aufrufe je Workspace und Monat (geteilt mit den anderen Bases des Workspace), 5 Anfragen je Sekunde und Base. Am 2026-12-06 hatte die Base 770 Datensätze in 17 Tabellen. Über der Monatsgrenze drosselt Airtable auf 2 Anfragen je Sekunde bis zum Monatswechsel (gelesen 2026-12-10). Zählung und Hochrechnung des Verbrauchs: [`docs/runbooks/airtable-api-verbrauch.md`](../docs/runbooks/airtable-api-verbrauch.md) (#226).
- **Maschinenlesbar mit allen Feld-IDs:** [`schema.json`](schema.json).
- **Feldnamen sind Schnittstelle:** Die n8n-Airtable-Nodes lesen und schreiben Felder per **Name** (Formeln ebenso). Ein Feld umzubenennen erfordert eine Änderung der Workflows in `n8n/workflows/` ([ADR-0012](../docs/adr/0012-n8n-workflows-idempotenz-und-fail-closed.md)).
- **Stand:** 2026-11-30 (Issue #10; Lead-Intelligence-Tabellen Issue #36, [ADR-0015](../docs/adr/0015-lead-intelligence-architektur.md)); Abfrageliste und Fehler-Log 2026-12-01 (Issue #61). `schema.json` wurde am 2026-12-06 mit dem Live-Schema abgeglichen: 17 Tabellen, 253 Felder (Issue #150); seit den acht Feldern aus Issue #149 am selben Tag 261 Felder. Seit den fünf Rechnungsfeldern am Lead vom 2026-12-07 (Issue #145) stehen 266 Felder in `schema.json`; das war kein neuer Gesamtabgleich. Seit #189 (2026-12-08) 269 Felder (drei für Kanal-Angebote: `Angebote.Kanäle`, `Angebote.Positionen`, `Kanäle.Angebote`). Seit dem 2026-12-10 sind es 21 Tabellen und 357 Felder: 79 aus den vier Kampagnen-Tabellen (Issue #209: 72 in den neuen Tabellen, 7 Verknüpfungen in bestehenden) und 9 für TheirStack (Issue #252). Auch das war kein Gesamtabgleich. Seit dem Feld `Lead-Regeln.Lieferant` vom selben Tag, 13:14 Uhr (Issue #254), 358 Felder. Seit den zwei Tabellen für die Berufsgruppen-Vorschläge vom selben Tag, 15:01 Uhr (Issue #205, ADR-0031), 23 Tabellen und 383 Felder: 24 in den neuen Tabellen und 1 Gegenfeld in `Lead-Regeln`; diese Zahl ist gegen Airtable gezählt (alle 23 Tabellen gelesen, Feld-IDs je Tabelle gleich `schema.json`). Seit dem Feld `Lead-Regeln.Anrufbar Tage nach Abruf` vom 2026-12-11 (#215) stehen 389 Felder in `schema.json`; `Lead-Regeln` hat 21 Felder (diese Tabelle gegen Airtable gelesen, kein Gesamtabgleich).
- **Entscheidungen:** [ADR-0004](../docs/adr/0004-airtable-und-n8n-als-system-of-record.md), [ADR-0006](../docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md), [ADR-0009](../docs/adr/0009-pakete-in-airtable.md), [ADR-0010](../docs/adr/0010-mail-und-kalender-konfigurierbar.md)

## Beziehungen

```
Pakete ─┬─< Angebote >─┬── Leads ──< Anrufe
        │              ├─< Zahlungen        │
        └── Leads      └─< Follow-ups >── Mail-Vorlagen
                                            
Leads ──< Termine >── Anrufe (Erstgespräch)

Quell-Läufe ──< Stellenanzeigen >── Firmen ──< Leads   (Lead-Intelligence, ADR-0015)
Config: Schlüssel/Wert, keine Links
```

Alle Links sind Airtable-`multipleRecordLinks`; n8n schreibt pro Link genau einen Datensatz.

## Tabellen

| Tabelle | ID | Zweck | Schreibt |
| --- | --- | --- | --- |
| Leads | `tblaT64e3mBSfULhx` | Firma, Ansprechpartner, Qualifizierung, Status, Wähl-Steuerung | Import (später), n8n Tools, Dispatcher |
| Pakete | `tblKplkdKcvxC3Lvy` | Nur noch Altbestand (#440): kein Workflow liest die Tabelle mehr; Löschung erst nach ausdrücklicher Freigabe des Owners | Owner (manuell) |
| Einkaufspreise | `tblsKvhXlbRPNCZA3` | Einkaufspreise je Portal/Leistung über Stellencockpit, nur intern | Owner (manuell) |
| Anrufe | `tblOX9jhoT5mr49jh` | Ein Datensatz je Anrufversuch | Dispatcher, `log_call_outcome` |
| Angebote | `tblysTSwcnTCjcd9p` | Angebote inkl. serverseitigem Endpreis | `create_offer` |
| Zahlungen | `tbltUaSlEoArrQpgW` | Stripe-Checkouts, Status | `send_payment_link`, Stripe-Webhook |
| Follow-ups | `tblTnWina3R6xUidx` | Jede ausgehende Mail | Subworkflow „Mail senden“, FU-Sequenz |
| Termine | `tbl4lisj3qqeg8fwV` | Zweittermine | `schedule_second_call` |
| Mail-Vorlagen | `tblLxwddcbRNedW31` | Betreff/Text mit Platzhaltern; Texte versioniert in [`mail-vorlagen.md`](mail-vorlagen.md) | Owner (manuell) |
| Config | `tblF7wK3OESuyDoFJ` | Schlüssel/Wert-Einstellungen | Owner (manuell), Fehler-Stopp (`dial_enabled`), Dispatcher (`dispatcher_last_run`, #536, nur Quelltext) |
| Firmen | `tbl2TL3aK8ttn5hGe` | Eine Firma über alle Quellen: Dedupe-Schlüssel, Ausschlüsse, Signale, Firmen-DNC | Lead-Adapter (T5), Signale (T7) |
| Stellenanzeigen | `tblEVbozkKuuTfN13` | Eine Anzeige je Quelle (Datenvertrag v1), Herkunft, Kontakt nur aus der Anzeige; Anzeigentext und Adresstext seit #149 ([ADR-0023](../docs/adr/0023-anzeigentext-anschrift-und-domain-aus-email.md)) | Lead-Adapter (T5) |
| Quell-Läufe | `tbl0K4k27sAczQhtM` | Ein Abruf je Quelle (Apify-Run): Status, Mengen, Kosten, Fehler | Lead-Adapter (T5) |
| Einreichungen | `tblSsyBF6mAQkjGiY` | Angaben des Kunden nach der Zahlung (Token, Status offen · eingereicht · veröffentlicht · abgebrochen, Lead, Zahlung, Antworten, Dateien, Eingeladen/Erinnert/Eingereicht/Bestätigt am, Testdaten, Notiz Team) | „Nach Zahlung“ (#62); Team setzt `veröffentlicht` von Hand |
| Abfrageliste | `tblqlb06TtNLtURqr` | Fragen an den Kunden nach der Zahlung, damit die Stellenanzeige veröffentlicht werden kann | Owner (manuell); gelesen von „Nach Zahlung“ (#62) |
| Fehler-Log | `tbl4Bi56YZstrhe6i` | Fehler, Warnungen und wichtige Ereignisse aller Workflows und Agents | n8n-Baustein „Alert“ (#64); gelesen vom Dashboard (#63) |
| Kampagnen | `tbl0U04ayfsMry4mc` | Ein Datensatz je Kampagne: Zeitraum, Priorität, Grenzen, Status ([ADR-0028](../docs/adr/0028-kampagnen-modell.md)) | Owner (manuell); später Voice Control (#221), Import (#245) |
| Leitfäden | `tbl7dLbcDiAVM7ync` | Wie die Agentin in einer Kampagne vorgeht; ersetzt die Strategien im Code (#211) | Owner (manuell); später Import (#245) |
| Lead-Regeln | `tbl9o4exgU3Wq1DoX` | Welche Firmen in eine Kampagne kommen und wie gesucht wird (#216, #217) | Owner (manuell); später Voice Control, Import |
| Aktionen | `tbltwhCG15ttfQ8aY` | Benannte Rabatte mit Zeitraum (#213) | Owner (manuell); später Import (#245) |
| Marketing-Aussagen | `tbldRL9ECYi3fxhWK` | Aussagen, die die Agentin zu einem Kanal sagen darf, je mit Quelle ([ADR-0038](../docs/adr/0038-wissensdatenbank-kanaele.md), #438) | Owner (manuell); gelesen von `kanaele_empfehlen` |

## Status-Werte

| Feld | Werte |
| --- | --- |
| Leads.Status | new · reached · qualified · proposal_pending · second_call_scheduled · negotiating · verbally_closed · payment_pending · paid · onboarding_pending · fulfilled · closed_lost · no_fit · dnc · inactive (nach drei Zyklen nicht erreicht, [ADR-0016](../docs/adr/0016-wiederwahl-bei-nichterreichen.md); entsteht in Airtable beim ersten Schreiben) |
| Leads.Nächster Schritt | closed · second_appointment_booked · offer_promised · material_promised · callback_agreed · no_fit · no_interest (agent-pack/02) |
| Anrufe.Ergebnis | wie „Nächster Schritt“ + dnc_requested · wrong_person · voicemail · no_answer · failed |
| Angebote.Status | draft · sent · accepted · payment_pending · paid · rejected · expired |
| Zahlungen.Status | pending · paid · failed · expired · refunded · amount_mismatch |
| Follow-ups.Status | planned · sent · failed · cancelled |
| Termine.Status | scheduled · done · no_show · rescheduled · cancelled |
| Leads.Strategie | default_v1 · indeed_v1 · stepstone_v1 · jobboard_generic_v1 · regional_v1 · career_page_v1 · multi_source_v1 |
| Leads.Eligibility Status | eligible · blocked · needs_review (leer = nicht anrufbar) |
| Firmen.Abgleich | ok · needs_review (die Importe setzen den Wert nur beim Anlegen; danach ändert ihn ein Mensch, #518) |
| Firmen.Ausschlüsse | rechtsnah · konzern_verbund · oeffentlich · personaldienstleister · zu_viele_anzeigen · zu_gross (seit #517 unter `oeffentlich` auch Kammern, Krankenkassen und Kirchengemeinden, unter `rechtsnah` auch Patentanwälte; keine neue Option) |
| Firmen.Signale | active_recruiting · multiple_openings · multi_platform · recurring · long_running · shortage_occupation · regional_board · career_page_direct · possible_reach_gap (Vermutung) |
| Stellenanzeigen.Quelle, Quell-Läufe.Quelle | stellenanzeigen · stepstone · indeed |
| Stellenanzeigen.Sprache | de · en · unbekannt (nur de wird verarbeitet) |
| Quell-Läufe.Status | running · succeeded · failed · partial |
| Abfrageliste.Typ | text_kurz · text_lang · datei · auswahl · ja_nein · datum · url · email · telefon · bestaetigung (Pflicht-Häkchen, #72, angelegt 2026-12-24) |
| Fehler-Log.Stufe | info · warn · error · critical (error und critical lösen einen Alert aus) |
| Fehler-Log.Quelle | n8n · agent · stripe · dashboard · sonstige |

### Anrufe.Modell trägt den Anbieter, nicht die Modellversion

Seit 2026-12-21 (#580, Entscheidung Denis): `OpenAI` für Outbound **und** Inbound, `Google` für das Test-Deployment `gemini`. Eine neue Modellversion (z. B. `gpt-live-1.1` → `gpt-live-1.2`) ändert diesen Wert **nicht**; der Anbieter ändert sich nur, wenn ein neuer Agent dazukommt.

**Keine Auswertung liest dieses Feld.** Es ist eine Aufzeichnung für Menschen. Die genaue Version steht im Tracing (`stepsales.model`, `stepsales.backend_model`). Zeilen von vor dem 2026-12-21 tragen die damalige Modell-ID (`openai/gpt-live-1.1`) bzw. bei Inbound den Text `inbound` — das ist Geschichte, kein Fehler.

### Anrufe: Offene Fragen (#611)

**In Airtable am 2026-12-24 angelegt** („bestätige“ von Adel). Der Tagesbericht liest das Feld per Name.

| Feld | Typ | Zweck |
| --- | --- | --- |
| `Offene Fragen` | Text, mehrzeilig | Fragen, die die Agentin im Gespräch nicht beantworten konnte, je Zeile eine; höchstens 5 Fragen mit insgesamt höchstens 10.000 Zeichen. Die Agentin soll keine Namen nennen; der Code entfernt Links (auch nackte Domains) und Telefonnummern. E-Mail-Adressen bleiben im Klartext (Entscheidung Owner, 2026-12-24). Kommt aus `log_call_outcome` (`open_questions`), Quelle `Anrufe`; gelesen vom Tagesbericht. Leer erlaubt. |

## Regeln für n8n (verbindlich)

1. **Dedupe:** Vor dem Anlegen eines Leads nach `Telefon normalisiert` und `E-Mail normalisiert` suchen; Treffer → aktualisieren statt neu anlegen. Telefon immer in E.164 speichern.
2. **Wählbar nur wenn:** `Wählbar` = an, `DNC` = aus, `Status` nicht in {paid, onboarding_pending, fulfilled, closed_lost, no_fit, dnc}, `Versuche` < `max_attempts`, `Nächster Versuch` leer oder ≤ jetzt, `Reserviert bis` leer oder abgelaufen, Telefon vorhanden.
3. **Testbetrieb:** `Config.test_mode` = `true` → nur Leads mit `Testdaten` = an. Solange kein Kanal anbietbar ist (`Aktiv`, `Einkauf netto` > 0, `Listenpreis SC` > 0 und `Verkaufspreis netto` ≥ `Einkauf netto`; #219, #460) oder `Config.anzeigenummer` leer ist, keine Leads ohne `Testdaten`. Bis #219 (2026-12-15) sperrte stattdessen ein aktives Paket mit `Platzhalter`.
4. **A/B:** `Leads.Agent` wird beim ersten Wählen gesetzt (Anteil `ab_split_gptlive_percent`) und danach nicht geändert. Ausnahme im Dispatcher-Quelltext seit ADR-0021: Steht der Anteil auf 100, gehen auch Leads mit `Agent = stepsales-gemini` an `stepsales-gptlive` (in n8n erst nach der Übernahme des Quelltexts).
5. **Status-Downgrade verboten:** Re-Qualifizierung setzt Status nur, wenn der aktuelle Status new/reached/qualified ist.
6. **Idempotenz:** `Anrufe.Call-ID`, `Zahlungen.Stripe Event-ID`, `Follow-ups.FU-ID` sind eindeutig; vor dem Schreiben prüfen.
7. **Zahlung:** `Zahlungen.Status` = `paid` nur vom Stripe-Webhook, nur wenn `Betrag erhalten` = `Betrag erwartet`; sonst `amount_mismatch` + Meldung.
8. **Prozentfelder** (`Max Rabatt`, `Rabatt`) speichern Brüche: 0.1 = 10 %.
9. **Mail-Versand blockiert**, wenn ein Platzhalter der Vorlage keinen Wert hat (inkl. `{{signatur}}` aus `Config.mail_signatur`). Das gilt auch für die Platzhalter der Aktion (#231, [`mail-vorlagen.md`](mail-vorlagen.md)).

## Lead-Intelligence (ADR-0015, angelegt 2026-11-30)

Neue Felder:

- **Leads:** `Firma (Datensatz)` (Link Firmen), `Strategie`, `Eligibility Status`, `Eligibility Gründe`, `Rechtsgrundlage`, `Geprüft am`, `Regel-Version`.
- **Anrufe:** `Strategie`, `Prompt-Version` (für T11). `Prompt-Version` = Version des Leitfadens, seit #224 im Quelltext nach „+“ die Textversion der Kampagne, zum Beispiel `2026-12-10.1+k1a2b3c4d` ([`STATUS-REGELN.md`](../docs/kampagnen/STATUS-REGELN.md), Abschnitt 6). Kein neues Feld.
- Bereits live, bisher nicht dokumentiert (Nachtrag): Leads `Slot`, `Notizen Team`, `Anrufhistorie`, `Firmen-Schlüssel`; Anrufe `Anrufer-Nummer`, `Log-Zeile`.

Regeln:

10. **Eligibility ist Pflicht und eigenständig:** Ein Lead ist nur anrufbar, wenn `Eligibility Status` = `eligible`, zusätzlich zu Regel 2. Der Score hebt das nie auf. *(Der Dispatcher prüft das noch nicht – Folgearbeit T8.)*
11. **Firmen-DNC:** `Firmen.DNC` = an sperrt alle Leads dieser Firma, auch aus anderen Quellen. Seit #518 (Quelltext) gilt DNC für die Firma: Ein Lead mit DNC oder eine Firma mit DNC sperrt in „Leads aus Firmen“ jede Firma mit demselben Datensatz, derselben echten `Website-Domain`, einer gemeinsamen Nummer oder demselben `Firmen-Schlüssel` (gleicher Schlüssel mit anderer bekannter PLZ → Prüfung, Grund `dnc_same_name_other_plz`). `Website-Domain` trägt nie eine geteilte Domain (Jobportal, Bewerbersystem, Social Media, Freemail). Seit #687 (Quelltext) prüft auch der Dispatcher bei jeder Auswahl Datensatz, Nummer und Firmen-Schlüssel; Domain und PLZ prüft weiter nur „Leads aus Firmen“. Der Firmen-Schlüssel allein sperrt dort nicht, wenn ein Mensch den Lead freigegeben hat.
12. **Idempotenz:** `Stellenanzeigen.Anzeigen-Key` (`<quelle>:<id>`) und `Quell-Läufe.Lauf-ID` (`<quelle>:<run-id>`) sind eindeutig. Ein Abruf über TheirStack, der mehrere Portale liefert, schreibt je Portal einen eigenen Quell-Lauf (Abschnitt „TheirStack als Lieferant“, „`Lauf-ID` bei TheirStack“).
13. **Datenminimierung:** Kontaktdaten nur aus der Anzeige (ADR-0014 F1). Der Text der Anzeige wird seit der Owner-Entscheidung vom 2026-12-05 gespeichert (`Stellenanzeigen.Anzeigentext`, ADR-0023, #149); „kein Volltext“ gilt nicht mehr. Löschfristen sind offen: Anzeigentext je Situation in #153 (bis dahin wird nichts gelöscht), Leads ohne Kauf in #154 (ADR-0015, D5), Information nach Art. 14 DSGVO in #155.

Die neuen Tabellen sind leer und werden von noch keinem Workflow beschrieben.

## Anzeigentext, Anschrift, Domain aus der E-Mail (ADR-0023, Issue #149)

Angelegt am 2026-12-06, 01:53 Uhr (Freigabe des Owners im Chat, 01:50 Uhr). `schema.json` enthält die Feld-IDs. Bis 2026-12-07 waren alle Felder leer. Seit dem Schreiblauf des Einmal-Workflows „Anzeigentext nachtragen“ (2026-12-07, Freigabe des Owners) sind die Felder in `Stellenanzeigen` und `Firmen` für die Anzeigen vom 2026-12-01 und 2026-12-04 gefüllt (`n8n/workflows/README.md`); `Leads.Anzeige` ist weiter leer. Neue Anzeigen füllt der Import „Lead-Quellen“.

| Tabelle | Feld | Feld-ID | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- | --- |
| Stellenanzeigen | `Anzeigentext` | `fldODsnhFvJzOzi77` | langer Text | Lead-Quellen („Anzeigen vorbereiten“) | Text der Anzeige mit Zeilenumbrüchen, ohne HTML, höchstens 95.000 Zeichen |
| Stellenanzeigen | `Adresse (Quelle)` | `fld9hf95bf1H5z7ui` | einzeiliger Text | Lead-Quellen | Adresstext der Quelle, unverändert (Arbeitsort der Stelle) |
| Stellenanzeigen | `Straße` | `fldgcuMAo931wCUkl` | einzeiliger Text | Lead-Quellen | Straße und Hausnummer, nur wenn sie im selben Text vor der PLZ steht |
| Firmen | `Straße` | `fldYtoeE9WEnO4XGv` | einzeiliger Text | Lead-Quellen („Firmen vorbereiten“) | Straße aus einer Anzeige, deren PLZ der PLZ der Firma entspricht |
| Firmen | `Firmenadresse (Quelle)` | `fldVeYRvEx2GC4lj1` | einzeiliger Text | Lead-Quellen | Adresse aus dem Firmenprofil des Portals, unverändert (heute nur stepstone) |
| Firmen | `Website-Domain Quelle` | `fldB1wdQG7yXp8QkS` | Auswahl: `website` · `email` | Lead-Quellen | Woher `Website-Domain` stammt |
| Leads | `Anzeige` | `fldX7NAlqEEIPQGfj` | Link auf Stellenanzeigen | Leads aus Firmen | Die Anzeige, für die angerufen wird |
| Stellenanzeigen | `Leads` | `fldJyuxSXUxL4fTtn` | Link auf Leads | Airtable (Gegenfeld zu `Leads.Anzeige`) | Entsteht automatisch mit dem Link; kein Workflow schreibt es |

20. **Abgeleitete Domain ist kein Schlüssel:** `Firmen.Website-Domain` dient dem Firmen-Abgleich nur, wenn `Website-Domain Quelle` = `website` ist (leer zählt als `website`, weil bisher nur echte Websites gespeichert wurden). Eine Domain aus der E-Mail-Adresse der Anzeige füllt das Feld, legt aber nie zwei Firmen zusammen. Eine echte Website ersetzt sie.
21. **Anschrift aus einem Text:** `Straße` wird nur zusammen mit der PLZ gesetzt, mit der sie in der Quelle steht. Die Anschrift ist ein Vorschlag; die Agentin lässt sie im Gespräch bestätigen (#143).
22. **Bestehende Leads:** `Anzeige` wird nur gesetzt, wenn der Lead noch keinen Link hat und eine Anzeige der Firma denselben Titel trägt wie `Anzeigen-Titel`. Seit #501 (in n8n übernommen am 2026-12-22, Workflow inaktiv; wirkt erst, wenn `Config.wiederansprache_ab` gesetzt ist) kommen neue Anzeigen dazu: an einem laufenden Lead hinten angehängt, bei einem Neuanlauf vorn eingefügt (die zuletzt importierte zuerst), die bisherigen Links bleiben dahinter. Die erste Anzeige im Feld ist die, für die angerufen wird (Dispatcher, Inbound). Beim Neuanlauf schreibt „Leads aus Firmen“ den Zeitpunkt nach `Leads.Neuanlauf am` (Datum mit Uhrzeit, #629; in Airtable angelegt am 2026-12-22, `fldomecp9zQwa7lLV`); „Löschfrist Leads“ liest ihn. `Quelle Portal` nennt bei neuen und neu gestarteten Leads nur Portale, auf denen die Stelle aus `Anzeigen-Titel` steht (#630). „Neu“ misst `lead-core` am Zeitpunkt, zu dem Airtable den Datensatz der Anzeige angelegt hat (`createdTime` der API, kein Feld der Tabelle); `Abgerufen am` taugt dafür nicht, weil jeder spätere Abruf es überschreibt.

## TheirStack als Lieferant (ADR-0030, Issue #252)

Angelegt am 2026-12-10 nach Freigabe des Owners im Chat: vier Felder um 00:30 Uhr, fünf Felder um 01:17 Uhr (Europe/Sarajevo). `schema.json` enthält die Feld-IDs. Seit dem Schreiblauf vom 2026-12-10, 16:25 Uhr, sind sie gefüllt (#256): 260 Anzeigen mit Datensatz, 9 Quell-Läufe. `Hiring-Team (TheirStack)` ist bei allen leer, TheirStack hat keines geliefert. Welche Regel über TheirStack abgerufen wird, steht in `Lead-Regeln.Lieferant` (Abschnitt „Kampagnen“).

| Tabelle | Feld | Feld-ID | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- | --- |
| Stellenanzeigen | `TheirStack Datensatz` | `fldb5eKbkZ2GkK87U` | Anhang | Lead-Quellen (TheirStack) | Der vollständige Datensatz von TheirStack zu dieser Anzeige als JSON-Datei, unverändert. Dient dem Vergleich, ob ein Feld fehlt |
| Stellenanzeigen | `Hiring-Team (TheirStack)` | `fldM1Cr4UaGrmPzqV` | langer Text | Lead-Quellen (TheirStack) | Je Person eine Zeile: Name, Rolle, LinkedIn-Adresse (`hiring_team`). Nie Ansprechpartner für den Anruf |
| Stellenanzeigen | `Original-URL` | `fldVodubYcke3nCrF` (angelegt am 2026-12-22, #306) | URL | Lead-Quellen (TheirStack), TheirStack-Import, nur mit `Config.theirstack_original_url` = `true` | Adresse der Anzeige bei der Firma (Karriereseite oder Bewerbersystem). `URL` bleibt die Adresse auf dem Portal. Nur zum Nachsehen, geht nie an Agentin oder Kunden |
| Leads | `TheirStack Datensatz (Anzeige)` | `fldRXb2wrXBuZn0vg` | Nachschlagefeld über `Anzeige` | Airtable | Zeigt den Anhang der verknüpften Anzeige am Lead |
| Leads | `Hiring-Team (Anzeige)` | `fld2HaUquxAbegoU3` | Nachschlagefeld über `Anzeige` | Airtable | Zeigt das Hiring-Team der verknüpften Anzeige am Lead |
| Quell-Läufe | `Topf` | `fldhUG1czWLkLjG7h` | einzeiliger Text | Lead-Quellen (TheirStack) | Wofür der Lauf gelesen hat: Kampagne, Altersfenster, Fundort. Bei Apify-Läufen leer |
| Quell-Läufe | `Anzeigen vorhanden` | `fldYgOOcvBTbMNTAP` | Zahl | Lead-Quellen (TheirStack) | Anzeigen laut Zählung vor dem Lesen, vor den Ausschlussregeln |
| Quell-Läufe | `Credits geplant` | `fldLhIeymFyWaqTX8` | Zahl | Lead-Quellen (TheirStack) | Anteil des Topfs am Budget, vor dem Umlegen |
| Quell-Läufe | `Credits umgelegt` | `fldQzg3h2T3Wi2lA7` | Zahl | Lead-Quellen (TheirStack) | Abgegebene (negativ) oder erhaltene (positiv) Credits |
| Quell-Läufe | `Credits verbraucht` | `fld2MSW0kHlHBCYGl` | Zahl | Lead-Quellen (TheirStack) | Berechnete Credits des Laufs: eine gelesene Anzeige = ein Credit, dazu 1 für eine Zählung mit Treffern (seit #217). Summe je Kalendermonat = Verbrauch für `Lead-Regeln.Kostendeckel USD je Monat`. Vor dem Lesen steht hier der Höchstwert mit `Status` = `running` (#217; in n8n seit der Übernahme vom 2026-12-24, #281) |

**Auswahlwerte `theirstack`:** in `Quell-Läufe.Provider` (`selXseZo8j9FPv3Ff`) und in `Firmen.Website-Domain Quelle` (`sel5MlR8PNHHAtUcY`). Entscheidung des Owners vom 2026-12-10, 01:19 Uhr: Der Import legt beide beim ersten Schreiben selbst an (`typecast`). Das ist beim Schreiblauf vom 2026-12-10, 16:25 Uhr, geschehen (in Airtable nachgelesen). `schema.json` nennt beide Werte (nachgetragen nach PR #293; am 2026-12-11 in Airtable nachgelesen).

25. **Quelle bleibt das Portal:** Bei Anzeigen von TheirStack steht in `Stellenanzeigen.Quelle` und `Quell-Läufe.Quelle` das Portal, auf dem die Anzeige gefunden wurde. TheirStack steht nur in `Quell-Läufe.Provider`. `Quell-ID` beginnt mit `ts-`.
26. **`hiring_team` ist kein Kontakt:** `Hiring-Team (TheirStack)` und der Datensatz-Anhang gehen nie in `Kontakt Name`, `Kontakt Telefon`, `Leads.Ansprechpartner` oder in die Daten für die Agentin. Telefon und Ansprechpartner kommen nur aus dem Anzeigentext (ADR-0014 F1).
27. **Löschen:** Wer den Anzeigentext einer Anzeige leert, leert auch `TheirStack Datensatz` und `Hiring-Team (TheirStack)`. Die Löschregel muss das können, bevor echte TheirStack-Daten geladen werden (#257). Stand #257 (Quelltext, 2026-12-10): „Löschfrist Leads“ leert beide Felder an der Anzeige, die mit dem geleerten Lead verknüpft ist. Der Lauf liest den Inhalt der zwei Felder nicht: Er lässt Airtable filtern, welche Anzeigen gefüllt sind, und liest von `Stellenanzeigen` nur `Leads` (Entscheidung des Owners vom 2026-12-10, 16:24 Uhr). Die Nachschlagefelder `TheirStack Datensatz (Anzeige)` und `Hiring-Team (Anzeige)` am Lead fordert er nicht an; sie können aber in der Antwort von Airtable auf das Leeren eines Leads stehen, dessen Anzeige bleibt (`n8n/workflows/CHRONIK.md`, Abschnitt „Löschfrist erfasst die TheirStack-Felder“). Eine Regel, die den Anzeigentext leert, gibt es noch nicht (#153); Anzeigen ohne Lead behalten beide Felder bis dahin. Seit dem 2026-12-14 (Quelltext) hält ein Lead, der schon in einem früheren Lauf geleert wurde, die Anzeige nicht mehr fest: Sie wird geleert, wenn jeder Lead daran geleert wird oder schon geleert ist und seine Frist abgelaufen ist. Alle Orte mit Personendaten aus dem TheirStack-Import und ihre Regel: `docs/technik/02-datenmodell.md`, Abschnitt „Personendaten“.
28. **Domain von TheirStack:** `Website-Domain Quelle` = `theirstack` zählt für den Firmen-Abgleich wie `website` (Entscheidung des Owners vom 2026-12-09). Regel 20 gilt weiter für `email`.

**`Lauf-ID` bei TheirStack (Quelltext, Stand 2026-12-14):** `Quell-Läufe.Quelle` fasst nur ein Portal. Deshalb gibt es je Portal (Fundort) einen eigenen Quell-Lauf, und die `Lauf-ID` beginnt wie bei Apify mit dem Portal:

- „Lead-Quellen (TheirStack)“: `<fundort>:ts-<JJJJMMTT>-<HHmmss>-<Kampagnen-ID>-<von>-<bis>-<Regel-ID>`, ein Lauf je Topf (Kampagne, Altersfenster, Fundort). Die Regel-ID am Ende gibt es seit #217; ältere Läufe enden mit `<bis>`. Beispiel mit Testwerten: `indeed:ts-20261210-140000-K1_TEST-0-7`.
- „TheirStack-Import“ (Webhook, #258): `<fundort>:tswh-<JJJJMMTT>-<HHmmss>`, ein Lauf je Fundort und Import.

`Provider Run-ID` trägt denselben Wert. Die Zeit ist Europe/Berlin. An der `Lauf-ID` erkennt „Lead-Quellen (TheirStack)“ den Monatsverbrauch einer Regel (`theirStackRunRule`); wer das Format ändert, ändert diese Funktion und ihre Tests im selben PR.

**Feldlisten geprüft (#252, Quelltext `main` `450a081`, 2026-12-14):** Kein bestehender Workflow und keine Abfrage des Dashboards ändert durch die neun Felder ihr Verhalten.

- **Dashboard:** `dashboard/src/airtable.ts` liest jede Tabelle mit fester Feldliste (`fields` ist im Typ `ListOptions` Pflicht). Die vier Felder an Lead und Anzeige fordert es nie an. Die fünf Felder in `Quell-Läufe` liest es seit #222 absichtlich (Regel 18; Seite „Scraping“, Kosten seit #233).
- **`Quell-Läufe`:** Jeder Lese-Node hat eine feste Feldliste. Von den fünf neuen Feldern wird nur `Credits verbraucht` gelesen („Quell-Läufe des Monats lesen“, „Find month runs“).
- **`Leads`, `Stellenanzeigen`, `Firmen`:** 26 von 38 Lese-Nodes haben eine feste Feldliste. Zwölf haben keine; ihnen liefert Airtable alle Felder, auch `TheirStack Datensatz (Anzeige)` und `Hiring-Team (Anzeige)` am Lead bzw. `TheirStack Datensatz` und `Hiring-Team (TheirStack)` an der Anzeige. Kein Node dahinter reicht sie weiter:

| Workflow | Lese-Node (Tabelle) | Was dahinter aus dem Datensatz liest | Ergebnis |
| --- | --- | --- | --- |
| Agent-Tools | „Get lead“ (`Leads`, `get`) | Code-Nodes der Tools: nur benannte Felder (`Status`, `DNC`, `Testdaten`, `Firma`, `Ansprechpartner`, `Telefon`, `Kampagne`, `Quelle Portal`, `Versuche`, Rechnungsanschrift). „Qualify: compute“ mischt den ganzen Lead in eine Hilfsvariable für den Score; hinaus geht nur die Liste der geänderten Felder | nichts in der Antwort an die Agentin, nichts in Angebot, Termin, Mail oder Rechnung |
| Dispatcher | „Find eligible leads“ (`Leads`, `search`) | „Select calls“: nur benannte Felder; die Ausgabe hat feste Schlüssel | nichts in den Metadaten |
| Dispatcher | „Find priority leads“ (`Leads`, `search`, #519) | wie „Find eligible leads“: „Select calls“ liest nur benannte Felder | nichts in den Metadaten |
| Dispatcher | „Re-read lead“ (`Leads`, `get`) | „Verify and reserve“: nur benannte Felder; schreibt nur feste Felder der Reservierung | nichts in den Metadaten. „Build dispatch“ baut sie aus „Read reservations“ und „Find postings“, beide mit fester Feldliste |
| Inbound | „Lookup: find leads“ (`Leads`, `search`) | „Lookup: build“: `view()` und `campaignFor()` mit festen Schlüsseln | nichts in der Antwort an die Agentin |
| Inbound | „Lookup: find caller“ (`Leads`, `search`, #521) | „Lookup: build“: wie „Lookup: find leads“, nur `view()` mit festen Schlüsseln, ohne `Notizen Team` | nichts in der Antwort an die Agentin |
| Inbound | „Link: get lead“ (`Leads`, `get`) | „Link: build“: wie oben | nichts in der Antwort an die Agentin |
| Inbound | „Create: find by phone“ (`Leads`, `search`) | „Create: decide“: nur `id` | nichts |
| Leads aus Firmen | „Stellenanzeigen lesen“ (`Stellenanzeigen`, `search`) | `postingFromRow` in `lead-core`: feste Schlüssel | nichts in neuen oder geänderten Leads (Regel 26) |
| Leads aus Firmen | „Firmen lesen“ (`Firmen`, `search`) | `buildLeadRows`: nur benannte Felder. `Firmen` hat kein neues Feld, nur den Auswahlwert `theirstack` (Regel 28) | nichts |
| Mail senden | „Get lead“ (`Leads`, `get`) | „Render mail“: `Firma`, `Ansprechpartner`, `Telefon`, `Kampagne`, `DNC`, `Testdaten`. Platzhalter kommen aus einer festen Liste und aus `vars` des Aufrufers | nichts in Betreff oder Text |
| Zahlung | „Invoice: get lead“ (`Leads`, `get`) | „Invoice: prepare“: `Status`, `DNC`, `Testdaten`, `Firma`, Rechnungsanschrift | nichts an Stripe |

- **Wo der Inhalt trotzdem ankommt:** in den Ausführungsdaten von n8n. Die zwölf Nodes oben und jeder Node, der einen Lead schreibt (Airtable antwortet mit dem ganzen Datensatz), bekommen die zwei Nachschlagefelder mit: die Adresse des Anhangs und, sobald TheirStack eines liefert, das Hiring-Team. Zwei dieser Antworten gehen als Eingabe an den Dispatcher („Outcome: refill lines“ in Agent-Tools, „Refill lines“ in LiveKit-Ereignisse); er verwendet sie nicht („On call ended“).
- **`get` lässt sich nicht einschränken:** Die Operation `get` des Airtable-Nodes (Version 2.2) kennt keine Feldliste, nur `downloadFields` (n8n-Typdefinition, gelesen am 2026-12-14). Fünf der zwölf Nodes sind `get`. Wer dort eine Feldliste will, ersetzt `get` durch `search` mit `RECORD_ID()`.
- **Abgesichert durch** `agent/tests/test_n8n_feldlisten.py`: Der Test führt die Code-Nodes mit gefüllten TheirStack-Feldern aus und schlägt fehl, wenn deren Inhalt in einer Ausgabe steht, wenn ein Lese-Node ohne Feldliste dazukommt oder wenn ein weiterer Workflow die Felder nennt.
- **Nicht entschieden (Denis):** ob die zwölf Nodes eine feste Feldliste bekommen sollen, damit Anhang und Hiring-Team nicht in die Ausführungsdaten dieser Workflows gelangen. Für „Löschfrist Leads“ ist das so entschieden und gebaut (Regel 27).
- **Nicht geprüft:** der Stand der Workflows in n8n Node für Node (geprüft ist der Quelltext; welcher Stand in n8n läuft, steht in `n8n/workflows/README.md`) und Ansichten, Interfaces oder Automationen in Airtable.

**Abgleich mit Airtable am 2026-12-14 (nur gelesen):** 23 Tabellen und 389 Felder, IDs, Namen und Typen gleich `schema.json`. Die neun Felder heißen wie oben; die Nachschlagefelder zeigen über `Anzeige` auf `fldb5eKbkZ2GkK87U` und `fldM1Cr4UaGrmPzqV`; die zwei Auswahlwerte `theirstack` haben die IDs von oben. Die Beschreibung der Tabelle `Stellenanzeigen` in Airtable sagt weiter „kein Volltext“; das stimmt seit ADR-0023 nicht mehr (Regel 13) und ist dort noch zu berichtigen (Schreiben in Airtable, braucht ein „bestätige“).

## Kurzbrief: Anzahl Anzeigen der Firma und Stand-Datum (Issue #499)

Zwei Felder an `Stellenanzeigen`, die der TheirStack-Import aus dem TheirStack-Datensatz der Anzeige
füllt: `company_object.num_jobs_last_30_days` (alle Anzeigen der Firma bei TheirStack in den letzten
30 Tagen, nicht nur unsere Fundorte) und der Tag des Abrufs in `Europe/Berlin`. Es sind
Momentaufnahmen je Anzeige, keine Live-Zählung und keine Personendaten. **In Airtable am
2026-12-24 angelegt** („bestätige“ von Adel).

| Tabelle | Feld | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- |
| Stellenanzeigen | `Anzahl Anzeigen 30 Tage` | Zahl (ganz, ab 0) | TheirStack-Import, Lead-Quellen (TheirStack) | Anzahl aller Anzeigen der Firma bei TheirStack in den letzten 30 Tagen laut `company_object.num_jobs_last_30_days` beim Abruf dieser Anzeige. Fehlt der Wert oder ist er ungültig, bleibt das Feld leer. Bei Apify-Anzeigen immer leer |
| Stellenanzeigen | `Anzahl Anzeigen Stand` | Datum (`YYYY-MM-DD`) | TheirStack-Import, Lead-Quellen (TheirStack) | Stand-Datum des Abrufs in `Europe/Berlin`; wird nur zusammen mit `Anzahl Anzeigen 30 Tage` geschrieben. Bei Apify-Anzeigen immer leer |

- Dispatcher („Find postings“) und Inbound („Lookup: find postings“, „Link: find posting“) lesen die
  zwei Felder mit fester Feldliste an der verknüpften Anzeige und geben sie als
  `anzeigen_anzahl_30_tage` und `anzeigen_anzahl_stand` weiter; Vertrag:
  [`docs/contracts/dispatch-metadata.md`](../docs/contracts/dispatch-metadata.md),
  `docs/contracts/inbound-webhook.md`.
- Das Alter der Anzeige in Tagen wird nicht gespeichert und nicht von TheirStack geliefert: Der
  Agent rechnet es beim Anruf aus `Leads.Anzeigen-Datum` in `Europe/Berlin`, Stichtag ist der Tag
  des Anrufs.
- Die Prompt-Zeile dafür ist offen (Owner-Entscheidung Denis, Prompting). Bis dahin ändert sich am
  Prompt nichts.
- Bestehende Anzeigen bleiben leer, bis der TheirStack-Import sie erneut schreibt; ein Nachtrag für
  den Bestand ist nicht gebaut. Reihenfolge beim Ausrollen: Felder anlegen, dann Agent und
  Workflows, zuletzt TheirStack-Import.
- Keine Löschregel nötig: keine Personendaten, Firma bleibt ([ADR-0026](../docs/adr/0026-loeschfrist-leads-ueber-config.md)). Klassifiziert in
  `agent/tests/test_n8n_loeschfrist.py` als `AD_FIELDS_COMPANY_OR_TECHNICAL`.

## Leads in der Prüfung: Entscheidung eines Menschen (ADR-0029 Punkte 4 bis 7, Issue #288)

Angelegt am 2026-12-10 zwischen 15:03 und 15:05 Uhr (Europe/Sarajevo) nach der Freigabe von Denis im Chat (15:02 Uhr, für „Anlegen von Feldern in Airtable“ zu #288). Alle Felder leer; vorher und nachher gelesen. `schema.json` enthält die Feld-IDs.

| Feld an `Leads` | Typ | Schreibt | Zweck |
| --- | --- | --- | --- |
| `Prüfung Entscheidung` | Auswahl: `freigegeben` · `abgelehnt` | Mensch (Airtable-Interface oder Knopf im Dashboard, letzterer seit 2026-12-22); `lead-core` leert es | Entscheidung zu einem Lead mit `Eligibility Status` = `needs_review` |
| `Prüfung am` | zuletzt geändert am (nur `Prüfung Entscheidung`) | Airtable | Zeitpunkt der Entscheidung |
| `Prüfung von` | zuletzt geändert von (nur `Prüfung Entscheidung`) | Airtable | wer entschieden hat (Denis oder Adel); leert `lead-core` die Entscheidung, steht hier das Konto des Workflows. Bei einer Entscheidung im Dashboard steht hier das Konto des Schreib-Tokens; die Person steht in `Prüfung Voice Control` |
| `Prüfung Voice Control` | langer Text (`fldfWKb8TqvwPVsfX`, angelegt am 2026-12-22 gegen 15:47 Uhr nach der Entscheidung von Denis im Chat, 15:47 Uhr) | nur das Dashboard; jede Entscheidung ersetzt den Wert | letzte Entscheidung über das Dashboard: Zeit in UTC, Entscheidung, Adresse der Person. Wird von „Löschfrist Leads“ mit geleert (in n8n seit 2026-12-22) |
| `Prüfung Notiz` | langer Text | nur Menschen | freie Notiz; kann Personendaten enthalten und wird von „Löschfrist Leads“ mit geleert (in n8n seit 2026-12-14) |
| `Prüfung Gründe` | langer Text | `lead-core` | Prüfgründe, die die letzte Freigabe abdeckt, einer je Zeile; nicht von Hand ändern |

Regeln:

30. **Freigeben** heißt: ein Mensch setzt `Prüfung Entscheidung` = `freigegeben`. Eine Automation in Airtable setzt daraufhin `Eligibility Status` = `eligible` und `Wählbar` = an (ADR-0029 Punkt 6; Weg A, Entscheidung von Denis am 2026-12-10, 16:21 Uhr). Alle anderen Sperren aus Regel 2 und der Kill-Switch gelten weiter. **Ablehnen** heißt: `Prüfung Entscheidung` = `abgelehnt`; die Automation setzt `Wählbar` = aus, `blocked` setzt `lead-core` beim nächsten Lauf.
    **Im Dashboard** (#288, `dashboard/src/review.ts`) schreibt der Worker diese Felder selbst in einem Aufruf, ohne die Automationen, und nur bei `needs_review`. Vor einer Freigabe liest er dafür auch `Firma (Datensatz)` und `Firmen.DNC`.
31. **`lead-core` beachtet die Entscheidung** (`applyReviewDecision`, ab `2026-12-10.12`): Eine Freigabe hebt `needs_review` nur für die Gründe auf, die beim Klick in `Eligibility Gründe` standen. Sie werden in `Prüfung Gründe` festgehalten; verschwindet ein Grund oder wird der Lead hart gesperrt, wird dort gestrichen, und landet der Lead später wieder in der Prüfung, braucht es einen neuen Klick. Eine Freigabe, die älter ist als der letzte Lauf und zu der nichts festgehalten ist, zählt nicht. Kommt ein Grund dazu, den die Freigabe nicht abdeckt, geht der Lead zurück auf `needs_review` und `Prüfung Entscheidung` wird geleert, damit ein neuer Klick zählt. `blocked` und DNC hebt eine Freigabe nie auf. `abgelehnt` hält den Lead auf `blocked` (Grund `review_rejected`), solange der Wert steht.
32. **Frisch oder alt:** Eine Entscheidung gilt als frisch, wenn `Prüfung am` nach `Geprüft am` liegt. `Prüfung am` darf deshalb nicht durch ein Feld ersetzt werden, das jemand von Hand pflegt.
33. `lead-core` setzt `Wählbar` weiterhin nie. Solange die Fassung in n8n älter ist als `2026-12-10.12`, überschreibt ein Lauf von „Leads aus Firmen“ eine Freigabe wieder mit `needs_review`; `Wählbar` bleibt dann an, der Dispatcher wählt den Lead aber nicht (er verlangt `eligible`).

Automationen in Airtable (angelegt am 2026-12-10 zwischen 16:21 und 16:25 Uhr, als Entwurf; **ausgeschaltet**, bis Denis sie in Airtable einschaltet):

| Automation | ID | Wenn | Dann |
| --- | --- | --- | --- |
| StepSales – Prüfung: Freigabe | `wflvIG3GWI3jLuswv` | `Prüfung Entscheidung` = `freigegeben` und `Eligibility Status` = `needs_review` und `DNC` aus | `Eligibility Status` = `eligible`, `Wählbar` = an |
| StepSales – Prüfung: Freigabe nach Ablehnung | `wflmEIM6tEJACNGeQ` | `Prüfung Entscheidung` = `freigegeben` und `Eligibility Status` = `blocked` und `Eligibility Gründe` enthält `review_rejected` und `DNC` aus | wie oben |
| StepSales – Prüfung: Ablehnung | `wfl606WX5myR3C5pj` | `Prüfung Entscheidung` = `abgelehnt` | `Wählbar` = aus |

`review_rejected` schreibt `lead-core` nur, wenn allein die Ablehnung sperrt. Darauf verlässt sich die zweite Automation: Eine harte Sperre hebt sie nie auf. Die Automationen fragen nicht nach; die Nachfrage aus ADR-0029 gibt es erst bei den Knöpfen im Dashboard. Nicht live getestet.

Annahmen von Claude, nicht einzeln entschieden: Namen und Typen der fünf Felder; drei Automationen statt einer (der Filter kennt keine verschachtelten Bedingungen); das fünfte Feld `Prüfung Gründe` (im Ticket standen vier); dass „Ablehnen“ `Wählbar` ausschaltet.

## Rechnungsanschrift am Lead (ADR-0025, Issues #144, #145)

Angelegt am 2026-12-07, 13:10 Uhr (Europe/Sarajevo; „bestätige“ des Owners im Chat für Schritt 1 von #145). `schema.json` enthält die Feld-IDs. Alle fünf Felder sind leer: Kein Workflow in n8n schreibt sie, solange „Agent-Tools“ nicht übernommen ist.

| Tabelle | Feld | Feld-ID | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- | --- |
| Leads | `Rechnungsempfänger` | `fldiauEe99jy8Cyfq` | einzeiliger Text | Agent-Tools (`save_billing_address`) | Firmenname mit Rechtsform, wie er auf der Rechnung steht |
| Leads | `Rechnung Straße` | `fldAJFI7cS5acBUl7` | einzeiliger Text | Agent-Tools | Straße und Hausnummer |
| Leads | `Rechnung PLZ` | `fldCdCIgFbH9nRIcT` | einzeiliger Text | Agent-Tools | fünf Ziffern; Text, damit führende Nullen bleiben |
| Leads | `Rechnung Ort` | `fldt39x9qLaEfHJVC` | einzeiliger Text | Agent-Tools | Ort |
| Leads | `Rechnungsanschrift bestätigt am` | `flddzjW8uW88a16TC` | Datum mit Uhrzeit (Europe/Berlin, 24 h) | Agent-Tools | Zeitpunkt der Bestätigung im Gespräch |

23. **Rechnungsanschrift:** Nur im Gespräch bestätigte Angaben stehen in diesen Feldern. `Firmen.Straße`, `PLZ` und `Ort` bleiben der Vorschlag aus der Anzeige und werden nicht überschrieben. „Zahlung“ legt keine Rechnung an, solange Straße, PLZ oder Ort fehlen (`billing_address_missing`). Die Felder sind keine Wählsperre.

## Angebot aus Kanälen (#136 Schritt 5)

Angelegt am 2026-12-08 („bestätige“ von Adel im Chat); `schema.json` nachgezogen. Die Felder sind leer: n8n schreibt sie erst nach der Übernahme von „Agent-Tools“. Airtable hat in `Kanäle` das Gegenfeld `Angebote` (`fldxPJOVSqh32AkxO`) angelegt.

| Tabelle | Feld | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- |
| Angebote | `Kanäle` (`flduGxPOKGpBLGTCI`) | Link zu `Kanäle`, mehrere | Agent-Tools (`create_offer` mit `kanal_ids`) | welche Kanäle das Angebot enthält |
| Angebote | `Positionen` (`fldkt3ubmYJ87wQVX`) | langer Text | Agent-Tools | JSON `[{kanal_id, name, laufzeit_tage, preis_netto}]`: Verkaufspreise zum Zeitpunkt des Angebots. Mail (`offer_v1`) und Rechnung („Zahlung“: eine Position je Kanal, Rabatt als Minus-Position) lesen nur dieses Feld, nie den aktuellen Katalog. Kein Einkaufspreis. |

24. **Nur Kanäle:** Neue Angebote haben `Kanäle` und `Positionen`; `create_offer` nimmt nur `kanal_ids` und lehnt `package_id` mit `package_not_supported` ab (#440). Das alte Feld `Angebote.Paket` ist nur noch Altbestand.

## Onboarding und Monitoring (ADR-0018, ADR-0019, angelegt 2026-12-01, Issue #61)

**Abfrageliste** – Felder: `Frage` (Primärfeld), `Reihenfolge`, `Typ`, `Pflicht`, `Aktiv`, `Hilfetext`, `Auswahloptionen` (nur für Typ `auswahl`, eine Option je Zeile), `Platzhalter`.

**Fehler-Log** – Felder: `Kurztext` (Primärfeld), `Zeit`, `Stufe`, `Quelle`, `Workflow`, `Meldung`, `Lead-ID`, `Call-ID`, `Ausführungs-ID`, `Alert gesendet`, `Erledigt`, `Erledigt von`, `Testdaten`, `Geschrieben am`.

Regeln:

14. **Abfrageliste gehört dem Owner:** Er pflegt die Zeilen direkt in Airtable. Workflows lesen nur Zeilen mit `Aktiv` = an, sortiert nach `Reihenfolge`, und kennen keine einzelne Frage beim Namen.
15. **Platzhalter sperrt den Echtbetrieb:** Solange eine aktive Frage `Platzhalter` = an hat, gibt es kein Onboarding für Leads ohne `Testdaten` (wie Regel 3).
16. **Fehler-Log ohne Links:** `Lead-ID` und `Call-ID` sind Textfelder. Ein Log-Eintrag darf im Fehlerfall nie an einer ungültigen Verknüpfung scheitern.
17. **Fehler-Log ohne Geheimnisse:** keine Secrets, keine Gesprächsinhalte, keine Kontaktdaten von Leads; nur IDs.

**Person will einen Menschen sprechen (#637, 2026-12-22, in n8n übernommen, „Agent-Tools“ inaktiv):** kein neues Feld und kein neuer Auswahlwert. Merkmal am Lead ist `Fehlernotiz` mit „Person möchte einen Menschen sprechen“, solange `Wählbar` aus ist; das schaltet nur ein Mensch wieder ein. „Agent-Tools“ schreibt dazu einen Eintrag je Lead ins `Fehler-Log` (`Kurztext` = „Person möchte einen Menschen sprechen · <Lead-ID>“, Stufe `error`). Bei einem neuen Wunsch oder einem späteren Sperrwunsch überschreibt es ihn und setzt `Alert gesendet` und `Erledigt` zurück. Der Text der `Fehlernotiz` darf deshalb erst weg, wenn der Kollege angerufen hat. Ablauf: [`pilot-ablaeufe.md`](../docs/runbooks/pilot-ablaeufe.md), Abschnitt 7.

18. **Das Dashboard liest per Feldname** (wie n8n, Regel aus dem Kopf dieser Datei). Wer eines dieser Felder umbenennt, ändert `dashboard/src/airtable.ts` im selben PR:

    | Tabelle | Felder |
    | --- | --- |
    | Config | `Schlüssel`, `Wert` |
    | Kanäle | `Kanal`; in der Formel `Aktiv`, `Einkauf netto`, `Listenpreis SC`, `Verkaufspreis netto` (#219, #460) |
    | Leads | `Firma`, `Status`, `Nächster Schritt`, `Rückruf am`, `Wählbar`, `DNC`, `Telefon` (nur „wählbar“ und eine Gruppen-Nummer für doppelte Nummern, die Nummer selbst nicht), `Telefon normalisiert` (ebenso, seit #524), `Eligibility Status`, `Eligibility Gründe`, `Geprüft am`, `Prüfung Entscheidung` (alle drei seit #288), `Firma (Datensatz)`, `Firmen-Schlüssel` (beide seit #787, für die Firmensperre), `Versuche`, `Letzter Versuch`, `Nächster Versuch`, `Reserviert bis`, `Slot`, `Fehlernotiz`, `Testdaten` |
    | Anrufe | `Start`, `Ergebnis`, `Agent`, `Testdaten` |
    | Anrufe, zusätzlich seit #313 (Kachel „Gesprächsqualität“) | `LiveKit Session-ID`, `Antwortzeit Median ms`, `Antwortzeit Max ms`, `Antwortzeit Messwerte`, `Antworten Agentin`, `Überlappungen`, `Tool-Fehler`, `Tool-Ausfälle` |
    | Angebote | `Status`, `Endpreis`, `Gültig bis`, `Testdaten` |
    | Zahlungen | `Status`, `Betrag erwartet`, `Betrag erhalten`, `Testdaten` |
    | Fehler-Log | alle außer `Erledigt von`, `Ausführungs-ID`, `Geschrieben am` |
    | Leads, zusätzlich seit #212 | `Kampagne` |
    | Kampagnen (seit #212; für die Seite „Kampagnen“ seit #222 alle Kampagnen) | `Kampagne`, `Kampagnen-ID`, `Status`, `Start`, `Ende`, `Priorität`, `Anteil Leitungen %`, `Tageslimit Anrufe`, `Rechtsgrundlage`, `Testdaten` |
    | Anrufe, zusätzlich seit #222 (Seite „Kampagnen“, Historie eines Leads) | `Kampagne`, `Lead`, `Dauer Sek`, `Typ` |
    | Seit #524 für „jetzt wählbar“ wie im Dispatcher (Übersicht) | Anrufe: `Kampagne` (Tageslimit je Kampagne). Kampagnen: `Produkt`, `Ziel`, seit #243 `Rufnummer`, `SIP-Trunk` (nur Prüfung der Pflichtangaben wie `campaignOk`; der Inhalt wird nicht behalten) |
    | Angebote, zusätzlich seit #222 | `Kampagne`, `Lead` |
    | Zahlungen, zusätzlich seit #222 | `Angebot`, `Lead` |
    | Aktionen (seit #222) | `Aktion`, `Kampagne`, `Aktiv`, `Prozent`, `Art`, `Gilt für`, `Gültig von`, `Gültig bis` |
    | Lead-Regeln (seit #222) | `Regel`, `Kampagne`, `Aktiv`, `Scraping aktiv`, `Lieferant`, `Quellen`, `Anzeige Alter von Tage`, `Anzeige Alter bis Tage`, `Limit Anzeigen je Lauf`, `Kostendeckel USD je Lauf`, `Kostendeckel USD je Monat`, `Zeitplan` |
    | Quell-Läufe (seit #222) | `Quelle`, `Provider`, `Status`, `Gestartet`, `Beendet`, `Anzeigen gelesen`, `Anzeigen gültig`, `Anzeigen vorhanden`, `Kosten USD`, `Kostendeckel USD`, `Credits geplant`, `Credits umgelegt`, `Credits verbraucht`, `Topf`, `Kampagne`, `Fehler`, `Testdaten` |
    | Berufsgruppen-Berichte (seit #284, Seite „Berufsgruppen“) | `Bericht`, `Erstellt am`, `Datenstand Indeed`, `Indeed veraltet`, `Kurzfassung`, `TheirStack-Credits` |
    | Suchbegriff-Vorschläge (seit #284) | `Begriff`, `Art`, `Lead-Regel`, `Berufsgruppe`, `Begründung`, `Kennzahlen`, `Datenstand`, `Status`, `Verfällt am`, `Entschieden am`, `Umgesetzt am`. Nicht gelesen: `Entschieden von`, `Notiz` |
    | Lead-Regeln, zusätzlich seit #284 | `Suchbegriffe` |
    | Zahlungen, zusätzlich seit #233 (Stripe-Gebühr im Monat) | `Bezahlt am` |
    | Quell-Läufe, Seite „Kampagnen“ seit #233 (Kosten je Lead, Budget; eigene Abfrage) | `Provider`, `Gestartet`, `Kosten USD`, `Credits verbraucht`, `Kampagne`, `Testdaten` |
    | Config, Schlüssel seit #233 | `kosten_*`, `budget_*` (Abschnitt „Config-Schlüssel“); nur diese und die Schlüssel für den Wählzustand verlassen die Abfrage |

    Die Zeilen mit „zusätzlich“ ergänzen die Zeile derselben Tabelle weiter oben. `dashboard/test/pages-worker.test.ts` prüft, dass jedes Feld, das das Dashboard liest oder in einer Formel nennt, in `schema.json` steht.

    Das Dashboard hat einen eigenen Token nur mit Leserecht (`data.records:read`) und schreibt nie.

Stand 2026-12-24 (#72): Die Abfrageliste enthält 11 Zeilen: die zehn freigegebenen Fragen, aktiv, und die alte Frage nach der Rechnungsadresse, `Aktiv` = aus. Bei allen steht `Platzhalter` noch auf an, damit das Formular für echte Kunden bis zum Go-Live (#180) gesperrt bleibt. Wortlaut: [`abfrageliste-entwurf.md`](../docs/runbooks/abfrageliste-entwurf.md).

## Gesprächsqualität je Anruf (#313)

**Die acht Felder in `Anrufe` sind in Airtable am 2026-12-24 angelegt** („bestätige“ von Adel); n8n, Agent und Dashboard sind noch nicht nachgezogen. Geschrieben werden sie nur von „Agent-Tools“ (`report_call_quality`, aufgerufen vom Agent-Code am Gesprächsende, kein Modell-Tool), gelesen vom Tagesbericht und vom Dashboard (`/api/quality`). Es sind nur Zahlen und die LiveKit-Session-ID, keine Gesprächsinhalte und keine Personendaten.

| Feld | Typ | Inhalt |
| --- | --- | --- |
| `LiveKit Session-ID` | Text | Raum-ID der LiveKit-Session (`RM_…`, aus dem Session-Bericht `room_id` = `ctx.job.room.sid`); nur dieses Format wird übernommen. Ersetzt das bisherige Herauskopieren der Session-ID für den Coach. |
| `Antwortzeit Median ms` | Zahl | Median der `e2e_latency` je Antwort in Millisekunden (aus Sekunden umgerechnet und gerundet). **Leer ohne Messwert, nicht 0.** |
| `Antwortzeit Max ms` | Zahl | Größte `e2e_latency` einer Antwort in Millisekunden. **Leer ohne Messwert, nicht 0.** |
| `Antwortzeit Messwerte` | Zahl | Zahl der Antworten mit `e2e_latency`. Eine Begrüßung oder Folgeantwort ohne neue Nutzeräußerung hat keinen Wert. |
| `Antworten Agentin` | Zahl | Zahl der Assistant-Nachrichten im Session-Bericht. |
| `Überlappungen` | Zahl | Wie oft die Person zu sprechen beginnt, während die Agentin spricht (aus `user_state_changed`/`agent_state_changed` gezählt). Eine Überlappung ist keine bewiesene Unterbrechung: GPT-Live wertet Dazwischenreden im SDK nicht als Unterbrechung. |
| `Tool-Fehler` | Zahl | Zahl der `FunctionCallOutput` mit `is_error = true` im Session-Bericht, auch fachliche Ablehnungen. |
| `Tool-Ausfälle` | Zahl | `CallState.tool_failures`: Ein Tool-Aufruf erreichte n8n nicht (Webhook nicht erreichbar oder technischer Fehler nach Wiederholung). |

**Median und Maximum je Rolle im Tagesbericht und im Dashboard** werden aus den Anruf-Medianen bzw. Anruf-Maxima gebildet (Median der Anruf-Mediane; größtes Anruf-Maximum), die Zahl der Messwerte ist die Summe der `Antwortzeit Messwerte`. Das 95. Perzentil je Anruf entfällt bewusst (#313-Kommentar); sinnvoll ist es erst je Kampagne.

## Dispatcher: Reservierung mit Kennung (ADR-0020, Issue #59)

Angelegt am 2026-12-02 (Freigabe des Owners, #106), Feld-ID `fldGJ57Jp0pc9xHeb`:

| Tabelle | Feld | Typ | Geschrieben von | Zweck |
| --- | --- | --- | --- | --- |
| Leads | `Reservierung` | einzeiliger Text | Dispatcher („Verify and reserve“) | Kennung des Laufs, der den Lead reserviert hat (= Call-ID des geplanten Anrufs) |

19. **Wählen nur mit eigener Kennung:** Der Dispatcher schreibt beim Reservieren `Reservierung`, wartet, liest alle Leads mit `Reserviert bis` in der Zukunft und wählt nur Leads, die noch seine Kennung tragen und, älteste Reservierung (`Letzter Versuch`) zuerst, innerhalb der Leitungszahl liegen ([ADR-0020](../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)). Das Feld wird nie geleert; es zählt nur zusammen mit `Reserviert bis`.

Das Feld wurde vor der Übernahme des Dispatchers nach n8n angelegt; `schema.json` enthält die Feld-ID. Es ist bei allen Leads leer, solange der Dispatcher nicht läuft.

## Kanäle (Katalog statt Pakete, Issue #136, angelegt 2026-12-04)

Tabelle `Kanäle` (tblRCiOn7gjjChedo). Quelle: Stellencockpit, nur intern; der Agent nennt nie Einkaufspreise.

| Feld | Typ | Zweck |
|---|---|---|
| Kanal | Text (primär) | Name des Kanals oder Bundles |
| Art | Single select | Basis, Jobbörse, Social Media, Programmatic, Regional, Fachportal, Bundle |
| Laufzeit Tage | Zahl | Laufzeit der Schaltung |
| Einkauf netto | Währung | Unser Einkauf bei Stellencockpit |
| Listenpreis SC | Währung | **Marktpreis** (#460): Listenpreis laut Stellencockpit. Geht nur mit `Config.kanal_listenpreis_nennen` = `true` als „Listenpreis des Anbieters“ an die Agentin (ADR-0038, Entscheidung Denis 2026-12-22) |
| Verkaufspreis netto | Währung (`fldatrPgNKc07i9Ub`) | **Preis, zu dem die Agentin verkauft** (#460). Darunter nur mit `Max Rabatt %`. Angelegt 2026-12-16 („bestätige“ Denis), Werte trägt Denis ein |
| Rabatt zum Marktpreis % | Formel (`fldruJnDwaEPKCKRW`) | Nur Anzeige: `ROUND((1 − Verkaufspreis netto / Listenpreis SC) × 100, 1)`, leer ohne beide Preise. Kein Abschlag; n8n liest das Feld nicht. Angelegt 2026-12-16 |
| Max Rabatt % | Zahl, eine Nachkommastelle (`fldNEV9aLxipn105W`), angelegt am 2026-12-22, 18:39 Uhr (Freigabe Denis, Chat, 18:23 Uhr), noch ohne Werte | Obergrenze für den Rabatt auf diesen Kanal; ohne Rabatt der Kampagne (`Aktionen.Prozent`) gibt es keinen (#460, Entscheidung Denis 2026-12-24). 10 = 10 %, **nicht** als Prozentfeld anlegen (0,1 hieße dann 0,1 %). Leer, 0, nicht lesbar oder außerhalb 0–100 = kein Rabatt. Nie unter `Einkauf netto`: Läge der eingetragene Rabatt darunter, gibt es auf diesen Kanal keinen Rabatt (kein abgeleiteter Wert, sonst ließe sich der Einkauf ausrechnen). Bei mehreren Kanälen im Angebot gilt der kleinste Wert |
| Enthält | Text | Leistungsumfang |
| Empfehlen wenn | Text | Regel für die Empfehlung |
| Pitch (1 Satz) | Text | Satz für den Agenten |
| Aktiv | Checkbox | Nur aktive Kanäle werden angeboten |
| Notiz | Text | Quelle und Datum |
| Leistungen | Text, mehrzeilig (`fldaVxEUmviiMuCNv`) | Was der Kanal enthält, **für das Gespräch** (#438, ADR-0038). Eine Tatsache je Zeile, höchstens 5 Zeilen, als gesprochener Satzteil. Keine Vergleiche, keine Wirkungsversprechen, keine Preise. Geht als Liste `leistungen` an die Agentin und seit #627 (Quelltext) in die Kundenmail „Unterlagen“; `Enthält` bleibt interne Notiz |
| Quelle Inhalt | URL (`fldXHKbYAa3MiUwjJ`) | Seite des Anbieters oder Produktblatt, aus dem `Leistungen` stammt. Liest kein Workflow |
| Geprüft am | Datum (`fldeiWULtln8MfsJx`) | Wann `Leistungen` zuletzt gegen die Quelle gelesen wurde. Liest kein Workflow |
| Marketing-Aussagen | Link → `Marketing-Aussagen` (`fld0oCZnbrTdjoiYU`) | Gegenfeld; entstand mit dem Link `Marketing-Aussagen.Kanäle` |

198 Einträge, 11 aktiv (Stand 2026-12-07). **Testpreise im Piloten** (Entscheidung Denis, 2026-12-16, #460): Bei allen 11 aktiven Kanälen stehen `Listenpreis SC` = 3.500 € und `Verkaufspreis netto` = 3.000 € (Rabatt zum Marktpreis 14,3 %). Die Werte sind absichtlich gleich und hoch, damit sie in Angebot, Rechnung und Zahlungslink sofort als Testwerte erkennbar sind; mit ihnen ist jeder aktive Kanal anbietbar. Echte Preise trägt Denis vor dem Echtbetrieb ein. Die früheren Werte von `Listenpreis SC` stehen in #460 (Kommentar vom 2026-12-16). Seit #460 (Entscheidung Denis, 2026-12-16): Preis = `Verkaufspreis netto`, genau so wie eingetragen; n8n rechnet nichts. Angeboten wird ein Kanal nur mit `Aktiv`, `Einkauf netto` > 0, `Listenpreis SC` > 0 und `Verkaufspreis netto` ≥ `Einkauf netto`. Bis #460: Verkaufspreis = `Einkauf netto` × (1 + `Config.aufschlag_prozent`/100), aufgerundet auf volle Euro; berechnet nur in n8n (`kanaele_empfehlen`). Kanäle ohne Einkaufspreis (0 € oder leer) werden nie angeboten.

### Kanal-Wissen: weitere Felder und `Empfehlungsregeln` (ADR-0038, Schritte B und C) – Vorschlag, in Airtable noch nicht angelegt

**Am 2026-12-22 ist nichts davon angelegt;** das Anlegen braucht ein eigenes „bestätige“. Darum stehen die Felder nicht in `schema.json`; die IDs kommen nach dem Anlegen dorthin. Der Quelltext (`kanaele_empfehlen`, `kanal_suchen` in „Agent-Tools“) läuft ohne sie: Die Lese-Nodes auf `Kanäle` haben keine Feldliste, ein fehlendes Feld zählt als leer.

Neue Felder in `Kanäle`:

| Feld | Typ | Zweck |
|---|---|---|
| Aliasse | Text, mehrzeilig | Andere Namen und Schreibweisen für `kanal_suchen`, einer je Zeile |
| Berufsfelder | Mehrfachauswahl | Für welche Berufsfelder der Kanal passt. Werte: `pflege_soziales`, `medizin_praxis`, `handwerk_bau`, `produktion_instandhaltung`, `technik_ingenieure`, `it`, `logistik_lager`, `gastro_hotel`, `handel_kundenservice`, `buero_kaufmaennisch`, `vertrieb`, `ausbildung`, `sonstiges`, `alle` |
| Region | Single select | `bundesweit`, `regional`, `oesterreich`, `schweiz`. Ausgewertet wird nur `regional`: Der Kanal wird nur bei passendem Ort empfohlen |
| Gebiet | Text | Nur bei `regional`: Orte oder Bundesländer, durch Komma getrennt. PLZ-Bereiche werden noch nicht ausgewertet |
| Bestandteile | Link → `Kanäle`, mehrere | Nur bei Bundles: die enthaltenen Einzelkanäle |
| Alternative | Link → `Kanäle`, einer | Welcher Kanal genannt wird, wenn dieser nicht anbietbar ist. Leer: n8n wählt über die Empfehlung |

Neue Tabelle `Empfehlungsregeln` (eine Zeile = für diesen Kundentyp diese Kanäle in dieser Reihenfolge). Nach dem Anlegen kommt ihre Tabellen-ID in `Config.empfehlungsregeln_tabelle`; vorher liest sie kein Workflow.

| Feld | Typ | Zweck |
|---|---|---|
| Regel | Text (primär) | Name; ohne Namen zählt die Regel nicht |
| Berufsfeld | Single select | Werte wie `Kanäle.Berufsfelder`; Pflicht, sonst zählt die Regel nicht |
| Region | Single select | `egal`, `bundesweit`, `regional`; leer = `egal` |
| Dringlichkeit | Single select | `egal`, `niedrig`, `mittel`, `hoch`; leer = `egal` |
| Budget bis | Währung | Optional. Gilt nur, wenn ein Budget genannt ist und höchstens so hoch ist |
| Kanal 1, Kanal 2, Kanal 3 | je ein Link → `Kanäle` | Reihenfolge der Vorschläge |
| Begründung | Text | Ein gesprochener Satz, warum Kanal 1 passt (`warum`, höchstens 200 Zeichen). Keine Zahlen |
| Quelle | Text | Beleg mit Datum. Liest kein Workflow |
| Kampagne | Link → `Kampagnen` | Optional; leer = alle Kampagnen |
| Aktiv | Checkbox | Freigabe durch Denis |
| Priorität | Zahl | Entscheidet bei gleich genauen Regeln, kleinste zuerst; leer zählt als 999 |

### `Marketing-Aussagen` (ADR-0038, Issue #438)

**In Airtable angelegt am 2026-12-21 gegen 14:15 Uhr (Europe/Sarajevo)** nach „bestätige“ von Adel im Chat: Tabelle `Marketing-Aussagen` (`tbldRL9ECYi3fxhWK`, 10 Felder) und in `Kanäle` die Felder `Leistungen`, `Quelle Inhalt`, `Geprüft am` sowie das Gegenfeld `Marketing-Aussagen`. **Befüllt am 2026-12-22, 18:37 Uhr** (Freigabe Denis, Chat, 18:36 Uhr): `Leistungen`, `Quelle Inhalt`, `Geprüft am` und neuer Pitch bei allen 11 aktiven Kanälen, dazu zwei aktive Aussagen (StepStone Pro und Pro Plus: bis zu 700 Partner-Jobbörsen; salesjob.de: nur Vertrieb). Im Betrieb liest sie noch kein Workflow: Der Quelltext von „Agent-Tools“ ist nicht nach n8n übernommen (`n8n/workflows/README.md`).

```
Kanäle ──< Marketing-Aussagen      (eine Aussage kann für mehrere Kanäle gelten)
```

Eine Zeile ist eine Aussage, die die Agentin sagen darf (Entscheidung Denis, 2026-12-15: Marketing-Aussagen und Herstellerangaben nur aus dieser Tabelle, mit Quelle).

| Feld | Typ | Zweck |
|---|---|---|
| Aussage | Text (primär, `fld7KCZEOZG5KgjwU`) | Der Satz, wie er gesagt werden darf, ohne Quellenangabe davor. Zahlen als Ziffern |
| Kanäle | Link → `Kanäle`, mehrere (`fldITFjGLBEgwb1Iw`) | Für welche Kanäle die Aussage gilt. Ohne Kanal wird sie nie geliefert. Eine Aussage zu einem Einzelkanal gilt nicht für ein Bundle, das ihn enthält |
| Art | Single select (`fldvto2Jv4PNJbtfW`) | `herstellerangabe` (Behauptung des Anbieters), `slogan` (Werbesatz des Anbieters), `eigene_aussage` (Aussage von StepSales) |
| Quelle Name | Text (`fldhlj7GXkSgNCTQi`) | Wie die Quelle gesprochen heißt, z. B. „StepStone“. Pflicht bei `herstellerangabe` und `slogan` |
| Quelle URL | URL (`fldlhTAt0EBeNSYtK`) | Seite, auf der die Aussage steht. Pflicht bei `herstellerangabe` und `slogan`; muss mit `http://` oder `https://` beginnen |
| Gelesen am | Datum (`fldS1xqLTjX0LzVfY`) | Wann die Aussage dort zuletzt gelesen wurde. Liest kein Workflow |
| Gültig bis | Datum (`fldGcDkw5Q9CsWDI9`) | Optional. Danach wird die Aussage nicht mehr geliefert; der letzte Tag zählt ganz (`Config.timezone`) |
| Aktiv | Checkbox (`fld21od3oJZ3LIDGY`) | Freigabe. Setzt nur Denis |
| Priorität | Zahl (`fldu05TlR10fuVAZo`) | 1 = zuerst. Entscheidet, welche Aussagen bei mehreren geliefert werden; leer zählt als 999 |
| Notiz | Text (`fldiNmZYFJ2T6fIuk`) | Frei, für das Team. Liest kein Workflow |

Regeln in n8n (`kanaele_empfehlen`, Node „Channels result“; fail-closed):

- Geliefert wird eine Aussage nur mit `Aktiv`, nicht leerer `Aussage`, bekannter `Art`, mindestens einem Kanal und nicht abgelaufenem `Gültig bis`; bei `herstellerangabe` und `slogan` zusätzlich nur mit `Quelle Name` und `Quelle URL`. Fehlt etwas, gibt es die Aussage für die Agentin nicht.
- Je Kanal höchstens 2 Aussagen, nach `Priorität`, dann nach Text.
- An die Agentin gehen `text`, `art` und `quelle` (der Name). URL, Daten und Notiz bleiben in Airtable.
- Ist die Tabelle nicht lesbar, liefert das Tool die Kanäle ohne Aussagen.
- `Leistungen`: je Zeile ein Eintrag, Aufzählungszeichen am Zeilenanfang fallen weg, höchstens 5 Einträge; leer = `[]`.

Inhalte und Pitches der 11 aktiven Kanäle stehen seit 2026-12-22, 18:37 Uhr in Airtable (#434, #438). Offen: Prompt-Regel „keine Zahl und kein Vergleich ohne Eintrag in `aussagen`, Herstellerangabe nur mit ‚laut …‘“ (Prompting, ADR-0038 Schritt E). Die drei unbelegten Behauptungen im Bestand (`Enthält` und Pitch von Pro Plus, Pitch von indeed.de) sind ersetzt (in Airtable gelesen am 2026-12-22, 23:52 Uhr); der Pitch geht unverändert an die Agentin.

## Kampagnen (ADR-0028, Issue #209)

Vier Tabellen und zehn Verknüpfungen für das Kampagnen-Modell ([ADR-0028](../docs/adr/0028-kampagnen-modell.md)). **In Airtable angelegt am 2026-12-10 zwischen 01:16 und 01:18 Uhr MEZ** (Freigabe von Denis im Chat, 01:13 Uhr); die Feld-IDs stehen in `schema.json`. Kein bestehender Datensatz wurde geändert. `Leitfäden` und `Aktionen` sind leer; `Kampagnen` und `Lead-Regeln` haben seit dem 2026-12-10, 13:14 Uhr, die Startdatensätze unten. Im Repo liest die Zuordnung in „Leads aus Firmen“ `Kampagnen` und `Lead-Regeln` (#215); der Stand der Übernahme nach n8n steht in `n8n/workflows/README.md`.

```
Kampagnen ─┬─< Leitfäden
           ├─< Lead-Regeln
           ├─< Aktionen >── Kanäle, Pakete
           ├─< Leads
           ├─< Anrufe
           ├─< Angebote >── Aktionen
           └─< Quell-Läufe
```

Feldnamen sind Schnittstelle (siehe oben). Auswahlwerte, die n8n liest, sind klein und ohne Umlaute geschrieben und gleich wie in der Aufnahme-Datei (`docs/kampagnen/`, #244), damit der Import (#245) sie eins zu eins übernimmt.

### `Kampagnen`

Ein Datensatz je Kampagne: Zeitraum, Priorität, Grenzen, Status. Schreibt: Owner (Airtable-Interface, #220); Voice Control setzt Status und Grenzen (#221); Import (#245).

| Feld | Typ | Zweck |
|---|---|---|
| Kampagne | Text (primär) | Name, wie ihn Menschen lesen |
| Kampagnen-ID | Text | Fester Schlüssel aus Großbuchstaben, Ziffern und Unterstrich (3 bis 40 Zeichen). Steht in Dispatch-Metadaten und Logs und ändert sich nie. Ergänzt gegenüber ADR-0028 |
| Status | Single select | Werte: `Entwurf`, `Test`, `Aktiv`, `Pausiert`, `Beendet`. Gewählt wird nur bei „Aktiv“; „Test“ nur mit Testdaten-Leads (CHANGE-RULES) |
| Ziel | Text, mehrzeilig | Was die Kampagne erreichen soll, ein Satz. Ergänzt gegenüber ADR-0028 |
| Produkt | Text, mehrzeilig | Was verkauft wird, zwei Sätze. Kommt in den Kampagnen-Block der Agentin, weil der Basis-Prompt kein Produkt mehr nennt. Keine Preise. Ergänzt gegenüber ADR-0028 |
| Verantwortlich | Text | Ansprechperson für die Kampagne. Ergänzt gegenüber ADR-0028 |
| Start | Datum | Erster Tag, an dem gewählt werden darf |
| Ende | Datum | Letzter Tag; leer = offen |
| Priorität | Zahl | Ganze Zahl, 1 = zuerst. Entscheidet, in welche Kampagne ein Lead kommt, der zu mehreren passt (ADR-0028, Entscheidung 6) |
| Anteil Leitungen % | Zahl | 0 bis 100; Anteil der gleichzeitigen Anrufe (`Config.max_parallel_calls`). Leer = keine eigene Grenze |
| Tageslimit Anrufe | Zahl | Höchstens so viele Wählversuche je Tag. Leer = keine eigene Grenze |
| Rechtsgrundlage | Single select | Werte: `uwg7_b2b_presumed_consent_job_ad`. Gleiche Werte wie `Leads.Rechtsgrundlage`. Leer = es wird nicht gewählt. Ein neuer Wert braucht eine Entscheidung des Owners |
| Inbound-Bezug | Text, mehrzeilig | Worauf sich die Agentin bei einem Rückruf bezieht (#214). Ergänzt gegenüber ADR-0028 |
| Inbound-Hinweise | Text, mehrzeilig | Eine Zeile je Hinweis für eingehende Anrufe (#214). Ergänzt gegenüber ADR-0028 |
| Rufnummer | Text | **Vorschlag #243, in Airtable noch nicht angelegt** (Platzhalter-ID in `schema.json`). Eigene Nummer der Kampagne in E.164 (`+49…`, ohne Leerzeichen): Absendernummer beim Wählen, und ein Rückruf auf diese Nummer gehört zu dieser Kampagne. Leer = gemeinsame Nummer (`Config.anzeigenummer`) |
| SIP-Trunk | Text | **Vorschlag #243, in Airtable noch nicht angelegt.** ID des LiveKit-Outbound-Trunks (`ST_…`), der die Rufnummer trägt. Nur zusammen mit `Rufnummer`: Ist nur eines gesetzt oder ungültig, wird für die Kampagne nicht gewählt |
| Läuft gerade | Formel | Nur Anzeige. n8n rechnet selbst mit `Config.timezone`. Formel ist ein Entwurf und wird beim Anlegen geprüft. Formel: `IF(AND({Status} = 'Aktiv', {Start}, {Start} <= TODAY(), OR(NOT({Ende}), {Ende} >= TODAY())), 'ja', 'nein')` |
| Aufnahme-Datei | Anhang (`fldzLziJ9Z83W5ZcT`) | Importierte Aufnahme-Datei als JSON; schreibt nur der Kampagnen-Import (#245, unten) |
| Testdaten | Checkbox | Wie in den anderen Tabellen |
| Notiz | Text, mehrzeilig | Frei, für das Team |
| Prüfhinweis | Formel (`flduFsauzcNiBXcCX`) | Leer = in Ordnung. Sonst: `Kampagne`, `Produkt`, `Start` oder `Rechtsgrundlage` fehlt, `Kampagnen-ID` fehlt oder ist ungültig (`^[A-Z0-9_]{3,40}$`), `Ende` liegt vor `Start`. Nur Anzeige, sperrt nichts, kein Workflow liest das Feld. Angelegt am 2026-12-24 (#220) |

### `Leitfäden`

Wie die Agentin in einer Kampagne vorgeht; ersetzt die Strategien im Code. Schreibt: Owner (Wortlaut, ADR-0022); Import (#245).

| Feld | Typ | Zweck |
|---|---|---|
| Leitfaden | Text (primär) | Name, zum Beispiel „Multiposting – Indeed“ |
| Einsatz | Single select | Werte: `standard`, `indeed`, `stepstone`, `jobboerse`, `regional`, `karriereseite`, `mehrere_quellen`. Für welchen Fall der Leitfaden gilt. Entspricht den sieben heutigen Strategien; „standard“ gilt, wenn kein anderer passt. Steht in ADR-0028 als „Portal (optional)“; die heutige Auswahl hängt aber auch an Karriereseite und mehreren Quellen |
| Ziel | Text, mehrzeilig | Heute `Strategy.objective` |
| Einstieg | Text, mehrzeilig | Heute `Strategy.opening_angle`. KI-Offenlegung und Marke kommen weiter aus dem Basis-Prompt |
| Fragen | Text, mehrzeilig | Eine Frage je Zeile. Heute `Strategy.questions` |
| Positionierung | Text, mehrzeilig | Heute `Strategy.positioning` |
| Einwände | Text, mehrzeilig | Eine Zeile je Einwand: `Einwand => Antwort`. Heute `Strategy.objections` |
| Verboten | Text, mehrzeilig | Eine Zeile je Verbot. Die vier Verbote für alle Leitfäden (`COMMON_PROHIBITED`) bleiben im Code |
| Rabatt-Modus | Single select | Werte: `nie_als_einstieg`, `aktion_darf_genannt_werden`. Leer = `nie_als_einstieg`, der Standard (AGENTS.md §5). Der zweite Wert erlaubt, eine gültige Aktion schon beim Einstieg zu nennen (Entscheidung Denis, 2026-12-22, #229); ohne gültige Aktion ändert er nichts. **Erst setzen, wenn Agent und Workflows mit diesem Stand laufen** (`n8n/workflows/CHRONIK.md`, „Rabatt-Modus“): Vorher wird der Leitfaden still übergangen oder der Anruf bricht ab |
| Version | Text | Zum Beispiel `2026-12-09.1`. Wird am Anruf festgehalten (`Anrufe.Strategie`, `Anrufe.Prompt-Version`) |
| Status | Single select | Werte: `Entwurf`, `Test`, `Aktiv`, `Archiv`. Nur „Aktiv“ geht an echte Anrufe. Änderung = Prompt-Änderung (CHANGE-RULES) |
| Freigegeben am | Datum | Tag der Freigabe durch den Owner |
| Freigegeben von | Text | Wer freigegeben hat |

### `Lead-Regeln`

Welche Firmen in eine Kampagne kommen und wie gesucht wird; ersetzt die festen Werte in `lead-core.js` (#216; in n8n in „Leads aus Firmen“ seit dem 2026-12-10). Leere oder ungültige Zahlen = Vorgabe aus `lead-core.js`. Ohne Regel gelten die Vorgaben. Global und nicht je Regel änderbar: DNC, frühere Ablehnung, harte Ausschlüsse (rechtsnah, öffentlich, Konzern, Personaldienstleister), Sperrliste, erlaubte Quellen (`SOURCES`), Sprache Deutsch, „aktiv am Rekrutieren“. `Suchbegriffe`, `Region` und die Scraping-Felder liest `lead-core` noch nicht (#204, #205, #217). „Anzeige Alter bis Tage“ gilt für die Zuordnung (Alter der neuesten Anzeige) und für `data_too_old` (zuletzt gesehen); mehr als 14 Tage wirkt nicht, weil „aktiv am Rekrutieren“ ohne das folgende Feld bei 14 Tagen bleibt. **Seit #215 (Entscheidung Denis, 2026-12-11; in n8n in „Leads aus Firmen“ seit dem 2026-12-14, noch kein Lauf):** Steht in „Anrufbar Tage nach Abruf“ eine ganze Zahl von 1 bis 90, zählt das Alter der Anzeige am Tag, an dem sie zuletzt gesehen wurde, statt am Tag der Bewertung, und dieser Wert ersetzt für die Regel beide Fristen nach dem Abruf (`data_too_old` und die 14 Tage von „aktiv am Rekrutieren“). Leer oder ungültig = Verhalten wie bisher. Schreibt: Owner (Airtable-Interface); Voice Control schaltet Scraping (#217, #221); Import (#245).

| Feld | Typ | Zweck |
|---|---|---|
| Regel | Text (primär) | Name der Regel |
| Aktiv | Checkbox | Nur aktive Regeln werden angewendet |
| Quellen | Multi select | Werte: `stellenanzeigen`, `stepstone`, `indeed`. Gleiche Werte wie `Quell-Läufe.Quelle` und `SOURCES` in `lead-core.js` |
| Suchbegriffe | Text, mehrzeilig | Ein Begriff je Zeile. Leer = Berufsfilter aus dem Quelltext |
| Region | Text | Zum Beispiel „bundesweit“ |
| Anzeige Alter von Tage | Zahl | Heute 0 |
| Anzeige Alter bis Tage | Zahl | Heute 30 (`MAX_DATA_AGE_DAYS`) |
| Anrufbar Tage nach Abruf | Zahl (ganz) | So viele Tage nach dem letzten Abruf der Anzeige bleibt ein Lead der Regel anrufbar; 1 bis 90 (`MAX_CALLABLE_DAYS`), leer = Verhalten wie bisher. Seit der Entscheidung vom 2026-12-22 endet die Frist früher, sobald die Anzeige älter ist als „Anzeige Alter bis Tage“ (Quelltext, noch nicht in n8n). **Angelegt am 2026-12-11, gegen 18:10 Uhr** (`fldEW1L1cdkiM36HA`, #215; Freigabe von Denis im Chat). Wert laut Entscheidung von Denis: 30 für Kampagne 1 und 2. Mehr als 14 Tage geht über die bisherige Grenze von „aktiv am Rekrutieren“ hinaus (#229). Wirkt erst, wenn „Leads aus Firmen“ in n8n auf dem Stand von `main` ist |
| Firmengröße von | Zahl | Heute 10 (`SIZE_MIN`) |
| Firmengröße bis | Zahl | Heute 249 (`SIZE_MAX`) |
| Max Anzeigen je Firma | Zahl | Heute 9 (`MAX_POSTINGS_PER_COMPANY`) |
| Zusätzliche Ausschlüsse | Text, mehrzeilig | Ein Ausschluss je Zeile, mindestens 3 Zeichen, verglichen mit dem Firmennamen wie die Sperrliste; Grund `excluded_kampagne`. Die harten Ausschlüsse und die Sperrliste bleiben für alle Kampagnen gleich im Code |
| Scraping aktiv | Checkbox | Aus = für diese Regel wird nichts abgerufen |
| Limit Anzeigen je Lauf | Zahl | Obergrenze je Abruf |
| Kostendeckel USD je Lauf | Währung | Wie `Quell-Läufe.Kostendeckel USD` |
| Kostendeckel USD je Monat | Währung | Summe aller Läufe der Regel im Kalendermonat |
| Zeitplan | Single select | Werte: `manuell`, `taeglich`, `woechentlich`. Wann abgerufen wird |
| Notiz | Text, mehrzeilig | Frei, für das Team |
| Prüfhinweis | Formel (`fldmz5NolYixmNVgF`) | Leer = in Ordnung. Sonst: „Anzeige Alter von Tage“ ohne „bis“, oder „von“ größer als „bis“ (Alter, Firmengröße). Nur Anzeige, sperrt nichts, kein Workflow liest das Feld. Angelegt am 2026-12-24 (#220) |
| Lieferant | Single select | Werte: `apify`, `theirstack`. Über welchen Lieferanten die Regel abgerufen wird; leer zählt als `apify`. Angelegt am 2026-12-10, 13:14 Uhr (`fldbdCSRTIuJi9QQv`, #254). Der Lieferant ist nicht die Quelle (Regel 25) |
| Suchbegriff-Vorschläge | Link → `Suchbegriff-Vorschläge` | Gegenfeld zu `Suchbegriff-Vorschläge.Lead-Regel`, angelegt am 2026-12-10 (`fldfwHHlPkfHqqMNl`, ADR-0031, #205). Wirkt nicht auf die Suche |

### `Aktionen`

Benannte Rabatte mit Zeitraum (ADR-0028, Entscheidung 7). Schreibt: Owner (Airtable-Interface); Import (#245).

| Feld | Typ | Zweck |
|---|---|---|
| Aktion | Text (primär) | Name, zum Beispiel „Weihnachtsrabatt“ |
| Aktiv | Checkbox | Aus = Aktion gilt nicht, auch im Zeitraum |
| Info für die Agentin | Text, mehrzeilig | Was die Agentin zur Aktion sagen darf. Keine Preise; die rechnet n8n |
| Prozent | Zahl | Ganze Zahl: 10 = 10 %, wie in `Config`. Anders als `Angebote.Rabatt` (dort Bruch). Höchster Rabatt für Leads dieser Kampagne; je Kanal gilt der kleinere Wert aus diesem Feld und `Kanäle.Max Rabatt %` (#460). Leer = kein Rabatt |
| Art | Single select | Werte: `verhandlungsrabatt_bis`, `fester_aktionsrabatt`. Beide wirken seit #460 gleich: `Prozent` ist die Obergrenze, die Agentin zieht nichts von selbst ab |
| Gültig von | Datum | Erster Tag |
| Gültig bis | Datum | Letzter Tag. Ein Angebot mit Rabatt gilt höchstens bis hierhin |
| Gilt für | Single select | Werte: `kampagne`, `portal`, `kanal_art`, `kanal`, `angebot`. Ebene. Bei mehreren passenden Aktionen gewinnt die speziellste: kanal, kanal_art, portal, kampagne. `angebot` zählt seit #460 nicht |
| Portal | Text | Nur bei „portal“: Wert wie in `Leads.Quelle Portal` |
| Kanal-Art | Single select | Werte: `Basis`, `Jobbörse`, `Social Media`, `Programmatic`, `Regional`, `Fachportal`, `Bundle`. Nur bei „kanal_art“: gleiche Werte wie `Kanäle.Art` |
| Priorität | Zahl | Ganze Zahl, 1 = zuerst; entscheidet bei gleicher Ebene |
| Notiz | Text, mehrzeilig | Frei, für das Team |
| Prüfhinweis | Formel (`fldaKkSjKQXyplnRg`) | Leer = in Ordnung. Sonst: `Aktion` oder `Kampagne` fehlt, `Prozent` fehlt oder liegt nicht zwischen 1 und 100, `Gültig bis` liegt vor `Gültig von`. Nur Anzeige, sperrt nichts, kein Workflow liest das Feld. Angelegt am 2026-12-24 (#220) |

### Startdatensätze (angelegt 2026-12-10, 13:14 Uhr, Europe/Sarajevo)

Freigabe von Denis im Chat um 13:12 Uhr („ja“ auf die vorgelegte Liste). Angelegt wurden nur die Felder unten; alles andere ist leer und kommt vom Owner (Ziel, Produkt, Start, Rechtsgrundlage, Leitfaden). Namen und IDs der Kampagnen sind ein Vorschlag von Claude aus den Worten des Owners vom 2026-12-09.

| Kampagne | Kampagnen-ID | Status | Priorität | Datensatz |
|---|---|---|---|---|
| Multiposting | `K1_MULTIPOSTING` | Entwurf | 2 | `rec2r6OBbsHsvpVNi` |
| Reposting | `K2_REPOSTING` | Entwurf | 1 | `rec7y5ZatK1u06iyC` |

| Regel | Kampagne | Anzeige Alter von/bis Tage | Limit Anzeigen je Lauf | Datensatz |
|---|---|---|---|---|
| K1 – letzte 7 Tage | Multiposting | leer / 7 | 134 | `recuhZoq07BWQB15C` |
| K2 – 60 bis 90 Tage | Reposting | 60 / 90 | 67 | `rec7EslNiZFTA04D0` |
| K2 – 91 bis 180 Tage | Reposting | 91 / 180 | 67 | `rec2gs7dBnAdbZkTd` |

**Geändert am 2026-12-11, gegen 18:10 Uhr** (Entscheidung und Freigabe von Denis im Chat, #215): „K1 – letzte 7 Tage“ hat jetzt „Anzeige Alter bis Tage“ 14 und „Anrufbar Tage nach Abruf“ 30. „K2 – 91 bis 180 Tage“ hat „Anzeige Alter von Tage“ 90 und „Anrufbar Tage nach Abruf“ 30. „K2 – 60 bis 90 Tage“ ist ausgeschaltet (`Aktiv` und `Scraping aktiv` aus); ihre Werte sind unverändert. Die Namen der Regeln sind nicht geändert und passen bei den ersten beiden nicht mehr zum Inhalt. Vorher gelesen: alle drei Regeln wie in der Tabelle oben.

Bei allen drei Regeln gleich: `Lieferant` = `theirstack`, `Quellen` = `indeed`, `stepstone`, `stellenanzeigen`, `Firmengröße bis` = 249, `Max Anzeigen je Firma` = 9, `Aktiv` und `Scraping aktiv` = an, `Zeitplan` = `manuell`. `Firmengröße von`, `Suchbegriffe`, `Region`, die Kostendeckel und `Zusätzliche Ausschlüsse` sind leer.

- **Limits:** 134, 67 und 67 sind die Aufteilung der 268 Credits, die am 2026-12-10 um 13:01 Uhr bei TheirStack frei waren (Hälfte für Kampagne 1, je ein Viertel für die zwei Fenster von Kampagne 2; Entscheidung des Owners vom 2026-12-10). Das Umlegen freier Credits rechnet der Abruf (#254), nicht Airtable.
- **„Scraping aktiv“ startet nichts.** Es erlaubt nur, dass ein Start die Regel nimmt. Gestartet wird von Hand, im Quelltext seit #217 auch per Webhook und nach Zeitplan (`Zeitplan`, Config `scraping_zeitplan_*`); ein automatischer Start braucht `Config.scraping_enabled = true` und den `Kostendeckel USD je Monat` der Regel ([`n8n/workflows/CHRONIK.md`](../n8n/workflows/CHRONIK.md), „Start, Zeitplan und Kostendeckel“). Regeln einer Kampagne mit `Status` `Pausiert` oder `Beendet` nimmt kein Start.
- **Keine Untergrenze der Firmengröße:** TheirStack gibt die Mitarbeiterzahl oft zu klein an; unter 10 gilt als unbekannt (ADR-0030).
- **Lücke bei Kampagne 1:** Solange die Kampagne `Entwurf` ist, bekommt ein geladener Lead keine Kampagne. Die Zuordnung (#215) prüft das Alter der Anzeige am Tag der Zuordnung; eine Anzeige, die beim Laden 5 Tage alt war, passt später nicht mehr zu „letzte 7 Tage“. Bei Kampagne 2 fallen Anzeigen nahe 180 Tage ebenso heraus. Offen, vor dem Aktivieren von Kampagne 1 zu lösen (Hinweis in #215).
- **Aufnahme-Datei:** `docs/kampagnen/kampagne.schema.json` kennt `Lieferant` nicht. Ein Import (#245) ließe das Feld leer, also `apify`.

### Verknüpfungen

Jede Verknüpfung gibt es auf beiden Seiten; die Gegenfelder heißen wie unten und sind so in Airtable angelegt. In `Leitfäden`, `Lead-Regeln` und `Aktionen` steht `Kampagne` als zweites Feld. n8n schreibt je Link genau einen Datensatz.

| Tabelle.Feld | Zeigt auf | Gegenfeld dort | Zweck |
|---|---|---|---|
| `Leitfäden.Kampagne` | `Kampagnen` | `Leitfäden` | Genau eine Kampagne je Leitfaden |
| `Lead-Regeln.Kampagne` | `Kampagnen` | `Lead-Regeln` | Genau eine Kampagne je Regel |
| `Aktionen.Kampagne` | `Kampagnen` | `Aktionen` | Genau eine Kampagne je Aktion |
| `Aktionen.Kanäle` | `Kanäle` | `Aktionen` | Nur bei „kanal“ |
| `Aktionen.Pakete` | `Pakete` | `Aktionen` | Altbestand: Aktionen werden seit #440 nicht mehr auf Angebote angewendet |
| `Leads.Kampagne` | `Kampagnen` | `Leads` | Genau eine Kampagne je Lead (Entscheidung 6). Gesetzt von „Leads aus Firmen“ (#215, Quelltext; noch nicht in n8n): passende laufende Kampagne mit der höchsten Priorität; ein Lead wechselt jederzeit nach Priorität (Entscheidung Denis, 2026-12-22; Quelltext, noch nicht in n8n) |
| `Anrufe.Kampagne` | `Kampagnen` | `Anrufe` | Vom Dispatcher beim Wählen gesetzt (#212) |
| `Angebote.Kampagne` | `Kampagnen` | `Angebote` | Von `create_offer` gesetzt (#213) |
| `Angebote.Aktion` | `Aktionen` | `Angebote` | Nur noch Altbestand (#213); neue Angebote setzen keine Aktion mehr (#440) |
| `Quell-Läufe.Kampagne` | `Kampagnen` | `Quell-Läufe` | Für welche Kampagne abgerufen wurde (#217) |
| `Suchbegriff-Vorschläge.Lead-Regel` | `Lead-Regeln` | `Suchbegriff-Vorschläge` | Vorschlag zu den Suchbegriffen genau einer Regel (ADR-0031, #205; angelegt 2026-12-10, 15:01 Uhr). Die Tabelle steht im Abschnitt „Berufsgruppen: Vorschläge und Berichte“ |

### Übernahme der heutigen Strategien (#211)

| Strategie im Code | `Leitfäden.Einsatz` |
|---|---|
| `default_v1` | `standard` |
| `indeed_v1` | `indeed` |
| `stepstone_v1` | `stepstone` |
| `jobboard_generic_v1` | `jobboerse` |
| `regional_v1` | `regional` |
| `career_page_v1` | `karriereseite` |
| `multi_source_v1` | `mehrere_quellen` |

`Leads.Strategie` bleibt vorerst bestehen; der Dispatcher wählt den Leitfaden aus Kampagne und `Einsatz` (#212).

### Bewusst nicht in diesem Schritt

- Auftritt: Beide Kampagnen laufen als StepSales (Entscheidung Denis, 2026-12-22).
- Mail-Vorlagen je Kampagne: #231, siehe Abschnitt „Mail-Vorlagen und Follow-ups je Kampagne“ unten (Vorschlag, noch nicht angelegt).
- Eigene Produktliste für Kampagnen ohne Kanal-Katalog: erst mit einer Kampagne, die sie braucht.
- Verknüpfung `Leads.Leitfaden`: nicht angelegt (#215). Der Dispatcher wählt den Leitfaden bei jedem Anruf aus Kampagne und `Leads.Strategie` (#212); ein fester Leitfaden am Lead würde eine neue Version nicht übernehmen.

### Offen und Annahmen

- „Gilt für: angebot“ ist als einzelnes Paket (`Pakete`) angenommen. Der Owner hat „einzelnes Angebot“ nicht näher bestimmt.
- Die Formel `Läuft gerade` hat Airtable beim Anlegen als gültig angenommen; bei den zwei Startdatensätzen (Status `Entwurf`) zeigt sie „nein“, mit einer aktiven Kampagne ausprobiert ist sie nicht, und welchen Tageswechsel Airtable für `TODAY()` nimmt, ist nicht geprüft. Für das Wählen zählt nur die Rechnung in n8n.
- Format der Felder `Fragen`, `Einwände`, `Verboten` (eine Zeile je Eintrag) ist ein Vorschlag; den Leser dafür baut #210 mit Tests.
- Die Base hatte danach 21 Tabellen (seit #205: 23). Die Grenze von 50.000 Datensätzen je Base berührt das nicht (wenige Dutzend Datensätze).
- Datumsfelder sind mit dem Anzeigeformat „local“ angelegt, die Kostendeckel in US-Dollar mit zwei Nachkommastellen, alle Zahlenfelder ohne Nachkommastellen.

`agent/tests/test_kampagnen_schema.py` prüft die Tabellen in `schema.json` gegen `lead-core.js`, `strategies.py`, die Aufnahme-Datei und diesen Abschnitt.

### Kampagnen-Import (#245) – in n8n aktiv

Der Workflow „StepSales – Kampagnen-Import“ (`n8n/workflows/src/kampagnen-import.ts`) schreibt in `Kampagnen`, `Leitfäden`, `Lead-Regeln`, `Aktionen` und `Fehler-Log`. **Er hat nur Testdaten geschrieben** (`TEST_IMPORT_245`, am 2026-12-24 und 2026-12-25 wieder gelöscht). In n8n ist er seit dem 2026-12-25 aktiv. Er braucht ein neues Feld, `Kampagnen.Aufnahme-Datei` (unten). Welches Feld der Datei in welches Airtable-Feld geht: [`docs/kampagnen/README.md`](../docs/kampagnen/README.md), „Was der Import schreibt“. Vertrag: [`docs/contracts/kampagnen-import.md`](../docs/contracts/kampagnen-import.md).

| Tabelle | Schreibt der Import | Setzt der Import fest | Setzt der Import nie |
|---|---|---|---|
| Kampagnen | `Kampagne`, `Kampagnen-ID`, `Ziel`, `Produkt`, `Verantwortlich`, `Start`, `Ende`, `Priorität`, `Anteil Leitungen %`, `Tageslimit Anrufe`, `Inbound-Bezug`, `Inbound-Hinweise`, `Testdaten`, `Notiz` | `Status` = `Entwurf` | `Rechtsgrundlage` |
| Leitfäden | `Leitfaden`, `Kampagne`, `Einsatz`, `Ziel`, `Einstieg`, `Fragen`, `Positionierung`, `Einwände`, `Verboten`, `Rabatt-Modus` | `Status` = `Entwurf` | `Version`, `Freigegeben am`, `Freigegeben von` |
| Lead-Regeln | `Regel`, `Kampagne`, `Quellen`, `Suchbegriffe`, `Region`, `Anzeige Alter von Tage`, `Anzeige Alter bis Tage`, `Firmengröße von`, `Firmengröße bis`, `Max Anzeigen je Firma`, `Zusätzliche Ausschlüsse`, `Limit Anzeigen je Lauf`, `Kostendeckel USD je Lauf`, `Kostendeckel USD je Monat`, `Zeitplan` | `Aktiv` = aus, `Scraping aktiv` = aus | `Lieferant`, `Notiz` |
| Aktionen | `Aktion`, `Kampagne`, `Info für die Agentin`, `Prozent`, `Art`, `Gültig von`, `Gültig bis`, `Gilt für`, `Portal`, `Kanal-Art` | `Aktiv` = aus | `Kanäle`, `Pakete`, `Priorität`, `Notiz` |
| Fehler-Log | `Kurztext`, `Zeit`, `Stufe`, `Quelle`, `Workflow`, `Meldung`, `Ausführungs-ID`, `Erledigt`, `Erledigt von`, `Testdaten` | `Quelle` = `n8n`, `Workflow` = `StepSales – Kampagnen-Import` | – |

- **Protokoll ohne neues Feld:** „wer, wann, welche Datei“ steht im `Fehler-Log` (Stufe `info`, `Erledigt` = an; bei einem Abbruch Stufe `error`, offen) und in `Kampagnen.Notiz`. So protokolliert auch Voice Control (#221). Regel 17 gilt: keine Inhalte der Datei, nur Kennungen, Feldnamen und der Fingerabdruck (SHA-256).
- **`Kampagnen.Notiz`:** Der Import schreibt dort `Import unvollständig: …` und ersetzt den Text am Ende durch `Import abgeschlossen: …`. Er ersetzt nur eine leere Notiz oder seinen eigenen Text, nie die Notiz eines Menschen.
- **Ohne `typecast`:** Der Import legt nie einen neuen Auswahlwert an. `Quellen`, `Einsatz` und `Kanal-Art` prüft er vorher gegen die Werte aus `schema.json`; ein neuer Wert dort braucht einen neuen Lauf des Generators (`n8n/workflows/scripts/gen_lead_quellen.py`).
- **Kein Feld für einen Teil der Datei:** Auftritt, Teile von Produkt, Tests, Erfolg, offene Punkte und die Follow-up-Abstände (Feld nur vorgeschlagen, siehe unten) stehen nur in der angehängten Datei. Liste: `docs/kampagnen/README.md`, „Was danach nur in der Datei steht“.

**Neues Feld, in Airtable angelegt am 2026-12-22, 18:39 Uhr** (`fldzLziJ9Z83W5ZcT`; Entscheidung Denis, 2026-12-22, 13:29 Uhr, #245; Freigabe 18:23 Uhr):

| Tabelle | Feld | Typ | Schreibt | Zweck |
|---|---|---|---|---|
| Kampagnen | `Aufnahme-Datei` | Anhang (`multipleAttachments`) | Kampagnen-Import | Die importierte Aufnahme-Datei als JSON, Name `<Kampagnen-ID>-<16 Zeichen SHA-256>.json`. Einziger Ort für Angaben ohne eigenes Feld. Der Import hängt nur an, er ersetzt und löscht nichts |

Die Feld-ID steht in `schema.json` und im erzeugten Workflow. „Inbound“ und „Follow-up-Sequenz“ lesen `Kampagnen` ohne feste Feldliste und bekommen Name und Adresse des Anhangs in ihre Ausführungsdaten; die Datei kann Geschäftsdaten enthalten (Preise, Rabatte).

### Tagesbericht und Hinweise je Kampagne (#223, in n8n seit 2026-12-14)

Der „Tagesbericht“ liest für die Kennzahlen und Hinweise je Kampagne nur diese Felder (feste Feldlisten, keine Personendaten). Kein neues Feld, keine neue Tabelle. Wer eines dieser Felder umbenennt, ändert `n8n/workflows/src/tagesbericht.ts` im selben PR; `agent/tests/test_n8n_tagesbericht.py` prüft jeden Feldnamen gegen `schema.json`.

| Tabelle | Felder | Wofür |
|---|---|---|
| Kampagnen | `Kampagne`, `Kampagnen-ID`, `Status`, `Ziel`, `Produkt`, `Start`, `Ende`, `Priorität`, `Rechtsgrundlage`, `Testdaten`, `Inbound-Bezug`, `Inbound-Hinweise`, `Rufnummer`, `SIP-Trunk` (#243) | Zustand („läuft“ wie im Dispatcher), Reihenfolge, Hinweise „Kampagne endet bald“ und „Kampagne ungültig“. `Ziel` und `Produkt` nur für die Gültigkeitsprüfung des Dispatchers (`campaignOk`: vorhanden, nicht zu lang) und mit den zwei Inbound-Feldern für die Textversion (#224); ihr Inhalt steht nie im Bericht oder im Fehler-Log |
| Leitfäden (Status `Aktiv` oder `Test`) | dieselben zwölf Felder wie der Dispatcher: `Leitfaden`, `Kampagne`, `Einsatz`, `Ziel`, `Einstieg`, `Fragen`, `Positionierung`, `Einwände`, `Verboten`, `Rabatt-Modus`, `Version`, `Status` | Hinweis „Leitfaden fehlt“ mit derselben Prüfung wie beim Wählen |
| Aktionen (nur `Aktiv`) | `Aktion`, `Kampagne`, `Aktiv`, `Gültig von`, `Gültig bis`, `Info für die Agentin`, `Gilt für`, `Portal`, `Priorität` | Hinweis „Aktion läuft aus“; die letzten vier für „Aktionstext ohne Testlauf“ (#224), der Text steht nie im Bericht |
| Leads (wählbar laut Formel des Dispatchers, ohne Zeitpunkt) | `Kampagne`, `Testdaten`, `Versuche`, `Strategie`; in der Formel dazu `Wählbar`, `DNC`, `Telefon` (nur „vorhanden“), `Eligibility Status`, `Status` | Zahl der wählbaren Leads je Kampagne, Hinweise „Kampagne ohne wählbare Leads“ und „Leitfaden fehlt“ |
| Anrufe, Angebote (zusätzlich zu bisher) | `Kampagne` | Anrufe, Gespräche und Angebote je Kampagne im Zeitraum |
| Zahlungen (zusätzlich zu bisher) | `Angebot` | Zahlung zählt zur Kampagne ihres Angebots (`Angebote.Kampagne`), wie im Dashboard; `Zahlungen` hat kein Feld für die Kampagne |
| Fehler-Log (zusätzlich zu bisher) | `Kurztext`; in der Formel `Workflow` | frühere Hinweise des Berichts wiederfinden |
| Kanäle (höchstens ein Datensatz; #219) | `Kanal`; in der Formel `Aktiv`, `Einkauf netto`, `Listenpreis SC`, `Verkaufspreis netto` (#460) | Testbetrieb erkennen (Regel 3), dieselbe Abfrage wie im Dispatcher. Der Inhalt steht nie im Bericht |
| Anrufe (nur `Testdaten`, mit `Prompt-Version`; #224) | `Typ`, `Kampagne`, `Strategie`, `Prompt-Version`, `Ergebnis`, `Testdaten` | Hinweis „Aktiv ohne Testlauf“: Gibt es zu dem Leitfaden, den echte Leads bekämen, einen Testanruf mit Gespräch? Dazu die drei Hinweise zu den Texten der Kampagne. Kein Gesprächsinhalt, keine Personendaten |

Der Bericht **schreibt** nur ins `Fehler-Log`, per Upsert über `Kurztext` (wie „Alert“), mit `Quelle` = `n8n` und `Workflow` = „StepSales – Tagesbericht“. Er setzt weder `Alert gesendet` noch `Erledigt`. In `Kurztext` und `Meldung` stehen nur Name und ID der Kampagne, Name der Aktion, Datum und Zahlen (Regel 17).

| Hinweis | `Kurztext` (Schlüssel) | Stufe (Vorschlag) | Auslöser, nur für Kampagnen, die heute für echte Leads laufen |
|---|---|---|---|
| Kampagne endet bald | `Kampagne endet bald · <Kampagnen-ID> · <Ende>` | `warn` | `Ende` liegt in höchstens `Config.kampagne_ende_warn_tage` Tagen. Einmal je Kampagne und Enddatum |
| Aktion läuft aus | `Aktion läuft aus · <Datensatz-ID der Aktion> · <Gültig bis>` | `warn` | Aktion `Aktiv`, begonnen, `Gültig bis` in höchstens `Config.aktion_ende_warn_tage` Tagen. Einmal je Aktion und Enddatum |
| Kampagne ohne wählbare Leads | `Kampagne ohne wählbare Leads · <Kampagnen-ID> · <Tag, an dem es auffiel>` | `warn` | kein echter Lead der Kampagne ist wählbar (Testdaten-Leads zählen nicht) |
| Leitfaden fehlt | `Leitfaden fehlt · <Kampagnen-ID> · <Tag, an dem es auffiel>` | `error` | die Kampagne hat keinen gültigen Leitfaden im Status `Aktiv`, oder wählbare Leads haben keinen (Prüfung `pickGuide` des Dispatchers) |
| Kampagne ungültig | `Kampagne ungültig · <Kampagnen-ID> · <Tag, an dem es auffiel>` | `error` | eine Pflichtangabe der Kampagne fehlt oder ist ungültig (Prüfung `campaignOk` des Dispatchers: `Kampagnen-ID`, `Kampagne`, `Produkt`, `Ziel`, `Rufnummer` nur zusammen mit `SIP-Trunk`); der Dispatcher wählt dann keinen ihrer Leads. Die Meldung nennt, welche Angabe betroffen ist, nie ihren Inhalt. Für diese Kampagne entfallen die Hinweise zu Leitfaden und Leads |
| Aktiv ohne Testlauf (#224) | `Aktiv ohne Testlauf · <Kampagnen-ID> · <Einsatz> <Version>` | `warn` | zu einem Leitfaden, den echte Leads heute bekämen (je `Einsatz` die höchste aktive Version, `pickGuide` des Dispatchers), gibt es keinen Anruf mit `Testdaten`, derselben Kampagne, demselben Einsatz (`Anrufe.Strategie`) und derselben `Prompt-Version`, der ein Gespräch war. Ein Hinweis je Leitfaden, einmal je Kampagne, Einsatz und Version. Ob der Testlauf bestanden ist, steht nicht in Airtable ([`docs/kampagnen/STATUS-REGELN.md`](../docs/kampagnen/STATUS-REGELN.md), Abschnitt 5) |
| Kampagnentext, Aktionstext, Rückruf-Text ohne Testlauf (#224, Quelltext, noch nicht in n8n) | `<Titel> · <Kampagnen-ID> · <Kennung>` | `warn` | zur aktuellen Textversion (`k…`, `a…`, `i…`) gibt es keinen Testanruf mit Gespräch; beim Rückruf-Text nur, wenn die Kampagne eigene hat, und nur ein eingehender Testanruf zählt. Einmal je Kampagne und Kennung ([`STATUS-REGELN.md`](../docs/kampagnen/STATUS-REGELN.md), Abschnitte 5 und 6) |

- Ist die `Kampagnen-ID` leer oder ungültig, steht an ihrer Stelle die Datensatz-ID der Kampagne.
- **Keine doppelten Einträge:** Steht ein `Kurztext` schon im Fehler-Log, schreibt der Bericht ihn nicht noch einmal. Bei den drei Hinweisen mit „Tag, an dem es auffiel“ gilt zusätzlich: Solange ein Eintrag dazu offen ist (`Erledigt` aus), entsteht kein neuer, auch nicht an späteren Tagen. Erst wenn jemand `Erledigt` setzt und der Zustand noch oder wieder besteht, schreibt der nächste Bericht einen neuen Eintrag mit dem neuen Tag.
- **Fällt der Anlass weg,** bleibt der Eintrag stehen, bis jemand `Erledigt` setzt, wie bei allen Einträgen im Fehler-Log. Kein Workflow setzt `Erledigt` an einem bestehenden Eintrag. „Kampagnen-Import“ (#245) und „Lead-Quellen (TheirStack)“ legen ihre eigenen Protokollzeilen der Stufe `info` schon mit `Erledigt` = an an, ebenso Voice Control (#221); solche Zeilen sind keine Hinweise des Berichts.
- **Meldung über „Alert“:** „Alert“ meldet wie bisher nur `error` und `critical`, einmal je Eintrag. Von diesen Hinweisen gehen also nur „Leitfaden fehlt“ und „Kampagne ungültig“ als eigene Nachricht raus. Alle stehen jeden Werktag im Tagesbericht, solange sie gelten, und im Dashboard unter den offenen Einträgen.
- **Testbetrieb:** Der Bericht nennt ihn mit Grund, wenn `Config.test_mode` nicht `false` ist, kein Kanal anbietbar ist (Regel 3) oder `Config.anzeigenummer` fehlt, und weist echte Leads dann als „im Testbetrieb nicht gewählt“ aus. Sind die Kanäle nicht lesbar und ist kein anderer Grund bekannt, steht „Testbetrieb unklar“ im Bericht, und wählbare echte Leads tragen den Zusatz „(echte nur, wenn ein Kanal anbietbar ist)“. Der Testbetrieb allein löst keinen Hinweis aus.
- Nicht lesbare Werte erzeugen keinen Hinweis: ein `Ende` oder `Gültig bis`, das kein Datum ist; eine Tabelle, die sich nicht lesen ließ; `Config.timezone` oder `Config.max_attempts`, die nicht lesbar sind.

## Mail-Vorlagen und Follow-ups je Kampagne (ADR-0010, ADR-0028, Issue #231) – Vorschlag, in Airtable noch nicht angelegt

**Vorschlag. Am 2026-12-10 ist nichts davon in Airtable angelegt;** das Anlegen braucht ein eigenes „bestätige“ des Owners oder von Adel. Darum stehen die Felder nicht in `schema.json`; die Feld-IDs kommen nach dem Anlegen dorthin. Der Quelltext zu #231 (noch nicht in n8n, siehe `n8n/workflows/README.md`) liest beide Felder per Name und arbeitet ohne sie wie bisher: Jede Vorlage gilt für alle Kampagnen, und die Abstände kommen aus `Config.fu_abstand_tage`.

```
Kampagnen ──< Mail-Vorlagen        (leer = Vorlage gilt für alle)
```

| Tabelle | Feld | Typ | Gelesen von | Zweck |
|---|---|---|---|---|
| Mail-Vorlagen | `Kampagne` | Link → `Kampagnen` | Mail senden („Render mail“) | Leer = die Vorlage gilt für alle Kampagnen. Gesetzt = die Vorlage gilt nur für Leads dieser Kampagne |
| Kampagnen | `Mail-Vorlagen` | Link → `Mail-Vorlagen` | niemand | Gegenfeld; entsteht automatisch mit dem Link |
| Kampagnen | `Follow-up Abstände Tage` | einzeiliger Text | Follow-up-Sequenz („Plan due follow-ups“) | Drei Zahlen größer 0, streng aufsteigend, mit Komma getrennt, zum Beispiel `3,6,10`: Tage nach dem Versand des Angebots für FU1, FU2 und FU3. Leer oder ungültig = `Config.fu_abstand_tage`; ungültig ist auch eine Reihenfolge wie `10,3,6` oder `3,3,6` und mehr oder weniger als drei Werte (zum Beispiel `3,6,10,14`). Gezählt werden ganze Kalendertage (`Config.timezone`). Ganze Zahlen verwenden: Wie bei `Config.fu_abstand_tage` nimmt der Workflow auch `2.5` an (wirkt wie 3); ein Dezimalkomma geht nicht, weil das Komma die Werte trennt. Gleiche Schreibweise wie `mails.follow_up_abstand_tage` in der Aufnahme-Datei (`docs/kampagnen/`, #244) |

Regeln (im Quelltext zu #231, ohne Nummer, bis die Felder angelegt sind):

- **Vorlage je Kampagne:** „Mail senden“ nimmt je Zweck die aktive Vorlage, in deren `Kampagne` die Kampagne des Leads steht (`Leads.Kampagne`), sonst die aktive Vorlage mit leerem Feld. Eine Vorlage, die nur für eine andere Kampagne gilt, wird nie genommen; gibt es dann keine allgemeine, wird nicht gesendet (`template_missing`). Je Zweck und Kampagne soll genau eine Vorlage aktiv sein.
- **Platzhalter der Aktion:** `{{aktion_name}}`, `{{aktion_prozent}}` und `{{aktion_gueltig_bis}}` kommen aus `Angebote.Aktion`, `Angebote.Rabatt` und `Aktionen.Gültig bis`; Einzelheiten in [`mail-vorlagen.md`](mail-vorlagen.md). Dafür ist kein neues Feld nötig.
- **Beendete Aktion in einer Mail:** Läuft die Aktion eines Angebots nicht mehr (gleiche Prüfung wie im nächsten Punkt), füllt „Mail senden“ die drei Platzhalter der Aktion nicht. Eine Vorlage, die einen davon nutzt, wird dann nicht gesendet (Regel 9). Das gilt für jede Mail, auch für eine, die die Agentin auslöst.
- **Kein Follow-up nach dem Ende der Aktion:** Hat ein Angebot eine Aktion (`Angebote.Aktion`), sendet die Follow-up-Sequenz FU1 bis FU3 nur, solange die Aktion `Aktiv` ist und `Gültig bis` nicht vorbei ist (der letzte Tag zählt ganz, `Config.timezone`). Ist die Aktion nicht lesbar oder steht in `Gültig bis` etwas, das kein Datum ist, wird ebenfalls nicht gesendet. Ein leeres `Gültig bis` heißt: Aktion ohne Ende, die Follow-ups laufen. Angebote ohne Aktion laufen wie bisher.

Reihenfolge beim Anlegen:

1. Zuerst „Mail senden“ und „Follow-up-Sequenz“ aus dem Quelltext nach n8n übernehmen. Die Fassung, die am 2026-12-10 im Repo vor #231 stand, nimmt je Zweck die erste aktive Vorlage, die Airtable liefert, und kennt keine Kampagne: Mit ihr könnte eine Vorlage einer Kampagne an Leads aller Kampagnen gehen.
2. Dann die Felder anlegen. Leere Felder ändern nichts.
3. Erst danach Vorlagen einer Kampagne zuordnen oder Abstände eintragen.

Offen und Annahmen:

- Die Feldnamen sind ein Vorschlag von Claude. Heißt ein Feld anders, muss der Quelltext an einer Stelle je Feld angepasst werden („Render mail“ in `mail-senden.ts`, „Plan due follow-ups“ in `follow-up-sequenz.ts`).
- Der Typ „einzeiliger Text“ für die Abstände folgt `Config.fu_abstand_tage` und der Aufnahme-Datei. Der Import (#245) kann den Wert dann unverändert übernehmen.
- Nach dem Anlegen von `Kampagnen.Follow-up Abstände Tage` und `Kampagnen.Mail-Vorlagen` gehören beide in die Tabelle `Kampagnen` oben und in `LINKS` von `agent/tests/test_kampagnen_schema.py`; der Test verlangt jedes Feld aus `schema.json` in der Doku.
- Absender und Antwort-Adresse je Kampagne (`auftritt.absender_adresse`, `auftritt.reply_to` in der Aufnahme-Datei) sind nicht Teil von #231 und nicht gebaut; es gilt weiter `Config`.
- Was mit einem laufenden Follow-up geschehen soll, wenn die Aktion endet (stoppen oder mit Normalpreis weiter), entscheidet Denis. Gebaut ist „stoppen“.

## Berufsgruppen: Vorschläge und Berichte (ADR-0031, Issue #205)

**In Airtable angelegt am 2026-12-10 zwischen 15:01 und 15:02 Uhr** (Freigabe von Denis im Chat, 15:00 Uhr): `Suchbegriff-Vorschläge` (`tblNHhlFqTheKuzhK`, 16 Felder) und `Berufsgruppen-Berichte` (`tblaOE1GWoLvJMkhw`, 8 Felder), beide leer. Dazu das Gegenfeld `Lead-Regeln.Suchbegriff-Vorschläge` (`fldfwHHlPkfHqqMNl`). Die Feld-IDs stehen in `schema.json`. Im Betrieb liest oder schreibt kein Workflow die beiden Tabellen: „Vorschlag umsetzen“ (`n8n/workflows/src/vorschlag-umsetzen.ts`, seit 2026-12-10) ist seit 2026-12-10 in n8n angelegt (`jfw9JJvg2hwUOhOq`), aber inaktiv und nie gelaufen. Die Base hat damit 23 Tabellen und 383 Felder. Entscheidung und Ablauf: [ADR-0031](../docs/adr/0031-suchbegriffe-vorschlaege-mit-freigabe.md).

```
Berufsgruppen-Berichte ──< Suchbegriff-Vorschläge >── Lead-Regeln
```

### `Suchbegriff-Vorschläge`

Eine Zeile je Vorschlag aus dem Monatslauf. Schreibt: Monatslauf (anlegen), Owner (`Status` auf `angenommen` oder `abgelehnt`), Workflow „Vorschlag umsetzen“ (`umgesetzt`, `verfallen`, Protokollfelder). Liest: Dashboard (#284).

| Feld | Typ | Zweck |
|---|---|---|
| Vorschlag | Text (primär) | Kurztext, zum Beispiel „aufnehmen: Physiotherapeut (K1 – letzte 7 Tage)“ |
| Begriff | Text | Der Suchbegriff, genau so, wie er in die Regel geschrieben wird |
| Art | Single select | Werte: `aufnehmen`, `streichen` |
| Lead-Regel | Link → `Lead-Regeln` | Genau eine Regel; die Kampagne ergibt sich daraus |
| Berufsgruppe | Text | Zum Beispiel „Bau gewerblich“ |
| Indeed-Sektor | Text | Name des Sektors bei Indeed Hiring Lab |
| Begründung | Text, mehrzeilig | Ein bis zwei Sätze |
| Kennzahlen | Text, mehrzeilig | Indeed: Stand und Veränderung; TheirStack: Anzeigen und Firmen; eigene Zahlen. Nur Zahlen, keine Firmen- oder Personennamen |
| Datenstand | Datum | Letzter Datentag der Quellen |
| Bericht | Link → `Berufsgruppen-Berichte` | Der Monatslauf, aus dem der Vorschlag stammt |
| Status | Single select | Werte: `vorgeschlagen`, `angenommen`, `abgelehnt`, `verfallen`, `umgesetzt` |
| Verfällt am | Datum | Anlagedatum plus Frist (`Config`, heute geplant 14 Tage) |
| Entschieden von | Text | Kürzel der Person. Trägt der Owner von Hand ein; der Workflow kann die Person nicht erkennen und lässt das Feld unberührt |
| Entschieden am | Datum mit Uhrzeit | Gesetzt vom Workflow, wenn er die Entscheidung (`angenommen` oder `abgelehnt`) zum ersten Mal liest; ein vorhandener Wert bleibt |
| Umgesetzt am | Datum mit Uhrzeit | Zeitpunkt, zu dem der Begriff in die Regel geschrieben oder aus ihr gestrichen wurde. Der Workflow setzt ihn als Vermerk nach der Prüfung und direkt vor dem Schreiben der Regel, solange der Vorschlag noch `angenommen` ist; bei `angenommen` heißt ein Wert deshalb „Änderung begonnen“, erst mit `umgesetzt` ist sie abgeschlossen. Leer bei `umgesetzt` ohne Änderung (Begriff stand schon in der Regel oder stand nicht darin); für die Grenze je Monat zählen nur Zeilen mit `umgesetzt` und Wert. Nicht von Hand füllen oder leeren |
| Notiz | Text, mehrzeilig | Frei, für das Team. Der Workflow überschreibt nichts; er hängt Zeilen an, die mit `[Automatik]` beginnen (nicht umgesetzt, wartet, ohne Änderung erledigt, verfällt nicht) |

### `Berufsgruppen-Berichte`

Eine Zeile je Monatslauf. Schreibt: Monatslauf. Liest: Dashboard (#284).

| Feld | Typ | Zweck |
|---|---|---|
| Bericht | Text (primär) | Zum Beispiel „2027-01“ |
| Erstellt am | Datum mit Uhrzeit | Zeitpunkt des Laufs |
| Datenstand Indeed | Datum | Letzter Datentag der Indeed-Daten |
| Indeed veraltet | Checkbox | An = letzter Datentag älter als 21 Tage; dann gibt es keine Vorschläge aus Indeed |
| Kurzfassung | Text, mehrzeilig | Drei bis fünf Sätze für das Dashboard |
| Kennzahlen je Sektor | Text, mehrzeilig | JSON: je Sektor Stand, Veränderung zum Vormonat und zum Vorjahr, neu (28 Tage) |
| TheirStack-Credits | Zahl | Im Lauf verbrauchte Credits (nur Zählungen) |
| Suchbegriff-Vorschläge | Link → `Suchbegriff-Vorschläge` | Gegenfeld zu `Bericht`; den Namen hat Airtable vergeben |

### Regeln

29. **Vorschläge wirken nie direkt:** Kein Abruf und kein Workflow liest Suchbegriffe aus `Suchbegriff-Vorschläge`. Wirksam ist nur, was in `Lead-Regeln.Suchbegriffe` steht (leer = Liste aus dem Repo). Dorthin schreibt der Workflow „Vorschlag umsetzen“ nur Zeilen mit `Status = angenommen`, und nur der Owner setzt diesen Status.
30. **„Vorschlag umsetzen“ ändert an einer Regel nur `Suchbegriffe`** und nur für Vorschläge mit `Status = angenommen`, `Art` `aufnehmen` oder `streichen` und genau einer verknüpften Regel. Er nimmt nichts von selbst an und lehnt nichts ab. Direkt vor dem Schreiben liest er die Regel noch einmal und bricht ab, wenn in ihr nicht mehr die Begriffe stehen, mit denen er geplant hat. Reihenfolge im Quelltext: zuerst die Prüfung, dann der Vermerk `Umgesetzt am` am Vorschlag, dann die Regel, zuletzt `Status = umgesetzt`. Scheitert die Prüfung, ist nichts geschrieben. Bricht der Lauf nach dem Schreiben der Regel ab, findet der nächste Lauf den Begriff schon vor, erkennt am Vermerk die eigene Änderung, schließt den Vorschlag ab („Abschluss nachgeholt“) und zählt sie für die Grenze im Monat des Vermerks. Bricht er vor dem Schreiben der Regel ab, setzt der nächste Lauf die Änderung um und den Vermerk neu. In n8n läuft bis zur Übernahme die Fassung ohne Vermerk (Stand 2026-12-10): Dort erledigt der nächste Lauf den Vorschlag ohne Änderung, und die Änderung fehlt in der Zählung.
31. **Ein leeres Feld `Suchbegriffe` bleibt leer, ein gefülltes wird nie leer:** Leer bedeutet „Liste aus dem Repo“. Der Workflow schreibt deshalb nicht in eine Regel ohne eigene Begriffe (sonst gälte statt der Liste aus dem Repo nur der eine neue Begriff) und streicht nie den letzten Begriff (sonst gälte wieder die Liste aus dem Repo). Beides bleibt `angenommen` mit einer Zeile `[Automatik] nicht umgesetzt (…)` in `Notiz` und einer Meldung über den Alert.
32. **Grenzen:** je Kalendermonat höchstens `suchbegriffe_max_aenderungen_monat` Änderungen (was darüber liegt, wartet), je Regel höchstens `suchbegriffe_max_je_regel` verschiedene Begriffe, ein Begriff je Vorschlag (kein Komma, höchstens 80 Zeichen; die 80 sind eine Annahme von Claude). Groß- und Kleinschreibung zählt beim Vergleich nicht. Sollen in einem Lauf derselbe Begriff aufgenommen und gestrichen werden, wird keiner der beiden Vorschläge umgesetzt.
33. **Verfallen:** Ein Vorschlag mit `Status = vorgeschlagen` wird am Tag nach `Verfällt am` (Europe/Berlin) auf `verfallen` gesetzt. Fehlt das Datum, verfällt er nicht; der Workflow vermerkt das einmal in `Notiz` und meldet es. Angenommene Vorschläge verfallen nicht.

### Offen und Annahmen

- **`Entschieden von` füllt niemand automatisch.** Der Workflow sieht über die Schnittstelle nicht, wer den Status gesetzt hat. Möglich wäre ein Airtable-Feld „Zuletzt geändert von“ auf `Status`; das wäre ein neues Feld und braucht eine Freigabe.
- **Die Frist (14 Tage) und die zwei weiteren Leitplanken** (TheirStack-Credits je Monatslauf, Streichen erst nach zwei schlechten Monaten) liest „Vorschlag umsetzen“ nicht. Sie gehören zum Monatslauf, der `Verfällt am` setzt, und kommen mit ihm (Schritt 5 in #205).
- Ob `Kennzahlen` ein Textfeld bleibt oder in einzelne Zahlenfelder zerlegt wird, entscheidet sich beim Bau des Dashboard-Abschnitts (#284).
- „Nur der Owner“ ist heute dadurch erfüllt, dass nur Denis Zugriff auf die Base hat (gelesen 2026-12-06). Kommt eine weitere Person dazu, braucht es eine Prüfung im Workflow.
- **Startbestand eingetragen am 2026-12-10, 15:02 Uhr** (dieselbe Freigabe): In den drei Regeln „K1 – letzte 7 Tage“, „K2 – 60 bis 90 Tage“ und „K2 – 91 bis 180 Tage“ stehen in `Suchbegriffe` die 38 Begriffe aus `berufsfilter.json` (`main` `8b8d225`), ein Begriff je Zeile, vor dem Schreiben Zeile für Zeile verglichen. Vorher war das Feld leer. Seitdem gilt für diese Regeln ihre eigene Liste; eine Änderung an `berufsfilter.json` wirkt auf sie nicht mehr. Rückweg: die drei Felder leeren.
- **Geändert am 2026-12-15, etwa 20:25 Uhr** (Entscheidung und Freigabe von Denis im Chat, #204): In „K1 – letzte 7 Tage“ sind „Kaufmann für Versicherungen und Finanzanlagen“ und „Sachbearbeiter Versicherung“ gestrichen. Die Regel hat jetzt 36 Begriffe (645 Zeichen); die beiden K2-Regeln haben weiter je 38 (719 Zeichen), mit beiden Begriffen. Vor dem Schreiben gelesen: 38 Zeilen, gleich `berufsfilter.json`; danach gelesen: 36 Zeilen, „Versicherung“ kommt im Feld nicht mehr vor. Grund: Monatsbericht vom 2026-12-15 (Indeed Hiring Lab, Datenstand 2026-12-04: neue Anzeigen im Sektor Insurance zwei Monate in Folge mehr als 10 % unter dem Vorjahr; eigene Zahlen: 31 Anzeigen, 3 mit Lead). Direkt im Feld geändert, nicht über „Vorschlag umsetzen“; die Änderung steht deshalb nicht in `Suchbegriff-Vorschläge` und zählt nicht für `suchbegriffe_max_aenderungen_monat`. `berufsfilter.json` ist unverändert (38 Begriffe). Rückweg: die beiden Zeilen wieder eintragen.
- **Geändert am 2026-12-15, etwa 21:40 Uhr** (Entscheidung und Freigabe von Denis im Chat, #204): Fünf Berufsgruppen sind in allen drei Regeln deaktiviert, also aus `Suchbegriffe` gestrichen: Buchhaltung (Finanzbuchhalter, Bilanzbuchhalter, Lohnbuchhalter), Büro und Assistenz (Kaufmännischer Sachbearbeiter, Office Manager, Assistenz der Geschäftsführung), Controlling (Controller), Versicherung (Kaufmann für Versicherungen und Finanzanlagen, Sachbearbeiter Versicherung; jetzt auch in den beiden K2-Regeln) und Führung im Verkauf (Filialleiter, Verkaufsleiter). „K1 – letzte 7 Tage“, „K2 – 60 bis 90 Tage“ und „K2 – 91 bis 180 Tage“ haben jetzt dieselben 27 Begriffe (481 Zeichen): Pflege, Soziales, Kita (4), Elektro (3), Kfz (1), SHK (1), Bau Leitung und Planung (2), Bau gewerblich (7), Zahnmedizin (3), Instandhaltung und Service (4), Garten- und Landschaftsbau (2). Vor dem Schreiben gelesen: K1 36 Zeilen, beide K2-Regeln 38 Zeilen; danach gelesen: je 27 Zeilen, keiner der elf Begriffe kommt mehr vor. Direkt im Feld geändert, nicht über „Vorschlag umsetzen“; die Änderung steht nicht in `Suchbegriff-Vorschläge` und zählt nicht für `suchbegriffe_max_aenderungen_monat`. `berufsfilter.json` ist unverändert (38 Begriffe): Die Liste gilt weiter als Rückfall für eine Regel ohne eigene Begriffe, für „Lead-Quellen (Apify)“ und für das Signal `shortage_occupation`. Rückweg: die elf Zeilen in der Reihenfolge von `berufsfilter.json` wieder eintragen.
- **Geändert am 2026-12-15, etwa 22:00 Uhr** (Entscheidung und Freigabe von Denis im Chat, #204): Sieben Berufsgruppen sind in allen drei Regeln aufgenommen (19 Begriffe, angehängt): Produktion (Zerspanungsmechaniker, CNC-Fräser, Maschinen- und Anlagenführer, Schweißer), Technik und Planung (Elektroingenieur, SPS-Programmierer, Konstrukteur), Logistik kaufmännisch (Disponent, Speditionskaufmann), Gastronomie, Hotel, Tourismus (Koch, Servicekraft, Hotelfachkraft), Kundenservice (Kundenberater, Callcenter-Agent), Einzelhandel (Verkäufer, Kassierer), IT, Software, Daten (Softwareentwickler, Systemadministrator, Datenanalyst). Jede Regel hat jetzt 46 Begriffe (766 Zeichen). Vor dem Schreiben gelesen: je 27 Zeilen; danach gelesen: je 46 Zeilen, 766 Zeichen. Direkt im Feld geändert, nicht über „Vorschlag umsetzen“. **`berufsfilter.json` ist seit demselben Tag angeglichen** (dieselben 46 Begriffe in derselben Reihenfolge; die fünf gestrichenen Gruppen stehen dort unter `deaktiviert`); die Einträge oben, nach denen die Datei unverändert 38 Begriffe hat, beschreiben den Stand zu ihrer Uhrzeit. In n8n tragen die generierten Workflows weiter die 38 Begriffe vom 2026-12-09 (`n8n/workflows/README.md`). Menge und Lead-Quote der neuen Begriffe sind nicht gemessen (ADR-0014). Rückweg: die 19 Zeilen wieder entfernen.
- Datumsfelder im Anzeigeformat „local“, Zeitfelder mit 24 Stunden und Zeitzone Europe/Berlin, `TheirStack-Credits` ohne Nachkommastellen.

`agent/tests/test_vorschlaege_schema.py` prüft die beiden Tabellen in `schema.json` gegen diesen Abschnitt: IDs, Primärfeld, jedes Feld, Auswahlwerte und beide Verknüpfungen mit ihren Gegenfeldern.

## Config-Schlüssel

| Schlüssel | Startwert | Bedeutung |
| --- | --- | --- |
| dial_enabled | false | Kill-Switch |
| test_mode | true | Nur Testdaten-Leads wählen |
| timezone | Europe/Berlin | |
| call_days | 1,2,3,4,5 | Mo–Fr. 6 und 7 (Sa, So) werden im Code ignoriert: Wochenende ist fest gesperrt (#508). Ein Eintrag, der keine Zahl von 1 bis 7 ist (z. B. `Mo`, `1;2`), stoppt das Wählen: der Dispatcher bricht mit Fehler ab, Voice Control zeigt „Config-Fehler“ (#529) |
| call_window_start / _end | 09:00 / 17:00 | Anrufbeginn-Fenster |
| max_attempts | 12 (in Airtable seit 2026-12-02, vorher 5) | Obergrenze der Wählversuche; wirksam ist höchstens `retry_cycles` × 4 |
| retry_hours | 24 | Vorläufiger nächster Versuch beim Reservieren, bis das Anrufergebnis eintrifft |
| retry_slots | 09:00-11:30,13:00-15:00,15:00-16:45 | Zeitfenster für Wiederwahl, Index 0–2 = `Leads.Slot` |
| retry_cycles | 3 (Standard im Code, Schlüssel optional) | Zahl der 7-Tage-Zyklen ([ADR-0016](../docs/adr/0016-wiederwahl-bei-nichterreichen.md)) |
| retry_cycle_days | 7 (Standard im Code) | Länge eines Zyklus in Tagen |
| retry_day_gap_workdays | 2 (Standard im Code) | Anruftage zwischen Tag 1 und Tag 2 eines Zyklus |
| retry_cycle_windows | 0+1,1+2,0+2 (Standard im Code) | Fensterpaar je Zyklus für den ersten und zweiten Versuch eines Tages |
| callback_default_time | 10:00 (Standard im Code, Wert bestätigt Denis) | Uhrzeit für einen Rückruf mit Tag oder Woche, aber ohne Uhrzeit (#60) |
| callback_default_days | 7 (Standard im Code, Wert bestätigt Denis) | Rückruf ohne oder mit ungültiger Zeitangabe: so viele Tage später um `callback_default_time` (#60) |
| telegram_chat_id | -4998163137 (gesetzt 2026-12-02) | Gruppe „StepSales Telegram“ für Alerts (#64, #71) |
| dashboard_url | https://vc.activi.io (Standard im Code) | Link am Ende jeder Alert-Nachricht |
| alert_max_items | 20 (Standard im Code, 1–50) | Höchstzahl Zeilen je Alert-Nachricht |
| dispatcher_last_run | *(leer; **in Airtable nicht angelegt**, Anlegen braucht „bestätige“, #536)* | Lebenszeichen des Dispatchers: Beginn seines letzten Laufs als Zeitpunkt in UTC (ISO 8601, z. B. `2026-12-22T09:14:00.123Z`). **Schreibt der Dispatcher**, bei jedem Lauf (Takt und Sofort-Lauf), auch bei Kill-Switch aus oder außerhalb der Anrufzeit; niemand trägt hier von Hand etwas ein. „Alert“ liest den Wert: Ist er bei `dial_enabled` = `true` in der Anrufzeit (Anruftag, kein Sperrtag, `call_window_start` bis `call_window_end`, höchstens 08:00 bis 18:00 Uhr wie der Takt des Dispatchers; die ersten 10 Minuten zählen nicht) älter als 10 Minuten, leer oder nicht lesbar, kommt der Alert „Dispatcher läuft nicht“ (`error`, einmal je Tag). Fehlt der Schlüssel, schreibt der Dispatcher nichts, und „Alert“ vermerkt „Dispatcher-Lebenszeichen nicht eingerichtet“ (`warn`, keine Nachricht). Die 10 Minuten stehen im Code von „Alert“ (`HEARTBEAT_MAX_MINUTES`) |
| kampagne_ende_warn_tage | 7 (Vorgabe im Code; **Vorschlag aus #223, Schlüssel in Airtable nicht angelegt, Wert entscheidet Denis**) | Tagesbericht: Hinweis „Kampagne endet bald“, wenn `Kampagnen.Ende` einer laufenden Kampagne in höchstens so vielen Tagen liegt. Der letzte Tag zählt mit, „heute“ in `timezone`. 0 = Hinweis erst am letzten Tag. Leer, keine Zahl oder negativ = 7; mehr als 60 wirkt wie 60 |
| aktion_ende_warn_tage | 7 (Vorgabe im Code; **Vorschlag aus #223, Schlüssel in Airtable nicht angelegt, Wert entscheidet Denis**) | Tagesbericht: Hinweis „Aktion läuft aus“, wenn `Aktionen.Gültig bis` einer aktiven Aktion in höchstens so vielen Tagen liegt. Gleiche Regeln wie `kampagne_ende_warn_tage` |
| kosten_livekit_usd_je_min | *(leer; **offen, Preis trägt Denis ein**, #233, #73 Punkt 8; nicht angelegt)* | Preis je Gesprächsminute in USD für LiveKit Cloud (Agent-Minuten). Dashboard (Seite „Kampagnen“) und Tagesbericht rechnen Dauer × Preis. Leer, keine Zahl oder negativ = keine Zahl, nie 0 |
| kosten_telefonie_usd_je_min | *(leer; **offen, Preis trägt Denis ein**, #233; nicht angelegt)* | Preis je Gesprächsminute in USD für die Telefonie (SIP). Ein Preis in Euro wird vor dem Eintragen umgerechnet; die Rechnung kennt nur USD. Sonst wie `kosten_livekit_usd_je_min` |
| kosten_openai_usd_je_min | *(leer; **offen, Preis trägt Denis ein**, #233; nicht angelegt)* | Modellkosten (OpenAI) je Gesprächsminute in USD, aus den Token-Preisen umgerechnet. Sonst wie `kosten_livekit_usd_je_min` |
| kosten_stripe_prozent | *(leer; **offen**, #233; nicht angelegt)* | Stripe-Gebühr in Prozent von `Zahlungen.Betrag erhalten` je bezahlter Zahlung (z. B. `1,5`). Gerechnet wird nur, wenn auch `kosten_stripe_fix_eur` eingetragen ist (0 ist ein Wert) |
| kosten_stripe_fix_eur | *(leer; **offen**, #233; nicht angelegt)* | Feste Stripe-Gebühr in Euro je bezahlter Zahlung; ohne feste Gebühr `0` eintragen |
| budget_livekit_usd_monat | *(leer; **offen, Budget entscheidet Denis**, #233; nicht angelegt)* | Monatsbudget LiveKit in USD (Kalendermonat in `timezone`). Leer oder `0` = kein Budget, kein Alert (gilt für alle `budget_*`) |
| budget_telefonie_usd_monat | *(leer; **offen**, #233; nicht angelegt)* | Monatsbudget Telefonie in USD |
| budget_openai_usd_monat | *(leer; **offen**, #233; nicht angelegt)* | Monatsbudget OpenAI in USD |
| budget_apify_usd_monat | *(leer; **offen**, #233; nicht angelegt)* | Monatsbudget Apify in USD (Apify ist nur Reserve, ADR-0030). Verbrauch = Summe `Quell-Läufe.Kosten USD` der Läufe, deren `Provider` nicht `theirstack` ist (gemessen) |
| budget_theirstack_credits_monat | *(leer; **offen**, #233; nicht angelegt)* | Monatsbudget TheirStack in Credits. Verbrauch = Summe `Quell-Läufe.Credits verbraucht` der Läufe mit `Provider` = `theirstack` (gemessen) |
| budget_stripe_eur_monat | *(leer; **offen**, #233; nicht angelegt)* | Monatsbudget Stripe-Gebühren in Euro. Verbrauch = bezahlte Zahlungen des Monats (`Bezahlt am`) × `kosten_stripe_prozent` + `kosten_stripe_fix_eur` (gerechnet) |
| budget_warnstufen_prozent | 60,85 (Vorgabe im Code, aus dem Ticket #233; nicht angelegt) | Zwei Warnstufen in Prozent des Budgets. Ab der ersten nennt der Tagesbericht den Anbieter (🟡), ab der zweiten 🟠, ab 100 % 🔴. Ungültig, nicht steigend oder außerhalb 1–100 = Vorgabe |
| theirstack_min_credits | *(leer; **offen, Schwelle entscheidet Denis**, #258; nicht angelegt)* | „TheirStack-Import“, tägliche Überwachung: Guthaben (`credits_left` aus `GET /v1/billing/credit-balance`) unter diesem Wert → Fehler-Log `error` („Alert“ meldet), ebenso ein nicht lesbares Guthaben. Leer oder keine ganze Zahl = Prüfung aus, kein Standard im Code |
| theirstack_max_tage_ohne_ereignis | *(leer; **offen, Schwelle entscheidet Denis**, #258; nicht angelegt)* | „TheirStack-Import“, tägliche Überwachung: liegt das letzte Ereignis im Webhook-Puffer mehr als so viele Tage zurück (oder gibt es keins), Fehler-Log `error`. Leer oder keine ganze Zahl = Prüfung aus |
| theirstack_webhook_id | *(leer; **offen**, wird beim Anlegen des Webhooks in TheirStack bekannt, #258; nicht angelegt)* | „TheirStack-Import“, tägliche Überwachung: ID des Webhooks für `GET /v0/webhooks/{id}/events?status=FAILED`. Jede Zustellung mit Status `FAILED` → Fehler-Log `error`; Abfrage gescheitert ebenso. Leer oder keine Zahl = keine Abfrage, Prüfung aus |
| theirstack_puffer_tage | *(leer; **offen, Frist entscheidet Denis**, #258; nicht angelegt)* | „TheirStack-Import“: verarbeitete Ereignisse im Webhook-Puffer (n8n-Data-Table „StepSales TheirStack-Puffer“, mit ganzem Anzeigentext) werden nach so vielen Tagen gelöscht. Leer, 0 oder keine ganze Zahl = nichts löschen. `job.closed` werden nie gelöscht (geschlossen bleibt geschlossen) |
| theirstack_original_url | `true` (angelegt am 2026-12-22, #306) | „Lead-Quellen (TheirStack)“ und „TheirStack-Import“: Nur bei genau `true` schreiben sie `Stellenanzeigen.Original-URL`. Das Feld muss es in Airtable geben, sonst bricht das Speichern der Anzeigen ab. Leer, fehlend, doppelt oder anderer Wert = aus |
| payment_enabled | *(leer = aus)* | `true` schaltet Rechnungen über Stripe frei (#20) |
| stripe_tax_rate_id | *(leer → keine Rechnung)* | Stripe-Steuersatz `txr_…` (19 % USt) |
| zahlungsziel_tage | 14 (Standard im Code, 1–60) | Zahlungsziel der Stripe-Rechnung |
| rechnung_fusszeile | vier Zeilen: „StepSales, eine Marke der Step2Job GmbH“ / „Step2Job GmbH · Sitz Berlin · Amtsgericht Charlottenburg · HRB 271820 B“ / „Geschäftsführung: Arnela Selmanovic · Steuernummer: …“ (Wert nur in Airtable) / „Fragen zur Rechnung: info@stepsales.net“ (gesetzt 2026-12-04, #134; vorher Fassung vom 2026-12-03, #66) | Fußzeile der Rechnung. Trägt die Steuernummer als Pflichtangabe (§ 14 Abs. 4 Nr. 2 UStG); keine USt-IdNr., keine Bankverbindung (#70, #134) |
| rechnung_position | Multiposting Stellenanzeige laut Angebot (gesetzt 2026-12-03, #66) | Positionstext der Rechnung |
| callback_overdue_minutes | 30 (Standard im Code, min. 5) | Ab so vielen Minuten Verspätung ohne Wählversuch schreibt der Ergebnisabgleich einen Fehler-Log-Eintrag (#60) |
| retry_min_gap_minutes | 90 (Standard im Code) | Mindestabstand zwischen den zwei Versuchen eines Tages |
| max_parallel_calls | 1 | Gleichzeitige Anrufe (Wunsch). Wirksam ist höchstens `max_parallel_hard_limit` ([ADR-0020](../docs/adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)) |
| max_parallel_hard_limit | 3 (Standard im Code, Schlüssel am 2026-12-02 nicht in Airtable) | Obergrenze der gleichzeitigen Anrufe; im Code nie über 20. Vom Dispatcher in n8n gelesen seit 2026-12-02 |
| loeschfrist_nicht_kunde_monate | 6 (gesetzt 2026-12-17, Entscheidung Denis vom 2026-12-16, #466; davor 60 als Platzhalter; leer → 60) | Monate bis zum Leeren der Personendaten von Leads ohne Kauf, 1–120 (#154, ADR-0026) |
| leads_nur_testdaten | *(**nicht angelegt**, #650; Anlegen oder Ändern braucht „bestätige“)* | „Leads aus Firmen“ schreibt nur Leads mit `Testdaten`. Nur der Wert `false` lässt echte Leads zu; fehlend, leer, doppelt oder nicht lesbar = nur Testleads. **Vor dem Pilot auf `false` setzen**, sonst entstehen keine echten Leads. Unabhängig von `test_mode`, das nur das Wählen steuert |
| wiederansprache_ab | *(leer; **nicht angelegt**, Vorschlag aus #501; Anlegen braucht „bestätige“)* | „Leads aus Firmen“: Zeitpunkt, ab dem die Wiederansprache gilt (#501). Datum (`2026-12-23`) oder Zeitstempel (`2026-12-23T08:00:00+01:00`). Nur Anzeigen, die Airtable danach angelegt hat, starten einen abgeschlossenen Lead neu. Leer, fehlend, doppelt oder kein Datum = aus: Kein Lead wird neu gestartet. Der Wert ist der Schutz davor, dass der erste Lauf nach dem Einbau den Bestand zurücksetzt; er gehört auf den Zeitpunkt der Übernahme nach n8n oder später, nie in die Vergangenheit |
| loeschfrist_nicht_kunde_ab | letzter_kontakt (gesetzt 2026-12-08) | Startpunkt der Frist: `letzter_kontakt` oder `import` (#154) |
| loeschung_aktiv | false (gesetzt 2026-12-08; leer = Probelauf) | Nur `true` leert Daten; sonst nur Zählung im Fehler-Log (#154) |
| suchbegriffe_automatik_aktiv | false | Nur `true` lässt „Vorschlag umsetzen“ schreiben (Suchbegriffe einer Lead-Regel, Status der Vorschläge); sonst zählt der Lauf nur und schreibt eine Zeile je Tag ins Fehler-Log (#205, ADR-0031) |
| suchbegriffe_max_aenderungen_monat | 8 (erlaubt 1–50, sonst gilt 8) | Höchstens so viele Begriffe nimmt „Vorschlag umsetzen“ je Kalendermonat (Europe/Berlin) auf oder streicht sie, alle Regeln zusammen. Was darüber liegt, wartet bis zum nächsten Monat (#205) |
| scraping_enabled | false (Entwurf, angelegt 2026-12-15; Wert entscheidet Denis; leer = aus) | Nur `true` erlaubt Webhook und Zeitplan von „Lead-Quellen (TheirStack)“. Der Hand-Start braucht ihn nicht (#217) |
| scraping_schreiben | false (Entwurf, angelegt 2026-12-15; Wert entscheidet Denis; leer = nur zählen) | Nur `true` lässt einen Start per Webhook oder Zeitplan Anzeigen lesen und schreiben; sonst zählt er nur (#217) |
| theirstack_usd_je_credit | 0,0127 (eingetragen 2026-12-22, #217, #281; Zeile angelegt 2026-12-15) | Preis eines TheirStack-Credits in USD (Dezimalzahl, Punkt oder Komma, > 0). Rechnet `Lead-Regeln.Kostendeckel USD je Lauf/je Monat` in Credits um und füllt `Quell-Läufe.Kosten USD`. Leer: jede Regel mit Kostendeckel liest nichts, ein automatischer Start liest gar nichts (#217) |
| scraping_zeitplan_stunde | 6 (Entwurf, angelegt 2026-12-15; Wert entscheidet Denis) | Stunde 0–23 (Europe/Berlin), in der der stündliche Zeitplan von „Lead-Quellen (TheirStack)“ fällig ist. Leer oder ungültig: kein Lauf nach Zeitplan (#217) |
| scraping_zeitplan_wochentag | 1 (Entwurf, angelegt 2026-12-15; Wert entscheidet Denis) | Tag 1–7 (1 = Montag) für Regeln mit `Zeitplan` = `woechentlich`. Leer: solche Regeln laufen nicht und werden im Fehler-Log gemeldet (#217) |
| suchbegriffe_max_je_regel | 50 (erlaubt 1–200, sonst gilt 50) | Höchstzahl verschiedener Suchbegriffe je Lead-Regel; ist sie erreicht, wird „aufnehmen“ nicht umgesetzt (#205) |
| max_call_seconds | 600 | Gesprächsgrenze in Sekunden, 60 bis 1800; danach 90 Sekunden zum Abschließen. Leer, `0` oder keine Zahl → 600, darunter → 60, darüber → 1800. Gilt für das Gespräch (Dispatcher und Inbound geben den Wert an den Agent), die Reservierung und den „Ergebnisabgleich“. Wirkt ab dem nächsten Anruf, sobald Agent und Workflows den Stand aus #640 haben; bis dahin begrenzt nur `STEPSALES_MAX_CALL_SECONDS` das Gespräch |
| ab_split_gptlive_percent | 100 (seit 2026-12-02, vorher 50) | A/B-Anteil GPT-Live. 100 = alle Anrufe an GPT-Live; der A/B-Vergleich ist pausiert und der Agent `stepsales-gemini` gelöscht ([ADR-0021](../docs/adr/0021-inbound-rolle-und-deployments.md)). Nicht unter 100 setzen, solange es keinen produktiven Gemini-Agent gibt |
| default_max_rabatt_prozent | 10 | Fallback |
| aufschlag_prozent | **In Airtable gelöscht am 2026-12-22** (Freigabe Denis, Chat, 18:36 Uhr, #438); seit #460 von keinem Workflow gelesen (Preis = `Kanäle.Verkaufspreis netto`). Letzter Wert: 10 | Bis #460: Aufschlag auf `Kanäle.Einkauf netto` für den Verkaufspreis in `kanaele_empfehlen` (#136); leer oder ungültig: Tool antwortete `catalog_not_enabled`. Schlüssel seit 2026-12-07 in Airtable angelegt. |
| kanal_listenpreis_nennen | *(leer = aus; **in Airtable nicht angelegt**, Anlegen braucht „bestätige“)* | Nur `true` liefert der Agentin `listenpreis_anbieter_netto` und `ersparnis_prozent` (`kanaele_empfehlen`, `kanal_suchen`), und nur bei Kanälen, deren Verkaufspreis mindestens 1 % unter `Listenpreis SC` liegt. **Erst einschalten, wenn bei allen aktiven Kanälen echte, belegte Preise stehen** (Entscheidung Denis, 2026-12-22, 13:27 Uhr, #435) |
| empfehlungsregeln_tabelle | *(leer; **in Airtable nicht angelegt**, Anlegen braucht „bestätige“)* | Tabellen-ID (`tbl…`) von `Empfehlungsregeln`, sobald es die Tabelle gibt (ADR-0038). Leer oder keine gültige ID: Empfehlung ohne Regeln, die Tabelle wird nicht gelesen |
| kanal_max_rabatt_prozent | **In Airtable gelöscht am 2026-12-22** (Freigabe Denis, Chat, 18:36 Uhr, #438); seit #460 von keinem Workflow gelesen (Höchstrabatt steht je Kanal in `Kanäle.Max Rabatt %`). Letzter Wert: 10 | Bis #460: höchster Rabatt auf Kanal-Angebote (#136 Schritt 5), gelesen von `create_offer` mit `kanal_ids`; leer → `default_max_rabatt_prozent`, sonst 10. Vorläufig 10 (Adel, 2026-12-07). |
| firma_name | StepSales | |
| agent_persona | Lena Berger | |
| anzeigenummer | *(gesetzt; Wert steht nur in Airtable)* | Berliner Festnetznummer, Issue #9. Ohne Wert bleibt der Dispatcher im Testbetrieb. Eigene Nummer je Kampagne: `Kampagnen.Rufnummer` (#243) |
| mail_dienst | gmail | ADR-0010 |
| absender_name | Lena Berger \| StepSales | |
| absender_adresse | *(Adresse des Owners, steht nur in Airtable)* | Issue #1 |
| mail_signatur | „—“ / „E-Mail: info@stepsales.net“ / „Step2Job GmbH · Sitz: Berlin“ / „Geschäftsführerin: Arnela Selmanovic“ / „Registergericht: Amtsgericht Charlottenburg · HRB 271820 B“ (gesetzt 2026-12-03, #66) | Pflichtangaben nach § 35a GmbHG. Leer → Versand blockiert |
| mail_bcc_intern | *(leer)* | optional |
| reply_to | info@stepsales.net | Reply-To aller Mails aus „Mail senden“ (#117, #118); leer = kein Reply-To |
| kalender_dienst | google_calendar | ADR-0010 |
| kalender_id | *(Kalender des Owners, steht nur in Airtable)* | Issue #2 |
| zweittermin_durch | agent | Issue #2 |
| termin_dauer_min | 20 | |
| angebot_gueltig_tage | 7 | |
| fu_abstand_tage | 2,4,7 | FU1–FU3 nach Angebot. Je Kampagne ersetzbar durch `Kampagnen.Follow-up Abstände Tage` (#231, Vorschlag, Feld noch nicht angelegt) |
| livekit_api_key | *(gesetzt 2026-12-07, #173; Wert steht nur in Airtable)* | API-Key-ID des LiveKit-Projekts; ohne sie wählt der Dispatcher nicht |
| livekit_http_url | *(optional)* | Standard `https://stepsalesv2-walghbs5.livekit.cloud`. Erlaubt ist nur `https://<projekt>.livekit.cloud` (ohne Pfad und Port): An diese Adresse schickt der Dispatcher das LiveKit-Token und die Lead-Daten. Jeder andere Wert stoppt den Dispatcher mit Fehler (#232) |
| sperrtage | *(optional)* | `YYYY-MM-DD,…` ohne Anrufe (z. B. Feiertage); getrennt durch Komma, Semikolon, Leerzeichen oder Zeilenumbruch. Ein ungültiger Eintrag (anderes Format, kein echtes Datum) stoppt das Wählen: der Dispatcher bricht mit Fehler ab, Voice Control zeigt „Config-Fehler“ (#508). Seit 2026-12-17 mit 20 Tagen bis 2027-12-31 gefüllt; am 2026-12-21 um 16 Tage für 2028 ergänzt (36 Einträge bis 2028-12-31, Freigabe Denis im Chat, 19:40 Uhr, #564; Regel und Liste im Issue). Die Liste für 2029 vor Ende 2028 nachtragen |
| alarm_email | *(optional)* | Empfänger der Fehler-Stopp-Mail; sonst `absender_adresse` |
| angaben_form_url | *(optional)* | Adresse des Formulars in der Mail nach der Zahlung („Nach Zahlung“, #62). Standard `https://n8n.activi.io/form/stepsales-angaben` |
| hormones_enabled | `true` (angelegt 2026-12-14, 14:57 Uhr, Europe/Sarajevo, laut Beschreibung nach „bestätige true“ von Denis; in Airtable gelesen 2026-12-14, 21:00 Uhr. Wirkt erst nach Agent-Deploy und Übernahme nach n8n. Fehlt der Schlüssel, gilt aus) | Hormon-Modul der Agentin (#360, [ADR-0033](../docs/adr/0033-hormon-modul.md)): nur `true` schaltet ein. „Dispatcher“ gibt den Wert je Anruf als `hormones_enabled` in die Metadaten, „Inbound“ in die Antwort von `lookup_caller`; wirkt ab dem nächsten Anruf. Anleitung: [`docs/technik/08-hormone.md`](../docs/technik/08-hormone.md) |
| inbound_hold_minutes | 60 | So lange sperrt ein eingehender Anruf den Lead für den Dispatcher („Inbound“); Standard im Code 60 |
| inbound_kampagne | Record-ID der Kampagne (`rec…`), heute K1 Multiposting | Kampagne für Anrufer ohne eigene Kampagne oder mit einer, die beendet ist oder vor dem vereinbarten Anruf endet, wenn sie einen Rückruf oder Zweittermin vereinbaren („Agent-Tools“, #639). Fehlt der Wert, wird der Anruf nicht automatisch gewählt; der Lead steht mit Fehlernotiz in der Prüfliste |
| onboarding_reminder_days | *(optional)* | Nach so vielen Tagen ohne ausgefülltes Formular geht einmal eine Erinnerung an den Kunden („Nach Zahlung“, #62). Standard im Code 3 |
| onboarding_warn_days | *(optional)* | Ab so vielen Tagen ohne ausgefülltes Formular schreibt „Nach Zahlung“ eine Warnung ins Fehler-Log. Standard im Code 7 |
| onboarding_publish_warn_days | *(optional; in Airtable nicht angelegt. Der Standard 2 ist eine Startannahme von Claude, #523)* | Steht eine Einreichung so viele Tage auf „eingereicht“, ohne dass das Team sie auf „veröffentlicht“ setzt, schreibt „Nach Zahlung“ eine Warnung ins Fehler-Log („Veröffentlichung offen“). Standard im Code 2 |

Werte `termin_dauer_min`, `angebot_gueltig_tage`, `fu_abstand_tage`, `max_call_seconds`, Anrufzeiten sind **Startannahmen** von Claude und jederzeit in Airtable änderbar.

### Stand in Airtable (gelesen 2026-12-10, 12:12 Uhr MEZ, Issue #218)

`Config` hat 58 Einträge. Die Workflows lesen 58 Schlüssel; alle 58 stehen in Airtable, und kein weiterer Eintrag ist übrig.

**Nachtrag 2026-12-10, 17:02 Uhr MEZ (#205, nur Quelltext):** „Vorschlag umsetzen“ liest drei weitere Schlüssel (`suchbegriffe_automatik_aktiv`, `suchbegriffe_max_aenderungen_monat`, `suchbegriffe_max_je_regel`). Sie sind in Airtable nicht angelegt (keine Freigabe; `Config` wurde dafür nicht neu gelesen), und der Workflow ist nicht in n8n. Fehlen sie, gilt der Standard im Code: Schalter aus, 8 je Monat, 50 je Regel. Angelegt werden sie mit der Übernahme nach n8n.

**Nachtrag 2026-12-10, 20:30 Uhr MEZ (#205 Schritt 4, „bestätige“ des Owners um 20:24 Uhr):** Die drei Schlüssel sind angelegt (20:27 Uhr): `suchbegriffe_automatik_aktiv` = `false`, `suchbegriffe_max_aenderungen_monat` = `8`, `suchbegriffe_max_je_regel` = `50`, jeweils mit Beschreibung. `Config` hat danach 61 Einträge (gelesen 20:30 Uhr). Der Workflow ist in n8n angelegt (`jfw9JJvg2hwUOhOq`, inaktiv). Rückweg: die drei Einträge löschen; dann gilt wieder der Standard im Code.

**Nachtrag 2026-12-14, 21:00 Uhr (Europe/Sarajevo), in Airtable gelesen:** `Config` hat 62 Einträge. Dazugekommen ist `hormones_enabled` = `true` (angelegt 2026-12-14, 14:57 Uhr; laut Beschreibung nach „bestätige true“ von Denis, #367). Die zwölf Schlüssel `kosten_*`/`budget_*` (#233) sind weiter nicht angelegt.

**Angelegt am 2026-12-10, 01:15 Uhr MEZ (17, Freigabe von Denis im Chat, 01:13 Uhr).** Bis dahin galt nur der Standard im Code. Eingetragen ist genau dieser Standard, damit sich nichts ändert; `sperrtage` und `alarm_email` sind wie bisher leer:

| Schlüssel | Wert in Airtable = Standard im Code | Gelesen von |
| --- | --- | --- |
| retry_cycles | 3 | Agent-Tools |
| retry_cycle_days | 7 | Agent-Tools |
| retry_day_gap_workdays | 2 | Agent-Tools |
| retry_min_gap_minutes | 90 | Agent-Tools |
| retry_cycle_windows | 0+1,1+2,0+2 | Agent-Tools |
| callback_default_days | 7 | Agent-Tools |
| callback_default_time | 10:00 | Agent-Tools |
| callback_overdue_minutes | 30 (mindestens 5) | Ergebnisabgleich |
| max_parallel_hard_limit | 3 | Dispatcher |
| livekit_http_url | `https://stepsalesv2-walghbs5.livekit.cloud` | Dispatcher |
| sperrtage | leer (keine Sperrtage) | Dispatcher, Agent-Tools |
| alert_max_items | 20 | Alert |
| alarm_email | leer (dann `absender_adresse`) | Alert, Tagesbericht, Fehler-Stopp |
| dashboard_url | `https://vc.activi.io` | Alert, Tagesbericht |
| angaben_form_url | `https://n8n.activi.io/form/stepsales-angaben` | Nach Zahlung |
| onboarding_reminder_days | 3 | Nach Zahlung |
| onboarding_warn_days | 7 | Nach Zahlung |

**Entfernt am 2026-12-10, 12:12 Uhr MEZ (3, Bestätigung von Denis im Chat, 12:11 Uhr):** `retry_wave_size` (Wert 3), `retry_wave_pause_days` (7), `retry_wave2_gap_days` (2). Sie gehörten zur alten Wellen-Regel, die [ADR-0016](../docs/adr/0016-wiederwahl-bei-nichterreichen.md) ersetzt hat. Vor dem Löschen geprüft: kein Treffer für `retry_wave` im Quelltext (`n8n/workflows/src/`, `agent/`, `dashboard/`) und in keinem der 18 StepSales-Workflows in n8n (gelesen am selben Tag, 12:07 bis 12:12 Uhr). Am Verhalten ändert das Löschen nichts.

**Nachtrag #223 (Tagesbericht in n8n seit 2026-12-14):** Der „Tagesbericht“ liest zwei weitere Schlüssel, `kampagne_ende_warn_tage` und `aktion_ende_warn_tage`. Beide sind ein Vorschlag und in Airtable **nicht** angelegt; ohne sie gilt die Vorgabe im Code (je 7 Tage). Anlegen braucht ein „bestätige“ von Denis oder Adel. Der Quelltext liest damit 60 Schlüssel, 58 davon stehen in Airtable. Der „Tagesbericht“ liest außerdem neu die vorhandenen Schlüssel `timezone`, `max_attempts`, `test_mode` und `anzeigenummer` (bei `anzeigenummer` nur, ob ein Wert da ist).

**Nachtrag #233 (Tagesbericht in n8n seit 2026-12-14, Dashboard deployt seit 2026-12-14):** Dashboard und Tagesbericht lesen zwölf weitere Schlüssel für Kosten und Budget (`kosten_*`, `budget_*`). Alle sind in Airtable **nicht** angelegt und haben **keinen** Wert: Preise und Budgets sind nicht entschieden (#73, Punkt 8) und werden nicht erfunden. Ohne Wert zeigen Dashboard und Bericht keine Kosten (Strich bzw. keine Zeile) und lösen keinen Alert aus. Einzige Vorgabe im Code ist `budget_warnstufen_prozent` = 60,85 aus dem Ticket. Zahlen mit Punkt oder Komma als Dezimaltrenner, **ohne Tausenderpunkt**: „1.500“ ist mehrdeutig und gilt als ungültig (dann `1500` schreiben). Anlegen und Werte eintragen braucht ein „bestätige“ von Denis. Quelle jeder Zahl: [`docs/runbooks/kosten-und-budget.md`](../docs/runbooks/kosten-und-budget.md).

**Nachtrag #536 (2026-12-22, nur Quelltext, nicht in n8n):** Neuer Schlüssel `dispatcher_last_run`. Er ist in Airtable **nicht** angelegt; Anlegen (Wert leer, mit Beschreibung) braucht ein „bestätige“ von Denis oder Adel. Es ist der erste Schlüssel, den ein Workflow laufend schreibt: Der Dispatcher ändert nur `Wert` an diesem einen Eintrag (Abgleich über die Datensatz-ID) und legt den Eintrag nie selbst an. „Alert“ liest für die Prüfung zusätzlich die vorhandenen Schlüssel `timezone`, `call_days`, `sperrtage`, `call_window_start` und `call_window_end`. Reihenfolge beim Ausrollen: erst den Schlüssel anlegen, dann „Dispatcher“ übernehmen, dann „Alert“ ([`n8n/workflows/CHRONIK.md`](../n8n/workflows/CHRONIK.md), „Quelltext weiter als n8n: Lebenszeichen des Dispatchers“).

`agent/tests/test_config_keys.py` prüft, dass jeder Schlüssel, den ein Workflow liest, in der Tabelle oben steht.

## Startdaten

- **Pakete (Entwurf #8, 2026-12-03):** MULTI_S „Start“ 490 € (30 Tage, 0 % Rabatt), MULTI_M „Plus“ 990 € (30 Tage, max. 10 %), MULTI_L „Pro“ 1790 € (60 Tage, max. 10 %). Leistungen, Portale und „Empfehlen wenn“ befüllt. Alle `Platzhalter` = an, bis der Owner die Einkaufspreise eingetragen und die Preise freigegeben hat.
- **Einkaufspreise:** 5 Zeilen (Basis-Multiposting, Premium-Portal 1 und 2, Social Media, Anzeigentext-Optimierung), je mit Link auf die Pakete, die sie enthalten. `Einkaufspreis netto` leer, trägt der Owner aus Stellencockpit ein.
- **Pakete, interne Felder:** `Einkauf netto` (Rollup: Summe der verknüpften Einkaufspreise) und `Marge bei Max-Rabatt` (Listenpreis × (1 − Max Rabatt) − Einkauf; leer ohne Einkaufspreis). Agent, Mails und Dashboard lesen diese Felder nicht.
- **Mail-Vorlagen:** 10 deutsche Entwürfe (offer, recap, material, fu1–fu3, payment_link, payment_confirmation, post_sale_request, appointment_confirmation), frei editierbar.
- **Leads:** 3 fiktive Test-Leads („TEST …“, `@example.com`, ohne Telefonnummer, `Wählbar` = aus, `Testdaten` = an). Für Testanrufe interne Testnummern eintragen.

## Offen

- Paketinhalte (#8), Anzeigenummer (#9), Mail-Signatur/Impressum, Löschfrist Transkripte (#4).
- Feld für bisherige Kanäle/Portale des Kunden fehlt (`qualify_lead.current_channels` wird derzeit ignoriert).
- Inhalte der Abfrageliste (#72).
- Airtable-Token für n8n: Owner legt einen Personal Access Token mit Zugriff nur auf diese Base an und hinterlegt ihn als n8n-Credential (Stufe 3).
