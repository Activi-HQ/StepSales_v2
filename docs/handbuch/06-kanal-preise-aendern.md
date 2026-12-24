# 06 Preise der Kanäle ändern

- **Stand:** 2026-12-22, `main` `5351388`. Preise und Häkchen der aktiven Kanäle an diesem Tag in Airtable gelesen, nichts geändert.
- **Für wen:** Denis. Preise legt nur er fest ([Handbuch, „Wer darf was“](README.md#wer-darf-was)).
- **Dauer der Testpreise:** bis zum ersten echten Kunden (Entscheidung Denis, 2026-12-22, 13:27 Uhr, #460).

**Kurz:** Du änderst eine Zahl in Airtable. Mehr ist nicht nötig, kein Code und kein Deploy. Die Agentin verkauft zu dieser Zahl. Rabatt gibt sie nur, wenn die Kampagne einen hat (`Aktionen`) und der Kanal ihn erlaubt (`Max Rabatt %`), und nie unter unseren Einkaufspreis.

## Wo die Preise stehen

Airtable → Base **StepSales** → Tabelle **Kanäle**. Jede Zeile ist ein Kanal. Filtere auf `Aktiv` = an, dann siehst du nur die Kanäle, die zählen (heute 11 von 198).

| Feld | Was es bedeutet | Änderst du es? |
| --- | --- | --- |
| `Verkaufspreis netto` | Was der Kunde bezahlt, ohne Mehrwertsteuer | **Ja, das ist dein Preis** |
| `Listenpreis SC` | Marktpreis: was der Kanal laut Liste kostet | Ja, wenn sich der Listenpreis ändert |
| `Einkauf netto` | Was wir selbst bezahlen. Die Agentin erfährt ihn nie | Nur, wenn sich unser Einkauf ändert |
| `Max Rabatt %` | Höchster Rabatt auf diesen Kanal. 10 heißt 10 %, leer oder 0 heißt kein Rabatt. Das Feld gibt es seit dem 2026-12-22. Dazu braucht die Kampagne einen Rabatt in `Aktionen` (⏳ gilt nach der Übernahme in n8n, #460) | Ja, das ist dein Spielraum für die Agentin |
| `Aktiv` | Häkchen an: Der Kanal darf angeboten werden | Ja, zum Ein- und Ausschalten |
| `Rabatt zum Marktpreis %` | Rechnet Airtable selbst aus. Nur zur Ansicht | Nein |

## Einen Preis ändern

1. **Zeitpunkt wählen:** am besten, wenn nicht gewählt wird. Ändert sich der Preis mitten in einem Gespräch, kann die Agentin erst den alten Preis nennen und dann ein Angebot zum neuen anlegen.
2. Tabelle **Kanäle** öffnen und die Zeile des Kanals suchen.
3. In `Verkaufspreis netto` die neue Zahl eintragen, ohne Mehrwertsteuer.
4. Prüfen: Die Zahl ist mindestens so hoch wie `Einkauf netto`. Sonst wird der Kanal nicht mehr angeboten.
5. Enter drücken. Airtable speichert sofort. Vertippt? Die alte Zahl einfach wieder eintragen.

## Ab wann der neue Preis gilt

| Was | Welcher Preis |
| --- | --- |
| Jede neue Empfehlung und jedes neue Angebot | sofort der neue. n8n liest die Tabelle jedes Mal frisch |
| Angebote, die schon angelegt sind | weiter der alte. Der Preis ist im Angebot festgeschrieben |
| Rechnung zu einem alten Angebot | der Preis aus diesem Angebot |

Soll ein Kunde mit altem Angebot den neuen Preis bekommen, braucht er ein neues Angebot.

Der Preis beeinflusst auch die Auswahl: Passen zwei Kanäle gleich gut, kommt der günstigere zuerst. Nennt der Kunde ein Budget, fallen teurere Kanäle weg.

## Rabatt erlauben

- Trage je Kanal in `Max Rabatt %` die Obergrenze ein, zum Beispiel `10`. Leer heißt: kein Rabatt.
- Trage für die Kampagne in `Aktionen` den Rabatt ein (`Prozent`, `Aktiv` an). **Es gilt der kleinere der beiden Werte.** Fehlt einer, gibt es keinen Rabatt.
- **Nie unter Einkauf:** Führt der eingetragene Rabatt unter `Einkauf netto`, gibt es auf diesen Kanal **gar keinen** Rabatt. Beispiel: Einkauf 700 €, Verkauf 770 €, eingetragen 10. 10 % wären 693 €, also gibt es keinen Rabatt. Trage dann einen kleineren Wert ein, hier höchstens 9. Das System kürzt nicht selbst, damit die Agentin unseren Einkaufspreis nicht ausrechnen kann.
- **Mehrere Kanäle in einem Angebot:** Es gilt der kleinste Wert. Ist ein Kanal ohne Eintrag dabei, gibt es auf das ganze Angebot keinen Rabatt.

## Wann ein Kanal nicht angeboten wird

Es reicht, wenn **einer** dieser Punkte zutrifft:

- `Aktiv` ist aus.
- `Einkauf netto` ist leer oder 0.
- `Listenpreis SC` ist leer oder 0.
- `Verkaufspreis netto` ist leer oder 0.
- `Verkaufspreis netto` ist niedriger als `Einkauf netto`.

Es kommt dazu keine Meldung je Kanal. Erst wenn **kein** Kanal mehr anbietbar ist, schaltet das System auf Testbetrieb und ruft nur noch Test-Leads an. Das zeigen Voice Control und der Tagesbericht.

Kein Hindernis ist ein Verkaufspreis über dem Marktpreis: Das wird nicht gesperrt (Entscheidung Denis, 2026-12-22, 13:27 Uhr, #435). `Rabatt zum Marktpreis %` ist dann negativ.

## Testpreise vor dem ersten echten Kunden ersetzen

Bei allen 11 aktiven Kanälen steht heute `Listenpreis SC` = 3.500 € und `Verkaufspreis netto` = 3.000 €. Das sind Testwerte. **Das System erkennt sie nicht als Testwerte und sperrt sie nicht.** Bleiben sie stehen, bekommt ein echter Kunde ein Angebot über 3.000 €.

1. **Alte Marktpreise öffnen:** Sie sind in [#460, Kommentar vom 2026-12-16](https://github.com/dsactivi-2/StepSales_v2/issues/460#issuecomment-7759294861) gesichert.
2. **Marktpreis je Kanal eintragen** (`Listenpreis SC`). Vorher beim Anbieter nachsehen, ob der gesicherte Wert noch stimmt. Quelle und Datum in `Notiz` schreiben.
3. **Fünf Kanäle hatten keinen Marktpreis:** sekretaerin.de (30 Tage), indeed.de 600 € Budget, Kleinanzeigen + Google for Jobs, salesjob.de, LinkedIn Pro (PJAS). Dort den Marktpreis neu heraussuchen. Leer lassen heißt: Der Kanal wird nicht angeboten.
4. **Verkaufspreis je Kanal eintragen** (`Verkaufspreis netto`). Einen Vorschlag macht das System nicht.
5. **Kanäle ohne fertigen Preis:** `Aktiv` ausschalten, bis der Preis steht.

Die Agentin darf Listenpreis und Ersparnis erst nennen, wenn die echten Preise stehen (Entscheidung Denis, 2026-12-22, 13:27 Uhr, #435). Heute bekommt sie den Marktpreis gar nicht.

### Checkliste

- [ ] Kein aktiver Kanal hat noch 3.500 € und 3.000 €
- [ ] Jeder aktive Kanal hat Einkauf, Marktpreis und Verkaufspreis
- [ ] Bei jedem aktiven Kanal ist der Verkaufspreis mindestens so hoch wie der Einkauf
- [ ] Quelle und Datum des Marktpreises stehen in `Notiz`
- [ ] Kanäle ohne fertigen Preis sind nicht `Aktiv`
- [ ] In `Angebote` gibt es kein offenes Angebot an einen echten Kunden mit Testpreis
- [ ] Voice Control meldet nicht „kein Kanal ist anbietbar“

## Danach kontrollieren

1. In **Kanäle** die geänderte Zeile noch einmal lesen: Stimmen Zahl und Häkchen? Eine Null zu viel fällt an `Rabatt zum Marktpreis %` auf.
2. In Voice Control die Übersicht öffnen: Der blaue Hinweis „Testbetrieb“ darf nicht „kein Kanal ist anbietbar“ nennen. Andere Gründe für den Testbetrieb haben nichts mit den Preisen zu tun ([02](02-voice-control.md)).
3. Beim nächsten neuen Angebot in der Tabelle **Angebote** das Feld `Positionen` ansehen: Dort steht der verwendete Preis je Kanal.

Ein Testgespräch im Browser (Web-Test) zeigt deine Preise **nicht**: Es arbeitet mit nachgebauten Daten, nicht mit Airtable.

Hat ein Kunde schon einen falschen Preis bekommen: [Vorfall-Runbook](../runbooks/incident.md).

## Belege

| Aussage | Quelle |
| --- | --- |
| Preis = `Verkaufspreis netto`; wann ein Kanal nicht anbietbar ist | [`agent-tools.ts`](../../n8n/workflows/src/agent-tools.ts), Funktion `kanalPreis` |
| Höchstrabatt je Kanal, nie unter Einkauf | `agent-tools.ts`, Funktion `kanalMaxRabatt` und Node „Offer: calculate“ |
| Jeder Aufruf liest Airtable neu; Reihenfolge und Budget | `agent-tools.ts`, Nodes „List active channels“, „Offer: find channels“, „Channels result“ |
| Altes Angebot behält seinen Preis, auch auf der Rechnung | [`schema.md`](../../airtable/schema.md), `Angebote.Positionen`; [`zahlung.ts`](../../n8n/workflows/src/zahlung.ts) (`Endpreis`, `Positionen`) |
| Kein anbietbarer Kanal → Testbetrieb | [`dispatcher.ts`](../../n8n/workflows/src/dispatcher.ts), Node „Find offerable channels“; `schema.md`, Regel 3 |
| Testpreise und gesicherte Marktpreise | #460, Kommentare vom 2026-12-16 |
| Web-Test mit nachgebauten Tools | [`AGENTS.md`](../../AGENTS.md) §8 |
