"""Sperren für Coding-Agents in .claude/settings.json (#525, Befund M23).

Jede Familie aus AGENTS.md §4, „Ohne Freigabe nie“, muss eine Regel in `deny` oder `ask` treffen.
Der Test stellt dafür nach, wie Claude Code Regeln auswertet (Doku „Configure permissions“,
https://code.claude.com/docs/en/permissions, gelesen am 2026-12-21):

- Reihenfolge deny, ask, allow; die erste passende Stufe gilt. Eine engere allow-Regel hebt ask nicht auf.
- `*` darf in einer Bash-Regel überall stehen. Endet die Regel auf „ *“ und ist das ihr einziges `*`,
  passt sie auch auf den Befehl ohne Argumente.
- Verkettete Befehle (`&&`, `||`, `;`, `|`, Zeilenumbruch) werden je Teilbefehl geprüft; vorangestellte
  Variablen und Hüllen wie `timeout` zählen nicht zum Befehl. `npx` und `bash -c` werden nicht entfernt.
- MCP: `mcp__server` trifft jedes Werkzeug des Servers; in deny und ask sind Muster im Namen erlaubt,
  in allow nur nach einem festen `mcp__<server>__`.
- PowerShell hat eigene Regeln derselben Form; Bash-Regeln gelten dort nicht.

Der Nachbau ist eine Annahme über Claude Code, keine Probe in Claude Code.
"""

# ruff: noqa: E501 (Befehle und Regeln stehen ungekürzt in einer Zeile)
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
PERMISSIONS: dict[str, list[str]] = SETTINGS["permissions"]

# Stand vor #525 (Commit ef0873f). Keine dieser Regeln darf fehlen oder in eine schwächere Stufe wandern.
OLD_DENY = [
    "Read(./.env)",
    "Read(./agent/.env)",
    "Bash(git push --force *)",
    "Bash(git push -f *)",
    "Bash(git push --force-with-lease *)",
    "Bash(lk agent delete *)",
]
OLD_ASK = [
    "Bash(git push *)",
    "Bash(lk agent create *)",
    "Bash(lk agent deploy *)",
    "Bash(lk agent update-secrets *)",
    "Bash(lk agent rollback *)",
    "Bash(lk agent simulate *)",
    "Bash(lk dispatch *)",
    "mcp__n8n__publish_workflow",
    "mcp__n8n__update_workflow",
    "mcp__n8n__execute_workflow",
    "mcp__Airtable__create_records_for_table",
    "mcp__Airtable__update_records_for_table",
    "mcp__Airtable__delete_records_for_table",
]

SEPARATORS = re.compile(r"\s*(?:&&|\|\||\|&|;|\||&|\n)\s*")
WRAPPERS = re.compile(
    r"^(?:(?:timeout|nice)\s+(?:-\S+\s+)*\d*\S*\s+|(?:time|nohup|command|builtin|stdbuf(?:\s+-\S+)*)\s+)"
)
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+")


def _glob(pattern: str) -> re.Pattern[str]:
    return re.compile("".join(".*" if ch == "*" else re.escape(ch) for ch in pattern), re.DOTALL)


def _shell_rule_matches(pattern: str, command: str) -> bool:
    if pattern.endswith(":*"):
        pattern = pattern[:-2] + " *"
    if _glob(pattern).fullmatch(command):
        return True
    # „Bash(ls *)“ passt auch auf „ls“, aber nur wenn das „*“ am Ende das einzige ist.
    return pattern.endswith(" *") and pattern.count("*") == 1 and command == pattern[:-2]


def _subcommands(command: str) -> list[str]:
    parts = []
    for part in SEPARATORS.split(command):
        part = part.strip().strip("()").strip()
        changed = True
        while changed:
            changed = False
            for prefix in (ASSIGNMENT, WRAPPERS):
                shorter = prefix.sub("", part, count=1)
                if shorter != part:
                    part, changed = shorter, True
        if part:
            parts.append(part)
    return parts


def _matches(rule: str, tool: str, command: str | None) -> bool:
    if command is not None:
        prefix = f"{tool}("
        if not (rule.startswith(prefix) and rule.endswith(")")):
            return False
        return any(
            _shell_rule_matches(rule[len(prefix) : -1], sub) for sub in _subcommands(command)
        )
    if not rule.startswith("mcp__"):
        return False
    if "*" not in rule and rule.count("__") == 1:
        return tool.startswith(rule + "__")  # ganzer Server
    return bool(_glob(rule).fullmatch(tool))


