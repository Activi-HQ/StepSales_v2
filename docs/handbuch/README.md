# Handbuch für Nutzer StepSales

- **Stand:** 2026-12-10, Entwurf zur Freigabe durch Denis (#237). Die Tabelle „Was heute schon wirkt“ ist am 2026-12-14 nachgezogen.
- **Quelle:** Quelltext und Doku auf `main`, Commit `e632554`; Änderungen bis `b4b60fd` (#315, #339) nachgelesen und eingearbeitet. Jede Seite nennt ihre Belege.
- **Nicht geprüft:** Was gerade in Airtable steht, was in n8n läuft und was auf LiveKit deployt ist, wurde für dieses Handbuch nicht gelesen. Es gilt der Stand aus den Protokollen ([`n8n/workflows/README.md`](../../n8n/workflows/README.md), [`docs/runbooks/deploy.md`](../runbooks/deploy.md), [`docs/runbooks/dashboard.md`](../runbooks/dashboard.md), Kommentare in #221 und #222).
- **Sprache:** Deutsch. Ob es das Handbuch auch auf Bosnisch und Englisch gibt, entscheidet Denis (offen).

Für wen: alle, die StepSales bedienen, ohne Technikwissen. Was hier steht: wo man klickt und was danach passiert. Wie es technisch gebaut ist, steht in der [technischen Dokumentation](../technik/README.md); dieses Handbuch verweist dorthin und wiederholt sie nicht.

## Inhalt

| Seite | Antwortet auf |
| --- | --- |
| [01 Kampagnen](01-kampagnen.md) | Wie lege ich eine Kampagne an, teste, starte, pausiere und beende sie? Wie pflege ich Leitfaden, Aktion, Lead-Regel und Scraping-Limit? |
| [02 Voice Control](02-voice-control.md) | Was zeigt `vc.activi.io` auf welcher Seite? Was tun die fünf Schalter? |
| [03 Alerts und Tagesbericht](03-alerts-und-tagesbericht.md) | Welche Nachrichten kommen wann? Was tue ich bei welchem Alarm? Wie stoppe ich alles sofort? |
| [04 Leads, Rückrufe, „nicht mehr anrufen“](04-leads-rueckrufe-dnc.md) | Wie prüfe und gebe ich Leads frei? Was passiert mit Rückrufen? Was tun, wenn jemand nicht mehr angerufen werden will? |
| [05 Fehlerfälle](05-fehlerfaelle.md) | Ich sehe eine Meldung oder etwas stimmt nicht: Was bedeutet das, was tue ich? |
| [06 Preise der Kanäle ändern](06-kanal-preise-aendern.md) | Wo ändere ich den Verkaufspreis eines Kanals, ab wann gilt er, wie ersetze ich die Testpreise? |

## Zuerst lesen: Was heute schon wirkt

Viele Teile sind gebaut, aber noch nicht eingeschaltet. Jede Seite markiert das. Kurz:

| Teil | Stand am 2026-12-14 | Beleg |
| --- | --- | --- |
| Airtable-Interface „Kampagnen-Verwaltung“ | angelegt und veröffentlicht. Pflegen geht schon | [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) |
| Kampagnen beim Wählen (Status, Leitfaden, Grenzen) | **noch ohne Wirkung.** Der Dispatcher mit den Kampagnen-Regeln ist seit dem 2026-12-11 in n8n gespeichert, aber inaktiv: Es wählt niemand. Veröffentlicht wird er mit #281 | [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 0 |
| Neue Leads einer Kampagne zuordnen (Lauf „Leads aus Firmen“, von Hand) | in n8n seit 2026-12-10, seit dem 2026-12-14 auf dem neueren Stand von `main`; nur für Kampagnen im Status `Aktiv` oder `Test`. Beim Lauf am 2026-12-10, 16:37 Uhr, standen beide Kampagnen auf `Entwurf`; kein Lead bekam eine Kampagne. Am 2026-12-14 in Airtable gelesen: beide Kampagnen weiter `Entwurf` | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Kampagne am Lead“ und „Stand in n8n: Leads aus Firmen“ |
| Anrufe an echte Nummern | keine. Die Agents laufen im Web-Test-Modus | [`AGENTS.md`](../../AGENTS.md) §1, [`deploy.md`](../runbooks/deploy.md) |
| Voice Control: Übersicht mit Karte „Steuerung“ | deployt auf `vc.activi.io`, zuletzt am 2026-12-22 von `main` `1e114a0` (in Cloudflare gelesen am 2026-12-22), jetzt mit „Freigeben“ und „Ablehnen“ (#288). Der Schreib-Token ist seit dem 2026-12-14, 21:05 Uhr gesetzt; die Schalter sind nicht mehr auf Anzeige beschränkt. Ob ein Schalten klappt, ist laut Runbook nicht geprüft | #221; [`dashboard.md`](../runbooks/dashboard.md), „Deploy-Verlauf“ |
| Voice Control: Seiten Kampagnen, Leads, Scraping, Fehler und Alerts, Berufsgruppen; fünfter Schalter „Hormon-Modul“ | **deployt** seit dem 2026-12-14, 16:03 Uhr (`main` `28e22bf`); PR #401, #402 und #403 seit dem 2026-12-14, 23:40 Uhr; Seite „Gespräche“ (#483) seit dem 2026-12-16. Schreib-Token gesetzt (Zeile oben) | #222, #284, #360, #483; [`dashboard.md`](../runbooks/dashboard.md), „Deploy-Verlauf“ |
| Alert und Tagesbericht | in n8n aktiv. Telegram kommt an; die Mail scheitert, weil in n8n die Gmail-Anmeldung fehlt | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), Übersicht |
| Tagesbericht je Kampagne mit Hinweisen | **in n8n seit 2026-12-14** (#223, #224), erster Bericht nach Zeitplan am 2026-12-15 | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Übernahme Tagesbericht“ |
| Leads in Prüfung freigeben | **noch nicht wirksam** (#288): Karte im Dashboard seit 2026-12-14 deployt (nur Anzeige), Automationen in Airtable laut Schema aus. `lead-core` mit der Regel dazu ist seit dem 2026-12-14 in „Leads aus Firmen“ in n8n | [`airtable/schema.md`](../../airtable/schema.md), „Leads in der Prüfung“; [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Entscheidung der Prüfung“ |
| Kampagne aus einer Datei importieren | **nur Quelltext** (#245): Der Import ist in n8n nicht angelegt. Angelegt wird von Hand | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), „Nur Quelltext: Kampagnen-Import“ |
| Höhe und Regeln des Rabatts | **nicht entschieden** (#229). Bis dahin höchstens 10 % je Aktion | [`AGENTS.md`](../../AGENTS.md) §5 |

Ändert sich einer dieser Punkte, wird diese Tabelle im selben PR nachgezogen.

## Wer darf was

| Regel | Quelle |
| --- | --- |
| Zugang zu Voice Control und zum Interface „Kampagnen-Verwaltung“: Denis und Adel | [`dashboard.md`](../runbooks/dashboard.md), [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) |
| Wortlaut eines Leitfadens, Preise, Rabatte, Rechtsgrundlage: nur Denis | [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 2 |
| Aktivieren einer Kampagne, echte Anrufe, Deploy, Aktivieren eines Workflows: erst nach „bestätige“ von Denis oder Adel (seit dem 2026-12-10 gilt das von Adel gleich) | [`AGENTS.md`](../../AGENTS.md) §4 |
| Ob Adel ohne „bestätige“ anlegen, pausieren oder beenden darf: **nicht geregelt** | [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 5, Frage 1 |

## Begriffe

| Begriff | Bedeutung |
| --- | --- |
| Kampagne | ein Verkaufsprojekt mit eigenem Leitfaden, eigenen Lead-Regeln und eigenen Aktionen |
| Leitfaden | wie die Agentin in einer Kampagne vorgeht: Ziel, Einstieg, Fragen, Einwände, Verbote |
| Aktion | ein benannter Rabatt mit Zeitraum |
| Lead-Regel | welche Firmen in eine Kampagne kommen und wie Anzeigen gesucht werden |
| Lead | eine Firma, die angerufen werden darf (Tabelle `Leads`) |
| Dispatcher | der n8n-Workflow, der alle 2 Minuten (Mo bis Fr, 8 bis 17 Uhr) entscheidet, wer angerufen wird |
| Kill-Switch | das Feld `Config.dial_enabled` in Airtable. Nur bei genau `true` wird gewählt |
| Voice Control | das Dashboard `vc.activi.io`. Keine Sprachsteuerung |
| Testdaten | Häkchen an fast jedem Datensatz. Im Testbetrieb werden nur solche Leads gewählt |
| „bestätige“ | das Freigabewort von Denis für jeden Schritt mit Wirkung nach außen; das von Adel gilt gleich ([`AGENTS.md`](../../AGENTS.md) §4) |

Weitere Begriffe: [technische Dokumentation, „Begriffe“](../technik/README.md#begriffe).

## Bildschirmfotos

Die Bilder in [`bilder/`](bilder/) zeigen Voice Control mit den **fiktiven Testdaten** des lokalen Airtable-Ersatzes (`dashboard/dev/mock-airtable.mjs`), Stand `main` `e632554`, Sprache Deutsch, helles Design. Firmennamen wie „TEST Muster Gastro 24 AG“ sind erfunden. Auf `vc.activi.io` stehen andere Zahlen, und bis zum nächsten Deploy fehlen dort die Seiten außer der Übersicht.

Vom Airtable-Interface „Kampagnen-Verwaltung“ gibt es noch keine Bildschirmfotos: Es lässt sich nur mit Anmeldung in Airtable öffnen. Nachliefern, sobald jemand mit Zugang sie aufnimmt (offen).

## Offen für dieses Handbuch

1. **Probe:** Eine Person, die das System nicht kennt, legt nach [01 Kampagnen](01-kampagnen.md) eine Test-Kampagne an. Das Ergebnis kommt ins Ticket #237. Noch nicht gemacht; Anlegen in der Produktions-Base braucht dafür die Freigabe von Denis.
2. **Sprachen:** Bosnisch und Englisch entscheidet Denis.
3. **Bildschirmfotos aus Airtable** fehlen (siehe oben).
4. **Freigabe der Texte** durch Denis (#237).
