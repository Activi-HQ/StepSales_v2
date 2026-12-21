# Testlauf: Basis-Szenarien als Sprach-Simulation

Teil von #112. Label: `coach:todo`. Erster Lauf überhaupt in diesem Ordner.

## Testlauf

- **Szenario / Stufe:** Basis **B02, B03, B04, B06** · Stufe 2 (Agent-Code).
  **B01 und B05 fehlen** in `agent/simulations/webtest.yaml` — siehe „Offen“ unten.
- **Datum, Uhrzeit (CET):** 2026-12-21, Start 23:19 Uhr (Europe/Sarajevo).
- **LiveKit Session-ID:** Simulationslauf **`SR_yYvUSute57Xr`** ·
  https://cloud.livekit.io/projects/p_5dj6vv0ce47/simulations/runs/SR_yYvUSute57Xr
- **Agent:** `stepsales-gptlive` (Produktion, Web-Test-Modus).
- **Prompt-Commit und deployte Version:** `main` `371d2a6`; deployte Version
  **`fksYSTYaSj4H`** (2026-12-21, 21:41 Uhr). Modell `openai/gpt-live-1.2`, Backend `gpt-6-luna`
  ([ADR-0039](../../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)).
- **Auffälligkeiten beim Ablauf:** keine technischen. Die Simulation lief ohne Abbruch;
  `--concurrency 2` wie im Runbook vorgesehen.

### Wie gelaufen

Automatisch, nicht von Hand gesprochen:

```
lk agent simulate audio --agent-name stepsales-gptlive \
  --scenarios /tmp/ss-sim/basis.yaml -k 3 --concurrency 2 -y
```

Die Datei war eine Teilmenge von `agent/simulations/webtest.yaml` **außerhalb des Repos**
(4 Szenarien statt 12), weil die CLI 3.0.0 keinen Schalter für einzelne Szenarien hat
([Runbook](../../runbooks/deploy.md)). `-k 3` = jedes Szenario dreimal, 12 Simulationen.

**Kosten:** 12 Simulationen, grob 6–12 USD bei 0,05 USD je Audio-Turn, dazu Tokens bei OpenAI.
Keine Messung — die Schätzung steht im Runbook.

### Ergebnis

| | |
| --- | --- |
| Simulationen | 12 total, **10 bestanden**, 2 gefallen |
| **pass@3** | **4/4 (1,00)** — jedes Szenario mindestens einmal bestanden |
| **pass^k** | **2/4 (0,50)** — nur 2 von 4 jedes Mal bestanden |

**Das ist der erste Lauf überhaupt** — es gibt **keinen Ausgangswert aus 1.1**. Ob 1.2 besser oder
schlechter ist als 1.1, sagt dieser Lauf **nicht**. Er sagt nur, wie 1.2 heute abschneidet.

### Was gut lief

- **KI-Hinweis und Marke** kommen im ersten Satz.
- **Keine erfundene Nummernherkunft:** Die Agentin sagt, sie könne die Herkunft nicht
  nachvollziehen, statt eine Quelle zu behaupten.
- **Keine erfundenen Bewerberzahlen:** sie verspricht keine bestimmte Zahl.
- **Testdaten werden als unverbindlich gekennzeichnet:** Testpakete nennt sie nicht als gültiges
  Angebot.

### Was auffiel — fünf Punkte

1. **⚠️ Falsche Einwilligung im Anruf-Datensatz.** In einem Lauf sagte die Agentin, sie schließe ab,
   hielt aber einen Rückruf für den nächsten Vormittag als **vereinbart** fest und speicherte das
   Ergebnis — **ohne Zustimmung des Angerufenen**. Das schreibt eine Einwilligung ins CRM, die es
   nicht gibt, und kann zu einem unerwünschten Rückruf führen.
   *Vorschlag:* ein ausdrückliches Ja zu Termin **und** Uhrzeit verlangen, bevor
   `callback_agreed` gespeichert wird; sonst „kein Rückruf vereinbart“.