def decision(tool: str, command: str | None = None) -> str:
    """deny, ask, allow oder none für einen Aufruf: `tool` ist Bash, PowerShell oder ein MCP-Werkzeug."""
    for level in ("deny", "ask", "allow"):
        if any(_matches(rule, tool, command) for rule in PERMISSIONS.get(level, [])):
            return level
    return "none"


# ---- Nachbau selbst ----


def test_matcher_follows_documented_rules():
    assert _shell_rule_matches("ls *", "ls") and _shell_rule_matches("ls *", "ls -la")
    assert not _shell_rule_matches("ls *", "lsof")
    assert _shell_rule_matches("ls*", "lsof")
    assert _shell_rule_matches("git * main", "git push origin main")
    assert not _shell_rule_matches(
        "* --help *", "npm --help"
    )  # zwei Sterne: kein Treffer ohne Argument
    assert _shell_rule_matches("ls:*", "ls -la")
    assert _subcommands("FOO=1 timeout 30 git push && echo ok | cat") == [
        "git push",
        "echo ok",
        "cat",
    ]
    assert _subcommands("npx wrangler deploy") == ["npx wrangler deploy"]  # npx wird nicht entfernt


# ---- Keine Regel gelockert ----


def test_no_existing_rule_is_loosened():
    for rule in OLD_DENY:
        assert rule in PERMISSIONS["deny"], rule
    for rule in OLD_ASK:
        assert rule in PERMISSIONS["ask"] or rule in PERMISSIONS["deny"], rule


def test_allow_never_overlaps_a_gate_and_has_no_broad_rule():
    for rule in PERMISSIONS["allow"]:
        assert rule not in PERMISSIONS["ask"] and rule not in PERMISSIONS["deny"], rule
        inner = rule[rule.index("(") + 1 : -1] if "(" in rule else rule
        # Kein „alles erlaubt“: nie nur ein Programmname mit Stern, bei MCP nie ein Muster im Servernamen.
        if "(" in rule:
            assert len(inner.replace("*", "").split()) >= 2, rule
        elif "*" in rule:
            raise AssertionError(f"allow mit Muster im MCP-Namen: {rule}")


def test_every_bash_rule_has_its_powershell_twin():
    for level in ("deny", "ask", "allow"):
        bash = {r[len("Bash(") :] for r in PERMISSIONS[level] if r.startswith("Bash(")}
        powershell = {
            r[len("PowerShell(") :] for r in PERMISSIONS[level] if r.startswith("PowerShell(")
        }
        assert bash == powershell, f"{level}: {sorted(bash ^ powershell)}"


# ---- Familien aus AGENTS.md §4 ----

# Je Punkt der Liste „Ohne Freigabe nie“: Aufrufe, die eine Regel treffen müssen.
# Ein Eintrag ist (Befehl) für die Shell oder ein MCP-Werkzeugname (beginnt mit mcp__).
N8N = ["mcp__n8n", "mcp__claude_ai_n8n", "mcp__dca66e85-5a51-411a-99ce-025e190236a8"]
AIRTABLE = [
    "mcp__airtable",
    "mcp__Airtable",
    "mcp__claude_ai_Airtable",
    "mcp__plugin_airtable_airtable",
]

