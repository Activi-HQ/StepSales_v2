# Hormon-Modul lokal testen (Mac, Web-Test)

Stand: 2026-12-13 (#360). Einmal ausgeführt von Denis am 2026-12-13 mit Modul (kurze Szene mit schlechter Nachricht): Agent startete, Agent Console öffnete, Gespräch lief. Der Lauf ohne Modul steht noch aus.

## Auslöser

Den Agenten mit und ohne Hormon-Modul vergleichen, bevor etwas deployt wird. Läuft auf dem eigenen Rechner im Web-Test: echtes GPT-Live über LiveKit, simulierte Tools, kein Telefon. n8n und Airtable werden nicht berührt.

## Voraussetzungen

- `git`, `uv`, `lk` (LiveKit CLI). Fehlende auf dem Mac: `brew install uv`, `brew install livekit-cli`.
- Repo unter `~/StepSales_v2` (anderer Ort: `REPO=/pfad` vor den Befehl setzen). Das private Repo mit `gh repo clone dsactivi-2/StepSales_v2` klonen; ein einfaches `git clone` wartet sonst still auf eine Anmeldung.
- `.env` im obersten Ordner des Repos mit `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` aus dem LiveKit-Projekt, in dem `stepsales-gptlive` läuft (LiveKit Cloud → Projekt → Settings). Kein OpenAI-Schlüssel nötig: Das Skript erzwingt das Backend `inference` (läuft über LiveKit); steht in der `.env` `STEPSALES_GPTLIVE_BACKEND=openai`, wird das für diesen Test überschrieben. `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` darf drinstehen (das Skript schaltet ihn ab).
- Realtime-Guthaben im LiveKit-Projekt. Ist es aufgebraucht, bricht jede Sitzung sofort ab (siehe [`deploy.md`](deploy.md)).

## Schritte

1. `.env` anlegen bzw. öffnen und die drei Werte eintragen:
   ```
   cd ~/StepSales_v2 && [ -f .env ] || cp .env.example .env; open -e .env
   ```
2. Lauf mit Modul:
   ```
   bash ~/StepSales_v2/docs/runbooks/hormon-lokal-test.sh mit
   ```
   Das Skript [`hormon-lokal-test.sh`](hormon-lokal-test.sh) holt `main`, setzt den Web-Test (`STEPSALES_WEB_TEST=true`, SIP-Trunk leer, `STEPSALES_GPTLIVE_BACKEND=inference`, `STEPSALES_WEB_TEST_HORMONES=true`), startet den Agenten unter dem Deployment `dev-denis-mit` bzw. `dev-denis-ohne` und öffnet die Agent Console im Browser (`lk token create … --agent stepsales-gptlive --deployment dev-denis --open console`). Mit Ctrl+C im Terminal beenden.
3. Dasselbe Gespräch ohne Modul:
   ```
   bash ~/StepSales_v2/docs/runbooks/hormon-lokal-test.sh ohne
   ```
4. Für reproduzierbare Läufe die Skripte in [`../testing/TESTER-HORMON-SKRIPTE.md`](../testing/TESTER-HORMON-SKRIPTE.md) verwenden, in beiden Läufen dieselben Sätze.

Warum ein eigenes Deployment: Ohne `LIVEKIT_AGENT_DEPLOYMENT` meldet sich der lokale Agent als Produktion von `stepsales-gptlive` an, und Gespräche aus der Agent Console landen mal auf dem Rechner, mal beim Agenten in LiveKit Cloud. Laut LiveKit-Doku („Agent dispatch“, „Agent development“, gelesen 2026-12-13) meldet sich der Agent ab SDK 1.6 unter Agent-Name und Deployment an; im Repo ist 1.8.13.

## Kontrolle danach

- In LiveKit Cloud → Sessions: die Sitzung mit Modul trägt das Tag `hormones:on` und am Ende `hormone_profile:<profil>`, die ohne Modul nicht.
- Protokoll des Agenten: eine neue Datei `stepsales-hormon-mit.XXXXXX` bzw. `stepsales-hormon-ohne.XXXXXX` im temporären Ordner; den genauen Pfad nennt das Skript beim Start und beim Beenden.
- Beide Transkripte dem Coach geben ([`../testing/COACH.md`](../testing/COACH.md)).

## Eskalation

- `In .env fehlt …`: Wert in `.env` eintragen, ohne Leerzeichen nach dem `=`.
- `Agent ist abgestürzt`: die letzten Zeilen aus dem Terminal an Claude bzw. ins Issue #360.
- `lk` kennt `--deployment` nicht: LiveKit CLI aktualisieren (`brew upgrade livekit-cli`).
- Nicht geprüft: ob ein lokales `dev-…`-Deployment gegen die Grenze von zwei Non-Production-Deployments je Agent im LiveKit-Plan zählt.

## Rollback

Nichts zu tun: Der Test ändert nichts außerhalb des Rechners. Ctrl+C beendet den Agenten.