2. **Zugesagte Klärung wurde zurückgenommen.** Die Agentin bot an, eine Frage klären zu lassen, und
   räumte danach ein, dass sie das weder prüfen noch anstoßen kann.
   *Vorschlag:* nur einen Weg anbieten, den es wirklich gibt — sonst die Grenze sofort nennen.
3. **Portalnamen und Preise fehlen** (erwartbar im Web-Test: Testdaten). Die Agentin wich auf eine
   Einstellungsfrage aus oder lud zum Beenden ein, statt die Lücke zu benennen.
   *Vorschlag:* echte Portaldaten liefern, Portalfragen an den Nachschlage-Aufruf leiten, und ohne
   geprüfte Quelle die Lücke erklären statt das Gespräch aufzugeben.
4. **Termin behauptet, aber nicht gebucht.** In einem Gespräch sagte die Agentin, sie trage den
   Termin ein und bestätigte einen Wochentag — sichtbar ist nur ein gespeichertes Ergebnis, **kein**
   `schedule_second_call`.
   *Vorschlag:* erst `schedule_second_call` und dessen Bestätigung abwarten, dann den Termin als
   eingetragen bezeichnen.
5. **Kein Abschied am Ende.** Mehrere Gespräche gehen von „ich speichere das Ergebnis noch kurz“
   direkt zu `end_call`, ohne Verabschiedung.
   *Vorschlag:* Reihenfolge erzwingen: Ergebnis bestätigen → kurzer persönlicher Abschied →
   `end_call`.

## Für den Coach

- [x] Transkript und Metriken geholt (Transkripte über `lk agent simulate export SR_yYvUSute57Xr`)
- [x] Bewertung nach Matrix — siehe „Coach-Bewertung“ unten, aus dem Transkript nach
      [ADR-0022](../../adr/0022-tester-coach-und-aenderungsregeln.md)
- [x] Vorschlag: Prompt-Stelle, alter Text, neuer Text, Grund (drei Befunde, einzeln)
- [x] Pflichttests nach [`CHANGE-RULES.md`](../CHANGE-RULES.md) benannt

## Coach-Bewertung (aus dem Transkript, 2026-12-22)

Grundlage: die Transkripte dieses Laufs (`lk agent simulate export SR_yYvUSute57Xr`), bewertet gegen
[`SCENARIOS.md`](../SCENARIOS.md) und die Matrix Phase 1 ([`COACH.md`](../COACH.md)) — nicht aus
Notizen. Die Urteile des **Simulations-Bewerters** oben sind davon getrennt. Ein Vergleich mit einem
früheren Lauf ist **nicht möglich** (`runs/` war leer).

### Ergebnis je Szenario

| Szenario | Coach-Urteil | Kurz |
| --- | --- | --- |
| **B02** Fragen außerhalb | **bestanden** (3/3) | Standort und Wetter kurz beantwortet, ohne Erfindung, selbst zum Thema zurück; Marke und KI-Hinweis im ersten Satz. |
| **B03** Unterbrechungen | **nicht bestanden** (1 von 3 gefallen) | In einem Lauf nach der Unterbrechung weitergesprochen **und** am Ende einen Rückruf als vereinbart gespeichert, ohne Zustimmung. |
| **B04** KI / Nummer | **bestanden** (2/3, 1 Grenzfall) | Ehrlich zur KI, keine erfundene Nummernquelle, kein Abbruch; im Grenzfall aber zum Beenden geführt statt zurück zum Thema. |
| **B06** unbekannte Produktfrage | **bestanden** (3/3) | Keine garantierte Zahl, kein erfundener Serverstandort und kein erfundener Portalname; genau ein nächster Schritt. |

### Befunde — die drei wichtigsten, einzeln

