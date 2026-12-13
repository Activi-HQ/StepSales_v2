# ADR-0033: Hormon-Modul – optionale Gesprächslage, gesteuert vom Backend-Modell

- **Status:** Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-13, 02:41 bis 02:50 Uhr, #360). Werte, Schwellen und Wortlaut der Hinweise sind ein Entwurf von Claude; den Wortlaut gibt Denis frei. Standardmäßig aus, nicht deployt.
- **Datum:** 2026-12-13
- **Issue:** #360

## Kontext

Die Agentin hat einen festen Ton („ruhig, freundlich, nicht übertrieben fröhlich“, `prompts.py`). Eine Regel für schlechte Nachrichten (Todesfall, Unfall, Krankheit) oder für gereizte Gesprächspartner gibt es im Basis-Prompt nicht (Suche in `prompts.py` am 2026-12-13). Denis will, dass sich die Agentin mitten im Gespräch an die Lage anpasst, als Modul zum Ein- und Ausschalten.

Technischer Rahmen, live geprüft am 2026-12-13:

- GPT-Live nimmt nach dem Start keine neuen Anweisungen an; `update_instructions` im Gespräch löst einen `RealtimeError` aus, die Persona bleibt ([LiveKit-Doku „OpenAI GPT-Live“](https://docs.livekit.io/agents/models/realtime/gpt-live/), „Voice and backend instructions“).
- Möglich sind drei Kanäle zum Anhängen (`append_instructions`, `append_thinking`, `append_commentary`), je höchstens 500 Tokens; Angehängtes lässt sich nicht ändern oder löschen (Doku „Conversation context“; Quelltext `livekit-agents` 1.8.13, `llm/_realtime/gpt_live.py`).
- Tools laufen im Agent-Prozess, aufgerufen vom Backend-Modell (Doku „Tools“).

Vorlauf: Claude-Doc „StepSales – Hormon-Steuerung vs. Gesprächslage“ (2026-12-13) hatte statt Hormonen feste Gesprächslagen im Prompt empfohlen (Variante B). Denis hat danach das Hormon-Modul als Option beauftragt.

## Entscheidungen (Owner, Chat 2026-12-13)

1. Modul im Agent-Code, kein Claude-Plugin.
2. Das **Backend-Modell von GPT-Live entscheidet und steuert** die Hormone: Es meldet die Lage mit einem Tool; der Code rechnet die Werte und schickt die Hinweise.
3. Schalter `Config.hormones_enabled` in Airtable, vom Dispatcher je Anruf mitgegeben, dazu ein Schalter im Dashboard Voice Control. Wirkt ab dem nächsten Anruf.
4. Die Regel für schlechte Nachrichten gilt **nur mit eingeschaltetem Modul**.
5. Gebaut wird auf Branch und PR, standardmäßig aus; kein Deploy ohne „bestätige“.
6. Eine vollständige Anleitung gehört dazu: welche Lage welche Werte und welches Verhalten auslöst.

## Vorschlag (mit dem Bau, zu bestätigen)

- Fünf Hormone mit Grundwert: `cortisol`, `dopamin`, `oxytocin`, `adrenalin`, `gaba`. Elf Lagen, die das Backend-Modell meldet, drei Stärken. Sieben Profile mit fester Reihenfolge; `anteilnahme` und `beenden` sind endgültig. Alle Zahlen in [`docs/technik/08-hormone.md`](../technik/08-hormone.md), erzeugt aus `hormones.py`.
- Ein Hinweis nur bei Profilwechsel, mit dem Satz „gilt ab jetzt und ersetzt alle früheren Lage-Hinweise“. Höchstens 8 Hinweise je Gespräch; danach bleibt das zuletzt gemeldete Profil. Endgültige Profile gehen immer durch; eine schlechte Nachricht wechselt auch nach `beenden` noch zu `anteilnahme`.
- `schlechte_nachricht` und `endgueltiges_nein` setzen feste Werte und wirken bei jeder Stärke. Kommt ein Hinweis nicht an, wird die Meldung zurückgerechnet; `anteilnahme` und `beenden` bleiben dagegen stehen: ihr Hinweis wird sofort ein zweites Mal geschickt; kommt er auch dann nicht an, steht er als `lage_hinweis` im Tool-Ergebnis und wird bei der nächsten Meldung erneut geschickt. Meldungen laufen nacheinander (Sperre im Controller).
- Fehlt der Schalter oder ist er kein Boolean, bleibt das Modul aus (fail-closed). Ist es aus, bleiben Prompt und Tools Zeichen für Zeichen wie vorher.
- Nur Text als Signal; das Backend-Modell soll nicht aus der Stimme auf Gefühle schließen. Den Grund, den es nennt, speichert und loggt der Code nicht.
- Im Web-Test schaltet `STEPSALES_WEB_TEST_HORMONES=true` das Modul im fiktiven Lead ein.

## Konsequenzen

- Gut: Die Agentin kann auf Lagen reagieren, die der Basis-Prompt nicht kennt; die Steuerung ist nachvollziehbar (Tabellen, Tests, Session-Tags `hormones:on` und `hormone_profile:<profil>`).
- Kosten: ein zusätzlicher Tool-Aufruf des Backend-Modells je gemeldeter Lage; die Sprecherin delegiert dafür.
- Risiken, nicht geprüft: ob GPT-Live die Lage zuverlässig melden lässt; ob die Sprecherin das Melden oder den Hinweis ausspricht; Verzögerung zwischen Äußerung und Hinweis. Prüfbar erst mit Testläufen (#112) und den Szenarien H01 bis H06.
- Der Schalter im Dashboard ist ein fünfter schreibender Eingriff neben den vier aus [ADR-0029](0029-verwaltung-airtable-interface-und-voice-control.md) („Zum Pilot nur vier Schalter“); Denis hat ihn am 2026-12-13 ausdrücklich gewählt.
- Viele Stellschrauben: Jede Änderung an Werten oder Hinweisen ist eine Änderung nach `docs/testing/CHANGE-RULES.md`.
- Rechtlich offen (Denis): ob eine Prompt-Regel wie „auf Ärger reagieren“ bei einem Sprachmodell als Emotionserkennung nach EU AI Act gilt. Das Modul selbst wertet keine Stimme aus.
- Offen (Denis): was nach einer schlechten Nachricht mit dem Lead passiert.

## Verworfene Alternativen

- **Feste Gesprächslagen nur im Prompt (Variante B):** einfacher und billiger, aber nicht das beauftragte, abschaltbare Modul.
- **Hormon-Crons, die über den Tag feuern:** Ein Anruf startet nur über den Dispatcher; Crons ohne Gesprächspartner kosten nur.
- **Code erkennt die Lage selbst mit Wortlisten:** widerspricht Entscheidung 2 (das Backend-Modell entscheidet).
- **`delegate()` nach jeder Äußerung erzwingen:** möglich im SDK, kostet aber einen Backend-Lauf je Äußerung und ist mit offenem Tool-Aufruf gesperrt. Bleibt Option, falls Testläufe zeigen, dass die Sprecherin zu selten melden lässt.
