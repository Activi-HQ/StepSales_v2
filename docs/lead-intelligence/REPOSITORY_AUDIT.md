# Repository Audit – Lead Intelligence & Adaptive Sales (Stage 1)

- **Date:** 2026-11-30 · **Issue:** #36 (lead pilot) · **Status:** draft for owner review
- **Scope:** read-only audit of `main` @ `75673c6` plus read-only listing of n8n workflows on `n8n.activi.io`. Nothing was executed, activated or deployed.
- **Legend:** ✅ reusable as is · 🔧 needs extension · ❌ missing

## 1. Summary

The voice/runtime half of StepSales v2 is mature (fail-closed dispatch contract, DNC guard, one prompt source for both models, n8n tools webhook with server-side pricing, tests). The **lead half is a pilot sketch**: two n8n workflows that live only in n8n (not versioned in `n8n/workflows/src/`), a job-title filter file, and a flat `Leads` table with one source/one job per company. There is no lead data contract, no provenance, no signal model, no strategy selection and no explicit contact-eligibility record.

## 2. Findings by area

| Area | File / object | Verdict | Notes |
| --- | --- | --- | --- |
| Prompt assembly | `agent/src/stepsales_agent/prompts.py` | 🔧 | Clean split `voice_instructions` / `backend_instructions` / `combined_instructions` (GPT-Live vs Gemini). Single static strategy. `lead_block()` injects lead fields **unescaped** into the trusted prompt (`anzeigen_titel`, `firma` come from scraped ads → prompt-injection surface). No version id, no strategy slot. |
| Agent / tools | `sales_agent.py`, `n8n_client.py`, `dnc_guard.py` | ✅ | Tools via one n8n webhook (ADR-0005), DNC guard, idempotency. Reuse unchanged. |
| Dispatch contract | `docs/contracts/dispatch-metadata.md`, `call_context.py` | 🔧 | `lead` has 6 flat fields; unknown keys go to `extra`. Needs optional `lead_context` (signals, verified facts) + `strategy_id`/`prompt_version`. Fail-closed parsing is reusable. |
| Tools contract | `docs/contracts/tools-webhook.md` | ✅ | `log_call_outcome` can carry `strategy_id` later (extension, not redesign). |
| Airtable schema | `airtable/schema.md`, `schema.json` | 🔧 | `Leads` = company + contact + one ad (`Quelle Portal`, `Anzeigen-Titel`, `Anzeigen-Datum`). Dedupe only by phone/e-mail. Fields `Aktiv am Rekrutieren`, `Offene Rollen`, `Anzahl Rollen` exist but are call-qualification fields, not acquisition signals. ❌ tables: Companies, Job postings, Source runs, Eligibility/consent log. Open item `current_channels` field. |
| Lead sampling | n8n `StepSales – Lead-Stichprobe (Apify)` `hDAtJV0zSiA3ru1p` | 🔧 | **Not in repo.** Description still says meinestadt.de + kimeta.de; ADR-0014 (2026-11-27) switched to stellenanzeigen.de + StepStone → **likely drift, verify**. Writes to n8n Data Table, not Leads (good isolation). |
| Lead import | n8n `StepSales – Import Stichprobe → Leads` `zq90oBsDDCghpxYQ` | 🔧 | **Not in repo.** Dedupe by phone, company key and in-run; `Wählbar = aus` (good, safe default). |
| Job filter | `n8n/workflows/config/berufsfilter.json` | ✅ | Approved search terms, size 10–249, portals. Reuse as config input of the adapters. README still calls it "Entwurf" (stale). |
| Source decision | `docs/adr/0014-…` | ✅/🔧 | Legal basis, exclusions (legal professions, groups, public sector, staffing agencies, >9 ads), measured yield per portal. Status still "Vorgeschlagen". Inconsistency: "Volumen-Check" paragraph still names kimeta/meinestadt. |
| Inbound | n8n `StepSales – Inbound` | ✅ | Out of scope; note it exists and is not in the repo either. |
| MCP config | `.claude/settings.json`; no `.mcp.json` | 🔧 | Approval gates for n8n/Airtable write tools exist. No project MCP config for research tools. |
| Business docs | `docs/agent-pack/01,02,06,07` | ✅ | Sales process, objections, persona — the base for runbooks. Must stay the source of truth; strategies only *specialise*. |
| Tests | `agent/tests/test_prompts.py`, `test_schema_contract.py`, `test_n8n_workflows.py` | ✅ | Patterns to extend: snapshot-style prompt tests, schema contract test, n8n code-node tests via Node. No tests for lead workflows (not versioned). |
| Compliance | ADR-0014 F1, AGENTS.md §5, DNC | 🔧 | Legal reasoning exists but eligibility is implicit (scattered across import + dispatcher filters). No per-lead record *why* a lead may be called. |

## 3. Reusable functionality

1. Fail-closed metadata parsing and `test` flag (`call_context.py`).
2. Dispatcher gates (kill switch, call window, max attempts, DNC, `Wählbar`).
3. One prompt module for both models + GPT-Live voice/backend split.
4. Tools webhook with server-side price/discount and idempotency.
5. `berufsfilter.json` + ADR-0014 exclusion rules + measured portal yields.
6. Apify via plain n8n HTTP Request (no community node) — keeps n8n portable.
7. Test harness for n8n Code nodes (`run_n8n_code_node.mjs`).

## 4. Gaps (❌)

- Lead data contract (canonical record, versioned).
- Company entity separate from postings; multi-source / multi-posting per company.
- Provenance per field (source, URL, fetched_at, actor/run id).
- Recruitment signal extraction and scoring rules.
- Explicit contact-eligibility gate with stored reason.
- Strategy runbooks and deterministic strategy routing.
- Prompt versioning and logging of `strategy_id` per call.
- Lead workflows under version control.

## 5. Recommended immediate hygiene (no owner decision needed beyond review)

- Export both lead workflows into `n8n/workflows/src/` (read-only export, no activation).
- Fix ADR-0014 "Volumen-Check" wording and README "Entwurf" label.
- Escape/quote lead fields in `lead_block()` (see ARCHITECTURE §6).
