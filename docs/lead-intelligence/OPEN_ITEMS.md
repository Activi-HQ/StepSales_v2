# Open Items – Lead Intelligence (#36)

Status: 2026-12-01. Backlog IDs refer to [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

## 1. Findings from the first real test run (2026-12-01)

Run `111037` of "StepSales – Lead-Quellen (Apify)" (`XTKudoj6KRgFuq69`), test mode: 19 postings read (stellenanzeigen.de 10, StepStone 9), 18 valid, 17 companies, 11 postings with phone, 5 with contact name. Writes to Quell-Läufe, Firmen, Stellenanzeigen and all links correct.

| # | Problem | Example | Fix |
| --- | --- | --- | --- |
| F1 ✅ | Exclusion `rechtsnah` misses legal form `PartGmbB` (tax advisors) | Neumann & Pohle PartGmbB | `EXCLUSION_PATTERNS`: match `partg(mbb)?`; add title hints (Steuerfach…) as a second signal; test |
| F2 ✅ | Large employers without size data pass (stellenanzeigen.de has no size) | Deutsche Bahn AG, EDEKA Südwest, Salzgitter Business Service | AG/SE/KGaA with unknown size → `needs_review` (ADR-0014 lists it as warning signal) |
| F3 ✅ | Staffing agencies not recognisable by name | DIS AG Germany | Configurable block list of known staffing agencies and groups (e.g. DIS, Randstad, Adecco, Hays, DB, EDEKA) in `config/` – owner extends |
| F4 ✅ | Contact name regex captures street name | "Herr Tollkötter Siegenbeckstr" | Stop at street suffixes (str., straße, weg, platz) and digits; test |
| F5 ⚪ | StepStone postings have no postal code | 7 of 8 StepStone postings | Checked raw output: actor returns `postCode: null`; PLZ is only present when `addressText` is filled (already extracted, e.g. 60329). No fix possible on our side. |
| F6 ⏸ | Cost per run not recorded | `Kosten USD` empty | Read run cost from Apify (node output or run API) if available |

Fixed 2026-12-01 (lead-core `2026-12-01.1`, workflow updated in n8n, not yet re-run):
- F1: `partg(mbb)`/`Partnerschaftsgesellschaft` and job titles like Steuerfachangestellte → `rechtsnah`.
- F2: AG/SE/KGaA with unknown size → eligibility `needs_review` (`large_legal_form_unknown_size`); known size > 249 → Firmen exclusion `zu_gross`.
- F3: block list `n8n/workflows/config/sperrliste.json` (staffing agencies, groups) – draft, owner extends; matched as whole words.
- F4: `cleanContactName` drops street-like and numeric tokens.
- F6 stays open: the Apify node returns no run cost; would need an extra API call.
- Also fixed: `cleanText` no longer uses unicode escapes (they were corrupted when pushing code through the n8n API).

Second test run (2026-12-01 11:13): F1–F4 confirmed in Airtable (Neumann & Pohle → rechtsnah; DIS → personaldienstleister; DB, EDEKA, Salzgitter, ODDO BHF → konzern_verbund; size 251+ → zu_gross; contact name without street). No duplicate postings.

| # | Problem | Fix |
| --- | --- | --- |
| F7 ✅ | Company without PLZ/phone/domain was created twice on re-run (Mesa Parts GmbH, second record `needs_review`) | `groupCompanies`: same key and no PLZ on either side → same company (`name_no_plz`); differing PLZ still `needs_review`. lead-core `2026-12-01.2`, n8n updated. Duplicate record deleted with owner approval; posting link was already on the original record. |

## 2. Remaining backlog

| Item | Status | Needs |
| --- | --- | --- |
| Re-run test after F1–F4 | open | user clicks Execute |
| Lead creation from Firmen/Stellenanzeigen with eligibility (`evaluateEligibility` → Leads: Status, Gründe, Rechtsgrundlage, Firma link, Wählbar = aus) | in progress: `buildLeadRows` (lead-core `2026-12-01.3`) + workflow "StepSales – Leads aus Firmen" (`templates/leads-aus-firmen.template.ts`), tests in `test_lead_creation.py`; new leads only eligible/needs_review, always Wählbar = aus; known leads only get eligibility/strategy/score/link | create in n8n (inactive), first manual run |
| T11 strategy/prompt version logged in Anrufe via `log_call_outcome` | open | local work + Agent-Tools workflow update (approval) |
| Switch test mode off → normal run (~4 $) | open | after F1–F5 and owner OK |
| Indeed: small test whether `misceres/indeed-scraper` supports DE | open | owner OK (cost) |
| Other StepSales workflows still use "Airtable – Lina Outbound" → "StepSales Airtable" | done 2026-12-08 | all nodes switched |
| Dispatcher: company-level DNC (`Firmen.DNC`) | open | lookup field + dispatcher change (approval) |
| Dispatcher sends `strategy_id` / `lead_context` | on hold (owner: not now) | – |
| T6 extra sources (Arbeitsagentur, career pages) | on hold | owner decision |
| T12 live simulations per strategy | on hold | approval (inference cost) |
| D5 retention period + GDPR Art. 14 notice | open | owner / legal |
| Push local branches + PRs | blocked | GitHub write access to `dsactivi-2/StepSales_v2` |
