# Agentenverzeichnis zum Testen

Stand: 2026-12-13. Wer welchen Agenten wie testet, mit den Befehlen zum Einfügen. Neue Agenten, Versionen und Tester kommen hier dazu.

Alle lokalen Befehle gehen davon aus, dass das Repo unter `~/StepSales_v2` liegt und dort eine `.env` mit `LIVEKIT_URL`, `LIVEKIT_API_KEY` und `LIVEKIT_API_SECRET` steht ([Runbook](../runbooks/hormon-lokal-testen.md), „Voraussetzungen“). Alle Tests laufen im Web-Test: echtes Modell, simulierte Tools, kein Telefon, nichts in n8n oder Airtable.

## Inhalt

1. [Agent A1: Outbound ohne Hormon-Modul, lokal](#a1)
2. [Agent A2: Outbound mit Hormon-Modul, lokal](#a2)
3. [Agent C1: Outbound in LiveKit Cloud](#c1)
4. [Agent C2: Inbound in LiveKit Cloud](#c2)
5. [Noch nicht testbar](#offen)
6. [Tester und Coach](#tester)
7. [Einmalige Vorbereitung auf dem Mac](#vorbereitung)

<a id="a1"></a>
## A1 – Outbound ohne Hormon-Modul, lokal

- **Was:** `stepsales-gptlive` (GPT-Live), Stand `main`, Hormon-Modul aus. Verhält sich wie der Agent vor #360.
- **Wofür:** Vergleichslauf zu A2; alle B- und V-Szenarien.
- **Starten:**
  ```
  bash ~/StepSales_v2/docs/runbooks/hormon-lokal-test.sh ohne
  ```
- **Beenden:** Ctrl+C im Terminal. Den Pfad des Protokolls nennt das Skript beim Start.

<a id="a2"></a>
## A2 – Outbound mit Hormon-Modul, lokal

- **Was:** wie A1, aber mit Hormon-Modul (#360, [Anleitung](../technik/08-hormone.md)). Passt den Ton im Gespräch an die Lage an; Session-Tags `hormones:on` und `hormone_profile:<profil>`.
- **Wofür:** Szenarien H01 bis H10 ([Skripte](TESTER-HORMON-SKRIPTE.md)), danach alle B-Szenarien erneut.
- **Starten:**
  ```
  bash ~/StepSales_v2/docs/runbooks/hormon-lokal-test.sh mit
  ```
- **Beenden:** Ctrl+C im Terminal. Den Pfad des Protokolls nennt das Skript beim Start.
- **Getestet:** 2026-12-13 von Denis, kurze Szene mit schlechter Nachricht (Todesfall bzw. Unfall), Verhalten nach Aussage von Denis wie erwartet; Transkript nicht ausgewertet.

<a id="c1"></a>
## C1 – Outbound in LiveKit Cloud

- **Was:** deployter `stepsales-gptlive` im Web-Test-Modus ([deploy.md](../runbooks/deploy.md)). **Ohne** Hormon-Modul: #360 ist nicht deployt.
- **Starten:** im Browser öffnen:
  ```
  https://cloud.livekit.io/projects/d_stepsalesv2-walghbs5/agents/console?agentName=stepsales-gptlive&autoStart=false
  ```
- **Hinweis:** Läuft gleichzeitig A1 oder A2 ohne eigenes Deployment, landen Gespräche mal lokal, mal in der Cloud. Das Skript nutzt deshalb eigene Deployments `dev-denis-mit` und `dev-denis-ohne`; so landen auch zwei gleichzeitige Läufe nie beim falschen Modus.

<a id="c2"></a>
## C2 – Inbound in LiveKit Cloud

- **Was:** deployter `stepsales-inbound` (eingehende Anrufe, GPT-Live) im Web-Test-Modus ([inbound.md](../runbooks/inbound.md)). Ohne Hormon-Modul.
- **Starten:** im Browser öffnen:
  ```
  https://cloud.livekit.io/projects/d_stepsalesv2-walghbs5/agents/console?agentName=stepsales-inbound&autoStart=false
  ```

<a id="offen"></a>
## Noch nicht testbar

| Agent | Grund |
| --- | --- |
| Inbound mit Hormon-Modul, lokal | kein Startskript; das Skript startet nur Outbound |
| Gemini-Deployment `gemini` von `stepsales-gptlive` | in LiveKit noch nicht angelegt ([deploy.md](../runbooks/deploy.md)) |
| Hormon-Modul in LiveKit Cloud | erst nach „bestätige“ und Deploy (#360) |

<a id="tester"></a>
## Tester und Coach

| Rolle | Wer | Unterlagen |
| --- | --- | --- |
| Tester | Projekt in ChatGPT bzw. Codex, spielt den Angerufenen im Sprachmodus | [`TESTER-AGENTS.md`](TESTER-AGENTS.md) (dort als `AGENTS.md`), [`TESTER-PROJEKTANWEISUNG.md`](TESTER-PROJEKTANWEISUNG.md), [`SCENARIOS.md`](SCENARIOS.md), [`TESTER-HORMON-SKRIPTE.md`](TESTER-HORMON-SKRIPTE.md) |
| Coach | Claude, bewertet nur nach dem Transkript aus LiveKit | [`COACH.md`](COACH.md) |
| Selbst sprechen | Denis oder Adel in der Agent Console | dieselben Skripte, im Browser vorlesen |

Ablauf eines Vergleichs: Szenario mit A1 durchspielen, dasselbe mit A2, beide Session-IDs in die Laufdatei ([Vorlage](TESTLAUF-VORLAGE.md)), Transkripte dem Coach geben.

Tipp: Spricht der Tester aus einem Lautsprecher in das Mikrofon des Browsers, filtert die Rausch- und Echounterdrückung der Agent Console die Stimme oft weg. Besser: eigenes Gerät für den Tester oder selbst sprechen.

<a id="vorbereitung"></a>
## Einmalige Vorbereitung auf dem Mac

1. Werkzeuge:
   ```
   for t in uv lk gh; do command -v $t >/dev/null || brew install $([ $t = lk ] && echo livekit-cli || echo $t); done
   ```
2. Repo (privat, deshalb über `gh`):
   ```
   gh auth status || gh auth login; [ -d ~/StepSales_v2/.git ] || gh repo clone dsactivi-2/StepSales_v2 ~/StepSales_v2
   ```
3. Schlüssel eintragen und speichern:
   ```
   cd ~/StepSales_v2 && git pull --ff-only; [ -f .env ] || cp .env.example .env; open -e .env
   ```
