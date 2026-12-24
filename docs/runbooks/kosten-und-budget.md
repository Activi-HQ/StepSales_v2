# Kosten je Anruf, Kosten je Lead und Monatsbudget (#233)

Stand: 2026-12-14 · Dashboard deployt (16:03 Uhr, `main` `28e22bf`), Tagesbericht seit 2026-12-14 in n8n (ohne Preise und Budgets in `Config` zeigt er keine Zeile), keine `Config`-Schlüssel in Airtable angelegt.

## Wofür

- Der Pilot-Report (#21) kann Kosten je Anruf, je Lead und je Kampagne ausweisen.
- Ein Monatsbudget je Anbieter wird nicht unbemerkt überschritten: Warnung bei 60 % und 85 % (Stufen aus dem Ticket), dazu bei 100 %.

## Offen (nicht erfunden)

- **Preise und Budgets entscheidet Denis** (#73, Punkt 8; Entscheidung vom 2026-12-22, 13:29 Uhr: erst nach dem Pilot). Alle zwölf Schlüssel `kosten_*` und `budget_*` sind leer und in Airtable nicht angelegt. Ohne Wert zeigt das Dashboard einen Strich und der Tagesbericht keine Zeile; es gibt keinen Alert.
- **Preislisten gelesen am 2026-12-24** (Vorschlag, von Denis nicht freigegeben, nicht in Airtable):

  | Schlüssel | Vorschlag | Quelle und Rechnung |
  | --- | --- | --- |
  | `kosten_livekit_usd_je_min` | 0.024 | LiveKit-Preisliste (über den LiveKit-Zugang gelesen, Tarif Ship oder Scale): Agent 0,01 + SIP 0,004 + Aufzeichnung und Protokolle etwa 0,01. Freiminuten des Tarifs sind nicht abgezogen, also eher zu hoch |
  | `kosten_openai_usd_je_min` | 0.05 | [OpenAI](https://developers.openai.com/docs/pricing): `gpt-live-1.2` 0,05 je aktive Minute. Die Kosten des Backend-Modells `gpt-6-luna` kommen dazu und sind nicht gemessen, also Untergrenze |
  | `kosten_stripe_prozent` / `kosten_stripe_fix_eur` | 1.9 / 0.25 | [Stripe Deutschland](https://stripe.com/en-DE/pricing): Karte aus dem EWR 1,5 % + 0,25 €, dazu 0,4 % je bezahlter Rechnung. Andere Karten kosten mehr |
  | `kosten_telefonie_usd_je_min` | offen | sipgate: hängt vom Tarif ab, der nicht im Repo steht |
- Rundet ein Anbieter auf ganze Minuten auf, ist die gerechnete Zahl eine Untergrenze (die Rechnung nimmt die Sekunden genau).

## Quelle jeder Zahl

| Zahl | Wo | gemessen oder gerechnet | Grundlage |
| --- | --- | --- | --- |
| Gesprächsminuten | Dashboard, Tagesbericht | gemessen | `Anrufe.Dauer Sek` (schreibt der Agent mit `log_call_outcome`). Anrufe ohne Dauer zählen nicht mit |
| Kosten LiveKit | Dashboard, Tagesbericht | gerechnet | Minuten × `Config.kosten_livekit_usd_je_min` |
| Kosten Telefonie | Dashboard, Tagesbericht | gerechnet | Minuten × `Config.kosten_telefonie_usd_je_min`. Gilt für alle Anrufe in `Anrufe`, auch solche im Web-Test ohne SIP |
| Kosten OpenAI | Dashboard, Tagesbericht | gerechnet | Minuten × `Config.kosten_openai_usd_je_min` (aus den Token-Preisen auf Minuten umgerechnet, von Hand) |
| Kosten je Anruf | Dashboard (Karte je Kampagne), Tagesbericht | gerechnet | Summe der drei Posten ÷ Anrufe mit Dauer. Fehlt ein Preis, steht „nicht alle Preise eingetragen“ |
| Apify-Kosten | Dashboard, Tagesbericht | gemessen | `Quell-Läufe.Kosten USD` der Läufe, deren `Provider` nicht `theirstack` ist (Apify ist nur Reserve, ADR-0030) |
| TheirStack-Credits | Dashboard, Tagesbericht | gemessen | `Quell-Läufe.Credits verbraucht` der Läufe mit `Provider` = `theirstack` |
| Kosten je Lead | Dashboard (Karte je Kampagne) | gerechnet aus gemessenen Werten | Apify-USD bzw. TheirStack-Credits der Läufe der Kampagne (`Quell-Läufe.Kampagne`) ÷ Leads der Kampagne |
| Stripe-Gebühren | Dashboard, Tagesbericht | gerechnet | je bezahlter Zahlung des Monats (`Zahlungen.Bezahlt am`): `kosten_stripe_fix_eur` + `Betrag erhalten` × `kosten_stripe_prozent` ÷ 100 |

Die Rechnung steht zweimal, mit denselben Regeln: `dashboard/src/costs.ts` (Tests `dashboard/test/costs.test.ts`) und im Node „Build report“ von `n8n/workflows/src/tagesbericht.ts` (Tests `agent/tests/test_n8n_tagesbericht.py`).

## Monatsbudget und Warnstufen

- Monat = Kalendermonat in `Config.timezone` (Dashboard) bzw. Europe/Berlin (Tagesbericht). Das Dashboard zählt bis jetzt, der Tagesbericht bis zum Ende seines Zeitraums (Vortag).
- Das Budget zählt **alle Daten, auch Testdaten**: Kosten entstehen auch im Test. Die Karten je Kampagne folgen dagegen dem Filter Alle, Echtdaten, Testdaten.
- Stufen aus `Config.budget_warnstufen_prozent`, Vorgabe `60,85`. Unter der ersten Stufe: keine Markierung; ab der ersten 🟡, ab der zweiten 🟠, ab 100 % 🔴.
- Kein Lauf im Monat ergibt 0 (Apify, TheirStack). Nur Läufe ohne gespeicherten Wert ergeben „kein Wert“, nie 0. Fehlt der Wert nur bei einem Teil der Läufe (oder bei einer bezahlten Zahlung `Betrag erhalten`), steht der Verbrauch mit „unvollständig, Untergrenze“.

### Wo die Warnung erscheint

- **Dashboard**, Seite „Kampagnen“, Abschnitt „Kosten und Budget im Monat“: je Anbieter Verbrauch, Budget, Anteil, Stufe und Quelle. Sind Anrufe oder Quell-Läufe gekürzt, steht der Hinweis „Untergrenze“.
- **Tagesbericht** (Mo–Fr 07:30, Telegram-Gruppe und E-Mail): Zeile „Kosten Anrufe“ für den Zeitraum, darunter „Budget <Monat>“ mit einer Zeile je Anbieter, der ein Budget hat. Es gibt keinen eigenen Eintrag im Fehler-Log und keinen Weg über „Alert“: Die Warnung kommt einmal je Werktag, solange die Stufe erreicht ist.

## Werte eintragen (nach Entscheidung von Denis)

1. Preise auf den offiziellen Preisseiten lesen, Datum notieren.
2. Werte im Issue nennen; „bestätige“ von Denis abwarten (Schreiben in Produktions-Airtable, AGENTS.md §4).
3. Schlüssel in `Config` anlegen: Zahl mit Punkt oder Komma als Dezimaltrenner, ohne Einheit und **ohne Tausenderpunkt** („1.500“ gilt als ungültig, `1500` schreiben). Für Stripe beide Werte eintragen, eine fehlende feste Gebühr als `0`. USD für die drei Minutenpreise und die Budgets LiveKit, Telefonie, OpenAI, Apify; Euro für Stripe; Credits für TheirStack.
4. `airtable/schema.md`, Abschnitt „Config-Schlüssel“: Wert und Datum eintragen.

## Kontrolle danach

- Dashboard, Seite „Kampagnen“: Die Budgetzeile des Anbieters zeigt Verbrauch und Anteil statt „kein Budget in Config“.
- Stichprobe: Minuten einer Kampagne in Airtable summieren (`Anrufe.Dauer Sek` ÷ 60) und mit dem Preis malnehmen; das Ergebnis muss der Karte entsprechen.
- Nächster Tagesbericht: Abschnitt „Budget“ erscheint (erst nach Übernahme des Workflows nach n8n, eigenes „bestätige“).

## Eskalation

Budget überschritten (🔴): Denis entscheidet, ob gewählt bzw. geladen wird. Wählen stoppen: [`kill-switch.md`](kill-switch.md). Lead-Abruf stoppen: `Lead-Regeln.Scraping aktiv` aus (Schalter im Dashboard, #221).
