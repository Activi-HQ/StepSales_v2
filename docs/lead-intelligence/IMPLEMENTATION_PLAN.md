# Implementation Plan – Lead Intelligence & Adaptive Sales

Date 2026-11-30. Each phase starts only after owner "bestätige" (AGENTS.md §4; since 2026-12-10 a "bestätige" from Adel counts the same). Effort: S ≤ 0.5 d, M 1–2 d, L 3–5 d.

## Owner decisions (blocking)

| # | Decision | Blocks |
| --- | --- | --- |
| D1 | Approve architecture (n8n + tested Code nodes, MCP dev-only) → ADR-0015 | all |
| D2 | Sources for phase 2: keep stellenanzeigen + StepStone? add Indeed (ToS)? Arbeitsagentur? LinkedIn excluded? | T5, T6 |
| D3 | Airtable: new tables Companies/Postings/Source runs vs. fields only | T3 |
| D4 | Score weights, signal thresholds (14/30 days), data max age | T7 |
| D5 | Retention period non-converted leads; Art. 14 info text (legal) | T8 |
| D6 | Approve German strategy wording | T10 |

### Decision log (owner answers, 2026-11-30, relayed in chat)

| # | Answer | Consequence |
| --- | --- | --- |
| D1 | **Approved** | ADR-0015 records the architecture |
| D2 | **stellenanzeigen.de + StepStone, add Indeed** | Indeed adapter in T5; ToS risk accepted by owner; LinkedIn stays out |
| D3 | **New tables** Companies, Postings, Source runs | T3 as specified in LEAD_DATA_CONTRACT §7 |
| D4 | **Score weights and signal thresholds as proposed** (interpretation of the answer – confirm) | 14 d active, 30 d long-running/recurring, 30 d max data age, weights per contract §5 |
| D5 | **Open** ("not sure") | Proposal kept: 6 months retention for non-converted leads; Art. 14 text needs legal input. Blocks T8 go-live, not T8 implementation |
| D6 | **Wording approved; scrape only German-language postings** | New filter rule `language = de` in adapters (T5) and eligibility (T8) |

## Backlog (prioritized)

| ID | Task | Deps | Effort | Acceptance criteria | Parallel |
| --- | --- | --- | --- | --- | --- |
| T1 | Export Lead-Stichprobe + Import workflows to `n8n/workflows/src/`, document drift vs ADR-0014 | – | S | sources in repo, README table updated, no credentials | A |
| T2 | Sanitize + delimit lead fields in `lead_block()` | – | S | injection tests green, existing prompt tests green | A |
| T3 | Airtable schema extension (per D3) on test base, update `schema.md/json` | D1,D3 | M | schema contract test green | B |
| T4 | Pure lib: `normalize`, `companyKey`, dedupe + tests | D1 | M | ≥20 fictional fixtures incl. legal-form variants | B |
| T5 | Adapter contract + stellenanzeigen/StepStone adapters (manual trigger, cost cap) | T4,D2 | M | RawPosting output validated, Source run logged | – |
| T6 | Optional adapters (Arbeitsagentur, career page) | D2,T5 | L | same as T5 | later |
| T7 | Signals + score + tests | T4,D4 | M | each signal has evidence; inference flagged | B |
| T8 | Eligibility gate + reasons + legal basis | T7,D5 | M | blocked by any rule; never callable on error | – |
| T9 | Dispatch metadata extension (`strategy_id`, `lead_context`) + `call_context.py` | T2 | S | backward compatible; fail-closed tests | A |
| T10 | Strategy files + `route()` + composer in `prompts.py` | T9,D6 | M | snapshot tests per strategy & variant | – |
| T11 | Log strategy/prompt version in `log_call_outcome` + Langfuse | T10 | S | field in Anrufe written in pin-data test | – |
| T12 | Web-test simulations per strategy (synthetic) | T10 | M | `lk agent simulate` scenarios pass (needs approval) | – |

Parallel groups: **A** (T1, T2, T9) need no decisions beyond review; **B** (T3, T4, T7) after D1.

## Recommended order
T1 → T2 → (D1) → T4 ∥ T3 → T7 → T8 → T5 → T9 → T10 → T11 → T12 → T6.

## Risks
- Apify community actors break/disappear (mitigation: adapter isolation, Source-run alerts).
- Platform ToS (StepStone/Indeed) — legal risk accepted only by owner.
- UWG §7 presumed-consent reasoning is not lawyer-checked (ADR-0014 F1).
- Prompt injection via ad fields (mitigation T2).
- Over-personalised claims → prohibited_claims + tests.
- Airtable API quota with more tables.

## External dependencies
Apify token + budget, n8n StepSales credentials (still "Lina", README), Airtable PAT, optional Firecrawl/Tavily keys.

## Recommended next task
**T1 + T2** (one PR each): no owner decision needed, low risk, removes the two concrete gaps found (unversioned lead workflows, unsanitized prompt fields).
