# 08 Hormon-Modul: was wann wie gesteuert wird

- **Stand:** 2026-12-13 (#360, [ADR-0033](../adr/0033-hormon-modul.md)); seit PR #361, #362 und #363 auf `main`, am 2026-12-14 auf `450a081` gelesen. Agents mit dem Modul deployt, Dispatcher und Inbound in n8n übernommen und aktiv (geprüft am 2026-12-25); Dashboard-Schalter deployt am 2026-12-14; `Config.hormones_enabled` = `true` seit 2026-12-14. Inbetriebnahme: #367
- **Dateien:** [`agent/src/stepsales_agent/hormones.py`](../../agent/src/stepsales_agent/hormones.py) (Werte, Regeln, Hinweise), [`prompts.py`](../../agent/src/stepsales_agent/prompts.py) (Prompt-Zusätze), [`sales_agent.py`](../../agent/src/stepsales_agent/sales_agent.py) (Tool), [`call_context.py`](../../agent/src/stepsales_agent/call_context.py) (Schalter), Tests in [`agent/tests/test_hormones.py`](../../agent/tests/test_hormones.py)
- **Nicht geprüft:** wie GPT-Live sich mit dem Modul im Gespräch tatsächlich verhält. Dafür gibt es die Szenarien H01 bis H06 in [`docs/testing/SCENARIOS.md`](../testing/SCENARIOS.md); noch ist keines gelaufen. Vor dem Pilot sind sie keine Pflicht (Entscheidung Denis, Sprachchat, 2026-12-24, 16:48 Uhr, #367).

Das Hormon-Modul ist optional und standardmäßig **aus**. Ist es an, meldet das Backend-Modell von GPT-Live die Lage des Gesprächs, der Code rechnet daraus fünf Hormonwerte und schickt der Sprecherin bei einem Profilwechsel genau einen Hinweis. Ist es aus, sind Prompt und Tools Zeichen für Zeichen wie ohne Modul (Test `test_prompt_unchanged_when_off`).

## 1. Ein- und ausschalten

| Weg | Wo | Wirkt ab |
| --- | --- | --- |
| Betrieb, ausgehend | `Config.hormones_enabled` in Airtable (`true`/`false`); der Dispatcher gibt ihn als `hormones_enabled` in den Dispatch-Metadaten mit (seit PR 2 zu #360, in n8n aktiv) | nächster Anruf |
| Betrieb, eingehend | derselbe Schlüssel; n8n gibt ihn in der Antwort von `lookup_caller` mit (seit PR 2 zu #360, in n8n aktiv) | nächster Anruf |
| Dashboard Voice Control | Schalter „Hormon-Modul der Agentin“ in der Karte „Steuerung“ (seit PR 3 zu #360, deployt am 2026-12-14; ohne `AIRTABLE_WRITE_TOKEN` nur Anzeige); schreibt `Config.hormones_enabled`, nur wenn der Schlüssel genau einmal in Airtable steht | nächster Anruf |
| Web-Test (Agent Console) | Umgebungsvariable `STEPSALES_WEB_TEST_HORMONES=true`, nur zusammen mit `STEPSALES_WEB_TEST=true` | nach Neustart des Agents |

Regeln:

- Nur der Boolean `true` schaltet ein. Fehlt das Feld oder steht etwas anderes darin, bleibt das Modul aus (fail-closed); ein ungültiger Wert erscheint als Warnung im Log.
- Ein laufendes Gespräch lässt sich nicht umschalten: Tool und Prompt stehen beim Start fest.
- Bei einem eingehenden Anruf gilt der Wert aus der ersten Suche vor dem Gespräch.

## 2. Wer entscheidet was

| Schritt | Wer | Was |
| --- | --- | --- |
| 1 | Sprecherin (GPT-Live) | merkt, dass sich die Lage deutlich ändert, und lässt sie still melden (Prompt-Abschnitt „Gesprächslage“) |
| 2 | Backend-Modell | **entscheidet die Lage** und ihre Stärke und ruft `update_hormones` auf. Auch bei jeder anderen delegierten Aufgabe meldet es eine geänderte Lage mit |
| 3 | Code | lässt die Werte abklingen, rechnet die Änderung der Lage ein, bestimmt das Profil (Tabellen unten) |
| 4 | Code | bei einem Profilwechsel: **ein** Hinweis an die Sprecherin über `append_instructions` (GPT-Live) bzw. `update_instructions` (Gemini) |
| 5 | Sprecherin | folgt dem neuesten Hinweis; die Pflichtregeln (KI-Offenlegung, E-Mail bestätigen, „nicht mehr anrufen“) gelten immer |

Warum der Hinweis angehängt wird: Bei GPT-Live lassen sich die Anweisungen im Gespräch nicht ersetzen (LiveKit-Doku „OpenAI GPT-Live“, Abschnitt „Voice and backend instructions“). Erlaubt ist das Anhängen, höchstens 500 Tokens je Aufruf. Jeder Hinweis beginnt deshalb mit:

> Lage-Hinweis (gilt ab jetzt und ersetzt alle früheren Lage-Hinweise):

## 3. Die fünf Hormone

| Hormon | Bedeutung | Grundwert |
| --- | --- | --- |
| `cortisol` | Anspannung, Vorsicht | 0,20 |
| `dopamin` | Momentum, Abschlussnähe | 0,40 |
| `oxytocin` | Beziehung, Wärme | 0,40 |
| `adrenalin` | Dringlichkeit, Zeitdruck | 0,20 |
| `gaba` | Zurückhaltung, Gespräch beenden | 0,10 |

Vor jeder Meldung rückt jeder Wert um 30 % zum Grundwert zurück. Alle Werte bleiben zwischen 0,00 und 1,00.

## 4. In welcher Lage welche Werte

Werte in der Tabelle gelten für die Stärke „mittel“. Bei „niedrig“ zählt die Hälfte (0.5), bei „hoch“ das Anderthalbfache (1.5). `=` heißt: Der Wert wird fest gesetzt, unabhängig von Stärke und Vorgeschichte. `schlechte_nachricht` und `endgueltiges_nein` wirken deshalb schon bei Stärke „niedrig“.

| Lage | Wann melden | cortisol | dopamin | oxytocin | adrenalin | gaba |
| --- | --- | --- | --- | --- | --- | --- |
| `neutral` | normales Gespräch, keine besondere Lage (Werte klingen ab) | – | – | – | – | – |
| `interesse` | Person fragt nach oder erzählt vom eigenen Bedarf | -0,10 | +0,20 | +0,05 | – | – |
| `kaufsignal` | fragt nach Preis, Laufzeit, Ablauf oder Start, oder sagt zu | -0,10 | +0,35 | – | – | – |
| `zeitdruck` | hat keine Zeit, will es kurz, ist gleich weg | +0,05 | – | – | +0,45 | – |
| `einwand` | sachlicher Einwand: Preis, anderer Anbieter, Zeitpunkt, Zuständigkeit | +0,15 | -0,10 | – | – | – |
| `ablehnung` | wimmelt ab oder sagt „kein Bedarf“, aber nicht endgültig | +0,10 | -0,20 | – | – | +0,25 |
| `gereizt` | verärgert, macht Vorwürfe, ironisch, unterbricht wiederholt | +0,40 | -0,20 | -0,10 | – | – |
| `skepsis` | misstrauisch: fragt, ob KI, woher die Nummer, was mit den Daten passiert | +0,20 | – | -0,05 | – | – |
| `vertrauen` | freundlich, persönlich, lacht, erzählt etwas von sich | -0,15 | – | +0,30 | – | – |
| `schlechte_nachricht` | nennt ein echtes Unglück: Todesfall, Unfall, schwere Krankheit, Notfall (nicht: schlechte Geschäftszahlen) | =0,30 | =0,00 | =0,90 | =0,00 | =0,90 |
| `endgueltiges_nein` | endgültig kein Interesse oder „nicht mehr anrufen“ | – | – | – | – | =1,00 |

## 5. Welches Profil gilt und was die Sprecherin dann tut

Geprüft wird von oben nach unten; das erste passende Profil gilt. `anteilnahme` und `beenden` sind endgültig: Danach ändern sich bis zum Gesprächsende weder Werte noch Hinweise. Einzige Ausnahme: Kommt nach `beenden` eine schlechte Nachricht, wechselt das Profil noch zu `anteilnahme`.

| Reihenfolge | Profil | Bedingung | Hinweis an die Sprecherin |
| --- | --- | --- | --- |
| 0 | `anteilnahme` | Lage `schlechte_nachricht` | Die Person hat eine schlimme Nachricht genannt, zum Beispiel einen Todesfall, einen Unfall oder eine Krankheit. Ab jetzt kein Verkauf mehr, auch nicht später im Gespräch. Drück kurz und aufrichtig dein Mitgefühl aus und frag nicht nach Einzelheiten. Biete nur an, dich später zu melden, wenn die Person das möchte. Dann freundlich verabschieden, das Ergebnis speichern lassen und auflegen. Dieser Hinweis bleibt bis zum Ende des Gesprächs. |
| 1 | `beenden` | gaba ≥ 0,80 | Die Person möchte das Gespräch nicht. Nicht weiter verkaufen, nicht nachhaken, höflich verabschieden. Bei „nicht mehr anrufen“ gilt der Abschnitt „Ablehnung und Grenzen“. Dieser Hinweis bleibt bis zum Ende des Gesprächs. |
| 2 | `deeskalation` | cortisol ≥ 0,60 | Die Person ist verärgert oder misstrauisch. Sprich ruhiger und langsamer, erkenne den Ärger kurz an, ohne dich zu rechtfertigen. Nicht drängen und nicht knapper werden. Biete an, das Gespräch zu beenden oder später fortzusetzen. |
| 3 | `tempo` | adrenalin ≥ 0,50 | Die Person hat wenig Zeit. Sag den Kern in einem Satz und biete einen Rückruf mit Tag und Uhrzeit an. Keine Erklärungen, keine Zusatzfragen. |
| 4 | `abschluss` | dopamin ≥ 0,70 und cortisol < 0,40 | Die Person ist interessiert. Werde konkret und führe zu genau einem nächsten Schritt: Angebot, Termin oder Abschluss. Keine neuen Themen, keinen Rabatt von dir aus. |
| 5 | `waerme` | oxytocin ≥ 0,65 | Gute Gesprächsbasis. Etwas wärmer und persönlicher, nimm Bezug auf das, was die Person erzählt hat. Bleib bei der Sie-Form und beim Thema. |
| 6 | `standard` | sonst | Normale Lage. Sprich wieder wie im Abschnitt „Stimme und Sprechweise“ beschrieben und führe das Gespräch normal weiter. |

Kommt ein Hinweis nicht an (Verbindungsfehler), rechnet der Code die Meldung zurück; die nächste Meldung schickt ihn erneut. Ausnahme: `anteilnahme` und `beenden` bleiben stehen. Ihr Hinweis wird sofort ein zweites Mal geschickt; kommt er auch dann nicht an, gibt `update_hormones` ihn als `lage_hinweis` im Tool-Ergebnis an das Backend-Modell zurück und schickt ihn bei der nächsten Meldung erneut. Meldungen laufen nacheinander, nie gleichzeitig.

Je Gespräch gehen höchstens 8 Hinweise raus, damit sich nichts ansammelt. Danach bleibt das zuletzt gemeldete Profil stehen, damit Code und Sprecherin dasselbe annehmen; die Werte rechnen weiter. `anteilnahme` und `beenden` gehen immer durch.

## 6. Beispiele ab Gesprächsbeginn

Nachgerechnet in [`agent/tests/test_hormones.py`](../../agent/tests/test_hormones.py).

| Was die Person sagt | Gemeldete Lage | Werte danach | Profil |
| --- | --- | --- | --- |
| „Mein Vater ist letzte Woche gestorben, ich bin eigentlich gar nicht im Büro.“ | `schlechte_nachricht` | fest: oxytocin 0,90, gaba 0,90, dopamin 0,00 | `anteilnahme`, endgültig |
| „Was soll das, ich habe Ihnen schon dreimal gesagt …“ | `gereizt`, mittel | cortisol 0,20 → 0,60 | `deeskalation` |
| danach ruhiges Gespräch | `neutral` | cortisol 0,60 → 0,48 | `standard` |
| „Ich habe zwei Minuten.“ | `zeitdruck`, mittel | adrenalin 0,20 → 0,65 | `tempo`; erst nach zwei ruhigen Meldungen wieder `standard` |
| „Was kostet das, und ab wann wäre die Anzeige online?“ | `kaufsignal`, mittel | dopamin 0,40 → 0,75, cortisol 0,10 | `abschluss` |
| dreimal deutlich „Wir brauchen das nicht“ | `ablehnung`, hoch | gaba 0,10 → 0,47 → 0,74 → 0,92 (gerundet) | `beenden` nach der dritten Meldung |
| „Nicht mehr anrufen!“ | `endgueltiges_nein`, jede Stärke | gaba fest 1,00 | `beenden`, endgültig; die Sperrliste regelt weiter „Ablehnung und Grenzen“ |

## 7. Was das Modul nicht tut

- Es wertet keine Stimme aus. Nur das Gesagte zählt; das Backend-Modell hat die Anweisung, nicht aus der Stimme auf Gefühle zu schließen. Hintergrund: Ein System, das Emotionen aus biometrischen Daten wie der Stimme ableitet, ist nach dem EU AI Act ein Emotionserkennungssystem (Art. 3 Nr. 39, Art. 50 Abs. 3, Anhang III Nr. 1 c). Offen und bei Denis: ob bereits eine Prompt-Regel wie „auf Ärger reagieren“ bei einem Sprachmodell darunter fällt.
- Es speichert den Grund nicht, den das Backend-Modell nennt, und loggt ihn nicht. Geloggt werden nur Lage, Stärke und Profil.
- Es ändert keine Pflichtregel und kein Gesprächsergebnis. Was nach einer schlechten Nachricht mit dem Lead passiert (Pause, Sperre, normal weiter), ist nicht entschieden (#360).
- Es hat kein Gedächtnis über Gespräche hinweg: Jedes Gespräch beginnt bei den Grundwerten.

## 8. Wie man es beobachtet

- Session-Tags in LiveKit: `hormones:on` beim Start, am Ende `hormone_profile:<profil>` für jedes erreichte Profil in der Reihenfolge des ersten Erreichens.
- Log `stepsales.hormones`: Meldung „hormone update“ mit Lage, Stärke, Profil.
- Im Transkript sieht der Coach die Reaktion der Sprecherin; die Hinweise selbst stehen nicht im Verlauf von `session.history` (LiveKit-Doku, Abschnitt „Conversation context“).

## 9. Werte oder Hinweise ändern

1. In `hormones.py` ändern (`BASELINE`, `DELTAS`, `PROFILE_RULES`, `DIRECTIVES` …).
2. Die Tabellen hier neu einfügen: `uv run python -c "from stepsales_agent.hormones import guide_tables; print(guide_tables())"` im Ordner `agent/`. Der Test `test_guide_contains_the_tables_from_code` schlägt sonst fehl.
3. Die Beispiele in Abschnitt 6 und die Tests anpassen.
4. Eine geänderte Zahl oder ein geänderter Hinweis ist eine Änderung an Agent-Einstellungen bzw. am Prompt: Regeln aus [`docs/testing/CHANGE-RULES.md`](../testing/CHANGE-RULES.md), eine Änderung pro Pull Request, Eintrag in [`docs/testing/CHANGELOG.md`](../testing/CHANGELOG.md). Den Wortlaut der Hinweise gibt Denis frei (Prompting liegt beim Owner, [`AGENTS.md`](../../AGENTS.md) §4).
