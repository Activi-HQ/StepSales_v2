#!/usr/bin/env bash
# Holt den Live-Status von Voice Control (#794) und schreibt ihn in das feste Issue „Live-Status“.
# Braucht GH_TOKEN, GH_REPO, STATUS_URL, CF_ACCESS_CLIENT_ID und CF_ACCESS_CLIENT_SECRET.
# Schreibt nur dieses eine Issue; legt es beim ersten Lauf an und ändert es danach jeweils.
set -euo pipefail

status_file="$(mktemp)"
trap 'rm -f "$status_file"' EXIT

curl --fail --silent --show-error --max-time 30 \
  -H "CF-Access-Client-Id: ${CF_ACCESS_CLIENT_ID:?CF_ACCESS_CLIENT_ID fehlt}" \
  -H "CF-Access-Client-Secret: ${CF_ACCESS_CLIENT_SECRET:?CF_ACCESS_CLIENT_SECRET fehlt}" \
  "${STATUS_URL:?STATUS_URL fehlt}" -o "$status_file"

# Access-Leiterseiten oder leere Antworten dürfen das Issue nicht überschreiben.
head -n 1 "$status_file" | grep -qx '# Live-Status' || {
  echo "Antwort von Voice Control ist kein Live-Status." >&2
  exit 1
}
grep -q '^Stand: ' "$status_file" || {
  echo "Statusantwort enthält keinen Stand." >&2
  exit 1
}

nr="$(gh issue list --repo "$GH_REPO" --state all --search 'Live-Status in:title' --limit 100 \
  --json number,title --jq '[.[] | select(.title == "Live-Status")][0].number // empty')"

if [ -n "$nr" ]; then
  gh issue edit "$nr" --repo "$GH_REPO" --body-file "$status_file" > /dev/null
  echo "Live-Status-Issue #$nr aktualisiert."
else
  url="$(gh issue create --repo "$GH_REPO" --title "Live-Status" --body-file "$status_file")"
  echo "Live-Status-Issue angelegt: $url"
fi
