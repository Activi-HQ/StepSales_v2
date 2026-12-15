---
name: stepsales-voice-kb
description: Regeln für den StepSales-Voice-Agenten (LiveKit, Outbound-Vertrieb von Stellenanzeigen-Kanälen). Verwenden, wenn Prompt, Tools, Angebotslogik oder Simulationen des Agenten in agent/ geändert werden, insbesondere beim Umbau von Paketen auf den Kanal-Katalog (Issue #136).
---

# StepSales Voice-Agent: Wissensbasis

Quellen: Transkripte ausgewählter Videos des LiveKit-YouTube-Kanals (Stand 2026-12-05, Liste unten) und die LiveKit-Doku. Jede Regel nennt ihre Quelle in eckigen Klammern. Für API-Details immer die aktuelle Doku prüfen (Skill `reading-livekit-docs` bzw. LiveKit-Docs-MCP), nicht aus dem Gedächtnis schreiben [V4].

## 1. Grundsatz: Katalog nicht in den Prompt

- Der Kanal-Katalog (Airtable `Kanäle`, tblRCiOn7gjjChedo) wird **nicht** in den System-Prompt kopiert. Der Agent holt ihn per Tool, wenn er ihn braucht. Kontext klein halten = schneller und weniger erfundene Fakten [Doku: building-livekit-agents, „keep context small“].
- Preise, Laufzeiten und Inhalte nennt der Agent **nur** aus dem Tool-Ergebnis. Fehlt etwas, sagt er das und bietet eine Nachricht per Mail an. Nie raten [V2: Agent behauptete Fähigkeiten, die er nicht hatte; erst die Simulation hat es gezeigt].
- Einkaufspreise und Aufschlag verlassen nie den Server. Das Tool liefert nur den Verkaufspreis. Der Agent rechnet nichts selbst (wie heute beim Rabatt) [Code besitzt Zustand und Geld, Modell nur Bedeutung: building-livekit-agents].

## 2. Tool `kanaele_empfehlen` (geplant, #136 Schritt 4)

Eingabe: `branche`, `region`, `budget` (optional), `dringlichkeit` (niedrig/mittel/hoch). Ausgabe: höchstens 3 aktive Kanäle mit `kanal_id`, `name`, `laufzeit_tage`, `preis_netto`, `pitch`, `warum` (ein Satz aus „Empfehlen wenn“).

- **Höchstens 3 Optionen am Telefon.** Mehr kann ein Mensch akustisch nicht vergleichen. Erst die beste Option mit einem Satz Begründung, die anderen nur auf Nachfrage [V3: am Telefon kurz und gesprochen formulieren].
- Erst qualifizieren (Branche, Region, Budget, Dringlichkeit), dann das Tool aufrufen. Nicht vorher Kanäle aufzählen.
- Fragt der Kunde nach einem Portal, das nicht im Ergebnis ist: „Das schaue ich nach und schicke es Ihnen schriftlich“ → `send_followup`. Nicht behaupten, dass es das gibt oder nicht gibt.
- „Ich will nur StepStone“: respektieren, StepStone anbieten, höchstens **eine** Ergänzung vorschlagen (meist Kleinanzeigen + Google for Jobs als günstige Basis).
- Angebot: `create_offer` mit einer Liste von `kanal_id` statt einer `package_id`. Rabatt weiter nur serverseitig geprüft.

## 3. Langsame Tools: keine Stille

- n8n-Aufrufe (Katalog, Angebot, Stripe) können mehrere Sekunden dauern. Stille am Telefon wirkt wie ein abgebrochener Anruf; Kunden legen auf [V3].
- Bei Tools, die länger als ca. 2 s brauchen können: sofort kurz ansagen („Moment, ich schaue kurz, was für Sie passt“) und Zwischenstände melden. In LiveKit Agents über asynchrone Function Tools (`ctx.update(...)` im Tool) bzw. Filler [V3]. API vor Umsetzung in der Doku prüfen.
- Doppelte Aufrufe verhindern: Angebot und Zahlungslink dürfen nicht zweimal entstehen. Für schreibende Tools Duplikate ablehnen (`on_duplicate`-Modus „reject“) und schreibende Schritte nicht abbrechbar machen; lesende (Katalog) dürfen abbrechbar sein [V3].

## 4. Sprechen statt Vorlesen

- Konkrete Beispielpaare im Prompt statt vager Stilanweisungen („sei locker“ wirkt nicht) [V5].
  - Statt „Ich würde Ihnen gerne das Paket StepStone Pro empfehlen.“ → „Also, für Ihre Stelle würde ich StepStone nehmen. Das ist die bekannteste Börse für Bürokräfte.“
- Regeln mehrfach wiederholen: Regel nennen, Beispiel zeigen, an anderer Stelle mit neuem Beispiel wiederholen [V5].
- Ruhiger Grundton, keine wechselnden Emotionen in einer Antwort [V5].
- Persönlichkeit als hörbares Verhalten beschreiben, nicht als Adjektive (z. B. „wenn du etwas nicht verstanden hast: ‚Entschuldigung, das habe ich nicht verstanden, was sagten Sie?‘“) [V5].
- Preise ausschreiben, wie man sie spricht: „neunhundertneunundneunzig Euro netto“, keine Ziffern mit Punkt/Komma, kein „€“-Zeichen. Laufzeit als „dreißig Tage“.
- Wenn der Agent nachschlägt: laut überbrücken („Ich schaue kurz nach … so, hier sehe ich es“) [V5, V3].
- Ausdrucks-/SSML-Tags nur, wenn das TTS sie unterstützt; sonst werden sie mitgesprochen. Im Audio-Test prüfen [V2: Tags im gesprochenen Text erst im Audio-Modus aufgefallen].

## 5. Ablauf eines Outbound-Anrufs

1. **Anrufbeantworter erkennen**, bevor der Agent pitcht. Bei Mailbox: auflegen, Ergebnis „nicht erreicht“, Wiederholung nach Retry-Regeln (#73 Punkt 5). Bei Telefonzentrale/IVR: nach der zuständigen Person fragen bzw. Menü navigieren. LiveKit bietet dafür Answering Machine Detection (AMD) [V7].
2. **Hinweis KI und Protokollierung** am Anfang, klar und kurz; Ablehnung respektieren und dann ohne Aufzeichnung weiter (Session `record=False`) [V6; rechtlich #73 Punkt 7 / #4].
3. **Qualifizieren** als feste Abfolge (Ansprechpartner, Stelle, Region, Budget, Dringlichkeit). Dafür eignen sich `AgentTask`/`TaskGroup`: jede Frage ein Schritt mit typisiertem Ergebnis, Korrektur früherer Antworten möglich [V8, V6]. Ergebnis landet über `qualify_lead` in Airtable.
4. **Empfehlung** über `kanaele_empfehlen` (Abschnitt 2).
5. **Abschluss**: Angebot per Mail, Zahlungslink, oder Zweittermin.
6. **Übergabe an Menschen**, wenn der Kunde es verlangt oder der Agent nicht weiterkommt: ansagen, nicht unterbrechbar, Lead auf „Rückruf Mensch“ + Telegram (#73 Punkt 1). Live-Weiterleitung per SIP erst später [V6].

## 6. Leitplanken

- Komplexe Regeln (Recht, Beschwerden, DNC-Wunsch, Beleidigung) nicht alle in den Haupt-Prompt. Muster „Observer“: ein zweites Modell liest das Transkript im Hintergrund mit und spielt bei Verstoß einen Hinweis in den Kontext des Agenten ein, ohne die Antwort zu blockieren [V9]. Für StepSales zuerst: DNC-Wunsch („rufen Sie nie wieder an“) erkennen → `log_call_outcome` mit DNC.
- Ausgabe-Wächter vor dem Sprechen nur, wenn das Modell die Antwort vorher als Text erzeugt (Kaskade) [V1].

## 7. Testen

- **Simulationen** mit `lk agent simulate`: simulierter Kunde + echter Agent + Bewerter. Text-Modus bei jedem PR (schnell, günstig), Audio-Modus vor Releases (echte Latenz, Unterbrechungen, Stille) [V2].
- Im Audio-Modus muss der Agent zuerst sprechen (Outbound: er tut das ohnehin) [V2].
- Audio mit Störungen testen (Hintergrundlärm, Paketverlust): Anrufer sitzen in der Werkstatt oder im Auto [V2].
- Jede Persona braucht Ziel und klares Ende, sonst läuft das Gespräch endlos [V2].
- Schreibende Tools (Airtable, Stripe, Mail) in Simulationen mocken [V2].
- Simulationen ersetzen keine Unit-Tests (pytest prüft Tool-Aufrufe Zug für Zug) [V2].

Pflicht-Szenarien für den Katalog (#136 Schritt 6): kleines Budget (< 300 €), „nur StepStone“, regionale Stelle mit einem Standort, dringende Besetzung, Vertriebsstelle, Kunde fragt nach einem Portal, das nicht im Katalog ist, Rabattwunsch über dem Maximum, Mailbox, Wunsch nach Menschen, DNC-Wunsch.

## Quellen

| Kürzel | Video |
|---|---|
| V1 | Your Voice Agent Just Said the Wrong Thing. Here's How to Stop It – youtube.com/watch?v=VIHyCbWiRQA |
| V2 | Fix Your AI Voice Agent Before Users Break It – youtube.com/watch?v=ycSxhQTKX7Y |
| V3 | Fix Voice Agent Tool Call Latency With Async Function Tools – youtube.com/watch?v=AQZOIr3511U |
| V4 | AI Agents Still Using Wrong Information? Here's Why – youtube.com/watch?v=GW3s-BVxng4 |
| V5 | Your Voice Agent Sounds Fake, Here's the Prompt Fix – youtube.com/watch?v=m8DJQmH2QqQ |
| V6 | Production Voice AI Workflows: Consent and Escalations – youtube.com/watch?v=bc9kI5TRhX4 |
| V7 | Answering Machine Detection with LiveKit Agents – youtube.com/watch?v=aVXk6N31X7o |
| V8 | Build a Voice Agent That Captures Structured Data with LiveKit – youtube.com/watch?v=uLT96gQdm-I |
| V9 | LiveKit Agent Observer Guardrails – youtube.com/watch?v=jzpHIY_iTTw |

Weitere Kandidaten, noch nicht ausgewertet: Reduce the Latency of your Voice Agent (jnedfk5PL2A), Adaptive Interruption Handling (DSXCE7D4Kvs), Semantic Turn Detection (XbrlOY4Z-Ow), No-Code Voice AI Agent with LiveKit + n8n (jEXUt8qFuBs), How to redact PII (s2_1HCOzvdA).
