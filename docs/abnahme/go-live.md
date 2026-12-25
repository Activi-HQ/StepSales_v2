# Abnahme vor dem Live-Gang (#238)

Stand: 2026-12-25 (Übersicht, T7, T8, P6, K5 und R5 nachgezogen; übrige Punkte vom 2026-12-24). Vorbereitet von Claude, **noch nicht abgezeichnet**.

**So wird sie benutzt**

- Je Punkt: geprüft von, Datum, Beleg. „Erledigt“ heißt: Der Beleg ist da. Es ist keine Freigabe durch Denis.
- „Offen“ darf bei der Abzeichnung nicht mehr vorkommen. Entweder erledigt oder Denis schreibt ausdrücklich „nach dem Pilot“ (Akzeptanzkriterium in #238).
- Abgezeichnet wird mit einem Kommentar von Denis in [#238](https://github.com/dsactivi-2/StepSales_v2/issues/238), nicht in dieser Datei.
- Rechtliche Punkte ersetzen keine Prüfung durch eine Fachperson. Claude ist kein Anwalt.

## Übersicht

| Bereich | Erledigt | Nach dem Pilot (entschieden) | Entfällt vor dem Pilot (entschieden) | Offen |
| --- | --- | --- | --- | --- |
| Technik | 7 | 1 | 1 | 1 |
| Tests | 4 | 0 | 3 | 1 |
| Telefonie | 2 | 0 | 1 | 3 |
| Zahlung | 3 | 0 | 0 | 5 |
| Angebot und Kampagne | 2 | 0 | 1 | 2 |
| Datenschutz und Recht | 4 | 2 | 0 | 3 |
| Sicherheit | 1 | 1 | 0 | 6 |
| Doku und Handbuch | 2 | 0 | 0 | 3 |

## Technik

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| T1 | Beide Agents laufen auf dem Kampagnen-Stand (`5287389`), Web-Test | erledigt | Adel (Deploy), Claude (in LiveKit gelesen), 2026-12-24 | #281 |
| T2 | Workflows in n8n auf dem Stand von `main` | erledigt | Adel, 2026-12-24 | #281, `n8n/workflows/README.md` |
| T3 | Airtable-Felder vollständig | erledigt | Adel (angelegt), Claude (IDs gelesen), 2026-12-24 | #281, `airtable/schema.json` |
| T4 | Audit-Befunde 1 bis 14 im Quelltext behoben oder verworfen | erledigt | Adel, 2026-12-23 | #639, #640 |
| T5 | „Agent-Tools“ mit beiden Fixes für das Auflegen (Zweittermin bleibt, kein Kaltanruf nach Rechnung) in n8n | erledigt | Adel, 2026-12-24 | #640, `n8n/workflows/README.md` |
| T6 | „Angaben zur Anzeige“ (#499) deployen | erledigt | Adel (Deploy), 2026-12-24 | PR #771, `docs/runbooks/deploy.md` |
| T7 | „Leads aus Firmen“: Testlauf, danach `leads_nur_testdaten` = `false` | offen; Testlauf bestanden, Schalter folgt beim Go-Live | n8n-Ausführung `225366`, 2026-12-25, 10:30 Uhr | #651, #180 |
| T8 | Webhook in LiveKit eintragen, „LiveKit-Ereignisse“ veröffentlichen | erledigt; mit Testräumen geprüft, der echte Anruf mit Sperrwunsch folgt in #180, Abschnitt 1 | Claude (Live-Schritte mit „bestätige“ Adel), 2026-12-25 | #532, Ausführungen `226369`, `226373`; `n8n/workflows/CHRONIK.md` |
| T9 | Telegram-Meldung bei „mit einem Menschen sprechen“ im echten Ablauf | entfällt als eigener Test, nie im echten Ablauf geprüft | Denis, 2026-12-24 | #637 |
| T10 | Preise und Budgets für die Kostenwarnung | nach dem Pilot | Denis, 2026-12-22, 13:29 Uhr | #233 |

## Tests

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| P1 | Automatische Tests Agent und n8n | erledigt | Claude, 2026-12-24 | 4.879 bestanden, 12 Live-Tests ausgelassen (PR #772) |
| P2 | Automatische Tests Dashboard | erledigt | Claude, 2026-12-24 | `npm run check`: 392 bestanden |
| P3 | B04 und B06 nach den Prompt-Änderungen | erledigt | Lauf `SR_K96SLLah2FvM`, 2026-12-23 | je 3 von 3, [Laufdatei](../testing/runs/2026-12-23-0330-basis-simulation-s3.md) |
| P4 | Testlauf auf dem heutigen Stand: B01 bis B06, V08, V12, V15 | entfällt vor dem Pilot, nicht gelaufen (letzter Lauf: B01 1/3, B03 1/3, V08 0/3, V12 1/3) | Denis, 2026-12-24 | #598 |
| P5 | Hormon-Szenarien H01 bis H06 | entfällt vor dem Pilot, nicht gelaufen; `hormones_enabled` ist `true` | Denis, 2026-12-24 | #367 |
| P6 | Eval „Pflichtregeln v1“ am Coach geeicht | entfällt, nicht weiterverfolgt; LiveKit bleibt auf Revision 2 | Denis, 2026-12-24 | #328 |
| P7 | Datei-Upload mit echter Datei durch „Nach Zahlung“ | erledigt | Adel, 2026-12-24 | #639, Ausführung `220908` |
| P8 | Live-Tests aus dem Epic: gleichzeitige Läufe, Abstand zwischen Anrufen, fremder Text | offen | – | #180, Abschnitt 4 |

## Telefonie

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| F1 | Trunks und Dispatch-Regel angelegt, Testanruf intern | erledigt | Adel, 2026-12-17 | #18 |
| F2 | Berliner Nummer wird angezeigt | erledigt | Adel, 2026-12-15 | #18 |
| F3 | Beide Agents vom Web-Test auf Telefonie umstellen | offen | – | #180 |
| F4 | Beschränkung des eingehenden Trunks auf die Testnummer aufheben | offen. Ohne diesen Schritt erreicht kein Kunde die Agentin | – | #18, letzter Kommentar |
| F5 | Agentin wartet auf die Begrüßung; Mailbox wird erkannt | entfällt als eigener Test (im Code, nicht am echten Anruf geprüft) | Denis, 2026-12-24 | #495 |
| F6 | Eingehender Anruf: Zuordnung, Sperrwunsch, unbekannter Anrufer | offen | – | #180 |

## Zahlung

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| Z1 | Ablauf im Stripe-Testmodus | erledigt | siehe `docs/PLAN.md`, Stufe 5 | `docs/runbooks/stripe-test.md` |
| Z2 | Signaturprüfung am Webhook in n8n | erledigt | Claude, 2026-12-22 | `SECURITY.md`, M1 |
| Z3 | Live-Schlüssel, Live-Endpunkt (aus) und Credentials angelegt | erledigt | Adel, 2026-12-23 | #122 |
| Z4 | Test-Zustellung von Stripe an den Webhook | offen | – | #180, M1 |
| Z5 | Live-Credentials an den Nodes, Live-Endpunkt einschalten | offen | – | #180, Abschnitt 2 |
| Z6 | Steuersatz für live in `Config.stripe_tax_rate_id` | offen | – | #180, Abschnitt 2 |
| Z7 | Alte Vorlagen `payment_link_v1`, `payment_confirmation_v1` ausschalten | offen | – | #180, Abschnitt 2 |
| Z8 | Erste echte Rechnung an eigene Adresse, bezahlt, Status `paid` | offen | – | #180, Abschnitt 2 |

## Angebot und Kampagne

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| K1 | Texte der 11 aktiven Kanäle freigegeben und in Airtable | erledigt | Denis (Freigabe), Claude (gelesen), 2026-12-22 | #438, #434 |
| K2 | Preisregel im Quelltext: fester Verkaufspreis, nie unter Einkauf | erledigt | 2026-12-22 | #460, AGENTS.md §5 |
| K3 | Echte Preise und `Max Rabatt %` je Kanal | offen | – | #460 |
| K4 | Kampagne 1 auf `Aktiv` | offen | – | #180, Abschnitt 3 |
| K5 | Kampagne 2: Leitfaden, Kanäle, Rabatt | entfällt als Voraussetzung: Kampagne 1 startet allein, Kampagne 2 ruft erst nach der Rechtsprüfung an | Denis, 2026-12-24, 18:15 Uhr | #638, #21 |

## Datenschutz und Recht

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| R1 | Aufzeichnung: Zugriff, Frist, Ansage im Dialer | entschieden und erledigt; Langfuse 15 Tage laut Denis, nicht nachgeprüft | Denis, 2026-12-17 und 2026-12-21 | #4, #504, #505 |
| R2 | Löschfrist für Leads ohne Kauf: 6 Monate, aktiv | erledigt | Claude (Airtable gelesen), 2026-12-24 | #466, #640 Punkt 9 |
| R3 | Hinweis, dass eine KI spricht, in der Eröffnung | erledigt | Test im Repo | AGENTS.md §5 |
| R4 | „Nicht mehr anrufen“ sperrt den Lead dauerhaft | erledigt im Quelltext | Tests im Repo | #640 Punkt 7, #532 |
| R5 | Fachliche Prüfung (§ 7 UWG, Art. 14 DSGVO) | nach dem Pilot; für Kampagne 2 vor dem ersten Anruf. Das Risiko liegt bis dahin bei der Step2Job GmbH | Denis, 2026-12-22, 13:31 Uhr; Kampagne 2: 2026-12-24, 18:15 Uhr | #155, #638 |
| R6 | Löschfristen je Situation für Anzeigentexte | nach dem Pilot | Denis, 2026-12-06, 01:23 Uhr | #153 |
| R7 | Datenschutz-Hinweis als Seite auf stepsales.net veröffentlichen | offen, Entwurf liegt vor | – | #155, [Entwurf](../compliance/art14-seite-stepsales-net.md) |
| R8 | Transkripte in R2: Frist, Leserechte | offen | – | #180, Kommentar zu #483 |
| R9 | TheirStack-Bedingungen: B2B-Vertrieb ist erlaubt (§ 4.3), Telefonakquise nicht ausdrücklich genannt. § 4.5 verlangt eine Quellenangabe, wenn man Kunden die Daten zeigt | offen: Quellenangabe klären | Claude (gelesen), 2026-12-24 | #155 |

## Sicherheit

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| S1 | Alle öffentlichen Eingänge prüfen Signatur oder Secret | erledigt | Claude, 2026-12-10, danach Tests | `SECURITY.md` |
| S2 | Cloudflare: Zwei-Faktor erzwingen, Rollen prüfen (hoch) | offen | – | #180, H1 |
| S3 | Schlüssel nach dem Aufbau tauschen | offen, Runbook da | – | #180, M3 |
| S4 | Rechte der Claude-Verbindungen | offen | – | #180, M5 |
| S5 | Apify-Token, LiveKit-Secret, n8n-Credentials trennen | offen | – | #180, M4, M6, N4 |
| S6 | Error-Workflow und Timeout für „Zahlung“, „Nach Zahlung“, „Agent-Tools“ | offen | – | #180, N7 |
| S7 | Lücke in `pillow` (kein Fix verfügbar, bei uns nicht erreichbar) | offen, Ausnahme von Denis freigegeben | Claude (PyPI gelesen), 2026-12-24 | #601 |
| S8 | Eigener Nur-Lese-Zugang für Airtable | nach dem Pilot | Denis, 2026-12-22, 13:30 Uhr | `SECURITY.md`, N7 |

## Doku und Handbuch

| Nr. | Punkt | Status | Geprüft von, Datum | Beleg |
| --- | --- | --- | --- | --- |
| D1 | Technische Doku | erledigt | 2026-12-21 | #236, [`docs/technik/`](../technik/README.md) |
| D2 | Runbooks: Kill-Switch, Rollback, Störung, Backup | erledigt | Adel, 2026-12-23 | #227, [`docs/runbooks/`](../runbooks/README.md) |
| D3 | Handbuch: Texte freigeben | offen | – | #180, Kommentar zu #237 |
| D4 | Handbuch: Probe mit einer Person, die das System nicht kennt | offen | – | #180, Kommentar zu #237 |
| D5 | Handbuch: Stellen mit ⏳ nachprüfen, Bilder erneuern | teilweise erledigt: Stellen mit ⏳ am 2026-12-25 geprüft und Zeichen entfernt; Bilder erneuern offen | Claude, 2026-12-25 | #237, [Handbuch](../handbuch/README.md) |

## Abzeichnung

Denis, Kommentar in #238: ausstehend.
