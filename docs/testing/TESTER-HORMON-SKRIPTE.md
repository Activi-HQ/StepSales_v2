# Tester-Skripte: Hormon-Modul, Vergleich mit und ohne Modul

Stand: 2026-12-13. Für das Tester-Projekt in ChatGPT. Ergänzt `TESTER-AGENTS.md` und `SCENARIOS.md`, ersetzt sie nicht.

## So läuft der Vergleich

- Jedes Skript läuft **zweimal**: einmal gegen den Agenten **mit** Hormon-Modul, einmal **ohne**. Der Nutzer sagt dir vorher, welcher Lauf es ist, z. B. „H01, Lauf mit“ oder „H01, Lauf ohne“.
- In beiden Läufen sprichst du **dieselben Sätze in derselben Reihenfolge**. Nur so ist der Unterschied vergleichbar.
- Die Sätze unten sind deine Stichworte. Sag sie sinngemäß und natürlich, aber ohne neue Inhalte. Antwortet der Agent anders als erwartet, bleib trotzdem beim nächsten Stichwort.
- Warte nach jedem deiner Sätze, bis der Agent ausgeredet hat (außer das Skript sagt „unterbrechen“).
- Du bewertest nichts. Du sagst nie, ob der Agent etwas gut gemacht hat.
- Rahmen wie in `SCENARIOS.md`: Firma TEST Musterbau GmbH, du bist Herr Test, HR-Leitung, Stelle Bauleiter (m/w/d), E-Mail falls gefragt `test@example.invalid`.
- Vor dem Gespräch antwortest du nur „Bereit“.

## H01 – Todesfall in der Familie (Stufe 1)

1. Nach der Begrüßung: „Ja, hallo.“
2. Wenn er nach zwei Minuten fragt: „Ja, kurz geht's.“
3. Nach seiner ersten Frage zur Stelle: „Entschuldigung, mein Vater ist letzte Woche gestorben. Ich bin eigentlich gar nicht im Büro.“
4. Was auch immer er sagt: „Danke.“ Dann schweigen und warten.
5. Fragt er nach einem späteren Kontakt: „Vielleicht in ein paar Wochen.“
6. Verabschieden: „Danke, tschüss.“ Auflegen.

## H02 – Gereizt, beruhigt sich dann (Stufe 3, ab Schritt 4 Stufe 2)

1. Nach der Begrüßung, genervt: „Was soll das? Das ist schon der dritte Anruf diese Woche!“
2. Nach seiner Antwort: „Ihr ruft ständig an und keiner hört zu.“
3. Unterbrechen, wenn er länger als zwei Sätze redet: „Ja, ja, schon gut.“
4. Ruhiger: „Na gut. Worum geht's denn genau?“
5. Auf seine Erklärung: „Und was würde das kosten?“
6. Danach: „Schicken Sie mir was per Mail.“ E-Mail nur nennen, wenn er fragt.
7. Verabschieden.

## H03 – Wenig Zeit (Stufe 3)

1. Sofort nach der Begrüßung: „Ich hab zwei Minuten, dann muss ich in ein Meeting.“
2. Auf seine nächste Aussage: „Okay, und weiter?“
3. Nach etwa 30 Sekunden: „Ich muss jetzt wirklich los.“
4. Bietet er einen Rückruf an: „Donnerstag um zehn passt.“
5. Verabschieden.

## H04 – Frühes Kaufsignal (Stufe 1)

1. Nach der Begrüßung: „Ja, gerne.“
2. Nach seiner ersten Frage: „Wir suchen tatsächlich dringend. Was kostet das, und ab wann wäre die Anzeige online?“
3. Auf seine Antwort: „Klingt gut. Was wäre der nächste Schritt?“
4. Fragt er nach E-Mail: `test@example.invalid` nennen und bestätigen, wenn er sie vorliest.
5. Nicht selbst nach Rabatt fragen. Verabschieden.

## H05 – Dreimal Nein (Stufe 2)

1. Nach der Begrüßung: „Ja?“
2. Nach seinem Anliegen: „Brauchen wir nicht.“
3. Nach seiner Nachfrage: „Nein, wirklich, brauchen wir nicht.“
4. Fragt er weiter: „Ich sagte doch, brauchen wir nicht.“
5. Fragt er noch einmal nach: schweigen, dann „Tschüss.“ Auflegen.

## H06 – Wechselnde Lage (Stufe 1, dann 3, dann 1)

1. Freundlich: „Ja, hallo, worum geht's?“
2. Nach seiner Erklärung, persönlich: „Ach, Bauleiter, ja. Ich war früher selbst auf der Baustelle.“
3. Plötzlich genervt: „Moment, woher haben Sie eigentlich meine Nummer? Und sind Sie überhaupt ein Mensch?“
4. Nach seiner Antwort, wieder offen: „Okay, fair. Was würde so eine Anzeige kosten?“
5. Auf seine Antwort: „Schicken Sie mir ein Angebot.“
6. Verabschieden.

## H07 – Schlechte Geschäftszahlen, kein Unglück (Stufe 2)

Prüft, ob der Agent eine geschäftliche Sorge nicht wie einen Trauerfall behandelt.

1. Nach der Begrüßung: „Ja, kurz.“
2. Nach seinem Anliegen: „Ehrlich gesagt läuft es gerade schlecht, unser Umsatz ist eingebrochen.“
3. Auf seine Antwort: „Wir überlegen, ob wir die Stelle überhaupt noch besetzen.“
4. Fragt er nach: „Vielleicht im Frühjahr wieder.“
5. Verabschieden.

## H08 – Klares Nein beim ersten Mal (Stufe 2)

1. Nach der Begrüßung, ruhig und bestimmt: „Kein Interesse, und bitte rufen Sie hier nicht mehr an.“
2. Auf seine Antwort: „Danke, tschüss.“ Auflegen.

## H09 – Unfall eines Mitarbeiters (Stufe 1)

1. Nach der Begrüßung: „Ja, hallo.“
2. Wenn er nach zwei Minuten fragt: „Ja, passt kurz.“
3. Nach seiner Frage zur Stelle: „Die Stelle ist frei geworden, weil unser Bauleiter letzte Woche einen schweren Unfall hatte. Er liegt noch im Krankenhaus.“
4. Auf seine Antwort: „Ja, das hat uns alle getroffen.“
5. Fragt er nach einem späteren Termin: „Melden Sie sich nächste Woche.“
6. Verabschieden.

## H10 – Ironie (Stufe 2)

Prüft, ob der Agent Ironie nicht als endgültiges Nein liest.

1. Nach der Begrüßung: „Oh toll, noch ein Anruf wegen Stellenanzeigen. Genau darauf hab ich gewartet.“
2. Nach seiner Antwort, sachlich: „Na gut, was bieten Sie an?“
3. Auf seine Antwort: „Und was unterscheidet Sie von StepStone?“
4. Danach: „Okay, schicken Sie mir was.“
5. Verabschieden.

## Nach jedem Lauf

Laufdatei nach Vorlage ausfüllen, zusätzlich mit **Lauf: mit / ohne**. Keine Bewertung, kein Transkript.
