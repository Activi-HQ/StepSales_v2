#!/usr/bin/env bash
# Holt den Live-Status von Voice Control (#794), ergänzt main-Commit und offene Issues aus GitHub
# und schreibt alles in das feste Issue „Live-Status“.
# Braucht GH_TOKEN, GH_REPO, STATUS_URL, CF_ACCESS_CLIENT_ID und CF_ACCESS_CLIENT_SECRET.
# Schreibt nur dieses eine Issue; legt es beim ersten Lauf an und ändert es danach jeweils.
set -euo pipefail

status_file="$(mktemp)"
issues_file="$(mktemp)"
trap 'rm -f "$status_file" "$issues_file"' EXIT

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

# Die Liste über die API ist sofort aktuell; die GitHub-Suche hinkt nach und könnte ein zweites Issue anlegen lassen.
# Scheitert sie, bricht der Lauf ab und das Issue behält seinen letzten Stand.
gh api --paginate "repos/$GH_REPO/issues?state=all&per_page=100" > "$issues_file"

# Nur ein Issue des Actions-Bots zählt: Das Repo ist öffentlich, ein gleichnamiges fremdes Issue wird nie überschrieben.
nr="$(jq -rs '[.[][] | select(.pull_request == null and .title == "Live-Status" and .user.login == "github-actions[bot]") | .number]
  | min // empty' "$issues_file")"

main="$(gh api "repos/$GH_REPO/commits/main" --jq '.sha[0:8]')" || main=""
{
  printf '\n## GitHub\n- main: %s\n\n## Offene Issues\n' "${main:-nicht gelesen}"
  jq -r --argjson nr "${nr:-0}" '.[] | select(.pull_request == null and .state == "open" and .number != $nr)
    | ([.labels[].name | select(test("^Backlog [0-9]+$"))] | if length == 0 then ["ohne Backlog"] else . end)[]' "$issues_file" \
    | LC_ALL=C sort -V | uniq -c | sed -E 's/^ *([0-9]+) (.*)$/- \2: \1/'
} >> "$status_file"

if [ -n "$nr" ]; then
  gh issue edit "$nr" --repo "$GH_REPO" --body-file "$status_file" > /dev/null
  echo "Live-Status-Issue #$nr aktualisiert."
else
  url="$(gh issue create --repo "$GH_REPO" --title "Live-Status" --body-file "$status_file")"
  echo "Live-Status-Issue angelegt: $url"
fi