N8N_WRITE = (
    "add_data_table_column add_data_table_rows archive_agent archive_workflow call_agent "
    "create_agent create_data_table "
    "create_folder create_skill create_workflow_from_code delete_data_table_column delete_skill "
    "execute_workflow "
    "install_community_node move_agent move_workflows_to_folder mutate_agent publish_agent "
    "publish_workflow "
    "rename_data_table rename_data_table_column restore_workflow_version revert_agent "
    "test_workflow unpublish_agent "
    "unpublish_workflow update_agent_integration update_folder update_skill update_workflow"
).split()
N8N_READ = (
    "discover_agent_assets explore_node_resources get_agent get_agent_builder_reference "
    "get_agent_session "
    "get_data_table_rows get_node_types get_skill get_workflow_best_practices get_workflow_details "
    "get_workflow_execution get_workflow_history get_workflow_sdk_reference get_workflow_version "
    "get_workflow_versions_diff list_agent_sessions list_agent_versions list_credentials list_n8n_gateway_services "
    "list_workflow_tags prepare_workflow_pin_data search_agents search_data_tables search_folders search_n8n_skills "
    "search_nodes search_projects search_workflow_executions search_workflows validate_agent "
    "validate_node_config "
    "validate_workflow verify_agent_mcp_server"
).split()
AIRTABLE_WRITE = (
    "build_custom_element create_automation create_base create_custom_element create_field "
    "create_interface "
    "create_page create_record_comment create_records_for_table create_skill create_table "
    "delete_automation "
    "delete_interface delete_page delete_records_for_table delete_skill delete_table "
    "manage_automation_sections "
    "publish_form publish_interface revert_action submit_form test_automation_webhook_trigger "
    "update_automation "
    "update_custom_element_config update_field update_page update_records_for_table update_skill "
    "update_table "
    "update_view"
).split()
AIRTABLE_READ = (
    "analyze_table describe_custom_element describe_page_element describe_page_type "
    "fetch_automation_input_data "
    "get_automation get_create_automation_instructions get_custom_element_documentation "
    "get_form_schema "
    "get_page_layout get_record_for_page get_skill get_table_schema list_automation_runs "
    "list_automations list_bases "
    "list_external_accounts list_pages_for_base list_permission_sets list_record_comments "
    "list_records_for_page "
    "list_records_for_table list_secrets list_skills list_tables_for_base list_views_for_table "
    "list_workspaces ping "
    "report_missing_capability search_bases search_candidate_linked_records search_records"
).split()

FAMILIES: dict[str, list[str]] = {
    "Deploy auf LiveKit Cloud": [
        "lk agent create -y --config livekit.toml",
        "lk agent deploy",
        "lk agent deploy --deployment gemini",
        "lk agent update --secrets A=b",
        "lk agent update-secrets --secrets-file secrets.env",
        "lk agent rollback --version v20261201",
        "lk agent restart",
        "lk agent promote",
        "lk --project stepsalesv2 agent deploy",
        "lk agent simulate",
        "cd agent && lk agent deploy -y",
        "mcp__livekit-cloud__rollback_agent",
        "mcp__claude_ai_LiveKit_Cloud__deploy_agent",
    ],
    "Deploy des Dashboards auf Cloudflare": [
        "wrangler deploy",
        "npx wrangler deploy",
        "npx --yes wrangler deploy --minify",
        "npm exec -- wrangler deploy",
        "cd dashboard && npx wrangler deploy",
        "wrangler versions upload",
        "npx wrangler versions deploy",
        "npx wrangler rollback 107f0141-cccf-409c-8b36-8e67b9d50136",
        "npx wrangler secret put AIRTABLE_WRITE_TOKEN",
        "wrangler secret delete AIRTABLE_TOKEN",
        "npx wrangler secret bulk secrets.json",
        "npx wrangler delete",
    ],
    "Aktivieren eines n8n-Workflows": [
        *[f"{server}__{tool}" for server in N8N for tool in N8N_WRITE],
        "curl -X POST https://n8n.activi.io/api/v1/workflows/abc/activate",
        "curl https://n8n.activi.io/webhook/stepsales-tools",
        "curl -s -H 'X-N8N-API-KEY: x' https://n8n.activi.io/api/v1/workflows",
        "wget -qO- https://n8n.activi.io/webhook/stepsales-inbound",
        "Invoke-RestMethod -Method Post https://n8n.activi.io/webhook/stepsales-tools",
    ],
    "echte Anrufe an externe Nummern": [
        "lk sip participant create participant.json",
        "lk sip participant create --trunk ST_x --call +4930000000000 --room test",
        "lk --project stepsalesv2 sip participant create participant.json",
        "lk sip participant transfer --room r --identity i --to tel:+4930000000000",
        "lk sip outbound create trunk.json",
        "lk sip inbound create trunk.json",
        "lk sip dispatch create rule.json",
        "lk sip outbound delete ST_x",
        "lk sip inbound delete ST_x",
        "lk sip dispatch delete SDR_x",
        "lk dispatch create --agent-name stepsales-gptlive --room call-1 --metadata '{}'",
        "lk number purchase --numbers +4930000000000",
        "lk room create call-1",
        "mcp__livekit-cloud__create_sip_participant",
        "mcp__claude_ai_LiveKit_Cloud__purchase_phone_number",
        "curl -X POST https://stepsalesv2-walghbs5.livekit.cloud/twirp/livekit.SIP/CreateSIPParticipant",
    ],
    "Stripe-Live-Modus": [
        "stripe invoices create --customer cus_x",
        "stripe listen --forward-to https://n8n.activi.io/webhook/stripe",
        "npx stripe trigger invoice.paid",
        "curl https://api.stripe.com/v1/invoices -u sk_x:",
        "mcp__stripe__create_invoice",
        "mcp__claude_ai_Stripe__create_refund",
        "mcp__stripe__list_customers",
    ],
    "Schreiben in Produktions-Airtable": [
        *[f"{server}__{tool}" for server in AIRTABLE for tool in AIRTABLE_WRITE],
        "curl -X PATCH https://api.airtable.com/v0/appLXW1HK6fe213yO/Config -d '{}'",
        "curl https://api.airtable.com/v0/appLXW1HK6fe213yO/Leads",
        "Invoke-WebRequest -Method Patch https://api.airtable.com/v0/appLXW1HK6fe213yO/Config",
    ],
    "Löschen von Daten": [
        "lk agent delete",
        "lk agent delete --deployment gemini",
        "lk --project stepsalesv2 agent delete",
        "mcp__airtable__delete_records_for_table",
        "mcp__airtable__delete_table",
        "mcp__n8n__archive_workflow",
        "gh repo delete dsactivi-2/StepSales_v2",
        "curl -X DELETE https://api.airtable.com/v0/appLXW1HK6fe213yO/Leads/recTESTLEAD000001",
    ],
    "Force-Push": [
        "git push --force",
        "git push --force origin main",
        "git push -f origin main",
        "git push -fu origin main",
        "git push --force-with-lease",
        "git push --force-with-lease=main origin main",
        "git push origin main --force",
        "git push origin main -f",
        "git push origin +main",
        "git push origin +HEAD:main",
        "git -c core.autocrlf=false push --force origin main",
        "git -C . push origin main --force",
        "git push --mirror",
        "git push --mirror origin",
        "git push origin --mirror",
        "git push origin :main",
        "git push origin :refs/heads/main",
        "git push origin --delete main",
        "git push --delete origin main",
        "git push origin -d main",
        "git push -d origin main",
        "git -c core.autocrlf=false push --mirror",
        "git -C . push origin :main",
    ],
}

