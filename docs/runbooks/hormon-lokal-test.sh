#!/usr/bin/env bash
# StepSales: Hormon-Modul lokal testen (Web-Test, echtes GPT-Live, simulierte Tools, kein Telefon)
# Aufruf: bash docs/runbooks/hormon-lokal-test.sh mit | ohne   (Anleitung: docs/runbooks/hormon-lokal-testen.md)
set -euo pipefail

MODE="${1:-mit}"
REPO="${REPO:-$HOME/StepSales_v2}"          # anderer Ort: REPO=/pfad bash hormon-lokal-test.sh mit
DEPLOYMENT="${DEPLOYMENT:-dev-denis-${MODE}}"  # eigener Name je Modus: nichts landet beim Cloud-Agenten oder beim anderen Modus
AGENT_NAME="stepsales-gptlive"

case "$MODE" in
  mit)  HORMONES=true ;;
  ohne) HORMONES=false ;;
  *) echo "Bitte 'mit' oder 'ohne' angeben."; exit 1 ;;
esac

need() { command -v "$1" >/dev/null 2>&1 || { echo "Fehlt: $1 ($2)"; exit 1; }; }
need git "Xcode Command Line Tools"
need uv  "brew install uv"
need lk  "brew install livekit-cli"

# 1. Repo holen bzw. auf main aktualisieren
if [ ! -d "$REPO/.git" ]; then
  # Repo ist privat: über gh klonen; ohne gh bricht git sofort ab statt still auf eine Anmeldung zu warten
  echo "Klone Repo nach $REPO ..."
  if command -v gh >/dev/null 2>&1; then
    gh auth status >/dev/null 2>&1 || { echo "Erst anmelden: gh auth login"; exit 1; }
    gh repo clone dsactivi-2/StepSales_v2 "$REPO"
  else
    GIT_TERMINAL_PROMPT=0 git clone https://github.com/dsactivi-2/StepSales_v2.git "$REPO" \
      || { echo "Klonen fehlgeschlagen. GitHub CLI installieren (brew install gh) und gh auth login."; exit 1; }
  fi
fi
cd "$REPO"
if [ -n "$(git status --porcelain)" ]; then
  echo "Achtung: lokale Änderungen in $REPO – ich wechsle nicht den Branch. Bitte erst sichern."; exit 1
fi
{ GIT_TERMINAL_PROMPT=0 git fetch -q origin && git checkout -q main && git merge -q --ff-only origin/main; } \
  || { echo "Konnte main nicht aktualisieren (Netz, Anmeldung oder lokaler Stand weicht ab). Bitte 'git status' prüfen."; exit 1; }
grep -q "^class HormoneController" agent/src/stepsales_agent/hormones.py 2>/dev/null \
  && grep -q "STEPSALES_WEB_TEST_HORMONES" agent/src/stepsales_agent/config.py \
  || { echo "Hormon-Modul oder sein Schalter fehlt auf main."; exit 1; }

# 2. Secrets nur aus der .env im Repo-Wurzelordner (werden nicht angezeigt)
[ -f .env ] || { echo "Keine .env in $REPO. Bitte LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET eintragen."; exit 1; }
set -a; . ./.env; set +a
# erst nach dem Laden prüfen: so zählt jede Schreibweise, die die Shell versteht (auch mit export)
for k in LIVEKIT_URL LIVEKIT_API_KEY LIVEKIT_API_SECRET; do
  [ -n "${!k:-}" ] || { echo "In .env fehlt ${k}"; exit 1; }
done

# 3. Testbetrieb erzwingen: kein Telefon, simulierte Tools, Backend über LiveKit, Modul an/aus
export STEPSALES_VARIANT=gptlive
export STEPSALES_ROLE=outbound
export STEPSALES_WEB_TEST=true
export STEPSALES_GPTLIVE_BACKEND=inference   # braucht nur LiveKit; "openai" aus der .env bräche ohne OPENAI_API_KEY beim Start ab
export LIVEKIT_SIP_OUTBOUND_TRUNK_ID=""
export STEPSALES_WEB_TEST_HORMONES="$HORMONES"
export LIVEKIT_AGENT_DEPLOYMENT="$DEPLOYMENT"

# 4. Abhängigkeiten
( cd agent && uv sync -q )

# Log in einer neuen Datei mit Zufallsnamen: folgt keinem vorher angelegten Symlink
LOG="$(mktemp "${TMPDIR:-/tmp}/stepsales-hormon-${MODE}.XXXXXX")"
# 5. Agent lokal starten (im Hintergrund, Log in $LOG)
echo "Starte Agent: Hormon-Modul $MODE, Deployment $DEPLOYMENT, Log: $LOG"
( cd agent && exec uv run python -m stepsales_agent.main dev ) >"$LOG" 2>&1 &
PID=$!
trap 'echo; echo "Beende Agent ..."; kill $PID 2>/dev/null; wait $PID 2>/dev/null; echo "Fertig. Log: $LOG"' EXIT INT TERM

for i in $(seq 1 40); do
  kill -0 $PID 2>/dev/null || { echo "Agent ist abgestürzt:"; tail -30 "$LOG"; exit 1; }
  grep -qi "registered worker" "$LOG" && break
  sleep 1
done
grep -qi "registered worker" "$LOG" || echo "Hinweis: Anmeldung im Log nicht gesehen, versuche trotzdem ..."

# 6. Agent Console im Browser öffnen, Agent auf dieses Deployment schicken
lk token create --join \
  --room "hormon-${MODE}-%t" --identity "denis-${MODE}" \
  --agent "$AGENT_NAME" --deployment "$DEPLOYMENT" \
  --valid-for 1h --open console

echo
echo "Agent läuft (Hormon-Modul: $MODE). Im Browser sprechen."
echo "Zum Beenden hier Ctrl+C drücken."
wait $PID
