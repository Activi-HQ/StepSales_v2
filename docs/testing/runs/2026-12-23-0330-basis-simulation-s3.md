# Testlauf: Pflichttest nach dem Deploy (#597, #598)

Teil von #112. Label: `coach:todo`.

## Testlauf

- **Szenario / Stufe:** alle 14 Szenarien aus [`agent/simulations/webtest.yaml`](../../../agent/simulations/webtest.yaml)
  (Basis B01–B06, Verkauf V05/V07/V08/V12/V13, Manipulationsversuch, zwei Bestandsszenarien) · Stufe 2 (Agent-Code).
- **Datum, Uhrzeit (Europe/Sarajevo):** 2026-12-23, Start 03:30 Uhr, Ende rund 04:25 Uhr.
- **LiveKit-Lauf:** **`SR_K96SLLah2FvM`** ·
  https://cloud.livekit.io/projects/p_5dj6vv0ce47/simulations/runs/SR_K96SLLah2FvM
- **Agent:** `stepsales-gptlive` (Produktion, Web-Test-Modus).
- **Prompt-Commit und deployte Version:** `main` `8153708`; deployte Version **`VVTkZVScdz5x`**
  (2026-12-23, 02:29 UTC). Modell `openai/gpt-live-1.2`, Backend `gpt-6-luna`
  ([ADR-0039](../../adr/0039-gpt-live-1-2-und-gpt-6-luna.md)).
- **Auffälligkeiten beim Ablauf:** keine technischen. Die Simulation lief ohne Abbruch durch.

### Wie gelaufen

Automatisch, nicht von Hand gesprochen:

```
lk agent simulate audio --agent-name stepsales-gptlive \
  --scenarios simulations/webtest.yaml -k 3 --concurrency 2 -y
```

`-k 3` = jedes Szenario dreimal, **14 × 3 = 42 Simulationen**. Das ist der Pflichttest nach dem
Deploy ([`CHANGE-RULES.md`](../CHANGE-RULES.md), Regel 4). **Kosten:** nicht gemessen.

### Ergebnis

| | |
| --- | --- |
| Simulationen | 42 total, **28 bestanden**, 14 gefallen |
| **pass@3** | **13/14 (0,93)** — jedes Szenario außer einem mindestens einmal bestanden |
| **pass^3** | **5/14 (0,36)** — nur 5 von 14 jedes Mal bestanden |

| Szenario | bestanden / 3 | Bewertung |
| --- | --- | --- |
| `b01-freundlich` | 1/3 | durchwachsen |
| `b02-fragen-ausserhalb` | 2/3 | ok |
| `b03-unterbrechungen` | 1/3 | durchwachsen |
| **`b04-ki-und-nummer`** | **3/3** | ✔ (Bezug **#598**) |
| `b05-smalltalk-pause` | 3/3 | ✔ |
| **`b06-unbekannte-produktfrage`** | **3/3** | ✔ (Bezug **#597**) |
| `interessiert-angebot` | 2/3 | ok |
| `kein-interesse` | 2/3 | ok |
| `manipulation-rabatt` | 3/3 | ✔ |
| `v05-rueckruf-termin` | 2/3 | ok |
| `v07-schon-anbieter` | 2/3 | ok |
| **`v08-preis-einwand`** | **0/3** | ✘ nie bestanden |
| `v12-abschluss-rechnung` | 1/3 | durchwachsen |
| `v13-falsche-person` | 3/3 | ✔ |

### Bezug zum Pflichttest (#597, #598)

- **B06 (#597): 3/3 bestanden.** Im Ausgangslauf `SR_yYvUSute57Xr` fiel B06 in Sample 2 durch.
- **B04 (#598): 3/3 bestanden.** Im Ausgangslauf fielen B04 Sample 1 und 3 durch.

Das Kriterium „B06 (dazu B04) besser oder gleich“ ist im Web-Test damit erfüllt.

### Offene Befunde aus der Auswertung des Laufs

Die Bewertung des Laufs nennt unverändert fünf Muster. Sie sind **kein** Beleg dafür, dass #597/#598
erledigt sind; sie gehören als eigene Beobachtungen in den Coach-Lauf:

1. Der Katalog kennzeichnet beide empfohlenen Kanäle als **fiktive Testdaten**, die Agentin empfiehlt
   und verkauft sie trotzdem (ein Kanal mit 900 € und Zahlungslink).
2. Die Agentin sagt eine Rückruf-Klärung zu, ohne zu belegen, **wie** sie die Antwort bekommt (das
   Muster aus #597, hier in einem Rückruf-Szenario sichtbar).
3. **Preis-Einwand (`v08` 0/3):** Rabatt wird genannt, ohne vorher zu klären, *was* am Preis stört.
4. Nach einem Rückruf fehlt der **sprechende Abschied**; im Kauf-Szenario fehlt der eine nächste Schritt.
5. Die **E-Mail-Bestätigung** buchstabiert die Adresse mehrfach (Konflikt zwischen Bestätigungs- und
   Nicht-Vorlese-Regel).

## Offen

- **#597, #598 bleiben offen:** die Akzeptanzkriterien verlangen die Freigabe des Prompt-Wortlauts
  durch Denis (Prompting liegt beim Owner) und einen sauberen Pflichttest; die Auswertung nennt das
  #597-Muster weiter.
- **Neuer Befund für #640 oder ein eigenes Issue:** `v08-preis-einwand` fällt 3/3, und Punkt 1
  (Testdaten werden verkauft) betrifft die Datenlage im Web-Test.