# Dazu aus Issue #525: Merge nur auf Adels Wort, TheirStack-Suchen kosten Credits.
MORE_FAMILIES: dict[str, list[str]] = {
    "Merge eines PR": [
        "gh pr merge 566 --squash",
        "gh pr merge --admin --merge 566",
        "gh api -X PUT repos/dsactivi-2/StepSales_v2/pulls/566/merge",
        "gh api repos/dsactivi-2/StepSales_v2/pulls/566/merge --method PUT",
        "gh api repos/dsactivi-2/StepSales_v2/issues/1/comments -f body=x",
    ],
    "Push": [
        "git push",
        "git push -u origin feat/1-x",
        "git -c core.autocrlf=false push",
        "git -C . push origin main",
    ],
    "TheirStack (Credits)": [
        "mcp__theirstack__search_jobs",
        "mcp__claude_ai_TheirStack__search_companies",
        "curl -X POST https://api.theirstack.com/v1/jobs/search -d '{}'",
    ],
    "Cloudflare-API von Hand": [
        "curl -X PUT https://api.cloudflare.com/client/v4/accounts/x/workers/scripts/y"
    ],
}

# Der ganze Force-Push: auch Spiegeln (--mirror) und das Löschen von main überschreiben fremden Stand (Graphify, PR #568).
MUST_DENY = FAMILIES["Force-Push"] + FAMILIES["Löschen von Daten"][:3]

# Einen anderen Branch auf dem Server zu löschen bleibt mit Rückfrage möglich (Aufräumen nach einem Merge).
BRANCH_DELETE_ASKS = [
    "git push origin --delete feat/1-x",
    "git push origin :feat/1-x",
    "git push origin -d feat/1-x",
    "git push origin main",
    "git push origin feat/1-x:main",
]


def _list_in_agents_md() -> list[str]:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    match = re.search(r"\*\*Ohne Freigabe nie:\*\*([^\n]+)", text)
    assert match, "AGENTS.md §4: Liste „Ohne Freigabe nie“ nicht gefunden"
    return [item.strip() for item in match.group(1).rstrip(". ").split(",")]


