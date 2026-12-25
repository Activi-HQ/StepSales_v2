# Handbuch für Nutzer StepSales

- **Stand:** 2026-12-25, Entwurf zur Freigabe durch Denis (#180). Am 2026-12-25 sind alle Stellen geprüft, die mit ⏳ als ungeprüft markiert waren; das Zeichen gibt es nicht mehr.
- **Quelle:** Quelltext und Doku auf `main`, gelesen am 2026-12-23; Dashboard zuletzt deployt am 2026-12-25 von `main` `140282b`, n8n-Stand mit Alert und Tagesbericht vom 2026-12-22 und „Agent-Tools“ vom 2026-12-23. Jede Seite nennt ihre Belege.
- **Nicht geprüft:** Was gerade in Airtable steht, was in n8n läuft und was auf LiveKit deployt ist, wurde für dieses Handbuch nicht selbst gelesen. Ausnahmen: Der Schaltzustand der Workflows wurde am 2026-12-25 in n8n gelesen, der Status der Kampagnen und Leitfäden am selben Tag in Airtable. Es gilt der dokumentierte Stand aus den Protokollen ([`n8n/workflows/README.md`](../../n8n/workflows/README.md), [`docs/runbooks/deploy.md`](../runbooks/deploy.md), [`docs/runbooks/dashboard.md`](../runbooks/dashboard.md), Kommentare in #221 und #222).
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

| Teil | Stand am 2026-12-25 | Beleg |
| --- | --- | --- |
| Airtable-Interface „Kampagnen-Verwaltung“ | angelegt und veröffentlicht. Pflegen geht schon | [`kampagnen-verwaltung.md`](../runbooks/kampagnen-verwaltung.md) |
| Kampagnen beim Wählen (Status, Leitfaden, Grenzen) | Der Dispatcher mit den Kampagnen-Regeln ist seit dem 2026-12-22, 18:48 Uhr in n8n und seit dem 2026-12-23 aktiv und veröffentlicht (in n8n gelesen). Gewählt wird nur bei eingeschaltetem Wählbetrieb (`Config.dial_enabled`, Stand im [Live-Status (#806)](https://github.com/dsactivi-2/StepSales_v2/issues/806)); die Agents laufen im Web-Test | [`kampagnen-betrieb.md`](../runbooks/kampagnen-betrieb.md), Abschnitt 0; [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Lebenszeichen des Dispatchers“ |
| Neue Leads einer Kampagne zuordnen (Lauf „Leads aus Firmen“, von Hand) | in n8n seit 2026-12-10, seit dem 2026-12-22 auf dem neueren Stand von `main`; nur für Kampagnen im Status `Aktiv` oder `Test`. Beim Lauf am 2026-12-10, 16:37 Uhr, standen beide Kampagnen auf `Entwurf`; kein Lead bekam eine Kampagne. Am 2026-12-25 in Airtable gelesen: Kampagne 1 steht auf `Test`, ihre drei Leitfäden auch; Kampagne 2 steht auf `Entwurf` | [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Kampagne am Lead“ und „Stand in n8n: Leads aus Firmen“ |
| Anrufe an echte Nummern | keine. Die Agents laufen im Web-Test-Modus | [`AGENTS.md`](../../AGENTS.md) §1, [`deploy.md`](../runbooks/deploy.md) |
| Voice Control: Übersicht mit Karte „Steuerung“ | deployt auf `vc.activi.io`, zuletzt am 2026-12-25, 13:14 Uhr, von `main` `140282b` (Version `b6733d6d-c88d-4226-ba16-0b7ca4fa4d62`), mit „Freigeben“ und „Ablehnen“ (#288), Wächter (#696) und Kachel „Gesprächsqualität“ (#313). Der Schreib-Token ist seit dem 2026-12-14, 21:05 Uhr gesetzt; die Schalter sind nicht mehr auf Anzeige beschränkt. Ob ein Schalten klappt, ist laut Runbook nicht geprüft; Freigeben ist an einem Test-Lead geprüft, Ablehnen und DNC nicht | #221; [`dashboard.md`](../runbooks/dashboard.md), „Deploy-Verlauf“ und „Leads in Prüfung freigeben und ablehnen“ |
| Voice Control: Seiten Kampagnen, Leads, Gespräche, Scraping, Fehler und Alerts, Berufsgruppen; fünfter Schalter „Hormon-Modul“ | **deployt**, zuletzt mit Version `b6733d6d` vom 2026-12-25; die Karte „Kampagne aus Datei anlegen“ (#245) ist eingerichtet und mit Testdaten geprüft; Seite „Gespräche“ (#483) seit dem 2026-12-16. Die Transkript-Ablage ist noch inaktiv, deshalb steht dort „kein Transkript in der Ablage“. Schreib-Token gesetzt (Zeile oben) | #222, #284, #360, #483; [`dashboard.md`](../runbooks/dashboard.md), „Deploy-Verlauf“; [`transkripte.md`](../runbooks/transkripte.md) |
| Wächter (#696) | deployt am 2026-12-23 mit Version `b96c7e06`: prüft n8n, LiveKit, Stripe, Apify und den Alert-Workflow und meldet Ausfälle direkt an Telegram. Im Worker-Log und mit einer Probe-Nachricht geprüft; die Seite nach der Anmeldung wurde nicht geprüft | [`dashboard.md`](../runbooks/dashboard.md), „Wächter“ |
| Alert und Tagesbericht | in n8n aktiv. Telegram kommt an; die Mail scheitert, weil in n8n die Gmail-Anmeldung fehlt. Kostendeckel (#223) und Lebenszeichen des Dispatchers (#536) sind seit 2026-12-22 in n8n | [`n8n/workflows/README.md`](../../n8n/workflows/README.md), Übersicht; [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Kostendeckel im Alert“ und „Lebenszeichen des Dispatchers“ |
| Tagesbericht je Kampagne mit Hinweisen | **in n8n seit 2026-12-14** (#223), Textversion der Kampagne seit 2026-12-22 (#224) | [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Übernahme Tagesbericht“ und „Textversion der Kampagne“ |
| Leads in Prüfung freigeben | **wirksam in Voice Control** seit dem 2026-12-22 (#288), Freigeben mit einem Test-Lead geprüft. Im Airtable-Interface wirkt eine Freigabe erst, wenn die Automationen eingeschaltet sind (aus) | [`dashboard.md`](../runbooks/dashboard.md), „Leads in Prüfung freigeben und ablehnen“ |
| Kampagne aus einer Datei importieren | **nutzbar seit 2026-12-25** (#245), bisher nur mit Testdaten gelaufen: Voice Control, Seite „Kampagnen“, Karte „Kampagne aus Datei anlegen“. Es entsteht immer ein Entwurf; die Rechtsgrundlage trägt ein Mensch ein | [`n8n/workflows/CHRONIK.md`](../../n8n/workflows/CHRONIK.md), „Kampagnen-Import“ |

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

Die Bilder in [`bilder/`](bilder/) zeigen Voice Control mit den **fiktiven Testdaten** des lokalen Airtable-Ersatzes (`dashboard/dev/mock-airtable.mjs`), Stand `main` `e632554`, Sprache Deutsch, helles Design. Firmennamen wie „TEST Muster Gastro 24 AG“ sind erfunden. Auf `vc.activi.io` stehen andere Zahlen; alle Seiten sind inzwischen deployt, die Bilder können aber von der aktuellen Oberfläche abweichen.

Vom Airtable-Interface „Kampagnen-Verwaltung“ gibt es noch keine Bildschirmfotos: Es lässt sich nur mit Anmeldung in Airtable öffnen. Nachliefern, sobald jemand mit Zugang sie aufnimmt (offen).

## Offen für dieses Handbuch

1. **Probe:** Eine Person, die das System nicht kennt, legt nach [01 Kampagnen](01-kampagnen.md) eine Test-Kampagne an. Das Ergebnis kommt ins Ticket #237. Noch nicht gemacht; Anlegen in der Produktions-Base braucht dafür die Freigabe von Denis.
2. **Sprachen:** Bosnisch und Englisch entscheidet Denis.
3. **Bildschirmfotos aus Airtable** fehlen (siehe oben).
4. **Freigabe der Texte** durch Denis (#237).
