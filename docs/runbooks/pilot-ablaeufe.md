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
| Kunde will einen Menschen sprechen: Ein Kollege ruft zurück | nicht festgelegt | **entschieden, noch nicht gebaut** |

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

## 7. Kunde will einen Menschen sprechen (noch nicht gebaut)

**Entschiedene Regel:** Ein Kollege ruft zurück. Der Lead wird markiert, und das Team bekommt eine Meldung in Telegram. Direkt durchgestellt wird nicht.

**Heute passiert davon nichts automatisch.** Es fehlen die Markierung am Lead, die Meldung und der Satz der Agentin. Den Satz gibt Denis frei. Bis dahin nicht darauf verlassen, dass ein solcher Wunsch auffällt.

## Eskalation

- Beschwerde, Fehlanruf, falsche Zahlung: [`incident.md`](incident.md).
- Wählen sofort stoppen: [`kill-switch.md`](kill-switch.md).

## Offen für Denis

1. Wer ruft zurück, wenn ein Kunde einen Menschen will, und bis wann?
2. Mit welchem Satz kündigt die Agentin den Rückruf an?
3. Wer führt Storno und Erstattung in Stripe aus: nur Denis oder auch Adel?
4. Wer kümmert sich um ein neues Angebot, wenn das alte abgelaufen ist?