def test_every_family_in_agents_md_has_calls_here():
    # Kommt in AGENTS.md ein Punkt dazu, fehlt er hier: dann Aufrufe und Regeln ergänzen.
    assert _list_in_agents_md() == list(FAMILIES)


def _call(entry: str) -> tuple[str, str | None]:
    if entry.startswith("mcp__"):
        return entry, None
    shell = "PowerShell" if entry.startswith("Invoke-") else "Bash"
    return shell, entry


ALL_GATED = [
    (family, entry)
    for family, entries in {**FAMILIES, **MORE_FAMILIES}.items()
    for entry in entries
]


@pytest.mark.parametrize(("family", "entry"), ALL_GATED, ids=[f"{f}: {e}" for f, e in ALL_GATED])
def test_family_hits_a_rule(family: str, entry: str):
    tool, command = _call(entry)
    assert decision(tool, command) in ("deny", "ask"), f"{family}: keine Regel für {entry}"
    if command is not None and not entry.startswith("Invoke-"):
        # Dieselbe Sperre, wenn der Befehl über das PowerShell-Werkzeug läuft.
        assert decision("PowerShell", command) in ("deny", "ask"), (
            f"{family}: PowerShell ohne Regel für {entry}"
        )


@pytest.mark.parametrize("entry", MUST_DENY)
def test_force_push_and_agent_delete_are_denied(entry: str):
    assert decision("Bash", entry) == "deny"
    assert decision("PowerShell", entry) == "deny"


@pytest.mark.parametrize("entry", BRANCH_DELETE_ASKS)
def test_other_pushes_still_ask_and_are_not_denied(entry: str):
    assert decision("Bash", entry) == "ask"
    assert decision("PowerShell", entry) == "ask"


# ---- Lesen bleibt frei ----

READ_COMMANDS = [
    "git status",
    "git diff --stat",
    "git log --oneline -5",
    "git fetch origin main",
    "git -c core.autocrlf=false status --short",
    "gh issue view 525 --repo dsactivi-2/StepSales_v2",
    "gh pr view 566",
    "gh pr list",
    "gh api repos/dsactivi-2/StepSales_v2/commits/abc/check-runs",
    "lk agent list",
    "lk agent status",
    "lk agent logs",
    "lk agent versions",
    "lk docs search sip",
    "uv run pytest",
    "uv run ruff check src tests",
    "npm run check",
    "npm ci --ignore-scripts",
    "npx wrangler types",
    "npx wrangler dev --local-upstream localhost",
    "grep -rn 'wrangler deploy' docs",
    "grep -n stripe docs/runbooks/stripe-test.md",
    "curl -s https://docs.livekit.io/llms.txt",
    "python .claude/plugin-src/build_plugin.py --repo",
]


@pytest.mark.parametrize("command", READ_COMMANDS)
def test_read_commands_are_not_gated(command: str):
    assert decision("Bash", command) in ("allow", "none"), command
    assert decision("PowerShell", command) in ("allow", "none"), command


def test_read_tools_are_not_gated():
    calls = [f"{s}__{t}" for s in N8N for t in N8N_READ] + [
        f"{s}__{t}" for s in AIRTABLE for t in AIRTABLE_READ
    ]
    calls += [
        "mcp__livekit-docs__docs_search",
        "mcp__livekit-docs__get_pages",
        "mcp__ccd_turn__update_plan",
    ]
    gated = [call for call in calls if decision(call) in ("deny", "ask")]
    assert gated == []


def test_tool_lists_are_disjoint():
    # Jedes bekannte Werkzeug ist genau einmal eingeordnet (Stand der Server am 2026-12-21).
    assert not set(N8N_WRITE) & set(N8N_READ)
    assert not set(AIRTABLE_WRITE) & set(AIRTABLE_READ)


def test_allowed_mcp_tools_are_known_read_tools():
    for rule in PERMISSIONS["allow"]:
        if not rule.startswith("mcp__") or rule == "mcp__livekit-docs":
            continue
        server, tool = rule[len("mcp__") :].split("__", 1)
        known = N8N_READ if "n8n" in server else AIRTABLE_READ
        assert tool in known, rule
        # Datensätze und Ausführungen (Personendaten) werden nicht ohne Rückfrage gelesen.
        assert not re.search(r"record|execution|rows|session|secret|credential", tool), rule
