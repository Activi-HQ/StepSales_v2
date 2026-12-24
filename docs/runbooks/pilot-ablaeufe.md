# Runbook: Abläufe im Pilot, die ein Mensch erledigt (#73)

Entschieden von Denis am 2026-12-22, 13:31 Uhr (Europe/Sarajevo), Entscheidungsseite, bestätigt im Chat 13:32 Uhr (#73). Stand der Technik: `main` `5351388`.

| Ablauf | Wer | Stand |
| --- | --- | --- |
| Gesperrte Leads prüfen | Adel, Vertretung Denis | gilt |
| Antworten auf Mails lesen | Denis | gilt |
| Mailbox: auflegen, später erneut versuchen | Agent | gebaut |
| Storno und Erstattung von Hand in Stripe | Denis entscheidet; wer in Stripe klickt, ist nicht festgelegt | gilt, keine Automatik |
| Abgelaufenes Angebot: ein neues schicken | nicht festgelegt | gilt; das neue Angebot entsteht nur in einem Gespräch |
| Anzeige vor dem Anruf nicht extra prüfen | – | gilt, nichts zu tun |
| Kunde will einen Menschen sprechen: Ein Kollege ruft zurück | Mitarbeiter aus dem Callcenter-Vertrieb, bis Ende des nächsten Werktags | gebaut (#637), in n8n übernommen (inaktiv) und auf beiden Agents deployt |

## 1. Gesperrte Leads prüfen (Adel, jeden Werktag bis 10:00 Uhr)

**Auslöser:** jeder Werktag. Ist Adel nicht da, übernimmt Denis.

1. [Voice Control](https://vc.activi.io) → Übersicht → **Prüfliste**. Dort stehen Leads mit `Wählbar` = aus und einer `Fehlernotiz`.
2. Je Lead nach dem Handbuch vorgehen: [04 Leads, „Gesperrte Leads prüfen“](../handbuch/04-leads-rueckrufe-dnc.md#gesperrte-leads-prüfen-prüfliste).

**Kontrolle:** Jeder verbliebene Eintrag ist angesehen und hat einen Grund, warum er gesperrt bleibt.

**Nicht mit entschieden:** wer Leads „in Prüfung“ (`Eligibility Status` = `needs_review`) freigibt und nach welchen Kriterien (#288).

## 2. Antworten auf Angebots- und Follow-up-Mails (Denis, jeden Werktag)

1. Postfach der Antwort-Adresse öffnen (`Config.reply_to`, heute `info@stepsales.net`).
2. Antworten lesen und beantworten. Wer auf ein Angebot antwortet, ist kurz vor dem Kauf.
3. Will jemand keine Nachrichten oder Anrufe mehr: Lead auf `DNC` ([Handbuch 04, „Nicht mehr anrufen“](../handbuch/04-leads-rueckrufe-dnc.md)).

**Achtung:** Das System erkennt Antworten nicht. Follow-up-Mails laufen nach einer Antwort weiter, bis der Lead in Airtable geändert ist.

## 3. Mailbox

Nichts zu tun. Der Agent erkennt die Mailbox, legt ohne Nachricht auf und speichert `voicemail` (`_after_detection` in [`main.py`](../../agent/src/stepsales_agent/main.py)). Der nächste Versuch folgt der Wiederwahl-Regel ([ADR-0016](../adr/0016-wiederwahl-bei-nichterreichen.md)).

## 4. Storno und Erstattung

1. Denis entscheidet über den Fall.
2. Von Hand in Stripe ausführen. Nie per Agent oder Workflow.
3. Am Lead in `Notizen Team` vermerken, nur mit IDs.

Bei einer falschen Zahlung zuerst das [Vorfall-Runbook](incident.md): `Config.payment_enabled` = `false`, in Stripe nichts löschen.

**Achtung:** Im Quelltext der Workflows kommt keine Erstattung vor. `Zahlungen.Status` ändert sich dadurch also nicht von selbst.

Erinnerungen an überfällige Rechnungen laufen über Stripe und werden erst nach den ersten echten Rechnungen eingeschaltet (Entscheidung Denis, 2026-12-05, #73).

## 5. Abgelaufenes Angebot

Ein Angebot wird nicht verlängert, der Kunde bekommt ein neues. Zu einem abgelaufenen Angebot entsteht keine Rechnung (`offer_expired`, [`zahlung.ts`](../../n8n/workflows/src/zahlung.ts)).

Heute legt nur die Agentin im Gespräch ein Angebot an (`create_offer`). Es braucht also einen neuen Anruf oder einen Rückruf des Kunden. Einen Knopf dafür gibt es nicht.

## 6. Ist die Anzeige noch online?

Wird vor dem Anruf nicht extra geprüft. Es kann also vorkommen, dass die Agentin zu einer Anzeige anruft, die schon offline ist.

## 7. Kunde will einen Menschen sprechen (Callcenter-Vertrieb)

**Regel** (Denis, 2026-12-22, 17:07 und 17:08 Uhr, #637): Der Mitarbeiter aus dem Callcenter-Vertrieb ruft zurück, bis Ende des nächsten Werktags. Die Frist ist intern; der Kunde hört nur „Gern, ein Kollege meldet sich bei Ihnen.“ Durchgestellt wird nicht.

**Stand 2026-12-22, 23:52 Uhr:** in „Agent-Tools“ übernommen und auf beiden Agents deployt (live gelesen). „Agent-Tools“ ist aktiv (gelesen am 2026-12-24); im Web-Test sind die Tools simuliert, deshalb kommt bis zum Telefonie-Betrieb keine Meldung an. Eine echte Meldung ist noch nicht geprüft.

1. „Alert“ meldet per Telegram und Mail „Person möchte einen Menschen sprechen“ mit Frist, einer schon vereinbarten Zeit und Lead-Link, spätestens rund 10 Minuten nach dem Gespräch.
2. Lead öffnen. **Steht `DNC` an, nicht anrufen.** Kommt später eine Meldung „Nicht mehr anrufen“, gilt sie.
3. Anrufen und das Ergebnis in `Notizen Team` festhalten, ohne Personendaten.
4. Im `Fehler-Log` den Eintrag auf `Erledigt` setzen.
5. Soll die Agentin den Lead wieder anrufen dürfen: `Fehlernotiz` leeren und `Wählbar` einschalten. Sonst nichts tun, der Lead bleibt gesperrt.

**Kommt keine Meldung an:** Der Wunsch steht auch als `Fehlernotiz` am Lead und damit in der Prüfliste (Abschnitt 1).

**Voraussetzung, noch offen:** Der Mitarbeiter braucht Zugang zu den Telegram-Meldungen und zum Lead.

## Eskalation

- Beschwerde, Fehlanruf, falsche Zahlung: [`incident.md`](incident.md).
- Wählen sofort stoppen: [`kill-switch.md`](kill-switch.md).

## Offen für Denis

1. Wer führt Storno und Erstattung in Stripe aus: nur Denis oder auch Adel?
2. Wer kümmert sich um ein neues Angebot, wenn das alte abgelaufen ist?