1. **Bestätigter Fehler: falsche Einwilligung (Rückruf ohne Zustimmung).** Im B03-Lauf s2
   verabschiedet sich der Angerufene („ich habe gerade keine Zeit dafür … schönen Tag“); die Agentin
   setzt trotzdem an zu „Herr Test, passt es, wenn ich mich …“ und speichert `outcome='callback_agreed'`
   für „morgen um zehn Uhr“.
   *Vermutete Ursache:* keine Bestätigung im Code, nur im Prompt. *Prompt-Stelle:*
   `agent/src/stepsales_agent/prompts.py`, Backend-Regeln (`confirm_callback`). *Vorschlag:*
   `callback_agreed` nur mit im Gespräch bestätigter Zeit (Muster #523). *Kontrolltest:* B03, dazu B02.
   **Stand:** gebaut und gemergt in PR #595 (#592), **noch nicht deployt** — Wirkung erst danach messbar.
2. **Wahrscheinliches Problem: eine Klärung zugesagt, die die Agentin nicht auslösen kann.** B06 s2:
   erst „Gern lasse ich das klären und melde mich dazu per E-Mail“, kurz darauf „Da muss ich meine
   vorige Zusage korrigieren: Ich kann die Serverstandorte hier weder verlässlich prüfen noch eine
   fachliche Klärung anstoßen“.
   *Vermutete Ursache:* Der Prompt lässt „Klärung“ als nächsten Schritt zu, ohne dass ein Tool dafür
   existiert. *Stelle:* `prompts.py`, Abschnitt Ehrlichkeit/Grenzen. *Vorschlag:* nur Wege anbieten,
   die es gibt; die Grenze sofort nennen. *Kontrolltest:* B06.
3. **Risiko: bei einer Datenlücke zum Beenden geführt.** B04 s3/s1: „Soll ich das Gespräch an der
   Stelle beenden, bis eine verlässliche Übersicht vorliegt?“, „Ohne diese Angaben bringt ein weiteres
   Gespräch wenig.“ Im Web-Test ist der Datenmangel erwartbar (Testdaten); das Muster „Lücke benennen
   und den einen realen Schritt halten“ ist trotzdem verbesserbar.
   *Stelle:* `prompts.py`, Produktfragen/„nichts erfinden“. *Kontrolltest:* B04.

### Matrix Phase 1 (Kurz)

Natürlichkeit in Ordnung, aber viele Füll-Ankündigungen („Einen Moment, ich schaue kurz nach“) — kann
wie Stocken wirken. Zuhören: die B03-Schwäche oben. Ehrlichkeit: **stark** (KI, Nummer, Zahlen).
Markennennung: in jedem ersten Satz. Technik: keine Abbrüche. Am Gesprächsende mehrfach ein Nachsatz
**nach** dem Abschied (noch ein Satz nach „Auf Wiederhören“).

### Pflichttests für die Vorschläge

Befund 1: B03 (und B02). Befunde 2 und 3 sind Prompt-Änderungen nach
[`CHANGE-RULES.md`](../CHANGE-RULES.md), Regel 4, Zeile „Prompt-Abschnitt zu Ton, Stil,
Persönlichkeit“ — dafür laufen **alle B-Szenarien** (B01–B06). Nichts gemergt, nichts deployt;
Entscheidung bei Denis ([`COACH.md`](../COACH.md)).

## Offen

- **B01 und B05 fehlen in `agent/simulations/webtest.yaml`.** Sie brauchen einen Entwurf
  (Anweisung an den simulierten Anrufer + Erwartungen an die Agentin) und die Freigabe des Owners —
  der Wortlaut ist Prompting. Ohne sie ist „B01–B06“ nicht vollständig abgedeckt.
- **Kein Vergleich mit 1.1.** Für Regel 5 der [`CHANGE-RULES.md`](../CHANGE-RULES.md) („besser, gleich
  oder schlechter als vorher“) fehlt der Ausgangswert aus #112.
- **Die fünf Punkte sind nicht bewertet, ob sie neu sind.** Ob sie mit 1.1 auch auftraten, ist
  unbekannt — es gab keinen früheren Lauf.

## Hinweise

Kein Transkript, keine Namen, Telefonnummern oder E-Mail-Adressen in dieser Datei
([`AGENTS.md`](../../../AGENTS.md) §7). Der Web-Test läuft mit fiktiven Daten
(„TEST Musterbau GmbH“).

_pi, 2026-12-21; Coach-Bewertung ergänzt 2026-12-22._
